# YouTube Connector Spec

**Provider ID:** `youtube`
**Category:** `CategoryOther`
**Auth flow:** `FlowGoogleOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Read and manage surface over YouTube Data API v3. Reads: search; list/get videos (incl. trending charts); list channels (by ID, handle, username, or own); list playlists and playlist items; list the user's subscriptions; list comment threads on a video; convenience composite for the user's own uploads. Writes (OAuth only): edit, rate, report and delete videos; create, edit and delete playlists and playlist items; subscribe and unsubscribe; post, edit, moderate and delete comments; edit channel branding and sections; manage caption tracks. Supports both OAuth bearer (full surface) and API-key auth (public reads only — no `mine=true`).

## Provider config

```go
"youtube": {
    ID:              "youtube",
    DisplayName:     "YouTube",
    Description:     "Read channels, videos, playlists, and your own uploads via the YouTube Data API",
    Category:        CategoryOther,
    AuthFlow:        FlowGoogleOAuth,
    ClientIDEnv:     "GOOGLE_CLIENT_ID",
    ClientSecretEnv: "GOOGLE_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. In Google Cloud Console, enable the **YouTube Data API v3** on a project. The 10,000 quota-units/day budget is per Google Cloud project, shared across all YouTube connector tenants on that project — operators serving many users should plan to request a quota increase (form linked from the YouTube API quota page) or to provision multiple Cloud projects.
2. Use the shared `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` (this connector reuses the same Google OAuth client as Gmail / Drive / Calendar). Add `https://<constellation-host>/v1/integrations/youtube/connect/callback` to the OAuth client's authorised redirect URIs.
3. If the operator wants the read-only public surface without OAuth (no `mine=true` capabilities), they can ship API-key credentials instead — the connector accepts `credentials.api_key` and passes it as `?key=`. OAuth takes precedence when both are present.
4. Add the `youtube.readonly` scope to the OAuth consent screen. Add `youtube` and `youtube.force-ssl` only if operators will grant the write buckets (manage account; comments and captions); both are sensitive scopes that need Google verification. Google's consent screen lumps this with other YouTube scopes — review carefully before submitting for verification.

## Capabilities

Base URL: `https://www.googleapis.com/youtube/v3`. Pagination is `pageToken` / `nextPageToken`; `maxResults` clamps 1-50. The `part` parameter controls which sub-resources come back and **directly affects quota cost** — surface this to agents.

### `youtube.search`
- **Description:** Free-text search across videos / channels / playlists. **Cost: 100 quota units per call** — the most expensive endpoint. Operators should rate-limit at the policy layer.
- **HTTP:** `GET /search?part=snippet&q=...&type=...&channelId=...&order=...&regionCode=...&publishedAfter=...&publishedBefore=...&videoDuration=...&videoDefinition=...&maxResults=...&pageToken=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "q": {"type": "string", "description": "Free-text query (broad surface)"},
      "part": {"type": "array", "items": {"type": "string"}, "description": "Defaults to ['snippet']"},
      "type": {"type": "array", "items": {"type": "string", "enum": ["video", "channel", "playlist"]}},
      "channel_id": {"type": "string"},
      "order": {"type": "string", "enum": ["date", "rating", "relevance", "title", "videoCount", "viewCount"]},
      "region_code": {"type": "string", "description": "ISO 3166-1 alpha-2"},
      "relevance_language": {"type": "string"},
      "safe_search": {"type": "string", "enum": ["none", "moderate", "strict"]},
      "published_after": {"type": "string", "format": "date-time"},
      "published_before": {"type": "string", "format": "date-time"},
      "video_duration": {"type": "string", "enum": ["any", "short", "medium", "long"]},
      "video_definition": {"type": "string", "enum": ["any", "high", "standard"]},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "page_token": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]` (or API key)
- **Returns:** `{ results: [...], next_page_token, prev_page_token, page_info }`

### `youtube.list_videos`
- **Description:** List videos by `video_ids` OR by a chart (`mostPopular`). Adapter requires exactly one mode. **Cost: 1 unit.**
- **HTTP:** `GET /videos?id=...|chart=...&part=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "video_ids": {"type": "array", "items": {"type": "string"}},
      "chart": {"type": "string", "enum": ["mostPopular"]},
      "region_code": {"type": "string"},
      "video_category_id": {"type": "string"},
      "part": {"type": "array", "items": {"type": "string"}, "description": "Defaults to ['snippet','contentDetails','statistics']"},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "page_token": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]` (or API key)
- **Returns:** `{ videos: [...], next_page_token, prev_page_token, page_info }`

### `youtube.get_video`
- **Description:** Single video by ID. **Cost: 1 unit.**
- **HTTP:** `GET /videos?id={video_id}&part=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"video_id": {"type": "string"}, "part": {"type": "array", "items": {"type": "string"}}}, "required": ["video_id"]}
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]` (or API key)
- **Returns:** `{ video: {...} | null }`

### `youtube.list_channels`
- **Description:** Channels by IDs, handle, username, or `mine=true`. Adapter requires exactly one selector. **Cost: 1 unit.** `mine=true` requires OAuth (rejects API key).
- **HTTP:** `GET /channels?id=...|forHandle=...|forUsername=...|mine=true&part=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "channel_ids": {"type": "array", "items": {"type": "string"}},
      "for_handle": {"type": "string", "description": "Channel handle e.g. @MrBeast"},
      "for_username": {"type": "string", "description": "Legacy username (mostly deprecated)"},
      "mine": {"type": "boolean", "description": "Own channels (OAuth-only)"},
      "part": {"type": "array", "items": {"type": "string"}},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "page_token": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]`
- **Returns:** `{ channels: [...], next_page_token, prev_page_token, page_info }`

### `youtube.get_my_channel`
- **Description:** Authenticated user's channel (`channels.list?mine=true`). **Cost: 1 unit. OAuth-only** (API-key not accepted).
- **HTTP:** `GET /channels?mine=true&part=...`
- **Parameter schema:** `{"type": "object", "properties": {"part": {"type": "array", "items": {"type": "string"}}}}`
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]`
- **Returns:** `{ channel: {...} | null }`

### `youtube.list_playlists`
- **Description:** Playlists by channel ID, IDs, or `mine=true`. Adapter requires exactly one selector. **Cost: 1 unit.** Source for the `playlist_id` resolver binding.
- **HTTP:** `GET /playlists?channelId=...|id=...|mine=true&part=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "channel_id": {"type": "string"},
      "playlist_ids": {"type": "array", "items": {"type": "string"}},
      "mine": {"type": "boolean", "description": "Own playlists (OAuth-only)"},
      "part": {"type": "array", "items": {"type": "string"}},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "page_token": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]`
- **Returns:** `{ playlists: [...], next_page_token, prev_page_token, page_info }`

### `youtube.list_playlist_items`
- **Description:** Items in a playlist (videos). `playlist_id` resolver-binds to `list_playlists`. **Cost: 1 unit.**
- **HTTP:** `GET /playlistItems?playlistId={playlist_id}&part=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "playlist_id": {
        "type": "string",
        "x-enum-from": "youtube.list_playlists",
        "x-enum-value-path": "$.playlists[*].id",
        "x-enum-label-path": "$.playlists[*].snippet.title"
      },
      "video_id": {"type": "string", "description": "Filter to items referencing this video"},
      "part": {"type": "array", "items": {"type": "string"}},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "page_token": {"type": "string"}
    },
    "required": ["playlist_id"]
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]`
- **Returns:** `{ playlist_items: [...], next_page_token, prev_page_token, page_info }`

### `youtube.list_subscriptions`
- **Description:** Subscriptions by channel ID or `mine=true`. **Cost: 1 unit.** `mine=true` requires OAuth.
- **HTTP:** `GET /subscriptions?channelId=...|mine=true&order=...&part=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "channel_id": {"type": "string"},
      "mine": {"type": "boolean"},
      "order": {"type": "string", "enum": ["alphabetical", "relevance", "unread"]},
      "part": {"type": "array", "items": {"type": "string"}},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "page_token": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]`
- **Returns:** `{ subscriptions: [...], next_page_token, prev_page_token, page_info }`

### `youtube.list_comment_threads`
- **Description:** Top-level comment threads on a video. **Cost: 1 unit.**
- **HTTP:** `GET /commentThreads?videoId={video_id}&part=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "video_id": {"type": "string"},
      "order": {"type": "string", "enum": ["time", "relevance"]},
      "search_terms": {"type": "string"},
      "text_format": {"type": "string", "enum": ["html", "plainText"]},
      "part": {"type": "array", "items": {"type": "string"}},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "page_token": {"type": "string"}
    },
    "required": ["video_id"]
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]` (or API key). An OAuth token needs `youtube.force-ssl`: `commentThreads.list` rejects a `youtube.readonly`-only token.
- **Returns:** `{ comment_threads: [...], next_page_token, prev_page_token, page_info }`

### `youtube.list_comments`
- **Description:** List replies to a parent comment (or a single comment by ID). **Cost: 1 unit.**
- **HTTP:** `GET /comments?parentId={id}|id=...&part=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "parent_id": {"type": "string", "description": "Comment ID whose replies to list"},
      "comment_ids": {"type": "array", "items": {"type": "string"}, "description": "Direct lookup by comment ID"},
      "text_format": {"type": "string", "enum": ["html", "plainText"]},
      "part": {"type": "array", "items": {"type": "string"}},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
      "page_token": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]` (or API key). As with `list_comment_threads`, an OAuth token needs `youtube.force-ssl`.
- **Returns:** `{ comments: [...], next_page_token, page_info }`

### `youtube.list_channel_sections`
- **Description:** Channel-page sections (curated playlists, channel rows, recent uploads, etc.). **Cost: 1 unit.**
- **HTTP:** `GET /channelSections?channelId=...|id=...|mine=true&part=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "channel_id": {"type": "string"},
      "section_ids": {"type": "array", "items": {"type": "string"}},
      "mine": {"type": "boolean", "description": "Own channel sections (OAuth-only)"},
      "part": {"type": "array", "items": {"type": "string"}}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]`
- **Returns:** `{ sections: [...] }`

### `youtube.list_captions`
- **Description:** List caption tracks attached to a video. **Cost: 50 units** (expensive — track separately like `search.list`). OAuth-only.
- **HTTP:** `GET /captions?videoId={video_id}&part=snippet`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "video_id": {"type": "string"},
      "caption_ids": {"type": "array", "items": {"type": "string"}},
      "part": {"type": "array", "items": {"type": "string"}}
    },
    "required": ["video_id"]
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.force-ssl"]` (`captions.list` does not accept `youtube.readonly`)
- **Returns:** `{ captions: [...] }`

