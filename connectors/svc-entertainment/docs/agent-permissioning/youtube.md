# YouTube — Agent Permissioning Field Catalog

- **Connector path:** `svc-entertainment/connector-youtube`
- **Provider docs reviewed:**
  - https://developers.google.com/youtube/v3/docs
  - https://developers.google.com/youtube/v3/docs/search/list
  - https://developers.google.com/youtube/v3/docs/videos/list
  - https://developers.google.com/youtube/v3/docs/channels/list
  - https://developers.google.com/youtube/v3/docs/playlists/list
  - https://developers.google.com/youtube/v3/docs/playlistItems/list
  - https://developers.google.com/youtube/v3/docs/subscriptions/list
  - https://developers.google.com/youtube/v3/docs/commentThreads/list
  - https://developers.google.com/youtube/v3/getting-started#quota (quota model)
- **Capabilities covered:** 10

## Summary

YouTube Data API v3 has **two auth modes**:

1. **OAuth 2.0 bearer** (`Authorization: Bearer <access_token>`) — required for
   any `mine=true` paths (own channel, own uploads, own subscriptions, posting
   comments, rating videos). Sub-scopes: `youtube.readonly`, `youtube`,
   `youtube.upload`, `youtube.force-ssl`.
2. **API key** (`?key=<api_key>` query parameter) — public read-only surface.
   Cannot access `mine=true` paths. Bypasses OAuth entirely — there is no
   per-user identity, just a per-project quota meter.

**Quota** is the dominant permissioning concern: 10,000 units/day default per
Google Cloud project. Endpoint costs vary wildly:

- `search.list` = **100 units** (most expensive)
- Most reads (`videos.list`, `channels.list`, `playlists.list`,
  `playlistItems.list`, `subscriptions.list`, `commentThreads.list`) = **1 unit**
- Writes (not exposed in v1) = 50 units each
- Video upload = 1,600 units

A single agent free-running `search.list` can burn the daily quota in 100 calls.
**Operators MUST rate-limit `youtube.search` at the policy layer.**

Permissioning hinges:

- **OAuth scopes** are the primary upstream lever. `youtube.readonly` is
  sufficient for everything in this connector's v1. Write capabilities (rate,
  comment, upload) would require `youtube` or `youtube.force-ssl` /
  `youtube.upload` and a separate scope bucket.
- **`channel_id`, `video_id`, `playlist_id`** are runtime opaque — there is no
  per-account allowlist source (the surface is "all of YouTube"). Operators
  who want to pin to specific channels should rely on capability-level deny
  for `search` + allowlist-paste `channel_id` into `list_playlists`,
  `list_subscriptions`, etc.
- **API-key mode capabilities should drop `mine=true` paths.** When an
  operator is in API-key mode, `get_my_channel` and `list_my_uploads` are
  unusable; the adapter rejects them at runtime. Operators distributing
  API-key-only credentials should disable these two capabilities at the
  capability layer to avoid runtime errors.

## Capabilities

### `youtube.search` — Search videos, channels, playlists

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `q` | Broad free-text read surface. No constraints. **`search.list` costs 100 quota units — a single agent can burn the daily quota in 100 calls.** Operators MUST rate-limit at the policy layer. | `max-length`, **policy-layer rate limit** |
| `type` | Bounds the resource kinds returned. | enum |
| `channel_id` | Optional — restrict search to one channel. Runtime opaque. | `allowlist` (operator-pasted) |
| `region_code` | ISO 3166-1 alpha-2. | format / enum |
| `safe_search` | Compliance lever for the operator. | enum |
| `published_after` / `published_before` | ISO 8601 timestamps. | format |
| `max_results` | Bounded 1-50. | range |

This is the **most dangerous capability quota-wise**. Recommend operators
either disable it or set tight policy-layer rate limits (e.g. 10 calls/hour).

---

### `youtube.list_videos` — List videos by IDs or chart

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `video_ids` | Array of runtime-opaque IDs. Adapter requires `video_ids` OR `chart` at runtime. | none |
| `chart` | Only `mostPopular` available. | enum |
| `region_code` | Used with chart. | format |
| `video_category_id` | No `videoCategories.list` capability — operator-pasted. | `allowlist` (inert) |
| `max_results` | Bounded 1-50. | range |

Cost: 1 quota unit.

---

