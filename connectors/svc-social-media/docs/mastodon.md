# Mastodon Connector Spec

**Provider ID:** `mastodon`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowGenericOAuth2` (per-instance authorize/token URLs; `instance` collected pre-redirect)
**Mission-fit (V/E/M):** V=4 E=4 M=4 (Σ=12) — open social posting; agents read/draft toots and follow timelines
**Status:** Spec draft — 2026-05-29

## Summary
Read the user's Mastodon home and notification timelines and post toots on their behalf. Mastodon is federated: each user lives on a different instance host (mastodon.social, fosstodon.org, hachyderm.io, ...). The connector targets whichever instance the user supplied at connect time.

## Provider config

```go
"mastodon": {
    ID:              "mastodon",
    DisplayName:     "Mastodon",
    Description:     "Post to and read your Mastodon timeline",
    Category:        CategoryCommunication,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://{instance}/oauth/authorize",
    TokenURL:        "https://{instance}/oauth/token",
    ClientIDEnv:     "MASTODON_CLIENT_ID",
    ClientSecretEnv: "MASTODON_CLIENT_SECRET",
    OAuthFields: []FieldSpec{
        {
            Name:        "instance",
            Label:       "Instance host",
            HelpText:    "e.g., mastodon.social or fosstodon.org. Just the host — no https:// prefix, no trailing slash.",
            FormatRegex: `^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$`,
        },
    },
},
```

## Auth setup (operator notes)

Mastodon is federated — every instance runs its own OAuth server on its own host. The hardcoded-host approach used by Stripe/Discord/Spotify doesn't work; we'd land every user on mastodon.social no matter where they actually live.

The connector uses the platform `OAuthFields` mechanism: the Connect modal collects `instance` from the user before redirect, and the backend substitutes it into `AuthorizeURL`/`TokenURL` (and persists it alongside encrypted credentials so refresh can rebuild the URL).

Operator setup options:
- **Pre-registered apps per instance** (recommended for production): for each instance you want to support, register an OAuth app via `POST /api/v1/apps` and configure the client ID/secret pair behind a single `MASTODON_CLIENT_ID` / `MASTODON_CLIENT_SECRET` env pair — but only if you want to lock users to one curated set of instances.
- **Single dev-time app** (current default): one client ID/secret reused across all instances; works for local development and small deploys.

User flow:
1. User picks Mastodon in the catalog.
2. The connect modal prompts for `instance` (e.g. `fosstodon.org`).
3. Frontend POSTs `oauth_fields: {instance: "fosstodon.org"}` to `/v1/integrations/mastodon/connect/start`.
4. Backend substitutes and redirects to `https://fosstodon.org/oauth/authorize?...`.
5. Token exchange at the callback re-substitutes against the saved value.

Caveat: if a user changes Mastodon instances they must disconnect and reconnect — the substituted URLs are baked into the persisted credential row at connect time.

## Capabilities

