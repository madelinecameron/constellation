# Strava Connector Spec

**Provider ID:** `strava`
**Category:** `CategoryOther`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Read the authenticated athlete's profile, stats, zones, activities (with laps, comments, kudos, zones, and streams), segments, segment efforts, routes, clubs, gear, and upload status; create manual activities, update activity metadata, update weight, and star segments. All resources are athlete-scoped — the OAuth token pins every grant to one athlete, so no workspace-level enum hinge is needed.

## Provider config

```go
"strava": {
    ID:              "strava",
    DisplayName:     "Strava",
    Description:     "Read athletes, activities, segments, routes, and clubs on Strava",
    Category:        CategoryOther,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://www.strava.com/oauth/authorize",
    TokenURL:        "https://www.strava.com/oauth/token",
    ClientIDEnv:     "STRAVA_CLIENT_ID",
    ClientSecretEnv: "STRAVA_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Create an API application at https://www.strava.com/settings/api. Each Strava account can hold **one** API application; the same app handles all users.
2. Set the **Authorization Callback Domain** to your Constellation host (Strava accepts only the bare domain, not the full URL — e.g. `constellation.example.com`). The full redirect URI passed at authorize time is `https://<constellation-host>/v1/integrations/strava/connect/callback`.
3. Populate `STRAVA_CLIENT_ID` and `STRAVA_CLIENT_SECRET`.
4. Strava scopes are **comma-separated** in the authorize URL (not space-separated). The `approval_prompt=auto` parameter skips the consent screen on re-auth when the scope set is unchanged.
5. New apps are subject to a 1-application-per-developer cap and a 100-athlete cap until Strava raises it on request.

## Capabilities

Base URL: `https://www.strava.com/api/v3`. All endpoints accept Bearer tokens; `per_page` is clamped to Strava's 1-200 range.

### `strava.get_athlete`
- **Description:** The authenticated athlete's profile. Source for the `athlete_id` resolver binding on `list_routes`.
- **HTTP:** `GET /athlete`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["read", "profile:read_all"]`
- **Returns:** `{ athlete: {id, username, firstname, lastname, city, country, profile, ...} }`

### `strava.list_activities`
- **Description:** The authenticated athlete's activities, optionally filtered by epoch-second time bounds.
- **HTTP:** `GET /athlete/activities?before=...&after=...&page=...&per_page=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "before": {"type": "integer", "description": "Epoch seconds — only activities started before"},
      "after": {"type": "integer", "description": "Epoch seconds — only activities started after"},
      "page": {"type": "integer", "minimum": 1},
      "per_page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30}
    }
  }
  ```
- **Required scopes:** `["activity:read"]` (use `activity:read_all` to include private activities)
- **Returns:** `{ activities: [{id, name, distance, moving_time, sport_type, start_date, ...}] }`

### `strava.get_activity`
- **Description:** Detailed information about a single activity.
- **HTTP:** `GET /activities/{activity_id}?include_all_efforts=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "activity_id": {"type": "string", "description": "Runtime ID from list_activities"},
      "include_all_efforts": {"type": "boolean"}
    },
    "required": ["activity_id"]
  }
  ```
- **Required scopes:** `["activity:read"]`
- **Returns:** `{ activity: {...full activity, optionally including segment_efforts} }`

### `strava.update_activity` (write)
- **Description:** Update an activity's name, description, gear, sport type, flags, tags, or feed visibility. Adapter requires at least one mutable field at runtime. Unlike `create_activity`, `commute` and `tags` can be sent together.
- **HTTP:** `PUT /activities/{activity_id}` with JSON body
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "activity_id": {"type": "string"},
      "commute": {"type": "boolean"},
      "name": {"type": "string"},
      "description": {"type": "string"},
      "gear_id": {"type": "string", "description": "Gear ID from get_athlete bikes/shoes"},
      "sport_type": {"type": "string", "description": "e.g. Ride, Run, Swim, VirtualRide; see Strava docs for the full enum"},
      "trainer": {"type": "boolean"},
      "hide_from_home": {"type": "boolean"},
      "tags": {"type": "object", "properties": {"WithPet|Recovery|Competition|ForACause|Commute": {"type": "boolean"}}}
    },
    "required": ["activity_id"]
  }
  ```
