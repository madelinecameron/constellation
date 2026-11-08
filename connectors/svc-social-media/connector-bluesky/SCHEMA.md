# Bluesky connector — return shapes

All capabilities return plain JSON dicts. Pagination is cursor-based via
`cursor`; pass it back as the `cursor` parameter on the next call. `cursor:
null` (or absent) means no more pages.

## Auth

- AT Protocol session JWTs minted from a long-lived **app password**
  (`identifier` + `app_password` credentials, optional `pds_host`).
- The adapter calls `com.atproto.server.createSession` on first use and
  caches `accessJwt` / `refreshJwt` keyed by `(pds_host, identifier,
  app_password)` per-process. On a 401 it transparently calls
  `com.atproto.server.refreshSession`; if the refresh JWT itself fails it
  re-runs `createSession`. If `createSession` returns 401 the adapter
  surfaces `INVALID_TOKEN` with a "generate a fresh app password" message.
- App passwords are user-supplied and never echoed in responses. Session
  JWTs are never echoed either — they live in process memory only.
- Default `pds_host` is `bsky.social`. Self-hosted PDS hosts pass through the
  SSRF deny-list (loopback / link-local / cloud metadata) before any request.

## Hosts

| Surface | Host |
|---|---|
| Reads / writes (`app.bsky.*`, `com.atproto.repo.*`) | `https://{pds_host}` (default `bsky.social`) |
| DMs (`chat.bsky.*`) | `https://{pds_host}` with `atproto-proxy: did:web:api.bsky.chat#bsky_chat` |

DMs go through the user's PDS, which proxies them to the chat service with a
service-auth token. The app password must be created with DM access enabled.

## Capabilities

