"""Slack Web API provider adapter (bot token auth).

Capability map:
    slack.get_me                   -> auth.test
    slack.list_channels            -> conversations.list
    slack.get_channel              -> conversations.info
    slack.create_channel           -> conversations.create
    slack.list_messages            -> conversations.history
    slack.send_message             -> chat.postMessage
    slack.add_reaction             -> reactions.add
    slack.list_users               -> users.list
    slack.get_user                 -> users.info
    slack.update_message           -> chat.update
    slack.delete_message           -> chat.delete
    slack.get_permalink            -> chat.getPermalink
    slack.send_ephemeral           -> chat.postEphemeral
    slack.send_me_message          -> chat.meMessage
    slack.schedule_message         -> chat.scheduleMessage
    slack.list_scheduled_messages  -> chat.scheduledMessages.list
    slack.delete_scheduled_message -> chat.deleteScheduledMessage
    slack.list_replies             -> conversations.replies
    slack.list_channel_members     -> conversations.members
    slack.join_channel             -> conversations.join
    slack.leave_channel            -> conversations.leave
    slack.invite_to_channel        -> conversations.invite
    slack.remove_from_channel      -> conversations.kick
    slack.archive_channel          -> conversations.archive
    slack.unarchive_channel        -> conversations.unarchive
    slack.rename_channel           -> conversations.rename
    slack.set_channel_topic        -> conversations.setTopic
    slack.set_channel_purpose      -> conversations.setPurpose
    slack.open_conversation        -> conversations.open
    slack.close_conversation       -> conversations.close
    slack.mark_read                -> conversations.mark
    slack.remove_reaction          -> reactions.remove
    slack.get_reactions            -> reactions.get
    slack.list_reactions           -> reactions.list
    slack.pin_message              -> pins.add
    slack.unpin_message            -> pins.remove
    slack.list_pins                -> pins.list
    slack.list_bookmarks           -> bookmarks.list
    slack.add_bookmark             -> bookmarks.add
    slack.edit_bookmark            -> bookmarks.edit
    slack.remove_bookmark          -> bookmarks.remove
    slack.lookup_user_by_email     -> users.lookupByEmail
    slack.get_user_presence        -> users.getPresence
    slack.get_user_profile         -> users.profile.get
    slack.list_user_conversations  -> users.conversations
    slack.set_presence             -> users.setPresence
    slack.get_team                 -> team.info
    slack.get_team_profile         -> team.profile.get
    slack.list_teams               -> auth.teams.list
    slack.get_bot                  -> bots.info
    slack.list_emoji               -> emoji.list
    slack.get_dnd_status           -> dnd.info
    slack.get_team_dnd_status      -> dnd.teamInfo
    slack.list_files               -> files.list
    slack.get_file                 -> files.info
    slack.delete_file              -> files.delete
    slack.list_usergroups          -> usergroups.list
    slack.list_usergroup_members   -> usergroups.users.list
    slack.create_usergroup         -> usergroups.create
    slack.update_usergroup         -> usergroups.update
    slack.disable_usergroup        -> usergroups.disable
    slack.enable_usergroup         -> usergroups.enable
    slack.set_usergroup_members    -> usergroups.users.update
    slack.publish_home_view        -> views.publish
    slack.create_canvas            -> canvases.create
    slack.create_channel_canvas    -> conversations.canvases.create
    slack.edit_canvas              -> canvases.edit
    slack.delete_canvas            -> canvases.delete
    slack.lookup_canvas_sections   -> canvases.sections.lookup
    slack.set_canvas_access        -> canvases.access.set
    slack.remove_canvas_access     -> canvases.access.delete
    slack.get_canvas_content       -> canvases.getContent
    slack.start_stream             -> chat.startStream
    slack.append_stream            -> chat.appendStream
    slack.stop_stream              -> chat.stopStream
    slack.unfurl_links             -> chat.unfurl
    slack.set_assistant_status     -> assistant.threads.setStatus
    slack.set_assistant_prompts    -> assistant.threads.setSuggestedPrompts
    slack.set_assistant_title      -> assistant.threads.setTitle
    slack.open_view                -> views.open
    slack.push_view                -> views.push
    slack.update_view              -> views.update
    slack.add_call                 -> calls.add
    slack.get_call                 -> calls.info
    slack.update_call              -> calls.update
    slack.end_call                 -> calls.end
    slack.add_call_participants    -> calls.participants.add
    slack.remove_call_participants -> calls.participants.remove
    slack.list_remote_files        -> files.remote.list
    slack.get_remote_file          -> files.remote.info
    slack.add_remote_file          -> files.remote.add
    slack.update_remote_file       -> files.remote.update
    slack.remove_remote_file       -> files.remote.remove
    slack.share_remote_file        -> files.remote.share
    slack.get_team_billing         -> team.billing.info
    slack.get_team_preferences     -> team.preferences.list
    slack.list_external_teams      -> team.externalTeams.list
    slack.disconnect_external_team -> team.externalTeams.disconnect
    slack.create_list              -> slackLists.create
    slack.update_list              -> slackLists.update
    slack.list_list_items          -> slackLists.items.list
    slack.get_list_item            -> slackLists.items.info
    slack.create_list_item         -> slackLists.items.create
    slack.update_list_items        -> slackLists.items.update
    slack.delete_list_item         -> slackLists.items.delete
    slack.delete_list_items        -> slackLists.items.deleteMultiple
    slack.set_list_access          -> slackLists.access.set
    slack.remove_list_access       -> slackLists.access.delete
    slack.start_list_export        -> slackLists.download.start
    slack.get_list_export          -> slackLists.download.get
    slack.send_connect_invite      -> conversations.inviteShared
    slack.accept_connect_invite    -> conversations.acceptSharedInvite
    slack.approve_connect_invite   -> conversations.approveSharedInvite
    slack.decline_connect_invite   -> conversations.declineSharedInvite
    slack.list_connect_invites     -> conversations.listConnectInvites
    slack.set_external_invite_permissions -> conversations.externalInvitePermissions.set
    slack.list_connect_invite_requests -> conversations.requestSharedInvite.list
    slack.approve_connect_invite_request -> conversations.requestSharedInvite.approve
    slack.deny_connect_invite_request -> conversations.requestSharedInvite.deny
    slack.complete_workflow_step   -> functions.completeSuccess
    slack.fail_workflow_step       -> functions.completeError
    slack.list_workflow_steps      -> functions.workflows.steps.list
    slack.export_form_responses    -> functions.workflows.steps.responses.export
    slack.list_featured_workflows  -> workflows.featured.list
    slack.add_featured_workflows   -> workflows.featured.add
    slack.remove_featured_workflows -> workflows.featured.remove
    slack.set_featured_workflows   -> workflows.featured.set
    slack.set_agent_session_status -> agents.sessions.setStatus
    slack.rename_agent_session     -> agents.sessions.rename
    slack.create_code_channel      -> agents.conversations.create
    slack.archive_code_channel     -> agents.conversations.archive
    slack.get_code_channel_canvas  -> agents.conversations.getCanvas
    slack.set_code_channel_canvas_content -> agents.conversations.setCanvasContent
    slack.list_code_channel_views  -> agents.conversations.listViews
    slack.set_code_channel_view    -> agents.conversations.setView
    slack.remove_code_channel_view -> agents.conversations.removeView
    slack.set_code_channel_commands -> agents.conversations.setCommands
    slack.set_code_channel_properties -> agents.conversations.setProperties
    slack.present_work_object_details -> entity.presentDetails
    slack.present_work_object_comments -> entity.presentComments
    slack.acknowledge_work_object_comment -> entity.acknowledgeCommentAction
    slack.search_workspace         -> assistant.search.context
    slack.get_search_info          -> assistant.search.info
    slack.check_contact_discoverable -> users.discoverableContacts.lookup
    slack.map_enterprise_user_ids  -> migration.exchange
    slack.validate_blocks          -> blocks.validate
    slack.upload_file              -> files.getUploadURLExternal, POST to the
                                      upload URL, files.completeUploadExternal

Notes:
    - Auth: ``Authorization: Bearer <access_token>`` on every Web API call.
      The token is the bot token the backend stored from oauth.v2.access and
      passes inline on each request. Slack reports ``token_type: "bot"``,
      which is not an HTTP auth scheme, so it is ignored.
    - Slack answers most failures with HTTP 200 and ``{"ok": false,
      "error": "<code>"}``.
    - The backend gives a connector 8s per call, so nothing is retried here
      and every request in one call shares a 7s budget. HTTP 429 comes back
      as RATE_LIMITED straight away with Slack's Retry-After in the message.
      Retrying chat.postMessage or the upload calls could also post twice,
      since Slack has no idempotency key.
    - Responses are projected to a fixed set of fields, so nothing
      credential-like from Slack's objects is passed through.
"""

import base64
import binascii
import json
import time
from typing import Any, Optional

import requests

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NETWORK_ERROR,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)

API_BASE = "https://slack.com/api"

_INVALID_TOKEN_ERRORS = {
    "not_authed",
    "invalid_auth",
    "account_inactive",
    "token_revoked",
    "token_expired",
    "no_such_token",
}
_NOT_FOUND_ERRORS = {
    "channel_not_found",
    "user_not_found",
    "users_not_found",
    "message_not_found",
    "thread_not_found",
    "file_not_found",
    "bot_not_found",
    "bookmark_not_found",
    "canvas_not_found",
    "no_such_subteam",
    "team_not_found",
    "invalid_scheduled_message_id",
    "invalid_call_id",
    "list_not_found",
    "record_not_found",
    "not_found",
    "no_pin",
    "no_reaction",
    "not_pinned",
    "function_execution_not_found",
    "unknown_workflow_id",
    "session_not_found",
    "view_not_found",
}
_UPSTREAM_ERRORS = {
    "internal_error",
    "fatal_error",
    "service_unavailable",
    "request_timeout",
}

_MAX_PAGE = 200
_CALL_BUDGET = 7.0


class _SlackHTTP(HTTPClient):
    def _classify_response(self, resp, extra_ok=None):
        if resp.status_code == 429:
            message = "rate limit exceeded"
            retry_after = resp.headers.get("Retry-After")
            if retry_after:
                message += f" (retry after {retry_after}s)"
            return ExecutionError(RATE_LIMITED, message, retryable=True)
        return super()._classify_response(resp, extra_ok)


