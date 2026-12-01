# Buffer Connector Spec

**Provider ID:** `buffer`
**Category:** `CategoryMarketing`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** U=5 A=5 S=5 (M=15) — scheduled posts state + write across networks
**Status:** Spec draft — 2026-05-29

## Summary
Schedule, publish, and read posts across the user's connected social channels (X/Twitter, LinkedIn, Facebook, Instagram, TikTok, Threads, Bluesky, Mastodon, Pinterest, YouTube Shorts) through Buffer's unified API. The agent gets one write surface for all the user's social presence.

## Provider config

```go
"buffer": {
    ID:              "buffer",
    DisplayName:     "Buffer",
    Description:     "Schedule, publish, and read posts across your connected social channels via Buffer",
    Category:        CategoryMarketing,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://auth.buffer.com/auth",
    TokenURL:        "https://auth.buffer.com/token",
    ClientIDEnv:     "BUFFER_CLIENT_ID",
    ClientSecretEnv: "BUFFER_CLIENT_SECRET",
},
```

The platform's `providers.go` entry must match this block before the GraphQL connector ships. It still points at `authenticate.buffer.com/oauth2/*` and sends no PKCE. The connector no longer refreshes tokens itself, so the platform's token URL is the only one in use, and it must be `auth.buffer.com/token`.

## Rollout: scope change for existing integrations

Earlier versions declared a virtual `buffer:full` scope on every capability. Capabilities now require real Buffer scopes, and the backend checks `required_scopes` against the integration's stored scopes for OAuth integrations. Integrations connected before this change only hold `buffer:full`, so every call, including the `get_account` verify probe, is refused with `ErrMissingScope` until the user reconnects. Before release, either mark existing Buffer integrations as needing reconnect, or migrate their stored scopes to the scopes their grant actually carries. Grants that reference the `buffer:full` scope option need the same update.

## Auth setup (operator notes)

1. Register an app client at https://publish.buffer.com/settings/api (App Clients tab).
2. Set redirect URI to `https://<constellation-host>/v1/integrations/buffer/connect/callback`.
3. Populate `BUFFER_CLIENT_ID` and `BUFFER_CLIENT_SECRET`.
4. Buffer's public API is a single GraphQL endpoint, `POST https://api.buffer.com`. It replaced the legacy REST API at `api.bufferapp.com/1`.
5. OAuth uses the Authorization Code flow with PKCE (S256). PKCE is required for every Buffer OAuth client.
6. Buffer's scopes are `account:read account:write posts:read posts:write ideas:read ideas:write snippets:read snippets:write offline_access`. The connector's `scope_options` always request `offline_access`; `account:write` is off by default because no Buffer operation uses it yet.
7. Access tokens last one hour. Refresh tokens only arrive with `offline_access`, and they are single use: every refresh returns a new one, and reusing an old one revokes the grant.
8. Post metrics need the `insightsRead` scope, which app clients cannot request. Metrics only work with personal API keys.

## Capabilities

Every capability sends `POST https://api.buffer.com` with one typed GraphQL query or mutation. `capabilities.py` holds the canonical parameter schemas. Mutation errors come back as typed payloads with HTTP 200; the adapter turns them into `BAD_REQUEST` with Buffer's message. Top-level `errors` map by `extensions.code`: `UNAUTHENTICATED`/`UNAUTHORIZED` to `INVALID_TOKEN`, `FORBIDDEN` (valid token, no permission on the resource) to `BAD_REQUEST`, `NOT_FOUND` to `NOT_FOUND`, `RATE_LIMIT_EXCEEDED` to `RATE_LIMITED`. The `tag` query answers `UNAUTHORIZED` for a tag in an organization the caller cannot read, so `get_tag` and the tag reads in `create_idea` map it to `NOT_FOUND`. List capabilities return `{<items>, cursor}` where `cursor` is set only when another page exists.

