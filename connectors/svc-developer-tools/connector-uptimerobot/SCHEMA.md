# UptimeRobot Connector — Schema & Design Notes

Capability schemas live in `capabilities.py`; this document records the
design decisions behind them and is the place to capture deviations from
the connector spec.

## References

- Spec: [`clawband/specs/connectors/uptimerobot.md`](../../clawband/specs/connectors/uptimerobot.md)
- Conventions: [`clawband/specs/connectors/_platform-changes.md`](../../clawband/specs/connectors/_platform-changes.md)
- Scrubbing rules: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Provider docs: <https://uptimerobot.com/api/>

## Design decisions (settled)

1. **Single credential field, Main API key only.** UptimeRobot ships three
   key tiers: *Main*, *Read-only*, and *Monitor-specific*. Only the Main
   key unlocks the write surface this connector exposes. The credential
   form field's help text directs operators to "My Settings → API
   Settings → Main API Key". Both legacy (`u…`/`m…`) and new (`ur-…`)
   prefixes are accepted upstream; the adapter does not parse the
   prefix.
2. **Form-encoded POST is mandatory.** Every endpoint is POST,
   `Content-Type: application/x-www-form-urlencoded`, body contains
   `api_key`, `format=json`, plus capability-specific fields. The
   adapter unconditionally sets the content type and adds `format=json`
   so that callers cannot accidentally get XML or JSON request bodies
   (which the API silently rejects with "api_key required").
3. **`stat` envelope is unwrapped in the adapter.** UptimeRobot wraps
   every response in `{stat: "ok"|"fail", ...}` and returns HTTP 200 on
   logical failures. `_post` raises `INVALID_TOKEN` when the upstream
   error type/message mentions the API key, otherwise `UPSTREAM_ERROR`.
4. **Integer IDs.** Monitor / maintenance-window / PSP ids are integers
   upstream and are typed as such in schemas. Alert-contact ids arrive
   as zero-padded strings — kept as strings on input/output.
5. **Resolver bindings.** `monitor_id`, `alert_contact_id`,
   `m_window_id`, and `psp_id` all use `x-enum-from` against the
   matching list capability so the agent never invents an id.
6. **Destructive ops require `confirm: true` locally.** Per
   `_platform-changes.md` §3, JSON Schema validation alone does not
   reject `confirm: false`. The adapter's `_DESTRUCTIVE` set covers
   `delete_monitor`, `reset_monitor`, `delete_alert_contact`,
   `delete_m_window`, and `delete_psp`. `is not True` enforces the
   strict-boolean check — `"true"`, `1`, and `False` all bounce.
7. **`reset_monitor` is destructive.** It wipes monitor stats and event
   logs irreversibly, so it carries the same `confirm` gate as `delete_*`
   even though the upstream verb is "reset".
8. **`custom_http_headers` JSON-encoded inside the form field.** The
   adapter accepts a plain JSON object in `params` and serializes it
   with `json.dumps` before placing it in the form body — the API
   expects a stringified JSON value inside a single form field.
9. **Booleans become `"0"`/`"1"`.** Some integer-flag fields
   (`logs`, `response_times`, `alert_contacts` on `get_monitors`) are
   typed as integers in the schema, but the adapter also accepts plain
   booleans and converts them, so loose agents don't trip on a type.
10. **`get_account_details` is the verify endpoint.** Schema is empty;
    handler returns the slice of the account payload most useful to a
    health probe (plan limits + monitor counts + email).
11. **Scope grouping.** Four scopes: `read`, `write_monitors`,
    `write_alerts` (covers alert contacts + maintenance windows), and
    `write_status_pages`. Default scope set is `read` only. Mutating
    scopes are off by default so a narrow install can't accidentally
    register a webhook contact or delete monitors.

12. **v3 for what v2 lacks.** v2 is frozen (no new features, no sunset
    date announced). Capabilities that v2 already covers stay on v2 so
    existing grants keep their behaviour. Everything v2 cannot do
    (incidents, stats, monitor groups, tags, bulk actions, storm
    protection, integrations, announcements, single-record reads) calls
    v3 at `https://api.uptimerobot.com/v3` with the same `api_key`
    credential sent as `Authorization: Bearer <api_key>`.
