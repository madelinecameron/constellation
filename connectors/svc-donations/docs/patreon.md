# Patreon Connector Spec

**Provider ID:** `patreon`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** U=4 A=4 S=4 (M=12) — creator/patron state — both sides write
**Status:** Spec draft — 2026-05-29

## Summary
For patrons: read pledged campaigns, member tiers, and unlocked posts. For creators: read campaign metrics, member rosters, post listings, and create/edit posts. Bridges the only API that exposes "who is paying me and what have I posted" as a structured surface.

## Provider config

```go
"patreon": {
    ID:              "patreon",
    DisplayName:     "Patreon",
    Description:     "Read pledged campaigns and member tiers; for creators, read members and manage posts",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://www.patreon.com/oauth2/authorize",
    TokenURL:        "https://www.patreon.com/api/oauth2/token",
    ClientIDEnv:     "PATREON_CLIENT_ID",
    ClientSecretEnv: "PATREON_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Register a client at https://www.patreon.com/portal/registration/register-clients (Patreon Creator account required to register; users without one can't issue API clients).
2. Set redirect URI to `https://<constellation-host>/v1/integrations/patreon/connect/callback`.
3. Populate `PATREON_CLIENT_ID` and `PATREON_CLIENT_SECRET`.
4. Patreon's API is v2 (`/api/oauth2/v2`) — the older v1 endpoints still exist but are deprecated; use v2 exclusively.
5. Scopes are space-delimited (default). Note that several scopes require an `[creator]` variant when acting on the user's own campaign vs reading patron data.

## Capabilities

Base URL: `https://www.patreon.com/api/oauth2/v2`. Responses follow JSON:API: `{data, included, links, meta}`. The adapter should normalize relationships from `included` into nested fields for the result. Most endpoints take `fields[<resource>]=...` and `include=...` query params.

### `patreon.get_identity`
- **Description:** The signed-in user, optionally including memberships and campaign relationships.
- **HTTP:** `GET /identity?include=memberships,memberships.currently_entitled_tiers,memberships.campaign&fields[user]=email,full_name,image_url,thumb_url,is_email_verified,url`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"include_memberships": {"type": "boolean", "default": true}}}
  ```
- **Required scopes:** `["identity"]` (add `identity[email]` for email)
- **Returns:** `{ id, email, full_name, image_url, memberships: [{campaign_id, tier_ids, currently_entitled_tier_titles}] }`

### `patreon.list_my_campaigns`
- **Description:** Campaigns owned by the signed-in user (only useful when signed-in user is a creator).
- **HTTP:** `GET /campaigns?include=tiers,goals&fields[campaign]=summary,creation_name,patron_count,published_at,pay_per_name,thanks_msg,is_monthly,url`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["campaigns"]`
- **Returns:** `{ campaigns: [{id, creation_name, patron_count, published_at, tiers: [...], goals: [...]}] }`

### `patreon.get_campaign`
- **Description:** Single campaign by ID.
- **HTTP:** `GET /campaigns/{campaign_id}?include=tiers,goals,benefits,creator`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "campaign_id": {
        "type": "string",
        "x-enum-from": "patreon.list_my_campaigns",
        "x-enum-value-path": "$.campaigns[*].id",
        "x-enum-label-path": "$.campaigns[*].creation_name"
      }
    },
    "required": ["campaign_id"]
  }
  ```
- **Required scopes:** `["campaigns"]`
- **Returns:** `{ id, creation_name, patron_count, summary, tiers, goals, benefits, creator }`

### `patreon.list_members`
- **Description:** Paginated members (patrons) of a campaign owned by the signed-in user.
- **HTTP:** `GET /campaigns/{campaign_id}/members?include=currently_entitled_tiers,user&fields[member]=patron_status,full_name,email,pledge_relationship_start,last_charge_status,last_charge_date,lifetime_support_cents,currently_entitled_amount_cents,is_follower&page[size]=100`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "campaign_id": {"type": "string", "x-enum-from": "patreon.list_my_campaigns", "x-enum-value-path": "$.campaigns[*].id", "x-enum-label-path": "$.campaigns[*].creation_name"},
      "patron_status": {"type": "string", "enum": ["active_patron", "declined_patron", "former_patron"]},
      "page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
      "cursor": {"type": "string"},
      "include_pledge_history": {"type": "boolean", "default": false}
    },
    "required": ["campaign_id"]
  }
  ```
