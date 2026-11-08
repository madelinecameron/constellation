# Mailchimp Marketing Connector — Target Schema Spec

Target `parameter_schema` for every Mailchimp capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/mailchimp.md`](../docs/agent-permissioning/mailchimp.md)
- Provider docs: <https://mailchimp.com/developer/marketing/api/>

## Design decisions (settled)

1. **`list_id` resolver-binds to `mailchimp.list_audiences`.** Per-account enum.
2. **`campaign_id` resolver-binds to `mailchimp.list_campaigns`.** Per-account enum.
3. **`email` is runtime input.** Adapter MD5-hashes (lowercased) before calling
   the per-member endpoints. Schema declares `format: email`.
4. **`merge_fields` stays free-form object.** Per-audience merge field tags
   (`FNAME`, `LNAME`, custom) vary; schema cannot encode the union. Documented inline.
5. **Member `status` is enumerated** (`subscribed | unsubscribed | cleaned |
   pending | transactional`).
6. **`send_campaign` is flagged irreversible** — granting it lets the agent
   mail real recipients. Encourage capability-level deny in the permissioning doc.

## Shared property builders

```python
def _list_id_prop():
    return {
        "type": "string",
        "description": "Mailchimp audience (list) ID",
        "x-enum-from": "mailchimp.list_audiences",
        "x-enum-value-path": "$.audiences[*].id",
        "x-enum-label-path": "$.audiences[*].name",
    }


def _campaign_id_prop():
    return {
        "type": "string",
        "description": "Mailchimp campaign ID",
        "x-enum-from": "mailchimp.list_campaigns",
        "x-enum-value-path": "$.campaigns[*].id",
        "x-enum-label-path": "$.campaigns[*].settings.title",
    }
