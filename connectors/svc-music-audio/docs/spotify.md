# Spotify Connector Spec

**Provider ID:** `spotify`
**Category:** `CategoryOther`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Read the current playback state; control playback (play, pause, skip) on the user's active device; list and modify the user's playlists; search the Spotify catalogue; read and modify the saved-tracks (liked songs) library. Bridges the "what is playing / what do I have saved" surface and the live remote-control surface in one connector.

## Provider config

```go
"spotify": {
    ID:              "spotify",
    DisplayName:     "Spotify",
    Description:     "Control playback and manage your Spotify library",
    Category:        CategoryOther,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://accounts.spotify.com/authorize",
    TokenURL:        "https://accounts.spotify.com/api/token",
    ClientIDEnv:     "SPOTIFY_CLIENT_ID",
    ClientSecretEnv: "SPOTIFY_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Create an application at https://developer.spotify.com/dashboard. New apps default to **Development Mode**, which caps installs to 25 explicitly-allowlisted user accounts. Submit for Extended Quota Mode when ready to onboard arbitrary users.
2. Add `https://<constellation-host>/v1/integrations/spotify/connect/callback` to the app's Redirect URIs (Spotify requires exact match including scheme and trailing-slash behaviour).
3. Populate `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET`.
4. Spotify scopes are **space-delimited**. Authorization Code with PKCE is preferred; the backend's generic OAuth2 flow handles it.
5. Playback control (`user-modify-playback-state`) **only works if the user has Spotify Premium** AND has an active Spotify Connect device. Free-tier users will receive 403 on play/pause/skip even with the scope granted.

## Capabilities

Base URL: `https://api.spotify.com/v1`. Playback control endpoints return `204 No Content` on success; the adapter normalises to `{status: "..."}`. Pagination is `limit` + `offset` except recently played (`after`/`before` ms timestamps) and followed artists (`after` artist ID cursor).

Every capability that changes playback, playlists, the library or follows is declared `destructive: true`. `device_id` params resolve from `spotify.list_devices` and `playlist_id` params from `spotify.get_playlists` via `x-enum-from`. IDs used in URL paths must be base62; URIs must match `spotify:<type>:<id>` for the types the capability accepts.