| ID | Method | Path | Returns |
|---|---|---|---|
| `bluesky.get_profile` | GET | `/xrpc/app.bsky.actor.getProfile` | profile dict |
| `bluesky.read_timeline` | GET | `/xrpc/app.bsky.feed.getTimeline` | `{feed[], cursor}` |
| `bluesky.read_author_feed` | GET | `/xrpc/app.bsky.feed.getAuthorFeed` | `{feed[], cursor}` |
| `bluesky.get_thread` | GET | `/xrpc/app.bsky.feed.getPostThread` | `{thread}` |
| `bluesky.search_posts` | GET | `/xrpc/app.bsky.feed.searchPosts` | `{posts[], cursor, hitsTotal}` |
| `bluesky.search_actors` | GET | `/xrpc/app.bsky.actor.searchActors` | `{actors[], cursor}` |
| `bluesky.list_follows` | GET | `/xrpc/app.bsky.graph.getFollows` | `{subject, follows[], cursor}` |
| `bluesky.list_followers` | GET | `/xrpc/app.bsky.graph.getFollowers` | `{subject, followers[], cursor}` |
| `bluesky.read_notifications` | GET | `/xrpc/app.bsky.notification.listNotifications` | `{notifications[], cursor, seenAt}` |
| `bluesky.create_post` | POST | `/xrpc/com.atproto.repo.createRecord` | `{uri, cid}` |
| `bluesky.delete_post` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ok, uri}` |
| `bluesky.like` | POST | `/xrpc/com.atproto.repo.createRecord` | `{uri, cid}` (like record) |
| `bluesky.unlike` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ok, like_uri}` |
| `bluesky.repost` | POST | `/xrpc/com.atproto.repo.createRecord` | `{uri, cid}` (repost record) |
| `bluesky.follow` | POST | `/xrpc/com.atproto.repo.createRecord` | `{uri, cid}` (follow record) |
| `bluesky.unfollow` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ok, follow_uri}` |
| `bluesky.upload_blob` | POST | `/xrpc/com.atproto.repo.uploadBlob` | `{blob}` |
| `bluesky.mark_notifications_seen` | POST | `/xrpc/app.bsky.notification.updateSeen` | `{ok}` |
| `bluesky.list_convos` | GET | `chat.bsky.convo.listConvos` | `{convos[], cursor}` |
| `bluesky.read_messages` | GET | `chat.bsky.convo.getMessages` | `{messages[], cursor}` |
| `bluesky.send_message` | POST | `chat.bsky.convo.sendMessage` | `{id, sentAt, text}` |
| `bluesky.get_profiles` | GET | `/xrpc/app.bsky.actor.getProfiles` | `{profiles[]}` |
| `bluesky.get_likes` | GET | `/xrpc/app.bsky.feed.getLikes` | `{likes[], cursor}` |
| `bluesky.get_reposted_by` | GET | `/xrpc/app.bsky.feed.getRepostedBy` | `{repostedBy[], cursor}` |
| `bluesky.get_actor_likes` | GET | `/xrpc/app.bsky.feed.getActorLikes` | `{feed[], cursor}` |
| `bluesky.get_feed` | GET | `/xrpc/app.bsky.feed.getFeed` | `{feed[], cursor}` |
| `bluesky.list_lists` | GET | `/xrpc/app.bsky.graph.getLists` | `{lists[], cursor}` |
| `bluesky.get_list` | GET | `/xrpc/app.bsky.graph.getList` | `{list, items[], cursor}` |
| `bluesky.resolve_handle` | GET | `/xrpc/com.atproto.identity.resolveHandle` | `{did}` |
| `bluesky.mute_actor` | POST | `/xrpc/app.bsky.graph.muteActor` | `{ok}` |
| `bluesky.unmute_actor` | POST | `/xrpc/app.bsky.graph.unmuteActor` | `{ok}` |
| `bluesky.block` | POST | `/xrpc/com.atproto.repo.createRecord` | `{uri, cid}` (block record) |
| `bluesky.unblock` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ok}` |
| `bluesky.search_actors_typeahead` | GET | `/xrpc/app.bsky.actor.searchActorsTypeahead` | `{ actors: [...] }` |
| `bluesky.get_suggested_actors` | GET | `/xrpc/app.bsky.actor.getSuggestions` | `{ actors: [...], cursor }` |
| `bluesky.get_preferences` | GET | `/xrpc/app.bsky.actor.getPreferences` | `{ preferences: [...] }` |
| `bluesky.put_preferences` | POST | `/xrpc/app.bsky.actor.putPreferences` | `{ ok: true }` |
| `bluesky.update_profile` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.get_posts` | GET | `/xrpc/app.bsky.feed.getPosts` | `{ posts: [...] }` |
| `bluesky.get_quotes` | GET | `/xrpc/app.bsky.feed.getQuotes` | `{ posts: [...], cursor }` |
| `bluesky.get_list_feed` | GET | `/xrpc/app.bsky.feed.getListFeed` | `{ feed: [...], cursor }` |
| `bluesky.get_actor_feeds` | GET | `/xrpc/app.bsky.feed.getActorFeeds` | `{ feeds: [...], cursor }` |
| `bluesky.get_feed_generator` | GET | `/xrpc/app.bsky.feed.getFeedGenerator` | `{ view, isOnline, isValid }` |
| `bluesky.get_feed_generators` | GET | `/xrpc/app.bsky.feed.getFeedGenerators` | `{ feeds: [...] }` |
| `bluesky.get_suggested_feeds` | GET | `/xrpc/app.bsky.feed.getSuggestedFeeds` | `{ feeds: [...], cursor }` |
| `bluesky.unrepost` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok: true, repost_uri }` |
| `bluesky.list_bookmarks` | GET | `/xrpc/app.bsky.bookmark.getBookmarks` | `{ bookmarks: [...], cursor }` |
| `bluesky.create_bookmark` | POST | `/xrpc/app.bsky.bookmark.createBookmark` | `{ ok: true, uri }` |
| `bluesky.delete_bookmark` | POST | `/xrpc/app.bsky.bookmark.deleteBookmark` | `{ ok: true, uri }` |
| `bluesky.list_blocks` | GET | `/xrpc/app.bsky.graph.getBlocks` | `{ blocks: [...], cursor }` |
| `bluesky.list_mutes` | GET | `/xrpc/app.bsky.graph.getMutes` | `{ mutes: [...], cursor }` |
| `bluesky.list_known_followers` | GET | `/xrpc/app.bsky.graph.getKnownFollowers` | `{ subject, followers: [...], cursor }` |
| `bluesky.get_relationships` | GET | `/xrpc/app.bsky.graph.getRelationships` | `{ actor, relationships: [...] }` |
| `bluesky.get_suggested_follows` | GET | `/xrpc/app.bsky.graph.getSuggestedFollowsByActor` | `{ suggestions: [...], isFallback }` |
| `bluesky.list_muted_lists` | GET | `/xrpc/app.bsky.graph.getListMutes` | `{ lists: [...], cursor }` |
| `bluesky.list_blocked_lists` | GET | `/xrpc/app.bsky.graph.getListBlocks` | `{ lists: [...], cursor }` |
| `bluesky.list_lists_with_membership` | GET | `/xrpc/app.bsky.graph.getListsWithMembership` | `{ listsWithMembership: [...], cursor }` |
| `bluesky.get_starter_pack` | GET | `/xrpc/app.bsky.graph.getStarterPack` | `{ starterPack }` |
| `bluesky.get_starter_packs` | GET | `/xrpc/app.bsky.graph.getStarterPacks` | `{ starterPacks: [...] }` |
| `bluesky.list_actor_starter_packs` | GET | `/xrpc/app.bsky.graph.getActorStarterPacks` | `{ starterPacks: [...], cursor }` |
| `bluesky.search_starter_packs` | GET | `/xrpc/app.bsky.graph.searchStarterPacks` | `{ starterPacks: [...], cursor }` |
| `bluesky.mute_list` | POST | `/xrpc/app.bsky.graph.muteActorList` | `{ ok: true }` |
| `bluesky.unmute_list` | POST | `/xrpc/app.bsky.graph.unmuteActorList` | `{ ok: true }` |
| `bluesky.mute_thread` | POST | `/xrpc/app.bsky.graph.muteThread` | `{ ok: true }` |
| `bluesky.unmute_thread` | POST | `/xrpc/app.bsky.graph.unmuteThread` | `{ ok: true }` |
| `bluesky.block_list` | POST | `/xrpc/com.atproto.repo.createRecord` | `{ uri, cid }` |
| `bluesky.unblock_list` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok: true, listblock_uri }` |
| `bluesky.create_list` | POST | `/xrpc/com.atproto.repo.createRecord` | `{ uri, cid }` |
| `bluesky.update_list` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.delete_list` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok: true, list }` |
| `bluesky.add_list_member` | POST | `/xrpc/com.atproto.repo.createRecord` | `{ uri, cid }` |
| `bluesky.remove_list_member` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok: true, listitem_uri }` |
| `bluesky.get_unread_notification_count` | GET | `/xrpc/app.bsky.notification.getUnreadCount` | `{ count }` |
| `bluesky.get_notification_preferences` | GET | `/xrpc/app.bsky.notification.getPreferences` | `{ preferences }` |
| `bluesky.put_notification_preferences` | POST | `/xrpc/app.bsky.notification.putPreferencesV2` | `{ preferences }` |
| `bluesky.list_activity_subscriptions` | GET | `/xrpc/app.bsky.notification.listActivitySubscriptions` | `{ subscriptions: [...], cursor }` |
| `bluesky.put_activity_subscription` | POST | `/xrpc/app.bsky.notification.putActivitySubscription` | `{ subject, activitySubscription }` |
| `bluesky.get_labeler_services` | GET | `/xrpc/app.bsky.labeler.getServices` | `{ views: [...] }` |
| `bluesky.query_labels` | GET | `/xrpc/com.atproto.label.queryLabels` | `{ labels: [...], cursor }` |
| `bluesky.create_report` | POST | `/xrpc/com.atproto.moderation.createReport` | `{ id, reasonType, subject, createdAt }` |
| `bluesky.get_record` | GET | `/xrpc/com.atproto.repo.getRecord` | `{ uri, cid, value }` |
| `bluesky.list_records` | GET | `/xrpc/com.atproto.repo.listRecords` | `{ records: [...], cursor }` |
| `bluesky.describe_repo` | GET | `/xrpc/com.atproto.repo.describeRepo` | `{ did, handle, handleIsCorrect, collections, didDoc }` |
| `bluesky.get_session` | GET | `/xrpc/com.atproto.server.getSession` | `{ did, handle, email, emailConfirmed, active, ... }` |
| `bluesky.describe_server` | GET | `/xrpc/com.atproto.server.describeServer` | `{ did, availableUserDomains, links, ... }` |
| `bluesky.resolve_did` | GET | `/xrpc/com.atproto.identity.resolveDid` | `{ didDoc }` |
| `bluesky.resolve_identity` | GET | `/xrpc/com.atproto.identity.resolveIdentity` | `{ did, handle, didDoc }` |
| `bluesky.get_convo` | GET | `chat.bsky.convo.getConvo` | `{ convo }` |
| `bluesky.get_convo_for_members` | GET | `chat.bsky.convo.getConvoForMembers` | `{ convo }` |
| `bluesky.get_convo_availability` | GET | `chat.bsky.convo.getConvoAvailability` | `{ canChat, convo }` |
| `bluesky.list_convo_requests` | GET | `chat.bsky.convo.listConvoRequests` | `{ requests: [...], cursor }` |
| `bluesky.get_chat_unread_counts` | GET | `chat.bsky.convo.getUnreadCounts` | `{ unreadAcceptedConvos, unreadRequestConvos }` |
| `bluesky.get_chat_log` | GET | `chat.bsky.convo.getLog` | `{ logs: [...], cursor }` |
| `bluesky.send_message_batch` | POST | `chat.bsky.convo.sendMessageBatch` | `{ items: [...] }` |
| `bluesky.delete_message_for_self` | POST | `chat.bsky.convo.deleteMessageForSelf` | `{ id, ok: true }` |
| `bluesky.add_reaction` | POST | `chat.bsky.convo.addReaction` | `{ message }` |
| `bluesky.remove_reaction` | POST | `chat.bsky.convo.removeReaction` | `{ message }` |
| `bluesky.mark_convo_read` | POST | `chat.bsky.convo.updateRead` | `{ convo }` |
| `bluesky.mark_all_convos_read` | POST | `chat.bsky.convo.updateAllRead` | `{ updatedCount }` |
| `bluesky.accept_convo` | POST | `chat.bsky.convo.acceptConvo` | `{ ok: true, rev }` |
| `bluesky.mute_convo` | POST | `chat.bsky.convo.muteConvo` | `{ convo }` |
| `bluesky.unmute_convo` | POST | `chat.bsky.convo.unmuteConvo` | `{ convo }` |
| `bluesky.leave_convo` | POST | `chat.bsky.convo.leaveConvo` | `{ convoId, rev }` |
| `bluesky.set_threadgate` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.delete_threadgate` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok: true, post_uri }` |
| `bluesky.set_postgate` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.delete_postgate` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok: true, post_uri }` |
| `bluesky.set_status` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.clear_status` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok }` |
| `bluesky.set_content_visibility` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.create_profile_link` | POST | `/xrpc/com.atproto.repo.createRecord` | `{ uri, cid }` |
| `bluesky.delete_profile_link` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok, link_uri }` |
| `bluesky.send_interactions` | POST | `/xrpc/app.bsky.feed.sendInteractions` | `{ ok, sent }` |
| `bluesky.search_posts_v2` | GET | `/xrpc/app.bsky.feed.searchPostsV2` | `{ posts, cursor, hitsTotal, detectedQueryLanguages }` |
| `bluesky.list_drafts` | GET | `/xrpc/app.bsky.draft.getDrafts` | `{ drafts, cursor }` |
| `bluesky.create_draft` | POST | `/xrpc/app.bsky.draft.createDraft` | `{ id }` |
| `bluesky.update_draft` | POST | `/xrpc/app.bsky.draft.updateDraft` | `{ ok, id }` |
| `bluesky.delete_draft` | POST | `/xrpc/app.bsky.draft.deleteDraft` | `{ ok, id }` |
| `bluesky.create_starter_pack` | POST | `/xrpc/com.atproto.repo.createRecord` | `{ uri, cid }` |
| `bluesky.update_starter_pack` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.delete_starter_pack` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok, starter_pack }` |
| `bluesky.list_starter_packs_with_membership` | GET | `/xrpc/app.bsky.graph.getStarterPacksWithMembership` | `{ starterPacksWithMembership, cursor }` |
| `bluesky.search_starter_packs_v2` | GET | `/xrpc/app.bsky.graph.searchStarterPacksV2` | `{ starterPacks, cursor, hitsTotal }` |
| `bluesky.opt_out_of_list` | POST | `/xrpc/com.atproto.repo.createRecord` | `{ uri, cid }` |
| `bluesky.undo_list_opt_out` | POST | `/xrpc/com.atproto.repo.deleteRecord` | `{ ok, optout_uri }` |
| `bluesky.set_activity_subscription_policy` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.list_convo_members` | GET | `chat.bsky.convo.getConvoMembers` | `{ members, cursor }` |
| `bluesky.lock_convo` | POST | `chat.bsky.convo.lockConvo` | `{ convo }` |
| `bluesky.unlock_convo` | POST | `chat.bsky.convo.unlockConvo` | `{ convo }` |
| `bluesky.get_chat_status` | GET | `chat.bsky.actor.getStatus` | `{ chatDisabled, canCreateGroups, groupMemberLimit }` |
| `bluesky.set_chat_declaration` | POST | `/xrpc/com.atproto.repo.putRecord` | `{ uri, cid }` |
| `bluesky.get_chat_notification_preferences` | GET | `chat.bsky.notification.getPreferences` | `{ preferences }` |
| `bluesky.put_chat_notification_preferences` | POST | `chat.bsky.notification.putPreferences` | `{ preferences }` |
| `bluesky.create_group_chat` | POST | `chat.bsky.group.createGroup` | `{ convo }` |
| `bluesky.edit_group_chat` | POST | `chat.bsky.group.editGroup` | `{ convo }` |
| `bluesky.add_group_members` | POST | `chat.bsky.group.addMembers` | `{ convo, addedMembers }` |
| `bluesky.remove_group_members` | POST | `chat.bsky.group.removeMembers` | `{ convo }` |
| `bluesky.create_group_join_link` | POST | `chat.bsky.group.createJoinLink` | `{ joinLink }` |
| `bluesky.edit_group_join_link` | POST | `chat.bsky.group.editJoinLink` | `{ joinLink }` |
| `bluesky.enable_group_join_link` | POST | `chat.bsky.group.enableJoinLink` | `{ joinLink }` |
| `bluesky.disable_group_join_link` | POST | `chat.bsky.group.disableJoinLink` | `{ joinLink }` |
| `bluesky.get_join_link_previews` | GET | `chat.bsky.group.getJoinLinkPreviews` | `{ joinLinkPreviews }` |
| `bluesky.list_join_requests` | GET | `chat.bsky.group.listJoinRequests` | `{ requests, cursor }` |
| `bluesky.approve_join_request` | POST | `chat.bsky.group.approveJoinRequest` | `{ convo }` |
| `bluesky.reject_join_request` | POST | `chat.bsky.group.rejectJoinRequest` | `{ ok, convoId, member }` |
| `bluesky.request_join_group` | POST | `chat.bsky.group.requestJoin` | `{ status, convo }` |
| `bluesky.withdraw_join_request` | POST | `chat.bsky.group.withdrawJoinRequest` | `{ ok, convoId }` |
| `bluesky.mark_join_requests_read` | POST | `chat.bsky.group.updateJoinRequestsRead` | `{ ok, convoId }` |
| `bluesky.list_mutual_groups` | GET | `chat.bsky.group.listMutualGroups` | `{ convos, cursor }` |
| `bluesky.list_missing_blobs` | GET | `/xrpc/com.atproto.repo.listMissingBlobs` | `{ blobs, cursor }` |
| `bluesky.list_blobs` | GET | `/xrpc/com.atproto.sync.listBlobs` | `{ cids, cursor }` |
| `bluesky.get_latest_commit` | GET | `/xrpc/com.atproto.sync.getLatestCommit` | `{ cid, rev }` |
| `bluesky.get_repo_status` | GET | `/xrpc/com.atproto.sync.getRepoStatus` | `{ did, active, status, rev }` |
| `bluesky.check_account_status` | GET | `/xrpc/com.atproto.server.checkAccountStatus` | `{ activated, validDid, repoCommit, repoRev, repoBlocks, indexedRecords, privateStateValues, expectedBlobs, importedBlobs }` |
| `bluesky.refresh_identity` | POST | `/xrpc/com.atproto.identity.refreshIdentity` | `{ did, handle, didDoc }` |

## AT URIs vs CIDs

Every AT Proto record has:

- **URI** — mutable address: `at://<did>/<collection>/<rkey>` (e.g.
  `at://did:plc:abc.../app.bsky.feed.post/3kxyz`).