- **Required scopes:** `["activity:write"]`
- **Returns:** `{ activity: {...updated activity} }`

### `strava.list_segments`
- **Description:** The authenticated athlete's starred segments (subset of public segments).
- **HTTP:** `GET /segments/starred?page=...&per_page=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"page": {"type": "integer", "minimum": 1}, "per_page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30}}}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ segments: [{id, name, activity_type, distance, ...}] }`

### `strava.get_segment`
- **Description:** Detailed information about a segment (public — not limited to starred).
- **HTTP:** `GET /segments/{segment_id}`
- **Parameter schema:** `{"type": "object", "properties": {"segment_id": {"type": "string"}}, "required": ["segment_id"]}`
- **Required scopes:** `["read"]`
- **Returns:** `{ segment: {id, name, activity_type, distance, average_grade, effort_count, ...} }`

### `strava.list_routes`
- **Description:** Routes for a given athlete. `athlete_id` resolver-binds to `strava.get_athlete` (the authenticated athlete's ID is always available from the token).
- **HTTP:** `GET /athletes/{athlete_id}/routes?page=...&per_page=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "athlete_id": {
        "type": "string",
        "x-enum-from": "strava.get_athlete",
        "x-enum-value-path": "$.athlete.id",
        "x-enum-label-path": "$.athlete.username"
      },
      "page": {"type": "integer", "minimum": 1},
      "per_page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30}
    },
    "required": ["athlete_id"]
  }
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ routes: [{id, name, distance, elevation_gain, type, sub_type, ...}] }`

### `strava.get_athlete_stats`
- **Description:** Recent / YTD / all-time totals for the authenticated athlete (ride, run, swim counts, distance, elevation, biggest single ride).
- **HTTP:** `GET /athletes/{athlete_id}/stats`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "athlete_id": {
        "type": "string",
        "x-enum-from": "strava.get_athlete",
        "x-enum-value-path": "$.athlete.id",
        "x-enum-label-path": "$.athlete.username"
      }
    },
    "required": ["athlete_id"]
  }
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ stats: {biggest_ride_distance, biggest_climb_elevation_gain, recent_ride_totals, recent_run_totals, recent_swim_totals, ytd_ride_totals, ytd_run_totals, ytd_swim_totals, all_ride_totals, all_run_totals, all_swim_totals} }`. Only works for the authenticated athlete; querying other athletes returns 401.

### `strava.get_athlete_zones`
- **Description:** Heart-rate and power zones set on the athlete's profile.
- **HTTP:** `GET /athlete/zones`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["profile:read_all"]`
- **Returns:** `{ zones: {heart_rate: {custom_zones, zones: [{min, max}]}, power: {zones: [{min, max}]}} }`

### `strava.list_clubs`
- **Description:** The authenticated athlete's club memberships.
- **HTTP:** `GET /athlete/clubs?page=...&per_page=...`
- **Parameter schema:** `{"type": "object", "properties": {"page": {"type": "integer", "minimum": 1}, "per_page": {"type": "integer", "minimum": 1, "maximum": 200, "default": 30}}}`
- **Required scopes:** `["read"]`
- **Returns:** `{ clubs: [{id, name, sport_type, member_count, ...}] }`

### `strava.update_athlete` (write)
- **HTTP:** `PUT /athlete?weight=<kg>` (query parameter, > 0). The Strava reference lists `weight` as a non-form parameter.
- **Required scopes:** `["profile:write"]`
- **Returns:** `{ athlete: {...} }`

