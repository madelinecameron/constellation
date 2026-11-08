# Pushover Connector Spec

**Provider ID:** `pushover`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Send push notifications to a Pushover user or group, update Apple Watch glance widgets, validate user keys, list available notification sounds, and manage emergency (priority=2) message receipts. Static app token + user key auth.

## Provider config

```go
"pushover": {
    ID:          "pushover",
    DisplayName: "Pushover",
    Description: "Send push notifications via the Pushover platform",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", HelpText: "Register an application under 'Your Applications' to get this token; distinct from your user key.", DocURL: "https://pushover.net/apps/build"},
        {Name: "user_key", HelpText: "Shown at the top of your dashboard when signed in.", DocURL: "https://pushover.net/"},
    },
},
```

The adapter reads the app token from `credentials.access_token` and the default user key from `credentials.user_key`.

## Auth setup (operator notes)

No platform setup. The user must:

1. Sign up at https://pushover.net and copy the **user key** shown at the top of the dashboard.
2. Register an application at https://pushover.net/apps/build (this creates the **app token**).
3. Install the Pushover app on iOS/Android/desktop and sign in so devices register against the user key.
4. Paste the app token and user key into the Connect modal.

## Capabilities

Pushover REST — `https://api.pushover.net/1/...`. All POSTs are `application/x-www-form-urlencoded` with `token` + `user` fields.

| Capability | HTTP |
|---|---|
| `pushover.send_message` | `POST /1/messages.json` |
| `pushover.send_glance` | `POST /1/glances.json` |
| `pushover.validate_user` | `POST /1/users/validate.json` |
| `pushover.list_sounds` | `GET /1/sounds.json?token=...` |
| `pushover.get_app_limits` | `GET /1/apps/limits.json?token=...` |
| `pushover.get_receipt` | `GET /1/receipts/{receipt}.json?token=...` |
| `pushover.cancel_emergency` | `POST /1/receipts/{receipt}/cancel.json` |
| `pushover.cancel_emergency_by_tag` | `POST /1/receipts/cancel_by_tag/{tag}.json` |
| `pushover.list_groups` | `GET /1/groups.json?token=...` |
| `pushover.get_group` | `GET /1/groups/{group}.json?token=...` |
| `pushover.create_group` | `POST /1/groups.json` |
| `pushover.rename_group` | `POST /1/groups/{group}/rename.json` |
| `pushover.add_group_user` | `POST /1/groups/{group}/add_user.json` |
| `pushover.remove_group_user` | `POST /1/groups/{group}/remove_user.json` |
| `pushover.disable_group_user` | `POST /1/groups/{group}/disable_user.json` |
| `pushover.enable_group_user` | `POST /1/groups/{group}/enable_user.json` |
| `pushover.get_license_credits` | `GET /1/licenses.json?token=...` |
| `pushover.assign_license` | `POST /1/licenses/assign.json` |
| `pushover.migrate_subscription` | `POST /1/subscriptions/migrate.json` |

Resolver bindings: `device` → `pushover.validate_user.devices`; `sound` → `pushover.list_sounds`; `group` → `pushover.list_groups`. `user` is free-text (no list-users API exists).

`send_message` `priority` enum: `-2` (silent) | `-1` (low) | `0` (normal) | `1` (high; bypass quiet hours) | `2` (emergency; requires `retry` ≥ 30 s and `expire` ≤ 10800 s; returns a `receipt`).

## Scope options

Pushover has no OAuth scopes — both credentials are static. Connector-local scope groupings for the operator UI:

| Scope | Default | Covers |
|---|---|---|
| `pushover_send` | yes | `send_message`, `send_glance` |
| `pushover_read` | yes | `validate_user`, `list_sounds`, `get_receipt`, `get_app_limits`, `get_license_credits` |
| `pushover_emergency_admin` | no | `cancel_emergency`, `cancel_emergency_by_tag` |
| `pushover_groups_read` | no | `list_groups`, `get_group` |
| `pushover_licenses_admin` | no | `assign_license` |
| `pushover_subscriptions_admin` | no | `migrate_subscription` |
| `pushover_groups_admin` | no | `create_group`, `rename_group`, `add_group_user`, `remove_group_user`, `disable_group_user`, `enable_group_user` |

## Verify method

**Probe:** `pushover.validate_user` (`POST https://api.pushover.net/1/users/validate.json` with form-encoded `token={app_token}&user={user_key}`). Exposed as a tool capability and reused as the verify hook.