- **Pledge history:** `include_pledge_history: true` adds `include=pledge_history` and `fields[pledge-event]=...`, folds events into each member's `pledge_history`, and caps `page_size` at 500 (Patreon's limit for that include).
- **Required scopes:** `["campaigns.members"]` (add `campaigns.members[email]` for email)
- **Returns:** `{ members: [{id, full_name, email, patron_status, currently_entitled_amount_cents, lifetime_support_cents, last_charge_date, last_charge_status, currently_entitled_tier_titles}], cursor }`

### `patreon.get_member`
- **Description:** Fetch a single member with full pledge history.
- **HTTP:** `GET /members/{member_id}?include=currently_entitled_tiers,user,address,pledge_history`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"member_id": {"type": "string"}}, "required": ["member_id"]}
  ```
- **Required scopes:** `["campaigns.members"]`
- **Returns:** `{ id, full_name, email, address, patron_status, pledge_history: [{date, type, tier_id, amount_cents}] }`

### `patreon.list_posts`
- **Description:** Paginated posts on a campaign.
- **HTTP:** `GET /campaigns/{campaign_id}/posts?fields[post]=title,content,published_at,url,is_public,is_paid,post_type,tiers&include=user,tiers&page[size]=20`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "campaign_id": {"type": "string", "x-enum-from": "patreon.list_my_campaigns", "x-enum-value-path": "$.campaigns[*].id", "x-enum-label-path": "$.campaigns[*].creation_name"},
      "page_size": {"type": "integer", "default": 20, "maximum": 100},
      "cursor": {"type": "string"}
    },
    "required": ["campaign_id"]
  }
  ```
- **Required scopes:** `["campaigns.posts"]` (read), patron-side reads use `["w:campaigns.posts"]` for own — actually creators read with `["campaigns.posts"]`, see "Open questions".
- **Returns:** `{ posts: [{id, title, content_html, published_at, url, is_public, is_paid, post_type, tier_ids}], cursor }`

### `patreon.get_post`
- **Description:** Single post with body content.
- **HTTP:** `GET /posts/{post_id}?fields[post]=title,content,published_at,is_public,is_paid,post_type,embed_data&include=tiers,user`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"post_id": {"type": "string"}}, "required": ["post_id"]}
  ```
- **Required scopes:** `["campaigns.posts"]`
- **Returns:** `{ id, title, content_html, embed, published_at, is_public, tier_ids }`

### `patreon.list_tiers`
- **Description:** Tier (reward) levels on a campaign.
- **HTTP:** `GET /campaigns/{campaign_id}?include=tiers&fields[tier]=title,description,amount_cents,patron_count,published,published_at,user_limit`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"campaign_id": {"type": "string", "x-enum-from": "patreon.list_my_campaigns", "x-enum-value-path": "$.campaigns[*].id", "x-enum-label-path": "$.campaigns[*].creation_name"}}, "required": ["campaign_id"]}
  ```
- **Required scopes:** `["campaigns"]`
- **Returns:** `{ tiers: [{id, title, description, amount_cents, patron_count, published, user_limit}] }`

