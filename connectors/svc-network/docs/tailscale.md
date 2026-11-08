# Tailscale Connector Spec

**Provider ID:** `tailscale`
**Category:** `CategoryDevTools`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** 5 / 5 / 5 = 15 (network, ranked.md L76)
**Status:** Spec draft — 2026-05-29

## Summary

Inspect and manage a Tailscale tailnet: list devices, expire/delete devices, manage ACL (tailnet policy), mint and revoke auth keys, query DNS settings, list/create/revoke API keys, and inspect device routes. All capabilities target the v2 REST API at `https://api.tailscale.com/api/v2/`. Auth is an API token (`tskey-api-…`) sent as bearer or via HTTP Basic with the token as username; this spec uses Bearer. The tailnet name (e.g. `acme.com` or the auto-generated `tail1234.ts.net`) is part of the URL path.

## Provider config

```go
"tailscale": {
    ID:          "tailscale",
    DisplayName: "Tailscale",
    Description: "Manage Tailscale devices, ACL policy, auth keys, and DNS for a tailnet",
    Category:    CategoryDevTools,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:        "api_key",
            Label:       "API access token",
            HelpText:    "Generate at login.tailscale.com → Settings → Keys → Generate access token. Tokens are scoped to one tailnet and expire after 90 days (max). OAuth client credentials also work; use that flow if you need long-lived auth.",
            DocURL:      "https://tailscale.com/kb/1101/api",
            Secret:      true,
            FormatRegex: `^tskey-api-[A-Za-z0-9-]+$`,
        },
        {
            Name:     "tailnet_name",
            Label:    "Tailnet name",
            HelpText: "Your tailnet's name as shown in the admin console — typically your org domain (e.g. acme.com) or the auto-generated tail-scale name (e.g. tail1234.ts.net). Use the literal '-' to mean 'the tailnet of the authenticated user'.",
            DocURL:   "https://tailscale.com/kb/1217/tailnet-name",
        },
    },
},
```

## Auth setup (operator notes)

1. Sign in at login.tailscale.com → **Settings** → **Keys** → **Generate access token**.
2. Pick a description and TTL (max 90 days). The token (`tskey-api-…`) is shown once.
3. Find your tailnet name on the same Settings page near the top; copy it. The literal `-` is a shortcut meaning "tailnet of the calling user".
4. Adapter sends `Authorization: Bearer <api_key>`. Tailnet name is URL-encoded into the path.
5. OAuth client credentials are a stronger option (long-lived, scoped) — defer to v2 of this connector.

## Capabilities

URL convention: `{tailnet}` is the configured `tailnet_name` from credentials (the operator does not pass it per call). `device_id` is the numeric Tailscale device ID (called `nodeId` in newer responses) — long base64 strings. The adapter normalizes the legacy numeric ID and the new `nodeId` string into a single `device_id` parameter; both are accepted by the API.

### `tailscale.list_devices`
- **Description:** List devices in the tailnet.
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/devices?fields=all`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "fields": {"type": "string", "enum": ["default", "all"], "default": "all"},
      "filters": {"type": "object", "description": "Server-side <field>=<value> filters on top-level device fields. Values are strings, booleans, numbers or string lists."}
    }
  }
  ```
- **Filters:** each `filters` entry becomes a `<field>=<value>` query param (e.g. `isEphemeral=true`, `tags=tag:prod`). Field names must be alphanumeric and cannot be `fields`. A list value is sent as repeated keys, and Tailscale ANDs them: `{"tags": ["tag:prod", "tag:subnetrouter"]}` returns devices that carry both tags.
- **Returns:** `{ "devices": [{"id": "...", "nodeId": "...", "name": "host.tail1234.ts.net", "hostname": "host", "user": "...", "os": "linux", "addresses": ["100.x.y.z"], "advertisedRoutes": [...], "enabledRoutes": [...], "tags": ["tag:server"], "authorized": bool, "expires": "...", "lastSeen": "..."}] }`.

### `tailscale.get_device`
- **Description:** Fetch one device.
- **HTTP:** `GET https://api.tailscale.com/api/v2/device/{device_id}?fields=all`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "tailscale.list_devices",
        "x-enum-value-path": "$.devices[*].id",
        "x-enum-label-path": "$.devices[*].name"
      },
      "fields": {"type": "string", "enum": ["default", "all"], "default": "all"}
    }
  }
  ```
- **Returns:** Single device object.

### `tailscale.delete_device`
- **Description:** Permanently delete a device from the tailnet.
- **HTTP:** `DELETE https://api.tailscale.com/api/v2/device/{device_id}`
- **Parameter schema:** Same `device_id` enum + `confirm: boolean const true`.
- **Returns:** `{ "ok": true }`.