| Capability | Operation | Scope | Destructive |
|---|---|---|---|
| `buffer.get_account` | `query account` | `account:read` | no |
| `buffer.list_organizations` | `query account { organizations }` | `account:read` | no |
| `buffer.list_channels` | `query channels` | `account:read` | no |
| `buffer.get_channel` | `query channel` | `account:read` | no |
| `buffer.get_posting_schedule` | `query channel { postingSchedule }` | `account:read` | no |
| `buffer.update_posting_schedule` | none: Buffer has no schedule mutation | `account:write` | yes |
| `buffer.get_configuration` | `query configuration` | `account:read` | no |
| `buffer.list_posts` | `query posts` | `posts:read` | no |
| `buffer.list_post_analytics` | `query posts` (sent, with `metrics`) | `posts:read` | no |
| `buffer.get_post` | `query post` | `posts:read` | no |
| `buffer.get_daily_posting_limits` | `query dailyPostingLimits` | `posts:read` | no |
| `buffer.create_post` | `mutation createPost`, once per channel | `posts:write` | yes |
| `buffer.update_post` | `mutation editPost` | `posts:write` | yes |
| `buffer.share_now` | `mutation editPost` (`mode: shareNow`) | `posts:write` | yes |
| `buffer.request_approval` | `mutation editPost` (`approvalChange: request`) | `posts:write` | yes |
| `buffer.revert_approval_request` | `mutation editPost` (`approvalChange: revert`) | `posts:write` | yes |
| `buffer.approve_post` | none: Buffer has no approve mutation | `posts:write` | yes |
| `buffer.delete_post` | `mutation deletePost` | `posts:write` | yes |
| `buffer.move_to_top` | `mutation movePostInQueue` (`position: top`) | `posts:write` | yes |
| `buffer.move_to_bottom` | `mutation movePostInQueue` (`position: bottom`) | `posts:write` | yes |
| `buffer.list_tags` | `query tagsV2` | `posts:read` | no |
| `buffer.list_ideas` | `query ideas` | `ideas:read` | no |
| `buffer.create_idea` | `mutation createIdea` | `ideas:write` | yes |
| `buffer.get_instagram_audio` | `query instagramAudio` | `posts:read` | no |
| `buffer.list_instagram_audio_catalog` | `query instagramAudioCatalog` | `posts:read` | no |
| `buffer.search_instagram_audio_catalog` | `query searchInstagramAudioCatalog` | `posts:read` | no |
| `buffer.search_instagram_audio` | `query searchInstagramAudio` | `posts:read` | no |
| `buffer.list_trending_instagram_audio` | `query trendingInstagramAudio` | `posts:read` | no |
| `buffer.list_idea_groups` | `query ideaGroups` | `ideas:read` | no |
| `buffer.get_tag` | `query tag` | `posts:read` | no |
| `buffer.create_tag` | `mutation createTag` | `posts:write` | yes |
| `buffer.update_tag` | `mutation updateTag` | `posts:write` | yes |
| `buffer.delete_tag` | `mutation deleteTag` | `posts:write` | yes |
| `buffer.list_snippets` | `query snippets` | `snippets:read` | no |
| `buffer.create_snippet` | `mutation createSnippet` | `snippets:write` | yes |
| `buffer.update_snippet` | `mutation updateSnippet` | `snippets:write` | yes |
| `buffer.delete_snippet` | `mutation deleteSnippet` | `snippets:write` | yes |
| `buffer.get_content_item` | `query contentItem` | `posts:read` | no |
| `buffer.list_content_items` | `query contentItems` | `posts:read` | no |
| `buffer.create_content_item` | `mutation createContentItem` | `posts:write` | yes |
| `buffer.create_content_item_draft` | `mutation createContentItemDraft` | `posts:write` | yes |
| `buffer.update_content_item` | `mutation updateContentItem` | `posts:write` | yes |
| `buffer.update_content_item_draft` | `mutation updateContentItemDraft` | `posts:write` | yes |
| `buffer.promote_content_item_draft` | `mutation promoteContentItemDraftToPosts` | `posts:write` | yes |
| `buffer.add_post_to_content_item` | `mutation addPostToContentItem` | `posts:write` | yes |
| `buffer.remove_post_from_content_item` | `mutation removePostFromContentItem` | `posts:write` | yes |
| `buffer.delete_content_item` | `mutation deleteContentItem` | `posts:write` | yes |
| `buffer.get_post_template` | `query postTemplate` | `posts:read` | no |
| `buffer.list_post_templates` | `query postTemplates` | `posts:read` | no |
| `buffer.create_post_template` | `mutation createPostTemplate` | `posts:write` | yes |
| `buffer.update_post_template` | `mutation updatePostTemplate` | `posts:write` | yes |
| `buffer.delete_post_template` | `mutation deletePostTemplate` | `posts:write` | yes |

