# Fitbit Connector Spec

**Provider ID:** `fitbit`
**Category:** `CategoryOther`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

> **Sunset:** Google ended support for the legacy Fitbit Web API on 2026-09-30 and
> turns it off on 2026-10-30 (Google's migration guide says 2026-11-02). After that
> every capability here fails. The successor is the Google Health API
> (`health.googleapis.com`, Google OAuth). Existing Fitbit tokens do not carry over,
> so it needs its own provider config and connector. Do not add legacy endpoints.

## Summary
Read the user's Fitbit profile, daily activity summaries, exercise logs, sleep logs (with stages), intraday heart-rate streams, steps time-series, body-weight log, and paired devices. Single mutation: write a water-intake entry to the food diary. Scope is the permissioning hinge — each capability declares the narrowest Fitbit OAuth scope that gates it.

## Provider config

```go
"fitbit": {
    ID:              "fitbit",
    DisplayName:     "Fitbit",
    Description:     "Read profile, activity, sleep, heart rate, and weight data from Fitbit",
    Category:        CategoryOther,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://www.fitbit.com/oauth2/authorize",
    TokenURL:        "https://api.fitbit.com/oauth2/token",
    ClientIDEnv:     "FITBIT_CLIENT_ID",
    ClientSecretEnv: "FITBIT_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Register an application at https://dev.fitbit.com/apps/new. Choose **Server** application type and **Read & Write** access (Read-only is fine if `nutrition` scope isn't used).
2. Set the OAuth 2.0 redirect URI to `https://<constellation-host>/v1/integrations/fitbit/connect/callback`.
3. Populate `FITBIT_CLIENT_ID` and `FITBIT_CLIENT_SECRET`.
4. Fitbit uses PKCE-capable Authorization Code grant. Scopes are space-delimited; tokens last 8 hours and refresh tokens are single-use (consumed on refresh — backend must persist the rotated refresh_token).
5. Intraday heart-rate data for the app owner's own account is available to **Personal** app types without a request. Client/Server apps reading other users' intraday data must apply through Fitbit's intraday access form.

## Capabilities

Base URL: `https://api.fitbit.com/1/user/-`; sleep endpoints use `https://api.fitbit.com/1.2/user/-` (v1.2 is the only documented sleep version and returns stages). The `-` placeholder always refers to the token's authenticated user; the connector never accepts a `user_id` parameter). Date parameters are `YYYY-MM-DD` strings or the sentinel `"today"`.

### `fitbit.get_profile`
- **Description:** The authenticated user's Fitbit profile (name, age, height, locale, encoded user ID).
- **HTTP:** `GET /profile.json`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["profile"]`
- **Returns:** `{ user: {encodedId, displayName, fullName, age, height, weight, locale, timezone, ...} }`

### `fitbit.get_daily_activity_summary`
- **Description:** Activity summary (steps, distance, calories, floors, active minutes, sedentary minutes) plus the day's logged activities and goals.
- **HTTP:** `GET /activities/date/{date}.json`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"date": {"type": "string", "format": "date", "description": "YYYY-MM-DD or 'today'"}}, "required": ["date"]}
  ```
- **Required scopes:** `["activity"]`
- **Returns:** `{ summary, goals, activities: [...] }`

### `fitbit.list_activity_logs`
- **Description:** Recorded exercise/activity logs in a date range. At least one of `before_date` / `after_date` is required; sort defaults to `desc` with `before_date`, `asc` with `after_date`.
- **HTTP:** `GET /activities/list.json?beforeDate=...&afterDate=...&sort=...&limit=...&offset=0`. With `cursor`, the query comes from that `pagination.next`/`previous` URL instead (path must match; only `beforeDate`, `afterDate`, `sort`, `limit`, `offset` keys accepted).
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "before_date": {"type": "string", "format": "date", "description": "Use with sort=desc"},
      "after_date": {"type": "string", "format": "date", "description": "Use with sort=asc"},
      "sort": {"type": "string", "enum": ["asc", "desc"]},
      "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
      "offset": {"type": "integer", "enum": [0], "default": 0},
      "cursor": {"type": "string", "description": "pagination.next or previous URL"}
    }
  }
  ```
- **Required scopes:** `["activity"]`
- **Returns:** `{ activities: [...], pagination: {next, previous, ...} }`

### `fitbit.get_sleep_log`
- **Description:** Sleep log(s) for a single date, including stages, efficiency, and summary aggregates.
- **HTTP:** `GET https://api.fitbit.com/1.2/user/-/sleep/date/{date}.json`
- **Parameter schema:** `{"type": "object", "properties": {"date": {"type": "string", "format": "date"}}, "required": ["date"]}`
- **Required scopes:** `["sleep"]`
- **Returns:** `{ sleep: [...], summary }`