### `tailscale.expire_device_key`
- **Description:** Force the device's node key to expire (user must re-auth).
- **HTTP:** `POST https://api.tailscale.com/api/v2/device/{device_id}/expire`
- **Parameter schema:** Same `device_id` enum.
- **Returns:** `{ "ok": true }`.

### `tailscale.authorize_device`
- **Description:** Approve a device (required only on tailnets with device approval enabled).
- **HTTP:** `POST https://api.tailscale.com/api/v2/device/{device_id}/authorized` body `{"authorized": true}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id", "authorized"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "tailscale.list_devices",
        "x-enum-value-path": "$.devices[*].id",
        "x-enum-label-path": "$.devices[*].name"
      },
      "authorized": {"type": "boolean"}
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

### `tailscale.set_device_tags`
- **Description:** Replace the device's ACL tags.
- **HTTP:** `POST https://api.tailscale.com/api/v2/device/{device_id}/tags` body `{"tags": ["tag:foo", ...]}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id", "tags"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "tailscale.list_devices",
        "x-enum-value-path": "$.devices[*].id",
        "x-enum-label-path": "$.devices[*].name"
      },
      "tags": {"type": "array", "items": {"type": "string", "pattern": "^tag:[a-z][a-z0-9-]*$"}}
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

### `tailscale.set_device_name`
- **Description:** Rename a device.
- **HTTP:** `POST https://api.tailscale.com/api/v2/device/{device_id}/name` body `{"name": "new-name"}`
- **Parameter schema:** `device_id` (enum) + `name: string`.
- **Returns:** `{ "ok": true }`.

### `tailscale.get_device_routes`
- **Description:** Inspect the subnet routes a device advertises and which are enabled.
- **HTTP:** `GET https://api.tailscale.com/api/v2/device/{device_id}/routes`
- **Parameter schema:** `device_id` enum.
- **Returns:** `{ "advertisedRoutes": ["10.0.0.0/24"], "enabledRoutes": ["10.0.0.0/24"] }`.

### `tailscale.set_device_routes`
- **Description:** Approve which advertised routes are actually enabled.
- **HTTP:** `POST https://api.tailscale.com/api/v2/device/{device_id}/routes` body `{"routes": ["..."]}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["device_id", "routes"],
    "properties": {
      "device_id": {
        "type": "string",
        "x-enum-from": "tailscale.list_devices",
        "x-enum-value-path": "$.devices[*].id",
        "x-enum-label-path": "$.devices[*].name"
      },
      "routes": {"type": "array", "items": {"type": "string", "description": "CIDR"}}
    }
  }
  ```
- **Returns:** `{ "advertisedRoutes": ["..."], "enabledRoutes": ["..."] }`.

### `tailscale.get_acl`
- **Description:** Fetch the tailnet's ACL/policy (HuJSON or JSON).
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/acl` with `Accept: application/hujson` (or `application/json`)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "format": {"type": "string", "enum": ["json", "hujson"], "default": "json"},
      "details": {"type": "boolean", "default": false}
    }
  }
  ```
- **Returns:** Policy document. The response includes `ETag` header — adapter exposes it as `etag` so callers can do optimistic-locking updates.
- **`details=true`:** sends `?details=true` without an `Accept` header. Tailscale returns `{acl: <base64 HuJSON>, warnings, errors}`; the adapter decodes `acl` and returns `{policy: "<hujson text>", etag, format: "hujson", warnings: [...], errors: [...]}`. `format` is ignored.

### `tailscale.update_acl`
- **Description:** Replace the tailnet ACL (optimistic-locked via `etag`).
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/acl` with `If-Match: "<etag>"` and `Content-Type: application/hujson` (or `application/json`)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["policy"],
    "properties": {
      "policy": {"type": "string", "description": "HuJSON or JSON policy body."},
      "format": {"type": "string", "enum": ["json", "hujson"], "default": "hujson"},
      "etag": {"type": "string", "description": "If-Match header for safe concurrent updates."}
    }
  }
  ```
- **Returns:** `{ "ok": true, "etag": "..." }`.