### `youtube.list_video_categories`
- **Description:** Available video categories for a region. **Cost: 1 unit.** Backs the `video_category_id` enum on `list_videos` chart mode.
- **HTTP:** `GET /videoCategories?regionCode={cc}&part=snippet`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "region_code": {"type": "string", "description": "ISO 3166-1 alpha-2 (defaults to US)"},
      "category_ids": {"type": "array", "items": {"type": "string"}}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]` (or API key)
- **Returns:** `{ categories: [{id, snippet: {title, assignable}}] }`

### `youtube.list_activities`
- **Description:** Recent activity events for a channel (uploads, playlist adds, likes — when public). **Cost: 1 unit.**
- **HTTP:** `GET /activities?channelId=...|mine=true&part=snippet`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "channel_id": {"type": "string"},
      "mine": {"type": "boolean", "description": "Own channel activities (OAuth-only)"},
      "published_after": {"type": "string", "format": "date-time"},
      "published_before": {"type": "string", "format": "date-time"},
      "region_code": {"type": "string"},
      "part": {"type": "array", "items": {"type": "string"}},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "page_token": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]` (or API key)
- **Returns:** `{ activities: [...], next_page_token, page_info }`

### `youtube.list_my_uploads`
- **Description:** Composite: resolves the authenticated user's "uploads" playlist via `channels.list?mine=true&part=contentDetails`, then lists that playlist's items. **Cost: ~2 units.** OAuth-only.
- **HTTP:** `GET /channels?mine=true&part=contentDetails` then `GET /playlistItems?playlistId=<uploads>`
- **Parameter schema:** `{"type": "object", "properties": {"part": {"type": "array", "items": {"type": "string"}}, "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25}, "page_token": {"type": "string"}}}`
- **Required scopes:** `["https://www.googleapis.com/auth/youtube.readonly"]`
- **Returns:** `{ uploads_playlist_id, playlist_items: [...], next_page_token, prev_page_token, page_info }`

