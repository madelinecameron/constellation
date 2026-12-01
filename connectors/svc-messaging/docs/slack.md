# Slack Connector Spec

**Provider ID:** `slack`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowSlackOAuth` (Slack OAuth v2, bot token)

## Summary

Read and post in a Slack workspace as the Constellation app: channels, messages
and threads, DMs, reactions, pins, bookmarks, people and profiles, user
groups, files and remote files, canvases, Lists, calls, modals, AI
assistant threads and agent sessions, code channels, workflows, Work
Objects, Slack Connect and the app's Home tab.

## Auth

The backend requests the selected scopes as bot scopes and stores the bot
token (`xoxb-`) from `oauth.v2.access`. The adapter sends it as
`Authorization: Bearer <token>`. Every capability acts as the app's bot user,
so it only sees private channels and DMs it has been added to. Methods that
only accept user tokens (`search.*`, reminders, stars, profile and photo
edits, Slackbot skills, `admin.*`) are out of scope. So are methods that
need an app-level, configuration or Slack CLI token: socket mode, app
manifests, function distribution and trigger permissions, datastores,
activity logs, external auth and app icons.

## Capabilities

All calls are `POST https://slack.com/api/<method>`.

| Name | Description | Method | Scopes | Params | Destructive |
|---|---|---|---|---|---|
| `slack.get_me` | Get the workspace and bot identity behind the connection | `auth.test` | none | none | no |
| `slack.list_channels` | List channels in the workspace | `conversations.list` | `channels:read` | types, exclude_archived, limit, cursor | no |
| `slack.get_channel` | Get details for a channel | `conversations.info` | `channels:read` | channel_id* | no |
| `slack.create_channel` | Create a channel | `conversations.create` | `channels:manage` | name*, is_private | yes |
| `slack.list_messages` | List recent messages in a channel, newest first | `conversations.history` | `channels:history` | channel_id*, oldest, latest, limit, cursor | no |
| `slack.send_message` | Post a message to a channel or thread | `chat.postMessage` | `chat:write` | channel_id*, text, blocks, thread_ts, reply_broadcast, unfurl_links | yes |
| `slack.add_reaction` | Add an emoji reaction to a message | `reactions.add` | `reactions:write` | channel_id*, timestamp*, name* | yes |
| `slack.list_users` | List people in the workspace | `users.list` | `users:read` | limit, cursor | no |
| `slack.get_user` | Get a person's profile | `users.info` | `users:read` | user_id* | no |
| `slack.upload_file` | Upload a file and share it in a channel | `files.getUploadURLExternal, upload, files.completeUploadExternal` | `files:write` | channel_id*, filename*, content, content_base64, title, initial_comment, thread_ts | yes |
| `slack.update_message` | Edit a message the app posted | `chat.update` | `chat:write` | channel_id*, ts*, text, blocks, reply_broadcast | yes |
| `slack.delete_message` | Delete a message the app posted | `chat.delete` | `chat:write` | channel_id*, ts* | yes |
| `slack.get_permalink` | Get a shareable link to a message | `chat.getPermalink` | none | channel_id*, ts* | no |
| `slack.send_ephemeral` | Post a message only one person in a channel can see | `chat.postEphemeral` | `chat:write` | channel_id*, user_id*, text, blocks, thread_ts | yes |
| `slack.send_me_message` | Post a /me style status message to a channel | `chat.meMessage` | `chat:write` | channel_id*, text* | yes |
| `slack.schedule_message` | Schedule a message to post later (up to 120 days ahead) | `chat.scheduleMessage` | `chat:write` | channel_id*, post_at*, text, blocks, thread_ts, reply_broadcast | yes |
| `slack.list_scheduled_messages` | List messages the app has scheduled and not yet posted | `chat.scheduledMessages.list` | none | channel_id, oldest, latest, limit, cursor | no |
| `slack.delete_scheduled_message` | Cancel a scheduled message before it posts | `chat.deleteScheduledMessage` | `chat:write` | channel_id*, scheduled_message_id* | yes |
| `slack.list_replies` | List a thread's parent message and its replies, oldest first | `conversations.replies` | `channels:history` | channel_id*, ts*, oldest, latest, limit, cursor | no |
| `slack.list_channel_members` | List the user IDs of a channel's members | `conversations.members` | `channels:read` | channel_id*, limit, cursor | no |
| `slack.join_channel` | Add the app to a public channel | `conversations.join` | `channels:join` | channel_id* | yes |
| `slack.leave_channel` | Remove the app from a channel | `conversations.leave` | `channels:manage` | channel_id* | yes |
| `slack.invite_to_channel` | Invite people to a channel | `conversations.invite` | `channels:manage` | channel_id*, user_ids*, force | yes |
| `slack.remove_from_channel` | Remove a person from a channel | `conversations.kick` | `channels:manage` | channel_id*, user_id* | yes |
| `slack.archive_channel` | Archive a channel so no one can post in it; its history stays readable | `conversations.archive` | `channels:manage` | channel_id* | yes |
| `slack.unarchive_channel` | Restore an archived channel | `conversations.unarchive` | `channels:manage` | channel_id* | yes |
| `slack.rename_channel` | Change a channel's name; its ID and history stay the same | `conversations.rename` | `channels:manage` | channel_id*, name* | yes |
| `slack.set_channel_topic` | Set a channel's topic | `conversations.setTopic` | `channels:manage` | channel_id*, topic* | yes |
| `slack.set_channel_purpose` | Set a channel's description | `conversations.setPurpose` | `channels:manage` | channel_id*, purpose* | yes |
| `slack.open_conversation` | Open a direct message or group DM with people | `conversations.open` | `im:write` | user_ids* | yes |
| `slack.close_conversation` | Close a direct message or group DM | `conversations.close` | `im:write` | channel_id* | yes |
| `slack.mark_read` | Move the app's read cursor in a channel | `conversations.mark` | `channels:manage` | channel_id*, ts* | yes |
| `slack.remove_reaction` | Remove the app's emoji reaction from a message | `reactions.remove` | `reactions:write` | channel_id*, timestamp*, name* | yes |
| `slack.get_reactions` | Get the emoji reactions on a message and who added them | `reactions.get` | `reactions:read` | channel_id*, timestamp* | no |
| `slack.list_reactions` | List messages a person or the app has reacted to | `reactions.list` | `reactions:read` | user_id, limit, cursor | no |
| `slack.pin_message` | Pin a message to a channel | `pins.add` | `pins:write` | channel_id*, timestamp* | yes |
| `slack.unpin_message` | Unpin a message from a channel | `pins.remove` | `pins:write` | channel_id*, timestamp* | yes |
| `slack.list_pins` | List pinned messages and files in a channel | `pins.list` | `pins:read` | channel_id* | no |
| `slack.list_bookmarks` | List the bookmarks in a channel's header | `bookmarks.list` | `bookmarks:read` | channel_id* | no |
| `slack.add_bookmark` | Add a link bookmark to a channel | `bookmarks.add` | `bookmarks:write` | channel_id*, title*, link*, emoji | yes |
| `slack.edit_bookmark` | Change a channel bookmark's title, link or emoji | `bookmarks.edit` | `bookmarks:write` | channel_id*, bookmark_id*, title, link, emoji | yes |
| `slack.remove_bookmark` | Remove a bookmark from a channel | `bookmarks.remove` | `bookmarks:write` | channel_id*, bookmark_id* | yes |
| `slack.lookup_user_by_email` | Find a person by email address | `users.lookupByEmail` | `users:read.email` | email* | no |
| `slack.get_user_presence` | Check whether a person is active or away | `users.getPresence` | `users:read` | user_id* | no |
| `slack.get_user_profile` | Get a person's full profile, including status and custom fields | `users.profile.get` | `users.profile:read` | user_id | no |
| `slack.list_user_conversations` | List the channels a person or the app belongs to | `users.conversations` | `channels:read` | user_id, types, exclude_archived, limit, cursor | no |
| `slack.set_presence` | Set the app's presence to active (auto) or away | `users.setPresence` | `users:write` | presence* | yes |
| `slack.get_team` | Get the workspace's name, domain and icon | `team.info` | `team:read` | team_id | no |
| `slack.get_team_profile` | List the workspace's custom profile fields | `team.profile.get` | `users.profile:read` | visibility | no |
| `slack.list_teams` | List the workspaces the app is installed in | `auth.teams.list` | none | limit, cursor | no |
| `slack.get_bot` | Get details for a bot or integration | `bots.info` | `users:read` | bot_id* | no |
| `slack.list_emoji` | List the workspace's custom emoji | `emoji.list` | `emoji:read` | none | no |
| `slack.get_dnd_status` | Get a person's Do Not Disturb status | `dnd.info` | `dnd:read` | user_id | no |
| `slack.get_team_dnd_status` | Get the Do Not Disturb status of several people | `dnd.teamInfo` | `dnd:read` | user_ids* | no |
| `slack.list_files` | List files by channel, person, type or date, newest first, with name and link | `files.list` | `files:read` | channel_id, user_id, types, ts_from, ts_to, limit, page | no |
| `slack.get_file` | Get a file's type, size, owner, links and the channels it is shared in | `files.info` | `files:read` | file_id* | no |
| `slack.delete_file` | Delete a file the app uploaded | `files.delete` | `files:write` | file_id* | yes |
| `slack.list_usergroups` | List the workspace's user groups (@handles) | `usergroups.list` | `usergroups:read` | include_users, include_disabled | no |
| `slack.list_usergroup_members` | List the user IDs in a user group | `usergroups.users.list` | `usergroups:read` | usergroup_id*, include_disabled | no |
| `slack.create_usergroup` | Create a user group with a mentionable handle and default channels | `usergroups.create` | `usergroups:write` | name*, handle, description, channel_ids | yes |
| `slack.update_usergroup` | Change a user group's name, handle, description or channels | `usergroups.update` | `usergroups:write` | usergroup_id*, name, handle, description, channel_ids | yes |
| `slack.disable_usergroup` | Disable a user group so its handle stops notifying members; it can be re-enabled | `usergroups.disable` | `usergroups:write` | usergroup_id* | yes |
| `slack.enable_usergroup` | Re-enable a disabled user group | `usergroups.enable` | `usergroups:write` | usergroup_id* | yes |
| `slack.set_usergroup_members` | Replace the members of a user group | `usergroups.users.update` | `usergroups:write` | usergroup_id*, user_ids* | yes |
| `slack.publish_home_view` | Publish the app's Home tab for one person | `views.publish` | none | user_id*, blocks*, private_metadata, callback_id, hash | yes |
| `slack.create_canvas` | Create a standalone canvas | `canvases.create` | `canvases:write` | title, markdown, channel_id | yes |
| `slack.create_channel_canvas` | Create the canvas pinned to a channel's header | `conversations.canvases.create` | `canvases:write` | channel_id*, title, markdown | yes |
| `slack.edit_canvas` | Insert, replace or delete content in a canvas, or rename it | `canvases.edit` | `canvases:write` | canvas_id*, operation*, section_id, markdown | yes |
| `slack.delete_canvas` | Permanently delete a canvas and its content | `canvases.delete` | `canvases:write` | canvas_id* | yes |
| `slack.lookup_canvas_sections` | Find section IDs in a canvas by heading type or text | `canvases.sections.lookup` | `canvases:read` | canvas_id*, section_types, contains_text | no |
| `slack.set_canvas_access` | Share a canvas with channels or people | `canvases.access.set` | `canvases:write` | canvas_id*, access_level*, channel_ids, user_ids | yes |
| `slack.remove_canvas_access` | Stop sharing a canvas with channels or people | `canvases.access.delete` | `canvases:write` | canvas_id*, channel_ids, user_ids | yes |
| `slack.get_canvas_content` | Read a canvas's full content as Markdown or HTML | `canvases.getContent` | `canvases:read` | canvas_id*, content_type | no |
| `slack.start_stream` | Start a message whose text the app streams in over several calls | `chat.startStream` | `chat:write` | channel_id*, thread_ts, markdown_text, chunks, recipient_user_id, recipient_team_id, task_display_mode | yes |
| `slack.append_stream` | Add more text to a message started with start_stream | `chat.appendStream` | `chat:write` | channel_id*, ts*, markdown_text, chunks | yes |
| `slack.stop_stream` | Finish a streamed message, optionally adding final text and blocks | `chat.stopStream` | `chat:write` | channel_id*, ts*, markdown_text, chunks, blocks, metadata | yes |
| `slack.unfurl_links` | Attach custom link previews to URLs in a message | `chat.unfurl` | `links:write` | channel_id, ts, unfurl_id, source, unfurls, user_auth_required, user_auth_message, user_auth_url, user_auth_blocks | yes |
| `slack.set_assistant_status` | Show a status like 'is thinking...' in an AI assistant thread | `assistant.threads.setStatus` | `chat:write` | channel_id*, thread_ts*, status*, loading_messages | yes |
| `slack.set_assistant_prompts` | Set up to four suggested prompts in an AI assistant thread | `assistant.threads.setSuggestedPrompts` | `assistant:write` | channel_id*, thread_ts, prompts*, title | yes |
| `slack.set_assistant_title` | Set the title of an AI assistant thread | `assistant.threads.setTitle` | `assistant:write` | channel_id*, thread_ts*, title* | yes |
| `slack.open_view` | Open a modal for a person who just clicked or ran a command | `views.open` | none | view*, trigger_id, interactivity_pointer | yes |
| `slack.push_view` | Stack a new modal on top of an open one | `views.push` | none | view*, trigger_id, interactivity_pointer | yes |
| `slack.update_view` | Replace the content of an open modal | `views.update` | none | view*, view_id, external_id, hash | yes |
| `slack.add_call` | Register a call from your calling service so it can be posted in Slack | `calls.add` | `calls:write` | external_unique_id*, join_url*, created_by*, title, external_display_id, desktop_app_join_url, date_start, users | yes |
| `slack.get_call` | Get a registered call and its participants | `calls.info` | `calls:read` | call_id* | no |
| `slack.update_call` | Change a registered call's title or join links | `calls.update` | `calls:write` | call_id*, title, join_url, desktop_app_join_url | yes |
| `slack.end_call` | Mark a registered call as ended | `calls.end` | `calls:write` | call_id*, duration | yes |
| `slack.add_call_participants` | Add people to a registered call | `calls.participants.add` | `calls:write` | call_id*, users* | yes |
| `slack.remove_call_participants` | Remove people from a registered call | `calls.participants.remove` | `calls:write` | call_id*, users* | yes |
| `slack.list_remote_files` | List files from outside Slack that apps have added | `files.remote.list` | `remote_files:read` | channel_id, ts_from, ts_to, limit, cursor | no |
| `slack.get_remote_file` | Get details for a file from outside Slack | `files.remote.info` | `remote_files:read` | file_id, external_id | no |
| `slack.add_remote_file` | Add a file stored outside Slack so it can be shared in channels | `files.remote.add` | `remote_files:write` | external_id*, external_url*, title*, filetype | yes |
| `slack.update_remote_file` | Change a remote file's title, URL or type | `files.remote.update` | `remote_files:write` | file_id, external_id, title, external_url, filetype | yes |
| `slack.remove_remote_file` | Remove a remote file from Slack. The original file is untouched | `files.remote.remove` | `remote_files:write` | file_id, external_id | yes |
| `slack.share_remote_file` | Share a remote file in channels | `files.remote.share` | `remote_files:share` | file_id, external_id, channel_ids* | yes |
| `slack.get_team_billing` | Get the workspace's paid plan (free, pro, business+ or enterprise) | `team.billing.info` | `team.billing:read` | none | no |
| `slack.get_team_preferences` | Get workspace settings such as message edit window and posting rules | `team.preferences.list` | `team.preferences:read` | none | no |
| `slack.list_external_teams` | List the outside organizations connected through Slack Connect | `team.externalTeams.list` | `team:read`, `conversations.connect:manage` | connection_status, workspace_ids, sort_field, sort_direction, limit, cursor | no |
| `slack.disconnect_external_team` | Disconnect an outside organization from all Slack Connect channels | `team.externalTeams.disconnect` | `conversations.connect:manage` | team_id* | yes |
| `slack.create_list` | Create a List with its own columns, or copy an existing List | `slackLists.create` | `lists:write` | name*, description_blocks, schema, copy_from_list_id, include_copied_list_records, todo_mode | yes |
| `slack.update_list` | Rename a List or change its description or todo mode | `slackLists.update` | `lists:write` | list_id*, name, description_blocks, todo_mode | yes |
| `slack.list_list_items` | List the items (rows) in a List | `slackLists.items.list` | `lists:read` | list_id*, archived, include_list, limit, cursor | no |
| `slack.get_list_item` | Get one List item with its subtasks | `slackLists.items.info` | `lists:read` | list_id*, item_id* | no |
| `slack.create_list_item` | Add an item (row) to a List | `slackLists.items.create` | `lists:write` | list_id*, initial_fields, parent_item_id, duplicated_item_id | yes |
| `slack.update_list_items` | Set cell values in a List, optionally creating new rows | `slackLists.items.update` | `lists:write` | list_id*, cells* | yes |
| `slack.delete_list_item` | Delete an item from a List | `slackLists.items.delete` | `lists:write` | list_id*, item_id* | yes |
| `slack.delete_list_items` | Delete several items from a List | `slackLists.items.deleteMultiple` | `lists:write` | list_id*, item_ids* | yes |
| `slack.set_list_access` | Share a List with channels or people | `slackLists.access.set` | `lists:write` | list_id*, access_level*, channel_ids, user_ids | yes |
| `slack.remove_list_access` | Stop sharing a List with channels or people | `slackLists.access.delete` | `lists:write` | list_id*, channel_ids, user_ids | yes |
| `slack.start_list_export` | Start exporting a List as CSV or JSON | `slackLists.download.start` | `lists:read` | list_id*, format, include_archived, include_threads, include_attachments | no |
| `slack.get_list_export` | Check a List export and get its download link when done | `slackLists.download.get` | `lists:read` | list_id*, job_id*, format, include_archived, include_threads, include_attachments | no |
| `slack.send_connect_invite` | Invite someone outside the workspace to a channel through Slack Connect | `conversations.inviteShared` | `conversations.connect:write` | channel_id*, email, user_id, external_limited | yes |
| `slack.accept_connect_invite` | Accept a Slack Connect channel invite from another organization | `conversations.acceptSharedInvite` | `conversations.connect:write` | channel_name*, invite_id, channel_id, is_private, free_trial_accepted, team_id | yes |
| `slack.approve_connect_invite` | Approve an accepted Slack Connect invite that is waiting for an admin | `conversations.approveSharedInvite` | `conversations.connect:manage` | invite_id*, team_id | yes |
| `slack.decline_connect_invite` | Decline a Slack Connect invite that is waiting for an admin | `conversations.declineSharedInvite` | `conversations.connect:manage` | invite_id*, team_id | yes |
| `slack.list_connect_invites` | List incoming and outgoing Slack Connect channel invites | `conversations.listConnectInvites` | `conversations.connect:manage` | team_id, limit, cursor | no |
| `slack.set_external_invite_permissions` | Let an outside organization invite people to a shared channel, or stop it | `conversations.externalInvitePermissions.set` | `conversations.connect:manage` | channel_id*, team_id*, action* | yes |
| `slack.list_connect_invite_requests` | List requests from members to invite outside people, for admin review | `conversations.requestSharedInvite.list` | `conversations.connect:manage` | user_id, invite_ids, include_expired, include_approved, include_denied, limit, cursor | no |
| `slack.approve_connect_invite_request` | Approve a member's request to invite an outside person, sending the invite | `conversations.requestSharedInvite.approve` | `conversations.connect:manage` | invite_id*, channel_id, is_external_limited, message, replace_message | yes |
| `slack.deny_connect_invite_request` | Deny a member's request to invite an outside person | `conversations.requestSharedInvite.deny` | `conversations.connect:manage` | invite_id*, message | yes |
| `slack.complete_workflow_step` | Finish a custom workflow step the app runs and hand its outputs to the workflow | `functions.completeSuccess` | none | function_execution_id*, outputs* | yes |
| `slack.fail_workflow_step` | Mark a custom workflow step the app runs as failed, with a message for the user | `functions.completeError` | none | function_execution_id*, error* | yes |
| `slack.list_workflow_steps` | List the steps in a workflow that use a given function, across its versions | `functions.workflows.steps.list` | none | function_id*, workflow_id, workflow, workflow_app_id | no |
| `slack.export_form_responses` | Export a workflow form's responses; Slack sends the file in a direct message | `functions.workflows.steps.responses.export` | none | step_id*, workflow_id, workflow, workflow_app_id | yes |
| `slack.list_featured_workflows` | List the workflows featured in channels | `workflows.featured.list` | `bookmarks:read` | channel_ids* | no |
| `slack.add_featured_workflows` | Feature link-triggered workflows in a channel, next to the ones already there | `workflows.featured.add` | `bookmarks:write` | channel_id*, trigger_ids* | yes |
| `slack.remove_featured_workflows` | Stop featuring workflows in a channel | `workflows.featured.remove` | `bookmarks:write` | channel_id*, trigger_ids* | yes |
| `slack.set_featured_workflows` | Replace a channel's featured workflows; an empty list removes them all | `workflows.featured.set` | `bookmarks:write` | channel_id*, trigger_ids* | yes |
| `slack.set_agent_session_status` | Set an agent session's status in a thread or code channel, starting it if new | `agents.sessions.setStatus` | `chat:write` | status*, channel_id, thread_ts, title, initiator_user_id, icon_emoji, icon_url, username | yes |
| `slack.rename_agent_session` | Rename an agent session; for a code channel this renames the channel | `agents.sessions.rename` | `chat:write` | title*, channel_id, thread_ts | yes |
| `slack.create_code_channel` | Create a code channel for an agent session, linked to the message that started it | `agents.conversations.create` | `code_channels:manage` | name, origin_channel_id, origin_message_ts, session_id, is_private, team_id | yes |
| `slack.archive_code_channel` | Archive a code channel when its agent session is done | `agents.conversations.archive` | `code_channels:manage` | channel_id*, summary_message_ts | yes |
| `slack.get_code_channel_canvas` | Read a code channel canvas as Markdown, with its open comment threads | `agents.conversations.getCanvas` | `code_channels:manage` | channel_id*, canvas_id*, include_resolved | no |
| `slack.set_code_channel_canvas_content` | Replace a code channel canvas with new Markdown, keeping comments on unchanged parts | `agents.conversations.setCanvasContent` | `code_channels:manage` | channel_id*, canvas_id*, content* | yes |
| `slack.list_code_channel_views` | List the view tabs attached to a code channel | `agents.conversations.listViews` | `code_channels:manage` | channel_id* | no |
| `slack.set_code_channel_view` | Add or update a view tab in a code channel: HTML, a diff, blocks, a canvas or a PR | `agents.conversations.setView` | `code_channels:manage` | channel_id*, type, view_key, content, blocks, canvas_id, access_level, agent_content_hash, pr_url, base_branch, head_branch, name, csp_resource_domains | yes |
| `slack.remove_code_channel_view` | Remove a view tab from a code channel and delete its content | `agents.conversations.removeView` | `code_channels:manage` | channel_id*, view_key, view_id | yes |
| `slack.set_code_channel_commands` | Replace the slash commands the agent offers in a code channel | `agents.conversations.setCommands` | `code_channels:manage` | channel_id*, commands* | yes |
| `slack.set_code_channel_properties` | Set a code channel's context bar and other agent properties | `agents.conversations.setProperties` | `code_channels:manage` | channel_id*, context_bar_items, code_channel, agent_resource | yes |
| `slack.present_work_object_details` | Send the details shown in a Work Object's flexpane to the person who opened it | `entity.presentDetails` | none | trigger_id*, metadata, user_auth_required, user_auth_url, error | yes |
| `slack.present_work_object_comments` | Send the comments shown in a Work Object's flexpane to the person viewing it | `entity.presentComments` | none | trigger_id*, comments*, cursor, can_post_comment, delete_action_id, user_auth_required, user_auth_url, error | yes |
| `slack.acknowledge_work_object_comment` | Confirm to the person that your service saved, edited or deleted their comment | `entity.acknowledgeCommentAction` | none | trigger_id*, comment, error | yes |
| `slack.search_workspace` | Search messages, files, channels and people for a request a person just made | `assistant.search.context` | `search:read.public` | query*, action_token*, content_types, channel_types, term_clauses, modifiers, context_channel_id, after, before, sort, sort_dir, include_bots, include_deleted_users, include_context_messages, include_message_blocks, include_archived_channels, highlight, disable_semantic_search, limit, cursor | no |
| `slack.get_search_info` | Check whether the workspace supports AI (semantic) search | `assistant.search.info` | `search:read.public` | none | no |
| `slack.check_contact_discoverable` | Check whether an email belongs to someone you can find for Slack Connect | `users.discoverableContacts.lookup` | `conversations.connect:manage`, `team:read` | email* | no |
| `slack.map_enterprise_user_ids` | Map local user IDs to Enterprise organization IDs after a workspace migration | `migration.exchange` | `tokens.basic` | user_ids*, to_old, team_id | no |
| `slack.validate_blocks` | Check Block Kit blocks, a message or a view against Slack's schema before sending | `blocks.validate` | none | blocks, message, view | no |