### `tailscale.validate_acl`
- **Description:** Lint a policy document without applying it.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/acl/validate`
- **Parameter schema:** Same as `update_acl` minus `etag`.
- **Returns:** `{ "ok": true }` or `{ "ok": false, "errors": ["..."] }`.

### `tailscale.list_keys`
- **Description:** List API and auth keys created in this tailnet.
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/keys`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "keys": [{"id": "...", "description": "...", "created": "...", "expires": "...", "revoked": "...", "capabilities": {...}}] }`.

### `tailscale.get_key`
- **Description:** Fetch a key's metadata (does NOT return the secret).
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/keys/{key_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["key_id"],
    "properties": {
      "key_id": {
        "type": "string",
        "x-enum-from": "tailscale.list_keys",
        "x-enum-value-path": "$.keys[*].id",
        "x-enum-label-path": "$.keys[*].description"
      }
    }
  }
  ```
- **Returns:** Single key metadata.

### `tailscale.create_auth_key`
- **Description:** Mint an auth key (used when joining a device to the tailnet headlessly).
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/keys` body `{"capabilities": {"devices": {"create": {"reusable": bool, "ephemeral": bool, "preauthorized": bool, "tags": ["tag:..."]}}}, "expirySeconds": N, "description": "..."}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "description": {"type": "string"},
      "reusable": {"type": "boolean", "default": false},
      "ephemeral": {"type": "boolean", "default": false},
      "preauthorized": {"type": "boolean", "default": false},
      "tags": {"type": "array", "items": {"type": "string", "pattern": "^tag:[a-z][a-z0-9-]*$"}},
      "expirySeconds": {"type": "integer", "minimum": 60, "maximum": 7776000, "default": 7776000, "description": "1 minute to 90 days."}
    }
  }
  ```
- **Returns:** `{ "id": "...", "key": "tskey-auth-...", "expires": "...", "capabilities": {...} }`. **The `key` field is shown once.** Adapter must surface it; the backend's audit log redacts it.

### `tailscale.revoke_key`
- **Description:** Revoke an API or auth key by ID.
- **HTTP:** `DELETE https://api.tailscale.com/api/v2/tailnet/{tailnet}/keys/{key_id}`
- **Parameter schema:** Same `key_id` enum as `get_key`.
- **Returns:** `{ "ok": true }`.

### `tailscale.list_users`
- **Description:** List tailnet users.
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/users`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "type": {"type": "string", "enum": ["member", "shared", "all"], "default": "member"},
      "role": {"type": "string", "enum": ["owner", "admin", "it-admin", "network-admin", "billing-admin", "member", "auditor", "all"], "default": "all"}
    }
  }
  ```
- **Returns:** `{ "users": [{"id": "...", "loginName": "...", "displayName": "...", "type": "...", "role": "...", "status": "...", "tailnetId": "..."}] }`.

### `tailscale.get_dns_settings`
- **Description:** Fetch DNS configuration for the tailnet (nameservers, search paths, MagicDNS).
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/dns/nameservers` and `…/dns/preferences` and `…/dns/searchpaths`. Adapter merges all three into one result.
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "nameservers": [...], "magicDNS": bool, "searchPaths": [...] }`.

### `tailscale.set_dns_nameservers`
- **Description:** Replace global DNS nameservers.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/dns/nameservers` body `{"dns": ["1.1.1.1"]}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["dns"],
    "properties": {
      "dns": {"type": "array", "items": {"type": "string", "description": "IPv4 or IPv6 address."}}
    }
  }
  ```
- **Returns:** `{ "ok": true }`.

### `tailscale.set_dns_preferences`
- **Description:** Toggle MagicDNS.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/dns/preferences` body `{"magicDNS": bool}`
- **Parameter schema:** `{ "type": "object", "required": ["magicDNS"], "properties": {"magicDNS": {"type": "boolean"}} }`
- **Returns:** `{ "ok": true }`.

### `tailscale.set_dns_search_paths`
- **Description:** Replace DNS search domains.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/dns/searchpaths` body `{"searchPaths": ["..."]}`
- **Parameter schema:** `{ "type": "object", "required": ["searchPaths"], "properties": {"searchPaths": {"type": "array", "items": {"type": "string", "format": "hostname"}}} }`
- **Returns:** `{ "ok": true }`.

### `tailscale.set_device_key_expiry`
- **Description:** Disable or re-enable node key expiry for a device.
- **HTTP:** `POST https://api.tailscale.com/api/v2/device/{device_id}/key` body `{"keyExpiryDisabled": bool}`
- **Parameter schema:** `device_id` enum + `keyExpiryDisabled: boolean` (both required).
- **Returns:** `{ "ok": true }`.

### `tailscale.set_device_ip`
- **Description:** Replace a device's Tailscale IPv4 address. Existing connections to the device break.
- **HTTP:** `POST https://api.tailscale.com/api/v2/device/{device_id}/ip` body `{"ipv4": "100.x.y.z"}`
- **Parameter schema:** `device_id` enum + `ipv4: string` (both required).
- **Returns:** `{ "ok": true }`.

