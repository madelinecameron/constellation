# Outlook Calendar Connector Spec

**Provider ID:** `outlook_calendar`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowMicrosoftOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Read and write events on the user's Outlook / Microsoft 365 calendars via Microsoft Graph: list calendars, list events (master series or expanded `calendarView`), get/create/update/delete events, RSVP, run a `getSchedule` free/busy query across multiple users, and incremental sync via Graph delta queries. Supports auto-attaching Teams meetings on create.

## Provider config

```go
"outlook_calendar": {
    ID:              "outlook_calendar",
    DisplayName:     "Outlook Calendar",
    Description:     "Create and manage Outlook Calendar events",
    Category:        CategoryProductivity,
    AuthFlow:        FlowMicrosoftOAuth,
    ClientIDEnv:     "MS_CLIENT_ID",
    ClientSecretEnv: "MS_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Register an app in Microsoft Entra ID (Azure Portal → App registrations).
2. Set supported account type to "Accounts in any organizational directory and personal Microsoft accounts" (matches the `common` tenant).
3. Add `{host}/v1/integrations/outlook_calendar/connect/callback` as a Web redirect URI on the registration. Each Microsoft connector (`outlook`, `outlook_calendar`, `outlook_contacts`, `onedrive`, `teams`, `azure`) has its own callback path — list every one you intend to expose.
4. Add the delegated Microsoft Graph permissions: `Calendars.Read`, `Calendars.ReadWrite`, `MailboxSettings.Read`, `MailboxSettings.ReadWrite`, `User.Read`, `Calendars.Read.Shared`, `Calendars.ReadWrite.Shared`, `Group.Read.All`, `Group.ReadWrite.All`, `Place.Read.All`, and `offline_access`. `Group.*` and `Place.Read.All` need tenant admin consent and do not work for personal Microsoft accounts; grant admin consent if the operator targets work/school tenants.
5. Populate `MS_CLIENT_ID` and `MS_CLIENT_SECRET`. Optionally set `MS_TENANT` (defaults to `common`) and `MS_TIMEZONE` to bias the `Prefer: outlook.timezone` header globally.

## Capabilities

Base URL: `https://graph.microsoft.com/v1.0`. Payloads are JSON. Datetimes are ISO 8601 strings + a separate `timeZone` field (IANA or Windows tz).

Adapter-set default `$select` projection: `id,subject,bodyPreview,organizer,attendees,start,end,location,isAllDay,isCancelled,isOrganizer,recurrence,seriesMasterId,type,showAs,sensitivity,onlineMeetingUrl,webLink,categories`.

### `outlook_calendar.list_calendars`
- **Description:** List the user's calendars.
- **HTTP:** `GET /me/calendars`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"top": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50}}}
  ```
- **Returns:** `{ calendars: [{id, name, color, is_default, can_edit, owner}] }`

### `outlook_calendar.list_events`
- **Description:** List events on a calendar (master series, recurrences **not** expanded).
- **HTTP:** `GET /me/events` or `GET /me/calendars/{calendar_id}/events`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_id": {"type": "string"}, "top": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50}, "skip": {"type": "integer", "minimum": 0}, "filter": {"type": "string"}, "orderby": {"type": "string"}, "select": {"type": "string"}, "timezone": {"type": "string"}}}
  ```
- **Returns:** `{ events: [...], next_link }`

