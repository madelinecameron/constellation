# Google Contacts Connector Spec

**Provider ID:** `google_contacts`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGoogleOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Read and edit the user's Google contacts via the People API v1: list/get/search contacts, enumerate contact groups, create/update/delete entries (names, emails, phones, addresses, organizations, biography), and run incremental sync via `syncToken`. Provides the agent with a unified people directory derived from the user's Google account.

## Provider config

```go
"google_contacts": {
    ID:              "google_contacts",
    DisplayName:     "Google Contacts",
    Description:     "Read and edit your Google Contacts",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGoogleOAuth,
    ClientIDEnv:     "GOOGLE_CLIENT_ID",
    ClientSecretEnv: "GOOGLE_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Reuse the operator's Google OAuth Web client (shared with every Google connector).
2. Add `{host}/v1/integrations/google_contacts/connect/callback` to the authorized redirect URIs of that client.
3. Enable the **People API** in the same Google Cloud project.
4. Add the `contacts.readonly`, `contacts`, `contacts.other.readonly`, `directory.readonly`, `profile` and `user.*.read` (emails, phonenumbers, addresses, birthday, organization) scopes to the OAuth consent screen. Treat the project as "Testing" with explicit test users until verified.
5. `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` env vars must be set; they're shared across all Google connectors.

## Capabilities

Base URL: `https://people.googleapis.com/v1`. All payloads are JSON.

Default `personFields` mask: `names,nicknames,emailAddresses,phoneNumbers,addresses,organizations,biographies,birthdays,memberships,photos,metadata`. Callers may override `person_fields` to narrow the projection.

### `google_contacts.list_contacts`
- **Description:** List the user's contacts (`people/me/connections`).
- **HTTP:** `GET /people/me/connections`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100}, "page_token": {"type": "string"}, "sync_token": {"type": "string"}, "request_sync_token": {"type": "boolean", "default": true}, "person_fields": {"type": "string"}, "sort_order": {"type": "string", "enum": ["FIRST_NAME_ASCENDING", "LAST_NAME_ASCENDING", "LAST_MODIFIED_ASCENDING", "LAST_MODIFIED_DESCENDING"]}}}
  ```
- **Returns:** `{ contacts: [{resource_name, etag, display_name, given_name, family_name, middle_name, emails, phones, addresses, organizations, biographies, memberships, photo_urls}], next_page_token, next_sync_token, total_people }`

### `google_contacts.get_contact`
- **Description:** Fetch a single contact by resourceName (e.g. `people/c1234...`).
- **HTTP:** `GET /{resource_name}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "person_fields": {"type": "string"}}, "required": ["resource_name"]}
  ```
- **Returns:** `{ contact: {...} }`

### `google_contacts.list_groups`
- **Description:** List the user's contact groups (system + user-defined).
- **HTTP:** `GET /contactGroups`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100}, "page_token": {"type": "string"}, "sync_token": {"type": "string"}, "group_fields": {"type": "string"}}}
  ```
- **Returns:** `{ groups: [{resource_name, name, formatted_name, group_type, member_count, etag}], next_page_token, next_sync_token, total_items }`

### `google_contacts.search_contacts`
- **Description:** Substring search across the user's contacts (server-side warmed cache).
- **HTTP:** `GET /people:searchContacts`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"query": {"type": "string"}, "person_fields": {"type": "string"}, "page_size": {"type": "integer", "minimum": 1, "maximum": 30, "default": 30}}, "required": ["query"]}
  ```
- **Returns:** `{ results: [contact, ...] }`

### `google_contacts.create_contact`
- **Description:** Create a contact. At least one of name/email/phone is required.
- **HTTP:** `POST /people:createContact`
- **Parameter schema:** `given_name`, `family_name`, `middle_name`, `display_name`, `emails`, `phones`, `addresses`, `organizations`, `biography`. See `capabilities.py` for nested item shapes.
- **Returns:** `{ contact: {...} }`

### `google_contacts.update_contact`
- **Description:** Patch fields on a contact. **etag is required** (from the latest read) — Google rejects stale writes. `update_person_fields` is auto-derived from supplied fields when omitted.
- **HTTP:** `PATCH /{resource_name}:updateContact?updatePersonFields=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "etag": {"type": "string"}, "update_person_fields": {"type": "string"}, "given_name": {"type": "string"}, "family_name": {"type": "string"}, "middle_name": {"type": "string"}, "display_name": {"type": "string"}, "emails": {"type": "array"}, "phones": {"type": "array"}, "addresses": {"type": "array"}, "organizations": {"type": "array"}, "biography": {"type": "string"}}, "required": ["resource_name", "etag"]}
  ```
- **Returns:** `{ contact: {...} }`

### `google_contacts.delete_contact`
- **Description:** Delete a contact.
- **HTTP:** `DELETE /{resource_name}:deleteContact`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}}, "required": ["resource_name"]}
  ```