### `tailscale.get_device_posture_attributes`
- **Description:** Fetch all posture attributes for a device.
- **HTTP:** `GET https://api.tailscale.com/api/v2/device/{device_id}/attributes`
- **Parameter schema:** `device_id` enum.
- **Returns:** `{ "attributes": {"custom:x": "..."}, "expiries": {"custom:x": "..."} }`.

### `tailscale.set_device_posture_attribute`
- **Description:** Create or update one custom posture attribute on a device.
- **HTTP:** `POST https://api.tailscale.com/api/v2/device/{device_id}/attributes/{attribute_key}` body `{"value": ..., "expiry": "...", "comment": "..."}`
- **Parameter schema:** `device_id` enum, `attribute_key` (`^custom:`), `value` (string/number/boolean) required; optional `expiry` (RFC 3339), `comment`.
- **Returns:** The device's attributes after the write, same shape as `get_device_posture_attributes`.

### `tailscale.delete_device_posture_attribute`
- **Description:** Remove one custom posture attribute from a device.
- **HTTP:** `DELETE https://api.tailscale.com/api/v2/device/{device_id}/attributes/{attribute_key}`
- **Parameter schema:** `device_id` enum + `attribute_key` (`^custom:`).
- **Returns:** `{ "ok": true }`.

### `tailscale.batch_update_device_posture_attributes`
- **Description:** Set or clear custom posture attributes across many devices in one JSON Merge Patch.
- **HTTP:** `PATCH https://api.tailscale.com/api/v2/tailnet/{tailnet}/device-attributes` body `{"nodes": {"<deviceId>": {"custom:x": {"value": ..., "expiry": "..."} | null}}, "comment": "..."}`
- **Parameter schema:** `nodes` object (required), `comment` optional. Adapter rejects keys outside `custom:`.
- **Returns:** `{ "ok": true }`.

### `tailscale.get_user`
- **Description:** Fetch one tailnet user.
- **HTTP:** `GET https://api.tailscale.com/api/v2/users/{user_id}`
- **Parameter schema:** `user_id` (enum from `tailscale.list_users`, `$.users[*].id`).
- **Returns:** `{ "user": {"id": "...", "loginName": "...", "role": "...", "status": "...", ...} }`.

### `tailscale.update_user_role`
- **Description:** Change a user's role. A token cannot change its own user's role.
- **HTTP:** `POST https://api.tailscale.com/api/v2/users/{user_id}/role` body `{"role": "..."}`
- **Parameter schema:** `user_id` enum + `role` (`owner`, `member`, `admin`, `it-admin`, `network-admin`, `billing-admin`, `auditor`).
- **Returns:** `{ "ok": true }`.

### `tailscale.approve_user` / `tailscale.suspend_user` / `tailscale.restore_user` / `tailscale.delete_user`
- **Description:** User lifecycle actions. Approve is a no-op when user approval is off. Delete is permanent.
- **HTTP:** `POST https://api.tailscale.com/api/v2/users/{user_id}/{approve|suspend|restore|delete}`
- **Parameter schema:** `user_id` enum.
- **Returns:** `{ "ok": true }`.

### `tailscale.list_user_invites`
- **Description:** List open user invites to the tailnet.
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/user-invites`
- **Parameter schema:** `{}`
- **Returns:** `{ "invites": [{"id": "...", "role": "...", "email": "...", "inviterId": ..., "lastEmailSentAt": "..."}] }`. `inviteUrl` is dropped: it is a bearer join link and only `create_user_invites` returns it.

### `tailscale.create_user_invites`
- **Description:** Create user invites, optionally emailing them. Only works with user-owned tokens (API access tokens are).
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/user-invites` body `[{"role": "member", "email": "..."}]`
- **Parameter schema:** `invites` array of `{role?, email?}` (required). `role` is one of `member` (default), `admin`, `it-admin`, `network-admin`, `billing-admin`, `auditor`. Tailscale does not allow inviting an `owner`, so the adapter rejects it.
- **Returns:** `{ "invites": [...] }` including each `inviteUrl`.

### `tailscale.get_user_invite` / `tailscale.delete_user_invite` / `tailscale.resend_user_invite`
- **HTTP:** `GET|DELETE https://api.tailscale.com/api/v2/user-invites/{user_invite_id}`, `POST …/user-invites/{user_invite_id}/resend`
- **Parameter schema:** `user_invite_id` (enum from `tailscale.list_user_invites`).
- **Returns:** `{ "invite": {...} }` (without `inviteUrl`) or `{ "ok": true }`. Resend is rate limited to once a minute and needs an invite created with an email.

