# Slack Connector: Schema Notes

## Provider and auth

- **Provider ID:** `slack`
- **Auth flow:** `FlowSlackOAuth` (Slack OAuth v2). The backend sends the
  selected scopes as bot scopes (`scope=`, comma separated) and stores the
  top-level `access_token` from `oauth.v2.access`. That is the bot token
  (`xoxb-`). Bot tokens do not expire unless token rotation is turned on for
  the Slack app, so the backend does not refresh them.
- **Backend env vars:** `SLACK_CLIENT_ID`, `SLACK_CLIENT_SECRET`.

## Credentials shape

| Key | Required | Notes |
|---|---|---|
| `access_token` | yes | Bot token, sent as `Authorization: Bearer <token>` |
| `token_type` | no | Slack reports `bot`. Ignored. |

The connector reads no tokens from its environment.

## Scopes

Every capability lists the minimum bot scope it needs in `required_scopes`.
Some calls need an extra scope depending on their parameters. Slack then
returns `missing_scope`, which the adapter reports as `BAD_REQUEST` with the
scope that is needed:

| Capability | Extra scope | When |
|---|---|---|
| `slack.list_channels`, `slack.get_channel`, `slack.list_channel_members`, `slack.list_user_conversations` | `groups:read`, `im:read`, `mpim:read` | Private channels, DMs, group DMs |
| `slack.list_messages`, `slack.list_replies` | `groups:history`, `im:history`, `mpim:history` | Private channels, DMs, group DMs |
| `slack.create_channel` | `groups:write` | `is_private: true` |
| Channel management (`leave`, `invite`, `remove_from`, `archive`, `unarchive`, `rename`, `set_channel_topic`, `set_channel_purpose`, `mark_read`) | `groups:write` | Private channels |
| `slack.open_conversation`, `slack.close_conversation` | `mpim:write` | Group DMs |
| `slack.list_users`, `slack.get_user`, `slack.get_user_profile` | `users:read.email` | To include `email` |
| `slack.send_message`, `slack.schedule_message` | `chat:write.public` | Public channels the app is not in |
| `slack.set_agent_session_status` | `chat:write.customize` | `icon_emoji`, `icon_url` or `username` |
| `slack.search_workspace` | `search:read.files`, `search:read.users` | `content_types` includes `files` or `users` |

`slack.get_permalink`, `slack.list_scheduled_messages`, `slack.list_teams`,
`slack.publish_home_view`, `slack.open_view`, `slack.push_view`,
`slack.update_view`, `slack.complete_workflow_step`,
`slack.fail_workflow_step`, `slack.list_workflow_steps`,
`slack.export_form_responses`, `slack.validate_blocks` and the
`*_work_object_*` capabilities need no scope. The full capability and scope
table is in `docs/slack.md`.

The bot only sees private channels it was invited to, and must be a member
of a channel to read its history (`not_in_channel` otherwise).

## Error mapping

Slack returns HTTP 200 with `{"ok": false, "error": "<code>"}` for most
failures.

| Slack error | Code |
|---|---|
| `invalid_auth`, `not_authed`, `token_revoked`, `token_expired`, `account_inactive`, `no_such_token` | `INVALID_TOKEN` |
| `ratelimited`, HTTP 429 (after Retry-After retries) | `RATE_LIMITED` (retryable) |
| `channel_not_found`, `user_not_found`, `users_not_found`, `message_not_found`, `thread_not_found`, `file_not_found`, `bot_not_found`, `bookmark_not_found`, `canvas_not_found`, `no_such_subteam`, `team_not_found`, `invalid_scheduled_message_id`, `invalid_call_id`, `list_not_found`, `record_not_found`, `not_found`, `no_pin`, `no_reaction`, `not_pinned`, `function_execution_not_found`, `unknown_workflow_id`, `session_not_found`, `view_not_found` | `NOT_FOUND` |
| `internal_error`, `fatal_error`, `service_unavailable`, `request_timeout`, HTTP 5xx | `UPSTREAM_ERROR` (retryable) |
| anything else | `BAD_REQUEST` |

## Pagination

Cursor lists (`list_channels`, `list_messages`, `list_replies`, `list_users`,
`list_channel_members`, `list_user_conversations`, `list_reactions`,
`list_scheduled_messages`, `list_teams`, `list_remote_files`,
`list_external_teams`, `list_list_items`, `list_connect_invites`,
`list_connect_invite_requests`, `search_workspace`) return one page and a `next_cursor`
(null on the last page). Pass it back as `cursor`. `list_files` is page based:
pass `page` and read `page`, `pages` and `total`.

## Credential echo

`files.info`, `files.list` and the `files.remote.*` methods return
`permalink_public`, which embeds the file's `pub_secret`. The adapter's file
projections leave it out. Slack Connect invites carry a join `link`; the
invite projection leaves it and the people's profiles out.

## File upload

`slack.upload_file` uses `files.getUploadURLExternal`, a raw POST of the
bytes to the returned URL, then `files.completeUploadExternal`. The retired
`files.upload` method is not used.

## Verify

`verify()` calls `auth.test`, which needs no scope and changes nothing.
It reports `verified_capability_id: slack.get_me`.