\* required

Capabilities on private channels, DMs and group DMs need the matching
`groups:*`, `im:*` or `mpim:*` scope alongside the `channels:*` one listed.
Slack answers `missing_scope` otherwise, and the error names the scope.

`slack.get_permalink`, `slack.list_scheduled_messages`,
`slack.publish_home_view`, `slack.open_view`, `slack.push_view`,
`slack.update_view`, `slack.list_teams` and the workflow step
capabilities (`complete_workflow_step`, `fail_workflow_step`,
`list_workflow_steps`, `export_form_responses`), the Work Object
capabilities and `slack.validate_blocks` need no scope.
`slack.publish_home_view` needs the Home tab turned on in the Slack app
settings.

Some capabilities answer events or interactions the backend receives:
`slack.open_view` and `slack.push_view` need a `trigger_id` that is valid
for 3 seconds, `slack.unfurl_links` needs the IDs from a `link_shared`
event, and the `set_assistant_*` capabilities need the channel and thread
from an `assistant_thread_started` event. The streaming and assistant
capabilities need the "Agents & AI Apps" feature turned on in the Slack
app settings.

`slack.complete_workflow_step` and `slack.fail_workflow_step` answer a
`function_executed` event for a custom step the app defines; the
`function_execution_id` comes from that event. `slack.list_workflow_steps`
and `slack.export_form_responses` work on workflows the app can manage.
The export arrives as a direct message from Slackbot. Featured workflows
must use link triggers, and a channel holds up to 15.

