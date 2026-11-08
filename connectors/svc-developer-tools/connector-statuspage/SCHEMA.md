# Statuspage Connector — Target Schema Spec

Target `parameter_schema` for every Statuspage capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`clawband/specs/connectors/statuspage.md`](../../clawband/specs/connectors/statuspage.md)
- Response scrubbing: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Provider docs: <https://developer.statuspage.io/>
- API setup: <https://manage.statuspage.io/api>

## Design decisions (settled)

1. **Auth shape:** `{"api_key": "<key>"}`. Single `APIKeyField`. Sent as
   `Authorization: OAuth <api_key>` — Statuspage's literal scheme name. NOT
   Bearer, NOT Basic. One key works across all pages owned by the account.
2. **`page_id` resolver-binds to `statuspage.list_pages`** with
   `x-enum-value-path: $.pages[*].id` and
   `x-enum-label-path: $.pages[*].name`. Operators pin a page via allowlist
   to scope agents to a single status page.
3. **`component_id` and `incident_id` are per-page runtime resolvers.**
   They carry `x-enum-from-args: {"page_id": "$param:page_id"}` and
   `x-enum-depends-on: ["page_id"]` so the runtime fetches the right list
   after `page_id` is bound.
4. **`create_incident` vs `create_scheduled_maintenance` are split** even
   though they hit the same `POST /pages/{page_id}/incidents` endpoint.
   Spec's open question resolved in favour of two capabilities so
   operators can allowlist maintenances without granting unscheduled
   incident creation (or vice versa). Adapter routes both to the same
   endpoint with different body shapes.
5. **`update_issue`-style merge.** `update_component`, `update_incident`,
   and `update_component` accept any subset of mutable fields; adapter
   raises `BAD_REQUEST` if no field is supplied.
6. **No `confirm` param.** Destructive ops are flagged with
   `destructive: True` (see 10); confirmation is the agent's job.
7. **Pagination is `page=<n>` query param.** Statuspage doesn't return
   `Link` headers or cursors. Adapter accepts `page` / `per_page` /
   `limit` per spec; callers stop when a page returns < `per_page` items.
8. **Body wrapping.** Statuspage wraps body params in a top-level
   resource key (`{"incident": {...}}`, `{"component": {...}}`). The
   adapter wraps; capability schemas expose flat params.
9. **Subscribers are full CRUD.** Page subscribers (email, SMS, webhook)
   and single-incident subscribers can be created, read, updated and
   unsubscribed. Bulk reactivate / unsubscribe / resend take a list of ids
   or the literal `"all"`.
10. **Writes are `destructive: True`.** Every capability that creates,
    changes, deletes, notifies or unsubscribes carries the flag, so the
    shell prefixes its description with the confirm-with-user marker.
11. **Path segments are percent-encoded.** Every id in a URL goes through
    `_seg` (`quote(..., safe="")`; empty, `.` and `..` rejected), so a
    param can never add path segments or change the host.
12. **PATCH over PUT.** Statuspage exposes PUT and PATCH for the same
    update operations; the connector uses PATCH. PUT is used only where it
    is the sole verb (postmortem draft / publish / revert, user
    permissions).

## Response scrubbing

Credential-shaped fields dropped inline with `scrub.drop`:

| Field | Where | Why |
|---|---|---|
| `automation_email` | component get / create / update / add_component_page_access_users, page access user and group component lists | Inbound address that lets anyone change component status by email |
| `components[].automation_email` | incident get / create / update, `create_scheduled_maintenance`, incident template list / create | Incidents and templates embed full component objects |
| `preview_key` | postmortem get / create / publish / revert | Grants read access to an unpublished postmortem |
| `api_key`, `api_token`, `application_key`, `password` | metric provider get / create / update | Third-party monitoring credentials |
| `password` | `create_user` | New user's login secret |

Other shapes carry no credential the caller doesn't already hold:

- Pages, components, component groups, incidents, scheduled maintenances:
  resource metadata (ids, names, descriptions, statuses, timestamps,
  hosted URLs). All operator-visible already.
- Subscribers: id, mode (email/sms/webhook/slack/teams), email, phone,
  endpoint URL. PII is the product here — operators read subscriber
  lists to know who's subscribed. No API tokens are returned on
  subscriber objects.
