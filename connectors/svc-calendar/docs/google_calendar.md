# Google Calendar Connector Spec

**Provider ID:** `google_calendar`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGoogleOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Read and write events on the user's Google calendars: enumerate the calendar list, list/search events with time-window and sync-token semantics, create/update/delete events (including all-day, recurring, attendees, and Google Meet conferences), move events between calendars, RSVP to invitations, and run free/busy queries. Backed by Calendar v3.

## Provider config

```go
"google_calendar": {
    ID:              "google_calendar",
    DisplayName:     "Google Calendar",
    Description:     "Create and manage Google Calendar events",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGoogleOAuth,
    ClientIDEnv:     "GOOGLE_CLIENT_ID",
    ClientSecretEnv: "GOOGLE_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. In Google Cloud Console, create (or reuse) an OAuth 2.0 Client ID of type "Web application".
2. Add `{host}/v1/integrations/google_calendar/connect/callback` to the authorized redirect URIs. The same `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` are reused across every Google connector (`google_calendar`, `google_contacts`, `gmail`, `google_drive`, `google_docs`, `google_meet`, `youtube`, `gcp`) — list every connector's callback URL on the OAuth client.
3. Add the `calendar.readonly`, `calendar.events`, `calendar.freebusy`, `calendar.acls`, `calendar.acls.readonly`, `calendar.settings.readonly`, `calendar.calendars`, and `calendar.calendarlist` scopes to the OAuth consent screen. Until the app is verified by Google, treat the project as "Testing" and add the connecting users as testers.
4. Populate `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in the operator env.
5. Google requires `access_type=offline` + `prompt=consent` on the first authorize call to receive a refresh token. The SDK's Google OAuth helper sets these automatically.

## Capabilities

Base URL: `https://www.googleapis.com/calendar/v3`. All payloads are JSON; datetimes are ISO 8601 with timezone or all-day `YYYY-MM-DD`.

### `google_calendar.list_calendars`
- **Description:** List the user's calendar list (subscribed + owned).
- **HTTP:** `GET /users/me/calendarList`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"max_results": {"type": "integer", "minimum": 1, "maximum": 250, "default": 10}, "page_token": {"type": "string"}, "show_hidden": {"type": "boolean"}, "show_deleted": {"type": "boolean"}}}
  ```
- **Returns:** `{ calendars: [{id, summary, description, timezone, color_id, background_color, foreground_color, primary, selected, access_role, default_reminders, deleted, hidden}], next_page_token, next_sync_token }`

### `google_calendar.list_events`
- **Description:** List events on a calendar with optional time window, text query, and ordering.
- **HTTP:** `GET /calendars/{calendar_id}/events`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_id": {"type": "string", "default": "primary"}, "time_min": {"type": "string"}, "time_max": {"type": "string"}, "q": {"type": "string"}, "max_results": {"type": "integer", "minimum": 1, "maximum": 2500, "default": 10}, "page_token": {"type": "string"}, "single_events": {"type": "boolean", "default": true}, "order_by": {"type": "string", "enum": ["startTime", "updated"]}, "show_deleted": {"type": "boolean"}, "updated_min": {"type": "string"}, "timezone": {"type": "string"}}}
  ```
- **Returns:** `{ events: [...], next_page_token, next_sync_token, summary, default_timezone }`

### `google_calendar.get_event`
- **Description:** Fetch a single event.
- **HTTP:** `GET /calendars/{calendar_id}/events/{event_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "calendar_id": {"type": "string", "default": "primary"}}, "required": ["event_id"]}
  ```
- **Returns:** `{ event: {...} }`

### `google_calendar.create_event`
- **Description:** Create an event. Accepts both timed (`start_datetime`/`end_datetime`) and all-day (`start_date`/`end_date`) shapes. `create_meet: true` attaches a fresh Google Meet conference.
- **HTTP:** `POST /calendars/{calendar_id}/events`
- **Parameter schema:** see `capabilities.py` — covers `summary` (required), `description`, `location`, `status`, start/end (datetime or date), `timezone`, `transparency`, `visibility`, `color_id`, `attendees`, `recurrence` (RRULE strings), `reminders`, `create_meet`, `conference_data`, `conference_data_version`, guest flags, `send_updates`.
- **Returns:** `{ event: {...} }`

