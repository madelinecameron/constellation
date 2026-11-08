# Bluesky Connector Spec

**Provider ID:** `bluesky`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** U=5 A=5 S=5 (M=15) — timeline + DMs + writes; AT Proto write surface unique
**Status:** Spec draft — 2026-05-29

## Summary
Read the user's Bluesky timeline and notifications, post, reply, like, repost, follow, and DM via the AT Protocol PDS API. The adapter handles the AT Proto session-token dance internally so the user only ever enters a handle + app password.

## Provider config

```go
"bluesky": {
    ID:          "bluesky",
    DisplayName: "Bluesky",
    Description: "Read your Bluesky timeline and notifications, post, like, repost, follow, and DM",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "identifier",
            Label:    "Handle or DID",
            HelpText: "Your full handle, e.g. yourname.bsky.social, or your DID.",
        },
        {
            Name:        "app_password",
            Label:       "App password",
            HelpText:    "Create at bsky.app/settings/app-passwords — never use your main password. App passwords are long-lived; the adapter mints short-lived session JWTs from them.",
            DocURL:      "https://bsky.app/settings/app-passwords",
            Secret:      true,
            FormatRegex: `^[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}$`,
        },
        {
            Name:     "pds_host",
            Label:    "PDS host (optional)",
            HelpText: "Leave blank for bsky.social. Set to your custom PDS hostname (e.g. pds.example.com) if you self-host AT Proto.",
        },
    },
},
```

## Auth setup (operator notes)

No platform setup required. App passwords are user-supplied. The connector adapter:

1. Accepts `identifier` + `app_password` + optional `pds_host` (default `bsky.social`).
2. Calls `POST https://{pds_host}/xrpc/com.atproto.server.createSession` with `{identifier, password}` once at startup (or on first call), caches `accessJwt` (~2 hour TTL) and `refreshJwt` (~60 day TTL).
3. Refreshes via `com.atproto.server.refreshSession` when the access JWT 401s.
4. If the refresh JWT itself fails, the adapter returns `INVALID_TOKEN` so the user is prompted to reconnect.

DID resolution: if `identifier` is a handle, the createSession response also includes `did`; cache it for all `repo`-scoped calls below.

## Capabilities

All `app.bsky.*` reads are public; the auth is the user's identity. Writes go through `com.atproto.repo.*` against the signed-in DID. Every capability that creates, changes, or deletes data is declared `destructive: true`.

### `bluesky.get_profile`
- **Description:** Fetch a profile by handle or DID.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.actor.getProfile?actor={actor}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID; defaults to the signed-in user"}}}
  ```
- **Returns:** `{ did, handle, displayName, description, followsCount, followersCount, postsCount }`

### `bluesky.read_timeline`
- **Description:** Read the user's home timeline (following feed).
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getTimeline`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"algorithm": {"type": "string", "default": "reverse-chronological"}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50}, "cursor": {"type": "string"}}}
  ```
- **Returns:** `{ feed: [{post, reply, reason}], cursor }`

### `bluesky.read_author_feed`
- **Description:** Read posts authored by a specific account.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getAuthorFeed`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string"}, "filter": {"type": "string", "enum": ["posts_with_replies", "posts_no_replies", "posts_with_media", "posts_and_author_threads"], "default": "posts_no_replies"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["actor"]}
  ```
- **Returns:** `{ feed: [...], cursor }`

### `bluesky.get_thread`
- **Description:** Fetch a post plus its full reply tree.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getPostThread`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string", "description": "AT URI like at://did:plc:.../app.bsky.feed.post/<rkey>"}, "depth": {"type": "integer", "minimum": 0, "maximum": 1000, "default": 6}, "parentHeight": {"type": "integer", "default": 80}}, "required": ["uri"]}
  ```
- **Returns:** `{ thread: { post, parent, replies } }`

### `bluesky.search_posts`
- **Description:** Full-text post search.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.searchPosts`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"q": {"type": "string"}, "sort": {"type": "string", "enum": ["top", "latest"], "default": "latest"}, "since": {"type": "string", "format": "date-time"}, "until": {"type": "string", "format": "date-time"}, "lang": {"type": "string"}, "author": {"type": "string"}, "limit": {"type": "integer", "default": 25, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["q"]}
  ```
- **Returns:** `{ posts: [...], cursor }`

### `bluesky.search_actors`
- **Description:** Search for users by handle or display name.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.actor.searchActors`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"q": {"type": "string"}, "limit": {"type": "integer", "default": 25, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["q"]}
  ```
- **Returns:** `{ actors: [{did, handle, displayName}], cursor }`

### `bluesky.create_post`
- **Description:** Compose a new post (with optional reply parent, embed, or facets).
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.feed.post`)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "text": {"type": "string", "maxLength": 300},
      "reply_to_uri": {"type": "string", "description": "AT URI of parent post; adapter resolves parent + root"},
      "embed_uris": {"type": "array", "items": {"type": "string"}, "description": "Optional image blob URIs"},
      "embed_external": {
        "type": "object",
        "properties": {"uri": {"type": "string", "format": "uri"}, "title": {"type": "string"}, "description": {"type": "string"}}
      },
      "langs": {"type": "array", "items": {"type": "string"}, "default": ["en"]},
      "facets": {"type": "array", "description": "Pre-computed rich-text facets; if omitted, adapter parses mentions and URLs from text"}
    },
    "required": ["text"]
  }
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.delete_post`
- **Description:** Delete a post the user owns.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string"}}, "required": ["uri"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.like`
- **Description:** Like a post.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.feed.like`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string"}, "cid": {"type": "string", "description": "Content hash of the target post (returned by getPostThread)"}}, "required": ["uri", "cid"]}
  ```
- **Returns:** `{ uri, cid }` (URI of the like record)

