# RescueTime Connector — Target Schema Spec

Target `parameter_schema` for every RescueTime capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`../docs/rescuetime.md`](../docs/rescuetime.md)
- Provider docs: <https://www.rescuetime.com/anapi/manage>

## Design decisions (settled)

1. **Auth credentials shape:** `{"api_key": "<key>"}`. The adapter injects
   `key=<api_key>&format=json` as query parameters on every request. The API
   does not honor `Authorization` headers; embedding the key in the path
   is forbidden so URL-logging middleware never sees the credential in the
   route itself.
2. **`format=json` is mandatory.** The default response format is XML which
   the SDK does not parse — the adapter sets `format=json` unconditionally.
3. **`/data` reshape.** Upstream returns `{row_headers: [...], rows: [[...], ...]}`.
   The adapter pairs each row's columns to its header and returns
   `{rows: [{<header>: <value>}, ...]}`. The original `row_headers` are
   preserved on the response so callers that want positional access still
   have it.
4. **No identity endpoint.** RescueTime has no `/me`. We do not expose a
   `get_me` capability. Connect-time display name capture is an open
   question on the spec.
5. **No webhooks.** RescueTime is polling-only. No webhook lifecycle to
   manage; the `_platform-changes.md` "webhook auto-refresh" gap does not
   apply to this connector.
6. **Key type (Data Access vs Full Access).** No API surface to detect the
   key type at connect time. Write endpoints (`create_highlight`,
   `log_offline_time`, `start_focustime`, `end_focustime`) will return 403
   with a Data Access key. The shared HTTPClient maps 403 → `INVALID_TOKEN`.
   The spec describes virtual `rescuetime:data` / `rescuetime:full` scope
   options for documentation; until the platform exposes those on
   FlowAPIKey, `scope_options` stays empty (matches toggl, airtable).
7. **Destructive writes.** Every write is marked `destructive: True`, so
   the SDK asks the agent to confirm with the user first. Each description
   ends with the reason. `create_highlight` and `log_offline_time` add
   entries the public API cannot delete. `start_focustime` blocks
   distracting sites for up to 8h. `end_focustime` cancels a running
   session. None takes a `confirm` parameter.
8. **`created_with` / `source`.** Highlight posts default `source` to
   `"clawband"` so the entry is attributed in the RescueTime UI. Callers
   may override.
9. **Date / time semantics.** All `restrict_begin` / `restrict_end` and
   `begin` / `end` are interpreted in the user's RescueTime account
   timezone (server-side). The connector passes ISO date strings through
   without conversion — agents that need to compare to wall-clock time
   must surface the timezone separately.
10. **`duration` validation.** `start_focustime` accepts only the documented
    enum (-1 for end-of-day, then 15/30/45/.../480 minutes). Adapter
    rejects other integers at `BAD_REQUEST` before calling upstream.

## Shared property builders

```python
_DATE_PROP = {
    "type": "string",
    "format": "date",
    "description": "ISO 8601 date (YYYY-MM-DD); server timezone",
}
_DATETIME_PROP = {
    "type": "string",
    "format": "date-time",
    "description": "ISO 8601 date-time; server timezone",
}
_OFFLINE_TIME_PROP = {
    "type": "string",
    "pattern": "^\\d{4}-\\d{2}-\\d{2}[T ]\\d{2}:\\d{2}",
    "description": "Local time in your RescueTime timezone as YYYY-MM-DD HH:MM:SS. Offsets are ignored.",
}
_PERSPECTIVE_RANK_INTERVAL = {
    "type": "string",
    "enum": ["rank", "interval"],
    "default": "rank",
}
_RESOLUTION_PROP = {
    "type": "string",
    "enum": ["month", "week", "day", "hour", "minute"],
}
```

## Per-capability target schemas

### `rescuetime.get_summary`

```python
{"type": "object", "properties": {}}
```

Last 14 days, no parameters.

### `rescuetime.list_activities`

Raw passthrough of RescueTime's `/data`. Carries all `restrict_*` knobs
plus `perspective` and `resolution_time`. Agent-friendly typed wrappers
follow.

### `rescuetime.get_productivity_breakdown` / `get_categories_breakdown` / `get_activities_breakdown`

```python
{
    "type": "object",
    "properties": {
        "begin": _DATE_PROP,
        "end": _DATE_PROP,
        "perspective": _PERSPECTIVE_RANK_INTERVAL,
        # activities only:
        "restrict_thing": {"type": "string"},
    },
}
```

Adapter sets `restrict_kind` based on the capability.

### `rescuetime.get_document_breakdown`

