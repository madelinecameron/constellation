# Tailscale Connector — Target Schema Spec

Target `parameter_schema` for every Tailscale capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
and the connector spec at
[`../docs/tailscale.md`](../docs/tailscale.md).

## References

- Conventions: `capability-schema-conventions.md`
- Spec: `../docs/tailscale.md`
- Provider docs: <https://tailscale.com/api>

## Design decisions (settled)

1. **`tailnet_name` is per-credential, not per-call.** Operators pin one
   tailnet per credential at install time (admin console → Settings → top of
   page). The adapter URL-encodes it into tailnet-scoped paths
   (`/api/v2/tailnet/{tailnet}/...`). The literal `-` shortcut for "tailnet of
   the calling user" is preserved unchanged.
2. **`device_id` resolver-binds to `tailscale.list_devices`.** Tailscale
   accepts both the legacy numeric `id` and the new `nodeId` string on path
   parameters; both are normalized to a single `device_id` string.
3. **`key_id` resolver-binds to `tailscale.list_keys`.** Covers both API and
   auth keys; metadata only — `list_keys` never returns the secret.
4. **`fields=all` is the default** for `list_devices` / `get_device`. The
   provider's default narrow projection drops `tags`, `routes`, `lastSeen`,
   etc. which most callers want.
5. **Destructive ops require `confirm: boolean`.** `delete_device` and
   `revoke_key` enforce `confirm=true` at adapter level. The schema lists the
   enum `[true, false]` so the planner is forced to make the choice explicit.
6. **`update_acl` requires the caller to pass `etag`.** Tailscale's policy
   endpoint is If-Match-locked. The adapter does NOT silently fetch the
   current etag before writing — that would clobber concurrent admin edits.
   `get_acl` returns the current `etag` for callers to pass through.
7. **`get_acl` format is JSON by default** for ergonomics; HuJSON preserves
   inline comments and is opt-in via `format=hujson`.
8. **`validate_acl` returns `{ok: false, errors: [...]}` on lint failure.**
   Tailscale returns HTTP 200 with a `{message: "..."}` body on validation
   errors, so the adapter normalizes that into the spec'd shape.
9. **`create_auth_key` surfaces the one-time `key` secret to the caller.**
   The spec is explicit: redaction is the backend audit log's job, not the
   adapter's. The compensating control is `get_key` defensively dropping any
   `key` field in case Tailscale ever leaks one from the metadata endpoint.
10. **`get_dns_settings` merges three upstream calls** (nameservers,
    preferences, search paths) into a single response so the agent sees DNS
    config as one resource.
11. **Auth credentials shape:** `{"api_key": "tskey-api-...", "tailnet_name": "acme.com"}`.
    The adapter sends `Authorization: Bearer <api_key>`. HTTP Basic with the
    token as username also works upstream but is intentionally not used.

## Auth setup (operator notes)

1. Sign in at <https://login.tailscale.com> → **Settings** → **Keys** →
   **Generate access token**.
2. Pick a description and TTL (max 90 days). The `tskey-api-...` token is
   shown once — copy it.
3. Copy the tailnet name from the same Settings page (top of page, e.g.
   `acme.com` or `tail1234.ts.net`). Use the literal `-` to mean "the
   tailnet of the calling user" for personal accounts.
4. Re-mint the token before expiry — there is no refresh flow. The verify
   sweep flags expired tokens as `INVALID_TOKEN`.

OAuth client credentials (admin console → Settings → OAuth clients) give
long-lived, scope-narrowed tokens. Out of scope for v0.1.0; deferred to v2.

## Shared property builders

```python
_DEVICE_ID_PROP = {
    "type": "string",
    "x-enum-from": "tailscale.list_devices",
    "x-enum-value-path": "$.devices[*].id",
    "x-enum-label-path": "$.devices[*].name",
}

_KEY_ID_PROP = {
    "type": "string",
    "x-enum-from": "tailscale.list_keys",
    "x-enum-value-path": "$.keys[*].id",
    "x-enum-label-path": "$.keys[*].description",
}

_FIELDS_PROP = {"type": "string", "enum": ["default", "all"], "default": "all"}
_TAG_ITEM = {"type": "string", "pattern": "^tag:[a-z][a-z0-9-]*$"}
_CONFIRM_PROP = {"type": "boolean", "enum": [True, False]}
```

## Per-capability target schemas

See `capabilities.py` for the concrete declarations. Summary:

| Capability                       | Required params                          | Notes                                       |
|----------------------------------|------------------------------------------|---------------------------------------------|
| `tailscale.list_devices`         | —                                        | `fields` defaults to `all`                  |
| `tailscale.get_device`           | `device_id`                              | device-scoped; tailnet NOT in path          |
| `tailscale.delete_device`        | `device_id`, `confirm`                   | destructive                                 |
| `tailscale.expire_device_key`    | `device_id`                              |                                             |
| `tailscale.authorize_device`     | `device_id`, `authorized`                |                                             |
| `tailscale.set_device_tags`      | `device_id`, `tags`                      | tags match `^tag:[a-z][a-z0-9-]*$`          |
| `tailscale.set_device_name`      | `device_id`, `name`                      |                                             |
| `tailscale.get_device_routes`    | `device_id`                              |                                             |
| `tailscale.set_device_routes`    | `device_id`, `routes`                    | CIDR strings                                |
| `tailscale.get_acl`              | —                                        | returns `etag`; `format` json/hujson         |
| `tailscale.update_acl`           | `policy`                                 | caller should pass `etag` for safe writes   |
| `tailscale.validate_acl`         | `policy`                                 | normalizes lint errors                      |
| `tailscale.list_keys`            | —                                        | metadata only; defensively scrubs `key`     |
| `tailscale.get_key`              | `key_id`                                 | defensively scrubs `key`                    |
| `tailscale.create_auth_key`      | —                                        | returns one-time secret `key`               |
| `tailscale.revoke_key`           | `key_id`, `confirm`                      | destructive                                 |
| `tailscale.list_users`           | —                                        | filterable by `type`, `role` (both take `all`) |
| `tailscale.get_dns_settings`     | —                                        | merges 3 upstream calls                     |
| `tailscale.set_dns_nameservers`  | `dns`                                    | array of IPs                                |
| `tailscale.set_dns_preferences`  | `magicDNS`                               | boolean                                     |
| `tailscale.set_dns_search_paths` | `searchPaths`                            | hostnames                                   |
| `tailscale.set_device_key_expiry` | `device_id`, `keyExpiryDisabled` | destructive |
| `tailscale.set_device_ip` | `device_id`, `ipv4` | destructive; breaks open connections |
| `tailscale.get_device_posture_attributes` | `device_id` | |
| `tailscale.set_device_posture_attribute` | `device_id`, `attribute_key`, `value` | destructive; `custom:` keys only |
| `tailscale.delete_device_posture_attribute` | `device_id`, `attribute_key` | destructive; `custom:` keys only |
| `tailscale.batch_update_device_posture_attributes` | `nodes` | destructive; merge patch, `null` deletes |
| `tailscale.get_user` | `user_id` | |
| `tailscale.update_user_role` | `user_id`, `role` | destructive |
| `tailscale.approve_user` | `user_id` | destructive |
| `tailscale.suspend_user` | `user_id` | destructive |
| `tailscale.restore_user` | `user_id` | destructive |
| `tailscale.delete_user` | `user_id` | destructive; permanent |
| `tailscale.list_user_invites` | — | drops `inviteUrl` |
| `tailscale.create_user_invites` | `invites` | destructive; returns invite links; `owner` role rejected |
| `tailscale.get_user_invite` | `user_invite_id` | drops `inviteUrl` |
| `tailscale.delete_user_invite` | `user_invite_id` | destructive |
| `tailscale.resend_user_invite` | `user_invite_id` | destructive; sends email |
| `tailscale.list_device_invites` | `device_id` | drops `inviteUrl` |
| `tailscale.create_device_invites` | `device_id`, `invites` | destructive; returns invite links |
| `tailscale.get_device_invite` | `device_invite_id` | drops `inviteUrl` |
| `tailscale.delete_device_invite` | `device_invite_id` | destructive |
| `tailscale.resend_device_invite` | `device_invite_id` | destructive; sends email |
| `tailscale.accept_device_invite` | `invite` | destructive |
| `tailscale.get_split_dns` | — | |
| `tailscale.update_split_dns` | `splitDNS` | destructive; PATCH semantics |
| `tailscale.set_split_dns` | `splitDNS` | destructive; replaces all domains |
| `tailscale.get_dns_configuration` | — | |
| `tailscale.set_dns_configuration` | one of `nameservers`, `splitDNS`, `searchPaths`, `preferences` | destructive; full replace |
| `tailscale.create_oauth_client` | `scopes` | destructive; drops client secret `key` |
| `tailscale.create_federated_identity` | `scopes`, `issuer`, `subject` | destructive |
| `tailscale.update_key` | `key_id`, `keyType`, `scopes` | destructive; scrubs `key` |
| `tailscale.run_acl_tests` | `tests` | read-only; runs tests on current policy |
| `tailscale.preview_acl_rules` | `policy`, `type`, `previewFor` | read-only |
| `tailscale.get_tailnet_settings` | — | |
| `tailscale.update_tailnet_settings` | at least one setting | destructive; PATCH semantics |
| `tailscale.get_contacts` | — | |
| `tailscale.update_contact` | `contact_type`, `email` | destructive; triggers verification email |
| `tailscale.resend_contact_verification` | `contact_type` | destructive; sends email |
| `tailscale.list_webhooks` | — | drops `secret` |
| `tailscale.get_webhook` | `endpoint_id` | drops `secret` |
| `tailscale.create_webhook` | `endpointUrl`, `subscriptions` | destructive; drops `secret` |
| `tailscale.update_webhook` | `endpoint_id`, `subscriptions` | destructive; drops `secret` |
| `tailscale.delete_webhook` | `endpoint_id` | destructive |
| `tailscale.test_webhook` | `endpoint_id` | destructive; sends an event |
| `tailscale.rotate_webhook_secret` | `endpoint_id` | destructive; drops new `secret` |
| `tailscale.list_posture_integrations` | — | drops `clientSecret` |
| `tailscale.get_posture_integration` | `integration_id` | drops `clientSecret` |
| `tailscale.create_posture_integration` | `provider` | destructive; drops `clientSecret` |
| `tailscale.update_posture_integration` | `integration_id` | destructive; drops `clientSecret` |
| `tailscale.delete_posture_integration` | `integration_id` | destructive |
| `tailscale.list_services` | — | |
| `tailscale.get_service` | `service_name` | name is URL-encoded (`svc%3Aweb`) |
| `tailscale.upsert_service` | `service_name` | destructive; PUT create-or-replace |
| `tailscale.delete_service` | `service_name` | destructive |
| `tailscale.list_service_hosts` | `service_name` | |
| `tailscale.get_service_device_approval` | `service_name`, `device_id` | |
| `tailscale.set_service_device_approval` | `service_name`, `device_id`, `approved` | destructive |
| `tailscale.list_configuration_audit_logs` | `start`, `end` | array filters as repeated query keys |
| `tailscale.list_network_flow_logs` | `start`, `end` | |
| `tailscale.get_log_streaming_status` | `log_type` | |
| `tailscale.get_log_streaming_configuration` | `log_type` | drops destination secrets |
| `tailscale.set_log_streaming_configuration` | `log_type`, `destinationType` | destructive |
| `tailscale.disable_log_streaming` | `log_type` | destructive |
| `tailscale.create_aws_external_id` | — | destructive |
| `tailscale.validate_aws_trust_policy` | `external_id`, `roleArn` | read-only check |
| `tailscale.list_oauth_apps` | — | drops `clientSecret` |
| `tailscale.get_oauth_app` | `app_id` | drops `clientSecret` |
| `tailscale.create_oauth_app` | `name`, `redirectURIs`, `scopes` | destructive; returns one-time `clientSecret` |
| `tailscale.update_oauth_app` | `app_id`, `name`, `redirectURIs`, `scopes` | destructive; drops `clientSecret` |
| `tailscale.delete_oauth_app` | `app_id` | destructive |
| `tailscale.list_organization_tailnets` | — | cursor pagination |
| `tailscale.create_organization_tailnet` | `displayName` | destructive; drops `oauthClient.secret` |

