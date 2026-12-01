# Apple Calendar (iCloud) Connector Spec

**Provider ID:** `apple_calendar`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Read and edit iCloud calendar events via CalDAV (RFC 4791) against `caldav.icloud.com`. Discovers the user's calendar-home-set, lists calendars, runs windowed event queries, fetches/creates/updates/deletes events as iCalendar (RFC 5545) bodies, runs `free-busy-query`, and supports incremental sync via WebDAV `sync-collection` tokens. Authenticated by Apple ID + app-specific password (no OAuth).

## Provider config

```go
"apple_calendar": {
    ID:          "apple_calendar",
    DisplayName: "Apple Calendar (iCloud)",
    Description: "Read and edit iCloud calendar events via CalDAV",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "apple_id"},
        {Name: "app_specific_password", HelpText: "Generate an app-specific password at appleid.apple.com → Sign-In and Security; your normal iCloud password won't work.", DocURL: "https://support.apple.com/en-us/HT204397"},
    },
},
```

## Auth setup (operator notes)

No platform setup. Credentials are user-issued. The user must:

1. Sign in at https://appleid.apple.com → **Sign-In and Security** → **App-Specific Passwords** → **Generate Password**.
2. Label it (e.g. "Constellation") and copy the `xxxx-xxxx-xxxx-xxxx` password.
3. Paste their Apple ID + the app-specific password into the Connect modal.

iCloud accounts with two-factor authentication (effectively all modern accounts) **require** an app-specific password — the regular Apple ID password is rejected on CalDAV. `APPLE_CALDAV_HOST` env var can override the upstream host for testing (default `https://caldav.icloud.com`).

## Capabilities

Transport: HTTP/1.1 + WebDAV verbs (`PROPFIND`, `REPORT`, `PUT`, `DELETE`, `GET`). Request bodies are XML; resource bodies are iCalendar (RFC 5545). Auth header is HTTP Basic (Apple ID + app-specific password).

Discovery walks `/.well-known/caldav` → `current-user-principal` → `calendar-home-set`. The adapter accepts a pre-resolved `calendar_home_set` or `calendar_url` to skip discovery on hot paths.

### `apple_calendar.list_calendars`
- **Description:** Discover and list iCloud calendars for the authenticated user.
- **Verb / target:** `PROPFIND` on `calendar-home-set`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_home_set": {"type": "string", "description": "Pre-resolved calendar-home-set URL. Skips discovery when present."}}}
  ```
- **Returns:** `{ calendars: [{url, display_name, description, color, timezone, ctag, supported_components, sharing}], calendar_home_set }` where `sharing` is `owner` (you shared it), `sharee` (shared with you), or `null`.

### `apple_calendar.list_events`
- **Description:** List events on a calendar via REPORT `calendar-query` (optional time window).
- **Verb / target:** `REPORT calendar-query` on `calendar_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_url": {"type": "string"}, "time_min": {"type": "string", "description": "RFC 3339 datetime"}, "time_max": {"type": "string"}, "expand": {"type": "boolean", "description": "Expand recurring events into instances. Needs time_min and time_max."}}, "required": ["calendar_url"]}
  ```
- **Returns:** `{ events: [{url, etag, raw_ics, uid, summary, dtstart, dtend, description, location, organizer, attendees, status, all_day}] }`
- **Optional `expand`:** when `true` (needs `time_min` and `time_max`), the server expands recurring events with `<c:expand>` and each event gains `instances: [{recurrence_id, dtstart, dtend, summary}]`.

### `apple_calendar.get_event`
- **Description:** Fetch a single event by CalDAV URL.
- **Verb / target:** `GET event_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_url": {"type": "string"}}, "required": ["event_url"]}
  ```
- **Returns:** `{ event: {...parsed VEVENT...}, etag, url, raw_ics }`

### `apple_calendar.create_event`
- **Description:** Create a new event by `PUT`-ing an iCalendar body. UID auto-generated when omitted; the URL is derived as `{calendar_url}/{uid}.ics`. `If-None-Match: *` refuses to overwrite an existing UID.
- **Verb / target:** `PUT iCalendar body` to derived event URL.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_url": {"type": "string"}, "uid": {"type": "string"}, "summary": {"type": "string"}, "description": {"type": "string"}, "location": {"type": "string"}, "dtstart": {"type": "string"}, "dtend": {"type": "string"}, "all_day": {"type": "boolean", "description": "If true, dtstart/dtend are YYYY-MM-DD"}, "organizer": {"type": "string"}, "attendees": {"type": "array", "items": {"anyOf": [{"type": "string"}, {"type": "object", "properties": {"email": {"type": "string"}, "name": {"type": "string"}, "response_status": {"type": "string", "enum": ["NEEDS-ACTION", "ACCEPTED", "DECLINED", "TENTATIVE"]}}, "required": ["email"]}]}}}, "required": ["calendar_url", "summary", "dtstart", "dtend"]}
  ```