### Additive parameters on existing capabilities

- `youtube.search`: `for_mine` (OAuth only, `type=video`), `event_type`, `video_type`, `video_caption`, `video_license`, `video_embeddable`, `video_syndicated`, `video_dimension`, `video_paid_product_placement`, `video_category_id`, `topic_id`, `channel_type`, `location`, `location_radius`.
- `youtube.list_videos`: `my_rating` (`like` / `dislike`, OAuth only) as a third selector mode.
- `youtube.list_videos`, `youtube.get_video`: `hl`, `max_width`, `max_height` (embed player size).
- `youtube.list_channels`, `youtube.list_playlists`, `youtube.list_channel_sections`: `hl` for localized metadata.
- `youtube.list_subscriptions`: `my_subscribers`, `my_recent_subscribers` (OAuth only), `subscription_ids`, and the `for_channel_ids` filter.

### Additional read capabilities

| Capability | HTTP | Scope | Cost | Returns |
|---|---|---|---|---|
| `youtube.get_video_ratings` | `GET /videos/getRating?id=` | `youtube.readonly` (OAuth only) | 1 | `{ ratings }` |
| `youtube.list_video_abuse_report_reasons` | `GET /videoAbuseReportReasons?part=id,snippet` | `youtube.readonly` or API key | 1 | `{ reasons }` |
| `youtube.batch_get_video_stats` | `GET /videos:batchGetStats?id=&part=` | `youtube.readonly` or API key | 1 | `{ stats, summary }` (`summary.failedVideoIds` lists IDs that failed) |
| `youtube.get_video_trainability` | `GET /videoTrainability?id=` | `youtube.readonly` or API key | 1 | `{ trainability }` |
| `youtube.list_playlist_images` | `GET /playlistImages?parent=` | `youtube.readonly` (OAuth only) | 1 | `{ playlist_images, next_page_token, ... }` |
| `youtube.list_i18n_languages` | `GET /i18nLanguages?part=snippet` | `youtube.readonly` or API key | 1 | `{ languages }` |
| `youtube.list_i18n_regions` | `GET /i18nRegions?part=snippet` | `youtube.readonly` or API key | 1 | `{ regions }` |
| `youtube.download_caption` | `GET /captions/{id}?tfmt=&tlang=` | `youtube.force-ssl` | 200 | `{ caption_id, format, content }` |
| `youtube.list_channel_comment_threads` | `GET /commentThreads?allThreadsRelatedToChannelId=\|id=` | `youtube.force-ssl` or API key | 1 | `{ comment_threads, next_page_token, ... }` |

