# Reddit Connector Spec

**Provider ID:** `reddit`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** U=4 A=5 S=5 (M=14) — personal feed + writes; agents can't substitute via web
**Status:** Spec draft — 2026-05-29

## Summary
Read the user's personalized Reddit (home feed, saved, inbox, subscribed subs) and act on it: vote, comment, post, save, and message. Reddit's signed-in surface is invisible to web search, so the agent gains a uniquely personal lane.

## Provider config

```go
"reddit": {
    ID:              "reddit",
    DisplayName:     "Reddit",
    Description:     "Read your Reddit feeds and inbox; vote, comment, post, save, and message",
    Category:        CategoryCommunication,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://www.reddit.com/api/v1/authorize",
    TokenURL:        "https://www.reddit.com/api/v1/access_token",
    ClientIDEnv:     "REDDIT_CLIENT_ID",
    ClientSecretEnv: "REDDIT_CLIENT_SECRET",
    // duration=permanent is required to receive a refresh_token; without it
    // Reddit hands back an access_token only and the integration breaks after
    // 1 hour. Reddit also requires the authorize request to be sent with a
    // descriptive User-Agent header (e.g. "constellation/0.1").
    AdditionalAuthParams: map[string]string{
        "duration": "permanent",
    },
},
```

## Auth setup (operator notes)

1. Sign in at https://www.reddit.com/prefs/apps and create a new app (type: **web app**). Reddit's "script" app type is *not* a fit — it only authenticates the owning user, defeating multi-tenant.
2. Set the redirect URI to `https://<constellation-host>/v1/integrations/reddit/connect/callback`.
3. Populate `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET` from the app's credentials.
4. The connector adapter MUST set a descriptive `User-Agent` like `constellation/0.1 by /u/<your-account>` on every API call. Reddit aggressively rate-limits and bans default UAs.
5. Scopes ship as Reddit's space-delimited list (default `ScopeDelim`).

## Capabilities

### `reddit.list_subscribed_subs`
- **Description:** Resolver feed for subreddit names the user is subscribed to.
- **HTTP:** `GET https://oauth.reddit.com/subreddits/mine/subscriber?limit=100`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 100}, "after": {"type": "string"}}}
  ```
- **Required scopes:** `["mysubreddits", "read"]`
- **Returns:** `{ subs: [{name, display_name, subscribers, over18, url}], after }`

### `reddit.read_home_feed`
- **Description:** Read the user's home feed (personalized front page).
- **HTTP:** `GET https://oauth.reddit.com/?limit={limit}&after={after}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "sort": {"type": "string", "enum": ["best", "hot", "new", "rising", "top"], "default": "best"},
      "time": {"type": "string", "enum": ["hour", "day", "week", "month", "year", "all"], "description": "Only honored when sort=top"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
      "after": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ posts: [...listing], after }`

### `reddit.read_subreddit`
- **Description:** Read posts from a specific subreddit.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/{sort}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "subreddit": {
        "type": "string",
        "description": "Subreddit name without the r/ prefix",
        "x-enum-from": "reddit.list_subscribed_subs",
        "x-enum-value-path": "$.subs[*].name",
        "x-enum-label-path": "$.subs[*].display_name",
        "x-enum-has-more-path": "$.after"
      },
      "sort": {"type": "string", "enum": ["hot", "new", "top", "rising", "controversial"], "default": "hot"},
      "time": {"type": "string", "enum": ["hour", "day", "week", "month", "year", "all"]},
      "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
      "after": {"type": "string"}
    },
    "required": ["subreddit"]
  }
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ posts: [...listing], after }`

### `reddit.read_post`
- **Description:** Read a single post plus its comment tree.
- **HTTP:** `GET https://oauth.reddit.com/comments/{post_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "post_id": {"type": "string", "description": "Base-36 post ID (without t3_ prefix)"},
      "depth": {"type": "integer", "minimum": 1, "maximum": 10, "default": 5},
      "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100},
      "sort": {"type": "string", "enum": ["confidence", "top", "new", "controversial", "old", "qa"]}
    },
    "required": ["post_id"]
  }
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ post, comments: [tree] }`

### `reddit.search`
- **Description:** Search posts across Reddit or within a subreddit.
- **HTTP:** `GET https://oauth.reddit.com/search` (or `/r/{subreddit}/search` when scoped)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "q": {"type": "string"},
      "subreddit": {
        "type": "string",
        "x-enum-from": "reddit.list_subscribed_subs",
        "x-enum-value-path": "$.subs[*].name",
        "x-enum-label-path": "$.subs[*].display_name"
      },
      "sort": {"type": "string", "enum": ["relevance", "hot", "top", "new", "comments"], "default": "relevance"},
      "time": {"type": "string", "enum": ["hour", "day", "week", "month", "year", "all"]},
      "type": {"type": "string", "enum": ["link", "sr", "user"], "default": "link"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25}
    },
    "required": ["q"]
  }
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ results: [...listing], after }`

### `reddit.submit_post`
- **Description:** Submit a new self-post (text) or link post to a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/submit`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "subreddit": {
        "type": "string",
        "x-enum-from": "reddit.list_subscribed_subs",
        "x-enum-value-path": "$.subs[*].name",
        "x-enum-label-path": "$.subs[*].display_name"
      },
      "kind": {"type": "string", "enum": ["self", "link"], "default": "self"},
      "title": {"type": "string", "maxLength": 300},
      "text": {"type": "string", "description": "Markdown body for self-posts"},
      "url": {"type": "string", "format": "uri", "description": "Required when kind=link"},
      "nsfw": {"type": "boolean", "default": false},
      "spoiler": {"type": "boolean", "default": false},
      "send_replies": {"type": "boolean", "default": true},
      "flair_id": {"type": "string"}
    },
    "required": ["subreddit", "kind", "title"]
  }
  ```
- **Required scopes:** `["submit"]`
- **Returns:** `{ id, name, url, permalink }`

### `reddit.comment`
- **Description:** Reply to a post or another comment (thing fullname like `t3_xxx`/`t1_xxx`).
- **HTTP:** `POST https://oauth.reddit.com/api/comment`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "parent": {"type": "string", "description": "Fullname (t3_<id> for post, t1_<id> for comment)"},
      "text": {"type": "string", "description": "Markdown body"}
    },
    "required": ["parent", "text"]
  }
  ```
- **Required scopes:** `["submit"]`
- **Returns:** `{ id, name, body }`

### `reddit.vote`
- **Description:** Upvote, downvote, or clear vote on a post or comment.
- **HTTP:** `POST https://oauth.reddit.com/api/vote`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "thing": {"type": "string", "description": "Fullname (t3_<id> or t1_<id>)"},
      "dir": {"type": "integer", "enum": [1, 0, -1], "description": "1=up, 0=clear, -1=down"}
    },
    "required": ["thing", "dir"]
  }
  ```
- **Required scopes:** `["vote"]`
- **Returns:** `{ ok: true }`

### `reddit.save`
- **Description:** Save a post or comment to the user's saved list.
- **HTTP:** `POST https://oauth.reddit.com/api/save` (and `/api/unsave` when removing)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "thing": {"type": "string"},
      "category": {"type": "string", "description": "Optional saved category (Reddit Premium only)"},
      "unsave": {"type": "boolean", "default": false}
    },
    "required": ["thing"]
  }
  ```
- **Required scopes:** `["save"]`
- **Returns:** `{ ok: true }`

### `reddit.list_saved`
- **Description:** List the authenticated user's saved posts and comments.
- **HTTP:** `GET https://oauth.reddit.com/user/{username}/saved`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "default": 25, "maximum": 100}, "after": {"type": "string"}, "type": {"type": "string", "enum": ["links", "comments"]}}}
  ```
- **Required scopes:** `["history"]`
- **Returns:** `{ items: [...], after }`

### `reddit.read_inbox`
- **Description:** Read private messages, comment replies, and mentions.
- **HTTP:** `GET https://oauth.reddit.com/message/{filter}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"filter": {"type": "string", "enum": ["inbox", "unread", "messages", "comments", "selfreply", "mentions", "sent"], "default": "unread"}, "limit": {"type": "integer", "default": 25, "maximum": 100}, "mark": {"type": "boolean", "default": false}}}
  ```
- **Required scopes:** `["privatemessages"]`
- **Returns:** `{ items: [...] }`

### `reddit.send_message`
- **Description:** Send a private message to another user.
- **HTTP:** `POST https://oauth.reddit.com/api/compose`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"to": {"type": "string"}, "subject": {"type": "string", "maxLength": 100}, "text": {"type": "string"}}, "required": ["to", "subject", "text"]}
  ```
- **Required scopes:** `["privatemessages"]`
- **Returns:** `{ ok: true }`

### `reddit.mark_read`
- **Description:** Mark inbox items read (one or many).
- **HTTP:** `POST https://oauth.reddit.com/api/read_message`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}, "minItems": 1}, "all": {"type": "boolean", "default": false}}}
  ```
- **Required scopes:** `["privatemessages"]`
- **Returns:** `{ ok: true }`

### `reddit.get_me`
- **Description:** Identity, karma, and account flags for the signed-in user.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/me`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["identity"]`
- **Returns:** `{ name, id, link_karma, comment_karma, has_mail, created_utc }`

### `reddit.list_user_posts`
- **Description:** List a Reddit user's posts and/or comments.
- **HTTP:** `GET https://oauth.reddit.com/user/{username}/{filter}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string"}, "filter": {"type": "string", "enum": ["overview", "submitted", "comments", "upvoted", "downvoted", "hidden"], "default": "overview"}, "sort": {"type": "string", "enum": ["new", "top", "hot", "controversial"], "default": "new"}, "limit": {"type": "integer", "default": 25, "maximum": 100}}, "required": ["username"]}
  ```
- **Required scopes:** `["read", "history"]`
- **Returns:** `{ items: [...] }`

### `reddit.edit`
- **Description:** Edit the body of a self-post or comment owned by the user.
- **HTTP:** `POST https://oauth.reddit.com/api/editusertext`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_/t3_) of the target"}, "text": {"type": "string"}}, "required": ["thing_id", "text"]}
  ```
- **Required scopes:** `["edit"]`
- **Returns:** `{ ok: true, name }`

### `reddit.delete`
- **Description:** Delete a post or comment owned by the user.
- **HTTP:** `POST https://oauth.reddit.com/api/del`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string", "description": "Fullname (t1_/t3_)"}}, "required": ["id"]}
  ```
- **Required scopes:** `["edit"]`
- **Returns:** `{ ok: true }`

### `reddit.hide`
- **Description:** Hide or unhide a post from the user's feeds.
- **HTTP:** `POST https://oauth.reddit.com/api/hide` (or `/api/unhide`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}, "minItems": 1}, "unhide": {"type": "boolean", "default": false}}, "required": ["ids"]}
  ```
- **Required scopes:** `["report"]`
- **Returns:** `{ ok: true }`

### `reddit.morechildren`
- **Description:** Resolve `more` comment placeholders into actual comments.
- **HTTP:** `GET https://oauth.reddit.com/api/morechildren`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"link_id": {"type": "string", "description": "Fullname of the parent post (t3_)"}, "children": {"type": "array", "items": {"type": "string"}, "description": "Comment IDs from the 'more' object"}, "sort": {"type": "string", "enum": ["confidence", "top", "new", "controversial", "old", "qa"]}}, "required": ["link_id", "children"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ things: [...] }`

### `reddit.info`
- **Description:** Bulk-fetch things by fullname (posts, comments, subreddits).
- **HTTP:** `GET https://oauth.reddit.com/api/info`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string", "description": "Comma-separated fullnames (Reddit's API wants a single `id` query parameter, not an array)"}, "url": {"type": "string", "description": "Mutually exclusive with id — look up posts matching this URL"}, "sr_name": {"type": "string", "description": "Comma-delimited list of subreddit names"}}}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ items: [...] }`

### `reddit.get_subreddit_about`
- **Description:** Metadata for a subreddit (description, subscriber count, NSFW flag, rules link).
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ data: {display_name, subscribers, description, over18, public_description, created_utc, ...} }`

### `reddit.get_subreddit_rules`
- **Description:** Subreddit rules text (posting requirements).
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about/rules`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ rules: [{short_name, description, kind}], site_rules: [...] }`

### `reddit.get_karma`
- **Description:** Per-subreddit karma breakdown for the user.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/me/karma`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["mysubreddits"]`
- **Returns:** `{ data: [{sr, link_karma, comment_karma}] }`

### `reddit.get_trophies`
- **Description:** The user's awarded trophies.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/me/trophies`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["identity"]`
- **Returns:** `{ trophies: [...] }`

### `reddit.search_subreddits`
- **Description:** Search subreddit names/descriptions (resolver candidate).
- **HTTP:** `GET https://oauth.reddit.com/subreddits/search`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"q": {"type": "string"}, "limit": {"type": "integer", "default": 25, "maximum": 100}, "after": {"type": "string"}, "include_over_18": {"type": "boolean", "default": false}}, "required": ["q"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{ subs: [...], after }`

### `reddit.list_multis`
- **Description:** Custom multireddits owned by the user.
- **HTTP:** `GET https://oauth.reddit.com/api/multi/mine`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["read"]`
- **Returns:** `{ multis: [{display_name, path, subreddits}] }`

### `reddit.block_user`
- **Description:** Block another user from interacting with the signed-in user.
- **HTTP:** `POST https://oauth.reddit.com/api/block_user`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"account_id": {"type": "string", "description": "Fullname (t2_<id>) of the user to block"}, "name": {"type": "string", "description": "Alternative to account_id"}}}
  ```
- **Required scopes:** `["account"]`
- **Returns:** `{ ok: true }`

### `reddit.subscribe`
- **Description:** Subscribe or unsubscribe from a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/subscribe`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string"}, "action": {"type": "string", "enum": ["sub", "unsub"], "default": "sub"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Returns:** `{ ok: true }`