### `bluesky.unlike`
- **Description:** Remove a previously created like.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"like_uri": {"type": "string", "description": "The like record's URI, not the post's"}}, "required": ["like_uri"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.repost`
- **Description:** Repost (boost) a post.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.feed.repost`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string"}, "cid": {"type": "string"}}, "required": ["uri", "cid"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.follow`
- **Description:** Follow another account.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.graph.follow`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Target handle or DID"}}, "required": ["actor"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.unfollow`
- **Description:** Stop following an account.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"follow_uri": {"type": "string"}}, "required": ["follow_uri"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.list_follows`
- **Description:** List who an account follows.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getFollows`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["actor"]}
  ```
- **Returns:** `{ subject, follows: [...], cursor }`

### `bluesky.list_followers`
- **Description:** List who follows an account.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getFollowers`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["actor"]}
  ```
- **Returns:** `{ subject, followers: [...], cursor }`

### `bluesky.read_notifications`
- **Description:** Fetch the user's notifications (mentions, replies, likes, follows, reposts).
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.notification.listNotifications`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}, "seenAt": {"type": "string", "format": "date-time"}}}
  ```
- **Returns:** `{ notifications: [{reason, author, record, isRead, indexedAt}], cursor }`

### `bluesky.mark_notifications_seen`
- **Description:** Mark notifications as seen up to a timestamp.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.notification.updateSeen`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"seenAt": {"type": "string", "format": "date-time"}}, "required": ["seenAt"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.upload_blob`
- **Description:** Upload an image (or other blob) and return a `blob` ref usable in `create_post`.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.uploadBlob`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"content_base64": {"type": "string"}, "mime_type": {"type": "string"}}, "required": ["content_base64", "mime_type"]}
  ```
- **Returns:** `{ blob: {$type, ref, mimeType, size} }`

### `bluesky.get_profiles`
- **Description:** Bulk-fetch multiple profiles by handle/DID.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.actor.getProfiles`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actors": {"type": "array", "items": {"type": "string"}, "maxItems": 25}}, "required": ["actors"]}
  ```
- **Returns:** `{ profiles: [...] }`

### `bluesky.get_likes`
- **Description:** List accounts that liked a post.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getLikes`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string"}, "cid": {"type": "string"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["uri"]}
  ```
- **Returns:** `{ likes: [{actor, createdAt, indexedAt}], cursor }`

### `bluesky.get_reposted_by`
- **Description:** List accounts that reposted a post.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getRepostedBy`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string"}, "cid": {"type": "string"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["uri"]}
  ```
- **Returns:** `{ repostedBy: [...], cursor }`

### `bluesky.get_actor_likes`
- **Description:** Posts the signed-in user (or another actor) has liked.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getActorLikes`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["actor"]}
  ```
- **Returns:** `{ feed: [...], cursor }`

### `bluesky.get_feed`
- **Description:** Pull posts from a custom feed generator (e.g. "Discover").
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getFeed`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"feed": {"type": "string", "description": "AT URI of the feed generator"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["feed"]}
  ```
- **Returns:** `{ feed: [...], cursor }`

### `bluesky.list_lists`
- **Description:** Lists curated by an actor (mod lists, user lists).
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getLists`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["actor"]}
  ```
- **Returns:** `{ lists: [...], cursor }`

### `bluesky.get_list`
- **Description:** Get a list's metadata and members.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getList`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of the list"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["list"]}
  ```
- **Returns:** `{ list, items: [...], cursor }`

### `bluesky.mute_actor`
- **Description:** Mute an actor (hides their content from the user's feeds).
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.graph.muteActor`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string"}}, "required": ["actor"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.unmute_actor`
- **Description:** Unmute an actor.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.graph.unmuteActor`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string"}}, "required": ["actor"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.block`
- **Description:** Block an actor (mutual hide + interaction wall).
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.graph.block`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string"}}, "required": ["actor"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.unblock`
- **Description:** Remove a block record.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"block_uri": {"type": "string"}}, "required": ["block_uri"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.resolve_handle`
- **Description:** Resolve a handle to its DID.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.identity.resolveHandle`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"handle": {"type": "string"}}, "required": ["handle"]}
  ```
- **Returns:** `{ did }`

### `bluesky.list_convos`
- **Description:** List Bluesky DM conversations (chat).
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.listConvos` (proxied by the PDS to the chat service via `atproto-proxy: did:web:api.bsky.chat#bsky_chat`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}, "readState": {"type": "string", "enum": ["unread"]}, "status": {"type": "string", "enum": ["accepted", "request"]}, "kind": {"type": "string", "enum": ["direct", "group"]}, "lockStatus": {"type": "string", "enum": ["unlocked", "locked", "locked-permanently"]}}}
  ```
- **Returns:** `{ convos: [{id, members, lastMessage, unreadCount}], cursor }`

### `bluesky.read_messages`
- **Description:** Read messages in a DM conversation.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.getMessages`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string"}, "limit": {"type": "integer", "default": 50, "maximum": 100}, "cursor": {"type": "string"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ messages: [...], cursor }`

### `bluesky.send_message`
- **Description:** Send a DM.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.sendMessage`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string"}, "text": {"type": "string", "maxLength": 1000}}, "required": ["convoId", "text"]}
  ```
- **Returns:** `{ id, sentAt, text }`

### `bluesky.search_actors_typeahead`
- **Description:** Autocomplete accounts by handle or display name prefix.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.actor.searchActorsTypeahead`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"q": {"type": "string", "description": "Search prefix typed by the user, like a partial handle."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10, "description": "Maximum number of items to return per page."}}, "required": ["q"]}
  ```
- **Returns:** `{ actors: [...] }`

### `bluesky.get_suggested_actors`
- **Description:** Accounts Bluesky suggests the signed-in user follow.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.actor.getSuggestions`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ actors: [...], cursor }`

### `bluesky.get_preferences`
- **Description:** Read the signed-in user's app preferences (saved feeds, content filters).
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.actor.getPreferences`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ preferences: [...] }`

### `bluesky.put_preferences`
- **Description:** **Destructive.** Replace the user's app preferences. Read them with get_preferences first.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.actor.putPreferences`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"preferences": {"type": "array", "items": {"type": "object"}, "description": "Full preferences array from get_preferences, edited; each item has $type."}}, "required": ["preferences"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.update_profile`
- **Description:** **Destructive.** Update the signed-in user's profile. Unset fields keep their value.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (reads `com.atproto.repo.getRecord` for `app.bsky.actor.profile/self` first, merges, writes with `swapRecord`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"displayName": {"type": "string", "maxLength": 640, "description": "New display name; empty string clears it."}, "description": {"type": "string", "maxLength": 2560, "description": "New bio text; empty string clears it."}, "pronouns": {"type": "string", "maxLength": 200, "description": "Pronouns shown on the profile; empty string clears them."}, "website": {"type": "string", "format": "uri", "description": "Website URL shown on the profile; empty string clears it."}, "avatar": {"type": "object", "description": "Blob object returned by upload_blob for the new avatar image."}, "banner": {"type": "object", "description": "Blob object returned by upload_blob for the new banner image."}, "pinnedPost": {"type": "object", "properties": {"uri": {"type": "string", "description": "AT URI of the post."}, "cid": {"type": "string", "description": "CID of the post."}}, "required": ["uri", "cid"], "description": "Post to pin, with uri and cid from a feed or thread result."}}}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.get_posts`
- **Description:** Fetch up to 25 posts by AT URI.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getPosts`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uris": {"type": "array", "items": {"type": "string"}, "maxItems": 25, "description": "Post AT URIs from feed, search, or thread results."}}, "required": ["uris"]}
  ```
- **Returns:** `{ posts: [...] }`

### `bluesky.get_quotes`
- **Description:** List posts that quote a given post.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getQuotes`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string", "description": "AT URI of the quoted post, from a feed or thread result."}, "cid": {"type": "string", "description": "Optional CID to only match quotes of that exact version."}, "sort": {"type": "string", "enum": ["latest", "top"], "description": "Newest first (latest, the default) or most liked first (top)."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["uri"]}
  ```
- **Returns:** `{ posts: [...], cursor }`

### `bluesky.get_list_feed`
- **Description:** Recent posts from members of a curated list.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getListFeed`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of the list, from list_lists."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["list"]}
  ```
- **Returns:** `{ feed: [...], cursor }`

### `bluesky.get_actor_feeds`
- **Description:** Custom feeds published by an account.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getActorFeeds`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID of the feed creator."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["actor"]}
  ```
- **Returns:** `{ feeds: [...], cursor }`

