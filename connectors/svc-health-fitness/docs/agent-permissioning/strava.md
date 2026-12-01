# Strava — Agent Permissioning Field Catalog

- **Connector path:** `svc-health-fitness/connector-strava`
- **Provider docs reviewed:**
  - https://developers.strava.com/docs/reference/
  - https://developers.strava.com/docs/authentication/
  - https://developers.strava.com/docs/rate-limits/
- **Capabilities covered:** 28

## Summary

Strava's data model is **Athlete > (Activities | Routes | Clubs | StarredSegments)**.
Authentication is OAuth 2.0 with refresh tokens. Strava has real scope
granularity (`read`, `read_all`, `profile:read_all`, `profile:write`,
`activity:read`, `activity:read_all`, `activity:write`) — gating happens at both the OAuth scope
layer and the Constellation capability layer.

**All resources are scoped to the authenticated athlete via the OAuth token.**
There is no cross-athlete data access except for two surfaces:

- **`list_segments` / `get_segment`** — segments are global; the athlete sees a
  starred subset, but segment detail is public.
- **`list_clubs`** — returns the authenticated athlete's club memberships only;
  club content APIs are not exposed by this connector.

The permissioning hinges are simpler than a multi-tenant system because the
token IS the workspace boundary:

- **`athlete_id`** — typically resolved from the token (`get_athlete.id`).
  Only `list_routes` takes it explicitly.
- **`activity_id`** — runtime opaque from `list_activities`.
- **`segment_id`** — runtime opaque (operator-pasted or from `list_segments`).

There are four mutation capabilities:

- **`create_activity`** (`activity:write`) — posts a new activity to the
  athlete's public feed. Highest-risk surface.
- **`update_activity`** (`activity:write`) — rewrites public text, flags, tags
  and feed visibility on an existing activity.
- **`update_athlete`** (`profile:write`) — sets the athlete's body weight.
- **`star_segment`** (`profile:write`) — stars or unstars a segment.

## Capabilities

### `strava.get_athlete` — Get the authenticated athlete

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _(none)_ | No parameters — returns the token holder's profile. | — |

Source for the `athlete_id` resolver binding. Profile contains `firstname`,
`lastname`, `city`, `state`, `country`, `sex`, `weight`, and `bio` — read-only
PII surface; not redactable here because the whole purpose is to expose it.

---

### `strava.list_activities` — List the athlete's activities

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `before` / `after` | Epoch-second filters. Operators can scope an agent to a time window. | range (operator-supplied) |
| `page` / `per_page` | Pagination. `per_page` bounded 1-200. | range |

Source for `activity_id` (runtime). Activity records contain start/end times,
GPS coordinates, heart rate, power, and `description` (free-text) —
location-sensitive PII surface.

---

### `strava.get_activity` — Get detailed activity info

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `activity_id` | Runtime opaque. Note: this capability does NOT take athlete scoping — the Strava API resolves the activity globally by ID, but the OAuth token's scope (`activity:read` vs `activity:read_all`) determines whether private activities are visible. | none |
| `include_all_efforts` | Response-shape control; not a security boundary. | none |

Returns `description` and `name` (free-text, public-visible if activity is
public). Also returns segment efforts and GPS streams indirectly via
`include_all_efforts` — verbose location data.

---

### `strava.update_activity` — Update activity name, description, gear, sport type, flags, tags, or feed visibility

**Mutation. Writes to public read surfaces.**

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `activity_id` | Runtime opaque. No `athlete_id` parameter — but the token must own the activity for the API to accept the write. | none |
| `name` | Free-text. Public-visible read surface on the athlete's profile and feed. **Privacy-leak risk** in low-trust grants — an agent could rewrite an activity name to expose location ("Coffee at 123 Main St"), employer, or other sensitive context. | `max-length`, capability-level deny in untrusted grants |
| `description` | Free-text. Same public visibility and privacy-leak risk as `name`. | `max-length`, capability-level deny |
| `commute` | Boolean toggle. Marking a personal activity as a commute alters how it surfaces in stats and (depending on athlete privacy zones) can reveal home/work locations. Flag as a **visibility toggle**. | capability-level deny in low-trust grants |
| `gear_id` | Free string. Gear IDs appear in `get_athlete` (`bikes`, `shoes`, needs `profile:read_all`) and `get_gear` reads one; there is no list capability to bind to. | `allowlist` |
| `sport_type` | Free-string against a Strava enum (`Ride`, `Run`, `Swim`, `VirtualRide`, etc.). Mis-tagging changes which leaderboards / segments the activity counts toward; mostly cosmetic. | format (operator-curated) |
| `trainer` | Boolean. Marks the activity as indoor. Mostly cosmetic. | none |
| `hide_from_home` | Boolean **visibility toggle**. `true` mutes the activity from followers' feeds; `false` un-mutes it, which can surface an activity the athlete chose to hide. | capability-level deny or `const: true` in low-trust grants |
| `tags` | Object of booleans (`WithPet`, `Recovery`, `Competition`, `ForACause`, `Commute`). Public labels on the activity; `Commute` has the same location signal as `commute`. | allowlist of tag keys |

**Format hints needed**

- `sport_type` could be `enum`-ified if the Strava enum list is mirrored.

---

### `strava.create_activity` — Create a manual activity

