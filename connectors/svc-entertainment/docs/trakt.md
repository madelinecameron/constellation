# Trakt.tv Connector Spec

**Provider ID:** `trakt`
**Category:** `CategoryOther`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** U=5 A=4 S=5 (M=14) — user watch history, not in any shipped connector
**Status:** Spec draft — 2026-05-29

## Summary
Read the user's watch history, watchlist, lists, and ratings; check in to currently-watching, scrobble plays, add ratings/comments, and build/manipulate personal lists. The agent gains a structured view of what the user has watched and what they want to watch next.

## Provider config

```go
"trakt": {
    ID:              "trakt",
    DisplayName:     "Trakt.tv",
    Description:     "Read your watch history and lists; rate, check in, scrobble, and manage your watchlist",
    Category:        CategoryOther,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://api.trakt.tv/oauth/authorize",
    TokenURL:        "https://api.trakt.tv/oauth/token",
    ClientIDEnv:     "TRAKT_CLIENT_ID",
    ClientSecretEnv: "TRAKT_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Sign in at https://trakt.tv/oauth/applications and create a new application.
2. Set the redirect URI to `https://<constellation-host>/v1/integrations/trakt/connect/callback`.
3. Populate `TRAKT_CLIENT_ID` and `TRAKT_CLIENT_SECRET`.
4. Every Trakt API call requires two extra headers in addition to the bearer token: `trakt-api-version: 2` and `trakt-api-key: <client_id>`. The adapter MUST read the client ID from env at startup and inject both headers on every request.
5. Scopes: Trakt has no per-grant scopes. The OAuth flow always returns the full surface; capability gating is done at the policy layer.

## Capabilities

Base URL: `https://api.trakt.tv`. Every response is JSON. Most reads accept `?extended=full` for richer fields.

### `trakt.get_me`
- **Description:** Identity of the signed-in user (slug, name, vip status).
- **HTTP:** `GET /users/me?extended=full`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ username, name, vip, vip_ep, joined_at, location, about, age, gender }`

### `trakt.get_watching`
- **Description:** What the user is watching right now (live check-in or scrobble).
- **HTTP:** `GET /users/me/watching`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ expires_at, started_at, action, type, movie | episode }` (empty body when nothing playing)

### `trakt.list_history`
- **Description:** Plays from the user's history (movies + episodes).
- **HTTP:** `GET /users/me/history/{type}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "type": {"type": "string", "enum": ["movies", "shows", "seasons", "episodes"], "default": "movies"},
      "id": {"type": "string", "description": "Filter to one Trakt ID, IMDB, or slug"},
      "start_at": {"type": "string", "format": "date-time"},
      "end_at": {"type": "string", "format": "date-time"},
      "page": {"type": "integer", "minimum": 1, "default": 1},
      "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100}
    }
  }
  ```
- **Returns:** `{ items: [{id, watched_at, action, type, movie | episode}], page, page_count, item_count }` (counts come from `X-Pagination-*` headers; surface as JSON fields)

### `trakt.list_watchlist`
- **Description:** The user's watchlist.
- **HTTP:** `GET /users/me/watchlist/{type}/{sort}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"type": {"type": "string", "enum": ["movies", "shows", "seasons", "episodes"]}, "sort": {"type": "string", "enum": ["rank", "added", "released", "title"], "default": "rank"}, "page": {"type": "integer", "default": 1}, "limit": {"type": "integer", "default": 100, "maximum": 1000}}}
  ```
- **Returns:** `{ items: [...] }`

### `trakt.add_to_watchlist`
- **Description:** Add movies, shows, seasons, or episodes to the watchlist.
- **HTTP:** `POST /sync/watchlist`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "movies": {"type": "array", "items": {"type": "object", "properties": {"ids": {"type": "object", "properties": {"trakt": {"type": "integer"}, "imdb": {"type": "string"}, "tmdb": {"type": "integer"}, "slug": {"type": "string"}}}}}},
      "shows": {"type": "array", "items": {"type": "object"}},
      "seasons": {"type": "array", "items": {"type": "object"}},
      "episodes": {"type": "array", "items": {"type": "object"}}
    }
  }
  ```
- **Returns:** `{ added: {movies, shows, seasons, episodes}, existing, not_found }`

### `trakt.remove_from_watchlist`
- **Description:** Remove items from the watchlist.
- **HTTP:** `POST /sync/watchlist/remove`
- **Parameter schema:** identical to `add_to_watchlist`
- **Returns:** `{ deleted, not_found }`

### `trakt.add_to_history`
- **Description:** Mark items as watched (optionally backdated).
- **HTTP:** `POST /sync/history`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "movies": {"type": "array", "items": {"type": "object", "properties": {"watched_at": {"type": "string", "format": "date-time"}, "ids": {"type": "object"}}}},
      "shows": {"type": "array"},
      "seasons": {"type": "array"},
      "episodes": {"type": "array"}
    }
  }
  ```
