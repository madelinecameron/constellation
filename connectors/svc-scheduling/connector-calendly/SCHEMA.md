# Calendly Connector — Target Schema Spec

Target `parameter_schema` for every Calendly capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/calendly.md`](../docs/agent-permissioning/calendly.md)
- Provider docs: <https://developer.calendly.com/api-docs>

## Design decisions (settled)

1. **All resources are URI strings.** Calendly identifies every resource by a fully-qualified URI like `https://api.calendly.com/users/AAAA...`. The adapter extracts the trailing UUID for path parameters; the URI form is what flows in/out of the API.
2. **`user` URI resolver-binds to `calendly.list_organization_memberships`.** Per-organization enum, sourced from membership records.
3. **`organization` URI resolver-binds to `calendly.get_current_user`.** A user always has one `current_organization`; surface it as the enum source rather than a free-text URI.
4. **`event_type` URI resolver-binds to `calendly.list_event_types`** with `x-enum-depends-on: [user]`. Per-user enum.
5. **`scheduled_event`, invitee, scheduling-link URIs are runtime.** No bindings.
6. **`cancel_event` is a permissioning gap.** Calendly resolves the owning user/org from the event URI; a user-scoped allowlist on `list_scheduled_events` does NOT transitively constrain cancellation. Documented inline.
7. **Scopes are per endpoint but not declared.** Calendly documents a granular scope for every endpoint (e.g. `users:read`, `scheduled_events:write`; see the table in `docs/calendly.md`). The PAT flow stores no scope list, so `required_scopes` and `scope_options` stay empty and permissioning happens at the capability level. A token missing a scope gets 403 `Insufficient scope`.

## Shared property builders

```python
def _user_uri_prop():
    return {
        "type": "string",
        "description": "Calendly user URI",
        "x-enum-from": "calendly.list_organization_memberships",
        "x-enum-value-path": "$.memberships[*].user.uri",
        "x-enum-label-path": "$.memberships[*].user.name",
    }


def _organization_uri_prop():
    return {
        "type": "string",
        "description": "Calendly organization URI",
        "x-enum-from": "calendly.get_current_user",
        "x-enum-value-path": "$.user.current_organization",
        "x-enum-label-path": "$.user.current_organization",
    }


def _event_type_uri_prop():
    return {
        "type": "string",
        "description": "Calendly event type URI",
        "x-enum-from": "calendly.list_event_types",
        "x-enum-from-args": {"user": "$param:user"},
        "x-enum-value-path": "$.event_types[*].uri",
        "x-enum-label-path": "$.event_types[*].name",
        "x-enum-depends-on": ["user"],
    }
```

## Per-capability target schemas

### `calendly.get_current_user`

No parameters. Returns the authenticated user; source for the `organization` URI binding.

---

### `calendly.list_event_types`

