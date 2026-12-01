# Philips Hue — Agent Permissioning Field Catalog

- **Connector path:** `svc-smart-home/connector-hue`
- **Provider docs reviewed:**
  - https://developers.meethue.com/develop/hue-api-v2/
  - https://developers.meethue.com/develop/hue-api-v2/api-reference/
  - https://developers.meethue.com/develop/application-design-guidance/
  - https://developers.meethue.com/develop/hue-api/remote-authentication-oauth/
- **Capabilities covered:** see `connector-hue/capabilities.py`

## Summary

Philips Hue exposes the **CLIP v2** REST API. The supported Constellation
transport is the **Hue Remote API**: requests are routed via
`https://api.meethue.com/route/clip/v2/resource/...` with both
`Authorization: Bearer <access_token>` AND the `hue-application-key`
header. The bridge ID disambiguates when an account is paired with multiple
bridges (handled inside the user's Hue account, not surfaced on capabilities).

Local-bridge transport (direct HTTPS to `https://<bridge_ip>/clip/v2/...` over
the LAN with `verify=False` for the bridge's self-signed certificate) is
**not supported** — SaaS Constellation cannot reach a user's LAN. Self-hosted
operators who need LAN-direct control should fork the adapter.

The permissioning hinges are:

- **`bridge_id` (instance-scoped via credentials)** — multi-bridge homes
  (multiple floors, ADUs, outbuildings) need one connector instance per
  bridge so that a single connector's allowlist can't accidentally reach
  another physical bridge.
- **`rid` (per-resource UUID)** — every read/write capability that targets a
  specific light, group, or scene takes an opaque UUID. Resolver-bind to the
  matching list capability so operators can pin per-light / per-room /
  per-scene allowlists.
- **`color` (free CIE 1931 xy)** — any visible color the lamp can produce is
  one xy pair. There is no way to constrain to "warm whites only" or
  "no red" via the schema; that's a capability-level deny.

## Capabilities

### `hue.list_lights` — List lights

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _(no parameters)_ | Source for the `rid` allowlist on every light-scoped capability. | — |

---

### `hue.get_light` — Get a single light

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `rid` | `string` | per-bridge allowlist via `hue.list_lights` | UUID v4 | Hue CLIP v2 ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `rid` | Pin to specific lights. Bridge serves any light's metadata to any holder of the application key — operator-level allowlist is the only gate. | `allowlist` |

---

### `hue.set_light_state` — Set on/off/brightness/color on a light

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `rid` | `string` | per-bridge allowlist via `hue.list_lights` | UUID v4 | Hue CLIP v2 ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `rid` | High-risk write — pin which lights. | `allowlist` |
| `on` | Boolean. | none |
| `brightness` | Bounded 0–100. | range |
| `mirek` | Bounded 153–500 (warmth). | range |
| `color` | **Keystone** — `{xy: {x, y}}` chromaticity. Any color the lamp can render fits in this shape. Schema cannot encode a color-allowlist (no "warm whites only", no "no red"). Operators wanting limited color must deny `set_light_state` and `set_group_state` at the capability level. | capability-level deny |
| `transition_ms` | Mapped to `dynamics.duration`. Aesthetic, not a security boundary. | none |

---

### `hue.list_groups` — List grouped_light resources

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _(no parameters)_ | Source for the group-rid allowlist. | — |

A group is the addressable light aggregate that backs a room or zone. Setting
state on a group affects every member light.

---

### `hue.set_group_state` — Set state on an entire group

Same field-by-field analysis as `hue.set_light_state` with `rid` bound to
`hue.list_groups`. Blast-radius is larger (every light in the room/zone).

---

### `hue.list_rooms` — List rooms

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _(no parameters)_ | Lookup map from human room names to grouped_light rids. Read-only. | — |

---

### `hue.list_zones` — List zones

Same shape as `list_rooms`. Zones are arbitrary user-defined groupings (e.g.
"Downstairs", "All ambient lights") that span rooms.

---

### `hue.list_scenes` — List scenes

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _(no parameters)_ | Source for `hue.activate_scene` rid allowlist. | — |

---

### `hue.activate_scene` — Recall a scene

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `rid` | `string` | per-bridge allowlist via `hue.list_scenes` | UUID v4 | Hue CLIP v2 ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `rid` | Recall sets state on every light the scene covers. Pin which scenes the agent may trigger. | `allowlist` |
| `action` | Enum `active` / `dynamic_palette` / `static`. | enum |
| `duration_ms` | Transition. Aesthetic. | none |

---

### `hue.list_devices` — List physical devices

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _(no parameters)_ | Read-only inventory (bulbs, switches, sensors, the bridge itself). Useful for inventory but not directly actionable. | — |

### Room, zone, scene, and smart scene management

`hue.create_room` / `update_room` / `delete_room`, `hue.create_zone` /
`update_zone` / `delete_zone`, `hue.create_scene` / `update_scene` /
`delete_scene`, `hue.create_smart_scene` / `update_smart_scene` /
`activate_smart_scene` / `delete_smart_scene`.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `rid` | Pin which room, zone, scene, or smart scene may be changed. Deletes are not reversible from the API. | `allowlist` or capability-level deny |
| `device_rids` / `light_rids` | Replaces group membership wholesale. | capability-level deny when membership must stay fixed |
| `actions` | Same no-allowlist color limitation as `set_light_state`. | capability-level deny |
| `week_timeslots` | A smart scene turns lights on by schedule with no agent in the loop. | capability-level deny |

### Device and sensor configuration

`hue.update_device`, `hue.identify_device`, `hue.set_device_usertest`,
`hue.delete_device`, `hue.install_software_update`, `hue.update_button`,
`hue.set_light_powerup`, `hue.update_service_group`, and the
`hue.update_*_sensor` / `hue.update_*_area_motion` / `hue.update_motion_area`
family.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `rid` | Pin which device or sensor may change. `delete_device` unpairs hardware; recovery needs physical access. | capability-level deny for `delete_device` |
| `enabled` | Disabling a motion, contact, or security area sensor silences automations and Hue Secure alarms. | capability-level deny where sensors back security |
| `preset` (powerup) | Decides whether lights come on after a power cut, for example at night. | capability-level deny |
| `services` | Removing a sensor from a Hue Secure service group stops it from arming with the group. | capability-level deny where groups back security |

### Automations, location, and bridge system

| Capability | Why it matters | Suggested constraint |
|-----------|---------------|---------------------|
| `hue.create_behavior_instance` / `update_behavior_instance` / `delete_behavior_instance` | Automations act on lights later with no agent in the loop. `configuration` is free-form per script. | capability-level deny |
| `hue.update_geofence_client` | Reporting a client home or away triggers home/away automations. | capability-level deny |
| `hue.update_geolocation` | Changes sunrise and sunset timing for every schedule. | capability-level deny |
| `hue.search_zigbee_devices` | Opens the network for pairing new devices. | capability-level deny |
| `hue.set_zigbee_channel` | Can drop devices that do not follow the channel change. | capability-level deny |
| `hue.reset_homekit`, `hue.reset_matter`, `hue.delete_matter_fabric` | Removes third-party controllers (Apple Home, Google, Alexa). Not reversible through the API. | capability-level deny |

## Cross-capability themes

- **`rid` is the universal permissioning hinge.** Every actionable capability
  targets exactly one resource UUID. Resolver-bind to the matching list
  capability and treat the allowlist as the primary gate.
- **`bridge_id` is implicit via credentials.** A connector instance binds to
  one bridge. Multi-bridge homes deploy one connector per bridge so an
  allowlist on instance A cannot leak into instance B's bridge.
- **`color` cannot be schema-constrained.** Any xy pair in `[0,1]²` is a valid
  visible color. The only way to limit color is to deny the
  `set_light_state` / `set_group_state` capability. Document this when
  granting these capabilities — there is no middle ground.
- **OAuth access token is a high-value secret.** Cloud transport grants
  remote control of the paired bridge from anywhere on the internet. Treat
  the `{access_token, application_key}` pair as a high-value secret; rotate
  via the standard OAuth refresh path and via re-pairing if the application
  key leaks.
- **The application key is a long-lived secret.** Generated by physically
  pressing the link button on the bridge during cloud onboarding. There is
  no scope or revocation ladder — possessing the key is equivalent to full
  control of every paired resource. Rotation requires re-pressing the button
  and re-pairing.