- **Returns:** `{ added, not_found }`

### `trakt.remove_from_history`
- **Description:** Remove plays from history.
- **HTTP:** `POST /sync/history/remove`
- **Parameter schema:** identical shape; supports `ids: {trakt: [...]}` for removing by history-row ID.
- **Returns:** `{ deleted, not_found }`

### `trakt.list_user_lists`
- **Description:** Custom lists a user owns, the signed-in user by default. Resolver for `list_id` elsewhere.
- **HTTP:** `GET /users/me/lists`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ lists: [{ids: {trakt, slug}, name, description, privacy, item_count, comment_count, like_count, created_at, updated_at}] }`

### `trakt.get_list_items`
- **Description:** Items in a user list.
- **HTTP:** `GET /users/me/lists/{list_id}/items`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "list_id": {
        "type": "string",
        "description": "List slug or Trakt ID",
        "x-enum-from": "trakt.list_user_lists",
        "x-enum-value-path": "$.lists[*].ids.slug",
        "x-enum-label-path": "$.lists[*].name"
      },
      "type": {"type": "string", "enum": ["movie", "show", "season", "episode"]},
      "page": {"type": "integer", "default": 1},
      "limit": {"type": "integer", "default": 100, "maximum": 1000}
    },
    "required": ["list_id"]
  }
  ```
- **Returns:** `{ items: [...] }`

### `trakt.create_list`
- **Description:** Create a new custom list.
- **HTTP:** `POST /users/me/lists`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"name": {"type": "string"}, "description": {"type": "string"}, "privacy": {"type": "string", "enum": ["private", "link", "friends", "public"], "default": "private"}, "display_numbers": {"type": "boolean", "default": false}, "allow_comments": {"type": "boolean", "default": true}, "sort_by": {"type": "string", "enum": ["rank", "added", "title", "released", "runtime", "popularity", "percentage", "votes", "my_rating", "random", "watched", "collected"], "default": "rank"}, "sort_how": {"type": "string", "enum": ["asc", "desc"], "default": "asc"}}, "required": ["name"]}
  ```
- **Returns:** `{ ids: {trakt, slug}, name, privacy, ... }`

### `trakt.update_list`
- **Description:** Update list metadata.
- **HTTP:** `PUT /users/me/lists/{list_id}`
- **Parameter schema:** same as `create_list`, plus `list_id` (required), all metadata fields optional.
- **Returns:** updated list object.

### `trakt.delete_list`
- **Description:** Delete a custom list.
- **HTTP:** `DELETE /users/me/lists/{list_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list_id": {"type": "string", "x-enum-from": "trakt.list_user_lists", "x-enum-value-path": "$.lists[*].ids.slug", "x-enum-label-path": "$.lists[*].name"}}, "required": ["list_id"]}
  ```
- **Returns:** `{ ok: true }`

### `trakt.add_to_list`
- **Description:** Add movies/shows/etc to a list.
- **HTTP:** `POST /users/me/lists/{list_id}/items`
- **Parameter schema:** `{list_id, movies?, shows?, seasons?, episodes?}` — same item shape as watchlist. Trakt lists no longer hold people.
- **Returns:** `{ added, existing, not_found }`

### `trakt.remove_from_list`
- **Description:** Remove items from a list.
- **HTTP:** `POST /users/me/lists/{list_id}/items/remove`
- **Parameter schema:** identical
- **Returns:** `{ deleted, not_found }`

### `trakt.list_ratings`
- **Description:** User's ratings on movies / shows / seasons / episodes.
- **HTTP:** `GET /users/me/ratings/{type}/{rating}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"type": {"type": "string", "enum": ["movies", "shows", "seasons", "episodes", "all"], "default": "all"}, "rating": {"type": "integer", "minimum": 1, "maximum": 10}, "page": {"type": "integer", "default": 1}, "limit": {"type": "integer", "default": 100, "maximum": 1000}}}
  ```
- **Returns:** `{ items: [{rated_at, rating, type, movie | show | season | episode}] }`

### `trakt.add_rating`
- **Description:** Rate items 1–10.
- **HTTP:** `POST /sync/ratings`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"movies": {"type": "array", "items": {"type": "object", "properties": {"rating": {"type": "integer", "minimum": 1, "maximum": 10}, "rated_at": {"type": "string", "format": "date-time"}, "ids": {"type": "object"}}}}, "shows": {"type": "array"}, "seasons": {"type": "array"}, "episodes": {"type": "array"}}}
  ```