All paths are relative to the user's instance: `https://{instance}/api/v1/...` (search, filters, grouped notifications, notification policy, suggestions, instance, and media upload are v2). Capabilities marked with a Mastodon version need that server version or newer; older instances return 404, which surfaces as `NOT_FOUND`. Auth is `Authorization: Bearer {access_token}` against the per-instance OAuth issuer.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `mastodon.post_status` | Post a new status (toot) to Mastodon | `write:statuses` | language, scheduled_at, poll, quoted_status_id, quote_approval_policy, idempotency_key, status*, visibility, spoiler_text, in_reply_to_id, media_ids, sensitive | yes |
| `mastodon.get_status` | Get a specific status by ID | `read:statuses` | status_id* | no |
| `mastodon.delete_status` | Delete a status by ID | `write:statuses` | delete_media, status_id* | yes |
| `mastodon.boost_status` | Boost (reblog) a status | `write:statuses` | visibility, status_id* | yes |
| `mastodon.favourite_status` | Favourite (like) a status | `write:favourites` | status_id* | yes |
| `mastodon.get_home_timeline` | Get the home timeline for the authenticated user | `read:statuses` | limit, max_id, since_id | no |
| `mastodon.get_account` | Get account information (self or by ID) | `read:accounts` | account_id | no |
| `mastodon.upload_media` | Upload a media attachment for use in statuses | `write:media` | file_url*, description | yes |
| `mastodon.verify_credentials` | Identity of the signed-in Mastodon account. | `read:accounts` | allow_nonfunctional | no |
| `mastodon.lookup_account` | Look up an account by `@user@instance` handle. | `read:accounts` | acct* | no |
| `mastodon.search_accounts` | Search accounts by name or handle. | `read:accounts` | q*, limit, resolve, offset, following | no |
| `mastodon.search` | Unified search over statuses, accounts, and hashtags (v2). | `read:search` | q*, type, account_id, resolve, limit, following, exclude_unreviewed, max_id, min_id, offset | no |
| `mastodon.read_home_timeline` | Read the user's home (following) feed. | `read:statuses` | max_id, since_id, min_id, limit, exclude_direct, exclude_reblogs, exclude_quotes, exclude_replies | no |
| `mastodon.read_public_timeline` | Public or local timeline. | `read:statuses` | local, remote, only_media, max_id, limit, since_id, min_id | no |
| `mastodon.read_hashtag_timeline` | Statuses tagged with a given hashtag. | `read:statuses` | hashtag*, local, only_media, max_id, limit, remote, since_id, min_id, any, all, none | no |
| `mastodon.read_list_timeline` | Statuses from a list. | `read:lists` | list_id*, max_id, limit, since_id, min_id | no |
| `mastodon.get_context` | Ancestors and replies of a status. | `read:statuses` | status_id* | no |
| `mastodon.unreblog` | Undo a boost on a status. | `write:statuses` | status_id* | yes |
| `mastodon.unfavourite` | Remove a favourite. | `write:favourites` | status_id* | yes |
| `mastodon.bookmark` | Bookmark a status. | `write:bookmarks` | status_id* | yes |
| `mastodon.unbookmark` | Remove a bookmark. | `write:bookmarks` | status_id* | yes |
| `mastodon.list_bookmarks` | List the user's bookmarks. | `read:bookmarks` | max_id, limit, min_id, since_id | no |
| `mastodon.list_favourites` | List the user's favourites. | `read:favourites` | max_id, limit, min_id, since_id | no |
| `mastodon.vote_poll` | Vote in a poll. | `write:statuses` | poll_id*, choices* | yes |
| `mastodon.follow` | Follow an account. | `write:follows` | languages, account_id*, reblogs, notify | yes |
| `mastodon.unfollow` | Unfollow an account. | `write:follows` | account_id* | yes |
| `mastodon.mute` | Mute an account. | `write:mutes` | account_id*, notifications, duration | yes |
| `mastodon.unmute` | Unmute an account. | `write:mutes` | account_id* | yes |
| `mastodon.list_follow_requests` | List pending inbound follow requests. | `read:follows` | limit, max_id, since_id, min_id | no |
| `mastodon.authorize_follow_request` | Accept an inbound follow request. | `write:follows` | account_id* | yes |
| `mastodon.reject_follow_request` | Decline an inbound follow request. | `write:follows` | account_id* | yes |
| `mastodon.read_notifications` | Read the user's notifications. | `read:notifications` | types, exclude_types, max_id, limit, since_id, min_id, account_id, include_filtered, supported_types | no |
| `mastodon.dismiss_notification` | Dismiss a single notification. | `write:notifications` | notification_id* | yes |
| `mastodon.list_conversations` | List DM conversations. | `read:conversations` | max_id, limit, since_id, min_id | no |
| `mastodon.list_lists` | List the user's curated lists. | `read:lists` | — | no |
| `mastodon.create_list` | Create a new list. | `write:lists` | exclusive, title*, replies_policy | yes |
| `mastodon.update_list` | Update a list's title or replies policy. | `write:lists` | exclusive, list_id*, title, replies_policy | yes |
| `mastodon.delete_list` | Delete a list. | `write:lists` | list_id* | yes |
| `mastodon.trending_tags` | Currently trending hashtags on the instance. | none (public) | limit, offset | no |
| `mastodon.trending_statuses` | Currently trending statuses on the instance. | none (public) | limit, offset | no |
| `mastodon.trending_links` | Currently trending links on the instance. | none (public) | limit, offset | no |
| `mastodon.get_statuses` | Get several statuses by ID in one call. | `read:statuses` | status_ids* | no |
| `mastodon.get_status_history` | List every edit made to a status. | `read:statuses` | status_id* | no |
| `mastodon.get_status_source` | Get the plain-text source of your own status for editing. | `read:statuses` | status_id* | no |
| `mastodon.translate_status` | Translate a status with the instance's translation service. | `read:statuses` | status_id*, lang | no |
| `mastodon.list_reblogged_by` | List accounts that boosted a status. | `read:statuses` | status_id*, max_id, limit | no |
| `mastodon.list_favourited_by` | List accounts that favourited a status. | `read:statuses` | status_id*, max_id, limit | no |
| `mastodon.list_quotes` | List statuses that quote a status. | `read:statuses` | status_id*, max_id, limit | no |
| `mastodon.edit_status` | Edit the text, media, or poll of one of your statuses. | `write:statuses` | status_id*, status*, spoiler_text, sensitive, language, media_ids, media_attributes, poll, quote_approval_policy | yes |
| `mastodon.update_interaction_policy` | Change who may quote one of your statuses. | `write:statuses` | status_id*, quote_approval_policy* | yes |
| `mastodon.revoke_quote` | Detach another status that quotes one of your statuses. | `write:statuses` | status_id*, quoting_status_id* | yes |
| `mastodon.mute_conversation` | Stop notifications from the thread a status belongs to. | `write:mutes` | status_id* | yes |
| `mastodon.unmute_conversation` | Resume notifications from a muted thread. | `write:mutes` | status_id* | yes |
| `mastodon.pin_status` | Pin one of your statuses to the top of your profile. | `write:accounts` | status_id* | yes |
| `mastodon.unpin_status` | Unpin a status from your profile. | `write:accounts` | status_id* | yes |
| `mastodon.list_scheduled_statuses` | List statuses scheduled to post later. | `read:statuses` | max_id, since_id, min_id, limit | no |
| `mastodon.get_scheduled_status` | Get one scheduled status. | `read:statuses` | scheduled_status_id* | no |
| `mastodon.update_scheduled_status` | Move a scheduled status to a new time. | `write:statuses` | scheduled_status_id*, scheduled_at* | yes |
| `mastodon.cancel_scheduled_status` | Cancel a scheduled status so it never posts. | `write:statuses` | scheduled_status_id* | yes |
| `mastodon.get_media` | Get a media attachment, for example to check processing finished. | `write:media` | media_id* | no |
| `mastodon.update_media` | Change alt text or focal point of an unattached media upload. | `write:media` | media_id*, description, focus | yes |
| `mastodon.delete_media` | Delete a media upload that is not attached to a status. | `write:media` | media_id* | yes |
| `mastodon.get_poll` | Get a poll with its current results. | `read:statuses` | poll_id* | no |
| `mastodon.get_accounts` | Get several accounts by ID in one call. | `read:accounts` | account_ids* | no |
| `mastodon.list_account_statuses` | List statuses posted by an account. | `read:statuses` | account_id*, max_id, since_id, min_id, limit, only_media, exclude_replies, exclude_reblogs, pinned, tagged | no |
| `mastodon.list_followers` | List accounts that follow an account. | `read:accounts` | account_id*, max_id, limit | no |
| `mastodon.list_following` | List accounts that an account follows. | `read:accounts` | account_id*, max_id, limit | no |
| `mastodon.list_account_featured_tags` | List hashtags an account features on its profile. | `read:accounts` | account_id* | no |
| `mastodon.list_account_lists` | List your lists that contain an account. | `read:lists` | account_id* | no |
| `mastodon.list_account_endorsements` | List accounts that an account features on its profile. | `read:accounts` | account_id*, max_id, limit | no |
| `mastodon.remove_from_followers` | Remove an account from your followers. | `write:follows` | account_id* | yes |
| `mastodon.block` | Hide an account's posts and stop it following or mentioning you. | `write:blocks` | account_id* | yes |
| `mastodon.unblock` | Remove a block so the account can see and follow you again. | `write:blocks` | account_id* | yes |
| `mastodon.endorse` | Feature an account you follow on your profile. | `write:accounts` | account_id* | yes |
| `mastodon.unendorse` | Stop featuring an account on your profile. | `write:accounts` | account_id* | yes |
| `mastodon.set_account_note` | Set your private note about an account. | `write:accounts` | account_id*, comment* | yes |
| `mastodon.get_relationships` | Get your follow, block, and mute relationship with accounts. | `read:follows` | account_ids*, with_suspended | no |
| `mastodon.get_familiar_followers` | List accounts you follow that also follow the given accounts. | `read:follows` | account_ids* | no |
| `mastodon.update_credentials` | Update your profile text, flags, and posting defaults. | `write:accounts` | display_name, note, avatar_description, header_description, locked, bot, discoverable, hide_collections, indexable, attribution_domains, fields, source | yes |
| `mastodon.get_profile` | Get your full editable profile (Mastodon 4.6+). | `read:accounts` | — | no |
| `mastodon.update_profile` | Update your profile text, flags, and profile tabs (Mastodon 4.6+). | `write:accounts` | display_name, note, avatar_description, header_description, locked, bot, discoverable, hide_collections, indexable, attribution_domains, fields, show_media, show_media_replies, show_featured | yes |
| `mastodon.delete_avatar` | Remove your profile avatar image. | `write:accounts` | — | yes |
| `mastodon.delete_header` | Remove your profile header image. | `write:accounts` | — | yes |
| `mastodon.get_preferences` | Get your posting and reading preferences. | `read:accounts` | — | no |
| `mastodon.list_blocks` | List accounts you have blocked. | `read:blocks` | max_id, limit | no |
| `mastodon.list_mutes` | List accounts you have muted. | `read:mutes` | max_id, limit | no |
| `mastodon.list_endorsements` | List accounts you feature on your profile. | `read:accounts` | max_id, limit | no |
| `mastodon.list_domain_blocks` | List domains you have blocked. | `read:blocks` | max_id, limit | no |
| `mastodon.block_domain` | Hide all content and followers from a domain. | `write:blocks` | domain* | yes |
| `mastodon.unblock_domain` | Remove a domain block. | `write:blocks` | domain* | yes |
| `mastodon.list_followed_tags` | List hashtags you follow. | `read:follows` | max_id, limit | no |
| `mastodon.get_tag` | Get a hashtag with usage history and whether you follow it. | `read:follows` | tag* | no |
| `mastodon.follow_tag` | Follow a hashtag so its posts appear in your home feed. | `write:follows` | tag* | yes |
| `mastodon.unfollow_tag` | Stop following a hashtag. | `write:follows` | tag* | yes |
| `mastodon.feature_tag` | Feature a hashtag on your profile (Mastodon 4.4+). | `write:accounts` | tag* | yes |
| `mastodon.unfeature_tag` | Stop featuring a hashtag on your profile (Mastodon 4.4+). | `write:accounts` | tag* | yes |
| `mastodon.list_featured_tags` | List hashtags you feature on your profile. | `read:accounts` | — | no |
| `mastodon.create_featured_tag` | Feature a hashtag on your profile. | `write:accounts` | name* | yes |
| `mastodon.delete_featured_tag` | Remove a featured hashtag from your profile. | `write:accounts` | featured_tag_id* | yes |
| `mastodon.list_featured_tag_suggestions` | Suggest hashtags to feature, based on your recent posts. | `read:accounts` | — | no |
| `mastodon.list_suggestions` | Suggest accounts to follow. | `read` | limit | no |
| `mastodon.remove_suggestion` | Stop suggesting an account to follow. | `read` | account_id* | yes |
| `mastodon.create_report` | Report an account or statuses to moderators. | `write:reports` | account_id*, status_ids, comment, forward, forward_to_domains, category, rule_ids | yes |
| `mastodon.get_notification` | Get one notification with its type, sender, and related status. | `read:notifications` | notification_id*, supported_types | no |
| `mastodon.clear_notifications` | Dismiss all of your notifications. | `write:notifications` | — | yes |
| `mastodon.get_unread_notification_count` | Count unread notifications (Mastodon 4.3+). | `read:notifications` | types, exclude_types, account_id, limit | no |
| `mastodon.get_notification_policy` | Get how notifications from unknown accounts are filtered. | `read:notifications` | — | no |
| `mastodon.update_notification_policy` | Change how notifications from unknown accounts are filtered. | `write:notifications` | for_not_following, for_not_followers, for_new_accounts, for_private_mentions, for_limited_accounts | yes |
| `mastodon.list_notification_requests` | List filtered notification requests from unknown accounts. | `read:notifications` | max_id, since_id, min_id, limit | no |
| `mastodon.get_notification_request` | Get one filtered notification request. | `read:notifications` | request_id* | no |
| `mastodon.accept_notification_request` | Accept a filtered notification request. | `write:notifications` | request_id* | yes |
| `mastodon.dismiss_notification_request` | Dismiss a filtered notification request. | `write:notifications` | request_id* | yes |
| `mastodon.accept_notification_requests` | Accept several filtered notification requests. | `write:notifications` | request_ids* | yes |
| `mastodon.dismiss_notification_requests` | Dismiss several filtered notification requests. | `write:notifications` | request_ids* | yes |
| `mastodon.get_notification_requests_merged` | Check whether accepted requests are merged into notifications. | `read:notifications` | — | no |
| `mastodon.read_grouped_notifications` | Read notifications grouped by type and status (Mastodon 4.3+). | `read:notifications` | max_id, since_id, min_id, limit, types, exclude_types, grouped_types, account_id, expand_accounts, include_filtered, supported_types | no |
| `mastodon.get_notification_group` | Get one notification group. | `read:notifications` | group_key*, supported_types | no |
| `mastodon.dismiss_notification_group` | Dismiss every notification in a group. | `write:notifications` | group_key* | yes |
| `mastodon.list_notification_group_accounts` | List all accounts in a notification group. | `read:notifications` | group_key* | no |
| `mastodon.get_grouped_unread_count` | Count unread notification groups (Mastodon 4.3+). | `read:notifications` | types, exclude_types, grouped_types, account_id, limit | no |
| `mastodon.delete_conversation` | Remove a direct conversation from your list. | `write:conversations` | conversation_id* | yes |
| `mastodon.mark_conversation_read` | Mark a direct conversation as read. | `write:conversations` | conversation_id* | yes |
| `mastodon.get_list` | Get one of your lists. | `read:lists` | list_id* | no |
| `mastodon.list_list_accounts` | List accounts in one of your lists. | `read:lists` | list_id*, max_id, limit | no |
| `mastodon.add_list_accounts` | Add accounts you follow to a list. | `write:lists` | list_id*, account_ids* | yes |
| `mastodon.remove_list_accounts` | Remove accounts from a list. | `write:lists` | list_id*, account_ids* | yes |
| `mastodon.get_markers` | Get your saved read position in home and notifications. | `read:statuses` | timelines | no |
| `mastodon.save_markers` | Save your read position in home or notifications. | `write:statuses` | home_last_read_id, notifications_last_read_id | yes |
| `mastodon.read_link_timeline` | Read public statuses about a trending link (Mastodon 4.3+). | `read:statuses` | url*, max_id, since_id, min_id, limit | no |
| `mastodon.list_filters` | List your content filters. | `read:filters` | — | no |
| `mastodon.get_filter` | Get one content filter with its keywords and statuses. | `read:filters` | filter_id* | no |
| `mastodon.create_filter` | Create a filter that hides or warns on statuses matching keywords. | `write:filters` | title*, context*, filter_action, expires_in, keywords | yes |
| `mastodon.update_filter` | Update a content filter and its keywords. | `write:filters` | filter_id*, title, context, filter_action, expires_in, keywords | yes |
| `mastodon.delete_filter` | Delete a filter and its keywords, so matching statuses show again. | `write:filters` | filter_id* | yes |
| `mastodon.list_filter_keywords` | List keywords in a content filter. | `read:filters` | filter_id* | no |
| `mastodon.add_filter_keyword` | Add a keyword to a content filter. | `write:filters` | filter_id*, keyword*, whole_word | yes |
| `mastodon.get_filter_keyword` | Get one filter keyword. | `read:filters` | keyword_id* | no |
| `mastodon.update_filter_keyword` | Change a filter keyword. | `write:filters` | keyword_id*, keyword*, whole_word | yes |
| `mastodon.delete_filter_keyword` | Remove a keyword from a content filter. | `write:filters` | keyword_id* | yes |
| `mastodon.list_filter_statuses` | List statuses added to a content filter. | `read:filters` | filter_id* | no |
| `mastodon.add_filter_status` | Add a status to a content filter. | `write:filters` | filter_id*, status_id* | yes |
| `mastodon.get_filter_status` | Get one filtered status entry. | `read:filters` | filter_status_id* | no |
| `mastodon.delete_filter_status` | Remove a status from a content filter. | `write:filters` | filter_status_id* | yes |
| `mastodon.get_instance` | Get the instance's configuration, limits, and contact details. | none (public) | — | no |
| `mastodon.list_instance_peers` | List domains this instance has federated with. | none (public) | — | no |
| `mastodon.get_instance_activity` | Get weekly activity stats for the instance. | none (public) | — | no |
| `mastodon.list_instance_rules` | List the instance's rules. | none (public) | — | no |
| `mastodon.list_instance_domain_blocks` | List domains the instance moderates, if published. | none (public) | — | no |
| `mastodon.get_extended_description` | Get the instance's extended description. | none (public) | — | no |
| `mastodon.get_privacy_policy` | Get the instance's privacy policy. | none (public) | — | no |
| `mastodon.get_terms_of_service` | Get the instance's terms of service (Mastodon 4.4+). | none (public) | date | no |
| `mastodon.list_translation_languages` | List language pairs the instance can translate. | none (public) | — | no |
| `mastodon.list_instance_languages` | List languages the instance supports. | none (public) | — | no |
| `mastodon.list_custom_emojis` | List custom emojis available on the instance. | none (public) | — | no |
| `mastodon.list_directory` | Browse the instance's profile directory. | none (public) | offset, limit, order, local | no |
| `mastodon.list_announcements` | List announcements from the instance staff. | none (public) | with_dismissed | no |
| `mastodon.get_oembed` | Get oEmbed HTML to embed a status on a web page. | none (public) | url*, maxwidth, maxheight | no |
| `mastodon.dismiss_announcement` | Mark an announcement as read. | `write:accounts` | announcement_id* | yes |
| `mastodon.add_announcement_reaction` | React to an announcement with an emoji. | `write:favourites` | announcement_id*, name* | yes |
| `mastodon.remove_announcement_reaction` | Remove your emoji reaction from an announcement. | `write:favourites` | announcement_id*, name* | yes |
| `mastodon.create_collection` | Create a collection of featured accounts (Mastodon 4.6+). | `write:collections` | name*, description, language, tag_name, sensitive, discoverable, account_ids | yes |
| `mastodon.get_collection` | Get a collection with its accounts (Mastodon 4.6+). | `read:collections` | collection_id* | no |
| `mastodon.list_account_collections` | List collections created by an account (Mastodon 4.6+). | `read:collections` | account_id*, offset, limit | no |
| `mastodon.list_featured_in_collections` | List collections that feature an account (Mastodon 4.6+). | `read:collections` | account_id*, offset, limit | no |
| `mastodon.update_collection` | Update a collection's details (Mastodon 4.6+). | `write:collections` | collection_id*, name, description, language, tag_name, sensitive, discoverable | yes |
| `mastodon.delete_collection` | Delete one of your collections (Mastodon 4.6+). | `write:collections` | collection_id* | yes |
| `mastodon.add_collection_account` | Add an account to one of your collections (Mastodon 4.6+). | `write:collections` | collection_id*, account_id* | yes |
| `mastodon.remove_collection_item` | Remove an account from one of your collections (Mastodon 4.6+). | `write:collections` | collection_id*, item_id* | yes |
| `mastodon.revoke_collection_inclusion` | Remove yourself from someone else's collection (Mastodon 4.6+). | `write:collections` | collection_id*, item_id* | yes |
| `mastodon.list_annual_reports` | List your yearly Mastodon recap reports (Mastodon 4.3+). | `read:accounts` | — | no |
| `mastodon.get_annual_report` | Get your recap report for one year (Mastodon 4.4+). | `read:accounts` | year* | no |
| `mastodon.get_annual_report_state` | Check whether a yearly recap is available or still generating (Mastodon 4.6+). | `read:accounts` | year* | no |
| `mastodon.mark_annual_report_read` | Mark a yearly recap report as read (Mastodon 4.3+). | `write:accounts` | year* | yes |
| `mastodon.generate_annual_report` | Start generating your recap report for a year (Mastodon 4.6+). | `write:accounts` | year* | yes |