Notes:
- `create_post` sends one `createPost` per channel; Buffer has no multi-channel mutation. If a later channel fails, the error names the posts already created so the caller does not retry them. Per-network overrides (`facebook_text`, `linkedin_text`, `instagram_text`, `tiktok_text`), `link` and `twitter_thread` need each channel's service, so the adapter first reads `channel { service }` for every channel.
- `link` becomes `metadata.<service>.linkAttachment` on Bluesky, Facebook, LinkedIn, Substack and Threads when the post has no media. Facebook also gets `type: post`, which Buffer requires. Elsewhere, or when the post has media, the link is appended to the text. `update_post` reads the post's current assets first, because Buffer rejects a link card on a post that keeps its media. `shorten_links` is ignored: link shortening is a channel setting in Buffer.
- `media[*]` maps to `AssetInput`. `type` is `image` or `video`, inferred from the file extension when omitted. Video thumbnails are chosen by the network, so `thumbnail_url` is ignored.
- `list_posts` and `list_post_analytics` need the channel's organization. Pass `organization_id` to skip the extra `channel` lookup. `list_channels` and `list_ideas` default to the first organization on the account.
- `list_post_analytics` selects `metrics` and `metricsUpdatedAt`. Metrics need Buffer's `insightsRead` permission, which OAuth app clients cannot request, so `metrics` is null on OAuth tokens while the posts still come back.
- `create_idea` takes tag IDs; Buffer's `createIdea` wants `{id, name, color}`, so the adapter reads each tag first.
- `approve_post` and `update_posting_schedule` stay declared because grants reference them, but Buffer's API has no matching operation. They return `BAD_REQUEST` without calling Buffer.
- Instagram audio queries need an Instagram channel connected through Facebook Login. Instagram Login channels get `ChannelRefreshRequired`, returned as `BAD_REQUEST` with Buffer's message.
- Content items group one post per channel. `create_content_item` and `promote_content_item_draft` are all or nothing: if one post fails validation, none are created. Each entry in `posts` takes `channel_id`, `text`, `mode` (`addToQueue`, `shareNext`, `shareNow`, `customScheduled`), `scheduling_type`, `due_at`, `save_to_draft`, `needs_approval`, `tag_ids` and `assets`.
- `assets` items are `{type: image|video|document, url, alt_text?, title?, thumbnail_url?}`. Documents need `title` and `thumbnail_url`. Buffer downloads from the URL; no binary upload.
- `create_content_item_draft` sends a `correlationId`. The adapter generates a UUID when the caller gives none, so a retried request returns the same draft.
- Tag, snippet, content item and template operations are marked experimental or preview by Buffer and can change without a deprecation period.
- Buffer does not document the scope for post templates. They are mapped to `posts:read` and `posts:write`.

## Scope options (OAuth only)

Each Buffer OAuth scope has one `scope_options` entry listing every capability that declares it. Read scopes and `offline_access` are on by default. `offline_access` lists every capability: without it Buffer issues no refresh token and the integration stops working when the access token expires after an hour.

