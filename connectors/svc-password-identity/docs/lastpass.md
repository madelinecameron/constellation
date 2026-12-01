# LastPass (Enterprise) Connector Spec

**Provider ID:** `lastpass`
**Category:** `CategoryOther`
**Auth flow:** `FlowAPIKey` — LastPass Enterprise / Teams provisioning hash + company ID; admin-only, no end-user OAuth
**Status:** Spec draft — 2026-05-29

## Summary
Administer a LastPass Enterprise (or Teams) tenant: list/add/delete users, list groups, mutate group membership, send master password reset emails, disable MFA on individual users, read audit/activity logs, and list shared folders. This is purely the admin-plane API — **no vault content is reachable** (LastPass deliberately does not expose vault items to external integrations). Every capability requires the `admin` scope; there is no read-only split.

## Provider config

```go
"lastpass": {
    ID:          "lastpass",
    DisplayName: "LastPass (Enterprise)",
    Description: "Manage LastPass enterprise users and groups",
    Category:    CategoryOther,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "company_id", Label: "Company ID (CID)", HelpText: "Find your CID in the LastPass Enterprise admin console under Settings → Enterprise API; required alongside the provisioning hash.", DocURL: "https://link.lastpass.com/help-enterprise-api"},
        {Name: "access_token", Label: "Provisioning Hash (provhash)", HelpText: "LastPass Enterprise / Teams only; personal plans don't expose an API. Generated alongside the CID in the Enterprise admin console.", DocURL: "https://link.lastpass.com/help-enterprise-api"},
    },
},
```

## Auth setup (operator notes)

There is **no OAuth flow**. LastPass Enterprise uses a static company-wide provisioning hash that grants full admin-equivalent access — the same authority as the enterprise admin who minted it.

User steps:

1. Confirm the account is **LastPass Enterprise or Teams** (personal/Business plans do not expose the Enterprise API).
2. Sign in to the LastPass Admin Console.
3. **Advanced → Enterprise API** — note the **CID** (company ID), then generate a **Provisioning Hash**. LastPass shows the hash exactly once; capture it immediately.
4. Paste `company_id` (CID) and `api_key` (provisioning hash) into the Connect modal.

To rotate, regenerate the hash from the same page; the previous hash invalidates immediately and every grant using it breaks. LastPass does not expose token-level scoping — the hash is all-or-nothing.

## Capabilities

Adapter file: [`svc-password-identity/connector-lastpass/adapter.py`](../../../svc-password-identity/connector-lastpass/adapter.py). All requests POST to `https://lastpass.com/enterpriseapi.php` with `{cid, provhash, cmd, data}`.

| Capability | LastPass `cmd` | Mutating | Notes |
|---|---|---|---|
| `lastpass.get_users` | `getuserdata` | no | Optional `username` / `disabled` filter. Optional `page_size` / `page_index` map to `pagesize` / `pageindex` (`page_index` without `page_size` is `BAD_REQUEST`); `upstream_total` reports the tenant total. `max_results` caps client-side. |
| `lastpass.add_user` | `batchadd` | yes | Destructive (identity provisioning); requires `confirm: true`. Sends an invitation email; `username` is the email; optional `fullname`, `groups[]` and `attribs` (custom directory attributes). |
| `lastpass.delete_user` | `deluser` | yes | Destructive (irreversible at action=2); requires `confirm: true`. `action`: 0=deactivate, 1=remove from company (keeps vault), 2=delete entirely (purges vault). Default 0. `user` (x-enum-from: lastpass.get_users). |
| `lastpass.get_groups` | `getuserdata` | no | Built from the `Groups` map (group name -> member usernames) in the `getuserdata` response; the API has no group command. `group_id` equals the name. `max_results` caps client-side. |
| `lastpass.add_user_to_group` | `batchchangegrp` | yes | Destructive (permission grant); requires `confirm: true`. `user` (x-enum-from: lastpass.get_users), `group` (x-enum-from: lastpass.get_groups). Group membership maps to shared-folder access in most orgs. |
| `lastpass.remove_user_from_group` | `batchchangegrp` (`del` list) | yes | Destructive (symmetric revoke); requires `confirm: true`. `user` (x-enum-from: lastpass.get_users), `group` (x-enum-from: lastpass.get_groups). |
| `lastpass.reset_password` | `resetpassword` | yes | Destructive (recovery operation); requires `confirm: true`. `user` (x-enum-from: lastpass.get_users). Sends the user a master password reset email. |
| `lastpass.disable_mfa` | `disablemultifactor` | yes | Destructive (sensitive MFA enrollment change); requires `confirm: true`. `user` (x-enum-from: lastpass.get_users). |
| `lastpass.get_activity` | `reporting` | no | Audit events with optional `user` / `from_date` / `to_date` (`YYYY-MM-DD HH:MM:SS`) / `search` (action text). When more events exist, upstream `next` (epoch) is passed through and `next_to_date` holds it formatted in UTC; send that as `to_date` (same `from_date`) for the next older page. |
| `lastpass.get_shared_folders` | `getsfdata` | no | Lists shared folders + membership; no folder contents. Sends `data: "all"`. |
| `lastpass.get_detailed_shared_folders` | `getdetailedsfdata` | no | Folders with each member's `readonly` / `can_share` / `can_administer` flags and site names (no secrets). Rate limited upstream; use `page_size` / `page_index` on large tenants. |
| `lastpass.update_user` | `updateuser` | yes | Destructive (identity change); requires `confirm: true`. Change `fullname` and/or custom `attribs`. `username` (x-enum-from: lastpass.get_users). |
| `lastpass.reinvite_user` | `reinviteuser` | yes | Destructive (sends email); requires `confirm: true`. Resends the activation invitation email. |
| `lastpass.disable_user` | `disableuser` | yes | Destructive (locks the user out); requires `confirm: true`. Blocks login; reversible with `enable_user`. Sends `data: [username]`. |
| `lastpass.enable_user` | `enableuser` | yes | Destructive (restores access); requires `confirm: true`. Re-enables a disabled user. Sends `data: [username]`. |
| `lastpass.update_user_email` | `updateemail` | yes | Destructive (changes the login identity); requires `confirm: true`. Renames the user's login email (`oldemail` -> `newemail`). |
| `lastpass.require_password_change` | `requiremasterpasswordchange` | yes | Destructive (recovery operation); requires `confirm: true`. Forces a master password change at next login and also logs the user out of all active sessions. |
| `lastpass.destroy_user_sessions` | `destroyusersessions` | yes | Destructive (ends sessions); requires `confirm: true`. Logs the user out of every active session. |