### `patreon.list_goals`
- **Description:** Campaign funding/follower goals.
- **HTTP:** `GET /campaigns/{campaign_id}?include=goals&fields[goal]=amount_cents,completed_percentage,description,reached_at,title`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"campaign_id": {"type": "string", "x-enum-from": "patreon.list_my_campaigns", "x-enum-value-path": "$.campaigns[*].id", "x-enum-label-path": "$.campaigns[*].creation_name"}}, "required": ["campaign_id"]}
  ```
- **Required scopes:** `["campaigns"]`
- **Returns:** `{ goals: [{id, title, description, amount_cents, completed_percentage, reached_at}] }`

### `patreon.list_benefits`
- **Description:** Benefits on a campaign with delivery counts and the tiers that grant them.
- **HTTP:** `GET /campaigns/{campaign_id}?include=benefits,benefits.tiers&fields[benefit]=title,description,benefit_type,is_deleted,is_published,is_ended,rule_type,created_at,tiers_count,next_deliverable_due_date,deliverables_due_today_count,delivered_deliverables_count,not_delivered_deliverables_count&fields[tier]=title,amount_cents`
- **Parameter schema:** `campaign_id` (required, `x-enum-from: patreon.list_my_campaigns`)
- **Required scopes:** `["campaigns"]`
- **Returns:** `{ benefits: [{id, title, benefit_type, ..., tier_ids}] }`

### `patreon.list_my_pledges`
- **Description:** As a *patron*, what campaigns the user pledges to and at what tier.
- **HTTP:** `GET /identity?include=memberships,memberships.currently_entitled_tiers,memberships.campaign&fields[member]=patron_status,currently_entitled_amount_cents,pledge_relationship_start&fields[campaign]=creation_name,creator,url&fields[tier]=title,amount_cents`
- **Parameter schema:** `{"type": "object"}`
- **Required scopes:** `["identity", "identity.memberships"]`
- **Returns:** `{ memberships: [{campaign_id, campaign_name, tier_id, tier_title, amount_cents, patron_status, pledge_start}] }`

### `patreon.list_live_access_rules`
- **Description:** Who-can-watch rules for livestreams on a campaign (a tier, all patrons, or public).
- **HTTP:** `GET /campaigns/{campaign_id}?include=live_access_rules,live_access_rules.tier&fields[access-rule]=access_rule_type&fields[tier]=title,amount_cents`
- **Parameter schema:** `campaign_id` (required, `x-enum-from: patreon.list_my_campaigns`)
- **Required scopes:** `["campaigns"]`
- **Returns:** `{ access_rules: [{id, access_rule_type, tier_id, tier_title, tier_amount_cents}] }`

### `patreon.create_live`
- **Description:** Schedule (`pre_live`) or start (`live`) a livestream. Patreon marks the Lives API as early access.
- **HTTP:** `POST /lives` with `{"data": {"type": "live", "attributes": {title, description?, state, scheduled_for?, live_access_rule_ids}}}`
- **Parameter schema:** `title` (required), `description`, `state` (`pre_live` default, or `live`), `scheduled_for` (UTC ISO 8601, required for `pre_live`), `live_access_rule_ids` (required, from `patreon.list_live_access_rules`; numeric IDs are sent as integers)
- **Required scopes:** `["w:campaigns.lives"]`
- **Destructive:** yes
- **Returns:** `{ id, title, description, state, scheduled_for, rtmp_url, stream_key, campaign_id, live_access_rule_ids }`. The stream key is returned in full only here.

### `patreon.get_live`
- **Description:** A livestream's current state and streaming details.
- **HTTP:** `GET /lives/{live_id}?include=campaign,live_access_rules&fields[live]=title,description,state,scheduled_for,rtmp_url,stream_key`
- **Parameter schema:** `live_id` (required, from `patreon.create_live`; Patreon has no list endpoint for lives)
- **Required scopes:** `["campaigns.lives"]`
- **Returns:** same shape as `create_live`, with `stream_key` masked to its last four characters.

### `patreon.update_live_state`
- **Description:** Move a livestream `pre_live` to `live`, or `live` to `live_ended`. `live_ended` is final.
- **HTTP:** `PATCH /lives/{live_id}` with `{"data": {"type": "live", "id": ..., "attributes": {"state": ...}}}`
- **Parameter schema:** `live_id` (required), `state` (required, `live` or `live_ended`)
- **Required scopes:** `["w:campaigns.lives"]`
- **Destructive:** yes
- **Returns:** same shape as `create_live`, with `stream_key` dropped.

### `patreon.list_webhooks`
- **Description:** Webhooks registered for the campaign.
- **HTTP:** `GET /webhooks?include=campaign&fields[webhook]=triggers,uri,paused,last_attempted_at,num_consecutive_times_failed,secret`
- **Parameter schema:** `{"type": "object"}`
- **Required scopes:** `["w:campaigns.webhook"]`
- **Returns:** `{ webhooks: [{id, triggers, uri, paused, last_attempted_at, num_consecutive_times_failed}] }`

### `patreon.create_webhook`
- **Description:** Register a webhook for member/post events.
- **HTTP:** `POST /webhooks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"campaign_id": {"type": "string", "x-enum-from": "patreon.list_my_campaigns", "x-enum-value-path": "$.campaigns[*].id", "x-enum-label-path": "$.campaigns[*].creation_name"}, "uri": {"type": "string", "format": "uri"}, "triggers": {"type": "array", "items": {"type": "string", "enum": ["members:create", "members:update", "members:delete", "members:pledge:create", "members:pledge:update", "members:pledge:delete", "posts:publish", "posts:update", "posts:delete"]}, "minItems": 1}}, "required": ["campaign_id", "uri", "triggers"]}
  ```
- **Required scopes:** `["w:campaigns.webhook"]`
- **Returns:** `{ id, uri, triggers, secret }`

### `patreon.update_webhook`
- **Description:** Change a webhook's triggers or URI, or pause/unpause it. Unpausing resends queued events only when `num_consecutive_times_failed` > 0.
- **HTTP:** `PATCH /webhooks/{webhook_id}` with `{"data": {"type": "webhook", "id": ..., "attributes": {triggers?, uri?, paused?}}}`
- **Parameter schema:** `webhook_id` (required, `x-enum-from: patreon.list_webhooks`), `triggers` (array, same enum as create), `uri`, `paused` (boolean). At least one of `triggers`, `uri`, `paused` is required.
- **Required scopes:** `["w:campaigns.webhook"]`
- **Destructive:** yes
- **Returns:** `{ id, campaign_id, triggers, uri, paused, last_attempted_at, num_consecutive_times_failed }` (signing `secret` is scrubbed)

### `patreon.delete_webhook`
- **Description:** Remove a webhook.
- **HTTP:** `DELETE /webhooks/{webhook_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"webhook_id": {"type": "string"}}, "required": ["webhook_id"]}
  ```
- **Required scopes:** `["w:campaigns.webhook"]`
- **Returns:** `{ ok: true }`

## Scope options (OAuth only)

| Scope | Label | Enables |
|---|---|---|
| `identity` | Read your name and profile | `patreon.get_identity` |
| `identity[email]` | Include your email | (adds email field to `get_identity`) |
| `identity.memberships` | Read which campaigns you pledge to | `patreon.list_my_pledges` |
| `campaigns` | Read your campaigns (creator) | `patreon.list_my_campaigns`, `patreon.get_campaign`, `patreon.list_tiers`, `patreon.list_goals`, `patreon.list_benefits`, `patreon.list_live_access_rules` |
| `campaigns.lives` | Read your livestreams | `patreon.get_live` |
| `w:campaigns.lives` | Schedule, start, and end livestreams | `patreon.create_live`, `patreon.update_live_state` |
| `campaigns.members` | Read members of your campaigns | `patreon.list_members`, `patreon.get_member` |
| `campaigns.members[email]` | Include member emails | (adds email field to member endpoints) |
| `campaigns.members.address` | Read member shipping addresses | (adds address to `get_member`) |
| `campaigns.posts` | Read posts on your campaigns | `patreon.list_posts`, `patreon.get_post` |
| `w:campaigns.webhook` | Manage webhooks on your campaigns | `patreon.list_webhooks`, `patreon.create_webhook`, `patreon.update_webhook`, `patreon.delete_webhook` |

## Verify method

**Probe:** `patreon.get_identity` with `include_memberships=false` (`GET https://www.patreon.com/api/oauth2/v2/identity`). One call with the `identity` scope; no other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify.