\* required

## Scope options

Mastodon OAuth scopes are space-delimited; granular scopes (`read:accounts` etc.) are honoured per the user's instance version (3.5+).

| Scope | Default | Label | Capabilities |
|---|---|---|---|
| `read:accounts` | yes | Read account information | 17 |
| `read:notifications` | yes | Read notifications | 11 |
| `read:search` | yes | Search statuses, accounts, and hashtags | 1 |
| `read:statuses` | yes | Read statuses and timelines | 19 |
| `write:favourites` | yes | Favourite statuses and react to announcements | 4 |
| `write:media` | yes | Upload media attachments | 4 |
| `write:statuses` | yes | Post, edit, and delete statuses | 11 |
| `read` | no | Get follow suggestions (grants all read access) | 2 |
| `read:blocks` | no | Read blocked accounts and domains | 2 |
| `read:bookmarks` | no | Read bookmarks | 1 |
| `read:collections` | no | Read collections | 3 |
| `read:conversations` | no | Read direct conversations | 1 |
| `read:favourites` | no | Read favourites | 1 |
| `read:filters` | no | Read content filters | 6 |
| `read:follows` | no | Read follow requests, relationships, and followed tags | 5 |
| `read:lists` | no | Read your lists | 5 |
| `read:mutes` | no | Read muted accounts | 1 |
| `write:accounts` | no | Edit your profile, pins, and featured content | 16 |
| `write:blocks` | no | Block and unblock accounts and domains | 4 |
| `write:bookmarks` | no | Bookmark statuses | 2 |
| `write:collections` | no | Create and manage collections | 6 |
| `write:conversations` | no | Manage direct conversations | 2 |
| `write:filters` | no | Create and manage content filters | 8 |
| `write:follows` | no | Follow accounts and hashtags | 7 |
| `write:lists` | no | Create and manage lists | 5 |
| `write:mutes` | no | Mute accounts and conversations | 4 |
| `write:notifications` | no | Dismiss notifications and change filtering | 8 |
| `write:reports` | no | Report accounts to moderators | 1 |

