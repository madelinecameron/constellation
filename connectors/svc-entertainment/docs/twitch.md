# Twitch Connector Spec

**Provider ID:** `twitch`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** U=4 A=5 S=5 (M=14) — chat, follows, stream control; live state agents can't get elsewhere
**Status:** Spec draft — 2026-05-29

## Summary
Read the user's Twitch follows, live status, chat, and channel info; write chat messages, manage stream metadata, run polls/predictions, and clip moments. Gives an agent a window into a uniquely live, ephemeral medium.

## Provider config

```go
"twitch": {
    ID:              "twitch",
    DisplayName:     "Twitch",
    Description:     "Read your Twitch follows and chat; update channel info, run polls, send chat messages, and clip streams",
    Category:        CategoryCommunication,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://id.twitch.tv/oauth2/authorize",
    TokenURL:        "https://id.twitch.tv/oauth2/token",
    ClientIDEnv:     "TWITCH_CLIENT_ID",
    ClientSecretEnv: "TWITCH_CLIENT_SECRET",
    // Twitch requires force_verify=true to re-prompt scope changes; without it
    // users silently keep stale scopes. Optional but recommended for v1.
    AdditionalAuthParams: map[string]string{
        "force_verify": "true",
    },
},
```

## Auth setup (operator notes)

1. Register an app at https://dev.twitch.tv/console/apps. Set category "Application Integration".
2. Add `https://<constellation-host>/v1/integrations/twitch/connect/callback` to OAuth Redirect URLs.
3. Populate `TWITCH_CLIENT_ID` and `TWITCH_CLIENT_SECRET`.
4. Twitch requires `Client-Id: <client_id>` header on every Helix API call in addition to the bearer token. The adapter MUST read the client ID from env at startup and inject it on every request.
5. Scope delimiter: space (default).

## Capabilities

All Helix endpoints sit under `https://api.twitch.tv/helix/...`. Many take `broadcaster_id` — a per-user resolver is essential.

### `twitch.get_me`
- **Description:** Identity of the signed-in Twitch user.
- **HTTP:** `GET https://api.twitch.tv/helix/users`
- **Parameter schema:** `{"type": "object"}`
- **Required scopes:** `["user:read:email"]` (optional — `user:read:email` adds the email field; without it everything else still works)
- **Returns:** `{ id, login, display_name, broadcaster_type, view_count, created_at, email? }`

### `twitch.search_channels`
- **Description:** Search Twitch channels by name. Resolver for any `broadcaster_id` field.
- **HTTP:** `GET https://api.twitch.tv/helix/search/channels?query={q}&first={n}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"query": {"type": "string"}, "live_only": {"type": "boolean", "default": false}, "first": {"type": "integer", "default": 20, "maximum": 100}, "after": {"type": "string"}}, "required": ["query"]}
  ```
- **Returns:** `{ channels: [{id, broadcaster_login, display_name, is_live, game_id, game_name}], cursor }`

### `twitch.list_followed_channels`
- **Description:** Channels the signed-in user follows.
- **HTTP:** `GET https://api.twitch.tv/helix/channels/followed?user_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string", "description": "Filter to one followed channel"}, "first": {"type": "integer", "default": 20, "maximum": 100}, "after": {"type": "string"}}}
  ```
- **Required scopes:** `["user:read:follows"]`
- **Returns:** `{ follows: [{broadcaster_id, broadcaster_login, broadcaster_name, followed_at}], cursor }`

### `twitch.list_followed_streams`
- **Description:** Of the channels the user follows, which are live right now.
- **HTTP:** `GET https://api.twitch.tv/helix/streams/followed?user_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"first": {"type": "integer", "default": 100, "maximum": 100}, "after": {"type": "string"}}}
  ```
- **Required scopes:** `["user:read:follows"]`
- **Returns:** `{ streams: [{id, user_id, user_login, game_name, title, viewer_count, started_at, language, thumbnail_url, tags}], cursor }`

### `twitch.get_channel_info`
- **Description:** Read channel-level metadata (current title, game, language, tags).
- **HTTP:** `GET https://api.twitch.tv/helix/channels?broadcaster_id={id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "broadcaster_id": {
        "type": "string",
        "x-enum-from": "twitch.search_channels",
        "x-enum-value-path": "$.channels[*].id",
        "x-enum-label-path": "$.channels[*].display_name",
        "x-enum-search-param": "query",
        "x-enum-has-more-path": "$.cursor"
      }
    },
    "required": ["broadcaster_id"]
  }
  ```
- **Returns:** `{ broadcaster_id, broadcaster_login, broadcaster_name, game_id, game_name, title, broadcaster_language, tags, content_classification_labels, is_branded_content }`

### `twitch.update_channel_info`
- **Description:** Update the signed-in user's stream title, game, language, or tags.
- **HTTP:** `PATCH https://api.twitch.tv/helix/channels?broadcaster_id={me}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "title": {"type": "string", "maxLength": 140},
      "game_id": {"type": "string", "description": "From twitch.search_categories"},
      "broadcaster_language": {"type": "string", "description": "ISO 639-1 code"},
      "tags": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
      "content_classification_labels": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "string", "enum": ["DebatedSocialIssuesAndPolitics", "DrugsIntoxication", "Gambling", "ProfanityVulgarity", "SexualThemes", "ViolentGraphic"]}, "is_enabled": {"type": "boolean"}}, "required": ["id", "is_enabled"]}},
      "is_branded_content": {"type": "boolean"},
      "delay": {"type": "integer", "minimum": 0, "maximum": 900, "description": "Partners only"}
    }
  }
  ```
- **Required scopes:** `["channel:manage:broadcast"]`
- **Returns:** `{ ok: true }`

### `twitch.search_categories`
- **Description:** Search game/category IDs (for `update_channel_info`).
- **HTTP:** `GET https://api.twitch.tv/helix/search/categories?query={q}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"query": {"type": "string"}, "first": {"type": "integer", "default": 20, "maximum": 100}}, "required": ["query"]}
  ```
