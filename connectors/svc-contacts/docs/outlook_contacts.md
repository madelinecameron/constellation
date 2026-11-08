# Outlook Contacts Connector Spec

**Provider ID:** `outlook_contacts`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowMicrosoftOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Read and edit the user's Outlook contacts via Microsoft Graph: list/get/search contacts (with `$filter` and `$search`), enumerate contact folders, create/update/delete entries (names, multiple address types, business/home/mobile phones, categories, birthday), and run incremental sync via Graph delta queries.

## Provider config

```go
"outlook_contacts": {
    ID:              "outlook_contacts",
    DisplayName:     "Outlook Contacts",
    Description:     "Read and edit your Outlook contacts",
    Category:        CategoryProductivity,
    AuthFlow:        FlowMicrosoftOAuth,
    ClientIDEnv:     "MS_CLIENT_ID",
    ClientSecretEnv: "MS_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Reuse the Microsoft Entra ID app registration shared across Microsoft connectors.
2. Add `{host}/v1/integrations/outlook_contacts/connect/callback` as a Web redirect URI on the registration.
3. Add the delegated Graph permissions: `Contacts.Read`, `Contacts.ReadWrite`, `offline_access`, and for the optional scope options `MailboxSettings.Read`, `MailboxSettings.ReadWrite` (category list) and `User.Read` (`get_me`). Grant admin consent if the operator targets work/school tenants.
4. `MS_CLIENT_ID` / `MS_CLIENT_SECRET` env vars must be set; `MS_TENANT` defaults to `common` (supports both personal MSA and work/school accounts).

## Capabilities

Base URL: `https://graph.microsoft.com/v1.0`. JSON payloads.

Adapter-set default `$select`: `id,displayName,givenName,surname,middleName,nickName,companyName,jobTitle,emailAddresses,businessPhones,mobilePhone,homePhones,homeAddress,businessAddress,otherAddress,birthday,personalNotes,categories,parentFolderId,createdDateTime,lastModifiedDateTime,title,generation,initials,yomiGivenName,yomiSurname,yomiCompanyName,department,officeLocation,profession,manager,assistantName,spouseName,children,imAddresses,businessHomePage,fileAs,changeKey,primaryEmailAddress,secondaryEmailAddress,tertiaryEmailAddress`.

Contact responses also carry `change_key` (Exchange item version) and `primary_email`, `secondary_email`, `tertiary_email` (`{address, name}` or `null`).

All IDs are percent-encoded as single path segments; `.`/`..` are rejected. `next_link` and `delta_link` inputs must start with `https://graph.microsoft.com/v1.0/`.