### `tailscale.list_device_invites` / `tailscale.create_device_invites`
- **Description:** List or create invites that share a device with users outside the tailnet.
- **HTTP:** `GET|POST https://api.tailscale.com/api/v2/device/{device_id}/device-invites`; create body `[{"multiUse": bool, "allowExitNode": bool, "email": "..."}]`
- **Parameter schema:** `device_id` enum; create also takes `invites` array.
- **Returns:** `{ "invites": [...] }`. List drops `inviteUrl`; create returns it.

### `tailscale.get_device_invite` / `tailscale.delete_device_invite` / `tailscale.resend_device_invite`
- **HTTP:** `GET|DELETE https://api.tailscale.com/api/v2/device-invites/{device_invite_id}`, `POST …/device-invites/{device_invite_id}/resend`
- **Parameter schema:** `device_invite_id` (string from `tailscale.list_device_invites`; no enum because the list is per device).
- **Returns:** `{ "invite": {...} }` (without `inviteUrl`) or `{ "ok": true }`.

### `tailscale.accept_device_invite`
- **Description:** Accept a device share invite as the token's user.
- **HTTP:** `POST https://api.tailscale.com/api/v2/device-invites/-/accept` body `{"invite": "<url or code>"}`
- **Parameter schema:** `invite` (required).
- **Returns:** `{ "device": {...}, "sharer": {...}, "acceptedBy": {...} }`.

### `tailscale.get_split_dns` / `tailscale.update_split_dns` / `tailscale.set_split_dns`
- **Description:** Read, partially update (PATCH, only listed domains change) or replace (PUT) split DNS.
- **HTTP:** `GET|PATCH|PUT https://api.tailscale.com/api/v2/tailnet/{tailnet}/dns/split-dns` body `{"corp.example": ["10.0.0.53"], "old.example": null}`
- **Parameter schema:** writes take `splitDNS` (object of domain to array of IPs or `null`).
- **Returns:** `{ "splitDNS": {...} }` with the resulting map.

### `tailscale.get_dns_configuration`
- **Description:** Full DNS configuration in one call.
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/dns/configuration`
- **Returns:** `{ "nameservers": [{"address", "useWithExitNode"}], "splitDNS": {...}, "searchPaths": [...], "preferences": {"overrideLocalDNS", "magicDNS"} }`.

### `tailscale.set_dns_configuration`
- **Description:** Replace the full DNS configuration. Sections left out are reset by Tailscale.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/dns/configuration`
- **Parameter schema:** any of `nameservers`, `splitDNS`, `searchPaths`, `preferences` (at least one).
- **Returns:** The stored configuration.

### `tailscale.list_keys` (optional `all`)
- `all: boolean` (default false) sends `?all=true` so admins see keys owned by every user.
- Each key object has `key` dropped, matching `get_key`.

### `tailscale.create_oauth_client`
- **Description:** Create an OAuth client trust credential.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/keys` body `{"keyType": "client", "scopes": [...], "tags": [...], "description": "..."}`
- **Parameter schema:** `scopes` (required), `tags`, `description`.
- **Returns:** Key object with `key` dropped. The client secret is a long-lived API credential with caller-chosen scopes (up to `all`), so returning it would let an agent call Tailscale outside the gateway.

### `tailscale.create_federated_identity`
- **Description:** Create a workload identity federation credential.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/keys` body `{"keyType": "federated", "scopes": [...], "issuer": "https://...", "subject": "...", "audience": "...", "customClaimRules": {...}}`
- **Parameter schema:** `scopes`, `issuer`, `subject` required; `tags`, `description`, `audience`, `customClaimRules` optional.
- **Returns:** Key object.

### `tailscale.update_key`
- **Description:** Replace the configuration of an OAuth client or federated identity.
- **HTTP:** `PUT https://api.tailscale.com/api/v2/tailnet/{tailnet}/keys/{key_id}`
- **Parameter schema:** `key_id` enum, `keyType` (`client` or `federated`), `scopes` required; other fields as in the create calls.
- **Returns:** Key object with any `key` field dropped.