- **Returns:** `{ deleted: true, resource_name }`

### `google_contacts.batch_get_contacts`
- **Description:** Fetch up to 200 contacts by resource name in one round-trip.
- **HTTP:** `GET /people:batchGet?resourceNames=...&personFields=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_names": {"type": "array", "items": {"type": "string"}, "maxItems": 200}, "person_fields": {"type": "string"}}, "required": ["resource_names"]}
  ```
- **Returns:** `{ responses: [{requested_resource_name, status, person}] }`

### `google_contacts.get_group`
- **Description:** Fetch a single contact group by resource name.
- **HTTP:** `GET /{resource_name}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "max_members": {"type": "integer", "minimum": 0}, "group_fields": {"type": "string"}}, "required": ["resource_name"]}
  ```
- **Returns:** `{ group: {...} }`

### `google_contacts.create_group`
- **Description:** Create a contact group (label).
- **HTTP:** `POST /contactGroups`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"name": {"type": "string"}, "client_data": {"type": "array"}}, "required": ["name"]}
  ```
- **Returns:** `{ group: {...} }`

### `google_contacts.update_group`
- **Description:** Rename a contact group.
- **HTTP:** `PUT /{resource_name}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "name": {"type": "string"}, "client_data": {"type": "array"}}, "required": ["resource_name", "name"]}
  ```
- **Returns:** `{ group: {...} }`

### `google_contacts.delete_group`
- **Description:** Delete a contact group (user-defined only — system groups are immutable).
- **HTTP:** `DELETE /{resource_name}?deleteContacts=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "delete_contacts": {"type": "boolean", "default": false}}, "required": ["resource_name"]}
  ```
- **Returns:** `{ deleted: true, resource_name }`

### `google_contacts.modify_group_members`
- **Description:** Add or remove contacts from a group.
- **HTTP:** `POST /{resource_name}/members:modify`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "resource_names_to_add": {"type": "array", "items": {"type": "string"}, "maxItems": 1000}, "resource_names_to_remove": {"type": "array", "items": {"type": "string"}, "maxItems": 500}}, "required": ["resource_name"]}
  ```
- **Returns:** `{ not_found_resource_names, can_not_remove_last_contact_group_resource_names }`

### `google_contacts.batch_create_contacts`
- **Description:** Create up to 200 contacts in a single round-trip.
- **HTTP:** `POST /people:batchCreateContacts`
- **Destructive:** yes
- **Parameter schema:** `contacts` (array, 1-200, each item takes the `create_contact` fields), `read_mask` (string, defaults to the person-fields mask).
- **Returns:** `{ created_people: [{requested_resource_name, status, person}] }`

### `google_contacts.batch_update_contacts`
- **Description:** Update up to 200 contacts in a single round-trip. Each entry carries `resource_name` and `etag` from the latest read plus the fields to change.
- **HTTP:** `POST /people:batchUpdateContacts`
- **Destructive:** yes
- **Parameter schema:** `contacts` (array, 1-200, each item takes the `update_contact` fields), `update_person_fields` (string), `read_mask` (string). When `update_person_fields` is omitted, every contact must set the same fields; a mixed batch is rejected with `BAD_REQUEST` because Google applies one mask to all contacts and clears masked fields a contact leaves out. A repeated `resource_name` is also rejected.
- **Returns:** `{ update_result: {<resource_name>: {requested_resource_name, status, person}} }`