### `youtube.get_video` — Get video details by ID

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `video_id` | Runtime opaque. No `channel_id` filter — a channel allowlist does NOT transitively prevent fetching videos from other channels (same gap as Asana's `get_task`). Operators wanting full lock-down should rely on capability-level deny. | none |

Cost: 1 quota unit.

---

### `youtube.list_channels` — List channels by IDs, handle, or mine

**Should-be-enum**

_None._ Channel handles and IDs are open-ended.

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `channel_ids` | Array of opaque IDs. | `allowlist` (operator-pasted) |
| `for_handle` | Free-text handle. | none |
| `for_username` | Legacy. | none |
| `mine` | **Boolean lever — requires OAuth.** API-key credentials rejected at runtime. | capability-level deny in API-key mode |

Cost: 1 quota unit.

---

### `youtube.get_my_channel` — Get the authenticated user's channel

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| (no params) | Capability itself is the lever. Requires OAuth (`youtube.readonly` scope is sufficient). Not usable with API-key auth — adapter rejects at runtime. | capability-level disable in API-key mode |

Cost: 1 quota unit.

---

### `youtube.list_playlists` — List playlists by channel or mine

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `channel_id` | Operator-supplied. | `allowlist` (operator-pasted) |
| `playlist_ids` | Array of opaque IDs. | `allowlist` (operator-pasted) |
| `mine` | Requires OAuth. | capability-level deny in API-key mode |
| `max_results` | Bounded. | range |

Source for the `playlist_id` resolver binding. Cost: 1 quota unit.

---

### `youtube.list_playlist_items` — List items in a playlist

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `playlist_id` | `string` | per-operator allowlist via `youtube.list_playlists` | — | YouTube API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `playlist_id` | Required. Bound via `x-enum-from: youtube.list_playlists`. | `allowlist` |
| `video_id` | Optional filter (only return items matching this video). | none |
| `max_results` | Bounded. | range |

Cost: 1 quota unit.

---

### `youtube.list_subscriptions` — List subscriptions by channel or mine

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `channel_id` | Operator-supplied. Public subscriptions only when channel allows it. | `allowlist` (operator-pasted) |
| `mine` | Requires OAuth. | capability-level deny in API-key mode |
| `order` | enum. | enum |

Cost: 1 quota unit.

---

### `youtube.list_comment_threads` — List comment threads on a video

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `video_id` | Required. Runtime opaque — same allowlist gap as `get_video`. | none |
| `search_terms` | Free-text comment filter. Read-only — low risk. | `max-length` |
| `text_format` | enum. | enum |

Cost: 1 quota unit.

---

### `youtube.list_my_uploads` — List authenticated user's uploaded videos

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| (no required params) | Capability itself is the lever. Composite call: step 1 GET `/channels?mine=true&part=contentDetails` to retrieve `contentDetails.relatedPlaylists.uploads`; step 2 GET `/playlistItems?playlistId=<that>`. Cost: ~2 quota units. Requires OAuth — rejected with API-key auth. | capability-level disable in API-key mode |

## Cross-capability themes

- **OAuth scope is the primary permissioning lever.** Most reads live under
  `youtube.readonly`. Writes are split into three off-by-default buckets:
  manage account on `youtube` (edit/delete videos, playlists, playlist items,
  subscriptions, ratings, channel branding and sections, watermark), comments
  and captions on `youtube.force-ssl` (post, edit, moderate and delete
  comments; list, download and manage captions; list channel-wide comment
  threads), and live streaming on `youtube` (broadcasts, streams, live chat).
  Every write is `destructive` and rejects API-key credentials. Google only
  accepts `youtube.force-ssl` tokens for comment reads, so OAuth tenants
  using `list_comment_threads` or `list_comments` need that bucket too.
- **Irreversible writes.** `delete_video`, `delete_playlist`,
  `delete_comment` and `delete_caption` cannot be undone upstream.
  `set_comment_moderation_status` with `ban_author=true` blocks the author
  from the channel. These are the capabilities most worth gating behind
  human approval.
- **Live streaming.** `transition_live_broadcast` with `status=live` puts
  the channel on air; `complete` ends the broadcast and cannot be reversed.
  `ban_live_chat_user` and `delete_live_chat_message` moderate other users.
  Stream keys are masked in every live stream response.
- **Public-facing writes.** `create_comment_thread`, `reply_to_comment` and
  `rate_video` act publicly as the signed-in user; `report_video_abuse`
  files a report with YouTube in their name.
- **API-key mode bypasses OAuth entirely.** It's a per-project quota meter,
  not a per-user identity. The four capabilities supporting `mine=true`
  (`list_channels` with `mine=true`, `get_my_channel`, `list_playlists` with
  `mine=true`, `list_subscriptions` with `mine=true`, `list_my_uploads`) are
  rejected at runtime when only an API key is provided. Operators
  distributing API-key-only credentials should disable
  `get_my_channel` and `list_my_uploads` at the capability layer; the others
  remain usable in their non-`mine` modes.
- **Quota is the dominant operational risk.** 10,000 units/day per project,
  shared across all operators using the same Google Cloud project. **`search`
  costs 100 units per call** — 100 unmoderated calls burns the daily budget.
  All other reads cost 1 unit. Operators MUST rate-limit `youtube.search` at
  the policy layer; consider capability-level deny for high-trust automation
  on shared projects.
- **`channel_id`, `video_id`, `playlist_id` are runtime opaque.** YouTube's
  surface is "all public videos / channels / playlists" — there is no
  per-account roster of resources to enumerate. Operators wanting a fixed
  roster should paste IDs into operator-supplied allowlist constraints
  (e.g. `channel_id` allowlist on `list_subscriptions`, `playlist_ids`
  allowlist on `list_playlists`).
- **No `videoCategories.list`, no `i18nRegions.list`, no `users.list`.**
  `video_category_id`, `region_code`, `for_handle` / `for_username` are
  operator-pasted inert allowlists.
- **`search.q` is the broadest read surface** — equivalent to "browse all of
  YouTube." Combined with its 100-unit quota cost, it is the single
  capability most worth deny-listing for narrow-purpose agents.
- **Cross-resource allowlist gap.** `get_video`, `list_comment_threads`,
  `list_playlist_items` resolve their target globally — a `channel_id`
  allowlist on `list_channels` / `list_playlists` does NOT transitively
  prevent fetching videos / comments / playlist items from other channels.
  Same shape as Asana's `get_task` and Monday's `get_item` / `delete_item`.
  Full lock-down requires capability-level deny.
