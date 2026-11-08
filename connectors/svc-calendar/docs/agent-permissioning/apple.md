# Apple Calendar (iCloud) — Agent Permissioning Field Catalog

- **Connector path:** `svc-calendar/connector-apple`
- **Provider docs reviewed:**
  - RFC 4791 (CalDAV), RFC 5545 (iCalendar), RFC 6638 (Scheduling Extensions)
  - https://developer.apple.com/library/archive/documentation/AppleApplications/Conceptual/CalendarServerProgGuide/CalDAVOverview/CalDAVOverview.html
- **Capabilities covered:** 33 (all capabilities in `connector-apple/capabilities.py`)

## Summary

Apple Calendar runs on iCloud's CalDAV service (`caldav.icloud.com`). There is no OAuth; agents authenticate with HTTP Basic using the user's Apple ID and an **app-specific password**. Apple accounts that have two-factor authentication enabled (the default for several years) **must** use an app-specific password — the account password itself is rejected on the CalDAV endpoint.

The permissioning hinge is **`calendar_url`**: a CalDAV collection URL like `https://p01-caldav.icloud.com/123456789/calendars/home/`. Users typically have multiple collections (Home, Work, Family, shared); a Resolver should bind agent policy to one or a small set. There is no notion of a "primary" calendar at the protocol level.

## Credential shape

```json
{
  "username": "user@example.com",
  "password": "<app-specific-password>"
}
```

Generate app-specific passwords at https://account.apple.com/. They cannot be inspected after creation. Revoke from the same page.

## Capabilities

### `apple_calendar.list_calendars` — Discover collections

No permissioning-relevant params. Source for the `calendar_url` binding.

**Plumbing / excluded**

`calendar_home_set` is a discovery shortcut; if absent the adapter walks `/.well-known/caldav` → principal → home set.

---

### `apple_calendar.list_events` — REPORT calendar-query

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Scope. | `allowlist` (resolver-bound) |
| `time_min` / `time_max` | Bound how much history the agent can read. | `range`, `format: date-time` |

---

### `apple_calendar.get_event` — Fetch by URL

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `event_url` | Must live under an allowed `calendar_url` prefix. | `regex-allowlist` |

---

### `apple_calendar.create_event` — PUT iCalendar

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Destination collection. | `allowlist` (resolver-bound) |
| `attendees` | Recipient surface — agents can invite people via iMTIP. | `regex-allowlist` (email domain) |
| `organizer` | Spoofable address; should be the authenticated user. | `regex-allowlist` |
| `dtstart` / `dtend` | Date-bound the agent's manipulation window. | `range`, `format: date-time` |
| `all_day` | Toggles DATE vs DATE-TIME semantics. | `bool-toggle` |
| `uid` | Caller-supplied UID can collide with an existing event; the adapter sends `If-None-Match: *` to refuse overwrite. | — |

**Plumbing / excluded**

`summary`, `description`, `location`.

---

### `apple_calendar.update_event` — GET → mutate → PUT

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `event_url` | Target. | `regex-allowlist` (calendar prefix) |
| `attendees` | Same as create. | `regex-allowlist` |

**Plumbing / excluded**

`etag` (optimistic concurrency token; auto-fetched when omitted), `summary`, `description`, `location`, `dtstart`, `dtend`, `all_day`.

---

### `apple_calendar.delete_event` — DELETE

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `event_url` | Target. | `regex-allowlist` (calendar prefix) |

**Plumbing / excluded**

`etag` (If-Match guard).

---

### `apple_calendar.sync_events` — REPORT sync-collection

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Scope. | `allowlist` (resolver-bound) |

**Plumbing / excluded**

`sync_token` (server-issued cursor; opaque).

---

### `apple_calendar.freebusy_query` — REPORT free-busy-query

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Scope. | `allowlist` (resolver-bound) |
| `time_min` / `time_max` | Window. | `range`, `format: date-time` |

---

### `apple_calendar.multiget_events` — REPORT calendar-multiget

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Scope. | `allowlist` (resolver-bound) |
| `event_urls` | Each URL must live under the allowed `calendar_url`. | `regex-allowlist` (calendar prefix) |

---

### `apple_calendar.get_principal` — PROPFIND principal

No permissioning-relevant params. Returns the user's addresses and the inbox, outbox and notification URLs that other capabilities use.

---

### `apple_calendar.get_calendar` — PROPFIND collection

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Scope. | `allowlist` (resolver-bound) |

---