### `google_contacts.batch_delete_contacts`
- **Description:** Delete up to 500 contacts in a single round-trip.
- **HTTP:** `POST /people:batchDeleteContacts`
- **Destructive:** yes
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_names": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 500}}, "required": ["resource_names"]}
  ```
- **Returns:** `{ deleted: true, resource_names }`

### `google_contacts.update_contact_photo`
- **Description:** Set or replace a contact's photo from base64 JPEG/PNG bytes.
- **HTTP:** `PATCH /{resource_name}:updateContactPhoto`
- **Destructive:** yes
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "photo_bytes_base64": {"type": "string"}, "person_fields": {"type": "string"}}, "required": ["resource_name", "photo_bytes_base64"]}
  ```
- **Returns:** `{ contact: {...} }`

### `google_contacts.delete_contact_photo`
- **Description:** Clear a contact's photo and return the updated contact.
- **HTTP:** `DELETE /{resource_name}:deleteContactPhoto`
- **Destructive:** yes
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "person_fields": {"type": "string"}}, "required": ["resource_name"]}
  ```
- **Returns:** `{ contact: {...} }`

### `google_contacts.batch_get_groups`
- **Description:** Fetch up to 200 contact groups by resource name in one round-trip.
- **HTTP:** `GET /contactGroups:batchGet?resourceNames=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_names": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 200}, "max_members": {"type": "integer", "minimum": 0}, "group_fields": {"type": "string"}}, "required": ["resource_names"]}
  ```
- **Returns:** `{ responses: [{requested_resource_name, status, group}] }`

### `google_contacts.get_me`
- **Description:** Fetch the signed-in user's own profile (`people/me`). `person_fields` defaults to `names,photos,metadata`, which `profile` covers. Request `emailAddresses`, `phoneNumbers`, `addresses`, `birthdays` or `organizations` only when the matching `user.*.read` scope is granted.
- **HTTP:** `GET /people/me`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"person_fields": {"type": "string"}}}
  ```
- **Returns:** `{ profile: {...} }`

### `google_contacts.list_directory_people`
- **Description:** List people in the user's Google Workspace domain directory. Consumer accounts get an error.
- **HTTP:** `GET /people:listDirectoryPeople`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"read_mask": {"type": "string"}, "sources": {"type": "array", "items": {"enum": ["DIRECTORY_SOURCE_TYPE_DOMAIN_CONTACT", "DIRECTORY_SOURCE_TYPE_DOMAIN_PROFILE"]}}, "merge_contacts": {"type": "boolean"}, "page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100}, "page_token": {"type": "string"}, "sync_token": {"type": "string"}, "request_sync_token": {"type": "boolean"}}}
  ```
- **Returns:** `{ people: [...], next_page_token, next_sync_token }`

### `google_contacts.search_directory_people`
- **Description:** Prefix search over the user's Google Workspace domain directory.
- **HTTP:** `GET /people:searchDirectoryPeople`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"query": {"type": "string"}, "read_mask": {"type": "string"}, "sources": {"type": "array"}, "merge_contacts": {"type": "boolean"}, "page_size": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100}, "page_token": {"type": "string"}}, "required": ["query"]}
  ```
- **Returns:** `{ people: [...], next_page_token, total_size }`

### `google_contacts.list_other_contacts`
- **Description:** Enumerate "Other contacts" — auto-suggested addresses derived from Gmail interactions.
- **HTTP:** `GET /otherContacts`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100}, "page_token": {"type": "string"}, "read_mask": {"type": "string"}, "sync_token": {"type": "string"}, "request_sync_token": {"type": "boolean"}}}
  ```
- **Returns:** `{ other_contacts: [...], next_page_token, next_sync_token }`

### `google_contacts.search_other_contacts`
- **Description:** Prefix search over "Other contacts". Subject to the same per-user cache warm-up as `search_contacts`.
- **HTTP:** `GET /otherContacts:search`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"query": {"type": "string"}, "read_mask": {"type": "string"}, "page_size": {"type": "integer", "minimum": 1, "maximum": 30, "default": 30}}, "required": ["query"]}
  ```
- **Returns:** `{ results: [contact, ...] }`