### `outlook_calendar.calendar_view`
- **Description:** List events in a window with recurrences expanded into instances.
- **HTTP:** `GET /me/calendarView` or `GET /me/calendars/{calendar_id}/calendarView`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"calendar_id": {"type": "string"}, "start_datetime": {"type": "string"}, "end_datetime": {"type": "string"}, "top": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100}, "select": {"type": "string"}, "timezone": {"type": "string"}}, "required": ["start_datetime", "end_datetime"]}
  ```
- **Returns:** `{ events: [...], next_link }`

### `outlook_calendar.get_event`
- **Description:** Fetch a single event with full body and recurrence.
- **HTTP:** `GET /me/events/{event_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "timezone": {"type": "string"}}, "required": ["event_id"]}
  ```
- **Returns:** `{ event: {...full..., body, recurrence} }`

### `outlook_calendar.create_event`
- **Description:** Create a calendar event. `online_meeting: true` adds a Teams meeting (`onlineMeetingProvider: teamsForBusiness`).
- **HTTP:** `POST /me/events` or `POST /me/calendars/{calendar_id}/events`
- **Parameter schema:** see `capabilities.py` — `subject` (required), `start_datetime`/`end_datetime` (required), `timezone`, `is_all_day`, `body` + `body_type` (`Text`/`HTML`), `location`, `attendees` (string emails or `{email, type: required|optional|resource}`), `categories`, `show_as`, `sensitivity`, `online_meeting`, `recurrence` (Graph `patternedRecurrence`), `importance`, `is_reminder_on`, `reminder_minutes_before_start`, `allow_new_time_proposals`, `response_requested`, `hide_attendees`, `transaction_id`.
- **Idempotency:** pass a unique `transaction_id` (sent as Graph `transactionId`) so a retried create returns the existing event instead of creating a duplicate.
- **Returns:** `{ event: {...full...} }`

### `outlook_calendar.update_event`
- **Description:** Patch fields on an existing event (PATCH semantics).
- **HTTP:** `PATCH /me/events/{event_id}`
- **Parameter schema:** subset of `create_event` fields (except `transaction_id`) + `event_id` (required).
- **Returns:** `{ event: {...full...} }`

### `outlook_calendar.delete_event`
- **Description:** Delete an event.
- **HTTP:** `DELETE /me/events/{event_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}}, "required": ["event_id"]}
  ```
- **Returns:** `{ deleted: true, event_id }`

### `outlook_calendar.respond_event`
- **Description:** Accept, tentatively accept, or decline an invitation.
- **HTTP:** `POST /me/events/{event_id}/{accept|tentativelyAccept|decline}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "response": {"type": "string", "enum": ["accept", "tentative", "decline"]}, "comment": {"type": "string"}, "send_response": {"type": "boolean", "default": true}, "proposed_start_datetime": {"type": "string"}, "proposed_end_datetime": {"type": "string"}, "timezone": {"type": "string"}}, "required": ["event_id", "response"]}
  ```
- **Propose new time:** with `tentative` or `decline`, pass both `proposed_start_datetime` and `proposed_end_datetime` to send Graph `proposedNewTime`. Requires `send_response: true`.
- **Returns:** `{ responded: true, response }`

### `outlook_calendar.get_schedule`
- **Description:** Free/busy lookup across one or more users' calendars.
- **HTTP:** `POST /me/calendar/getSchedule`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"schedules": {"type": "array", "items": {"type": "string"}, "minItems": 1, "description": "Email addresses to query"}, "start_datetime": {"type": "string"}, "end_datetime": {"type": "string"}, "timezone": {"type": "string"}, "availability_view_interval": {"type": "integer", "minimum": 5, "maximum": 1440, "default": 30}}, "required": ["schedules", "start_datetime", "end_datetime"]}
  ```
- **Returns:** `{ schedules: [...] }`

### `outlook_calendar.list_instances`
- **Description:** List instances of a recurring event series in a window (expanded occurrences).
- **HTTP:** `GET /me/events/{event_id}/instances?startDateTime=...&endDateTime=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "start_datetime": {"type": "string"}, "end_datetime": {"type": "string"}, "top": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100}, "select": {"type": "string"}, "timezone": {"type": "string"}}, "required": ["event_id", "start_datetime", "end_datetime"]}
  ```
- **Returns:** `{ events: [...], next_link }`

### `outlook_calendar.forward_event`
- **Description:** Forward an existing event to another set of recipients.
- **HTTP:** `POST /me/events/{event_id}/forward`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "to_recipients": {"type": "array", "items": {"type": "string"}, "minItems": 1}, "comment": {"type": "string"}}, "required": ["event_id", "to_recipients"]}
  ```
- **Returns:** `{ forwarded: true, event_id }`

### `outlook_calendar.cancel_event`
- **Description:** Cancel a meeting the user organizes (sends cancellation notice to attendees; distinct from `delete_event`).
- **HTTP:** `POST /me/events/{event_id}/cancel`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"event_id": {"type": "string"}, "comment": {"type": "string"}}, "required": ["event_id"]}
  ```
- **Returns:** `{ cancelled: true, event_id }`

### `outlook_calendar.find_meeting_times`
- **Description:** Suggest meeting times across attendees given a duration and constraints.
- **HTTP:** `POST /me/findMeetingTimes`
- **Scope:** `Calendars.Read.Shared`. Work or school accounts only; Graph does not support this call for personal Microsoft accounts.
- **Parameter schema:** `attendees[]` (required), `time_constraint`, `meeting_duration` (ISO 8601, e.g. `PT1H`), `max_candidates`, `location_constraint`, `minimum_attendee_percentage`.
- **Returns:** `{ meeting_time_suggestions: [{confidence, attendee_availability, meeting_time_slot}] }`