### `apple_calendar.create_calendar` — MKCALENDAR

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_home_set` | Where the collection is created. Must be the user's own home set. | `allowlist` (resolver-bound to `get_principal`) |
| `components` | `VTODO` creates a task list, `VEVENT` an event calendar. | `enum` |

**Plumbing / excluded**

`name`, `calendar_id`, `description`, `color`, `order` (display only; `calendar_id` is validated as a URL slug).

---

### `apple_calendar.update_calendar` — PROPPATCH

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Which calendar is renamed or recolored. | `allowlist` (resolver-bound) |

**Plumbing / excluded**

`name`, `description`, `color`, `order`.

---

### `apple_calendar.delete_calendar` — DELETE collection

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Deletes the whole collection and every event in it. Irreversible. | `allowlist`; deny by default |

**Plumbing / excluded**

`etag` (If-Match guard).

---

### `apple_calendar.search_events` — REPORT calendar-query text-match

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Scope. | `allowlist` (resolver-bound) |
| `time_min` / `time_max` | Window. | `range`, `format: date-time` |

**Plumbing / excluded**

`query`, `field`.

---

### `apple_calendar.import_event_ics` — PUT raw iCalendar

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Destination collection. | `allowlist` (resolver-bound) |
| `ics` | Opaque body. `ATTENDEE` lines inside it make iCloud send invitations, so attendee policy on `create_event` does not apply here. | Grant only where any recipient is acceptable |

---

### `apple_calendar.move_event` — MOVE

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `event_url` | Source event. | `regex-allowlist` (calendar prefix) |
| `destination_calendar_url` | Target collection. Moving into a shared calendar exposes the event to its sharees. | `allowlist` (resolver-bound) |

**Plumbing / excluded**

`etag` (If-Match guard).

---

### `apple_calendar.list_todos` — REPORT calendar-query VTODO

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Task list scope. | `allowlist` (resolver-bound) |

**Plumbing / excluded**

`include_completed`.

---

### `apple_calendar.create_todo` — PUT VTODO

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Destination task list. | `allowlist` (resolver-bound) |

**Plumbing / excluded**

`summary`, `uid`, `description`, `due`, `priority`.

---

### `apple_calendar.update_todo` / `delete_todo` — GET then PUT or DELETE

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `todo_url` | Target task. The adapter refuses collection URLs and anything that is not a VTODO, but it does not know which task lists the agent may touch. | `regex-allowlist` (task `calendar_url` prefix) |

**Plumbing / excluded**

`etag`, `summary`, `description`, `due`, `priority`, `completed`.

---

### `apple_calendar.list_inbox` — REPORT on schedule inbox

No permissioning-relevant params. `schedule_inbox_url` is a discovery shortcut. Responses carry the full iTIP bodies of invitations and replies, so treat it as reading mail metadata.

---

### `apple_calendar.delete_inbox_item` — DELETE

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `item_url` | Item removed. The adapter only deletes direct children of the principal's schedule inbox. | `regex-allowlist` (`schedule_inbox_url` prefix) |

---

### `apple_calendar.respond_to_invitation` — PUT own PARTSTAT

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `event_url` | Which invitation is answered. iCloud emails the organizer. | `regex-allowlist` (calendar prefix) |
| `response` | `ACCEPTED`, `DECLINED` or `TENTATIVE`. | `enum` |
| `attendee_email` | Must be one of the user's own addresses; the adapter refuses others. | `regex-allowlist` (user's domains) |

**Plumbing / excluded**

`etag`.

---

### `apple_calendar.query_attendee_freebusy` — POST VFREEBUSY to outbox

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `attendees` | Whose busy times are read. Reaches people outside the account. | `regex-allowlist` (email domain) |
| `time_min` / `time_max` | Window. | `range`, `format: date-time` |
| `organizer` | Sent as the requester. Should be the authenticated user. | `regex-allowlist` |

**Plumbing / excluded**

`schedule_outbox_url` (discovery shortcut).

---

### `apple_calendar.list_calendar_shares` — PROPFIND cs:invite

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Scope. Response lists sharee email addresses. | `allowlist` (resolver-bound) |

---

### `apple_calendar.share_calendar` — POST cs:share set

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Which calendar is exposed. | `allowlist` (resolver-bound) |
| `sharees[].email` | Recipient of the calendar and of an iCloud invite email. | `regex-allowlist` (email domain) |
| `sharees[].access` | `read-write` lets the sharee edit and delete events. | `enum: [read]` for most agents |

**Plumbing / excluded**

`sharees[].name`, `summary` (display text only).

---

### `apple_calendar.unshare_calendar` — POST cs:share remove

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Scope. | `allowlist` (resolver-bound) |
| `emails` | Who loses access. | `regex-allowlist` (email domain) |

---

### `apple_calendar.publish_calendar` / `unpublish_calendar` — POST cs:publish-calendar

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `calendar_url` | Publishing makes every event readable by anyone with the link. | `allowlist`; deny by default |

---

### `apple_calendar.list_notifications` — notification collection

No permissioning-relevant params. `notification_url` is a discovery shortcut and `limit` caps work. Source for `notification_item_url`.

---

### `apple_calendar.reply_share_invite` — POST cs:invite-reply

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `notification_item_url` | Which invitation is answered. Resolver-bind to `list_notifications`. | `allowlist` (resolver-bound) |
| `response` | `accepted` adds someone else's calendar to the account. | `enum` |

**Plumbing / excluded**

`summary` (local name for the shared calendar), `calendar_home_set` (discovery shortcut).

---

### `apple_calendar.delete_notification` — DELETE

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `notification_item_url` | Item removed. The adapter only deletes direct children of the principal's notification collection. Resolver-bind to `list_notifications`. | `allowlist` (resolver-bound) |

---

## Cross-capability themes

- **`calendar_url` is the universal hinge.** Resolver-bind to `list_calendars`. Unlike Google, there is no `primary` literal — every event capability needs an explicit collection URL.
- **`event_url` is runtime-issued** by `list_events` or `sync_events`. Policy should constrain it to a `calendar_url` prefix.
- **App-specific passwords are the credential.** Document this loudly in the OAuth-replacement onboarding step; a normal Apple ID password will fail with `401 Unauthorized` on accounts protected by 2FA (the default since 2015).
- **Recipient surface is `attendees` + `organizer`, plus `sharees[].email` on `share_calendar`, `attendees` on `query_attendee_freebusy`, and any `ATTENDEE` inside `import_event_ics.ics`.** Domain allowlist via regex.
- **iCalendar bodies are opaque blobs** at the policy layer. `raw_ics` is included in responses for callers that need to render notes/extra fields; redact at the policy layer for sensitive deployments.
- **Sync tokens can be invalidated** by the server. Callers must fall back to `list_events` on `507 Insufficient Storage` or any error that mentions the token.