### Write capabilities

Every write requires OAuth (API-key credentials are rejected before any HTTP
call) and is marked `destructive`. YouTube `PUT` replaces each `part`
wholesale, so every `update_*` capability reads the current resource first,
keeps its writable fields and changes only what the caller passed (one extra
quota unit).

| Capability | HTTP | Scope | Cost | Returns |
|---|---|---|---|---|
| `youtube.update_video` | `GET /videos` then `PUT /videos?part=snippet,status` | `youtube` | 51 | `{ video }` |
| `youtube.rate_video` | `POST /videos/rate?id=&rating=` | `youtube` | 50 | `{ ok, video_id, rating }` |
| `youtube.report_video_abuse` | `POST /videos/reportAbuse` | `youtube` | 50 | `{ ok, video_id }` |
| `youtube.delete_video` | `DELETE /videos?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.create_playlist` | `POST /playlists?part=snippet,status` | `youtube` | 50 | `{ playlist }` |
| `youtube.update_playlist` | `GET` then `PUT /playlists` | `youtube` | 51 | `{ playlist }` |
| `youtube.delete_playlist` | `DELETE /playlists?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.add_playlist_item` | `POST /playlistItems?part=snippet` | `youtube` | 50 | `{ playlist_item }` |
| `youtube.update_playlist_item` | `GET` then `PUT /playlistItems` | `youtube` | 51 | `{ playlist_item }` |
| `youtube.delete_playlist_item` | `DELETE /playlistItems?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.delete_playlist_image` | `DELETE /playlistImages?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.subscribe` | `POST /subscriptions?part=snippet` | `youtube` | 50 | `{ subscription }` |
| `youtube.unsubscribe` | `DELETE /subscriptions?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.update_channel` | `GET /channels?mine=true` then `PUT /channels?part=brandingSettings` | `youtube` | 51 | `{ channel }` |
| `youtube.create_channel_section` | `POST /channelSections` | `youtube` | 50 | `{ section }` |
| `youtube.update_channel_section` | `GET` then `PUT /channelSections` | `youtube` | 51 | `{ section }` |
| `youtube.delete_channel_section` | `DELETE /channelSections?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.unset_watermark` | `POST /watermarks/unset?channelId=` | `youtube` | 50 | `{ ok, channel_id }` |
| `youtube.create_comment_thread` | `POST /commentThreads?part=snippet` | `youtube.force-ssl` | 50 | `{ comment_thread }` |
| `youtube.reply_to_comment` | `POST /comments?part=snippet` | `youtube.force-ssl` | 50 | `{ comment }` |
| `youtube.update_comment` | `PUT /comments?part=snippet` | `youtube.force-ssl` | 50 | `{ comment }` |
| `youtube.set_comment_moderation_status` | `POST /comments/setModerationStatus` | `youtube.force-ssl` | 50 | `{ ok, comment_ids, moderation_status }` |
| `youtube.delete_comment` | `DELETE /comments?id=` | `youtube.force-ssl` | 50 | `{ ok, id }` |
| `youtube.update_caption` | `PUT /captions?part=snippet` (`isDraft` only) | `youtube.force-ssl` | 450 | `{ caption }` |
| `youtube.delete_caption` | `DELETE /captions?id=` | `youtube.force-ssl` | 50 | `{ ok, id }` |
| `youtube.upload_caption` | `POST /upload/youtube/v3/captions?uploadType=multipart` | `youtube.force-ssl` | 400 | `{ caption }` |
| `youtube.replace_caption` | `PUT /upload/youtube/v3/captions?uploadType=multipart` | `youtube.force-ssl` | 450 | `{ caption }` |