- Pages do not include the page-key or any other credential. The
  caller's `api_key` is never echoed by any documented endpoint.

If a future capability surfaces something credential-shaped, apply
`scrub.drop` inline at the return site per
`specs/connector-response-scrubbing.md`.

## Capability table

D = destructive.

| Area | Capability | Endpoint | D |
|---|---|---|---|
| Pages | `list_pages` | `GET /pages` | |
| Pages | `get_page` | `GET /pages/{page_id}` | |
| Pages | `update_page` | `PATCH /pages/{page_id}` | D |
| Status embed | `get_status_embed_config` | `GET .../status_embed_config` | |
| Status embed | `update_status_embed_config` | `PATCH .../status_embed_config` | D |
| Components | `list_components` | `GET .../components` | |
| Components | `get_component` | `GET .../components/{id}` | |
| Components | `create_component` | `POST .../components` | D |
| Components | `update_component` | `PATCH .../components/{id}` | D |
| Components | `delete_component` | `DELETE .../components/{id}` | D |
| Components | `get_component_uptime` | `GET .../components/{id}/uptime` | |
| Components | `add_component_page_access_users` | `POST .../components/{id}/page_access_users` | D |
| Component groups | `list_component_groups` | `GET .../component-groups` | |
| Component groups | `get_component_group` | `GET .../component-groups/{id}` | |
| Component groups | `create_component_group` | `POST .../component-groups` | D |
| Component groups | `update_component_group` | `PATCH .../component-groups/{id}` | D |
| Component groups | `delete_component_group` | `DELETE .../component-groups/{id}` | D |
| Component groups | `get_component_group_uptime` | `GET .../component-groups/{id}/uptime` | |
| Incidents | `list_incidents` | `GET .../incidents` | |
| Incidents | `list_unresolved_incidents` | `GET .../incidents/unresolved` | |
| Incidents | `get_incident` | `GET .../incidents/{id}` | |
| Incidents | `create_incident` | `POST .../incidents` | D |
| Incidents | `update_incident` | `PATCH .../incidents/{id}` | D |
| Incidents | `delete_incident` | `DELETE .../incidents/{id}` | D |
| Incidents | `update_incident_update` | `PATCH .../incidents/{id}/incident_updates/{uid}` | D |
| Maintenances | `list_scheduled_maintenances` | `GET .../incidents/scheduled` | |
| Maintenances | `list_upcoming_maintenances` | `GET .../incidents/upcoming` | |
| Maintenances | `list_active_maintenances` | `GET .../incidents/active_maintenance` | |
| Maintenances | `create_scheduled_maintenance` | `POST .../incidents` | D |
| Incident subscribers | `list_incident_subscribers` | `GET .../incidents/{id}/subscribers` | |
| Incident subscribers | `get_incident_subscriber` | `GET .../incidents/{id}/subscribers/{sid}` | |
| Incident subscribers | `create_incident_subscriber` | `POST .../incidents/{id}/subscribers` | D |
| Incident subscribers | `delete_incident_subscriber` | `DELETE .../incidents/{id}/subscribers/{sid}` | D |
| Incident subscribers | `resend_incident_subscriber_confirmation` | `POST .../subscribers/{sid}/resend_confirmation` | D |
| Postmortems | `list_postmortems` | `GET .../incidents/{id}/postmortem` | |
| Postmortems | `create_postmortem` | `PUT .../incidents/{id}/postmortem` | D |
| Postmortems | `publish_postmortem` | `PUT .../postmortem/publish` | D |
| Postmortems | `revert_postmortem` | `PUT .../postmortem/revert` | D |
| Postmortems | `delete_postmortem` | `DELETE .../incidents/{id}/postmortem` | D |
| Subscribers | `list_subscribers` | `GET .../subscribers` | |
| Subscribers | `get_subscriber` | `GET .../subscribers/{id}` | |
| Subscribers | `create_subscriber` | `POST .../subscribers` | D |
| Subscribers | `update_subscriber` | `PATCH .../subscribers/{id}` | D |
| Subscribers | `delete_subscriber` | `DELETE .../subscribers/{id}` | D |
| Subscribers | `resend_subscriber_confirmation` | `POST .../subscribers/{id}/resend_confirmation` | D |
| Subscribers | `list_unsubscribed_subscribers` | `GET .../subscribers/unsubscribed` | |
| Subscribers | `count_subscribers` | `GET .../subscribers/count` | |
| Subscribers | `get_subscriber_histogram` | `GET .../subscribers/histogram_by_state` | |
| Subscribers | `reactivate_subscribers` | `POST .../subscribers/reactivate` | D |
| Subscribers | `unsubscribe_subscribers` | `POST .../subscribers/unsubscribe` | D |
| Subscribers | `resend_subscriber_confirmations` | `POST .../subscribers/resend_confirmation` | D |
| Templates | `list_incident_templates` | `GET .../incident_templates` | |
| Templates | `create_incident_template` | `POST .../incident_templates` | D |
| Metrics | `list_metrics` | `GET .../metrics` | |
| Metrics | `get_metric` | `GET .../metrics/{id}` | |
| Metrics | `update_metric` | `PATCH .../metrics/{id}` | D |
| Metrics | `delete_metric` | `DELETE .../metrics/{id}` | D |
| Metrics | `add_metric_data` | `POST .../metrics/{id}/data` | D |
| Metrics | `add_metrics_data` | `POST .../metrics/data` | D |
| Metrics | `reset_metric_data` | `DELETE .../metrics/{id}/data` | D |
| Metric providers | `list_metrics_providers` | `GET .../metrics_providers` | |
| Metric providers | `get_metrics_provider` | `GET .../metrics_providers/{id}` | |
| Metric providers | `create_metrics_provider` | `POST .../metrics_providers` | D |
| Metric providers | `update_metrics_provider` | `PATCH .../metrics_providers/{id}` | D |
| Metric providers | `delete_metrics_provider` | `DELETE .../metrics_providers/{id}` | D |
| Metric providers | `list_provider_metrics` | `GET .../metrics_providers/{id}/metrics` | |
| Metric providers | `create_provider_metric` | `POST .../metrics_providers/{id}/metrics` | D |
| Page access users | `list_page_access_users` | `GET .../page_access_users` | |
| Page access users | `get_page_access_user` | `GET .../page_access_users/{id}` | |
| Page access users | `create_page_access_user` | `POST .../page_access_users` | D |
| Page access users | `update_page_access_user` | `PATCH .../page_access_users/{id}` | D |
| Page access users | `delete_page_access_user` | `DELETE .../page_access_users/{id}` | D |
| Page access users | `list_page_access_user_components` | `GET .../page_access_users/{id}/components` | |
| Page access users | `add_page_access_user_components` | `PATCH .../page_access_users/{id}/components` | D |
| Page access users | `replace_page_access_user_components` | `POST .../page_access_users/{id}/components` | D |
| Page access users | `remove_page_access_user_component` | `DELETE .../components/{component_id}` | D |
| Page access users | `list_page_access_user_metrics` | `GET .../page_access_users/{id}/metrics` | |
| Page access users | `add_page_access_user_metrics` | `PATCH .../page_access_users/{id}/metrics` | D |
| Page access users | `replace_page_access_user_metrics` | `POST .../page_access_users/{id}/metrics` | D |
| Page access users | `remove_page_access_user_metric` | `DELETE .../metrics/{metric_id}` | D |
| Page access groups | `list_page_access_groups` | `GET .../page_access_groups` | |
| Page access groups | `get_page_access_group` | `GET .../page_access_groups/{id}` | |
| Page access groups | `create_page_access_group` | `POST .../page_access_groups` | D |
| Page access groups | `update_page_access_group` | `PATCH .../page_access_groups/{id}` | D |
| Page access groups | `delete_page_access_group` | `DELETE .../page_access_groups/{id}` | D |
| Page access groups | `list_page_access_group_components` | `GET .../page_access_groups/{id}/components` | |
| Page access groups | `add_page_access_group_components` | `PATCH .../page_access_groups/{id}/components` | D |
| Page access groups | `replace_page_access_group_components` | `POST .../page_access_groups/{id}/components` | D |
| Page access groups | `remove_page_access_group_component` | `DELETE .../components/{component_id}` | D |
| Users | `list_users` | `GET /organizations/{org}/users` | |
| Users | `create_user` | `POST /organizations/{org}/users` | D |
| Users | `delete_user` | `DELETE /organizations/{org}/users/{id}` | D |
| Users | `get_user_permissions` | `GET /organizations/{org}/permissions/{id}` | |
| Users | `update_user_permissions` | `PUT /organizations/{org}/permissions/{id}` | D |