- **Returns:** `{ url, uid, etag }`

### `apple_calendar.update_event`
- **Description:** Update an event by GET → merge → PUT with `If-Match: <etag>` for optimistic concurrency.
- **Verb / target:** `GET event_url` then `PUT iCalendar body` with `If-Match`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_url": {"type": "string"}, "etag": {"type": "string"}, "summary": {"type": "string"}, "description": {"type": "string"}, "location": {"type": "string"}, "dtstart": {"type": "string"}, "dtend": {"type": "string"}, "all_day": {"type": "boolean"}, "organizer": {"type": "string"}, "attendees": {"type": "array"}}, "required": ["event_url"]}
  ```
- **Returns:** `{ url, uid, etag }`

### `apple_calendar.delete_event`
- **Description:** Delete an event (optional `If-Match: <etag>`).
- **Verb / target:** `DELETE event_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_url": {"type": "string"}, "etag": {"type": "string"}}, "required": ["event_url"]}
  ```
- **Returns:** `{ deleted: true, url }`

### `apple_calendar.sync_events`
- **Description:** Incremental sync via REPORT `sync-collection`. Initial call omits the token; subsequent calls reuse the returned `sync_token`.
- **Verb / target:** `REPORT sync-collection` on `calendar_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_url": {"type": "string"}, "sync_token": {"type": "string"}}, "required": ["calendar_url"]}
  ```
- **Returns:** `{ changes: [{url, etag, raw_ics, ...} | {url, deleted: true}], sync_token }`

### `apple_calendar.multiget_events`
- **Description:** Batch-fetch events by URL list via REPORT `calendar-multiget` — one round-trip per batch instead of N GETs.
- **Verb / target:** `REPORT calendar-multiget` on `calendar_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_url": {"type": "string"}, "event_urls": {"type": "array", "items": {"type": "string"}, "minItems": 1}}, "required": ["calendar_url", "event_urls"]}
  ```
- **Returns:** `{ events: [{url, etag, raw_ics, ...parsed VEVENT...}] }`

### `apple_calendar.freebusy_query`
- **Description:** Free/busy lookup via REPORT `free-busy-query`. Returns VFREEBUSY busy ranges.
- **Verb / target:** `REPORT free-busy-query` on `calendar_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_url": {"type": "string"}, "time_min": {"type": "string"}, "time_max": {"type": "string"}}, "required": ["calendar_url", "time_min", "time_max"]}
  ```
- **Returns:** `{ busy: [{start, end}] }`

### `apple_calendar.get_principal`
- **Description:** Read the signed-in user's CalDAV principal.
- **Verb / target:** `PROPFIND /.well-known/caldav` then `PROPFIND` on the principal (`Depth: 0`).
- **Parameter schema:** `{}`
- **Returns:** `{ principal_url, display_name, calendar_home_set, calendar_user_addresses, schedule_inbox_url, schedule_outbox_url, notification_url }`

### `apple_calendar.get_calendar`
- **Description:** Read one calendar collection's properties.
- **Verb / target:** `PROPFIND` on `calendar_url` (`Depth: 0`).
- **Parameter schema:** `{"calendar_url": string}` (required)
- **Returns:** `{ calendar: {url, display_name, description, color, order, timezone, ctag, sync_token, supported_components, privileges} }`

### `apple_calendar.create_calendar`
- **Description:** Create a calendar. `components` picks events (`VEVENT`) or tasks (`VTODO`); iCloud keeps tasks in their own calendar.
- **Verb / target:** `MKCALENDAR {calendar_home_set}/{calendar_id}/`.
- **Parameter schema:** `name` (required), `calendar_home_set`, `calendar_id` (`[A-Za-z0-9._-]{1,64}`, random when omitted), `description`, `color` (`#RRGGBB[AA]`), `order`, `components`.
- **Returns:** `{ url, calendar_id, components }`