```

## Per-capability target schemas

### `mailchimp.list_audiences`

```python
{
    "type": "object",
    "properties": {
        "count": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 25},
        "offset": {"type": "integer", "minimum": 0, "default": 0},
    },
}
```

---

### `mailchimp.get_audience`

```python
{
    "type": "object",
    "properties": {"list_id": _list_id_prop()},
    "required": ["list_id"],
}
```

---

### `mailchimp.list_members`

```python
{
    "type": "object",
    "properties": {
        "list_id": _list_id_prop(),
        "status": {
            "type": "string",
            "enum": [
                "subscribed",
                "unsubscribed",
                "cleaned",
                "pending",
                "transactional",
            ],
        },
        "count": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 25},
        "offset": {"type": "integer", "minimum": 0, "default": 0},
    },
    "required": ["list_id"],
}
```

---

### `mailchimp.get_member`

```python
{
    "type": "object",
    "properties": {
        "list_id": _list_id_prop(),
        "email": {"type": "string", "format": "email"},
    },
    "required": ["list_id", "email"],
}
```

---

### `mailchimp.add_or_update_member`

```python
{
    "type": "object",
    "properties": {
        "list_id": _list_id_prop(),
        "email": {"type": "string", "format": "email"},
        "status": {
            "type": "string",
            "enum": [
                "subscribed",
                "unsubscribed",
                "cleaned",
                "pending",
                "transactional",
            ],
            "default": "subscribed",
        },
        "merge_fields": {
            "type": "object",
            "description": (
                "Per-audience merge fields as {tag: value}. Each audience "
                "defines its own merge field tags — schema cannot encode "
                "the union."
            ),
        },
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["list_id", "email"],
}
```

---

### `mailchimp.archive_member`

```python
{
    "type": "object",
    "properties": {
        "list_id": _list_id_prop(),
        "email": {"type": "string", "format": "email"},
    },
    "required": ["list_id", "email"],
}
```

---

### `mailchimp.list_campaigns`

```python
{
    "type": "object",
    "properties": {
        "status": {
            "type": "string",
            "enum": ["save", "paused", "schedule", "sending", "sent"],
        },
        "list_id": _list_id_prop(),
        "count": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 25},
        "offset": {"type": "integer", "minimum": 0, "default": 0},
    },
}
```

---

### `mailchimp.get_campaign`

```python
{
    "type": "object",
    "properties": {"campaign_id": _campaign_id_prop()},
    "required": ["campaign_id"],
}
```

---

### `mailchimp.create_campaign`

```python
{
    "type": "object",
    "properties": {
        "list_id": _list_id_prop(),
        "type": {
            "type": "string",
            "enum": ["regular", "plaintext", "absplit", "rss", "variate"],
            "default": "regular",
        },
        "subject_line": {"type": "string"},
        "preview_text": {"type": "string"},
        "title": {"type": "string"},
        "from_name": {"type": "string"},
        "reply_to": {"type": "string", "format": "email"},
    },
    "required": ["list_id", "subject_line", "from_name", "reply_to"],
}
```

---

### `mailchimp.send_campaign`

```python
{
    "type": "object",
    "properties": {"campaign_id": _campaign_id_prop()},
    "required": ["campaign_id"],
}
```

## Extended capabilities

The 269 capabilities after `list_reports` are built with `_cap()` in
`capabilities.py` and executed through `ROUTES` in `adapter.py`. The full list
with HTTP routes and scopes is in [`../docs/mailchimp.md`](../docs/mailchimp.md).
They follow these rules:

1. **Every ID resolver-binds to its list capability.** For example `store_id`
   uses `x-enum-from: mailchimp.list_stores`, `interest_category_id` uses
   `mailchimp.list_interest_categories`, and `link_id` uses
   `mailchimp.list_report_click_details`. Only `journey_id` and `step_id` are
   free input, because Mailchimp has no endpoint that lists journeys.
2. **Member-scoped routes take `email`, not a hash.** The adapter fills
   `{subscriber_hash}` with `md5(lowercase(email))`.
3. **List capabilities share `count` (1 to 1000, default 25) and `offset`.**
   Endpoints that Mailchimp does not paginate leave them out.
   `list_landing_pages` takes only `count`, because `GET /landing-pages` has
   no `offset`.
4. **Nested provider objects stay `type: object`** with a description that names
   their keys (`settings`, `recipients`, `contact`, `campaign_defaults`,
   `customer`, `address`, and others). The adapter forwards only the
   top-level fields each schema declares.
5. **Every non-GET capability is `destructive: True`.** This includes the
   pre-existing `add_or_update_member`, `create_campaign`, and
   `update_member_tags`.
6. **The original list capabilities accept Mailchimp's optional filters.**
   `_LEGACY_FILTER_PROPS` adds date windows, sorting, and include flags to
   `list_audiences`, `list_members`, `list_campaigns`, `list_templates`,
   `list_segments`, `list_automations`, `list_reports`, and others. The
   original write capabilities (`add_or_update_member`, `create_campaign`,
   `schedule_campaign`, `update_member_tags`) also accept the rest of
   Mailchimp's optional body fields. Each is optional, so existing calls are
   unchanged.
7. **`list_contacts` pages by cursor.** It takes `count` and `cursor` and
   returns `next_cursor` instead of `total_items`.
8. **Existing scopes keep their meaning.** `audiences:write` covers
   member-level writes (members, tags, events, notes). Writes on a whole
   audience, its fields, interests, forms, surveys, and webhooks, plus
   `batch_subscribe_members`, `delete_member_permanently`, and
   `forget_contact`, need the new `audiences:admin` scope. Omni-channel
   contacts use `contacts:read` and `contacts:write`. `search_members`
   requires `list_id`, so it stays inside one audience.

## Notes

- Mailchimp API key format is `<key>-<dc>` (e.g. `abc123-us17`). The adapter
  derives `{dc}` from the suffix to build `https://{dc}.api.mailchimp.com/3.0`.
  HTTP Basic auth: username `anystring`, password `<api-key>`.
- Member identifier in URLs is `MD5(lowercase(email))`. The adapter handles
  hashing; capabilities expose plain `email`.