### `bluesky.get_feed_generator`
- **Description:** Get a custom feed's details and whether it is online.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getFeedGenerator`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"feed": {"type": "string", "description": "AT URI of the feed generator, from get_actor_feeds or preferences."}}, "required": ["feed"]}
  ```
- **Returns:** `{ view, isOnline, isValid }`

### `bluesky.get_feed_generators`
- **Description:** Get details for several custom feeds at once.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getFeedGenerators`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"feeds": {"type": "array", "items": {"type": "string"}, "maxItems": 25, "description": "Feed generator AT URIs, from get_actor_feeds or preferences."}}, "required": ["feeds"]}
  ```
- **Returns:** `{ feeds: [...] }`

### `bluesky.get_suggested_feeds`
- **Description:** Custom feeds Bluesky suggests for the signed-in user.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.getSuggestedFeeds`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ feeds: [...], cursor }`

### `bluesky.unrepost`
- **Description:** **Destructive.** Undo a repost by deleting the repost record.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord` (collection `app.bsky.feed.repost`; must be the signed-in user's record)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"repost_uri": {"type": "string", "description": "AT URI of the repost record returned by repost, not the post."}}, "required": ["repost_uri"]}
  ```
- **Returns:** `{ ok: true, repost_uri }`

### `bluesky.list_bookmarks`
- **Description:** List posts the signed-in user has bookmarked.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.bookmark.getBookmarks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ bookmarks: [...], cursor }`

### `bluesky.create_bookmark`
- **Description:** **Destructive.** Bookmark a post (private to the signed-in user).
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.bookmark.createBookmark`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string", "description": "AT URI of the post, from a feed or thread result."}, "cid": {"type": "string", "description": "CID of the post, from the same result as the uri."}}, "required": ["uri", "cid"]}
  ```
- **Returns:** `{ ok: true, uri }`

### `bluesky.delete_bookmark`
- **Description:** **Destructive.** Remove a post from the signed-in user's bookmarks.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.bookmark.deleteBookmark`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uri": {"type": "string", "description": "AT URI of the bookmarked post, from list_bookmarks."}}, "required": ["uri"]}
  ```
- **Returns:** `{ ok: true, uri }`

### `bluesky.list_blocks`
- **Description:** List accounts the signed-in user has blocked.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getBlocks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ blocks: [...], cursor }`

### `bluesky.list_mutes`
- **Description:** List accounts the signed-in user has muted.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getMutes`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ mutes: [...], cursor }`

### `bluesky.list_known_followers`
- **Description:** Followers of an account that the signed-in user also follows.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getKnownFollowers`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID of the account to inspect."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["actor"]}
  ```
- **Returns:** `{ subject, followers: [...], cursor }`

### `bluesky.get_relationships`
- **Description:** Follow and block relationships between one account and others.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getRelationships`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID the relationships are seen from."}, "others": {"type": "array", "items": {"type": "string"}, "maxItems": 30, "description": "Handles or DIDs to compare against, up to 30."}}, "required": ["actor"]}
  ```
- **Returns:** `{ actor, relationships: [...] }`

### `bluesky.get_suggested_follows`
- **Description:** Accounts suggested to follow based on a given account.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getSuggestedFollowsByActor`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID to base suggestions on."}}, "required": ["actor"]}
  ```
- **Returns:** `{ suggestions: [...], isFallback }`

### `bluesky.list_muted_lists`
- **Description:** Moderation lists the signed-in user has muted.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getListMutes`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ lists: [...], cursor }`

### `bluesky.list_blocked_lists`
- **Description:** Moderation lists the signed-in user has blocked.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getListBlocks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ lists: [...], cursor }`

### `bluesky.list_lists_with_membership`
- **Description:** The signed-in user's lists, flagged with whether an account is a member.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getListsWithMembership`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID to check membership for."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}, "purposes": {"type": "array", "items": {"type": "string", "enum": ["curatelist", "modlist"]}, "description": "Only include lists with these purposes."}}, "required": ["actor"]}
  ```
- **Returns:** `{ listsWithMembership: [...], cursor }`

### `bluesky.get_starter_pack`
- **Description:** Get a starter pack's details.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getStarterPack`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"starterPack": {"type": "string", "description": "AT URI of the starter pack, from list_actor_starter_packs or search."}}, "required": ["starterPack"]}
  ```
- **Returns:** `{ starterPack }`

### `bluesky.get_starter_packs`
- **Description:** Get details for up to 25 starter packs.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getStarterPacks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uris": {"type": "array", "items": {"type": "string"}, "maxItems": 25, "description": "Starter pack AT URIs, from list_actor_starter_packs or search."}}, "required": ["uris"]}
  ```
- **Returns:** `{ starterPacks: [...] }`

### `bluesky.list_actor_starter_packs`
- **Description:** Starter packs created by an account.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getActorStarterPacks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID of the starter pack creator."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["actor"]}
  ```
- **Returns:** `{ starterPacks: [...], cursor }`

### `bluesky.search_starter_packs`
- **Description:** Find starter packs whose name or description matches a query.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.searchStarterPacks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"q": {"type": "string", "description": "Search text."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["q"]}
  ```
- **Returns:** `{ starterPacks: [...], cursor }`

### `bluesky.mute_list`
- **Description:** **Destructive.** Mute every account on a moderation list.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.graph.muteActorList`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of the moderation list, from list_lists."}}, "required": ["list"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.unmute_list`
- **Description:** **Destructive.** Stop muting accounts on a moderation list.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.graph.unmuteActorList`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of the muted list, from list_muted_lists."}}, "required": ["list"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.mute_thread`
- **Description:** **Destructive.** Mute notifications from a thread.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.graph.muteThread`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"root": {"type": "string", "description": "AT URI of the thread's root post, from get_thread."}}, "required": ["root"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.unmute_thread`
- **Description:** **Destructive.** Unmute notifications from a thread.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.graph.unmuteThread`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"root": {"type": "string", "description": "AT URI of the muted thread's root post."}}, "required": ["root"]}
  ```
- **Returns:** `{ ok: true }`

### `bluesky.block_list`
- **Description:** **Destructive.** Block every account on a moderation list.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.graph.listblock`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of the moderation list, from list_lists."}}, "required": ["list"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.unblock_list`
- **Description:** **Destructive.** Remove a list block.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord` (collection `app.bsky.graph.listblock`; must be the signed-in user's record)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"listblock_uri": {"type": "string", "description": "AT URI of the list block record returned by block_list."}}, "required": ["listblock_uri"]}
  ```
- **Returns:** `{ ok: true, listblock_uri }`

