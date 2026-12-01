# Apple Contacts (iCloud) Connector Spec

**Provider ID:** `apple_contacts`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Read and edit iCloud contacts via CardDAV (RFC 6352) against `contacts.icloud.com`. Discovers the user's addressbook-home-set, lists address books, enumerates contacts, fetches/creates/updates/deletes contacts as vCard 3.0 (RFC 6350) bodies, runs prop-filter searches (FN/EMAIL/TEL/N/ORG), and supports incremental sync via WebDAV `sync-collection` tokens. Authenticated by Apple ID + app-specific password (no OAuth).

## Provider config

```go
"apple_contacts": {
    ID:          "apple_contacts",
    DisplayName: "Apple Contacts (iCloud)",
    Description: "Read and edit iCloud contacts via CardDAV",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "apple_id"},
        {Name: "app_specific_password", HelpText: "Generate an app-specific password at appleid.apple.com → Sign-In and Security; your normal iCloud password won't work.", DocURL: "https://support.apple.com/en-us/HT204397"},
    },
},
```

## Auth setup (operator notes)

No platform setup. Credentials are user-issued. Same flow as the Apple Calendar connector:

1. Sign in at https://appleid.apple.com → **Sign-In and Security** → **App-Specific Passwords** → **Generate Password**.
2. Label it (e.g. "Constellation") and copy the `xxxx-xxxx-xxxx-xxxx` password.
3. Paste their Apple ID + the app-specific password into the Connect modal.

Modern iCloud accounts have 2FA on; CardDAV refuses the regular Apple ID password. `APPLE_CARDDAV_HOST` env var can override the upstream host for testing (default `https://contacts.icloud.com`).

## Capabilities

Transport: HTTP/1.1 + WebDAV verbs (`PROPFIND`, `REPORT`, `PUT`, `DELETE`, `GET`). Request bodies are XML; resource bodies are vCard 3.0 (RFC 6350). Auth header is HTTP Basic (Apple ID + app-specific password).

Discovery walks `/.well-known/carddav` → `current-user-principal` → `addressbook-home-set`. The adapter accepts a pre-resolved `addressbook_home_set` or `addressbook_url` to skip discovery on hot paths.

Credentials are only sent to the configured CardDAV host or an `https://` `*.icloud.com` host. An absolute URL param (`contact_url`, `group_url`, `addressbook_home_set`, ...) on any other host, over `http://` to iCloud, or with embedded user info is rejected with `BAD_REQUEST` before any request.

### `apple_contacts.list_addressbooks`
- **Description:** Discover and list iCloud address books for the authenticated user.
- **Verb / target:** `PROPFIND addressbook-home-set`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"addressbook_home_set": {"type": "string", "description": "Pre-resolved addressbook-home-set URL. Skips discovery when present."}}}
  ```
- **Returns:** `{ addressbooks: [{url, display_name, description, ctag}], addressbook_home_set }`

### `apple_contacts.list_contacts`
- **Description:** List contacts in an address book (REPORT `addressbook-query`, no filter).
- **Verb / target:** `REPORT addressbook-query` on `addressbook_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"addressbook_url": {"type": "string"}}, "required": ["addressbook_url"]}
  ```
- **Returns:** `{ contacts: [{url, etag, raw_vcard, uid, full_name, given_name, family_name, middle_name, emails, phones, addresses, organization, title, note}] }`

### `apple_contacts.get_contact`
- **Description:** Fetch a single contact (vCard 3.0) by URL.
- **Verb / target:** `GET contact_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_url": {"type": "string"}}, "required": ["contact_url"]}
  ```
- **Returns:** `{ contact: {...parsed vCard...}, etag, url, raw_vcard }`

### `apple_contacts.create_contact`
- **Description:** Create a new contact by `PUT`-ing a vCard 3.0 body. UID auto-generated when omitted; URL derived as `{addressbook_url}/{uid}.vcf`. `If-None-Match: *` refuses to overwrite an existing UID.
- **Verb / target:** `PUT vCard` to derived contact URL.
- **Destructive:** yes.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"addressbook_url": {"type": "string"}, "uid": {"type": "string"}, "full_name": {"type": "string"}, "given_name": {"type": "string"}, "family_name": {"type": "string"}, "middle_name": {"type": "string"}, "emails": {"type": "array", "items": {"anyOf": [{"type": "string"}, {"type": "object", "properties": {"address": {"type": "string"}, "type": {"type": "string"}}, "required": ["address"]}]}}, "phones": {"type": "array", "items": {"anyOf": [{"type": "string"}, {"type": "object", "properties": {"number": {"type": "string"}, "type": {"type": "string"}}, "required": ["number"]}]}}, "addresses": {"type": "array", "items": {"type": "object", "properties": {"type": {"type": "string"}, "street": {"type": "string"}, "city": {"type": "string"}, "region": {"type": "string"}, "state": {"type": "string"}, "postal_code": {"type": "string"}, "country": {"type": "string"}}}}, "organization": {"type": "string"}, "title": {"type": "string"}, "note": {"type": "string"}}, "required": ["addressbook_url"]}
  ```
  At least one of `full_name`, `given_name`, or `family_name` must be supplied (validated in `build_vcard`).
  Optional extra fields: `department` (second `ORG` component), `nickname` (`NICKNAME`), `birthday` (`BDAY`; `YYYY-MM-DD`, `YYYYMMDD`, `--MM-DD` or `--MMDD`, anything else is `BAD_REQUEST`), `urls` (array of strings or `{url, type}`, written as `URL;TYPE=`). Email, phone and URL values and every `type` are written unescaped, so a line break (or `:`/`;` in a `type`) is rejected with `BAD_REQUEST`.
