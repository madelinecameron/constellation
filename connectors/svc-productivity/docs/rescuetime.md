# RescueTime Connector Spec

**Provider ID:** `rescuetime`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** U=5 A=3 S=5 (M=13) — user time data; agent can reason about productivity
**Status:** Spec draft — 2026-05-29

## Summary
Read the user's RescueTime activity logs — by app, category, productivity bucket, time of day — and start/stop FocusTime sessions. Gives the agent a structured view of how the user actually spent their day, week, or month.

## Provider config

```go
"rescuetime": {
    ID:          "rescuetime",
    DisplayName: "RescueTime",
    Description: "Read your time-on-app data and start/stop FocusTime sessions",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "api_key",
            Label:    "API key",
            HelpText: "Generate at rescuetime.com/anapi/manage. Choose 'Full Access' for FocusTime control, or 'Data Access Only' for read-only analytics.",
            DocURL:   "https://www.rescuetime.com/anapi/manage",
            Secret:   true,
        },
    },
},
```

## Auth setup (operator notes)

No platform setup. User-generated keys at https://www.rescuetime.com/anapi/manage. The key is passed as a query parameter (`?key=...`) on every request — the API does not honor `Authorization` headers. The adapter MUST inject the key on every URL build; never log full URLs with the key intact.

OAuth2 exists for RescueTime but it's gated to specific partner apps (Premium accounts) and not generally usable. API key is the practical path.

## Capabilities

Base URL: `https://www.rescuetime.com/anapi`. All responses JSON (request `format=json`).

### `rescuetime.get_summary`
- **Description:** Daily productivity summary (one row per day with productivity score + time buckets).
- **HTTP:** `GET /daily_summary_feed`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** Array of last 14 days: `[{date, productivity_pulse, very_productive_percentage, productive_percentage, neutral_percentage, distracting_percentage, very_distracting_percentage, all_productive_percentage, all_distracting_percentage, total_hours, very_productive_hours, ...}]`

### `rescuetime.list_activities`
- **Description:** Activity rows for a time window, grouped by your chosen dimension.
- **HTTP:** `GET /data`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "perspective": {
        "type": "string",
        "enum": ["rank", "interval", "member"],
        "default": "rank",
        "description": "rank = grouped by app/category; interval = time series; member = per team member"
      },
      "resolution_time": {
        "type": "string",
        "enum": ["month", "week", "day", "hour", "minute"],
        "description": "Required when perspective=interval. 'minute' = 5-minute buckets."
      },
      "restrict_kind": {
        "type": "string",
        "enum": ["category", "activity", "productivity", "document", "overview", "efficiency"],
        "description": "Group results by app (activity), category, productivity bucket, doc/window title, or top-level overview"
      },
      "restrict_begin": {"type": "string", "format": "date", "description": "YYYY-MM-DD"},
      "restrict_end": {"type": "string", "format": "date"},
      "restrict_thing": {"type": "string", "description": "Filter to one activity, category, or document"},
      "restrict_thingy": {"type": "string", "description": "Sub-filter (e.g. doc title within an activity)"},
      "restrict_source_type": {"type": "string", "enum": ["computers", "mobile", "offline"]},
      "restrict_schedule_id": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ row_headers: [...], rows: [[...], ...], notes? }` — adapter SHOULD reshape into `{rows: [{<header_1>: ..., <header_2>: ...}]}` for ergonomics.

### `rescuetime.get_productivity_breakdown`
- **Description:** Time spent per productivity bucket (-2 very distracting → +2 very productive).
- **HTTP:** `GET /data?restrict_kind=productivity`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"begin": {"type": "string", "format": "date"}, "end": {"type": "string", "format": "date"}, "perspective": {"type": "string", "enum": ["rank", "interval"], "default": "rank"}, "resolution_time": {"type": "string", "enum": ["month", "week", "day", "hour", "minute"]}}}
  ```
- **Returns:** `{ rows: [{time_spent_seconds, number_of_people, productivity}] }`

### `rescuetime.get_categories_breakdown`
- **Description:** Time spent per category (Software Development, Communication, Entertainment, etc.).
- **HTTP:** `GET /data?restrict_kind=category`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"begin": {"type": "string", "format": "date"}, "end": {"type": "string", "format": "date"}, "perspective": {"type": "string", "enum": ["rank", "interval"], "default": "rank"}}}
  ```
- **Returns:** `{ rows: [{rank, time_spent_seconds, number_of_people, category, productivity}] }`

### `rescuetime.get_activities_breakdown`
- **Description:** Time spent per individual app or website.
- **HTTP:** `GET /data?restrict_kind=activity`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"begin": {"type": "string", "format": "date"}, "end": {"type": "string", "format": "date"}, "perspective": {"type": "string", "enum": ["rank", "interval"], "default": "rank"}, "restrict_thing": {"type": "string", "description": "Filter to one app, e.g. 'github.com'"}}}
  ```