- **CID** — immutable content-hash of the record body.

`bluesky.like` and `bluesky.repost` MUST send **both**; the URI alone isn't
enough because the lexicon validates the like target via its CID. We surface
the URI + CID for created records in every write response so callers can
reuse them.

## Reply chains

`bluesky.create_post` with `reply_to_uri` resolves both `parent` and `root`
refs server-side:

1. Call `getPostThread` on the parent with `parentHeight=1000`.
2. Walk `thread.parent.post` upward until we hit a `notFoundPost` /
   `blockedPost` placeholder or the chain terminates.
3. The deepest reachable post becomes the `root` ref. If the chain is
   truncated immediately, the parent IS the root (top-level reply).

## Facets

`bluesky.create_post` parses URLs (`https?://...`) and tags (`#word`) from
`text` into AT Proto facet objects with **UTF-8 byte offsets**. Mentions
(`@handle`) are **not** auto-parsed because each one needs a DID lookup;
callers wanting mention facets must pre-compute and pass `facets`.

Caller-supplied `facets` always wins over auto-parsing.

## Confirmation on destructive ops

Every capability that creates, changes, or deletes data (posts, likes,
follows, lists, preferences, reports, DMs, read markers) is declared with
`"destructive": true`. The shared servicer prefixes its description with a
confirm-with-user marker; there is no `confirm` parameter.

