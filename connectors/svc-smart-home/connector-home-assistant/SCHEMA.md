# Home Assistant Connector — Target Schema Spec

Target `parameter_schema` for every Home Assistant capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
and the connector-level rules from
[`../docs/home_assistant.md`](../docs/home_assistant.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Connector spec: [`home_assistant.md`](../docs/home_assistant.md)
- Provider docs: <https://developers.home-assistant.io/docs/api/rest/>
- Platform SSRF rule: [`_platform-changes.md` §4](../../clawband/specs/connectors/_platform-changes.md)

## Design decisions (settled)

1. **LLAT-only auth (v1).** Credentials are `{instance_url, long_lived_access_token}`.
   The token is a JWT minted from the HA user profile; it inherits that
   user's permissions and does not negotiate scopes. The OAuth path is
   deferred — only auth changes, the capability surface stays the same.
   `access_token` is accepted as an alias for forward compatibility.
2. **SSRF discipline (local reimplementation).** Platform SSRF wrapper is
   not yet in the shared HTTPClient (`_platform-changes.md` §4). Adapter
   enforces:
   - `instance_url` must be `https://` (no http opt-in — HA's
     Nabu Casa relay and the recommended tunnels are all HTTPS).
   - Hostname deny-list: `localhost`, `ip6-localhost`, `ip6-loopback`,
     `metadata.google.internal`, `metadata.goog`.
   - Hostname re-resolution at request time defeats DNS rebinding.
   - IP deny-list: `127.0.0.0/8`, `169.254.0.0/16`, `0.0.0.0/8`, `::1/128`,
     `::/128`, `fc00::/7` (ULA), `fe80::/10` (link-local).
   - `allow_redirects=False` on every request so a 30x can't bounce us
     into the deny-list after the initial check.
3. **Resolver bindings.**
   - `entity_id` → `home_assistant.list_entities`
     (`$.entities[*].entity_id` / `$.entities[*].friendly_name`).
     `list_entities` is a server-side projection of `/api/states` —
     returns the entity id, friendly name, and domain only, with an
     optional `domain` filter.
   - Calendar `entity_id` → `home_assistant.list_calendars`
     (`$.calendars[*].entity_id` / `$.calendars[*].name`).
   - `domain` on `call_service` → `home_assistant.list_services`
     (`$.domains[*].domain`).
4. **Destructive ops carry `confirm: {type: boolean, enum: [true, false]}`.**
   Currently only `restart`. `set_state`, `call_service`, and `fire_event`
   are not platform-enforced as destructive because each can be benign or
   destructive depending on the target — the policy layer decides
   capability-level deny per agent. The adapter does enforce
   `confirm == true` strictly on `restart` (the only spec-mandated case).
5. **Path-segment validation.** `call_service.domain`, `call_service.service`,
   and `fire_event.event_type` are interpolated into the URL path; the
   adapter rejects values containing `/`, leading `.`, or whitespace.
6. **Restart cuts the connection.** A retryable `UPSTREAM_ERROR` raised
   inside the restart call is treated as benign — the response includes a
   `note` instead of bubbling up.
7. **Registry endpoints REST-only in v1.** `list_areas` / `list_devices`
   call `/api/config/area_registry/list` / `/api/config/device_registry/list`
   (HA 2024.4+). On 404 the adapter surfaces a `BAD_REQUEST` with an
   upgrade hint instead of a generic `NOT_FOUND`. The websocket fallback
   is deferred to a follow-up.
8. **Service body shape.** `call_service` accepts both `target + service_data`
   (newer HA) and inlined service data; the adapter merges `service_data`
   at the top level so older integrations keep working.
9. **No response scrubbing.** Walked the capability surface: HA does not
   echo LLATs, webhook secrets, or other credential material in any of
   the endpoints we expose. Entity state and configuration data is the
   product. Nothing to drop.
10. **History / logbook keep HA's array shape.** `get_history` returns
    `{series: [...]}` (array of arrays per entity) and `get_logbook`
    returns `{items: [...]}` — both wrap the upstream payload without
    flattening.

## Shared property builders

```python
def _entity_id_prop():
    return {
        "type": "string",
        "x-enum-from": "home_assistant.list_entities",
        "x-enum-value-path": "$.entities[*].entity_id",
        "x-enum-label-path": "$.entities[*].friendly_name",
    }


def _calendar_id_prop():
    return {
        "type": "string",
        "x-enum-from": "home_assistant.list_calendars",
        "x-enum-value-path": "$.calendars[*].entity_id",
        "x-enum-label-path": "$.calendars[*].name",
    }


def _confirm_prop(action: str):
    return {
        "type": "boolean",
        "enum": [True, False],
        "description": f"Must be true to {action}. Policy can pin to false.",
    }
```

## Per-capability target schemas

### Empty-parameter capabilities

```python
{"type": "object", "properties": {}}
```

Applies to: `api_status`, `get_config`, `list_states`, `list_services`,
`list_areas`, `list_devices`, `list_events`, `check_config`,
`reload_core_config`, `list_calendars`, `get_error_log`.

### `home_assistant.list_entities`

```python
{
    "type": "object",
    "properties": {
        "domain": {"type": "string"},
    },
}
```

### `home_assistant.get_state`

```python
{
    "type": "object",
    "properties": {"entity_id": _entity_id_prop()},
    "required": ["entity_id"],
}
```

### `home_assistant.set_state`

```python
{
    "type": "object",
    "properties": {
        "entity_id": _entity_id_prop(),
        "state": {"type": "string"},
        "attributes": {"type": "object"},
    },
    "required": ["entity_id", "state"],
}
```

### `home_assistant.call_service`

```python
{
    "type": "object",
    "properties": {
        "domain": {
            "type": "string",
            "x-enum-from": "home_assistant.list_services",
            "x-enum-value-path": "$.domains[*].domain",
            "x-enum-label-path": "$.domains[*].domain",
        },
        "service": {"type": "string"},
        "target": {
            "type": "object",
            "properties": {
                "entity_id": {
                    "oneOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}},
                    ],
                },
                "device_id": {"type": "string"},
                "area_id": {"type": "string"},
            },
        },
        "service_data": {"type": "object"},
    },
    "required": ["domain", "service"],
}
```

### `home_assistant.get_history`

```python
{
    "type": "object",
    "properties": {
        "entity_ids": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
        },
        "start": {"type": "string", "format": "date-time"},
        "end": {"type": "string", "format": "date-time"},
        "minimal_response": {"type": "boolean", "default": True},
        "no_attributes": {"type": "boolean", "default": True},
    },
    "required": ["entity_ids", "start"],
}
```

### `home_assistant.get_logbook`

```python
{
    "type": "object",
    "properties": {
        "start": {"type": "string", "format": "date-time"},
        "end": {"type": "string", "format": "date-time"},
        "entity_id": _entity_id_prop(),
    },
    "required": ["start"],
}
```

### `home_assistant.fire_event`

```python
{
    "type": "object",
    "properties": {
        "event_type": {"type": "string"},
        "event_data": {"type": "object"},
    },
    "required": ["event_type"],
}
```

### `home_assistant.render_template`

```python
{
    "type": "object",
    "properties": {"template": {"type": "string"}},
    "required": ["template"],
}
```

### `home_assistant.restart`

```python
{
    "type": "object",
    "properties": {"confirm": _confirm_prop("restart Home Assistant")},
    "required": ["confirm"],
}
```

### `home_assistant.list_calendar_events`

```python
{
    "type": "object",
    "properties": {
        "entity_id": _calendar_id_prop(),
        "start": {"type": "string", "format": "date-time"},
        "end": {"type": "string", "format": "date-time"},
    },
    "required": ["entity_id", "start", "end"],
}
```

### Extended coverage capabilities

The schemas live in `capabilities.py`; the HTTP mapping is in
[`home_assistant.md`](../docs/home_assistant.md#extended-rest-and-service-coverage).
Shared builders added for them:

- `_config_entry_id_prop()` resolves from `list_config_entries`
  (`$.entries[*].entry_id` / `$.entries[*].title`).
- `_todo_list_prop()` resolves from `list_todo_lists`
  (`$.todo_lists[*].entity_id`).
- `_automation_config_id_prop()` / `_scene_config_id_prop()` resolve from
  `list_automations` / `list_scenes` (`$.*[*].id`).
- `_config_editor_caps(kind, ...)` emits `get_/save_/delete_{kind}_config`
  for automation, script and scene.
- `_flow_caps(kind, ...)` emits `start_/get_/submit_/abort_{kind}_flow`
  for config, options, sub-entry and repair flows.

Every id interpolated into a path (`entry_id`, `flow_id`, `device_id`,
`item_id`, `webhook_id`, config ids, notify `service`) goes through
`_path_id`, which runs `_safe_segment` and percent-encodes the value.

`get_diagnostics.device_id` has no resolver: `list_devices` calls a
registry path that is websocket-only upstream, so it cannot fill a
dropdown. `save_*_config` ids have no resolver either, so a new id can be
typed to create an entry.

## Validation checklist

- [x] All entity-id parameters resolver-bind to `list_entities` /
      `list_calendars`.
- [x] `call_service.domain` resolver-binds to `list_services`.
- [x] `restart` carries `confirm: {type: boolean, enum: [true, false]}`
      and adapter enforces `confirm is True`.
- [x] SSRF: https-only, deny-list of metadata + loopback, host
      re-resolution at request time, redirects disabled.
- [x] No response scrubbing needed (walked the surface — no credential
      echo).
- [x] Path-segment interpolation rejects `/`, leading `.`, whitespace
      in `domain`, `service`, `event_type`.
- [x] `pytest -x` clean.

## Known follow-ups

1. **Websocket fallback for registries.** `list_areas` /
   `list_devices` currently require HA 2024.4+. Older instances need
   a single-shot websocket call (auth → command → close). Deferred to
   v1.1; spec calls this out as the open question.
2. **Scenes and scripts.** Both work today through `call_service`
   (`scene.turn_on`, `script.turn_on`). Spec flags dedicated
   `run_scene` / `run_script` wrappers as a v1.1 UX win.
3. **Camera proxy.** `/api/camera_proxy/{entity_id}` returns binary
   image data; would need base64 encoding. Out of scope for v1 per
   spec.
4. **JWT preview.** Spec mentions decoding the LLAT to surface name /
   `iat` in the Connect modal preview. That's a frontend concern, not
   adapter scope.
5. **Self-signed TLS opt-in.** Spec calls out an `allow_insecure_tls`
   field for operators using self-signed certs. Not exposed in v1;
   the LAN-tunnel path (Nabu Casa, Cloudflare Tunnel) gives operators
   a valid-cert option.
6. **Webhook lifecycle.** HA exposes a webhook integration but we do
   not surface a `register_webhook` capability — platform webhook
   auto-refresh is not yet landed (`_platform-changes.md` §5) so
   shipping webhook capabilities now would just leak expired
   registrations.