### `reddit.get_prefs`
- **Description:** Read the signed-in user's account preferences.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/me/prefs`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Required scopes:** `["identity"]`
- **Returns:** `{prefs}`

### `reddit.list_friends`
- **Description:** List users the signed-in user follows as friends.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/me/friends`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{users[]}`

### `reddit.list_blocked`
- **Description:** List users the signed-in user has blocked.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/me/blocked`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{users[]}`

### `reddit.list_trusted`
- **Description:** List users on the signed-in user's trusted messaging list.
- **HTTP:** `GET https://oauth.reddit.com/prefs/trusted`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{users[]}`

### `reddit.get_friend`
- **Description:** Get the friend relationship with one user.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/me/friends/{username}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Reddit username without the u/ prefix, from list_friends.", "x-enum-from": "reddit.list_friends", "x-enum-value-path": "$.users[*].name", "x-enum-label-path": "$.users[*].name"}}, "required": ["username"]}
  ```
- **Required scopes:** `["mysubreddits"]`
- **Returns:** `{friend}`

### `reddit.add_friend`
- **Description:** Follow a user as a friend.
- **HTTP:** `PUT https://oauth.reddit.com/api/v1/me/friends/{username}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Reddit username to follow, without the u/ prefix."}, "note": {"type": "string", "maxLength": 300, "description": "Private note about the friend. Reddit Premium only."}}, "required": ["username"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{friend}`

### `reddit.remove_friend`
- **Description:** Stop following a user as a friend.
- **HTTP:** `DELETE https://oauth.reddit.com/api/v1/me/friends/{username}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Reddit username to unfriend, from list_friends.", "x-enum-from": "reddit.list_friends", "x-enum-value-path": "$.users[*].name", "x-enum-label-path": "$.users[*].name"}}, "required": ["username"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_subreddits`
- **Description:** List popular, new, default, or premium subreddits.
- **HTTP:** `GET https://oauth.reddit.com/subreddits/{where}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"where": {"type": "string", "enum": ["popular", "new", "default", "premium"], "default": "popular", "description": "Which subreddit directory to list."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of subreddits to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{subs[], after}`

### `reddit.list_my_subreddits`
- **Description:** List subreddits where the user is a moderator, contributor, or streamer.
- **HTTP:** `GET https://oauth.reddit.com/subreddits/mine/{where}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"where": {"type": "string", "enum": ["moderator", "contributor", "streams"], "default": "moderator", "description": "Which relationship to list subreddits for."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of subreddits to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}}
  ```
- **Required scopes:** `["mysubreddits"]`
- **Returns:** `{subs[], after}`

