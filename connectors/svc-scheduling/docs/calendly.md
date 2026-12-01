# Calendly Connector Spec

**Provider ID:** `calendly`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Covers the public Calendly v2 API: users, organizations (memberships, invitations and teams), event types (including one-off event types and customized share links), availability, scheduled events and invitees (including Scheduling API bookings and no-shows), groups, routing forms, meeting locations, webhooks, Notetaker meeting recaps, contacts, and the Enterprise audit log, outgoing communications and data compliance endpoints. Auth is a Personal Access Token (Bearer). Calendly's OAuth flow is gated to paid Standard/Teams plans, so the PAT path works for every user tier.

## Provider config

```go
"calendly": {
    ID:          "calendly",
    DisplayName: "Calendly",
    Description: "Read event types, scheduled events, invitees, and create scheduling links",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", Label: "Personal Access Token", HelpText: "Create a Personal Access Token in Calendly under Integrations & apps > API & webhooks. Calendly OAuth is gated to paid plans; PATs work on every plan.", DocURL: "https://calendly.com/integrations/api_webhooks"},
    },
},
```

## Auth setup (operator notes)

No platform setup. Each user:

1. Calendly → Integrations & apps → API & webhooks → **Generate New Token**.
2. Copy the token (Calendly displays once).
3. Paste into the Connect modal.

The adapter sends `Authorization: Bearer <token>` to `https://api.calendly.com`. Calendly tokens do not expire; revocation is dashboard-only.

## Capabilities

Calendly v2 uses URIs (full URLs) as identifiers throughout (e.g. `https://api.calendly.com/users/AAAA...`). The adapter extracts the UUID tail for path-level GETs. Pagination via opaque `page_token` returned in `pagination.next_page_token`.

The adapter rejects any identifier whose trailing segment is not `[A-Za-z0-9_-]+`, so a parameter can never add path segments, query strings or change the host. Nested resources (invitees, organization invitations) must be passed as their full URI; the adapter splits out both IDs.

All capabilities return the Calendly `resource` under a named key, or a `collection` under a plural key plus `next_page_token`. Destructive deletes and irreversible erasures require `confirm: true`. Calendly has no idempotency-key support, so creates are not retried by the agent automatically.

### Capability table

The "Calendly scope" column is the scope Calendly documents for the endpoint. The token must carry it; Constellation declares `required_scopes: []` because the PAT flow does not report scopes back (see Scope options).