### `apple_calendar.update_calendar`
- **Description:** Change display name, description, color, or order. Fails with `BAD_REQUEST` naming any property the server rejected.
- **Verb / target:** `PROPPATCH` on `calendar_url`.
- **Parameter schema:** `calendar_url` (required), `name`, `description`, `color`, `order`.
- **Returns:** `{ url, updated: true }`

### `apple_calendar.delete_calendar`
- **Description:** Delete a calendar collection and everything in it.
- **Verb / target:** `DELETE calendar_url` (optional `If-Match`).
- **Parameter schema:** `calendar_url` (required), `etag`.
- **Returns:** `{ deleted: true, url }`

### `apple_calendar.search_events`
- **Description:** Text search on `SUMMARY`, `DESCRIPTION`, or `LOCATION` (case-insensitive, `i;ascii-casemap`), with an optional time window.
- **Verb / target:** `REPORT calendar-query` with `prop-filter`/`text-match`.
- **Parameter schema:** `calendar_url`, `query` (required), `field`, `time_min`, `time_max`.
- **Returns:** same shape as `list_events`.

### `apple_calendar.import_event_ics`
- **Description:** Store a caller-supplied iCalendar object as-is, so RRULE, EXDATE, VALARM, TZID and X- properties are kept. The resource name is the URL-encoded VEVENT `UID` plus `.ics`; `If-None-Match: *` refuses to overwrite. Body limit 256 KiB.
- **Verb / target:** `PUT {calendar_url}/{uid}.ics`.
- **Parameter schema:** `calendar_url`, `ics` (required).
- **Returns:** `{ url, uid, etag }`

### `apple_calendar.move_event`
- **Description:** Move an event between calendars without changing its UID. iCloud refuses a second copy of a UID in another calendar, so this uses WebDAV `MOVE` rather than copy and delete. `Overwrite: F`; optional `If-Match`.
- **Verb / target:** `MOVE event_url` with `Destination: {destination_calendar_url}/{resource}`.
- **Parameter schema:** `event_url`, `destination_calendar_url` (required), `etag`.
- **Returns:** `{ url, previous_url, etag }`

### `apple_calendar.list_todos`
- **Description:** List tasks in a task calendar (one created with `components: ["VTODO"]`). Completed tasks are filtered out client side unless `include_completed` is true; iCloud does not support time-range or is-not-defined filters on tasks reliably.
- **Verb / target:** `REPORT calendar-query` with a `VTODO` comp-filter.
- **Parameter schema:** `calendar_url` (required), `include_completed`.
- **Returns:** `{ todos: [{url, etag, raw_ics, uid, summary, description, status, due, dtstart, completed, priority, percent_complete, rrule}] }`

### `apple_calendar.create_todo`
- **Description:** Create a VTODO. `due` takes `YYYY-MM-DD` (date) or RFC 3339 (stored as UTC). `If-None-Match: *` refuses to overwrite.
- **Verb / target:** `PUT {calendar_url}/{uid}.ics`.
- **Parameter schema:** `calendar_url`, `summary` (required), `uid`, `description`, `due`, `priority` (0-9).
- **Returns:** `{ url, uid, etag }`

### `apple_calendar.update_todo`
- **Description:** GET the task, replace only the named properties on the master VTODO, and PUT with `If-Match`. Alarms, X- properties and recurrence are kept. `completed: true` sets `STATUS:COMPLETED`, `COMPLETED` and `PERCENT-COMPLETE:100`; `false` reopens. An empty `description` or `due` removes it.
- **Verb / target:** `GET todo_url` then `PUT` with `If-Match`.
- **Parameter schema:** `todo_url` (required), `etag`, `summary`, `description`, `due`, `priority`, `completed`.
- **Returns:** `{ url, todo, etag }`