## Response scrubbing

Per [`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md):

- **`get_key`** — defensively `scrub.drop(..., ["key"])`. Tailscale's
  metadata endpoint shouldn't return the secret, but if a future API version
  ever does, a narrow `tailscale.get_key` capability must not become a
  credential-extraction primitive.
- **`create_auth_key`** — surface the `key` secret to the caller. The spec
  is explicit that this is intentional and the audit log handles redaction.
- **API credentials and signing keys are dropped even when freshly minted.**
  `create_oauth_client` drops `key` (a long-lived API credential whose scopes
  the caller picks, up to `all`), `create_organization_tailnet` drops
  `oauthClient.secret`, and `create_webhook` / `rotate_webhook_secret` drop
  `secret` (it would let an agent forge signed events). Operators who need
  these values create them in the admin console.
- **Minted, shown-once material that is surfaced:** `create_auth_key` (`key`,
  device join only), `create_oauth_app` (`clientSecret`, useless without a
  user completing the authorization flow), and the `inviteUrl` links from
  `create_user_invites` / `create_device_invites`.
- **Echoed secrets are dropped** everywhere else:
  - webhooks list/get/update: `secret` (signing key)
  - posture integrations list/get/create/update: `clientSecret` (third-party
    provider credential the caller supplied)
  - OAuth apps list/get/update: `clientSecret`
  - `get_log_streaming_configuration`: `token`, `s3SecretAccessKey`,
    `gcsCredentials`
  - `list_keys` (per item) and `update_key`: `key`
  - user and device invite list/get: `inviteUrl` (bearer join/share links)
- All other endpoints return device/user/policy metadata that is the
  product, not credential material.

## Validation checklist

- [x] No `$param:` references to runtime-only fields.
- [x] Destructive ops require `confirm` with explicit `enum: [true, false]`.
- [x] `device_id` / `key_id` enums sourced from list capabilities.
- [x] One-time auth-key secret is surfaced (spec explicitly requires).
- [x] `update_acl` accepts caller-supplied etag for optimistic locking.
- [x] `pytest -x` clean.

## Known follow-ups

1. **OAuth client credentials** (v2) — long-lived, scope-narrowed tokens
   issued in the admin console. Would replace the 90-day PAT churn.
2. **`DELETE /tailnet/{tailnet}`** is not exposed: it only works for API-only
   tailnets with a token exchanged from that tailnet's OAuth client, and it
   irreversibly deletes the whole tailnet.