### `tailscale.run_acl_tests`
- **Description:** Run ACL test cases against the current policy. Does not modify the policy.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/acl/validate` with a JSON array body of tests.
- **Parameter schema:** `tests` array of `{src, accept?, deny?, proto?, srcPostureAttrs?}` (required).
- **Returns:** `{ "ok": true, "errors": [], "results": [] }` or `{ "ok": false, "errors": ["..."], "results": [{"user": "...", "errors": [...]}] }`.

### `tailscale.preview_acl_rules`
- **Description:** Show which rules in a draft policy apply to a user or IP:port.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/acl/preview?type={user|ipport}&previewFor=...` with the policy as body.
- **Parameter schema:** `policy`, `type`, `previewFor` required; `format` (`hujson` default).
- **Returns:** `{ "matches": [{"users": [...], "ports": [...], "lineNumber": N}], "type": "...", "previewFor": "..." }`.

### `tailscale.get_tailnet_settings`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/settings`
- **Returns:** `{ "settings": {"devicesApprovalOn": bool, "devicesKeyDurationDays": N, "usersApprovalOn": bool, "httpsEnabled": bool, ...} }`.

### `tailscale.update_tailnet_settings`
- **Description:** Change tailnet settings. Only passed fields are sent.
- **HTTP:** `PATCH https://api.tailscale.com/api/v2/tailnet/{tailnet}/settings`
- **Parameter schema:** any of `aclsExternallyManagedOn`, `aclsExternalLink`, `adminConsoleSessionTimeoutMinutes`, `devicesApprovalOn`, `devicesAutoUpdatesOn`, `devicesKeyDurationDays`, `usersApprovalOn`, `usersRoleAllowedToJoinExternalTailnets`, `networkFlowLoggingOn`, `routeSelection`, `postureIdentityCollectionOn`, `httpsEnabled` (at least one).
- **Returns:** `{ "settings": {...} }`.

### `tailscale.get_contacts` / `tailscale.update_contact` / `tailscale.resend_contact_verification`
- **Description:** Read and change the tailnet's account, support and security contacts.
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/contacts`, `PATCH …/contacts/{contact_type}` body `{"email": "..."}`, `POST …/contacts/{contact_type}/resend-verification-email`
- **Parameter schema:** writes take `contact_type` (`account`, `support`, `security`); update also takes `email`.
- **Returns:** `{ "contacts": {"account": {"email", "fallbackEmail", "needsVerification"}, ...} }` or `{ "ok": true }`.

### `tailscale.list_webhooks` / `tailscale.get_webhook`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/webhooks`, `GET …/webhooks/{endpoint_id}`
- **Parameter schema:** get takes `endpoint_id` (enum from `tailscale.list_webhooks`, `$.webhooks[*].endpointId`).
- **Returns:** `{ "webhooks": [...] }` / `{ "webhook": {...} }`. The signing `secret` is dropped.

### `tailscale.create_webhook`
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/webhooks` body `{"endpointUrl": "...", "providerType": "slack", "subscriptions": ["nodeCreated", ...]}`
- **Parameter schema:** `endpointUrl`, `subscriptions` required; `providerType` optional.
- **Returns:** `{ "webhook": {...} }` with the signing `secret` dropped. With it an agent could forge signed events to the receiver.

### `tailscale.update_webhook`
- **HTTP:** `PATCH https://api.tailscale.com/api/v2/webhooks/{endpoint_id}` body `{"subscriptions": [...]}`
- **Returns:** `{ "webhook": {...} }` without `secret`.

### `tailscale.delete_webhook` / `tailscale.test_webhook`
- **HTTP:** `DELETE https://api.tailscale.com/api/v2/webhooks/{endpoint_id}`, `POST …/webhooks/{endpoint_id}/test`
- **Returns:** `{ "ok": true }`.

### `tailscale.rotate_webhook_secret`
- **HTTP:** `POST https://api.tailscale.com/api/v2/webhooks/{endpoint_id}/rotate`
- **Returns:** `{ "webhook": {...} }` with the new `secret` dropped.

### `tailscale.list_posture_integrations` / `tailscale.get_posture_integration`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/posture/integrations`, `GET …/posture/integrations/{integration_id}`
- **Returns:** `{ "integrations": [...] }` / `{ "integration": {"id", "provider", "cloudId", "clientId", "tenantId", "configUpdated", "status": {...}} }`. `clientSecret` is dropped.

### `tailscale.create_posture_integration` / `tailscale.update_posture_integration`
- **Description:** Connect or reconfigure a posture provider (`falcon`, `intune`, `jamfpro`, `kandji`, `kolide`, `sentinelone`).
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/posture/integrations`, `PATCH …/posture/integrations/{integration_id}`
- **Parameter schema:** `provider` (required on create), `cloudId`, `clientId`, `tenantId`, `clientSecret`; update also takes `integration_id`.
- **Returns:** `{ "integration": {...} }` with `clientSecret` dropped.

### `tailscale.delete_posture_integration`
- **HTTP:** `DELETE https://api.tailscale.com/api/v2/posture/integrations/{integration_id}`
- **Returns:** `{ "ok": true }`.