- **Returns:** `{ url, uid, etag }`

### `apple_contacts.update_contact`
- **Description:** Update a contact by GET → merge → PUT with `If-Match: <etag>` for optimistic concurrency.
- **Verb / target:** `GET contact_url` then `PUT vCard` with `If-Match`.
- **Destructive:** yes.
- **Parameter schema:** all `create_contact` fields + `contact_url` (required) + `etag` (optional explicit override).
- **Preservation:** properties the adapter does not manage (`PHOTO`, `X-SOCIALPROFILE`, `X-ABRELATEDNAMES`, other `X-` props) are carried over unchanged. Apple property groups (`item1.EMAIL` + `item1.X-ABLabel`) tied to a managed field are rewritten without the custom label.
- **Returns:** `{ url, uid, etag }`

### `apple_contacts.delete_contact`
- **Description:** Delete a contact (optional `If-Match: <etag>`).
- **Verb / target:** `DELETE contact_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_url": {"type": "string"}, "etag": {"type": "string"}}, "required": ["contact_url"]}
  ```
- **Returns:** `{ deleted: true, url }`

### `apple_contacts.search_contacts`
- **Description:** Search contacts via CardDAV `addressbook-query` with one or more `prop-filter` text-matches. Defaults to substring search on `FN`.
- **Verb / target:** `REPORT addressbook-query` with `<card:prop-filter>` elements on `addressbook_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"addressbook_url": {"type": "string"}, "query": {"type": "string"}, "prop": {"type": "string", "enum": ["FN", "EMAIL", "TEL", "N", "ORG"], "default": "FN"}, "match_type": {"type": "string", "enum": ["equals", "contains", "starts-with", "ends-with"], "default": "contains"}, "filters": {"type": "array", "items": {"type": "object", "properties": {"prop": {"enum": ["FN", "EMAIL", "TEL", "N", "ORG", "NICKNAME", "TITLE", "NOTE", "ADR", "URL", "UID"]}, "query": {"type": "string"}, "match_type": {"enum": ["equals", "contains", "starts-with", "ends-with"]}, "negate": {"type": "boolean"}}, "required": ["query"]}}, "test": {"enum": ["anyof", "allof"], "default": "anyof"}, "limit": {"type": "integer", "minimum": 1, "maximum": 1000}}, "required": ["addressbook_url"]}
  ```