### `outlook_calendar.delta_events`
- **Description:** Incremental sync of events in a window via Graph delta query.
- **HTTP:** `GET /me/calendarView/delta?startDateTime=...&endDateTime=...` (initial) or follow the prior `next_delta_link`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"start_datetime": {"type": "string"}, "end_datetime": {"type": "string"}, "delta_link": {"type": "string"}, "timezone": {"type": "string"}}}
  ```
- **Returns:** `{ events: [...], next_delta_link }`

### Extended capabilities

All paths are relative to `https://graph.microsoft.com/v1.0`. ID path segments are URL-escaped. Full parameter schemas live in `capabilities.py`.

| Capability | HTTP | Scope | Destructive | Returns |
|---|---|---|---|---|
| `permanent_delete_event` | `POST /me/events/{event_id}/permanentDelete` | Calendars.ReadWrite | yes | `{permanently_deleted, event_id}` |
| `dismiss_reminder` | `POST /me/events/{event_id}/dismissReminder` | Calendars.ReadWrite | yes | `{dismissed, event_id}` |
| `snooze_reminder` | `POST /me/events/{event_id}/snoozeReminder` | Calendars.ReadWrite | yes | `{snoozed, event_id}` |
| `list_reminders` | `GET /me/reminderView(startDateTime='..',endDateTime='..')` | Calendars.Read | no | `{reminders: [{event_id, subject, web_link, start, end, location, fire_time}]}` |
| `get_calendar` | `GET /me/calendar` or `/me/calendars/{calendar_id}` | Calendars.Read | no | `{calendar}` |
| `create_calendar` | `POST /me/calendars` or `/me/calendarGroups/{calendar_group_id}/calendars` | Calendars.ReadWrite | yes | `{calendar}` |
| `update_calendar` | `PATCH /me/calendars/{calendar_id}` | Calendars.ReadWrite | yes | `{calendar}` |
| `delete_calendar` | `DELETE /me/calendars/{calendar_id}` | Calendars.ReadWrite | yes | `{deleted, calendar_id}` |
| `permanent_delete_calendar` | `POST /me/calendars/{calendar_id}/permanentDelete` | Calendars.ReadWrite | yes | `{permanently_deleted, calendar_id}` |
| `delta_calendars` | `GET /me/calendars/delta` or prior `next_delta_link` | Calendars.Read | no | `{calendars, next_delta_link}`; removed entries are `{id, removed: true}` |
| `list_calendar_groups` | `GET /me/calendarGroups` | Calendars.Read | no | `{calendar_groups: [{id, name, class_id}], next_link}` |
| `get_calendar_group` | `GET /me/calendarGroups/{calendar_group_id}` | Calendars.Read | no | `{calendar_group}` |
| `create_calendar_group` | `POST /me/calendarGroups` | Calendars.ReadWrite | yes | `{calendar_group}` |
| `update_calendar_group` | `PATCH /me/calendarGroups/{calendar_group_id}` | Calendars.ReadWrite | yes | `{calendar_group}` |
| `delete_calendar_group` | `DELETE /me/calendarGroups/{calendar_group_id}` | Calendars.ReadWrite | yes | `{deleted, calendar_group_id}` |
| `list_calendar_group_calendars` | `GET /me/calendarGroups/{calendar_group_id}/calendars` | Calendars.Read | no | `{calendars, next_link}` |
| `list_calendar_permissions` | `GET /me/calendar(s/{calendar_id})/calendarPermissions` | Calendars.Read | no | `{permissions: [{id, email, role, allowed_roles, is_inside_organization, is_removable}]}` |
| `get_calendar_permission` | `GET .../calendarPermissions/{permission_id}` | Calendars.Read | no | `{permission}` |
| `create_calendar_permission` | `POST .../calendarPermissions` | Calendars.ReadWrite | yes | `{permission}` |
| `update_calendar_permission` | `PATCH .../calendarPermissions/{permission_id}` (role only) | Calendars.ReadWrite | yes | `{permission}` |
| `delete_calendar_permission` | `DELETE .../calendarPermissions/{permission_id}` | Calendars.ReadWrite | yes | `{deleted, permission_id}` |
| `list_event_attachments` | `GET /me/events/{event_id}/attachments` (metadata `$select`) | Calendars.Read | no | `{attachments: [{id, name, kind, content_type, size, is_inline, last_modified}]}` |
| `get_event_attachment` | `GET /me/events/{event_id}/attachments/{attachment_id}` | Calendars.Read | no | `{attachment}` with `content_base64` |
| `add_event_attachment` | `POST /me/events/{event_id}/attachments` | Calendars.ReadWrite | yes | `{attachment}`; file attachments only (base64, max 3 MB) |
| `delete_event_attachment` | `DELETE /me/events/{event_id}/attachments/{attachment_id}` | Calendars.ReadWrite | yes | `{deleted, attachment_id}` |
| `create_event_extension` | `POST /me/events/{event_id}/extensions` | Calendars.ReadWrite | yes | `{extension: {id, extension_name, data}}` |
| `get_event_extension` | `GET /me/events/{event_id}/extensions/{extension_name}` | Calendars.Read | no | `{extension}` |
| `update_event_extension` | `PATCH /me/events/{event_id}/extensions/{extension_name}` | Calendars.ReadWrite | yes | `{extension}` |
| `delete_event_extension` | `DELETE /me/events/{event_id}/extensions/{extension_name}` | Calendars.ReadWrite | yes | `{deleted, extension_name}` |
| `list_categories` | `GET /me/outlook/masterCategories` | MailboxSettings.Read | no | `{categories: [{id, display_name, color}]}` |
| `get_category` | `GET /me/outlook/masterCategories/{category_id}` | MailboxSettings.Read | no | `{category}` |
| `create_category` | `POST /me/outlook/masterCategories` | MailboxSettings.ReadWrite | yes | `{category}` |
| `update_category` | `PATCH /me/outlook/masterCategories/{category_id}` (color only) | MailboxSettings.ReadWrite | yes | `{category}` |
| `delete_category` | `DELETE /me/outlook/masterCategories/{category_id}` | MailboxSettings.ReadWrite | yes | `{deleted, category_id}` |
| `get_mailbox_settings` | `GET /me/mailboxSettings?$select=timeZone,workingHours,dateFormat,timeFormat,language,delegateMeetingMessageDeliveryOptions` | MailboxSettings.Read | no | `{mailbox_settings: {time_zone, date_format, time_format, language, delegate_meeting_message_delivery, working_hours}}` |
| `update_mailbox_settings` | `PATCH /me/mailboxSettings` (timeZone, workingHours, delegateMeetingMessageDeliveryOptions) | MailboxSettings.ReadWrite | yes | `{mailbox_settings}` |
| `list_time_zones` | `GET /me/outlook/supportedTimeZones` (optionally `(TimeZoneStandard=...'Iana')`) | User.Read | no | `{time_zones: [{alias, display_name}]}` |
| `get_me` | `GET /me` | User.Read | no | `{user: {id, display_name, email, user_principal_name, preferred_language}}` |
| `list_supported_languages` | `GET /me/outlook/supportedLanguages` | User.Read | no | `{languages: [{locale, display_name}]}` |
| `list_shared_calendars` | `GET /users/{user_id}/calendars` | Calendars.Read.Shared | no | `{calendars, next_link}` |
| `get_shared_calendar` | `GET /users/{user_id}/calendar` or `/users/{user_id}/calendars/{calendar_id}` | Calendars.Read.Shared | no | `{calendar}` |
| `list_shared_events` | `GET /users/{user_id}/calendar(s/{calendar_id})/events` | Calendars.Read.Shared | no | `{events, next_link}` |
| `shared_calendar_view` | `GET /users/{user_id}/calendar(s/{calendar_id})/calendarView` | Calendars.Read.Shared | no | `{events, next_link}` |
| `get_shared_event` | `GET /users/{user_id}/events/{event_id}` | Calendars.Read.Shared | no | `{event}` |
| `delta_shared_events` | `GET /users/{user_id}/calendarView/delta` or prior `next_delta_link` | Calendars.Read.Shared | no | `{events, next_delta_link}` |
| `create_shared_event` | `POST /users/{user_id}/calendar(s/{calendar_id})/events` | Calendars.ReadWrite.Shared | yes | `{event}`; accepts `transaction_id` |
| `update_shared_event` | `PATCH /users/{user_id}/events/{event_id}` | Calendars.ReadWrite.Shared | yes | `{event}` |
| `delete_shared_event` | `DELETE /users/{user_id}/events/{event_id}` | Calendars.ReadWrite.Shared | yes | `{deleted, event_id}` |
| `respond_shared_event` | `POST /users/{user_id}/events/{event_id}/{accept,tentativelyAccept,decline}` | Calendars.ReadWrite.Shared | yes | `{responded, response}`; same params as `respond_event` |
| `cancel_shared_event` | `POST /users/{user_id}/events/{event_id}/cancel` | Calendars.ReadWrite.Shared | yes | `{cancelled, event_id}` |
| `forward_shared_event` | `POST /users/{user_id}/events/{event_id}/forward` | Calendars.ReadWrite.Shared | yes | `{forwarded, event_id}` |
| `list_groups` | `GET /me/memberOf/microsoft.graph.group` (`ConsistencyLevel: eventual`), Microsoft 365 groups only | User.Read | no | `{groups: [{id, display_name, mail, description}], next_link}` |
| `get_group_calendar` | `GET /groups/{group_id}/calendar` | Group.Read.All | no | `{calendar}` |
| `list_group_events` | `GET /groups/{group_id}/events` | Group.Read.All | no | `{events, next_link}` |
| `group_calendar_view` | `GET /groups/{group_id}/calendarView` | Group.Read.All | no | `{events, next_link}` |
| `get_group_event` | `GET /groups/{group_id}/events/{event_id}` | Group.Read.All | no | `{event}` |
| `create_group_event` | `POST /groups/{group_id}/events` | Group.ReadWrite.All | yes | `{event}`; accepts `transaction_id` |
| `update_group_event` | `PATCH /groups/{group_id}/events/{event_id}` | Group.ReadWrite.All | yes | `{event}` |
| `delete_group_event` | `DELETE /groups/{group_id}/events/{event_id}` | Group.ReadWrite.All | yes | `{deleted, event_id}` |
| `list_places` | `GET /places/microsoft.graph.{room,roomlist,workspace,building,floor,section,desk}` | Place.Read.All | no | `{places: [{id, kind, display_name, email, capacity, building, floor_number, ...}], next_link}` |
| `list_room_list_places` | `GET /places/{room_list_email}/microsoft.graph.roomlist/{rooms,workspaces}` | Place.Read.All | no | `{places, next_link}` |
| `get_place` | `GET /places/{place_id}` (ID or email) | Place.Read.All | no | `{place}` |

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `https://graph.microsoft.com/Calendars.Read` (+ `offline_access`) | on | `list_calendars`, `list_events`, `calendar_view`, `get_event`, `get_schedule`, `delta_events`, `list_instances`, `list_reminders`, `get_calendar`, `delta_calendars`, `list_calendar_groups`, `get_calendar_group`, `list_calendar_group_calendars`, `list_calendar_permissions`, `get_calendar_permission`, `list_event_attachments`, `get_event_attachment`, `get_event_extension` |
| `https://graph.microsoft.com/Calendars.ReadWrite` (+ `offline_access`) | off | `create_event`, `update_event`, `delete_event`, `respond_event`, `forward_event`, `cancel_event`, `permanent_delete_event`, `dismiss_reminder`, `snooze_reminder`, `create_calendar`, `update_calendar`, `delete_calendar`, `permanent_delete_calendar`, `create_calendar_group`, `update_calendar_group`, `delete_calendar_group`, `create_calendar_permission`, `update_calendar_permission`, `delete_calendar_permission`, `add_event_attachment`, `delete_event_attachment`, `create_event_extension`, `update_event_extension`, `delete_event_extension` |
| `https://graph.microsoft.com/MailboxSettings.Read` (+ `offline_access`) | off | `list_categories`, `get_category`, `get_mailbox_settings` |
| `https://graph.microsoft.com/MailboxSettings.ReadWrite` (+ `offline_access`) | off | `create_category`, `update_category`, `delete_category`, `update_mailbox_settings` |
| `https://graph.microsoft.com/User.Read` (+ `offline_access`) | on | `get_me`, `list_time_zones`, `list_supported_languages`, `list_groups` |
| `https://graph.microsoft.com/Calendars.Read.Shared` (+ `offline_access`) | off | `find_meeting_times` (work or school only), `list_shared_calendars`, `get_shared_calendar`, `list_shared_events`, `shared_calendar_view`, `get_shared_event`, `delta_shared_events` |
| `https://graph.microsoft.com/Calendars.ReadWrite.Shared` (+ `offline_access`) | off | `create_shared_event`, `update_shared_event`, `delete_shared_event`, `respond_shared_event`, `cancel_shared_event`, `forward_shared_event` |
| `https://graph.microsoft.com/Group.Read.All` (+ `offline_access`), admin consent | off | `get_group_calendar`, `list_group_events`, `group_calendar_view`, `get_group_event` |
| `https://graph.microsoft.com/Group.ReadWrite.All` (+ `offline_access`), admin consent | off | `create_group_event`, `update_group_event`, `delete_group_event` |
| `https://graph.microsoft.com/Place.Read.All` (+ `offline_access`), admin consent | off | `list_places`, `list_room_list_places`, `get_place` |