Agent sessions live in a thread (pass `channel_id` and `thread_ts`) or a
code channel (pass only `channel_id`). The app must be a member of the
channel. `slack.create_code_channel` with an origin message invites that
message's author and posts a card in the origin conversation. Passing the
same `session_id` again returns the existing channel, so retries do not
create duplicates. A code channel holds up to 5 view tabs (one diff) and
10 slash commands across its agents. These methods need the "Agents & AI
Apps" feature turned on in the Slack app settings.

The Work Object capabilities answer events for links your app unfurls as
Work Objects: `slack.present_work_object_details` answers
`entity_details_requested`, `slack.present_work_object_comments` answers
`entity_comments_requested`, and `slack.acknowledge_work_object_comment`
confirms a comment post, edit or delete from the flexpane. They need no
scope, only the Work Objects feature in the Slack app settings.

`slack.search_workspace` is Slack's real-time search for AI apps. With a
bot token every call needs the `action_token` from the message event that
asked for it, so it only works while answering a person's request. It
returns up to 20 results per page, and Slack rate limits it to about 10
calls a minute per person. Results are projected to fixed fields per type.

`slack.validate_blocks` returns `valid: false` with Slack's `errors` list
(JSON pointer, code, message, constraint) instead of failing when the
payload is invalid. `slack.check_contact_discoverable` needs an Enterprise
plan. `slack.map_enterprise_user_ids` only works on workspaces that moved
into an Enterprise organization (`not_enterprise_team` otherwise).

