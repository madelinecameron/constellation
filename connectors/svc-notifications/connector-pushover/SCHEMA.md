# Pushover Connector — Target Schema Spec

Target `parameter_schema` for every Pushover capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/pushover.md`](../docs/agent-permissioning/pushover.md)
- Provider docs: <https://pushover.net/api>

## Design decisions (settled)

1. **No OAuth.** Pushover uses static credentials: an app `token` (per-app) and
   a `user` key (per-recipient). Both are passed as form fields on every call.
   Stored in credentials as `access_token` (app token) and `user_key` (default
   user key). `user` is also a per-call param that overrides the default.
2. **`user` is free-text — no list-users API.** Resolver is inert. Permissioning
   relies on an operator-maintained allowlist on the user key string.
3. **`device` resolver-binds to `pushover.validate_user.devices`.** Per-user
   enum derived at runtime from the user's registered device list.
4. **`sound` resolver-binds to `pushover.list_sounds`.** Per-app enum (rare
   custom sounds aside, the list is universal).
5. **`priority` is enum -2..2.** Emergency (=2) requires `retry`/`expire` and
   returns a receipt — the receipt is opaque runtime data.
6. **Attachments via base64.** `attachment_base64` keeps the adapter wire shape
   uniform with the rest of the platform (no multipart). Pushover caps at 2.5MB.
7. **`receipt` IDs are runtime.** No bindings — they come from prior send calls.

## Shared property builders

```python
def _user_prop():
    return {
        "type": "string",
        "description": (
            "Pushover user or group key (30-char alphanumeric). Optional; "
            "defaults to credentials.user_key. No list-users API exists — "
            "operators apply a free-text allowlist."
        ),
    }


def _device_prop():
    return {
        "type": "string",
        "description": "...",
        "x-enum-from": "pushover.validate_user",
        "x-enum-value-path": "$.devices[*]",
        "x-enum-label-path": "$.devices[*]",
    }


def _priority_prop():
    return {
        "type": "integer",
        "enum": [-2, -1, 0, 1, 2],
        "description": "...",
    }


def _sound_prop():
    return {
        "type": "string",
        "description": "Notification sound id (use pushover.list_sounds).",
        "x-enum-from": "pushover.list_sounds",
        "x-enum-value-path": "$.sounds[*].id",
        "x-enum-label-path": "$.sounds[*].label",
    }
```

## Per-capability target schemas

### `pushover.send_message`

```python
{
    "type": "object",
    "properties": {
        "message": {"type": "string", "maxLength": 1024},
        "title": {"type": "string", "maxLength": 250},
        "user": _user_prop(),
        "priority": _priority_prop(),
        "sound": _sound_prop(),
        "device": _device_prop(),
        "url": {"type": "string", "format": "uri", "maxLength": 512},
        "url_title": {"type": "string", "maxLength": 100},
        "html": {"type": "boolean"},
        "monospace": {"type": "boolean"},
        "timestamp": {"type": "integer"},
        "ttl": {"type": "integer", "minimum": 1},
        "retry": {"type": "integer", "minimum": 30},
        "expire": {"type": "integer", "minimum": 0, "maximum": 10800},
        "callback": {"type": "string", "format": "uri"},
        "tags": {"type": "string", "maxLength": 1024},
        "attachment_base64": {"type": "string"},
        "attachment_type": {"type": "string"},
    },
    "required": ["message"],
}
```

---

### `pushover.send_glance`

```python
{
    "type": "object",
    "properties": {
        "user": _user_prop(),
        "title": {"type": "string", "maxLength": 100},
        "text": {"type": "string", "maxLength": 100},
        "subtext": {"type": "string", "maxLength": 100},
        "count": {"type": "integer"},
        "percent": {"type": "integer", "minimum": 0, "maximum": 100},
        "device": _device_prop(),
    },
}
```

---

### `pushover.validate_user`

```python
{
    "type": "object",
    "properties": {
        "user": _user_prop(),
        "device": {"type": "string"},
    },
}
```

---

### `pushover.list_sounds`

```python
{"type": "object", "properties": {}}
```

---

### `pushover.get_app_limits`

```python
{"type": "object", "properties": {}}
```

---

### `pushover.get_receipt`

```python
{
    "type": "object",
    "properties": {
        "receipt": {
            "type": "string",
            "description": "Runtime input — receipt id from a prior send_message.",
        },
    },
    "required": ["receipt"],
}
```

---

### `pushover.cancel_emergency`

Same shape as `get_receipt`.

---

### `pushover.cancel_emergency_by_tag`

```python
{
    "type": "object",
    "properties": {
        "tag": {"type": "string", "minLength": 1, "maxLength": 255},
        "confirm": _CONFIRM_PROP,
    },
    "required": ["tag", "confirm"],
}
```

### Groups

`group` uses a shared builder bound to `pushover.list_groups`
(`$.groups[*].group`, label `$.groups[*].name`). Member `user` keys are
free-text matched against `^[A-Za-z0-9_-]{1,64}$`.

| Capability | Properties | Required |
|---|---|---|
| `pushover.list_groups` | none | none |
| `pushover.get_group` | `group` | `group` |
| `pushover.create_group` | `name` (≤200), `confirm` | `name`, `confirm` |
| `pushover.rename_group` | `group`, `name` (≤200), `confirm` | `group`, `name`, `confirm` |
| `pushover.add_group_user` | `group`, `user`, `device` (≤25), `memo` (≤200), `confirm` | `group`, `user`, `confirm` |
| `pushover.remove_group_user` | `group`, `user`, `device`, `confirm` | `group`, `user`, `confirm` |
| `pushover.disable_group_user` | `group`, `user`, `device`, `confirm` | `group`, `user`, `confirm` |
| `pushover.enable_group_user` | `group`, `user`, `device`, `confirm` | `group`, `user`, `confirm` |

### Licensing

| Capability | Properties | Required |
|---|---|---|
| `pushover.get_license_credits` | none | none |
| `pushover.assign_license` | `user` or `email` (exactly one), `os` (`Android`/`iOS`/`Desktop`), `confirm` | `confirm` |

### Subscriptions

| Capability | Properties | Required |
|---|---|---|
| `pushover.migrate_subscription` | `subscription`, `user` (defaults to credentials.user_key), `device_name` (≤25), `sound`, `confirm` | `subscription`, `confirm` |

## Permissioning hinges

| Field | Why it matters | Suggested constraint |
|---|---|---|
| `user` | The notification target. Operator should pin which recipient(s) the app token may page. | `allowlist` (free-text) |
| `priority` | `2` (emergency) pages the user until acknowledged — disruptive. | `enum-allowlist` (commonly omit `2`) |
| `device` | Optional. Constrains delivery to specific devices. | `allowlist` |
| `attachment_base64` | Up to 2.5MB image — exfiltration vector if abused. | capability-level deny or size cap |
| `assign_license` | Spends a prepaid credit; irreversible. | gate behind `pushover_licenses_admin` |
| `add_group_user` | Silently adds a recipient to every later group send. | gate behind `pushover_groups_admin` |
| `cancel_emergency` / `cancel_emergency_by_tag` | Can defuse pages mid-flight; by-tag cancels many at once. | gate behind `pushover_emergency_admin` |