## Verify method

**Probe:** `verify()` runs `outlook_calendar.list_calendars` once with `top=1` (`GET https://graph.microsoft.com/v1.0/me/calendars?$top=1`). It succeeds for any account with `Calendars.Read`. No other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowMicrosoftOAuth` refresh runs before verify; a revoked refresh token surfaces here as `INVALID_TOKEN`.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (`Calendars.Read` consent revoked).
- 429 → `RATE_LIMITED` (transient; Graph returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Time zone is critical.** Graph returns event times in UTC unless `Prefer: outlook.timezone="<IANA or Windows>"` is set. The adapter sends this header from the `timezone` param (or the operator-wide `MS_TIMEZONE`). Both IANA (`Europe/Copenhagen`) and Windows (`W. Europe Standard Time`) names are accepted.
- **`list_events` vs `calendar_view`.** `list_events` returns master series objects (recurrences not inflated). `calendar_view` expands recurrences into instances within the window — the right capability for "what's on my calendar Tuesday?".
- **`$search` forbids `$orderby`.** The adapter does not enforce this on calendar (only on contacts); supply one or the other.
- **Teams meetings.** `online_meeting: true` sets `isOnlineMeeting=true` and defaults `onlineMeetingProvider=teamsForBusiness`. Personal MSA accounts can't host Teams meetings — Graph returns 403 in that case.
- **Delta paging.** Graph delta queries can return either `@odata.nextLink` (more pages now) or `@odata.deltaLink` (paging done; resume later). The SDK wrapper aggregates pages and surfaces the final `next_delta_link`.
- **`getSchedule` quirks.** Returns an `availabilityView` string where each character represents one slot at the `availability_view_interval` cadence (0=free, 1=tentative, 2=busy, 3=oof, 4=workingElsewhere). Surface as-is; the agent can decode.
- **Recurrence patterns** use Graph's structured `recurrence` object (`pattern` + `range`), **not** RRULE strings — different from Google Calendar. Pass the object as `recurrence` on `create_event` / `update_event`.
- **Delta links are pinned to their endpoint.** A `delta_link` must be a `https://graph.microsoft.com/v1.0` link to the endpoint the capability syncs (`/me/calendarView/delta`, `/me/calendars/delta`, or `/users/{id}/calendarView/delta`), with only `$deltatoken`, `$skiptoken`, `startDateTime` and `endDateTime` in the query. Anything else is rejected, so a link cannot reach another Graph resource with the bearer token.
- **Window datetimes are validated and URL-encoded** on the initial delta call, so offsets like `+02:00` reach Graph intact.
- **Attachments.** `add_event_attachment` accepts file content up to 3 MB inline. Larger files need Graph upload sessions, which this connector does not expose.
- **Shared and delegated calendars.** `*_shared_*` capabilities address another user's mailbox by `user_id` (email or object ID). The owner must have shared the calendar or granted delegate access; Graph returns 403 or 404 otherwise. Shared calendars the user has accepted also appear in `list_calendars` with a foreign `owner`.
- **Group calendars and places** only work for work/school accounts in tenants where an admin consented to `Group.*` or `Place.Read.All`. `list_groups` keeps Microsoft 365 (Unified) groups only, since other group types have no calendar. Room lists address their rooms by email, not ID.
- **Not covered.** Per-calendar event delta (Graph v1.0 only offers `/me` and `/users/{id}` calendarView delta), change-notification subscriptions (need a public webhook), online meetings (Teams connector), place updates (`Place.ReadWrite.All`, Exchange admin), legacy extended properties, link (reference) attachments (Graph v1.0 `referenceAttachment` supports only get and delete), and respond/cancel/forward on group events (group events are not invitations to the user).
- **Throttling.** Graph enforces per-tenant + per-user throttles; 429 includes `Retry-After`. Long-running batches need to honor it.