Older instances that don't honour granular scopes fall back to the umbrella `read` / `write` scopes.

Trends, instance info, custom emojis, the profile directory, oEmbed, and announcements are public (announcements only need a user token), so they need no scope. The umbrella `read` scope grants every `read:*` scope; it is off by default and only follow suggestions need it.

## Verify method

**Probe:** `mastodon.verify_credentials` (`GET /api/v1/accounts/verify_credentials` against the persisted instance host), run once with no params. Returns `{id, username, acct, display_name, ...}`. Cheap, no side effects, smallest reasonable scope (`read:accounts`). A failed probe is the verify result; nothing else is tried.

**Credentials exercised:** OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify when the instance issues refresh tokens (some instances issue non-expiring tokens — refresh is a no-op).

**Status mapping:**
- 200 → `verified=true` (capture `acct` + canonical `instance` for diagnostics).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (scope downgrade or user-revoked grant).
- 429 → `RATE_LIMITED` (transient; Mastodon returns `X-RateLimit-Reset`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Per-instance everything.** Authorize/token URLs, rate limits, post length (default 500, often raised on custom forks), and even available scopes vary by instance. Capture `instance` alongside the credentials and use it on every call.
- **Rate limits:** default 300 requests / 5 min per access token (instances may relax). Read `X-RateLimit-Remaining` / `X-RateLimit-Reset`.
- **Token longevity.** Many Mastodon instances issue non-expiring tokens (no `expires_in` in token response); refresh is opportunistic.
- **Visibility levels.** `post_status.visibility` is `public` / `unlisted` / `private` / `direct`. `direct` is how Mastodon DMs are sent (no separate endpoint).
- **Idempotency.** `post_status` accepts `Idempotency-Key` header — the adapter SHOULD set one per logical post to dedupe on retries.
- **Search v2 vs v1.** Unified search is `/api/v2/search`; the v1 endpoint is deprecated.
- **Annual reports.** `generate_annual_report` returns `generating: true` when the server answered 202 and is still building the report; poll `get_annual_report_state` until it is `available`.
- **Pagination.** List capabilities return `next_max_id`, read from the `Link: rel="next"` header. Pass it back as `max_id`. Account lists (followers, blocks, mutes, list members, follow requests), conversations, bookmarks, favourites, and quotes only use the header, because Mastodon pages them by internal IDs it does not expose. On the last page `next_max_id` is null. Directory and collections page with `offset`.
- **Path safety.** Every ID or hashtag placed in a URL path is percent-encoded as one segment; `.` and `..` are rejected.

## Not covered

| Area | Reason |
|---|---|
| `POST /api/v1/apps`, `GET /api/v1/apps/verify_credentials`, `/oauth/*`, `POST /api/v1/emails/confirmations` | App registration and the OAuth flow itself; handled by the platform, not callable with the user token. |
| `POST /api/v1/accounts` | Account registration needs an app token and is deprecated. |
| `/api/v1/admin/*`, `/api/v2/admin/*` | Needs moderator or admin role plus `admin:*` scopes that this connector does not request. |
| `/api/v1/push/subscription` | Web Push needs a push endpoint and client keys the connector cannot host. |
| `/api/v1/streaming` | WebSocket and server-sent events only. |
| `/api/v1/filters` (v1) | Deprecated in 4.0; v2 filters are covered. |
| `POST /api/v1/accounts/:id/pin`, `/unpin` | Deprecated in 4.4; use `endorse` / `unendorse`. |
| `GET /api/v1/accounts/:id/identity_proofs`, `/api/v1/proofs`, `GET /api/v1/statuses/:id/card`, `POST /api/v1/notifications/dismiss`, `GET /api/v1/timelines/direct`, v1 search, v1 suggestions, v1 instance | Deprecated or removed. |
| `/api/v1/async_refreshes/:id` | Experimental in 4.5. |
| `/api/v2_alpha/notifications` | Alpha preview of grouped notifications, replaced by `/api/v2/notifications`, which is covered. |
| `/health` | Infrastructure probe, not user data. |
| Avatar and header image upload in `update_credentials` / `PATCH /api/v1/profile` | Multipart binary upload; text fields are covered, and images can be removed with `delete_avatar` / `delete_header`. |