### `google_calendar.update_event`
- **Description:** Patch fields on an event (PATCH semantics).
- **HTTP:** `PATCH /calendars/{calendar_id}/events/{event_id}`
- **Parameter schema:** subset of `create_event` fields plus `event_id` (required) and `send_updates`.
- **Returns:** `{ event: {...} }`

### `google_calendar.delete_event`
- **Description:** Delete an event.
- **HTTP:** `DELETE /calendars/{calendar_id}/events/{event_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "calendar_id": {"type": "string", "default": "primary"}, "send_updates": {"type": "string", "enum": ["all", "externalOnly", "none"]}}, "required": ["event_id"]}
  ```
- **Returns:** `{ deleted: true, event_id }`

### `google_calendar.move_event`
- **Description:** Move an event between calendars.
- **HTTP:** `POST /calendars/{calendar_id}/events/{event_id}/move?destination={destination_calendar_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "calendar_id": {"type": "string", "default": "primary"}, "destination_calendar_id": {"type": "string"}, "send_updates": {"type": "string", "enum": ["all", "externalOnly", "none"]}}, "required": ["event_id", "destination_calendar_id"]}
  ```
- **Returns:** `{ event: {...} }`

### `google_calendar.respond_event`
- **Description:** RSVP to an invitation by patching the attendees array. Defaults the target row to the attendee marked `self`; pass `email` to disambiguate.
- **HTTP:** `PATCH /calendars/{calendar_id}/events/{event_id}` (after a GET to merge attendees).
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "calendar_id": {"type": "string", "default": "primary"}, "response": {"type": "string", "enum": ["accepted", "tentative", "declined", "needsAction"]}, "email": {"type": "string"}, "comment": {"type": "string"}, "send_updates": {"type": "string", "enum": ["all", "externalOnly", "none"]}}, "required": ["event_id", "response"]}
  ```
- **Returns:** `{ event: {...} }`

### `google_calendar.free_busy`
- **Description:** Free/busy lookup across one or more calendars.
- **HTTP:** `POST /freeBusy`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"time_min": {"type": "string"}, "time_max": {"type": "string"}, "items": {"type": "array"}, "timezone": {"type": "string"}, "calendar_expansion_max": {"type": "integer", "minimum": 1, "maximum": 50}}, "required": ["time_min", "time_max"]}
  ```
- **Returns:** `{ calendars: { <id>: {busy: [...], errors: [...]} } }`

### `google_calendar.events_delta`
- **Description:** Incremental sync via `syncToken`. First call must include `time_min`; subsequent calls reuse `sync_token` from the prior response.
- **HTTP:** `GET /calendars/{calendar_id}/events?syncToken=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_id": {"type": "string", "default": "primary"}, "sync_token": {"type": "string"}, "time_min": {"type": "string"}, "time_max": {"type": "string"}, "max_results": {"type": "integer", "minimum": 1, "maximum": 2500, "default": 10}, "page_token": {"type": "string"}}}
  ```
- **Returns:** `{ events: [...], next_page_token, next_sync_token }`

### `google_calendar.list_instances`
- **Description:** Expand a recurring event into its instance occurrences.
- **HTTP:** `GET /calendars/{calendar_id}/events/{event_id}/instances`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "calendar_id": {"type": "string", "default": "primary"}, "time_min": {"type": "string"}, "time_max": {"type": "string"}, "max_results": {"type": "integer", "minimum": 1, "maximum": 2500, "default": 250}, "page_token": {"type": "string"}, "show_deleted": {"type": "boolean"}}, "required": ["event_id"]}
  ```
- **Returns:** `{ instances: [...], next_page_token }`

### `google_calendar.quick_add_event`
- **Description:** Create an event from a free-form text description (Google's NLP parser, e.g. "Lunch with Anya 1pm Friday").
- **HTTP:** `POST /calendars/{calendar_id}/events/quickAdd?text=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"text": {"type": "string"}, "calendar_id": {"type": "string", "default": "primary"}, "send_updates": {"type": "string", "enum": ["all", "externalOnly", "none"]}}, "required": ["text"]}
  ```
- **Returns:** `{ event: {...} }`

### `google_calendar.import_event`
- **Description:** Import a private copy of an existing event (preserves the original organizer; distinct from `create_event`). Re-importing the same `ical_uid` updates the copy.
- **HTTP:** `POST /calendars/{calendar_id}/events/import`
- **Parameter schema:** `ical_uid` (required), `summary`, `description`, `location`, start/end (datetime or date, required), `timezone`, `organizer_email`, `attendees`, `recurrence`, `status`, `transparency`, `visibility`, plus the event extras below.
- **Returns:** `{ event: {...} }`

### `google_calendar.watch_events`
- **Description:** Open a push notification channel that POSTs to `address` when events on the calendar change.
- **HTTP:** `POST /calendars/{calendar_id}/events/watch`
- **Parameter schema:** `calendar_id`, `channel_id*`, `address*` (must be `https://`), `token`, `ttl_seconds`, `single_events`, `show_deleted`, plus the event filters below.
- **Returns:** `{ channel: {id, resource_id, resource_uri, expiration} }` (the channel `token` is never echoed back)