### Capability index

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `get_playback` | `GET /me/player` | `user-read-playback-state` | no |
| `list_devices` | `GET /me/player/devices` | `user-read-playback-state` | no |
| `get_queue` | `GET /me/player/queue` | `user-read-playback-state` | no |
| `get_currently_playing` | `GET /me/player/currently-playing` | `user-read-currently-playing` | no |
| `get_recently_played` | `GET /me/player/recently-played` | `user-read-recently-played` | no |
| `play` | `PUT /me/player/play` | `user-modify-playback-state` | yes |
| `pause` | `PUT /me/player/pause` | `user-modify-playback-state` | yes |
| `skip_next` | `POST /me/player/next` | `user-modify-playback-state` | yes |
| `skip_previous` | `POST /me/player/previous` | `user-modify-playback-state` | yes |
| `add_to_queue` | `POST /me/player/queue` | `user-modify-playback-state` | yes |
| `transfer_playback` | `PUT /me/player` | `user-modify-playback-state` | yes |
| `seek` | `PUT /me/player/seek` | `user-modify-playback-state` | yes |
| `set_repeat` | `PUT /me/player/repeat` | `user-modify-playback-state` | yes |
| `set_volume` | `PUT /me/player/volume` | `user-modify-playback-state` | yes |
| `set_shuffle` | `PUT /me/player/shuffle` | `user-modify-playback-state` | yes |
| `get_playlists` | `GET /me/playlists` | `playlist-read-private` | no |
| `get_playlist` | `GET /playlists/{id}` | `playlist-read-private` | no |
| `get_playlist_tracks` | `GET /playlists/{id}/items` | `playlist-read-private` | no |
| `get_playlist_cover` | `GET /playlists/{id}/images` | none | no |
| `check_following_playlist` | `GET /me/library/contains` (playlist URIs) | `playlist-read-private` | no |
| `create_playlist` | `POST /me/playlists` | `playlist-modify-private` | yes |
| `update_playlist` | `PUT /playlists/{id}` | `playlist-modify-private` | yes |
| `add_to_playlist` | `POST /playlists/{id}/items` | `playlist-modify-private` | yes |
| `remove_from_playlist` | `DELETE /playlists/{id}/items` | `playlist-modify-private` | yes |
| `reorder_playlist_items` | `PUT /playlists/{id}/items` (range body) | `playlist-modify-private` | yes |
| `replace_playlist_items` | `PUT /playlists/{id}/items` (uris body) | `playlist-modify-private` | yes |
| `follow_playlist` | `PUT /me/library` (playlist URIs) | `playlist-modify-public` | yes |
| `unfollow_playlist` | `DELETE /me/library` (playlist URIs) | `playlist-modify-public` | yes |
| `search` | `GET /search` | none | no |
| `get_album` | `GET /albums/{id}` | none | no |
| `get_album_tracks` | `GET /albums/{id}/tracks` | none | no |
| `get_artist` | `GET /artists/{id}` | none | no |
| `get_artist_albums` | `GET /artists/{id}/albums` | none | no |
| `get_track` | `GET /tracks/{id}` | none | no |
| `get_show` | `GET /shows/{id}` | none | no |
| `get_show_episodes` | `GET /shows/{id}/episodes` | none | no |
| `get_episode` | `GET /episodes/{id}` | none | no |
| `get_audiobook` | `GET /audiobooks/{id}` | none | no |
| `get_audiobook_chapters` | `GET /audiobooks/{id}/chapters` | none | no |
| `get_chapter` | `GET /chapters/{id}` | none | no |
| `get_saved_tracks` | `GET /me/tracks` | `user-library-read` | no |
| `get_saved_albums` | `GET /me/albums` | `user-library-read` | no |
| `get_saved_shows` | `GET /me/shows` | `user-library-read` | no |
| `get_saved_episodes` | `GET /me/episodes` | `user-library-read`, `user-read-playback-position` | no |
| `get_saved_audiobooks` | `GET /me/audiobooks` | `user-library-read` | no |
| `check_saved_items` | `GET /me/library/contains` | `user-library-read` | no |
| `save_tracks` | `PUT /me/library` (track URIs) | `user-library-modify` | yes |
| `remove_saved_tracks` | `DELETE /me/library` (track URIs) | `user-library-modify` | yes |
| `save_to_library` | `PUT /me/library` | `user-library-modify` | yes |
| `remove_from_library` | `DELETE /me/library` | `user-library-modify` | yes |
| `get_followed_artists` | `GET /me/following?type=artist` | `user-follow-read` | no |
| `check_following` | `GET /me/library/contains` (artist/user URIs) | `user-follow-read` | no |
| `follow` | `PUT /me/library` (artist/user URIs) | `user-follow-modify` | yes |
| `unfollow` | `DELETE /me/library` (artist/user URIs) | `user-follow-modify` | yes |
| `get_top_items` | `GET /me/top/{type}` | `user-top-read` | no |
| `get_me` | `GET /me` | none | no |

The sections below describe the original capabilities in detail. The newer ones follow the same shapes: single-entity lookups return the Spotify object as-is, paged lists return `{items, total, offset, limit}`, library checks return `{results: [{uri, saved}]}`, and library writes return `{saved|removed|followed|unfollowed: true, count}`.

### `spotify.get_playback`
- **Description:** Current playback state — playing track, device, progress, shuffle/repeat. Returns `{is_playing: false, device: null, item: null}` if nothing is active.
- **HTTP:** `GET /me/player`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["user-read-playback-state"]`
- **Returns:** `{ is_playing, progress_ms, shuffle_state, repeat_state, device: {id, name, type, volume_percent}, item: {id, name, artists, album, duration_ms} }`

### `spotify.play` (write)
- **Description:** Start or resume playback. With no body, resumes the current context; with `uris` plays a list of tracks; with `context_uri` plays an album/artist/playlist (optionally jumping to a position via `offset`). Active Spotify Connect device required.
- **HTTP:** `PUT /me/player/play?device_id=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "uris": {"type": "array", "items": {"type": "string"}, "description": "Track URIs e.g. spotify:track:..."},
      "context_uri": {"type": "string", "description": "Album, artist, or playlist URI"},
      "offset": {"type": "object", "description": "Position within context, e.g. {\"position\": 0}"},
      "device_id": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["user-modify-playback-state"]`
- **Returns:** `{ status: "playing" }`

### `spotify.pause` (write)
- **Description:** Pause playback on the active device.
- **HTTP:** `PUT /me/player/pause?device_id=...`
- **Parameter schema:** `{"type": "object", "properties": {"device_id": {"type": "string"}}}`
- **Required scopes:** `["user-modify-playback-state"]`
- **Returns:** `{ status: "paused" }`

### `spotify.skip_next` (write)
- **Description:** Skip to the next track.
- **HTTP:** `POST /me/player/next?device_id=...`
- **Parameter schema:** `{"type": "object", "properties": {"device_id": {"type": "string"}}}`
- **Required scopes:** `["user-modify-playback-state"]`
- **Returns:** `{ status: "skipped_next" }`

### `spotify.skip_previous` (write)
- **Description:** Skip to the previous track.
- **HTTP:** `POST /me/player/previous?device_id=...`
- **Parameter schema:** `{"type": "object", "properties": {"device_id": {"type": "string"}}}`
- **Required scopes:** `["user-modify-playback-state"]`
- **Returns:** `{ status: "skipped_previous" }`

### `spotify.get_playlists`
- **Description:** The current user's playlists (owned + followed).
- **HTTP:** `GET /me/playlists?limit=...&offset=...`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20}, "offset": {"type": "integer", "minimum": 0, "default": 0}}}
  ```