### `bluesky.create_list`
- **Description:** **Destructive.** Create a curated or moderation list owned by the signed-in user.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.graph.list`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"name": {"type": "string", "maxLength": 64, "description": "List name shown to users."}, "purpose": {"type": "string", "enum": ["curatelist", "modlist", "referencelist"], "default": "curatelist", "description": "curatelist for feeds, modlist for muting or blocking, referencelist for references."}, "description": {"type": "string", "maxLength": 3000, "description": "Optional list description."}}, "required": ["name"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.update_list`
- **Description:** **Destructive.** Rename a list or change its description.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (reads the list record first, merges, writes with `swapRecord`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of a list owned by the signed-in user, from list_lists."}, "name": {"type": "string", "maxLength": 64, "description": "New list name."}, "description": {"type": "string", "maxLength": 3000, "description": "New description; empty string clears it."}}, "required": ["list"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.delete_list`
- **Description:** **Destructive.** Delete a list owned by the signed-in user.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord` (collection `app.bsky.graph.list`; must be the signed-in user's record)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of a list owned by the signed-in user, from list_lists."}}, "required": ["list"]}
  ```
- **Returns:** `{ ok: true, list }`

### `bluesky.add_list_member`
- **Description:** **Destructive.** Add an account to a list owned by the signed-in user.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.graph.listitem`; handles resolved to DIDs via `getProfile`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of a list owned by the signed-in user, from list_lists."}, "actor": {"type": "string", "description": "Handle or DID of the account to add."}}, "required": ["list", "actor"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.remove_list_member`
- **Description:** **Destructive.** Remove an account from a list.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord` (collection `app.bsky.graph.listitem`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"listitem_uri": {"type": "string", "description": "AT URI of the list item, from add_list_member or get_list items."}}, "required": ["listitem_uri"]}
  ```
- **Returns:** `{ ok: true, listitem_uri }`

### `bluesky.get_unread_notification_count`
- **Description:** Count unread notifications for the signed-in user.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.notification.getUnreadCount`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"priority": {"type": "boolean", "description": "Only count priority notifications (from followed accounts)."}, "seenAt": {"type": "string", "format": "date-time", "description": "Count notifications newer than this time instead of the last seen time."}}}
  ```
- **Returns:** `{ count }`

### `bluesky.get_notification_preferences`
- **Description:** Read which notification types are shown and pushed.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.notification.getPreferences`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ preferences }`

### `bluesky.put_notification_preferences`
- **Description:** **Destructive.** Change notification settings. Only the types passed are updated.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.notification.putPreferencesV2`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"follow": {"type": "object", "description": "Who triggers it, and whether it shows in the list and as a push.", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "list", "push"]}, "like": {"type": "object", "description": "Who triggers it, and whether it shows in the list and as a push.", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "list", "push"]}, "likeViaRepost": {"type": "object", "description": "Who triggers it, and whether it shows in the list and as a push.", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "list", "push"]}, "mention": {"type": "object", "description": "Who triggers it, and whether it shows in the list and as a push.", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "list", "push"]}, "quote": {"type": "object", "description": "Who triggers it, and whether it shows in the list and as a push.", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "list", "push"]}, "reply": {"type": "object", "description": "Who triggers it, and whether it shows in the list and as a push.", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "list", "push"]}, "repost": {"type": "object", "description": "Who triggers it, and whether it shows in the list and as a push.", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "list", "push"]}, "repostViaRepost": {"type": "object", "description": "Who triggers it, and whether it shows in the list and as a push.", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "list", "push"]}, "starterpackJoined": {"type": "object", "description": "Whether it shows in the notifications list and as a push.", "properties": {"list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["list", "push"]}, "subscribedPost": {"type": "object", "description": "Whether it shows in the notifications list and as a push.", "properties": {"list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["list", "push"]}, "unverified": {"type": "object", "description": "Whether it shows in the notifications list and as a push.", "properties": {"list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["list", "push"]}, "verified": {"type": "object", "description": "Whether it shows in the notifications list and as a push.", "properties": {"list": {"type": "boolean", "description": "Show in the notifications list."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["list", "push"]}}}
  ```
- **Returns:** `{ preferences }`

### `bluesky.list_activity_subscriptions`
- **Description:** Accounts whose new posts or replies the user gets notified about.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.notification.listActivitySubscriptions`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ subscriptions: [...], cursor }`

### `bluesky.put_activity_subscription`
- **Description:** **Destructive.** Subscribe to, or unsubscribe from, an account's new posts and replies.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.notification.putActivitySubscription`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID of the account to subscribe to."}, "post": {"type": "boolean", "default": false, "description": "Notify on new top-level posts."}, "reply": {"type": "boolean", "default": false, "description": "Notify on new replies. Set both false to unsubscribe."}}, "required": ["actor"]}
  ```
- **Returns:** `{ subject, activitySubscription }`

### `bluesky.get_labeler_services`
- **Description:** Get details of moderation labeler services by DID.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.labeler.getServices`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"dids": {"type": "array", "items": {"type": "string"}, "description": "Labeler DIDs, for example from get_preferences labelers."}, "detailed": {"type": "boolean", "default": false, "description": "Include each labeler's label policies."}}, "required": ["dids"]}
  ```
- **Returns:** `{ views: [...] }`

### `bluesky.query_labels`
- **Description:** Find moderation labels applied to accounts or records.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.label.queryLabels`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"uriPatterns": {"type": "array", "items": {"type": "string"}, "description": "AT URIs or DIDs to match; a trailing * matches a prefix."}, "sources": {"type": "array", "items": {"type": "string"}, "description": "Only labels from these labeler DIDs."}, "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50, "description": "Maximum number of labels to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["uriPatterns"]}
  ```
- **Returns:** `{ labels: [...], cursor }`

### `bluesky.create_report`
- **Description:** **Destructive.** Report an account or post to Bluesky moderation.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.moderation.createReport` (the PDS proxies the report to Bluesky moderation)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"reasonType": {"type": "string", "enum": ["reasonSpam", "reasonViolation", "reasonMisleading", "reasonSexual", "reasonRude", "reasonOther", "reasonAppeal"], "description": "Category of the problem being reported."}, "reason": {"type": "string", "maxLength": 2000, "description": "Optional details for moderators."}, "subject_uri": {"type": "string", "description": "AT URI of the reported post; use with subject_cid."}, "subject_cid": {"type": "string", "description": "CID of the reported post, from the same result as its uri."}, "subject_did": {"type": "string", "description": "Handle or DID of the reported account, when reporting an account."}}, "required": ["reasonType"]}
  ```
- **Returns:** `{ id, reasonType, subject, createdAt }`

### `bluesky.get_record`
- **Description:** Read one raw record from an account's repository.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.repo.getRecord`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"repo": {"type": "string", "description": "Handle or DID that owns the record."}, "collection": {"type": "string", "description": "Record type NSID, like app.bsky.feed.post."}, "rkey": {"type": "string", "description": "Record key, the last segment of the record's AT URI."}, "cid": {"type": "string", "description": "Optional CID of a specific record version."}}, "required": ["repo", "collection", "rkey"]}
  ```
- **Returns:** `{ uri, cid, value }`

### `bluesky.list_records`
- **Description:** List raw records of one type in an account's repository.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.repo.listRecords`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"repo": {"type": "string", "description": "Handle or DID that owns the records."}, "collection": {"type": "string", "description": "Record type NSID, like app.bsky.graph.follow."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}, "reverse": {"type": "boolean", "default": false, "description": "Return oldest records first."}}, "required": ["repo", "collection"]}
  ```
- **Returns:** `{ records: [...], cursor }`

### `bluesky.describe_repo`
- **Description:** Describe an account repository: handle, DID document, record types.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.repo.describeRepo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"repo": {"type": "string", "description": "Handle or DID; defaults to the signed-in user."}}}
  ```
- **Returns:** `{ did, handle, handleIsCorrect, collections, didDoc }`

### `bluesky.get_session`
- **Description:** Show the signed-in account's session details (handle, DID, email status).
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.server.getSession` (`accessJwt` / `refreshJwt` dropped if present)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ did, handle, email, emailConfirmed, active, ... }`

### `bluesky.describe_server`
- **Description:** Describe the account's PDS server (domains, links, policies).
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.server.describeServer`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ did, availableUserDomains, links, ... }`

### `bluesky.resolve_did`
- **Description:** Resolve a DID to its DID document.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.identity.resolveDid`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"did": {"type": "string", "description": "DID to resolve, like did:plc:abc."}}, "required": ["did"]}
  ```
- **Returns:** `{ didDoc }`

### `bluesky.resolve_identity`
- **Description:** Resolve a handle or DID to a verified DID, handle and DID document.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.identity.resolveIdentity`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"identifier": {"type": "string", "description": "Handle or DID to resolve."}}, "required": ["identifier"]}
  ```
- **Returns:** `{ did, handle, didDoc }`