### `strava.create_activity` (write)
- **Description:** Create a manual activity. Strava has no idempotency key, so the adapter sends this POST with retries disabled. A 429 or 5xx is returned to the caller as-is; the activity may or may not exist, so check `list_activities` before trying again.
- **HTTP:** `POST /activities` with form fields `name`, `sport_type`, `start_date_local`, `elapsed_time` (required), `description`, `distance`, `trainer` (1/0), `commute` (1/0), `tags[<Tag>]=true|false`. `tags` cannot be combined with `commute` (adapter-enforced).
- **Required scopes:** `["activity:write"]`
- **Returns:** `{ activity: {...} }`

### Activity sub-resources (read)

| Capability | HTTP | Params | Returns |
|---|---|---|---|
| `strava.list_activity_comments` | `GET /activities/{id}/comments` | `activity_id`, `page_size` (1-200), `after_cursor` | `{ comments: [...] }` |
| `strava.list_activity_kudoers` | `GET /activities/{id}/kudos` | `activity_id`, `page`, `per_page` | `{ athletes: [...] }` |
| `strava.list_activity_laps` | `GET /activities/{id}/laps` | `activity_id` | `{ laps: [...] }` |
| `strava.get_activity_zones` | `GET /activities/{id}/zones` | `activity_id` (Summit only) | `{ zones: [...] }` |

All require `activity:read` (`activity:read_all` for Only Me activities).

### Streams (read)

| Capability | HTTP | Params | Scope |
|---|---|---|---|
| `strava.get_activity_streams` | `GET /activities/{id}/streams` | `activity_id`, `keys` | `activity:read` |
| `strava.get_segment_effort_streams` | `GET /segment_efforts/{id}/streams` | `effort_id`, `keys` | `read_all` |
| `strava.get_segment_streams` | `GET /segments/{id}/streams` | `segment_id`, `keys` (distance, latlng, altitude) | `read` |
| `strava.get_route_streams` | `GET /routes/{id}/streams` | `route_id` | `read` |

`keys` is an optional list of stream types (time, distance, latlng, altitude, velocity_smooth, heartrate, cadence, watts, temp, moving, grade_smooth); it defaults to every type the resource supports. The adapter always sends `key_by_type=true`. Returns `{ streams: {<type>: {data, series_type, original_size, resolution}} }` (route streams return a list).

### Clubs, gear, routes, uploads (read)

| Capability | HTTP | Params | Scope | Returns |
|---|---|---|---|---|
| `strava.get_club` | `GET /clubs/{id}` | `club_id` (x-enum-from `strava.list_clubs`) | `read` | `{ club }` |
| `strava.get_gear` | `GET /gear/{id}` | `gear_id` (from `get_athlete` bikes/shoes) | `read` | `{ gear }` |
| `strava.get_route` | `GET /routes/{id}` | `route_id` (id_str from `list_routes`) | `read` | `{ route }` |
| `strava.get_upload` | `GET /uploads/{id}` | `upload_id` | `activity:write` | `{ upload }` |

### Segments and segment efforts

| Capability | HTTP | Params | Scope | Returns |
|---|---|---|---|---|
| `strava.explore_segments` | `GET /segments/explore` | `bounds` [s_lat, w_lng, n_lat, e_lng], `activity_type` (running/riding), `min_cat`, `max_cat` (0-5) | `read` | `{ segments: [...] }` (top 10) |
| `strava.star_segment` (write) | `PUT /segments/{id}/starred` form `starred` | `segment_id`, `starred` | `profile:write` | `{ segment }` |
| `strava.list_segment_efforts` | `GET /segment_efforts` | `segment_id`, `start_date_local`, `end_date_local`, `per_page` (Summit) | `read` | `{ segment_efforts: [...] }` |
| `strava.get_segment_effort` | `GET /segment_efforts/{id}` | `effort_id` (Summit) | `read` | `{ segment_effort }` |

`explore_segments` is limited by Strava to apps in the Extended Access tier; other apps receive an error.