### Event extras and filters
- `create_event`, `update_event` and `import_event` accept `extended_properties`, `attachments` (sets `supportsAttachments=true`), `source`, and `event_label_id` (sets `eventLabelVersion=1`, so Google uses the label instead of `color_id`; an empty string removes the label).
- `create_event` and `update_event` also accept `focus_time_properties`, `out_of_office_properties` and `working_location_properties`. Google imports only default events, so `import_event` does not take them.
- `create_event` accepts `event_type` (`default`, `birthday`, `focusTime`, `outOfOffice`, `workingLocation`) and `birthday_properties`. A birthday event needs `birthday_properties: {type: "birthday"}`, an all-day date and `RRULE:FREQ=YEARLY`. Google does not allow changing either field later, so `update_event` rejects both with `BAD_REQUEST`. `fromGmail` events cannot be created.
- `update_event` also accepts `transparency`, `visibility`, `color_id`, guest flags, `create_meet` and `conference_request_id` (sets `conferenceDataVersion=1`).
- `create_event` accepts `event_id`, a client-chosen base32hex ID. Retrying with the same ID returns 409 instead of creating a duplicate.
- `list_events` and `watch_events` accept `event_types`, `ical_uid`, `private_extended_property`, `shared_extended_property` (`name=value` strings), and `show_hidden_invitations`.
- `get_event` and `list_instances` accept `timezone`; `list_instances` accepts `original_start`.
- `list_calendars` accepts `min_access_role` and `sync_token`, but not both in one call (Google rejects role filters on sync requests); `list_acl` and `list_settings` accept `sync_token`.
- Events returned by every capability include `event_type`, `event_label_id`, `birthday_properties`, `attachments`, `extended_properties`, and the three event type property blocks.

### `google_calendar.get_calendar`
- **Description:** Fetch a calendar's metadata.
- **HTTP:** `GET /calendars/{calendar_id}`
- **Parameter schema:** `calendar_id` (default `primary`).
- **Returns:** `{ calendar: {id, summary, description, location, timezone, data_owner, conference_properties, label_properties, auto_accept_invitations} }`

### `google_calendar.create_calendar`
- **Description:** Create a secondary calendar.
- **HTTP:** `POST /calendars`
- **Parameter schema:** `summary*`, `description`, `location`, `timezone`, `label_properties`.
- **Returns:** `{ calendar: {...} }`

### `google_calendar.update_calendar`
- **Description:** Patch a calendar's metadata.
- **HTTP:** `PATCH /calendars/{calendar_id}`
- **Parameter schema:** `calendar_id*`, `summary`, `description`, `location`, `timezone`, `label_properties` (`{eventLabels: [{id, name, backgroundColor}]}`, replaces the whole list, max 200), `auto_accept_invitations` (resource calendars only).
- **Returns:** `{ calendar: {...} }`

### `google_calendar.delete_calendar`
- **Description:** Delete a secondary calendar and its events. `primary` is refused locally; use `clear_calendar`.
- **HTTP:** `DELETE /calendars/{calendar_id}`
- **Returns:** `{ deleted: true, calendar_id }`

### `google_calendar.clear_calendar`
- **Description:** Delete every event on the primary calendar (Google supports only `primary`).
- **HTTP:** `POST /calendars/primary/clear`
- **Returns:** `{ cleared: true, calendar_id }`

### `google_calendar.transfer_calendar_ownership`
- **Description:** Transfer a secondary calendar to another user in the same Workspace. The connected user must be a Workspace admin with the Manage Calendars privilege; the adapter always sends `useAdminAccess=true` (the only value Google accepts).
- **HTTP:** `POST /calendars/{calendar_id}/transferOwnership?newDataOwner=...&useAdminAccess=true`
- **Parameter schema:** `calendar_id*`, `new_data_owner*`.
- **Returns:** `{ transferred: true, calendar_id, new_data_owner }`