### `bluesky.get_convo`
- **Description:** Get one DM conversation with its members and last message.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.getConvo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.get_convo_for_members`
- **Description:** **Destructive.** Find the DM conversation with given accounts, creating it if none exists.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.getConvoForMembers` (creates the conversation if none exists; handles resolved to DIDs via the PDS)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"members": {"type": "array", "items": {"type": "string"}, "maxItems": 10, "description": "Handles or DIDs of the other members, up to 10."}}, "required": ["members"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.get_convo_availability`
- **Description:** Check whether the user can start a DM with given accounts.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.getConvoAvailability`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"members": {"type": "array", "items": {"type": "string"}, "maxItems": 10, "description": "Handles or DIDs of the other members, up to 10."}}, "required": ["members"]}
  ```
- **Returns:** `{ canChat, convo }`

### `bluesky.list_convo_requests`
- **Description:** List pending DM requests from accounts the user has not accepted.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.listConvoRequests`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ requests: [...], cursor }`

### `bluesky.get_chat_unread_counts`
- **Description:** Count unread accepted conversations and unread DM requests.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.getUnreadCounts`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ unreadAcceptedConvos, unreadRequestConvos }`

### `bluesky.get_chat_log`
- **Description:** Read the DM event log (new messages, reactions, read state) since a cursor.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.getLog`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ logs: [...], cursor }`

### `bluesky.send_message_batch`
- **Description:** **Destructive.** Send up to 100 DMs, each to a given conversation.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.sendMessageBatch`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"items": {"type": "array", "maxItems": 100, "description": "Messages to send, each with a convoId and text.", "items": {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "text": {"type": "string", "maxLength": 1000, "description": "Message text."}}, "required": ["convoId", "text"]}}}, "required": ["items"]}
  ```
- **Returns:** `{ items: [...] }`

### `bluesky.delete_message_for_self`
- **Description:** **Destructive.** Delete a DM from the user's own view of the conversation.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.deleteMessageForSelf`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "messageId": {"type": "string", "description": "Message id, from read_messages."}}, "required": ["convoId", "messageId"]}
  ```
- **Returns:** `{ id, ok: true }`

### `bluesky.add_reaction`
- **Description:** **Destructive.** React to a DM with an emoji.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.addReaction`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "messageId": {"type": "string", "description": "Message id, from read_messages."}, "value": {"type": "string", "maxLength": 64, "description": "A single emoji, like a thumbs up."}}, "required": ["convoId", "messageId", "value"]}
  ```
- **Returns:** `{ message }`

### `bluesky.remove_reaction`
- **Description:** **Destructive.** Remove the user's emoji reaction from a DM.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.removeReaction`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "messageId": {"type": "string", "description": "Message id, from read_messages."}, "value": {"type": "string", "maxLength": 64, "description": "The emoji previously added."}}, "required": ["convoId", "messageId", "value"]}
  ```
- **Returns:** `{ message }`

### `bluesky.mark_convo_read`
- **Description:** **Destructive.** Mark a DM conversation as read.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.updateRead`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "messageId": {"type": "string", "description": "Optional message id to mark read up to, from read_messages."}}, "required": ["convoId"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.mark_all_convos_read`
- **Description:** **Destructive.** Mark every DM conversation as read.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.updateAllRead`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"status": {"type": "string", "enum": ["accepted", "request"], "description": "Only mark accepted conversations or only requests as read."}}}
  ```
- **Returns:** `{ updatedCount }`

### `bluesky.accept_convo`
- **Description:** **Destructive.** Accept a DM request so it moves to the main inbox.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.acceptConvo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convo_requests."}}, "required": ["convoId"]}
  ```
- **Returns:** `{ ok: true, rev }`

### `bluesky.mute_convo`
- **Description:** **Destructive.** Mute notifications for a DM conversation.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.muteConvo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.unmute_convo`
- **Description:** **Destructive.** Unmute notifications for a DM conversation.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.unmuteConvo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.leave_convo`
- **Description:** **Destructive.** Leave a DM conversation; it disappears from the user's inbox.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.leaveConvo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ convoId, rev }`

### `bluesky.set_threadgate`
- **Description:** **Destructive.** Set who can reply to one of the user's posts and hide replies. Unset fields stay as they are.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (collection `app.bsky.feed.threadgate`, rkey = the post's rkey; existing gate read first and swapped)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"post_uri": {"type": "string", "description": "AT URI of a post by the signed-in user, from create_post or a feed."}, "everyone": {"type": "boolean", "description": "Let anyone reply; allow and allow_lists are ignored."}, "allow": {"type": "array", "items": {"type": "string", "enum": ["mention", "follower", "following"]}, "description": "Who may reply. Pass an empty list and no allow_lists to block all replies."}, "allow_lists": {"type": "array", "items": {"type": "string"}, "description": "AT URIs of lists whose members may reply, from list_lists."}, "hidden_replies": {"type": "array", "items": {"type": "string"}, "maxItems": 300, "description": "AT URIs of replies to hide, from get_thread. Replaces the current hidden list."}}, "required": ["post_uri"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.delete_threadgate`
- **Description:** **Destructive.** Remove reply limits from one of the user's posts.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord` (collection `app.bsky.feed.threadgate`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"post_uri": {"type": "string", "description": "AT URI of a post by the signed-in user."}}, "required": ["post_uri"]}
  ```
- **Returns:** `{ ok: true, post_uri }`

### `bluesky.set_postgate`
- **Description:** **Destructive.** Block quotes of one of the user's posts or detach quotes. Unset fields stay as they are.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (collection `app.bsky.feed.postgate`, rkey = the post's rkey)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"post_uri": {"type": "string", "description": "AT URI of a post by the signed-in user, from create_post or a feed."}, "disable_quotes": {"type": "boolean", "description": "True stops others from quoting the post; false allows quotes again."}, "detached_quote_uris": {"type": "array", "items": {"type": "string"}, "maxItems": 50, "description": "AT URIs of quote posts to detach, from get_quotes. Replaces the current list."}}, "required": ["post_uri"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.delete_postgate`
- **Description:** **Destructive.** Remove quote limits from one of the user's posts.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord` (collection `app.bsky.feed.postgate`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"post_uri": {"type": "string", "description": "AT URI of a post by the signed-in user."}}, "required": ["post_uri"]}
  ```
- **Returns:** `{ ok: true, post_uri }`

### `bluesky.set_status`
- **Description:** **Destructive.** Show a live status badge on the signed-in user's profile.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (collection `app.bsky.actor.status`, rkey `self`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"status": {"type": "string", "enum": ["live"], "default": "live", "description": "Status to show. Only live is defined today."}, "durationMinutes": {"type": "integer", "minimum": 1, "maximum": 1440, "description": "How long the status lasts, in minutes."}, "link_url": {"type": "string", "description": "https URL of the live stream to attach to the status."}, "link_title": {"type": "string", "description": "Title shown on the attached link card."}, "link_description": {"type": "string", "description": "Description shown on the attached link card."}}}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.clear_status`
- **Description:** **Destructive.** Remove the live status from the signed-in user's profile.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord` (collection `app.bsky.actor.status`, rkey `self`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ ok }`