### Not covered

- `PUT` twins of `PATCH` update endpoints: same operation.
- `DELETE /components/{id}/page_access_users` and `POST`/`DELETE
  /components/{id}/page_access_groups`: request bodies are undocumented;
  the same access changes are made from the page access user / group side.
- Bulk `DELETE .../page_access_users/{id}/components`, `.../metrics` and
  `.../page_access_groups/{id}/components`: the spec models a raw JSON
  array as the DELETE body; the per-item remove capabilities cover it.

## Per-capability target schemas

### `statuspage.list_pages`

```python
{"type": "object", "properties": {}}
```

Source for `page_id`.

### `statuspage.get_page`

```python
{
    "type": "object",
    "properties": {"page_id": _page_id_prop()},
    "required": ["page_id"],
}
```

### `statuspage.list_components` / `statuspage.list_component_groups`

Require `page_id`. `list_components` accepts `per_page` (default 100, cap
100) and `page` (default 1).

### `statuspage.get_component` / `statuspage.update_component`

Both require `page_id` + `component_id`. `update_component` accepts any
subset of `status`, `name`, `description`, `only_show_if_degraded`,
`showcase`.

### `statuspage.list_incidents` / `statuspage.list_unresolved_incidents`

Both require `page_id`. `list_incidents` accepts `q` (free-text body
search), `limit` (default 25, cap 100), `page` (default 1).