`upload_caption` and `replace_caption` take the caption file as text in
`content` (up to 1,000,000 bytes) and send it as a `multipart/related` upload
to the fixed `www.googleapis.com/upload` host.

### Live streaming capabilities

All require OAuth. Reads sit in the own-resources bucket (`youtube.readonly`);
writes are `destructive` and sit in the live streaming bucket (`youtube`).
`list_live_streams`, `create_live_stream` and `update_live_stream` mask the
stream key (`cdn.ingestionInfo.streamName`, last 4 characters kept) and drop
`contentDetails.closedCaptionsIngestionUrl`; both let the holder push content
to the channel.

| Capability | HTTP | Scope | Cost | Returns |
|---|---|---|---|---|
| `youtube.list_live_broadcasts` | `GET /liveBroadcasts?mine=true\|id=\|broadcastStatus=` | `youtube.readonly` | 1 | `{ broadcasts, next_page_token, ... }` |
| `youtube.create_live_broadcast` | `POST /liveBroadcasts` | `youtube` | 50 | `{ broadcast }` |
| `youtube.update_live_broadcast` | `GET` then `PUT /liveBroadcasts` | `youtube` | 51 | `{ broadcast }` |
| `youtube.delete_live_broadcast` | `DELETE /liveBroadcasts?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.bind_live_broadcast` | `POST /liveBroadcasts/bind` | `youtube` | 50 | `{ broadcast }` |
| `youtube.transition_live_broadcast` | `POST /liveBroadcasts/transition` | `youtube` | 50 | `{ broadcast }` |
| `youtube.insert_live_cuepoint` | `POST /liveBroadcasts/cuepoint` | `youtube` | - | `{ cuepoint }` |
| `youtube.list_live_streams` | `GET /liveStreams?mine=true\|id=` | `youtube.readonly` | 1 | `{ streams, next_page_token, ... }` |
| `youtube.create_live_stream` | `POST /liveStreams?part=snippet,cdn` | `youtube` | 50 | `{ stream }` |
| `youtube.update_live_stream` | `GET` then `PUT /liveStreams` | `youtube` | 51 | `{ stream }` |
| `youtube.delete_live_stream` | `DELETE /liveStreams?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.list_live_chat_messages` | `GET /liveChat/messages?liveChatId=` | `youtube.readonly` | 5 | `{ messages, next_page_token, polling_interval_millis, offline_at, active_poll_item, page_info }` |
| `youtube.send_live_chat_message` | `POST /liveChat/messages` | `youtube` | 20 | `{ message }` |
| `youtube.create_live_chat_poll` | `POST /liveChat/messages` (`pollEvent`) | `youtube` | 20 | `{ message }` |
| `youtube.close_live_chat_poll` | `POST /liveChat/messages/transition?status=closed` | `youtube` | 20 | `{ message }` |
| `youtube.delete_live_chat_message` | `DELETE /liveChat/messages?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.list_live_chat_moderators` | `GET /liveChat/moderators?liveChatId=` | `youtube.readonly` | 50 | `{ moderators, next_page_token, ... }` |
| `youtube.add_live_chat_moderator` | `POST /liveChat/moderators` | `youtube` | 50 | `{ moderator }` |
| `youtube.remove_live_chat_moderator` | `DELETE /liveChat/moderators?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.ban_live_chat_user` | `POST /liveChat/bans` | `youtube` | 50 | `{ ban }` |
| `youtube.unban_live_chat_user` | `DELETE /liveChat/bans?id=` | `youtube` | 50 | `{ ok, id }` |
| `youtube.list_super_chat_events` | `GET /superChatEvents` | `youtube.readonly` | 1 | `{ super_chat_events, next_page_token, ... }` |