- **Returns:** `{ added, not_found }`

### `trakt.remove_rating`
- **Description:** Remove ratings.
- **HTTP:** `POST /sync/ratings/remove`
- **Parameter schema:** identical to `add_rating` (rating field ignored).
- **Returns:** `{ deleted, not_found }`

### `trakt.checkin`
- **Description:** Check in to a movie or episode (real-time "watching now").
- **HTTP:** `POST /checkin`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"movie": {"type": "object"}, "episode": {"type": "object"}, "sharing": {"type": "object", "properties": {"twitter": {"type": "boolean"}, "mastodon": {"type": "boolean"}, "tumblr": {"type": "boolean"}}}, "message": {"type": "string"}}}
  ```
- **Returns:** `{ id, watched_at, expires_at, sharing, movie | episode }`

### `trakt.delete_checkin`
- **Description:** Cancel the current check-in.
- **HTTP:** `DELETE /checkin`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ ok: true }`

### `trakt.scrobble`
- **Description:** Scrobble play progress (start / pause / stop). Stop with `progress >= 80` marks watched.
- **HTTP:** `POST /scrobble/{action}` where action ∈ start, pause, stop
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"action": {"type": "string", "enum": ["start", "pause", "stop"]}, "movie": {"type": "object"}, "episode": {"type": "object"}, "progress": {"type": "number", "minimum": 0, "maximum": 100}, "app_version": {"type": "string"}}, "required": ["action", "progress"]}
  ```
- **Returns:** `{ id, action, progress, sharing, movie | episode }`

### `trakt.search`
- **Description:** Search Trakt for movies, shows, episodes, people, or by external ID.
- **HTTP:** `GET /search/{type}?query={q}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"type": {"type": "string", "enum": ["movie", "show", "episode", "person", "list"]}, "query": {"type": "string"}, "id_type": {"type": "string", "enum": ["trakt", "imdb", "tmdb", "tvdb"], "description": "When set, query is treated as an external ID lookup"}, "fields": {"type": "string", "description": "Comma-separated fields to match (e.g. title,aliases)"}, "page": {"type": "integer", "default": 1}, "limit": {"type": "integer", "default": 20, "maximum": 100}}, "required": ["type", "query"]}
  ```
- **Returns:** `{ results: [{type, score, movie | show | episode | person | list}] }`

### `trakt.list_recommendations`
- **Description:** Trakt's personalized recommendations for the user.
- **HTTP:** `GET /recommendations/{type}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"type": {"type": "string", "enum": ["movies", "shows"]}, "ignore_collected": {"type": "boolean", "default": true}, "limit": {"type": "integer", "default": 10, "maximum": 100}}, "required": ["type"]}
  ```
- **Returns:** `{ items: [...] }`

### `trakt.list_calendar`
- **Description:** Upcoming episodes / movies on the user's calendar (filtered by watchlist + shows in progress).
- **HTTP:** `GET /calendars/{target}/{path}/{start_date}/{days}` where `kind` maps to `path`: `shows` → `shows`, `new-shows` → `shows/new`, `season-premieres` → `shows/premieres`, `finales` → `shows/finales`, `movies`, `streaming`, `dvd`, `media`. `target` is `my` (default) or `all`. Accepts `extended`, `group=day` and the discovery filters except `start_date` / `end_date` / `theme`.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"kind": {"type": "string", "enum": ["shows", "new-shows", "season-premieres", "movies", "dvd"], "default": "shows"}, "start_date": {"type": "string", "format": "date", "default": "today"}, "days": {"type": "integer", "minimum": 1, "maximum": 33, "default": 7}}}
  ```
- **Returns:** `{ items: [...] }`

