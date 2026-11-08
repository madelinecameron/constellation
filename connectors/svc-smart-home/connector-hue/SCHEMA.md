# Philips Hue Connector — Target Schema Spec

Target `parameter_schema` for every Hue capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/hue.md`](../docs/agent-permissioning/hue.md)
- Provider docs: <https://developers.meethue.com/develop/hue-api-v2/>

## Design decisions (settled)

1. **Cloud transport only.** Credentials shape: `{access_token, application_key}`.
   Requests route via `https://api.meethue.com/route/clip/v2/resource/...`
   with `Authorization: Bearer <access_token>` AND the `hue-application-key`
   header. Auth flow: `FlowGenericOAuth2` (wrapper mints the token).

   **Rationale.** SaaS Clawband runs in the public cloud and cannot reach a
   user's LAN, so the local-bridge transport (`https://<bridge_ip>/clip/v2/`
   with `verify=False` for the bridge's self-signed cert) was dropped in
   `fix/hue-cloud-only`. Self-hosted operators who want LAN-direct control
   should fork the adapter and re-add a `bridge_ip` branch — there is no
   wire-compatible local fallback in the supported build.
2. **`rid` is a resource UUID and resolver-binds** to its parent list
   capability (`hue.list_lights`, `hue.list_groups`, `hue.list_scenes`).
3. **No bridge_id parameter on capabilities.** A connector instance is bound
   to a single bridge via credentials. Multi-bridge homes deploy multiple
   instances.
4. **`color` cannot be schema-constrained to an allowlist of colors.** Any
   CIE 1931 xy value expresses any visible color the lamp can render. Operators
   wanting limited color control must deny `set_light_state` /
   `set_group_state` at the capability level. Documented inline.
5. **`mirek` carries a 153–500 range** (Hue's documented mireds window).
6. **`brightness` is a percentage (0–100)** — Hue's `dimming.brightness` field
   is a float in that range.
7. **`transition_ms` is exposed as a top-level convenience** and is mapped to
   `dynamics.duration` in the request body.

## Shared property builders

```python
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
```

## Per-capability target schemas

### `hue.list_lights` / `hue.list_groups` / `hue.list_rooms` / `hue.list_zones` / `hue.list_scenes` / `hue.list_devices`

```python
{"type": "object", "properties": {}}
```

Sources for the `rid` bindings consumed elsewhere.

---

### Resource reads (`hue.get_bridge`, `hue.list_resources`, `hue.list_<type>` / `hue.get_<type>`)

List capabilities take `{"type": "object", "properties": {}}`. Get capabilities
take a single resolver-bound `rid`:

```python
def _rid_prop(list_cap, list_key, noun, label="id"):
    return {
        "type": "string",
        "description": f"Hue {noun} id, from {list_cap}",
        "x-enum-from": list_cap,
        "x-enum-value-path": f"$.{list_key}[*].id",
        "x-enum-label-path": f"$.{list_key}[*].{label}",
    }


{"type": "object", "properties": {"rid": _rid_prop(...)}, "required": ["rid"]}
```

The adapter rejects any `rid` that is not `[A-Za-z0-9-]{1,64}` before building
the request path.

---

### `hue.get_light`

```python
{
    "type": "object",
    "properties": {"rid": _light_rid_prop()},
    "required": ["rid"],
}
```

---

### `hue.set_light_state`

```python
{
    "type": "object",
    "properties": {
        "rid": _light_rid_prop(),
        "on": {"type": "boolean"},
        "brightness": {"type": "number", "minimum": 0, "maximum": 100},
        "color": {
            "type": "object",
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
        "mirek": {"type": "integer", "minimum": 153, "maximum": 500},
        "transition_ms": {"type": "integer", "minimum": 0},
    },
    "required": ["rid"],
}
```

Adapter enforces "at least one of {on, brightness, color, mirek}" at runtime.
Additive light-only extras: `gradient_points`, `gradient_mode`, `timed_effect`,
`timed_effect_duration_ms`, `effect_speed` (see `docs/hue.md`). `signal_colors`
(1-2 `{x, y}` points) is required for `signal: on_off_color` (1) and
`signal: alternating` (2).

---

### `hue.set_group_state`

Same shape as `set_light_state` with `_group_rid_prop()`, minus `effect`,
`effect_speed`, `gradient_points`, `gradient_mode`, `timed_effect` and
`timed_effect_duration_ms` (the adapter rejects them; Hue's `grouped_light` has
no effects, gradients or timed effects). `signal_colors` is accepted.

---

### `hue.activate_scene`

```python
{
    "type": "object",
    "properties": {
        "rid": _scene_rid_prop(),
        "action": {
            "type": "string",
            "enum": ["active", "dynamic_palette", "static"],
            "default": "active",
        },
        "duration_ms": {"type": "integer", "minimum": 0},
    },
    "required": ["rid"],
}
```

### Room / zone / scene / smart scene writes

Shared builders in `capabilities.py`: `_ROOM_PROPS`, `_ZONE_PROPS`,
`_SCENE_PROPS` (with `_SCENE_ACTION_ITEM`), `_SMART_SCENE_PROPS` and
`_GROUP_REF_PROPS` (`group_rid` + `group_type: room|zone`). Create
capabilities require `name` plus their group or archetype fields; update
capabilities require only `rid` and reject an empty change at runtime.

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] `rid` bindings reference the correct list capability per resource type.
- [ ] `brightness` clamped 0–100; `mirek` clamped 153–500.
- [ ] `color` shape documents the no-allowlist limitation.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **Sensor capabilities** — motion / temperature / light-level sensors live
   under separate resource types (`motion`, `temperature`, `light_level`).
   Read-only; would unlock automation triggers.
2. **SSE event stream** — `/eventstream/clip/v2` eliminates polling for state
   changes. Requires a streaming capability shape (not the synchronous
   request/response pattern).
3. **Entertainment streaming** — low-latency UDP API for media sync. Different
   transport entirely.
4. **HSB color input** — currently only xy is accepted. HSB → xy conversion
   could be added as a convenience.
