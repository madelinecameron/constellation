# HubSpot — Agent Permissioning Field Catalog

- **Connector path:** `svc-crm-sales/connector-hubspot`
- **Provider docs reviewed:**
  - <https://developers.hubspot.com/docs/api/crm/understanding-the-crm>
  - <https://developers.hubspot.com/docs/api/crm/contacts>
  - <https://developers.hubspot.com/docs/api/crm/search>
  - <https://developers.hubspot.com/docs/api/crm/pipelines>
  - <https://developers.hubspot.com/docs/api/crm/engagements>
- **Capabilities covered:** 10

## Summary

HubSpot CRM v3 is REST + OAuth-scope-granular (per object type: `contacts.read`,
`contacts.write`, `companies.read`, `deals.read`, etc.). It also accepts
**Private App access tokens** — static bearer tokens minted in
Settings → Integrations → Private Apps. Private App tokens do not expire and
carry the scopes selected at creation; **operators are responsible for rotating
them**, since there is no refresh flow.

Two HubSpot-specific levers dominate the permissioning surface:

1. **`properties` (free-form `array<string>`)** — present on nearly every read
   capability. This is the read-surface lever: HubSpot returns standard
   properties by default, but operators can request any custom property by
   name (including portal-defined PII fields). Operators should configure a
   per-connector property allowlist.
2. **`filterGroups` on `search_contacts`** — recursive filter trees over any
   property. Granting `search_contacts` is effectively equivalent to granting
   full-portal contact read.

Per-portal variability: pipeline IDs (and their stages), custom property names,
and engagement subtypes vary per HubSpot portal. The connector binds
`pipeline_id` to `hubspot.list_pipelines` with `x-enum-depends-on: [objectType]`.

## Capabilities

### `hubspot.list_contacts` — List contacts

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `properties` | Read-surface lever. Free-form per-portal property names; default response is limited but operator-supplied names can expose PII fields. | `allowlist` (operator-defined safe properties) |
| `associations` | Pulls in linked deals/companies/tickets — broadens the read graph. | `allowlist` |
| `limit` | Bounded (1-100). | range |

Source for `contact_id` runtime resolution.

---

### `hubspot.get_contact` — Get a single contact

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `contact_id` | Opaque runtime ID. No board-style scoping in HubSpot. | none |
| `properties` | Same lever as `list_contacts`. | `allowlist` |
| `associations` | Same lever as `list_contacts`. | `allowlist` |

---

### `hubspot.create_contact` — Create a new contact

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `properties` keys | `object` | per-portal property metadata | — | HubSpot Properties API (not yet exposed) |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `properties` | The keystone — `{property_name: value}` where each value's shape depends on the property type (string, number, enum, multi-enum, date, datetime). Schema cannot encode per-portal property shapes. Granting `create_contact` is equivalent to full contact-write. | capability-level deny |
| `associations` | Inline association payload — can link the new contact to arbitrary deals/companies/tickets. | capability-level deny |

**Format hints needed**

_None._

**Plumbing / excluded**

_None._

---

### `hubspot.update_contact` — Update contact properties

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `contact_id` | Opaque runtime ID. | none |
| `properties` | Same shape and risk as `create_contact.properties`. Setting `lifecyclestage`, `hs_lead_status`, or `email` can cascade through HubSpot workflows. | capability-level deny |

---

### `hubspot.search_contacts` — Filter-tree search across contacts

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `query` | Free-text search across HubSpot's default searchable properties. | `max-length` |
| `filterGroups` | Recursive. Each filter targets a `propertyName` with an operator (`EQ`, `NEQ`, `HAS_PROPERTY`, `CONTAINS_TOKEN`, etc.). Can be used to enumerate the entire contact corpus by paging through filter slices. Granting `search_contacts` is equivalent to granting full contact read. | capability-level deny if operator wants to scope read |
| `sorts` | Order by any property — low-risk. | none |
| `properties` | Same read-surface lever as `list_contacts`. | `allowlist` |
| `limit` | Bounded (1-100). | range |

---

### `hubspot.list_companies` — List companies

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `properties` | Read-surface lever (per-portal company properties). | `allowlist` |
| `associations` | Broadens read graph. | `allowlist` |
| `limit` | Bounded (1-100). | range |

---

### `hubspot.list_deals` — List deals

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `properties` | Read-surface lever — deals carry `amount`, `dealstage`, owner fields, custom fields. | `allowlist` |
| `associations` | Broadens read graph to contacts/companies. | `allowlist` |
| `limit` | Bounded (1-100). | range |

---

### `hubspot.get_deal` — Get a single deal

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `deal_id` | Opaque runtime ID. | none |
| `properties` | Same lever as `list_deals`. | `allowlist` |

---

### `hubspot.list_pipelines` — List pipelines for an object type

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `objectType` | `string` | `[deals, tickets]` | closed enum | HubSpot Pipelines API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `objectType` | Closed enum — HubSpot pipelines only exist for deals and tickets. | enum |

Source for the `pipeline_id` resolver binding (depends on `objectType`).
Currently no capability consumes `pipeline_id` directly — kept for future
`create_deal` / `move_deal_to_stage`.

---

### `hubspot.list_engagements` — List engagements by type

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `engagement_type` | `string` | `[calls, emails, notes, meetings, tasks]` | closed enum | HubSpot Engagements API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `engagement_type` | Routes to a different endpoint per type. `emails` and `calls` carry the highest-sensitivity content (body text, transcripts). | enum + capability-level deny per type if needed |
| `properties` | Read-surface lever — engagement bodies can include `hs_email_text`, `hs_call_body`, etc. | `allowlist` |
| `limit` | Bounded (1-100). | range |

## Cross-capability themes

- **Credentials.** Two modes: OAuth 2.0 `access_token` (refreshed by the
  platform; assume valid at execute-time) and Private App `private_app_token`
  (static — operator-managed rotation). Adapter accepts either; both wire as
  `Authorization: Bearer <token>`.
- **`properties[]` is the dominant read-surface lever.** Present on every
  read capability. HubSpot returns a small default property set; agents can
  request any custom property name by string. Operators should ship a default
  allowlist that excludes obvious PII (SSN, credit-card hashes, internal
  scoring fields) and override per-deployment.
- **`filterGroups` makes `search_contacts` equivalent to full contact read.**
  Recursive filter trees can target any property with any operator; combined
  with pagination, an agent can enumerate the entire contact corpus.
- **`create_contact.properties` and `update_contact.properties` cannot be
  schema-constrained.** Per-portal custom property shapes vary
  (string / number / enum / multi-enum / date / datetime). Granting either
  capability is equivalent to full contact-write. Treat as capability-level
  deny when scoping.
- **`pipeline_id` and pipeline stages vary per portal.** Bound to
  `hubspot.list_pipelines` with `x-enum-depends-on: [objectType]`. Stages live
  inside each pipeline's `stages[]` array (resolver path
  `$.pipelines[*].stages[*].id`).
- **Private App tokens are static.** Unlike OAuth, there is no refresh. Document
  this in the credential UX — operators are responsible for rotation, and a
  leaked Private App token retains its full scope set until manually revoked
  in the HubSpot UI.
- **Engagement subtypes route to different endpoints.**
  `calls / emails / notes / meetings / tasks` map 1:1 to
  `/crm/v3/objects/{type}`. `emails` and `calls` carry the most sensitive
  payloads.
- **No portal/workspace selector.** Unlike multi-workspace providers (Asana,
  Monday, Slack), a single HubSpot token is bound to a single portal. There is
  no outer `portal_id` permissioning hinge — the token itself IS the scope
  root.
