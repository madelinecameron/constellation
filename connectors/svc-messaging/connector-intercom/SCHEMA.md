# Intercom Connector — Schema Notes

Companion to [`../docs/intercom.md`](../docs/intercom.md).
This file records connector-local decisions and the deltas where the
implementation diverges (intentionally) from the upstream spec.

## Provider & auth

- **Provider ID:** `intercom`
- **Auth flow:** OAuth 2.0 (Authorization Code). Tokens are long-lived; the
  adapter does not refresh.
- **Authorize URL:** `https://app.intercom.com/oauth`
- **Token URL:** `https://api.intercom.io/auth/eagle/token`
- **Required env vars (backend, not the connector):**
  - `INTERCOM_CLIENT_ID`
  - `INTERCOM_CLIENT_SECRET`
- **Redirect URI registered in Intercom Developer Hub:**
  `https://api.constellation.com/oauth/callback/intercom`
- **API version pin:** `Intercom-Version: 2.13` on every request.

## Credentials shape

The connector reads three keys from `credentials`:

| Key | Required | Source | Notes |
|---|---|---|---|
| `access_token` | yes | OAuth callback | Bearer token |
| `token_type` | no | OAuth callback | Defaults to `Bearer` |
| `region` | no | `GET /me.app.region` at connect time | One of `US`, `EU`, `AU`; defaults to `US` |

The backend MUST resolve `region` once during the connect flow (by calling
`intercom.get_me`) and persist it onto the integration record. Cross-region
calls return 404.

## Capability namespace

All capabilities use the `intercom.*` namespace. See `capabilities.py` for
the full declaration list (135 capabilities). The per-capability table
lives in `../docs/intercom.md`.

## Permissions, not scopes

Intercom OAuth tokens carry the union of every permission configured for
the app in the Developer Hub. There is no per-token narrowing and no
`scope` parameter sent during authorize. The `scope_options` array in
`capabilities.py` documents which Hub permission gates each capability so
operators can configure the app correctly; the platform does not enforce
them at runtime.

Permissions to enable in the Hub:

| Intercom Hub permission | Required for |
|---|---|
| Read admins | `list_admins`, `get_me`, `get_admin`, `list_admin_activity_logs` |
| Read teams | `list_teams`, `get_team` |
| Read conversations | `list_conversations`, `search_conversations`, `get_conversation` |
| Write conversations | conversation replies, notes, assignment, state, tagging, create/update/delete, redaction, participants, ticket conversion, and `send_outbound_message` |
| Read users/leads | contact, visitor, note, segment, tag, and subscription reads; `list_segments`, `get_segment`, `list_company_contacts` |
| Write users/leads | contact create/update/delete, merge, archive, block, company links, notes, tags, subscriptions, and visitor update/convert |
| Read tags | `list_tags`, `get_tag`, `list_contact_tags` |
| Write tags | create, rename, and delete tags; tag conversations, contacts, companies, and tickets |
| Read articles | Help Center article, help center, and collection reads |
| Read tickets / Write tickets | ticket reads; ticket, ticket type, and ticket attribute writes |
| Read companies / Write companies | company reads; company upsert, update, delete, and bulk tagging |
| Write admins | `set_admin_away` |
| Write articles | article and Help Center collection writes |
| Read / Write internal articles | internal article reads, search, and writes |
| Read news / Write news | News items and newsfeeds |
| Read / Write data attributes | `list_data_attributes`, `create_data_attribute`, `update_data_attribute` |
| Read / Write events | `list_data_events`, `submit_data_event`, `create_data_event_summaries` |
| Read / Write custom objects | custom object instance lookups and writes |
| Export content data | `create_data_export`, `get_data_export`, `cancel_data_export` |
| Phone call redirects | `create_phone_call_redirect` |
| Read / Write AI content | content import sources and external pages |

`scope_options` in `capabilities.py` is the authoritative mapping; every
capability appears under at least one option.

## Destructive-operation guards

Policy: every capability that creates, changes, deletes, or sends data is
flagged `destructive`, whether it is reversible or not. Reads are not.
The shared shell prefixes those descriptions with a confirm-with-user
hint, so the agent treats `add_note` and `create_contact_note`, or
`tag_conversation` and `tag_ticket`, the same way.

## Response scrubbing

| Capability | Field | Reason |
|---|---|---|
| `intercom.get_me` | `app.secret` | Workspace signing secret is not present in v2.13 of `/me`, but is dropped defensively in case a later revision surfaces it. The agent never needs it. |

All other endpoints return data the operator is intentionally exposing
(contact emails, conversation bodies, admin names). PII is the product;
credential material is not.

## Pagination

- List endpoints expose `pages.next.starting_after`; the schemas use
  `x-enum-has-more-path` so the resolver UI can paginate transparently.
- `per_page` is clamped server-side to the Intercom limit per surface
  (150 for conversations/contacts, 50 for articles).

## Spec gaps filled

The upstream spec leaves three open questions; this connector resolves
them as follows:

1. **Default `admin_id`.** Not auto-defaulted in v1. The capability schemas
   make `admin_id` required on every write so the policy layer can
   allowlist exactly one admin per grant. The backend MAY inject the
   workspace-owner admin id at connect time later; the adapter does not
   currently do so.
2. **Query DSL helpers.** Not added in v1. `search_conversations` and
   `search_contacts` expose the raw Intercom DSL; layered helpers can be
   added later without breaking changes.
3. **Article writes.** Exposed as `create_article`, `update_article`,
   `delete_article`, plus Help Center collection writes. All are flagged
   `destructive`.

## Spec notes

- `update_company` (`PUT /companies/{id}`) has no request body in the
  2.13 description. Its fields follow the 2.14 `update_company_request`
  (name, plan, size, website, industry, monthly_spend, custom_attributes);
  `company_id` cannot be changed after creation.

## Excluded endpoints

| Endpoint | Reason |
|---|---|
| `GET /download/content/data/{job}` | Gzipped CSV download; binary payloads do not fit the JSON contract. `get_data_export` returns `download_url`. |
| Webhook topics | Configured in the Developer Hub; no REST API. |

## Path segments

Every capability percent-encodes each ID it places in a URL path as a
single segment and rejects `.`/`..`, so parameters cannot change the path
or host.

## Filter parameter mapping (`list_conversations`)

Intercom's `GET /conversations` accepts the assignee filter as
`admin_assignee_id` and `team_assignee_id` rather than the
`admin_id`/`team_id` shapes used in the capability schema. The adapter
translates the surface names to Intercom's names on the way out so the
schema stays readable for agents.