### `bluesky.set_content_visibility`
- **Description:** **Destructive.** Ask apps to keep the user's posts out of algorithmic recommendations.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (collection `app.bsky.actor.contentVisibilityDeclaration`, rkey `self`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"hideFromAlgorithmicRecommendations": {"type": "boolean", "description": "True to opt out of recommendation feeds, false to opt back in."}}, "required": ["hideFromAlgorithmicRecommendations"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.create_profile_link`
- **Description:** **Destructive.** Add a link to the signed-in user's profile.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.actor.link`; then `putRecord` on the profile to append it to `links` when `show_on_profile`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"url": {"type": "string", "description": "https URL the link points to."}, "title": {"type": "string", "maxLength": 40, "description": "Label for the link. Apps fall back to the domain."}, "show_on_profile": {"type": "boolean", "default": true, "description": "Also append the link to the profile's visible links."}}, "required": ["url"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.delete_profile_link`
- **Description:** **Destructive.** Remove a link from the signed-in user's profile and delete it.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord` (drops the ref from the profile's `links` via `putRecord` first)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"link_uri": {"type": "string", "description": "AT URI of the link record, from create_profile_link or list_records."}}, "required": ["link_uri"]}
  ```
- **Returns:** `{ ok, link_uri }`

### `bluesky.send_interactions`
- **Description:** **Destructive.** Tell a custom feed which posts the user saw, liked or wants less of.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.feed.sendInteractions` (when `feed_service_did` is given, first checks it equals `view.did` from `app.bsky.feed.getFeedGenerator` for `feed`, then sets `atproto-proxy: <feed_service_did>#bsky_fg`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"feed": {"type": "string", "description": "AT URI of the feed the posts came from, from get_feed_generator."}, "feed_service_did": {"type": "string", "description": "Feed service DID, the view.did of get_feed_generator. Needs feed and must match it."}, "interactions": {"type": "array", "maxItems": 100, "description": "Interactions to report, one per feed item.", "items": {"type": "object", "properties": {"item": {"type": "string", "description": "AT URI of the post, from get_feed."}, "event": {"type": "string", "enum": ["requestLess", "requestMore", "clickthroughItem", "clickthroughAuthor", "clickthroughReposter", "clickthroughEmbed", "interactionSeen", "interactionLike", "interactionRepost", "interactionReply", "interactionQuote", "interactionShare"], "description": "What the user did with the item."}, "feedContext": {"type": "string", "description": "feedContext value from the get_feed entry, if any."}, "reqId": {"type": "string", "description": "reqId value from the get_feed response, if any."}}, "required": ["item", "event"]}}}, "required": ["interactions"]}
  ```
- **Returns:** `{ ok, sent }`

### `bluesky.search_posts_v2`
- **Description:** Search posts with structured filters for authors, links, tags, media and replies.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.feed.searchPostsV2`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"query": {"type": "string", "description": "Search text. Needed unless at least one filter is set."}, "sort": {"type": "string", "enum": ["recent", "top"], "description": "Order results by recency or by search ranking."}, "authors": {"type": "array", "items": {"type": "string"}, "description": "Only posts by these handles or DIDs."}, "mentions": {"type": "array", "items": {"type": "string"}, "description": "Only posts mentioning these handles or DIDs."}, "domains": {"type": "array", "items": {"type": "string"}, "description": "Only posts linking to these domains."}, "urls": {"type": "array", "items": {"type": "string"}, "description": "Only posts linking to these URLs."}, "embeddedAtUris": {"type": "array", "items": {"type": "string"}, "description": "Only posts embedding these AT URIs, such as quoted posts."}, "hashtags": {"type": "array", "items": {"type": "string"}, "description": "Only posts with these hashtags, without the # sign."}, "excludeAuthors": {"type": "array", "items": {"type": "string"}, "description": "Skip posts by these handles or DIDs."}, "excludeMentions": {"type": "array", "items": {"type": "string"}, "description": "Skip posts mentioning these handles or DIDs."}, "excludeDomains": {"type": "array", "items": {"type": "string"}, "description": "Skip posts linking to these domains."}, "excludeUrls": {"type": "array", "items": {"type": "string"}, "description": "Skip posts linking to these URLs."}, "excludeEmbeddedAtUris": {"type": "array", "items": {"type": "string"}, "description": "Skip posts embedding these AT URIs."}, "excludeHashtags": {"type": "array", "items": {"type": "string"}, "description": "Skip posts with these hashtags, without the # sign."}, "languages": {"type": "array", "items": {"type": "string"}, "description": "Only posts in these language codes, such as en or ja."}, "excludeLanguages": {"type": "array", "items": {"type": "string"}, "description": "Skip posts in these language codes."}, "since": {"type": "string", "description": "Only posts indexed at or after this date or datetime."}, "until": {"type": "string", "description": "Only posts indexed before this date or datetime."}, "allTime": {"type": "boolean", "description": "Search the full index instead of recent posts only."}, "hasMedia": {"type": "boolean", "description": "Only posts with images or video."}, "hasVideo": {"type": "boolean", "description": "Only posts with video."}, "replyParentUri": {"type": "string", "description": "Only direct replies to this post AT URI."}, "threadRootUri": {"type": "string", "description": "Only posts in the thread started by this post AT URI."}, "excludeReplies": {"type": "boolean", "description": "Leave replies out. Do not combine with repliesOnly."}, "repliesOnly": {"type": "boolean", "description": "Only replies. Do not combine with excludeReplies."}, "following": {"type": "boolean", "description": "Only posts from accounts the user follows."}, "queryLanguage": {"type": "string", "enum": ["ja", "zh", "ko", "th", "ar"], "description": "Language hint for the query text. Leave empty to auto-detect."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ posts, cursor, hitsTotal, detectedQueryLanguages }`

### `bluesky.list_drafts`
- **Description:** List the signed-in user's saved post drafts.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.draft.getDrafts`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ drafts, cursor }`

### `bluesky.create_draft`
- **Description:** **Destructive.** Save a post or thread as a private draft.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.draft.createDraft`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"posts": {"type": "array", "maxItems": 100, "description": "Posts in the draft. More than one makes a thread.", "items": {"type": "object", "properties": {"text": {"type": "string", "maxLength": 1000, "description": "Post text. May be longer than a post and trimmed later."}, "link_url": {"type": "string", "description": "https URL to attach as a link card."}, "quote_uri": {"type": "string", "description": "AT URI of a post to quote, from a feed or search."}, "quote_cid": {"type": "string", "description": "CID of the quoted post. Needed with quote_uri."}}, "required": ["text"]}}, "langs": {"type": "array", "items": {"type": "string"}, "maxItems": 3, "description": "Language codes of the text, such as en."}, "deviceName": {"type": "string", "maxLength": 100, "description": "Label for where the draft was saved, shown in the drafts list."}, "reply_rules": {"type": "array", "items": {"type": "string", "enum": ["mention", "follower", "following"]}, "description": "Who may reply once published. Empty array means nobody."}, "reply_lists": {"type": "array", "items": {"type": "string"}, "description": "AT URIs of lists whose members may reply, from list_lists."}, "disable_quotes": {"type": "boolean", "default": false, "description": "Block quoting once the draft is published."}}, "required": ["posts"]}
  ```
- **Returns:** `{ id }`

### `bluesky.update_draft`
- **Description:** **Destructive.** Replace the contents of a saved draft.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.draft.updateDraft`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string", "description": "Draft id, from list_drafts or create_draft.", "x-enum-from": "bluesky.list_drafts"}, "posts": {"type": "array", "maxItems": 100, "description": "Posts in the draft. More than one makes a thread.", "items": {"type": "object", "properties": {"text": {"type": "string", "maxLength": 1000, "description": "Post text. May be longer than a post and trimmed later."}, "link_url": {"type": "string", "description": "https URL to attach as a link card."}, "quote_uri": {"type": "string", "description": "AT URI of a post to quote, from a feed or search."}, "quote_cid": {"type": "string", "description": "CID of the quoted post. Needed with quote_uri."}}, "required": ["text"]}}, "langs": {"type": "array", "items": {"type": "string"}, "maxItems": 3, "description": "Language codes of the text, such as en."}, "deviceName": {"type": "string", "maxLength": 100, "description": "Label for where the draft was saved, shown in the drafts list."}, "reply_rules": {"type": "array", "items": {"type": "string", "enum": ["mention", "follower", "following"]}, "description": "Who may reply once published. Empty array means nobody."}, "reply_lists": {"type": "array", "items": {"type": "string"}, "description": "AT URIs of lists whose members may reply, from list_lists."}, "disable_quotes": {"type": "boolean", "default": false, "description": "Block quoting once the draft is published."}}, "required": ["id", "posts"]}
  ```
- **Returns:** `{ ok, id }`

### `bluesky.delete_draft`
- **Description:** **Destructive.** Delete a saved draft.
- **HTTP:** `POST https://{pds}/xrpc/app.bsky.draft.deleteDraft`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string", "description": "Draft id, from list_drafts or create_draft.", "x-enum-from": "bluesky.list_drafts"}}, "required": ["id"]}
  ```
- **Returns:** `{ ok, id }`

### `bluesky.create_starter_pack`
- **Description:** **Destructive.** Create a starter pack from one of the user's lists and up to 3 feeds.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.graph.starterpack`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"name": {"type": "string", "maxLength": 50, "description": "Starter pack name shown to new users."}, "description": {"type": "string", "maxLength": 300, "description": "Short text explaining who the pack is for."}, "list": {"type": "string", "description": "AT URI of a list the user owns, from create_list or list_lists."}, "feeds": {"type": "array", "items": {"type": "string"}, "maxItems": 3, "description": "AT URIs of up to 3 feeds to include, from get_actor_feeds."}}, "required": ["name", "list"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.update_starter_pack`
- **Description:** **Destructive.** Edit a starter pack the user owns. Unset fields keep their value.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (reads the record first, swaps on its CID)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"starter_pack": {"type": "string", "description": "AT URI of a starter pack the user owns, from list_actor_starter_packs."}, "name": {"type": "string", "maxLength": 50, "description": "New starter pack name."}, "description": {"type": "string", "maxLength": 300, "description": "New description. Pass an empty string to clear it."}, "list": {"type": "string", "description": "AT URI of a list the user owns, from create_list or list_lists."}, "feeds": {"type": "array", "items": {"type": "string"}, "maxItems": 3, "description": "Replacement feed AT URIs. Pass an empty array to clear them."}}, "required": ["starter_pack"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.delete_starter_pack`
- **Description:** **Destructive.** Delete a starter pack the user owns. The underlying list is kept.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"starter_pack": {"type": "string", "description": "AT URI of a starter pack the user owns, from list_actor_starter_packs."}}, "required": ["starter_pack"]}
  ```
- **Returns:** `{ ok, starter_pack }`

### `bluesky.list_starter_packs_with_membership`
- **Description:** List the user's starter packs and whether an account is in each.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.getStarterPacksWithMembership`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID of the account to check."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["actor"]}
  ```
- **Returns:** `{ starterPacksWithMembership, cursor }`

### `bluesky.search_starter_packs_v2`
- **Description:** Find starter packs matching a query, with an estimated total hit count.
- **HTTP:** `GET https://{pds}/xrpc/app.bsky.graph.searchStarterPacksV2`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"q": {"type": "string", "description": "Search text."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["q"]}
  ```
- **Returns:** `{ starterPacks, cursor, hitsTotal }`

### `bluesky.opt_out_of_list`
- **Description:** **Destructive.** Ask to be hidden from a public reference list someone else made.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.createRecord` (collection `app.bsky.graph.referencelistoptout`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"list": {"type": "string", "description": "AT URI of the reference list, from list_lists_with_membership or get_list."}}, "required": ["list"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.undo_list_opt_out`
- **Description:** **Destructive.** Withdraw an earlier opt-out from a reference list.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.deleteRecord`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"optout_uri": {"type": "string", "description": "AT URI returned by opt_out_of_list."}}, "required": ["optout_uri"]}
  ```
- **Returns:** `{ ok, optout_uri }`

### `bluesky.set_activity_subscription_policy`
- **Description:** **Destructive.** Choose who may subscribe to notifications about the user's posts.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (collection `app.bsky.notification.declaration`, rkey `self`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"allowSubscriptions": {"type": "string", "enum": ["followers", "mutuals", "none"], "description": "Accounts allowed to subscribe to the user's activity."}}, "required": ["allowSubscriptions"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.list_convo_members`
- **Description:** List the members of a DM or group conversation.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.convo.getConvoMembers`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["convoId"]}
  ```
