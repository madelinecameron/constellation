# Fitbit Connector — Target Schema Spec

Target `parameter_schema` for every Fitbit capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Provider docs: <https://dev.fitbit.com/build/reference/web-api/>
- Audit findings: [`../docs/agent-permissioning/fitbit.md`](../docs/agent-permissioning/fitbit.md)

## Design decisions (settled)

1. **Scope is the permissioning hinge.** Fitbit OAuth2 scopes are fine-grained
   (`profile`, `activity`, `sleep`, `heartrate`, `weight`, `nutrition`,
   `settings`, `oxygen_saturation`, `respiratory_rate`, `temperature`,
   `cardio_fitness`, `electrocardiogram`, `location`, `social`). Each
   capability declares the **minimum** scope it needs in `required_scopes`.
2. **Base path uses `-` for the current user.** The connector never accepts a
   `user_id` parameter; tokens are user-scoped.
3. **Date parameters are `YYYY-MM-DD` strings** (or the sentinel `"today"`).
   The adapter validates shape before hitting the API.
4. **No resolver bindings.** Fitbit's data model is flat per user (no nested
   workspace/project/board IDs to allowlist). Permissioning hinges on scope +
   date-range caps at the policy layer, not enum bindings.
5. **`detail_level` for intraday endpoints is enum-restricted.** Personal
   apps read their own intraday data; other users' data needs Fitbit approval.
6. **`log_water` is the only mutation.** Defaulted off in `scope_options`.
7. **Time-range params (`before_date`/`after_date`) are the read-surface for
   historical leakage.** Listed in permissioning doc with policy-layer cap
   recommendation.
8. **`limit` clamped 1-100** (Fitbit's API max for list endpoints).

## Per-capability target schemas

### `fitbit.get_profile`

No parameters. Scope: `profile`.

### `fitbit.get_daily_activity_summary`

```python
{"type": "object", "properties": {"date": _DATE_PROP}, "required": ["date"]}
```

Scope: `activity`.

### `fitbit.list_activity_logs`

First page via `before_date`/`after_date` + `sort` + `limit` (`offset` is
pinned to 0). Later pages via `cursor`, the `pagination.next`/`previous` URL.
Adapter requires `cursor` or at least one of `before_date`/`after_date`.
Scope: `activity`.

### `fitbit.get_sleep_log`

Same shape as the daily activity summary, scope `sleep`. Calls API v1.2.

### `fitbit.list_sleep_logs`

Same pagination shape as `list_activity_logs`, scope `sleep`. Calls API v1.2.

### `fitbit.get_heart_rate_intraday`

```python
{
    "type": "object",
    "properties": {
        "date": _DATE_PROP,
        "detail_level": {"enum": ["1sec", "1min", "5min", "15min"]},
        "start_time": {"type": "string", "pattern": "HH:mm"},
        "end_time": {"type": "string", "pattern": "HH:mm"},
    },
    "required": ["date"],
}
```

Scope: `heartrate`. `start_time`/`end_time` go together and become the
`/time/{start}/{end}` path segments.

### `fitbit.get_steps_time_series`

`base_date` + `end_date` (both required). Scope: `activity`.

### `fitbit.get_body_weight`

`date` only. Scope: `weight`.

### `fitbit.log_water` (write)

```python
{
    "type": "object",
    "properties": {
        "date": _DATE_PROP,
        "amount": {"type": "number", "exclusiveMinimum": 0},
        "unit": {"enum": ["ml", "fl oz", "cup"]},
    },
    "required": ["date", "amount"],
}
```

Scope: `nutrition`. Only mutation in the connector; default-deny at scope option.

### `fitbit.list_devices`

No parameters. Scope: `settings`. Returns a JSON array at the top level —
adapter wraps as `{"devices": [...]}`.

## Validation checklist

- [ ] Every capability declares exactly one minimum scope in `required_scopes`.
- [ ] No `$param:` references (no resolver bindings exist).
- [ ] All date params carry `format: date`.
- [ ] `log_water` defaulted off in `scope_options`.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **`fitbit.subscribe`** — Fitbit Subscription API for webhooks (activity /
   sleep / body / userRevokedAccess streams). Adds inbound HMAC verification.
2. **`fitbit.list_food_logs` + `fitbit.log_food`** — full nutrition surface.
3. **`fitbit.get_spo2_intraday`** — `oxygen_saturation` scope.
4. **`fitbit.get_breathing_rate`** — `respiratory_rate` scope.
5. **`fitbit.get_hrv`** — `heartrate` scope, separate endpoint.
6. **`fitbit.get_cardio_score`** — `cardio_fitness` scope (VO2max).