| Capability | HTTP | Calendly scope | Required params | Destructive |
|---|---|---|---|---|
| `calendly.get_current_user` | `GET /users/me` | `users:read` | none | no |
| `calendly.list_event_types` | `GET /event_types` | `event_types:read` | none | no |
| `calendly.get_event_type` | `GET /event_types/{uuid}` | `event_types:read` | `event_type` | no |
| `calendly.list_scheduled_events` | `GET /scheduled_events` | `scheduled_events:read` | none | no |
| `calendly.get_scheduled_event` | `GET /scheduled_events/{uuid}` | `scheduled_events:read` | `scheduled_event` | no |
| `calendly.list_event_invitees` | `GET /scheduled_events/{uuid}/invitees` | `scheduled_events:read` | `scheduled_event` | no |
| `calendly.cancel_event` | `POST /scheduled_events/{uuid}/cancellation` | `scheduled_events:write` | `scheduled_event` | yes |
| `calendly.list_organization_memberships` | `GET /organization_memberships` | `organizations:read` | none | no |
| `calendly.create_single_use_scheduling_link` | `POST /scheduling_links` | `scheduling_links:write` | `owner` | yes |
| `calendly.create_webhook_subscription` | `POST /webhook_subscriptions` | `webhooks:write` | `url`, `events`, `organization` | yes (confirm) |
| `calendly.delete_webhook_subscription` | `DELETE /webhook_subscriptions/{uuid}` | `webhooks:write` | `webhook_id` | yes (confirm) |
| `calendly.list_webhook_subscriptions` | `GET /webhook_subscriptions` | `webhooks:read` | `organization` | no |
| `calendly.get_user` | `GET /users/{uuid}` | `users:read` | `user` | no |
| `calendly.get_organization` | `GET /organizations/{uuid}` | `organizations:read` | `organization` | no |
| `calendly.list_teams` | `GET /teams` | `organizations:read` | none | no |
| `calendly.get_team` | `GET /teams/{uuid}` | `organizations:read` | `team` | no |
| `calendly.get_organization_membership` | `GET /organization_memberships/{uuid}` | `organizations:read` | `membership` | no |
| `calendly.remove_organization_membership` | `DELETE /organization_memberships/{uuid}` | `organizations:write` | `membership` | yes (confirm) |
| `calendly.list_organization_invitations` | `GET /organizations/{uuid}/invitations` | `organizations:read` | `organization` | no |
| `calendly.get_organization_invitation` | `GET /organizations/{o}/invitations/{uuid}` | `organizations:read` | `invitation` | no |
| `calendly.create_organization_invitation` | `POST /organizations/{uuid}/invitations` | `organizations:write` | `organization`, `email` | yes |
| `calendly.revoke_organization_invitation` | `DELETE /organizations/{o}/invitations/{uuid}` | `organizations:write` | `invitation` | yes (confirm) |
| `calendly.create_event_type` | `POST /event_types` | `event_types:write` | `owner`, `name` | yes |
| `calendly.update_event_type` | `PATCH /event_types/{uuid}` | `event_types:write` | `event_type` | yes |
| `calendly.list_event_type_available_times` | `GET /event_type_available_times` | `availability:read` | `event_type`, `start_time`, `end_time` | no |
| `calendly.list_event_type_hosts` | `GET /event_type_memberships` | `event_types:read` | `event_type` | no |
| `calendly.create_one_off_event_type` | `POST /one_off_event_types` | `event_types:write` | `name`, `host`, `duration`, `date_setting` | yes |
| `calendly.create_share` | `POST /shares` | `shares:write` | `event_type` | yes |
| `calendly.list_user_availability_schedules` | `GET /user_availability_schedules` | `availability:read` | `user` | no |
| `calendly.get_user_availability_schedule` | `GET /user_availability_schedules/{uuid}` | `availability:read` | `availability_schedule` | no |
| `calendly.list_user_busy_times` | `GET /user_busy_times` | `availability:read` | `user`, `start_time`, `end_time` | no |
| `calendly.list_event_type_availability_schedules` | `GET /event_type_availability_schedules` | `availability:read` | `event_type` | no |
| `calendly.update_event_type_availability_schedules` | `PATCH /event_type_availability_schedules` | `availability:write` | `event_type`, `availability_rule` | yes |
| `calendly.get_event_invitee` | `GET /scheduled_events/{e}/invitees/{i}` | `scheduled_events:read` | `invitee` | no |
| `calendly.create_event_invitee` | `POST /invitees` | `scheduled_events:write` | `event_type`, `start_time`, `invitee` | yes |
| `calendly.create_invitee_no_show` | `POST /invitee_no_shows` | `scheduled_events:write` | `invitee` | yes |
| `calendly.get_invitee_no_show` | `GET /invitee_no_shows/{uuid}` | `scheduled_events:read` | `no_show` | no |
| `calendly.delete_invitee_no_show` | `DELETE /invitee_no_shows/{uuid}` | `scheduled_events:write` | `no_show` | yes (confirm) |
| `calendly.list_groups` | `GET /groups` | `groups:read` | `organization` | no |
| `calendly.get_group` | `GET /groups/{uuid}` | `groups:read` | `group` | no |
| `calendly.list_group_relationships` | `GET /group_relationships` | `groups:read` | none | no |
| `calendly.get_group_relationship` | `GET /group_relationships/{uuid}` | `groups:read` | `group_relationship` | no |
| `calendly.list_routing_forms` | `GET /routing_forms` | `routing_forms:read` | `organization` | no |
| `calendly.get_routing_form` | `GET /routing_forms/{uuid}` | `routing_forms:read` | `routing_form` | no |
| `calendly.list_routing_form_submissions` | `GET /routing_form_submissions` | `routing_forms:read` | `routing_form` | no |
| `calendly.get_routing_form_submission` | `GET /routing_form_submissions/{uuid}` | `routing_forms:read` | `submission` | no |
| `calendly.list_user_meeting_locations` | `GET /locations` | `locations:read` | `user` | no |
| `calendly.get_webhook_subscription` | `GET /webhook_subscriptions/{uuid}` | `webhooks:read` | `webhook_id` | no |
| `calendly.get_sample_webhook_data` | `GET /sample_webhook_data` | `webhooks:read` | `event`, `organization` | no |
| `calendly.list_activity_log_entries` | `GET /activity_log_entries` | `activity_log:read` | `organization` | no |
| `calendly.list_outgoing_communications` | `GET /outgoing_communications` | `outgoing_communications:read` | `organization` | no |
| `calendly.delete_invitee_data` | `POST /data_compliance/deletion/invitees` | `data_compliance:write` | `emails` | yes (confirm) |
| `calendly.delete_scheduled_event_data` | `POST /data_compliance/deletion/events` | `data_compliance:write` | `start_time`, `end_time` | yes (confirm) |
| `calendly.list_meeting_recaps` | `GET /meeting_recaps` | `meeting_recaps:read` | none | no |
| `calendly.get_meeting_recap` | `GET /meeting_recaps/{uuid}` | `meeting_recaps:read` | `recap` | no |
| `calendly.get_meeting_recap_transcript` | `GET /meeting_recaps/{uuid}/transcript` | `meeting_recaps:read` | `recap` | no |
| `calendly.update_meeting_recap` | `PATCH /meeting_recaps/{uuid}` | `meeting_recaps:write` | `recap` | yes |
| `calendly.delete_meeting_recap` | `DELETE /meeting_recaps/{uuid}` | `meeting_recaps:write` | `recap` | yes (confirm) |
| `calendly.list_contacts` | `GET /contacts` | `contacts:read` | none | no |
| `calendly.get_contact` | `GET /contacts/{uuid}` | `contacts:read` | `contact` | no |
| `calendly.create_contact` | `POST /contacts` | `contacts:write` | `name`, `emails` | yes |
| `calendly.update_contact` | `PATCH /contacts/{uuid}` | `contacts:write` | `contact` | yes |
| `calendly.delete_contact` | `DELETE /contacts/{uuid}` | `contacts:write` | `contact` | yes (confirm) |
| `calendly.list_contact_custom_field_definitions` | `GET /contacts/custom_field_definitions` | `contacts:read` | none | no |
| `calendly.get_contact_custom_field_definition` | `GET /contacts/custom_field_definitions/{uuid}` | `contacts:read` | `custom_field_definition` | no |