### `apple_calendar.delete_todo`
- **Description:** Delete a task. The adapter first GETs `todo_url` and refuses anything that is not a VTODO resource (collection URLs ending in `/`, events), so `tasks_write` cannot delete calendars or events. `etag` is sent as `If-Match`; without it the ETag from the GET is used.
- **Verb / target:** `GET todo_url`, then `DELETE todo_url` with `If-Match`.
- **Returns:** `{ deleted: true, url }`

### `apple_calendar.list_inbox`
- **Description:** List iTIP messages (RFC 6638 schedule inbox): invitations, replies, cancellations. iCloud auto-schedules invitations into a calendar, so the inbox is mostly a log of what arrived.
- **Verb / target:** `REPORT calendar-query` on `schedule_inbox_url` (from `get_principal`, discovered when omitted).
- **Returns:** `{ items: [{url, etag, raw_ics, method, component, uid, summary, dtstart, dtend, organizer}], schedule_inbox_url }`

### `apple_calendar.delete_inbox_item`
- **Description:** Remove a processed message from the schedule inbox. `item_url` must be a direct child of the principal's `schedule-inbox-URL`; anything else is refused with `BAD_REQUEST`.
- **Verb / target:** `PROPFIND` principal for the inbox URL, then `DELETE item_url`.
- **Returns:** `{ deleted: true, url }`

### `apple_calendar.respond_to_invitation`
- **Description:** Set your `PARTSTAT` (`ACCEPTED`, `DECLINED`, `TENTATIVE`) on the invitation copy in your calendar and drop `RSVP`. The server sends the iTIP REPLY to the organizer (implicit scheduling). Only `ATTENDEE` lines on VEVENTs that match your address change; everything else in the object is kept. The principal's `calendar-user-address-set` is always read; `attendee_email` narrows the match to one of those addresses and is refused when it is not yours.
- **Verb / target:** `GET event_url` then `PUT` with `If-Match`.
- **Parameter schema:** `event_url`, `response` (required), `attendee_email`, `etag`.
- **Returns:** `{ url, response, attendee, etag }`

### `apple_calendar.query_attendee_freebusy`
- **Description:** RFC 6638 free/busy lookup for other people. POSTs a `METHOD:REQUEST` VFREEBUSY to your schedule outbox; the server answers per recipient.
- **Verb / target:** `POST schedule_outbox_url`, `Content-Type: text/calendar; method=REQUEST`.
- **Parameter schema:** `attendees` (1-50 emails), `time_min`, `time_max` (required), `organizer`, `schedule_outbox_url`.
- **Returns:** `{ attendees: [{attendee, request_status, busy: [{start, end}]}] }`

### `apple_calendar.list_calendar_shares`
- **Description:** Read the CalendarServer sharing state of a calendar you own: organizer, each sharee with `status` (`accepted`, `declined`, `no_response`, `invalid`, `deleted`) and `access` (`read`, `read-write`), the allowed sharing modes, and the public `publish_url` when the calendar is published.
- **Verb / target:** `PROPFIND calendar_url` (`Depth: 0`) for `cs:invite`, `cs:allowed-sharing-modes`, `cs:publish-url`.
- **Parameter schema:** `calendar_url` (required).
- **Returns:** `{ url, organizer: {href, email, name} | null, sharees: [{href, email, name, status, access, summary}], allowed_sharing_modes, publish_url }`

### `apple_calendar.share_calendar`
- **Description:** Invite people to a calendar, or change the access of someone already invited. iCloud emails each invitee. Addresses are validated and XML-escaped. When the server refuses some sharees it answers `207 Multi-Status` with a status per address; those land in `failed` and are left out of `shared`. If every sharee is refused the call fails with `BAD_REQUEST`. The POST is never retried, so a `5xx` cannot send invitations twice.
- **Verb / target:** `POST calendar_url`, `Content-Type: application/xml`, body `<cs:share>` with one `<cs:set>` per sharee.
- **Parameter schema:** `calendar_url`, `sharees` (1-50 of `{email, access?, name?}`) (required), `summary`.
- **Returns:** `{ url, shared: [{email, access}], failed: [{email, status}] }`