### `google_calendar.get_calendar_list_entry`
- **HTTP:** `GET /users/me/calendarList/{calendar_id}`
- **Returns:** `{ calendar: {...list_calendars entry shape, summary_override, location} }`

### `google_calendar.subscribe_calendar`
- **Description:** Add an existing calendar to the user's list.
- **HTTP:** `POST /users/me/calendarList` (adds `colorRgbFormat=true` when hex colors are set)
- **Parameter schema:** `calendar_id*`, `summary_override`, `color_id`, `background_color`, `foreground_color`, `hidden`, `selected`, `default_reminders`.
- **Returns:** `{ calendar: {...} }`

### `google_calendar.update_calendar_list_entry`
- **HTTP:** `PATCH /users/me/calendarList/{calendar_id}`
- **Parameter schema:** same fields as `subscribe_calendar`.
- **Returns:** `{ calendar: {...} }`

### `google_calendar.unsubscribe_calendar`
- **Description:** Remove a calendar from the list without deleting it.
- **HTTP:** `DELETE /users/me/calendarList/{calendar_id}`
- **Returns:** `{ removed: true, calendar_id }`

### `google_calendar.watch_calendar_list`
- **HTTP:** `POST /users/me/calendarList/watch`
- **Parameter schema:** channel fields, `min_access_role`, `show_hidden`, `show_deleted`.
- **Returns:** `{ channel: {...} }`

### `google_calendar.list_acl`
- **Description:** List access-control rules (ACL) for a calendar.
- **HTTP:** `GET /calendars/{calendar_id}/acl`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_id": {"type": "string", "default": "primary"}, "max_results": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100}, "page_token": {"type": "string"}, "show_deleted": {"type": "boolean"}}}
  ```
- **Returns:** `{ rules: [{id, scope: {type, value}, role}], next_page_token, next_sync_token }`

### `google_calendar.get_acl_rule`
- **HTTP:** `GET /calendars/{calendar_id}/acl/{rule_id}`
- **Returns:** `{ rule: {id, role, scope} }`

### `google_calendar.create_acl_rule`
- **Description:** Share a calendar. `scope_type` is `default` (public), `user`, `group`, or `domain`; `scope_value` is required unless `default`.
- **HTTP:** `POST /calendars/{calendar_id}/acl`
- **Parameter schema:** `calendar_id`, `role*`, `scope_type*`, `scope_value`, `send_notifications`.
- **Returns:** `{ rule: {...} }`

### `google_calendar.update_acl_rule`
- **HTTP:** `PATCH /calendars/{calendar_id}/acl/{rule_id}`
- **Parameter schema:** `calendar_id`, `rule_id*`, `role*`, `send_notifications`.
- **Returns:** `{ rule: {...} }`

### `google_calendar.delete_acl_rule`
- **HTTP:** `DELETE /calendars/{calendar_id}/acl/{rule_id}`
- **Returns:** `{ deleted: true, rule_id }`

### `google_calendar.watch_acl`
- **HTTP:** `POST /calendars/{calendar_id}/acl/watch`
- **Parameter schema:** `calendar_id`, channel fields, `show_deleted`.
- **Returns:** `{ channel: {...} }`

### `google_calendar.list_settings`
- **Description:** Read user-level calendar settings (default timezone, week start, locale, working hours).
- **HTTP:** `GET /users/me/settings`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"max_results": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100}, "page_token": {"type": "string"}}}
  ```
- **Returns:** `{ settings: [{id, value}], next_page_token, next_sync_token }`

