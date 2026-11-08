# HubSpot Connector — Target Schema Spec

Target `parameter_schema` for every HubSpot capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/hubspot.md`](../docs/agent-permissioning/hubspot.md)
- Provider docs: <https://developers.hubspot.com/docs/api/crm/understanding-the-crm>

## Design decisions (settled)

1. **Two credential modes, one wire shape.** `access_token` (OAuth 2.0) or
   `private_app_token` (static Private App token) — both serialize as
   `Authorization: Bearer <token>`. Adapter accepts either.
2. **`pipeline_id` resolver-binds to `hubspot.list_pipelines`** with
   `x-enum-depends-on: [objectType]` because the pipeline universe is per
   `objectType` (deals vs tickets). Each portal defines its own pipelines.
3. **`objectType` for pipelines is a closed `enum: [deals, tickets]`** — the
   HubSpot pipelines API only supports these two.
4. **`properties` stays a free-form `array<string>`.** Standard HubSpot
   properties (email, firstname, lastname, dealstage, etc.) plus per-portal
   custom properties — no closed enum exists. This IS the read-surface lever:
   operators should configure an allowlist of safe property names.
5. **`filterGroups` and `sorts` on `search_contacts` stay free-form
   `array<object>`.** Filter groups are recursive
   (`{filters: [{propertyName, operator, value}]}`) and operator semantics are
   portal-data-dependent. Documented as a broad read surface.
6. **`properties` on `create_contact` / `update_contact` stays free-form
   `object`.** Per-portal custom property shapes vary (string, number, enum,
   date, datetime, multi-select). Schema cannot encode the union. Granting
   write capabilities is equivalent to full contact control.
7. **`contact_id`, `deal_id` are runtime.** No resolver binding — come from a
   prior list/get/search.
8. **`engagement_type` is a closed `enum: [calls, emails, notes, meetings,
   tasks]`** routed to `/crm/v3/objects/{type}`. Adapter validates at runtime.
9. **`limit` clamped 1-100** (HubSpot's API max for CRM v3 list/search).
10. **Pagination via `after` cursor** (HubSpot `paging.next.after`). Returned
    as `next_after` in adapter responses.

## Shared property builders

```python
def _pipeline_id_prop():
    return {
        "type": "string",
        "description": "HubSpot pipeline ID (per-portal, varies by objectType)",
        "x-enum-from": "hubspot.list_pipelines",
        "x-enum-from-args": {"objectType": "$param:objectType"},
        "x-enum-value-path": "$.pipelines[*].id",
        "x-enum-label-path": "$.pipelines[*].label",
        "x-enum-depends-on": ["objectType"],
    }
