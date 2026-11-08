# Samsung SmartThings Connector — Target Schema Spec

Target `parameter_schema` for every SmartThings capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
and the connector-level rules from
[`../docs/smartthings.md`](../docs/smartthings.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Connector spec: [`smartthings.md`](../docs/smartthings.md)
- Provider docs: <https://developers.smartthings.com/docs/api/public/>

## Design decisions (settled)

1. **PAT-only auth (v1).** Credentials are a single
   `personal_access_token`. The PAT carries the scope set chosen at
   creation; PAT scopes are sticky, so re-scoping means minting a new
   token. The OAuth/SmartApp path is deferred to v2 (only auth changes;
   the capability surface stays the same).
2. **Identifier conventions.** `device_id`, `location_id`, `scene_id`,
   `room_id`, and `rule_id` are all UUIDs. `component_id` defaults to
   `"main"`; multi-component devices (power strips, multi-button remotes)
   expose more — discover via `get_device`.
3. **Resolver bindings.**
   - `device_id` → `smartthings.list_devices` (label).
   - `location_id` → `smartthings.list_locations` (name).
   - `scene_id` → `smartthings.list_scenes` (sceneName).
   - `rule_id` → `smartthings.list_rules` with `x-enum-from-args`
     `{location_id: $param:location_id}` and
     `x-enum-depends-on: ["location_id"]` — Rules are per-location.
4. **`execute_device_command.commands` is not validated per-command.**
   Each SmartThings capability has its own `command` set and
   per-command argument shape; the canonical source is
   `smartthings.get_capability`. We accept any
   `{component?, capability, command, arguments?}` shape and let the
   provider reject invalid combinations. The adapter does normalize the
   default `component: "main"` and require the two required keys.
5. **Destructive ops carry `confirm: {type: boolean, enum: [true, false]}`.**
   Applied to `execute_device_command`, `execute_scene`, and
   `execute_rule`. The policy layer can pin `confirm` to `false` to
   block the action without removing the capability.
6. **Inline `scrub.drop` on device payloads.** SmartApp-installed
   devices include an `app` block (`installedAppId`, `externalId`,
   etc.) that — combined with a stolen PAT — could be used to call
   SmartApp endpoints outside the gateway. Dropped on
   `list_devices` and `get_device`. Identity fields stay.
7. **History 404 → `BAD_REQUEST`.** The History API is gated to
   Plus/Pro tiers in some regions; a 404 there is not "device not
   found", it's "plan doesn't include this endpoint". Surface that with
   an upgrade hint instead of `NOT_FOUND`.
8. **403 → `INVALID_TOKEN` with scope hint.** The HTTPClient maps 403
   to `INVALID_TOKEN`; the operator-facing message in the PAT help text
   already explains that 403 ≈ "regenerate the PAT with the right
   scopes checked".

## Shared property builders

```python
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


def _confirm_prop(action: str):
    return {
        "type": "boolean",
        "enum": [True, False],
        "description": f"Must be true to {action}. Policy can pin to false.",
    }
```

## Per-capability target schemas

### `smartthings.list_locations` / `smartthings.list_capabilities`

```python
{"type": "object", "properties": {}}  # locations
{
    "type": "object",
    "properties": {"page": {"type": "integer", "minimum": 0, "default": 0}},
}  # capabilities
```

### `smartthings.get_location` / `smartthings.list_rooms`

```python
{
    "type": "object",
    "properties": {"location_id": _location_id_prop()},
    "required": ["location_id"],
}
```

### `smartthings.list_devices`

```python
{
    "type": "object",
    "properties": {
        "location_id": _location_id_prop(),
        "capability": {"type": "string"},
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
    },
}
```

### `smartthings.get_device` / `smartthings.get_device_status` / `smartthings.get_device_health`

```python
{
    "type": "object",
    "properties": {"device_id": _device_id_prop()},
    "required": ["device_id"],
}
```

### `smartthings.get_component_status`

```python
{
    "type": "object",
    "properties": {
        "device_id": _device_id_prop(),
        "component_id": {"type": "string", "default": "main"},
    },
    "required": ["device_id"],
}
```

### `smartthings.get_capability_status`

```python
{
    "type": "object",
    "properties": {
        "device_id": _device_id_prop(),
        "component_id": {"type": "string", "default": "main"},
        "capability_id": {"type": "string"},
    },
    "required": ["device_id", "capability_id"],
}
```

### `smartthings.execute_device_command`

```python
{
    "type": "object",
    "properties": {
        "device_id": _device_id_prop(),
        "commands": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "component": {"type": "string", "default": "main"},
                    "capability": {"type": "string"},
                    "command": {"type": "string"},
                    "arguments": {"type": "array", "items": {}},
                },
                "required": ["capability", "command"],
            },
        },
        "confirm": _confirm_prop("send the command"),
    },
    "required": ["device_id", "commands", "confirm"],
}
```

### `smartthings.list_scenes`

```python
{
    "type": "object",
    "properties": {"location_id": _location_id_prop()},
}
```

### `smartthings.execute_scene`

```python
{
    "type": "object",
    "properties": {
        "scene_id": _scene_id_prop(),
        "confirm": _confirm_prop("run the scene"),
    },
    "required": ["scene_id", "confirm"],
}
```

### `smartthings.get_capability`

```python
{
    "type": "object",
    "properties": {
        "capability_id": {"type": "string"},
        "version": {"type": "integer", "default": 1, "minimum": 1},
    },
    "required": ["capability_id"],
}
```

### `smartthings.list_device_history`

```python
{
    "type": "object",
    "properties": {
        "device_id": _device_id_prop(),
        "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 20},
        "oldest_event_time": {"type": "string", "format": "date-time"},
    },
    "required": ["device_id"],
}
```

### `smartthings.list_rules`

```python
{
    "type": "object",
    "properties": {"location_id": _location_id_prop()},
    "required": ["location_id"],
}
```

### `smartthings.execute_rule`

```python
{
    "type": "object",
    "properties": {
        "rule_id": {
            "type": "string",
            "x-enum-from": "smartthings.list_rules",
            "x-enum-from-args": {"location_id": "$param:location_id"},
            "x-enum-value-path": "$.items[*].id",
            "x-enum-label-path": "$.items[*].name",
            "x-enum-depends-on": ["location_id"],
        },
        "location_id": _location_id_prop(),
        "confirm": _confirm_prop("execute the rule"),
    },
    "required": ["rule_id", "location_id", "confirm"],
}
```

## Validation checklist

- [x] All UUID parameters resolver-bind to a list capability.
- [x] `execute_rule.rule_id` declares `x-enum-from-args` +
      `x-enum-depends-on` on `location_id`.
- [x] Destructive ops carry `confirm: {type: boolean, enum: [true, false]}`.
- [x] `list_devices` and `get_device` strip the `app` block (SmartApp
      identity fields).
- [x] History 404 maps to `BAD_REQUEST` with an upgrade hint.
- [x] `pytest -x` clean.

## Known follow-ups

1. **Typed command inputs.** `commands.arguments` is capability-specific
   and currently untyped. A future layer could pull from
   `smartthings.get_capability` to render typed inputs in the policy
   builder.
2. **Common-capability typeahead.** `list_capabilities` returns hundreds
   of entries, most vendor-private. Hard-coding the top ~30 (switch,
   switchLevel, colorControl, lock, thermostat, …) for the policy
   builder's typeahead is a UI concern, not adapter scope.
3. **Lock multi-factor.** Locks accept `lock`/`unlock` commands but may
   reject for PIN reasons. The command result status (`FAILED`) is
   already surfaced — operator-facing docs should call this out.
4. **AV controls.** Audio (`audioVolume`, `mediaPlayback`) and TV
   capabilities have large command sets; coverage should be confirmed
   against real Samsung TVs during integration.
5. **OAuth/SmartApp flow (v2).** Multi-user deployments need OAuth.
   Capability surface stays the same; only auth and credential shape
   change. Adapter already accepts an `access_token` alias for that
   forward path.
6. **History pagination cursor.** `list_device_history` returns `items`
   only. `list_location_history` returns a `next` object
   (`before_epoch`/`before_hash` or `after_epoch`/`after_hash`) parsed from
   the upstream `_links.next` URL; pass it back to get the next page.

## Extended capabilities

The capabilities added beyond the original 17 (locations and rooms writes,
modes, device writes, virtual devices, capability catalog reads, rule CRUD,
installed apps, device profiles, Edge drivers, driver channels, hubs,
location history, SmartApps, custom preferences, custom capability authoring
and presentations) are
listed with their routes and PAT scopes in
[`../docs/smartthings.md`](../docs/smartthings.md#extended-capabilities).
Their schemas follow the same rules as above, plus:

- Resolver bindings: `room_id` -> `list_rooms`, `mode_id` -> `list_modes`
  and `rule_id` -> `list_rules` (all depend on `location_id`);
  `installed_app_id` -> `list_installed_apps`; `configuration_id` ->
  `list_installed_app_configs` (depends on `installed_app_id`);
  `device_profile_id` -> `list_device_profiles`; `driver_id` ->
  `list_drivers` (or `list_hub_drivers` when scoped to a hub);
  `channel_id` -> `list_channels`; `hub_id` -> `list_devices`;
  `app_id` -> `list_smart_apps`; `preference_id` -> `list_custom_preferences`.
- `create_smart_app` drops `oauthClientSecret` from the response. The app
  type decides where `target_url` goes (`apiOnly` or `webhookSmartApp`);
  `LAMBDA_SMART_APP` needs `lambda_functions`.
- Custom preference, capability localization and presentation bodies are
  passed through as provider JSON; `locale` is sent as the body `tag`.
- Virtual devices are always created with a `LOCATION` owner taken from
  `location_id`. Virtual device payloads get the same `app` block drop as
  `get_device`.
- Rule `actions` and device profile `components` are passed through as the
  provider's JSON objects; the adapter only checks they are non-empty arrays.

