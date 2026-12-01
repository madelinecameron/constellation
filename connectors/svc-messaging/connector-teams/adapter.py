"""Microsoft Teams (Graph) provider adapter — pure business logic.

Capability map:
    teams.list_teams              -> GET /me/joinedTeams
    teams.list_channels           -> GET /teams/{team_id}/channels
    teams.list_channel_messages   -> GET /teams/{team_id}/channels/{channel_id}/messages
    teams.send_channel_message    -> POST /teams/{team_id}/channels/{channel_id}/messages
    teams.list_chats              -> GET /me/chats
    teams.list_chat_messages      -> GET /me/chats/{chat_id}/messages
    teams.send_chat_message       -> POST /me/chats/{chat_id}/messages
    teams.create_chat             -> POST /chats (1:1 or group)
    teams.get_me                  -> GET /me
    teams.get_my_presence         -> GET /me/presence
    teams.get_user_presence       -> GET /users/{user_id}/presence
    teams.get_presences           -> POST /communications/getPresencesByUserId
    teams.set_preferred_presence  -> POST /me/presence/setUserPreferredPresence
    teams.clear_preferred_presence -> POST /me/presence/clearUserPreferredPresence
    teams.set_status_message      -> POST /me/presence/setStatusMessage
    teams.get_team                -> GET /teams/{team_id}
    teams.list_all_teams          -> GET /teams
    teams.list_associated_teams   -> GET /me/teamwork/associatedTeams
    teams.create_team             -> POST /teams (202, async)
    teams.update_team             -> PATCH /teams/{team_id}
    teams.archive_team            -> POST /teams/{team_id}/archive (202, async)
    teams.unarchive_team          -> POST /teams/{team_id}/unarchive (202, async)
    teams.clone_team              -> POST /teams/{team_id}/clone (202, async)
    teams.get_team_operation      -> GET /teams/{team_id}/operations/{operation_id}
    teams.get_team_member         -> GET /teams/{team_id}/members/{membership_id}
    teams.add_team_member         -> POST /teams/{team_id}/members
    teams.update_team_member      -> PATCH /teams/{team_id}/members/{membership_id}
    teams.remove_team_member      -> DELETE /teams/{team_id}/members/{membership_id}
    teams.add_team_members        -> POST /teams/{team_id}/members/add
    teams.remove_team_members     -> POST /teams/{team_id}/members/remove
    teams.delete_team             -> DELETE /groups/{team_id}
    Channel caps use /teams/{team_id}/channels/{channel_id}[/...]:
      get/update/delete_channel, archive/unarchive (202), filesFolder,
      members CRUD, messages/{id}, replies, softDelete, undoSoftDelete,
      setReaction, unsetReaction, messages/delta, tabs, provisionEmail,
      removeEmail, sharedWithTeams[/{id}[/allowedMembers]],
      doesUserHaveAccess(...), messages/{id}[/replies/{id}]/hostedContents.
    teams.get_primary_channel     -> GET /teams/{team_id}/primaryChannel
    teams.list_all_channels       -> GET /teams/{team_id}/allChannels
    teams.list_incoming_channels  -> GET /teams/{team_id}/incomingChannels
    Chat caps use /chats/{chat_id}[/...]: get/update chat, messages/{id},
      setReaction, unsetReaction, pinnedMessages, hideForUser,
      unhideForUser, markChatReadForUser, markChatUnreadForUser, members.
    Chat soft delete uses /me/chats/{chat_id}/messages/{id}/softDelete.
    teams.list_chat_message_hosted_contents -> GET /chats/{chat_id}/messages/{id}/hostedContents
    teams.find_meeting_by_join_url -> GET /me/onlineMeetings?$filter=JoinWebUrl eq '...'
    teams.create_or_get_meeting   -> POST /me/onlineMeetings/createOrGet
    teams.list_attendance_records -> GET .../attendanceReports/{report_id}/attendanceRecords
    teams.list_transcripts        -> GET /me/onlineMeetings/{meeting_id}/transcripts
    teams.get_transcript          -> GET .../transcripts/{transcript_id}
    teams.get_transcript_content  -> GET .../transcripts/{transcript_id}/content (VTT)
    teams.get_transcript_metadata -> GET .../transcripts/{transcript_id}/metadataContent
    teams.list_recordings         -> GET /me/onlineMeetings/{meeting_id}/recordings
    teams.get_recording           -> GET .../recordings/{recording_id} (metadata)
    teams.send_activity_notification      -> POST /users/{user_id}/teamwork/sendActivityNotification
    teams.send_team_activity_notification -> POST /teams/{team_id}/sendActivityNotification
    teams.send_chat_activity_notification -> POST /chats/{chat_id}/sendActivityNotification
    teams.send_activity_notification_to_recipients -> POST /teamwork/sendActivityNotificationToRecipients
    App catalog caps use /appCatalogs/teamsApps[/{app_id}].
    Installed app caps use {base}/installedApps[/{installation_id}[/upgrade]]
      where base is /teams/{team_id}, /chats/{chat_id} or
      /users/{user_id}/teamwork; teams.get_user_app_chat adds /chat.
    teams.get/update_app_settings -> /teamwork/teamsAppSettings
    Shifts caps use /teams/{team_id}/schedule[/{collection}[/{id}[/{action}]]]
      for schedulingGroups, shifts, openShifts, timesOff, timeOffReasons,
      timeOffRequests, swapShiftsChangeRequests, offerShiftRequests,
      openShiftChangeRequests, timeCards and dayNotes.
    teams.get/update_shift_preferences -> /users/{user_id}/settings/shiftPreferences
    teams.*_workforce_integration(s) -> /teamwork/workforceIntegrations[/{id}]
    Presence work location, chat delete, restore and access removal, replyWithQuote,
      channel allMembers and enabledApps, incoming channel removal, /teamwork,
      team photo metadata, permissionGrants, app bots, targeted message deletes.
    Virtual event caps use /solutions/virtualEvents/{webinars|townhalls}
      [/getByUserRole(...)|/{id}[/sessions|/presenters|/registrations|
      /registrationConfiguration[/questions]|/publish|/cancel]].

Notes:
    - Channel messages: bots and users have separate write permissions; this
      adapter posts as the signed-in user (delegated). For bot personas, use
      a separate connector with application permissions.
    - HTML and plain-text bodies are both supported; default Text.
"""

import json
import os
import re
import uuid
from urllib.parse import parse_qs, parse_qsl, quote, urlparse
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    probe_verify,
)
from constellation_connector.microsoft_graph import (
    GRAPH_BASE,
    TENANT_COMMON,
    graph_client_from_credentials,
)