All path IDs are validated as `[A-Za-z0-9_-]{1,64}` before the request is built.

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `read` | on | `get_athlete`, `get_athlete_stats`, `list_segments`, `get_segment`, `list_routes`, `list_clubs`, `get_club`, `get_gear`, `get_route`, `get_route_streams`, `list_segment_efforts`, `get_segment_effort`, `explore_segments`, `get_segment_streams` |
| `read_all` | off | private segments and routes in segment/route reads; `get_segment_effort_streams` |
| `profile:read_all` | on | `get_athlete` (private profile fields), `get_athlete_zones` |
| `profile:write` | off | `update_athlete`, `star_segment` |
| `activity:read` | on | `list_activities`, `get_activity`, `list_activity_comments`, `list_activity_kudoers`, `list_activity_laps`, `get_activity_zones`, `get_activity_streams` (public + followers-only) |
| `activity:read_all` | off | Only Me activities in the activity reads above and in `update_activity` |
| `activity:write` | off | `update_activity`, `create_activity`, `get_upload` |

## Verify method

**Probe:** `strava.get_athlete` (`GET https://www.strava.com/api/v3/athlete`). Called once via `probe_verify`; no other capability is tried. It also yields the athlete ID needed for `list_routes` binding.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (Strava access tokens are 6h-lived).

**Status mapping:**
- 200 → `verified=true` (cache `athlete.id` for downstream calls; surface `summit` flag if the platform UI wants to gate Subscription-only capabilities).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (`read` or `profile:read_all` scope downgraded — Strava lets users selectively revoke scopes).
- 429 → `RATE_LIMITED` (transient; Strava enforces 200 req/15min and 2000 req/day caps and returns `X-RateLimit-Usage`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `get_athlete` is parameterless and works as the verify hook directly. No new capability needed.

## Provider notes

- **Rate limits: 200 requests / 15 minutes AND 2,000 requests / day per app** (across all athletes). Strava also enforces a **read-rate of 100 / 15 min and 1,000 / day** as a subset. `X-RateLimit-Limit` / `X-RateLimit-Usage` headers expose `short,daily` pairs; 429 returns with no `Retry-After` — adapter should treat 429 as "wait until the next 15-min window" (calculate from `X-RateLimit-Limit` + clock).
- **Per-app limits are global, not per-athlete.** A noisy single athlete can starve the rest. Operators with multiple athletes should plan around the daily cap (2,000 / day across the entire integration).
- **Tokens are short-lived (6 hours).** Refresh tokens do NOT rotate — the same `refresh_token` works indefinitely until the user revokes. Simpler than Fitbit but means revocation handling matters more.
- **Scope is comma-separated** at authorize time (not space-separated). The platform handles encoding; document for any operator hand-rolling a URL.
- **`activity:read` vs `activity:read_all`.** Without `read_all`, private activities are silently filtered from list/get responses. Agents that need full history must use `read_all` — surface in the consent UI.
- **`activity_id` and `segment_id` are runtime opaque.** No `x-enum-from` binding — they come from list responses or operator paste. Segments are a global namespace; the starred list is a restrictive subset, not the full enum.
- **`gear_id` comes from `get_athlete`.** The detailed athlete lists `bikes` and `shoes`; `get_gear` reads one item.
- **`sport_type` is free-string with inline enum hint.** Strava maintains a long, evolving list; not replicated in the schema.
- **`before` / `after` are epoch seconds (integer).** Not ISO timestamps.
- **`update_activity` requires at least one mutable field** — adapter-enforced (the schema-level OR is awkward); empty-body PUT returns 400 with a generic message.

## Not covered

- **`POST /uploads`** (FIT/TCX/GPX file upload). Multipart binary upload; the JSON contract cannot carry files. `get_upload` still reports status for uploads made elsewhere.
- **`GET /routes/{id}/export_gpx` and `export_tcx`.** File downloads (XML), not JSON.
- **Club activities, members, and admins.** Removed from Strava's current public API reference.
- **Webhook push subscriptions.** Authenticated with the app's client ID and secret, not the athlete token.
- **`/oauth/deauthorize`.** Part of the auth flow, owned by the platform.