**Mutation. Highest-risk surface in this connector.**

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `name` / `description` | Free-text published to the athlete's feed and profile. Same privacy-leak risk as on `update_activity`. | `max-length`, capability-level deny in untrusted grants |
| `sport_type` | Which feed, stats and leaderboards the activity counts toward. | format (operator-curated) |
| `start_date_local` / `elapsed_time` / `distance` | Shape the athlete's training history and yearly totals. Fabricated entries distort stats. | range (operator-supplied) |
| `commute` / `tags` | Public labels; `commute` and the `Commute` tag reveal travel patterns. Strava rejects both in one request (adapter-enforced). | allowlist of tag keys |
| `trainer` | Indoor flag; cosmetic. | none |

Every call creates a new public activity. Strava has no idempotency key and
the adapter does not retry this POST, but a call that fails with a 5xx or 429
may still have created the activity. Grants should expect possible duplicates
and require the agent to check `list_activities` before trying again.

---

### `strava.update_athlete` — Update the athlete's weight

**Mutation. Sensitive personal data.**

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `weight` | Body weight in kilograms. Health data. | range, capability-level deny unless the grant is for health tracking |

The response echoes the full athlete profile, including the new weight.

---

### `strava.star_segment` — Star or unstar a segment

**Mutation. Low risk.**

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `segment_id` | Global segment ID from `list_segments` or `explore_segments`. | none |
| `starred` | `true` stars, `false` unstars. Changes what `list_segments` returns and what the athlete sees in the Strava app. | none |

Needs `profile:write`, the same scope as `update_athlete`. Granting the scope
for one grants it for both at the OAuth layer; use capability-level grants to
separate them.

---

### `strava.list_segments` — List the athlete's starred segments

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `page` / `per_page` | Pagination. | range |

Returns segments the athlete has starred. Segment data is public; the only
private signal here is which segments the athlete cares about.

---

### `strava.get_segment` — Get segment detail

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `segment_id` | Runtime opaque or operator-pasted. Segments are global / public — no athlete-scope boundary. | none |

This is a global read surface (anyone with a Strava token can read any segment
by ID). No additional permissioning gain from constraining it.

---

### `strava.list_routes` — List an athlete's routes

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `athlete_id` | `string` | resolved from `strava.get_athlete.id` | — | Strava API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `athlete_id` | Required by Strava. In practice always equals the authenticated athlete's ID; binding to `get_athlete` makes the resolution automatic. | resolver-bound |
| `page` / `per_page` | Pagination. | range |

Routes contain GPS polylines — location-sensitive.

---

### `strava.list_clubs` — List the athlete's club memberships

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `page` / `per_page` | Pagination. | range |

Returns clubs the authenticated athlete belongs to. No cross-athlete club
discovery (that's a separate Strava API and not exposed here).

---

### Other read capabilities

| Capability | Permissioning-relevant fields | Notes |
|-----------|-------------------------------|-------|
| `get_athlete_stats` | `athlete_id` (bound to `get_athlete`) | Totals only. Strava requires the ID to match the authenticated athlete. |
| `get_athlete_zones` | none | Heart rate and power zones. Health data; needs `profile:read_all`. |
| `list_activity_comments` / `list_activity_kudoers` | `activity_id` | Exposes other athletes' names and comment text. |
| `list_activity_laps` / `get_activity_zones` | `activity_id` | Per-lap and per-zone heart rate and power. |
| `get_activity_streams` / `get_segment_effort_streams` | `activity_id` / `effort_id`, `keys` | Full GPS, heart rate and power time series. Restrict `keys` (for example drop `latlng`) to limit location data. |
| `get_route` / `get_route_streams` | `route_id` | Route geometry; location-sensitive. |
| `get_club` | `club_id` (bound to `list_clubs`) | Public club detail. |
| `get_gear` | `gear_id` | Gear name, brand and distance. |
| `list_segment_efforts` / `get_segment_effort` | `segment_id` / `effort_id`, date range | The athlete's efforts and times on a segment. |
| `explore_segments` / `get_segment_streams` | `bounds`, `segment_id` | Global public segment data. |
| `get_upload` | `upload_id` | Upload status only; needs `activity:write`. |

---

## Cross-capability themes

- **The OAuth token IS the permissioning boundary.** Unlike multi-workspace
  providers (Asana, Monday), there is no outer hinge to allowlist —
  authorizing the connector grants access to exactly one athlete's data.
- **Four mutations behind two opt-in scopes.** `activity:write` covers
  `create_activity` and `update_activity`; `profile:write` covers
  `update_athlete` and `star_segment`. Treat `create_activity` as the
  highest-risk capability.
- **Visibility-toggle risk on `update_activity`:** `commute`, `tags`, `name`,
  `description` and `hide_from_home` change public read surfaces. Low-trust
  grants should deny these explicitly.
- **Free-text read surfaces:** `activity.name`, `activity.description`. These
  are public-visible. Treat with the same scrutiny as task names in a CRM.
- **GPS / location data** flows through `list_activities`, `get_activity`
  (especially with `include_all_efforts`), and `list_routes`. Operators
  routing low-trust agents through these should consider redaction rules on
  GPS polylines and start/end coordinates — none are declared in v0.1.
- **Streams are the largest data surface.** `get_activity_streams`,
  `get_segment_effort_streams`, `get_route_streams` and `get_segment_streams`
  return full time series. There is no bulk export.
- **Unbound IDs:** `gear_id` and `route_id` have no `x-enum-from` binding.
  Gear IDs come from `get_athlete`; route IDs come from `list_routes`.