**Required sparse fieldset:** Patreon's JSON:API returns only `{id, type}` if `fields[user]` is missing, so the probe sends `fields[user]` explicitly.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **API v2 only.** `/api/v1/*` endpoints exist but Patreon has frozen them; do not use.
- **JSON:API quirks.** Every response splits resources between `data` (primary) and `included` (relationships). The adapter MUST normalize: for each `member`, fold the `included` `tier`/`user`/`campaign` records into nested fields. Don't leak the raw `relationships.links.related` to agents.
- **Sparse fieldsets required.** Patreon ignores include if you don't also pass `fields[<type>]=...`. Default-querying a member without `fields[member]` returns *only* `id` and `type`. Adapter must always send sparse fieldsets.
- **Pagination uses cursors.** Response includes `meta.pagination.cursors.next`. Pass it back as `page[cursor]=...`.
- **Token expiry:** 1 month for access tokens, refresh token rotates and is valid 1 month from issue. Persist new refresh token on every refresh.
- **Rate limits** are not documented as hard numbers; assume burst-friendly, but 429s have `Retry-After`.
- **No post create/update API.** v2 deliberately omits post mutations — Patreon walked back the v1 post-create endpoint. Surfaced in "Open questions" because this affects "creators can write" framing.
- **Sparse fieldsets track the current v2 resources.** Campaign requests add `name`, `currency`, `vanity`, `one_liner`, image and live-eligibility fields; tier requests add `remaining`, `post_count`, `requires_shipping` and edit timestamps; member requests add `campaign_lifetime_support_cents`, `next_charge_date`, `pledge_cadence`, `will_pay_amount_cents`, `is_free_trial`, `is_gifted` and `note`. The deprecated `is_follower` and `lifetime_support_cents` are still requested so existing responses keep their shape. Since 2026-05-26 `full_name`, `image_url` and `url` can be null when a member hides their identity.
- **Goals are deprecated.** Patreon now always returns an empty `goals` relationship; `patreon.list_goals` stays for compatibility.
- **Member emails require dedicated scope.** Asking for `campaigns.members` alone yields members with `email: null`. Add `campaigns.members[email]`.
- **Webhook payload signature.** `X-Patreon-Signature` (md5-hmac of the body with the per-webhook secret). The connector returns the secret to the user on `create_webhook`; downstream handlers verify on receipt.