- **Returns:** `{ contacts: [...], truncated }`
- `query` (with `prop`/`match_type`) and each `filters` entry become one `prop-filter`. At least one is required. `test: allof` sends `<card:filter test="allof">`; the default `anyof` matches a card when any filter does. `negate` sets `negate-condition="yes"` on that text-match.
- `limit` sends `<card:limit><card:nresults>`. When the server stops early it returns `507` for the address book itself; that entry is dropped and `truncated` is `true`.
- `filters[].prop` and `match_type` are checked against the enums in the adapter before they go into the XML body, so they cannot inject markup.

### `apple_contacts.multiget_contacts`
- **Description:** Batch-fetch contacts by URL list via REPORT `addressbook-multiget` — one round-trip per batch instead of N GETs.
- **Verb / target:** `REPORT addressbook-multiget` on `addressbook_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"addressbook_url": {"type": "string"}, "contact_urls": {"type": "array", "items": {"type": "string"}, "minItems": 1}}, "required": ["addressbook_url", "contact_urls"]}
  ```
- **Returns:** `{ contacts: [{url, etag, raw_vcard, ...parsed vCard...}] }`

### `apple_contacts.set_contact_photo`
- **Description:** Set or replace a contact's PHOTO (embedded base64 JPEG/PNG). Patches the vCard via GET → merge → PUT with `If-Match`.
- **Verb / target:** `GET contact_url` then `PUT vCard` with `If-Match`.
- **Destructive:** yes (mutates the vCard).
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_url": {"type": "string"}, "photo_bytes_base64": {"type": "string"}, "content_type": {"type": "string", "enum": ["image/jpeg", "image/png", "image/gif"], "default": "image/jpeg"}, "etag": {"type": "string"}}, "required": ["contact_url", "photo_bytes_base64"]}
  ```
  The photo is validated as base64 and capped at 1 MiB decoded. It is written as `PHOTO;ENCODING=b;TYPE=JPEG:` and folded at 75 octets. Every other vCard line is kept as is.
- **Returns:** `{ url, uid, etag }`

### `apple_contacts.get_contact_photo`
- **Description:** Read a contact's `PHOTO` from its vCard.
- **Verb / target:** `GET contact_url`, then `GET` the photo URI when the card stores one on a trusted host.
- **Parameter schema:** `{"contact_url": string}` (required).
- **Returns:** `{ url, etag, has_photo, photo_bytes_base64, content_type, photo_url }`. iCloud often stores `PHOTO;VALUE=uri:https://pNN-contacts.icloud.com/.../wbs/...` instead of inline bytes, and that URL needs the same Basic auth. When the URI is on the CardDAV host or an `https://` `*.icloud.com` host the adapter fetches it and returns the bytes (up to 5 MiB) with `content_type` from the response. For any other host, or a larger image, only `photo_url` is set.

### `apple_contacts.remove_contact_photo`
- **Description:** Remove a contact's `PHOTO`. No write is sent when the card has no photo.
- **Verb / target:** `GET contact_url` then `PUT vCard` with `If-Match`.
- **Destructive:** yes.
- **Parameter schema:** `{"contact_url": string, "etag": string}`; `contact_url` required.
- **Returns:** `{ url, uid, etag, removed }`

### `apple_contacts.get_principal`
- **Description:** Discover the account's CardDAV principal.
- **Verb / target:** `PROPFIND /.well-known/carddav` (`current-user-principal`), then `PROPFIND` Depth 0 on the principal.
- **Parameter schema:** none.
- **Returns:** `{ principal_url, display_name, addressbook_home_set, principal_address_url }`. `principal_address_url` is the RFC 6352 "me" card when the server sets one.

### `apple_contacts.get_addressbook`
- **Description:** Read one address book's metadata without listing its contacts.
- **Verb / target:** `PROPFIND` Depth 0 on `addressbook_url`.
- **Parameter schema:** `{"addressbook_url": string}` (required).
- **Returns:** `{ url, is_addressbook, display_name, description, ctag, sync_token, max_resource_size, quota_available_bytes, quota_used_bytes, supported_address_data: [{content_type, version}], privileges: [string] }`. Props the server does not return are `null`.

