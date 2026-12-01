# Philips Hue Connector Spec

**Provider ID:** `hue`
**Category:** `CategoryOther`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Control Philips Hue lights, groups (rooms / zones grouped_lights), and scenes via the Hue CLIP v2 REST API, routed through the Hue Remote API at `api.meethue.com`. SaaS Constellation runs in the public cloud and cannot reach a user's LAN, so the local-bridge transport (`https://<bridge_ip>/clip/v2/` with disabled TLS verification for the bridge's self-signed cert) was dropped. Self-hosted operators who want LAN-direct control must fork the adapter.

## Provider config

```go
"hue": {
    ID:          "hue",
    DisplayName: "Philips Hue",
    Description: "Control Philips Hue lights, groups, rooms, zones, and scenes",
    Category:    CategoryOther,
    AuthFlow:    FlowGenericOAuth2,
},
```

Credentials shape: `{access_token, application_key}`. The wrapper mints the `access_token` via Hue's OAuth2 flow; `application_key` is generated once via the Remote API after enabling remote access on the user's bridge.

## Auth setup (operator notes)

1. Register a Hue Remote API client at https://developers.meethue.com (gated; Hue's developer onboarding is manual). Capture client ID + secret.
2. Configure the OAuth redirect URI to the standard backend callback.
3. Run the Hue OAuth2 flow against `https://api.meethue.com/v2/oauth2/authorize` and `https://api.meethue.com/v2/oauth2/token` to obtain an `access_token` for the user.
4. Generate the `application_key` once via the cloud `/route/api/0/config` endpoint after enabling remote access. Store alongside the bearer token.
5. Adapter routes every request to `https://api.meethue.com/route/clip/v2/resource/...` with both `Authorization: Bearer <access_token>` and `hue-application-key: <application_key>`.

## Capabilities

All capabilities target Hue CLIP v2 resource types. Identifiers (`rid`) are UUID-v4 strings. State updates return `{data, errors}` envelopes from Hue; the adapter passes both through.

### `hue.list_lights`
- **HTTP:** `GET /route/clip/v2/resource/light` — source for `light.rid` resolver.

### `hue.get_light`
- **HTTP:** `GET /route/clip/v2/resource/light/{rid}`

### `hue.set_light_state`
- **HTTP:** `PUT /route/clip/v2/resource/light/{rid}`
- **Schema:** `{rid*, on (bool), brightness (0-100), color: {xy: {x: 0-1, y: 0-1}}, mirek (153-500), transition_ms}` — at least one mutator required. Adapter coerces:
  - `on: true` → `{on: {on: true}}`
  - `brightness: 50` → `{dimming: {brightness: 50}}`
  - `color: {xy: {x, y}}` → `{color: {xy: {x, y}}}`
  - `mirek: 250` → `{color_temperature: {mirek: 250}}`
  - `transition_ms: 800` → `{dynamics: {duration: 800}}`

Optional extras (additive): `brightness_step` (-100..100 → `dimming_delta`), `mirek_step` (→ `color_temperature_delta`), `effect` (light only → `effects.effect`), `alert: true` (→ `alert.action = breathe`), `signal` + `signal_duration_ms` (→ `signaling`), and `signal_colors` (`{x, y}` points → `signaling.color[].xy`; exactly 1 for `on_off_color`, exactly 2 for `alternating`, rejected for other signals). `hue.set_group_state` accepts the same extras except `effect`, and rejects `effect` and the light-only extras below with `BAD_REQUEST`.

Light-only extras: `gradient_points` (2-5 `{x, y}` → `gradient.points[].color.xy`) + `gradient_mode`, `timed_effect` (`sunrise|sunset|no_effect`) + `timed_effect_duration_ms` (→ `timed_effects`; duration required unless `no_effect`), and `effect_speed` (0-1, needs `effect`; sends `effects_v2: {action: {effect, parameters: {speed}}}` instead of `effects`).

### `hue.list_groups`
- **HTTP:** `GET /route/clip/v2/resource/grouped_light` — source for `group.rid` resolver.