```

The `_pipeline_id_prop` builder is declared but not yet consumed by a current
capability. Kept for future capabilities like `create_deal` /
`move_deal_to_stage` that take a `pipeline_id` directly.

## Per-capability target schemas

### `hubspot.list_contacts`

```python
{
    "type": "object",
    "properties": {
        "limit": _LIMIT_PROP,
        "after": _AFTER_PROP,
        "properties": _PROPERTIES_PROP,
        "associations": _ASSOCIATIONS_PROP,
        "archived": _ARCHIVED_PROP,
    },
}
```

Source for `contact_id` runtime resolution downstream.

---

### `hubspot.get_contact`

```python
{
    "type": "object",
    "properties": {
        "contact_id": {"type": "string", "description": "Runtime input"},
        "properties": _PROPERTIES_PROP,
        "associations": _ASSOCIATIONS_PROP,
        "archived": _ARCHIVED_PROP,
    },
    "required": ["contact_id"],
}
```

---

### `hubspot.create_contact`

```python
{
    "type": "object",
    "properties": {
        "properties": {"type": "object"},
        "associations": {"type": "array", "items": {"type": "object"}},
    },
    "required": ["properties"],
}
```

Adapter requires a non-empty `properties` map at runtime.

---

### `hubspot.update_contact`

```python
{
    "type": "object",
    "properties": {
        "contact_id": {"type": "string", "description": "Runtime input"},
        "properties": {"type": "object"},
    },
    "required": ["contact_id", "properties"],
}
```

---

### `hubspot.search_contacts`

```python
{
    "type": "object",
    "properties": {
        "query": {"type": "string"},
        "filterGroups": {"type": "array", "items": {"type": "object"}},
        "sorts": {"type": "array", "items": {"type": "object"}},
        "properties": _PROPERTIES_PROP,
        "limit": _LIMIT_PROP,
        "after": _AFTER_PROP,
    },
}
```

Broad read surface — `filterGroups` is recursive and can target any property.

---

### `hubspot.list_companies`

```python
{
    "type": "object",
    "properties": {
        "limit": _LIMIT_PROP,
        "after": _AFTER_PROP,
        "properties": _PROPERTIES_PROP,
        "associations": _ASSOCIATIONS_PROP,
        "archived": _ARCHIVED_PROP,
    },
}
```

---

### `hubspot.list_deals`

Same shape as `list_companies`.

---

### `hubspot.get_deal`

```python
{
    "type": "object",
    "properties": {
        "deal_id": {"type": "string", "description": "Runtime input"},
        "properties": _PROPERTIES_PROP,
        "associations": _ASSOCIATIONS_PROP,
        "archived": _ARCHIVED_PROP,
    },
    "required": ["deal_id"],
}
```

---

### `hubspot.list_pipelines`

```python
{
    "type": "object",
    "properties": {
        "objectType": {
            "type": "string",
            "enum": ["deals", "tickets"],
        },
    },
    "required": ["objectType"],
}
```

Source for `pipeline_id` binding.

---

### `hubspot.list_engagements`

```python
{
    "type": "object",
    "properties": {
        "engagement_type": {
            "type": "string",
            "enum": ["calls", "emails", "notes", "meetings", "tasks"],
        },
        "limit": _LIMIT_PROP,
        "after": _AFTER_PROP,
        "properties": _PROPERTIES_PROP,
        "associations": _ASSOCIATIONS_PROP,
        "archived": _ARCHIVED_PROP,
    },
    "required": ["engagement_type"],
}
```

## Extended capability schemas

Capabilities beyond the ones above are built from shared builders in
`capabilities.py` so related schemas stay identical:

- `_object_family` gives list/get/search (and create/update/delete when a write
  scope exists) for products, line items, quotes, leads, invoices, orders, carts,
  appointments, courses, listings, services, projects, discounts, fees, taxes,
  commerce payments and subscriptions, CRM user records, partner clients and
  services, goals, feedback submissions, and payments. The ID param is `<singular>_id` and binds to
  the family's list capability with `x-enum-from`.
- `_batch_family` gives batch read/create/update/upsert/archive for contacts,
  companies, deals, tickets, every writable object family, engagements (with
  `engagement_type`), and custom object records (with `object_type`). Read-only
  families get `batch_read_*` only. `inputs` and `ids` are capped at 100.
- `_merge_cap` gives `merge_<objects>` with `primary_id` and `merge_id`.
- `_cms_family` gives list/get, create/update/delete, batch read/create/update/archive,
  language-group calls, draft, revision, clone, schedule, and A/B test calls for blog
  posts, authors, tags, blogs, website pages, landing pages, and landing page folders,
  each only where HubSpot supports it. The ID param is `<singular>_id`, bound to
  `list_<objects>`; create takes the content object (`post`, `page`, ...) and updates
  take `changes`.
- Association, property, pipeline-stage, list, and custom-object IDs bind to their
  list capabilities with `x-enum-depends-on` on the parent params.

The full table with HTTP routes and scopes lives in `docs/hubspot.md`.

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] No runtime-only `contact_id` / `deal_id` carries `x-enum-from`.
- [ ] `objectType` and `engagement_type` are closed enums.
- [ ] `limit` clamped 1-100 in adapter (HubSpot API max).
- [ ] `pytest -x` clean.

## Known follow-ups

1. **`hubspot.list_owners` capability** — would unlock binding for
   `hubspot_owner_id` property values once write capabilities expand.
2. **`hubspot.list_object_properties` capability** — would surface per-portal
   property metadata (name, type, options) and unlock a closed `properties[]`
   enum source for read-surface allowlists.
3. **`hubspot.list_property_groups`** — companion to property metadata.
4. **`hubspot.create_deal` / `update_deal` / `create_company`** — would consume
   `pipeline_id` (already declared) and a `deal_stage` binding depending on
   `pipeline_id`.
5. **`hubspot.list_tickets`** — completes parity with the pipelines binding.
6. **Associations API** — first-class capability for managing object↔object
   links (currently only inline on get/create).