```python
{
    "type": "object",
    "properties": {
        "user": _user_uri_prop(),
        "organization": _organization_uri_prop(),
        "active": {"type": "boolean"},
        "count": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

At least one of `user` / `organization` is required (enforced by the adapter, not the schema — Calendly's API rejects the request otherwise).

---

### `calendly.get_event_type`

```python
{
    "type": "object",
    "properties": {"event_type": _event_type_uri_prop()},
    "required": ["event_type"],
}
```

---

### `calendly.list_scheduled_events`

```python
{
    "type": "object",
    "properties": {
        "user": _user_uri_prop(),
        "organization": _organization_uri_prop(),
        "status": {"type": "string", "enum": ["active", "canceled"]},
        "min_start_time": {"type": "string", "format": "date-time"},
        "max_start_time": {"type": "string", "format": "date-time"},
        "invitee_email": {"type": "string", "format": "email"},
        "sort": {"type": "string"},
        "count": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

---

### `calendly.get_scheduled_event`

```python
{
    "type": "object",
    "properties": {
        "scheduled_event": {
            "type": "string",
            "description": "Runtime input — scheduled event URI from a prior call",
        },
    },
    "required": ["scheduled_event"],
}
```

---

### `calendly.list_event_invitees`

```python
{
    "type": "object",
    "properties": {
        "scheduled_event": {"type": "string"},
        "status": {"type": "string", "enum": ["active", "canceled"]},
        "email": {"type": "string", "format": "email"},
        "sort": {"type": "string"},
        "count": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "page_token": {"type": "string"},
    },
    "required": ["scheduled_event"],
}
```

---

### `calendly.cancel_event`

```python
{
    "type": "object",
    "properties": {
        "scheduled_event": {
            "type": "string",
            "description": (
                "Runtime input — scheduled event URI to cancel. Note: the "
                "Calendly API resolves the owning user/organization from the "
                "event itself; a user-scoped allowlist on "
                "list_scheduled_events does NOT transitively constrain this "
                "capability. Operators wanting full lock-down should deny "
                "this capability."
            ),
        },
        "reason": {"type": "string"},
    },
    "required": ["scheduled_event"],
}
```

---

### `calendly.list_organization_memberships`

```python
{
    "type": "object",
    "properties": {
        "organization": _organization_uri_prop(),
        "user": {"type": "string"},
        "email": {"type": "string", "format": "email"},
        "count": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

---

### `calendly.create_single_use_scheduling_link`

```python
{
    "type": "object",
    "properties": {
        "owner": _event_type_uri_prop(),
        "owner_type": {"type": "string", "enum": ["EventType"], "default": "EventType"},
        "max_event_count": {
            "type": "integer",
            "minimum": 1,
            "maximum": 1,
            "default": 1,
        },
    },
    "required": ["owner"],
}
```

---

### `calendly.list_webhook_subscriptions`

```python
{
    "type": "object",
    "properties": {
        "organization": _organization_uri_prop(),
        "user": _user_uri_prop(),
        "scope": {
            "type": "string",
            "enum": ["organization", "user", "group"],
            "default": "organization",
        },
        "group": _group_uri_prop(),
        "sort": _sort_prop("created_at:desc"),
        "count": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "page_token": {"type": "string"},
    },
    "required": ["organization"],
}
```

---

## Extended capabilities

Full schemas live in `capabilities.py`. This table lists each capability's
parameters, which are required (`*`), and the resolver each URI binds to.

| Capability | Parameters | Resolver bindings |
|---|---|---|
| `calendly.get_user` | `user*` | `user` -> `list_organization_memberships` |
| `calendly.get_organization` | `organization*` | `organization` -> `get_current_user` |
| `calendly.list_teams` | `user`, `count`, `page_token` | `user` -> `list_organization_memberships` |
| `calendly.get_team` | `team*` | `team` -> `list_teams` |
| `calendly.get_organization_membership` | `membership*` | `membership` -> `list_organization_memberships` |
| `calendly.remove_organization_membership` | `membership*`, `confirm*` | `membership` -> `list_organization_memberships` |
| `calendly.list_organization_invitations` | `organization*`, `status`, `email`, `sort`, `count`, `page_token` | `organization` -> `get_current_user` |
| `calendly.get_organization_invitation` | `organization`, `invitation*` | `organization` -> `get_current_user`, `invitation` -> `list_organization_invitations` |
| `calendly.create_organization_invitation` | `organization*`, `email*` | `organization` -> `get_current_user` |
| `calendly.revoke_organization_invitation` | `organization`, `invitation*`, `confirm*` | `organization` -> `get_current_user`, `invitation` -> `list_organization_invitations` |
| `calendly.create_event_type` | `owner*`, `name*`, `description`, `duration`, `duration_options`, `locations`, `color`, `locale`, `active` | `owner` -> `list_organization_memberships` |
| `calendly.update_event_type` | `user`, `event_type*`, `name`, `description`, `duration`, `duration_options`, `locations`, `color`, `locale`, `active` | `user` -> `list_organization_memberships`, `event_type` -> `list_event_types` |
| `calendly.list_event_type_available_times` | `user`, `event_type*`, `start_time*`, `end_time*` | `user` -> `list_organization_memberships`, `event_type` -> `list_event_types` |
| `calendly.list_event_type_hosts` | `user`, `event_type*`, `count`, `page_token` | `user` -> `list_organization_memberships`, `event_type` -> `list_event_types` |
| `calendly.create_one_off_event_type` | `name*`, `host*`, `co_hosts`, `duration*`, `timezone`, `date_setting*`, `location` | `host` -> `list_organization_memberships` |
| `calendly.create_share` | `user`, `event_type*`, `name`, `duration`, `duration_options`, `period_type`, `start_date`, `end_date`, `max_booking_time`, `hide_location`, `location_configurations`, `availability_rule` | `user` -> `list_organization_memberships`, `event_type` -> `list_event_types` |
| `calendly.list_user_availability_schedules` | `user*` | `user` -> `list_organization_memberships` |
| `calendly.get_user_availability_schedule` | `user`, `availability_schedule*` | `user` -> `list_organization_memberships`, `availability_schedule` -> `list_user_availability_schedules` |
| `calendly.list_user_busy_times` | `user*`, `start_time*`, `end_time*` | `user` -> `list_organization_memberships` |
| `calendly.list_event_type_availability_schedules` | `user`, `event_type*` | `user` -> `list_organization_memberships`, `event_type` -> `list_event_types` |
| `calendly.update_event_type_availability_schedules` | `user`, `event_type*`, `availability_rule*`, `availability_setting` | `user` -> `list_organization_memberships`, `event_type` -> `list_event_types` |
| `calendly.get_event_invitee` | `scheduled_event`, `invitee*` | `invitee` -> `list_event_invitees` |
| `calendly.create_event_invitee` | `user`, `event_type*`, `start_time*`, `invitee*`, `location`, `questions_and_answers`, `tracking`, `event_guests` | `user` -> `list_organization_memberships`, `event_type` -> `list_event_types` |
| `calendly.create_invitee_no_show` | `scheduled_event`, `invitee*` | `invitee` -> `list_event_invitees` |
| `calendly.get_invitee_no_show` | `no_show*` | none |
| `calendly.delete_invitee_no_show` | `no_show*`, `confirm*` | none |
| `calendly.list_groups` | `organization*`, `count`, `page_token` | `organization` -> `get_current_user` |
| `calendly.get_group` | `organization`, `group*` | `organization` -> `get_current_user`, `group` -> `list_groups` |
| `calendly.list_group_relationships` | `organization`, `owner`, `group`, `count`, `page_token` | `organization` -> `get_current_user`, `group` -> `list_groups` |
| `calendly.get_group_relationship` | `group_relationship*` | none |
| `calendly.list_routing_forms` | `organization*`, `sort`, `count`, `page_token` | `organization` -> `get_current_user` |
| `calendly.get_routing_form` | `organization`, `routing_form*` | `organization` -> `get_current_user`, `routing_form` -> `list_routing_forms` |
| `calendly.list_routing_form_submissions` | `organization`, `routing_form*`, `sort`, `count`, `page_token` | `organization` -> `get_current_user`, `routing_form` -> `list_routing_forms` |
| `calendly.get_routing_form_submission` | `submission*` | none |
| `calendly.list_user_meeting_locations` | `user*` | `user` -> `list_organization_memberships` |
| `calendly.get_webhook_subscription` | `organization`, `webhook_id*` | `organization` -> `get_current_user`, `webhook_id` -> `list_webhook_subscriptions` |
| `calendly.get_sample_webhook_data` | `event*`, `organization*`, `scope`, `user`, `group` | `organization` -> `get_current_user`, `user` -> `list_organization_memberships`, `group` -> `list_groups` |
| `calendly.list_activity_log_entries` | `organization*`, `search_term`, `actor`, `namespace`, `action`, `min_occurred_at`, `max_occurred_at`, `sort`, `count`, `page_token` | `organization` -> `get_current_user` |
| `calendly.list_outgoing_communications` | `organization*`, `min_created_at`, `max_created_at`, `count`, `page_token` | `organization` -> `get_current_user` |
| `calendly.delete_invitee_data` | `emails*`, `confirm*` | none |
| `calendly.delete_scheduled_event_data` | `start_time*`, `end_time*`, `confirm*` | none |
| `calendly.list_meeting_recaps` | `event`, `start_time`, `end_time`, `status`, `attendee`, `count`, `page_token` | none |
| `calendly.get_meeting_recap` | `recap*` | `recap` -> `list_meeting_recaps` |
| `calendly.get_meeting_recap_transcript` | `recap*` | `recap` -> `list_meeting_recaps` |
| `calendly.update_meeting_recap` | `recap*`, `summary_md`, `action_items_md`, `discussion_md` | `recap` -> `list_meeting_recaps` |
| `calendly.delete_meeting_recap` | `recap*`, `confirm*` | `recap` -> `list_meeting_recaps` |
| `calendly.list_contacts` | `email`, `phone_number`, `name`, `company`, `job_title`, `timezone`, `country`, `state`, `city`, `sort`, `exclude`, `count`, `page_token` | none |
| `calendly.get_contact` | `contact*`, `exclude` | `contact` -> `list_contacts` |
| `calendly.create_contact` | `name*`, `emails*`, `phone_numbers`, `timezone`, `job_title`, `company`, `country`, `state`, `city`, `linkedin`, `custom_fields` | none |
| `calendly.update_contact` | `contact*`, `name`, `emails`, `phone_numbers`, `timezone`, `job_title`, `company`, `country`, `state`, `city`, `linkedin`, `custom_fields` | `contact` -> `list_contacts` |
| `calendly.delete_contact` | `contact*`, `confirm*` | `contact` -> `list_contacts` |
| `calendly.list_contact_custom_field_definitions` | none | none |
| `calendly.get_contact_custom_field_definition` | `custom_field_definition*` | `custom_field_definition` -> `list_contact_custom_field_definitions` |

Additive changes to existing capabilities: `list_event_types` gained
`admin_managed`, `user_availability_schedule` and `sort`;
`list_scheduled_events` gained `group`; `list_organization_memberships`
gained `role`; `list_webhook_subscriptions` and `create_webhook_subscription`
gained `group` and the `group` scope, and `events` accepts every Calendly
webhook event. `delete_webhook_subscription` gained an optional
`organization` that feeds its `webhook_id` picker. `cancel_event` and
`create_single_use_scheduling_link` are now marked destructive.