- **Required scopes:** `["playlist-read-private"]`
- **Returns:** `{ items: [{id, name, description, owner, tracks_total, public}], total, offset, limit }`

### `spotify.get_playlist_tracks`
- **Description:** Tracks within a specific playlist.
- **HTTP:** `GET /playlists/{playlist_id}/items?limit=...&offset=...` (reads `item`, falls back to the older `track` key)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "playlist_id": {"type": "string"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
      "offset": {"type": "integer", "minimum": 0, "default": 0}
    },
    "required": ["playlist_id"]
  }
  ```
- **Required scopes:** `["playlist-read-private"]`
- **Returns:** `{ items: [{id, name, artists, album, duration_ms, added_at}], total, offset, limit }`

### `spotify.create_playlist` (write)
- **Description:** Create a new playlist for the current user. Optional `collaborative` (needs `public: false`).
- **HTTP:** `POST /me/playlists`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "name": {"type": "string"},
      "description": {"type": "string"},
      "public": {"type": "boolean", "default": false}
    },
    "required": ["name"]
  }
  ```
- **Required scopes:** `["playlist-modify-private"]` (also need `playlist-modify-public` to create a public playlist)
- **Returns:** `{ id, name, url }`

### `spotify.add_to_playlist` (write)
- **Description:** Append tracks to a playlist, optionally at a specific position.
- **HTTP:** `POST /playlists/{playlist_id}/items` with `{uris, position?}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "playlist_id": {"type": "string"},
      "uris": {"type": "array", "items": {"type": "string"}, "maxItems": 100, "description": "Track URIs"},
      "position": {"type": "integer", "minimum": 0}
    },
    "required": ["playlist_id", "uris"]
  }
  ```
- **Required scopes:** `["playlist-modify-private"]`
- **Returns:** `{ snapshot_id }`

### `spotify.remove_from_playlist` (write)
- **Description:** Remove tracks from a playlist (all occurrences of each URI).
- **HTTP:** `DELETE /playlists/{playlist_id}/items` with `{items: [{uri}], snapshot_id?}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "playlist_id": {"type": "string"},
      "uris": {"type": "array", "items": {"type": "string"}, "maxItems": 100}
    },
    "required": ["playlist_id", "uris"]
  }
  ```
- **Required scopes:** `["playlist-modify-private"]`
- **Returns:** `{ snapshot_id }`

### `spotify.search`
- **Description:** Search the Spotify catalogue across tracks, artists, albums, playlists, shows, episodes and audiobooks.
- **HTTP:** `GET /search?q=...&type=...&limit=...&offset=...&market=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "query": {"type": "string"},
      "type": {"type": "string", "enum": ["track", "artist", "album", "playlist", "show", "episode", "audiobook"], "default": "track"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 10, "default": 10},
      "offset": {"type": "integer", "minimum": 0, "maximum": 1000, "default": 0},
      "market": {"type": "string", "description": "ISO 3166-1 alpha-2 country code"},
      "include_external": {"type": "string", "enum": ["audio"]}
    },
    "required": ["query"]
  }
  ```