### `reddit.search_subreddit_names`
- **Description:** Find subreddit names that start with a search term.
- **HTTP:** `POST https://oauth.reddit.com/api/search_reddit_names`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"q": {"type": "string", "maxLength": 50, "description": "Start of the subreddit name to look up."}, "exact": {"type": "boolean", "default": false, "description": "Only return a subreddit whose name matches exactly."}, "include_over_18": {"type": "boolean", "default": false, "description": "Include NSFW subreddits in the results."}, "include_unadvertisable": {"type": "boolean", "default": true, "description": "Include subreddits that are hidden from ads."}}, "required": ["q"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{names[]}`

### `reddit.get_post_requirements`
- **Description:** Get a subreddit's posting requirements (title rules, body rules, flair).
- **HTTP:** `GET https://oauth.reddit.com/api/v1/{subreddit}/post_requirements`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["submit"]`
- **Returns:** `{requirements}`

### `reddit.list_users`
- **Description:** List popular or new user profiles.
- **HTTP:** `GET https://oauth.reddit.com/users/{where}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"where": {"type": "string", "enum": ["popular", "new"], "default": "popular", "description": "Which user directory to list."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of users to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{users[], after}`

### `reddit.search_users`
- **Description:** Search Reddit user profiles by name and description.
- **HTTP:** `GET https://oauth.reddit.com/users/search`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"q": {"type": "string", "description": "Search terms for user profiles."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of users to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["q"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{users[], after}`

### `reddit.get_user_about`
- **Description:** Public profile and karma for any Reddit user.
- **HTTP:** `GET https://oauth.reddit.com/user/{username}/about`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Reddit username without the u/ prefix."}}, "required": ["username"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{user}`

### `reddit.get_user_trophies`
- **Description:** Trophies awarded to any Reddit user.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/user/{username}/trophies`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Reddit username without the u/ prefix."}}, "required": ["username"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{trophies[]}`

### `reddit.check_username_available`
- **Description:** Check whether a username is free to register on Reddit.
- **HTTP:** `GET https://oauth.reddit.com/api/username_available`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "maxLength": 20, "description": "Username to check, without the u/ prefix."}}, "required": ["username"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{username, available}`

### `reddit.list_duplicates`
- **Description:** List other submissions of the same link, including crossposts.
- **HTTP:** `GET https://oauth.reddit.com/duplicates/{post_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"post_id": {"type": "string", "description": "Base-36 post id without the t3_ prefix, from a post's id field."}, "crossposts_only": {"type": "boolean", "default": false, "description": "Only return crossposts of the post."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of duplicates to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["post_id"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{post, duplicates[], after}`

### `reddit.crosspost`
- **Description:** Crosspost an existing post into another subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/submit (kind=crosspost)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Destination subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "crosspost_fullname": {"type": "string", "description": "Fullname (t3_<id>) of the post to crosspost, from a post's name field."}, "title": {"type": "string", "maxLength": 300, "description": "Title for the crosspost."}, "nsfw": {"type": "boolean", "default": false, "description": "Mark the crosspost as NSFW."}, "spoiler": {"type": "boolean", "default": false, "description": "Mark the crosspost as a spoiler."}, "send_replies": {"type": "boolean", "default": true, "description": "Send comment replies to the user's inbox."}, "flair_id": {"type": "string", "description": "Link flair template id, from list_link_flair."}}, "required": ["subreddit", "crosspost_fullname", "title"]}
  ```
- **Required scopes:** `["submit"]`
- **Destructive:** yes
- **Returns:** `{id, name, url, permalink}`

### `reddit.report`
- **Description:** Report a post, comment, or message to moderators or Reddit.
- **HTTP:** `POST https://oauth.reddit.com/api/report`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_, t3_, or t4_) of the item to report."}, "reason": {"type": "string", "maxLength": 100, "description": "Short report reason shown to moderators."}, "rule_reason": {"type": "string", "maxLength": 100, "description": "Subreddit rule broken, from get_subreddit_rules short_name."}, "site_reason": {"type": "string", "maxLength": 100, "description": "Reddit site rule broken, from get_subreddit_rules site_rules."}, "other_reason": {"type": "string", "maxLength": 100, "description": "Free text reason when no rule fits."}}, "required": ["thing_id"]}
  ```
- **Required scopes:** `["report"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_send_replies`
- **Description:** Turn inbox replies on or off for the user's own post or comment.
- **HTTP:** `POST https://oauth.reddit.com/api/sendreplies`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_ or t3_) of the user's own post or comment."}, "enabled": {"type": "boolean", "description": "True to receive replies in the inbox, false to stop."}}, "required": ["thing_id", "enabled"]}
  ```
- **Required scopes:** `["edit"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_nsfw`
- **Description:** Mark or unmark a post as NSFW (own post or as a moderator).
- **HTTP:** `POST https://oauth.reddit.com/api/marknsfw or /api/unmarknsfw`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t3_<id>) of the post, from a post's name field."}, "nsfw": {"type": "boolean", "description": "True to mark NSFW, false to remove the mark."}}, "required": ["thing_id", "nsfw"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_spoiler`
- **Description:** Mark or unmark a post as a spoiler (own post or as a moderator).
- **HTTP:** `POST https://oauth.reddit.com/api/spoiler or /api/unspoiler`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t3_<id>) of the post, from a post's name field."}, "spoiler": {"type": "boolean", "description": "True to mark as spoiler, false to remove the mark."}}, "required": ["thing_id", "spoiler"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.mark_unread`
- **Description:** Mark inbox items as unread.
- **HTTP:** `POST https://oauth.reddit.com/api/unread_message`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "description": "Fullnames of inbox items, from read_inbox."}}, "required": ["ids"]}
  ```
- **Required scopes:** `["privatemessages"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.delete_message`
- **Description:** Delete a private message from the user's inbox.
- **HTTP:** `POST https://oauth.reddit.com/api/del_msg`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string", "description": "Fullname (t4_<id>) of the message, from read_inbox.", "x-enum-from": "reddit.read_inbox", "x-enum-value-path": "$.items[*].name", "x-enum-label-path": "$.items[*].subject"}}, "required": ["id"]}
  ```
- **Required scopes:** `["privatemessages"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.collapse_message`
- **Description:** Collapse or expand private messages in the inbox view.
- **HTTP:** `POST https://oauth.reddit.com/api/collapse_message or /api/uncollapse_message`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "description": "Fullnames (t4_<id>) of messages, from read_inbox."}, "uncollapse": {"type": "boolean", "default": false, "description": "True to expand the messages instead of collapsing them."}}, "required": ["ids"]}
  ```
- **Required scopes:** `["privatemessages"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.block_author`
- **Description:** Block the author of an inbox message or comment reply.
- **HTTP:** `POST https://oauth.reddit.com/api/block`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string", "description": "Fullname (t1_ or t4_) of the inbox item, from read_inbox.", "x-enum-from": "reddit.read_inbox", "x-enum-value-path": "$.items[*].name", "x-enum-label-path": "$.items[*].author"}}, "required": ["id"]}
  ```
- **Required scopes:** `["privatemessages"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_link_flair`
- **Description:** List the post flair templates a subreddit offers.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/api/link_flair_v2`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["flair"]`
- **Returns:** `{templates[]}`

### `reddit.list_user_flair`
- **Description:** List the user flair templates a subreddit offers.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/api/user_flair_v2`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["flair"]`
- **Returns:** `{templates[]}`

### `reddit.select_flair`
- **Description:** Set flair on the user's post or on the user in a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/selectflair`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "link": {"type": "string", "description": "Fullname (t3_<id>) of the post to flair. Set this or name."}, "name": {"type": "string", "description": "Username to flair, usually the signed-in user. Set this or link."}, "flair_template_id": {"type": "string", "description": "Flair template id, from list_link_flair or list_user_flair."}, "text": {"type": "string", "maxLength": 64, "description": "Custom flair text when the template allows editing."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["flair"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_flair_enabled`
- **Description:** Show or hide the user's flair in a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/setflairenabled`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "enabled": {"type": "boolean", "description": "True to show the user's flair, false to hide it."}}, "required": ["subreddit", "enabled"]}
  ```
- **Required scopes:** `["flair"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_user_multis`
- **Description:** List the public multireddits of any user.
- **HTTP:** `GET https://oauth.reddit.com/api/multi/user/{username}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Reddit username without the u/ prefix."}}, "required": ["username"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{multis[]}`

### `reddit.get_multi`
- **Description:** Get a multireddit's settings and subreddit list.
- **HTTP:** `GET https://oauth.reddit.com/api/multi/{multipath}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"multipath": {"type": "string", "description": "Multireddit path like user/alice/m/hobbies, from list_multis.", "x-enum-from": "reddit.list_multis", "x-enum-value-path": "$.multis[*].path", "x-enum-label-path": "$.multis[*].display_name"}}, "required": ["multipath"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{multi}`

### `reddit.read_multi`
- **Description:** Read posts from a multireddit.
- **HTTP:** `GET https://oauth.reddit.com/{multipath}/{sort}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"multipath": {"type": "string", "description": "Multireddit path like user/alice/m/hobbies, from list_multis.", "x-enum-from": "reddit.list_multis", "x-enum-value-path": "$.multis[*].path", "x-enum-label-path": "$.multis[*].display_name"}, "sort": {"type": "string", "enum": ["hot", "new", "top", "rising", "controversial"], "default": "hot", "description": "Sort order for the posts."}, "time": {"type": "string", "enum": ["hour", "day", "week", "month", "year", "all"], "description": "Time window, used with sort top or controversial."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of posts to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["multipath"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{posts[], after}`

### `reddit.create_multi`
- **Description:** Create a multireddit owned by the signed-in user.
- **HTTP:** `POST https://oauth.reddit.com/api/multi/user/{me}/m/{name}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"name": {"type": "string", "pattern": "^[A-Za-z0-9_]{1,50}$", "description": "Short name used in the multireddit URL. Letters, digits, underscore."}, "display_name": {"type": "string", "maxLength": 50, "description": "Title shown for the multireddit. Defaults to name."}, "description_md": {"type": "string", "description": "Markdown description of the multireddit."}, "visibility": {"type": "string", "enum": ["private", "public", "hidden"], "default": "private", "description": "Who can see the multireddit."}, "subreddits": {"type": "array", "items": {"type": "string"}, "description": "Subreddit names to include, without the r/ prefix."}}, "required": ["name"]}
  ```
- **Required scopes:** `["subscribe", "identity"]`
- **Destructive:** yes
- **Returns:** `{multi}`

### `reddit.update_multi`
- **Description:** Change a multireddit's title, description, visibility, or subreddits.
- **HTTP:** `PUT https://oauth.reddit.com/api/multi/{multipath}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"multipath": {"type": "string", "description": "Multireddit path like user/alice/m/hobbies, from list_multis.", "x-enum-from": "reddit.list_multis", "x-enum-value-path": "$.multis[*].path", "x-enum-label-path": "$.multis[*].display_name"}, "display_name": {"type": "string", "maxLength": 50, "description": "New title shown for the multireddit."}, "description_md": {"type": "string", "description": "New Markdown description of the multireddit."}, "visibility": {"type": "string", "enum": ["private", "public", "hidden"], "description": "Who can see the multireddit."}, "subreddits": {"type": "array", "items": {"type": "string"}, "description": "Full replacement list of subreddit names."}}, "required": ["multipath"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{multi}`

### `reddit.delete_multi`
- **Description:** Delete a multireddit owned by the signed-in user.
- **HTTP:** `DELETE https://oauth.reddit.com/api/multi/{multipath}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"multipath": {"type": "string", "description": "Multireddit path like user/alice/m/hobbies, from list_multis.", "x-enum-from": "reddit.list_multis", "x-enum-value-path": "$.multis[*].path", "x-enum-label-path": "$.multis[*].display_name"}}, "required": ["multipath"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.add_multi_subreddit`
- **Description:** Add a subreddit to a multireddit.
- **HTTP:** `PUT https://oauth.reddit.com/api/multi/{multipath}/r/{subreddit}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"multipath": {"type": "string", "description": "Multireddit path like user/alice/m/hobbies, from list_multis.", "x-enum-from": "reddit.list_multis", "x-enum-value-path": "$.multis[*].path", "x-enum-label-path": "$.multis[*].display_name"}, "subreddit": {"type": "string", "description": "Subreddit name to add, without the r/ prefix."}}, "required": ["multipath", "subreddit"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_multi_subreddit`
- **Description:** Remove a subreddit from a multireddit.
- **HTTP:** `DELETE https://oauth.reddit.com/api/multi/{multipath}/r/{subreddit}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"multipath": {"type": "string", "description": "Multireddit path like user/alice/m/hobbies, from list_multis.", "x-enum-from": "reddit.list_multis", "x-enum-value-path": "$.multis[*].path", "x-enum-label-path": "$.multis[*].display_name"}, "subreddit": {"type": "string", "description": "Subreddit name to remove, from get_multi subreddits."}}, "required": ["multipath", "subreddit"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.copy_multi`
- **Description:** Copy any multireddit into a new one owned by the signed-in user.
- **HTTP:** `POST https://oauth.reddit.com/api/multi/copy`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"multipath": {"type": "string", "description": "Source path like user/alice/m/hobbies, from list_user_multis."}, "name": {"type": "string", "pattern": "^[A-Za-z0-9_]{1,50}$", "description": "Short name for the copy. Letters, digits, underscore."}, "display_name": {"type": "string", "maxLength": 50, "description": "Title shown for the copy. Defaults to name."}, "description_md": {"type": "string", "description": "Markdown description for the copy."}}, "required": ["multipath", "name"]}
  ```
- **Required scopes:** `["subscribe", "identity"]`
- **Destructive:** yes
- **Returns:** `{multi}`

### `reddit.list_wiki_pages`
- **Description:** List the wiki pages in a subreddit.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/wiki/pages`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["wikiread"]`
- **Returns:** `{pages[]}`

### `reddit.read_wiki_page`
- **Description:** Read the Markdown content of a subreddit wiki page.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/wiki/{page}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix."}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}, "revision": {"type": "string", "description": "Revision id to read instead of the latest, from list_wiki_revisions."}}, "required": ["subreddit", "page"]}
  ```
- **Required scopes:** `["wikiread"]`
- **Returns:** `{page, content_md, revision_id, revision_date, revision_by, reason, may_revise}`

### `reddit.list_wiki_revisions`
- **Description:** List recent wiki revisions for a subreddit or a single page.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/wiki/revisions[/{page}]`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix."}, "page": {"type": "string", "description": "Limit to one wiki page, from list_wiki_pages. Omit for all pages."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of revisions to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["wikiread"]`
- **Returns:** `{revisions[], after}`

### `reddit.edit_wiki_page`
- **Description:** Create or replace the content of a subreddit wiki page.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/wiki/edit`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix."}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}, "content": {"type": "string", "description": "Full new Markdown content for the page."}, "reason": {"type": "string", "maxLength": 256, "description": "Edit summary shown in the revision history."}, "previous": {"type": "string", "description": "Revision id this edit is based on, from read_wiki_page, to avoid conflicts."}}, "required": ["subreddit", "page", "content"]}
  ```
- **Required scopes:** `["wikiedit"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_prefs`
- **Description:** Change the user's Reddit preferences. Only the fields given are changed.
- **HTTP:** `PATCH https://oauth.reddit.com/api/v1/me/prefs`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"lang": {"type": "string", "description": "Interface language code such as en or de."}, "over_18": {"type": "boolean", "description": "Allow NSFW content."}, "search_include_over_18": {"type": "boolean", "description": "Include NSFW results in search."}, "label_nsfw": {"type": "boolean", "description": "Blur and label NSFW media."}, "show_link_flair": {"type": "boolean", "description": "Show post flair."}, "show_flair": {"type": "boolean", "description": "Show user flair."}, "threaded_messages": {"type": "boolean", "description": "Show private messages as threads."}, "collapse_read_messages": {"type": "boolean", "description": "Collapse messages after reading them."}, "mark_messages_read": {"type": "boolean", "description": "Mark messages read when the inbox is opened."}, "email_messages": {"type": "boolean", "description": "Email the user about new private messages."}, "email_comment_reply": {"type": "boolean", "description": "Email the user about comment replies."}, "email_post_reply": {"type": "boolean", "description": "Email the user about post replies."}, "email_username_mention": {"type": "boolean", "description": "Email the user about username mentions."}, "email_digests": {"type": "boolean", "description": "Send digest emails."}, "enable_followers": {"type": "boolean", "description": "Let other users follow this account."}, "public_votes": {"type": "boolean", "description": "Make the user's votes public."}, "hide_from_robots": {"type": "boolean", "description": "Ask search engines not to index the profile."}, "show_presence": {"type": "boolean", "description": "Show the user as online."}, "accept_pms": {"type": "string", "enum": ["everyone", "whitelisted"], "description": "Who may send private messages."}, "activity_relevant_ads": {"type": "boolean", "description": "Allow ads based on Reddit activity."}, "third_party_data_personalized_ads": {"type": "boolean", "description": "Allow ads based on partner data."}, "media": {"type": "string", "enum": ["on", "off", "subreddit"], "description": "When to show thumbnails."}, "media_preview": {"type": "string", "enum": ["on", "off", "subreddit"], "description": "When to expand media previews."}, "nightmode": {"type": "boolean", "description": "Use the dark theme."}, "default_comment_sort": {"type": "string", "enum": ["confidence", "top", "new", "controversial", "old", "random", "qa", "live"], "description": "Default comment sort order."}, "min_comment_score": {"type": "integer", "minimum": -100, "maximum": 100, "description": "Hide comments scored below this."}, "min_link_score": {"type": "integer", "minimum": -100, "maximum": 100, "description": "Hide posts scored below this."}, "num_comments": {"type": "integer", "minimum": 1, "maximum": 500, "description": "Number of comments to show by default."}, "numsites": {"type": "integer", "minimum": 1, "maximum": 100, "description": "Number of posts per listing page."}, "ignore_suggested_sort": {"type": "boolean", "description": "Ignore a subreddit's suggested comment sort."}, "video_autoplay": {"type": "boolean", "description": "Autoplay videos."}, "show_trending": {"type": "boolean", "description": "Show trending subreddits."}, "feed_recommendations_enabled": {"type": "boolean", "description": "Show recommended posts in the home feed."}}}
  ```
- **Required scopes:** `["account"]`
- **Destructive:** yes
- **Returns:** `{prefs}`

### `reddit.unblock_user`
- **Description:** Unblock a user the signed-in user has blocked.
- **HTTP:** `POST https://oauth.reddit.com/r/all/api/unfriend (type=enemy)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Username to unblock, from list_blocked.", "x-enum-from": "reddit.list_blocked", "x-enum-value-path": "$.users[*].name", "x-enum-label-path": "$.users[*].name"}}, "required": ["username"]}
  ```
- **Required scopes:** `["privatemessages", "identity"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.unblock_subreddit`
- **Description:** Allow messages from a subreddit whose messages the user blocked.
- **HTTP:** `POST https://oauth.reddit.com/api/unblock_subreddit`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["privatemessages", "read"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_saved_categories`
- **Description:** List the user's saved item categories (Reddit Premium only).
- **HTTP:** `GET https://oauth.reddit.com/api/saved_categories`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Required scopes:** `["save"]`
- **Returns:** `{categories[]}`

### `reddit.set_quarantine_optin`
- **Description:** Opt in to or out of viewing a quarantined subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/quarantine_optin or /api/quarantine_optout`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Quarantined subreddit name without the r/ prefix."}, "opt_in": {"type": "boolean", "description": "True to opt in, false to opt out."}}, "required": ["subreddit", "opt_in"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_domain`
- **Description:** List posts that link to a given website domain.
- **HTTP:** `GET https://oauth.reddit.com/domain/{domain}/{sort}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"domain": {"type": "string", "description": "Website domain such as example.com."}, "sort": {"type": "string", "enum": ["hot", "new", "top", "rising", "controversial"], "default": "hot", "description": "Sort order for the posts."}, "time": {"type": "string", "enum": ["hour", "day", "week", "month", "year", "all"], "description": "Time window, used with sort top or controversial."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["domain"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{posts[], after}`

### `reddit.list_user_moderated_subreddits`
- **Description:** List the subreddits a user moderates.
- **HTTP:** `GET https://oauth.reddit.com/user/{username}/moderated_subreddits`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Reddit username without the u/ prefix."}}, "required": ["username"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{subs[]}`

### `reddit.get_sticky`
- **Description:** Get the id of a subreddit's pinned post in slot 1 or 2.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about/sticky (302 not followed)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "slot": {"type": "integer", "enum": [1, 2], "default": 1, "description": "Which pinned slot to read."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{post_id, name}`

### `reddit.approve`
- **Description:** Approve a post or comment as a moderator.
- **HTTP:** `POST https://oauth.reddit.com/api/approve`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_ or t3_) of the post or comment, from its name field."}}, "required": ["thing_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove`
- **Description:** Remove a post or comment as a moderator, optionally as spam.
- **HTTP:** `POST https://oauth.reddit.com/api/remove`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_ or t3_) of the post or comment, from its name field."}, "spam": {"type": "boolean", "default": false, "description": "Also mark the item as spam to train the filter."}}, "required": ["thing_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_ignore_reports`
- **Description:** Ignore or stop ignoring future reports on a post or comment.
- **HTTP:** `POST https://oauth.reddit.com/api/ignore_reports or /api/unignore_reports`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_ or t3_) of the post or comment, from its name field."}, "ignore": {"type": "boolean", "description": "True to ignore reports, false to see them again."}}, "required": ["thing_id", "ignore"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_locked`
- **Description:** Lock or unlock a post or comment so no one can reply.
- **HTTP:** `POST https://oauth.reddit.com/api/lock or /api/unlock`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_ or t3_) of the post or comment, from its name field."}, "locked": {"type": "boolean", "description": "True to lock, false to unlock."}}, "required": ["thing_id", "locked"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.distinguish`
- **Description:** Mark a post or comment as a moderator post, or clear the mark.
- **HTTP:** `POST https://oauth.reddit.com/api/distinguish`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_ or t3_) of the post or comment, from its name field."}, "how": {"type": "string", "enum": ["yes", "no", "admin", "special"], "default": "yes", "description": "yes adds the mod mark, no removes it."}, "sticky": {"type": "boolean", "default": false, "description": "Pin a top level comment to the top of the thread."}}, "required": ["thing_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_contest_mode`
- **Description:** Turn contest mode on or off for a post.
- **HTTP:** `POST https://oauth.reddit.com/api/set_contest_mode`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t3_<id>) of the post, from a post's name field."}, "enabled": {"type": "boolean", "description": "True to enable contest mode, false to disable it."}}, "required": ["thing_id", "enabled"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_sticky`
- **Description:** Pin or unpin a post at the top of its subreddit or the user's profile.
- **HTTP:** `POST https://oauth.reddit.com/api/set_subreddit_sticky`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t3_<id>) of the post, from a post's name field."}, "sticky": {"type": "boolean", "description": "True to pin, false to unpin."}, "slot": {"type": "integer", "enum": [1, 2], "description": "Pinned slot to use. Omit to use the bottom slot."}, "to_profile": {"type": "boolean", "default": false, "description": "Pin to the user's profile instead of the subreddit."}}, "required": ["thing_id", "sticky"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_suggested_sort`
- **Description:** Set or clear the suggested comment sort for a post.
- **HTTP:** `POST https://oauth.reddit.com/api/set_suggested_sort`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t3_<id>) of the post, from a post's name field."}, "sort": {"type": "string", "enum": ["confidence", "top", "new", "controversial", "old", "random", "qa", "live", "blank"], "default": "blank", "description": "Suggested sort. blank clears it."}}, "required": ["thing_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.show_comment`
- **Description:** Show a comment that the crowd control filter collapsed.
- **HTTP:** `POST https://oauth.reddit.com/api/show_comment`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_<id>) of the comment, from its name field."}}, "required": ["thing_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_crowd_control_level`
- **Description:** Set the crowd control level on a post.
- **HTTP:** `POST https://oauth.reddit.com/api/update_crowd_control_level`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t3_<id>) of the post, from a post's name field."}, "level": {"type": "integer", "enum": [0, 1, 2, 3], "description": "0 is off, 3 is the strictest level."}}, "required": ["thing_id", "level"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.add_removal_reason`
- **Description:** Attach a removal reason or mod note to removed posts or comments.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/modactions/removal_reasons`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"item_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "description": "Fullnames (t1_ or t3_) of removed items."}, "reason_id": {"type": "string", "description": "Removal reason id, from list_removal_reasons."}, "mod_note": {"type": "string", "maxLength": 100, "description": "Short note visible only to moderators."}}, "required": ["item_ids"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.send_removal_message`
- **Description:** Tell the author why their post or comment was removed.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/modactions/removal_link_message or removal_comment_message`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_ or t3_) of the post or comment, from its name field."}, "message": {"type": "string", "description": "Markdown text of the removal message."}, "title": {"type": "string", "maxLength": 50, "description": "Subject line for private removal messages."}, "type": {"type": "string", "enum": ["public", "private", "private_exposed", "public_as_subreddit"], "default": "public", "description": "public replies in the thread, private sends modmail."}}, "required": ["thing_id", "message"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_mod_queue`
- **Description:** List items in a moderation queue such as reports or spam.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about/{where}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, or mod for all of them.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "where": {"type": "string", "enum": ["modqueue", "reports", "spam", "unmoderated", "edited"], "default": "modqueue", "description": "Which queue to read."}, "only": {"type": "string", "enum": ["links", "comments"], "description": "Only return posts or only comments."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{items[], after}`

### `reddit.list_mod_log`
- **Description:** List recent moderator actions in a subreddit.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about/log`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, or mod for all of them.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "type": {"type": "string", "description": "Only this action type, such as removelink or banuser."}, "mod": {"type": "string", "description": "Only actions by this moderator username."}, "limit": {"type": "integer", "minimum": 1, "maximum": 500, "default": 25, "description": "Maximum number of actions to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modlog"]`
- **Returns:** `{actions[], after}`

### `reddit.list_subreddit_members`
- **Description:** List a subreddit's moderators, approved users, banned, or muted users.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about/{where}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "where": {"type": "string", "enum": ["moderators", "contributors", "banned", "muted", "wikibanned", "wikicontributors"], "default": "moderators", "description": "Which member list to read."}, "username": {"type": "string", "description": "Only return this username, to check membership."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{members[], after}`

### `reddit.ban_user`
- **Description:** Ban a user from a subreddit the signed-in user moderates.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/friend (type=banned)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "duration": {"type": "integer", "minimum": 1, "maximum": 999, "description": "Ban length in days. Omit for a permanent ban."}, "ban_reason": {"type": "string", "maxLength": 100, "description": "Reason shown to moderators in the ban list."}, "ban_message": {"type": "string", "description": "Markdown message sent to the banned user."}, "note": {"type": "string", "maxLength": 300, "description": "Private note for moderators."}, "ban_context": {"type": "string", "description": "Fullname of the post or comment that led to the ban."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.unban_user`
- **Description:** Lift a user's ban from a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/unfriend (type=banned)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Banned username, from list_subreddit_members with where=banned."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.mute_user`
- **Description:** Mute a user so they cannot send modmail to the subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/friend (type=muted)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "note": {"type": "string", "maxLength": 300, "description": "Private note for moderators."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.unmute_user`
- **Description:** Unmute a user in a subreddit's modmail.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/unfriend (type=muted)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Muted username, from list_subreddit_members with where=muted."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.add_contributor`
- **Description:** Add a user as an approved user of a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/friend (type=contributor)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_contributor`
- **Description:** Remove a user from a subreddit's approved users.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/unfriend (type=contributor)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Approved username, from list_subreddit_members with where=contributors."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.ban_wiki_user`
- **Description:** Ban a user from editing a subreddit's wiki.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/friend (type=wikibanned)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "duration": {"type": "integer", "minimum": 1, "maximum": 999, "description": "Ban length in days. Omit for a permanent ban."}, "note": {"type": "string", "maxLength": 300, "description": "Private note for moderators."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors", "modwiki"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.unban_wiki_user`
- **Description:** Lift a user's wiki ban in a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/unfriend (type=wikibanned)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Wiki banned username, from list_subreddit_members."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors", "modwiki"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.add_wiki_contributor`
- **Description:** Let a user edit a subreddit's wiki.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/friend (type=wikicontributor)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors", "modwiki"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_wiki_contributor`
- **Description:** Remove a user from a subreddit's wiki contributors.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/unfriend (type=wikicontributor)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Wiki contributor username, from list_subreddit_members."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modcontributors", "modwiki"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.invite_moderator`
- **Description:** Invite a user to moderate a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/friend (type=moderator_invite)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "permissions": {"type": "array", "items": {"type": "string", "enum": ["all", "access", "chat_config", "chat_operator", "config", "flair", "mail", "posts", "wiki"]}, "description": "Moderator permissions to grant. Omit for full permissions."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modothers"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.revoke_moderator_invite`
- **Description:** Cancel a pending moderator invite.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/unfriend (type=moderator_invite)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Invited username, from list_moderator_invites."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modothers"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_moderator`
- **Description:** Remove a moderator from a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/unfriend (type=moderator)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Moderator username, from list_subreddit_members."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modothers"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_moderator_permissions`
- **Description:** Change the permissions of a moderator or a pending invite.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/setpermissions`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Moderator username, from list_subreddit_members."}, "permissions": {"type": "array", "items": {"type": "string", "enum": ["all", "access", "chat_config", "chat_operator", "config", "flair", "mail", "posts", "wiki"]}, "description": "Moderator permissions to grant. Omit for full permissions."}, "invite": {"type": "boolean", "default": false, "description": "True to change a pending invite instead."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modothers"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_moderator_invites`
- **Description:** List pending moderator invites for a subreddit.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/{subreddit}/moderators_invited`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modothers"]`
- **Returns:** `{invites[], after}`

### `reddit.accept_moderator_invite`
- **Description:** Accept an invite to moderate a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/accept_moderator_invite`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit from the invite message, without the r/ prefix."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modself"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.leave_moderator`
- **Description:** Step down as a moderator of a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/leavemoderator (id from /r/{subreddit}/about)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modself", "read"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.leave_contributor`
- **Description:** Stop being an approved user of a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/leavecontributor`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit where the user is approved, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modself", "read"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.mute_message_author`
- **Description:** Mute or unmute the author of a message sent to a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/mute_message_author or /api/unmute_message_author`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string", "description": "Fullname (t4_<id>) of the message, from read_inbox."}, "unmute": {"type": "boolean", "default": false, "description": "True to unmute instead of mute."}}, "required": ["id"]}
  ```
- **Required scopes:** `["modcontributors"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.get_subreddit_settings`
- **Description:** Read a subreddit's moderator settings.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about/edit`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Returns:** `{settings}`

### `reddit.update_subreddit_settings`
- **Description:** Change a subreddit's settings. Fields not given keep their current value.
- **HTTP:** `POST https://oauth.reddit.com/api/site_admin (merged with /r/{subreddit}/about/edit)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "title": {"type": "string", "maxLength": 100, "description": "Subreddit title."}, "public_description": {"type": "string", "maxLength": 500, "description": "Short description shown in search and sidebars."}, "description": {"type": "string", "description": "Sidebar Markdown."}, "submit_text": {"type": "string", "description": "Markdown shown on the submit page."}, "subreddit_type": {"type": "string", "enum": ["public", "restricted", "private", "archived", "employees_only", "gold_only", "gold_restricted"], "description": "Who can view and post."}, "content_options": {"type": "string", "enum": ["any", "link", "self"], "description": "Which post kinds are allowed."}, "over_18": {"type": "boolean", "description": "Mark the subreddit NSFW."}, "spoilers_enabled": {"type": "boolean", "description": "Allow spoiler tags."}, "allow_images": {"type": "boolean", "description": "Allow image posts."}, "allow_videos": {"type": "boolean", "description": "Allow video posts."}, "allow_polls": {"type": "boolean", "description": "Allow poll posts."}, "show_media": {"type": "boolean", "description": "Show thumbnails."}, "show_media_preview": {"type": "boolean", "description": "Expand media previews."}, "collapse_deleted_comments": {"type": "boolean", "description": "Collapse deleted and removed comments."}, "comment_score_hide_mins": {"type": "integer", "minimum": 0, "maximum": 1440, "description": "Minutes to hide comment scores."}, "wiki_edit_mode": {"type": "string", "enum": ["disabled", "modonly", "anyone"], "description": "Who can edit the wiki."}, "wiki_edit_karma": {"type": "integer", "minimum": 0, "description": "Karma needed to edit the wiki."}, "wiki_edit_age": {"type": "integer", "minimum": 0, "description": "Account age in days needed to edit the wiki."}, "spam_links": {"type": "string", "enum": ["low", "high", "all"], "description": "Spam filter strength for link posts."}, "spam_selfposts": {"type": "string", "enum": ["low", "high", "all"], "description": "Spam filter strength for text posts."}, "spam_comments": {"type": "string", "enum": ["low", "high", "all"], "description": "Spam filter strength for comments."}, "exclude_banned_modqueue": {"type": "boolean", "description": "Keep banned users' items out of the mod queue."}, "submit_link_label": {"type": "string", "maxLength": 60, "description": "Label of the submit link button."}, "submit_text_label": {"type": "string", "maxLength": 60, "description": "Label of the submit text button."}, "suggested_comment_sort": {"type": "string", "enum": ["confidence", "top", "new", "controversial", "old", "random", "qa", "live"], "description": "Default comment sort for the subreddit."}, "header_hover_text": {"type": "string", "maxLength": 500, "description": "Old Reddit header hover text."}, "language": {"type": "string", "description": "Primary language code such as en."}, "allow_discovery": {"type": "boolean", "description": "Allow the subreddit in recommendations."}, "welcome_message_enabled": {"type": "boolean", "description": "Send a welcome message to new members."}, "welcome_message_text": {"type": "string", "description": "Markdown welcome message for new members."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.add_subreddit_rule`
- **Description:** Add a rule to a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/add_subreddit_rule`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "short_name": {"type": "string", "maxLength": 100, "description": "Rule name shown in the rules list."}, "kind": {"type": "string", "enum": ["link", "comment", "all"], "default": "all", "description": "Whether the rule covers posts, comments, or both."}, "description": {"type": "string", "maxLength": 500, "description": "Markdown description of the rule."}, "violation_reason": {"type": "string", "maxLength": 100, "description": "Report reason text. Defaults to short_name."}}, "required": ["subreddit", "short_name"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.update_subreddit_rule`
- **Description:** Change a subreddit rule. Fields not given keep their current value.
- **HTTP:** `POST https://oauth.reddit.com/api/update_subreddit_rule`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "old_short_name": {"type": "string", "description": "Current rule name, from get_subreddit_rules short_name."}, "short_name": {"type": "string", "maxLength": 100, "description": "New rule name."}, "kind": {"type": "string", "enum": ["link", "comment", "all"], "description": "Whether the rule covers posts, comments, or both."}, "description": {"type": "string", "maxLength": 500, "description": "New Markdown description of the rule."}, "violation_reason": {"type": "string", "maxLength": 100, "description": "New report reason text."}}, "required": ["subreddit", "old_short_name"]}
  ```
- **Required scopes:** `["modconfig", "read"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_subreddit_rule`
- **Description:** Delete a subreddit rule.
- **HTTP:** `POST https://oauth.reddit.com/api/remove_subreddit_rule`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "short_name": {"type": "string", "description": "Rule name, from get_subreddit_rules short_name."}}, "required": ["subreddit", "short_name"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.reorder_subreddit_rules`
- **Description:** Set the display order of a subreddit's rules.
- **HTTP:** `POST https://oauth.reddit.com/api/reorder_subreddit_rules`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "short_names": {"type": "array", "items": {"type": "string"}, "minItems": 1, "description": "Every rule name in the new order, from get_subreddit_rules."}}, "required": ["subreddit", "short_names"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_removal_reasons`
- **Description:** List a subreddit's saved removal reasons.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/{subreddit}/removal_reasons`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Returns:** `{reasons[]}`

### `reddit.create_removal_reason`
- **Description:** Add a saved removal reason to a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/{subreddit}/removal_reasons`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "title": {"type": "string", "maxLength": 50, "description": "Short title moderators pick from."}, "message": {"type": "string", "description": "Markdown message sent to the author."}}, "required": ["subreddit", "title", "message"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{id}`

### `reddit.update_removal_reason`
- **Description:** Change the title and message of a saved removal reason.
- **HTTP:** `PUT https://oauth.reddit.com/api/v1/{subreddit}/removal_reasons/{reason_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "reason_id": {"type": "string", "description": "Removal reason id, from list_removal_reasons."}, "title": {"type": "string", "maxLength": 50, "description": "New short title."}, "message": {"type": "string", "description": "New Markdown message."}}, "required": ["subreddit", "reason_id", "title", "message"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.delete_removal_reason`
- **Description:** Delete a saved removal reason.
- **HTTP:** `DELETE https://oauth.reddit.com/api/v1/{subreddit}/removal_reasons/{reason_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "reason_id": {"type": "string", "description": "Removal reason id, from list_removal_reasons."}}, "required": ["subreddit", "reason_id"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.get_traffic`
- **Description:** Read a subreddit's hourly, daily, and monthly traffic stats.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about/traffic`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Returns:** `{hour[], day[], month[]}`

### `reddit.get_stylesheet`
- **Description:** Read a subreddit's old Reddit stylesheet and image names.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/about/stylesheet`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Returns:** `{stylesheet, images[]}`

### `reddit.update_stylesheet`
- **Description:** Replace a subreddit's old Reddit stylesheet.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/subreddit_stylesheet`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "stylesheet": {"type": "string", "description": "Full new CSS, from get_stylesheet with your changes."}, "reason": {"type": "string", "maxLength": 256, "description": "Edit summary for the stylesheet history."}}, "required": ["subreddit", "stylesheet"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.get_flair_choices`
- **Description:** List the flair a user or post can choose, plus the current flair.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/flairselector`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "link": {"type": "string", "description": "Fullname (t3_<id>) of a post to get post flair choices."}, "username": {"type": "string", "description": "Username to get user flair choices for. Defaults to the signed-in user."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["flair"]`
- **Returns:** `{current, choices[]}`

### `reddit.list_flair_assignments`
- **Description:** List users and the flair moderators assigned them in a subreddit.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/api/flairlist`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Only return this username."}, "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100, "description": "Maximum number of users to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modflair"]`
- **Returns:** `{users[], after}`

### `reddit.assign_flair`
- **Description:** Set any user's or post's flair text as a moderator.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/flair`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Username to flair. Set this or link."}, "link": {"type": "string", "description": "Fullname (t3_<id>) of the post to flair. Set this or username."}, "text": {"type": "string", "maxLength": 64, "description": "Flair text."}, "css_class": {"type": "string", "description": "Old Reddit CSS class."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modflair"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.unassign_flair`
- **Description:** Clear a user's flair in a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/deleteflair`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Username to clear, from list_flair_assignments."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modflair"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.bulk_assign_flair`
- **Description:** Set user flair for up to 100 users at once.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/flaircsv`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "assignments": {"type": "array", "minItems": 1, "maxItems": 100, "description": "Users and their new flair. Empty text and class clears the flair.", "items": {"type": "object", "properties": {"username": {"type": "string", "description": "Username to flair."}, "text": {"type": "string", "maxLength": 64, "description": "Flair text."}, "css_class": {"type": "string", "description": "Old Reddit CSS class."}}, "required": ["username"]}}}, "required": ["subreddit", "assignments"]}
  ```
- **Required scopes:** `["modflair"]`
- **Destructive:** yes
- **Returns:** `{results[]}`

### `reddit.create_flair_template`
- **Description:** Create a post or user flair template.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/flairtemplate_v2`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "flair_type": {"type": "string", "enum": ["LINK_FLAIR", "USER_FLAIR"], "description": "Whether the template is for posts (LINK_FLAIR) or users (USER_FLAIR)."}, "text": {"type": "string", "maxLength": 64, "description": "Flair text."}, "css_class": {"type": "string", "description": "Old Reddit CSS class."}, "background_color": {"type": "string", "description": "Background color as a hex code like #ff4500."}, "text_color": {"type": "string", "enum": ["light", "dark"], "description": "Text color on the flair."}, "text_editable": {"type": "boolean", "description": "Let users edit the flair text."}, "mod_only": {"type": "boolean", "description": "Only moderators can apply this flair."}, "allowable_content": {"type": "string", "enum": ["all", "emoji", "text"], "description": "Content users may put in editable flair."}, "max_emojis": {"type": "integer", "minimum": 1, "maximum": 10, "description": "Maximum number of emoji in the flair."}}, "required": ["subreddit", "flair_type"]}
  ```
- **Required scopes:** `["modflair"]`
- **Destructive:** yes
- **Returns:** `{template}`

### `reddit.update_flair_template`
- **Description:** Change a flair template. Fields not given keep their current value.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/flairtemplate_v2 (merged with current)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "flair_type": {"type": "string", "enum": ["LINK_FLAIR", "USER_FLAIR"], "description": "Whether the template is for posts (LINK_FLAIR) or users (USER_FLAIR)."}, "text": {"type": "string", "maxLength": 64, "description": "Flair text."}, "css_class": {"type": "string", "description": "Old Reddit CSS class."}, "background_color": {"type": "string", "description": "Background color as a hex code like #ff4500."}, "text_color": {"type": "string", "enum": ["light", "dark"], "description": "Text color on the flair."}, "text_editable": {"type": "boolean", "description": "Let users edit the flair text."}, "mod_only": {"type": "boolean", "description": "Only moderators can apply this flair."}, "allowable_content": {"type": "string", "enum": ["all", "emoji", "text"], "description": "Content users may put in editable flair."}, "max_emojis": {"type": "integer", "minimum": 1, "maximum": 10, "description": "Maximum number of emoji in the flair."}, "flair_template_id": {"type": "string", "description": "Flair template id, from list_link_flair or list_user_flair."}}, "required": ["subreddit", "flair_type", "flair_template_id"]}
  ```
- **Required scopes:** `["modflair", "flair"]`
- **Destructive:** yes
- **Returns:** `{template}`

### `reddit.delete_flair_template`
- **Description:** Delete a flair template.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/deleteflairtemplate`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "flair_template_id": {"type": "string", "description": "Flair template id, from list_link_flair or list_user_flair."}}, "required": ["subreddit", "flair_template_id"]}
  ```
- **Required scopes:** `["modflair"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.clear_flair_templates`
- **Description:** Delete every post or user flair template in a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/clearflairtemplates`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "flair_type": {"type": "string", "enum": ["LINK_FLAIR", "USER_FLAIR"], "description": "Whether the template is for posts (LINK_FLAIR) or users (USER_FLAIR)."}}, "required": ["subreddit", "flair_type"]}
  ```
- **Required scopes:** `["modflair"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.reorder_flair_templates`
- **Description:** Set the display order of a subreddit's flair templates.
- **HTTP:** `PATCH https://oauth.reddit.com/r/{subreddit}/api/flair_template_order`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "flair_type": {"type": "string", "enum": ["LINK_FLAIR", "USER_FLAIR"], "description": "Whether the template is for posts (LINK_FLAIR) or users (USER_FLAIR)."}, "template_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "description": "Every template id in the new order, from list_link_flair or list_user_flair."}}, "required": ["subreddit", "flair_type", "template_ids"]}
  ```
- **Required scopes:** `["modflair"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.configure_flair`
- **Description:** Set where flair shows and whether users can pick their own.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/flairconfig`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "user_flair_enabled": {"type": "boolean", "default": true, "description": "Show user flair in the subreddit."}, "user_flair_position": {"type": "string", "enum": ["left", "right"], "default": "right", "description": "Side of the username user flair shows on."}, "user_self_assign": {"type": "boolean", "default": false, "description": "Let users pick their own flair."}, "link_flair_position": {"type": "string", "enum": ["", "left", "right"], "default": "left", "description": "Side of the title post flair shows on. Empty hides it."}, "link_self_assign": {"type": "boolean", "default": false, "description": "Let authors pick flair for their posts."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["modflair"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_wiki_discussions`
- **Description:** List posts that link to a subreddit wiki page.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/wiki/discussions/{page}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["subreddit", "page"]}
  ```
- **Required scopes:** `["wikiread"]`
- **Returns:** `{posts[], after}`

### `reddit.hide_wiki_revision`
- **Description:** Hide or unhide a wiki revision. Each call flips the hidden state.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/wiki/hide`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}, "revision": {"type": "string", "description": "Revision id, from list_wiki_revisions."}}, "required": ["subreddit", "page", "revision"]}
  ```
- **Required scopes:** `["modwiki"]`
- **Destructive:** yes
- **Returns:** `{hidden}`

### `reddit.revert_wiki_page`
- **Description:** Revert a wiki page to an earlier revision.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/wiki/revert`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}, "revision": {"type": "string", "description": "Revision id, from list_wiki_revisions."}}, "required": ["subreddit", "page", "revision"]}
  ```
- **Required scopes:** `["modwiki"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.get_wiki_page_settings`
- **Description:** Read who may edit a wiki page and whether it is listed.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/wiki/settings/{page}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}}, "required": ["subreddit", "page"]}
  ```
- **Required scopes:** `["modwiki"]`
- **Returns:** `{page, permlevel, listed, editors[]}`

### `reddit.update_wiki_page_settings`
- **Description:** Change who may edit a wiki page and whether it is listed.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/wiki/settings/{page}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}, "permlevel": {"type": "integer", "enum": [0, 1, 2], "description": "0 uses subreddit settings, 1 approved editors only, 2 mods only."}, "listed": {"type": "boolean", "description": "Show the page in the wiki page list."}}, "required": ["subreddit", "page"]}
  ```
- **Required scopes:** `["modwiki"]`
- **Destructive:** yes
- **Returns:** `{page, permlevel, listed, editors[]}`

### `reddit.add_wiki_editor`
- **Description:** Let a user edit one wiki page.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/wiki/alloweditor/add`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}}, "required": ["subreddit", "page", "username"]}
  ```
- **Required scopes:** `["modwiki"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_wiki_editor`
- **Description:** Remove a user's edit access to one wiki page.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/wiki/alloweditor/del`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "page": {"type": "string", "description": "Wiki page name such as index or faq/rules, from list_wiki_pages."}, "username": {"type": "string", "description": "Editor username, from get_wiki_page_settings editors."}}, "required": ["subreddit", "page", "username"]}
  ```
- **Required scopes:** `["modwiki"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_modmail`
- **Description:** List modmail conversations for subreddits the user moderates.
- **HTTP:** `GET https://oauth.reddit.com/api/mod/conversations`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddits": {"type": "array", "items": {"type": "string"}, "description": "Only these subreddits, from list_modmail_subreddits. Omit for all."}, "state": {"type": "string", "enum": ["all", "new", "inprogress", "archived", "appeals", "join_requests", "highlighted", "mod", "notifications", "inbox", "filtered", "default", "admin"], "default": "all", "description": "Which modmail folder to use."}, "sort": {"type": "string", "enum": ["recent", "mod", "user", "unread"], "default": "recent", "description": "Sort order for the conversations."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "after": {"type": "string", "description": "Conversation id from a previous call's after field."}}}
  ```
- **Required scopes:** `["modmail"]`
- **Returns:** `{conversations[], after}`

### `reddit.get_modmail`
- **Description:** Read a modmail conversation and its messages.
- **HTTP:** `GET https://oauth.reddit.com/api/mod/conversations/{conversation_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}, "mark_read": {"type": "boolean", "default": false, "description": "Also mark the conversation read."}}, "required": ["conversation_id"]}
  ```
- **Required scopes:** `["modmail"]`
- **Returns:** `{conversation, messages[]}`

### `reddit.create_modmail`
- **Description:** Start a modmail conversation from a subreddit to a user.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "to": {"type": "string", "description": "Recipient username without the u/ prefix."}, "subject": {"type": "string", "maxLength": 100, "description": "Conversation subject."}, "body": {"type": "string", "description": "Markdown message body."}, "hide_author": {"type": "boolean", "default": false, "description": "Send as the subreddit instead of the moderator."}}, "required": ["subreddit", "to", "subject", "body"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{conversation, messages[]}`

### `reddit.reply_modmail`
- **Description:** Reply to a modmail conversation, or add a private mod note to it.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/{conversation_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}, "body": {"type": "string", "description": "Markdown message body."}, "hide_author": {"type": "boolean", "default": false, "description": "Send as the subreddit instead of the moderator."}, "internal": {"type": "boolean", "default": false, "description": "Only other moderators can see the reply."}}, "required": ["conversation_id", "body"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{conversation, messages[]}`

### `reddit.archive_modmail`
- **Description:** Archive or unarchive a modmail conversation.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/{conversation_id}/archive or /unarchive`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}, "unarchive": {"type": "boolean", "default": false, "description": "True to move it back to the inbox."}}, "required": ["conversation_id"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.highlight_modmail`
- **Description:** Highlight a modmail conversation or remove the highlight.
- **HTTP:** `POST or DELETE https://oauth.reddit.com/api/mod/conversations/{conversation_id}/highlight`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}, "remove": {"type": "boolean", "default": false, "description": "True to remove the highlight."}}, "required": ["conversation_id"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.mute_modmail_user`
- **Description:** Mute the user in a modmail conversation for 3, 7, or 28 days.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/{conversation_id}/mute`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}, "days": {"type": "integer", "enum": [3, 7, 28], "default": 3, "description": "Mute length in days."}}, "required": ["conversation_id"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.unmute_modmail_user`
- **Description:** Unmute the user in a modmail conversation.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/{conversation_id}/unmute`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}}, "required": ["conversation_id"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.temp_ban_modmail_user`
- **Description:** Temporarily ban the user in a modmail conversation from the subreddit.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/{conversation_id}/temp_ban`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}, "days": {"type": "integer", "minimum": 1, "maximum": 999, "description": "Ban length in days."}}, "required": ["conversation_id", "days"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.unban_modmail_user`
- **Description:** Lift the subreddit ban on the user in a modmail conversation.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/{conversation_id}/unban`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}}, "required": ["conversation_id"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.approve_modmail_user`
- **Description:** Approve or unapprove the user in a modmail conversation.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/{conversation_id}/approve or /disapprove`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}, "disapprove": {"type": "boolean", "default": false, "description": "True to remove the approval instead."}}, "required": ["conversation_id"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.mark_modmail_read`
- **Description:** Mark modmail conversations read or unread.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/read or /unread`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "description": "Conversation ids, from list_modmail."}, "unread": {"type": "boolean", "default": false, "description": "True to mark unread instead."}}, "required": ["conversation_ids"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.bulk_read_modmail`
- **Description:** Mark every modmail conversation in a folder read.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/conversations/bulk/read`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddits": {"type": "array", "items": {"type": "string"}, "minItems": 1, "description": "Subreddit names, from list_modmail_subreddits."}, "state": {"type": "string", "enum": ["all", "new", "inprogress", "archived", "appeals", "join_requests", "highlighted", "mod", "notifications", "inbox", "filtered", "default", "admin"], "default": "all", "description": "Which modmail folder to use."}}, "required": ["subreddits"]}
  ```
- **Required scopes:** `["modmail"]`
- **Destructive:** yes
- **Returns:** `{conversation_ids[]}`

### `reddit.get_modmail_unread_count`
- **Description:** Count unread modmail conversations in each folder.
- **HTTP:** `GET https://oauth.reddit.com/api/mod/conversations/unread/count`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Required scopes:** `["modmail"]`
- **Returns:** `{counts}`

### `reddit.list_modmail_subreddits`
- **Description:** List the subreddits whose modmail the user can access.
- **HTTP:** `GET https://oauth.reddit.com/api/mod/conversations/subreddits`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Required scopes:** `["modmail"]`
- **Returns:** `{subs[]}`

### `reddit.get_modmail_user`
- **Description:** Read recent activity and ban state of the user in a modmail conversation.
- **HTTP:** `GET https://oauth.reddit.com/api/mod/conversations/{conversation_id}/user`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"conversation_id": {"type": "string", "description": "Modmail conversation id, from list_modmail.", "x-enum-from": "reddit.list_modmail", "x-enum-value-path": "$.conversations[*].id", "x-enum-label-path": "$.conversations[*].subject"}}, "required": ["conversation_id"]}
  ```
- **Required scopes:** `["modmail"]`
- **Returns:** `{user}`

### `reddit.list_mod_notes`
- **Description:** List moderator notes about a user in a subreddit.
- **HTTP:** `GET https://oauth.reddit.com/api/mod/notes`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "filter": {"type": "string", "enum": ["NOTE", "APPROVAL", "REMOVAL", "BAN", "MUTE", "INVITE", "SPAM", "CONTENT_CHANGE", "MOD_ACTION", "ALL"], "description": "Only notes of this type."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "before": {"type": "string", "description": "Cursor from a previous call's before field."}}, "required": ["subreddit", "username"]}
  ```
- **Required scopes:** `["modnote"]`
- **Returns:** `{notes[], before}`

### `reddit.create_mod_note`
- **Description:** Add a moderator note about a user.
- **HTTP:** `POST https://oauth.reddit.com/api/mod/notes`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "note": {"type": "string", "maxLength": 250, "description": "Note text."}, "label": {"type": "string", "enum": ["BOT_BAN", "PERMA_BAN", "BAN", "ABUSE_WARNING", "SPAM_WARNING", "SPAM_WATCH", "SOLID_CONTRIBUTOR", "HELPFUL_USER", "USER_SUMMARY"], "description": "Label shown on the note."}, "reddit_id": {"type": "string", "description": "Fullname (t1_ or t3_) of a related post or comment."}}, "required": ["subreddit", "username", "note"]}
  ```
- **Required scopes:** `["modnote"]`
- **Destructive:** yes
- **Returns:** `{note}`

### `reddit.delete_mod_note`
- **Description:** Delete a moderator note.
- **HTTP:** `DELETE https://oauth.reddit.com/api/mod/notes`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "note_id": {"type": "string", "description": "Note id, from list_mod_notes."}}, "required": ["subreddit", "username", "note_id"]}
  ```
- **Required scopes:** `["modnote"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_recent_mod_notes`
- **Description:** Get the newest moderator note for each subreddit and user pair.
- **HTTP:** `GET https://oauth.reddit.com/api/mod/notes/recent`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"pairs": {"type": "array", "minItems": 1, "maxItems": 500, "description": "Subreddit and username pairs to look up.", "items": {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates."}, "username": {"type": "string", "description": "Username to look up."}}, "required": ["subreddit", "username"]}}}, "required": ["pairs"]}
  ```
- **Required scopes:** `["modnote"]`
- **Returns:** `{notes[]}`

### `reddit.set_reports_snoozed`
- **Description:** Snooze or unsnooze reports with one reason on a post or comment for 7 days.
- **HTTP:** `POST https://oauth.reddit.com/api/snooze_reports or /api/unsnooze_reports`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Fullname (t1_ or t3_) of the post or comment, from its name field."}, "reason": {"type": "string", "description": "Report reason text to snooze, from the item's user_reports."}, "snoozed": {"type": "boolean", "description": "True to snooze the reports, false to unsnooze."}}, "required": ["thing_id", "reason", "snoozed"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.report_user`
- **Description:** Report a user to Reddit admins.
- **HTTP:** `POST https://oauth.reddit.com/api/report_user`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "reason": {"type": "string", "description": "Why the user is being reported.", "maxLength": 100}}, "required": ["username"]}
  ```
- **Required scopes:** `["report"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.follow_post`
- **Description:** Follow or unfollow a post to get notified about new comments.
- **HTTP:** `POST https://oauth.reddit.com/api/follow_post`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thing_id": {"type": "string", "description": "Post fullname (t3_), from its name field."}, "follow": {"type": "boolean", "description": "True to follow, false to unfollow.", "default": true}}, "required": ["thing_id"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.mark_visited`
- **Description:** Mark posts as visited. Needs Reddit Premium.
- **HTTP:** `POST https://oauth.reddit.com/api/store_visits`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"post_ids": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "string"}, "description": "Post fullnames (t3_), from each post's name field."}}, "required": ["post_ids"]}
  ```
- **Required scopes:** `["save"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.get_users_by_id`
- **Description:** Look up basic profile data for users by account fullname.
- **HTTP:** `GET https://oauth.reddit.com/api/user_data_by_account_ids`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"account_ids": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "string"}, "description": "Account fullnames (t2_), such as a message's author_fullname."}}, "required": ["account_ids"]}
  ```
- **Required scopes:** `["privatemessages"]`
- **Returns:** `{users[]}`

### `reddit.get_submit_text`
- **Description:** Get the submission guidelines a subreddit shows on its post form.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/api/submit_text`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["submit"]`
- **Returns:** `{submit_text, submit_text_html}`

### `reddit.autocomplete_subreddits`
- **Description:** Suggest subreddits, and optionally users, whose names start with a query.
- **HTTP:** `GET https://oauth.reddit.com/api/subreddit_autocomplete_v2`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"query": {"type": "string", "description": "Start of a subreddit name.", "maxLength": 25}, "limit": {"type": "integer", "minimum": 1, "maximum": 10, "default": 5, "description": "Maximum number of suggestions."}, "include_over_18": {"type": "boolean", "description": "Include NSFW subreddits."}, "include_profiles": {"type": "boolean", "description": "Include user profiles."}}, "required": ["query"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{subs[], users[]}`

### `reddit.delete_subreddit_image`
- **Description:** Remove the banner, header, icon, or a stylesheet image from a subreddit.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/delete_sr_{banner,header,icon,img}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "image": {"type": "string", "description": "Which image to remove.", "enum": ["banner", "header", "icon", "stylesheet_image"]}, "img_name": {"type": "string", "description": "Stylesheet image name, from get_stylesheet. Needed for stylesheet_image."}}, "required": ["subreddit", "image"]}
  ```
- **Required scopes:** `["modconfig"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_announcements`
- **Description:** List Reddit announcements sent to the user.
- **HTTP:** `GET https://oauth.reddit.com/api/announcements/v1`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "after": {"type": "string", "description": "Announcement id (ann_) to page after, from a previous call."}, "before": {"type": "string", "description": "Announcement id (ann_) to page before, from a previous call."}}}
  ```
- **Required scopes:** `["announcements"]`
- **Returns:** `{announcements[], after, before}`

### `reddit.mark_announcements_read`
- **Description:** Mark announcements as read, or all of them.
- **HTTP:** `POST https://oauth.reddit.com/api/announcements/v1/read or /read_all`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "string"}, "description": "Announcement ids (ann_), from list_announcements."}, "all": {"type": "boolean", "description": "True to mark every unread announcement as read."}}}
  ```
- **Required scopes:** `["announcements"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.hide_announcements`
- **Description:** Hide announcements from the user's list.
- **HTTP:** `POST https://oauth.reddit.com/api/announcements/v1/hide`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"ids": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "string"}, "description": "Announcement ids (ann_), from list_announcements."}}, "required": ["ids"]}
  ```
- **Required scopes:** `["announcements"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_feed_filters`
- **Description:** List subreddits the user has filtered out of r/all or r/popular.
- **HTTP:** `GET https://oauth.reddit.com/api/filter/user/{me}/f/{feed}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"feed": {"type": "string", "enum": ["all", "popular"], "default": "all", "description": "Which feed the filter applies to."}}}
  ```
- **Required scopes:** `["read", "identity"]`
- **Returns:** `{subreddits[]}`

### `reddit.add_feed_filter`
- **Description:** Hide a subreddit from the user's r/all or r/popular feed.
- **HTTP:** `PUT https://oauth.reddit.com/api/filter/user/{me}/f/{feed}/r/{subreddit}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"feed": {"type": "string", "enum": ["all", "popular"], "default": "all", "description": "Which feed the filter applies to."}, "subreddit": {"type": "string", "description": "Subreddit name to filter out, without the r/ prefix."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["subscribe", "identity"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_feed_filter`
- **Description:** Stop hiding a subreddit from the user's r/all or r/popular feed.
- **HTTP:** `DELETE https://oauth.reddit.com/api/filter/user/{me}/f/{feed}/r/{subreddit}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"feed": {"type": "string", "enum": ["all", "popular"], "default": "all", "description": "Which feed the filter applies to."}, "subreddit": {"type": "string", "description": "Filtered subreddit name, from list_feed_filters."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["subscribe", "identity"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_emojis`
- **Description:** List a subreddit's custom emoji and Reddit's built-in snoomojis.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/{subreddit}/emojis/all`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{emojis[]}`

### `reddit.delete_emoji`
- **Description:** Delete a custom emoji from a subreddit.
- **HTTP:** `DELETE https://oauth.reddit.com/api/v1/{subreddit}/emoji/{name}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "name": {"type": "string", "description": "Emoji name, from list_emojis."}}, "required": ["subreddit", "name"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.update_emoji`
- **Description:** Change where a custom emoji can be used. Only the flags given are changed.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/{subreddit}/emoji_permissions (merged with current)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "name": {"type": "string", "description": "Emoji name, from list_emojis."}, "mod_flair_only": {"type": "boolean", "description": "Only moderators can use the emoji."}, "post_flair_allowed": {"type": "boolean", "description": "The emoji can appear in post flair."}, "user_flair_allowed": {"type": "boolean", "description": "The emoji can appear in user flair."}}, "required": ["subreddit", "name"]}
  ```
- **Required scopes:** `["structuredstyles", "read"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_emoji_size`
- **Description:** Set a custom display size for a subreddit's emoji. Omit both to turn it off.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/{subreddit}/emoji_custom_size`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "height": {"type": "integer", "minimum": 1, "maximum": 40, "description": "Height in pixels."}, "width": {"type": "integer", "minimum": 1, "maximum": 40, "description": "Width in pixels."}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_widgets`
- **Description:** List a subreddit's sidebar and topbar widgets and their order.
- **HTTP:** `GET https://oauth.reddit.com/r/{subreddit}/api/widgets`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Returns:** `{widgets[], layout}`

### `reddit.create_text_widget`
- **Description:** Add a Markdown text widget to a subreddit's sidebar.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/widget (kind=textarea)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "short_name": {"type": "string", "maxLength": 30, "description": "Widget title shown in the sidebar."}, "background_color": {"type": "string", "description": "Background color as a hex code like #AABBCC."}, "header_color": {"type": "string", "description": "Header color as a hex code like #AABBCC."}, "text": {"type": "string", "description": "Widget body in Markdown."}}, "required": ["subreddit", "short_name", "text"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{widget}`

### `reddit.create_community_list_widget`
- **Description:** Add a widget that lists related subreddits.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/widget (kind=community-list)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "short_name": {"type": "string", "maxLength": 30, "description": "Widget title shown in the sidebar."}, "background_color": {"type": "string", "description": "Background color as a hex code like #AABBCC."}, "header_color": {"type": "string", "description": "Header color as a hex code like #AABBCC."}, "subreddits": {"type": "array", "minItems": 1, "items": {"type": "string"}, "description": "Subreddit names to list, without the r/ prefix."}}, "required": ["subreddit", "short_name", "subreddits"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{widget}`

### `reddit.create_post_flair_widget`
- **Description:** Add a widget that links to post flair filters.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/widget (kind=post-flair)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "short_name": {"type": "string", "maxLength": 30, "description": "Widget title shown in the sidebar."}, "background_color": {"type": "string", "description": "Background color as a hex code like #AABBCC."}, "header_color": {"type": "string", "description": "Header color as a hex code like #AABBCC."}, "flair_template_ids": {"type": "array", "minItems": 1, "items": {"type": "string"}, "description": "Post flair template ids, from list_link_flair."}, "display": {"type": "string", "description": "Show flairs as a list or a cloud.", "enum": ["list", "cloud"], "default": "list"}}, "required": ["subreddit", "short_name", "flair_template_ids"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{widget}`

### `reddit.create_calendar_widget`
- **Description:** Add a widget that shows events from a public Google Calendar.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/widget (kind=calendar)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "short_name": {"type": "string", "maxLength": 30, "description": "Widget title shown in the sidebar."}, "background_color": {"type": "string", "description": "Background color as a hex code like #AABBCC."}, "header_color": {"type": "string", "description": "Header color as a hex code like #AABBCC."}, "google_calendar_id": {"type": "string", "description": "Google Calendar id, which looks like an email address."}, "requires_sync": {"type": "boolean", "description": "Keep the widget synced with the calendar.", "default": false}, "num_events": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10, "description": "Number of events to show."}, "show_date": {"type": "boolean", "description": "Show each event's date.", "default": true}, "show_description": {"type": "boolean", "description": "Show each event's description.", "default": true}, "show_location": {"type": "boolean", "description": "Show each event's location.", "default": true}, "show_time": {"type": "boolean", "description": "Show each event's time.", "default": true}, "show_title": {"type": "boolean", "description": "Show each event's title.", "default": true}}, "required": ["subreddit", "short_name", "google_calendar_id"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{widget}`

### `reddit.create_button_widget`
- **Description:** Add a widget with text link buttons.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/widget (kind=button)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "short_name": {"type": "string", "maxLength": 30, "description": "Widget title shown in the sidebar."}, "background_color": {"type": "string", "description": "Background color as a hex code like #AABBCC."}, "header_color": {"type": "string", "description": "Header color as a hex code like #AABBCC."}, "description": {"type": "string", "description": "Markdown text shown above the buttons."}, "buttons": {"type": "array", "minItems": 1, "description": "Buttons to show, in order.", "items": {"type": "object", "properties": {"text": {"type": "string", "description": "Button label.", "maxLength": 30}, "url": {"type": "string", "description": "Link the button opens."}, "color": {"type": "string", "description": "Border color as a hex code like #AABBCC."}, "text_color": {"type": "string", "description": "Label color as a hex code like #AABBCC."}, "fill_color": {"type": "string", "description": "Fill color as a hex code like #AABBCC."}}, "required": ["text", "url"]}}}, "required": ["subreddit", "short_name", "buttons"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{widget}`

### `reddit.create_menu_widget`
- **Description:** Add a menu of links to a subreddit's topbar.
- **HTTP:** `POST https://oauth.reddit.com/r/{subreddit}/api/widget (kind=menu)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "show_wiki": {"type": "boolean", "description": "Add a link to the subreddit wiki.", "default": false}, "links": {"type": "array", "minItems": 1, "description": "Menu entries. An entry with children becomes a submenu.", "items": {"type": "object", "properties": {"text": {"type": "string", "description": "Menu label.", "maxLength": 20}, "url": {"type": "string", "description": "Link target. Leave out when children is given."}, "children": {"type": "array", "description": "Links shown in this entry's submenu.", "items": {"type": "object", "properties": {"text": {"type": "string", "description": "Link label.", "maxLength": 20}, "url": {"type": "string", "description": "Link target."}}, "required": ["text", "url"]}}}, "required": ["text"]}}}, "required": ["subreddit", "links"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{widget}`

### `reddit.update_widget`
- **Description:** Change a widget. Only the fields given are changed.
- **HTTP:** `PUT https://oauth.reddit.com/r/{subreddit}/api/widget/{widget_id} (merged with current)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "widget_id": {"type": "string", "description": "Widget id such as widget_abc123, from list_widgets."}, "short_name": {"type": "string", "maxLength": 30, "description": "Widget title shown in the sidebar."}, "background_color": {"type": "string", "description": "Background color as a hex code like #AABBCC."}, "header_color": {"type": "string", "description": "Header color as a hex code like #AABBCC."}, "text": {"type": "string", "description": "New Markdown body for a text widget."}, "subreddits": {"type": "array", "items": {"type": "string"}, "description": "New subreddit names for a community list widget."}, "flair_template_ids": {"type": "array", "items": {"type": "string"}, "description": "New post flair template ids for a post flair widget."}, "display": {"type": "string", "description": "list or cloud for post flair widgets, full or compact for rules widgets.", "enum": ["list", "cloud", "full", "compact"]}}, "required": ["subreddit", "widget_id"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{widget}`

### `reddit.delete_widget`
- **Description:** Delete a widget from a subreddit.
- **HTTP:** `DELETE https://oauth.reddit.com/r/{subreddit}/api/widget/{widget_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "widget_id": {"type": "string", "description": "Widget id such as widget_abc123, from list_widgets."}}, "required": ["subreddit", "widget_id"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.reorder_widgets`
- **Description:** Set the order of a subreddit's sidebar widgets.
- **HTTP:** `PATCH https://oauth.reddit.com/r/{subreddit}/api/widget_order/sidebar`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "widget_ids": {"type": "array", "minItems": 1, "items": {"type": "string"}, "description": "Sidebar widget ids in the new order, from list_widgets."}}, "required": ["subreddit", "widget_ids"]}
  ```
- **Required scopes:** `["structuredstyles"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.list_collections`
- **Description:** List a subreddit's post collections.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/collections/subreddit_collections`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit name without the r/ prefix.", "x-enum-from": "reddit.list_subscribed_subs", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}}, "required": ["subreddit"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{collections[]}`

### `reddit.get_collection`
- **Description:** Get a post collection and, by default, its posts.
- **HTTP:** `GET https://oauth.reddit.com/api/v1/collections/collection`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "string", "description": "Collection id, from list_collections."}, "include_links": {"type": "boolean", "description": "Include the posts in the collection.", "default": true}}, "required": ["collection_id"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{collection, posts[]}`

### `reddit.follow_collection`
- **Description:** Follow or unfollow a post collection.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/collections/follow_collection`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "string", "description": "Collection id, from list_collections."}, "follow": {"type": "boolean", "description": "True to follow, false to unfollow.", "default": true}}, "required": ["collection_id"]}
  ```
- **Required scopes:** `["subscribe"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.create_collection`
- **Description:** Create a post collection in a subreddit you moderate.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/collections/create_collection`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"subreddit": {"type": "string", "description": "Subreddit the user moderates, from list_my_subreddits.", "x-enum-from": "reddit.list_my_subreddits", "x-enum-value-path": "$.subs[*].name", "x-enum-label-path": "$.subs[*].display_name"}, "title": {"type": "string", "description": "Collection title.", "maxLength": 300}, "description": {"type": "string", "description": "Collection description.", "maxLength": 500}, "display_layout": {"type": "string", "description": "TIMELINE for events and discussions, GALLERY for images.", "enum": ["TIMELINE", "GALLERY"]}}, "required": ["subreddit", "title"]}
  ```
- **Required scopes:** `["modposts", "read"]`
- **Destructive:** yes
- **Returns:** `{collection}`

### `reddit.update_collection`
- **Description:** Change a collection's title, description, or layout.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/collections/update_collection_{title,description,display_layout}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "string", "description": "Collection id, from list_collections."}, "title": {"type": "string", "description": "New title.", "maxLength": 300}, "description": {"type": "string", "description": "New description.", "maxLength": 500}, "display_layout": {"type": "string", "description": "New layout.", "enum": ["TIMELINE", "GALLERY"]}}, "required": ["collection_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.delete_collection`
- **Description:** Delete a post collection. The posts themselves stay.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/collections/delete_collection`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "string", "description": "Collection id, from list_collections."}}, "required": ["collection_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.add_collection_post`
- **Description:** Add a post to a collection.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/collections/add_post_to_collection`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "string", "description": "Collection id, from list_collections."}, "post_id": {"type": "string", "description": "Post fullname (t3_), from its name field."}}, "required": ["collection_id", "post_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_collection_post`
- **Description:** Remove a post from a collection.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/collections/remove_post_in_collection`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "string", "description": "Collection id, from list_collections."}, "post_id": {"type": "string", "description": "Post fullname (t3_), from get_collection."}}, "required": ["collection_id", "post_id"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.reorder_collection`
- **Description:** Set the order of posts in a collection.
- **HTTP:** `POST https://oauth.reddit.com/api/v1/collections/reorder_collection`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "string", "description": "Collection id, from list_collections."}, "post_ids": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "string"}, "description": "Post fullnames (t3_), from each post's name field."}}, "required": ["collection_id", "post_ids"]}
  ```
- **Required scopes:** `["modposts"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.get_live_now`
- **Description:** Get the live thread Reddit is featuring right now, if any.
- **HTTP:** `GET https://oauth.reddit.com/api/live/happening_now`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {}}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{thread}`

### `reddit.get_live_threads`
- **Description:** Get several live threads by id.
- **HTTP:** `GET https://oauth.reddit.com/api/live/by_id/{names}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_ids": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "string"}, "description": "Live thread ids from live thread URLs."}}, "required": ["thread_ids"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{threads[]}`

### `reddit.get_live_thread`
- **Description:** Get a live thread's title, description, and state.
- **HTTP:** `GET https://oauth.reddit.com/live/{thread_id}/about`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}}, "required": ["thread_id"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{thread}`

### `reddit.list_live_updates`
- **Description:** List updates posted in a live thread, newest first.
- **HTTP:** `GET https://oauth.reddit.com/live/{thread_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "after": {"type": "string", "description": "Update id to page after, from a previous call."}}, "required": ["thread_id"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{updates[], after}`

### `reddit.get_live_update`
- **Description:** Get one update from a live thread.
- **HTTP:** `GET https://oauth.reddit.com/live/{thread_id}/updates/{update_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "update_id": {"type": "string", "description": "Live update id, from list_live_updates."}}, "required": ["thread_id", "update_id"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{update}`

### `reddit.list_live_contributors`
- **Description:** List a live thread's contributors and, for managers, pending invites.
- **HTTP:** `GET https://oauth.reddit.com/live/{thread_id}/contributors`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}}, "required": ["thread_id"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{contributors[], invites[]}`

### `reddit.list_live_discussions`
- **Description:** List Reddit posts that link to a live thread.
- **HTTP:** `GET https://oauth.reddit.com/live/{thread_id}/discussions`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25, "description": "Maximum number of items to return."}, "after": {"type": "string", "description": "Cursor from a previous call's after field."}}, "required": ["thread_id"]}
  ```
- **Required scopes:** `["read"]`
- **Returns:** `{posts[], after}`

### `reddit.create_live_thread`
- **Description:** Create a new live thread.
- **HTTP:** `POST https://oauth.reddit.com/api/live/create`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"title": {"type": "string", "description": "Thread title.", "maxLength": 120}, "description": {"type": "string", "description": "Thread description in Markdown."}, "resources": {"type": "string", "description": "Resources sidebar text in Markdown."}, "nsfw": {"type": "boolean", "description": "Mark the thread NSFW."}}, "required": ["title"]}
  ```
- **Required scopes:** `["submit"]`
- **Destructive:** yes
- **Returns:** `{thread_id}`

### `reddit.update_live_thread`
- **Description:** Change a live thread's settings. Only the fields given are changed.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/edit (merged with /about)`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "title": {"type": "string", "description": "Thread title.", "maxLength": 120}, "description": {"type": "string", "description": "Thread description in Markdown."}, "resources": {"type": "string", "description": "Resources sidebar text in Markdown."}, "nsfw": {"type": "boolean", "description": "Mark the thread NSFW."}}, "required": ["thread_id"]}
  ```
- **Required scopes:** `["livemanage", "read"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.post_live_update`
- **Description:** Post an update to a live thread.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/update`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "body": {"type": "string", "description": "Update text in Markdown."}}, "required": ["thread_id", "body"]}
  ```
- **Required scopes:** `["submit"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.close_live_thread`
- **Description:** Close a live thread for good. No more updates can be posted.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/close_thread`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}}, "required": ["thread_id"]}
  ```
- **Required scopes:** `["livemanage"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.delete_live_update`
- **Description:** Delete an update from a live thread.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/delete_update`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "update_id": {"type": "string", "description": "Live update id, from list_live_updates."}}, "required": ["thread_id", "update_id"]}
  ```
- **Required scopes:** `["edit"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.strike_live_update`
- **Description:** Strike through a live update to mark it as incorrect.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/strike_update`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "update_id": {"type": "string", "description": "Live update id, from list_live_updates."}}, "required": ["thread_id", "update_id"]}
  ```
- **Required scopes:** `["edit"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.invite_live_contributor`
- **Description:** Invite a user to contribute to a live thread.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/invite_contributor`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "username": {"type": "string", "description": "Reddit username without the u/ prefix."}, "permissions": {"type": "array", "items": {"type": "string", "enum": ["all", "close", "discussions", "edit", "manage", "settings", "update"]}, "description": "Contributor permissions to grant. Omit for full permissions."}}, "required": ["thread_id", "username"]}
  ```
- **Required scopes:** `["livemanage"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.accept_live_invite`
- **Description:** Accept an invite to contribute to a live thread.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/accept_contributor_invite`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}}, "required": ["thread_id"]}
  ```
- **Required scopes:** `["livemanage"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.leave_live_thread`
- **Description:** Stop being a contributor to a live thread.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/leave_contributor`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}}, "required": ["thread_id"]}
  ```
- **Required scopes:** `["livemanage"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.remove_live_contributor`
- **Description:** Remove a contributor from a live thread, or revoke their pending invite.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/rm_contributor or /rm_contributor_invite`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "username": {"type": "string", "description": "Contributor username, from list_live_contributors."}, "invite": {"type": "boolean", "description": "True to revoke a pending invite instead.", "default": false}}, "required": ["thread_id", "username"]}
  ```
- **Required scopes:** `["livemanage", "read"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_live_contributor_permissions`
- **Description:** Change a live contributor's permissions, or those of a pending invite.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/set_contributor_permissions`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "username": {"type": "string", "description": "Contributor username, from list_live_contributors."}, "permissions": {"type": "array", "items": {"type": "string", "enum": ["all", "close", "discussions", "edit", "manage", "settings", "update"]}, "description": "Contributor permissions to grant. Omit for full permissions."}, "invite": {"type": "boolean", "description": "True to change a pending invite instead.", "default": false}}, "required": ["thread_id", "username"]}
  ```
- **Required scopes:** `["livemanage"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.report_live_thread`
- **Description:** Report a live thread to Reddit admins.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/report`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "reason": {"type": "string", "description": "Why the thread breaks Reddit's rules.", "enum": ["spam", "vote-manipulation", "personal-information", "sexualizing-minors", "site-breaking"]}}, "required": ["thread_id", "reason"]}
  ```
- **Required scopes:** `["report"]`
- **Destructive:** yes
- **Returns:** `{ok}`

### `reddit.set_live_discussion_hidden`
- **Description:** Hide or show a linked post in a live thread's discussions list.
- **HTTP:** `POST https://oauth.reddit.com/api/live/{thread_id}/hide_discussion or /unhide_discussion`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"thread_id": {"type": "string", "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5."}, "post_id": {"type": "string", "description": "Base36 post id, from list_live_discussions."}, "hidden": {"type": "boolean", "description": "True to hide the post, false to show it."}}, "required": ["thread_id", "post_id", "hidden"]}
  ```
- **Required scopes:** `["livemanage"]`
- **Destructive:** yes
- **Returns:** `{ok}`

## Scope options (OAuth only)

| Scope | Label | Enables |
|---|---|---|
| `mysubreddits` | See which subreddits you follow | `reddit.list_subscribed_subs`, `reddit.get_karma`, `reddit.list_my_subreddits`, `reddit.get_friend` |
| `read` | Read public posts and your feeds | `reddit.list_subscribed_subs`, `reddit.read_home_feed`, `reddit.read_subreddit`, `reddit.read_post`, `reddit.search`, `reddit.list_user_posts`, `reddit.morechildren`, `reddit.info`, `reddit.get_subreddit_about`, `reddit.get_subreddit_rules`, `reddit.search_subreddits`, `reddit.list_multis`, `reddit.list_subreddits`, `reddit.search_subreddit_names`, `reddit.list_users`, `reddit.search_users`, `reddit.get_user_about`, `reddit.get_user_trophies`, `reddit.list_duplicates`, `reddit.list_user_multis`, `reddit.get_multi`, `reddit.read_multi`, `reddit.list_domain`, `reddit.list_user_moderated_subreddits`, `reddit.get_sticky`, `reddit.list_mod_queue`, `reddit.list_subreddit_members`, `reddit.unblock_subreddit`, `reddit.leave_contributor`, `reddit.autocomplete_subreddits`, `reddit.list_feed_filters`, `reddit.list_emojis`, `reddit.list_collections`, `reddit.get_collection`, `reddit.get_live_now`, `reddit.get_live_threads`, `reddit.get_live_thread`, `reddit.list_live_updates`, `reddit.get_live_update`, `reddit.list_live_contributors`, `reddit.list_live_discussions`, `reddit.list_friends`, `reddit.list_blocked`, `reddit.list_trusted`, `reddit.leave_moderator`, `reddit.update_subreddit_rule`, `reddit.update_emoji`, `reddit.create_collection`, `reddit.update_live_thread`, `reddit.remove_live_contributor`, `reddit.check_username_available` |
| `submit` | Submit posts and comments | `reddit.submit_post`, `reddit.comment`, `reddit.crosspost`, `reddit.get_post_requirements`, `reddit.get_submit_text`, `reddit.create_live_thread`, `reddit.post_live_update` |
| `vote` | Vote on posts and comments | `reddit.vote` |
| `save` | Save posts and comments | `reddit.save`, `reddit.list_saved`, `reddit.list_saved_categories`, `reddit.mark_visited` |
| `history` | Read your saved/voted/hidden history | `reddit.list_saved`, `reddit.list_user_posts` |
| `privatemessages` | Read and send DMs | `reddit.read_inbox`, `reddit.send_message`, `reddit.mark_read`, `reddit.mark_unread`, `reddit.delete_message`, `reddit.collapse_message`, `reddit.block_author`, `reddit.unblock_user`, `reddit.unblock_subreddit`, `reddit.get_users_by_id` |
| `identity` | Read profile (username, karma) | `reddit.get_me`, `reddit.get_trophies`, `reddit.get_prefs`, `reddit.list_saved`, `reddit.create_multi`, `reddit.copy_multi`, `reddit.unblock_user`, `reddit.list_feed_filters`, `reddit.add_feed_filter`, `reddit.remove_feed_filter` |
| `subscribe` | Subscribe to subreddits | `reddit.subscribe`, `reddit.add_friend`, `reddit.remove_friend`, `reddit.create_multi`, `reddit.update_multi`, `reddit.delete_multi`, `reddit.add_multi_subreddit`, `reddit.remove_multi_subreddit`, `reddit.copy_multi`, `reddit.set_quarantine_optin`, `reddit.follow_post`, `reddit.add_feed_filter`, `reddit.remove_feed_filter`, `reddit.follow_collection` |
| `edit` | Edit and delete your own posts and comments | `reddit.edit`, `reddit.delete`, `reddit.set_send_replies`, `reddit.delete_live_update`, `reddit.strike_live_update` |
| `report` | Hide and report posts and comments | `reddit.hide`, `reddit.report`, `reddit.report_user`, `reddit.report_live_thread` |
| `account` | Block users and change your preferences | `reddit.block_user`, `reddit.set_prefs` |
| `modposts` | Change post labels and moderate posts | `reddit.set_nsfw`, `reddit.set_spoiler`, `reddit.approve`, `reddit.remove`, `reddit.set_ignore_reports`, `reddit.set_locked`, `reddit.distinguish`, `reddit.set_contest_mode`, `reddit.set_sticky`, `reddit.set_suggested_sort`, `reddit.show_comment`, `reddit.set_crowd_control_level`, `reddit.add_removal_reason`, `reddit.send_removal_message`, `reddit.set_reports_snoozed`, `reddit.create_collection`, `reddit.update_collection`, `reddit.delete_collection`, `reddit.add_collection_post`, `reddit.remove_collection_post`, `reddit.reorder_collection` |
| `flair` | Choose flair on your posts and profile | `reddit.list_link_flair`, `reddit.list_user_flair`, `reddit.select_flair`, `reddit.set_flair_enabled`, `reddit.get_flair_choices`, `reddit.update_flair_template` |
| `wikiread` | Read subreddit wiki pages | `reddit.list_wiki_pages`, `reddit.read_wiki_page`, `reddit.list_wiki_revisions`, `reddit.list_wiki_discussions` |
| `wikiedit` | Edit subreddit wiki pages | `reddit.edit_wiki_page` |
| `modlog` | Read the moderation log of subreddits you moderate | `reddit.list_mod_log` |
| `modcontributors` | Ban, mute, and approve users in subreddits you moderate | `reddit.ban_user`, `reddit.unban_user`, `reddit.mute_user`, `reddit.unmute_user`, `reddit.add_contributor`, `reddit.remove_contributor`, `reddit.ban_wiki_user`, `reddit.unban_wiki_user`, `reddit.add_wiki_contributor`, `reddit.remove_wiki_contributor`, `reddit.mute_message_author` |
| `modothers` | Invite and remove other moderators | `reddit.invite_moderator`, `reddit.revoke_moderator_invite`, `reddit.remove_moderator`, `reddit.set_moderator_permissions`, `reddit.list_moderator_invites` |
| `modself` | Accept mod invites and step down as moderator | `reddit.accept_moderator_invite`, `reddit.leave_moderator`, `reddit.leave_contributor` |
| `modconfig` | Manage settings, rules, and styles of subreddits you moderate | `reddit.get_subreddit_settings`, `reddit.update_subreddit_settings`, `reddit.add_subreddit_rule`, `reddit.update_subreddit_rule`, `reddit.remove_subreddit_rule`, `reddit.reorder_subreddit_rules`, `reddit.list_removal_reasons`, `reddit.create_removal_reason`, `reddit.update_removal_reason`, `reddit.delete_removal_reason`, `reddit.get_traffic`, `reddit.get_stylesheet`, `reddit.update_stylesheet`, `reddit.delete_subreddit_image` |
| `modflair` | Manage flair in subreddits you moderate | `reddit.list_flair_assignments`, `reddit.assign_flair`, `reddit.unassign_flair`, `reddit.bulk_assign_flair`, `reddit.create_flair_template`, `reddit.update_flair_template`, `reddit.delete_flair_template`, `reddit.clear_flair_templates`, `reddit.reorder_flair_templates`, `reddit.configure_flair` |
| `modwiki` | Moderate wiki pages and editors in subreddits you moderate | `reddit.hide_wiki_revision`, `reddit.revert_wiki_page`, `reddit.get_wiki_page_settings`, `reddit.update_wiki_page_settings`, `reddit.add_wiki_editor`, `reddit.remove_wiki_editor`, `reddit.ban_wiki_user`, `reddit.unban_wiki_user`, `reddit.add_wiki_contributor`, `reddit.remove_wiki_contributor` |
| `modmail` | Read and answer modmail for subreddits you moderate | `reddit.list_modmail`, `reddit.get_modmail`, `reddit.create_modmail`, `reddit.reply_modmail`, `reddit.archive_modmail`, `reddit.highlight_modmail`, `reddit.mute_modmail_user`, `reddit.unmute_modmail_user`, `reddit.temp_ban_modmail_user`, `reddit.unban_modmail_user`, `reddit.approve_modmail_user`, `reddit.mark_modmail_read`, `reddit.bulk_read_modmail`, `reddit.get_modmail_unread_count`, `reddit.list_modmail_subreddits`, `reddit.get_modmail_user` |
| `modnote` | Read and write moderator notes about users | `reddit.list_mod_notes`, `reddit.create_mod_note`, `reddit.delete_mod_note`, `reddit.list_recent_mod_notes` |
| `announcements` | Read and dismiss Reddit announcements | `reddit.list_announcements`, `reddit.mark_announcements_read`, `reddit.hide_announcements` |
| `structuredstyles` | Manage widgets and emoji in subreddits you moderate | `reddit.delete_emoji`, `reddit.update_emoji`, `reddit.set_emoji_size`, `reddit.list_widgets`, `reddit.create_text_widget`, `reddit.create_community_list_widget`, `reddit.create_post_flair_widget`, `reddit.create_calendar_widget`, `reddit.create_button_widget`, `reddit.create_menu_widget`, `reddit.update_widget`, `reddit.delete_widget`, `reddit.reorder_widgets` |
| `livemanage` | Manage live threads you contribute to | `reddit.update_live_thread`, `reddit.close_live_thread`, `reddit.invite_live_contributor`, `reddit.accept_live_invite`, `reddit.leave_live_thread`, `reddit.remove_live_contributor`, `reddit.set_live_contributor_permissions`, `reddit.set_live_discussion_hidden` |

Reddit OAuth scopes are space-delimited (default).

## Verify method

**Probe:** `reddit.get_me` (`GET https://oauth.reddit.com/api/v1/me`). One read-only call with no params that returns username and account flags. No other capability is tried if it fails. Needs the `identity` scope, which is defaulted on in the provider config.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify; Reddit access tokens last 1h, and refresh requires the integration to have been created with `duration=permanent`.