**Credentials exercised:** the stored `app_token` (Pushover application token) AND `user_key` (recipient user/group key) in the request body (NOT an HTTP auth header — Pushover carries credentials in the form body).

**Status mapping (Pushover returns HTTP 400 with a body-level error envelope, so inspect `status` in the JSON, not just the HTTP status):**
- 200 with `{"status": 1, "devices": [...]}` → `verified=true` (also surface the device list for diagnostics).
- 400 with `{"status": 0, "errors": [...]}` and an invalid-token error → `INVALID_TOKEN`; mark the integration "needs reconnect".
- 400 with `{"status": 0, "errors": [...]}` for a bad or deleted user key → `INVALID_TOKEN`. The `validate_user` capability itself returns `valid=false`; verify treats that as a failed credential.
- 429 → `RATE_LIMITED` (transient; Pushover sends `X-Limit-App-Remaining`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `validate_user` is parameterless (both credentials are stored) and works as the verify hook directly. Document the body-level error envelope clearly: the HTTP 400 body carries the useful error text.

## Provider notes

- **Token in body, not header.** Pushover puts both credentials in the form body. The adapter strips `None` entries before POSTing.
- **Input errors return HTTP 400 with a JSON body.** `{status: 0, errors: [...]}` comes back with HTTP 400. The adapter reads that body and raises `INVALID_TOKEN` for a rejected app token or `BAD_REQUEST` with the parsed `errors` text for everything else. A `status: 0` body on HTTP 200 is unexpected and maps to `UPSTREAM_ERROR`.
- **The app token never appears in error messages.** GETs carry `?token=` in the URL, and network errors quote that URL, so the adapter replaces the token with `***` before the error reaches the agent.
- **Priority=2 = emergency.** Repeats every `retry` seconds until acknowledged or `expire` seconds elapse. `retry` ≥ 30 s, `expire` ≤ 10800 s (3 h). Returns a `receipt` ID; use `get_receipt` to poll and `cancel_emergency` to defuse. Recommend the operator default-deny `priority=2` in low-trust grants.
- **`html` and `monospace` are mutually exclusive.** Adapter sends `html=1` / `monospace=1` when the matching param is truthy and rejects a call that sets both.
- **`tags` only apply to priority=2.** They are stored on the receipt and used by `cancel_emergency_by_tag`; the adapter drops them for other priorities. Pushover does not document a response body for cancel by tag, so `cancelled_count` is read from a `canceled` field when present and is null otherwise.
- **`send_glance` and `cancel_emergency` do not take `confirm`.** Both are flagged destructive, but they shipped without `confirm` and existing grants call them without it, so adding a required `confirm` would break those callers. Gate them with scopes instead: `cancel_emergency` is under the off-by-default `pushover_emergency_admin` scope.
- **Message length cap.** 1024 chars. Title 250 chars. URL 512 chars. URL title 100 chars.
- **Attachment base64.** Cap 2.5 MB. `attachment_type` defaults to `image/jpeg`. Exfiltration vector if abused — recommend capability-level deny or size cap.
- **Glances are heavily rate-limited.** Apple Watch widgets — designed for status displays, not bursts.
- **`device` allows comma-separated multi-targeting.** When omitted, all of the user's registered devices receive the notification.
- **Receipts are runtime IDs.** No bindings — they come from prior `send_message` calls and are opaque.
- **Group keys are path segments.** `group`, `receipt` and member `user` keys are checked against `[A-Za-z0-9_-]`; tags are percent-encoded.
- **License assignment spends money.** Each `assign_license` call consumes one prepaid credit and cannot be undone. Pushover has no idempotency key, so the call is gated on `confirm=true` and the adapter never retries it, even on 429 or 5xx. Every failure it raises is marked `retryable=false`, so the platform does not retry either. After a timeout or 5xx the outcome is unknown; check `get_license_credits` before trying again. `user` is not defaulted from credentials here; pass `user` or `email` explicitly.
- **Subscription migration returns a new key.** `migrate_subscription` swaps a user key for a subscribed user key; send to the returned key afterwards. The browser subscribe flow (`pushover.net/subscribe/...`) is not an API call and is not covered.
- **Not covered:** the Teams API (needs a Team API token, not an app token), the Open Client API (needs the user's email/password session secret, plus a websocket), multipart `attachment` uploads (base64 covers images), and `encrypted=1` sends (the caller must encrypt with a device key the connector never holds).
- **Group writes change who gets paged.** Adding a member to a group routes every later group send to them, so group admin is off by default.