- **Required scopes:** `[]` (no user scope — application-level surface, served by the user's access token)
- **Returns:** `{ tracks?, artists?, albums?, playlists?, shows?, episodes?, audiobooks?: {items, total} }` (null items are dropped)

### `spotify.get_saved_tracks`
- **Description:** The user's saved (liked) tracks.
- **HTTP:** `GET /me/tracks?limit=...&offset=...`
- **Parameter schema:** `{"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20}, "offset": {"type": "integer", "minimum": 0, "default": 0}}}`
- **Required scopes:** `["user-library-read"]`
- **Returns:** `{ items: [{id, name, artists, album, duration_ms, added_at}], total, offset, limit }`

### `spotify.save_tracks` (write)
- **Description:** Save tracks to the user's library.
- **HTTP:** `PUT /me/library?uris=spotify:track:...` (IDs converted to URIs, sent in batches of 40)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}, "maxItems": 50}}, "required": ["ids"]}
  ```
- **Required scopes:** `["user-library-modify"]`
- **Returns:** `{ saved: true, count }`

### `spotify.remove_saved_tracks` (write)
- **Description:** Remove tracks from the user's library.
- **HTTP:** `DELETE /me/library?uris=spotify:track:...` (batches of 40)
- **Parameter schema:** same as `save_tracks`.
- **Required scopes:** `["user-library-modify"]`
- **Returns:** `{ removed: true, count }`

### `spotify.list_devices`
- **Description:** Available Spotify Connect devices for the user. Source for `device_id` resolver bindings on playback control endpoints.
- **HTTP:** `GET /me/player/devices`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["user-read-playback-state"]`
- **Returns:** `{ devices: [{id, name, type, is_active, is_private_session, is_restricted, volume_percent}] }`

### `spotify.add_to_queue` (write)
- **Description:** Append a track or episode to the user's playback queue on the active device. Premium-only.
- **HTTP:** `POST /me/player/queue?uri=...&device_id=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "uri": {"type": "string", "description": "Track or episode URI, e.g. spotify:track:..."},
      "device_id": {"type": "string"}
    },
    "required": ["uri"]
  }
  ```
- **Required scopes:** `["user-modify-playback-state"]`
- **Returns:** `{ status: "queued" }`

### `spotify.get_saved_albums`
- **Description:** The user's saved albums.
- **HTTP:** `GET /me/albums?limit=...&offset=...`
- **Parameter schema:** `{"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20}, "offset": {"type": "integer", "minimum": 0, "default": 0}}}`
- **Required scopes:** `["user-library-read"]`
- **Returns:** `{ items: [{album: {id, name, artists, total_tracks, release_date}, added_at}], total, offset, limit }`

### `spotify.get_top_items`
- **Description:** The user's top artists or tracks over a time window.
- **HTTP:** `GET /me/top/{type}?time_range=...&limit=...&offset=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "type": {"type": "string", "enum": ["artists", "tracks"], "default": "tracks"},
      "time_range": {"type": "string", "enum": ["short_term", "medium_term", "long_term"], "default": "medium_term"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
      "offset": {"type": "integer", "minimum": 0, "default": 0}
    }
  }
  ```
- **Required scopes:** `["user-top-read"]`
- **Returns:** `{ items: [...], total, offset, limit }`

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `user-read-playback-state` | on | `get_playback`, `list_devices`, `get_queue` |
| `user-modify-playback-state` | on | `play`, `pause`, `skip_next`, `skip_previous`, `add_to_queue`, `transfer_playback`, `seek`, `set_repeat`, `set_volume`, `set_shuffle` (Premium-only at runtime) |
| `user-read-currently-playing` | off | `get_currently_playing` |
| `user-read-recently-played` | off | `get_recently_played` |
| `playlist-read-private` | on | `get_playlists`, `get_playlist_tracks`, `get_playlist`, `check_following_playlist` |
| `playlist-modify-private` | on | `create_playlist`, `add_to_playlist`, `remove_from_playlist`, `update_playlist`, `reorder_playlist_items`, `replace_playlist_items` |
| `playlist-modify-public` | off | public variants of the playlist writes, plus `follow_playlist`, `unfollow_playlist` |
| `user-library-read` | on | `get_saved_tracks`, `get_saved_albums`, `get_saved_shows`, `get_saved_episodes`, `get_saved_audiobooks`, `check_saved_items` |
| `user-library-modify` | on | `save_tracks`, `remove_saved_tracks`, `save_to_library`, `remove_from_library` |
| `user-read-playback-position` | off | `get_saved_episodes` (resume points) |
| `user-follow-read` | off | `check_following`, `get_followed_artists` |
| `user-follow-modify` | off | `follow`, `unfollow` |
| `user-top-read` | off | `get_top_items` |
| `user-read-email` | off | `get_me` (`email`) |
| `user-read-private` | off | `get_me` (`product`, `country`) |
| (no scope) | n/a | `search`, catalog lookups, `get_playlist_cover`, `get_me` |

`search` and the catalog lookups work against any valid user token without any of the above scopes. `get_me` returns `email` only with `user-read-email` and `product`/`country` only with `user-read-private`; Development Mode apps never receive those fields.

## Verify method

**Probe:** `spotify.get_me` (`GET https://api.spotify.com/v1/me`). `verify()` runs this one capability; no other capability is tried. It returns `{id, display_name, email, product, country, uri, url}` for the authenticated user.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (Spotify access tokens are 1h-lived).