### `apple_contacts.get_me_card`
- **Description:** Find the card the account owner marked as their own ("me" card).
- **Verb / target:** `PROPFIND` Depth 0 on the address book home, requesting `{http://calendarserver.org/ns/}me-card`. Runs discovery first when `addressbook_home_set` is omitted.
- **Parameter schema:** `{"addressbook_home_set": string}` (optional).
- **Returns:** `{ addressbook_home_set, me_card_url }`. `me_card_url` is `null` when the server does not set the property. Read it with `get_contact`.

### Contact groups

iCloud stores groups as vCards inside the address book, marked `X-ADDRESSBOOKSERVER-KIND:group`, with one `X-ADDRESSBOOKSERVER-MEMBER:urn:uuid:<contact UID>` line per member. Members are referenced by contact **UID** (the `uid` field from `list_contacts`), not by URL. `list_contacts` also returns group cards; they carry `kind: "group"`.

| Capability | Verb | Params | Returns |
|---|---|---|---|
| `apple_contacts.list_groups` | `REPORT addressbook-query` with no filter, asking only for `UID`, `FN` and the kind/member props; group cards are picked out in the adapter | `addressbook_url` | `{ groups: [{url, etag, uid, name, member_uids}] }` |
| `apple_contacts.get_group` | `GET group_url` | `group_url` | `{ group, etag, url }` |
| `apple_contacts.create_group` (destructive) | `PUT`, `If-None-Match: *` | `addressbook_url`, `name`, `member_uids?`, `uid?` | `{ url, uid, etag, member_uids, created }` |
| `apple_contacts.update_group` (destructive) | `GET` then `PUT` with `If-Match` | `group_url`, `name`, `etag?` | `{ url, etag, uid, name, member_uids }` |
| `apple_contacts.delete_group` (destructive) | `GET` then `DELETE` with `If-Match` | `group_url`, `etag?` | `{ deleted, url }` |
| `apple_contacts.modify_group_members` (destructive) | `GET` then `PUT` with `If-Match` | `group_url`, `add_member_uids?`, `remove_member_uids?`, `etag?` | `{ url, etag, uid, name, member_uids }` |

- `create_group` derives the UID from the lower-cased name when `uid` is omitted, so a retried create targets the same URL and `If-None-Match: *` makes the server answer `412`. On a `412` the adapter reads the existing card: a group with the same name is returned with `created: false`. Otherwise (for example the group was renamed since) the group is created under a random UID. With an explicit `uid` that is taken by another card, the call fails with `BAD_REQUEST`.
- Member UIDs may be given bare or as `urn:uuid:<uid>`; both forms are normalised before adding, removing, or deduping. `modify_group_members` sends no write when the member list would not change.
- `list_groups` does not send a server-side `prop-filter` on `X-ADDRESSBOOKSERVER-KIND`: iCloud support for filtering on `X-` properties is undocumented, and a server that ignores or rejects it would hide every group. Partial `address-data` (RFC 6352 10.4.2) keeps photos and other fields out of the response; a server that ignores it returns full cards and the result is the same.
- The UID is percent-encoded before it becomes the resource file name, so it cannot change the path or host.
- `delete_group` reads the card first and uses its ETag as `If-Match` when `etag` is omitted. It removes only the group card. Member contacts stay.
- Edits to a card that is not a group are rejected with `BAD_REQUEST` before any write.