### `apple_calendar.unshare_calendar`
- **Description:** Remove sharees from a calendar. A `207 Multi-Status` reply is read the same way as for `share_calendar`.
- **Verb / target:** `POST calendar_url`, body `<cs:share>` with one `<cs:remove>` per address.
- **Parameter schema:** `calendar_url`, `emails` (1-50) (required).
- **Returns:** `{ url, removed, failed: [{email, status}] }`

### `apple_calendar.publish_calendar`
- **Description:** Make a calendar public (Apple Calendar "Public Calendar"). Anyone with the link can subscribe read-only. A follow-up PROPFIND reads the link.
- **Verb / target:** `POST calendar_url` with `<cs:publish-calendar/>`, then `PROPFIND` for `cs:publish-url`.
- **Parameter schema:** `calendar_url` (required).
- **Returns:** `{ url, published: true, publish_url }`

### `apple_calendar.unpublish_calendar`
- **Description:** Turn off the public link.
- **Verb / target:** `POST calendar_url` with `<cs:unpublish-calendar/>`.
- **Returns:** `{ url, published: false }`

### `apple_calendar.list_notifications`
- **Description:** List the CalendarServer notification collection (`cs:notification-URL` on the principal, now also returned by `get_principal` as `notification_url`). Each item is fetched and parsed: share invitations you received (`invite-notification`) and answers to your own invitations (`invite-reply`). `limit` (1-100, default 25) caps the per-item GETs; `truncated` is true when more exist.
- **Verb / target:** `PROPFIND notification_url` (`Depth: 1`, `getetag` + `cs:notificationtype`), then `GET` each item.
- **Parameter schema:** `notification_url`, `limit`.
- **Returns:** `{ notifications: [{url, etag, type, dtstamp, invite_uid, recipient, status, access, host_url, summary, organizer, shared_type}], notification_url, truncated }`

### `apple_calendar.reply_share_invite`
- **Description:** Accept or decline an invitation to someone else's calendar. The adapter re-reads the notification and builds the reply from server data (`uid`, `hosturl`, and your own address from the invite's `DAV:href`, falling back to the principal's `mailto:` address), so the caller only picks the answer. On accept the server returns where the shared calendar now lives in your home set.
- **Verb / target:** `GET notification_item_url`, then `POST calendar_home_set` with `<cs:invite-reply>`.
- **Parameter schema:** `notification_item_url`, `response` (`accepted` | `declined`) (required), `summary`, `calendar_home_set`.
- **Returns:** `{ notification_item_url, response, host_url, shared_as_url }`

### `apple_calendar.delete_notification`
- **Description:** Delete a notification item (optional `If-Match`). `notification_item_url` must be a direct child of the principal's `notification-URL`; anything else is refused with `BAD_REQUEST`.
- **Verb / target:** `PROPFIND` principal for the notification URL, then `DELETE notification_item_url`.
- **Returns:** `{ deleted: true, url }`

## Scope options

N/A — `FlowAPIKey`. CalDAV uses HTTP Basic auth with no OAuth scope dimension. The capability-level scope split (read vs write vs freebusy) is the meaningful boundary the connector enforces:

| Scope | Default | Capabilities |
|---|---|---|
| `calendar_read` | on | `list_calendars`, `list_events`, `get_event`, `sync_events`, `multiget_events`, `get_principal`, `get_calendar`, `search_events`, `list_inbox`, `list_calendar_shares`, `list_notifications` |
| `calendar_freebusy` | on | `freebusy_query`, `query_attendee_freebusy` |
| `calendar_write` | off | `create_event`, `update_event`, `delete_event`, `import_event_ics`, `move_event`, `delete_inbox_item`, `respond_to_invitation` |
| `calendars_manage` | off | `create_calendar`, `update_calendar`, `delete_calendar` |
| `tasks_read` | on | `list_todos` |
| `tasks_write` | off | `create_todo`, `update_todo`, `delete_todo` |
| `calendar_sharing` | off | `share_calendar`, `unshare_calendar`, `publish_calendar`, `unpublish_calendar`, `reply_share_invite`, `delete_notification` |

## Verify method

**Probe:** `apple_calendar.get_principal` with no params, run once through `probe_verify`. It does `PROPFIND /.well-known/caldav` for `current-user-principal`, then one `PROPFIND` on the principal. No other capability is tried.