class TeamsAdapter:
    """Adapter for Microsoft Teams via the Graph API."""

    def __init__(
        self,
        tenant: str = TENANT_COMMON,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.tenant = tenant or os.environ.get("MS_TENANT", TENANT_COMMON)
        self.client_id = client_id or os.environ.get("MS_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("MS_CLIENT_SECRET")
        self._graph_client_factory = graph_client_from_credentials

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "teams.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "teams.list_teams": self._list_teams,
            "teams.list_channels": self._list_channels,
            "teams.list_channel_messages": self._list_channel_messages,
            "teams.send_channel_message": self._send_channel_message,
            "teams.list_chats": self._list_chats,
            "teams.list_chat_messages": self._list_chat_messages,
            "teams.send_chat_message": self._send_chat_message,
            "teams.create_chat": self._create_chat,
            "teams.create_meeting": self._create_meeting,
            "teams.get_meeting": self._get_meeting,
            "teams.update_meeting": self._update_meeting,
            "teams.delete_meeting": self._delete_meeting,
            "teams.list_attendance_reports": self._list_attendance_reports,
            "teams.get_attendance_report": self._get_attendance_report,
            "teams.list_team_members": self._list_team_members,
            "teams.list_chat_members": self._list_chat_members,
            "teams.get_me": self._get_me,
            "teams.get_my_presence": self._get_my_presence,
            "teams.get_user_presence": self._get_user_presence,
            "teams.get_presences": self._get_presences,
            "teams.set_preferred_presence": self._set_preferred_presence,
            "teams.clear_preferred_presence": self._clear_preferred_presence,
            "teams.set_status_message": self._set_status_message,
            "teams.get_team": self._get_team,
            "teams.list_all_teams": self._list_all_teams,
            "teams.list_associated_teams": self._list_associated_teams,
            "teams.create_team": self._create_team,
            "teams.update_team": self._update_team,
            "teams.archive_team": self._archive_team,
            "teams.unarchive_team": self._unarchive_team,
            "teams.clone_team": self._clone_team,
            "teams.get_team_operation": self._get_team_operation,
            "teams.get_team_member": self._get_team_member,
            "teams.add_team_member": self._add_team_member,
            "teams.update_team_member": self._update_team_member,
            "teams.remove_team_member": self._remove_team_member,
            "teams.get_channel": self._get_channel,
            "teams.get_primary_channel": self._get_primary_channel,
            "teams.list_all_channels": self._list_all_channels,
            "teams.list_incoming_channels": self._list_incoming_channels,
            "teams.create_channel": self._create_channel,
            "teams.update_channel": self._update_channel,
            "teams.delete_channel": self._delete_channel,
            "teams.archive_channel": self._archive_channel,
            "teams.unarchive_channel": self._unarchive_channel,
            "teams.get_channel_files_folder": self._get_channel_files_folder,
            "teams.list_channel_members": self._list_channel_members,
            "teams.get_channel_member": self._get_channel_member,
            "teams.add_channel_member": self._add_channel_member,
            "teams.update_channel_member": self._update_channel_member,
            "teams.remove_channel_member": self._remove_channel_member,
            "teams.get_channel_message": self._get_channel_message,
            "teams.list_message_replies": self._list_message_replies,
            "teams.get_message_reply": self._get_message_reply,
            "teams.reply_to_channel_message": self._reply_to_channel_message,
            "teams.update_channel_message": self._update_channel_message,
            "teams.soft_delete_channel_message": self._soft_delete_channel_message,
            "teams.undo_soft_delete_channel_message": self._undo_soft_delete_channel_message,
            "teams.set_channel_message_reaction": self._set_channel_message_reaction,
            "teams.unset_channel_message_reaction": self._unset_channel_message_reaction,
            "teams.list_channel_messages_delta": self._list_channel_messages_delta,
            "teams.get_chat": self._get_chat,
            "teams.update_chat": self._update_chat,
            "teams.get_chat_message": self._get_chat_message,
            "teams.update_chat_message": self._update_chat_message,
            "teams.soft_delete_chat_message": self._soft_delete_chat_message,
            "teams.undo_soft_delete_chat_message": self._undo_soft_delete_chat_message,
            "teams.set_chat_message_reaction": self._set_chat_message_reaction,
            "teams.unset_chat_message_reaction": self._unset_chat_message_reaction,
            "teams.list_pinned_messages": self._list_pinned_messages,
            "teams.pin_chat_message": self._pin_chat_message,
            "teams.unpin_chat_message": self._unpin_chat_message,
            "teams.hide_chat": self._hide_chat,
            "teams.unhide_chat": self._unhide_chat,
            "teams.mark_chat_read": self._mark_chat_read,
            "teams.mark_chat_unread": self._mark_chat_unread,
            "teams.get_chat_member": self._get_chat_member,
            "teams.add_chat_member": self._add_chat_member,
            "teams.remove_chat_member": self._remove_chat_member,
            "teams.find_meeting_by_join_url": self._find_meeting_by_join_url,
            "teams.create_or_get_meeting": self._create_or_get_meeting,
            "teams.list_attendance_records": self._list_attendance_records,
            "teams.list_transcripts": self._list_transcripts,
            "teams.get_transcript": self._get_transcript,
            "teams.get_transcript_content": self._get_transcript_content,
            "teams.list_recordings": self._list_recordings,
            "teams.get_recording": self._get_recording,
            "teams.send_activity_notification": self._send_activity_notification,
            "teams.send_team_activity_notification": self._send_team_activity_notification,
            "teams.send_chat_activity_notification": self._send_chat_activity_notification,
            "teams.list_catalog_apps": self._list_catalog_apps,
            "teams.get_catalog_app": self._get_catalog_app,
            "teams.delete_catalog_app": self._delete_catalog_app,
            "teams.list_team_apps": self._list_team_apps,
            "teams.get_team_app": self._get_team_app,
            "teams.install_team_app": self._install_team_app,
            "teams.upgrade_team_app": self._upgrade_team_app,
            "teams.uninstall_team_app": self._uninstall_team_app,
            "teams.list_chat_apps": self._list_chat_apps,
            "teams.get_chat_app": self._get_chat_app,
            "teams.install_chat_app": self._install_chat_app,
            "teams.upgrade_chat_app": self._upgrade_chat_app,
            "teams.uninstall_chat_app": self._uninstall_chat_app,
            "teams.list_user_apps": self._list_user_apps,
            "teams.get_user_app": self._get_user_app,
            "teams.install_user_app": self._install_user_app,
            "teams.upgrade_user_app": self._upgrade_user_app,
            "teams.uninstall_user_app": self._uninstall_user_app,
            "teams.get_user_app_chat": self._get_user_app_chat,
            "teams.get_app_settings": self._get_app_settings,
            "teams.update_app_settings": self._update_app_settings,
            "teams.list_channel_tabs": self._list_channel_tabs,
            "teams.get_channel_tab": self._get_channel_tab,
            "teams.create_channel_tab": self._create_channel_tab,
            "teams.update_channel_tab": self._update_channel_tab,
            "teams.delete_channel_tab": self._delete_channel_tab,
            "teams.list_chat_tabs": self._list_chat_tabs,
            "teams.get_chat_tab": self._get_chat_tab,
            "teams.create_chat_tab": self._create_chat_tab,
            "teams.update_chat_tab": self._update_chat_tab,
            "teams.delete_chat_tab": self._delete_chat_tab,
            "teams.list_tags": self._list_tags,
            "teams.get_tag": self._get_tag,
            "teams.create_tag": self._create_tag,
            "teams.update_tag": self._update_tag,
            "teams.delete_tag": self._delete_tag,
            "teams.list_tag_members": self._list_tag_members,
            "teams.get_tag_member": self._get_tag_member,
            "teams.add_tag_member": self._add_tag_member,
            "teams.remove_tag_member": self._remove_tag_member,
            "teams.provision_channel_email": self._provision_channel_email,
            "teams.remove_channel_email": self._remove_channel_email,
            "teams.list_channel_shared_teams": self._list_channel_shared_teams,
            "teams.get_channel_shared_team": self._get_channel_shared_team,
            "teams.list_shared_team_allowed_members": self._list_shared_team_allowed_members,
            "teams.unshare_channel": self._unshare_channel,
            "teams.check_channel_access": self._check_channel_access,
            "teams.list_channel_message_hosted_contents": self._list_channel_message_hosted_contents,
            "teams.list_chat_message_hosted_contents": self._list_chat_message_hosted_contents,
            "teams.add_team_members": self._add_team_members,
            "teams.remove_team_members": self._remove_team_members,
            "teams.delete_team": self._delete_team,
            "teams.send_activity_notification_to_recipients": self._send_activity_notification_to_recipients,
            "teams.get_transcript_metadata": self._get_transcript_metadata,
            "teams.get_schedule": self._get_schedule,
            "teams.configure_schedule": self._configure_schedule,
            "teams.share_schedule": self._share_schedule,
            "teams.list_scheduling_groups": self._list_scheduling_groups,
            "teams.get_scheduling_group": self._get_scheduling_group,
            "teams.create_scheduling_group": self._create_scheduling_group,
            "teams.update_scheduling_group": self._update_scheduling_group,
            "teams.delete_scheduling_group": self._delete_scheduling_group,
            "teams.list_shifts": self._list_shifts,
            "teams.get_shift": self._get_shift,
            "teams.create_shift": self._create_shift,
            "teams.update_shift": self._update_shift,
            "teams.delete_shift": self._delete_shift,
            "teams.list_open_shifts": self._list_open_shifts,
            "teams.get_open_shift": self._get_open_shift,
            "teams.create_open_shift": self._create_open_shift,
            "teams.update_open_shift": self._update_open_shift,
            "teams.delete_open_shift": self._delete_open_shift,
            "teams.list_times_off": self._list_times_off,
            "teams.get_time_off": self._get_time_off,
            "teams.create_time_off": self._create_time_off,
            "teams.update_time_off": self._update_time_off,
            "teams.delete_time_off": self._delete_time_off,
            "teams.list_time_off_reasons": self._list_time_off_reasons,
            "teams.get_time_off_reason": self._get_time_off_reason,
            "teams.create_time_off_reason": self._create_time_off_reason,
            "teams.update_time_off_reason": self._update_time_off_reason,
            "teams.delete_time_off_reason": self._delete_time_off_reason,
            "teams.list_time_off_requests": self._list_time_off_requests,
            "teams.get_time_off_request": self._get_time_off_request,
            "teams.create_time_off_request": self._create_time_off_request,
            "teams.approve_time_off_request": self._approve_time_off_request,
            "teams.decline_time_off_request": self._decline_time_off_request,
            "teams.delete_time_off_request": self._delete_time_off_request,
            "teams.list_swap_shift_requests": self._list_swap_shift_requests,
            "teams.get_swap_shift_request": self._get_swap_shift_request,
            "teams.create_swap_shift_request": self._create_swap_shift_request,
            "teams.approve_swap_shift_request": self._approve_swap_shift_request,
            "teams.decline_swap_shift_request": self._decline_swap_shift_request,
            "teams.list_offer_shift_requests": self._list_offer_shift_requests,
            "teams.get_offer_shift_request": self._get_offer_shift_request,
            "teams.create_offer_shift_request": self._create_offer_shift_request,
            "teams.approve_offer_shift_request": self._approve_offer_shift_request,
            "teams.decline_offer_shift_request": self._decline_offer_shift_request,
            "teams.list_open_shift_requests": self._list_open_shift_requests,
            "teams.get_open_shift_request": self._get_open_shift_request,
            "teams.create_open_shift_request": self._create_open_shift_request,
            "teams.approve_open_shift_request": self._approve_open_shift_request,
            "teams.decline_open_shift_request": self._decline_open_shift_request,
            "teams.list_time_cards": self._list_time_cards,
            "teams.get_time_card": self._get_time_card,
            "teams.create_time_card": self._create_time_card,
            "teams.update_time_card": self._update_time_card,
            "teams.delete_time_card": self._delete_time_card,
            "teams.clock_in": self._clock_in,
            "teams.clock_out": self._clock_out,
            "teams.start_break": self._start_break,
            "teams.end_break": self._end_break,
            "teams.confirm_time_card": self._confirm_time_card,
            "teams.list_day_notes": self._list_day_notes,
            "teams.get_day_note": self._get_day_note,
            "teams.create_day_note": self._create_day_note,
            "teams.update_day_note": self._update_day_note,
            "teams.delete_day_note": self._delete_day_note,
            "teams.get_shift_preferences": self._get_shift_preferences,
            "teams.update_shift_preferences": self._update_shift_preferences,
            "teams.list_workforce_integrations": self._list_workforce_integrations,
            "teams.get_workforce_integration": self._get_workforce_integration,
            "teams.create_workforce_integration": self._create_workforce_integration,
            "teams.update_workforce_integration": self._update_workforce_integration,
            "teams.delete_workforce_integration": self._delete_workforce_integration,
            "teams.list_my_webinars": self._list_my_webinars,
            "teams.list_user_webinars": self._list_user_webinars,
            "teams.get_webinar": self._get_webinar,
            "teams.create_webinar": self._create_webinar,
            "teams.update_webinar": self._update_webinar,
            "teams.publish_webinar": self._publish_webinar,
            "teams.cancel_webinar": self._cancel_webinar,
            "teams.set_webinar_external_id": self._set_webinar_external_id,
            "teams.list_webinar_sessions": self._list_webinar_sessions,
            "teams.get_webinar_session": self._get_webinar_session,
            "teams.list_webinar_presenters": self._list_webinar_presenters,
            "teams.get_webinar_presenter": self._get_webinar_presenter,
            "teams.add_webinar_presenter": self._add_webinar_presenter,
            "teams.update_webinar_presenter": self._update_webinar_presenter,
            "teams.remove_webinar_presenter": self._remove_webinar_presenter,
            "teams.get_webinar_registration_config": self._get_webinar_registration_config,
            "teams.list_webinar_registration_questions": self._list_webinar_registration_questions,
            "teams.add_webinar_registration_question": self._add_webinar_registration_question,
            "teams.delete_webinar_registration_question": self._delete_webinar_registration_question,
            "teams.register_for_webinar": self._register_for_webinar,
            "teams.get_webinar_registration": self._get_webinar_registration,
            "teams.cancel_webinar_registration": self._cancel_webinar_registration,
            "teams.list_webinar_attendance_reports": self._list_webinar_attendance_reports,
            "teams.get_webinar_attendance_report": self._get_webinar_attendance_report,
            "teams.list_webinar_attendance_records": self._list_webinar_attendance_records,
            "teams.list_my_townhalls": self._list_my_townhalls,
            "teams.get_townhall": self._get_townhall,
            "teams.create_townhall": self._create_townhall,
            "teams.update_townhall": self._update_townhall,
            "teams.publish_townhall": self._publish_townhall,
            "teams.cancel_townhall": self._cancel_townhall,
            "teams.set_townhall_external_id": self._set_townhall_external_id,
            "teams.list_townhall_sessions": self._list_townhall_sessions,
            "teams.get_townhall_session": self._get_townhall_session,
            "teams.list_townhall_presenters": self._list_townhall_presenters,
            "teams.get_townhall_presenter": self._get_townhall_presenter,
            "teams.add_townhall_presenter": self._add_townhall_presenter,
            "teams.remove_townhall_presenter": self._remove_townhall_presenter,
            "teams.get_townhall_registration_config": self._get_townhall_registration_config,
            "teams.get_townhall_registration": self._get_townhall_registration,
            "teams.cancel_townhall_registration": self._cancel_townhall_registration,
            "teams.list_townhall_attendance_reports": self._list_townhall_attendance_reports,
            "teams.get_townhall_attendance_report": self._get_townhall_attendance_report,
            "teams.list_townhall_attendance_records": self._list_townhall_attendance_records,
            "teams.set_work_location": self._set_work_location,
            "teams.set_automatic_work_location": self._set_automatic_work_location,
            "teams.clear_work_location": self._clear_work_location,
            "teams.clear_automatic_work_location": self._clear_automatic_work_location,
            "teams.delete_chat": self._delete_chat,
            "teams.restore_deleted_chat": self._restore_deleted_chat,
            "teams.remove_chat_access_for_user": self._remove_chat_access_for_user,
            "teams.reply_with_quote": self._reply_with_quote,
            "teams.list_all_channel_members": self._list_all_channel_members,
            "teams.list_channel_enabled_apps": self._list_channel_enabled_apps,
            "teams.enable_channel_app": self._enable_channel_app,
            "teams.disable_channel_app": self._disable_channel_app,
            "teams.remove_incoming_channel": self._remove_incoming_channel,
            "teams.get_teamwork_settings": self._get_teamwork_settings,
            "teams.get_user_teamwork": self._get_user_teamwork,
            "teams.get_team_photo": self._get_team_photo,
            "teams.list_team_permission_grants": self._list_team_permission_grants,
            "teams.list_chat_permission_grants": self._list_chat_permission_grants,
            "teams.get_catalog_app_bot": self._get_catalog_app_bot,
            "teams.delete_targeted_chat_message": self._delete_targeted_chat_message,
            "teams.delete_targeted_channel_message": self._delete_targeted_channel_message,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _graph(self, credentials: dict):
        return self._graph_client_factory(
            credentials=credentials,
            tenant=self.tenant,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )

    # -- User and presence ----------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        me = graph.get("/me", params={"$select": _ME_SELECT})
        return {"user": _strip_user(me)}

    def _get_my_presence(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return {"presence": _strip_presence(graph.get("/me/presence"))}

    def _get_user_presence(self, params: dict, credentials: dict) -> dict:
        user_id = _id(params, "user_id")
        graph = self._graph(credentials)
        return {"presence": _strip_presence(graph.get(f"/users/{user_id}/presence"))}

    def _get_presences(self, params: dict, credentials: dict) -> dict:
        ids = params.get("user_ids") or []
        if not ids or len(ids) > 650:
            raise ExecutionError(BAD_REQUEST, "user_ids must contain 1 to 650 IDs")
        graph = self._graph(credentials)
        page = graph.post(
            "/communications/getPresencesByUserId", json={"ids": list(ids)}
        )
        return {"presences": [_strip_presence(p) for p in page.get("value", [])]}

    def _set_preferred_presence(self, params: dict, credentials: dict) -> dict:
        availability = _required(params, "availability")
        if availability not in _PREFERRED_ACTIVITY:
            raise ExecutionError(
                BAD_REQUEST,
                f"availability must be one of {sorted(_PREFERRED_ACTIVITY)}",
            )
        body: dict = {
            "availability": availability,
            "activity": _PREFERRED_ACTIVITY[availability],
        }
        if params.get("expiration_duration"):
            body["expirationDuration"] = params["expiration_duration"]
        graph = self._graph(credentials)
        graph.post("/me/presence/setUserPreferredPresence", json=body)
        return {"updated": True, "availability": availability}

    def _clear_preferred_presence(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        graph.post("/me/presence/clearUserPreferredPresence", json={})
        return {"cleared": True}

    def _set_status_message(self, params: dict, credentials: dict) -> dict:
        message = params.get("message")
        if message is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: message")
        status: dict = {"message": {"content": message, "contentType": "text"}}
        if params.get("expires_at"):
            status["expiryDateTime"] = {
                "dateTime": params["expires_at"],
                "timeZone": params.get("time_zone") or "UTC",
            }
        graph = self._graph(credentials)
        graph.post("/me/presence/setStatusMessage", json={"statusMessage": status})
        return {"updated": True, "message": message}

    # -- Teams / channels -----------------------------------------------------

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        page = graph.get(
            "/me/joinedTeams",
            params={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "teams": [
                {
                    "id": t.get("id"),
                    "display_name": t.get("displayName"),
                    "description": t.get("description"),
                    "is_archived": t.get("isArchived"),
                    "visibility": t.get("visibility"),
                    "web_url": t.get("webUrl"),
                }
                for t in page.get("value", [])
            ]
        }

    def _get_team(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        graph = self._graph(credentials)
        return {"team": _strip_team(graph.get(f"/teams/{team_id}"))}

    def _list_all_teams(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        query = {"$top": str(_clamp(params.get("top", 50), 1, 100))}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        page = _page(graph, params, "/teams", query=query)
        return {
            "teams": [_strip_team(t) for t in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _list_associated_teams(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        page = _page(graph, params, "/me/teamwork/associatedTeams")
        return {
            "teams": [
                {
                    "id": t.get("id"),
                    "display_name": t.get("displayName"),
                    "tenant_id": t.get("tenantId"),
                }
                for t in page.get("value", [])
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _create_team(self, params: dict, credentials: dict) -> dict:
        display_name = _required(params, "display_name")
        template = params.get("template") or "standard"
        if not template.replace("_", "").isalnum():
            raise ExecutionError(BAD_REQUEST, "template must be a template name")
        body: dict = {
            "template@odata.bind": f"{GRAPH_BASE}/teamsTemplates('{template}')",
            "displayName": display_name,
        }
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("visibility"):
            body["visibility"] = _one_of(
                params["visibility"], "visibility", ("private", "public")
            )
        if params.get("first_channel_name"):
            body["firstChannelName"] = params["first_channel_name"]
        graph = self._graph(credentials)
        return _post_accepted(graph, "/teams", body)

    def _update_team(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        body: dict = {}
        for src, dst in (
            ("display_name", "displayName"),
            ("description", "description"),
            ("member_settings", "memberSettings"),
            ("guest_settings", "guestSettings"),
            ("messaging_settings", "messagingSettings"),
            ("fun_settings", "funSettings"),
        ):
            if src in params:
                body[dst] = params[src]
        if "visibility" in params:
            body["visibility"] = _one_of(
                params["visibility"], "visibility", ("private", "public")
            )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        graph = self._graph(credentials)
        graph.patch(f"/teams/{team_id}", json=body)
        return {"updated": True, "team_id": params["team_id"]}

    def _archive_team(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        body = {}
        if params.get("set_site_read_only") is not None:
            body["shouldSetSpoSiteReadOnlyForMembers"] = bool(
                params["set_site_read_only"]
            )
        graph = self._graph(credentials)
        return _post_accepted(graph, f"/teams/{team_id}/archive", body or None)

    def _unarchive_team(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        graph = self._graph(credentials)
        return _post_accepted(graph, f"/teams/{team_id}/unarchive", None)

    def _clone_team(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        parts = params.get("parts_to_clone") or []
        if not parts:
            raise ExecutionError(BAD_REQUEST, "parts_to_clone must not be empty")
        for part in parts:
            _one_of(part, "parts_to_clone", _CLONE_PARTS)
        body: dict = {
            "displayName": _required(params, "display_name"),
            "mailNickname": _required(params, "mail_nickname"),
            "partsToClone": ",".join(parts),
        }
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("visibility"):
            body["visibility"] = _one_of(
                params["visibility"], "visibility", ("private", "public")
            )
        graph = self._graph(credentials)
        return _post_accepted(graph, f"/teams/{team_id}/clone", body)

    def _get_team_operation(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        operation_id = _id(params, "operation_id")
        graph = self._graph(credentials)
        op = graph.get(f"/teams/{team_id}/operations/{operation_id}")
        return {
            "operation": {
                "id": op.get("id"),
                "operation_type": op.get("operationType"),
                "status": op.get("status"),
                "created_at": op.get("createdDateTime"),
                "last_action_at": op.get("lastActionDateTime"),
                "attempts_count": op.get("attemptsCount"),
                "target_resource_id": op.get("targetResourceId"),
                "target_resource_location": op.get("targetResourceLocation"),
                "error": op.get("error"),
            }
        }

    def _list_channels(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        graph = self._graph(credentials)
        page = graph.get(
            f"/teams/{team_id}/channels",
            params={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {"channels": [_strip_channel(c) for c in page.get("value", [])]}

    def _get_channel(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return {"channel": _strip_channel(graph.get(_channel_path(params)))}

    def _get_primary_channel(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        graph = self._graph(credentials)
        channel = graph.get(f"/teams/{team_id}/primaryChannel")
        return {"channel": _strip_channel(channel)}

    def _list_all_channels(self, params: dict, credentials: dict) -> dict:
        return self._list_team_channel_set(params, credentials, "allChannels")

    def _list_incoming_channels(self, params: dict, credentials: dict) -> dict:
        return self._list_team_channel_set(params, credentials, "incomingChannels")

    def _list_team_channel_set(
        self, params: dict, credentials: dict, segment: str
    ) -> dict:
        team_id = _id(params, "team_id")
        graph = self._graph(credentials)
        query = {}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        page = _page(graph, params, f"/teams/{team_id}/{segment}", query=query or None)
        return {
            "channels": [_strip_channel(c) for c in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _create_channel(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        membership_type = params.get("membership_type") or "standard"
        _one_of(membership_type, "membership_type", ("standard", "private", "shared"))
        body: dict = {
            "displayName": _required(params, "display_name"),
            "membershipType": membership_type,
        }
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("owner_user_id"):
            body["members"] = [_member_payload(params["owner_user_id"], "owner")]
        graph = self._graph(credentials)
        channel = graph.post(f"/teams/{team_id}/channels", json=body)
        return {"channel": _strip_channel(channel)}

    def _update_channel(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        body: dict = {}
        if "display_name" in params:
            body["displayName"] = params["display_name"]
        if "description" in params:
            body["description"] = params["description"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        graph = self._graph(credentials)
        graph.patch(path, json=body)
        return {"updated": True, "channel_id": params["channel_id"]}

    def _delete_channel(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        graph = self._graph(credentials)
        graph.delete(path)
        return {"deleted": True, "channel_id": params["channel_id"]}

    def _archive_channel(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        body = {}
        if params.get("set_site_read_only") is not None:
            body["shouldSetSpoSiteReadOnlyForMembers"] = bool(
                params["set_site_read_only"]
            )
        graph = self._graph(credentials)
        return _post_accepted(graph, f"{path}/archive", body or None)

    def _unarchive_channel(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        graph = self._graph(credentials)
        return _post_accepted(graph, f"{path}/unarchive", None)

    def _get_channel_files_folder(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        graph = self._graph(credentials)
        item = graph.get(f"{path}/filesFolder")
        parent = item.get("parentReference") or {}
        return {
            "folder": {
                "id": item.get("id"),
                "name": item.get("name"),
                "web_url": item.get("webUrl"),
                "drive_id": parent.get("driveId"),
                "drive_type": parent.get("driveType"),
                "size": item.get("size"),
                "child_count": (item.get("folder") or {}).get("childCount"),
                "created_at": item.get("createdDateTime"),
                "last_modified_at": item.get("lastModifiedDateTime"),
            }
        }

    def _list_channel_members(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"{path}/members",
            query={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "members": [_strip_member(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_channel_member(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        membership_id = _id(params, "membership_id")
        graph = self._graph(credentials)
        member = graph.get(f"{path}/members/{membership_id}")
        return {"member": _strip_member(member)}

    def _add_channel_member(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        body = _member_payload(_required(params, "user_id"), params.get("role"))
        if params.get("tenant_id"):
            body["tenantId"] = params["tenant_id"]
        graph = self._graph(credentials)
        member = graph.post(f"{path}/members", json=body)
        return {"member": _strip_member(member)}

    def _update_channel_member(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        membership_id = _id(params, "membership_id")
        body = _member_roles(_required(params, "role"))
        graph = self._graph(credentials)
        member = graph.patch(f"{path}/members/{membership_id}", json=body)
        return {"member": _strip_member(member)}

    def _remove_channel_member(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        membership_id = _id(params, "membership_id")
        graph = self._graph(credentials)
        graph.delete(f"{path}/members/{membership_id}")
        return {"removed": True, "membership_id": params["membership_id"]}

    # -- Channel messages -------------------------------------------------------

    def _get_channel_message(self, params: dict, credentials: dict) -> dict:
        path = _channel_message_path(params)
        graph = self._graph(credentials)
        return {"message": _strip_message(graph.get(path))}

    def _list_message_replies(self, params: dict, credentials: dict) -> dict:
        path = _channel_message_path({**params, "reply_id": None})
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"{path}/replies",
            query={"$top": str(_clamp(params.get("top", 50), 1, 50))},
        )
        return {
            "messages": [_strip_message(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_message_reply(self, params: dict, credentials: dict) -> dict:
        _required(params, "reply_id")
        path = _channel_message_path(params)
        graph = self._graph(credentials)
        return {"message": _strip_message(graph.get(path))}

    def _reply_to_channel_message(self, params: dict, credentials: dict) -> dict:
        path = _channel_message_path({**params, "reply_id": None})
        payload = {"body": _message_body(params)}
        if params.get("importance"):
            payload["importance"] = params["importance"]
        _add_message_extras(payload, params)
        graph = self._graph(credentials)
        sent = graph.post(f"{path}/replies", json=payload)
        return {"message": _strip_message(sent)}

    def _update_channel_message(self, params: dict, credentials: dict) -> dict:
        path = _channel_message_path(params)
        payload: dict = {"body": _message_body(params)}
        if params.get("subject") is not None and not params.get("reply_id"):
            payload["subject"] = params["subject"]
        if params.get("importance"):
            payload["importance"] = params["importance"]
        graph = self._graph(credentials)
        graph.patch(path, json=payload)
        return {"updated": True, "message_id": params["message_id"]}

    def _soft_delete_channel_message(self, params: dict, credentials: dict) -> dict:
        path = _channel_message_path(params)
        graph = self._graph(credentials)
        graph.post(f"{path}/softDelete", json=None)
        return {"deleted": True, "message_id": params["message_id"]}

    def _undo_soft_delete_channel_message(
        self, params: dict, credentials: dict
    ) -> dict:
        path = _channel_message_path(params)
        graph = self._graph(credentials)
        graph.post(f"{path}/undoSoftDelete", json=None)
        return {"restored": True, "message_id": params["message_id"]}

    def _set_channel_message_reaction(self, params: dict, credentials: dict) -> dict:
        path = _channel_message_path(params)
        reaction = _required(params, "reaction")
        graph = self._graph(credentials)
        graph.post(f"{path}/setReaction", json={"reactionType": reaction})
        return {"reacted": True, "reaction": reaction}

    def _unset_channel_message_reaction(self, params: dict, credentials: dict) -> dict:
        path = _channel_message_path(params)
        reaction = _required(params, "reaction")
        graph = self._graph(credentials)
        graph.post(f"{path}/unsetReaction", json={"reactionType": reaction})
        return {"removed": True, "reaction": reaction}

    def _list_channel_messages_delta(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        query = {"$top": str(_clamp(params.get("top", 50), 1, 50))}
        if params.get("delta_token"):
            query["$deltatoken"] = params["delta_token"]
        elif params.get("skip_token"):
            query["$skiptoken"] = params["skip_token"]
        elif params.get("since"):
            since = _datetime_filter_value(params, "since")
            query["$filter"] = f"lastModifiedDateTime gt {since}"
        graph = self._graph(credentials)
        page = graph.get(f"{path}/messages/delta", params=query)
        return {
            "messages": [_strip_message(m) for m in page.get("value", [])],
            "skip_token": _query_token(page.get("@odata.nextLink"), "$skiptoken"),
            "delta_token": _query_token(page.get("@odata.deltaLink"), "$deltatoken"),
        }

    def _list_channel_messages(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        channel_id = _id(params, "channel_id")
        graph = self._graph(credentials)
        query = {"$top": str(_clamp(params.get("top", 50), 1, 50))}
        page = _page(
            graph,
            params,
            f"/teams/{team_id}/channels/{channel_id}/messages",
            query=query,
        )
        return {
            "messages": [_strip_message(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _send_channel_message(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        channel_id = _id(params, "channel_id")
        body = _required(params, "body")
        body_type = params.get("body_type", "text")
        if body_type not in ("text", "html"):
            raise ExecutionError(BAD_REQUEST, "body_type must be 'text' or 'html'")
        graph = self._graph(credentials)
        payload = {"body": {"contentType": body_type, "content": body}}
        if params.get("subject"):
            payload["subject"] = params["subject"]
        if params.get("importance"):
            payload["importance"] = params["importance"]
        _add_message_extras(payload, params)
        sent = graph.post(
            f"/teams/{team_id}/channels/{channel_id}/messages",
            json=payload,
        )
        return {"message": _strip_message(sent)}

    # -- Chats ----------------------------------------------------------------

    def _list_chats(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        query = {"$top": str(_clamp(params.get("top", 50), 1, 50))}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        page = _page(graph, params, "/me/chats", query=query)
        return {
            "chats": [
                {
                    "id": c.get("id"),
                    "topic": c.get("topic"),
                    "chat_type": c.get("chatType"),
                    "last_updated_at": c.get("lastUpdatedDateTime"),
                    "web_url": c.get("webUrl"),
                }
                for c in page.get("value", [])
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _list_chat_messages(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"/me/chats/{chat_id}/messages",
            query={"$top": str(_clamp(params.get("top", 50), 1, 50))},
        )
        return {
            "messages": [_strip_message(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _send_chat_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        body = _required(params, "body")
        body_type = params.get("body_type", "text")
        if body_type not in ("text", "html"):
            raise ExecutionError(BAD_REQUEST, "body_type must be 'text' or 'html'")
        payload: dict = {"body": {"contentType": body_type, "content": body}}
        _add_message_extras(payload, params)
        graph = self._graph(credentials)
        sent = graph.post(f"/me/chats/{chat_id}/messages", json=payload)
        return {"message": _strip_message(sent)}

    def _create_chat(self, params: dict, credentials: dict) -> dict:
        """Create a 1:1 or group chat. members is a list of user IDs (or principal-name objects).

        Always includes the signed-in user implicitly (by passing 'me' role).
        """
        members = params.get("members") or []
        if len(members) < 1:
            raise ExecutionError(
                BAD_REQUEST, "members must contain at least one user ID"
            )

        chat_type = params.get(
            "chat_type", "oneOnOne" if len(members) == 1 else "group"
        )
        if chat_type not in ("oneOnOne", "group"):
            raise ExecutionError(BAD_REQUEST, "chat_type must be 'oneOnOne' or 'group'")

        member_payload = [
            {
                "@odata.type": "#microsoft.graph.aadUserConversationMember",
                "roles": ["owner"],
                "user@odata.bind": _user_bind(m),
            }
            for m in members
        ]
        # The signed-in user is added implicitly by Graph; no extra binding needed.

        body: dict = {"chatType": chat_type, "members": member_payload}
        if chat_type == "group" and params.get("topic"):
            body["topic"] = params["topic"]

        graph = self._graph(credentials)
        chat = graph.post("/chats", json=body)
        return {
            "chat": {
                "id": chat.get("id"),
                "topic": chat.get("topic"),
                "chat_type": chat.get("chatType"),
                "web_url": chat.get("webUrl"),
            }
        }

    def _get_chat(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        query = None
        if params.get("include_last_message"):
            query = {"$expand": "lastMessagePreview"}
        graph = self._graph(credentials)
        return {"chat": _strip_chat(graph.get(f"/chats/{chat_id}", params=query))}

    def _update_chat(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        topic = _required(params, "topic")
        graph = self._graph(credentials)
        chat = graph.patch(f"/chats/{chat_id}", json={"topic": topic})
        return {"chat": _strip_chat(chat)}

    def _get_chat_message(self, params: dict, credentials: dict) -> dict:
        path = _chat_message_path(params)
        graph = self._graph(credentials)
        return {"message": _strip_message(graph.get(path))}

    def _update_chat_message(self, params: dict, credentials: dict) -> dict:
        path = _chat_message_path(params)
        graph = self._graph(credentials)
        graph.patch(path, json={"body": _message_body(params)})
        return {"updated": True, "message_id": params["message_id"]}

    def _soft_delete_chat_message(self, params: dict, credentials: dict) -> dict:
        path = _chat_message_path(params)
        graph = self._graph(credentials)
        graph.post(f"/me{path}/softDelete", json=None)
        return {"deleted": True, "message_id": params["message_id"]}

    def _undo_soft_delete_chat_message(self, params: dict, credentials: dict) -> dict:
        path = _chat_message_path(params)
        graph = self._graph(credentials)
        graph.post(f"/me{path}/undoSoftDelete", json=None)
        return {"restored": True, "message_id": params["message_id"]}

    def _set_chat_message_reaction(self, params: dict, credentials: dict) -> dict:
        path = _chat_message_path(params)
        reaction = _required(params, "reaction")
        graph = self._graph(credentials)
        graph.post(f"{path}/setReaction", json={"reactionType": reaction})
        return {"reacted": True, "reaction": reaction}

    def _unset_chat_message_reaction(self, params: dict, credentials: dict) -> dict:
        path = _chat_message_path(params)
        reaction = _required(params, "reaction")
        graph = self._graph(credentials)
        graph.post(f"{path}/unsetReaction", json={"reactionType": reaction})
        return {"removed": True, "reaction": reaction}

    def _list_pinned_messages(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"/chats/{chat_id}/pinnedMessages",
            query={"$expand": "message"},
        )
        return {
            "pinned_messages": [
                {
                    "id": p.get("id"),
                    "message": _strip_message(p["message"])
                    if p.get("message")
                    else None,
                }
                for p in page.get("value", [])
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _pin_chat_message(self, params: dict, credentials: dict) -> dict:
        path = _chat_message_path(params)
        chat_id = _id(params, "chat_id")
        graph = self._graph(credentials)
        pinned = graph.post(
            f"/chats/{chat_id}/pinnedMessages",
            json={"message@odata.bind": f"{GRAPH_BASE}{path}"},
        )
        return {"pinned": True, "pinned_message_id": pinned.get("id")}

    def _unpin_chat_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        pinned_id = _id(params, "pinned_message_id")
        graph = self._graph(credentials)
        graph.delete(f"/chats/{chat_id}/pinnedMessages/{pinned_id}")
        return {"unpinned": True, "pinned_message_id": params["pinned_message_id"]}

    def _hide_chat(self, params: dict, credentials: dict) -> dict:
        return self._chat_user_action(params, credentials, "hideForUser", {})

    def _unhide_chat(self, params: dict, credentials: dict) -> dict:
        return self._chat_user_action(params, credentials, "unhideForUser", {})

    def _mark_chat_read(self, params: dict, credentials: dict) -> dict:
        return self._chat_user_action(params, credentials, "markChatReadForUser", {})

    def _mark_chat_unread(self, params: dict, credentials: dict) -> dict:
        extra = {}
        if params.get("last_read_at"):
            extra["lastMessageReadDateTime"] = params["last_read_at"]
        return self._chat_user_action(
            params, credentials, "markChatUnreadForUser", extra
        )

    def _chat_user_action(
        self, params: dict, credentials: dict, action: str, extra: dict
    ) -> dict:
        chat_id = _id(params, "chat_id")
        graph = self._graph(credentials)
        user_id = params.get("user_id") or graph.get(
            "/me", params={"$select": "id"}
        ).get("id")
        tenant_id = params.get("tenant_id")
        if not tenant_id:
            orgs = graph.get("/organization", params={"$select": "id"}).get("value")
            tenant_id = (orgs or [{}])[0].get("id")
        if not user_id or not tenant_id:
            raise ExecutionError(BAD_REQUEST, "could not resolve user_id and tenant_id")
        body = {"user": {"id": user_id, "tenantId": tenant_id}, **extra}
        graph.post(f"/chats/{chat_id}/{action}", json=body)
        return {"ok": True, "chat_id": params["chat_id"], "action": action}

    def _get_chat_member(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        membership_id = _id(params, "membership_id")
        graph = self._graph(credentials)
        member = graph.get(f"/chats/{chat_id}/members/{membership_id}")
        return {"member": _strip_member(member)}

    def _add_chat_member(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        body = _member_payload(_required(params, "user_id"), "owner")
        if params.get("history_since"):
            body["visibleHistoryStartDateTime"] = params["history_since"]
        graph = self._graph(credentials)
        member = graph.post(f"/chats/{chat_id}/members", json=body)
        return {"member": _strip_member(member)}

    def _remove_chat_member(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        membership_id = _id(params, "membership_id")
        graph = self._graph(credentials)
        graph.delete(f"/chats/{chat_id}/members/{membership_id}")
        return {"removed": True, "membership_id": params["membership_id"]}

    # -- Meetings -------------------------------------------------------------

    def _create_meeting(self, params: dict, credentials: dict) -> dict:
        """Create a Teams online meeting via /me/onlineMeetings.

        Distinct from a calendar event with isOnlineMeeting=true. The created
        meeting has its own meeting ID and join URL, independent of any
        calendar invite.
        """
        body: dict = {}
        for src, dst in (
            ("subject", "subject"),
            ("start_datetime", "startDateTime"),
            ("end_datetime", "endDateTime"),
            ("external_id", "externalId"),
        ):
            if src in params:
                body[dst] = params[src]
        if "participants" in params:
            body["participants"] = _build_participants(params["participants"])
        if "lobby_bypass_settings" in params:
            body["lobbyBypassSettings"] = params["lobby_bypass_settings"]
        if "allowed_presenters" in params:
            body["allowedPresenters"] = params["allowed_presenters"]
        if "is_entry_exit_announced" in params:
            body["isEntryExitAnnounced"] = bool(params["is_entry_exit_announced"])
        if "allow_attendee_to_enable_camera" in params:
            body["allowAttendeeToEnableCamera"] = bool(
                params["allow_attendee_to_enable_camera"]
            )
        if "allow_attendee_to_enable_mic" in params:
            body["allowAttendeeToEnableMic"] = bool(
                params["allow_attendee_to_enable_mic"]
            )
        if "allow_meeting_chat" in params:
            body["allowMeetingChat"] = params["allow_meeting_chat"]
        if "record_automatically" in params:
            body["recordAutomatically"] = bool(params["record_automatically"])

        graph = self._graph(credentials)
        meeting = graph.post("/me/onlineMeetings", json=body or None)
        return {"meeting": _strip_meeting(meeting)}

    def _get_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        graph = self._graph(credentials)
        meeting = graph.get(f"/me/onlineMeetings/{meeting_id}")
        return {"meeting": _strip_meeting(meeting)}

    def _update_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        body: dict = {}
        for src, dst in (
            ("subject", "subject"),
            ("start_datetime", "startDateTime"),
            ("end_datetime", "endDateTime"),
        ):
            if src in params:
                body[dst] = params[src]
        if "participants" in params:
            body["participants"] = _build_participants(params["participants"])
        if "lobby_bypass_settings" in params:
            body["lobbyBypassSettings"] = params["lobby_bypass_settings"]
        if "allowed_presenters" in params:
            body["allowedPresenters"] = params["allowed_presenters"]
        if "allow_meeting_chat" in params:
            body["allowMeetingChat"] = params["allow_meeting_chat"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        graph = self._graph(credentials)
        meeting = graph.patch(f"/me/onlineMeetings/{meeting_id}", json=body)
        return {"meeting": _strip_meeting(meeting)}

    def _delete_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        graph = self._graph(credentials)
        graph.delete(f"/me/onlineMeetings/{meeting_id}")
        return {"deleted": True, "meeting_id": params["meeting_id"]}

    def _list_attendance_reports(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"/me/onlineMeetings/{meeting_id}/attendanceReports",
            query={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "reports": [
                {
                    "id": r.get("id"),
                    "total_participant_count": r.get("totalParticipantCount"),
                    "meeting_start_at": r.get("meetingStartDateTime"),
                    "meeting_end_at": r.get("meetingEndDateTime"),
                }
                for r in page.get("value", [])
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_attendance_report(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        report_id = _id(params, "report_id")
        graph = self._graph(credentials)
        # Expand the records to get per-participant timing.
        report = graph.get(
            f"/me/onlineMeetings/{meeting_id}/attendanceReports/{report_id}",
            params={"$expand": "attendanceRecords"},
        )
        return {"report": _strip_attendance_report(report)}

    def _find_meeting_by_join_url(self, params: dict, credentials: dict) -> dict:
        join_url = _required(params, "join_url")
        graph = self._graph(credentials)
        page = graph.get(
            "/me/onlineMeetings",
            params={"$filter": f"JoinWebUrl eq '{_odata_key(join_url)}'"},
        )
        found = page.get("value") or []
        return {"meeting": _strip_meeting(found[0]) if found else None}

    def _create_or_get_meeting(self, params: dict, credentials: dict) -> dict:
        body: dict = {"externalId": _required(params, "external_id")}
        for src, dst in (
            ("subject", "subject"),
            ("start_datetime", "startDateTime"),
            ("end_datetime", "endDateTime"),
        ):
            if src in params:
                body[dst] = params[src]
        if "participants" in params:
            body["participants"] = _build_participants(params["participants"])
        graph = self._graph(credentials)
        meeting = graph.post("/me/onlineMeetings/createOrGet", json=body)
        return {"meeting": _strip_meeting(meeting)}

    def _list_attendance_records(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        report_id = _id(params, "report_id")
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"/me/onlineMeetings/{meeting_id}/attendanceReports/{report_id}"
            "/attendanceRecords",
            query={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        report = _strip_attendance_report({"attendanceRecords": page.get("value")})
        return {
            "records": report["attendance_records"],
            "next_link": page.get("@odata.nextLink"),
        }

    def _list_transcripts(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        graph = self._graph(credentials)
        page = _page(graph, params, f"/me/onlineMeetings/{meeting_id}/transcripts")
        return {
            "transcripts": [_strip_artifact(t) for t in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_transcript(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        transcript_id = _id(params, "transcript_id")
        graph = self._graph(credentials)
        transcript = graph.get(
            f"/me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}"
        )
        return {"transcript": _strip_artifact(transcript)}

    def _get_transcript_content(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        transcript_id = _id(params, "transcript_id")
        graph = self._graph(credentials)
        resp = graph.http.get(
            f"/me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}/content",
            params={"$format": "text/vtt"},
            headers=graph.oauth.auth_header(),
        )
        return {
            "transcript_id": params["transcript_id"],
            "format": "text/vtt",
            "content": resp.text,
        }

    def _list_recordings(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        graph = self._graph(credentials)
        page = _page(graph, params, f"/me/onlineMeetings/{meeting_id}/recordings")
        return {
            "recordings": [_strip_artifact(r) for r in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_recording(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        recording_id = _id(params, "recording_id")
        graph = self._graph(credentials)
        recording = graph.get(
            f"/me/onlineMeetings/{meeting_id}/recordings/{recording_id}"
        )
        return {"recording": _strip_artifact(recording)}

    # -- Activity feed --------------------------------------------------------

    def _send_activity_notification(self, params: dict, credentials: dict) -> dict:
        user_id = _id(params, "user_id")
        body = _activity_body(params)
        graph = self._graph(credentials)
        graph.post(f"/users/{user_id}/teamwork/sendActivityNotification", json=body)
        return {"sent": True, "activity_type": body["activityType"]}

    def _send_team_activity_notification(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        body = _activity_body(params)
        body["recipient"] = _activity_recipient(params, team_id, chat_id=None)
        graph = self._graph(credentials)
        graph.post(f"/teams/{team_id}/sendActivityNotification", json=body)
        return {"sent": True, "activity_type": body["activityType"]}

    def _send_chat_activity_notification(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        body = _activity_body(params)
        body["recipient"] = _activity_recipient(params, None, chat_id=chat_id)
        graph = self._graph(credentials)
        graph.post(f"/chats/{chat_id}/sendActivityNotification", json=body)
        return {"sent": True, "activity_type": body["activityType"]}

    # -- Members --------------------------------------------------------------

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"/teams/{team_id}/members",
            query={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "members": [_strip_member(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_team_member(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        membership_id = _id(params, "membership_id")
        graph = self._graph(credentials)
        member = graph.get(f"/teams/{team_id}/members/{membership_id}")
        return {"member": _strip_member(member)}

    def _add_team_member(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        body = _member_payload(_required(params, "user_id"), params.get("role"))
        graph = self._graph(credentials)
        member = graph.post(f"/teams/{team_id}/members", json=body)
        return {"member": _strip_member(member)}

    def _update_team_member(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        membership_id = _id(params, "membership_id")
        body = _member_roles(_required(params, "role"))
        graph = self._graph(credentials)
        member = graph.patch(f"/teams/{team_id}/members/{membership_id}", json=body)
        return {"member": _strip_member(member)}

    def _remove_team_member(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        membership_id = _id(params, "membership_id")
        graph = self._graph(credentials)
        graph.delete(f"/teams/{team_id}/members/{membership_id}")
        return {"removed": True, "membership_id": params["membership_id"]}

    def _list_chat_members(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"/chats/{chat_id}/members",
            query={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "members": [_strip_member(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    # -- Apps -----------------------------------------------------------------

    def _list_catalog_apps(self, params: dict, credentials: dict) -> dict:
        filters = []
        if params.get("distribution_method"):
            method = _one_of(
                params["distribution_method"],
                "distribution_method",
                ("store", "organization", "sideloaded"),
            )
            filters.append(f"distributionMethod eq '{method}'")
        if params.get("external_id"):
            filters.append(f"externalId eq '{_odata_key(params['external_id'])}'")
        query = {"$expand": "appDefinitions"}
        if filters:
            query["$filter"] = " and ".join(filters)
        graph = self._graph(credentials)
        page = _page(graph, params, "/appCatalogs/teamsApps", query=query)
        return {
            "apps": [_strip_catalog_app(a) for a in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_catalog_app(self, params: dict, credentials: dict) -> dict:
        app_id = _id(params, "app_id")
        graph = self._graph(credentials)
        app = graph.get(
            f"/appCatalogs/teamsApps/{app_id}", params={"$expand": "appDefinitions"}
        )
        return {"app": _strip_catalog_app(app)}

    def _delete_catalog_app(self, params: dict, credentials: dict) -> dict:
        app_id = _id(params, "app_id")
        graph = self._graph(credentials)
        graph.delete(f"/appCatalogs/teamsApps/{app_id}")
        return {"deleted": True, "app_id": params["app_id"]}

    def _list_team_apps(self, params: dict, credentials: dict) -> dict:
        base = f"/teams/{_id(params, 'team_id')}"
        return _list_installed_apps(self._graph(credentials), params, base)

    def _get_team_app(self, params: dict, credentials: dict) -> dict:
        base = f"/teams/{_id(params, 'team_id')}"
        return _get_installed_app(self._graph(credentials), base, params)

    def _install_team_app(self, params: dict, credentials: dict) -> dict:
        base = f"/teams/{_id(params, 'team_id')}"
        return _install_app(self._graph(credentials), base, params)

    def _upgrade_team_app(self, params: dict, credentials: dict) -> dict:
        base = f"/teams/{_id(params, 'team_id')}"
        return _upgrade_app(self._graph(credentials), base, params)

    def _uninstall_team_app(self, params: dict, credentials: dict) -> dict:
        base = f"/teams/{_id(params, 'team_id')}"
        return _uninstall_app(self._graph(credentials), base, params)

    def _list_chat_apps(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _list_installed_apps(self._graph(credentials), params, base)

    def _get_chat_app(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _get_installed_app(self._graph(credentials), base, params)

    def _install_chat_app(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _install_app(self._graph(credentials), base, params)

    def _upgrade_chat_app(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _upgrade_app(self._graph(credentials), base, params)

    def _uninstall_chat_app(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _uninstall_app(self._graph(credentials), base, params)

    def _list_user_apps(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return _list_installed_apps(graph, params, _user_teamwork_path(graph, params))

    def _get_user_app(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return _get_installed_app(graph, _user_teamwork_path(graph, params), params)

    def _install_user_app(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return _install_app(graph, _user_teamwork_path(graph, params), params)

    def _upgrade_user_app(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return _upgrade_app(graph, _user_teamwork_path(graph, params), params)

    def _uninstall_user_app(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return _uninstall_app(graph, _user_teamwork_path(graph, params), params)

    def _get_user_app_chat(self, params: dict, credentials: dict) -> dict:
        installation_id = _id(params, "installation_id")
        graph = self._graph(credentials)
        base = _user_teamwork_path(graph, params)
        chat = graph.get(f"{base}/installedApps/{installation_id}/chat")
        return {"chat": _strip_chat(chat)}

    def _get_app_settings(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        settings = graph.get("/teamwork/teamsAppSettings")
        return {
            "settings": {dst: settings.get(src) for src, dst in _APP_SETTINGS_FIELDS}
        }

    def _update_app_settings(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            src: bool(params[dst]) for src, dst in _APP_SETTINGS_FIELDS if dst in params
        }
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        body["@odata.type"] = "#microsoft.graph.teamsAppSettings"
        graph = self._graph(credentials)
        graph.patch("/teamwork/teamsAppSettings", json=body)
        return {"updated": True}

    # -- Tabs -----------------------------------------------------------------

    def _list_channel_tabs(self, params: dict, credentials: dict) -> dict:
        return _list_tabs(self._graph(credentials), params, _channel_path(params))

    def _get_channel_tab(self, params: dict, credentials: dict) -> dict:
        return _get_tab(self._graph(credentials), _channel_path(params), params)

    def _create_channel_tab(self, params: dict, credentials: dict) -> dict:
        return _create_tab(self._graph(credentials), _channel_path(params), params)

    def _update_channel_tab(self, params: dict, credentials: dict) -> dict:
        return _update_tab(self._graph(credentials), _channel_path(params), params)

    def _delete_channel_tab(self, params: dict, credentials: dict) -> dict:
        return _delete_tab(self._graph(credentials), _channel_path(params), params)

    def _list_chat_tabs(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _list_tabs(self._graph(credentials), params, base)

    def _get_chat_tab(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _get_tab(self._graph(credentials), base, params)

    def _create_chat_tab(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _create_tab(self._graph(credentials), base, params)

    def _update_chat_tab(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _update_tab(self._graph(credentials), base, params)

    def _delete_chat_tab(self, params: dict, credentials: dict) -> dict:
        base = f"/chats/{_id(params, 'chat_id')}"
        return _delete_tab(self._graph(credentials), base, params)

    # -- Tags -----------------------------------------------------------------

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        graph = self._graph(credentials)
        page = _page(
            graph,
            params,
            f"/teams/{team_id}/tags",
            query={"$top": str(_clamp(params.get("top", 50), 1, 50))},
        )
        return {
            "tags": [_strip_tag(t) for t in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return {"tag": _strip_tag(graph.get(_tag_path(params)))}

    def _create_tag(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        user_ids = params.get("member_user_ids") or []
        if not user_ids or len(user_ids) > 25:
            raise ExecutionError(
                BAD_REQUEST, "member_user_ids must contain 1 to 25 user IDs"
            )
        body: dict = {
            "displayName": _required(params, "display_name"),
            "members": [{"userId": u} for u in user_ids],
        }
        if params.get("description"):
            body["description"] = params["description"]
        graph = self._graph(credentials)
        tag = graph.post(f"/teams/{team_id}/tags", json=body)
        return {"tag": _strip_tag(tag)}

    def _update_tag(self, params: dict, credentials: dict) -> dict:
        path = _tag_path(params)
        body: dict = {}
        if "display_name" in params:
            body["displayName"] = params["display_name"]
        if "description" in params:
            body["description"] = params["description"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        graph = self._graph(credentials)
        tag = graph.patch(path, json=body)
        return {"tag": _strip_tag(tag) if tag else None, "updated": True}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        path = _tag_path(params)
        graph = self._graph(credentials)
        graph.delete(path)
        return {"deleted": True, "tag_id": params["tag_id"]}

    def _list_tag_members(self, params: dict, credentials: dict) -> dict:
        path = _tag_path(params)
        graph = self._graph(credentials)
        page = _page(graph, params, f"{path}/members")
        return {
            "members": [_strip_tag_member(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_tag_member(self, params: dict, credentials: dict) -> dict:
        path = _tag_path(params)
        member_id = _id(params, "tag_member_id")
        graph = self._graph(credentials)
        member = graph.get(f"{path}/members/{member_id}")
        return {"member": _strip_tag_member(member)}

    def _add_tag_member(self, params: dict, credentials: dict) -> dict:
        path = _tag_path(params)
        user_id = _required(params, "user_id")
        graph = self._graph(credentials)
        member = graph.post(f"{path}/members", json={"userId": user_id})
        return {"member": _strip_tag_member(member)}

    def _remove_tag_member(self, params: dict, credentials: dict) -> dict:
        path = _tag_path(params)
        member_id = _id(params, "tag_member_id")
        graph = self._graph(credentials)
        graph.delete(f"{path}/members/{member_id}")
        return {"removed": True, "tag_member_id": params["tag_member_id"]}

    # -- Channel email, sharing, and access -------------------------------------

    def _provision_channel_email(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        graph = self._graph(credentials)
        result = graph.post(f"{path}/provisionEmail", json=None)
        return {"email": result.get("email"), "channel_id": params["channel_id"]}

    def _remove_channel_email(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        graph = self._graph(credentials)
        graph.post(f"{path}/removeEmail", json=None)
        return {"removed": True, "channel_id": params["channel_id"]}

    def _list_channel_shared_teams(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        graph = self._graph(credentials)
        page = _page(graph, params, f"{path}/sharedWithTeams")
        return {
            "teams": [_strip_shared_team(t) for t in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_channel_shared_team(self, params: dict, credentials: dict) -> dict:
        path = _shared_team_path(params)
        graph = self._graph(credentials)
        return {"team": _strip_shared_team(graph.get(path))}

    def _list_shared_team_allowed_members(
        self, params: dict, credentials: dict
    ) -> dict:
        path = _shared_team_path(params)
        graph = self._graph(credentials)
        page = _page(graph, params, f"{path}/allowedMembers")
        return {
            "members": [_strip_member(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _unshare_channel(self, params: dict, credentials: dict) -> dict:
        path = _shared_team_path(params)
        graph = self._graph(credentials)
        graph.delete(path)
        return {"unshared": True, "shared_team_id": params["shared_team_id"]}

    def _check_channel_access(self, params: dict, credentials: dict) -> dict:
        path = _channel_path(params)
        args = [
            f"{key}='{quote(_odata_key(params[src]), safe='@')}'"
            for src, key in (
                ("user_id", "userId"),
                ("user_principal_name", "userPrincipalName"),
                ("tenant_id", "tenantId"),
            )
            if params.get(src)
        ]
        if not (params.get("user_id") or params.get("user_principal_name")):
            raise ExecutionError(
                BAD_REQUEST, "user_id or user_principal_name is required"
            )
        graph = self._graph(credentials)
        result = graph.get(f"{path}/doesUserHaveAccess({','.join(args)})")
        return {"has_access": bool(result.get("value"))}

    def _list_channel_message_hosted_contents(
        self, params: dict, credentials: dict
    ) -> dict:
        path = _channel_message_path(params)
        graph = self._graph(credentials)
        page = _page(graph, params, f"{path}/hostedContents")
        return _hosted_contents(page)

    def _list_chat_message_hosted_contents(
        self, params: dict, credentials: dict
    ) -> dict:
        path = _chat_message_path(params)
        graph = self._graph(credentials)
        page = _page(graph, params, f"{path}/hostedContents")
        return _hosted_contents(page)

    # -- Bulk members and team deletion ---------------------------------------

    def _add_team_members(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        role = params.get("role")
        values = [_member_payload(u, role) for u in _bulk_user_ids(params)]
        graph = self._graph(credentials)
        result = graph.post(f"/teams/{team_id}/members/add", json={"values": values})
        return {"results": _bulk_results(result)}

    def _remove_team_members(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        values = [
            {"@odata.type": "microsoft.graph.aadUserConversationMember", "userId": u}
            for u in _bulk_user_ids(params)
        ]
        graph = self._graph(credentials)
        result = graph.post(f"/teams/{team_id}/members/remove", json={"values": values})
        return {"results": _bulk_results(result)}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        graph = self._graph(credentials)
        graph.delete(f"/groups/{team_id}")
        return {"deleted": True, "team_id": params["team_id"]}

    def _send_activity_notification_to_recipients(
        self, params: dict, credentials: dict
    ) -> dict:
        user_ids = params.get("recipient_user_ids") or []
        if not user_ids or len(user_ids) > 100:
            raise ExecutionError(
                BAD_REQUEST, "recipient_user_ids must contain 1 to 100 IDs"
            )
        body = _activity_body(params)
        body["recipients"] = [
            {
                "@odata.type": "microsoft.graph.aadUserNotificationRecipient",
                "userId": u,
            }
            for u in user_ids
        ]
        graph = self._graph(credentials)
        graph.post("/teamwork/sendActivityNotificationToRecipients", json=body)
        return {
            "sent": True,
            "activity_type": body["activityType"],
            "recipient_count": len(user_ids),
        }

    def _get_transcript_metadata(self, params: dict, credentials: dict) -> dict:
        meeting_id = _id(params, "meeting_id")
        transcript_id = _id(params, "transcript_id")
        graph = self._graph(credentials)
        resp = graph.http.get(
            f"/me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}"
            "/metadataContent",
            headers=graph.oauth.auth_header(),
        )
        return {"transcript_id": params["transcript_id"], "content": resp.text}

    # -- Shifts schedule ------------------------------------------------------

    def _get_schedule(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        return {"schedule": _strip_schedule(graph.get(_schedule_path(params)))}

    def _configure_schedule(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "enabled": bool(params.get("enabled", True)),
            "timeZone": _required(params, "time_zone"),
        }
        for src, dst in _SCHEDULE_FLAGS:
            if src in params:
                body[dst] = bool(params[src])
        if params.get("start_day_of_week"):
            body["startDayOfWeek"] = _one_of(
                params["start_day_of_week"], "start_day_of_week", _WEEKDAYS
            )
        graph = self._graph(credentials)
        schedule = _put(graph, _schedule_path(params), body)
        return {"schedule": _strip_schedule(schedule) if schedule else None}

    def _share_schedule(self, params: dict, credentials: dict) -> dict:
        body = {
            "notifyTeam": bool(params.get("notify_team", False)),
            "startDateTime": _required(params, "start_datetime"),
            "endDateTime": _required(params, "end_datetime"),
        }
        graph = self._graph(credentials)
        graph.post(f"{_schedule_path(params)}/share", json=body)
        return {
            "shared": True,
            "start_datetime": body["startDateTime"],
            "end_datetime": body["endDateTime"],
        }

    def _list_scheduling_groups(self, params: dict, credentials: dict) -> dict:
        path = f"{_schedule_path(params)}/schedulingGroups"
        return _schedule_list(
            self._graph(credentials), params, path, "groups", _strip_scheduling_group
        )

    def _get_scheduling_group(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        group = graph.get(_scheduling_group_path(params))
        return {"group": _strip_scheduling_group(group)}

    def _create_scheduling_group(self, params: dict, credentials: dict) -> dict:
        body = {
            "displayName": _required(params, "display_name"),
            "isActive": True,
            "userIds": list(params.get("user_ids") or []),
        }
        if params.get("code"):
            body["code"] = params["code"]
        graph = self._graph(credentials)
        group = graph.post(f"{_schedule_path(params)}/schedulingGroups", json=body)
        return {"group": _strip_scheduling_group(group)}

    def _update_scheduling_group(self, params: dict, credentials: dict) -> dict:
        path = _scheduling_group_path(params)

        def apply(current: dict) -> None:
            _copy_fields(params, current, _SCHEDULING_GROUP_FIELDS)
            if "is_active" in params:
                current["isActive"] = bool(params["is_active"])
            if "user_ids" in params:
                current["userIds"] = list(params["user_ids"] or [])

        _require_any(params, ("display_name", "code", "is_active", "user_ids"))
        group = _replace(self._graph(credentials), path, apply)
        return {"group": _strip_scheduling_group(group)}

    def _delete_scheduling_group(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).delete(_scheduling_group_path(params))
        return {"deleted": True, "scheduling_group_id": params["scheduling_group_id"]}

    # -- Shifts, open shifts, time off ----------------------------------------

    def _list_shifts(self, params: dict, credentials: dict) -> dict:
        return self._list_schedule_items(params, credentials, "shifts")

    def _get_shift(self, params: dict, credentials: dict) -> dict:
        return self._get_schedule_item(params, credentials, "shifts")

    def _create_shift(self, params: dict, credentials: dict) -> dict:
        return self._create_schedule_item(params, credentials, "shifts")

    def _update_shift(self, params: dict, credentials: dict) -> dict:
        return self._update_schedule_item(params, credentials, "shifts")

    def _delete_shift(self, params: dict, credentials: dict) -> dict:
        return self._delete_schedule_item(params, credentials, "shifts")

    def _list_open_shifts(self, params: dict, credentials: dict) -> dict:
        return self._list_schedule_items(params, credentials, "openShifts")

    def _get_open_shift(self, params: dict, credentials: dict) -> dict:
        return self._get_schedule_item(params, credentials, "openShifts")

    def _create_open_shift(self, params: dict, credentials: dict) -> dict:
        return self._create_schedule_item(params, credentials, "openShifts")

    def _update_open_shift(self, params: dict, credentials: dict) -> dict:
        return self._update_schedule_item(params, credentials, "openShifts")

    def _delete_open_shift(self, params: dict, credentials: dict) -> dict:
        return self._delete_schedule_item(params, credentials, "openShifts")

    def _list_times_off(self, params: dict, credentials: dict) -> dict:
        return self._list_schedule_items(params, credentials, "timesOff")

    def _get_time_off(self, params: dict, credentials: dict) -> dict:
        return self._get_schedule_item(params, credentials, "timesOff")

    def _create_time_off(self, params: dict, credentials: dict) -> dict:
        return self._create_schedule_item(params, credentials, "timesOff")

    def _update_time_off(self, params: dict, credentials: dict) -> dict:
        return self._update_schedule_item(params, credentials, "timesOff")

    def _delete_time_off(self, params: dict, credentials: dict) -> dict:
        return self._delete_schedule_item(params, credentials, "timesOff")

    def _list_schedule_items(
        self, params: dict, credentials: dict, collection: str
    ) -> dict:
        kind = _SCHEDULE_ITEMS[collection]
        filters = []
        if params.get("start_after"):
            start = _datetime_filter_value(params, "start_after")
            filters.append(f"{kind['shared']}/startDateTime ge {start}")
        if params.get("end_before"):
            end = _datetime_filter_value(params, "end_before")
            filters.append(f"{kind['shared']}/endDateTime le {end}")
        query = {"$filter": " and ".join(filters)} if filters else None
        page = _page(
            self._graph(credentials),
            params,
            f"{_schedule_path(params)}/{collection}",
            query=query,
        )
        return {
            kind["key"]: [kind["strip"](x) for x in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_schedule_item(
        self, params: dict, credentials: dict, collection: str
    ) -> dict:
        kind = _SCHEDULE_ITEMS[collection]
        item = self._graph(credentials).get(_schedule_item_path(params, collection))
        return {kind["one"]: kind["strip"](item)}

    def _create_schedule_item(
        self, params: dict, credentials: dict, collection: str
    ) -> dict:
        kind = _SCHEDULE_ITEMS[collection]
        for name in kind["create_required"]:
            _required(params, name)
        body: dict = {}
        _copy_fields(params, body, kind["top_fields"])
        side = kind["draft"] if params.get("draft") else kind["shared"]
        body[side] = kind["build"](params, {})
        graph = self._graph(credentials)
        item = graph.post(f"{_schedule_path(params)}/{collection}", json=body)
        return {kind["one"]: kind["strip"](item)}

    def _update_schedule_item(
        self, params: dict, credentials: dict, collection: str
    ) -> dict:
        kind = _SCHEDULE_ITEMS[collection]
        _require_any(params, kind["updatable"])
        side = kind["draft"] if params.get("draft") else kind["shared"]

        def apply(current: dict) -> None:
            _copy_fields(params, current, kind["top_fields"])
            base = current.get(side) or current.get(kind["shared"]) or {}
            current[side] = kind["build"](params, base)

        item = _replace(
            self._graph(credentials), _schedule_item_path(params, collection), apply
        )
        return {kind["one"]: kind["strip"](item)}

    def _delete_schedule_item(
        self, params: dict, credentials: dict, collection: str
    ) -> dict:
        kind = _SCHEDULE_ITEMS[collection]
        self._graph(credentials).delete(_schedule_item_path(params, collection))
        return {"deleted": True, kind["id_param"]: params[kind["id_param"]]}

    # -- Time off reasons -----------------------------------------------------

    def _list_time_off_reasons(self, params: dict, credentials: dict) -> dict:
        path = f"{_schedule_path(params)}/timeOffReasons"
        return _schedule_list(
            self._graph(credentials), params, path, "reasons", _strip_time_off_reason
        )

    def _get_time_off_reason(self, params: dict, credentials: dict) -> dict:
        reason = self._graph(credentials).get(_time_off_reason_path(params))
        return {"reason": _strip_time_off_reason(reason)}

    def _create_time_off_reason(self, params: dict, credentials: dict) -> dict:
        body = {
            "displayName": _required(params, "display_name"),
            "iconType": _one_of(
                params.get("icon_type") or "none", "icon_type", _REASON_ICONS
            ),
            "isActive": True,
        }
        if params.get("code"):
            body["code"] = params["code"]
        graph = self._graph(credentials)
        reason = graph.post(f"{_schedule_path(params)}/timeOffReasons", json=body)
        return {"reason": _strip_time_off_reason(reason)}

    def _update_time_off_reason(self, params: dict, credentials: dict) -> dict:
        _require_any(params, ("display_name", "icon_type", "code", "is_active"))

        def apply(current: dict) -> None:
            _copy_fields(params, current, _TIME_OFF_REASON_FIELDS)
            if "icon_type" in params:
                current["iconType"] = _one_of(
                    params["icon_type"], "icon_type", _REASON_ICONS
                )
            if "is_active" in params:
                current["isActive"] = bool(params["is_active"])

        reason = _replace(
            self._graph(credentials), _time_off_reason_path(params), apply
        )
        return {"reason": _strip_time_off_reason(reason)}

    def _delete_time_off_reason(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).delete(_time_off_reason_path(params))
        return {"deleted": True, "time_off_reason_id": params["time_off_reason_id"]}

    # -- Schedule change requests ---------------------------------------------

    def _list_time_off_requests(self, params: dict, credentials: dict) -> dict:
        return self._list_schedule_requests(params, credentials, "timeOffRequests")

    def _get_time_off_request(self, params: dict, credentials: dict) -> dict:
        return self._get_schedule_request(params, credentials, "timeOffRequests")

    def _create_time_off_request(self, params: dict, credentials: dict) -> dict:
        return self._create_schedule_request(params, credentials, "timeOffRequests")

    def _approve_time_off_request(self, params: dict, credentials: dict) -> dict:
        return self._decide_schedule_request(
            params, credentials, "timeOffRequests", "approve"
        )

    def _decline_time_off_request(self, params: dict, credentials: dict) -> dict:
        return self._decide_schedule_request(
            params, credentials, "timeOffRequests", "decline"
        )

    def _delete_time_off_request(self, params: dict, credentials: dict) -> dict:
        path = _schedule_request_path(params, "timeOffRequests")
        self._graph(credentials).delete(path)
        return {"deleted": True, "request_id": params["request_id"]}

    def _list_swap_shift_requests(self, params: dict, credentials: dict) -> dict:
        return self._list_schedule_requests(
            params, credentials, "swapShiftsChangeRequests"
        )

    def _get_swap_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._get_schedule_request(
            params, credentials, "swapShiftsChangeRequests"
        )

    def _create_swap_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._create_schedule_request(
            params, credentials, "swapShiftsChangeRequests"
        )

    def _approve_swap_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._decide_schedule_request(
            params, credentials, "swapShiftsChangeRequests", "approve"
        )

    def _decline_swap_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._decide_schedule_request(
            params, credentials, "swapShiftsChangeRequests", "decline"
        )

    def _list_offer_shift_requests(self, params: dict, credentials: dict) -> dict:
        return self._list_schedule_requests(params, credentials, "offerShiftRequests")

    def _get_offer_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._get_schedule_request(params, credentials, "offerShiftRequests")

    def _create_offer_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._create_schedule_request(params, credentials, "offerShiftRequests")

    def _approve_offer_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._decide_schedule_request(
            params, credentials, "offerShiftRequests", "approve"
        )

    def _decline_offer_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._decide_schedule_request(
            params, credentials, "offerShiftRequests", "decline"
        )

    def _list_open_shift_requests(self, params: dict, credentials: dict) -> dict:
        return self._list_schedule_requests(
            params, credentials, "openShiftChangeRequests"
        )

    def _get_open_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._get_schedule_request(
            params, credentials, "openShiftChangeRequests"
        )

    def _create_open_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._create_schedule_request(
            params, credentials, "openShiftChangeRequests"
        )

    def _approve_open_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._decide_schedule_request(
            params, credentials, "openShiftChangeRequests", "approve"
        )

    def _decline_open_shift_request(self, params: dict, credentials: dict) -> dict:
        return self._decide_schedule_request(
            params, credentials, "openShiftChangeRequests", "decline"
        )

    def _list_schedule_requests(
        self, params: dict, credentials: dict, collection: str
    ) -> dict:
        query = None
        if params.get("state"):
            state = _one_of(params["state"], "state", _REQUEST_STATES)
            query = {"$filter": f"state eq '{state}'"}
        page = _page(
            self._graph(credentials),
            params,
            f"{_schedule_path(params)}/{collection}",
            query=query,
        )
        return {
            "requests": [_strip_change_request(r) for r in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_schedule_request(
        self, params: dict, credentials: dict, collection: str
    ) -> dict:
        path = _schedule_request_path(params, collection)
        return {"request": _strip_change_request(self._graph(credentials).get(path))}

    def _create_schedule_request(
        self, params: dict, credentials: dict, collection: str
    ) -> dict:
        body: dict = {}
        for src, dst, needed in _REQUEST_CREATE_FIELDS[collection]:
            if needed:
                body[dst] = _required(params, src)
            elif params.get(src):
                body[dst] = params[src]
        graph = self._graph(credentials)
        created = graph.post(f"{_schedule_path(params)}/{collection}", json=body)
        return {"request": _strip_change_request(created)}

    def _decide_schedule_request(
        self, params: dict, credentials: dict, collection: str, action: str
    ) -> dict:
        path = _schedule_request_path(params, collection)
        body = {"message": params["message"]} if params.get("message") else {}
        self._graph(credentials).post(f"{path}/{action}", json=body)
        return {
            "approved" if action == "approve" else "declined": True,
            "request_id": params["request_id"],
        }

    # -- Time clock -----------------------------------------------------------

    def _list_time_cards(self, params: dict, credentials: dict) -> dict:
        query = {"$top": str(_clamp(params.get("top", 50), 1, 50))}
        filters = []
        if params.get("clocked_in_after"):
            after = _datetime_filter_value(params, "clocked_in_after")
            filters.append(f"clockInEvent/dateTime ge {after}")
        if params.get("state"):
            state = _one_of(params["state"], "state", _TIME_CARD_STATES)
            filters.append(f"state eq '{state}'")
        if filters:
            query["$filter"] = " and ".join(filters)
        page = _page(
            self._graph(credentials),
            params,
            f"{_schedule_path(params)}/timeCards",
            query=query,
        )
        return {
            "time_cards": [_strip_time_card(t) for t in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_time_card(self, params: dict, credentials: dict) -> dict:
        card = self._graph(credentials).get(_time_card_path(params))
        return {"time_card": _strip_time_card(card)}

    def _create_time_card(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "userId": _required(params, "user_id"),
            "clockInEvent": _clock_event(
                _required(params, "clock_in_datetime"), params
            ),
        }
        if params.get("clock_out_datetime"):
            body["clockOutEvent"] = _clock_event(params["clock_out_datetime"], params)
        if params.get("notes"):
            body["notes"] = _text_body(params["notes"])
        graph = self._graph(credentials)
        card = graph.post(f"{_schedule_path(params)}/timeCards", json=body)
        return {"time_card": _strip_time_card(card)}

    def _update_time_card(self, params: dict, credentials: dict) -> dict:
        _require_any(params, ("clock_in_datetime", "clock_out_datetime", "notes"))

        def apply(current: dict) -> None:
            for src, dst in (
                ("clock_in_datetime", "clockInEvent"),
                ("clock_out_datetime", "clockOutEvent"),
            ):
                if params.get(src):
                    current[dst] = {**(current.get(dst) or {}), "dateTime": params[src]}
            if "notes" in params:
                current["notes"] = _text_body(params["notes"])
            current.pop("originalEntry", None)
            current.pop("state", None)
            current.pop("confirmedBy", None)

        _replace(self._graph(credentials), _time_card_path(params), apply)
        return {"updated": True, "time_card_id": params["time_card_id"]}

    def _delete_time_card(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).delete(_time_card_path(params))
        return {"deleted": True, "time_card_id": params["time_card_id"]}

    def _clock_in(self, params: dict, credentials: dict) -> dict:
        body = _clock_action_body(params)
        if params.get("on_behalf_of_user_id"):
            body["onBehalfOfUserId"] = params["on_behalf_of_user_id"]
        graph = self._graph(credentials)
        card = graph.post(f"{_schedule_path(params)}/timeCards/clockIn", json=body)
        return {"time_card": _strip_time_card(card)}

    def _clock_out(self, params: dict, credentials: dict) -> dict:
        return self._time_card_action(params, credentials, "clockOut")

    def _start_break(self, params: dict, credentials: dict) -> dict:
        return self._time_card_action(params, credentials, "startBreak")

    def _end_break(self, params: dict, credentials: dict) -> dict:
        return self._time_card_action(params, credentials, "endBreak")

    def _confirm_time_card(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).post(f"{_time_card_path(params)}/confirm", json=None)
        return {
            "done": True,
            "action": "confirm",
            "time_card_id": params["time_card_id"],
        }

    def _time_card_action(self, params: dict, credentials: dict, action: str) -> dict:
        path = f"{_time_card_path(params)}/{action}"
        self._graph(credentials).post(path, json=_clock_action_body(params))
        return {"done": True, "action": action, "time_card_id": params["time_card_id"]}

    # -- Day notes ------------------------------------------------------------

    def _list_day_notes(self, params: dict, credentials: dict) -> dict:
        query = (
            {"$filter": f"dayNoteDate eq {_date_filter_value(params, 'date')}"}
            if params.get("date")
            else None
        )
        page = _page(
            self._graph(credentials),
            params,
            f"{_schedule_path(params)}/dayNotes",
            query=query,
        )
        return {
            "day_notes": [_strip_day_note(n) for n in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_day_note(self, params: dict, credentials: dict) -> dict:
        note = self._graph(credentials).get(_day_note_path(params))
        return {"day_note": _strip_day_note(note)}

    def _create_day_note(self, params: dict, credentials: dict) -> dict:
        side = "draftDayNote" if params.get("draft") else "sharedDayNote"
        body = {
            "dayNoteDate": _required(params, "date"),
            side: _text_body(_required(params, "text")),
        }
        graph = self._graph(credentials)
        note = graph.post(f"{_schedule_path(params)}/dayNotes", json=body)
        return {"day_note": _strip_day_note(note)}

    def _update_day_note(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("date"):
            body["dayNoteDate"] = params["date"]
        if "text" in params:
            side = "draftDayNote" if params.get("draft") else "sharedDayNote"
            body[side] = _text_body(params["text"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        _put(self._graph(credentials), _day_note_path(params), body)
        return {"updated": True, "day_note_id": params["day_note_id"]}

    def _delete_day_note(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).delete(_day_note_path(params))
        return {"deleted": True, "day_note_id": params["day_note_id"]}

    # -- Shift preferences ----------------------------------------------------

    def _get_shift_preferences(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        prefs = graph.get(f"{_user_path(graph, params)}/settings/shiftPreferences")
        return {"preferences": _strip_shift_preferences(prefs)}

    def _update_shift_preferences(self, params: dict, credentials: dict) -> dict:
        windows = _required(params, "availability")
        if not isinstance(windows, list):
            raise ExecutionError(BAD_REQUEST, "availability must be a list")
        body = {
            "@odata.type": "#microsoft.graph.shiftPreferences",
            "availability": [_availability_window(w) for w in windows],
        }
        graph = self._graph(credentials)
        graph.patch(f"{_user_path(graph, params)}/settings/shiftPreferences", json=body)
        return {"updated": True, "window_count": len(windows)}

    # -- Workforce integrations -----------------------------------------------

    def _list_workforce_integrations(self, params: dict, credentials: dict) -> dict:
        page = _page(
            self._graph(credentials),
            params,
            "/teamwork/workforceIntegrations",
            headers=_WFI_HEADERS,
        )
        return {
            "integrations": [
                _strip_workforce_integration(w) for w in page.get("value", [])
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_workforce_integration(self, params: dict, credentials: dict) -> dict:
        path = f"/teamwork/workforceIntegrations/{_id(params, 'integration_id')}"
        integration = self._graph(credentials).get(path, headers=_WFI_HEADERS)
        return {"integration": _strip_workforce_integration(integration)}

    def _create_workforce_integration(self, params: dict, credentials: dict) -> dict:
        _required(params, "display_name")
        _required(params, "url")
        _required(params, "shared_secret")
        body = _workforce_body(params)
        body.setdefault("apiVersion", 1)
        body.setdefault("isActive", True)
        graph = self._graph(credentials)
        integration = graph.post(
            "/teamwork/workforceIntegrations", json=body, headers=_WFI_HEADERS
        )
        return {"integration": _strip_workforce_integration(integration)}

    def _update_workforce_integration(self, params: dict, credentials: dict) -> dict:
        path = f"/teamwork/workforceIntegrations/{_id(params, 'integration_id')}"
        body = _workforce_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        integration = self._graph(credentials).patch(
            path, json=body, headers=_WFI_HEADERS
        )
        return {
            "integration": _strip_workforce_integration(integration)
            if integration
            else None,
            "updated": True,
        }

    def _delete_workforce_integration(self, params: dict, credentials: dict) -> dict:
        path = f"/teamwork/workforceIntegrations/{_id(params, 'integration_id')}"
        self._graph(credentials).delete(path, headers=_WFI_HEADERS)
        return {"deleted": True, "integration_id": params["integration_id"]}

    # -- Virtual events (webinars and town halls) -----------------------------

    def _list_my_webinars(self, params: dict, credentials: dict) -> dict:
        return self._list_events_by_role(params, credentials, "webinar")

    def _list_user_webinars(self, params: dict, credentials: dict) -> dict:
        return self._list_events_by_role(params, credentials, "webinar")

    def _get_webinar(self, params: dict, credentials: dict) -> dict:
        return self._get_event(params, credentials, "webinar")

    def _create_webinar(self, params: dict, credentials: dict) -> dict:
        return self._create_event(params, credentials, "webinar")

    def _update_webinar(self, params: dict, credentials: dict) -> dict:
        return self._update_event(params, credentials, "webinar")

    def _publish_webinar(self, params: dict, credentials: dict) -> dict:
        return self._event_action(params, credentials, "webinar", "publish")

    def _cancel_webinar(self, params: dict, credentials: dict) -> dict:
        return self._event_action(params, credentials, "webinar", "cancel")

    def _set_webinar_external_id(self, params: dict, credentials: dict) -> dict:
        return self._set_event_external_id(params, credentials, "webinar")

    def _list_webinar_sessions(self, params: dict, credentials: dict) -> dict:
        return self._list_event_sessions(params, credentials, "webinar")

    def _get_webinar_session(self, params: dict, credentials: dict) -> dict:
        return self._get_event_session(params, credentials, "webinar")

    def _list_webinar_presenters(self, params: dict, credentials: dict) -> dict:
        return self._list_event_presenters(params, credentials, "webinar")

    def _get_webinar_presenter(self, params: dict, credentials: dict) -> dict:
        return self._get_event_presenter(params, credentials, "webinar")

    def _add_webinar_presenter(self, params: dict, credentials: dict) -> dict:
        return self._add_event_presenter(params, credentials, "webinar")

    def _remove_webinar_presenter(self, params: dict, credentials: dict) -> dict:
        return self._remove_event_presenter(params, credentials, "webinar")

    def _get_webinar_registration_config(self, params: dict, credentials: dict) -> dict:
        return self._get_registration_config(params, credentials, "webinar")

    def _list_webinar_registration_questions(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._list_registration_questions(params, credentials)

    def _add_webinar_registration_question(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._add_registration_question(params, credentials)

    def _delete_webinar_registration_question(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._delete_registration_question(params, credentials)

    def _get_webinar_registration(self, params: dict, credentials: dict) -> dict:
        return self._get_registration(params, credentials, "webinar")

    def _cancel_webinar_registration(self, params: dict, credentials: dict) -> dict:
        return self._cancel_registration(params, credentials, "webinar")

    def _list_webinar_attendance_reports(self, params: dict, credentials: dict) -> dict:
        return self._list_event_attendance_reports(params, credentials, "webinar")

    def _get_webinar_attendance_report(self, params: dict, credentials: dict) -> dict:
        return self._get_event_attendance_report(params, credentials, "webinar")

    def _list_webinar_attendance_records(self, params: dict, credentials: dict) -> dict:
        return self._list_event_attendance_records(params, credentials, "webinar")

    def _list_my_townhalls(self, params: dict, credentials: dict) -> dict:
        return self._list_events_by_role(params, credentials, "townhall")

    def _get_townhall(self, params: dict, credentials: dict) -> dict:
        return self._get_event(params, credentials, "townhall")

    def _create_townhall(self, params: dict, credentials: dict) -> dict:
        return self._create_event(params, credentials, "townhall")

    def _update_townhall(self, params: dict, credentials: dict) -> dict:
        return self._update_event(params, credentials, "townhall")

    def _publish_townhall(self, params: dict, credentials: dict) -> dict:
        return self._event_action(params, credentials, "townhall", "publish")

    def _cancel_townhall(self, params: dict, credentials: dict) -> dict:
        return self._event_action(params, credentials, "townhall", "cancel")

    def _set_townhall_external_id(self, params: dict, credentials: dict) -> dict:
        return self._set_event_external_id(params, credentials, "townhall")

    def _list_townhall_sessions(self, params: dict, credentials: dict) -> dict:
        return self._list_event_sessions(params, credentials, "townhall")

    def _get_townhall_session(self, params: dict, credentials: dict) -> dict:
        return self._get_event_session(params, credentials, "townhall")

    def _list_townhall_presenters(self, params: dict, credentials: dict) -> dict:
        return self._list_event_presenters(params, credentials, "townhall")

    def _get_townhall_presenter(self, params: dict, credentials: dict) -> dict:
        return self._get_event_presenter(params, credentials, "townhall")

    def _add_townhall_presenter(self, params: dict, credentials: dict) -> dict:
        return self._add_event_presenter(params, credentials, "townhall")

    def _remove_townhall_presenter(self, params: dict, credentials: dict) -> dict:
        return self._remove_event_presenter(params, credentials, "townhall")

    def _get_townhall_registration_config(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._get_registration_config(params, credentials, "townhall")

    def _get_townhall_registration(self, params: dict, credentials: dict) -> dict:
        return self._get_registration(params, credentials, "townhall")

    def _cancel_townhall_registration(self, params: dict, credentials: dict) -> dict:
        return self._cancel_registration(params, credentials, "townhall")

    def _list_townhall_attendance_reports(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._list_event_attendance_reports(params, credentials, "townhall")

    def _get_townhall_attendance_report(self, params: dict, credentials: dict) -> dict:
        return self._get_event_attendance_report(params, credentials, "townhall")

    def _list_townhall_attendance_records(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._list_event_attendance_records(params, credentials, "townhall")

    def _list_events_by_role(self, params: dict, credentials: dict, kind: str) -> dict:
        role = _one_of(params.get("role") or "organizer", "role", _EVENT_ROLES)
        if params.get("user_id"):
            user_id = quote(_odata_key(params["user_id"]), safe="@")
            fn = f"getByUserIdAndRole(userId='{user_id}',role='{role}')"
        else:
            fn = f"getByUserRole(role='{role}')"
        page = _page(self._graph(credentials), params, f"{_EVENT_BASES[kind]}/{fn}")
        return {
            f"{kind}s": [_strip_event(e) for e in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_event(self, params: dict, credentials: dict, kind: str) -> dict:
        event = self._graph(credentials).get(_event_path(params, kind))
        return {kind: _strip_event(event)}

    def _create_event(self, params: dict, credentials: dict, kind: str) -> dict:
        _required(params, "display_name")
        _required(params, "start_datetime")
        _required(params, "end_datetime")
        graph = self._graph(credentials)
        event = graph.post(_EVENT_BASES[kind], json=_event_body(params, kind))
        return {kind: _strip_event(event)}

    def _update_event(self, params: dict, credentials: dict, kind: str) -> dict:
        body = _event_body(params, kind)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        body["@odata.type"] = f"#microsoft.graph.virtualEvent{kind.capitalize()}"
        event = self._graph(credentials).patch(_event_path(params, kind), json=body)
        return {kind: _strip_event(event) if event else None, "updated": True}

    def _event_action(
        self, params: dict, credentials: dict, kind: str, action: str
    ) -> dict:
        path = f"{_event_path(params, kind)}/{action}"
        self._graph(credentials).post(path, json=None)
        return {"done": True, "action": action, f"{kind}_id": params[f"{kind}_id"]}

    def _set_event_external_id(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        body = {}
        if params.get("external_event_id"):
            body["externalEventId"] = params["external_event_id"]
        path = f"{_event_path(params, kind)}/setExternalEventInformation"
        self._graph(credentials).post(path, json=body)
        return {"updated": True, "external_event_id": body.get("externalEventId")}

    def _list_event_sessions(self, params: dict, credentials: dict, kind: str) -> dict:
        page = _page(
            self._graph(credentials), params, f"{_event_path(params, kind)}/sessions"
        )
        return {
            "sessions": [_strip_event_session(s) for s in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_event_session(self, params: dict, credentials: dict, kind: str) -> dict:
        session = self._graph(credentials).get(_event_session_path(params, kind))
        return {"session": _strip_event_session(session)}

    def _list_event_presenters(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        page = _page(
            self._graph(credentials), params, f"{_event_path(params, kind)}/presenters"
        )
        return {
            "presenters": [_strip_presenter(p) for p in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_event_presenter(self, params: dict, credentials: dict, kind: str) -> dict:
        presenter = self._graph(credentials).get(_presenter_path(params, kind))
        return {"presenter": _strip_presenter(presenter)}

    def _add_event_presenter(self, params: dict, credentials: dict, kind: str) -> dict:
        body: dict = {"identity": _presenter_identity(params)}
        if kind == "webinar" and params.get("details"):
            body["presenterDetails"] = _presenter_details(params["details"])
        graph = self._graph(credentials)
        presenter = graph.post(f"{_event_path(params, kind)}/presenters", json=body)
        return {"presenter": _strip_presenter(presenter)}

    def _update_webinar_presenter(self, params: dict, credentials: dict) -> dict:
        body = {"presenterDetails": _presenter_details(_required(params, "details"))}
        presenter = self._graph(credentials).patch(
            _presenter_path(params, "webinar"), json=body
        )
        return {
            "presenter": _strip_presenter(presenter) if presenter else None,
            "updated": True,
        }

    def _remove_event_presenter(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        self._graph(credentials).delete(_presenter_path(params, kind))
        return {"removed": True, "presenter_id": params["presenter_id"]}

    def _get_registration_config(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        path = f"{_event_path(params, kind)}/registrationConfiguration"
        config = self._graph(credentials).get(path)
        return {
            "registration_config": {
                "id": config.get("id"),
                "capacity": config.get("capacity"),
                "registration_web_url": config.get("registrationWebUrl"),
                "is_manual_approval_enabled": config.get("isManualApprovalEnabled"),
                "is_waitlist_enabled": config.get("isWaitlistEnabled"),
            }
        }

    def _list_registration_questions(self, params: dict, credentials: dict) -> dict:
        path = f"{_event_path(params, 'webinar')}/registrationConfiguration/questions"
        page = _page(self._graph(credentials), params, path)
        return {
            "questions": [_strip_question(q) for q in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _add_registration_question(self, params: dict, credentials: dict) -> dict:
        if params.get("label"):
            body: dict = {
                "@odata.type": "#microsoft.graph.virtualEventRegistrationPredefinedQuestion",
                "label": _one_of(params["label"], "label", _PREDEFINED_LABELS),
            }
        else:
            body = {
                "@odata.type": "#microsoft.graph.virtualEventRegistrationCustomQuestion",
                "displayName": _required(params, "display_name"),
                "answerInputType": _one_of(
                    params.get("answer_input_type") or "text",
                    "answer_input_type",
                    _ANSWER_INPUT_TYPES,
                ),
            }
            if params.get("answer_choices"):
                body["answerChoices"] = list(params["answer_choices"])
        if "is_required" in params:
            body["isRequired"] = bool(params["is_required"])
        path = f"{_event_path(params, 'webinar')}/registrationConfiguration/questions"
        question = self._graph(credentials).post(path, json=body)
        return {"question": _strip_question(question)}

    def _delete_registration_question(self, params: dict, credentials: dict) -> dict:
        question_id = _id(params, "question_id")
        path = (
            f"{_event_path(params, 'webinar')}/registrationConfiguration"
            f"/questions/{question_id}"
        )
        self._graph(credentials).delete(path)
        return {"deleted": True, "question_id": params["question_id"]}

    def _register_for_webinar(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "preferredTimezone": _required(params, "preferred_timezone"),
            "preferredLanguage": _required(params, "preferred_language"),
        }
        if params.get("answers"):
            body["registrationQuestionAnswers"] = [
                _registration_answer(a) for a in params["answers"]
            ]
        path = f"{_event_path(params, 'webinar')}/registrations"
        registration = self._graph(credentials).post(path, json=body)
        return {"registration": _strip_registration(registration)}

    def _get_registration(self, params: dict, credentials: dict, kind: str) -> dict:
        registration = self._graph(credentials).get(_registration_path(params, kind))
        return {"registration": _strip_registration(registration)}

    def _cancel_registration(self, params: dict, credentials: dict, kind: str) -> dict:
        path = f"{_registration_path(params, kind)}/cancel"
        self._graph(credentials).post(path, json=None)
        return {"canceled": True, "registration_id": params["registration_id"]}

    def _list_event_attendance_reports(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        path = f"{_event_session_path(params, kind)}/attendanceReports"
        page = _page(self._graph(credentials), params, path)
        return {
            "reports": [
                {
                    k: v
                    for k, v in _strip_attendance_report(r).items()
                    if k != "attendance_records"
                }
                for r in page.get("value", [])
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_event_attendance_report(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        report_id = _id(params, "report_id")
        path = f"{_event_session_path(params, kind)}/attendanceReports/{report_id}"
        report = self._graph(credentials).get(
            path, params={"$expand": "attendanceRecords"}
        )
        return {"report": _strip_attendance_report(report)}

    def _list_event_attendance_records(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        report_id = _id(params, "report_id")
        path = (
            f"{_event_session_path(params, kind)}/attendanceReports/{report_id}"
            "/attendanceRecords"
        )
        page = _page(
            self._graph(credentials),
            params,
            path,
            query={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        report = _strip_attendance_report({"attendanceRecords": page.get("value")})
        return {
            "records": report["attendance_records"],
            "next_link": page.get("@odata.nextLink"),
        }

    # -- Work location, chat admin, channel apps, tenant info -----------------

    def _set_work_location(self, params: dict, credentials: dict) -> dict:
        return self._presence_location(params, credentials, "setManualLocation")

    def _set_automatic_work_location(self, params: dict, credentials: dict) -> dict:
        return self._presence_location(params, credentials, "setAutomaticLocation")

    def _clear_work_location(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).post("/me/presence/clearLocation", json=None)
        return {"cleared": True}

    def _clear_automatic_work_location(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).post("/me/presence/clearAutomaticLocation", json=None)
        return {"cleared": True}

    def _presence_location(self, params: dict, credentials: dict, action: str) -> dict:
        location = _one_of(
            params.get("work_location_type"), "work_location_type", _WORK_LOCATIONS
        )
        body = {"workLocationType": location}
        if params.get("place_id"):
            body["placeId"] = params["place_id"]
        self._graph(credentials).post(f"/me/presence/{action}", json=body)
        return {"updated": True, "work_location_type": location}

    def _delete_chat(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).delete(f"/chats/{_id(params, 'chat_id')}")
        return {"deleted": True, "chat_id": params["chat_id"]}

    def _restore_deleted_chat(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        self._graph(credentials).post(f"/teamwork/deletedChats/{chat_id}/undoDelete")
        return {"restored": True, "chat_id": params["chat_id"]}

    def _remove_chat_access_for_user(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        user_id = _required(params, "user_id")
        graph = self._graph(credentials)
        tenant_id = params.get("tenant_id")
        if not tenant_id:
            orgs = graph.get("/organization", params={"$select": "id"}).get("value")
            tenant_id = (orgs or [{}])[0].get("id")
        if not tenant_id:
            raise ExecutionError(BAD_REQUEST, "could not resolve tenant_id")
        body = {
            "user": {
                "@odata.type": "microsoft.graph.teamworkUserIdentity",
                "id": user_id,
                "tenantId": tenant_id,
            }
        }
        graph.post(f"/chats/{chat_id}/removeAllAccessForUser", json=body)
        return {"removed": True, "chat_id": params["chat_id"], "user_id": user_id}

    def _reply_with_quote(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        message_ids = _required(params, "message_ids")
        if not isinstance(message_ids, list):
            raise ExecutionError(BAD_REQUEST, "message_ids must be a list")
        body = {
            "messageIds": [str(m) for m in message_ids],
            "replyMessage": {"body": _message_body(params)},
        }
        graph = self._graph(credentials)
        sent = graph.post(f"/chats/{chat_id}/messages/replyWithQuote", json=body)
        return {"message": _strip_message(sent)}

    def _list_all_channel_members(self, params: dict, credentials: dict) -> dict:
        page = _page(
            self._graph(credentials),
            params,
            f"{_channel_path(params)}/allMembers",
            query={"$top": str(_clamp(params.get("top", 50), 1, 250))},
        )
        return {
            "members": [_strip_member(m) for m in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _list_channel_enabled_apps(self, params: dict, credentials: dict) -> dict:
        page = _page(
            self._graph(credentials), params, f"{_channel_path(params)}/enabledApps"
        )
        return {
            "apps": [_strip_catalog_app(a) for a in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _enable_channel_app(self, params: dict, credentials: dict) -> dict:
        app_id = _id(params, "app_id")
        body = {"@odata.id": f"{GRAPH_BASE}/appCatalogs/teamsApps/{app_id}"}
        self._graph(credentials).post(
            f"{_channel_path(params)}/enabledApps/$ref", json=body
        )
        return {"enabled": True, "app_id": params["app_id"]}

    def _disable_channel_app(self, params: dict, credentials: dict) -> dict:
        app_id = _id(params, "app_id")
        self._graph(credentials).delete(
            f"{_channel_path(params)}/enabledApps/{app_id}/$ref"
        )
        return {"disabled": True, "app_id": params["app_id"]}

    def _remove_incoming_channel(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        channel_id = _id(params, "channel_id")
        self._graph(credentials).delete(
            f"/teams/{team_id}/incomingChannels/{channel_id}/$ref"
        )
        return {"removed": True, "channel_id": params["channel_id"]}

    def _get_teamwork_settings(self, params: dict, credentials: dict) -> dict:
        teamwork = self._graph(credentials).get("/teamwork")
        return {
            "teamwork": {
                "is_teams_enabled": teamwork.get("isTeamsEnabled"),
                "region": teamwork.get("region"),
            }
        }

    def _get_user_teamwork(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        teamwork = graph.get(_user_teamwork_path(graph, params))
        return {
            "teamwork": {
                "id": teamwork.get("id"),
                "locale": teamwork.get("locale"),
                "region": teamwork.get("region"),
            }
        }

    def _get_team_photo(self, params: dict, credentials: dict) -> dict:
        team_id = _id(params, "team_id")
        photo = self._graph(credentials).get(f"/teams/{team_id}/photo")
        return {
            "photo": {
                "id": photo.get("id"),
                "height": photo.get("height"),
                "width": photo.get("width"),
            }
        }

    def _list_team_permission_grants(self, params: dict, credentials: dict) -> dict:
        path = f"/teams/{_id(params, 'team_id')}/permissionGrants"
        return _permission_grants(self._graph(credentials), params, path)

    def _list_chat_permission_grants(self, params: dict, credentials: dict) -> dict:
        path = f"/chats/{_id(params, 'chat_id')}/permissionGrants"
        return _permission_grants(self._graph(credentials), params, path)

    def _get_catalog_app_bot(self, params: dict, credentials: dict) -> dict:
        app_id = _id(params, "app_id")
        definition_id = _id(params, "definition_id")
        bot = self._graph(credentials).get(
            f"/appCatalogs/teamsApps/{app_id}/appDefinitions/{definition_id}/bot"
        )
        return {"bot": {"id": bot.get("id")}}

    def _delete_targeted_chat_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _id(params, "chat_id")
        message_id = _id(params, "message_id")
        graph = self._graph(credentials)
        user = _user_path(graph, params)
        graph.delete(f"{user}/chats/{chat_id}/targetedMessages/{message_id}")
        return {"deleted": True, "message_id": params["message_id"]}

    def _delete_targeted_channel_message(self, params: dict, credentials: dict) -> dict:
        body = {
            "teamId": _required(params, "team_id"),
            "channelId": _required(params, "channel_id"),
            "messageId": _required(params, "message_id"),
        }
        graph = self._graph(credentials)
        graph.post(
            f"{_user_path(graph, params)}/teamwork/deleteTargetedMessage", json=body
        )
        return {"deleted": True, "message_id": params["message_id"]}


# ---- Module helpers ---------------------------------------------------------

_ME_SELECT = (
    "id,displayName,mail,userPrincipalName,jobTitle,officeLocation,preferredLanguage"
)

_CLONE_PARTS = ("apps", "tabs", "settings", "channels", "members")
_TEAM_REF = re.compile(r"teams(?:\('|/)([^'/)]+)")
_OPERATION_REF = re.compile(r"operations(?:\('|/)([^'/)]+)")

_PREFERRED_ACTIVITY = {
    "Available": "Available",
    "Busy": "Busy",
    "DoNotDisturb": "DoNotDisturb",
    "BeRightBack": "BeRightBack",
    "Away": "Away",
    "Offline": "OffWork",
}


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any, name: str) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return quote(text, safe=":@=")


def _id(params: dict, name: str) -> str:
    return _seg(_required(params, name), name)


def _one_of(value: Any, name: str, allowed: tuple) -> Any:
    if value not in allowed:
        raise ExecutionError(BAD_REQUEST, f"{name} must be one of {list(allowed)}")
    return value


def _odata_key(value: str) -> str:
    return str(value).replace("'", "''")


def _user_bind(user_id: Any) -> str:
    key = quote(_odata_key(user_id), safe="@'")
    return f"{GRAPH_BASE}/users('{key}')"


def _datetime_filter_value(params: dict, name: str) -> str:
    value = params[name]
    if not isinstance(value, str) or not _DATETIME_RE.fullmatch(value):
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be an RFC 3339 date or date-time"
        )
    return value


def _date_filter_value(params: dict, name: str) -> str:
    value = params[name]
    if not isinstance(value, str) or not _DATE_RE.fullmatch(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a YYYY-MM-DD date")
    return value


def _member_roles(role: Optional[str]) -> dict:
    role = role or "member"
    _one_of(role, "role", ("member", "owner"))
    return {
        "@odata.type": "#microsoft.graph.aadUserConversationMember",
        "roles": ["owner"] if role == "owner" else [],
    }


def _member_payload(user_id: str, role: Optional[str]) -> dict:
    body = _member_roles(role)
    body["user@odata.bind"] = _user_bind(user_id)
    return body


def _post_accepted(graph, path: str, body: Optional[dict]) -> dict:
    resp = graph.http.post(path, json=body, headers=graph.oauth.auth_header())
    location = resp.headers.get("Location") or ""
    resource = resp.headers.get("Content-Location") or ""
    team = _TEAM_REF.search(resource) or _TEAM_REF.search(location)
    operation = _OPERATION_REF.search(location)
    return {
        "accepted": True,
        "team_id": team.group(1) if team else None,
        "operation_id": operation.group(1) if operation else None,
        "operation_location": location or None,
    }


def _channel_path(params: dict) -> str:
    team_id = _id(params, "team_id")
    channel_id = _id(params, "channel_id")
    return f"/teams/{team_id}/channels/{channel_id}"


def _channel_message_path(params: dict) -> str:
    path = f"{_channel_path(params)}/messages/{_id(params, 'message_id')}"
    if params.get("reply_id"):
        path += f"/replies/{_id(params, 'reply_id')}"
    return path


def _chat_message_path(params: dict) -> str:
    return f"/chats/{_id(params, 'chat_id')}/messages/{_id(params, 'message_id')}"


def _message_body(params: dict) -> dict:
    body = _required(params, "body")
    body_type = params.get("body_type", "text")
    if body_type not in ("text", "html"):
        raise ExecutionError(BAD_REQUEST, "body_type must be 'text' or 'html'")
    return {"contentType": body_type, "content": body}


def _page(
    graph, params: dict, path: str, query: Optional[dict] = None, headers=None
) -> dict:
    if params.get("next_link"):
        query = _next_link_query(params["next_link"])
    return graph.get(path, params=query, headers=headers)


def _next_link_query(link: Any) -> dict:
    if not str(link).startswith(f"{GRAPH_BASE}/"):
        raise ExecutionError(BAD_REQUEST, "next_link must come from a previous page")
    return dict(parse_qsl(urlparse(str(link)).query, keep_blank_values=True))


def _query_token(link: Optional[str], key: str) -> Optional[str]:
    if not link:
        return None
    values = parse_qs(urlparse(link).query).get(key)
    return values[0] if values else None


def _activity_body(params: dict) -> dict:
    source = params.get("topic_source") or "entityUrl"
    _one_of(source, "topic_source", ("entityUrl", "text"))
    topic: dict = {"source": source, "value": _required(params, "topic_value")}
    if source == "text":
        topic["webUrl"] = _required(params, "topic_web_url")
    body: dict = {
        "topic": topic,
        "activityType": _required(params, "activity_type"),
        "previewText": {"content": _required(params, "preview_text")},
    }
    template = params.get("template_parameters") or {}
    if not isinstance(template, dict):
        raise ExecutionError(BAD_REQUEST, "template_parameters must be an object")
    body["templateParameters"] = [
        {"name": k, "value": str(v)} for k, v in template.items()
    ]
    if params.get("teams_app_id"):
        body["teamsAppId"] = params["teams_app_id"]
    return body


def _activity_recipient(
    params: dict, team_id: Optional[str], chat_id: Optional[str]
) -> dict:
    kind = params.get("recipient_type") or "user"
    if kind == "user":
        return {
            "@odata.type": "microsoft.graph.aadUserNotificationRecipient",
            "userId": _required(params, "recipient_user_id"),
        }
    if team_id and kind == "team_members":
        return {
            "@odata.type": "microsoft.graph.teamMembersNotificationRecipient",
            "teamId": params["team_id"],
        }
    if team_id and kind == "channel_members":
        return {
            "@odata.type": "microsoft.graph.channelMembersNotificationRecipient",
            "teamId": params["team_id"],
            "channelId": _required(params, "channel_id"),
        }
    if chat_id and kind == "chat_members":
        return {
            "@odata.type": "microsoft.graph.chatMembersNotificationRecipient",
            "chatId": params["chat_id"],
        }
    raise ExecutionError(BAD_REQUEST, f"unsupported recipient_type: {kind}")


def _clamp(value: int | None, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_message(msg: dict) -> dict:
    body = msg.get("body") or {}
    sender = (msg.get("from") or {}).get("user") or {}
    return {
        "id": msg.get("id"),
        "reply_to_id": msg.get("replyToId"),
        "subject": msg.get("subject"),
        "body": {
            "content_type": body.get("contentType"),
            "content": body.get("content"),
        },
        "from": (
            {
                "id": sender.get("id"),
                "display_name": sender.get("displayName"),
                "user_identity_type": sender.get("userIdentityType"),
            }
            if sender
            else None
        ),
        "created_at": msg.get("createdDateTime"),
        "last_modified_at": msg.get("lastModifiedDateTime"),
        "deleted_at": msg.get("deletedDateTime"),
        "importance": msg.get("importance"),
        "message_type": msg.get("messageType"),
        "web_url": msg.get("webUrl"),
        "chat_id": msg.get("chatId"),
        "reactions": [
            {
                "reaction_type": r.get("reactionType"),
                "display_name": r.get("displayName"),
                "user_id": ((r.get("user") or {}).get("user") or {}).get("id"),
                "created_at": r.get("createdDateTime"),
            }
            for r in msg.get("reactions") or []
        ],
        "mentions": [
            {
                "id": m.get("id"),
                "text": m.get("mentionText"),
                "user_id": ((m.get("mentioned") or {}).get("user") or {}).get("id"),
            }
            for m in msg.get("mentions") or []
        ],
        "attachments": [
            {
                "id": a.get("id"),
                "content_type": a.get("contentType"),
                "content_url": a.get("contentUrl"),
                "name": a.get("name"),
            }
            for a in msg.get("attachments") or []
        ],
    }


def _build_participants(participants: dict) -> dict:
    """Convert a friendly participants dict into Graph's MeetingParticipants shape.

    Accepts:
        {
            "organizer": "alice@x.com" | {"id": "...", "upn": "alice@x.com", "role": "presenter"},
            "attendees": ["bob@x.com", {"upn": "carol@x.com", "role": "attendee"}],
        }

    Pass the Graph-shaped dict directly if you need fields this wrapper omits.
    """
    if not isinstance(participants, dict):
        raise ExecutionError(BAD_REQUEST, "participants must be an object")

    def _entry(value: Any) -> dict:
        if isinstance(value, str):
            return {
                "identity": {
                    "user": {
                        "@odata.type": "#microsoft.graph.identity",
                        "id": None,
                        "displayName": None,
                    }
                },
                "upn": value,
            }
        if not isinstance(value, dict):
            raise ExecutionError(
                BAD_REQUEST, "participant entry must be string or object"
            )
        out: dict = {}
        if "id" in value:
            out["identity"] = {
                "user": {"id": value["id"], "displayName": value.get("display_name")}
            }
        if "upn" in value:
            out["upn"] = value["upn"]
        if "role" in value:
            out["role"] = value["role"]
        return out

    out: dict = {}
    if "organizer" in participants:
        out["organizer"] = _entry(participants["organizer"])
    if "attendees" in participants:
        attendees = participants["attendees"] or []
        out["attendees"] = [_entry(a) for a in attendees]
    return out


def _strip_meeting(m: dict) -> dict:
    info = m.get("joinInformation") or {}
    return {
        "id": m.get("id"),
        "creation_time": m.get("creationDateTime"),
        "subject": m.get("subject"),
        "start_datetime": m.get("startDateTime"),
        "end_datetime": m.get("endDateTime"),
        "join_url": m.get("joinUrl") or m.get("joinWebUrl"),
        "join_information_content": info.get("content"),
        "video_teleconference_id": m.get("videoTeleconferenceId"),
        "external_id": m.get("externalId"),
        "allowed_presenters": m.get("allowedPresenters"),
        "allow_meeting_chat": m.get("allowMeetingChat"),
        "is_entry_exit_announced": m.get("isEntryExitAnnounced"),
        "lobby_bypass_settings": m.get("lobbyBypassSettings"),
        "record_automatically": m.get("recordAutomatically"),
        "audio_conferencing": m.get("audioConferencing"),
        "participants": m.get("participants"),
    }


def _strip_member(m: dict) -> dict:
    return {
        "id": m.get("id"),
        "user_id": m.get("userId"),
        "display_name": m.get("displayName"),
        "email": m.get("email"),
        "roles": m.get("roles") or [],
        "tenant_id": m.get("tenantId"),
        "visible_history_start_at": m.get("visibleHistoryStartDateTime"),
    }


def _attendee_email(rec: dict) -> Optional[str]:
    email = rec.get("emailAddress")
    if isinstance(email, str) and email:
        return email
    identity = rec.get("identity") or {}
    return identity.get("emailAddress") or identity.get("upn")


def _strip_attendance_report(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "total_participant_count": r.get("totalParticipantCount"),
        "meeting_start_at": r.get("meetingStartDateTime"),
        "meeting_end_at": r.get("meetingEndDateTime"),
        "attendance_records": [
            {
                "id": rec.get("id"),
                "email": _attendee_email(rec),
                "display_name": (rec.get("identity") or {}).get("displayName"),
                "total_attendance_in_seconds": rec.get("totalAttendanceInSeconds"),
                "role": rec.get("role"),
                "intervals": rec.get("attendanceIntervals", []),
            }
            for rec in r.get("attendanceRecords") or []
        ],
    }


def _strip_user(u: dict) -> dict:
    return {
        "id": u.get("id"),
        "display_name": u.get("displayName"),
        "mail": u.get("mail"),
        "user_principal_name": u.get("userPrincipalName"),
        "job_title": u.get("jobTitle"),
        "office_location": u.get("officeLocation"),
        "preferred_language": u.get("preferredLanguage"),
    }


def _strip_presence(p: dict) -> dict:
    status = p.get("statusMessage") or {}
    message = status.get("message") or {}
    return {
        "id": p.get("id"),
        "availability": p.get("availability"),
        "activity": p.get("activity"),
        "status_message": message.get("content"),
        "status_message_expires_at": (status.get("expiryDateTime") or {}).get(
            "dateTime"
        ),
        "out_of_office": (p.get("outOfOfficeSettings") or {}).get("isOutOfOffice"),
    }


def _strip_team(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "display_name": t.get("displayName"),
        "description": t.get("description"),
        "is_archived": t.get("isArchived"),
        "visibility": t.get("visibility"),
        "web_url": t.get("webUrl"),
        "created_at": t.get("createdDateTime"),
        "classification": t.get("classification"),
        "specialization": t.get("specialization"),
        "tenant_id": t.get("tenantId"),
        "member_settings": t.get("memberSettings"),
        "guest_settings": t.get("guestSettings"),
        "messaging_settings": t.get("messagingSettings"),
        "fun_settings": t.get("funSettings"),
    }


def _strip_channel(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "display_name": c.get("displayName"),
        "description": c.get("description"),
        "membership_type": c.get("membershipType"),
        "web_url": c.get("webUrl"),
        "email": c.get("email"),
        "created_at": c.get("createdDateTime"),
        "is_archived": c.get("isArchived"),
        "tenant_id": c.get("tenantId"),
    }


def _strip_chat(c: dict) -> dict:
    preview = c.get("lastMessagePreview") or {}
    sender = (preview.get("from") or {}).get("user") or {}
    return {
        "id": c.get("id"),
        "topic": c.get("topic"),
        "chat_type": c.get("chatType"),
        "created_at": c.get("createdDateTime"),
        "last_updated_at": c.get("lastUpdatedDateTime"),
        "web_url": c.get("webUrl"),
        "tenant_id": c.get("tenantId"),
        "is_hidden_for_all_members": c.get("isHiddenForAllMembers"),
        "join_web_url": (c.get("onlineMeetingInfo") or {}).get("joinWebUrl"),
        "last_message_preview": (
            {
                "id": preview.get("id"),
                "created_at": preview.get("createdDateTime"),
                "content": (preview.get("body") or {}).get("content"),
                "from_display_name": sender.get("displayName"),
            }
            if preview
            else None
        ),
    }


def _strip_artifact(a: dict) -> dict:
    organizer = (a.get("meetingOrganizer") or {}).get("user") or {}
    return {
        "id": a.get("id"),
        "meeting_id": a.get("meetingId"),
        "call_id": a.get("callId"),
        "created_at": a.get("createdDateTime"),
        "end_at": a.get("endDateTime"),
        "content_correlation_id": a.get("contentCorrelationId"),
        "organizer_id": organizer.get("id"),
        "transcript_content_url": a.get("transcriptContentUrl"),
        "recording_content_url": a.get("recordingContentUrl"),
    }


_APP_SETTINGS_FIELDS = (
    ("allowUserRequestsForAppAccess", "allow_user_requests_for_app_access"),
    (
        "isUserPersonalScopeResourceSpecificConsentEnabled",
        "is_user_personal_scope_rsc_enabled",
    ),
    ("isChatResourceSpecificConsentEnabled", "is_chat_rsc_enabled"),
)


def _user_teamwork_path(graph, params: dict) -> str:
    return f"{_user_path(graph, params)}/teamwork"


def _consent_body(params: dict) -> Optional[dict]:
    permissions = params.get("rsc_permissions")
    if not permissions:
        return None
    out = []
    for p in permissions:
        if not isinstance(p, dict):
            raise ExecutionError(BAD_REQUEST, "rsc_permissions entries must be objects")
        out.append(
            {
                "permissionValue": _required(p, "permission_value"),
                "permissionType": _one_of(
                    p.get("permission_type"),
                    "permission_type",
                    ("delegated", "application"),
                ),
            }
        )
    return {"resourceSpecificPermissions": out}


def _list_installed_apps(graph, params: dict, base: str) -> dict:
    page = _page(
        graph,
        params,
        f"{base}/installedApps",
        query={"$expand": "teamsApp,teamsAppDefinition"},
    )
    return {
        "apps": [_strip_installation(i) for i in page.get("value", [])],
        "next_link": page.get("@odata.nextLink"),
    }


def _get_installed_app(graph, base: str, params: dict) -> dict:
    installation_id = _id(params, "installation_id")
    installation = graph.get(
        f"{base}/installedApps/{installation_id}",
        params={"$expand": "teamsApp,teamsAppDefinition"},
    )
    return {"app": _strip_installation(installation)}


def _install_app(graph, base: str, params: dict) -> dict:
    app_id = _id(params, "app_id")
    body: dict = {"teamsApp@odata.bind": f"{GRAPH_BASE}/appCatalogs/teamsApps/{app_id}"}
    consent = _consent_body(params)
    if consent:
        body["consentedPermissionSet"] = consent
    graph.post(f"{base}/installedApps", json=body)
    return {"installed": True, "app_id": params["app_id"]}


def _upgrade_app(graph, base: str, params: dict) -> dict:
    installation_id = _id(params, "installation_id")
    consent = _consent_body(params)
    body = {"consentedPermissionSet": consent} if consent else None
    graph.post(f"{base}/installedApps/{installation_id}/upgrade", json=body)
    return {"upgraded": True, "installation_id": params["installation_id"]}


def _uninstall_app(graph, base: str, params: dict) -> dict:
    installation_id = _id(params, "installation_id")
    graph.delete(f"{base}/installedApps/{installation_id}")
    return {"uninstalled": True, "installation_id": params["installation_id"]}


def _strip_app_definition(d: dict) -> dict:
    return {
        "id": d.get("id"),
        "teams_app_id": d.get("teamsAppId"),
        "display_name": d.get("displayName"),
        "version": d.get("version"),
        "publishing_state": d.get("publishingState"),
        "description": d.get("description"),
        "short_description": d.get("shortDescription"),
        "last_modified_at": d.get("lastModifiedDateTime"),
        "authorization": d.get("authorization"),
    }


def _strip_catalog_app(a: dict) -> dict:
    return {
        "id": a.get("id"),
        "external_id": a.get("externalId"),
        "display_name": a.get("displayName"),
        "distribution_method": a.get("distributionMethod"),
        "definitions": [
            _strip_app_definition(d) for d in a.get("appDefinitions") or []
        ],
    }


def _strip_installation(i: dict) -> dict:
    app = i.get("teamsApp") or {}
    definition = i.get("teamsAppDefinition") or {}
    consent = i.get("consentedPermissionSet") or {}
    return {
        "id": i.get("id"),
        "app_id": app.get("id") or definition.get("teamsAppId"),
        "external_id": app.get("externalId"),
        "display_name": app.get("displayName") or definition.get("displayName"),
        "distribution_method": app.get("distributionMethod"),
        "version": definition.get("version"),
        "definition_id": definition.get("id"),
        "consented_permissions": consent.get("resourceSpecificPermissions") or [],
    }


_TAB_CONFIG_FIELDS = (
    ("entity_id", "entityId"),
    ("content_url", "contentUrl"),
    ("website_url", "websiteUrl"),
    ("remove_url", "removeUrl"),
)


def _tab_configuration(params: dict) -> dict:
    return {dst: params[src] for src, dst in _TAB_CONFIG_FIELDS if src in params}


def _strip_tab(t: dict) -> dict:
    app = t.get("teamsApp") or {}
    config = t.get("configuration") or {}
    return {
        "id": t.get("id"),
        "display_name": t.get("displayName"),
        "web_url": t.get("webUrl"),
        "app_id": app.get("id"),
        "app_name": app.get("displayName"),
        "configuration": {src: config.get(dst) for src, dst in _TAB_CONFIG_FIELDS},
    }


def _list_tabs(graph, params: dict, base: str) -> dict:
    page = _page(graph, params, f"{base}/tabs", query={"$expand": "teamsApp"})
    return {
        "tabs": [_strip_tab(t) for t in page.get("value", [])],
        "next_link": page.get("@odata.nextLink"),
    }


def _get_tab(graph, base: str, params: dict) -> dict:
    tab_id = _id(params, "tab_id")
    tab = graph.get(f"{base}/tabs/{tab_id}", params={"$expand": "teamsApp"})
    return {"tab": _strip_tab(tab)}


def _create_tab(graph, base: str, params: dict) -> dict:
    app_id = _id(params, "app_id")
    body: dict = {"teamsApp@odata.bind": f"{GRAPH_BASE}/appCatalogs/teamsApps/{app_id}"}
    if params.get("display_name"):
        body["displayName"] = params["display_name"]
    config = _tab_configuration(params)
    if config:
        body["configuration"] = config
    tab = graph.post(f"{base}/tabs", json=body)
    return {"tab": _strip_tab(tab)}


def _update_tab(graph, base: str, params: dict) -> dict:
    tab_id = _id(params, "tab_id")
    body: dict = {}
    if "display_name" in params:
        body["displayName"] = params["display_name"]
    config = _tab_configuration(params)
    if config:
        body["configuration"] = config
    if not body:
        raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
    tab = graph.patch(f"{base}/tabs/{tab_id}", json=body)
    return {"tab": _strip_tab(tab) if tab else None, "updated": True}


def _delete_tab(graph, base: str, params: dict) -> dict:
    tab_id = _id(params, "tab_id")
    graph.delete(f"{base}/tabs/{tab_id}")
    return {"deleted": True, "tab_id": params["tab_id"]}


def _tag_path(params: dict) -> str:
    return f"/teams/{_id(params, 'team_id')}/tags/{_id(params, 'tag_id')}"


def _strip_tag(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "team_id": t.get("teamId"),
        "display_name": t.get("displayName"),
        "description": t.get("description"),
        "member_count": t.get("memberCount"),
        "tag_type": t.get("tagType"),
    }


def _strip_tag_member(m: dict) -> dict:
    return {
        "id": m.get("id"),
        "user_id": m.get("userId"),
        "display_name": m.get("displayName"),
        "tenant_id": m.get("tenantId"),
    }


def _shared_team_path(params: dict) -> str:
    return f"{_channel_path(params)}/sharedWithTeams/{_id(params, 'shared_team_id')}"


def _strip_shared_team(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "display_name": t.get("displayName"),
        "tenant_id": t.get("tenantId"),
        "is_host_team": t.get("isHostTeam"),
    }


def _hosted_contents(page: dict) -> dict:
    return {
        "hosted_contents": [
            {"id": h.get("id"), "content_type": h.get("contentType")}
            for h in page.get("value", [])
        ],
        "next_link": page.get("@odata.nextLink"),
    }


def _bulk_user_ids(params: dict) -> list:
    user_ids = params.get("user_ids") or []
    if not user_ids or len(user_ids) > 200:
        raise ExecutionError(BAD_REQUEST, "user_ids must contain 1 to 200 IDs")
    return list(user_ids)


def _bulk_results(result: dict) -> list:
    return [
        {"user_id": r.get("userId"), "error": r.get("error")}
        for r in (result or {}).get("value", [])
    ]


def _user_path(graph, params: dict) -> str:
    user_id = params.get("user_id") or graph.get("/me", params={"$select": "id"}).get(
        "id"
    )
    if not user_id:
        raise ExecutionError(BAD_REQUEST, "could not resolve user_id")
    return f"/users/{_seg(user_id, 'user_id')}"


def _put(graph, path: str, body: dict) -> dict:
    resp = graph.http.put(
        path, json=body, headers=graph._headers({"Prefer": "return=representation"})
    )
    return resp.json() if resp.content else {}


_READ_ONLY_FIELDS = (
    "id",
    "createdDateTime",
    "lastModifiedDateTime",
    "createdBy",
    "lastModifiedBy",
    "isStagedForDeletion",
)


def _replace(graph, path: str, apply) -> dict:
    current = {
        k: v
        for k, v in graph.get(path).items()
        if not k.startswith("@odata") and k not in _READ_ONLY_FIELDS
    }
    apply(current)
    return _put(graph, path, current) or current


def _copy_fields(params: dict, body: dict, fields: tuple) -> None:
    for src, dst in fields:
        if src in params:
            body[dst] = params[src]


def _require_any(params: dict, names: tuple) -> None:
    if not any(n in params for n in names):
        raise ExecutionError(BAD_REQUEST, "no fields supplied to update")


def _text_body(text: str) -> dict:
    return {"contentType": "text", "content": text}


def _text_of(body: Optional[dict]) -> Optional[str]:
    return (body or {}).get("content")


def _schedule_path(params: dict) -> str:
    return f"/teams/{_id(params, 'team_id')}/schedule"


def _scheduling_group_path(params: dict) -> str:
    group_id = _id(params, "scheduling_group_id")
    return f"{_schedule_path(params)}/schedulingGroups/{group_id}"


def _time_off_reason_path(params: dict) -> str:
    reason_id = _id(params, "time_off_reason_id")
    return f"{_schedule_path(params)}/timeOffReasons/{reason_id}"


def _time_card_path(params: dict) -> str:
    return f"{_schedule_path(params)}/timeCards/{_id(params, 'time_card_id')}"


def _day_note_path(params: dict) -> str:
    return f"{_schedule_path(params)}/dayNotes/{_id(params, 'day_note_id')}"


def _schedule_item_path(params: dict, collection: str) -> str:
    id_param = _SCHEDULE_ITEMS[collection]["id_param"]
    return f"{_schedule_path(params)}/{collection}/{_id(params, id_param)}"


def _schedule_request_path(params: dict, collection: str) -> str:
    return f"{_schedule_path(params)}/{collection}/{_id(params, 'request_id')}"


def _schedule_list(graph, params: dict, path: str, key: str, strip) -> dict:
    page = _page(graph, params, path)
    return {
        key: [strip(x) for x in page.get("value", [])],
        "next_link": page.get("@odata.nextLink"),
    }


_WEEKDAYS = (
    "sunday",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
)
_THEMES = (
    "white",
    "blue",
    "green",
    "purple",
    "pink",
    "yellow",
    "gray",
    "darkBlue",
    "darkGreen",
    "darkPurple",
    "darkPink",
    "darkYellow",
)
_REASON_ICONS = (
    "none",
    "car",
    "calendar",
    "running",
    "plane",
    "firstAid",
    "doctor",
    "notWorking",
    "clock",
    "juryDuty",
    "globe",
    "cup",
    "phone",
    "weather",
    "umbrella",
    "piggyBank",
    "dog",
    "cake",
    "trafficCone",
    "pin",
    "sunny",
)
_REQUEST_STATES = ("pending", "approved", "declined")
_TIME_CARD_STATES = ("clockedIn", "onBreak", "clockedOut")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_DATETIME_RE = re.compile(
    r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2}))?"
)
_SCHEDULE_FLAGS = (
    ("time_clock_enabled", "timeClockEnabled"),
    ("open_shifts_enabled", "openShiftsEnabled"),
    ("swap_shifts_requests_enabled", "swapShiftsRequestsEnabled"),
    ("offer_shift_requests_enabled", "offerShiftRequestsEnabled"),
    ("time_off_requests_enabled", "timeOffRequestsEnabled"),
)
_SCHEDULING_GROUP_FIELDS = (("display_name", "displayName"), ("code", "code"))
_TIME_OFF_REASON_FIELDS = (("display_name", "displayName"), ("code", "code"))
_SHIFT_ITEM_FIELDS = (
    ("start_datetime", "startDateTime"),
    ("end_datetime", "endDateTime"),
    ("display_name", "displayName"),
    ("notes", "notes"),
)


def _shift_activity(a: dict) -> dict:
    if not isinstance(a, dict):
        raise ExecutionError(BAD_REQUEST, "activities entries must be objects")
    out = {
        "displayName": _required(a, "display_name"),
        "startDateTime": _required(a, "start_datetime"),
        "endDateTime": _required(a, "end_datetime"),
        "isPaid": bool(a.get("is_paid", True)),
        "code": a.get("code") or "",
    }
    if a.get("theme"):
        out["theme"] = _one_of(a["theme"], "theme", _THEMES)
    return out


def _shift_item(params: dict, base: dict) -> dict:
    item = dict(base)
    _copy_fields(params, item, _SHIFT_ITEM_FIELDS)
    if params.get("theme"):
        item["theme"] = _one_of(params["theme"], "theme", _THEMES)
    if "activities" in params:
        item["activities"] = [_shift_activity(a) for a in params["activities"] or []]
    return item


def _open_shift_item(params: dict, base: dict) -> dict:
    item = _shift_item(params, base)
    if "open_slot_count" in params:
        item["openSlotCount"] = int(params["open_slot_count"])
    item.setdefault("openSlotCount", 1)
    return item


def _time_off_item(params: dict, base: dict) -> dict:
    item = dict(base)
    _copy_fields(
        params,
        item,
        (
            ("time_off_reason_id", "timeOffReasonId"),
            ("start_datetime", "startDateTime"),
            ("end_datetime", "endDateTime"),
        ),
    )
    if params.get("theme"):
        item["theme"] = _one_of(params["theme"], "theme", _THEMES)
    return item


def _strip_shift_item(i: Optional[dict]) -> Optional[dict]:
    if not i:
        return None
    out = {
        "display_name": i.get("displayName"),
        "start_datetime": i.get("startDateTime"),
        "end_datetime": i.get("endDateTime"),
        "notes": i.get("notes"),
        "theme": i.get("theme"),
        "activities": [
            {
                "code": a.get("code"),
                "display_name": a.get("displayName"),
                "start_datetime": a.get("startDateTime"),
                "end_datetime": a.get("endDateTime"),
                "is_paid": a.get("isPaid"),
                "theme": a.get("theme"),
            }
            for a in i.get("activities") or []
        ],
    }
    if "openSlotCount" in i:
        out["open_slot_count"] = i.get("openSlotCount")
    return out


def _strip_time_off_item(i: Optional[dict]) -> Optional[dict]:
    if not i:
        return None
    return {
        "time_off_reason_id": i.get("timeOffReasonId"),
        "start_datetime": i.get("startDateTime"),
        "end_datetime": i.get("endDateTime"),
        "theme": i.get("theme"),
    }


def _strip_shift(s: dict) -> dict:
    return {
        "id": s.get("id"),
        "user_id": s.get("userId"),
        "scheduling_group_id": s.get("schedulingGroupId"),
        "shared": _strip_shift_item(s.get("sharedShift")),
        "draft": _strip_shift_item(s.get("draftShift")),
        "is_staged_for_deletion": s.get("isStagedForDeletion"),
        "last_modified_at": s.get("lastModifiedDateTime"),
    }


def _strip_open_shift(s: dict) -> dict:
    return {
        "id": s.get("id"),
        "scheduling_group_id": s.get("schedulingGroupId"),
        "shared": _strip_shift_item(s.get("sharedOpenShift")),
        "draft": _strip_shift_item(s.get("draftOpenShift")),
        "is_staged_for_deletion": s.get("isStagedForDeletion"),
        "last_modified_at": s.get("lastModifiedDateTime"),
    }


def _strip_time_off(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "user_id": t.get("userId"),
        "shared": _strip_time_off_item(t.get("sharedTimeOff")),
        "draft": _strip_time_off_item(t.get("draftTimeOff")),
        "is_staged_for_deletion": t.get("isStagedForDeletion"),
        "last_modified_at": t.get("lastModifiedDateTime"),
    }


_SCHEDULE_ITEMS = {
    "shifts": {
        "key": "shifts",
        "one": "shift",
        "id_param": "shift_id",
        "shared": "sharedShift",
        "draft": "draftShift",
        "build": _shift_item,
        "strip": _strip_shift,
        "top_fields": (
            ("user_id", "userId"),
            ("scheduling_group_id", "schedulingGroupId"),
        ),
        "create_required": (
            "user_id",
            "scheduling_group_id",
            "start_datetime",
            "end_datetime",
        ),
        "updatable": (
            "user_id",
            "scheduling_group_id",
            "start_datetime",
            "end_datetime",
            "display_name",
            "notes",
            "theme",
            "activities",
        ),
    },
    "openShifts": {
        "key": "open_shifts",
        "one": "open_shift",
        "id_param": "open_shift_id",
        "shared": "sharedOpenShift",
        "draft": "draftOpenShift",
        "build": _open_shift_item,
        "strip": _strip_open_shift,
        "top_fields": (("scheduling_group_id", "schedulingGroupId"),),
        "create_required": ("scheduling_group_id", "start_datetime", "end_datetime"),
        "updatable": (
            "scheduling_group_id",
            "start_datetime",
            "end_datetime",
            "display_name",
            "notes",
            "theme",
            "activities",
            "open_slot_count",
        ),
    },
    "timesOff": {
        "key": "times_off",
        "one": "time_off",
        "id_param": "time_off_id",
        "shared": "sharedTimeOff",
        "draft": "draftTimeOff",
        "build": _time_off_item,
        "strip": _strip_time_off,
        "top_fields": (("user_id", "userId"),),
        "create_required": (
            "user_id",
            "time_off_reason_id",
            "start_datetime",
            "end_datetime",
        ),
        "updatable": (
            "user_id",
            "time_off_reason_id",
            "start_datetime",
            "end_datetime",
            "theme",
        ),
    },
}

_REQUEST_CREATE_FIELDS = {
    "timeOffRequests": (
        ("time_off_reason_id", "timeOffReasonId", True),
        ("start_datetime", "startDateTime", True),
        ("end_datetime", "endDateTime", True),
        ("sender_message", "senderMessage", False),
    ),
    "swapShiftsChangeRequests": (
        ("sender_shift_id", "senderShiftId", True),
        ("recipient_user_id", "recipientUserId", True),
        ("recipient_shift_id", "recipientShiftId", True),
        ("sender_message", "senderMessage", False),
    ),
    "offerShiftRequests": (
        ("sender_shift_id", "senderShiftId", True),
        ("recipient_user_id", "recipientUserId", True),
        ("sender_message", "senderMessage", False),
    ),
    "openShiftChangeRequests": (
        ("open_shift_id", "openShiftId", True),
        ("sender_message", "senderMessage", False),
    ),
}

_CHANGE_REQUEST_FIELDS = (
    ("state", "state"),
    ("assignedTo", "assigned_to"),
    ("senderUserId", "sender_user_id"),
    ("senderMessage", "sender_message"),
    ("senderDateTime", "sender_datetime"),
    ("managerUserId", "manager_user_id"),
    ("managerActionMessage", "manager_action_message"),
    ("managerActionDateTime", "manager_action_datetime"),
    ("recipientUserId", "recipient_user_id"),
    ("recipientActionMessage", "recipient_action_message"),
    ("recipientActionDateTime", "recipient_action_datetime"),
    ("senderShiftId", "sender_shift_id"),
    ("recipientShiftId", "recipient_shift_id"),
    ("openShiftId", "open_shift_id"),
    ("timeOffReasonId", "time_off_reason_id"),
    ("startDateTime", "start_datetime"),
    ("endDateTime", "end_datetime"),
)


def _strip_change_request(r: dict) -> dict:
    out = {"id": r.get("id")}
    out.update({dst: r.get(src) for src, dst in _CHANGE_REQUEST_FIELDS if src in r})
    return out


def _strip_schedule(s: dict) -> dict:
    return {
        "id": s.get("id"),
        "enabled": s.get("enabled"),
        "time_zone": s.get("timeZone"),
        "provision_status": s.get("provisionStatus"),
        "provision_status_code": s.get("provisionStatusCode"),
        "start_day_of_week": s.get("startDayOfWeek"),
        **{src: s.get(dst) for src, dst in _SCHEDULE_FLAGS},
        "workforce_integration_ids": s.get("workforceIntegrationIds") or [],
    }


def _strip_scheduling_group(g: dict) -> dict:
    return {
        "id": g.get("id"),
        "display_name": g.get("displayName"),
        "code": g.get("code"),
        "is_active": g.get("isActive"),
        "user_ids": g.get("userIds") or [],
    }


def _strip_time_off_reason(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "display_name": r.get("displayName"),
        "icon_type": r.get("iconType"),
        "code": r.get("code"),
        "is_active": r.get("isActive"),
    }


def _clock_event(when: str, params: dict) -> dict:
    event: dict = {"dateTime": when}
    if "at_approved_location" in params:
        event["isAtApprovedLocation"] = bool(params["at_approved_location"])
    return event


def _clock_action_body(params: dict) -> dict:
    body: dict = {}
    if "at_approved_location" in params:
        body["isAtApprovedLocation"] = bool(params["at_approved_location"])
    if params.get("notes"):
        body["notes"] = _text_body(params["notes"])
    return body


def _strip_clock_event(e: Optional[dict]) -> Optional[dict]:
    if not e:
        return None
    return {
        "datetime": e.get("dateTime"),
        "at_approved_location": e.get("isAtApprovedLocation"),
        "notes": _text_of(e.get("notes")),
    }


def _strip_time_card(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "user_id": t.get("userId"),
        "state": t.get("state"),
        "confirmed_by": t.get("confirmedBy"),
        "clock_in": _strip_clock_event(t.get("clockInEvent")),
        "clock_out": _strip_clock_event(t.get("clockOutEvent")),
        "breaks": [
            {
                "id": b.get("breakId"),
                "start": _strip_clock_event(b.get("start")),
                "end": _strip_clock_event(b.get("end")),
                "notes": _text_of(b.get("notes")),
            }
            for b in t.get("breaks") or []
        ],
        "notes": _text_of(t.get("notes")),
    }


def _strip_day_note(n: dict) -> dict:
    return {
        "id": n.get("id"),
        "date": n.get("dayNoteDate"),
        "shared_note": _text_of(n.get("sharedDayNote")),
        "draft_note": _text_of(n.get("draftDayNote")),
    }


def _availability_window(w: dict) -> dict:
    if not isinstance(w, dict):
        raise ExecutionError(BAD_REQUEST, "availability entries must be objects")
    days = _required(w, "days_of_week")
    for day in days:
        _one_of(day, "days_of_week", _WEEKDAYS)
    return {
        "recurrence": {
            "pattern": {"type": "weekly", "daysOfWeek": list(days), "interval": 1},
            "range": {"type": "noEnd"},
        },
        "timeSlots": [
            {
                "startTime": _required(w, "start_time"),
                "endTime": _required(w, "end_time"),
            }
        ],
        "timeZone": w.get("time_zone") or "UTC",
    }


def _strip_shift_preferences(p: dict) -> dict:
    return {
        "availability": [
            {
                "days_of_week": ((a.get("recurrence") or {}).get("pattern") or {}).get(
                    "daysOfWeek"
                )
                or [],
                "time_slots": [
                    {"start_time": s.get("startTime"), "end_time": s.get("endTime")}
                    for s in a.get("timeSlots") or []
                ],
                "time_zone": a.get("timeZone"),
            }
            for a in p.get("availability") or []
        ]
    }


def _flag_list(values: Any, name: str, allowed: tuple) -> str:
    items = list(values or [])
    for v in items:
        _one_of(v, name, allowed)
    return ",".join(items) if items else "none"


_WFI_ENTITIES = (
    "shift",
    "swapRequest",
    "userShiftPreferences",
    "openShift",
    "openShiftRequest",
    "offerShiftRequest",
    "timeCard",
    "timeOffReason",
    "timeOff",
    "timeOffRequest",
)
_WFI_ELIGIBILITY = ("swapRequest", "offerShiftRequest", "timeOffReason")
_WFI_HEADERS = {"Prefer": "include-unknown-enum-members"}


def _workforce_body(params: dict) -> dict:
    body: dict = {}
    _copy_fields(params, body, (("display_name", "displayName"), ("url", "url")))
    if "api_version" in params:
        body["apiVersion"] = int(params["api_version"])
    if "is_active" in params:
        body["isActive"] = bool(params["is_active"])
    if "supported_entities" in params:
        body["supportedEntities"] = _flag_list(
            params["supported_entities"], "supported_entities", _WFI_ENTITIES
        )
    if "eligibility_filtering_entities" in params:
        body["eligibilityFilteringEnabledEntities"] = _flag_list(
            params["eligibility_filtering_entities"],
            "eligibility_filtering_entities",
            _WFI_ELIGIBILITY,
        )
    if params.get("shared_secret"):
        body["encryption"] = {
            "protocol": "sharedSecret",
            "secret": params["shared_secret"],
        }
    return body


def _split_flags(value: Optional[str]) -> list:
    return [v.strip() for v in (value or "").split(",") if v.strip() and v != "none"]


def _strip_workforce_integration(w: dict) -> dict:
    # encryption.secret: shared signing secret for Shifts callbacks, never returned.
    encryption = w.get("encryption") or {}
    return {
        "id": w.get("id"),
        "display_name": w.get("displayName"),
        "url": w.get("url"),
        "api_version": w.get("apiVersion"),
        "is_active": w.get("isActive"),
        "supported_entities": _split_flags(w.get("supportedEntities")),
        "eligibility_filtering_entities": _split_flags(
            w.get("eligibilityFilteringEnabledEntities")
        ),
        "encryption_protocol": encryption.get("protocol"),
    }


_EVENT_BASES = {
    "webinar": "/solutions/virtualEvents/webinars",
    "townhall": "/solutions/virtualEvents/townhalls",
}
_EVENT_ROLES = ("organizer", "coOrganizer")
_EVENT_AUDIENCES = ("everyone", "organization")
_PREDEFINED_LABELS = (
    "street",
    "city",
    "state",
    "postalCode",
    "countryOrRegion",
    "industry",
    "jobTitle",
    "organization",
)
_ANSWER_INPUT_TYPES = (
    "text",
    "multilineText",
    "singleChoice",
    "multiChoice",
    "boolean",
)


def _event_path(params: dict, kind: str) -> str:
    return f"{_EVENT_BASES[kind]}/{_id(params, f'{kind}_id')}"


def _event_session_path(params: dict, kind: str) -> str:
    return f"{_event_path(params, kind)}/sessions/{_id(params, 'session_id')}"


def _presenter_path(params: dict, kind: str) -> str:
    return f"{_event_path(params, kind)}/presenters/{_id(params, 'presenter_id')}"


def _registration_path(params: dict, kind: str) -> str:
    registration_id = _id(params, "registration_id")
    return f"{_event_path(params, kind)}/registrations/{registration_id}"


def _event_people(people: Any, name: str) -> list:
    if not isinstance(people, list):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a list")
    out = []
    for p in people:
        if not isinstance(p, dict):
            raise ExecutionError(BAD_REQUEST, f"{name} entries must be objects")
        out.append(
            {
                "@odata.type": "#microsoft.graph.communicationsUserIdentity",
                "id": _required(p, "user_id"),
                "tenantId": _required(p, "tenant_id"),
            }
        )
    return out


def _event_body(params: dict, kind: str) -> dict:
    body: dict = {}
    if "display_name" in params:
        body["displayName"] = params["display_name"]
    if "description" in params:
        body["description"] = _text_body(params["description"])
    zone = params.get("time_zone") or "UTC"
    for src, dst in (
        ("start_datetime", "startDateTime"),
        ("end_datetime", "endDateTime"),
    ):
        if params.get(src):
            body[dst] = {"dateTime": params[src], "timeZone": zone}
    if params.get("audience"):
        body["audience"] = _one_of(params["audience"], "audience", _EVENT_AUDIENCES)
    if "co_organizers" in params:
        body["coOrganizers"] = _event_people(params["co_organizers"], "co_organizers")
    if "attendee_email_notifications" in params:
        body["settings"] = {
            "isAttendeeEmailNotificationEnabled": bool(
                params["attendee_email_notifications"]
            )
        }
    if kind == "webinar" and "is_registration_required" in params:
        body["isRegistrationRequired"] = bool(params["is_registration_required"])
    if kind == "townhall":
        if "is_invite_only" in params:
            body["isInviteOnly"] = bool(params["is_invite_only"])
        if "invited_attendees" in params:
            body["invitedAttendees"] = _event_people(
                params["invited_attendees"], "invited_attendees"
            )
    return body


def _event_time(t: Optional[dict]) -> Optional[dict]:
    if not t:
        return None
    return {"datetime": t.get("dateTime"), "time_zone": t.get("timeZone")}


def _strip_identity(i: Optional[dict]) -> dict:
    i = i or {}
    return {
        "id": i.get("id"),
        "display_name": i.get("displayName"),
        "tenant_id": i.get("tenantId"),
    }


def _strip_event(e: dict) -> dict:
    created = (e.get("createdBy") or {}).get("user") or {}
    out = {
        "id": e.get("id"),
        "display_name": e.get("displayName"),
        "description": _text_of(e.get("description")),
        "status": e.get("status"),
        "start": _event_time(e.get("startDateTime")),
        "end": _event_time(e.get("endDateTime")),
        "audience": e.get("audience"),
        "is_registration_required": e.get("isRegistrationRequired"),
        "attendee_email_notifications": (e.get("settings") or {}).get(
            "isAttendeeEmailNotificationEnabled"
        ),
        "created_by": _strip_identity(created) if created else None,
        "co_organizers": [_strip_identity(c) for c in e.get("coOrganizers") or []],
        "external_event_ids": [
            x.get("externalEventId") for x in e.get("externalEventInformation") or []
        ],
    }
    if "isInviteOnly" in e:
        out["is_invite_only"] = e.get("isInviteOnly")
        out["invited_attendees"] = [
            _strip_identity(a) for a in e.get("invitedAttendees") or []
        ]
    return out


def _strip_event_session(s: dict) -> dict:
    return {
        "id": s.get("id"),
        "subject": s.get("subject"),
        "start": _event_time(s.get("startDateTime")),
        "end": _event_time(s.get("endDateTime")),
        "join_web_url": s.get("joinWebUrl"),
        "video_on_demand_web_url": s.get("videoOnDemandWebUrl"),
        "capacity": s.get("capacity"),
        "allow_recording": s.get("allowRecording"),
        "allow_transcription": s.get("allowTranscription"),
    }


_PRESENTER_DETAIL_FIELDS = (
    ("company", "company"),
    ("job_title", "jobTitle"),
    ("linkedin_url", "linkedInProfileWebUrl"),
    ("website_url", "personalSiteWebUrl"),
    ("twitter_url", "twitterProfileWebUrl"),
)


def _presenter_identity(params: dict) -> dict:
    if params.get("user_id"):
        return {
            "@odata.type": "#microsoft.graph.communicationsUserIdentity",
            "id": params["user_id"],
            "tenantId": _required(params, "tenant_id"),
        }
    return {
        "@odata.type": "#microsoft.graph.communicationsGuestIdentity",
        "displayName": _required(params, "guest_display_name"),
        "email": _required(params, "guest_email"),
    }


def _presenter_details(details: Any) -> dict:
    if not isinstance(details, dict):
        raise ExecutionError(BAD_REQUEST, "details must be an object")
    out: dict = {}
    _copy_fields(details, out, _PRESENTER_DETAIL_FIELDS)
    if "bio" in details:
        out["bio"] = _text_body(details["bio"])
    return out


def _strip_presenter(p: dict) -> dict:
    identity = p.get("identity") or {}
    details = p.get("presenterDetails")
    return {
        "id": p.get("id"),
        "email": p.get("email") or identity.get("email"),
        "identity": {
            **_strip_identity(identity),
            "is_guest": "Guest" in (identity.get("@odata.type") or ""),
        },
        "details": (
            {
                "bio": _text_of(details.get("bio")),
                **{src: details.get(dst) for src, dst in _PRESENTER_DETAIL_FIELDS},
            }
            if details
            else None
        ),
    }


def _strip_question(q: dict) -> dict:
    kind = "predefined" if "Predefined" in (q.get("@odata.type") or "") else "custom"
    return {
        "id": q.get("id"),
        "type": kind,
        "display_name": q.get("displayName"),
        "is_required": q.get("isRequired"),
        "label": q.get("label"),
        "answer_input_type": q.get("answerInputType"),
        "answer_choices": q.get("answerChoices") or [],
    }


def _registration_answer(a: Any) -> dict:
    if not isinstance(a, dict):
        raise ExecutionError(BAD_REQUEST, "answers entries must be objects")
    out: dict = {"questionId": _required(a, "question_id")}
    if "value" in a:
        out["value"] = a["value"]
    if "multi_choice_values" in a:
        out["multiChoiceValues"] = list(a["multi_choice_values"] or [])
    if "boolean_value" in a:
        out["booleanValue"] = bool(a["boolean_value"])
    return out


def _strip_registration(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "user_id": r.get("userId"),
        "first_name": r.get("firstName"),
        "last_name": r.get("lastName"),
        "email": r.get("email"),
        "status": r.get("status"),
        "registered_at": r.get("registrationDateTime"),
        "canceled_at": r.get("cancelationDateTime"),
        "preferred_timezone": r.get("preferredTimezone"),
        "preferred_language": r.get("preferredLanguage"),
        "answers": [
            {
                "question_id": a.get("questionId"),
                "display_name": a.get("displayName"),
                "value": a.get("value"),
                "multi_choice_values": a.get("multiChoiceValues") or [],
                "boolean_value": a.get("booleanValue"),
            }
            for a in r.get("registrationQuestionAnswers") or []
        ],
    }


_WORK_LOCATIONS = ("office", "remote", "timeOff")


def _permission_grants(graph, params: dict, path: str) -> dict:
    page = _page(graph, params, path)
    return {
        "grants": [
            {
                "id": g.get("id"),
                "client_app_id": g.get("clientAppId"),
                "client_id": g.get("clientId"),
                "resource_app_id": g.get("resourceAppId"),
                "permission": g.get("permission"),
                "permission_type": g.get("permissionType"),
            }
            for g in page.get("value", [])
        ],
        "next_link": page.get("@odata.nextLink"),
    }


def _mentions(params: dict) -> Optional[list]:
    mentions = params.get("mentions")
    if not mentions:
        return None
    if params.get("body_type") != "html":
        raise ExecutionError(BAD_REQUEST, "mentions need body_type html")
    out = []
    for i, m in enumerate(mentions):
        if not isinstance(m, dict):
            raise ExecutionError(BAD_REQUEST, "mentions entries must be objects")
        text = _required(m, "text")
        out.append(
            {
                "id": i,
                "mentionText": text,
                "mentioned": {
                    "user": {
                        "id": _required(m, "user_id"),
                        "displayName": text,
                        "userIdentityType": "aadUser",
                    }
                },
            }
        )
    return out


def _add_message_extras(payload: dict, params: dict) -> None:
    mentions = _mentions(params)
    if mentions:
        payload["mentions"] = mentions
    card = params.get("adaptive_card")
    if not card:
        return
    if not isinstance(card, dict):
        raise ExecutionError(BAD_REQUEST, "adaptive_card must be an object")
    if payload["body"]["contentType"] != "html":
        raise ExecutionError(BAD_REQUEST, "adaptive_card needs body_type html")
    attachment_id = uuid.uuid4().hex
    payload["body"]["content"] += f'<attachment id="{attachment_id}"></attachment>'
    payload["attachments"] = [
        {
            "id": attachment_id,
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": json.dumps(card),
        }
    ]