### `hue.set_group_state`
- **HTTP:** `PUT /route/clip/v2/resource/grouped_light/{rid}` — same schema as `set_light_state` minus `effect`, `effect_speed`, gradients, and timed effects (Hue's `grouped_light` has no such fields). Atomic across all lights in the group.

### `hue.list_rooms`
- **HTTP:** `GET /route/clip/v2/resource/room` — rooms own a `grouped_light` reference.

### `hue.list_zones`
- **HTTP:** `GET /route/clip/v2/resource/zone`

### `hue.list_scenes`
- **HTTP:** `GET /route/clip/v2/resource/scene` — source for `scene.rid` resolver.

### `hue.activate_scene`
- **HTTP:** `PUT /route/clip/v2/resource/scene/{rid}`
- **Schema:** `{rid*, action: enum[active, dynamic_palette, static] default active, duration_ms}` — sends `{recall: {action, duration}}`.

### `hue.list_devices`
- **HTTP:** `GET /route/clip/v2/resource/device` — physical device inventory (bridges, lights, sensors, switches).

### Read-only resource capabilities

Every path below is relative to `/route/clip/v2/resource`. List capabilities take no parameters and return `{<key>: data[]}`; get capabilities take `rid` (bound to the matching list via `x-enum-from`) and return `{<key>: data[0]}`. All are non-destructive.

| Capability | HTTP | Notes |
|---|---|---|
| `hue.list_resources` | `GET /resource` |  |
| `hue.get_bridge` | `GET /bridge` | returns the first (only) bridge |
| `hue.get_group` | `GET /grouped_light/{rid}` |  |
| `hue.get_room` | `GET /room/{rid}` |  |
| `hue.get_zone` | `GET /zone/{rid}` |  |
| `hue.get_scene` | `GET /scene/{rid}` |  |
| `hue.get_device` | `GET /device/{rid}` |  |
| `hue.list_smart_scenes` / `hue.get_smart_scene` | `GET /smart_scene[/{rid}]` |  |
| `hue.list_bridge_homes` / `hue.get_bridge_home` | `GET /bridge_home[/{rid}]` |  |
| `hue.list_device_power` / `hue.get_device_power` | `GET /device_power[/{rid}]` | battery level and state |
| `hue.list_software_updates` / `hue.get_software_update` | `GET /device_software_update[/{rid}]` |  |
| `hue.list_motion_sensors` / `hue.get_motion_sensor` | `GET /motion[/{rid}]` |  |
| `hue.list_camera_motion_sensors` / `hue.get_camera_motion_sensor` | `GET /camera_motion[/{rid}]` |  |
| `hue.list_grouped_motion_sensors` / `hue.get_grouped_motion_sensor` | `GET /grouped_motion[/{rid}]` |  |
| `hue.list_temperature_sensors` / `hue.get_temperature_sensor` | `GET /temperature[/{rid}]` |  |
| `hue.list_light_level_sensors` / `hue.get_light_level_sensor` | `GET /light_level[/{rid}]` |  |
| `hue.list_grouped_light_level_sensors` / `hue.get_grouped_light_level_sensor` | `GET /grouped_light_level[/{rid}]` |  |
| `hue.list_contact_sensors` / `hue.get_contact_sensor` | `GET /contact[/{rid}]` |  |
| `hue.list_tamper_sensors` / `hue.get_tamper_sensor` | `GET /tamper[/{rid}]` |  |
| `hue.list_buttons` / `hue.get_button` | `GET /button[/{rid}]` |  |
| `hue.list_bell_buttons` / `hue.get_bell_button` | `GET /bell_button[/{rid}]` |  |
| `hue.list_rotaries` / `hue.get_rotary` | `GET /relative_rotary[/{rid}]` |  |
| `hue.list_convenience_area_motion` / `hue.get_convenience_area_motion` | `GET /convenience_area_motion[/{rid}]` |  |
| `hue.list_security_area_motion` / `hue.get_security_area_motion` | `GET /security_area_motion[/{rid}]` |  |
| `hue.list_motion_areas` / `hue.get_motion_area` | `GET /motion_area_configuration[/{rid}]` |  |
| `hue.list_motion_area_candidates` / `hue.get_motion_area_candidate` | `GET /motion_area_candidate[/{rid}]` |  |
| `hue.list_speakers` / `hue.get_speaker` | `GET /speaker[/{rid}]` |  |
| `hue.list_service_groups` / `hue.get_service_group` | `GET /service_group[/{rid}]` |  |
| `hue.list_zigbee_connectivity` / `hue.get_zigbee_connectivity` | `GET /zigbee_connectivity[/{rid}]` |  |
| `hue.list_zgp_connectivity` / `hue.get_zgp_connectivity` | `GET /zgp_connectivity[/{rid}]` |  |
| `hue.list_wifi_connectivity` / `hue.get_wifi_connectivity` | `GET /wifi_connectivity[/{rid}]` |  |
| `hue.list_zigbee_device_discovery` / `hue.get_zigbee_device_discovery` | `GET /zigbee_device_discovery[/{rid}]` |  |
| `hue.list_behavior_scripts` / `hue.get_behavior_script` | `GET /behavior_script[/{rid}]` |  |
| `hue.list_behavior_instances` / `hue.get_behavior_instance` | `GET /behavior_instance[/{rid}]` |  |
| `hue.list_geofence_clients` / `hue.get_geofence_client` | `GET /geofence_client[/{rid}]` |  |
| `hue.list_geolocations` / `hue.get_geolocation` | `GET /geolocation[/{rid}]` |  |
| `hue.list_entertainment` / `hue.get_entertainment` | `GET /entertainment[/{rid}]` |  |
| `hue.list_entertainment_configurations` / `hue.get_entertainment_configuration` | `GET /entertainment_configuration[/{rid}]` |  |
| `hue.list_homekit` / `hue.get_homekit` | `GET /homekit[/{rid}]` |  |
| `hue.list_matter` / `hue.get_matter` | `GET /matter[/{rid}]` |  |
| `hue.list_matter_fabrics` / `hue.get_matter_fabric` | `GET /matter_fabric[/{rid}]` |  |

### Room, zone, and scene management

All destructive. Writes return `{result: data[], errors: errors[]}`. Creates (`POST`) are sent once and never retried on 429 or 5xx, because Hue has no idempotency key and a retry after a late 5xx can make a duplicate. `PUT` and `DELETE` keep the normal retries. Boolean fields (`auto_dynamic`, `activate`, `enabled`, `is_at_home`, `alert`) must be JSON booleans; strings such as `"false"` are rejected.

| Capability | HTTP | Body built by the adapter |
|---|---|---|
| `hue.create_room` | `POST /room` | `{metadata: {name, archetype}, children: [{rid, rtype: device}]}` from `name*`, `archetype*`, `device_rids` |
| `hue.update_room` | `PUT /room/{rid}` | any of `name`, `archetype`, `device_rids` (replaces children) |
| `hue.delete_room` | `DELETE /room/{rid}` | |
| `hue.create_zone` | `POST /zone` | as room, children from `light_rids` with `rtype: light` |
| `hue.update_zone` | `PUT /zone/{rid}` | any of `name`, `archetype`, `light_rids` |
| `hue.delete_zone` | `DELETE /zone/{rid}` | |
| `hue.create_scene` | `POST /scene` | `{type: scene, metadata: {name}, group: {rid, rtype}, actions[], speed, auto_dynamic}`; each action `{light_rid*, on, brightness, color, mirek, effect, transition_ms}` maps to `{target: {rid, rtype: light}, action: {...}}` |
| `hue.update_scene` | `PUT /scene/{rid}` | any of `name`, `actions`, `speed` (0-1), `auto_dynamic`, palette fields |
| `hue.delete_scene` | `DELETE /scene/{rid}` | |
| `hue.create_smart_scene` | `POST /smart_scene` | `{type: smart_scene, metadata: {name}, group, week_timeslots[], transition_duration}`; `activate: true` adds `recall.action = activate` |
| `hue.update_smart_scene` | `PUT /smart_scene/{rid}` | any of `name`, `week_timeslots`, `transition_duration_ms` |
| `hue.activate_smart_scene` | `PUT /smart_scene/{rid}` | `{recall: {action: activate|deactivate}}` |
| `hue.delete_smart_scene` | `DELETE /smart_scene/{rid}` | |

Scene actions also take `gradient_points` / `gradient_mode`. They reject `brightness_step`, `mirek_step`, `alert`, `signal`, `signal_duration_ms`, and `signal_colors` with `BAD_REQUEST`, since Hue scene actions only store target state. Both scene writes take palette fields: `palette_colors` (up to 9 `{x, y, brightness}` → `palette.color[]`), `palette_mirek` (→ `palette.color_temperature[]`), `palette_brightness` (→ `palette.dimming[]`, also the color temperature entry's dimming), and `palette_effects` (up to 3 → `palette.effects[]`).

`week_timeslots` entries are `{recurrence: [weekday], timeslots: [{start_kind: time|sunset, hour, minute, second, scene_rid}]}`. The adapter expands each slot to Hue's `{start_time: {kind, time: {hour, minute, second}}, target: {rid, rtype: scene}}`.

### Device and sensor configuration

All destructive.

| Capability | HTTP | Body |
|---|---|---|
| `hue.update_device` | `PUT /device/{rid}` | `{metadata: {name, archetype}}` |
| `hue.identify_device` | `PUT /device/{rid}` | `{identify: {action: identify}}` |
| `hue.set_device_usertest` | `PUT /device/{rid}` | `{usertest: {usertest}}` from `enabled*` |
| `hue.set_light_powerup` | `PUT /light/{rid}` | `{powerup: {preset*, on: {mode, on}, dimming: {mode, dimming}, color: {mode, color_temperature, color}}}`; mode fields only with `preset: custom`, where `on_mode` is required |
| `hue.delete_device` | `DELETE /device/{rid}` | removes the device from the bridge |
| `hue.update_service_group` | `PUT /service_group/{rid}` | `{services: [{rid, rtype}]}`; replaces the group's services |
| `hue.install_software_update` | `PUT /device_software_update/{rid}` | `{install: {install_state: install}}` |
| `hue.update_button` | `PUT /button/{rid}` | `{button: {repeat_interval}}` from `repeat_interval_ms` |
| `hue.update_motion_sensor` | `PUT /motion/{rid}` | `{enabled, sensitivity: {sensitivity}}` |
| `hue.update_camera_motion_sensor` | `PUT /camera_motion/{rid}` | `{enabled}` |
| `hue.update_grouped_motion_sensor` | `PUT /grouped_motion/{rid}` | `{enabled}` |
| `hue.update_temperature_sensor` | `PUT /temperature/{rid}` | `{enabled}` |
| `hue.update_light_level_sensor` | `PUT /light_level/{rid}` | `{enabled}` |
| `hue.update_grouped_light_level_sensor` | `PUT /grouped_light_level/{rid}` | `{enabled}` |
| `hue.update_contact_sensor` | `PUT /contact/{rid}` | `{enabled}` |
| `hue.update_convenience_area_motion` | `PUT /convenience_area_motion/{rid}` | `{enabled}` |
| `hue.update_security_area_motion` | `PUT /security_area_motion/{rid}` | `{enabled}` |
| `hue.update_motion_area` | `PUT /motion_area_configuration/{rid}` | `{enabled}` |

### Automations, location, and bridge system

All destructive.

| Capability | HTTP | Body |
|---|---|---|
| `hue.create_behavior_instance` | `POST /behavior_instance` | `{type, script_id*, enabled (default true), metadata: {name}, configuration*}`; `configuration` must match the script's `configuration_schema` |
| `hue.update_behavior_instance` | `PUT /behavior_instance/{rid}` | any of `name`, `enabled`, `configuration` |
| `hue.delete_behavior_instance` | `DELETE /behavior_instance/{rid}` | |
| `hue.create_geofence_client` | `POST /geofence_client` | `{type, name*, is_at_home}` |
| `hue.update_geofence_client` | `PUT /geofence_client/{rid}` | any of `name`, `is_at_home` |
| `hue.delete_geofence_client` | `DELETE /geofence_client/{rid}` | |
| `hue.update_geolocation` | `PUT /geolocation/{rid}` | `{latitude, longitude}` |
| `hue.search_zigbee_devices` | `PUT /zigbee_device_discovery/{rid}` | `{action: {action_type: search}}` |
| `hue.set_zigbee_channel` | `PUT /zigbee_connectivity/{rid}` | `{channel: {value: channel_11|15|20|25}}` |
| `hue.reset_homekit` | `PUT /homekit/{rid}` | `{action: homekit_reset}` |
| `hue.reset_matter` | `PUT /matter/{rid}` | `{action: matter_reset}` |
| `hue.delete_matter_fabric` | `DELETE /matter_fabric/{rid}` | |

### Not covered

- `GET /eventstream/clip/v2` (server-sent events): streaming, outside the request/response contract.
- Entertainment streaming (DTLS over UDP) and `entertainment_configuration` create/update/delete, which only matter for a streaming client.
- Hue v1 API (`/route/api/...`), including link-button pairing and whitelist management: legacy, and onboarding is handled outside the adapter.
- `bridge` PUT: no writable fields.
- PUT on `speaker`, `bell_button`, `tamper`, `relative_rotary`, `zgp_connectivity`, `wifi_connectivity`, `entertainment`, `behavior_script`, and `motion_area_candidate`: no writable fields in any published schema.
- `service_group` and `motion_area_configuration` create/delete, motion area participant edits, and Zigbee install codes on device search: not in any published schema we can verify (the official reference is login-gated).
- `light.mode` (`streaming`): only meaningful for an entertainment streaming client.
- `button.metadata.control_id`: a hardware-assigned index, not user configuration.

## Scope options

Hue's OAuth doesn't expose per-resource scopes — the issued token plus the `application_key` grants full bridge access. Permissioning lever is capability-level deny — typically `set_light_state`, `set_group_state`, and `activate_scene`.

## Verify method

**Probe:** `hue.get_bridge` (`GET /route/clip/v2/resource/bridge`). One request, no fallback. Returns the bridge metadata (`bridge_id`, `software_version`, `time_zone`).

**Credentials exercised:**
- **Local mode:** the stored `application_key` in the `hue-application-key` header AND the stored `bridge_url` (verify is the canonical check that the LAN address still resolves).
- **Cloud mode:** the OAuth2 access token in `Authorization: Bearer` plus the `hue-application-key` header for the linked bridge. Standard `FlowGenericOAuth2` refresh runs before verify.

**Status mapping:**
- 200 → `verified=true` (cache `bridge_id` for diagnostics).
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect" (local-mode 403 usually means the application key was unlinked from the bridge).
- 429 → `RATE_LIMITED` (transient; Hue bridges throttle hard under burst).
- 5xx → `UPSTREAM_ERROR` (transient).
- DNS / TLS / connection-refused / timeout → `NETWORK_ERROR` with `bridge_url` surfaced — local-mode bridges move when the operator's router reassigns DHCP leases.

**Follow-up:** `get_bridge` is parameterless and works as the verify hook directly. No new capability needed.

## Provider notes

- **Connector instance is bound to a single bridge** via credentials. Multi-bridge homes deploy multiple instances.
- **No revocation API.** `application_key` revocation is `DELETE /api/0/config/whitelist/{key}` via the legacy v1 API — not exposed. Operators can revoke from the Hue app: Settings → My Hue System → Bridge → Reset. Revoking the OAuth token at https://account.meethue.com cuts the access path immediately.
- **Color is CIE 1931 xy, not RGB or HSV.** Conversion is the agent's responsibility; the schema enforces xy shape. `mirek` is the inverse-Kelvin color temperature (153 ≈ 6500K cool, 500 ≈ 2000K warm).
- **`brightness` is 0-100 percent**, but `0` does *not* turn the light off — Hue treats `brightness: 0` as "dimmest on" state. Set `on: false` to turn off.
- **CLIP v2 returns `{data: [...], errors: [...]}` envelopes.** The adapter surfaces both; agents should check `errors` even on 200s.
- **Group state writes are atomic per group, not per light.** If half the bulbs are offline the bridge returns 207 with per-light errors in `errors[]`.
- **Cloud rate-limit is 10 req/s per token.**

## Roadmap

- **Live sensor events.** Sensor and button state is readable by polling the list/get capabilities; push delivery needs the SSE event stream, which the request/response contract does not carry.