### `fitbit.list_sleep_logs`
- **Description:** Sleep logs in a date range. Same pagination shape as `list_activity_logs`.
- **HTTP:** `GET https://api.fitbit.com/1.2/user/-/sleep/list.json?beforeDate=...&afterDate=...&sort=...&limit=...&offset=0` (or the `cursor` query)
- **Parameter schema:** same as `list_activity_logs`.
- **Required scopes:** `["sleep"]`
- **Returns:** `{ sleep: [...], pagination }`

### `fitbit.get_heart_rate_intraday`
- **Description:** Intraday heart-rate time-series for a single date.
- **HTTP:** `GET /activities/heart/date/{date}/1d/{detail_level}.json`, or `.../1d/{detail_level}/time/{start_time}/{end_time}.json` when a window is given. `start_time` and `end_time` must be given together as `HH:mm`.
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "date": {"type": "string", "format": "date"},
      "detail_level": {"type": "string", "enum": ["1sec", "1min", "5min", "15min"], "default": "1min"},
      "start_time": {"type": "string", "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$", "description": "HH:mm; requires end_time"},
      "end_time": {"type": "string", "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$", "description": "HH:mm; requires start_time"}
    },
    "required": ["date"]
  }
  ```
- **Required scopes:** `["heartrate"]`
- **Returns:** `{ activities_heart: [...], activities_heart_intraday: {dataset, datasetType, datasetInterval} }`

### `fitbit.get_steps_time_series`
- **Description:** Steps time-series between two dates (inclusive).
- **HTTP:** `GET /activities/steps/date/{base_date}/{end_date}.json`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_date": {"type": "string", "format": "date"}, "end_date": {"type": "string", "format": "date"}}, "required": ["base_date", "end_date"]}
  ```
- **Required scopes:** `["activity"]`
- **Returns:** `{ steps: [{dateTime, value}, ...] }`

### `fitbit.get_body_weight`
- **Description:** Body-weight log entries for a single date.
- **HTTP:** `GET /body/log/weight/date/{date}.json`
- **Parameter schema:** `{"type": "object", "properties": {"date": {"type": "string", "format": "date"}}, "required": ["date"]}`
- **Required scopes:** `["weight"]`
- **Returns:** `{ weight: [{logId, weight, bmi, date, time, source}] }`

### `fitbit.log_water` (write)
- **Description:** Log a water-intake entry to the user's food diary. The only mutation in this connector.
- **HTTP:** `POST /foods/log/water.json?date=...&amount=...&unit=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "date": {"type": "string", "format": "date"},
      "amount": {"type": "number", "exclusiveMinimum": 0},
      "unit": {"type": "string", "enum": ["ml", "fl oz", "cup"], "default": "ml"}
    },
    "required": ["date", "amount"]
  }
  ```
- **Required scopes:** `["nutrition"]`
- **Returns:** `{ water_log: {logId, amount, date} }`