### `tailscale.list_services` / `tailscale.get_service`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/services`, `GET …/services/{service_name}`
- **Parameter schema:** get takes `service_name` (enum from `tailscale.list_services`, `$.services[*].name`, e.g. `svc:web`).
- **Returns:** `{ "services": [...] }` (from upstream `vipServices`) / `{ "service": {"name", "displayName", "addrs", "comment", "ports", "tags"} }`.

### `tailscale.upsert_service`
- **Description:** Create a Service, or replace an existing one. Pass `name` to rename.
- **HTTP:** `PUT https://api.tailscale.com/api/v2/tailnet/{tailnet}/services/{service_name}`
- **Parameter schema:** `service_name` required; `name` (defaults to `service_name`), `displayName`, `addrs`, `comment`, `ports`, `tags`.
- **Returns:** `{ "service": {...} }`.

### `tailscale.delete_service`
- **HTTP:** `DELETE https://api.tailscale.com/api/v2/tailnet/{tailnet}/services/{service_name}`
- **Returns:** `{ "ok": true }`.

### `tailscale.list_service_hosts`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/services/{service_name}/devices`
- **Returns:** `{ "hosts": [{"stableNodeID", "approvalLevel", "configured"}] }`.

### `tailscale.get_service_device_approval` / `tailscale.set_service_device_approval`
- **HTTP:** `GET|POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/services/{service_name}/device/{device_id}/approved`; set body `{"approved": bool}`
- **Parameter schema:** `service_name`, `device_id`; set also takes `approved`.
- **Returns:** `{ "approved": bool, "autoApproved": bool }`.

### `tailscale.list_configuration_audit_logs`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/logging/configuration?start=...&end=...&actor=...&target=...&event=...`
- **Parameter schema:** `start`, `end` (RFC 3339) required; `actor`, `target`, `event` arrays optional (sent as repeated query keys).
- **Returns:** `{ "logs": [...] }`, oldest first.

### `tailscale.list_network_flow_logs`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/logging/network?start=...&end=...`
- **Returns:** `{ "logs": [...] }`. Needs network flow logging enabled (see `update_tailnet_settings.networkFlowLoggingOn`).

### `tailscale.get_log_streaming_status` / `tailscale.get_log_streaming_configuration`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/logging/{log_type}/stream/status`, `GET …/logging/{log_type}/stream`
- **Parameter schema:** `log_type` (`configuration` or `network`), validated before it is put in the path.
- **Returns:** `{ "status": {...} }` / `{ "configuration": {...} }`. The configuration drops `token`, `s3SecretAccessKey` and `gcsCredentials`.

### `tailscale.set_log_streaming_configuration` / `tailscale.disable_log_streaming`
- **HTTP:** `PUT|DELETE https://api.tailscale.com/api/v2/tailnet/{tailnet}/logging/{log_type}/stream`
- **Parameter schema:** set takes `log_type`, `destinationType` (required) and the destination fields (`url`, `user`, `token`, `uploadPeriodMinutes` (0 to 1440), `compressionFormat`, `s3*`, `gcs*`).
- **Returns:** `{ "ok": true }`.

### `tailscale.create_aws_external_id` / `tailscale.validate_aws_trust_policy`
- **Description:** Set up S3 role-based log streaming: get an external id, then check the IAM role's trust policy.
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/aws-external-id` body `{"reusable": bool}`; `POST …/aws-external-id/{external_id}/validate-aws-trust-policy` body `{"roleArn": "..."}`
- **Returns:** `{ "externalId": "...", "tailscaleAwsAccountId": "..." }` / `{ "ok": true }`.

### `tailscale.list_oauth_apps` / `tailscale.get_oauth_app`
- **HTTP:** `GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/oauth-apps`, `GET …/oauth-apps/{app_id}`
- **Returns:** `{ "oauthApps": [...] }` / `{ "oauthApp": {"id", "name", "description", "redirectURIs", "scopes", "allowedNodeAttributes", "created", "updated"} }`. `clientSecret` is dropped.

### `tailscale.create_oauth_app`
- **HTTP:** `POST https://api.tailscale.com/api/v2/tailnet/{tailnet}/oauth-apps`
- **Parameter schema:** `name`, `redirectURIs`, `scopes` required; `description`, `allowedNodeAttributes` optional.
- **Returns:** `{ "oauthApp": {...} }` including the one-time `clientSecret`.