- **Returns:** `{ categories: [{id, name, box_art_url}] }`

### `twitch.get_stream`
- **Description:** Fetch the live-stream snapshot for one or more channels.
- **HTTP:** `GET https://api.twitch.tv/helix/streams?user_id={id}` (or `user_login=`)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "user_id": {
        "type": "string",
        "x-enum-from": "twitch.search_channels",
        "x-enum-value-path": "$.channels[*].id",
        "x-enum-label-path": "$.channels[*].display_name",
        "x-enum-search-param": "query"
      },
      "user_login": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ stream: {id, user_id, game_name, type, title, viewer_count, started_at, thumbnail_url, language} | null }`

### `twitch.send_chat_message`
- **Description:** Send a message to a channel's chat as the signed-in user.
- **HTTP:** `POST https://api.twitch.tv/helix/chat/messages`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "broadcaster_id": {
        "type": "string",
        "x-enum-from": "twitch.list_followed_channels",
        "x-enum-value-path": "$.follows[*].broadcaster_id",
        "x-enum-label-path": "$.follows[*].broadcaster_name"
      },
      "message": {"type": "string", "maxLength": 500},
      "reply_parent_message_id": {"type": "string"}
    },
    "required": ["broadcaster_id", "message"]
  }
  ```
- **Required scopes:** `["user:write:chat"]` (Twitch added unified chat-send under this scope in 2024)
- **Returns:** `{ message_id, is_sent, drop_reason }`

### `twitch.get_chatters`
- **Description:** Who is currently in chat (channel moderator-and-up only).
- **HTTP:** `GET https://api.twitch.tv/helix/chat/chatters?broadcaster_id={id}&moderator_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}, "first": {"type": "integer", "default": 100, "maximum": 1000}, "after": {"type": "string"}}, "required": ["broadcaster_id"]}
  ```
- **Required scopes:** `["moderator:read:chatters"]`
- **Returns:** `{ chatters: [{user_id, user_login, user_name}], total, cursor }`

### `twitch.list_clips`
- **Description:** List recent clips for a channel.
- **HTTP:** `GET https://api.twitch.tv/helix/clips?broadcaster_id={id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}, "game_id": {"type": "string"}, "started_at": {"type": "string", "format": "date-time"}, "ended_at": {"type": "string", "format": "date-time"}, "first": {"type": "integer", "default": 20, "maximum": 100}, "after": {"type": "string"}}}
  ```
- **Returns:** `{ clips: [{id, url, embed_url, title, view_count, created_at, duration, vod_offset, thumbnail_url}], cursor }`

### `twitch.create_clip`
- **Description:** Create a clip of the current live moment on a channel.
- **HTTP:** `POST https://api.twitch.tv/helix/clips?broadcaster_id={id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}, "title": {"type": "string", "maxLength": 140}, "duration": {"type": "number", "minimum": 5, "maximum": 60}, "has_delay": {"type": "boolean", "description": "Deprecated, not sent"}}, "required": ["broadcaster_id"]}
  ```
- **Required scopes:** `["clips:edit"]`
- **Returns:** `{ id, edit_url }` (clip is processed async — fetch via list_clips)

### `twitch.list_videos`
- **Description:** Past broadcasts / highlights / uploads for a channel.
- **HTTP:** `GET https://api.twitch.tv/helix/videos?user_id={id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"user_id": {"type": "string"}, "type": {"type": "string", "enum": ["all", "archive", "highlight", "upload"], "default": "archive"}, "period": {"type": "string", "enum": ["all", "day", "week", "month"]}, "sort": {"type": "string", "enum": ["time", "views", "trending"], "default": "time"}, "first": {"type": "integer", "default": 20, "maximum": 100}, "after": {"type": "string"}}, "required": ["user_id"]}
  ```
- **Returns:** `{ videos: [...], cursor }`

### `twitch.create_poll`
- **Description:** Start a Twitch poll on the user's channel.
- **HTTP:** `POST https://api.twitch.tv/helix/polls`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"title": {"type": "string", "maxLength": 60}, "choices": {"type": "array", "items": {"type": "object", "properties": {"title": {"type": "string", "maxLength": 25}}, "required": ["title"]}, "minItems": 2, "maxItems": 5}, "duration": {"type": "integer", "minimum": 15, "maximum": 1800, "description": "Seconds"}, "channel_points_voting_enabled": {"type": "boolean", "default": false}, "channel_points_per_vote": {"type": "integer", "minimum": 1, "maximum": 1000000}}, "required": ["title", "choices", "duration"]}
  ```
- **Required scopes:** `["channel:manage:polls"]`
- **Returns:** `{ id, status, started_at }`

### `twitch.end_poll`
- **Description:** End or archive a running poll.
- **HTTP:** `PATCH https://api.twitch.tv/helix/polls`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string"}, "status": {"type": "string", "enum": ["TERMINATED", "ARCHIVED"]}}, "required": ["id", "status"]}
  ```
- **Required scopes:** `["channel:manage:polls"]`
- **Returns:** `{ id, status, choices }`

### `twitch.create_prediction`
- **Description:** Start a Channel Points prediction on the user's channel.
- **HTTP:** `POST https://api.twitch.tv/helix/predictions`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"title": {"type": "string", "maxLength": 45}, "outcomes": {"type": "array", "items": {"type": "object", "properties": {"title": {"type": "string", "maxLength": 25}}, "required": ["title"]}, "minItems": 2, "maxItems": 10}, "prediction_window": {"type": "integer", "minimum": 30, "maximum": 1800}}, "required": ["title", "outcomes", "prediction_window"]}
  ```
- **Required scopes:** `["channel:manage:predictions"]`
- **Returns:** `{ id, status, outcomes }`

### `twitch.end_prediction`
- **Description:** Resolve, cancel, or lock a prediction.
- **HTTP:** `PATCH https://api.twitch.tv/helix/predictions`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string"}, "status": {"type": "string", "enum": ["RESOLVED", "CANCELED", "LOCKED"]}, "winning_outcome_id": {"type": "string", "description": "Required when status=RESOLVED"}}, "required": ["id", "status"]}
  ```
- **Required scopes:** `["channel:manage:predictions"]`
- **Returns:** `{ id, status }`

### `twitch.list_subscribers`
- **Description:** Subscribers to the user's channel (broadcaster-only).
- **HTTP:** `GET https://api.twitch.tv/helix/subscriptions?broadcaster_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"user_id": {"type": "string", "description": "Filter to one specific subscriber"}, "first": {"type": "integer", "default": 20, "maximum": 100}, "after": {"type": "string"}}}
  ```
- **Required scopes:** `["channel:read:subscriptions"]`
- **Returns:** `{ subscribers: [{user_id, user_login, user_name, tier, is_gift, gifter_login}], total, points, cursor }`

### `twitch.get_users`
- **Description:** Look up one or more Twitch users by id or login (bulk).
- **HTTP:** `GET https://api.twitch.tv/helix/users?id=...&login=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}, "maxItems": 100}, "logins": {"type": "array", "items": {"type": "string"}, "maxItems": 100}}}
  ```
- **Returns:** `{ users: [...] }`

### `twitch.list_top_streams`
- **Description:** Top live streams across Twitch (or filtered by game/language).
- **HTTP:** `GET https://api.twitch.tv/helix/streams`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"game_id": {"type": "string"}, "language": {"type": "array", "items": {"type": "string"}}, "type": {"type": "string", "enum": ["all", "live"], "default": "live"}, "first": {"type": "integer", "default": 20, "maximum": 100}, "after": {"type": "string"}}}
  ```
- **Returns:** `{ streams: [...], cursor }`

### `twitch.list_top_games`
- **Description:** Most-watched games right now.
- **HTTP:** `GET https://api.twitch.tv/helix/games/top`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"first": {"type": "integer", "default": 20, "maximum": 100}, "after": {"type": "string"}}}
  ```
- **Returns:** `{ games: [{id, name, box_art_url}], cursor }`

### `twitch.get_games`
- **Description:** Resolve games by ID or name.
- **HTTP:** `GET https://api.twitch.tv/helix/games`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}}, "names": {"type": "array", "items": {"type": "string"}}, "igdb_ids": {"type": "array", "items": {"type": "string"}}}}
  ```
- **Returns:** `{ games: [...] }`

### `twitch.get_videos`
- **Description:** Look up videos directly by ID (complement to `list_videos`).
- **HTTP:** `GET https://api.twitch.tv/helix/videos`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}, "maxItems": 100}}, "required": ["ids"]}
  ```
- **Returns:** `{ videos: [...] }`

### `twitch.get_channel_emotes`
- **Description:** Custom emotes for a broadcaster.
- **HTTP:** `GET https://api.twitch.tv/helix/chat/emotes?broadcaster_id={id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}}, "required": ["broadcaster_id"]}
  ```
- **Returns:** `{ emotes: [...] }`

### `twitch.get_global_emotes`
- **Description:** Global Twitch emotes.
- **HTTP:** `GET https://api.twitch.tv/helix/chat/emotes/global`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ emotes: [...] }`