13. **v3 params are snake_case.** Agent-facing params use snake_case and
    the adapter maps them to v3's camelCase body/query fields. v3
    responses are passed through in their upstream camelCase shape,
    minus scrubbed fields.
14. **v3 cursor pagination.** v3 lists return `nextLink` (a full URL).
    The adapter returns only its `cursor` query value as `next_cursor`
    and never requests the link itself, so a response cannot redirect
    the connector to another host. `/tags` returns `nextCursorId`, which
    is passed through as `next_cursor`.
15. **Path ids are validated.** Numeric ids are checked against `^\d+$`
    before they go into a v3 path; incident ids allow `[A-Za-z0-9_-]`
    and are URL-quoted.
16. **Scope `write_incidents`.** Incident comments get their own scope
    because they can be published on public status pages.
17. **`_v3` capabilities for v3-only write fields.** Where v2 already has
    a capability but v3 adds fields v2 cannot carry (monitor types DNS,
    API, UDP, visual comparison and dependency; tags, groups, regions and
    custom fields; maintenance window monitor lists; status page tags and
    branding; alert contact pause), a separate `<name>_v3` capability
    calls v3. The v2 capability keeps its schema and behaviour, so grants
    that reference it are unchanged.
18. **Nested v3 objects keep upstream keys.** Top-level params are
    snake_case, but nested objects (`config`, `region_data`,
    `assigned_alert_contacts`, `custom_settings`) are typed in the schema
    with the upstream key names and passed through as-is.
19. **Integrations take flat params.** `new_integration` and
    `edit_integration` take `type` plus flat snake_case fields, and the
    adapter builds v3's `{type, data}` body from only the fields that type
    accepts. `new_integration` checks the per-type required fields before
    calling upstream.

## Auth setup (operator notes)

1. Sign in at <https://uptimerobot.com/dashboard>.
2. Click your email (top-right) → **My Settings**.
3. Scroll to **API Settings**. Pick the **Main API Key** (NOT a
   monitor-specific read-only key). Reveal/copy it.
4. Paste the key into the Clawband install flow. There is no refresh
   flow — the key is long-lived. Rotate by clicking "regenerate" in the
   same panel.

The newer dashboard surfaces "Integrations → API Settings" instead of
"My Settings → API Settings"; both paths land on the same key list.

## Per-capability target schemas