### `google_contacts.copy_other_contact`
- **Description:** Copy an "Other contact" into the user's My Contacts group.
- **HTTP:** `POST /{resource_name}:copyOtherContactToMyContactsGroup`
- **Destructive:** yes
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"resource_name": {"type": "string"}, "copy_mask": {"type": "string"}, "read_mask": {"type": "string"}}, "required": ["resource_name"]}
  ```
- **Returns:** `{ contact: {...} }`

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `https://www.googleapis.com/auth/contacts.readonly` | on | `list_contacts`, `get_contact`, `list_groups`, `get_group`, `search_contacts`, `batch_get_contacts`, `batch_get_groups` |
| `https://www.googleapis.com/auth/contacts` | off | `create_contact`, `update_contact`, `delete_contact`, `create_group`, `update_group`, `delete_group`, `modify_group_members`, `batch_create_contacts`, `batch_update_contacts`, `batch_delete_contacts`, `update_contact_photo`, `delete_contact_photo`, `copy_other_contact` |
| `https://www.googleapis.com/auth/contacts.other.readonly` | off | `list_other_contacts`, `search_other_contacts` |
| `https://www.googleapis.com/auth/directory.readonly` | off | `list_directory_people`, `search_directory_people` |
| `profile` | off | `get_me` |
| `https://www.googleapis.com/auth/user.emails.read` | off | `get_me` |
| `https://www.googleapis.com/auth/user.phonenumbers.read` | off | `get_me` |
| `https://www.googleapis.com/auth/user.addresses.read` | off | `get_me` |
| `https://www.googleapis.com/auth/user.birthday.read` | off | `get_me` |
| `https://www.googleapis.com/auth/user.organization.read` | off | `get_me` |

## Verify method

**Probe:** `google_contacts.list_contacts` with `page_size=1` (`GET /v1/people/me/connections?pageSize=1`), run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** the stored Google OAuth token. If the access token is expired it is refreshed first; a revoked refresh token gives `INVALID_TOKEN` before any People API call. Needs `contacts.readonly` (granted by default) or `contacts`.

**Status mapping:**
- 200 gives `verified=true`.
- 401 / 403, or `invalid_grant` on refresh, give `INVALID_TOKEN`.
- 429 gives `RATE_LIMITED`.
- 5xx gives `UPSTREAM_ERROR`.

## Provider notes

- **etag is mandatory on update.** Google rejects `updateContact` calls without the etag from the most recent read. The adapter does not auto-fetch; callers must thread etag through. This is asymmetric with Google Calendar (no etag concurrency there).
- **`update_person_fields` field mask.** Only listed fields are overwritten; omitted fields keep their server-side value. The adapter auto-derives the mask from supplied body keys when the caller omits it, but the explicit form is safer for partial updates.
- **Sync tokens.** Initial `list_contacts` with `request_sync_token=true` returns `next_sync_token` on the final page. Subsequent calls with the token return only deltas. Tokens expire after ~7 days of inactivity (`410 Gone`); fall back to a full enumeration.
- **`search_contacts` indexing.** Google warms the search index per-user; queries against a fresh OAuth grant can return empty until the index is built (Google recommends a warm-up `searchContacts` call on connect). `search_other_contacts` has the same cache: Google asks clients to send an empty-query `otherContacts:search` warm-up first, so early searches on a new grant can come back empty or stale.
- **Email/phone shapes.** Each item has an optional `type` (`home`, `work`, `other`, etc.) and a `metadata.primary` flag. The strip layer surfaces `primary` so the agent can pick the right address.
- **Memberships.** `memberships[]` returns contact-group resource names (`contactGroups/...`). Use `list_groups` to map to human names.
- **Destructive flags.** Every create, update, delete, membership, photo and copy capability is marked destructive.
- **Resource names are validated.** Path-built params must match `people/<id>`, `contactGroups/<id>` or `otherContacts/<id>`; anything else is rejected with `BAD_REQUEST` before a request is sent.
- **`get_me` private fields.** With only `profile` granted, `people/me` returns public profile data. Emails, phones, birthdays and similar need the matching `user.*.read` scope, which is offered as a scope option for `get_me`.
- **Directory APIs.** `list_directory_people` and `search_directory_people` only work for Google Workspace accounts whose domain shares its directory.
- **Per-page caps.** `list_contacts` allows up to 1000/page; `search_contacts` caps at 30.