### `calendly.get_current_user`
- **HTTP:** `GET /users/me`
- Returns `{user: {uri, name, email, current_organization, ...}}`. Source for `organization` URI resolver via `current_organization`.

### `calendly.list_event_types`
- **HTTP:** `GET /event_types?user|organization=...`
- **Schema:** `{user, organization, active, count (1-100, default 25), page_token}` — one of `user` or `organization` required. Source for `event_type` resolver (`x-enum-depends-on: [user]`).

### `calendly.get_event_type`
- **HTTP:** `GET /event_types/{uuid}`

### `calendly.list_scheduled_events`
- **HTTP:** `GET /scheduled_events`
- **Schema:** `{user, organization, status: enum[active, canceled], min_start_time (date-time), max_start_time (date-time), invitee_email (email), sort, count, page_token}` — one of user/org required.

### `calendly.get_scheduled_event`
- **HTTP:** `GET /scheduled_events/{uuid}`

### `calendly.list_event_invitees`
- **HTTP:** `GET /scheduled_events/{uuid}/invitees`
- **Schema:** `{scheduled_event*, status, email, sort, count, page_token}`

### `calendly.cancel_event`
- **HTTP:** `POST /scheduled_events/{uuid}/cancellation`
- **Schema:** `{scheduled_event*, reason}` — notifies invitees per Calendly defaults.

### `calendly.list_organization_memberships`
- **HTTP:** `GET /organization_memberships`
- **Schema:** `{organization, user, email, count, page_token}` — source for `user` URI resolver.

### `calendly.create_single_use_scheduling_link`
- **HTTP:** `POST /scheduling_links`
- **Schema:** `{owner*: event_type URI, owner_type: enum[EventType] default EventType, max_event_count default 1}`
- Calendly currently caps `max_event_count` at 1 for single-use links.

### `calendly.list_webhook_subscriptions`
- **HTTP:** `GET /webhook_subscriptions`
- **Schema:** `{organization*, user, group, scope: enum[organization, user, group] default organization, sort, count, page_token}`. `user` is needed for the user scope, `group` for the group scope.
- `signing_key` is dropped from every returned subscription.

### `calendly.create_webhook_subscription`
- **HTTP:** `POST /webhook_subscriptions`
- **Schema:** `{url*, events*, organization*, user, group, scope: enum[organization, user, group] default organization, signing_key, confirm*}`
- `events` accepts every Calendly webhook event: `invitee.created`, `invitee.canceled`, `invitee_no_show.created`, `invitee_no_show.deleted`, `event_type.created`, `event_type.updated`, `event_type.deleted`, `routing_form_submission.created`, `meeting_recap.created`, `meeting_recap.updated`, `meeting_recap.deleted`, `contact.created`, `contact.updated`, `contact.deleted`.
- `signing_key` is sent to Calendly and dropped from the response.