- **Returns:** `{ rows: [{rank, time_spent_seconds, activity, category, productivity}] }`

### `rescuetime.get_overview_breakdown`
- **Description:** Time spent per top-level category group.
- **HTTP:** `GET /data?restrict_kind=overview`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"begin": {"type": "string", "format": "date"}, "end": {"type": "string", "format": "date"}, "perspective": {"type": "string", "enum": ["rank", "interval"], "default": "rank"}, "resolution_time": {"type": "string", "enum": ["month", "week", "day", "hour", "minute"]}, "restrict_thing": {"type": "string"}}}
  ```
- **Returns:** `{ rows: [{rank, time_spent_seconds, number_of_people, category}] }`

### `rescuetime.get_document_breakdown`
- **Description:** Time per window title / document / URL within an activity.
- **HTTP:** `GET /data?restrict_kind=document`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"begin": {"type": "string", "format": "date"}, "end": {"type": "string", "format": "date"}, "restrict_thing": {"type": "string", "description": "Activity to drill into (e.g. 'github.com')"}, "restrict_thingy": {"type": "string"}}}
  ```
- **Returns:** `{ rows: [...] }`

### `rescuetime.get_efficiency`
- **Description:** Hourly or daily efficiency score (RescueTime's normalized productivity over time).
- **HTTP:** `GET /data?restrict_kind=efficiency&perspective=interval` (upstream rejects efficiency with `rank`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"begin": {"type": "string", "format": "date"}, "end": {"type": "string", "format": "date"}, "resolution_time": {"type": "string", "enum": ["hour", "day", "week", "month"]}}}
  ```
- **Returns:** `{ rows: [{date, time_spent_seconds, efficiency_percentage}] }`

### `rescuetime.list_alerts`
- **Description:** User-configured alerts (e.g. "you've spent 2h on social media today").
- **HTTP:** `GET /alerts_feed?op=status` (triggered alerts, newest first)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"alert_id": {"type": "integer", "x-enum-from": "rescuetime.list_alert_definitions", "x-enum-value-path": "$.alerts[*].id", "x-enum-label-path": "$.alerts[*].description"}}}
  ```
- **Returns:** `{ alerts: [{id, alert_id, description, created_at}] }`. `id` is the trigger event; `alert_id` is the alert definition.
- The alerts feed is Premium only. Lite accounts always get an empty list.

### `rescuetime.list_alert_definitions`
- **Description:** Alerts the user has defined, with IDs.
- **HTTP:** `GET /alerts_feed?op=list`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"alert_id": {"type": "integer"}}}
  ```
- **Returns:** `{ alerts: [{id, description, amount}] }`. `amount` is the alert threshold in hours.
- Premium only. Lite accounts always get an empty list.

### `rescuetime.list_highlights`
- **Description:** User-added daily highlights (manual log entries).
- **HTTP:** `GET /highlights_feed`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ highlights: [{id, date, description, source, created_at}] }`

### `rescuetime.create_highlight`
- **Description:** Post a daily highlight (text log entry for the day).
- **HTTP:** `POST /highlights_post` (fields in the query string, no body; `date` is sent as `highlight_date`)
- **Destructive:** yes
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"description": {"type": "string", "maxLength": 255}, "date": {"type": "string", "format": "date", "description": "Defaults to today in UTC"}, "source": {"type": "string", "default": "constellation"}}, "required": ["description"]}
  ```
- When `date` is omitted the adapter sends today's UTC date, which can be the wrong day for the user's account timezone. Agents should pass the user's local date.
- **Returns:** `{ ok: true, highlight: {...} }`

### `rescuetime.list_offline_time` (deprecated)
- **Description:** Manually-logged offline time entries. Deprecated: the endpoint is not in the API reference and may return 404, which the adapter surfaces as `NOT_FOUND` naming the replacement. Use `rescuetime.list_activities` with `restrict_source_type=offline` for offline time totals.
- **HTTP:** `GET /offline_time_feed` (undocumented; `start_time` / `end_time` are passed through with no documented meaning)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"start_time": {"type": "string", "format": "date-time"}, "end_time": {"type": "string", "format": "date-time"}}}
  ```
- **Returns:** `{ offline_time: [{id, start_time, end_time, activity_name, activity_details}] }`

### `rescuetime.log_offline_time`
- **Description:** Log a block of offline activity (meeting, paper notes, etc.).
- **HTTP:** `POST /offline_time_post` (JSON body)
- **Destructive:** yes
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"start_time": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}[T ]\\d{2}:\\d{2}"}, "end_time": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}[T ]\\d{2}:\\d{2}"}, "duration": {"type": "integer", "minimum": 1, "maximum": 240}, "activity_name": {"type": "string"}, "activity_details": {"type": "string"}}, "required": ["start_time", "activity_name"]}
  ```
- Send either `end_time` or `duration`. Upstream caps a block at 4 hours and rejects future dates.
- Upstream accepts `start_time` / `end_time` only as `YYYY-MM-DD HH:MM:SS` in the account timezone. The adapter rewrites ISO input (`2026-05-29T09:00:00Z`) to that form and drops any offset.
- **Returns:** `{ ok: true }`

### `rescuetime.start_focustime`
- **Description:** Begin a FocusTime session (premium feature; blocks distracting sites for a duration).
- **HTTP:** `POST /start_focustime`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"duration": {"type": "integer", "enum": [-1, 15, 30, 45, 60, 75, 90, 105, 120, 150, 180, 240, 300, 360, 420, 480], "description": "Minutes. -1 = until end of day."}}, "required": ["duration"]}
  ```