### `apple_contacts.sync_contacts`
- **Description:** Incremental sync via REPORT `sync-collection`.
- **Verb / target:** `REPORT sync-collection` on `addressbook_url`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"addressbook_url": {"type": "string"}, "sync_token": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 1000}, "include_vcards": {"type": "boolean", "default": false}}, "required": ["addressbook_url"]}
  ```
- **Returns:** `{ changes: [{url, etag, ...} | {url, deleted: true}], sync_token, truncated }`
- `limit` sends `<d:limit><d:nresults>` (RFC 6578). When `truncated` is `true`, call again with the returned `sync_token` to get the rest.
- `include_vcards` also requests `card:address-data`, so changed entries carry the parsed contact and `raw_vcard`.

## Scope options

N/A — `FlowAPIKey`. CardDAV uses HTTP Basic auth with no OAuth scope dimension. The capability-level scope split (read vs write) is the meaningful boundary:

| Scope | Default | Capabilities |
|---|---|---|
| `contacts_read` | on | `list_addressbooks`, `list_contacts`, `get_contact`, `search_contacts`, `sync_contacts`, `multiget_contacts`, `get_principal`, `get_addressbook`, `get_me_card`, `get_contact_photo`, `list_groups`, `get_group` |
| `contacts_write` | off | `create_contact`, `update_contact`, `delete_contact`, `set_contact_photo`, `remove_contact_photo`, `create_group`, `update_group`, `delete_group`, `modify_group_members` |

### Not covered

- Creating, renaming, or deleting address books (`MKCOL`, `PROPPATCH`, collection `DELETE`): iCloud exposes one fixed address book.
- `MOVE`/`COPY` between books, `LOCK`, ACL/sharing: not offered by iCloud CardDAV.
- The icloud.com web contacts API: private and needs a browser session, not an app-specific password.
- Setting the me card (`PROPPATCH` of `cs:me-card`): the shared WebDAV transport has no `PROPPATCH` verb, and iCloud does not document the property as writable.

## Verify method

**Probe:** `apple_contacts.get_principal`, called once via `probe_verify`. It runs a CardDAV `PROPFIND` on `/.well-known/carddav` to find the principal, then a `PROPFIND` on the principal. No other capability is tried.

**Credentials exercised:** the stored `apple_id` AND `app_specific_password` via HTTP Basic Auth against `https://contacts.icloud.com/` (NOT a Bearer scheme — CardDAV is Basic-only on iCloud).

**Status mapping:**
- 207 Multi-Status → `verified=true`.
- 401 → `INVALID_TOKEN` (bad password, or operator pasted the regular Apple ID password instead of an app-specific one) — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (Apple ID lacks Contacts entitlement).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).
- DNS / TLS / connection-refused / timeout → `NETWORK_ERROR`.

**Follow-up:** recommend wiring an explicit verify hook to `PROPFIND /.well-known/carddav` with `Depth: 0` requesting `current-user-principal` — same first step the discovery walker already runs and cheaper than `list_addressbooks`.

## Provider notes

- **App-specific password is mandatory.** Same constraint as Apple Calendar — onboarding's #1 failure mode. Surface clearly in the Connect modal.
- **Discovery cost.** Cold `list_addressbooks` triggers three round-trips. Accepts pre-resolved `addressbook_home_set` to skip; resolver-bind `addressbook_url` to `list_addressbooks` output for permissioned capabilities.
- **No "primary" address book.** Every contact capability requires explicit `addressbook_url` (or `contact_url`). iCloud users typically have one book ("Contacts") but the model is plural.
- **vCard 3.0 vs 4.0.** iCloud accepts vCard 3.0 reliably; 4.0 round-trips poorly (some fields drop). The adapter writes 3.0 and parses both via the same parser (tolerant of line folding per RFC 6350 §3.2).
- **ETag-based concurrency.** Every REPORT/GET response carries `getetag`. `update_contact` re-fetches and uses the latest etag as `If-Match`; `create_contact` uses `If-None-Match: *`. `412 Precondition Failed` = resource changed, refetch and retry.
- **search_contacts is server-side.** The `prop-filter` text-match is evaluated by iCloud (`collation="i;unicode-casemap"` = case-insensitive). Useful for "find me Jane's number" without enumerating the entire book.
- **Address shape.** vCard `ADR:` is a 7-tuple (`po-box;extended;street;city;region;postal-code;country`). The adapter normalizes to the JSON object shape; `region`/`state` are aliases on input.
- **Email / phone types.** Each item supports a `type` tag mapped to vCard `TYPE=` parameters (`HOME`, `WORK`, `CELL`, etc., uppercased).
- **Sync tokens may invalidate.** iCloud occasionally rolls sync tokens. Callers must fall back to full `list_contacts` enumeration.
- **Shared WebDAVClient.** Near-verbatim duplicate of `svc-calendar/connector-apple`'s helper. Promote to the shared SDK in a future refactor.