### Not covered

- Binary media uploads: `videos.insert`, `thumbnails.set`, `channelBanners.insert`, `watermarks.set`, `playlistImages.insert/update`. Binary payloads do not fit the JSON contract.
- `members.list`, `membershipsLevels.list`: need the `youtube.channel-memberships.creator` scope and Google approval.
- `comments.markAsSpam`: deprecated upstream.
- `thirdPartyLinks.*`: YouTube Shopping partner linking.
- `onBehalfOfContentOwner` parameters: YouTube CMS partners only.
- `liveChat.messages.stream`: server-streamed RPC.

## Scope options

The connector uses three scopes: `youtube.readonly` for reads, `youtube` for account management and live streaming, and `youtube.force-ssl` for comments and captions. The `youtube.readonly` reads are split into "public read" (works with API key) and "own resources" (OAuth required at runtime).

| Bucket | Default | Capabilities | Auth |
|---|---|---|---|
| Public reads | on | `search`, `list_videos`, `get_video`, `list_channels` (non-mine), `list_playlists` (non-mine), `list_playlist_items`, `list_subscriptions` (non-mine), `list_comment_threads`, `list_comments`, `list_channel_sections` (non-mine), `list_video_categories`, `list_activities` (non-mine) | OAuth `youtube.readonly` OR API key |
| Own resources (`mine=true`) | off | `get_my_channel`, `list_my_uploads`, `list_channels` (mine), `list_playlists` (mine), `list_subscriptions` (mine), `list_channel_sections` (mine), `list_activities` (mine), `get_video_ratings`, `list_playlist_images`, `list_live_broadcasts`, `list_live_streams`, `list_live_chat_messages`, `list_live_chat_moderators`, `list_super_chat_events` | OAuth `youtube.readonly` only |
| Manage account | off | `update_video`, `rate_video`, `report_video_abuse`, `delete_video`, `create_playlist`, `update_playlist`, `delete_playlist`, `add_playlist_item`, `update_playlist_item`, `delete_playlist_item`, `delete_playlist_image`, `subscribe`, `unsubscribe`, `update_channel`, `create_channel_section`, `update_channel_section`, `delete_channel_section`, `unset_watermark` | OAuth `youtube` |
| Live streaming | off | `create_live_broadcast`, `update_live_broadcast`, `delete_live_broadcast`, `bind_live_broadcast`, `transition_live_broadcast`, `insert_live_cuepoint`, `create_live_stream`, `update_live_stream`, `delete_live_stream`, `send_live_chat_message`, `create_live_chat_poll`, `close_live_chat_poll`, `delete_live_chat_message`, `add_live_chat_moderator`, `remove_live_chat_moderator`, `ban_live_chat_user`, `unban_live_chat_user` | OAuth `youtube` |
| Comments and captions | off | `list_channel_comment_threads`, `list_captions`, `create_comment_thread`, `reply_to_comment`, `update_comment`, `set_comment_moderation_status`, `delete_comment`, `download_caption`, `update_caption`, `delete_caption`, `upload_caption`, `replace_caption` | OAuth `youtube.force-ssl` |

