# Apple Contacts (iCloud) — Agent Permissioning Field Catalog

- **Connector path:** `svc-contacts/connector-apple`
- **Provider docs reviewed:**
  - RFC 6352 (CardDAV), RFC 6350 (vCard 4.0), RFC 2426 (vCard 3.0)
  - https://developer.apple.com/library/archive/documentation/AppleApplications/Conceptual/CalendarServerProgGuide/CardDAVOverview/CardDAVOverview.html
- **Capabilities covered:** 21

## Summary

Apple Contacts runs on iCloud's CardDAV service (`contacts.icloud.com`). There is no OAuth; agents authenticate with HTTP Basic using the user's Apple ID and an **app-specific password**. Apple accounts that have two-factor authentication enabled (the default for years) **must** use an app-specific password — the account password itself is rejected.

The permissioning hinge is **`addressbook_url`**: a CardDAV collection URL like `https://p01-contacts.icloud.com/123456789/carddavhome/card/`. Users typically have a single iCloud "Contacts" address book, but the protocol supports multiple. Resolver-bind agent policy to one URL.

## Credential shape

```json
{
  "username": "user@example.com",
  "password": "<app-specific-password>"
}
```

Generate app-specific passwords at https://account.apple.com/. They cannot be inspected after creation. Revoke from the same page.

## Capabilities

### `apple_contacts.list_addressbooks` — Discover collections

No permissioning-relevant params. Source for the `addressbook_url` binding.

**Plumbing / excluded**

`addressbook_home_set` is a discovery shortcut.

---

### `apple_contacts.list_contacts` — REPORT addressbook-query

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `addressbook_url` | Scope. | `allowlist` (resolver-bound) |

CardDAV has no pagination at the protocol level — the full enumeration is returned in a single REPORT response.

---

### `apple_contacts.get_contact` — Fetch by URL

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `contact_url` | Must live under an allowed `addressbook_url` prefix. | `regex-allowlist` |

---

### `apple_contacts.create_contact` — PUT vCard

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `addressbook_url` | Destination collection. | `allowlist` (resolver-bound) |
| `emails` | Recipient field — agents could create phishing targets. | `regex-allowlist` |
| `phones` | Same. | — |
| `addresses` | PII. | — |
| `uid` | Caller-supplied UID can collide with an existing contact; the adapter sends `If-None-Match: *` to refuse overwrite. | — |

**Plumbing / excluded**

`full_name`, `given_name`, `family_name`, `middle_name`, `organization`, `title`, `note`.

---

### `apple_contacts.update_contact` — GET → mutate → PUT

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `contact_url` | Target. | `regex-allowlist` (addressbook prefix) |
| `emails` / `phones` | Same as create. | `regex-allowlist` |

**Plumbing / excluded**

`etag` (auto-fetched), plus all other contact fields.

---

### `apple_contacts.delete_contact` — DELETE

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `contact_url` | Target. | `regex-allowlist` (addressbook prefix) |

**Plumbing / excluded**

`etag` (If-Match guard).

---

### `apple_contacts.search_contacts` — addressbook-query with prop-filter

**Should-be-enum**

| Field | Current | Proposed | Source |
|-------|---------|----------|--------|
| `prop` | enum `FN`, `EMAIL`, `TEL`, `N`, `ORG` | same | RFC 6352 |
| `match_type` | enum `equals`, `contains`, `starts-with`, `ends-with` | same | RFC 6352 |
| `filters[].prop` | enum `FN`, `EMAIL`, `TEL`, `N`, `ORG`, `NICKNAME`, `TITLE`, `NOTE`, `ADR`, `URL`, `UID` | same | RFC 6352 |
| `test` | enum `anyof`, `allof` | same | RFC 6352 |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `addressbook_url` | Scope. | `allowlist` (resolver-bound) |
| `query` | Free-text. Caps inadvertent enumeration. | — |
| `filters` | Free-text per field; a `negate` filter can match almost every card. | — |
| `limit` | Caps result size (1 to 1000). | `max` |

---

### `apple_contacts.sync_contacts` — REPORT sync-collection

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `addressbook_url` | Scope. | `allowlist` (resolver-bound) |

**Plumbing / excluded**

`sync_token` (server-issued cursor), `limit` (page size), `include_vcards` (adds card bodies to the delta).

---

### `apple_contacts.get_principal` / `apple_contacts.get_addressbook` / `apple_contacts.get_me_card` — metadata reads

No contact data is returned. `get_addressbook` takes `addressbook_url`; resolver-bind it like `list_contacts`.

---

### `apple_contacts.get_contact_photo` / `set_contact_photo` / `remove_contact_photo`

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `contact_url` | Target. | `regex-allowlist` (addressbook prefix) |
| `photo_bytes_base64` | Agent-supplied image. Capped at 1 MiB by the adapter. | — |

**Plumbing / excluded**

`content_type`, `etag`.

---

### Groups: `list_groups`, `get_group`, `create_group`, `update_group`, `delete_group`, `modify_group_members`

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `addressbook_url` | Scope for list/create. | `allowlist` (resolver-bound) |
| `group_url` | Target. Group cards live in the same collection as contacts. | `regex-allowlist` (addressbook prefix) |
| `add_member_uids` / `member_uids` | Which contacts get pulled into a group. | — |

**Plumbing / excluded**

`name`, `uid`, `etag`, `remove_member_uids`.

---

## Cross-capability themes

- **`addressbook_url` is the universal hinge.** Resolver-bind to `list_addressbooks`.
- **`contact_url` is runtime-issued** by `list_contacts`/`search_contacts`/`sync_contacts`. Policy should constrain it to the `addressbook_url` prefix.
- **App-specific passwords are the credential.** Same gotcha as Apple Calendar: a normal Apple ID password fails on accounts with 2FA enabled.
- **Recipient surface is `emails` + `phones`.** Domain allowlist via regex.
- **vCard bodies are opaque blobs** at the policy layer. `raw_vcard` is exposed for round-tripping; redact at the policy layer for sensitive deployments.
- **No pagination.** `list_contacts` returns the full address book in one response — bound `addressbook_url` to a single (typically small) collection.
- **Sync tokens can be invalidated.** Callers must fall back to `list_contacts` on errors.