class SlackAdapter:
    def __init__(self, session: Optional[requests.Session] = None):
        self._session = session

    def _http(self) -> HTTPClient:
        return _SlackHTTP(base_url=API_BASE, session=self._session, max_retries=0)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "slack.get_me": self._get_me,
            "slack.list_channels": self._list_channels,
            "slack.get_channel": self._get_channel,
            "slack.create_channel": self._create_channel,
            "slack.list_messages": self._list_messages,
            "slack.send_message": self._send_message,
            "slack.add_reaction": self._add_reaction,
            "slack.list_users": self._list_users,
            "slack.get_user": self._get_user,
            "slack.upload_file": self._upload_file,
            "slack.update_message": self._update_message,
            "slack.delete_message": self._delete_message,
            "slack.get_permalink": self._get_permalink,
            "slack.send_ephemeral": self._send_ephemeral,
            "slack.send_me_message": self._send_me_message,
            "slack.schedule_message": self._schedule_message,
            "slack.list_scheduled_messages": self._list_scheduled_messages,
            "slack.delete_scheduled_message": self._delete_scheduled_message,
            "slack.list_replies": self._list_replies,
            "slack.list_channel_members": self._list_channel_members,
            "slack.join_channel": self._join_channel,
            "slack.leave_channel": self._leave_channel,
            "slack.invite_to_channel": self._invite_to_channel,
            "slack.remove_from_channel": self._remove_from_channel,
            "slack.archive_channel": self._archive_channel,
            "slack.unarchive_channel": self._unarchive_channel,
            "slack.rename_channel": self._rename_channel,
            "slack.set_channel_topic": self._set_channel_topic,
            "slack.set_channel_purpose": self._set_channel_purpose,
            "slack.open_conversation": self._open_conversation,
            "slack.close_conversation": self._close_conversation,
            "slack.mark_read": self._mark_read,
            "slack.remove_reaction": self._remove_reaction,
            "slack.get_reactions": self._get_reactions,
            "slack.list_reactions": self._list_reactions,
            "slack.pin_message": self._pin_message,
            "slack.unpin_message": self._unpin_message,
            "slack.list_pins": self._list_pins,
            "slack.list_bookmarks": self._list_bookmarks,
            "slack.add_bookmark": self._add_bookmark,
            "slack.edit_bookmark": self._edit_bookmark,
            "slack.remove_bookmark": self._remove_bookmark,
            "slack.lookup_user_by_email": self._lookup_user_by_email,
            "slack.get_user_presence": self._get_user_presence,
            "slack.get_user_profile": self._get_user_profile,
            "slack.list_user_conversations": self._list_user_conversations,
            "slack.set_presence": self._set_presence,
            "slack.get_team": self._get_team,
            "slack.get_team_profile": self._get_team_profile,
            "slack.list_teams": self._list_teams,
            "slack.get_bot": self._get_bot,
            "slack.list_emoji": self._list_emoji,
            "slack.get_dnd_status": self._get_dnd_status,
            "slack.get_team_dnd_status": self._get_team_dnd_status,
            "slack.list_files": self._list_files,
            "slack.get_file": self._get_file,
            "slack.delete_file": self._delete_file,
            "slack.list_usergroups": self._list_usergroups,
            "slack.list_usergroup_members": self._list_usergroup_members,
            "slack.create_usergroup": self._create_usergroup,
            "slack.update_usergroup": self._update_usergroup,
            "slack.disable_usergroup": self._disable_usergroup,
            "slack.enable_usergroup": self._enable_usergroup,
            "slack.set_usergroup_members": self._set_usergroup_members,
            "slack.publish_home_view": self._publish_home_view,
            "slack.create_canvas": self._create_canvas,
            "slack.create_channel_canvas": self._create_channel_canvas,
            "slack.edit_canvas": self._edit_canvas,
            "slack.delete_canvas": self._delete_canvas,
            "slack.lookup_canvas_sections": self._lookup_canvas_sections,
            "slack.set_canvas_access": self._set_canvas_access,
            "slack.remove_canvas_access": self._remove_canvas_access,
            "slack.get_canvas_content": self._get_canvas_content,
            "slack.start_stream": self._start_stream,
            "slack.append_stream": self._append_stream,
            "slack.stop_stream": self._stop_stream,
            "slack.unfurl_links": self._unfurl_links,
            "slack.set_assistant_status": self._set_assistant_status,
            "slack.set_assistant_prompts": self._set_assistant_prompts,
            "slack.set_assistant_title": self._set_assistant_title,
            "slack.open_view": self._open_view,
            "slack.push_view": self._push_view,
            "slack.update_view": self._update_view,
            "slack.add_call": self._add_call,
            "slack.get_call": self._get_call,
            "slack.update_call": self._update_call,
            "slack.end_call": self._end_call,
            "slack.add_call_participants": self._add_call_participants,
            "slack.remove_call_participants": self._remove_call_participants,
            "slack.list_remote_files": self._list_remote_files,
            "slack.get_remote_file": self._get_remote_file,
            "slack.add_remote_file": self._add_remote_file,
            "slack.update_remote_file": self._update_remote_file,
            "slack.remove_remote_file": self._remove_remote_file,
            "slack.share_remote_file": self._share_remote_file,
            "slack.get_team_billing": self._get_team_billing,
            "slack.get_team_preferences": self._get_team_preferences,
            "slack.list_external_teams": self._list_external_teams,
            "slack.disconnect_external_team": self._disconnect_external_team,
            "slack.create_list": self._create_list,
            "slack.update_list": self._update_list,
            "slack.list_list_items": self._list_list_items,
            "slack.get_list_item": self._get_list_item,
            "slack.create_list_item": self._create_list_item,
            "slack.update_list_items": self._update_list_items,
            "slack.delete_list_item": self._delete_list_item,
            "slack.delete_list_items": self._delete_list_items,
            "slack.set_list_access": self._set_list_access,
            "slack.remove_list_access": self._remove_list_access,
            "slack.start_list_export": self._start_list_export,
            "slack.get_list_export": self._get_list_export,
            "slack.send_connect_invite": self._send_connect_invite,
            "slack.accept_connect_invite": self._accept_connect_invite,
            "slack.approve_connect_invite": self._approve_connect_invite,
            "slack.decline_connect_invite": self._decline_connect_invite,
            "slack.list_connect_invites": self._list_connect_invites,
            "slack.set_external_invite_permissions": self._set_external_invite_permissions,
            "slack.list_connect_invite_requests": self._list_connect_invite_requests,
            "slack.approve_connect_invite_request": self._approve_connect_invite_request,
            "slack.deny_connect_invite_request": self._deny_connect_invite_request,
            "slack.complete_workflow_step": self._complete_workflow_step,
            "slack.fail_workflow_step": self._fail_workflow_step,
            "slack.list_workflow_steps": self._list_workflow_steps,
            "slack.export_form_responses": self._export_form_responses,
            "slack.list_featured_workflows": self._list_featured_workflows,
            "slack.add_featured_workflows": self._add_featured_workflows,
            "slack.remove_featured_workflows": self._remove_featured_workflows,
            "slack.set_featured_workflows": self._set_featured_workflows,
            "slack.set_agent_session_status": self._set_agent_session_status,
            "slack.rename_agent_session": self._rename_agent_session,
            "slack.create_code_channel": self._create_code_channel,
            "slack.archive_code_channel": self._archive_code_channel,
            "slack.get_code_channel_canvas": self._get_code_channel_canvas,
            "slack.set_code_channel_canvas_content": self._set_code_channel_canvas_content,
            "slack.list_code_channel_views": self._list_code_channel_views,
            "slack.set_code_channel_view": self._set_code_channel_view,
            "slack.remove_code_channel_view": self._remove_code_channel_view,
            "slack.set_code_channel_commands": self._set_code_channel_commands,
            "slack.set_code_channel_properties": self._set_code_channel_properties,
            "slack.present_work_object_details": self._present_work_object_details,
            "slack.present_work_object_comments": self._present_work_object_comments,
            "slack.acknowledge_work_object_comment": self._acknowledge_work_object_comment,
            "slack.search_workspace": self._search_workspace,
            "slack.get_search_info": self._get_search_info,
            "slack.check_contact_discoverable": self._check_contact_discoverable,
            "slack.map_enterprise_user_ids": self._map_enterprise_user_ids,
            "slack.validate_blocks": self._validate_blocks,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params or {}, _Client(self._http(), credentials))

    def verify(self, credentials: dict) -> dict:
        capability_id = "slack.get_me"
        if not (credentials or {}).get("access_token"):
            return {
                "verified": False,
                "upstream_error": "missing access_token in credentials",
                "verified_capability_id": capability_id,
                "error_code": INVALID_TOKEN,
            }
        try:
            _Client(self._http(), credentials).call("auth.test")
        except ExecutionError as e:
            if isinstance(e.__cause__, (requests.ConnectionError, requests.Timeout)):
                code = NETWORK_ERROR
            elif e.code in (INVALID_TOKEN, RATE_LIMITED):
                code = e.code
            else:
                code = UPSTREAM_ERROR
            return {
                "verified": False,
                "upstream_error": e.message,
                "verified_capability_id": capability_id,
                "error_code": code,
            }
        return {
            "verified": True,
            "upstream_error": "",
            "verified_capability_id": capability_id,
            "error_code": "",
        }

    # -- Identity -------------------------------------------------------------

    def _get_me(self, params: dict, client: "_Client") -> dict:
        r = client.call("auth.test")
        return {
            "team_id": r.get("team_id"),
            "team": r.get("team"),
            "url": r.get("url"),
            "user_id": r.get("user_id"),
            "user": r.get("user"),
            "bot_id": r.get("bot_id"),
            "is_enterprise_install": r.get("is_enterprise_install", False),
        }

    # -- Channels -------------------------------------------------------------

    def _list_channels(self, params: dict, client: "_Client") -> dict:
        types = params.get("types") or ["public_channel"]
        if isinstance(types, str):
            types = [t.strip() for t in types.split(",") if t.strip()]
        form = {
            "types": ",".join(types),
            "exclude_archived": _bool(params.get("exclude_archived", True)),
            "limit": _limit(params),
        }
        if params.get("cursor"):
            form["cursor"] = params["cursor"]
        r = client.call("conversations.list", form=form)
        return {
            "channels": [_channel(c) for c in r.get("channels") or []],
            "next_cursor": _next_cursor(r),
        }

    def _get_channel(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        r = client.call(
            "conversations.info",
            form={"channel": channel_id, "include_num_members": "true"},
        )
        return {"channel": _channel(r.get("channel") or {})}

    def _create_channel(self, params: dict, client: "_Client") -> dict:
        name = _required(params, "name")
        r = client.call(
            "conversations.create",
            json_body={"name": name, "is_private": bool(params.get("is_private"))},
        )
        return {"channel": _channel(r.get("channel") or {})}

    # -- Messages -------------------------------------------------------------

    def _list_messages(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        form = {"channel": channel_id, "limit": _limit(params)}
        for key in ("oldest", "latest", "cursor"):
            if params.get(key):
                form[key] = str(params[key])
        r = client.call("conversations.history", form=form)
        return {
            "messages": [_message(m) for m in r.get("messages") or []],
            "has_more": bool(r.get("has_more")),
            "next_cursor": _next_cursor(r),
        }

    def _send_message(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        if not params.get("text") and not params.get("blocks"):
            raise ExecutionError(BAD_REQUEST, "text or blocks is required")
        body: dict[str, Any] = {"channel": channel_id}
        for key in ("text", "blocks", "thread_ts"):
            if params.get(key):
                body[key] = params[key]
        for key in ("reply_broadcast", "unfurl_links"):
            if params.get(key) is not None:
                body[key] = bool(params[key])
        r = client.call("chat.postMessage", json_body=body)
        return {
            "channel": r.get("channel"),
            "ts": r.get("ts"),
            "message": _message(r.get("message") or {}),
        }

    def _add_reaction(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        timestamp = _required(params, "timestamp")
        name = _required(params, "name").strip(":")
        client.call(
            "reactions.add",
            json_body={"channel": channel_id, "timestamp": timestamp, "name": name},
        )
        return {"ok": True}

    # -- Users ----------------------------------------------------------------

    def _list_users(self, params: dict, client: "_Client") -> dict:
        form = {"limit": _limit(params)}
        if params.get("cursor"):
            form["cursor"] = params["cursor"]
        r = client.call("users.list", form=form)
        return {
            "users": [_user(u) for u in r.get("members") or []],
            "next_cursor": _next_cursor(r),
        }

    def _get_user(self, params: dict, client: "_Client") -> dict:
        user_id = _required(params, "user_id")
        r = client.call("users.info", form={"user": user_id})
        return {"user": _user(r.get("user") or {})}

    # -- Files ----------------------------------------------------------------

    def _upload_file(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        filename = _required(params, "filename")
        data = _file_bytes(params)

        target = client.call(
            "files.getUploadURLExternal",
            form={"filename": filename, "length": str(len(data))},
        )
        upload_url = target.get("upload_url")
        file_id = target.get("file_id")
        if not upload_url or not file_id:
            raise ExecutionError(
                UPSTREAM_ERROR, "files.getUploadURLExternal: missing upload_url"
            )

        client.post(
            upload_url,
            data=data,
            headers={"Content-Type": "application/octet-stream"},
        )

        form = {
            "files": json.dumps(
                [{"id": file_id, "title": params.get("title") or filename}]
            ),
            "channel_id": channel_id,
        }
        for key in ("initial_comment", "thread_ts"):
            if params.get(key):
                form[key] = params[key]
        r = client.call("files.completeUploadExternal", form=form)
        return {"files": [_file(f) for f in r.get("files") or []]}

    # -- Message lifecycle ----------------------------------------------------

    def _update_message(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        ts = _required(params, "ts")
        if not params.get("text") and not params.get("blocks"):
            raise ExecutionError(BAD_REQUEST, "text or blocks is required")
        body: dict[str, Any] = {"channel": channel_id, "ts": ts}
        for key in ("text", "blocks"):
            if params.get(key):
                body[key] = params[key]
        if params.get("reply_broadcast") is not None:
            body["reply_broadcast"] = bool(params["reply_broadcast"])
        r = client.call("chat.update", json_body=body)
        return {
            "channel": r.get("channel"),
            "ts": r.get("ts"),
            "text": r.get("text", ""),
        }

    def _delete_message(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        ts = _required(params, "ts")
        r = client.call("chat.delete", json_body={"channel": channel_id, "ts": ts})
        return {"channel": r.get("channel"), "ts": r.get("ts")}

    def _get_permalink(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        ts = _required(params, "ts")
        r = client.call(
            "chat.getPermalink", form={"channel": channel_id, "message_ts": ts}
        )
        return {"channel": r.get("channel"), "permalink": r.get("permalink")}

    def _send_ephemeral(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        user_id = _required(params, "user_id")
        if not params.get("text") and not params.get("blocks"):
            raise ExecutionError(BAD_REQUEST, "text or blocks is required")
        body: dict[str, Any] = {"channel": channel_id, "user": user_id}
        for key in ("text", "blocks", "thread_ts"):
            if params.get(key):
                body[key] = params[key]
        r = client.call("chat.postEphemeral", json_body=body)
        return {"message_ts": r.get("message_ts")}

    def _send_me_message(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        text = _required(params, "text")
        r = client.call(
            "chat.meMessage", json_body={"channel": channel_id, "text": text}
        )
        return {"channel": r.get("channel"), "ts": r.get("ts")}

    def _schedule_message(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        post_at = _int(params, "post_at", required=True)
        if not params.get("text") and not params.get("blocks"):
            raise ExecutionError(BAD_REQUEST, "text or blocks is required")
        body: dict[str, Any] = {"channel": channel_id, "post_at": post_at}
        for key in ("text", "blocks", "thread_ts"):
            if params.get(key):
                body[key] = params[key]
        if params.get("reply_broadcast") is not None:
            body["reply_broadcast"] = bool(params["reply_broadcast"])
        r = client.call("chat.scheduleMessage", json_body=body)
        return {
            "channel": r.get("channel"),
            "scheduled_message_id": r.get("scheduled_message_id"),
            "post_at": r.get("post_at"),
        }

    def _list_scheduled_messages(self, params: dict, client: "_Client") -> dict:
        form = {"limit": _limit(params)}
        if params.get("channel_id"):
            form["channel"] = params["channel_id"]
        for key in ("oldest", "latest", "cursor"):
            if params.get(key):
                form[key] = str(params[key])
        r = client.call("chat.scheduledMessages.list", form=form)
        return {
            "scheduled_messages": [
                {
                    "id": m.get("id"),
                    "channel_id": m.get("channel_id"),
                    "post_at": m.get("post_at"),
                    "date_created": m.get("date_created"),
                    "text": m.get("text", ""),
                }
                for m in r.get("scheduled_messages") or []
            ],
            "next_cursor": _next_cursor(r),
        }

    def _delete_scheduled_message(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        message_id = params.get("scheduled_message_id")
        if isinstance(message_id, int) and not isinstance(message_id, bool):
            message_id = str(message_id)
        if not message_id or not isinstance(message_id, str):
            raise ExecutionError(BAD_REQUEST, "scheduled_message_id is required")
        client.call(
            "chat.deleteScheduledMessage",
            json_body={"channel": channel_id, "scheduled_message_id": message_id},
        )
        return {"ok": True}

    def _list_replies(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        ts = _required(params, "ts")
        form = {"channel": channel_id, "ts": ts, "limit": _limit(params)}
        for key in ("oldest", "latest", "cursor"):
            if params.get(key):
                form[key] = str(params[key])
        r = client.call("conversations.replies", form=form)
        return {
            "messages": [_message(m) for m in r.get("messages") or []],
            "has_more": bool(r.get("has_more")),
            "next_cursor": _next_cursor(r),
        }

    # -- Channel management ---------------------------------------------------

    def _list_channel_members(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        form = {"channel": channel_id, "limit": _limit(params)}
        if params.get("cursor"):
            form["cursor"] = params["cursor"]
        r = client.call("conversations.members", form=form)
        return {"members": r.get("members") or [], "next_cursor": _next_cursor(r)}

    def _join_channel(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        r = client.call("conversations.join", form={"channel": channel_id})
        return {"channel": _channel(r.get("channel") or {})}

    def _leave_channel(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        r = client.call("conversations.leave", form={"channel": channel_id})
        return {"ok": True, "not_in_channel": bool(r.get("not_in_channel"))}

    def _invite_to_channel(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        form = {"channel": channel_id, "users": _id_list(params, "user_ids")}
        if params.get("force") is not None:
            form["force"] = _bool(params["force"])
        r = client.call("conversations.invite", form=form)
        return {"channel": _channel(r.get("channel") or {})}

    def _remove_from_channel(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        user_id = _required(params, "user_id")
        client.call("conversations.kick", form={"channel": channel_id, "user": user_id})
        return {"ok": True}

    def _archive_channel(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        client.call("conversations.archive", form={"channel": channel_id})
        return {"ok": True}

    def _unarchive_channel(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        client.call("conversations.unarchive", form={"channel": channel_id})
        return {"ok": True}

    def _rename_channel(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        name = _required(params, "name")
        r = client.call(
            "conversations.rename", form={"channel": channel_id, "name": name}
        )
        return {"channel": _channel(r.get("channel") or {})}

    def _set_channel_topic(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        topic = _string(params, "topic")
        r = client.call(
            "conversations.setTopic", form={"channel": channel_id, "topic": topic}
        )
        return {"channel": _channel(r.get("channel") or {})}

    def _set_channel_purpose(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        purpose = _string(params, "purpose")
        r = client.call(
            "conversations.setPurpose",
            form={"channel": channel_id, "purpose": purpose},
        )
        return {"channel": _channel(r.get("channel") or {})}

    def _open_conversation(self, params: dict, client: "_Client") -> dict:
        users = _id_list(params, "user_ids")
        if len(users.split(",")) > 8:
            raise ExecutionError(BAD_REQUEST, "user_ids takes at most 8 users")
        r = client.call(
            "conversations.open", form={"users": users, "return_im": "true"}
        )
        channel = r.get("channel") or {}
        return {
            "channel_id": channel.get("id"),
            "already_open": bool(r.get("already_open")),
        }

    def _close_conversation(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        r = client.call("conversations.close", form={"channel": channel_id})
        return {"ok": True, "already_closed": bool(r.get("already_closed"))}

    def _mark_read(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        ts = _required(params, "ts")
        client.call("conversations.mark", form={"channel": channel_id, "ts": ts})
        return {"ok": True}

    # -- Reactions and pins ---------------------------------------------------

    def _remove_reaction(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        timestamp = _required(params, "timestamp")
        name = _required(params, "name").strip(":")
        client.call(
            "reactions.remove",
            json_body={"channel": channel_id, "timestamp": timestamp, "name": name},
        )
        return {"ok": True}

    def _get_reactions(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        timestamp = _required(params, "timestamp")
        r = client.call(
            "reactions.get",
            form={"channel": channel_id, "timestamp": timestamp, "full": "true"},
        )
        message = r.get("message") or {}
        return {
            "channel": r.get("channel"),
            "ts": message.get("ts"),
            "reactions": [_reaction(x) for x in message.get("reactions") or []],
        }

    def _list_reactions(self, params: dict, client: "_Client") -> dict:
        form = {"limit": _limit(params), "full": "true"}
        if params.get("user_id"):
            form["user"] = params["user_id"]
        if params.get("cursor"):
            form["cursor"] = params["cursor"]
        r = client.call("reactions.list", form=form)
        items = []
        for item in r.get("items") or []:
            message = item.get("message") or {}
            items.append(
                {
                    "type": item.get("type"),
                    "channel": item.get("channel"),
                    "ts": message.get("ts"),
                    "text": message.get("text", ""),
                    "reactions": [_reaction(x) for x in message.get("reactions") or []],
                }
            )
        return {"items": items, "next_cursor": _next_cursor(r)}

    def _pin_message(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        timestamp = _required(params, "timestamp")
        client.call(
            "pins.add", json_body={"channel": channel_id, "timestamp": timestamp}
        )
        return {"ok": True}

    def _unpin_message(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        timestamp = _required(params, "timestamp")
        client.call(
            "pins.remove", json_body={"channel": channel_id, "timestamp": timestamp}
        )
        return {"ok": True}

    def _list_pins(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        r = client.call("pins.list", form={"channel": channel_id})
        items = []
        for item in r.get("items") or []:
            items.append(
                {
                    "type": item.get("type"),
                    "created": item.get("created"),
                    "created_by": item.get("created_by"),
                    "message": _message(item["message"])
                    if item.get("message")
                    else None,
                    "file": _file(item["file"]) if item.get("file") else None,
                }
            )
        return {"items": items}

    # -- Bookmarks ------------------------------------------------------------

    def _list_bookmarks(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        r = client.call("bookmarks.list", form={"channel_id": channel_id})
        return {"bookmarks": [_bookmark(b) for b in r.get("bookmarks") or []]}

    def _add_bookmark(self, params: dict, client: "_Client") -> dict:
        channel_id = _required(params, "channel_id")
        form = {
            "channel_id": channel_id,
            "title": _required(params, "title"),
            "type": "link",
            "link": _required(params, "link"),
        }
        if params.get("emoji"):
            form["emoji"] = params["emoji"]
        r = client.call("bookmarks.add", form=form)
        return {"bookmark": _bookmark(r.get("bookmark") or {})}

    def _edit_bookmark(self, params: dict, client: "_Client") -> dict:
        form = {
            "channel_id": _required(params, "channel_id"),
            "bookmark_id": _required(params, "bookmark_id"),
        }
        for key in ("title", "link", "emoji"):
            if params.get(key) is not None:
                form[key] = str(params[key])
        r = client.call("bookmarks.edit", form=form)
        return {"bookmark": _bookmark(r.get("bookmark") or {})}

    def _remove_bookmark(self, params: dict, client: "_Client") -> dict:
        form = {
            "channel_id": _required(params, "channel_id"),
            "bookmark_id": _required(params, "bookmark_id"),
        }
        client.call("bookmarks.remove", form=form)
        return {"ok": True}

    # -- People ---------------------------------------------------------------

    def _lookup_user_by_email(self, params: dict, client: "_Client") -> dict:
        email = _required(params, "email")
        r = client.call("users.lookupByEmail", form={"email": email})
        return {"user": _user(r.get("user") or {})}

    def _get_user_presence(self, params: dict, client: "_Client") -> dict:
        user_id = _required(params, "user_id")
        r = client.call("users.getPresence", form={"user": user_id})
        return {
            "presence": r.get("presence"),
            "online": r.get("online"),
            "auto_away": r.get("auto_away"),
            "manual_away": r.get("manual_away"),
            "last_activity": r.get("last_activity"),
        }

    def _get_user_profile(self, params: dict, client: "_Client") -> dict:
        form = {"include_labels": "true"}
        if params.get("user_id"):
            form["user"] = params["user_id"]
        r = client.call("users.profile.get", form=form)
        return {"profile": _profile(r.get("profile") or {})}

    def _list_user_conversations(self, params: dict, client: "_Client") -> dict:
        types = params.get("types") or ["public_channel"]
        if isinstance(types, str):
            types = [t.strip() for t in types.split(",") if t.strip()]
        form = {
            "types": ",".join(types),
            "exclude_archived": _bool(params.get("exclude_archived", True)),
            "limit": _limit(params),
        }
        if params.get("user_id"):
            form["user"] = params["user_id"]
        if params.get("cursor"):
            form["cursor"] = params["cursor"]
        r = client.call("users.conversations", form=form)
        return {
            "channels": [_channel(c) for c in r.get("channels") or []],
            "next_cursor": _next_cursor(r),
        }

    def _set_presence(self, params: dict, client: "_Client") -> dict:
        presence = _required(params, "presence")
        if presence not in ("auto", "away"):
            raise ExecutionError(BAD_REQUEST, "presence must be auto or away")
        client.call("users.setPresence", form={"presence": presence})
        return {"ok": True}

    # -- Workspace ------------------------------------------------------------

    def _get_team(self, params: dict, client: "_Client") -> dict:
        form = {}
        if params.get("team_id"):
            form["team"] = params["team_id"]
        r = client.call("team.info", form=form)
        t = r.get("team") or {}
        return {
            "team": {
                "id": t.get("id"),
                "name": t.get("name"),
                "domain": t.get("domain"),
                "email_domain": t.get("email_domain"),
                "url": t.get("url"),
                "icon": (t.get("icon") or {}).get("image_132"),
                "enterprise_id": t.get("enterprise_id"),
                "enterprise_name": t.get("enterprise_name"),
            }
        }

    def _get_team_profile(self, params: dict, client: "_Client") -> dict:
        form = {}
        if params.get("visibility"):
            form["visibility"] = params["visibility"]
        r = client.call("team.profile.get", form=form)
        profile = r.get("profile") or {}
        return {
            "fields": [
                {
                    "id": f.get("id"),
                    "label": f.get("label"),
                    "hint": f.get("hint"),
                    "type": f.get("type"),
                    "ordering": f.get("ordering"),
                    "is_hidden": bool(f.get("is_hidden")),
                    "possible_values": f.get("possible_values"),
                }
                for f in profile.get("fields") or []
            ]
        }

    def _list_teams(self, params: dict, client: "_Client") -> dict:
        form = {"limit": _limit(params)}
        if params.get("cursor"):
            form["cursor"] = params["cursor"]
        r = client.call("auth.teams.list", form=form)
        return {
            "teams": [
                {"id": t.get("id"), "name": t.get("name")} for t in r.get("teams") or []
            ],
            "next_cursor": _next_cursor(r),
        }

    def _get_bot(self, params: dict, client: "_Client") -> dict:
        bot_id = _required(params, "bot_id")
        r = client.call("bots.info", form={"bot": bot_id})
        b = r.get("bot") or {}
        return {
            "bot": {
                "id": b.get("id"),
                "name": b.get("name"),
                "app_id": b.get("app_id"),
                "user_id": b.get("user_id"),
                "deleted": b.get("deleted", False),
                "updated": b.get("updated"),
                "icon": (b.get("icons") or {}).get("image_72"),
            }
        }

    def _list_emoji(self, params: dict, client: "_Client") -> dict:
        r = client.call("emoji.list")
        emoji = []
        for name, value in sorted((r.get("emoji") or {}).items()):
            if isinstance(value, str) and value.startswith("alias:"):
                emoji.append(
                    {"name": name, "url": None, "alias_for": value[len("alias:") :]}
                )
            else:
                emoji.append({"name": name, "url": value, "alias_for": None})
        return {"emoji": emoji}

    def _get_dnd_status(self, params: dict, client: "_Client") -> dict:
        form = {}
        if params.get("user_id"):
            form["user"] = params["user_id"]
        r = client.call("dnd.info", form=form)
        return _dnd(r)

    def _get_team_dnd_status(self, params: dict, client: "_Client") -> dict:
        users = _id_list(params, "user_ids")
        r = client.call("dnd.teamInfo", form={"users": users})
        return {
            "users": {
                uid: _dnd(info or {}) for uid, info in (r.get("users") or {}).items()
            }
        }

    # -- Files ----------------------------------------------------------------

    def _list_files(self, params: dict, client: "_Client") -> dict:
        form = {"count": _limit(params)}
        if params.get("channel_id"):
            form["channel"] = params["channel_id"]
        if params.get("user_id"):
            form["user"] = params["user_id"]
        if params.get("types"):
            types = params["types"]
            form["types"] = ",".join(types) if isinstance(types, list) else types
        for key in ("ts_from", "ts_to"):
            if params.get(key):
                form[key] = str(params[key])
        if params.get("page") is not None:
            form["page"] = str(_int(params, "page"))
        r = client.call("files.list", form=form)
        paging = r.get("paging") or {}
        return {
            "files": [_file_detail(f) for f in r.get("files") or []],
            "page": paging.get("page"),
            "pages": paging.get("pages"),
            "total": paging.get("total"),
        }

    def _get_file(self, params: dict, client: "_Client") -> dict:
        file_id = _required(params, "file_id")
        r = client.call("files.info", form={"file": file_id})
        return {"file": _file_detail(r.get("file") or {})}

    def _delete_file(self, params: dict, client: "_Client") -> dict:
        file_id = _required(params, "file_id")
        client.call("files.delete", form={"file": file_id})
        return {"ok": True}

    # -- User groups ----------------------------------------------------------

    def _list_usergroups(self, params: dict, client: "_Client") -> dict:
        form = {
            "include_users": _bool(params.get("include_users", False)),
            "include_disabled": _bool(params.get("include_disabled", False)),
            "include_count": "true",
        }
        r = client.call("usergroups.list", form=form)
        return {"usergroups": [_usergroup(g) for g in r.get("usergroups") or []]}

    def _list_usergroup_members(self, params: dict, client: "_Client") -> dict:
        usergroup_id = _required(params, "usergroup_id")
        form = {
            "usergroup": usergroup_id,
            "include_disabled": _bool(params.get("include_disabled", False)),
        }
        r = client.call("usergroups.users.list", form=form)
        return {"users": r.get("users") or []}

    def _create_usergroup(self, params: dict, client: "_Client") -> dict:
        form = {"name": _required(params, "name"), "include_count": "true"}
        for key in ("handle", "description"):
            if params.get(key):
                form[key] = params[key]
        if params.get("channel_ids"):
            form["channels"] = _id_list(params, "channel_ids")
        r = client.call("usergroups.create", form=form)
        return {"usergroup": _usergroup(r.get("usergroup") or {})}

    def _update_usergroup(self, params: dict, client: "_Client") -> dict:
        form = {
            "usergroup": _required(params, "usergroup_id"),
            "include_count": "true",
        }
        for key in ("name", "handle", "description"):
            if params.get(key) is not None:
                form[key] = str(params[key])
        if params.get("channel_ids") is not None:
            form["channels"] = _id_list(params, "channel_ids", required=False)
        r = client.call("usergroups.update", form=form)
        return {"usergroup": _usergroup(r.get("usergroup") or {})}

    def _disable_usergroup(self, params: dict, client: "_Client") -> dict:
        form = {"usergroup": _required(params, "usergroup_id"), "include_count": "true"}
        r = client.call("usergroups.disable", form=form)
        return {"usergroup": _usergroup(r.get("usergroup") or {})}

    def _enable_usergroup(self, params: dict, client: "_Client") -> dict:
        form = {"usergroup": _required(params, "usergroup_id"), "include_count": "true"}
        r = client.call("usergroups.enable", form=form)
        return {"usergroup": _usergroup(r.get("usergroup") or {})}

    def _set_usergroup_members(self, params: dict, client: "_Client") -> dict:
        form = {
            "usergroup": _required(params, "usergroup_id"),
            "users": _id_list(params, "user_ids"),
            "include_count": "true",
        }
        r = client.call("usergroups.users.update", form=form)
        return {"usergroup": _usergroup(r.get("usergroup") or {})}

    # -- App Home -------------------------------------------------------------

    def _publish_home_view(self, params: dict, client: "_Client") -> dict:
        user_id = _required(params, "user_id")
        blocks = params.get("blocks")
        if not isinstance(blocks, list) or not blocks:
            raise ExecutionError(BAD_REQUEST, "blocks is required")
        view: dict[str, Any] = {"type": "home", "blocks": blocks}
        for key in ("private_metadata", "callback_id"):
            if params.get(key):
                view[key] = params[key]
        body: dict[str, Any] = {"user_id": user_id, "view": view}
        if params.get("hash"):
            body["hash"] = params["hash"]
        r = client.call("views.publish", json_body=body)
        v = r.get("view") or {}
        return {"view": {"id": v.get("id"), "hash": v.get("hash")}}

    # -- Canvases -------------------------------------------------------------

    def _create_canvas(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {}
        if params.get("title"):
            body["title"] = params["title"]
        if params.get("markdown"):
            body["document_content"] = _markdown(params["markdown"])
        if params.get("channel_id"):
            body["channel_id"] = params["channel_id"]
        r = client.call("canvases.create", json_body=body)
        return {"canvas_id": r.get("canvas_id")}

    def _create_channel_canvas(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"channel_id": _required(params, "channel_id")}
        if params.get("title"):
            body["title"] = params["title"]
        if params.get("markdown"):
            body["document_content"] = _markdown(params["markdown"])
        r = client.call("conversations.canvases.create", json_body=body)
        return {"canvas_id": r.get("canvas_id")}

    def _edit_canvas(self, params: dict, client: "_Client") -> dict:
        canvas_id = _required(params, "canvas_id")
        operation = _required(params, "operation")
        if operation not in _CANVAS_OPERATIONS:
            raise ExecutionError(BAD_REQUEST, f"unknown operation: {operation}")
        change: dict[str, Any] = {"operation": operation}
        section_id = params.get("section_id")
        if operation in ("insert_after", "insert_before", "delete") and not section_id:
            raise ExecutionError(BAD_REQUEST, f"section_id is required for {operation}")
        if section_id and operation != "rename":
            change["section_id"] = section_id
        if operation == "rename":
            change["title_content"] = _markdown(_required(params, "markdown"))
        elif operation != "delete":
            change["document_content"] = _markdown(_required(params, "markdown"))
        client.call(
            "canvases.edit", json_body={"canvas_id": canvas_id, "changes": [change]}
        )
        return {"ok": True}

    def _delete_canvas(self, params: dict, client: "_Client") -> dict:
        canvas_id = _required(params, "canvas_id")
        client.call("canvases.delete", json_body={"canvas_id": canvas_id})
        return {"ok": True}

    def _lookup_canvas_sections(self, params: dict, client: "_Client") -> dict:
        canvas_id = _required(params, "canvas_id")
        criteria: dict[str, Any] = {}
        if params.get("section_types"):
            criteria["section_types"] = list(params["section_types"])
        if params.get("contains_text"):
            criteria["contains_text"] = params["contains_text"]
        if not criteria:
            raise ExecutionError(
                BAD_REQUEST, "section_types or contains_text is required"
            )
        r = client.call(
            "canvases.sections.lookup",
            json_body={"canvas_id": canvas_id, "criteria": criteria},
        )
        return {"sections": [{"id": s.get("id")} for s in r.get("sections") or []]}

    def _set_canvas_access(self, params: dict, client: "_Client") -> dict:
        access_level = _required(params, "access_level")
        if access_level not in ("read", "write", "owner"):
            raise ExecutionError(
                BAD_REQUEST, "access_level must be read, write or owner"
            )
        body = _canvas_access_body(params)
        body["access_level"] = access_level
        client.call("canvases.access.set", json_body=body)
        return {"ok": True}

    def _remove_canvas_access(self, params: dict, client: "_Client") -> dict:
        client.call("canvases.access.delete", json_body=_canvas_access_body(params))
        return {"ok": True}

    def _get_canvas_content(self, params: dict, client: "_Client") -> dict:
        canvas_id = _required(params, "canvas_id")
        content_type = params.get("content_type") or "markdown"
        if content_type not in ("markdown", "html"):
            raise ExecutionError(BAD_REQUEST, "content_type must be markdown or html")
        r = client.call(
            "canvases.getContent",
            json_body={"canvas_id": canvas_id, "content_type": content_type},
        )
        return {
            "canvas_id": canvas_id,
            "content_type": content_type,
            "content": r.get("content", ""),
        }

    # -- Message streaming ----------------------------------------------------

    def _start_stream(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"channel": _required(params, "channel_id")}
        for key in (
            "thread_ts",
            "recipient_user_id",
            "recipient_team_id",
            "task_display_mode",
        ):
            if params.get(key):
                body[key] = params[key]
        body.update(_stream_content(params, required=False))
        r = client.call("chat.startStream", json_body=body)
        return {"channel": r.get("channel"), "ts": r.get("ts")}

    def _append_stream(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {
            "channel": _required(params, "channel_id"),
            "ts": _required(params, "ts"),
            **_stream_content(params, required=True),
        }
        r = client.call("chat.appendStream", json_body=body)
        return {"channel": r.get("channel"), "ts": r.get("ts")}

    def _stop_stream(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {
            "channel": _required(params, "channel_id"),
            "ts": _required(params, "ts"),
            **_stream_content(params, required=False),
        }
        if params.get("blocks"):
            body["blocks"] = params["blocks"]
        if params.get("metadata"):
            body["metadata"] = params["metadata"]
        r = client.call("chat.stopStream", json_body=body)
        return {
            "channel": r.get("channel"),
            "ts": r.get("ts"),
            "message": _message(r.get("message") or {}),
        }

    def _unfurl_links(self, params: dict, client: "_Client") -> dict:
        by_message = params.get("channel_id") or params.get("ts")
        by_unfurl = params.get("unfurl_id") or params.get("source")
        if by_message and by_unfurl:
            raise ExecutionError(
                BAD_REQUEST, "pass channel_id and ts, or unfurl_id and source, not both"
            )
        body: dict[str, Any] = {}
        if by_unfurl:
            body["unfurl_id"] = _required(params, "unfurl_id")
            body["source"] = _required(params, "source")
        else:
            body["channel"] = _required(params, "channel_id")
            body["ts"] = _required(params, "ts")
        unfurls = params.get("unfurls")
        if unfurls is not None:
            if not isinstance(unfurls, dict):
                raise ExecutionError(BAD_REQUEST, "unfurls must be an object")
            body["unfurls"] = unfurls
        for key in ("user_auth_message", "user_auth_url", "user_auth_blocks"):
            if params.get(key):
                body[key] = params[key]
        if params.get("user_auth_required") is not None:
            body["user_auth_required"] = bool(params["user_auth_required"])
        if len(body) == 2:
            raise ExecutionError(
                BAD_REQUEST, "unfurls or a user_auth_* field is required"
            )
        client.call("chat.unfurl", json_body=body)
        return {"ok": True}

    # -- AI assistant threads -------------------------------------------------

    def _set_assistant_status(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {
            "channel_id": _required(params, "channel_id"),
            "thread_ts": _required(params, "thread_ts"),
            "status": _string(params, "status"),
        }
        loading = params.get("loading_messages")
        if loading:
            if not isinstance(loading, list) or len(loading) > 10:
                raise ExecutionError(
                    BAD_REQUEST, "loading_messages must be a list of up to 10 strings"
                )
            body["loading_messages"] = loading
        client.call("assistant.threads.setStatus", json_body=body)
        return {"ok": True}

    def _set_assistant_prompts(self, params: dict, client: "_Client") -> dict:
        prompts = params.get("prompts")
        if not isinstance(prompts, list) or not 1 <= len(prompts) <= 4:
            raise ExecutionError(BAD_REQUEST, "prompts must list 1 to 4 prompts")
        for prompt in prompts:
            if not (
                isinstance(prompt, dict)
                and isinstance(prompt.get("title"), str)
                and isinstance(prompt.get("message"), str)
            ):
                raise ExecutionError(
                    BAD_REQUEST, "each prompt needs a title and a message"
                )
        body: dict[str, Any] = {
            "channel_id": _required(params, "channel_id"),
            "prompts": [
                {"title": p["title"], "message": p["message"]} for p in prompts
            ],
        }
        for key in ("thread_ts", "title"):
            if params.get(key):
                body[key] = params[key]
        client.call("assistant.threads.setSuggestedPrompts", json_body=body)
        return {"ok": True}

    def _set_assistant_title(self, params: dict, client: "_Client") -> dict:
        body = {
            "channel_id": _required(params, "channel_id"),
            "thread_ts": _required(params, "thread_ts"),
            "title": _required(params, "title"),
        }
        client.call("assistant.threads.setTitle", json_body=body)
        return {"ok": True}

    # -- Modals ---------------------------------------------------------------

    def _open_view(self, params: dict, client: "_Client") -> dict:
        r = client.call("views.open", json_body=_view_trigger_body(params))
        return {"view": _view(r.get("view") or {})}

    def _push_view(self, params: dict, client: "_Client") -> dict:
        r = client.call("views.push", json_body=_view_trigger_body(params))
        return {"view": _view(r.get("view") or {})}

    def _update_view(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"view": _view_payload(params)}
        view_id = params.get("view_id")
        external_id = params.get("external_id")
        if bool(view_id) == bool(external_id):
            raise ExecutionError(BAD_REQUEST, "pass view_id or external_id")
        if view_id:
            body["view_id"] = view_id
        else:
            body["external_id"] = external_id
        if params.get("hash"):
            body["hash"] = params["hash"]
        r = client.call("views.update", json_body=body)
        return {"view": _view(r.get("view") or {})}

    # -- Calls ----------------------------------------------------------------

    def _add_call(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {
            "external_unique_id": _required(params, "external_unique_id"),
            "join_url": _required(params, "join_url"),
            "created_by": _required(params, "created_by"),
        }
        for key in ("title", "external_display_id", "desktop_app_join_url"):
            if params.get(key):
                body[key] = params[key]
        date_start = _int(params, "date_start")
        if date_start is not None:
            body["date_start"] = date_start
        if params.get("users"):
            body["users"] = _call_users(params)
        r = client.call("calls.add", json_body=body)
        return {"call": _call(r.get("call") or {})}

    def _get_call(self, params: dict, client: "_Client") -> dict:
        r = client.call("calls.info", form={"id": _required(params, "call_id")})
        return {"call": _call(r.get("call") or {})}

    def _update_call(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"id": _required(params, "call_id")}
        for key in ("title", "join_url", "desktop_app_join_url"):
            if params.get(key):
                body[key] = params[key]
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST, "title, join_url or desktop_app_join_url is required"
            )
        r = client.call("calls.update", json_body=body)
        return {"call": _call(r.get("call") or {})}

    def _end_call(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"id": _required(params, "call_id")}
        duration = _int(params, "duration")
        if duration is not None:
            body["duration"] = duration
        r = client.call("calls.end", json_body=body)
        return {"ok": True, "warning": r.get("error")}

    def _add_call_participants(self, params: dict, client: "_Client") -> dict:
        return self._call_participants("calls.participants.add", params, client)

    def _remove_call_participants(self, params: dict, client: "_Client") -> dict:
        return self._call_participants("calls.participants.remove", params, client)

    def _call_participants(self, method: str, params: dict, client: "_Client") -> dict:
        body = {"id": _required(params, "call_id"), "users": _call_users(params)}
        r = client.call(method, json_body=body)
        return {"ok": True, "warning": r.get("error")}

    # -- Remote files ---------------------------------------------------------

    def _list_remote_files(self, params: dict, client: "_Client") -> dict:
        form = {"limit": _limit(params)}
        if params.get("channel_id"):
            form["channel"] = params["channel_id"]
        for key in ("ts_from", "ts_to", "cursor"):
            if params.get(key):
                form[key] = str(params[key])
        r = client.call("files.remote.list", form=form)
        return {
            "files": [_remote_file(f) for f in r.get("files") or []],
            "next_cursor": _next_cursor(r),
        }

    def _get_remote_file(self, params: dict, client: "_Client") -> dict:
        r = client.call("files.remote.info", form=_remote_file_ref(params))
        return {"file": _remote_file(r.get("file") or {})}

    def _add_remote_file(self, params: dict, client: "_Client") -> dict:
        form = {
            "external_id": _required(params, "external_id"),
            "external_url": _required(params, "external_url"),
            "title": _required(params, "title"),
        }
        if params.get("filetype"):
            form["filetype"] = params["filetype"]
        r = client.call("files.remote.add", form=form)
        return {"file": _remote_file(r.get("file") or {})}

    def _update_remote_file(self, params: dict, client: "_Client") -> dict:
        form = _remote_file_ref(params)
        for key in ("title", "external_url", "filetype"):
            if params.get(key):
                form[key] = params[key]
        if len(form) == 1:
            raise ExecutionError(
                BAD_REQUEST, "title, external_url or filetype is required"
            )
        r = client.call("files.remote.update", form=form)
        return {"file": _remote_file(r.get("file") or {})}

    def _remove_remote_file(self, params: dict, client: "_Client") -> dict:
        client.call("files.remote.remove", form=_remote_file_ref(params))
        return {"ok": True}

    def _share_remote_file(self, params: dict, client: "_Client") -> dict:
        form = _remote_file_ref(params)
        form["channels"] = _id_list(params, "channel_ids")
        r = client.call("files.remote.share", form=form)
        return {"file": _remote_file(r.get("file") or {})}

    # -- Lists ----------------------------------------------------------------

    def _create_list(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        if params.get("schema") and params.get("copy_from_list_id"):
            raise ExecutionError(
                BAD_REQUEST, "pass schema or copy_from_list_id, not both"
            )
        for key in ("description_blocks", "schema", "copy_from_list_id"):
            if params.get(key):
                body[key] = params[key]
        for key in ("include_copied_list_records", "todo_mode"):
            if params.get(key) is not None:
                body[key] = bool(params[key])
        r = client.call("slackLists.create", json_body=body)
        metadata = r.get("list_metadata") or {}
        return {
            "list_id": r.get("list_id"),
            "columns": [_list_column(c) for c in metadata.get("schema") or []],
        }

    def _update_list(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"id": _required(params, "list_id")}
        for key in ("name", "description_blocks"):
            if params.get(key):
                body[key] = params[key]
        if params.get("todo_mode") is not None:
            body["todo_mode"] = bool(params["todo_mode"])
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST, "name, description_blocks or todo_mode is required"
            )
        client.call("slackLists.update", json_body=body)
        return {"ok": True}

    def _list_list_items(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {
            "list_id": _required(params, "list_id"),
            "limit": int(_limit(params)),
        }
        if params.get("cursor"):
            body["cursor"] = params["cursor"]
        if params.get("archived") is not None:
            body["archived"] = bool(params["archived"])
        if params.get("include_list"):
            body["include_list"] = True
        r = client.call("slackLists.items.list", json_body=body)
        result: dict[str, Any] = {
            "items": [_list_item(i) for i in r.get("items") or []],
            "next_cursor": _next_cursor(r),
        }
        if params.get("include_list"):
            result["list"] = _list_summary(r.get("list") or {})
        return result

    def _get_list_item(self, params: dict, client: "_Client") -> dict:
        r = client.call(
            "slackLists.items.info",
            json_body={
                "list_id": _required(params, "list_id"),
                "id": _required(params, "item_id"),
            },
        )
        return {
            "item": _list_item(r.get("record") or {}),
            "subtasks": [_list_item(i) for i in r.get("subtasks") or []],
            "list": _list_summary(r.get("list") or {}),
        }

    def _create_list_item(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"list_id": _required(params, "list_id")}
        for key in ("initial_fields", "parent_item_id", "duplicated_item_id"):
            if params.get(key):
                body[key] = params[key]
        r = client.call("slackLists.items.create", json_body=body)
        return {"item": _list_item(r.get("item") or {})}

    def _update_list_items(self, params: dict, client: "_Client") -> dict:
        cells = params.get("cells")
        if not isinstance(cells, list) or not 1 <= len(cells) <= 100:
            raise ExecutionError(BAD_REQUEST, "cells must list 1 to 100 cells")
        for cell in cells:
            if not isinstance(cell, dict) or not cell.get("column_id"):
                raise ExecutionError(BAD_REQUEST, "each cell needs a column_id")
            if not cell.get("row_id") and not cell.get("row_id_to_create"):
                raise ExecutionError(
                    BAD_REQUEST, "each cell needs a row_id or row_id_to_create"
                )
        client.call(
            "slackLists.items.update",
            json_body={"list_id": _required(params, "list_id"), "cells": cells},
        )
        return {"ok": True}

    def _delete_list_item(self, params: dict, client: "_Client") -> dict:
        client.call(
            "slackLists.items.delete",
            json_body={
                "list_id": _required(params, "list_id"),
                "id": _required(params, "item_id"),
            },
        )
        return {"ok": True}

    def _delete_list_items(self, params: dict, client: "_Client") -> dict:
        client.call(
            "slackLists.items.deleteMultiple",
            json_body={
                "list_id": _required(params, "list_id"),
                "ids": _id_list(params, "item_ids").split(","),
            },
        )
        return {"ok": True}

    def _set_list_access(self, params: dict, client: "_Client") -> dict:
        access_level = _required(params, "access_level")
        if access_level not in ("read", "write", "owner"):
            raise ExecutionError(
                BAD_REQUEST, "access_level must be read, write or owner"
            )
        body = {
            "list_id": _required(params, "list_id"),
            "access_level": access_level,
            **_access_targets(params),
        }
        client.call("slackLists.access.set", json_body=body)
        return {"ok": True}

    def _remove_list_access(self, params: dict, client: "_Client") -> dict:
        body = {"list_id": _required(params, "list_id"), **_access_targets(params)}
        r = client.call("slackLists.access.delete", json_body=body)
        return {
            "failed_channel_ids": r.get("failed_to_update_channel_ids") or [],
            "failed_user_ids": r.get("failed_to_update_user_ids") or [],
        }

    def _start_list_export(self, params: dict, client: "_Client") -> dict:
        r = client.call("slackLists.download.start", json_body=_export_body(params))
        return {"job_id": r.get("job_id")}

    def _get_list_export(self, params: dict, client: "_Client") -> dict:
        body = _export_body(params)
        body["job_id"] = _required(params, "job_id")
        r = client.call("slackLists.download.get", json_body=body)
        return {"status": r.get("status"), "download_url": r.get("download_url")}

    # -- Slack Connect --------------------------------------------------------

    def _send_connect_invite(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"channel": _required(params, "channel_id")}
        email = params.get("email")
        user_id = params.get("user_id")
        if bool(email) == bool(user_id):
            raise ExecutionError(BAD_REQUEST, "pass email or user_id")
        if email:
            body["emails"] = [email]
        else:
            body["user_ids"] = [user_id]
        if params.get("external_limited") is not None:
            body["external_limited"] = bool(params["external_limited"])
        r = client.call("conversations.inviteShared", json_body=body)
        return {
            "invite_id": r.get("invite_id"),
            "is_legacy_shared_channel": bool(r.get("is_legacy_shared_channel")),
        }

    def _accept_connect_invite(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"channel_name": _required(params, "channel_name")}
        invite_id = params.get("invite_id")
        channel_id = params.get("channel_id")
        if bool(invite_id) == bool(channel_id):
            raise ExecutionError(BAD_REQUEST, "pass invite_id or channel_id")
        if invite_id:
            body["invite_id"] = invite_id
        else:
            body["channel_id"] = channel_id
        if params.get("team_id"):
            body["team_id"] = params["team_id"]
        for key in ("is_private", "free_trial_accepted"):
            if params.get(key) is not None:
                body[key] = bool(params[key])
        r = client.call("conversations.acceptSharedInvite", json_body=body)
        return {
            "channel_id": r.get("channel_id"),
            "invite_id": r.get("invite_id"),
            "implicit_approval": bool(r.get("implicit_approval")),
        }

    def _approve_connect_invite(self, params: dict, client: "_Client") -> dict:
        return self._review_connect_invite(
            "conversations.approveSharedInvite", params, client
        )

    def _decline_connect_invite(self, params: dict, client: "_Client") -> dict:
        return self._review_connect_invite(
            "conversations.declineSharedInvite", params, client
        )

    def _review_connect_invite(
        self, method: str, params: dict, client: "_Client"
    ) -> dict:
        body = {"invite_id": _required(params, "invite_id")}
        if params.get("team_id"):
            body["target_team"] = params["team_id"]
        client.call(method, json_body=body)
        return {"ok": True}

    def _list_connect_invites(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"count": int(_limit(params))}
        for key in ("team_id", "cursor"):
            if params.get(key):
                body[key] = params[key]
        r = client.call("conversations.listConnectInvites", json_body=body)
        return {
            "invites": [_connect_invite(i) for i in r.get("invites") or []],
            "next_cursor": _next_cursor(r) or r.get("next_cursor") or None,
        }

    def _set_external_invite_permissions(self, params: dict, client: "_Client") -> dict:
        action = _required(params, "action")
        if action not in ("upgrade", "downgrade"):
            raise ExecutionError(BAD_REQUEST, "action must be upgrade or downgrade")
        client.call(
            "conversations.externalInvitePermissions.set",
            json_body={
                "channel": _required(params, "channel_id"),
                "target_team": _required(params, "team_id"),
                "action": action,
            },
        )
        return {"ok": True}

    def _list_connect_invite_requests(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"limit": int(_limit(params, maximum=1000, default=200))}
        for key in ("user_id", "cursor"):
            if params.get(key):
                body[key] = params[key]
        for key in ("include_expired", "include_approved", "include_denied"):
            if params.get(key) is not None:
                body[key] = bool(params[key])
        invite_ids = _id_list(params, "invite_ids", required=False)
        if invite_ids:
            body["invite_ids"] = invite_ids.split(",")
        r = client.call("conversations.requestSharedInvite.list", json_body=body)
        return {
            "invite_requests": [
                _connect_invite_request(i) for i in r.get("invite_requests") or []
            ],
            "next_cursor": _next_cursor(r),
        }

    def _approve_connect_invite_request(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"invite_id": _required(params, "invite_id")}
        if params.get("channel_id"):
            body["channel_id"] = params["channel_id"]
        if params.get("is_external_limited") is not None:
            body["is_external_limited"] = bool(params["is_external_limited"])
        if params.get("message"):
            body["message"] = {
                "text": _string(params, "message"),
                "is_override": bool(params.get("replace_message")),
            }
        r = client.call("conversations.requestSharedInvite.approve", json_body=body)
        return {"invite_id": r.get("invite_id")}

    def _deny_connect_invite_request(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"invite_id": _required(params, "invite_id")}
        if params.get("message"):
            body["message"] = _string(params, "message")
        r = client.call("conversations.requestSharedInvite.deny", json_body=body)
        return {"invite_id": r.get("invite_id")}

    # -- Workspace administration ---------------------------------------------

    def _get_team_billing(self, params: dict, client: "_Client") -> dict:
        r = client.call("team.billing.info")
        return {"plan": r.get("plan")}

    def _get_team_preferences(self, params: dict, client: "_Client") -> dict:
        r = client.call("team.preferences.list")
        return {
            "preferences": {
                key: value
                for key, value in r.items()
                if key not in ("ok", "warning")
                and isinstance(value, (str, int, float, bool))
            }
        }

    def _list_external_teams(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"limit": int(_limit(params))}
        for key in ("cursor", "sort_field", "sort_direction"):
            if params.get(key):
                body[key] = params[key]
        if params.get("connection_status"):
            body["connection_status_filter"] = params["connection_status"]
        workspace_ids = _id_list(params, "workspace_ids", required=False)
        if workspace_ids:
            body["workspace_filter"] = workspace_ids.split(",")
        r = client.call("team.externalTeams.list", json_body=body)
        return {
            "organizations": [_external_team(o) for o in r.get("organizations") or []],
            "total_count": r.get("total_count"),
            "next_cursor": _next_cursor(r),
        }

    def _disconnect_external_team(self, params: dict, client: "_Client") -> dict:
        client.call(
            "team.externalTeams.disconnect",
            json_body={"target_team": _required(params, "team_id")},
        )
        return {"ok": True}

    # -- Workflows ------------------------------------------------------------

    def _complete_workflow_step(self, params: dict, client: "_Client") -> dict:
        outputs = params.get("outputs")
        if not isinstance(outputs, dict):
            raise ExecutionError(BAD_REQUEST, "outputs is required")
        client.call(
            "functions.completeSuccess",
            json_body={
                "function_execution_id": _required(params, "function_execution_id"),
                "outputs": outputs,
            },
        )
        return {"ok": True}

    def _fail_workflow_step(self, params: dict, client: "_Client") -> dict:
        client.call(
            "functions.completeError",
            json_body={
                "function_execution_id": _required(params, "function_execution_id"),
                "error": _required(params, "error"),
            },
        )
        return {"ok": True}

    def _list_workflow_steps(self, params: dict, client: "_Client") -> dict:
        body = {
            "function_id": _required(params, "function_id"),
            **_workflow_ref(params),
        }
        r = client.call("functions.workflows.steps.list", json_body=body)
        return {
            "steps": [
                {
                    "step_id": s.get("step_id"),
                    "title": s.get("title"),
                    "workflow_id": s.get("workflow_id"),
                    "is_deleted": bool(s.get("is_deleted")),
                    "workflow_version_created": s.get("workflow_version_created"),
                }
                for s in r.get("steps_versions") or []
            ]
        }

    def _export_form_responses(self, params: dict, client: "_Client") -> dict:
        body = {"step_id": _required(params, "step_id"), **_workflow_ref(params)}
        client.call("functions.workflows.steps.responses.export", json_body=body)
        return {"ok": True}

    def _list_featured_workflows(self, params: dict, client: "_Client") -> dict:
        channel_ids = _id_list(params, "channel_ids").split(",")
        if len(channel_ids) > 100:
            raise ExecutionError(BAD_REQUEST, "channel_ids takes up to 100 IDs")
        r = client.call(
            "workflows.featured.list", json_body={"channel_ids": channel_ids}
        )
        return {
            "channels": [
                {
                    "channel_id": f.get("channel_id"),
                    "triggers": [
                        {"id": t.get("id"), "title": t.get("title")}
                        for t in f.get("triggers") or []
                    ],
                }
                for f in r.get("featured_workflows") or []
            ]
        }

    def _add_featured_workflows(self, params: dict, client: "_Client") -> dict:
        return self._change_featured_workflows("workflows.featured.add", params, client)

    def _remove_featured_workflows(self, params: dict, client: "_Client") -> dict:
        return self._change_featured_workflows(
            "workflows.featured.remove", params, client
        )

    def _set_featured_workflows(self, params: dict, client: "_Client") -> dict:
        if params.get("trigger_ids") is None:
            raise ExecutionError(
                BAD_REQUEST, "trigger_ids is required (pass [] to clear)"
            )
        return self._change_featured_workflows(
            "workflows.featured.set", params, client, allow_empty=True
        )

    def _change_featured_workflows(
        self,
        method: str,
        params: dict,
        client: "_Client",
        allow_empty: bool = False,
    ) -> dict:
        trigger_ids = _id_list(params, "trigger_ids", required=not allow_empty)
        triggers = trigger_ids.split(",") if trigger_ids else []
        if len(triggers) > 15:
            raise ExecutionError(BAD_REQUEST, "trigger_ids takes up to 15 IDs")
        client.call(
            method,
            json_body={
                "channel_id": _required(params, "channel_id"),
                "trigger_ids": triggers,
            },
        )
        return {"ok": True}

    # -- Agent sessions and code channels -------------------------------------

    def _set_agent_session_status(self, params: dict, client: "_Client") -> dict:
        status = _required(params, "status")
        if status not in _AGENT_STATUSES:
            raise ExecutionError(
                BAD_REQUEST, "status must be active, processing, suspended or closed"
            )
        body: dict[str, Any] = {"status": status, **_agent_session(params)}
        for key in ("title", "initiator_user_id", "icon_emoji", "icon_url", "username"):
            if params.get(key):
                body[key] = params[key]
        r = client.call("agents.sessions.setStatus", json_body=body)
        return {
            "status": r.get("status"),
            "agent_status": r.get("agent_status"),
            "title": r.get("title"),
        }

    def _rename_agent_session(self, params: dict, client: "_Client") -> dict:
        body = {"title": _required(params, "title"), **_agent_session(params)}
        r = client.call("agents.sessions.rename", json_body=body)
        return {"title": r.get("title")}

    def _create_code_channel(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {}
        origin_channel = params.get("origin_channel_id")
        origin_ts = params.get("origin_message_ts")
        if bool(origin_channel) != bool(origin_ts):
            raise ExecutionError(
                BAD_REQUEST, "pass origin_channel_id and origin_message_ts together"
            )
        if origin_channel:
            body["origin_channel_id"] = origin_channel
            body["origin_message_ts"] = origin_ts
        if params.get("name"):
            body["name"] = params["name"]
        elif not origin_channel:
            raise ExecutionError(
                BAD_REQUEST, "name is required without an origin message"
            )
        for key in ("team_id", "session_id"):
            if params.get(key):
                body[key] = params[key]
        if params.get("is_private") is not None:
            body["is_private"] = bool(params["is_private"])
        r = client.call("agents.conversations.create", json_body=body)
        return {"channel_id": r.get("channel_id")}

    def _archive_code_channel(self, params: dict, client: "_Client") -> dict:
        body = {"channel_id": _required(params, "channel_id")}
        if params.get("summary_message_ts"):
            body["summary_message_ts"] = params["summary_message_ts"]
        client.call("agents.conversations.archive", json_body=body)
        return {"ok": True}

    def _get_code_channel_canvas(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {
            "channel": _required(params, "channel_id"),
            "canvas_id": _required(params, "canvas_id"),
        }
        if params.get("include_resolved") is not None:
            body["include_resolved"] = bool(params["include_resolved"])
        r = client.call("agents.conversations.getCanvas", json_body=body)
        return {
            "canvas_id": r.get("canvas_id"),
            "title": r.get("title"),
            "content": r.get("content"),
            "comments": [_canvas_comment(c) for c in r.get("comments") or []],
            "has_more_comments": bool(r.get("has_more_comments")),
        }

    def _set_code_channel_canvas_content(self, params: dict, client: "_Client") -> dict:
        r = client.call(
            "agents.conversations.setCanvasContent",
            json_body={
                "channel": _required(params, "channel_id"),
                "canvas_id": _required(params, "canvas_id"),
                "content": _string(params, "content"),
            },
        )
        return {
            "canvas_id": r.get("canvas_id"),
            "sections_changed_count": r.get("sections_changed_count"),
        }

    def _list_code_channel_views(self, params: dict, client: "_Client") -> dict:
        r = client.call(
            "agents.conversations.listViews",
            json_body={"channel_id": _required(params, "channel_id")},
        )
        return {
            "views": [
                {
                    "view_id": v.get("view_id"),
                    "view_key": v.get("view_key"),
                    "file_id": v.get("file_id"),
                    "label": v.get("label"),
                    "content_version": v.get("content_version"),
                    "date_added": v.get("date_added"),
                }
                for v in r.get("views") or []
            ]
        }

    def _set_code_channel_view(self, params: dict, client: "_Client") -> dict:
        view_type = params.get("type") or "html"
        if view_type not in _CODE_VIEW_REQUIRED:
            raise ExecutionError(
                BAD_REQUEST,
                "type must be html, diff, block_kit, canvas or pull_request",
            )
        body: dict[str, Any] = {
            "channel_id": _required(params, "channel_id"),
            "type": view_type,
        }
        for key in _CODE_VIEW_REQUIRED[view_type]:
            if key == "blocks":
                blocks = params.get("blocks")
                if not isinstance(blocks, list) or not blocks:
                    raise ExecutionError(BAD_REQUEST, "blocks is required")
                body["blocks"] = blocks
            elif key == "content":
                body["content"] = _string(params, "content")
            else:
                body[key] = _required(params, key)
        for key in (
            "view_key",
            "name",
            "access_level",
            "agent_content_hash",
            "base_branch",
            "head_branch",
        ):
            if params.get(key) and key not in body:
                body[key] = params[key]
        domains = _id_list(params, "csp_resource_domains", required=False)
        if domains:
            body["csp"] = {"resource_domains": domains.split(",")}
        r = client.call("agents.conversations.setView", json_body=body)
        return {
            "channel_id": r.get("channel_id"),
            "view_id": r.get("view_id"),
            "type": r.get("type"),
            "file_id": r.get("file_id"),
            "canvas_id": r.get("canvas_id"),
            "content_version": r.get("content_version"),
        }

    def _remove_code_channel_view(self, params: dict, client: "_Client") -> dict:
        body = {"channel_id": _required(params, "channel_id")}
        view_key = params.get("view_key")
        view_id = params.get("view_id")
        if bool(view_key) == bool(view_id):
            raise ExecutionError(BAD_REQUEST, "pass view_key or view_id")
        if view_key:
            body["view_key"] = view_key
        else:
            body["view_id"] = view_id
        r = client.call("agents.conversations.removeView", json_body=body)
        return {"channel_id": r.get("channel_id"), "view_id": r.get("view_id")}

    def _set_code_channel_commands(self, params: dict, client: "_Client") -> dict:
        commands = params.get("commands")
        if not isinstance(commands, list) or len(commands) > 10:
            raise ExecutionError(
                BAD_REQUEST, "commands must list up to 10 commands (or [] to clear)"
            )
        cleaned = []
        for command in commands:
            if not isinstance(command, dict) or not isinstance(
                command.get("name"), str
            ):
                raise ExecutionError(BAD_REQUEST, "each command needs a name")
            cleaned.append(
                {
                    key: command[key]
                    for key in ("name", "description", "argument_hint")
                    if isinstance(command.get(key), str)
                }
            )
        r = client.call(
            "agents.conversations.setCommands",
            json_body={
                "channel_id": _required(params, "channel_id"),
                "commands": cleaned,
            },
        )
        return {
            "channel_id": r.get("channel_id"),
            "command_count": r.get("command_count"),
        }

    def _set_code_channel_properties(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"channel_id": _required(params, "channel_id")}
        code_channel = params.get("code_channel")
        if code_channel is not None and not isinstance(code_channel, dict):
            raise ExecutionError(BAD_REQUEST, "code_channel must be an object")
        code_channel = dict(code_channel or {})
        items = params.get("context_bar_items")
        if items is not None:
            if not isinstance(items, list) or not all(
                isinstance(i, dict) for i in items
            ):
                raise ExecutionError(
                    BAD_REQUEST, "context_bar_items must be a list of objects"
                )
            code_channel["context_bar_items"] = items
        if code_channel:
            body["code_channel"] = code_channel
        agent_resource = params.get("agent_resource")
        if agent_resource is not None:
            if not isinstance(agent_resource, dict):
                raise ExecutionError(BAD_REQUEST, "agent_resource must be an object")
            body["agent_resource"] = agent_resource
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST,
                "context_bar_items, code_channel or agent_resource is required",
            )
        r = client.call("agents.conversations.setProperties", json_body=body)
        return {"channel_id": r.get("channel_id"), "warning": r.get("warning")}

    # -- Work Objects ---------------------------------------------------------

    def _present_work_object_details(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"trigger_id": _required(params, "trigger_id")}
        metadata = params.get("metadata")
        if metadata is not None:
            if not isinstance(metadata, dict) or not metadata:
                raise ExecutionError(BAD_REQUEST, "metadata must be an object")
            body["metadata"] = metadata
        body.update(_work_object_answer(params))
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST, "metadata, error or user_auth_required is required"
            )
        client.call("entity.presentDetails", json_body=body)
        return {"ok": True}

    def _present_work_object_comments(self, params: dict, client: "_Client") -> dict:
        comments = params.get("comments")
        if not isinstance(comments, list) or len(comments) > 100:
            raise ExecutionError(BAD_REQUEST, "comments must list up to 100 comments")
        if not all(isinstance(c, dict) for c in comments):
            raise ExecutionError(BAD_REQUEST, "each comment must be an object")
        body: dict[str, Any] = {
            "trigger_id": _required(params, "trigger_id"),
            "comments": comments,
            **_work_object_answer(params),
        }
        for key in ("cursor", "delete_action_id"):
            if params.get(key):
                body[key] = params[key]
        if params.get("can_post_comment") is not None:
            body["can_post_comment"] = bool(params["can_post_comment"])
        client.call("entity.presentComments", json_body=body)
        return {"ok": True}

    def _acknowledge_work_object_comment(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {"trigger_id": _required(params, "trigger_id")}
        comment = params.get("comment")
        error = params.get("error")
        if comment is not None and error:
            raise ExecutionError(BAD_REQUEST, "pass comment or error, not both")
        if comment is not None:
            if not isinstance(comment, dict) or not comment:
                raise ExecutionError(BAD_REQUEST, "comment must be an object")
            body["comment"] = comment
        if error:
            body["error"] = _string(params, "error")
        client.call("entity.acknowledgeCommentAction", json_body=body)
        return {"ok": True}

    # -- Search ---------------------------------------------------------------

    def _search_workspace(self, params: dict, client: "_Client") -> dict:
        body: dict[str, Any] = {
            "query": _required(params, "query"),
            "action_token": _required(params, "action_token"),
        }
        for key, allowed in (
            ("channel_types", _SEARCH_CHANNEL_TYPES),
            ("content_types", _SEARCH_CONTENT_TYPES),
        ):
            values = _id_list(params, key, required=False)
            if values:
                values_list = values.split(",")
                unknown = set(values_list) - allowed
                if unknown:
                    raise ExecutionError(
                        BAD_REQUEST, f"{key} has unknown values: {sorted(unknown)}"
                    )
                body[key] = values_list
        clauses = params.get("term_clauses")
        if clauses:
            if (
                not isinstance(clauses, list)
                or len(clauses) > 5
                or not all(isinstance(c, str) and c for c in clauses)
            ):
                raise ExecutionError(
                    BAD_REQUEST, "term_clauses must list up to 5 strings"
                )
            body["term_clauses"] = clauses
        for key in ("context_channel_id", "cursor", "modifiers"):
            if params.get(key):
                body[key] = params[key]
        for key in ("before", "after"):
            value = _int(params, key)
            if value is not None:
                body[key] = value
        limit = _int(params, "limit")
        if limit is not None:
            body["limit"] = max(1, min(limit, 20))
        sort = params.get("sort")
        if sort:
            if sort not in ("score", "timestamp"):
                raise ExecutionError(BAD_REQUEST, "sort must be score or timestamp")
            body["sort"] = sort
        sort_dir = params.get("sort_dir")
        if sort_dir:
            if sort_dir not in ("asc", "desc"):
                raise ExecutionError(BAD_REQUEST, "sort_dir must be asc or desc")
            body["sort_dir"] = sort_dir
        for key in _SEARCH_FLAGS:
            if params.get(key) is not None:
                body[key] = bool(params[key])
        r = client.call("assistant.search.context", json_body=body)
        results = r.get("results") or {}
        return {
            "messages": [_search_message(m) for m in results.get("messages") or []],
            "files": [
                _pick(f, _SEARCH_FILE_FIELDS) for f in results.get("files") or []
            ],
            "channels": [
                _pick(c, _SEARCH_CHANNEL_FIELDS) for c in results.get("channels") or []
            ],
            "users": [
                _pick(u, _SEARCH_USER_FIELDS) for u in results.get("users") or []
            ],
            "next_cursor": _next_cursor(r),
        }

    def _get_search_info(self, params: dict, client: "_Client") -> dict:
        r = client.call("assistant.search.info")
        return {"is_ai_search_enabled": bool(r.get("is_ai_search_enabled"))}

    # -- Utilities ------------------------------------------------------------

    def _check_contact_discoverable(self, params: dict, client: "_Client") -> dict:
        r = client.call(
            "users.discoverableContacts.lookup",
            json_body={"email": _required(params, "email")},
        )
        return {"is_discoverable": bool(r.get("is_discoverable"))}

    def _map_enterprise_user_ids(self, params: dict, client: "_Client") -> dict:
        users = _id_list(params, "user_ids")
        if users.count(",") >= 400:
            raise ExecutionError(BAD_REQUEST, "user_ids takes up to 400 IDs")
        form = {"users": users, "to_old": _bool(params.get("to_old"))}
        if params.get("team_id"):
            form["team_id"] = params["team_id"]
        r = client.call("migration.exchange", form=form)
        return {
            "team_id": r.get("team_id"),
            "enterprise_id": r.get("enterprise_id"),
            "user_id_map": r.get("user_id_map") or {},
            "invalid_user_ids": r.get("invalid_user_ids") or [],
        }

    def _validate_blocks(self, params: dict, client: "_Client") -> dict:
        given = [key for key in ("blocks", "message", "view") if params.get(key)]
        if len(given) != 1:
            raise ExecutionError(
                BAD_REQUEST, "pass exactly one of blocks, message or view"
            )
        key = given[0]
        value = params[key]
        expected = list if key == "blocks" else dict
        if not isinstance(value, expected):
            raise ExecutionError(
                BAD_REQUEST,
                f"{key} must be {'a list' if key == 'blocks' else 'an object'}",
            )
        r = client.call(
            "blocks.validate",
            form={key: json.dumps(value)},
            accept_errors=("invalid_blocks", "invalid_message", "invalid_view"),
        )
        return {
            "valid": bool(r.get("ok")),
            "errors": [
                {
                    "pointer": e.get("pointer"),
                    "code": e.get("code"),
                    "message": e.get("message"),
                    "constraint": e.get("constraint"),
                }
                for e in r.get("errors") or []
                if isinstance(e, dict)
            ],
        }


class _Client:
    """Slack Web API calls for one request, bound to that request's token."""

    def __init__(self, http: HTTPClient, credentials: dict):
        token = (credentials or {}).get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        self._http = http
        self._auth = {"Authorization": f"Bearer {token}"}
        self._deadline = time.monotonic() + _CALL_BUDGET

    def post(self, path: str, **kwargs: Any) -> requests.Response:
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            raise ExecutionError(
                UPSTREAM_ERROR, "Slack did not answer in time", retryable=True
            )
        return self._http.post(path, timeout=remaining, **kwargs)

    def call(
        self,
        method: str,
        *,
        form: Optional[dict] = None,
        json_body: Optional[dict] = None,
        accept_errors: tuple = (),
    ) -> dict:
        if json_body is not None:
            resp = self.post(
                f"/{method}",
                data=json.dumps(json_body),
                headers={
                    **self._auth,
                    "Content-Type": "application/json; charset=utf-8",
                },
            )
        else:
            resp = self.post(f"/{method}", data=form or {}, headers=self._auth)
        try:
            payload = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"{method}: response was not JSON"
            ) from e
        if not isinstance(payload, dict):
            raise ExecutionError(UPSTREAM_ERROR, f"{method}: unexpected response")
        if not payload.get("ok") and payload.get("error") not in accept_errors:
            raise _slack_error(method, payload)
        return payload


def _slack_error(method: str, payload: dict) -> ExecutionError:
    code = payload.get("error") or "unknown_error"
    message = f"{method}: {code}"
    if code in _INVALID_TOKEN_ERRORS:
        return ExecutionError(INVALID_TOKEN, message)
    if code == "ratelimited":
        return ExecutionError(RATE_LIMITED, message, retryable=True)
    if code in _NOT_FOUND_ERRORS:
        return ExecutionError(NOT_FOUND, message)
    if code in _UPSTREAM_ERRORS:
        return ExecutionError(UPSTREAM_ERROR, message, retryable=True)
    if code == "missing_scope" and payload.get("needed"):
        message += f" (needs {payload['needed']}; reconnect with that permission)"
    elif code == "not_in_channel":
        message += " (invite the app to the channel first)"
    return ExecutionError(BAD_REQUEST, message)


# -- Helpers ------------------------------------------------------------------


def _required(params: dict, key: str) -> str:
    value = params.get(key)
    if not value or not isinstance(value, str):
        raise ExecutionError(BAD_REQUEST, f"{key} is required")
    return value


def _limit(params: dict, maximum: int = _MAX_PAGE, default: int = 100) -> str:
    try:
        value = int(params.get("limit", default))
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, "limit must be an integer")
    return str(max(1, min(value, maximum)))


_CANVAS_OPERATIONS = {
    "insert_after",
    "insert_before",
    "insert_at_start",
    "insert_at_end",
    "replace",
    "delete",
    "rename",
}


def _string(params: dict, key: str) -> str:
    value = params.get(key)
    if not isinstance(value, str):
        raise ExecutionError(BAD_REQUEST, f"{key} is required")
    return value


def _int(params: dict, key: str, required: bool = False) -> Optional[int]:
    value = params.get(key)
    if value is None or value == "":
        if required:
            raise ExecutionError(BAD_REQUEST, f"{key} is required")
        return None
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{key} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{key} must be an integer")


def _id_list(params: dict, key: str, required: bool = True) -> str:
    value = params.get(key)
    if isinstance(value, str):
        items = [v.strip() for v in value.split(",")]
    elif isinstance(value, list):
        items = [v.strip() for v in value if isinstance(v, str)]
    else:
        items = []
    items = [v for v in items if v]
    if required and not items:
        raise ExecutionError(BAD_REQUEST, f"{key} is required")
    return ",".join(items)


def _markdown(text: Any) -> dict:
    if not isinstance(text, str):
        raise ExecutionError(BAD_REQUEST, "markdown must be a string")
    return {"type": "markdown", "markdown": text}


def _canvas_access_body(params: dict) -> dict:
    return {"canvas_id": _required(params, "canvas_id"), **_access_targets(params)}


def _access_targets(params: dict) -> dict:
    channel_ids = _id_list(params, "channel_ids", required=False)
    user_ids = _id_list(params, "user_ids", required=False)
    if channel_ids and user_ids:
        raise ExecutionError(BAD_REQUEST, "pass channel_ids or user_ids, not both")
    if channel_ids:
        return {"channel_ids": channel_ids.split(",")}
    if user_ids:
        return {"user_ids": user_ids.split(",")}
    raise ExecutionError(BAD_REQUEST, "channel_ids or user_ids is required")


def _bool(value: Any) -> str:
    return "true" if value else "false"


def _next_cursor(payload: dict) -> Optional[str]:
    cursor = (payload.get("response_metadata") or {}).get("next_cursor")
    return cursor or None


def _file_bytes(params: dict) -> bytes:
    content = params.get("content")
    encoded = params.get("content_base64")
    if content and encoded:
        raise ExecutionError(BAD_REQUEST, "pass content or content_base64, not both")
    if encoded:
        try:
            data = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError):
            raise ExecutionError(BAD_REQUEST, "content_base64 is not valid base64")
    elif content:
        data = content.encode("utf-8")
    else:
        raise ExecutionError(BAD_REQUEST, "content or content_base64 is required")
    if not data:
        raise ExecutionError(BAD_REQUEST, "file content is empty")
    return data


def _channel(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "name": c.get("name"),
        "is_private": c.get("is_private", False),
        "is_archived": c.get("is_archived", False),
        "is_member": c.get("is_member", False),
        "topic": (c.get("topic") or {}).get("value", ""),
        "purpose": (c.get("purpose") or {}).get("value", ""),
        "num_members": c.get("num_members"),
        "created": c.get("created"),
    }


def _message(m: dict) -> dict:
    return {
        "ts": m.get("ts"),
        "user": m.get("user"),
        "bot_id": m.get("bot_id"),
        "subtype": m.get("subtype"),
        "text": m.get("text", ""),
        "thread_ts": m.get("thread_ts"),
        "reply_count": m.get("reply_count", 0),
        "reactions": [
            {"name": r.get("name"), "count": r.get("count", 0)}
            for r in m.get("reactions") or []
        ],
        "files": [
            {"id": f.get("id"), "name": f.get("name"), "title": f.get("title")}
            for f in m.get("files") or []
        ],
    }


def _user(u: dict) -> dict:
    profile = u.get("profile") or {}
    return {
        "id": u.get("id"),
        "name": u.get("name"),
        "real_name": u.get("real_name") or profile.get("real_name"),
        "display_name": profile.get("display_name"),
        "email": profile.get("email"),
        "title": profile.get("title"),
        "tz": u.get("tz"),
        "is_bot": u.get("is_bot", False),
        "is_admin": u.get("is_admin", False),
        "deleted": u.get("deleted", False),
    }


def _file(f: dict) -> dict:
    return {
        "id": f.get("id"),
        "title": f.get("title"),
        "name": f.get("name"),
        "permalink": f.get("permalink"),
    }


def _reaction(r: dict) -> dict:
    return {
        "name": r.get("name"),
        "count": r.get("count", 0),
        "users": r.get("users") or [],
    }


def _bookmark(b: dict) -> dict:
    return {
        "id": b.get("id"),
        "channel_id": b.get("channel_id"),
        "title": b.get("title"),
        "link": b.get("link"),
        "emoji": b.get("emoji"),
        "type": b.get("type"),
        "date_created": b.get("date_created"),
        "date_updated": b.get("date_updated"),
    }


def _profile(p: dict) -> dict:
    return {
        "real_name": p.get("real_name"),
        "display_name": p.get("display_name"),
        "email": p.get("email"),
        "phone": p.get("phone"),
        "title": p.get("title"),
        "pronouns": p.get("pronouns"),
        "status_text": p.get("status_text", ""),
        "status_emoji": p.get("status_emoji", ""),
        "status_expiration": p.get("status_expiration", 0),
        "image": p.get("image_192"),
        "fields": {
            field_id: {"value": f.get("value"), "label": f.get("label")}
            for field_id, f in (p.get("fields") or {}).items()
            if isinstance(f, dict)
        },
    }


def _dnd(r: dict) -> dict:
    return {
        "dnd_enabled": bool(r.get("dnd_enabled")),
        "next_dnd_start_ts": r.get("next_dnd_start_ts"),
        "next_dnd_end_ts": r.get("next_dnd_end_ts"),
        "snooze_enabled": bool(r.get("snooze_enabled")),
        "snooze_endtime": r.get("snooze_endtime"),
    }


def _file_detail(f: dict) -> dict:
    # permalink_public is left out: it embeds the file's pub_secret.
    return {
        "id": f.get("id"),
        "name": f.get("name"),
        "title": f.get("title"),
        "filetype": f.get("filetype"),
        "mimetype": f.get("mimetype"),
        "size": f.get("size"),
        "user": f.get("user"),
        "created": f.get("created"),
        "permalink": f.get("permalink"),
        "url_private": f.get("url_private"),
        "is_public": f.get("is_public", False),
        "channels": f.get("channels") or [],
        "groups": f.get("groups") or [],
        "ims": f.get("ims") or [],
    }


def _usergroup(g: dict) -> dict:
    prefs = g.get("prefs") or {}
    return {
        "id": g.get("id"),
        "team_id": g.get("team_id"),
        "name": g.get("name"),
        "handle": g.get("handle"),
        "description": g.get("description", ""),
        "is_disabled": bool(g.get("date_delete")),
        "user_count": g.get("user_count"),
        "users": g.get("users"),
        "channels": prefs.get("channels") or [],
    }


def _stream_content(params: dict, required: bool) -> dict:
    body: dict[str, Any] = {}
    text = params.get("markdown_text")
    chunks = params.get("chunks")
    if text and chunks:
        raise ExecutionError(BAD_REQUEST, "pass markdown_text or chunks, not both")
    if text:
        if not isinstance(text, str):
            raise ExecutionError(BAD_REQUEST, "markdown_text must be a string")
        body["markdown_text"] = text
    elif chunks:
        if not isinstance(chunks, list):
            raise ExecutionError(BAD_REQUEST, "chunks must be a list")
        body["chunks"] = chunks
    elif required:
        raise ExecutionError(BAD_REQUEST, "markdown_text or chunks is required")
    return body


def _view_payload(params: dict) -> dict:
    view = params.get("view")
    if not isinstance(view, dict) or not view:
        raise ExecutionError(BAD_REQUEST, "view is required")
    return view


def _view_trigger_body(params: dict) -> dict:
    body: dict[str, Any] = {"view": _view_payload(params)}
    trigger_id = params.get("trigger_id")
    pointer = params.get("interactivity_pointer")
    if bool(trigger_id) == bool(pointer):
        raise ExecutionError(BAD_REQUEST, "pass trigger_id or interactivity_pointer")
    if trigger_id:
        body["trigger_id"] = trigger_id
    else:
        body["interactivity_pointer"] = pointer
    return body


def _view(v: dict) -> dict:
    return {
        "id": v.get("id"),
        "type": v.get("type"),
        "external_id": v.get("external_id") or None,
        "callback_id": v.get("callback_id") or None,
        "hash": v.get("hash"),
        "root_view_id": v.get("root_view_id"),
        "previous_view_id": v.get("previous_view_id"),
        "state": (v.get("state") or {}).get("values") or {},
    }


def _call_users(params: dict) -> list:
    users = params.get("users")
    if not isinstance(users, list) or not users:
        raise ExecutionError(BAD_REQUEST, "users is required")
    out = []
    for u in users:
        if not isinstance(u, dict) or not (u.get("slack_id") or u.get("external_id")):
            raise ExecutionError(
                BAD_REQUEST, "each user needs a slack_id or an external_id"
            )
        out.append(
            {
                k: u[k]
                for k in ("slack_id", "external_id", "display_name", "avatar_url")
                if u.get(k)
            }
        )
    return out


def _call(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "title": c.get("title"),
        "external_unique_id": c.get("external_unique_id"),
        "external_display_id": c.get("external_display_id"),
        "join_url": c.get("join_url"),
        "desktop_app_join_url": c.get("desktop_app_join_url"),
        "date_start": c.get("date_start"),
        "date_end": c.get("date_end"),
        "users": c.get("users") or [],
    }


def _remote_file_ref(params: dict) -> dict:
    file_id = params.get("file_id")
    external_id = params.get("external_id")
    if file_id and external_id:
        raise ExecutionError(BAD_REQUEST, "pass file_id or external_id, not both")
    if file_id:
        return {"file": file_id}
    if external_id:
        return {"external_id": external_id}
    raise ExecutionError(BAD_REQUEST, "file_id or external_id is required")


def _remote_file(f: dict) -> dict:
    # permalink_public is left out: it embeds the file's pub_secret.
    return {
        "id": f.get("id"),
        "external_id": f.get("external_id"),
        "external_url": f.get("external_url"),
        "title": f.get("title"),
        "name": f.get("name"),
        "filetype": f.get("filetype"),
        "user": f.get("user"),
        "created": f.get("created"),
        "permalink": f.get("permalink"),
        "channels": f.get("channels") or [],
        "groups": f.get("groups") or [],
        "ims": f.get("ims") or [],
    }


def _external_team(o: dict) -> dict:
    return {
        "team_id": o.get("team_id"),
        "team_name": o.get("team_name"),
        "team_domain": o.get("team_domain"),
        "connection_status": o.get("connection_status"),
        "last_active_timestamp": o.get("last_active_timestamp"),
        "is_sponsored": bool(o.get("is_sponsored")),
        "public_channel_count": o.get("public_channel_count"),
        "private_channel_count": o.get("private_channel_count"),
        "im_channel_count": o.get("im_channel_count"),
        "mpim_channel_count": o.get("mpim_channel_count"),
        "connected_workspaces": [
            {"id": w.get("workspace_id"), "name": w.get("workspace_name")}
            for w in o.get("connected_workspaces") or []
        ],
    }


def _export_body(params: dict) -> dict:
    body: dict[str, Any] = {"list_id": _required(params, "list_id")}
    export_format = params.get("format") or "csv"
    if export_format not in ("csv", "json"):
        raise ExecutionError(BAD_REQUEST, "format must be csv or json")
    body["format"] = export_format
    for key in ("include_archived", "include_threads", "include_attachments"):
        if params.get(key) is not None:
            body[key] = bool(params[key])
    return body


def _list_column(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "key": c.get("key"),
        "name": c.get("name"),
        "type": c.get("type"),
        "is_primary_column": bool(c.get("is_primary_column")),
        "options": c.get("options"),
    }


def _list_summary(lst: dict) -> dict:
    metadata = lst.get("list_metadata") or {}
    limits = lst.get("list_limits") or {}
    return {
        "id": lst.get("id"),
        "title": lst.get("title") or lst.get("name"),
        "permalink": lst.get("permalink"),
        "row_count": limits.get("row_count"),
        "columns": [_list_column(c) for c in metadata.get("schema") or []],
    }


def _list_item(i: dict) -> dict:
    return {
        "id": i.get("id"),
        "list_id": i.get("list_id"),
        "parent_item_id": i.get("parent_record_id"),
        "date_created": i.get("date_created"),
        "created_by": i.get("created_by"),
        "updated_by": i.get("updated_by"),
        "updated_timestamp": i.get("updated_timestamp"),
        "archived": bool(i.get("archived")),
        "fields": i.get("fields") or [],
    }


def _connect_team(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "name": t.get("name"),
        "domain": t.get("domain"),
        "is_verified": bool(t.get("is_verified")),
    }


def _connect_user(u: dict) -> dict:
    return {"id": u.get("id"), "team_id": u.get("team_id"), "name": u.get("name")}


def _connect_invite(i: dict) -> dict:
    invite = i.get("invite") or {}
    channel = i.get("channel") or {}
    return {
        "id": invite.get("id"),
        "direction": i.get("direction"),
        "status": i.get("status"),
        "invite_type": i.get("invite_type"),
        "date_created": invite.get("date_created"),
        "date_invalid": invite.get("date_invalid"),
        "date_last_updated": i.get("date_last_updated"),
        "inviting_team": _connect_team(invite.get("inviting_team") or {}),
        "inviting_user": _connect_user(invite.get("inviting_user") or {}),
        "channel": {
            "id": channel.get("id"),
            "name": channel.get("name"),
            "is_private": bool(channel.get("is_private")),
        },
        "acceptances": [
            {
                "approval_status": a.get("approval_status"),
                "date_accepted": a.get("date_accepted"),
                "accepting_team": _connect_team(a.get("accepting_team") or {}),
                "accepting_user": _connect_user(a.get("accepting_user") or {}),
            }
            for a in i.get("acceptances") or []
        ],
    }


def _connect_invite_request(r: dict) -> dict:
    channel = r.get("channel") or {}
    target = r.get("target_user") or {}
    return {
        "id": r.get("id"),
        "date_created": r.get("date_created"),
        "date_last_updated": r.get("date_last_updated"),
        "expires_at": r.get("expires_at"),
        "date_denied": r.get("date_denied"),
        "is_external_limited": bool(r.get("is_external_limited")),
        "recipient_email": r.get("recipient_email") or target.get("recipient_email"),
        "recipient_user_id": target.get("recipient_user_id"),
        "inviting_team": _connect_team(r.get("inviting_team") or {}),
        "inviting_user": _connect_user(r.get("inviting_user") or {}),
        "channel": {
            "id": channel.get("id"),
            "name": channel.get("name"),
            "is_private": bool(channel.get("is_private")),
        },
    }


def _workflow_ref(params: dict) -> dict:
    workflow_id = params.get("workflow_id")
    workflow = params.get("workflow")
    if bool(workflow_id) == bool(workflow):
        raise ExecutionError(BAD_REQUEST, "pass workflow_id or workflow")
    if workflow_id:
        return {"workflow_id": workflow_id}
    return {
        "workflow": workflow,
        "workflow_app_id": _required(params, "workflow_app_id"),
    }


_AGENT_STATUSES = {"active", "processing", "suspended", "closed"}

_CODE_VIEW_REQUIRED = {
    "html": ("view_key", "content"),
    "diff": ("content",),
    "block_kit": ("view_key", "blocks"),
    "canvas": ("view_key", "canvas_id"),
    "pull_request": ("pr_url",),
}


def _agent_session(params: dict) -> dict:
    session: dict[str, Any] = {}
    for key in ("channel_id", "thread_ts"):
        if params.get(key):
            session[key] = params[key]
    if not session:
        raise ExecutionError(BAD_REQUEST, "channel_id or thread_ts is required")
    return session


def _canvas_comment(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "ts": c.get("ts"),
        "user_id": c.get("user_id"),
        "text": c.get("text"),
        "quoted_text": c.get("quoted_text"),
        "is_resolved": bool(c.get("is_resolved")),
        "replies": [
            {"ts": r.get("ts"), "user_id": r.get("user_id"), "text": r.get("text")}
            for r in c.get("replies") or []
        ],
        "has_more_replies": bool(c.get("has_more_replies")),
    }


_WORK_OBJECT_ERRORS = {
    "restricted",
    "internal_error",
    "not_found",
    "custom",
    "custom_partial_view",
    "timeout",
    "edit_error",
}


def _work_object_answer(params: dict) -> dict:
    body: dict[str, Any] = {}
    error = params.get("error")
    if error is not None:
        if (
            not isinstance(error, dict)
            or error.get("status") not in _WORK_OBJECT_ERRORS
        ):
            raise ExecutionError(
                BAD_REQUEST, "error needs a status such as not_found or custom"
            )
        body["error"] = error
    if params.get("user_auth_required"):
        body["user_auth_required"] = True
        body["user_auth_url"] = _required(params, "user_auth_url")
    return body


_SEARCH_CHANNEL_TYPES = {"public_channel", "private_channel", "mpim", "im"}
_SEARCH_CONTENT_TYPES = {"messages", "files", "channels", "users"}
_SEARCH_FLAGS = (
    "include_bots",
    "include_deleted_users",
    "include_context_messages",
    "include_message_blocks",
    "include_archived_channels",
    "highlight",
    "disable_semantic_search",
)
_SEARCH_MESSAGE_FIELDS = (
    "author_name",
    "author_user_id",
    "team_id",
    "channel_id",
    "channel_name",
    "message_ts",
    "thread_ts",
    "content",
    "is_author_bot",
    "permalink",
    "blocks",
)
_SEARCH_FILE_FIELDS = (
    "file_id",
    "title",
    "file_type",
    "content",
    "permalink",
    "author_user_id",
    "author_name",
    "uploader_user_id",
    "team_id",
    "date_created",
    "date_updated",
)
_SEARCH_CHANNEL_FIELDS = (
    "channel_id",
    "name",
    "topic",
    "purpose",
    "permalink",
    "team_id",
    "creator_user_id",
    "creator_name",
    "date_created",
    "date_updated",
)
_SEARCH_USER_FIELDS = (
    "user_id",
    "team_id",
    "name",
    "real_name",
    "display_name",
    "title",
    "email",
    "is_bot",
    "is_deleted",
    "permalink",
)


def _pick(obj: dict, fields: tuple) -> dict:
    return {key: obj[key] for key in fields if key in obj}


def _search_message(m: dict) -> dict:
    message = _pick(m, _SEARCH_MESSAGE_FIELDS)
    context = m.get("context_messages")
    if isinstance(context, dict):
        message["context_messages"] = {
            side: [
                {
                    "ts": c.get("ts"),
                    "user_id": c.get("user_id") or c.get("user_id:"),
                    "text": c.get("text"),
                }
                for c in context.get(side) or []
            ]
            for side in ("before", "after")
        }
    return message