`slack.end_call`, `slack.add_call_participants` and
`slack.remove_call_participants` return `warning` when Slack accepts the
call but reports a problem, such as `inactive_call` or `bad_users`.

## Scope options

| Scope | Default | Label | Capabilities |
|---|---|---|---|
| `chat:write` | yes | Send messages as the Constellation app | `send_message`, `update_message`, `delete_message`, `send_ephemeral`, `send_me_message`, `schedule_message`, `list_scheduled_messages`, `delete_scheduled_message`, `start_stream`, `append_stream`, `stop_stream`, `set_assistant_status`, `set_agent_session_status`, `rename_agent_session` |
| `chat:write.public` | no | Send messages to public channels the app hasn't been added to | `send_message`, `schedule_message` |
| `channels:read` | yes | View public channels | `list_channels`, `get_channel`, `list_channel_members`, `list_user_conversations` |
| `groups:read` | yes | View private channels the app has been added to | `list_channels`, `get_channel`, `list_channel_members`, `list_user_conversations` |
| `channels:history` | yes | Read messages in public channels | `list_messages`, `list_replies`, `get_permalink` |
| `groups:history` | no | Read messages in private channels the app has been added to | `list_messages`, `list_replies`, `get_permalink` |
| `channels:manage` | yes | Create and manage public channels (invite, remove, archive, rename) | `create_channel`, `leave_channel`, `invite_to_channel`, `remove_from_channel`, `archive_channel`, `unarchive_channel`, `rename_channel`, `set_channel_topic`, `set_channel_purpose`, `close_conversation`, `mark_read` |
| `groups:write` | no | Create and manage private channels (invite, remove, archive, rename) | `create_channel`, `leave_channel`, `invite_to_channel`, `remove_from_channel`, `archive_channel`, `unarchive_channel`, `rename_channel`, `set_channel_topic`, `set_channel_purpose`, `close_conversation`, `mark_read` |
| `users:read` | yes | View people in the workspace | `list_users`, `get_user`, `get_user_presence`, `get_bot` |
| `users:read.email` | no | View email addresses of people in the workspace | `list_users`, `get_user`, `lookup_user_by_email` |
| `reactions:write` | yes | Add and remove emoji reactions on messages | `add_reaction`, `remove_reaction` |
| `files:write` | yes | Upload files and delete files the app uploaded | `upload_file`, `delete_file` |
| `im:read` | no | View direct messages the app is in | `list_channels`, `get_channel`, `list_channel_members`, `list_user_conversations` |
| `mpim:read` | no | View group direct messages the app is in | `list_channels`, `get_channel`, `list_channel_members`, `list_user_conversations` |
| `im:history` | no | Read direct messages sent to the app | `list_messages`, `list_replies`, `get_permalink` |
| `mpim:history` | no | Read group direct messages the app is in | `list_messages`, `list_replies`, `get_permalink` |
| `im:write` | no | Start and close direct messages with people | `open_conversation`, `close_conversation`, `mark_read` |
| `mpim:write` | no | Start and close group direct messages | `open_conversation`, `close_conversation`, `mark_read` |
| `channels:join` | no | Join public channels | `join_channel` |
| `reactions:read` | no | View emoji reactions on messages | `get_reactions`, `list_reactions` |
| `pins:read` | no | View pinned messages | `list_pins` |
| `pins:write` | no | Pin and unpin messages | `pin_message`, `unpin_message` |
| `bookmarks:read` | no | View channel bookmarks and featured workflows | `list_bookmarks`, `list_featured_workflows` |
| `bookmarks:write` | no | Add, edit and remove channel bookmarks and featured workflows | `add_bookmark`, `edit_bookmark`, `remove_bookmark`, `add_featured_workflows`, `remove_featured_workflows`, `set_featured_workflows` |
| `users.profile:read` | no | View profile details of people in the workspace | `get_user_profile`, `get_team_profile` |
| `users:write` | no | Set the app's presence | `set_presence` |
| `team:read` | no | View the workspace name, domain and icon | `get_team`, `list_external_teams`, `check_contact_discoverable` |
| `emoji:read` | no | View custom emoji | `list_emoji` |
| `dnd:read` | no | View Do Not Disturb settings of people | `get_dnd_status`, `get_team_dnd_status` |
| `files:read` | no | View files shared in channels the app is in | `list_files`, `get_file` |
| `usergroups:read` | no | View user groups | `list_usergroups`, `list_usergroup_members` |
| `usergroups:write` | no | Create and manage user groups | `create_usergroup`, `update_usergroup`, `disable_usergroup`, `enable_usergroup`, `set_usergroup_members` |
| `canvases:read` | no | View canvas content and sections | `lookup_canvas_sections`, `get_canvas_content` |
| `canvases:write` | no | Create, edit and share canvases | `create_canvas`, `create_channel_canvas`, `edit_canvas`, `delete_canvas`, `set_canvas_access`, `remove_canvas_access` |
| `assistant:write` | no | Act as an AI assistant in Slack's assistant threads | `set_assistant_prompts`, `set_assistant_title` |
| `links:write` | no | Show custom previews for links to your service | `unfurl_links` |
| `calls:read` | no | View calls registered by the app | `get_call` |
| `calls:write` | no | Register and manage calls from your calling service | `add_call`, `update_call`, `end_call`, `add_call_participants`, `remove_call_participants` |
| `remote_files:read` | no | View remote files added by apps | `list_remote_files`, `get_remote_file` |
| `remote_files:write` | no | Add, edit and remove remote files | `add_remote_file`, `update_remote_file`, `remove_remote_file` |
| `remote_files:share` | no | Share remote files in channels | `share_remote_file` |
| `team.billing:read` | no | View the workspace's billing plan | `get_team_billing` |
| `team.preferences:read` | no | View workspace settings | `get_team_preferences` |
| `conversations.connect:manage` | no | Manage Slack Connect organizations and invites | `list_external_teams`, `disconnect_external_team`, `approve_connect_invite`, `decline_connect_invite`, `list_connect_invites`, `set_external_invite_permissions`, `list_connect_invite_requests`, `approve_connect_invite_request`, `deny_connect_invite_request`, `check_contact_discoverable` |
| `lists:read` | no | View Lists and their items | `list_list_items`, `get_list_item`, `start_list_export`, `get_list_export` |
| `lists:write` | no | Create, edit and share Lists | `create_list`, `update_list`, `create_list_item`, `update_list_items`, `delete_list_item`, `delete_list_items`, `set_list_access`, `remove_list_access` |
| `conversations.connect:write` | no | Send and accept Slack Connect channel invites | `send_connect_invite`, `accept_connect_invite` |
| `chat:write.customize` | no | Change the app's name and icon on agent sessions | `set_agent_session_status` |
| `code_channels:manage` | no | Create and run code channels for agent sessions | `create_code_channel`, `archive_code_channel`, `get_code_channel_canvas`, `set_code_channel_canvas_content`, `list_code_channel_views`, `set_code_channel_view`, `remove_code_channel_view`, `set_code_channel_commands`, `set_code_channel_properties` |
| `search:read.public` | no | Search messages and channels in public channels | `search_workspace`, `get_search_info` |
| `search:read.files` | no | Include files in search results | `search_workspace` |
| `search:read.users` | no | Include people in search results | `search_workspace` |
| `tokens.basic` | no | Map user IDs after a move to an Enterprise organization | `map_enterprise_user_ids` |

## Pagination

Cursor lists return `next_cursor` (null on the last page); pass it back as
`cursor`. List exports are two steps: `slack.start_list_export` returns a
`job_id`, then `slack.get_list_export` with the same options returns
`status` and, once `COMPLETED`, a `download_url` that needs the bot token. `slack.list_files` is page based: pass `page` and read `page`,
`pages` and `total`.

## Response shaping

Responses are projected to fixed fields. `slack.get_file`,
`slack.list_files` and the remote file capabilities drop
`permalink_public`, which carries the file's public-link secret.
`slack.get_team_preferences` returns only the scalar preference values.
Slack Connect invite lists keep only IDs, names and domains of the inviting
and accepting teams and people; profiles, emails inside profiles and the
invite's join `link` are dropped.

## Verify

`auth.test`, reported as `slack.get_me`. See `connector-slack/SCHEMA.md` for
the error mapping.