| Scope | Label | Enables |
|---|---|---|
| `offline_access` | Stay connected (refresh tokens) | every capability |
| `account:read` | View account information, organizations and channels | account, organizations, channels, posting schedule, configuration |
| `account:write` | Update account and channel settings | `update_posting_schedule` (no Buffer operation yet) |
| `posts:read` | View posts, the queue, tags, content items and templates | post, tag, content item, template, posting limit and Instagram audio reads |
| `posts:write` | Create and manage posts, tags, content items and templates | post, queue, approval, tag, content item and template writes |
| `ideas:read` | View ideas | `list_ideas`, `list_idea_groups` |
| `ideas:write` | Create and manage ideas | `create_idea` |
| `snippets:read` | View hashtag snippets | `list_snippets` |
| `snippets:write` | Create and manage hashtag snippets | snippet write capabilities |

Buffer does not document scopes for channels, tags, templates or Instagram audio; they are mapped to the closest documented scope above.

## Verify method

**Probe:** `buffer.get_account` (`query account` on `POST https://api.buffer.com`). One request, no fallback. It takes no parameters and returns the OAuth user with organizations.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. The connector never refreshes. Buffer refresh tokens are single use and reusing one revokes the grant, so only the platform's `FlowGenericOAuth2` path refreshes, and it stores the rotated token.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403, or GraphQL `UNAUTHENTICATED` / `UNAUTHORIZED` → `INVALID_TOKEN`: mark the integration "needs reconnect". GraphQL `FORBIDDEN` → `BAD_REQUEST`.
- 429 or GraphQL `RATE_LIMIT_EXCEEDED` → `RATE_LIMITED` (transient; Buffer sends `Retry-After` and `RateLimit` headers).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Two API generations.** The legacy REST v1 at `api.bufferapp.com` is deprecated and closed to new apps. Use the GraphQL endpoint `https://api.buffer.com` only.
- **Fan-out semantics.** `create_post` with multiple `channel_ids` creates one post *per channel* — the response array has one entry per channel, each with its own `id`. Editing/deleting requires per-channel `post_id`. Surface this — agents often expect a single ID.
- **Per-network text overrides.** `text` is the base; `facebook_text`, `linkedin_text`, `instagram_text` and `tiktok_text` override it on channels of that service.
- **X/Twitter threads.** `twitter_thread` becomes `metadata.twitter.thread` on X/Twitter channels, with the main text as the first item. Other channels ignore it.
- **Media URLs.** Buffer downloads from the URL; the agent doesn't upload binary. Buffer rejects custom video thumbnails.
- **Posting schedules drive queue times.** Posts without `scheduled_at` slot into the next open queue slot defined by the channel's posting schedule.
- **Rate limits:** each app client has its own limits, separate from the user's plan: 100 requests per 15 minutes and 500 per 24 hours as a base, plus 10 and 25 per authorized user (up to 1,000 users), and 15,000 plus 100 per user over 30 days. Personal API keys follow plan limits instead (Free: 150 per 15 minutes, 600 per 24 hours). Every response carries `RateLimit` and `RateLimit-Policy` headers, one per window, with requests remaining and seconds to reset. Over the limit Buffer returns 429 with `Retry-After` and the `RATE_LIMIT_EXCEEDED` code. See https://developers.buffer.com/guides/api-limits.md.
- **Drafts and approvals.** `request_approval` and `revert_approval_request` only work on your own drafts on channels whose posting policy requires approval. Approving is not in the API.
- **Disconnected channels.** Channels can become `isDisconnected: true` if the user revokes the underlying network's permission. Posting to a disconnected channel returns a per-post error in the response, NOT a top-level 4xx.
- **Analytics latency.** Engagement metrics lag 1-24 hours behind real network counts depending on service.
- **No webhooks** in the public API; polling only.
- **Not covered:** `query aggregatedPostMetrics`. It needs `insightsRead`, which OAuth app clients cannot request, so it cannot work with this connector's OAuth grant. Every other public query and mutation is mapped.