### `tailscale.update_oauth_app`
- **HTTP:** `PUT https://api.tailscale.com/api/v2/tailnet/{tailnet}/oauth-apps/{app_id}` (full replace; secret unchanged)
- **Parameter schema:** `app_id`, `name`, `redirectURIs`, `scopes` required.
- **Returns:** `{ "oauthApp": {...} }` without `clientSecret`.

### `tailscale.delete_oauth_app`
- **HTTP:** `DELETE https://api.tailscale.com/api/v2/tailnet/{tailnet}/oauth-apps/{app_id}`
- **Returns:** `{ "ok": true }`.

### `tailscale.list_organization_tailnets`
- **HTTP:** `GET https://api.tailscale.com/api/v2/organizations/{organization}/tailnets?limit=&cursor=`
- **Parameter schema:** `organization` (default `-`), `limit` (1 to 100), `cursor`.
- **Returns:** `{ "tailnets": [{"id", "displayName", "orgId", "createdAt"}], "cursor": "..." | null, "totalCount": N }`. Pass `cursor` back to get the next page; `null` means last page.

### `tailscale.create_organization_tailnet`
- **Description:** Create an API-only tailnet (no human users). Plans allow 10 tailnets including the original.
- **HTTP:** `POST https://api.tailscale.com/api/v2/organizations/{organization}/tailnets` body `{"displayName": "..."}`
- **Returns:** `{ "id", "displayName", "orgId", "dnsName", "createdAt", "oauthClient": {"id", "secret"}, "alreadyExists" }`. `oauthClient.secret` is dropped: it is an API credential for the new tailnet.

## Verify method

**Probe:** `tailscale.list_devices` with `fields=default` (`GET https://api.tailscale.com/api/v2/tailnet/{tailnet}/devices?fields=default`). One read-only call. No other capability is tried if it fails.

**Credentials exercised:** the stored API key in `Authorization: Bearer tskey-api-...` AND the stored `tailnet_name` (verify is the canonical check that the tailnet exists and the key is scoped to it).

**Status mapping:**
- 200 → `verified=true` (empty device list still counts).
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect". Tailscale API tokens expire after a max of 90 days with no refresh path, so the verify sweep will catch expiry here.
- 404 → `BAD_REQUEST` with hint "check `tailnet_name`" (operator typo at connect time, or the user supplied `-` while authenticating against an org-scoped key that doesn't infer a default).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Bearer auth:** `Authorization: Bearer tskey-api-...`. HTTP Basic with the token as username also works (Tailscale's older docs show that), but Bearer is cleaner.
- **Tailnet in path:** Every tailnet-scoped URL embeds the tailnet name. The literal `-` means "tailnet of the authenticated user" — useful for personal-account tokens, less useful for org tokens. Adapter URL-encodes the configured name.
- **Token lifetime:** API tokens expire after a maximum of 90 days. There is no refresh — operators must re-mint. The verify sweep will catch expiry as `INVALID_TOKEN`. Add a warning in helper text and ideally expose token expiry in `tailscale.whoami` (Tailscale doesn't surface that, so we'd parse it from key issuance).
- **`fields=all`:** The list/get device endpoints default to a narrow projection. Always pass `fields=all` unless the caller specifies otherwise.
- **`nodeId` vs `id`:** Older API used numeric `id`; newer uses string `nodeId`. Both are accepted on path parameters. Spec normalizes to `device_id`.
- **ACL ETag:** Updates are If-Match-locked. `update_acl` returns the new ETag. Concurrent edits without ETag get `409 Conflict`; adapter maps to `BAD_REQUEST` with "policy was modified concurrently".
- **HuJSON:** Tailscale's policy file is "Human JSON" (JSON + comments). Accepted on writes via `Content-Type: application/hujson`. Reads default to JSON; pass `Accept: application/hujson` to preserve comments.
- **Path segments:** every value placed in a URL path (ids, service names, the tailnet name) is percent-encoded, and `.`, `..` or blank values are rejected with `BAD_REQUEST`. Without that, `requests` collapses dot segments and a call can land on a different endpoint (e.g. `delete_oauth_app` with `app_id=..` would hit `DELETE /tailnet/{tailnet}`).
- **Rate limits:** Conservative; ~100 req/min sustained per tailnet. 429 returns `Retry-After`. Adapter returns `ErrRateLimited`.
- **OAuth alternative:** Tailscale OAuth client credentials (issued in the admin console) give long-lived tokens scoped to specific APIs (devices:read, devices:write, dns:read, etc.). Out of scope for this v1 spec.
- **Devices vs users:** "Users" are tailnet members (people); "devices" are nodes (machines + ephemeral instances). A device's `user` field references a user `loginName`.