| Capability | Upstream | Scope | Required params | Notes |
|---|---|---|---|---|
| `uptimerobot.get_account_details` | v2 `getAccountDetails` | `read` | none |  |
| `uptimerobot.get_monitors` | v2 `getMonitors` | `read` | none |  |
| `uptimerobot.new_monitor` | v2 `newMonitor` | `write_monitors` | `friendly_name`, `url`, `type` | Destructive |
| `uptimerobot.edit_monitor` | v2 `editMonitor` | `write_monitors` | `id` | Destructive |
| `uptimerobot.delete_monitor` | v2 `deleteMonitor` | `write_monitors` | `id` | Destructive |
| `uptimerobot.reset_monitor` | v2 `resetMonitor` | `write_monitors` | `id` | Destructive |
| `uptimerobot.get_alert_contacts` | v2 `getAlertContacts` | `read` | none |  |
| `uptimerobot.new_alert_contact` | v2 `newAlertContact` | `write_alerts` | `type`, `value`, `friendly_name` | Destructive |
| `uptimerobot.delete_alert_contact` | v2 `deleteAlertContact` | `write_alerts` | `id` | Destructive |
| `uptimerobot.get_m_windows` | v2 `getMWindows` | `read` | none |  |
| `uptimerobot.new_m_window` | v2 `newMWindow` | `write_alerts` | `friendly_name`, `type`, `start_time`, `duration` | Destructive |
| `uptimerobot.edit_m_window` | v2 `editMWindow` | `write_alerts` | `id` | Destructive |
| `uptimerobot.delete_m_window` | v2 `deleteMWindow` | `write_alerts` | `id` | Destructive |
| `uptimerobot.get_psps` | v2 `getPSPs` | `read` | none |  |
| `uptimerobot.new_psp` | v2 `newPSP` | `write_status_pages` | `type`, `friendly_name`, `monitors` | Destructive |
| `uptimerobot.delete_psp` | v2 `deletePSP` | `write_status_pages` | `id` | Destructive |
| `uptimerobot.get_user` | v3 `GET /user/me` | `read` | none |  |
| `uptimerobot.get_monitor` | v3 `GET /monitors/{id}` | `read` | `id` |  |
| `uptimerobot.pause_monitor` | v3 `POST /monitors/{id}/pause` | `write_monitors` | `id` | Destructive |
| `uptimerobot.start_monitor` | v3 `POST /monitors/{id}/start` | `write_monitors` | `id` | Destructive |
| `uptimerobot.bulk_pause_monitors` | v3 `POST /monitors/bulk/pause` | `write_monitors` | none | Destructive |
| `uptimerobot.bulk_start_monitors` | v3 `POST /monitors/bulk/start` | `write_monitors` | none | Destructive |
| `uptimerobot.bulk_edit_monitors` | v3 `POST /monitors/bulk/update` | `write_monitors` | none | Destructive |
| `uptimerobot.get_uptime_stats` | v3 `GET /monitors/uptime-stats` | `read` | `time_frame` |  |
| `uptimerobot.get_monitor_uptime_stats` | v3 `GET /monitors/{id}/stats/uptime` | `read` | `id` |  |
| `uptimerobot.get_monitor_response_times` | v3 `GET /monitors/{id}/stats/response-time` | `read` | `id` |  |
| `uptimerobot.get_monitor_response_times_by_region` | v3 `GET /monitors/{id}/stats/response-time/all` | `read` | `id` |  |
| `uptimerobot.get_dependency_status` | v3 `GET /monitors/{id}/dependency/status` | `read` | `id` |  |
| `uptimerobot.get_dependency_incidents` | v3 `GET /monitors/{id}/dependency/incidents` | `read` | `id` |  |
| `uptimerobot.get_storm_protection` | v3 `GET /monitors/storm-protection` | `read` | none |  |
| `uptimerobot.edit_storm_protection` | v3 `PATCH /monitors/storm-protection` | `write_monitors` | none | Destructive |
| `uptimerobot.get_monitor_groups` | v3 `GET /monitor-groups` | `read` | none |  |
| `uptimerobot.get_monitor_group` | v3 `GET /monitor-groups/{id}` | `read` | `id` |  |
| `uptimerobot.new_monitor_group` | v3 `POST /monitor-groups` | `write_monitors` | `name` | Destructive |
| `uptimerobot.edit_monitor_group` | v3 `PATCH /monitor-groups/{id}` | `write_monitors` | `id`, `name` | Destructive |
| `uptimerobot.delete_monitor_group` | v3 `DELETE /monitor-groups/{id}` | `write_monitors` | `id` | Destructive |
| `uptimerobot.get_tags` | v3 `GET /tags` | `read` | none |  |
| `uptimerobot.delete_tag` | v3 `DELETE /tags/{id}` | `write_monitors` | `id` | Destructive |
| `uptimerobot.get_incidents` | v3 `GET /incidents` | `read` | none |  |
| `uptimerobot.get_incident` | v3 `GET /incidents/{id}` | `read` | `id` |  |
| `uptimerobot.get_incident_comments` | v3 `GET /incidents/{id}/comments` | `read` | `id` |  |
| `uptimerobot.new_incident_comment` | v3 `POST /incidents/{id}/comments` | `write_incidents` | `id`, `content` | Destructive |
| `uptimerobot.edit_incident_comment` | v3 `PATCH /incidents/{id}/comments/{comment_id}` | `write_incidents` | `id`, `comment_id`, `content` | Destructive |
| `uptimerobot.delete_incident_comment` | v3 `DELETE /incidents/{id}/comments/{comment_id}` | `write_incidents` | `id`, `comment_id` | Destructive |
| `uptimerobot.get_incident_activity_log` | v3 `GET /incidents/{id}/activity-log` | `read` | `id` |  |
| `uptimerobot.get_incident_alerts` | v3 `GET /incidents/{id}/alerts` | `read` | `id` |  |
| `uptimerobot.get_alert_contact` | v3 `GET /alert-contacts/{id}` | `read` | `id` |  |
| `uptimerobot.get_all_alert_contacts` | v3 `GET /user/all-alert-contacts` | `read` | none |  |
| `uptimerobot.edit_alert_contact` | v2 `editAlertContact` | `write_alerts` | `id` | Destructive |
| `uptimerobot.get_integrations` | v3 `GET /integrations` | `read` | none |  |
| `uptimerobot.get_integration` | v3 `GET /integrations/{id}` | `read` | `id` |  |
| `uptimerobot.delete_integration` | v3 `DELETE /integrations/{id}` | `write_alerts` | `id` | Destructive |
| `uptimerobot.get_m_window` | v3 `GET /maintenance-windows/{id}` | `read` | `id` |  |
| `uptimerobot.get_psp` | v3 `GET /psps/{id}` | `read` | `id` |  |
| `uptimerobot.edit_psp` | v2 `editPSP` | `write_status_pages` | `id` | Destructive |
| `uptimerobot.get_announcements` | v3 `GET /psps/{psp_id}/announcements` | `read` | `psp_id` |  |
| `uptimerobot.get_announcement` | v3 `GET /psps/{psp_id}/announcements/{id}` | `read` | `psp_id`, `id` |  |
| `uptimerobot.new_announcement` | v3 `POST /psps/{psp_id}/announcements` | `write_status_pages` | `psp_id`, `title`, `content` | Destructive |
| `uptimerobot.edit_announcement` | v3 `PATCH /psps/{psp_id}/announcements/{id}` | `write_status_pages` | `psp_id`, `id` | Destructive |
| `uptimerobot.delete_announcement` | v3 `DELETE /psps/{psp_id}/announcements/{id}` | `write_status_pages` | `psp_id`, `id` | Destructive |
| `uptimerobot.pin_announcement` | v3 `POST /psps/{psp_id}/announcements/{id}/pin` | `write_status_pages` | `psp_id`, `id` | Destructive |
| `uptimerobot.unpin_announcement` | v3 `POST /psps/{psp_id}/announcements/{id}/unpin` | `write_status_pages` | `psp_id`, `id` | Destructive |
| `uptimerobot.get_monitors_v3` | v3 `GET /monitors` | `read` | none |  |
| `uptimerobot.new_monitor_v3` | v3 `POST /monitors` | `write_monitors` | `friendly_name`, `type`, `interval` | Destructive |
| `uptimerobot.edit_monitor_v3` | v3 `PATCH /monitors/{id}` | `write_monitors` | `id` | Destructive |
| `uptimerobot.edit_alert_contact_v3` | v3 `PATCH /alert-contacts/{id}` | `write_alerts` | `id` | Destructive |
| `uptimerobot.new_integration` | v3 `POST /integrations` | `write_alerts` | `type` | Destructive |
| `uptimerobot.edit_integration` | v3 `PATCH /integrations/{id}` | `write_alerts` | `id`, `type` | Destructive |
| `uptimerobot.new_m_window_v3` | v3 `POST /maintenance-windows` | `write_alerts` | `name`, `interval`, `date`, `time`, `duration` | Destructive |
| `uptimerobot.edit_m_window_v3` | v3 `PATCH /maintenance-windows/{id}` | `write_alerts` | `id` | Destructive |
| `uptimerobot.new_psp_v3` | v3 `POST /psps` (JSON body) | `write_status_pages` | `friendly_name` | Destructive |
| `uptimerobot.edit_psp_v3` | v3 `PATCH /psps/{id}` (JSON body) | `write_status_pages` | `id` | Destructive |

