# Pushover — Agent Permissioning Field Catalog

- **Connector path:** `svc-notifications/connector-pushover`
- **Provider docs reviewed:**
  - https://pushover.net/api
  - https://pushover.net/api/glances
  - https://pushover.net/api/receipts
- **Capabilities covered:** 6

## Summary

Pushover is a one-way push channel with **static credentials** — an app token
(per-application, owner-issued) and one or more user/group keys (per
recipient). There is no OAuth flow and no list-users API: the operator pastes
in the app token and the user key(s) they intend to address.

Permissioning therefore hinges on three free-text / enum knobs at the call
site rather than on scopes:

1. **`user` (user/group key)** — which recipient the token may page. Inert
   resolver; operator-maintained allowlist on the key string.
2. **`priority`** — `2` (emergency) repeats the notification until the user
   acknowledges and produces a receipt. Highly disruptive; typically excluded
   from agent-grant defaults.
3. **`device`** — optional sub-selection within a user account. Resolver-binds
   to `pushover.validate_user.devices` for per-user enumeration.

`receipt` and `request` ids are runtime opaque. Attachments (`attachment_base64`)
deserve a capability-level review — Pushover accepts up to 2.5MB images, which
is a potential exfiltration vector.

## Capabilities

### `pushover.send_message` — Send a push notification

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `sound` | `string` | per-app allowlist via `pushover.list_sounds` | enum | Pushover API |
| `device` | `string` | per-user allowlist via `pushover.validate_user.devices` | enum | Pushover API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user` | The notification target. No list-users API — operator-maintained allowlist on the 30-char key. | `allowlist` (free-text) |
| `priority` | `2` pages the user until acknowledged. Highly disruptive. Default grants should omit `2`. | `enum-allowlist` |
| `device` | Optional. Pins delivery to specific devices on a user account. | `allowlist` |
| `message` | Free-text, ≤1024 chars. | `max-length` |
| `title` | Free-text, ≤250 chars. | `max-length` |
| `url` / `url_title` | Free-text URL embedded in notification — phishing surface. | `pattern` / domain allowlist |
| `html` | Enables limited HTML rendering. Pushover allowlist (b/i/u/a/font/color) blunts XSS, but the `url` attribute on `<a>` is still operator-controllable. | boolean |
| `attachment_base64` | Up to 2.5MB image. Exfiltration vector. | capability-level deny or strip |
| `retry` / `expire` / `callback` | Priority=2 only. `callback` URL deserves a domain allowlist if priority=2 is permitted. | `pattern` / domain allowlist |

---

### `pushover.send_glance` — Update Apple Watch glance widget

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user` | Same as send_message — per-recipient target. | `allowlist` |
| `device` | Same as send_message. | `allowlist` |
| `title` / `text` / `subtext` | Free-text, each ≤100 chars. | `max-length` |
| `count` / `percent` | Numeric. `percent` is 0-100. | range |

Lower-impact than `send_message` (no sound, no vibration, no acknowledgement).

---

### `pushover.validate_user` — Validate a user/group key

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user` | Same allowlist as send paths — granting validate without send is fine. | `allowlist` |
| `device` | Optional. | none |

Source for the `device` resolver binding on the send capabilities.

---

### `pushover.list_sounds` — List available notification sounds

**Permissioning-relevant**

_No call-site fields beyond app token._ Per-app data; safe to grant broadly.

Source for the `sound` resolver binding on `send_message`.

---

### `pushover.get_receipt` — Look up emergency message delivery state

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `receipt` | Runtime opaque — comes from a prior `send_message` response. Cross-app reads return 4xx. | none |

Read-only; pair with `send_message` when emergency is permitted.

---

### `pushover.cancel_emergency` — Cancel a priority=2 retry loop

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `receipt` | Runtime opaque. Cancels further retries for the corresponding emergency. No effect once acknowledged. | none |

Capability-level: gate behind `pushover_emergency_admin` so an agent with
plain send rights cannot defuse a page it just sent.

---

## Cross-capability themes

- **No OAuth.** Both credentials (`access_token` = app token, `user_key` =
  default recipient) are static. The platform's OAuth machinery is bypassed
  entirely for this connector.
- **`user` is the connector-wide allowlist root.** Bind it tight — a single
  app token can typically address any user who has subscribed to the
  application, not just the operator.
- **Emergency priority is the high-risk path.** `priority=2` + `retry` +
  `expire` will hammer the user's devices until acknowledged. Treat
  `priority` as the primary call-site permissioning hinge after `user`.
- **No list-users capability.** The Pushover API does not expose one, so the
  platform cannot offer a per-user enum resolver for `user`. Group keys do
  resolve through `pushover.list_groups`. Allowlists
  for `user` must be hand-maintained against the recipient keys the operator
  has out-of-band.
- **Attachments warrant their own review.** `attachment_base64` is a 2.5MB
  arbitrary blob channel — deny by default for agents whose source content
  the operator does not control end-to-end.
