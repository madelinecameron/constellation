# Toggl Track Connector — Target Schema Spec

Target `parameter_schema` for every Toggl capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Permissioning findings: [`../docs/agent-permissioning/toggl.md`](../docs/agent-permissioning/toggl.md)
- Provider docs: <https://developers.track.toggl.com/docs/>

## Design decisions (settled)

1. **`workspace_id` resolver-binds to `toggl.list_workspaces`.** Connector-wide
   permissioning hinge — operator accounts may belong to multiple workspaces
   (personal + employer + clients). Pinned via allowlist.
2. **`project_id` resolver-binds to `toggl.list_projects`** with
   `x-enum-depends-on: [workspace_id]` and
   `x-enum-from-args: {workspace_id: $param:workspace_id}`. Per-workspace enum.
3. **`client_id` binds to `toggl.list_clients`** depending on `workspace_id`
   (used by the client capabilities and `create_project`/`update_project`).
4. **`time_entry_id` is runtime.** No resolver binding — comes from
   `start_time_entry`, `get_current_time_entry`, or `list_time_entries`.
5. **`description` is free-text.** Read surface for agents browsing entries;
   write surface on `start_time_entry` / `create_time_entry`. Not validated.
6. **`tags[]` (names) and `tag_ids[]` are inert.** Tag listing exists
   (`toggl.list_tags`) but the body fields accept names or IDs — operators
   paste values.
7. **`created_with` is hardcoded to `"clawband-connector"`** by the adapter on
   every POST to `/workspaces/{id}/time_entries` (Toggl API requirement).
   Not exposed in the parameter schema.
