# Apple Calendar (iCloud CalDAV) — Capability Schema

- **Provider:** `apple-calendar`
- **Transport:** HTTP/1.1 + WebDAV (PROPFIND, PROPPATCH, REPORT, MKCALENDAR, MOVE, PUT, POST, DELETE) — `caldav.icloud.com`
- **Auth:** HTTP Basic with Apple ID + app-specific password (see `docs/agent-permissioning/apple.md`)
- **Body formats:** XML (WebDAV requests) + iCalendar RFC 5545 (event resources)

## Capabilities

| ID | Verb / target | Description |
|---|---|---|
| `apple_calendar.list_calendars` | PROPFIND `calendar-home-set` | Discover collections |
| `apple_calendar.list_events` | REPORT `calendar-query` | Time-windowed event list, optional `expand` |
| `apple_calendar.get_event` | GET `<event_url>` | Fetch single event ICS + ETag |
| `apple_calendar.create_event` | PUT iCalendar body, `If-None-Match: *` | Create event (UID derived) |
| `apple_calendar.update_event` | GET → mutate → PUT, `If-Match: <etag>` | Optimistic concurrency update |
| `apple_calendar.delete_event` | DELETE, optional `If-Match: <etag>` | Delete |
| `apple_calendar.sync_events` | REPORT `sync-collection` | Delta sync via sync-token |
| `apple_calendar.multiget_events` | REPORT `calendar-multiget` | Batch fetch by URL list |
| `apple_calendar.freebusy_query` | REPORT `free-busy-query` | Returns VFREEBUSY busy ranges |
| `apple_calendar.get_principal` | PROPFIND principal | Name, addresses, home set, inbox, outbox |
| `apple_calendar.get_calendar` | PROPFIND collection, `Depth: 0` | Properties, sync token, privileges |
| `apple_calendar.create_calendar` | MKCALENDAR | Create an event or task calendar |
| `apple_calendar.update_calendar` | PROPPATCH | Name, description, color, order |
| `apple_calendar.delete_calendar` | DELETE collection | Delete a calendar |
| `apple_calendar.search_events` | REPORT `calendar-query` + `text-match` | Search title, notes, location |
| `apple_calendar.import_event_ics` | PUT raw iCalendar, `If-None-Match: *` | Create from full ICS |
| `apple_calendar.move_event` | MOVE, `Destination`, `Overwrite: F` | Move between calendars |
| `apple_calendar.list_todos` | REPORT `calendar-query` (VTODO) | List tasks |
| `apple_calendar.create_todo` | PUT VTODO, `If-None-Match: *` | Create a task |
| `apple_calendar.update_todo` | GET, edit in place, PUT `If-Match` | Edit or complete a task |
| `apple_calendar.delete_todo` | GET (must be a VTODO), DELETE `If-Match` | Delete a task |
| `apple_calendar.list_inbox` | REPORT on schedule inbox | List iTIP messages |
| `apple_calendar.delete_inbox_item` | DELETE item under the schedule inbox | Clear a processed message |
| `apple_calendar.respond_to_invitation` | GET, set own PARTSTAT, PUT `If-Match` | Accept, decline, tentative |
| `apple_calendar.query_attendee_freebusy` | POST VFREEBUSY to schedule outbox | Other people's busy times |
| `apple_calendar.list_calendar_shares` | PROPFIND `cs:invite`, `Depth: 0` | Sharees, access, invite status, public link |
| `apple_calendar.share_calendar` | POST `cs:share` with `cs:set`, read 207 per address | Invite people (read or read-write) |
| `apple_calendar.unshare_calendar` | POST `cs:share` with `cs:remove`, read 207 per address | Remove sharees |
| `apple_calendar.publish_calendar` | POST `cs:publish-calendar`, then PROPFIND `cs:publish-url` | Make public, return link |
| `apple_calendar.unpublish_calendar` | POST `cs:unpublish-calendar` | Turn off public link |
| `apple_calendar.list_notifications` | PROPFIND notification collection, GET each item | Share invites and replies |
| `apple_calendar.reply_share_invite` | POST `cs:invite-reply` to home set | Accept or decline a share invite |
| `apple_calendar.delete_notification` | DELETE item under the notification collection | Clear a notification |

## Credentials

```json
{
  "username": "user@example.com",
  "password": "abcd-efgh-ijkl-mnop"
}
```

Either `username`/`apple_id` and `password`/`app_specific_password` are accepted
for the credential dict keys.

## Permissioning hinge

`calendar_url` is the collection scope. Resolver-bind it to `list_calendars`
output. All event-level capabilities require an explicit `calendar_url` or
`event_url` — there is no "primary" calendar concept in CalDAV.

## ETag semantics

- Every REPORT/GET response carries `getetag`.
- `update_event` and `delete_event` send the most recent etag as `If-Match`.
  A `412 Precondition Failed` indicates the resource changed under us.
- `create_event` sends `If-None-Match: *` to refuse overwriting an existing UID.

## Sync-token semantics

- `sync_events` returns an opaque `sync_token`.
- Pass it back on the next call to receive only changes since the last sync.
- A missing or invalid token causes the server to either reject the request or
  return a full enumeration — callers must handle both and fall back to
  `list_events` on `507 Insufficient Storage` / token-invalidated errors.

## Dependencies

Only `requests` (2.34.2). XML parsing uses `xml.etree.ElementTree` from stdlib.
iCalendar (RFC 5545) is hand-rolled: builder for VEVENT, parser tolerant of
line-folding, and a freebusy extractor.