### `trakt.list_progress`
- **Description:** Watch progress per show (next episode to watch).
- **HTTP:** `GET /users/me/watched/shows?extended=noseasons` (returns watched shows; the `/shows/{id}/progress/watched` endpoint gives per-show detail).
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"sort": {"type": "string", "enum": ["last_watched", "watched", "title"], "default": "last_watched"}}}
  ```
- **Returns:** `{ shows: [{last_watched_at, last_updated_at, plays, show, next_episode}] }`

### `trakt.add_to_collection`
- **Description:** Add items to the user's collection (owned media).
- **HTTP:** `POST /sync/collection`
- **Parameter schema:** same item shape as `add_to_history`, plus optional `collected_at`, `media_type`, `resolution`, `audio`, `audio_channels`, `3d`.
- **Returns:** `{ added, not_found }`

### `trakt.remove_from_collection`
- **Description:** Remove items from collection.
- **HTTP:** `POST /sync/collection/remove`
- **Parameter schema:** same as add.
- **Returns:** `{ deleted, not_found }`

## Catalog and discovery capabilities

All read-only. IDs accept a Trakt ID, slug, or IMDB ID; path segments are URL
encoded by the adapter. `target` picks `movie`, `show`, `season`, or `episode`;
for seasons and episodes `id` is the show and `season` / `episode` are numbers.
Paginated reads return `{ items, page, limit, page_count, item_count }`.

| Capability | HTTP | Returns |
|---|---|---|
| `trakt.get_movie` | `GET /movies/{movie_id}` | `{ movie }` |
| `trakt.get_show` | `GET /shows/{show_id}` | `{ show }` |
| `trakt.list_seasons` | `GET /shows/{show_id}/seasons` | `{ items }` |
| `trakt.get_season` | `GET /shows/{show_id}/seasons/{season}/info` | `{ season }` |
| `trakt.list_season_episodes` | `GET /shows/{show_id}/seasons/{season}` | `{ items }` |
| `trakt.get_episode` | `GET /shows/{show_id}/seasons/{season}/episodes/{episode}` | `{ episode }` |
| `trakt.get_person` | `GET /people/{person_id}` | `{ person }` |
| `trakt.list_person_credits` | `GET /people/{person_id}/{movies\|shows}` | `{ credits: {cast, crew} }` |
| `trakt.get_media_ratings` | `GET {target}/ratings` (`extended=all` with `include_external`) | `{ ratings }` |
| `trakt.get_media_stats` | `GET {target}/stats` | `{ stats }` |
| `trakt.list_media_watchers` | `GET {target}/watching` | `{ items }` |
| `trakt.list_media_people` | `GET {target}/people` | `{ people: {cast, crew} }` |
| `trakt.list_media_comments` | `GET {target}/comments/{sort}` | paginated `{ items }` |
| `trakt.list_media_lists` | `GET {target}/lists/{type}/{sort}` | paginated `{ items }` |
| `trakt.list_media_translations` | `GET {target}/translations?language=` | `{ items }` |
| `trakt.list_media_videos` | `GET {target}/videos` | `{ items }` |
| `trakt.list_media_aliases` | `GET /{movies\|shows}/{id}/aliases` | `{ items }` |
| `trakt.list_media_studios` | `GET /{movies\|shows}/{id}/studios` | `{ items }` |
| `trakt.get_media_sentiments` | `GET /{movies\|shows}/{id}/sentiments` | `{ sentiments }` |
| `trakt.list_related` | `GET /{movies\|shows}/{id}/related` | paginated `{ items }` |
| `trakt.list_movie_releases` | `GET /movies/{movie_id}/releases[/{country}]` | `{ items }` |
| `trakt.list_show_certifications` | `GET /shows/{show_id}/certifications` | `{ items }` |
| `trakt.get_next_episode` | `GET /shows/{show_id}/next_episode` (204 → null) | `{ episode }` |
| `trakt.get_last_episode` | `GET /shows/{show_id}/last_episode` (204 → null) | `{ episode }` |
| `trakt.list_chart` | `GET /{movies\|shows\|media}/{chart}[/{period}]` plus discovery filters | paginated `{ items }` |
| `trakt.list_box_office` | `GET /movies/boxoffice` | `{ items }` |
| `trakt.list_updates` | `GET /{movies\|shows\|people}/updates[/id]/{start_date}` | paginated `{ items }` |
| `trakt.list_genres` | `GET /genres/{movies\|shows}` | `{ items }` |
| `trakt.list_countries` | `GET /countries/{movies\|shows}` | `{ items }` |
| `trakt.list_languages` | `GET /languages/{movies\|shows}` | `{ items }` |
| `trakt.list_certifications` | `GET /certifications/{movies\|shows}` | `{ certifications }` |
| `trakt.list_networks` | `GET /networks` | `{ items }` |
| `trakt.list_trending_searches` | `GET /search/recent_by_id/global/{type}` | paginated `{ items }` |
| `trakt.add_recent_search` (destructive) | `POST /search/recent` | Trakt response |

`trakt.search` gained `exact` (uses `GET /search/{movie\|show}/exact`) and `extended`.

`trakt.list_chart` charts: `trending`, `popular`, `anticipated` (movies, shows, or
media); `hot` (movies, shows); `watched`, `played`, `collected`, `favorited`
(period `daily` to `all`, default `weekly`); `streaming` (period `daily`,
`weekly`, `monthly`). Discovery filters: `genres`, `subgenres`, `years`,
`ratings`, `runtimes`, `countries`, `certifications`, `statuses`, `start_date`,
`end_date`, `watchnow`, `theme`, `parental_*`, `ignore_watched`,
`ignore_collected`, `ignore_watchlisted`.

## Library, progress, and favorites capabilities

`user` (default `me`) was added to `trakt.list_history`, `trakt.list_watchlist`
and `trakt.list_ratings`; all three also take `extended`, and
`trakt.list_watchlist` takes `sort_how` (used when `type` and `sort` are set).

Optional filters added to existing reads: `trakt.list_recommendations`
(`watch_window`, `ignore_watched`, `ignore_watchlisted`, `watchnow`,
`parental_*`, `extended`); `trakt.list_history` (`watchnow`, `parental_*`,
only when `id` is not set); `trakt.list_watchlist`, `trakt.get_list_items` and
`trakt.list_public_list_items` (`watchnow`, `parental_*`, `ignore_*`; watchlist
also `hide`).

Each read sends only the filters the spec lists for its endpoint. "Media
filters" below means the discovery filters without `theme` and `ignore_*`.

| Capability | Filters |
|---|---|
| `trakt.list_collection` | `available_on` for me; media filters for another user |
| `trakt.list_up_next` | media filters, only with `intent` (nitro). `include_stats` / `lifetime_stats` are rejected with `intent`; `extended` is not sent |
| `trakt.list_hot_releases` | calendar filters without `ignore_*`, plus `type` (`movie` / `show`) |
| `trakt.list_popular_lists` | media filters |
| `trakt.list_smart_list_items` | media filters without `start_date` / `end_date`, plus `ignore_watched`, `ignore_watchlisted`, `released_within_days`, `tmdb_ratings`, `metascores`, `votes`, `imdb_votes`, `studios`, `people`, `people_operator`, `people_role`, `watchnow_country` |

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `trakt.get_last_activities` | `GET /sync/last_activities` | no | `{ activities }` |
| `trakt.list_playback` | `GET /sync/playback[/{movies\|episodes}]` | no | paginated `{ items }` |
| `trakt.remove_playback` | `DELETE /sync/playback/{playback_id}` | yes | `{ ok: true }` |
| `trakt.list_watched` | `GET /users/{user}/watched/{movies\|shows}` | no | `{ items }`; paginated `{ items }` with `extended=min` |
| `trakt.list_collection` | `GET /sync/collection[/minimal]/{type}` (me) or `GET /users/{user}/collection/{movies\|shows}` | no | paginated `{ items }`; `{ items }` for minimal and my shows |
| `trakt.list_up_next` | `GET /sync/progress/up_next` (or `up_next_nitro` with `intent`) | no | paginated `{ items }` |
| `trakt.list_watched_progress` | `GET /sync/progress/watched` | no | paginated `{ items }` |
| `trakt.get_show_progress` | `GET /shows/{show_id}/progress/{watched\|collection}` | no | `{ progress }` |
| `trakt.reset_show_progress` (VIP) | `POST /shows/{show_id}/progress/watched/reset` | yes | Trakt response |
| `trakt.undo_show_progress_reset` (VIP) | `DELETE /shows/{show_id}/progress/watched/reset` | yes | `{ ok: true }` |
| `trakt.list_favorites` | `GET /users/{user}/favorites/{type}/{sort_by}[/{sort_how}]` | no | paginated `{ items }` |
| `trakt.add_to_favorites` | `POST /sync/favorites` | yes | `{ added, existing, not_found }` |
| `trakt.remove_from_favorites` | `POST /sync/favorites/remove` | yes | `{ deleted, not_found }` |
| `trakt.reorder_favorites` | `POST /sync/favorites/reorder` | yes | Trakt response |
| `trakt.update_favorite_item` | `PUT /sync/favorites/{list_item_id}` | yes | `{ ok: true }` |
| `trakt.reorder_watchlist` | `POST /sync/watchlist/reorder` | yes | Trakt response |
| `trakt.update_watchlist_item` | `PUT /sync/watchlist/{list_item_id}` | yes | `{ ok: true }` |
| `trakt.update_watchlist_items` | `PUT /sync/watchlist` | yes | Trakt response |
| `trakt.hide_recommendation` | `DELETE /recommendations/{movies\|shows}/{id}` | yes | `{ ok: true }` |
| `trakt.list_hidden_items` | `GET /users/hidden/{section}` | no | paginated `{ items }` |
| `trakt.hide_items` | `POST /users/hidden/{section}` | yes | `{ added, not_found }` |
| `trakt.unhide_items` | `POST /users/hidden/{section}/remove` | yes | `{ deleted, not_found }` |

Hidden sections: `calendar`, `progress_watched`, `progress_collected`,
`recommendations`, `comments` (users), `dropped` (drop a show).

## Users, social, and settings capabilities

`user` defaults to `me`. Follow and block calls reject `me`.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `trakt.get_user` | `GET /users/{user}` | no | `{ user }` |
| `trakt.get_user_stats` | `GET /users/{user}/stats` | no | `{ stats }` |
| `trakt.get_user_watching` | `GET /users/{user}/watching` (204 → null) | no | `{ watching }` |
| `trakt.list_followers` | `GET /users/{user}/followers` | no | `{ items }` |
| `trakt.list_following` | `GET /users/{user}/following` | no | `{ items }` |
| `trakt.list_friends` | `GET /users/{user}/friends` | no | `{ items }` |
| `trakt.follow_user` | `POST /users/{user}/follow` | yes | `{ approved_at, user }` |
| `trakt.unfollow_user` | `DELETE /users/{user}/follow` | yes | `{ ok: true }` |
| `trakt.block_user` | `POST /users/{user}/block` | yes | Trakt response |
| `trakt.unblock_user` | `DELETE /users/{user}/block` | yes | `{ ok: true }` |
| `trakt.list_blocked_users` | `GET /users/blocked` | no | `{ items }` |
| `trakt.list_follow_requests` | `GET /users/requests` or `/users/requests/following` | no | `{ items }` |
| `trakt.approve_follow_request` | `POST /users/requests/{request_id}` | yes | Trakt response |
| `trakt.deny_follow_request` | `DELETE /users/requests/{request_id}` | yes | `{ ok: true }` |
| `trakt.list_user_likes` | `GET /users/{user}/likes/{comments\|lists}` | no | paginated `{ items }` |
| `trakt.list_user_comments` | `GET /users/{user}/comments/{comment_type}/{type}` | no | paginated `{ items }` |
| `trakt.get_month_in_review` | `GET /users/{user}/mir/{year}/{month}` | no | `{ review }` |
| `trakt.get_year_in_review` | `GET /users/{user}/yir/{year}[/persona]` (persona needs year >= 2026) | no | `{ review }` |
| `trakt.get_settings` | `GET /users/settings` (drops `account.token`) | no | `{ settings }` |
| `trakt.update_settings` | `PUT /users/settings` (drops `account.token` if a body comes back) | yes | `{ ok: true }` |
| `trakt.list_saved_filters` (VIP) | `GET /users/saved_filters/{section}` | no | paginated `{ items }` |

## Comments and reactions capabilities

`comment_id` is a positive integer. Comments posted through the API are
public; mark spoilers with `spoiler: true`.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `trakt.get_comment` | `GET /comments/{comment_id}` | no | `{ comment }` |
| `trakt.get_comment_item` | `GET /comments/{comment_id}/item` | no | `{ item }` |
| `trakt.list_comment_replies` | `GET /comments/{comment_id}/replies` | no | paginated `{ items }` |
| `trakt.list_comment_likes` | `GET /comments/{comment_id}/likes` | no | paginated `{ items }` |
| `trakt.post_comment` | `POST /comments` with `{ <target>: {ids}, comment?, spoiler, gif?, sharing? }`; needs comment or gif | yes | comment |
| `trakt.reply_to_comment` | `POST /comments/{comment_id}/replies` | yes | comment |
| `trakt.update_comment` | `PUT /comments/{comment_id}` (spoiler required) | yes | comment |
| `trakt.delete_comment` | `DELETE /comments/{comment_id}` | yes | `{ ok: true }` |
| `trakt.like_comment` | `POST /comments/{comment_id}/like` | yes | `{ ok: true }` |
| `trakt.unlike_comment` | `DELETE /comments/{comment_id}/like` | yes | `{ ok: true }` |
| `trakt.get_comment_reaction_summary` | `GET /comments/{comment_id}/reactions/summary` | no | `{ summary }` |
| `trakt.list_comment_reactions` | `GET /comments/{comment_id}/reactions` | no | paginated `{ items }` |
| `trakt.add_comment_reaction` | `POST /comments/{comment_id}/reactions/{reaction}` | yes | Trakt response |
| `trakt.remove_comment_reaction` | `DELETE /comments/{comment_id}/reactions/{reaction}` | yes | `{ ok: true }` |
| `trakt.list_comments_feed` | `GET /comments/{trending\|recent\|updates}/{comment_type}/{type}` | no | paginated `{ items }` |
| `trakt.list_my_comment_reactions` | `GET /users/reactions/comments` | no | paginated `{ items }` |
| `trakt.report_comment` | `POST /comments/{comment_id}/report` | yes | Trakt response |

## List capabilities (own and public)

`trakt.list_user_lists` takes optional `user`, `sort_by`, `sort_how`.
`trakt.get_list_items` takes optional `sort_by` / `sort_how` (needs `type`;
path becomes `/items/{type}/{sort_by}/{sort_how}`) and `extended`.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `trakt.get_list` | `GET /users/me/lists/{list_id}` | no | `{ list }` |
| `trakt.list_list_collaborations` | `GET /users/{user}/lists/collaborations` | no | `{ lists }` |
| `trakt.reorder_lists` | `POST /users/me/lists/reorder` | yes | Trakt response |
| `trakt.reorder_list_items` | `POST /users/me/lists/{list_id}/items/reorder` | yes | Trakt response |
| `trakt.update_list_item` | `PUT /users/me/lists/{list_id}/items/{list_item_id}` | yes | `{ ok: true }` |
| `trakt.list_popular_lists` | `GET /lists/{trending\|popular}[/{personal\|official}]` | no | paginated `{ items }` |
| `trakt.get_public_list` | `GET /lists/{list_id}` | no | `{ list }` |
| `trakt.list_public_list_items` | `GET /lists/{list_id}/items[/{type}[/{sort_by}/{sort_how}]]` | no | paginated `{ items }` |
| `trakt.list_list_comments` | `GET /lists/{list_id}/comments/{sort}` | no | paginated `{ items }` |
| `trakt.list_list_likes` | `GET /lists/{list_id}/likes` | no | paginated `{ items }` |
| `trakt.like_list` | `POST /lists/{list_id}/like` | yes | `{ ok: true }` |
| `trakt.unlike_list` | `DELETE /lists/{list_id}/like` | yes | `{ ok: true }` |
| `trakt.report_list` | `POST /lists/{list_id}/report` | yes | Trakt response |

## Calendar additions

| Capability | HTTP | Returns |
|---|---|---|
| `trakt.list_hot_releases` | `GET /calendars/releases/hot[/{premieres\|finales\|new}]/{start_date}/{days}` | `{ items }` |

## Notes, smart lists, and reports capabilities

Notes and smart lists are VIP enhanced: free accounts hit a count limit
(Trakt returns 420, surfaced as `BAD_REQUEST`).

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `trakt.list_notes` | `GET /users/{user}/notes/{type}` | no | paginated `{ items }` |
| `trakt.create_note` | `POST /notes` with `{ <target>: {ids}, notes, spoiler?, privacy?, attached_to? }` | yes | note |
| `trakt.get_note` | `GET /notes/{note_id}` | no | `{ note }` |
| `trakt.get_note_item` | `GET /notes/{note_id}/item` | no | `{ item }` |
| `trakt.update_note` | `PUT /notes/{note_id}` | yes | note |
| `trakt.delete_note` | `DELETE /notes/{note_id}` | yes | `{ ok: true }` |
| `trakt.list_smart_lists` | `GET /users/{user}/smart-lists` | no | `{ lists }` |
| `trakt.get_smart_list` | `GET /smart-lists/{list_id}` | no | `{ list }` |
| `trakt.list_smart_list_items` | `GET /smart-lists/{list_id}/items[/{type}/{sort_by}/{sort_how}]` | no | paginated `{ items }` |
| `trakt.create_smart_list` | `POST /users/me/smart-lists` | yes | smart list |
| `trakt.update_smart_list` | `PUT /users/me/smart-lists/{list_id}` | yes | smart list |
| `trakt.delete_smart_list` | `DELETE /users/me/smart-lists/{list_id}` | yes | `{ ok: true }` |
| `trakt.list_smart_list_templates` | `GET /smart-lists/templates` | no | `{ items }` |
| `trakt.list_smart_list_drafts` | `GET /users/{user}/smart-list-drafts` | no | `{ drafts }` |
| `trakt.get_list_smart_draft` | `GET /users/me/lists/{list_id}/smart-list-draft` | no | `{ draft }` |
| `trakt.convert_list_to_smart_list` | `POST /users/me/lists/{list_id}/smart-list-draft/convert` | yes | smart list |
| `trakt.report_item` | `POST {target}/report` for movie, show, season, episode, `/people/{id}`, `/users/{id}` | yes | Trakt response |
| `trakt.refresh_justwatch_links` (VIP) | `POST /{movies\|shows}/{id}/refresh/justwatch` | yes | Trakt response |

## Data syncs and integrations capabilities

Plex and streaming-service links are created in the Trakt web app (their
connect flows only return to trakt-owned URLs); these capabilities manage an
existing link. `trakt.get_plex_settings` and `trakt.update_plex_settings` drop
`webhook.url`, which embeds a scrobble token.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `trakt.list_user_list_comments` | `GET /users/{user}/{watchlist\|favorites}/comments/{sort}` | no | paginated `{ items }` |
| `trakt.list_data_syncs` | `GET /users/syncs[/{type}]` | no | paginated `{ items }` |
| `trakt.get_data_sync` | `GET /users/syncs/{sync_id}` | no | `{ sync }` |
| `trakt.undo_data_sync` | `DELETE /users/syncs/{sync_id}` | yes | `{ ok: true }` |
| `trakt.list_data_sync_items` | `GET /users/syncs/{sync_id}/{paused\|skipped}` | no | paginated `{ items }` |
| `trakt.get_plex_settings` | `GET /users/settings/plex` | no | `{ plex }` |
| `trakt.update_plex_settings` | `PUT /users/settings/plex` | yes | settings |
| `trakt.disconnect_plex` | `DELETE /users/settings/plex/connect` | yes | `{ ok: true }` |
| `trakt.list_plex_servers` | `GET /users/settings/plex/servers` | no | `{ servers }` |
| `trakt.get_plex_server` | `GET /users/settings/plex/servers/{server_id}` | no | `{ server }` |
| `trakt.sync_plex` | `POST /users/settings/plex/sync` | yes | Trakt response |
| `trakt.list_streaming_connections` | `GET /younify/connections` | no | `{ items }` |
| `trakt.refresh_streaming_service` | `POST /younify/users/refresh/{service_id}[/all_data]` | yes | Trakt response |
| `trakt.disconnect_streaming_service` | `DELETE /younify/users/services/{service_id}` | yes | `{ ok: true }` |
| `trakt.list_team_members` | `GET /team` | no | `{ items }` |

## Excluded endpoints

| Endpoint | Reason |
|---|---|
| `/oauth/*` (authorize, token, device code, revoke) | The auth flow itself, on `auth.trakt.tv`. |
| `GET /watchnow/sources[/{country}]`, `GET /movies/{id}/watchnow/{country}`, `GET /shows/{id}/watchnow/{country}`, episode watchnow, JustWatch link reads | Marked "Limited Access": not available to general API apps. |
| `PUT /users/avatar`, `PUT /users/set_cover` | Limited Access. |
| `GET /users/{id}/{type}/activities` | Limited Access. |
| `GET /people/{id}/lists/{type}/{sort}` | Deprecated in the spec. |
| `POST /users/settings/plex/connect`, `POST /younify/connect` | Interactive web-auth flows that only return to trakt-owned URLs. |

## Scope options (OAuth only)

Trakt's OAuth has no fine-grained scopes — the access token covers everything the app is registered for. For the proto `ScopeOption` we declare a single virtual scope:

| Scope | Label | Enables |
|---|---|---|
| `*` (single virtual scope `trakt:full`) | Full access (Trakt does not offer fine-grained scopes) | all `trakt.*` capabilities |

Policy gating is done capability-by-capability at allowlist time, not via OAuth scope.

## Verify method

**Probe:** `trakt.get_me` (`GET https://api.trakt.tv/users/me`). `verify()` runs this one capability; no other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify; refresh-token rotation is one-shot and the adapter MUST persist the new refresh token from each `/oauth/token` response.

**Required headers (all three, every call):** `Authorization: Bearer <token>`, `trakt-api-version: 2`, `trakt-api-key: <client_id>`. Omitting either of the last two returns 403.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect" (refresh-token rotation lost or user revoked the grant).
- 403 → `INVALID_TOKEN` if the headers are correct; otherwise `UPSTREAM_ERROR` (means a header is wrong, which is an adapter bug).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Three required headers on every call**: `Authorization: Bearer ...`, `trakt-api-version: 2`, `trakt-api-key: <client_id>`. Omitting any of the last two returns 403.
- **Refresh tokens** are issued and rotate. Trakt access tokens expire in ~3 months but rotation is one-shot — persist the new refresh token from each `/oauth/token` response.
- **Pagination via headers.** Every list response uses `X-Pagination-Page`, `-Limit`, `-Page-Count`, `-Item-Count`. Surface them as JSON fields in the adapter output.
- **External IDs.** Most write surfaces accept any of `trakt`, `imdb`, `tmdb`, `tvdb`, or `slug` inside the `ids` object. The adapter should accept whatever the agent has and not force resolution.
- **Rate limit:** 1000 calls / 5 min per user; POST/PUT/DELETE limited to 1 / sec per user. `Retry-After` on 429.
- **Sandbox: api-staging.trakt.tv** with separate client creds. Useful for write tests; document for ops.
- **Scrobble guard:** Trakt rejects scrobble actions for the same media within ~5 minutes of the last one to debounce double-counting. Surface 409 as a non-retryable bad-request, not an error.
- **No webhooks.** Polling only.