**Credentials exercised:** the stored `apple_id` AND `app_specific_password` via HTTP Basic Auth against `https://caldav.icloud.com/` (NOT a Bearer scheme — CalDAV is Basic-only on iCloud).

**Status mapping:**
- 207 Multi-Status → `verified=true` (PROPFIND returns 207, not 200, on success).
- 401 → `INVALID_TOKEN` (bad password, or operator pasted the regular Apple ID password instead of an app-specific one) — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (Apple ID lacks Calendar entitlement).
- 429 → `RATE_LIMITED` (transient; iCloud throttles aggressively).
- 5xx → `UPSTREAM_ERROR` (transient).
- DNS / TLS / connection-refused / timeout → `NETWORK_ERROR`.

## Provider notes

- **App-specific password is mandatory.** All modern iCloud accounts have 2FA on; CalDAV refuses the regular Apple ID password. Surface this clearly in the Connect modal — it's the #1 onboarding failure.
- **Discovery cost.** A cold `list_calendars` triggers three round-trips (well-known → principal → home-set → home-set PROPFIND). The adapter accepts pre-resolved `calendar_home_set` or `calendar_url` to skip discovery; resolver-bind `calendar_url` to `list_calendars` output for permissioned capabilities.
- **No "primary" calendar.** CalDAV has no concept of a default/primary calendar. Every event capability requires an explicit `calendar_url` (or `event_url`).
- **ETag-based concurrency.** Every REPORT/GET response carries `getetag`. `update_event` re-fetches and uses the latest etag as `If-Match`; `create_event` uses `If-None-Match: *` to refuse overwriting an existing UID. A `412 Precondition Failed` means the resource changed under us — refetch and retry.
- **iCalendar serialization is hand-rolled.** The adapter builds VEVENTs directly (RFC 5545 §3.6.1) with line escaping per §3.3.11. No external `icalendar` library. RRULE recurrence input is not currently exposed in the schema — would need to extend `build_vevent`.
- **Sync tokens may invalidate.** iCloud occasionally rolls sync tokens (`507 Insufficient Storage` or `403 valid-sync-token` precondition). Callers must fall back to `list_events` enumeration.
- **Free/busy output is VFREEBUSY iCal.** The adapter parses `FREEBUSY:` lines into `{start, end}` pairs. Times come back in iCalendar basic format (`YYYYMMDDTHHMMSSZ`) — not RFC 3339. Callers needing RFC 3339 must convert.
- **Time formats.** Inputs accept RFC 3339; the adapter converts to iCalendar basic form on the wire. For `all_day=true`, dtstart/dtend are `YYYY-MM-DD`.
- **Host guard.** Absolute URLs in params must stay on the configured CalDAV host (or another `*.icloud.com` partition host) with the same scheme, so the Basic auth header never leaves iCloud.
- **Text search is unreliable on iCloud.** Independent probes (python-caldav `compatibility_hints.py`, iCloud profile, 2026-10) saw `SUMMARY` text filters return nothing on some accounts and a 412 for any `UID` filter. `search_events` does not offer `UID`; fall back to `list_events` when a search comes back empty.
- **`free-busy-query` REPORT.** The same probes saw iCloud answer the RFC 4791 `free-busy-query` with `400 Bad Request`.
- **Tasks are legacy-only.** iCloud Reminders that were upgraded (iOS 13 and later) live in CloudKit and are not visible over CalDAV. The task capabilities work on VTODO calendars that still exist on the account or that `create_calendar` makes. iCloud also refuses tasks in a calendar that holds events.
- **Sharing is the CalendarServer extension.** iCloud does not accept WebDAV `ACL`; sharing, publishing and share invitations go through the `cs:share`, `cs:publish-calendar` and `cs:invite-reply` POST bodies that Apple Calendar uses. Not yet confirmed against a live iCloud account from this connector; a `403` (mapped to `INVALID_TOKEN` by the SDK) usually means the calendar is not shareable, for example a calendar shared with you.
- **Shared WebDAVClient.** The `WebDAVClient` helper is duplicated near-verbatim with `svc-contacts/connector-apple` (CardDAV). A future refactor should promote it to the shared `constellation_connector` SDK.