8. **`duration` semantics:** `start_time_entry` always sends `duration: -1`
   (Toggl's "running timer" sentinel). `create_time_entry` requires either
   `duration` (positive seconds) or `stop` (ISO timestamp); adapter enforces.
9. **Auth credentials shape:** `{"api_token": "<token>"}`. The adapter
   constructs Basic auth with username = the token value and password =
   the literal string `"api_token"` (Toggl's documented convention).
   Email + password is intentionally not supported.

## Shared property builders

```python
def _workspace_id_prop():
    return {
        "type": "integer",
        "description": "Toggl Track workspace ID",
        "x-enum-from": "toggl.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].id",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _project_id_prop():
    return {
        "type": "integer",
        "description": "Toggl Track project ID (per-workspace)",
        "x-enum-from": "toggl.list_projects",
        "x-enum-from-args": {"workspace_id": "$param:workspace_id"},
        "x-enum-value-path": "$.projects[*].id",
        "x-enum-label-path": "$.projects[*].name",
        "x-enum-depends-on": ["workspace_id"],
    }
```

## Per-capability target schemas

### `toggl.get_me`

```python
{"type": "object", "properties": {}}
```

### `toggl.list_workspaces`

```python
{"type": "object", "properties": {}}
```

Calls `GET /me/workspaces`. Source for the `workspace_id` binding everywhere else.

### `toggl.list_projects`

```python
{
    "type": "object",
    "properties": {
        "workspace_id": _workspace_id_prop(),
        "active": {"type": "boolean"},
    },
    "required": ["workspace_id"],
}
```

Source for the `project_id` binding.

### `toggl.list_clients`

```python
{
    "type": "object",
    "properties": {"workspace_id": _workspace_id_prop()},
    "required": ["workspace_id"],
}
```

### `toggl.list_tags`

```python
{
    "type": "object",
    "properties": {"workspace_id": _workspace_id_prop()},
    "required": ["workspace_id"],
}
```

### `toggl.list_time_entries`

```python
{
    "type": "object",
    "properties": {
        "start_date": {"type": "string"},
        "end_date": {"type": "string"},
    },
}
```

### `toggl.get_current_time_entry`

```python
{"type": "object", "properties": {}}
```

### `toggl.start_time_entry`

```python
{
    "type": "object",
    "properties": {
        "workspace_id": _workspace_id_prop(),
        "project_id": _project_id_prop(),
        "description": {"type": "string"},
        "start": {"type": "string", "format": "date-time"},
        "task_id": {"type": "integer"},
        "billable": {"type": "boolean"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "tag_ids": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["workspace_id"],
}
```

Adapter hardcodes `duration: -1` and `created_with: "clawband-connector"`.

### `toggl.stop_time_entry`

```python
{
    "type": "object",
    "properties": {
        "workspace_id": _workspace_id_prop(),
        "time_entry_id": {"type": "integer", "description": "Runtime input"},
    },
    "required": ["workspace_id", "time_entry_id"],
}
```

### `toggl.create_time_entry`

```python
{
    "type": "object",
    "properties": {
        "workspace_id": _workspace_id_prop(),
        "project_id": _project_id_prop(),
        "description": {"type": "string"},
        "start": {"type": "string", "format": "date-time"},
        "stop": {"type": "string", "format": "date-time"},
        "duration": {"type": "integer"},
        "task_id": {"type": "integer"},
        "billable": {"type": "boolean"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "tag_ids": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["workspace_id", "start"],
}
```

Adapter requires `duration` OR `stop` at runtime (schema-level OR is awkward).

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] Runtime-only `time_entry_id` carries no `x-enum-from`.
- [ ] `start` and `stop` carry `format: date-time`.
- [ ] `created_with` is not exposed in any parameter schema.
- [ ] `pytest -x` clean.

## Additional bindings

| Param | Source | Depends on |
|---|---|---|
| `tag_id` | `toggl.list_tags` `$.tags[*].id` | `workspace_id` |
| `task_id` | `toggl.list_project_tasks` `$.tasks[*].id` | `workspace_id`, `project_id` |
| `user_id` | `toggl.list_workspace_users` `$.users[*].id` | `workspace_id` |
| `project_user_id` | `toggl.list_project_users` `$.project_users[*].id` | `workspace_id` |
| `organization_id` | `toggl.list_organizations` `$.organizations[*].id` | none |
| `subscription_id` | `toggl.list_webhook_subscriptions` `$.subscriptions[*].subscription_id` | `workspace_id` |
| `favorite_id` | `toggl.list_favorites` `$.favorites[*].favorite_id` | `workspace_id` |
| `alert_id` | `toggl.list_alerts` `$.alerts[*].id` | `workspace_id` |
| `goal_id` | `toggl.list_goals` `$.goals[*].goal_id` | `workspace_id` |
| `reminder_id` | `toggl.list_track_reminders` `$.reminders[*].reminder_id` | `workspace_id` |
| `setup_id` | `toggl.list_timesheet_setups` `$.setups[*].id` | `workspace_id` |
| `report_id` | `toggl.list_saved_reports` `$.reports[*].id` | `workspace_id` |
| `scheduled_report_id` | `toggl.list_scheduled_reports` `$.scheduled_reports[*].report_id` | `workspace_id` |
| `time_entry_invitation_id` | `toggl.list_time_entry_invitations` `$.invitations[*].time_entry_invitation_id` | `workspace_id` |
| `workspace_user_id` | `toggl.list_workspace_memberships` `$.workspace_users[*].id` | `workspace_id` |
| `group_id` (organization) | `toggl.list_organization_groups` `$.groups[*].group_id` | `organization_id` |
| `organization_user_id` | `toggl.list_organization_users` `$.users[*].id` | `organization_id` |
| `role_id` | `toggl.list_organization_roles` `$.roles[*].role_id` | `organization_id` |
| `country_id` | `toggl.list_countries` `$.countries[*].id` | none |

`time_entry_id` stays runtime-only. ID arrays in report filters and
`project_ids` on `restore_client` / `list_project_users` are inert.

Full schemas for every capability live in `capabilities.py`; the capability
table is in [`../docs/toggl.md`](../docs/toggl.md).

## Known follow-ups

1. **`tag_ids[]` binding to `toggl.list_tags`** — currently inert.
2. **Workspace `group_id`, `project_group_id` and rate `level_id`** are runtime
   inputs: their only list endpoints need extra arguments (organization ID or
   project IDs) that those capabilities do not take.