- **Returns:** `{ ok: true, started_at, expires_at }`

### `rescuetime.end_focustime`
- **Description:** End the currently running FocusTime session.
- **HTTP:** `POST /end_focustime`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ ok: true }`

### `rescuetime.list_focustime_sessions`
- **Description:** History of FocusTime sessions.
- **HTTP:** `GET /focustime_started_feed` + `/focustime_ended_feed` (adapter merges).
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ sessions: [{started_at, ended_at, duration_minutes}] }`

### `rescuetime.list_focustime_started` / `rescuetime.list_focustime_ended`
- **Description:** Raw FocusTime start or end events, without the pairing done by `list_focustime_sessions`.
- **HTTP:** `GET /focustime_started_feed` / `GET /focustime_ended_feed`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ events: [...] }`

## Scope options (OAuth only)

N/A — `FlowAPIKey`. The "Data Access" vs "Full Access" key type is set when the user creates the key, not per-request.

For the proto `ScopeOption` declaration we map to virtual scopes that reflect the key type the user picked:

| Scope | Label | Enables |
|---|---|---|
| `rescuetime:data` | Read time data (key type: Data Access) | all read endpoints |
| `rescuetime:full` | Read + control FocusTime (key type: Full Access) | adds `start_focustime`, `end_focustime`, `create_highlight`, `log_offline_time` |

## Coverage

Every endpoint in the RescueTime API reference (https://www.rescuetime.com/apidoc) reachable with an API key is covered. Excluded:

| Endpoint | Reason |
|---|---|
| `/api/oauth/*` (data, overview_data, category_data, productivity_data, feeds, posts) | OAuth2 mirrors of the `/anapi/*` endpoints; need a partner client ID this connector does not hold |
| `perspective=member` on `/data` | Team-only perspective, no longer documented |

`rescuetime.list_offline_time` calls `GET /offline_time_feed`, which is not in the current API reference. It is deprecated rather than removed so existing grants keep resolving, and its description tells agents to use `rescuetime.list_activities` with `restrict_source_type=offline` instead.

The connector cannot tell from the key alone which type was issued; surface as a runtime check (writes return 403 with `INSUFFICIENT_PERMISSION` when called with a Data Access key).

## Verify method

**Probe:** `rescuetime.get_summary` (`GET https://www.rescuetime.com/anapi/daily_summary_feed?key=<token>&format=json`). One read-only call with no params. RescueTime has no `/me` endpoint, so the daily summary is the cheapest auth probe. No other capability is tried if it fails.

**Credentials exercised:** the stored API key as the URL query param `key=<token>` (RescueTime's auth model — no headers; the adapter MUST add `format=json` too, or the response is XML).

**Status mapping:**
- 200 with a JSON array → `verified=true`.
- 200 with HTML / error message → `UPSTREAM_ERROR`, `verified=false` (RescueTime sometimes returns an HTML error page with 200 on bad keys; the body fails to parse as JSON).
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **API key in query string.** RescueTime's API is `key=<APIKEY>` as a URL parameter — no headers. The adapter must:
  1. Add `key=<token>` to every URL.
  2. Add `format=json` (default is XML — silent footgun).
  3. NEVER log full URLs (redact `key=` query param in any logging middleware).
- **Time fields are server-local.** All `restrict_begin` / `restrict_end` dates are in the user's RescueTime account timezone. The adapter SHOULD pass through; agents that need to compare to clock time must read `user.timezone` from a metadata call.
- **No identity endpoint.** There is no `/me`. The adapter cannot tell the user's name from the key. If identity is needed, prompt at connect time (or fall back to "RescueTime user").
- **Rate limits:** documented as "soft" — no concrete number. Empirically ~120 req/min before 429. Honor `Retry-After`.
- **Result shape oddity.** `/data` returns `row_headers` (array of column names) and `rows` (array of arrays). Adapter MUST reshape to objects keyed by header for downstream usability.
- **FocusTime gating.** `start_focustime` / `end_focustime` require an RT Premium account AND a Full Access key. Both errors surface as 400/403 — translate to `BAD_REQUEST` with the upstream message.
- **No webhooks.** Polling only.
- **Date granularity caps.** `resolution_time=minute` returns 5-minute buckets, not 1-minute. `month` is the largest. Window > 1 month requires `resolution_time=day` minimum.