### `outlook_contacts.list_contacts`
- **Description:** List contacts in the default folder or a specified folder. Supports `$filter`, `$search`, `$orderby`.
- **HTTP:** `GET /me/contacts` or `GET /me/contactFolders/{folder_id}/contacts`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"folder_id": {"type": "string"}, "top": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50}, "skip": {"type": "integer", "minimum": 0}, "filter": {"type": "string"}, "search": {"type": "string"}, "orderby": {"type": "string"}, "select": {"type": "string"}, "count": {"type": "boolean", "default": false}, "next_link": {"type": "string"}}}
  ```
- Pass a previous `next_link` to fetch the following page (other params are ignored).
- `count: true` sends `$count=true` and adds `total_count` (Graph's `@odata.count`) to the result.
- **Returns:** `{ contacts: [...], next_link }` (+ `total_count` when `count` is set)

### `outlook_contacts.get_contact`
- **Description:** Fetch a single contact by ID.
- **HTTP:** `GET /me/contacts/{contact_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_id": {"type": "string"}}, "required": ["contact_id"]}
  ```
- **Returns:** `{ contact: {...} }`

### `outlook_contacts.list_folders`
- **Description:** List the user's contact folders.
- **HTTP:** `GET /me/contactFolders`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"top": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50}, "skip": {"type": "integer", "minimum": 0}, "next_link": {"type": "string"}}}
  ```
- **Returns:** `{ folders: [{id, display_name, parent_folder_id}], next_link }`

### `outlook_contacts.get_folder`
- **HTTP:** `GET /me/contactFolders/{folder_id}`
- **Parameter schema:** `folder_id` (required).
- **Returns:** `{ folder: {id, display_name, parent_folder_id} }`

### `outlook_contacts.list_child_folders`
- **HTTP:** `GET /me/contactFolders/{folder_id}/childFolders`
- **Parameter schema:** `folder_id` (required), `top` (1-250, default 50), `skip`, `next_link`.
- **Returns:** `{ folders: [...], next_link }`

### `outlook_contacts.delta_folders`
- **Description:** Incremental sync of contact folders. Removed folders come back with `removed: true`.
- **HTTP:** `GET /me/contactFolders/delta` (initial) or follow the prior `next_delta_link`.
- **Parameter schema:** `delta_link` (optional).
- **Returns:** `{ folders: [...], next_delta_link }`

### `outlook_contacts.create_folder`
- **HTTP:** `POST /me/contactFolders`, or `POST /me/contactFolders/{parent_folder_id}/childFolders` when `parent_folder_id` is set.
- **Destructive:** yes
- **Parameter schema:** `display_name` (required), `parent_folder_id`.
- **Returns:** `{ folder: {...} }`

### `outlook_contacts.update_folder`
- **HTTP:** `PATCH /me/contactFolders/{folder_id}` with `displayName` and/or `parentFolderId`.
- **Destructive:** yes
- **Parameter schema:** `folder_id` (required), `display_name`, `parent_folder_id`. At least one change is required.
- **Returns:** `{ folder: {...} }`

### `outlook_contacts.delete_folder`
- **HTTP:** `DELETE /me/contactFolders/{folder_id}` (moves to Deleted Items).
- **Destructive:** yes
- **Returns:** `{ deleted: true, folder_id }`

### `outlook_contacts.permanent_delete_folder`
- **HTTP:** `POST /me/contactFolders/{folder_id}/permanentDelete`
- **Destructive:** yes
- **Returns:** `{ deleted: true, permanent: true, folder_id }`

### `outlook_contacts.create_contact`
- **Description:** Create a contact. Requires at least one of `display_name`, `given_name`, `surname`, `emails`, `primary_email`, `secondary_email` or `tertiary_email`. Optional `folder_id` targets a specific folder.
- **HTTP:** `POST /me/contacts` or `POST /me/contactFolders/{folder_id}/contacts`
- **Destructive:** yes
- **Parameter schema:** all `_CONTACT_FIELDS` (display_name, given_name, surname, middle_name, nickname, company_name, job_title, emails, business_phones, mobile_phone, home_phones, home_address, business_address, other_address, birthday, personal_notes, categories, title, generation, initials, yomi_given_name, yomi_surname, yomi_company_name, department, office_location, profession, manager, assistant_name, spouse_name, children, im_addresses, business_home_page, file_as, primary_email, secondary_email, tertiary_email) + `folder_id`.
- **Returns:** `{ contact: {...} }`

### `outlook_contacts.update_contact`
- **Description:** Patch fields on a contact (PATCH semantics).
- **HTTP:** `PATCH /me/contacts/{contact_id}`
- **Destructive:** yes
- **Parameter schema:** any contact field + `contact_id` (required).
- **Returns:** `{ contact: {...} }`

### `outlook_contacts.delete_contact`
- **Description:** Delete a contact.
- **HTTP:** `DELETE /me/contacts/{contact_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_id": {"type": "string"}}, "required": ["contact_id"]}
  ```
- **Returns:** `{ deleted: true, contact_id }`

### `outlook_contacts.get_contact_photo`
- **Description:** Fetch a contact's photo as binary JPEG (returned base64-encoded).
- **HTTP:** `GET /me/contacts/{contact_id}/photo/$value`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_id": {"type": "string"}}, "required": ["contact_id"]}
  ```
- **Returns:** `{ photo_bytes_base64, content_type }`

### `outlook_contacts.set_contact_photo`
- **Description:** Set or replace a contact's photo.
- **HTTP:** `PUT /me/contacts/{contact_id}/photo/$value`
- **Destructive:** yes
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_id": {"type": "string"}, "photo_bytes_base64": {"type": "string"}, "content_type": {"type": "string", "default": "image/jpeg"}, "confirm": {"type": "boolean"}}, "required": ["contact_id", "photo_bytes_base64", "confirm"]}
  ```
- **Returns:** `{ updated: true, contact_id }`

### `outlook_contacts.delta_contacts`
- **Description:** Incremental sync of contacts via Graph delta query. Initial call has no `delta_link`; subsequent calls reuse the link returned in `next_delta_link`.
- **HTTP:** `GET /me/contactFolders/{folder_id}/contacts/delta` (initial), or follow the prior `next_delta_link`. Without `folder_id` the adapter calls `GET /me/contacts/delta`, which Graph's delta reference does not list. That form is kept because existing callers send no `folder_id`; new callers should pass one.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"delta_link": {"type": "string"}, "folder_id": {"type": "string"}}}
  ```
- **Returns:** `{ contacts: [...], next_delta_link }`. Contacts deleted since the last sync come back with `removed: true` and only `id` set.

### `outlook_contacts.permanent_delete_contact`
- **Description:** Permanently delete a contact (moved to Recoverable Items purges, not Deleted Items).
- **HTTP:** `POST /me/contacts/{contact_id}/permanentDelete`
- **Destructive:** yes
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_id": {"type": "string"}}, "required": ["contact_id"]}
  ```
- **Returns:** `{ deleted: true, permanent: true, contact_id }`

### `outlook_contacts.get_contact_photo_metadata`
- **Description:** Photo size and media type without the bytes. 404 when the contact has no photo.
- **HTTP:** `GET /me/contacts/{contact_id}/photo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"contact_id": {"type": "string"}}, "required": ["contact_id"]}
  ```
- **Returns:** `{ photo: {id, height, width, content_type} }`

### Open extensions

Custom app data stored on a contact. `extension_name` is a reverse-DNS name such as `Com.Contoso.Referral`; `data` is a flat object of strings, numbers, booleans or lists of those. Keys `id`, `extensionName` and anything containing `@` are rejected. Responses are `{id, extension_name, data}`.

| Capability | HTTP | Destructive |
|---|---|---|
| `outlook_contacts.list_contact_extensions` | `GET /me/contacts/{contact_id}?$select=id&$expand=extensions` | no |
| `outlook_contacts.get_contact_extension` | `GET /me/contacts/{contact_id}/extensions/{extension_name}` | no |
| `outlook_contacts.create_contact_extension` | `POST /me/contacts/{contact_id}/extensions` | yes |
| `outlook_contacts.update_contact_extension` | `PATCH /me/contacts/{contact_id}/extensions/{extension_name}` (merges keys) | yes |
| `outlook_contacts.delete_contact_extension` | `DELETE /me/contacts/{contact_id}/extensions/{extension_name}` | yes |

`list_contact_extensions` is best-effort. Graph documents `$expand=extensions` on a contact only with a filter (`extensions($filter=id eq '{name}')`); the unfiltered expand used here is not a documented form and has not been checked against a live tenant. When the extension name is known, use `get_contact_extension`.

### Extended properties

MAPI single-value and multi-value extended properties on contacts and contact folders. `property_id` uses Graph's format, e.g. `String {66f5a359-4659-4830-9070-00047ec6ac6e} Name Color`.

| Capability | HTTP | Destructive |
|---|---|---|
| `outlook_contacts.get_contact_extended_property` | `GET /me/contacts/{contact_id}?$expand=singleValueExtendedProperties($filter=id eq '...')` (or `multiValueExtendedProperties` when `multi_value`) | no |
| `outlook_contacts.set_contact_extended_property` | `PATCH /me/contacts/{contact_id}` with `value` (single) or `values` (multi) | yes |
| `outlook_contacts.get_folder_extended_property` | `GET /me/contactFolders/{folder_id}?$expand=...` | no |
| `outlook_contacts.set_folder_extended_property` | `PATCH /me/contactFolders/{folder_id}` | yes |

Get returns `{ property: {id, value} }` (or `values` for multi-value), or `{ property: null }` when unset. Set takes exactly one of `value` or `values` and returns `BAD_REQUEST` for neither or both; the schema states this in the descriptions rather than a top-level `oneOf`, which some tool-calling clients reject. Set returns `{ updated: true, property_id }`.

### Master categories

The mailbox-wide category list whose names go in a contact's `categories` field. Colors are `none` or `preset0`..`preset24`. A category's name cannot change after creation; only its color can. Responses are `{id, display_name, color}`.

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `outlook_contacts.list_categories` | `GET /me/outlook/masterCategories` (all pages) | `MailboxSettings.Read` | no |
| `outlook_contacts.get_category` | `GET /me/outlook/masterCategories/{category_id}` | `MailboxSettings.Read` | no |
| `outlook_contacts.create_category` | `POST /me/outlook/masterCategories` | `MailboxSettings.ReadWrite` | yes |
| `outlook_contacts.update_category` | `PATCH /me/outlook/masterCategories/{category_id}` (color only) | `MailboxSettings.ReadWrite` | yes |
| `outlook_contacts.delete_category` | `DELETE /me/outlook/masterCategories/{category_id}` | `MailboxSettings.ReadWrite` | yes |

### `outlook_contacts.get_me`
- **Description:** Signed-in user's basic profile.
- **HTTP:** `GET /me?$select=id,displayName,givenName,surname,mail,userPrincipalName,preferredLanguage`
- **Scope:** `User.Read`
- **Returns:** `{ user: {id, display_name, given_name, surname, mail, user_principal_name, preferred_language} }`

### Change notifications

Graph webhooks for contact changes. The subscription resource is always `me/contacts` or `me/contactFolders/{folder_id}/contacts`; Graph needs `Contacts.Read` for either. `notification_url` must be HTTPS and must answer Graph's `validationToken` handshake. Contact subscriptions last at most 10080 minutes (7 days); `expiration_minutes` defaults to that and larger values are clamped. Renew before `expires_at`.

`clientState` is never returned; responses carry `has_client_state` instead. `list_subscriptions` drops subscriptions on non-contact resources (the Entra app may be shared with other Microsoft connectors), and get/renew/delete/reauthorize return `NOT_FOUND` for them.

| Capability | HTTP | Destructive |
|---|---|---|
| `outlook_contacts.create_subscription` | `POST /subscriptions` | yes |
| `outlook_contacts.list_subscriptions` | `GET /subscriptions` (all pages) | no |
| `outlook_contacts.get_subscription` | `GET /subscriptions/{subscription_id}` | no |
| `outlook_contacts.renew_subscription` | `GET` then `PATCH /subscriptions/{subscription_id}` with a new `expirationDateTime` | yes |
| `outlook_contacts.delete_subscription` | `GET` then `DELETE /subscriptions/{subscription_id}` | yes |
| `outlook_contacts.reauthorize_subscription` | `GET` then `POST /subscriptions/{subscription_id}/reauthorize` | yes |

Subscription shape: `{id, resource, change_types, notification_url, lifecycle_notification_url, expires_at, has_client_state}`.

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `https://graph.microsoft.com/Contacts.Read` (+ `offline_access`) | on | `list_contacts`, `get_contact`, `list_folders`, `delta_contacts`, `get_contact_photo`, `get_contact_photo_metadata`, `get_folder`, `list_child_folders`, `delta_folders`, `list_contact_extensions`, `get_contact_extension`, `get_contact_extended_property`, `get_folder_extended_property`, `create_subscription`, `list_subscriptions`, `get_subscription`, `renew_subscription`, `delete_subscription`, `reauthorize_subscription` |
| `https://graph.microsoft.com/Contacts.ReadWrite` (+ `offline_access`) | off | `create_contact`, `update_contact`, `delete_contact`, `set_contact_photo`, `permanent_delete_contact`, `create_folder`, `update_folder`, `delete_folder`, `permanent_delete_folder`, `create_contact_extension`, `update_contact_extension`, `delete_contact_extension`, `set_contact_extended_property`, `set_folder_extended_property` |
| `https://graph.microsoft.com/MailboxSettings.Read` (+ `offline_access`) | off | `list_categories`, `get_category` |
| `https://graph.microsoft.com/MailboxSettings.ReadWrite` (+ `offline_access`) | off | `create_category`, `update_category`, `delete_category` |
| `https://graph.microsoft.com/User.Read` (+ `offline_access`) | off | `get_me` |

## Verify method

**Probe:** `outlook_contacts.list_folders` with `top=1` (`GET /v1.0/me/contactFolders?$top=1`). One request, no fallback. It needs `Contacts.Read`, the default scope. The OAuth client refreshes an expired access token first; a revoked refresh token surfaces as `INVALID_TOKEN`.

**Status mapping:** 2xx is verified. 401/403 is `INVALID_TOKEN`, 429 is `RATE_LIMITED`, anything else is `UPSTREAM_ERROR`.

## Provider notes

- **Address model.** Outlook has three fixed address slots (`homeAddress`, `businessAddress`, `otherAddress`) — not a flat `addresses[]` array. Each slot is a single object with `street`, `city`, `state`, `postalCode`, `countryOrRegion`. The adapter normalizes `country`/`countryOrRegion` and `postal_code`/`postalCode` on write.
- **Phones.** `businessPhones[]` and `homePhones[]` are arrays of strings; `mobilePhone` is a single string. There's no per-phone "type" tag like in Google Contacts.
- **`$search` forbids `$orderby`.** The adapter drops `$orderby` automatically when `search` is supplied. Wraps the search term in double quotes (Graph requires this).
- **Categories** are user-defined labels at the mailbox level; they don't form a hierarchy like contact folders.
- **Delta paging.** Same shape as Outlook Calendar: pages with `@odata.nextLink`, terminal page carries `@odata.deltaLink`. The SDK wrapper aggregates and surfaces the deltaLink.
- **Multiple emails.** `emailAddresses[]` accepts `{address, name}`. Graph v1.0 also exposes fixed `primaryEmailAddress`, `secondaryEmailAddress` and `tertiaryEmailAddress` slots, written via `primary_email` / `secondary_email` / `tertiary_email` (a string or `{address, name}`).
- **Immutable IDs.** Graph's `Prefer: IdType="ImmutableId"` header is not sent. Contact IDs change when a contact moves folders; re-list after `update_folder` or a move.
- **Folder scoping is one-level on writes.** `create_contact` targets either `/me/contacts` (default folder) or `/me/contactFolders/{id}/contacts`. Nested folders work but require the leaf folder ID.

