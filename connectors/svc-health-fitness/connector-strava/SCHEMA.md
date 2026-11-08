# Strava Connector — Target Schema Spec

Target `parameter_schema` for every Strava capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/strava.md`](../docs/agent-permissioning/strava.md)
- Provider docs: <https://developers.strava.com/docs/reference/>

## Design decisions (settled)

1. **All resources are athlete-scoped.** The OAuth token identifies the
   authenticated athlete; the API exposes their activities, starred segments,
   routes, and clubs. Cross-athlete reads exist only for segments (public) and
   clubs (membership). There is no top-level "workspace" hinge — every grant is
   already pinned to one athlete by the token itself.
2. **`athlete_id` resolver-binds to `strava.get_athlete`** for `list_routes`.
   The authenticated athlete's ID is always available from the token; the
   binding makes that automatic.
3. **`activity_id` is runtime.** No resolver binding — comes from
   `list_activities`.
4. **`segment_id` is runtime.** Operator-pasted or from `list_segments`. No
   `x-enum-from` binding (segments are global; the starred list is a
   restrictive subset, not the full enum).
5. **`gear_id` is runtime.** It comes from the `bikes` / `shoes` arrays on
   `get_athlete`; `get_gear` reads one item. No `x-enum-from` because the IDs
   live in two arrays.
6. **`sport_type` is free-string with an inline enum hint.** Strava maintains a
   long list of sport types; we don't replicate it in the schema.
7. **`before` / `after` carry `type: integer`** (epoch seconds, per Strava).
8. **`per_page` clamped 1-200** (Strava's API max). `page` is unbounded
   (1-indexed).
9. **`club_id` resolver-binds to `strava.list_clubs`.**
10. **`route_id`, `effort_id`, `upload_id` are runtime.** `list_routes` needs an
    `athlete_id` the consumers do not carry, so `route_id` is not bound.
11. **Stream `keys` is an enum array** defaulting to every type the resource
    supports. `key_by_type=true` is always sent.
12. **Path IDs are validated** as `[A-Za-z0-9_-]{1,64}` and URL-quoted.

## Per-capability target schemas

### `strava.get_athlete`

```python
{
    "type": "object",
    "properties": {},
}
```

Source for the `athlete_id` resolver binding.

---

### `strava.list_activities`

```python
{
    "type": "object",
    "properties": {
        "before": {"type": "integer", "description": "Epoch seconds"},
        "after": {"type": "integer", "description": "Epoch seconds"},
        "page": {"type": "integer", "minimum": 1},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30},
    },
}
```

Source for `activity_id` (runtime — not bound).

---

### `strava.get_activity`

```python
{
    "type": "object",
    "properties": {
        "activity_id": {"type": "string", "description": "Runtime input"},
        "include_all_efforts": {"type": "boolean"},
    },
    "required": ["activity_id"],
}
```

---

### `strava.update_activity`

```python
{
    "type": "object",
    "properties": {
        "activity_id": {"type": "string", "description": "Runtime input"},
        "commute": {"type": "boolean"},
        "name": {"type": "string"},
        "description": {"type": "string"},
        "gear_id": {"type": "string"},
        "sport_type": {"type": "string"},
        "trainer": {"type": "boolean"},
        "hide_from_home": {"type": "boolean"},
        "tags": {"type": "object", "properties": {"WithPet": {"type": "boolean"}, ...}},
    },
    "required": ["activity_id"],
}
```

Adapter requires at least one mutable field at runtime.

---

### `strava.list_segments`

```python
{
    "type": "object",
    "properties": {
        "page": {"type": "integer", "minimum": 1},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30},
    },
}
```

---

### `strava.get_segment`

```python
{
    "type": "object",
    "properties": {
        "segment_id": {"type": "string", "description": "Runtime input"},
    },
    "required": ["segment_id"],
}
```

---

### `strava.list_routes`

```python
{
    "type": "object",
    "properties": {
        "athlete_id": _athlete_id_prop(),
        "page": {"type": "integer", "minimum": 1},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30},
    },
    "required": ["athlete_id"],
}
```

---

### `strava.list_clubs`

```python
{
    "type": "object",
    "properties": {
        "page": {"type": "integer", "minimum": 1},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30},
    },
}
```

---

### Additional capabilities

| Capability | Required params | Optional params |
|---|---|---|
| `strava.get_athlete_stats` | `athlete_id` (bound to `get_athlete`) | |
| `strava.get_athlete_zones` | | |
| `strava.update_athlete` | `weight` (number > 0) | |
| `strava.create_activity` | `name`, `sport_type`, `start_date_local`, `elapsed_time` | `description`, `distance`, `trainer`, `commute`, `tags` |
| `strava.list_activity_comments` | `activity_id` | `page_size`, `after_cursor` |
| `strava.list_activity_kudoers` | `activity_id` | `page`, `per_page` |
| `strava.list_activity_laps` | `activity_id` | |
| `strava.get_activity_zones` | `activity_id` | |
| `strava.get_activity_streams` | `activity_id` | `keys` |
| `strava.get_club` | `club_id` (bound to `list_clubs`) | |
| `strava.get_gear` | `gear_id` | |
| `strava.get_route` | `route_id` | |
| `strava.get_route_streams` | `route_id` | |
| `strava.list_segment_efforts` | `segment_id` | `start_date_local`, `end_date_local`, `per_page` |
| `strava.get_segment_effort` | `effort_id` | |
| `strava.get_segment_effort_streams` | `effort_id` | `keys` |
| `strava.explore_segments` | `bounds` (4 numbers) | `activity_type`, `min_cat`, `max_cat` |
| `strava.star_segment` | `segment_id`, `starred` | |
| `strava.get_segment_streams` | `segment_id` | `keys` (distance, latlng, altitude) |
| `strava.get_upload` | `upload_id` | |

See `capabilities.py` for the full schemas and descriptions.

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] No runtime-only `activity_id` / `segment_id` carries `x-enum-from`.
- [ ] `before`, `after` are `integer` (epoch seconds), not `string`.
- [ ] `per_page` is bounded 1-200; `page` minimum 1.
- [ ] `pytest -x` clean.

## Not covered

1. **`upload_activity`**: multipart FIT / TCX / GPX upload; not representable in
   the JSON contract.
2. **Route GPX / TCX export**: XML file downloads.
3. **Webhook subscription**: uses app client credentials, not the athlete token.
