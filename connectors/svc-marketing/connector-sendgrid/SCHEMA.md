# SendGrid Connector — Target Schema Spec

Target `parameter_schema` for every SendGrid capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/sendgrid.md`](../docs/agent-permissioning/sendgrid.md)
- Provider docs: <https://www.twilio.com/docs/sendgrid/api-reference>

## Design decisions (settled)

1. **`from_email` resolver-binds to `sendgrid.list_senders`.** Sender identity
   is the keystone permissioning lever. Per-account allowlist via the verified
   senders endpoint.
2. **`template_id` resolver-binds to `sendgrid.list_templates`.** Per-account
   enum, dynamic templates only.
3. **`list_id` resolver-binds to `sendgrid.list_lists`.** Per-account enum.
4. **`to` is runtime input** — array of recipient emails. Unbounded by
   SendGrid; operators should cap per-tenant at the permissioning layer.
5. **`subject` and `content` are unbounded free-text read-surfaces.** Gate
   with `max-length` at the permissioning layer if untrusted.
6. **`dynamic_template_data` stays free-form.** Per-template handlebars
   variable shapes vary; schema cannot encode the union.
7. **`send_mail` is flagged irreversible** — granting it lets the agent mail
   real recipients. Encourage capability-level deny in the permissioning doc.
8. **`add_contacts` flagged as audience-growth risk** — recommend deny in
   low-trust contexts.

## Shared property builders

```python
def _template_id_prop():
    return {
        "type": "string",
        "description": "SendGrid dynamic template ID",
        "x-enum-from": "sendgrid.list_templates",
        "x-enum-value-path": "$.templates[*].id",
        "x-enum-label-path": "$.templates[*].name",
    }


def _list_id_prop():
    return {
        "type": "string",
        "description": "SendGrid marketing list ID",
        "x-enum-from": "sendgrid.list_lists",
        "x-enum-value-path": "$.lists[*].id",
        "x-enum-label-path": "$.lists[*].name",
    }


def _from_email_prop():
    return {
        "type": "string",
        "format": "email",
        "description": "Sender email (must be verified)",
        "x-enum-from": "sendgrid.list_senders",
        "x-enum-value-path": "$.senders[*].from.email",
        "x-enum-label-path": "$.senders[*].from.email",
    }
```

## Per-capability target schemas

### `sendgrid.send_mail`

```python
{
    "type": "object",
    "properties": {
        "from_email": _from_email_prop(),
        "from_name": {"type": "string"},
        "reply_to": {"type": "string", "format": "email"},
        "to": {
            "type": "array",
            "items": {"type": "string", "format": "email"},
            "minItems": 1,
        },
        "subject": {"type": "string"},
        "content": {"type": "string"},
        "content_type": {
            "type": "string",
            "enum": ["text/plain", "text/html"],
            "default": "text/plain",
        },
        "template_id": _template_id_prop(),
        "dynamic_template_data": {"type": "object"},
        "batch_id": {"type": "string"},
        "send_at": {"type": "integer"},
    },
    "required": ["from_email", "to"],
}
```

Adapter requires either `template_id` or both `subject` and `content`.

---

### `sendgrid.list_templates`

```python
{
    "type": "object",
    "properties": {
        "generations": {
            "type": "string",
            "enum": ["legacy", "dynamic", "legacy,dynamic"],
            "default": "dynamic",
        },
        "page_size": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
    },
}
```

---

### `sendgrid.get_template`

```python
{
    "type": "object",
    "properties": {"template_id": _template_id_prop()},
    "required": ["template_id"],
}
```

---

### `sendgrid.list_contacts`

```python
{"type": "object", "properties": {}}
```

---

### `sendgrid.add_contacts`

```python
{
    "type": "object",
    "properties": {
        "contacts": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "email": {"type": "string", "format": "email"},
                    "first_name": {"type": "string"},
                    "last_name": {"type": "string"},
                    "custom_fields": {"type": "object"},
                },
                "required": ["email"],
            },
        },
        "list_ids": {"type": "array", "items": _list_id_prop()},
    },
    "required": ["contacts"],
}
```

---

### `sendgrid.list_lists`

```python
{
    "type": "object",
    "properties": {
        "page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
    },
}
```

---

### `sendgrid.get_list`

```python
{
    "type": "object",
    "properties": {
        "list_id": _list_id_prop(),
        "contact_sample": {"type": "boolean", "default": False},
    },
    "required": ["list_id"],
}
```

---

### `sendgrid.list_suppressions`

```python
{
    "type": "object",
    "properties": {
        "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100},
        "offset": {"type": "integer", "minimum": 0, "default": 0},
        "start_time": {"type": "integer"},
        "end_time": {"type": "integer"},
    },
}
```

---

### `sendgrid.get_email_stats`

```python
{
    "type": "object",
    "properties": {
        "start_date": {"type": "string", "format": "date"},
        "end_date": {"type": "string", "format": "date"},
        "aggregated_by": {
            "type": "string",
            "enum": ["day", "week", "month"],
            "default": "day",
        },
    },
    "required": ["start_date"],
}
```

---

### `sendgrid.list_senders`

```python
{"type": "object", "properties": {}}
```

## Notes

- Auth is a static API key sent as `Authorization: Bearer SG.xxxx`. No OAuth
  flow; rotation is a key swap. Credentials key: `api_key` (with `access_token`
  accepted as a fallback for parity with OAuth-style providers).
- The Mail Send endpoint (`POST /mail/send`) returns 202 with an empty body
  and `X-Message-Id` header; the adapter surfaces the message ID.
- The Marketing Contacts upsert (`PUT /marketing/contacts`) is asynchronous —
  the response contains a `job_id` that callers can poll. We surface it but
  do not poll inside the connector.

## Extended capabilities

The capabilities beyond the ten above are declared with `_cap(...)` in
`capabilities.py` and routed through `adapter.ROUTES`. Their schemas follow
the same conventions:

- ID params resolver-bind to the matching list capability with
  `x-enum-from` (for example `group_id` to `sendgrid.list_unsubscribe_groups`,
  `subuser_name` and `on_behalf_of` to `sendgrid.list_subusers`).
- Every path param is required. Body and query params mirror SendGrid's
  OpenAPI spec (`twilio/sendgrid-oai`), with descriptions rewritten as UI copy.
- Everything that creates, changes, deletes, or sends is `destructive`.
  Read-only POST searches (`search_contacts`, `search_email_logs`, and
  similar) are not.

The full list with HTTP routes and scopes is in `docs/sendgrid.md`.