- **Returns:** `{ members, cursor }`

### `bluesky.lock_convo`
- **Description:** **Destructive.** Lock a group chat so nobody can post new messages or reactions.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.lockConvo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.unlock_convo`
- **Description:** **Destructive.** Unlock a group chat so members can post again.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.convo.unlockConvo`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.get_chat_status`
- **Description:** Check whether the user can chat and create group chats.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.actor.getStatus`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ chatDisabled, canCreateGroups, groupMemberLimit }`

### `bluesky.set_chat_declaration`
- **Description:** **Destructive.** Choose who may start DMs with the user or invite them to groups.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.repo.putRecord` (PDS record, collection `chat.bsky.actor.declaration`, rkey `self`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"allowIncoming": {"type": "string", "enum": ["all", "following", "none"], "description": "Who may start a new DM with the user."}, "allowGroupInvites": {"type": "string", "enum": ["all", "following", "none"], "description": "Who may add the user to a group chat."}}, "required": ["allowIncoming"]}
  ```
- **Returns:** `{ uri, cid }`

### `bluesky.get_chat_notification_preferences`
- **Description:** Read the user's DM and DM request notification settings.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.notification.getPreferences`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ preferences }`

### `bluesky.put_chat_notification_preferences`
- **Description:** **Destructive.** Change DM notification settings. Omitted groups stay unchanged.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.notification.putPreferences`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"chat": {"type": "object", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "push"], "description": "Settings for messages in accepted conversations."}, "chatRequest": {"type": "object", "properties": {"include": {"type": "string", "enum": ["all", "follows"], "description": "Notify for everyone or only accounts the user follows."}, "push": {"type": "boolean", "description": "Send a push notification."}}, "required": ["include", "push"], "description": "Settings for new message requests."}}}
  ```
- **Returns:** `{ preferences }`

### `bluesky.create_group_chat`
- **Description:** **Destructive.** Start a new group chat. Members get an invite they must accept.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.createGroup` (handles resolved to DIDs via `getProfile`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"name": {"type": "string", "maxLength": 50, "description": "Group chat name."}, "members": {"type": "array", "items": {"type": "string"}, "maxItems": 50, "description": "Handles or DIDs to invite. The user joins automatically."}}, "required": ["name", "members"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.edit_group_chat`
- **Description:** **Destructive.** Rename a group chat the user owns.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.editGroup`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "name": {"type": "string", "maxLength": 50, "description": "Group chat name."}}, "required": ["convoId", "name"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.add_group_members`
- **Description:** **Destructive.** Invite more accounts to a group chat.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.addMembers`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "members": {"type": "array", "items": {"type": "string"}, "maxItems": 50, "description": "Handles or DIDs to invite."}}, "required": ["convoId", "members"]}
  ```
- **Returns:** `{ convo, addedMembers }`

### `bluesky.remove_group_members`
- **Description:** **Destructive.** Remove members from a group chat the user owns.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.removeMembers`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "members": {"type": "array", "items": {"type": "string"}, "maxItems": 50, "description": "Handles or DIDs to remove, from list_convo_members."}}, "required": ["convoId", "members"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.create_group_join_link`
- **Description:** **Destructive.** Create an invite link for a group chat the user owns.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.createJoinLink`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "joinRule": {"type": "string", "enum": ["anyone", "followedByOwner"], "description": "Who may use the link: anyone, or only accounts the owner follows."}, "requireApproval": {"type": "boolean", "default": false, "description": "Hold join requests until the owner approves them."}}, "required": ["convoId"]}
  ```
- **Returns:** `{ joinLink }`

### `bluesky.edit_group_join_link`
- **Description:** **Destructive.** Change who can use a group chat's invite link.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.editJoinLink`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "joinRule": {"type": "string", "enum": ["anyone", "followedByOwner"], "description": "Who may use the link: anyone, or only accounts the owner follows."}, "requireApproval": {"type": "boolean", "description": "Hold join requests until the owner approves them."}}, "required": ["convoId"]}
  ```
- **Returns:** `{ joinLink }`

### `bluesky.enable_group_join_link`
- **Description:** **Destructive.** Turn a disabled group chat invite link back on.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.enableJoinLink`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ joinLink }`

### `bluesky.disable_group_join_link`
- **Description:** **Destructive.** Turn off a group chat's invite link.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.disableJoinLink`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ joinLink }`

### `bluesky.get_join_link_previews`
- **Description:** Look up the group chats behind invite link codes.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.group.getJoinLinkPreviews`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"codes": {"type": "array", "items": {"type": "string"}, "maxItems": 50, "description": "Invite codes, from a join link or create_group_join_link."}}, "required": ["codes"]}
  ```
- **Returns:** `{ joinLinkPreviews }`

### `bluesky.list_join_requests`
- **Description:** List pending requests to join a group chat the user owns.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.group.listJoinRequests`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["convoId"]}
  ```
- **Returns:** `{ requests, cursor }`

### `bluesky.approve_join_request`
- **Description:** **Destructive.** Let an account that asked to join into the group chat.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.approveJoinRequest`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "member": {"type": "string", "description": "DID of the requester, from list_join_requests."}}, "required": ["convoId", "member"]}
  ```
- **Returns:** `{ convo }`

### `bluesky.reject_join_request`
- **Description:** **Destructive.** Turn down an account's request to join the group chat.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.rejectJoinRequest`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}, "member": {"type": "string", "description": "DID of the requester, from list_join_requests."}}, "required": ["convoId", "member"]}
  ```
- **Returns:** `{ ok, convoId, member }`

### `bluesky.request_join_group`
- **Description:** **Destructive.** Join a group chat with an invite code, or ask the owner to let you in.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.requestJoin`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"code": {"type": "string", "description": "Invite code from the group chat's join link."}}, "required": ["code"]}
  ```
- **Returns:** `{ status, convo }`

### `bluesky.withdraw_join_request`
- **Description:** **Destructive.** Cancel the user's pending request to join a group chat.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.withdrawJoinRequest`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Group chat id, from get_join_link_previews."}}, "required": ["convoId"]}
  ```
- **Returns:** `{ ok, convoId }`

### `bluesky.mark_join_requests_read`
- **Description:** **Destructive.** Mark all join requests for a group chat as read.
- **HTTP:** `POST https://{pds_host}/xrpc/chat.bsky.group.updateJoinRequestsRead`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"convoId": {"type": "string", "description": "Conversation id, from list_convos.", "x-enum-from": "bluesky.list_convos"}}, "required": ["convoId"]}
  ```
- **Returns:** `{ ok, convoId }`

### `bluesky.list_mutual_groups`
- **Description:** List group chats the user shares with another account.
- **HTTP:** `GET https://{pds_host}/xrpc/chat.bsky.group.listMutualGroups`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"actor": {"type": "string", "description": "Handle or DID of the other account."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}, "required": ["actor"]}
  ```
- **Returns:** `{ convos, cursor }`

### `bluesky.list_missing_blobs`
- **Description:** List images and files the user's records reference but the PDS lacks.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.repo.listMissingBlobs`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 500, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ blobs, cursor }`

### `bluesky.list_blobs`
- **Description:** List the content ids of files stored in a repo on the user's PDS.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.sync.listBlobs`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"did": {"type": "string", "description": "DID of the repo, from get_profile. Defaults to the signed-in user."}, "since": {"type": "string", "description": "Only blobs added after this repo rev, from get_latest_commit."}, "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 500, "description": "Maximum number of items to return per page."}, "cursor": {"type": "string", "description": "Pagination cursor from the previous response's cursor field."}}}
  ```
- **Returns:** `{ cids, cursor }`

### `bluesky.get_latest_commit`
- **Description:** Get the current commit id and revision of a repo.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.sync.getLatestCommit`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"did": {"type": "string", "description": "DID of the repo, from get_profile. Defaults to the signed-in user."}}}
  ```
- **Returns:** `{ cid, rev }`

### `bluesky.get_repo_status`
- **Description:** Check whether a repo is active on the user's PDS, and why not if it isn't.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.sync.getRepoStatus`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"did": {"type": "string", "description": "DID of the repo, from get_profile. Defaults to the signed-in user."}}}
  ```
- **Returns:** `{ did, active, status, rev }`

### `bluesky.check_account_status`
- **Description:** Get the signed-in account's activation, repo and blob counts.
- **HTTP:** `GET https://{pds}/xrpc/com.atproto.server.checkAccountStatus`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Returns:** `{ activated, validDid, repoCommit, repoRev, repoBlocks, indexedRecords, privateStateValues, expectedBlobs, importedBlobs }`