### `twitch.get_chat_badges`
- **Description:** Chat badge sets for a broadcaster (or global).
- **HTTP:** `GET https://api.twitch.tv/helix/chat/badges?broadcaster_id={id}` (or `/badges/global`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string", "description": "Omit for global badges"}}}
  ```
- **Returns:** `{ badge_sets: [...] }`

### `twitch.get_cheermotes`
- **Description:** Cheermotes available to a channel (or default set).
- **HTTP:** `GET https://api.twitch.tv/helix/bits/cheermotes?broadcaster_id={id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}}}
  ```
- **Returns:** `{ cheermotes: [...] }`

### `twitch.get_bits_leaderboard`
- **Description:** Cheering leaderboard for the signed-in broadcaster.
- **HTTP:** `GET https://api.twitch.tv/helix/bits/leaderboard`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"count": {"type": "integer", "default": 10, "maximum": 100}, "period": {"type": "string", "enum": ["day", "week", "month", "year", "all"], "default": "all"}, "started_at": {"type": "string", "format": "date-time"}, "user_id": {"type": "string"}}}
  ```
- **Required scopes:** `["bits:read"]`
- **Returns:** `{ leaders: [...], total, date_range }`

### `twitch.list_channel_followers`
- **Description:** Users who follow the signed-in broadcaster.
- **HTTP:** `GET https://api.twitch.tv/helix/channels/followers?broadcaster_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"user_id": {"type": "string", "description": "Filter to one user"}, "first": {"type": "integer", "default": 20, "maximum": 100}, "after": {"type": "string"}}}
  ```
- **Required scopes:** `["moderator:read:followers"]`
- **Returns:** `{ followers: [...], total, cursor }`

### `twitch.get_stream_schedule`
- **Description:** Read a broadcaster's stream schedule.
- **HTTP:** `GET https://api.twitch.tv/helix/schedule?broadcaster_id={id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}, "id": {"type": "array", "items": {"type": "string"}}, "start_time": {"type": "string", "format": "date-time"}, "first": {"type": "integer", "default": 20, "maximum": 25}, "after": {"type": "string"}}, "required": ["broadcaster_id"]}
  ```
- **Returns:** `{ schedule: {...}, cursor }`

### `twitch.update_stream_schedule`
- **Description:** Add/update/remove segments in the signed-in broadcaster's schedule.
- **HTTP:** `PATCH https://api.twitch.tv/helix/schedule/settings` (and `/schedule/segment` for segments)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"is_vacation_enabled": {"type": "boolean"}, "vacation_start_time": {"type": "string", "format": "date-time"}, "vacation_end_time": {"type": "string", "format": "date-time"}, "timezone": {"type": "string"}}}
  ```
- **Required scopes:** `["channel:manage:schedule"]`
- **Returns:** `{ ok: true }`

### `twitch.get_channel_goals`
- **Description:** Active creator goals (followers, subs, etc.) for the broadcaster.
- **HTTP:** `GET https://api.twitch.tv/helix/goals?broadcaster_id={me}`
- **Parameter schema:** `{"type": "object"}`
- **Required scopes:** `["channel:read:goals"]`
- **Returns:** `{ goals: [...] }`

### `twitch.get_hype_train_events`
- **Description:** Current/most-recent Hype Train state for the broadcaster.
- **HTTP:** `GET https://api.twitch.tv/helix/hypetrain/events?broadcaster_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"first": {"type": "integer", "default": 1, "maximum": 100}, "id": {"type": "string"}}}
  ```
- **Required scopes:** `["channel:read:hype_train"]`
- **Returns:** `{ events: [...] }`

### `twitch.start_raid`
- **Description:** Raid another channel from the signed-in broadcaster.
- **HTTP:** `POST https://api.twitch.tv/helix/raids?from_broadcaster_id={me}&to_broadcaster_id={target}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"to_broadcaster_id": {"type": "string"}}, "required": ["to_broadcaster_id"]}
  ```
- **Required scopes:** `["channel:manage:raids"]`
- **Returns:** `{ created_at, is_mature }`

### `twitch.cancel_raid`
- **Description:** Cancel a pending raid.
- **HTTP:** `DELETE https://api.twitch.tv/helix/raids?broadcaster_id={me}`
- **Parameter schema:** `{"type": "object"}`
- **Required scopes:** `["channel:manage:raids"]`
- **Returns:** `{ ok: true }`

### `twitch.send_shoutout`
- **Description:** Send a Twitch shoutout to another channel (raid-lite).
- **HTTP:** `POST https://api.twitch.tv/helix/chat/shoutouts?from_broadcaster_id={me}&to_broadcaster_id={target}&moderator_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"to_broadcaster_id": {"type": "string"}}, "required": ["to_broadcaster_id"]}
  ```
- **Required scopes:** `["moderator:manage:shoutouts"]`
- **Returns:** `{ ok: true }`

## Scope options (OAuth only)

| Scope | Label | Enables |
|---|---|---|
| `user:read:email` | Read your account email | `twitch.get_me` (email field) |
| `user:read:follows` | See who you follow | `twitch.list_followed_channels`, `twitch.list_followed_streams` |
| `user:write:chat` | Send chat messages | `twitch.send_chat_message` |
| `channel:read:subscriptions` | Read your subscribers | `twitch.list_subscribers` |
| `channel:manage:broadcast` | Update your stream title, game, tags, and markers | `twitch.update_channel_info`, `twitch.create_stream_marker` |
| `channel:manage:polls` | Run polls on your channel | `twitch.create_poll`, `twitch.end_poll` |
| `channel:manage:predictions` | Run predictions on your channel | `twitch.create_prediction`, `twitch.end_prediction` |
| `clips:edit` | Create clips | `twitch.create_clip` |
| `moderator:read:chatters` | See who's in chat (mod only) | `twitch.get_chatters` |
| `moderator:read:followers` | Read your channel's followers (mod only) | `twitch.list_channel_followers` |
| `moderator:manage:shoutouts` | Send shoutouts (mod only) | `twitch.send_shoutout` |
| `channel:manage:schedule` | Update your stream schedule | `twitch.update_stream_schedule`, `twitch.create_schedule_segment`, `twitch.update_schedule_segment`, `twitch.delete_schedule_segment` |
| `channel:manage:raids` | Start/cancel raids | `twitch.start_raid`, `twitch.cancel_raid` |
| `channel:read:goals` | Read your creator goals | `twitch.get_channel_goals` |
| `channel:read:hype_train` | Read your Hype Train events | `twitch.get_hype_train_events`, `twitch.get_hype_train_status` |
| `bits:read` | Read your bits leaderboard and Power-ups | `twitch.get_bits_leaderboard`, `twitch.list_custom_power_ups` |
| `moderation:read` | Read moderators, bans, and AutoMod checks | `twitch.list_moderators`, `twitch.list_banned_users`, `twitch.check_automod_status` |
| `moderator:manage:automod` | Approve or deny held messages | `twitch.manage_held_automod_message` |
| `moderator:read:automod_settings` | Read AutoMod settings | `twitch.get_automod_settings` |
| `moderator:manage:automod_settings` | Change AutoMod settings | `twitch.update_automod_settings` |
| `moderator:read:unban_requests` | Read unban requests | `twitch.list_unban_requests` |
| `moderator:manage:unban_requests` | Resolve unban requests | `twitch.resolve_unban_request` |
| `moderator:read:blocked_terms` | Read blocked terms | `twitch.list_blocked_terms` |
| `moderator:manage:blocked_terms` | Manage blocked terms | `twitch.add_blocked_term`, `twitch.remove_blocked_term` |
| `user:read:moderated_channels` | See channels you moderate | `twitch.list_moderated_channels` |
| `channel:manage:moderators` | Add or remove your moderators | `twitch.add_moderator`, `twitch.remove_moderator` |
| `channel:read:vips` | See your VIPs | `twitch.list_vips` |
| `channel:manage:vips` | Add or remove your VIPs | `twitch.add_vip`, `twitch.remove_vip` |
| `moderator:read:shield_mode` | Read Shield Mode status | `twitch.get_shield_mode_status` |
| `moderator:manage:shield_mode` | Turn Shield Mode on or off | `twitch.update_shield_mode_status` |
| `moderator:manage:warnings` | Warn chat users | `twitch.warn_chat_user` |
| `moderator:manage:suspicious_users` | Flag suspicious chat users | `twitch.add_suspicious_user`, `twitch.remove_suspicious_user` |
| `user:read:emotes` | See emotes you can use | `twitch.list_user_emotes` |
| `moderator:manage:announcements` | Post chat announcements | `twitch.send_chat_announcement` |
| `moderator:read:chat_messages` | Read the pinned chat message | `twitch.get_pinned_chat_message` |
| `moderator:manage:chat_messages` | Delete and pin chat messages | `twitch.delete_chat_message`, `twitch.pin_chat_message`, `twitch.update_pinned_chat_message`, `twitch.unpin_chat_message` |
| `user:manage:chat_color` | Change your chat name color | `twitch.update_chat_color` |
| `channel:read:redemptions` | Read your Channel Points rewards and redemptions | `twitch.list_custom_rewards`, `twitch.list_custom_reward_redemptions` |
| `channel:manage:redemptions` | Manage your Channel Points rewards | `twitch.create_custom_reward`, `twitch.update_custom_reward`, `twitch.delete_custom_reward`, `twitch.update_redemption_status` |
| `channel:read:editors` | See your channel editors | `twitch.list_channel_editors` |
| `channel:read:ads` | Read your ad schedule | `twitch.get_ad_schedule` |
| `channel:edit:commercial` | Run ads on your stream | `twitch.start_commercial` |
| `channel:manage:ads` | Snooze your ads | `twitch.snooze_next_ad` |
| `analytics:read:extensions` | Read your extension analytics | `twitch.get_extension_analytics` |
| `analytics:read:games` | Read your game analytics | `twitch.get_game_analytics` |
| `channel:read:charity` | Read your charity campaign | `twitch.get_charity_campaign`, `twitch.list_charity_donations` |
| `editor:manage:clips` | Clip and download clips from channels you edit | `twitch.create_clip_from_vod`, `twitch.get_clip_downloads` |
| `channel:manage:videos` | Delete your videos | `twitch.delete_videos` |
| `channel:read:polls` | Read your polls | `twitch.list_polls` |
| `channel:read:predictions` | Read your predictions | `twitch.list_predictions` |
| `user:read:subscriptions` | Check your own subscriptions | `twitch.check_user_subscription` |
| `user:edit` | Edit your channel description | `twitch.update_user_description` |
| `user:read:blocked_users` | See users you blocked | `twitch.list_blocked_users` |
| `user:manage:blocked_users` | Block and unblock users | `twitch.block_user`, `twitch.unblock_user` |
| `user:read:broadcast` | Read your extensions and stream markers | `twitch.list_user_extensions`, `twitch.list_stream_markers` (also adds in-development extensions to `twitch.get_user_active_extensions`) |
| `user:edit:broadcast` | Change your active extensions | `twitch.update_user_extensions` |
| `user:manage:whispers` | Send whispers | `twitch.send_whisper` |
| `moderator:manage:banned_users` | Ban and unban chat users | `twitch.ban_user`, `twitch.unban_user` |
| `moderator:manage:chat_settings` | Change chat settings | `twitch.update_chat_settings` |
| `moderator:read:guest_star` | Read Guest Star settings, sessions, and invites | `twitch.get_guest_star_settings`, `twitch.get_guest_star_session`, `twitch.list_guest_star_invites` |
| `moderator:manage:guest_star` | Manage Guest Star invites and slots | `twitch.send_guest_star_invite`, `twitch.delete_guest_star_invite`, `twitch.assign_guest_star_slot`, `twitch.update_guest_star_slot`, `twitch.delete_guest_star_slot`, `twitch.update_guest_star_slot_settings` |
| `channel:manage:guest_star` | Run Guest Star on your channel | `twitch.update_guest_star_settings`, `twitch.create_guest_star_session`, `twitch.end_guest_star_session` |

## Verify method

**Probe:** `twitch.get_me` (`GET https://api.twitch.tv/helix/users`). Exposed as a tool capability and reused as the verify hook — cheapest identity probe Helix publishes.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer` AND the required `Client-Id: <client_id>` header (without it, Helix returns 401 even with a valid token — common pitfall). Standard `FlowGenericOAuth2` refresh runs before verify; Twitch access tokens last ~4h and refresh-token rotation is one-shot (the response can return a new refresh token; persist it).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect" (token expired and refresh failed, or user revoked the grant).
- 403 → `INVALID_TOKEN` (scope downgrade).
- 429 → `RATE_LIMITED` (transient; Twitch returns `Ratelimit-Reset`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **`Client-Id` header REQUIRED** on every Helix call alongside `Authorization: Bearer <token>`. Without it, 401.
- **Access tokens expire ~4 hours.** Refresh tokens are issued only if the app is configured for "OAuth Authorization Code". One-shot rotation: the refresh response can return a new refresh token; persist it.
- **Helix vs old Kraken/IRC.** Use Helix (REST). IRC chat is a separate protocol and outside scope; chat send/receive via Helix `chat/messages` shipped 2024 and replaces direct IRC for most use cases.
- **EventSub for push.** Long-poll equivalents are not available — if real-time follow/sub events are needed later, EventSub WebSocket is the path. Out of scope for v1.
- **Rate limits:** 800 points / min per client ID at the app level, plus per-user limits. Helix returns `Ratelimit-Remaining` / `Ratelimit-Reset` headers.
- **Pagination:** cursor-based via `pagination.cursor` in response, passed back as `after`.
- **Chat send drop reasons.** `send_chat_message` returns `is_sent: false` plus a `drop_reason` (slow mode, sub-only, banned). Surface the reason rather than translating to error — agents want to know.
- **Moderator endpoints** require the broadcaster to grant the signed-in user mod status on their channel; for own-channel moderation actions, `moderator_id = broadcaster_id`.
- **Channel Points.** Rewards and redemptions can only be changed by the client ID that created the reward. See the Channel Points table under API coverage additions.

## Capabilities (moderation additions)

Helix moderation endpoints require both `moderator:*` scope and either broadcaster-of-own-channel context or an explicit mod grant on the target channel.

### `twitch.ban_user`
- **Description:** Ban or time-out a user from a channel's chat.
- **HTTP:** `POST https://api.twitch.tv/helix/moderation/bans?broadcaster_id={id}&moderator_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}, "user_id": {"type": "string"}, "duration": {"type": "integer", "minimum": 1, "maximum": 1209600, "description": "Seconds; omit for permanent ban"}, "reason": {"type": "string", "maxLength": 500}, "confirm": {"type": "boolean", "description": "Required for destructive action"}}, "required": ["broadcaster_id", "user_id", "confirm"]}
  ```
- **Required scopes:** `["moderator:manage:banned_users"]`
- **Destructive:** yes
- **Returns:** `{ broadcaster_id, moderator_id, user_id, created_at, end_time }`

### `twitch.unban_user`
- **Description:** Remove a chat ban or time-out.
- **HTTP:** `DELETE https://api.twitch.tv/helix/moderation/bans?broadcaster_id={id}&moderator_id={me}&user_id={target}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}, "user_id": {"type": "string"}, "confirm": {"type": "boolean"}}, "required": ["broadcaster_id", "user_id", "confirm"]}
  ```
- **Required scopes:** `["moderator:manage:banned_users"]`
- **Destructive:** yes
- **Returns:** `{ ok: true }`

### `twitch.delete_chat_message`
- **Description:** Delete a single chat message (or clear all messages when `message_id` omitted).
- **HTTP:** `DELETE https://api.twitch.tv/helix/moderation/chat?broadcaster_id={id}&moderator_id={me}&message_id={msg}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}, "message_id": {"type": "string"}, "confirm": {"type": "boolean"}}, "required": ["broadcaster_id", "confirm"]}
  ```
- **Required scopes:** `["moderator:manage:chat_messages"]`
- **Destructive:** yes
- **Returns:** `{ ok: true }`

### `twitch.update_chat_settings`
- **Description:** Update chat slow/sub-only/follower-only/emote-only/unique-chat settings.
- **HTTP:** `PATCH https://api.twitch.tv/helix/chat/settings?broadcaster_id={id}&moderator_id={me}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"broadcaster_id": {"type": "string"}, "slow_mode": {"type": "boolean"}, "slow_mode_wait_time": {"type": "integer"}, "follower_mode": {"type": "boolean"}, "follower_mode_duration": {"type": "integer"}, "subscriber_mode": {"type": "boolean"}, "emote_mode": {"type": "boolean"}, "unique_chat_mode": {"type": "boolean"}, "confirm": {"type": "boolean"}}, "required": ["broadcaster_id", "confirm"]}
  ```
- **Required scopes:** `["moderator:manage:chat_settings"]`
- **Destructive:** yes
- **Returns:** `{ settings: {...} }`

## Capabilities (API coverage additions)

Compact reference for capabilities added to cover the rest of Helix. Full
parameter schemas live in `connector-twitch/capabilities.py`. "me" means the
signed-in user's ID, resolved via `GET /helix/users`; it is never a parameter.

### Moderation

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `twitch.check_automod_status` | `POST /moderation/enforcements/status?broadcaster_id={me}` | `moderation:read` | no |
| `twitch.manage_held_automod_message` | `POST /moderation/automod/message` (body `user_id={me}`) | `moderator:manage:automod` | yes |
| `twitch.get_automod_settings` | `GET /moderation/automod/settings?broadcaster_id&moderator_id={me}` | `moderator:read:automod_settings` | no |
| `twitch.update_automod_settings` | `PUT /moderation/automod/settings?broadcaster_id&moderator_id={me}` | `moderator:manage:automod_settings` | yes |
| `twitch.list_banned_users` | `GET /moderation/banned?broadcaster_id={me}` | `moderation:read` | no |
| `twitch.list_unban_requests` | `GET /moderation/unban_requests?broadcaster_id&moderator_id={me}&status` | `moderator:read:unban_requests` | no |
| `twitch.resolve_unban_request` | `PATCH /moderation/unban_requests` | `moderator:manage:unban_requests` | yes |
| `twitch.list_blocked_terms` | `GET /moderation/blocked_terms` | `moderator:read:blocked_terms` | no |
| `twitch.add_blocked_term` | `POST /moderation/blocked_terms` | `moderator:manage:blocked_terms` | yes |
| `twitch.remove_blocked_term` | `DELETE /moderation/blocked_terms` | `moderator:manage:blocked_terms` | yes |
| `twitch.list_moderated_channels` | `GET /moderation/channels?user_id={me}` | `user:read:moderated_channels` | no |
| `twitch.list_moderators` | `GET /moderation/moderators?broadcaster_id={me}` | `moderation:read` | no |
| `twitch.add_moderator` | `POST /moderation/moderators?broadcaster_id={me}&user_id` | `channel:manage:moderators` | yes |
| `twitch.remove_moderator` | `DELETE /moderation/moderators?broadcaster_id={me}&user_id` | `channel:manage:moderators` | yes |
| `twitch.list_vips` | `GET /channels/vips?broadcaster_id={me}` | `channel:read:vips` | no |
| `twitch.add_vip` | `POST /channels/vips?broadcaster_id={me}&user_id` | `channel:manage:vips` | yes |
| `twitch.remove_vip` | `DELETE /channels/vips?broadcaster_id={me}&user_id` | `channel:manage:vips` | yes |
| `twitch.get_shield_mode_status` | `GET /moderation/shield_mode` | `moderator:read:shield_mode` | no |
| `twitch.update_shield_mode_status` | `PUT /moderation/shield_mode` | `moderator:manage:shield_mode` | yes |
| `twitch.warn_chat_user` | `POST /moderation/warnings` | `moderator:manage:warnings` | yes |
| `twitch.add_suspicious_user` | `POST /moderation/suspicious_users` | `moderator:manage:suspicious_users` | yes |
| `twitch.remove_suspicious_user` | `DELETE /moderation/suspicious_users` | `moderator:manage:suspicious_users` | yes |

`update_automod_settings` is a full replace: omitted levels reset to 0. Send
`overall_level` or individual levels, never both (the adapter rejects mixes).

### Chat

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `twitch.get_emote_sets` | `GET /chat/emotes/set?emote_set_id=...` | none | no |
| `twitch.list_user_emotes` | `GET /chat/emotes/user?user_id={me}` | `user:read:emotes` | no |
| `twitch.get_chat_settings` | `GET /chat/settings?broadcaster_id[&moderator_id={me}]` | none | no |
| `twitch.get_shared_chat_session` | `GET /shared_chat/session?broadcaster_id` | none | no |
| `twitch.send_chat_announcement` | `POST /chat/announcements?broadcaster_id&moderator_id={me}` | `moderator:manage:announcements` | yes |
| `twitch.get_pinned_chat_message` | `GET /chat/pins?broadcaster_id&moderator_id={me}` | `moderator:read:chat_messages` | no |
| `twitch.pin_chat_message` | `PUT /chat/pins` | `moderator:manage:chat_messages` | yes |
| `twitch.update_pinned_chat_message` | `PATCH /chat/pins` | `moderator:manage:chat_messages` | yes |
| `twitch.unpin_chat_message` | `DELETE /chat/pins` | `moderator:manage:chat_messages` | yes |
| `twitch.get_user_chat_colors` | `GET /chat/color?user_id=...` | none | no |
| `twitch.update_chat_color` | `PUT /chat/color?user_id={me}&color` | `user:manage:chat_color` | yes |

`twitch.update_chat_settings` also accepts `non_moderator_chat_delay` and
`non_moderator_chat_delay_duration` (2, 4 or 6 seconds).

### Channel Points

Rewards and redemptions can only be changed by the app (client ID) that
created the reward; `list_custom_rewards` with `only_manageable_rewards=true`
shows which ones.

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `twitch.list_custom_rewards` | `GET /channel_points/custom_rewards?broadcaster_id={me}` | `channel:read:redemptions` | no |
| `twitch.create_custom_reward` | `POST /channel_points/custom_rewards?broadcaster_id={me}` | `channel:manage:redemptions` | yes |
| `twitch.update_custom_reward` | `PATCH /channel_points/custom_rewards?broadcaster_id={me}&id` | `channel:manage:redemptions` | yes |
| `twitch.delete_custom_reward` | `DELETE /channel_points/custom_rewards?broadcaster_id={me}&id` | `channel:manage:redemptions` | yes |
| `twitch.list_custom_reward_redemptions` | `GET /channel_points/custom_rewards/redemptions` | `channel:read:redemptions` | no |
| `twitch.update_redemption_status` | `PATCH /channel_points/custom_rewards/redemptions` | `channel:manage:redemptions` | yes |

### Channel editors, ads, analytics, charity, Power-ups, Hype Train

All of these act on the signed-in broadcaster (`broadcaster_id={me}`), except
analytics, which report on extensions or games the signed-in user owns.

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `twitch.list_channel_editors` | `GET /channels/editors` | `channel:read:editors` | no |
| `twitch.get_ad_schedule` | `GET /channels/ads` | `channel:read:ads` | no |
| `twitch.start_commercial` | `POST /channels/commercial` | `channel:edit:commercial` | yes |
| `twitch.snooze_next_ad` | `POST /channels/ads/schedule/snooze` | `channel:manage:ads` | yes |
| `twitch.get_extension_analytics` | `GET /analytics/extensions` | `analytics:read:extensions` | no |
| `twitch.get_game_analytics` | `GET /analytics/games` | `analytics:read:games` | no |
| `twitch.get_charity_campaign` | `GET /charity/campaigns` | `channel:read:charity` | no |
| `twitch.list_charity_donations` | `GET /charity/donations` | `channel:read:charity` | no |
| `twitch.list_custom_power_ups` | `GET /bits/custom_power_ups` | `bits:read` | no |
| `twitch.get_hype_train_status` | `GET /hypetrain/status` | `channel:read:hype_train` | no |

Twitch removed `GET /hypetrain/events` on 2026-02-05. `twitch.get_hype_train_events`
is kept so existing grants still resolve, but new callers should use
`twitch.get_hype_train_status`.

### Clips, videos, stream markers, schedule, polls, predictions, subscriptions

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `twitch.get_clips` | `GET /clips?id=...` | none | no |
| `twitch.create_clip_from_vod` | `POST /videos/clips?editor_id={me}&broadcaster_id&vod_id&vod_offset&duration&title` | `editor:manage:clips` | yes |
| `twitch.get_clip_downloads` | `GET /clips/downloads?editor_id={me}&broadcaster_id&clip_id=...` | `editor:manage:clips` | no |
| `twitch.delete_videos` | `DELETE /videos?id=...` | `channel:manage:videos` | yes |
| `twitch.create_stream_marker` | `POST /streams/markers` (body `user_id={me}`) | `channel:manage:broadcast` | yes |
| `twitch.list_stream_markers` | `GET /streams/markers?video_id` or `?user_id={me}` | `user:read:broadcast` | no |
| `twitch.get_schedule_icalendar` | `GET /schedule/icalendar?broadcaster_id` (returns `text/calendar`) | none | no |
| `twitch.create_schedule_segment` | `POST /schedule/segment?broadcaster_id={me}` | `channel:manage:schedule` | yes |
| `twitch.update_schedule_segment` | `PATCH /schedule/segment?broadcaster_id={me}&id` | `channel:manage:schedule` | yes |
| `twitch.delete_schedule_segment` | `DELETE /schedule/segment?broadcaster_id={me}&id` | `channel:manage:schedule` | yes |
| `twitch.list_polls` | `GET /polls?broadcaster_id={me}` | `channel:read:polls` | no |
| `twitch.list_predictions` | `GET /predictions?broadcaster_id={me}` | `channel:read:predictions` | no |
| `twitch.check_user_subscription` | `GET /subscriptions/user?broadcaster_id&user_id={me}` | `user:read:subscriptions` | no |

Additive parameters on existing capabilities: `create_clip` takes `title` and
`duration`; `list_clips` takes `is_featured`; `list_top_streams` takes
`user_ids` and `user_logins`. `check_user_subscription` maps Twitch's 404
("not subscribed") to `{subscribed: false}` instead of an error.

### Users, whispers, teams, content labels, extensions

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `twitch.update_user_description` | `PUT /users?description` | `user:edit` | yes |
| `twitch.list_blocked_users` | `GET /users/blocks?broadcaster_id={me}` | `user:read:blocked_users` | no |
| `twitch.block_user` | `PUT /users/blocks?target_user_id` | `user:manage:blocked_users` | yes |
| `twitch.unblock_user` | `DELETE /users/blocks?target_user_id` | `user:manage:blocked_users` | yes |
| `twitch.list_user_extensions` | `GET /users/extensions/list` | `user:read:broadcast` | no |
| `twitch.get_user_active_extensions` | `GET /users/extensions[?user_id]` | none (`user:read:broadcast` adds in-development extensions) | no |
| `twitch.update_user_extensions` | `PUT /users/extensions` (body `{data: {panel, overlay, component}}`) | `user:edit:broadcast` | yes |
| `twitch.send_whisper` | `POST /whispers?from_user_id={me}&to_user_id` | `user:manage:whispers` | yes |
| `twitch.list_channel_teams` | `GET /teams/channel?broadcaster_id` | none | no |
| `twitch.get_team` | `GET /teams?name` or `?id` | none | no |
| `twitch.list_content_classification_labels` | `GET /content_classification_labels[?locale]` | none | no |
| `twitch.list_extension_live_channels` | `GET /extensions/live?extension_id` | none | no |
| `twitch.get_released_extension` | `GET /extensions/released?extension_id` | none | no |

`GET /extensions/live` returns `pagination` as a bare string rather than an
object; the adapter normalizes both shapes into `cursor`.

### Guest Star (beta), game videos

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `twitch.list_game_videos` | `GET /videos?game_id[&language&period&sort&type&after&before]` | none | no |
| `twitch.get_guest_star_settings` | `GET /guest_star/channel_settings?broadcaster_id&moderator_id={me}` | `moderator:read:guest_star` | no |
| `twitch.update_guest_star_settings` | `PUT /guest_star/channel_settings?broadcaster_id={me}` (JSON body) | `channel:manage:guest_star` | yes |
| `twitch.get_guest_star_session` | `GET /guest_star/session?broadcaster_id&moderator_id={me}` | `moderator:read:guest_star` | no |
| `twitch.create_guest_star_session` | `POST /guest_star/session?broadcaster_id={me}` | `channel:manage:guest_star` | yes |
| `twitch.end_guest_star_session` | `DELETE /guest_star/session?broadcaster_id={me}&session_id` | `channel:manage:guest_star` | yes |
| `twitch.list_guest_star_invites` | `GET /guest_star/invites?broadcaster_id&moderator_id={me}&session_id` | `moderator:read:guest_star` | no |
| `twitch.send_guest_star_invite` | `POST /guest_star/invites?broadcaster_id&moderator_id={me}&session_id&guest_id` | `moderator:manage:guest_star` | yes |
| `twitch.delete_guest_star_invite` | `DELETE /guest_star/invites?broadcaster_id&moderator_id={me}&session_id&guest_id` | `moderator:manage:guest_star` | yes |
| `twitch.assign_guest_star_slot` | `POST /guest_star/slot?...&guest_id&slot_id` | `moderator:manage:guest_star` | yes |
| `twitch.update_guest_star_slot` | `PATCH /guest_star/slot?...&source_slot_id[&destination_slot_id]` | `moderator:manage:guest_star` | yes |
| `twitch.delete_guest_star_slot` | `DELETE /guest_star/slot?...&guest_id&slot_id[&should_reinvite_guest]` | `moderator:manage:guest_star` | yes |
| `twitch.update_guest_star_slot_settings` | `PATCH /guest_star/slot_settings?...&slot_id[&is_audio_enabled&is_video_enabled&is_live&volume]` | `moderator:manage:guest_star` | yes |

Twitch accepts any of `channel:read:guest_star`, `channel:manage:guest_star`,
`moderator:read:guest_star` or `moderator:manage:guest_star` on the read
endpoints, and `channel:manage:guest_star` or `moderator:manage:guest_star`
on the slot and invite writes. The capabilities declare the moderator scope,
which also covers the broadcaster on their own channel.
`get_guest_star_settings` drops `browser_source_token` from the response: it
authorizes the channel's browser source URLs.

Additive parameters on existing capabilities: `before` (previous-page cursor)
on `list_top_games`, `list_top_streams`, `list_clips`, `list_videos`,
`list_subscribers`, `list_banned_users` and `list_stream_markers`;
`search_categories` takes `after` and returns `cursor`. To send and pin a
chat message, call `send_chat_message` and then `pin_chat_message`; the
`pin` flag on Send Chat Message is not exposed because it needs a moderator
scope that `send_chat_message` grants do not cover.

`update_channel_info` sends `content_classification_labels` as
`{id, is_enabled}` objects, which is the shape Helix requires, and also takes
`is_branded_content` and `delay`. `create_clip` ignores `has_delay`: Twitch
dropped it from Create Clip.

### Not covered

| Helix area | Reason |
|---|---|
| Conduits, Get Authorization By User (confirmed app token only), Get Extension Transactions, Extension Bits products | App access token only; this connector holds a user token. |
| Extension configuration, PubSub, secrets, extension chat, Get Extensions | Extension JWT auth only. |
| EventSub subscriptions | Webhook and conduit transports need an app token; websocket transport needs a live socket session. |
| Drops entitlements | Needs a client that owns the game in a Drops organization. |
| Get Stream Key | Returns the broadcaster's stream key, which is credential material. |
| Get All Stream Tags, Get Stream Tags | Deprecated by Twitch in 2023. |
| Get Hype Train Events | Removed by Twitch on 2026-02-05 (existing capability kept, see above). |