**Status mapping:**
- 200 → `verified=true` (response carries `product: "premium"|"free"` — cache for the platform UI to surface "playback-control will fail on free accounts" warnings before the agent tries).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (user revoked app or scope reduced).
- 429 → `RATE_LIMITED` (transient; Spotify returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `get_me` is parameterless and already a hot code path (called inside `create_playlist`), so reuse is free. No new capability needed.

## Provider notes

- **No published rate-limit numbers.** Spotify enforces rolling 30-second windows per app; 429 returns with `Retry-After` (seconds). Limits scale with app traffic and are not exposed via headers. Adapter should honour `Retry-After` verbatim.
- **Playback control requires Spotify Premium AND an active Connect device.** Free-tier users return 403 even with `user-modify-playback-state` granted. `get_playback` returns an empty/204 response when no device is active (adapter normalises to `{is_playing: false, device: null, item: null}`).
- **Development Mode 25-user cap.** Until the app is approved for Extended Quota Mode, only allowlisted accounts can complete OAuth. Document in the operator setup.
- **Tokens last 1 hour.** Refresh tokens do NOT rotate (similar to Strava) — same `refresh_token` works until the user revokes via account.spotify.com.
- **Scopes are space-delimited** at authorize time; Spotify is lenient about ordering.
- **`create_playlist` requires `playlist-modify-public` if `public=true`.** The connector defaults `public=false`; bumping it without the public scope returns 403.
- **Playlist track adds are append-only by default** unless `position` is provided. `position: 0` prepends.
- **`remove_from_playlist` removes every occurrence** of each URI. For positional removal Spotify also supports `{tracks: [{uri, positions: [...]}], snapshot_id}` — not exposed.
- **Playback endpoints return 204 No Content** on success — adapter wraps as `{status: ...}`.

- **February 2026 Web API changes.** Development Mode apps lost a set of endpoints and fields; Extended Quota apps keep the old behaviour. The connector only calls the replacement routes (`/playlists/{id}/items`, `POST /me/playlists`, `/me/library`), which work in both modes. Playlist objects now carry `items` instead of `tracks`, playlist entries carry `item` instead of `track`; the adapter reads either. Search `limit` is capped at 10 (default 5 upstream) and `offset` at 1000; the schema and adapter enforce both.
- **`/me/library` takes at most 40 URIs per call.** The adapter splits larger lists into batches of 40, so `save_tracks` still accepts its documented 50 IDs.
- **Playlist item calls cap at 100 URIs and 50 items per page.** `add_to_playlist`, `remove_from_playlist` and `replace_playlist_items` reject more than 100 URIs; `get_playlist_tracks` clamps `limit` to 50.
- **Recently played cursors are strings upstream.** The adapter returns `cursors.after`/`cursors.before` as integers and accepts numeric strings, so a returned cursor can be passed straight back.
- **Artist URIs on `/me/library` writes.** The save/remove reference pages list no `spotify:artist:` type, but the migration guide saves an artist URI with `PUT /me/library` and the contains reference lists artist. `follow`/`unfollow` send artist URIs on that basis; this has not been checked against a live token.
- **`get_playlist` and `get_playlist_tracks` only return items for playlists the user owns or collaborates on.** Other playlists return metadata only (or 403 for items).

## Excluded endpoints

| Endpoint | Reason |
|---|---|
| `GET /albums`, `/artists`, `/tracks`, `/shows`, `/episodes`, `/audiobooks`, `/chapters` (several-at-once) | Removed for Development Mode apps in February 2026 |
| `GET /artists/{id}/top-tracks`, `GET /browse/new-releases`, `GET /browse/categories[/{id}]`, `GET /markets` | Removed in February 2026 |
| `GET /users/{id}`, `GET /users/{id}/playlists`, `POST /users/{id}/playlists` | Removed in February 2026; `get_me`, `get_playlists`, `create_playlist` cover the current user |
| Per-type `PUT`/`DELETE`/`contains` on `/me/tracks`, `/me/albums`, `/me/shows`, `/me/episodes`, `/me/audiobooks`, `/me/following`, `/playlists/{id}/followers` | Replaced by `/me/library`, covered by the library and follow capabilities |
| `/playlists/{id}/tracks` (all methods) | Deprecated; replaced by `/playlists/{id}/items` |
| Recommendations, audio features, audio analysis, related artists, featured playlists, category playlists, genre seeds | Deprecated in November 2024 and unavailable to new apps |
| `PUT /playlists/{id}/images` | Body is a raw base64 JPEG upload; the connector has no file upload path |
