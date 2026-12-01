# Calendly — Agent Permissioning Field Catalog

- **Connector path:** `svc-scheduling/connector-calendly`
- **Provider docs reviewed:**
  - https://developer.calendly.com/api-docs
  - https://developer.calendly.com/api-docs/005832755b270-calendly-developer
  - https://developer.calendly.com/api-docs/d35e98150f8b6-list-event-types
  - https://developer.calendly.com/api-docs/2db5d5c9c52cd-list-events
  - https://developer.calendly.com/api-docs/2dfaba9956c5d-create-single-use-scheduling-link
- **Capabilities covered:** 10

## Summary

Calendly v2 is REST-driven and identifies every resource by a fully-qualified URI (e.g. `https://api.calendly.com/users/AAAA...`) rather than an opaque ID. Authentication is OAuth 2.0 or a Personal Access Token; both flow as a bearer token. Calendly documents a granular scope per endpoint (e.g. `users:read`, `scheduled_events:write`). Constellation stores a PAT without its scope list, so it declares no `required_scopes` and permissioning falls to the capability layer.

The permissioning hinges are the **`organization`** and **`user`** URIs. An operator account typically belongs to exactly one current organization (visible via `get_current_user.current_organization`), and the user URI identifies the seat whose event types and scheduled events the agent can see. Most resource URIs (`scheduled_event`, invitee, scheduling link) are runtime — the agent receives them from prior list calls.

The keystone risk surface is **`cancel_event`**: Calendly resolves the owning user/organization from the event URI, so a user-scoped allowlist on `list_scheduled_events` does NOT transitively constrain cancellation. Operators wanting full lock-down must deny `cancel_event` at the capability layer.

## Capabilities

### `calendly.get_current_user` — Get authenticated user

No parameters. Returns the user record (including `current_organization` URI). Source for the `organization` URI resolver binding everywhere else.

---

### `calendly.list_event_types` — List event types

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `user` | `string` | per-organization allowlist via `list_organization_memberships` | URI | Calendly API ref |
| `organization` | `string` | single-value enum via `get_current_user` | URI | Calendly API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user` | Pins which seat's event types the agent can see. | `allowlist` |
| `organization` | Pins the org scope. | `allowlist` |
| `count` | Bounded 1-100. | range |

Source for the `event_type` URI resolver binding.

---

### `calendly.get_event_type` — Get event type by URI

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `event_type` | Resolver-bound URI. | `allowlist` |

---

### `calendly.list_scheduled_events` — List scheduled events

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user` | Pins which seat's calendar the agent reads. | `allowlist` |
| `organization` | Org-wide read. | `allowlist` |
| `status` | Bounded enum `active` / `canceled`. | enum |
| `min_start_time` / `max_start_time` | Bound the time window agents can sweep. | format: date-time |
| `invitee_email` | Free-text. | `format: email` |
| `count` | Bounded 1-100. | range |

---

### `calendly.get_scheduled_event` — Get event by URI

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `scheduled_event` | Runtime opaque URI. No `user` / `organization` parameter — Calendly resolves it from the URI. Operators wanting user-scoped read need to enforce via `list_scheduled_events` allowlist. | none |

---

### `calendly.list_event_invitees` — List invitees for a scheduled event

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `scheduled_event` | Runtime opaque URI. | none |
| `status` | Bounded enum. | enum |
| `email` | Free-text. | `format: email` |

---

### `calendly.cancel_event` — Cancel a scheduled event

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `scheduled_event` | Runtime opaque URI. **Permissioning gap**: Calendly resolves the owning user/org from the event itself; a user-scoped allowlist on `list_scheduled_events` does NOT transitively constrain this capability. Operators wanting full lock-down should deny this capability. | none (capability-level deny) |
| `reason` | Free-text shared with invitees. | `max-length` |

---

### `calendly.list_organization_memberships` — List members of an organization

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `organization` | Org scope. | `allowlist` |
| `user` | Filter to a single user. | `allowlist` |
| `email` | Filter by member email. | `format: email` |

Source for the `user` URI resolver binding everywhere else.

---

### `calendly.create_single_use_scheduling_link` — Create a single-use scheduling link

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `owner` | `string` | per-user allowlist via `list_event_types` | URI | Calendly API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `owner` | The event type the link is tied to. Pins which calendars an agent can mint links against. | `allowlist` |
| `owner_type` | Calendly currently only accepts `EventType`. | enum, fixed |
| `max_event_count` | Calendly requires `1` for single-use links. | fixed |

---

### `calendly.list_webhook_subscriptions` — List webhook subscriptions

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `organization` | Org scope. | `allowlist` |
| `user` | Optional user filter (required when `scope=user`). | `allowlist` |
| `scope` | Bounded enum `organization` / `user`. | enum |

---

## Cross-capability themes

- **All resources are URIs.** `user`, `organization`, `event_type`, `scheduled_event`, invitee, scheduling-link, webhook-subscription — every identifier is a URI. The adapter extracts the trailing UUID for path parameters; the URI form is what flows in/out of the API and is what permissioning rules should allowlist.
- **`organization` URI** is single-valued for an operator's token (via `get_current_user.current_organization`). Bind to that capability.
- **`user` URI** is per-organization. Bind to `list_organization_memberships` with the `organization` URI provided as an argument.
- **`event_type` URI** is per-user. Bind to `list_event_types` with `x-enum-depends-on: [user]`.
- **`scheduled_event` URIs are runtime opaque.** No bindings — agents receive them from `list_scheduled_events`.
- **Scopes are granular but not declared.** Calendly has a scope per endpoint (listed in `docs/calendly.md`). The PAT flow stores no scope list, so `required_scopes` and `scope_options` are empty and permissioning happens at the capability layer. A token missing a scope gets 403 `Insufficient scope`.
- **`cancel_event` is the keystone risk.** No `user` / `organization` parameter, so a list-scoped allowlist does not transitively constrain it. Operators wanting full lock-down must deny the capability outright.
- **Bookings can be created via API.** `create_event_invitee` books a slot on paid plans and emails the invitee. Treat it like `cancel_event` and deny it unless the agent should book meetings. The webhooks subscription capability is the integration path for event-driven workflows.