**Required headers:** descriptive `User-Agent` (e.g. `constellation/<version> by /u/<ops-account>`). Default Go/Python UAs return 429 or 403 — the adapter sets this on every call including verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 with the User-Agent header set correctly → `INVALID_TOKEN` (scope downgrade or user-revoked grant).
- 429 → `RATE_LIMITED` (transient; Reddit surfaces `X-Ratelimit-Reset`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **OAuth domain split:** authorization happens on `www.reddit.com`; all subsequent calls go to `oauth.reddit.com`. The base host is *not* the same.
- **Refresh tokens require `duration=permanent`** on the authorize URL. Without it, the access token is one-shot and lasts 1 hour. Encoded above in `AdditionalAuthParams`.
- **User-Agent required.** Reddit returns 429 or 403 to default UAs (`Go-http-client/1.1`, `python-requests`). Set something descriptive on every call: `constellation/<version> by /u/<ops-account>`.
- **Rate limits:** 100 requests / minute / OAuth client, reported via `X-Ratelimit-Used / Remaining / Reset` headers. Per-user, not per-IP.
- **Pagination:** `after`/`before` cursor on every listing. Stop when `after` is null.
- **Fullnames:** Reddit identifies objects by `<kind>_<base36>` — `t1_` comment, `t3_` link/post, `t4_` message, `t5_` subreddit, `t2_` account. Vote/save/comment APIs take fullnames; comment fetch takes the bare base-36 id. Don't conflate them.
- **NSFW gating:** the `over18` field on accounts and subreddits affects search and feed filtering; surface it in returns.
- **Moderation needs the user to be a moderator.** Mod capabilities use the `modposts`, `modlog`, `modcontributors`, `modothers`, `modself`, `modconfig`, `modflair`, `modwiki`, `modmail`, `modnote`, and `structuredstyles` scopes. Reddit returns 403 when the user does not moderate the subreddit or lacks the matching mod permission.
- **Read-modify-write updates.** `update_subreddit_settings`, `update_subreddit_rule`, `update_flair_template`, `update_wiki_page_settings`, `update_emoji`, `update_widget`, and `update_live_thread` read the current values first because Reddit resets fields that are left out of the write.
- **Not covered:** media and image uploads (post galleries, emoji, widget images, subreddit images) use Reddit's S3 upload lease flow, which the JSON contract cannot carry. Image and custom widgets need those uploads, so only text, community list, post flair, calendar, button, and menu widgets can be created. Live thread websocket URLs are dropped because they are a streaming channel. Poll posts, drafts, and structured styles are undocumented internal endpoints. Awards and captcha endpoints are retired.
- **Path segments are validated.** Subreddit names, usernames, wiki page names, and multireddit paths are checked against Reddit's allowed characters before they are put in a URL.
- **Comment trees can include `more` placeholders.** The adapter should expose them as-is rather than auto-resolving; resolution costs a separate `/api/morechildren` call.

