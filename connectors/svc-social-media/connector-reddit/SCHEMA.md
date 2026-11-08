# Reddit connector — return shapes

All capabilities return plain JSON dicts. Pagination is cursor-based via
`after`; pass it back as the `after` parameter on the next call. `after: null`
means no more pages.

## Auth

- OAuth 2.0 Bearer (`Authorization: Bearer <access_token>`).
- Refresh: HTTP Basic (`REDDIT_CLIENT_ID`:`REDDIT_CLIENT_SECRET`) against
  `https://www.reddit.com/api/v1/access_token` with `grant_type=refresh_token`.
  The adapter performs refresh itself (Reddit rejects client_id/secret as form
  fields, so we cannot use `OAuth2Client`'s endpoint mode).
- A descriptive `User-Agent` is set on every call. Override via
  `REDDIT_USER_AGENT`; default is `clawband/0.1 by /u/clawband-ops`.

## Capabilities

| ID | Method | Path | Returns |
|---|---|---|---|
| `reddit.list_subscribed_subs` | GET | `/subreddits/mine/subscriber` | `{subs[], after}` |
| `reddit.read_home_feed` | GET | `/` or `/{sort}` | `{posts[], after}` |
| `reddit.read_subreddit` | GET | `/r/{sub}/{sort}` | `{posts[], after}` |
| `reddit.read_post` | GET | `/comments/{post_id}` | `{post, comments[]}` |
| `reddit.search` | GET | `/search` or `/r/{sub}/search` | `{results[], after}` |
| `reddit.submit_post` | POST | `/api/submit` | `{id, name, url, permalink}` |
| `reddit.comment` | POST | `/api/comment` | `{id, name, body}` |
| `reddit.vote` | POST | `/api/vote` | `{ok}` |
| `reddit.save` | POST | `/api/save` or `/api/unsave` | `{ok}` |
| `reddit.list_saved` | GET | `/user/{me}/saved` | `{items[], after}` |
| `reddit.read_inbox` | GET | `/message/{filter}` | `{items[], after}` |
| `reddit.send_message` | POST | `/api/compose` | `{ok}` |
| `reddit.mark_read` | POST | `/api/read_message` or `/api/read_all_messages` | `{ok}` |
| `reddit.get_me` | GET | `/api/v1/me` | `{name, id, link_karma, comment_karma, has_mail, created_utc}` |
| `reddit.list_user_posts` | GET | `/user/{name}/{filter}` | `{items[], after}` |
| `reddit.subscribe` | POST | `/api/subscribe` | `{ok}` |
| `reddit.edit` | POST | `/api/editusertext` | `{ok, name}` |
| `reddit.delete` | POST | `/api/del` | `{ok}` |
| `reddit.hide` | POST | `/api/hide` or `/api/unhide` | `{ok}` |
| `reddit.morechildren` | GET | `/api/morechildren` | `{things[]}` |
| `reddit.info` | GET | `/api/info` | `{items[], after}` |
| `reddit.get_subreddit_about` | GET | `/r/{sub}/about` | `{data}` |
| `reddit.get_subreddit_rules` | GET | `/r/{sub}/about/rules` | `{rules[], site_rules[]}` |
| `reddit.get_karma` | GET | `/api/v1/me/karma` | `{data[]}` |
| `reddit.get_trophies` | GET | `/api/v1/me/trophies` | `{trophies[]}` |
| `reddit.search_subreddits` | GET | `/subreddits/search` | `{subs[], after}` |
| `reddit.list_multis` | GET | `/api/multi/mine` | `{multis[]}` |
| `reddit.block_user` | POST | `/api/block_user` | `{ok}` |
| `reddit.get_prefs` | GET | `/api/v1/me/prefs` | `{prefs}` |
| `reddit.list_friends` | GET | `/api/v1/me/friends` | `{users[]}` |
| `reddit.list_blocked` | GET | `/api/v1/me/blocked` | `{users[]}` |
| `reddit.list_trusted` | GET | `/prefs/trusted` | `{users[]}` |
| `reddit.get_friend` | GET | `/api/v1/me/friends/{username}` | `{friend}` |
| `reddit.add_friend` | PUT | `/api/v1/me/friends/{username}` | `{friend}` |
| `reddit.remove_friend` | DELETE | `/api/v1/me/friends/{username}` | `{ok}` |
| `reddit.list_subreddits` | GET | `/subreddits/{where}` | `{subs[], after}` |
| `reddit.list_my_subreddits` | GET | `/subreddits/mine/{where}` | `{subs[], after}` |
| `reddit.search_subreddit_names` | POST | `/api/search_reddit_names` | `{names[]}` |
| `reddit.get_post_requirements` | GET | `/api/v1/{subreddit}/post_requirements` | `{requirements}` |
| `reddit.list_users` | GET | `/users/{where}` | `{users[], after}` |
| `reddit.search_users` | GET | `/users/search` | `{users[], after}` |
| `reddit.get_user_about` | GET | `/user/{username}/about` | `{user}` |
| `reddit.get_user_trophies` | GET | `/api/v1/user/{username}/trophies` | `{trophies[]}` |
| `reddit.check_username_available` | GET | `/api/username_available` | `{username, available}` |
| `reddit.list_duplicates` | GET | `/duplicates/{post_id}` | `{post, duplicates[], after}` |
| `reddit.crosspost` | POST | `/api/submit (kind=crosspost)` | `{id, name, url, permalink}` |
| `reddit.report` | POST | `/api/report` | `{ok}` |
| `reddit.set_send_replies` | POST | `/api/sendreplies` | `{ok}` |
| `reddit.set_nsfw` | POST | `/api/marknsfw or /api/unmarknsfw` | `{ok}` |
| `reddit.set_spoiler` | POST | `/api/spoiler or /api/unspoiler` | `{ok}` |
| `reddit.mark_unread` | POST | `/api/unread_message` | `{ok}` |
| `reddit.delete_message` | POST | `/api/del_msg` | `{ok}` |
| `reddit.collapse_message` | POST | `/api/collapse_message or /api/uncollapse_message` | `{ok}` |
| `reddit.block_author` | POST | `/api/block` | `{ok}` |
| `reddit.list_link_flair` | GET | `/r/{subreddit}/api/link_flair_v2` | `{templates[]}` |
| `reddit.list_user_flair` | GET | `/r/{subreddit}/api/user_flair_v2` | `{templates[]}` |
| `reddit.select_flair` | POST | `/r/{subreddit}/api/selectflair` | `{ok}` |
| `reddit.set_flair_enabled` | POST | `/r/{subreddit}/api/setflairenabled` | `{ok}` |
| `reddit.list_user_multis` | GET | `/api/multi/user/{username}` | `{multis[]}` |
| `reddit.get_multi` | GET | `/api/multi/{multipath}` | `{multi}` |
| `reddit.read_multi` | GET | `/{multipath}/{sort}` | `{posts[], after}` |
| `reddit.create_multi` | POST | `/api/multi/user/{me}/m/{name}` | `{multi}` |
| `reddit.update_multi` | PUT | `/api/multi/{multipath}` | `{multi}` |
| `reddit.delete_multi` | DELETE | `/api/multi/{multipath}` | `{ok}` |
| `reddit.add_multi_subreddit` | PUT | `/api/multi/{multipath}/r/{subreddit}` | `{ok}` |
| `reddit.remove_multi_subreddit` | DELETE | `/api/multi/{multipath}/r/{subreddit}` | `{ok}` |
| `reddit.copy_multi` | POST | `/api/multi/copy` | `{multi}` |
| `reddit.list_wiki_pages` | GET | `/r/{subreddit}/wiki/pages` | `{pages[]}` |
| `reddit.read_wiki_page` | GET | `/r/{subreddit}/wiki/{page}` | `{page, content_md, revision_id, revision_date, revision_by, reason, may_revise}` |
| `reddit.list_wiki_revisions` | GET | `/r/{subreddit}/wiki/revisions[/{page}]` | `{revisions[], after}` |
| `reddit.edit_wiki_page` | POST | `/r/{subreddit}/api/wiki/edit` | `{ok}` |
| `reddit.set_prefs` | PATCH | `/api/v1/me/prefs` | `{prefs}` |
| `reddit.unblock_user` | POST | `/r/all/api/unfriend (type=enemy)` | `{ok}` |
| `reddit.unblock_subreddit` | POST | `/api/unblock_subreddit` | `{ok}` |
| `reddit.list_saved_categories` | GET | `/api/saved_categories` | `{categories[]}` |
| `reddit.set_quarantine_optin` | POST | `/api/quarantine_optin or /api/quarantine_optout` | `{ok}` |
| `reddit.list_domain` | GET | `/domain/{domain}/{sort}` | `{posts[], after}` |
| `reddit.list_user_moderated_subreddits` | GET | `/user/{username}/moderated_subreddits` | `{subs[]}` |
| `reddit.get_sticky` | GET | `/r/{subreddit}/about/sticky (302 not followed)` | `{post_id, name}` |
| `reddit.approve` | POST | `/api/approve` | `{ok}` |
| `reddit.remove` | POST | `/api/remove` | `{ok}` |
| `reddit.set_ignore_reports` | POST | `/api/ignore_reports or /api/unignore_reports` | `{ok}` |
| `reddit.set_locked` | POST | `/api/lock or /api/unlock` | `{ok}` |
| `reddit.distinguish` | POST | `/api/distinguish` | `{ok}` |
| `reddit.set_contest_mode` | POST | `/api/set_contest_mode` | `{ok}` |
| `reddit.set_sticky` | POST | `/api/set_subreddit_sticky` | `{ok}` |
| `reddit.set_suggested_sort` | POST | `/api/set_suggested_sort` | `{ok}` |
| `reddit.show_comment` | POST | `/api/show_comment` | `{ok}` |
| `reddit.set_crowd_control_level` | POST | `/api/update_crowd_control_level` | `{ok}` |
| `reddit.add_removal_reason` | POST | `/api/v1/modactions/removal_reasons` | `{ok}` |
| `reddit.send_removal_message` | POST | `/api/v1/modactions/removal_link_message or removal_comment_message` | `{ok}` |
| `reddit.list_mod_queue` | GET | `/r/{subreddit}/about/{where}` | `{items[], after}` |
| `reddit.list_mod_log` | GET | `/r/{subreddit}/about/log` | `{actions[], after}` |
| `reddit.list_subreddit_members` | GET | `/r/{subreddit}/about/{where}` | `{members[], after}` |
| `reddit.ban_user` | POST | `/r/{subreddit}/api/friend (type=banned)` | `{ok}` |
| `reddit.unban_user` | POST | `/r/{subreddit}/api/unfriend (type=banned)` | `{ok}` |
| `reddit.mute_user` | POST | `/r/{subreddit}/api/friend (type=muted)` | `{ok}` |
| `reddit.unmute_user` | POST | `/r/{subreddit}/api/unfriend (type=muted)` | `{ok}` |
| `reddit.add_contributor` | POST | `/r/{subreddit}/api/friend (type=contributor)` | `{ok}` |
| `reddit.remove_contributor` | POST | `/r/{subreddit}/api/unfriend (type=contributor)` | `{ok}` |
| `reddit.ban_wiki_user` | POST | `/r/{subreddit}/api/friend (type=wikibanned)` | `{ok}` |
| `reddit.unban_wiki_user` | POST | `/r/{subreddit}/api/unfriend (type=wikibanned)` | `{ok}` |
| `reddit.add_wiki_contributor` | POST | `/r/{subreddit}/api/friend (type=wikicontributor)` | `{ok}` |
| `reddit.remove_wiki_contributor` | POST | `/r/{subreddit}/api/unfriend (type=wikicontributor)` | `{ok}` |
| `reddit.invite_moderator` | POST | `/r/{subreddit}/api/friend (type=moderator_invite)` | `{ok}` |
| `reddit.revoke_moderator_invite` | POST | `/r/{subreddit}/api/unfriend (type=moderator_invite)` | `{ok}` |
| `reddit.remove_moderator` | POST | `/r/{subreddit}/api/unfriend (type=moderator)` | `{ok}` |
| `reddit.set_moderator_permissions` | POST | `/r/{subreddit}/api/setpermissions` | `{ok}` |
| `reddit.list_moderator_invites` | GET | `/api/v1/{subreddit}/moderators_invited` | `{invites[], after}` |
| `reddit.accept_moderator_invite` | POST | `/r/{subreddit}/api/accept_moderator_invite` | `{ok}` |
| `reddit.leave_moderator` | POST | `/api/leavemoderator (id from /r/{subreddit}/about)` | `{ok}` |
| `reddit.leave_contributor` | POST | `/api/leavecontributor` | `{ok}` |
| `reddit.mute_message_author` | POST | `/api/mute_message_author or /api/unmute_message_author` | `{ok}` |
| `reddit.get_subreddit_settings` | GET | `/r/{subreddit}/about/edit` | `{settings}` |
| `reddit.update_subreddit_settings` | POST | `/api/site_admin (merged with /r/{subreddit}/about/edit)` | `{ok}` |
| `reddit.add_subreddit_rule` | POST | `/api/add_subreddit_rule` | `{ok}` |
| `reddit.update_subreddit_rule` | POST | `/api/update_subreddit_rule` | `{ok}` |
| `reddit.remove_subreddit_rule` | POST | `/api/remove_subreddit_rule` | `{ok}` |
| `reddit.reorder_subreddit_rules` | POST | `/api/reorder_subreddit_rules` | `{ok}` |
| `reddit.list_removal_reasons` | GET | `/api/v1/{subreddit}/removal_reasons` | `{reasons[]}` |
| `reddit.create_removal_reason` | POST | `/api/v1/{subreddit}/removal_reasons` | `{id}` |
| `reddit.update_removal_reason` | PUT | `/api/v1/{subreddit}/removal_reasons/{reason_id}` | `{ok}` |
| `reddit.delete_removal_reason` | DELETE | `/api/v1/{subreddit}/removal_reasons/{reason_id}` | `{ok}` |
| `reddit.get_traffic` | GET | `/r/{subreddit}/about/traffic` | `{hour[], day[], month[]}` |
| `reddit.get_stylesheet` | GET | `/r/{subreddit}/about/stylesheet` | `{stylesheet, images[]}` |
| `reddit.update_stylesheet` | POST | `/r/{subreddit}/api/subreddit_stylesheet` | `{ok}` |
| `reddit.get_flair_choices` | POST | `/r/{subreddit}/api/flairselector` | `{current, choices[]}` |
| `reddit.list_flair_assignments` | GET | `/r/{subreddit}/api/flairlist` | `{users[], after}` |
| `reddit.assign_flair` | POST | `/r/{subreddit}/api/flair` | `{ok}` |
| `reddit.unassign_flair` | POST | `/r/{subreddit}/api/deleteflair` | `{ok}` |
| `reddit.bulk_assign_flair` | POST | `/r/{subreddit}/api/flaircsv` | `{results[]}` |
| `reddit.create_flair_template` | POST | `/r/{subreddit}/api/flairtemplate_v2` | `{template}` |
| `reddit.update_flair_template` | POST | `/r/{subreddit}/api/flairtemplate_v2 (merged with current)` | `{template}` |
| `reddit.delete_flair_template` | POST | `/r/{subreddit}/api/deleteflairtemplate` | `{ok}` |
| `reddit.clear_flair_templates` | POST | `/r/{subreddit}/api/clearflairtemplates` | `{ok}` |
| `reddit.reorder_flair_templates` | PATCH | `/r/{subreddit}/api/flair_template_order` | `{ok}` |
| `reddit.configure_flair` | POST | `/r/{subreddit}/api/flairconfig` | `{ok}` |
| `reddit.list_wiki_discussions` | GET | `/r/{subreddit}/wiki/discussions/{page}` | `{posts[], after}` |
| `reddit.hide_wiki_revision` | POST | `/r/{subreddit}/api/wiki/hide` | `{hidden}` |
| `reddit.revert_wiki_page` | POST | `/r/{subreddit}/api/wiki/revert` | `{ok}` |
| `reddit.get_wiki_page_settings` | GET | `/r/{subreddit}/wiki/settings/{page}` | `{page, permlevel, listed, editors[]}` |
| `reddit.update_wiki_page_settings` | POST | `/r/{subreddit}/wiki/settings/{page}` | `{page, permlevel, listed, editors[]}` |
| `reddit.add_wiki_editor` | POST | `/r/{subreddit}/api/wiki/alloweditor/add` | `{ok}` |
| `reddit.remove_wiki_editor` | POST | `/r/{subreddit}/api/wiki/alloweditor/del` | `{ok}` |
| `reddit.list_modmail` | GET | `/api/mod/conversations` | `{conversations[], after}` |
| `reddit.get_modmail` | GET | `/api/mod/conversations/{conversation_id}` | `{conversation, messages[]}` |
| `reddit.create_modmail` | POST | `/api/mod/conversations` | `{conversation, messages[]}` |
| `reddit.reply_modmail` | POST | `/api/mod/conversations/{conversation_id}` | `{conversation, messages[]}` |
| `reddit.archive_modmail` | POST | `/api/mod/conversations/{conversation_id}/archive or /unarchive` | `{ok}` |
| `reddit.highlight_modmail` | POST or DELETE | `/api/mod/conversations/{conversation_id}/highlight` | `{ok}` |
| `reddit.mute_modmail_user` | POST | `/api/mod/conversations/{conversation_id}/mute` | `{ok}` |
| `reddit.unmute_modmail_user` | POST | `/api/mod/conversations/{conversation_id}/unmute` | `{ok}` |
| `reddit.temp_ban_modmail_user` | POST | `/api/mod/conversations/{conversation_id}/temp_ban` | `{ok}` |
| `reddit.unban_modmail_user` | POST | `/api/mod/conversations/{conversation_id}/unban` | `{ok}` |
| `reddit.approve_modmail_user` | POST | `/api/mod/conversations/{conversation_id}/approve or /disapprove` | `{ok}` |
| `reddit.mark_modmail_read` | POST | `/api/mod/conversations/read or /unread` | `{ok}` |
| `reddit.bulk_read_modmail` | POST | `/api/mod/conversations/bulk/read` | `{conversation_ids[]}` |
| `reddit.get_modmail_unread_count` | GET | `/api/mod/conversations/unread/count` | `{counts}` |
| `reddit.list_modmail_subreddits` | GET | `/api/mod/conversations/subreddits` | `{subs[]}` |
| `reddit.get_modmail_user` | GET | `/api/mod/conversations/{conversation_id}/user` | `{user}` |
| `reddit.list_mod_notes` | GET | `/api/mod/notes` | `{notes[], before}` |
| `reddit.create_mod_note` | POST | `/api/mod/notes` | `{note}` |
| `reddit.delete_mod_note` | DELETE | `/api/mod/notes` | `{ok}` |
| `reddit.list_recent_mod_notes` | GET | `/api/mod/notes/recent` | `{notes[]}` |
| `reddit.set_reports_snoozed` | POST | `/api/snooze_reports or /api/unsnooze_reports` | `{ok}` |
| `reddit.report_user` | POST | `/api/report_user` | `{ok}` |
| `reddit.follow_post` | POST | `/api/follow_post` | `{ok}` |
| `reddit.mark_visited` | POST | `/api/store_visits` | `{ok}` |
| `reddit.get_users_by_id` | GET | `/api/user_data_by_account_ids` | `{users[]}` |
| `reddit.get_submit_text` | GET | `/r/{subreddit}/api/submit_text` | `{submit_text, submit_text_html}` |
| `reddit.autocomplete_subreddits` | GET | `/api/subreddit_autocomplete_v2` | `{subs[], users[]}` |
| `reddit.delete_subreddit_image` | POST | `/r/{subreddit}/api/delete_sr_{banner,header,icon,img}` | `{ok}` |
| `reddit.list_announcements` | GET | `/api/announcements/v1` | `{announcements[], after, before}` |
| `reddit.mark_announcements_read` | POST | `/api/announcements/v1/read or /read_all` | `{ok}` |
| `reddit.hide_announcements` | POST | `/api/announcements/v1/hide` | `{ok}` |
| `reddit.list_feed_filters` | GET | `/api/filter/user/{me}/f/{feed}` | `{subreddits[]}` |
| `reddit.add_feed_filter` | PUT | `/api/filter/user/{me}/f/{feed}/r/{subreddit}` | `{ok}` |
| `reddit.remove_feed_filter` | DELETE | `/api/filter/user/{me}/f/{feed}/r/{subreddit}` | `{ok}` |
| `reddit.list_emojis` | GET | `/api/v1/{subreddit}/emojis/all` | `{emojis[]}` |
| `reddit.delete_emoji` | DELETE | `/api/v1/{subreddit}/emoji/{name}` | `{ok}` |
| `reddit.update_emoji` | POST | `/api/v1/{subreddit}/emoji_permissions (merged with current)` | `{ok}` |
| `reddit.set_emoji_size` | POST | `/api/v1/{subreddit}/emoji_custom_size` | `{ok}` |
| `reddit.list_widgets` | GET | `/r/{subreddit}/api/widgets` | `{widgets[], layout}` |
| `reddit.create_text_widget` | POST | `/r/{subreddit}/api/widget (kind=textarea)` | `{widget}` |
| `reddit.create_community_list_widget` | POST | `/r/{subreddit}/api/widget (kind=community-list)` | `{widget}` |
| `reddit.create_post_flair_widget` | POST | `/r/{subreddit}/api/widget (kind=post-flair)` | `{widget}` |
| `reddit.create_calendar_widget` | POST | `/r/{subreddit}/api/widget (kind=calendar)` | `{widget}` |
| `reddit.create_button_widget` | POST | `/r/{subreddit}/api/widget (kind=button)` | `{widget}` |
| `reddit.create_menu_widget` | POST | `/r/{subreddit}/api/widget (kind=menu)` | `{widget}` |
| `reddit.update_widget` | PUT | `/r/{subreddit}/api/widget/{widget_id} (merged with current)` | `{widget}` |
| `reddit.delete_widget` | DELETE | `/r/{subreddit}/api/widget/{widget_id}` | `{ok}` |
| `reddit.reorder_widgets` | PATCH | `/r/{subreddit}/api/widget_order/sidebar` | `{ok}` |
| `reddit.list_collections` | GET | `/api/v1/collections/subreddit_collections` | `{collections[]}` |
| `reddit.get_collection` | GET | `/api/v1/collections/collection` | `{collection, posts[]}` |
| `reddit.follow_collection` | POST | `/api/v1/collections/follow_collection` | `{ok}` |
| `reddit.create_collection` | POST | `/api/v1/collections/create_collection` | `{collection}` |
| `reddit.update_collection` | POST | `/api/v1/collections/update_collection_{title,description,display_layout}` | `{ok}` |
| `reddit.delete_collection` | POST | `/api/v1/collections/delete_collection` | `{ok}` |
| `reddit.add_collection_post` | POST | `/api/v1/collections/add_post_to_collection` | `{ok}` |
| `reddit.remove_collection_post` | POST | `/api/v1/collections/remove_post_in_collection` | `{ok}` |
| `reddit.reorder_collection` | POST | `/api/v1/collections/reorder_collection` | `{ok}` |
| `reddit.get_live_now` | GET | `/api/live/happening_now` | `{thread}` |
| `reddit.get_live_threads` | GET | `/api/live/by_id/{names}` | `{threads[]}` |
| `reddit.get_live_thread` | GET | `/live/{thread_id}/about` | `{thread}` |
| `reddit.list_live_updates` | GET | `/live/{thread_id}` | `{updates[], after}` |
| `reddit.get_live_update` | GET | `/live/{thread_id}/updates/{update_id}` | `{update}` |
| `reddit.list_live_contributors` | GET | `/live/{thread_id}/contributors` | `{contributors[], invites[]}` |
| `reddit.list_live_discussions` | GET | `/live/{thread_id}/discussions` | `{posts[], after}` |
| `reddit.create_live_thread` | POST | `/api/live/create` | `{thread_id}` |
| `reddit.update_live_thread` | POST | `/api/live/{thread_id}/edit (merged with /about)` | `{ok}` |
| `reddit.post_live_update` | POST | `/api/live/{thread_id}/update` | `{ok}` |
| `reddit.close_live_thread` | POST | `/api/live/{thread_id}/close_thread` | `{ok}` |
| `reddit.delete_live_update` | POST | `/api/live/{thread_id}/delete_update` | `{ok}` |
| `reddit.strike_live_update` | POST | `/api/live/{thread_id}/strike_update` | `{ok}` |
| `reddit.invite_live_contributor` | POST | `/api/live/{thread_id}/invite_contributor` | `{ok}` |
| `reddit.accept_live_invite` | POST | `/api/live/{thread_id}/accept_contributor_invite` | `{ok}` |
| `reddit.leave_live_thread` | POST | `/api/live/{thread_id}/leave_contributor` | `{ok}` |
| `reddit.remove_live_contributor` | POST | `/api/live/{thread_id}/rm_contributor or /rm_contributor_invite` | `{ok}` |
| `reddit.set_live_contributor_permissions` | POST | `/api/live/{thread_id}/set_contributor_permissions` | `{ok}` |
| `reddit.report_live_thread` | POST | `/api/live/{thread_id}/report` | `{ok}` |
| `reddit.set_live_discussion_hidden` | POST | `/api/live/{thread_id}/hide_discussion or /unhide_discussion` | `{ok}` |

## Object shapes

### Subreddit (`subs[]`)

```json
{
  "name": "python",
  "display_name": "Python",
  "subscribers": 1200000,
  "over18": false,
  "url": "/r/python/"
}
```

### Post (`posts[]`, `results[]`, listing items with `kind: "t3"`)

```json
{
  "id": "abc123",
  "name": "t3_abc123",
  "title": "Hello",
  "author": "alice",
  "subreddit": "python",
  "permalink": "https://www.reddit.com/r/python/comments/abc123/hello/",
  "url": "https://example.com/article",
  "score": 42,
  "num_comments": 3,
  "created_utc": 1735680000,
  "selftext": "body markdown if is_self",
  "over_18": false,
  "stickied": false,
  "is_self": true
}
```

### Comment (`comments[]`, listing items with `kind: "t1"`)

```json
{
  "kind": "comment",
  "id": "c001",
  "name": "t1_c001",
  "author": "bob",
  "body": "nice post",
  "score": 5,
  "created_utc": 1735680300,
  "parent_id": "t3_abc123",
  "permalink": "https://www.reddit.com/r/python/comments/abc123/hello/c001/",
  "replies": []
}
```

Nested replies use the same shape, recursively. The Reddit API caps depth and
inserts placeholders for the rest:

```json
{
  "kind": "more",
  "id": "more1",
  "count": 12,
  "children": ["c002", "c003"]
}
```

These are surfaced as-is rather than auto-expanded — the agent decides whether
to spend an extra round-trip on `/api/morechildren`.

### Inbox item

```json
{
  "id": "m1",
  "name": "t4_m1",
  "kind": "message",
  "author": "bob",
  "subject": "hi",
  "body": "hello",
  "created_utc": 1735680400,
  "new": true,
  "context": "/r/foo/comments/...",
  "link_title": "linked post title (for comment replies)"
}
```

### Account (`users[]` from `reddit.list_users`, `user` from `reddit.get_user_about`)

```json
{
  "name": "bob",
  "id": "b1",
  "link_karma": 10,
  "comment_karma": 20,
  "total_karma": 30,
  "created_utc": 1620000000,
  "is_employee": false,
  "is_mod": true,
  "verified": true,
  "icon_img": "https://..."
}
```

### Relationship (`users[]` from friends, blocked, trusted lists)

```json
{"name": "bob", "id": "t2_b1", "date": 1620000000, "note": null}
```

### Multireddit (`multi`, `multis[]` from the multireddit capabilities)

```json
{
  "name": "hobbies",
  "display_name": "Hobbies",
  "path": "/user/alice/m/hobbies/",
  "description_md": "",
  "visibility": "private",
  "over_18": false,
  "created_utc": 1700000000,
  "subreddits": ["rust", "diy"]
}
```

Pass `path` back as `multipath`. A leading or trailing slash is accepted.

### Flair template (`templates[]`)

```json
{
  "id": "f1",
  "text": "Help",
  "text_editable": true,
  "type": "text",
  "background_color": "#ff4500",
  "text_color": "light",
  "mod_only": false
}
```

### Wiki revision (`revisions[]`)

```json
{"id": "rev1", "page": "index", "timestamp": 1700000000, "reason": "typo", "author": "mod", "hidden": false}
```

### Mod queue item (`items[]` from `reddit.list_mod_queue`)

A post or comment shape plus moderation fields:

```json
{"kind": "t3", "id": "abc123", "name": "t3_abc123", "num_reports": 2, "user_reports": [["spam", 2]], "mod_reports": [], "approved_by": null, "banned_by": null, "removal_reason": null}
```

### Mod action (`actions[]` from `reddit.list_mod_log`)

```json
{"id": "ModAction_1", "action": "removelink", "mod": "alice", "created_utc": 1700000000, "target_fullname": "t3_abc123", "target_author": "bob", "target_title": "Hello", "target_permalink": "/r/rust/comments/abc123/", "details": "remove", "description": null}
```

### Member (`members[]` from `reddit.list_subreddit_members`)

```json
{"name": "bob", "id": "t2_b1", "date": 1700000000, "note": "spam", "days_left": 3, "mod_permissions": null}
```

### Modmail conversation (`conversations[]`, `conversation`)

```json
{"id": "2gmz", "subject": "Ban appeal", "state": 1, "subreddit": "rust", "participant": "bob", "authors": ["bob", "alice"], "num_messages": 2, "is_internal": false, "is_highlighted": false, "is_auto": false, "last_updated": "2024-01-01T00:00:00Z", "last_unread": null}
```

Modmail messages (`messages[]`) are `{id, body_md, author, is_mod, is_hidden, is_internal, date}` in thread order.

### Mod note (`notes[]`, `note`)

```json
{"id": "ModNote_1", "type": "NOTE", "subreddit": "rust", "user": "bob", "operator": "alice", "created_at": 1700000000, "note": "watch", "label": "SPAM_WATCH", "reddit_id": null, "action": null, "details": null}
```

### Identity (`reddit.get_me`)

```json
{
  "name": "alice",
  "id": "u1",
  "link_karma": 100,
  "comment_karma": 50,
  "has_mail": true,
  "created_utc": 1620000000
}
```

`modhash` (Reddit's legacy CSRF token) and the `features` map are dropped via
`scrub.drop` before returning — `modhash` is usable against Reddit's
cookie-auth API surface and is a credential by any reasonable definition.

## Errors

| Status | Mapped code |
|---|---|
| 401 / 403 | `INVALID_TOKEN` (token refresh attempted upstream) |
| 404 | `NOT_FOUND` |
| 429 | `RATE_LIMITED` (retried with backoff) |
| 4xx (other) | `BAD_REQUEST` |
| 5xx / network | `UPSTREAM_ERROR` (retried with backoff) |

Reddit's form-based write endpoints (`/api/submit`, `/api/comment`,
`/api/compose`) return 200 with a `json.errors` array on validation failures;
those are surfaced as `BAD_REQUEST` with the upstream message.

## Fullname conventions

Reddit identifies things by `<kind>_<base36>`:

| Prefix | Kind |
|---|---|
| `t1_` | Comment |
| `t3_` | Post (link/self) |
| `t4_` | Message |
| `t5_` | Subreddit |
| `t2_` | Account |

`reddit.vote`, `reddit.save`, `reddit.comment` take **fullnames** (`t3_abc123`).
`reddit.read_post` takes the **bare base-36 id** (`abc123`). Don't conflate.