```python
{
    "type": "object",
    "properties": {
        "begin": _DATE_PROP,
        "end": _DATE_PROP,
        "restrict_thing": {"type": "string"},
        "restrict_thingy": {"type": "string"},
    },
}
```

### `rescuetime.get_efficiency`

```python
{
    "type": "object",
    "properties": {
        "begin": _DATE_PROP,
        "end": _DATE_PROP,
        "resolution_time": {"type": "string", "enum": ["hour", "day", "week", "month"]},
    },
}
```

### `rescuetime.get_overview_breakdown`

```python
{
    "type": "object",
    "properties": {
        "begin": _DATE_PROP,
        "end": _DATE_PROP,
        "perspective": _PERSPECTIVE_RANK_INTERVAL,
        "resolution_time": _RESOLUTION_PROP,
        "restrict_thing": {"type": "string"},
    },
}
```

### `rescuetime.list_alerts`

```python
{
    "type": "object",
    "properties": {
        "alert_id": {
            "type": "integer",
            "x-enum-from": "rescuetime.list_alert_definitions",
            "x-enum-value-path": "$.alerts[*].id",
            "x-enum-label-path": "$.alerts[*].description",
        },
    },
}
```

### `rescuetime.list_alert_definitions`

```python
{"type": "object", "properties": {"alert_id": {"type": "integer"}}}
```

### `rescuetime.list_highlights` / `list_focustime_sessions` / `list_focustime_started` / `list_focustime_ended`

```python
{"type": "object", "properties": {}}
```

### `rescuetime.create_highlight`

```python
{
    "type": "object",
    "properties": {
        "description": {"type": "string", "maxLength": 255},
        "date": {"type": "string", "format": "date"},
        "source": {"type": "string"},
    },
    "required": ["description"],
}
```

### `rescuetime.list_offline_time` (deprecated)

`/offline_time_feed` is not in the API reference. A 404 is surfaced as
`NOT_FOUND` pointing at `list_activities` with `restrict_source_type=offline`.

```python
{
    "type": "object",
    "properties": {
        "start_time": _DATETIME_PROP,
        "end_time": _DATETIME_PROP,
    },
}
```

### `rescuetime.log_offline_time`

```python
{
    "type": "object",
    "properties": {
        "start_time": _OFFLINE_TIME_PROP,
        "end_time": _OFFLINE_TIME_PROP,
        "activity_name": {"type": "string"},
        "activity_details": {"type": "string"},
        "duration": {"type": "integer", "minimum": 1, "maximum": 240},
    },
    "required": ["start_time", "activity_name"],
}
```

The adapter rewrites `start_time` / `end_time` to `YYYY-MM-DD HH:MM:SS`
before sending, since that is the only string form `/offline_time_post`
accepts. ISO input such as `2026-05-29T09:00:00Z` is accepted; the offset
is dropped because upstream reads the value in the account timezone.

### `rescuetime.start_focustime`

```python
{
    "type": "object",
    "properties": {
        "duration": {
            "type": "integer",
            "enum": [
                -1,
                15,
                30,
                45,
                60,
                75,
                90,
                105,
                120,
                150,
                180,
                240,
                300,
                360,
                420,
                480,
            ],
        },
    },
    "required": ["duration"],
}
```

### `rescuetime.end_focustime`

```python
{"type": "object", "properties": {}}
```

## Validation checklist

- [ ] No `$param:` references. The only enumerable ID is `alert_id`,
      bound via `x-enum-from` to `list_alert_definitions`.
- [ ] All date fields carry `format: date` or `format: date-time`.
- [ ] `duration` enum matches RescueTime's documented values exactly.
- [ ] `key` and `format` never appear in any `parameter_schema` — they
      come from credentials / adapter.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **Key-type detection.** No upstream API surface to detect Data Access
   vs Full Access. Users on Data Access keys see 403 on the four write
   endpoints. Surface as an `INVALID_TOKEN` with the upstream message; the
   product can later add a connect-time hint.
2. **Display name capture.** No `/me` endpoint. If a friendly handle is
   wanted in the UI, the Connect modal needs an optional name field
   (platform-side, not connector-side).
3. **FocusTime gating.** No way to check the plan before calling
   `start_focustime`. Lite-plan users see the upstream error at first
   invocation. The policy editor cannot know ahead of time.
4. **Soft rate limits.** Provider documents "soft" limits with no numeric
   ceiling. Empirically ~120 req/min before 429. The shared HTTPClient
   honors `Retry-After`; no per-connector rate-limiter needed.
5. **Virtual scope options.** Spec describes `rescuetime:data` /
   `rescuetime:full` as documentation-only scope labels. Wiring them as
   selectable `scope_options` would require platform support for
   pseudo-scopes on FlowAPIKey connectors — currently absent.
