# Apple Contacts (iCloud CardDAV) — Capability Schema

- **Provider:** `apple-contacts`
- **Transport:** HTTP/1.1 + WebDAV (PROPFIND, REPORT, PUT, DELETE) — `contacts.icloud.com`
- **Auth:** HTTP Basic with Apple ID + app-specific password (see `docs/agent-permissioning/apple.md`)
- **Body formats:** XML (WebDAV requests) + vCard 3.0 (RFC 6350) for contact resources

## Capabilities

| ID | Verb / target | Description |
|---|---|---|
| `apple_contacts.list_addressbooks` | PROPFIND `addressbook-home-set` | Discover collections |
| `apple_contacts.list_contacts` | REPORT `addressbook-query` | Enumerate vCards |
| `apple_contacts.get_contact` | GET `<contact_url>` | Fetch single vCard + ETag |
| `apple_contacts.create_contact` | PUT vCard, `If-None-Match: *` | Create (UID derived) |
| `apple_contacts.update_contact` | GET → mutate → PUT, `If-Match: <etag>` | Optimistic concurrency update |
| `apple_contacts.delete_contact` | DELETE, optional `If-Match: <etag>` | Delete |
| `apple_contacts.search_contacts` | REPORT `addressbook-query` w/ `prop-filter` | Text-match on one or more fields, anyof/allof, optional limit |
| `apple_contacts.sync_contacts` | REPORT `sync-collection` | Delta sync via sync-token, optional limit and vCard bodies |
| `apple_contacts.multiget_contacts` | REPORT `addressbook-multiget` | Batch fetch by URL |
| `apple_contacts.get_principal` | PROPFIND `current-user-principal` → principal | Principal, home set, me card |
| `apple_contacts.get_addressbook` | PROPFIND Depth 0 on book | ctag, sync-token, size limits, privileges |
| `apple_contacts.get_me_card` | PROPFIND `cs:me-card` on home set | URL of the owner's own card |
| `apple_contacts.get_contact_photo` | GET `<contact_url>`, then GET an iCloud photo URI | Read `PHOTO` as base64 |
| `apple_contacts.set_contact_photo` | GET → replace `PHOTO` → PUT, `If-Match` | Embed base64 photo (max 1 MiB) |
| `apple_contacts.remove_contact_photo` | GET → drop `PHOTO` → PUT, `If-Match` | Remove photo |
| `apple_contacts.list_groups` | REPORT `addressbook-query`, partial `address-data`; groups picked out in the adapter | Group cards + member UIDs |
| `apple_contacts.get_group` | GET `<group_url>` | Single group |
| `apple_contacts.create_group` | PUT group vCard, `If-None-Match: *` | UID derived from name; a 412 on a same-name group returns it |
| `apple_contacts.update_group` | GET → replace `FN`/`N` → PUT, `If-Match` | Rename |
| `apple_contacts.delete_group` | GET → check group → DELETE, `If-Match` | Members kept |
| `apple_contacts.modify_group_members` | GET → rewrite `X-ADDRESSBOOKSERVER-MEMBER` → PUT | Add/remove member UIDs |

## Credentials

```json
{
  "username": "user@example.com",
  "password": "abcd-efgh-ijkl-mnop"
}
```

Either `username`/`apple_id` and `password`/`app_specific_password` are accepted as credential dict keys.

## Permissioning hinge

`addressbook_url` is the collection scope. Resolver-bind it to `list_addressbooks` output. All contact-level capabilities require an explicit `addressbook_url` or `contact_url` — there is no implicit "primary" address book.

## Credential host

Absolute URL params must point at the configured CardDAV host or an `https://` `*.icloud.com` host. Anything else is rejected with `BAD_REQUEST` before the Basic auth header is built.

## ETag semantics

- Every REPORT/GET response carries `getetag`.
- `update_contact` and `delete_contact` send the most recent etag as `If-Match`. A `412 Precondition Failed` means the resource changed under us.
- `create_contact` sends `If-None-Match: *` to refuse overwriting an existing UID.

## Groups

iCloud groups are vCards with `X-ADDRESSBOOKSERVER-KIND:group` and one `X-ADDRESSBOOKSERVER-MEMBER:urn:uuid:<uid>` line per member, stored in the same address book as contacts. Group edits patch only the affected lines and leave the rest of the card as is.

## Sync-token semantics

- `sync_contacts` returns an opaque `sync_token`.
- Pass it back on the next call to receive only changes since the last sync.
- Servers may invalidate tokens; callers must fall back to `list_contacts` on errors.
- With `limit`, a page that stops early returns `truncated: true`; call again with the new token until it is `false`.

## Dependencies

Only `requests` (2.34.2). XML parsing uses `xml.etree.ElementTree` from stdlib. vCard 3.0 is hand-rolled: builder, parser tolerant of line-folding, parameter handling for TYPE attributes.

## Shared WebDAV transport

The `WebDAVClient` helper class (`adapter.py`) is intentionally near-identical to the one in `svc-calendar/connector-apple` — same `propfind` / `report` / `put_resource` / `delete` / `get` / `parse_response` API. Future refactors should consider promoting it to the shared `constellation_connector` SDK.