### `statuspage.get_incident` / `statuspage.update_incident`

Both require `page_id` + `incident_id`. `update_incident` accepts any
subset of `status`, `body`, `impact_override`, `components` (map of
component_id → status), `deliver_notifications`, `name`, `component_ids`,
`scheduled_for`, `scheduled_until`, `metadata`, `reminder_intervals`.
`status` takes the incident values (investigating, identified, monitoring,
resolved, postmortem) and the maintenance values (scheduled, in_progress,
verifying, completed). `impact_override` takes none, maintenance, minor,
major or critical.

### `statuspage.create_incident`

Requires `page_id`, `name`, `status`. Optionally `impact_override`,
`body`, `component_ids`, `components` (map), `deliver_notifications`.

### `statuspage.delete_incident`

```python
{
    "type": "object",
    "properties": {
        "page_id": _page_id_prop(),
        "incident_id": {"type": "string"},
    },
    "required": ["page_id", "incident_id"],
}
```

### `statuspage.list_scheduled_maintenances` / `statuspage.create_scheduled_maintenance`

Both require `page_id`. `list_scheduled_maintenances` takes `page` and
`per_page` (default 100); `limit` is an alias for `per_page`.
`create_scheduled_maintenance` also requires
`name`, `scheduled_for`, `scheduled_until` (RFC 3339). Optional
`scheduled_auto_in_progress`, `scheduled_auto_completed`,
`scheduled_remind_prior`, `component_ids`, `body`,
`deliver_notifications`.

### `statuspage.list_subscribers`

Requires `page_id`. Optional `type` (email/sms/webhook/slack/teams),
`state` (active/unconfirmed/quarantined, default active), `limit`
(default 100, cap 100).

The bulk subscriber calls pick ids from `list_subscribers` filtered to the
state they act on: `reactivate_subscribers` lists quarantined subscribers,
`resend_subscriber_confirmations` lists unconfirmed ones.
`unsubscribe_subscribers` takes at most 100 ids.

### `statuspage.update_page_access_user`

The provider spec documents no request body for this endpoint. The
adapter sends `{"page_access_user": {email, external_login,
page_access_group_ids}}`, the same shape as create. This shape is inferred
and has only been checked against mocks.

## Validation checklist

- [ ] `page_id` carries `x-enum-from: statuspage.list_pages` wherever it appears.
- [ ] `component_id` / `incident_id` carry `x-enum-from-args: {"page_id":
      "$param:page_id"}` and `x-enum-depends-on: ["page_id"]`.
- [ ] Every write capability carries `destructive: True`.
- [ ] Adapter wraps body params in resource keys
      (`{"incident": ...}`, `{"component": ...}`).
- [ ] `pytest -x` clean.

## Known follow-ups

1. **Self-hosted Statuspage** — not a thing (SaaS-only product), so no
   `base_url` field needed.