### `bluesky.refresh_identity`
- **Description:** **Destructive.** Ask the PDS to re-resolve a handle or DID after a handle change.
- **HTTP:** `POST https://{pds}/xrpc/com.atproto.identity.refreshIdentity`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"identifier": {"type": "string", "description": "Handle or DID to refresh. Defaults to the signed-in user."}}}
  ```
- **Returns:** `{ did, handle, didDoc }`

## Scope options (OAuth only)

N/A — `FlowAPIKey`. The Connect modal shows the three fields above directly.

## Verify method

**Probe:** `bluesky.get_profile` with no params (the signed-in user). `verify()` drops any cached JWT for the credential first, so the probe makes two calls:
1. `POST https://{pds_host}/xrpc/com.atproto.server.createSession` with `{identifier, password}` to mint a fresh `accessJwt` and resolve the user's DID.
2. `GET https://{pds_host}/xrpc/app.bsky.actor.getProfile?actor={did}` with `Authorization: Bearer {accessJwt}`.

No other capability is tried.

**Credentials exercised:** the stored handle + app password. The session JWT cache is the *output* of verify, not an input — verify always starts from the long-lived app password so a revoked password is caught immediately rather than after the next JWT expiry.

**Status mapping:**
- 200 from both calls → `verified=true` (capture DID + canonical handle for diagnostics).
- 401 on `createSession` (`AuthenticationRequired` / `InvalidLogin`) → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 401 on `getProfile` despite a fresh JWT → `INVALID_TOKEN` (rare; usually means the PDS rotated something mid-flight).
- 429 → `RATE_LIMITED` (transient; Bluesky returns `RateLimit-Reset`).
- 5xx → `UPSTREAM_ERROR` (transient).

The two-step shape mirrors Drive/Docs/Gmail's "refresh + tokeninfo" pattern — verify must exercise the credential the operator can actually rotate (the app password), not the derived session token.

## Provider notes

- **Session JWTs, not app passwords, are wire credentials.** The adapter MUST mint and refresh them itself. Storing the app password in the integration row is correct; the JWT cache is per-adapter-process and can be discarded on restart.
- **DMs go through the user's PDS.** Send `chat.bsky.*` calls to the PDS with the same `accessJwt` and the header `atproto-proxy: did:web:api.bsky.chat#bsky_chat`. The PDS mints the service-auth token that the chat service checks. The chat service does not accept the PDS session JWT directly.
- **DMs need a chat-enabled app password.** `chat.bsky.*` is a privileged method set; an app password created without "Allow access to your direct messages" is rejected by the PDS.
- **Rate limits:** ~3000 writes / hour and ~5000 reads / 5 min per session, plus PDS-level points (queue, search are heavier). 429 responses include `RateLimit-Remaining`/`RateLimit-Reset` headers.
- **AT URIs vs CIDs.** Every record has a URI (mutable: `at://<did>/<collection>/<rkey>`) and a CID (immutable content hash). Like and repost MUST send both. The adapter shouldn't hide this — leak it through the response so agents can act on it later.
- **Reply chains.** A reply needs both `root` and `parent` refs. The adapter takes `reply_to_uri` and resolves the original root via `getPostThread`; if the thread is too deep, fall back to treating the parent as the root.
- **Facets.** Mentions (`@handle`), links, and tags are encoded as `facets[]` byte-offsets, not parsed from markdown. The adapter does the regex pass and DID resolution server-side so callers can just pass plain text.
- **Cursor pagination everywhere.** Empty `cursor` in the response means end-of-feed.
- **Repos vs feeds.** `app.bsky.*` is the read view, `com.atproto.repo.*` is the write surface against the user's repo. Don't confuse them.
- **Lexicon version.** The adapter targets `bsky.social`'s deployed Lexicon (no pinning); breaking lexicon changes can surface as 400s.
- **DM permission.** App passwords need the "access chat" box checked at creation time. `listConvos` returns 403 if the password lacks chat permission — the adapter surfaces this verbatim.

## Roadmap

- Self-hosted PDS verification — `pds_host` could be a malicious AT Proto server. Optional v2: resolve the handle via the public DID PLC directory and confirm the PDS hostname matches the user's DID document.
