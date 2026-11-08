# Fitbit — Agent Permissioning Field Catalog

- **Connector path:** `svc-health-fitness/connector-fitbit`
- **Provider docs reviewed:**
  - https://dev.fitbit.com/build/reference/web-api/
  - https://dev.fitbit.com/build/reference/web-api/authorization/
  - https://dev.fitbit.com/build/reference/web-api/activity/
  - https://dev.fitbit.com/build/reference/web-api/sleep/
  - https://dev.fitbit.com/build/reference/web-api/heartrate-timeseries/
  - https://dev.fitbit.com/build/reference/web-api/intraday/
  - https://dev.fitbit.com/build/reference/web-api/body/
  - https://dev.fitbit.com/build/reference/web-api/nutrition/
  - https://dev.fitbit.com/build/reference/web-api/devices/
- **Capabilities covered:** 10

## Summary

Fitbit's Web API is **per-user** (base path always uses `-` for the current
authenticated user, resolved from the bearer token) and uses **OAuth 2.0 with
PKCE**. There is no concept of workspaces / accounts to allowlist; the only
hinges are:

1. **OAuth scope strings** — fine-grained (`activity`, `cardio_fitness`,
   `electrocardiogram`, `heartrate`, `location`, `nutrition`, `oxygen_saturation`,
   `profile`, `respiratory_rate`, `settings`, `sleep`, `social`,
   `temperature`, `weight`). The connector declares the minimum required scope
   per capability; operators grant the narrowest set sufficient for the agent's
   job. **Each capability's `required_scopes` declaration IS the permissioning
   contract.**
2. **Date / date-range params** — every read can in principle pull arbitrary
   history. `before_date`/`after_date` on the list endpoints are the read
   surface for historical data leakage. Cap range size at the policy layer.
3. **Intraday detail-level** — `1sec` and `1min` heart-rate detail require
   **additional Fitbit access approval** beyond standard OAuth (Personal app
   type or partner agreement). Operators should default to `5min`/`15min` and
   only enable sub-minute when the use case justifies it AND Fitbit has granted
   the elevated access.
4. **`fitbit.log_water` is the only mutation** in this connector and the only
   capability requiring the `nutrition` scope. Default-deny at the scope-option
   layer.

## Capabilities

### `fitbit.get_profile` — Get the authenticated user's profile

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `(scope) profile` | Reveals name, DOB, height, locale, average daily steps. | scope grant |

---

### `fitbit.get_daily_activity_summary` — Daily steps/distance/calories

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `date` | Single day. Low historical-leak risk per call but unbounded in aggregate. | policy-layer day-window cap |
| `(scope) activity` | All step / exercise / floors data. | scope grant |

---

### `fitbit.list_activity_logs` — Recorded exercises in a date range

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `before_date` / `after_date` | **Historical read surface.** A single call can pull months of GPS-tagged exercise records. | policy-layer cap on (now - after_date) ≤ N days; same for before_date |
| `limit` | Bounded (1-100). | range |
| `(scope) activity` | Required. | scope grant |

---

### `fitbit.get_sleep_log` — Sleep for one date

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `date` | Single day. | policy-layer day-window cap |
| `(scope) sleep` | Sleep stages and timing. | scope grant |

---

### `fitbit.list_sleep_logs` — Sleep logs in a date range

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `before_date` / `after_date` | Same historical-leak risk as `list_activity_logs`. | policy-layer range cap |
| `limit` | Bounded (1-100). | range |
| `(scope) sleep` | Required. | scope grant |

---

### `fitbit.get_heart_rate_intraday` — Intraday HR for one date

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `date` | Single day. | policy-layer day-window cap |
| `detail_level` | `1sec`/`1min` require **Fitbit additional access approval**. Sub-minute HR is borderline-medical signal — much higher sensitivity than aggregates. | policy: deny `1sec` unless Fitbit access is granted; prefer `5min`/`15min` |
| `start_time` / `end_time` | Narrow the response — recommend operators set defaults to limit per-call extraction. | format hint `HH:mm` |
| `(scope) heartrate` | Required. | scope grant |

**Prerequisite:** Sub-minute intraday access from Fitbit (Personal app or
partner). Until granted, intraday calls at `1sec`/`1min` will return 403 from
the provider. Document this clearly in connector onboarding.

---

### `fitbit.get_steps_time_series` — Steps over a date range

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `base_date` / `end_date` | Bounded range. Fitbit caps to a year+ depending on resolution. | policy-layer range cap |
| `(scope) activity` | Required. | scope grant |

---

### `fitbit.get_body_weight` — Weight log for one date

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `date` | Single day. | policy-layer day-window cap |
| `(scope) weight` | Body composition (weight, BMI, fat %). Higher sensitivity than steps — treat as PHI-adjacent. | scope grant, default off |

---

### `fitbit.log_water` — Log water intake (write)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `date` | Which day to attribute to. | policy-layer "today only" cap recommended |
| `amount` | Numeric volume. | range (0 < amount ≤ reasonable upper bound, e.g. 5000 ml/day) |
| `unit` | Bounded enum (`ml` / `fl oz` / `cup`). | enum |
| `(scope) nutrition` | **The only write scope.** Granting it gives any nutrition-write capability the operator later adds. | scope grant, default off, capability-level allow only when needed |

**The only mutation in this connector.** Default-deny at the scope-option
layer. Recommend operators wrap with audit logging and rate-limit at the
policy layer.

---

### `fitbit.list_devices` — Paired devices for the user

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `(scope) settings` | Device metadata (model, last sync, battery). Low-sensitivity but reveals user's hardware. | scope grant |

## Cross-capability themes

- **Scope strings are the primary permissioning lever.** Each capability
  declares one minimum scope in `required_scopes`. Pair scope-option groupings
  with capability allowlists; deny `nutrition` and `heartrate` by default.
- **Time-range params (`before_date`/`after_date`) are the historical-leak
  surface.** They have no schema-level upper bound — Fitbit will happily
  return years of data if asked. Operators MUST cap range size at the policy
  layer (recommend ≤ 90 days per call for activity/sleep lists).
- **Intraday endpoints have a Fitbit-side gate.** Sub-minute heart-rate
  resolution requires either a Personal app type (single-user, dev only) or a
  signed partner agreement with Fitbit. Treat this as a prerequisite, not a
  scope.
- **No resolver bindings.** Per-user data model — no workspace/board/project
  IDs to allowlist. The connector cannot offer enum-bound dropdowns the way
  Asana / Monday do; permissioning is scope + capability + policy-layer range
  caps.
- **`log_water` sets the pattern for future nutrition writes.** When
  `log_food`, `log_weight`, or `log_activity` are added, they should reuse
  the same default-deny scope-option discipline and follow the same audit /
  rate-limit playbook.