Deletes of repo records (`delete_post`, `unlike`, `unrepost`, `unfollow`,
`unblock`, `unblock_list`, `delete_list`, `remove_list_member`) only accept
AT URIs in the signed-in user's own repo, and the new ones also check the
URI's collection matches the record type.

## Object shapes

### Profile (`bluesky.get_profile`)

```json
{
  "did": "did:plc:abcdef...",
  "handle": "alice.bsky.social",
  "displayName": "Alice",
  "description": "bio text",
  "followsCount": 100,
  "followersCount": 200,
  "postsCount": 50,
  "avatar": "https://cdn.bsky.app/img/..."
}
```

### Feed entry (`feed[]`)

Items pass through as the lexicon shape from `app.bsky.feed.defs#feedViewPost`:

```json
{
  "post": { "uri": "...", "cid": "...", "author": {...}, "record": {...}, "indexedAt": "..." },
  "reply": { "root": {...}, "parent": {...} },
  "reason": { "$type": "app.bsky.feed.defs#reasonRepost", ... }
}
```

We don't reshape these — agents already understand AT Proto lexicon and
re-flattening would lose embed type info.

### Notification

```json
{
  "uri": "at://...",
  "cid": "...",
  "author": { "did": "...", "handle": "...", "displayName": "..." },
  "reason": "like|repost|follow|mention|reply|quote",
  "reasonSubject": "at://...",
  "record": { ... },
  "isRead": false,
  "indexedAt": "2026-05-29T12:00:00.000Z"
}
```