The public-reads bucket also lists `list_video_abuse_report_reasons`, `batch_get_video_stats`, `get_video_trainability`, `list_i18n_languages` and `list_i18n_regions`.

`list_comment_threads` and `list_comments` stay in the public-reads bucket so API-key credentials can read public comments. Google accepts only `youtube.force-ssl` OAuth tokens for comment reads, so OAuth tenants also need the comments and captions bucket granted.

`youtube.upload` and `youtubepartner` are not used.

## Verify method

**Probe:** `youtube.list_video_categories` with no params (`GET https://www.googleapis.com/youtube/v3/videoCategories?part=snippet&regionCode=US`). One read-only call that costs 1 quota unit and works in both credential modes. No other capability is tried if it fails.

**Credentials exercised:** the OAuth access token in `Authorization: Bearer`, or the stored `api_key` in the `key` query parameter when no access token is present.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` (revoked token, or API key disabled or referrer-restricted).
- 400 (for example an invalid API key) → `UPSTREAM_ERROR`.
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Quota is the dominant constraint.** 10,000 units/day default per Cloud project. `search.list` alone is 100 units — 100 searches/day exhausts the budget. Every other read in this connector is 1-2 units. Quota usage is **not surfaced in response headers** — track at the policy layer by counting `search.list` calls separately.
- **Quota refreshes at midnight Pacific Time** (not UTC, not per-user) — operators in other time zones see the reset at a moving wall-clock hour.
- **`part` directly affects quota cost** on some endpoints (e.g. requesting `contentDetails` on `videos.list` doesn't increase cost in v3, but historically did — the official docs warn this could change). Recommend documenting "request the narrowest part set you need" to agents.
- **`search.list` results are best-effort, not exhaustive.** The `q` param is broad free-text; the response is sorted by relevance and capped — pagination via `nextPageToken` is bounded (typically <500 total results regardless of `pageInfo.totalResults`).
- **OAuth vs API-key precedence.** Adapter prefers `access_token` when both are present. `require_oauth=True` capabilities (`get_my_channel`, `list_my_uploads`, and the `mine=true` branches of `list_channels` / `list_playlists` / `list_subscriptions`) reject API-key-only credentials at runtime with `BAD_REQUEST`.
- **Composite `list_my_uploads`** issues two API calls; both count against quota (1 + 1 = 2 units). Adapter caches nothing — the uploads playlist ID is re-fetched per call. Future optimisation: cache the per-token uploads playlist ID.
- **`channel_id`, `video_id` are runtime opaque.** No `x-enum-from` binding — they come from a prior search/list response or operator paste. The only resolver binding is `playlist_id` → `list_playlists`.
- **`for_username` is mostly deprecated.** Modern channels use `forHandle` (e.g. `@MrBeast`); `forUsername` only matches legacy YouTube accounts that never set a handle.
- **`safe_search` defaults to `moderate`** server-side; agents that need unfiltered results must pass `none` explicitly.