### `fitbit.get_lifetime_stats`
- **Description:** Lifetime + best-day totals across activity (steps, distance, floors) and tracker-only counterparts.
- **HTTP:** `GET /activities.json`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["activity"]`
- **Returns:** `{ best: {total, tracker}, lifetime: {total, tracker} }` — each leaf has `steps, distance, floors, activeScore` plus `date` for best-day fields.

### `fitbit.get_heart_rate_time_series`
- **Description:** Resting heart rate and zone-minute time-series across a date range (no intraday detail; sibling to `get_heart_rate_intraday`).
- **HTTP:** `GET /activities/heart/date/{base_date}/{end_date}.json`
- **Parameter schema:** `{"type": "object", "properties": {"base_date": {"type": "string", "format": "date"}, "end_date": {"type": "string", "format": "date"}}, "required": ["base_date", "end_date"]}`
- **Required scopes:** `["heartrate"]`
- **Returns:** `{ activities_heart: [{dateTime, value: {customHeartRateZones, heartRateZones, restingHeartRate}}] }`

### `fitbit.list_devices`
- **Description:** Devices (trackers, scales) paired to the authenticated user.
- **HTTP:** `GET /devices.json` (returns a top-level JSON array; adapter wraps as `{devices: [...]}`)
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["settings"]`
- **Returns:** `{ devices: [{id, deviceVersion, batteryLevel, lastSyncTime, type, mac}] }`

## Scope options

Fitbit uses fine-grained OAuth scopes; each capability declares the **minimum** scope it needs. Default-on scopes are the read-only bundle; `nutrition` (the only write) is default-off.

| Scope | Default | Capabilities |
|---|---|---|
| `profile` | on | `get_profile` |
| `activity` | on | `get_daily_activity_summary`, `list_activity_logs`, `get_steps_time_series`, `get_lifetime_stats` |
| `sleep` | on | `get_sleep_log`, `list_sleep_logs` |
| `heartrate` | off | `get_heart_rate_intraday` (other users' intraday data needs Fitbit approval; Personal apps get own data), `get_heart_rate_time_series` |
| `weight` | off | `get_body_weight` |
| `settings` | off | `list_devices` |
| `nutrition` | off | `log_water` (only mutation) |

Additional Fitbit scopes not currently mapped to capabilities but available on the platform: `oxygen_saturation`, `respiratory_rate`, `temperature`, `cardio_fitness`, `electrocardiogram`, `location`, `social`. See "Open questions".

## Verify method

**Probe:** `fitbit.get_profile` (`GET https://api.fitbit.com/1/user/-/profile.json`). Exposed as a tool capability and reused as the verify hook — the `-` user ID resolves to the token holder, so no parameter is needed.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (Fitbit access tokens are 8h-lived).

**Status mapping:**
- 200 → `verified=true` (response carries the encoded user ID — cache for downstream identity correlation).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (`profile` scope downgraded — Fitbit lets users selectively revoke scopes).
- 429 → `RATE_LIMITED` (transient; Fitbit returns `Retry-After` and enforces a strict 150 req/h cap).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `get_profile` is parameterless and works as the verify hook directly. No new capability needed.

## Provider notes

- **Rate limit: 150 requests/hour per user per app.** Burst-friendly but applies per `user_id`+`client_id`. The `Fitbit-Rate-Limit-*` response headers expose remaining/reset; adapter should surface 429 verbatim.
- **Tokens last 8 hours; refresh tokens are single-use.** The token endpoint returns a new `refresh_token` on every refresh — the backend must atomically persist the rotated refresh_token or risk losing access. Treat the previous refresh_token as immediately invalid after a successful refresh.
- **`-` user path is mandatory.** The connector never accepts a `user_id`. Cross-user reads (against another Fitbit user's data) are not supported and not exposed.
- **Intraday access.** Personal apps read the owner's own intraday data without a request. Client/Server apps reading other users' intraday data need Fitbit's approval.
- **Date sentinel `"today"`** is accepted by Fitbit on every date-bearing endpoint and is validated through (no shape check). Useful for "current day" agents.
- **Pagination via `cursor`.** Fitbit only accepts a caller-chosen `offset=0`; later pages come from the `pagination.next` / `previous` links. Pass that URL back as `cursor`. The adapter checks it points at the same endpoint and only forwards known query keys.
- **`log_water` returns 201 with the created log.** Adapter wraps as `{water_log: ...}`.
- **`/devices.json` is a bare JSON array** at the top level (no wrapping object) — handled by the adapter.

## Roadmap

- **Move to the Google Health API.** The legacy Web API is turned off (see the sunset note). SpO2, breathing rate, HRV, cardio fitness, skin temperature, Active Zone Minutes, activity time series and food/water log reads belong in that connector, not here.