### `google_calendar.list_colors`
- **Description:** Enumerate the calendar and event color palette (used by `color_id` on calendars/events).
- **HTTP:** `GET /colors`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ calendar: {<id>: {background, foreground}}, event: {<id>: {background, foreground}} }`

### `google_calendar.get_setting`
- **HTTP:** `GET /users/me/settings/{setting}`
- **Returns:** `{ setting: {id, value} }`

### `google_calendar.watch_settings`
- **HTTP:** `POST /users/me/settings/watch`
- **Parameter schema:** channel fields.
- **Returns:** `{ channel: {...} }`

### `google_calendar.stop_channel`
- **Description:** Stop a channel opened by any `watch_*` capability.
- **HTTP:** `POST /channels/stop`
- **Parameter schema:** `channel_id*`, `resource_id*` (both from the watch response).
- **Scope:** needs `calendar.readonly`, also for channels opened by `watch_acl` or `watch_settings`. Google accepts any Calendar scope here, but Constellation checks every scope in `required_scopes`, so a capability cannot declare alternatives. Keep the read-only toggle on if you use those watches.
- **Returns:** `{ stopped: true, channel_id }`

### Push notification channels
All `watch_*` capabilities take `channel_id` (unique, caller-chosen), `address` (HTTPS URL; non-HTTPS is rejected locally), optional `token` (echoed by Google in the `X-Goog-Channel-Token` header of each notification, never returned by the connector), and optional `ttl_seconds`. Channels expire; call watch again with a new `channel_id` before `expiration`.

### Not covered
- PUT `update` methods for events, calendars, calendar list entries and ACL rules. The PATCH capabilities cover the same fields.

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `https://www.googleapis.com/auth/calendar.readonly` | on | `list_calendars`, `list_events`, `get_event`, `events_delta`, `list_instances`, `list_colors`, `get_calendar`, `get_calendar_list_entry`, `watch_calendar_list`, `watch_events`, `stop_channel` |
| `https://www.googleapis.com/auth/calendar.freebusy` | on | `free_busy` |
| `https://www.googleapis.com/auth/calendar.events` | off | `create_event`, `update_event`, `delete_event`, `move_event`, `respond_event`, `quick_add_event`, `import_event` |
| `https://www.googleapis.com/auth/calendar.acls.readonly` | off | `list_acl`, `get_acl_rule`, `watch_acl` |
| `https://www.googleapis.com/auth/calendar.acls` | off | `create_acl_rule`, `update_acl_rule`, `delete_acl_rule` |
| `https://www.googleapis.com/auth/calendar.settings.readonly` | off | `list_settings`, `get_setting`, `watch_settings` |
| `https://www.googleapis.com/auth/calendar.calendars` | off | `create_calendar`, `update_calendar`, `delete_calendar`, `clear_calendar`, `transfer_calendar_ownership` |
| `https://www.googleapis.com/auth/calendar.calendarlist` | off | `subscribe_calendar`, `update_calendar_list_entry`, `unsubscribe_calendar` |

Every capability that creates, changes, deletes, or opens a notification channel is marked `destructive`.

## Verify method

**Probe:** `google_calendar.list_calendars` with `max_results=1` (`GET /users/me/calendarList?maxResults=1`). One request, no fallback. The OAuth client refreshes an expired access token first; a revoked refresh token surfaces as `INVALID_TOKEN`.

**Status mapping:** 2xx is verified. 401/403 is `INVALID_TOKEN`, 429 is `RATE_LIMITED`, anything else is `UPSTREAM_ERROR`.

## Provider notes

- **Singletons vs. recurrences.** `list_events` defaults to `singleEvents=true` so recurring events are expanded into instances. Pass `single_events=false` to receive the master series + exceptions. `events_delta` always sends `singleEvents=true`.
- **All-day events** use `start.date`/`end.date` (YYYY-MM-DD), where `end.date` is *exclusive*. Timed events use `start.dateTime`/`end.dateTime` with a `timeZone` field.
- **Timezone propagation.** The adapter copies the `timezone` param onto both `start` and `end`; if omitted, Google interprets the times in the calendar's default timezone.
- **`send_updates`.** Controls notification fan-out on create/update/delete with attendees. Default behavior on Google is `all`. The adapter passes through only when supplied — the caller should set `none` for silent automation.
- **Google Meet.** `create_meet: true` synthesizes a `conferenceData.createRequest` with a `hangoutsMeet` solution key. The `requestId` is `conference_request_id` when given, otherwise a fresh UUID, because Google ignores a create request that reuses an earlier ID. Requires `conferenceDataVersion=1` in the query (default in the schema). The returned `event.hangout_link` is the join URL.
- **Delta sync.** Google returns `nextSyncToken` only on the *final* page of the initial enumeration. Tokens expire after ~7 days of inactivity (`410 Gone`); fall back to a full enumeration with a fresh `time_min`.
- **Rate limit.** Google Calendar enforces per-user (~600 queries/minute) and per-project quotas. 429s carry `Retry-After`; honor it.
- **Recurrence** is a list of RRULE strings (RFC 5545). The adapter passes them through as-is.
- **Path escaping.** Calendar, event, ACL rule and setting IDs are percent-encoded as single path segments (holiday calendar IDs contain `#`). `.` and `..` are rejected.