### `calendly.delete_webhook_subscription`
- **HTTP:** `DELETE /webhook_subscriptions/{uuid}`
- **Schema:** `{organization, webhook_id*, confirm*: boolean}`. Destructive: yes. `organization` only feeds the `webhook_id` picker, which calls `list_webhook_subscriptions`.

## Scope options

API-key shape. Calendly now documents a scope per endpoint (table above) for OAuth apps and scoped PATs, but Constellation only stores the token, so `required_scopes` stays empty and a missing scope surfaces as a 403 `Insufficient scope` (`INVALID_TOKEN`). Permissioning lever is capability-level deny. Capabilities to review first: `cancel_event`, `create_event_invitee`, `remove_organization_membership`, `delete_invitee_data`, `delete_scheduled_event_data`, `delete_meeting_recap`, `delete_contact`.

## Verify method

**Probe:** `calendly.get_current_user` (`GET https://api.calendly.com/users/me`). Exposed as a tool capability and reused as the verify hook — single-record fetch returns the calling user.

**Credentials exercised:** the stored Personal Access Token in `Authorization: Bearer`.

**Status mapping:**
- 200 → `verified=true` (response includes the `current_organization` URI needed for org-scoped capabilities — cache it on verify).
- 401, or 403 with title `Insufficient scope` → `INVALID_TOKEN`. Mark the integration "needs reconnect".
- 403 with title `Permission Denied` → `BAD_REQUEST`. The token is fine but the plan or role lacks the feature, so do not ask for a reconnect.
- 429 → `RATE_LIMITED` (transient; Calendly returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **OAuth gated by Calendly plan.** OAuth flow exists but only for paid Standard/Teams. PAT works on every plan, so the connector is API-key shaped. If a partner needs multi-user OAuth, register a second provider entry — defer.
- **URIs not UUIDs in v2.** Calendly returns full URLs as identifiers (`https://api.calendly.com/event_types/AAAA...`). Resolver bindings pull the URI string; the adapter peels the trailing UUID for path-bound calls.
- **`user` or `organization` is required on list endpoints.** Calendly rejects unfiltered list calls. Adapter raises BAD_REQUEST upfront.
- **`current_organization` is the bootstrapping handle.** Get it from `users/me`, then list memberships, then list event types per user. The resolver chain reflects this.
- **Single-use link `max_event_count` is fixed at 1.** Calendly's API would accept other values pre-2024 but they no longer take effect; schema reflects the cap.
- **Webhook signing keys are write-only.** `create_webhook_subscription` accepts `signing_key`; every webhook response drops a `signing_key` field if Calendly ever echoes it.
- **Plan gates.** `create_event_invitee` and meeting recaps need a paid plan. `list_activity_log_entries`, `list_outgoing_communications`, `delete_invitee_data` and `delete_scheduled_event_data` need Enterprise. Other plans get 403 `Permission Denied`, which maps to `BAD_REQUEST` with Calendly's upgrade message. The same applies to admin-only calls such as `remove_organization_membership`.
- **Range limits.** `list_event_type_available_times` allows up to 31 days; `list_user_busy_times` up to 7 days. `delete_scheduled_event_data` accepts past ranges up to 24 months.
- **Array query filters** on `list_activity_log_entries` (`actor`, `action`, `namespace`, `sort`) are sent comma separated. Calendly's OpenAPI source declares them `style: form, explode: false`. A plain string is passed through unchanged.
- **PAT scopes match user permissions.** A team-member PAT cannot list other members' event types unless the user is an admin. The adapter's `CalendlyHTTPClient` turns that 403 into `BAD_REQUEST`.
- **Availability rules overwrite.** `update_event_type_availability_schedules` replaces every rule on the event type. Read the current rules first and send the full set. An admin editing another user's hours sets `availability_rule.user`.
- **Clearing recap sections.** `update_meeting_recap` sends `null` for a section to clear it.

## Not covered

Endpoints in Calendly's OpenAPI export that are hidden from the public API reference (`x-fern-ignore`) are left out as unpublished: `GET /recent_invitees`, `POST /users/me/deletion`, `GET /trials`, `GET /subscriptions`, `GET /super_admin_roles`, `PATCH /polls/{uuid}`, `GET /poll_invitees/{uuid}`, `GET|PATCH|DELETE /shares/{uuid}`, `POST /user_availability_schedules`, `GET /calendar_events`, `GET /reserved_events`, `GET|POST|PATCH /user_holiday_sets`, `GET /holidays`.