### Convo / Message

```json
{
  "id": "convoid",
  "members": [{ "did": "...", "handle": "..." }],
  "lastMessage": { "id": "msgid", "text": "hi", "sentAt": "..." },
  "unreadCount": 1
}
```

## Errors

| Status | Mapped code |
|---|---|
| 401 / 403 | `INVALID_TOKEN` (one transparent refresh attempt first) |
| 404 | `NOT_FOUND` |
| 429 | `RATE_LIMITED` (retried with backoff) |
| 4xx (other) | `BAD_REQUEST` |
| 5xx / network | `UPSTREAM_ERROR` (retried with backoff) |

DM endpoints returning 403 with `chat.bsky.convo` typically mean the
app password was not generated with "chat enabled" — surfaces as
`INVALID_TOKEN`. The Connect UI should warn about this when the operator
opts into the `bluesky:dm` scope.

## Response scrubbing

No capability echoes credential material:

- `accessJwt` / `refreshJwt` never appear in returned bodies (they're held
  in the adapter's session cache).
- `app_password` is never reflected back.
- `get_profile`, `read_timeline`, etc. return only AT Proto lexicon
  resource fields (handles, DIDs, post records). DIDs and handles are
  public identifiers, not credentials.

`bluesky.get_session` passes the `com.atproto.server.getSession` body
through `scrub.drop(["accessJwt", "refreshJwt"])` in case a PDS echoes
session tokens. App-password management endpoints are not exposed.

## Rate limits

Per AT Proto docs: ~3000 writes/hour and ~5000 reads / 5 min per session,
plus PDS-level points (search/queue are heavier). 429 responses include
`RateLimit-Remaining` / `RateLimit-Reset`; the shared `HTTPClient` retries
with backoff before surfacing.