## Scope options

Single bucket — admin-equivalent. The hash carries full authority; there is no scope split.

| Scope | Capabilities | Default |
|---|---|---|
| `admin` | all of the above | yes |

The capability-level deny-by-default flag is the only meaningful gate inside Constellation. Reserve grants for trusted operator roles; consider per-capability allowlists for the highest-risk operations (`delete_user`, `reset_password`, `disable_mfa`, `add_user_to_group`, `update_user_email`, `disable_user`). `update_user_email` combined with `reset_password` redirects the reset email to an address the caller controls, which is an account-takeover path.

## Verify method

**Probe:** `lastpass.get_users` with `page_size=1`, run once through `probe_verify`. It sends `POST https://lastpass.com/enterpriseapi.php` with `{"cid": ..., "provhash": ..., "cmd": "getuserdata", "data": {"pagesize": 1, "pageindex": 0}}`. No other capability is tried.

**Credentials exercised:** the stored `cid` (company ID) AND `provhash` (provisioning hash) in the POST body (NOT an HTTP auth header — LastPass Enterprise carries credentials in the JSON envelope).

**Status mapping (LastPass returns HTTP 200 with body-level errors — must inspect the JSON envelope, not just HTTP status):**
- 200 with `{"Users": {...}}` (even an empty `{}`) → `verified=true`.
- 200 with `{"status": "FAIL", ...}` referencing the hash or "Unauthorized" → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 200 with `{"status": "FAIL", ...}` for any other reason → `UPSTREAM_ERROR` with the LastPass error string surfaced.
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Heavy scrubbing expected.** The provisioning hash is a company-wide admin credential; treat with the same rigor as a domain-wide IAM key. Persist encrypted; never log; never echo back in API responses.
- **No vault contents are reachable.** This is by design — the Enterprise API is admin-plane only. Operators expecting "agentic vault access" should be redirected to LastPass's individual user APIs (which do not exist in any meaningful form) or to 1Password Connect.
- **LastPass returns HTTP 200 for logical failures.** Every response carries a body-level `status`/`error`; the adapter's custom `_LastPassHTTPClient` maps `{status: FAIL}` with `"authorization"` / `"hash"` in the message to `INVALID_TOKEN`, otherwise `UPSTREAM_ERROR`. Stay on this classifier when extending — bare HTTP-status checks miss real failures.
- **Auth model is unusual.** Credentials live in the JSON body (`cid`, `provhash`), not headers. Do not assume bearer-style header injection works for new commands.
- **Pagination is partial.** `getuserdata` and `getdetailedsfdata` accept `pagesize` / `pageindex` (exposed as `page_size` / `page_index`). `getsfdata` returns the entire result set, and `get_groups` reads the full `Groups` map from an unpaged `getuserdata`. `reporting` returns a `next` epoch when more events exist; `get_activity` exposes it as `next_to_date` for the following `to_date`. `max_results` caps client-side and the response envelope carries `truncated` so callers can detect clipping; for `get_activity`, *also* bound with `from_date` / `to_date`.
- **Not exposed:** `batchadd` `password` / `password_reset_required` (would put a master password in grant parameters), vault contents, and the LastPass SCIM / AD Connector APIs (separate bearer credentials, not the provisioning hash).
- **`disable_mfa` is the recovery surface.** Pair with `reset_password` and this connector can effectively take over any enterprise user account. Capability-level deny-by-default and operator allowlists are critical.
- **`delete_user` action semantics matter.** `action=2` purges the user's vault. Irreversible. Document loudly.
- **No webhook/event stream.** Audit consumption is pull-only via `get_activity`.
- **API is legacy and inconsistently documented.** Field shapes vary between commands (some return dicts keyed by ID, some return lists). The adapter normalizes both shapes — keep that defensive when adding new commands.