## Response scrubbing

Per [`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md):

- **`get_account_details`** returns user email + plan metadata, no
  credential material. No scrub.
- **`get_alert_contacts`** (v2) returns email addresses, phone numbers,
  and plain webhook URLs in `value`. These are destinations, not
  credentials, and stay. For Pushbullet (8), Zapier (9), Slack (14),
  Discord (15), and Microsoft Teams (20) contacts it drops `value`: that
  is an access token or an incoming-webhook URL that lets its holder post
  to the target.
- **`new_alert_contact`** echoes only `id`/`status`. No scrub.
- **`get_monitors`** (v2) uses an allowlist of output fields that leaves
  out `http_password` and `custom_http_headers`, which carry the monitored
  site's credentials (basic auth, `Authorization` or API key headers).
- **`get_monitor`, `get_monitors_v3`, `new_monitor_v3`, `edit_monitor_v3`,
  `pause_monitor`, `start_monitor`** (v3) drop `apiKey` (the
  monitor-specific API key), `httpPassword`, and `customHttpHeaders`.
- **`get_alert_contact`, `edit_alert_contact_v3`, `get_all_alert_contacts`,
  `get_integrations`, `get_integration`, `new_integration`,
  `edit_integration`** (v3) drop `httpPassword` and `customHeaders`, the
  webhook target's credentials. `get_all_alert_contacts` applies this to
  each nested `alertContacts` entry. For `Pagerduty`, `PushBullet`,
  `Slack`, `Discord`, `Mattermost`, `MSTeams`, `GoogleChat`, `Zapier`, and
  `Splunk` entries they also drop `value` and `customValue*`, which hold a
  routing key, access token, or a webhook URL that works as a credential.
  The type check uses both the type sent on create/edit and the type in
  the response. Plain `Webhook` URLs, emails, and Telegram/Pushover values
  stay.
- **`bulk_pause_monitors`, `bulk_start_monitors`, `bulk_edit_monitors`**
  return a per-monitor `results` summary (`monitorId`, `monitorName`,
  `status`, `error`), with no monitor settings. No scrub.
- All other endpoints return resource ids/metadata. No fields would let
  an agent reconstruct UptimeRobot credentials.

If a future API version starts echoing the API key in `getAccountDetails`
or similar (it does not today), apply `scrub.drop` at the return site.

## Confirm enforcement

Every capability that creates, edits, pauses, deletes, or publishes sets
`"destructive": True`. The shared servicer prefixes those descriptions
with a confirm-with-user marker. There is no adapter-side `confirm`
param. `TestCapabilityDeclarations` asserts that every non-`get_*`
capability is destructive and every `get_*` one is not.

## Validation checklist

- [x] No `$param:` references to runtime-only fields.
- [x] Mutating ops set `"destructive": True`.
- [x] Resolver enums on every top-level `id` parameter that has a list capability.
- [x] `pytest -x` clean.
- [x] `verify_connector.sh` clean.

## Known follow-ups / spec gaps

1. **`response_times` and `logs` as flags vs separate capabilities.**
   Kept as flags on `get_monitors` per current spec; revisit if the
   payload size becomes a problem.
2. **Not exposed on purpose.** Status page `logo`/`icon` uploads
   (multipart image files) are left out; the `_v3` PSP capabilities send
   JSON only. v3 `POST /alert-contacts` is not exposed: email contacts
   are covered by v2 `new_alert_contact`, and the other types it accepts
   are mobile push device registrations. v3 list endpoints for alert
   contacts, maintenance windows and status pages, and v3 delete/reset
   for monitors, duplicate existing v2 capabilities and are not added.
3. **v3 bearer auth is assumed to accept the Main key.** The v3 OpenAPI
   spec asks for "your API token"; it has not been checked against a
   live account from this connector.
4. **Heartbeat monitors** require the workload to ping a URL UptimeRobot
   returns on create. v2 `new_monitor` returns only the id;
   `new_monitor_v3` returns the full v3 monitor payload.
5. **`monitor-specific` read-only API keys** — there's no flow to import
   one; the connector requires a Main key. Note kept in the credential
   field help text.
6. **Rate limiting.** Free plans cap at 10 req/sec. The shared
   `HTTPClient` retries 429 with `Retry-After`; no per-connector
   throttling.
