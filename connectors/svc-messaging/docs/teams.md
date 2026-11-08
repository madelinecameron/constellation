# Microsoft Teams Connector Spec

**Provider ID:** `teams`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowMicrosoftOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Read and post in the user's Teams channels and chats, plus manage Teams online meetings. Uses Microsoft Graph delegated permissions; the same Azure app registration as Outlook / OneDrive / Outlook Calendar.

## Provider config

```go
"teams": {
    ID:              "teams",
    DisplayName:     "Microsoft Teams",
    Description:     "Post messages and manage Teams meetings",
    Category:        CategoryCommunication,
    AuthFlow:        FlowMicrosoftOAuth,
    ClientIDEnv:     "MS_CLIENT_ID",
    ClientSecretEnv: "MS_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

Redirect URI: `{host}/v1/integrations/teams/connect/callback`.

1. Register an application in Microsoft Entra (Azure AD) at https://portal.azure.com.
2. Add the redirect URI under **Authentication → Web platform**.
3. Under **API permissions**, grant the delegated Microsoft Graph permissions matching the chosen scope options below; some (e.g. `OnlineMeetingArtifact.Read.All`) require tenant admin consent.
4. Set `MS_CLIENT_ID`, `MS_CLIENT_SECRET`, and optionally `MS_TENANT` (`common` by default) on the host.

The adapter requests `offline_access` for refresh tokens automatically.

## Capabilities

Microsoft Graph v1.0 — `https://graph.microsoft.com/v1.0`.

| Capability | HTTP | Required scopes |
|---|---|---|
| `teams.list_teams` | `GET /me/joinedTeams` | `Team.ReadBasic.All`, `offline_access` |
| `teams.list_channels` | `GET /teams/{team_id}/channels` | `Team.ReadBasic.All`, `offline_access` |
| `teams.list_channel_messages` | `GET /teams/{team_id}/channels/{channel_id}/messages` | `ChannelMessage.Read.All`, `offline_access` |
| `teams.send_channel_message` | `POST /teams/{team_id}/channels/{channel_id}/messages` | `ChannelMessage.Send`, `offline_access` |
| `teams.list_chats` | `GET /me/chats` | `Chat.Read`, `offline_access` |
| `teams.list_chat_messages` | `GET /me/chats/{chat_id}/messages` | `Chat.Read`, `offline_access` |
| `teams.send_chat_message` | `POST /me/chats/{chat_id}/messages` | `Chat.ReadWrite`, `offline_access` |
| `teams.create_chat` | `POST /chats` | `Chat.ReadWrite`, `offline_access` |
| `teams.create_meeting` | `POST /me/onlineMeetings` | `OnlineMeetings.ReadWrite`, `offline_access` |
| `teams.get_meeting` | `GET /me/onlineMeetings/{id}` | `OnlineMeetings.Read`, `offline_access` |
| `teams.update_meeting` | `PATCH /me/onlineMeetings/{id}` | `OnlineMeetings.ReadWrite`, `offline_access` |
| `teams.delete_meeting` (Destructive: yes — requires `confirm: true`) | `DELETE /me/onlineMeetings/{id}` | `OnlineMeetings.ReadWrite`, `offline_access` |
| `teams.list_attendance_reports` | `GET /me/onlineMeetings/{id}/attendanceReports` | `OnlineMeetings.Read`, `OnlineMeetingArtifact.Read.All`, `offline_access` |
| `teams.get_attendance_report` | `GET /me/onlineMeetings/{id}/attendanceReports/{rid}?$expand=attendanceRecords` | same as above |
| `teams.list_team_members` | `GET /teams/{team_id}/members` | `TeamMember.Read.All`, `offline_access` |
| `teams.list_chat_members` | `GET /chats/{chat_id}/members` | `ChatMember.Read`, `offline_access` |
| `teams.get_me` | `GET /me` | `User.Read`, `offline_access` |
| `teams.get_my_presence` | `GET /me/presence` | `Presence.Read`, `offline_access` |
| `teams.get_user_presence` | `GET /users/{user_id}/presence` | `Presence.Read.All`, `offline_access` |
| `teams.get_presences` | `POST /communications/getPresencesByUserId` | `Presence.Read.All`, `offline_access` |
| `teams.set_preferred_presence` (Destructive) | `POST /me/presence/setUserPreferredPresence` | `Presence.ReadWrite`, `offline_access` |
| `teams.clear_preferred_presence` (Destructive) | `POST /me/presence/clearUserPreferredPresence` | `Presence.ReadWrite`, `offline_access` |
| `teams.set_status_message` (Destructive) | `POST /me/presence/setStatusMessage` | `Presence.ReadWrite`, `offline_access` |
| `teams.get_team` | `GET /teams/{team_id}` | `Team.ReadBasic.All`, `offline_access` |
| `teams.list_all_teams` | `GET /teams` | `Team.ReadBasic.All`, `offline_access` |
| `teams.list_associated_teams` | `GET /me/teamwork/associatedTeams` | `Team.ReadBasic.All`, `offline_access` |
| `teams.create_team` (Destructive) | `POST /teams` (202) | `Team.Create`, `offline_access` |
| `teams.clone_team` (Destructive) | `POST /teams/{team_id}/clone` (202) | `Team.Create`, `offline_access` |
| `teams.update_team` (Destructive) | `PATCH /teams/{team_id}` | `TeamSettings.ReadWrite.All`, `offline_access` |
| `teams.archive_team` (Destructive) | `POST /teams/{team_id}/archive` (202) | `TeamSettings.ReadWrite.All`, `offline_access` |
| `teams.unarchive_team` (Destructive) | `POST /teams/{team_id}/unarchive` (202) | `TeamSettings.ReadWrite.All`, `offline_access` |
| `teams.get_team_operation` | `GET /teams/{team_id}/operations/{operation_id}` | `Team.ReadBasic.All`, `offline_access` |
| `teams.get_team_member` | `GET /teams/{team_id}/members/{membership_id}` | `TeamMember.Read.All`, `offline_access` |
| `teams.add_team_member` (Destructive) | `POST /teams/{team_id}/members` | `TeamMember.ReadWrite.All`, `offline_access` |
| `teams.update_team_member` (Destructive) | `PATCH /teams/{team_id}/members/{membership_id}` | `TeamMember.ReadWrite.All`, `offline_access` |
| `teams.remove_team_member` (Destructive) | `DELETE /teams/{team_id}/members/{membership_id}` | `TeamMember.ReadWrite.All`, `offline_access` |
| `teams.get_channel` | `GET /teams/{team_id}/channels/{channel_id}` | `Channel.ReadBasic.All`, `offline_access` |
| `teams.get_primary_channel` | `GET /teams/{team_id}/primaryChannel` | `Channel.ReadBasic.All`, `offline_access` |
| `teams.list_all_channels` | `GET /teams/{team_id}/allChannels` | `Channel.ReadBasic.All`, `offline_access` |
| `teams.list_incoming_channels` | `GET /teams/{team_id}/incomingChannels` | `Channel.ReadBasic.All`, `offline_access` |
| `teams.create_channel` (Destructive) | `POST /teams/{team_id}/channels` | `Channel.Create`, `offline_access` |
| `teams.update_channel` (Destructive) | `PATCH /teams/{team_id}/channels/{channel_id}` | `ChannelSettings.ReadWrite.All`, `offline_access` |
| `teams.archive_channel` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/archive (202)` | `ChannelSettings.ReadWrite.All`, `offline_access` |
| `teams.unarchive_channel` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/unarchive (202)` | `ChannelSettings.ReadWrite.All`, `offline_access` |
| `teams.delete_channel` (Destructive) | `DELETE /teams/{team_id}/channels/{channel_id}` | `Channel.Delete.All`, `offline_access` |
| `teams.get_channel_files_folder` | `GET /teams/{team_id}/channels/{channel_id}/filesFolder` | `Files.Read.All`, `offline_access` |
| `teams.list_channel_members` | `GET /teams/{team_id}/channels/{channel_id}/members` | `ChannelMember.Read.All`, `offline_access` |
| `teams.get_channel_member` | `GET /teams/{team_id}/channels/{channel_id}/members/{membership_id}` | `ChannelMember.Read.All`, `offline_access` |
| `teams.add_channel_member` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/members` | `ChannelMember.ReadWrite.All`, `offline_access` |
| `teams.update_channel_member` (Destructive) | `PATCH /teams/{team_id}/channels/{channel_id}/members/{membership_id}` | `ChannelMember.ReadWrite.All`, `offline_access` |
| `teams.remove_channel_member` (Destructive) | `DELETE /teams/{team_id}/channels/{channel_id}/members/{membership_id}` | `ChannelMember.ReadWrite.All`, `offline_access` |
| `teams.get_channel_message` | `GET /teams/{team_id}/channels/{channel_id}/messages/{message_id}` | `ChannelMessage.Read.All`, `offline_access` |
| `teams.list_message_replies` | `GET /teams/{team_id}/channels/{channel_id}/messages/{message_id}/replies` | `ChannelMessage.Read.All`, `offline_access` |
| `teams.get_message_reply` | `GET /teams/{team_id}/channels/{channel_id}/messages/{message_id}/replies/{reply_id}` | `ChannelMessage.Read.All`, `offline_access` |
| `teams.list_channel_messages_delta` | `GET /teams/{team_id}/channels/{channel_id}/messages/delta` | `ChannelMessage.Read.All`, `offline_access` |
| `teams.reply_to_channel_message` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/messages/{message_id}/replies` | `ChannelMessage.Send`, `offline_access` |
| `teams.set_channel_message_reaction` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/messages/{message_id}[/replies/{reply_id}]/setReaction` | `ChannelMessage.Send`, `offline_access` |
| `teams.unset_channel_message_reaction` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/messages/{message_id}[/replies/{reply_id}]/unsetReaction` | `ChannelMessage.Send`, `offline_access` |
| `teams.update_channel_message` (Destructive) | `PATCH /teams/{team_id}/channels/{channel_id}/messages/{message_id}[/replies/{reply_id}]` | `ChannelMessage.ReadWrite`, `offline_access` |
| `teams.soft_delete_channel_message` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/messages/{message_id}[/replies/{reply_id}]/softDelete` | `ChannelMessage.ReadWrite`, `offline_access` |
| `teams.undo_soft_delete_channel_message` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/messages/{message_id}[/replies/{reply_id}]/undoSoftDelete` | `ChannelMessage.ReadWrite`, `offline_access` |
| `teams.get_chat` | `GET /chats/{chat_id}` | `Chat.Read`, `offline_access` |
| `teams.get_chat_message` | `GET /chats/{chat_id}/messages/{message_id}` | `Chat.Read`, `offline_access` |
| `teams.list_pinned_messages` | `GET /chats/{chat_id}/pinnedMessages?$expand=message` | `Chat.Read`, `offline_access` |
| `teams.update_chat` (Destructive) | `PATCH /chats/{chat_id}` | `Chat.ReadWrite`, `offline_access` |
| `teams.update_chat_message` (Destructive) | `PATCH /chats/{chat_id}/messages/{message_id}` | `Chat.ReadWrite`, `offline_access` |
| `teams.soft_delete_chat_message` (Destructive) | `POST /me/chats/{chat_id}/messages/{message_id}/softDelete` | `Chat.ReadWrite`, `offline_access` |
| `teams.undo_soft_delete_chat_message` (Destructive) | `POST /me/chats/{chat_id}/messages/{message_id}/undoSoftDelete` | `Chat.ReadWrite`, `offline_access` |
| `teams.set_chat_message_reaction` (Destructive) | `POST /chats/{chat_id}/messages/{message_id}/setReaction` | `Chat.ReadWrite`, `offline_access` |
| `teams.unset_chat_message_reaction` (Destructive) | `POST /chats/{chat_id}/messages/{message_id}/unsetReaction` | `Chat.ReadWrite`, `offline_access` |
| `teams.pin_chat_message` (Destructive) | `POST /chats/{chat_id}/pinnedMessages` | `Chat.ReadWrite`, `offline_access` |
| `teams.unpin_chat_message` (Destructive) | `DELETE /chats/{chat_id}/pinnedMessages/{pinned_message_id}` | `Chat.ReadWrite`, `offline_access` |
| `teams.hide_chat` (Destructive) | `POST /chats/{chat_id}/hideForUser` | `Chat.ReadWrite`, `User.Read`, `offline_access` |
| `teams.unhide_chat` (Destructive) | `POST /chats/{chat_id}/unhideForUser` | `Chat.ReadWrite`, `User.Read`, `offline_access` |
| `teams.mark_chat_read` (Destructive) | `POST /chats/{chat_id}/markChatReadForUser` | `Chat.ReadWrite`, `User.Read`, `offline_access` |
| `teams.mark_chat_unread` (Destructive) | `POST /chats/{chat_id}/markChatUnreadForUser` | `Chat.ReadWrite`, `User.Read`, `offline_access` |
| `teams.get_chat_member` | `GET /chats/{chat_id}/members/{membership_id}` | `ChatMember.Read`, `offline_access` |
| `teams.add_chat_member` (Destructive) | `POST /chats/{chat_id}/members` | `ChatMember.ReadWrite`, `offline_access` |
| `teams.remove_chat_member` (Destructive) | `DELETE /chats/{chat_id}/members/{membership_id}` | `ChatMember.ReadWrite`, `offline_access` |
| `teams.find_meeting_by_join_url` | `GET /me/onlineMeetings?$filter=JoinWebUrl eq '{join_url}'` | `OnlineMeetings.Read`, `offline_access` |
| `teams.create_or_get_meeting` (Destructive) | `POST /me/onlineMeetings/createOrGet` | `OnlineMeetings.ReadWrite`, `offline_access` |
| `teams.list_attendance_records` | `GET /me/onlineMeetings/{meeting_id}/attendanceReports/{report_id}/attendanceRecords` | `OnlineMeetingArtifact.Read.All`, `offline_access` |
| `teams.list_transcripts` | `GET /me/onlineMeetings/{meeting_id}/transcripts` | `OnlineMeetingTranscript.Read.All`, `offline_access` |
| `teams.get_transcript` | `GET /me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}` | `OnlineMeetingTranscript.Read.All`, `offline_access` |
| `teams.get_transcript_content` | `GET /me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}/content?$format=text/vtt` | `OnlineMeetingTranscript.Read.All`, `offline_access` |
| `teams.list_recordings` | `GET /me/onlineMeetings/{meeting_id}/recordings` | `OnlineMeetingRecording.Read.All`, `offline_access` |
| `teams.get_recording` | `GET /me/onlineMeetings/{meeting_id}/recordings/{recording_id}` | `OnlineMeetingRecording.Read.All`, `offline_access` |
| `teams.send_activity_notification` (Destructive) | `POST /users/{user_id}/teamwork/sendActivityNotification` | `TeamsActivity.Send`, `offline_access` |
| `teams.send_team_activity_notification` (Destructive) | `POST /teams/{team_id}/sendActivityNotification` | `TeamsActivity.Send`, `offline_access` |
| `teams.send_chat_activity_notification` (Destructive) | `POST /chats/{chat_id}/sendActivityNotification` | `TeamsActivity.Send`, `offline_access` |

| `teams.list_catalog_apps` | `GET /appCatalogs/teamsApps?$expand=appDefinitions` | `AppCatalog.Read.All`, `offline_access` |
| `teams.get_catalog_app` | `GET /appCatalogs/teamsApps/{app_id}?$expand=appDefinitions` | `AppCatalog.Read.All`, `offline_access` |
| `teams.delete_catalog_app` (Destructive) | `DELETE /appCatalogs/teamsApps/{app_id}` | `AppCatalog.ReadWrite.All`, `offline_access` |
| `teams.list_team_apps` | `GET /teams/{team_id}/installedApps` | `TeamsAppInstallation.ReadForTeam`, `offline_access` |
| `teams.get_team_app` | `GET /teams/{team_id}/installedApps/{installation_id}` | `TeamsAppInstallation.ReadForTeam`, `offline_access` |
| `teams.install_team_app` (Destructive) | `POST /teams/{team_id}/installedApps` | `TeamsAppInstallation.ReadWriteForTeam`, `offline_access` |
| `teams.upgrade_team_app` (Destructive) | `POST /teams/{team_id}/installedApps/{installation_id}/upgrade` | `TeamsAppInstallation.ReadWriteForTeam`, `offline_access` |
| `teams.uninstall_team_app` (Destructive) | `DELETE /teams/{team_id}/installedApps/{installation_id}` | `TeamsAppInstallation.ReadWriteForTeam`, `offline_access` |
| `teams.list_chat_apps` | `GET /chats/{chat_id}/installedApps` | `TeamsAppInstallation.ReadForChat`, `offline_access` |
| `teams.get_chat_app` | `GET /chats/{chat_id}/installedApps/{installation_id}` | `TeamsAppInstallation.ReadForChat`, `offline_access` |
| `teams.install_chat_app` (Destructive) | `POST /chats/{chat_id}/installedApps` | `TeamsAppInstallation.ReadWriteForChat`, `offline_access` |
| `teams.upgrade_chat_app` (Destructive) | `POST /chats/{chat_id}/installedApps/{installation_id}/upgrade` | `TeamsAppInstallation.ReadWriteForChat`, `offline_access` |
| `teams.uninstall_chat_app` (Destructive) | `DELETE /chats/{chat_id}/installedApps/{installation_id}` | `TeamsAppInstallation.ReadWriteForChat`, `offline_access` |
| `teams.list_user_apps` | `GET /users/{user_id}/teamwork/installedApps` | `TeamsAppInstallation.ReadForUser`, `User.Read`, `offline_access` |
| `teams.get_user_app` | `GET /users/{user_id}/teamwork/installedApps/{installation_id}` | `TeamsAppInstallation.ReadForUser`, `User.Read`, `offline_access` |
| `teams.get_user_app_chat` | `GET /users/{user_id}/teamwork/installedApps/{installation_id}/chat` | `TeamsAppInstallation.ReadForUser`, `User.Read`, `offline_access` |
| `teams.install_user_app` (Destructive) | `POST /users/{user_id}/teamwork/installedApps` | `TeamsAppInstallation.ReadWriteForUser`, `User.Read`, `offline_access` |
| `teams.upgrade_user_app` (Destructive) | `POST /users/{user_id}/teamwork/installedApps/{installation_id}/upgrade` | `TeamsAppInstallation.ReadWriteForUser`, `User.Read`, `offline_access` |
| `teams.uninstall_user_app` (Destructive) | `DELETE /users/{user_id}/teamwork/installedApps/{installation_id}` | `TeamsAppInstallation.ReadWriteForUser`, `User.Read`, `offline_access` |
| `teams.get_app_settings` | `GET /teamwork/teamsAppSettings` | `TeamworkAppSettings.Read.All`, `offline_access` |
| `teams.update_app_settings` (Destructive) | `PATCH /teamwork/teamsAppSettings` | `TeamworkAppSettings.ReadWrite.All`, `offline_access` |
| `teams.list_channel_tabs` | `GET /teams/{team_id}/channels/{channel_id}/tabs?$expand=teamsApp` | `TeamsTab.Read.All`, `offline_access` |
| `teams.get_channel_tab` | `GET /teams/{team_id}/channels/{channel_id}/tabs/{tab_id}` | `TeamsTab.Read.All`, `offline_access` |
| `teams.create_channel_tab` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/tabs` | `TeamsTab.Create`, `offline_access` |
| `teams.update_channel_tab` (Destructive) | `PATCH /teams/{team_id}/channels/{channel_id}/tabs/{tab_id}` | `TeamsTab.ReadWrite.All`, `offline_access` |
| `teams.delete_channel_tab` (Destructive) | `DELETE /teams/{team_id}/channels/{channel_id}/tabs/{tab_id}` | `TeamsTab.ReadWrite.All`, `offline_access` |
| `teams.list_chat_tabs` | `GET /chats/{chat_id}/tabs?$expand=teamsApp` | `TeamsTab.Read.All`, `offline_access` |
| `teams.get_chat_tab` | `GET /chats/{chat_id}/tabs/{tab_id}` | `TeamsTab.Read.All`, `offline_access` |
| `teams.create_chat_tab` (Destructive) | `POST /chats/{chat_id}/tabs` | `TeamsTab.Create`, `offline_access` |
| `teams.update_chat_tab` (Destructive) | `PATCH /chats/{chat_id}/tabs/{tab_id}` | `TeamsTab.ReadWrite.All`, `offline_access` |
| `teams.delete_chat_tab` (Destructive) | `DELETE /chats/{chat_id}/tabs/{tab_id}` | `TeamsTab.ReadWrite.All`, `offline_access` |
| `teams.list_tags` | `GET /teams/{team_id}/tags` | `TeamworkTag.Read`, `offline_access` |
| `teams.get_tag` | `GET /teams/{team_id}/tags/{tag_id}` | `TeamworkTag.Read`, `offline_access` |
| `teams.create_tag` (Destructive) | `POST /teams/{team_id}/tags` | `TeamworkTag.ReadWrite`, `offline_access` |
| `teams.update_tag` (Destructive) | `PATCH /teams/{team_id}/tags/{tag_id}` | `TeamworkTag.ReadWrite`, `offline_access` |
| `teams.delete_tag` (Destructive) | `DELETE /teams/{team_id}/tags/{tag_id}` | `TeamworkTag.ReadWrite`, `offline_access` |
| `teams.list_tag_members` | `GET /teams/{team_id}/tags/{tag_id}/members` | `TeamworkTag.Read`, `offline_access` |
| `teams.get_tag_member` | `GET /teams/{team_id}/tags/{tag_id}/members/{tag_member_id}` | `TeamworkTag.Read`, `offline_access` |
| `teams.add_tag_member` (Destructive) | `POST /teams/{team_id}/tags/{tag_id}/members` | `TeamworkTag.ReadWrite`, `offline_access` |
| `teams.remove_tag_member` (Destructive) | `DELETE /teams/{team_id}/tags/{tag_id}/members/{tag_member_id}` | `TeamworkTag.ReadWrite`, `offline_access` |
| `teams.provision_channel_email` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/provisionEmail` | `ChannelSettings.ReadWrite.All`, `offline_access` |
| `teams.remove_channel_email` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/removeEmail` | `ChannelSettings.ReadWrite.All`, `offline_access` |
| `teams.list_channel_shared_teams` | `GET /teams/{team_id}/channels/{channel_id}/sharedWithTeams` | `ChannelMember.Read.All`, `offline_access` |
| `teams.get_channel_shared_team` | `GET /teams/{team_id}/channels/{channel_id}/sharedWithTeams/{shared_team_id}` | `ChannelMember.Read.All`, `offline_access` |
| `teams.list_shared_team_allowed_members` | `GET /teams/{team_id}/channels/{channel_id}/sharedWithTeams/{shared_team_id}/allowedMembers` | `ChannelMember.Read.All`, `offline_access` |
| `teams.unshare_channel` (Destructive) | `DELETE /teams/{team_id}/channels/{channel_id}/sharedWithTeams/{shared_team_id}` | `ChannelMember.ReadWrite.All`, `offline_access` |
| `teams.check_channel_access` | `GET /teams/{team_id}/channels/{channel_id}/doesUserHaveAccess(userId=,userPrincipalName=,tenantId=)` | `ChannelMember.Read.All`, `offline_access` |
| `teams.list_channel_message_hosted_contents` | `GET /teams/{team_id}/channels/{channel_id}/messages/{message_id}[/replies/{reply_id}]/hostedContents` | `ChannelMessage.Read.All`, `offline_access` |
| `teams.list_chat_message_hosted_contents` | `GET /chats/{chat_id}/messages/{message_id}/hostedContents` | `Chat.Read`, `offline_access` |
| `teams.add_team_members` (Destructive) | `POST /teams/{team_id}/members/add` | `TeamMember.ReadWrite.All`, `offline_access` |
| `teams.remove_team_members` (Destructive) | `POST /teams/{team_id}/members/remove` | `TeamMember.ReadWrite.All`, `offline_access` |
| `teams.delete_team` (Destructive) | `DELETE /groups/{team_id}` | `Group.ReadWrite.All`, `offline_access` |
| `teams.send_activity_notification_to_recipients` (Destructive) | `POST /teamwork/sendActivityNotificationToRecipients` | `TeamsActivity.Send`, `offline_access` |
| `teams.get_transcript_metadata` | `GET /me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}/metadataContent` | `OnlineMeetingTranscript.Read.All`, `offline_access` |
| `teams.get_schedule` | `GET /teams/{team_id}/schedule` | `Schedule.Read.All`, `offline_access` |
| `teams.configure_schedule` (Destructive) | `PUT /teams/{team_id}/schedule` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.share_schedule` (Destructive) | `POST /teams/{team_id}/schedule/share` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_scheduling_groups` | `GET /teams/{team_id}/schedule/schedulingGroups` | `Schedule.Read.All`, `offline_access` |
| `teams.get_scheduling_group` | `GET /teams/{team_id}/schedule/schedulingGroups/{scheduling_group_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_scheduling_group` (Destructive) | `POST /teams/{team_id}/schedule/schedulingGroups` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.update_scheduling_group` (Destructive) | `GET + PUT /teams/{team_id}/schedule/schedulingGroups/{scheduling_group_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.delete_scheduling_group` (Destructive) | `DELETE /teams/{team_id}/schedule/schedulingGroups/{scheduling_group_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_shifts` | `GET /teams/{team_id}/schedule/shifts` | `Schedule.Read.All`, `offline_access` |
| `teams.get_shift` | `GET /teams/{team_id}/schedule/shifts/{shift_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_shift` (Destructive) | `POST /teams/{team_id}/schedule/shifts` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.update_shift` (Destructive) | `GET + PUT /teams/{team_id}/schedule/shifts/{shift_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.delete_shift` (Destructive) | `DELETE /teams/{team_id}/schedule/shifts/{shift_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_open_shifts` | `GET /teams/{team_id}/schedule/openShifts` | `Schedule.Read.All`, `offline_access` |
| `teams.get_open_shift` | `GET /teams/{team_id}/schedule/openShifts/{open_shift_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_open_shift` (Destructive) | `POST /teams/{team_id}/schedule/openShifts` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.update_open_shift` (Destructive) | `GET + PUT /teams/{team_id}/schedule/openShifts/{open_shift_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.delete_open_shift` (Destructive) | `DELETE /teams/{team_id}/schedule/openShifts/{open_shift_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_times_off` | `GET /teams/{team_id}/schedule/timesOff` | `Schedule.Read.All`, `offline_access` |
| `teams.get_time_off` | `GET /teams/{team_id}/schedule/timesOff/{time_off_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_time_off` (Destructive) | `POST /teams/{team_id}/schedule/timesOff` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.update_time_off` (Destructive) | `GET + PUT /teams/{team_id}/schedule/timesOff/{time_off_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.delete_time_off` (Destructive) | `DELETE /teams/{team_id}/schedule/timesOff/{time_off_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_time_off_reasons` | `GET /teams/{team_id}/schedule/timeOffReasons` | `Schedule.Read.All`, `offline_access` |
| `teams.get_time_off_reason` | `GET /teams/{team_id}/schedule/timeOffReasons/{time_off_reason_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_time_off_reason` (Destructive) | `POST /teams/{team_id}/schedule/timeOffReasons` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.update_time_off_reason` (Destructive) | `GET + PUT /teams/{team_id}/schedule/timeOffReasons/{time_off_reason_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.delete_time_off_reason` (Destructive) | `DELETE /teams/{team_id}/schedule/timeOffReasons/{time_off_reason_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_time_off_requests` | `GET /teams/{team_id}/schedule/timeOffRequests` | `Schedule.Read.All`, `offline_access` |
| `teams.get_time_off_request` | `GET /teams/{team_id}/schedule/timeOffRequests/{request_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_time_off_request` (Destructive) | `POST /teams/{team_id}/schedule/timeOffRequests` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.approve_time_off_request` (Destructive) | `POST /teams/{team_id}/schedule/timeOffRequests/{request_id}/approve` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.decline_time_off_request` (Destructive) | `POST /teams/{team_id}/schedule/timeOffRequests/{request_id}/decline` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.delete_time_off_request` (Destructive) | `DELETE /teams/{team_id}/schedule/timeOffRequests/{request_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_swap_shift_requests` | `GET /teams/{team_id}/schedule/swapShiftsChangeRequests` | `Schedule.Read.All`, `offline_access` |
| `teams.get_swap_shift_request` | `GET /teams/{team_id}/schedule/swapShiftsChangeRequests/{request_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_swap_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/swapShiftsChangeRequests` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.approve_swap_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/swapShiftsChangeRequests/{request_id}/approve` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.decline_swap_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/swapShiftsChangeRequests/{request_id}/decline` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_offer_shift_requests` | `GET /teams/{team_id}/schedule/offerShiftRequests` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.get_offer_shift_request` | `GET /teams/{team_id}/schedule/offerShiftRequests/{request_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_offer_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/offerShiftRequests` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.approve_offer_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/offerShiftRequests/{request_id}/approve` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.decline_offer_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/offerShiftRequests/{request_id}/decline` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_open_shift_requests` | `GET /teams/{team_id}/schedule/openShiftChangeRequests` | `Schedule.Read.All`, `offline_access` |
| `teams.get_open_shift_request` | `GET /teams/{team_id}/schedule/openShiftChangeRequests/{request_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_open_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/openShiftChangeRequests` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.approve_open_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/openShiftChangeRequests/{request_id}/approve` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.decline_open_shift_request` (Destructive) | `POST /teams/{team_id}/schedule/openShiftChangeRequests/{request_id}/decline` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_time_cards` | `GET /teams/{team_id}/schedule/timeCards` | `Schedule.Read.All`, `offline_access` |
| `teams.get_time_card` | `GET /teams/{team_id}/schedule/timeCards/{time_card_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_time_card` (Destructive) | `POST /teams/{team_id}/schedule/timeCards` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.update_time_card` (Destructive) | `GET + PUT /teams/{team_id}/schedule/timeCards/{time_card_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.delete_time_card` (Destructive) | `DELETE /teams/{team_id}/schedule/timeCards/{time_card_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.clock_in` (Destructive) | `POST /teams/{team_id}/schedule/timeCards/clockIn` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.clock_out` (Destructive) | `POST /teams/{team_id}/schedule/timeCards/{time_card_id}/clockOut` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.start_break` (Destructive) | `POST /teams/{team_id}/schedule/timeCards/{time_card_id}/startBreak` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.end_break` (Destructive) | `POST /teams/{team_id}/schedule/timeCards/{time_card_id}/endBreak` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.confirm_time_card` (Destructive) | `POST /teams/{team_id}/schedule/timeCards/{time_card_id}/confirm` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.list_day_notes` | `GET /teams/{team_id}/schedule/dayNotes` | `Schedule.Read.All`, `offline_access` |
| `teams.get_day_note` | `GET /teams/{team_id}/schedule/dayNotes/{day_note_id}` | `Schedule.Read.All`, `offline_access` |
| `teams.create_day_note` (Destructive) | `POST /teams/{team_id}/schedule/dayNotes` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.update_day_note` (Destructive) | `PUT /teams/{team_id}/schedule/dayNotes/{day_note_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.delete_day_note` (Destructive) | `DELETE /teams/{team_id}/schedule/dayNotes/{day_note_id}` | `Schedule.ReadWrite.All`, `offline_access` |
| `teams.get_shift_preferences` | `GET /users/{user_id}/settings/shiftPreferences` | `User.Read.All`, `offline_access` |
| `teams.update_shift_preferences` (Destructive) | `PATCH /users/{user_id}/settings/shiftPreferences` | `User.ReadWrite.All`, `offline_access` |
| `teams.list_workforce_integrations` | `GET /teamwork/workforceIntegrations` | `WorkforceIntegration.Read.All`, `offline_access` |
| `teams.get_workforce_integration` | `GET /teamwork/workforceIntegrations/{integration_id}` | `WorkforceIntegration.Read.All`, `offline_access` |
| `teams.create_workforce_integration` (Destructive) | `POST /teamwork/workforceIntegrations` | `WorkforceIntegration.ReadWrite.All`, `offline_access` |
| `teams.update_workforce_integration` (Destructive) | `PATCH /teamwork/workforceIntegrations/{integration_id}` | `WorkforceIntegration.ReadWrite.All`, `offline_access` |
| `teams.delete_workforce_integration` (Destructive) | `DELETE /teamwork/workforceIntegrations/{integration_id}` | `WorkforceIntegration.ReadWrite.All`, `offline_access` |
| `teams.list_my_webinars` | `GET /solutions/virtualEvents/webinars/getByUserRole(role='{role}')` | `VirtualEvent.Read`, `offline_access` |
| `teams.list_user_webinars` | `GET /solutions/virtualEvents/webinars/getByUserIdAndRole(userId='{user_id}',role='{role}')` | `VirtualEvent.Read`, `offline_access` |
| `teams.get_webinar` | `GET /solutions/virtualEvents/webinars/{webinar_id}` | `VirtualEvent.Read`, `offline_access` |
| `teams.create_webinar` (Destructive) | `POST /solutions/virtualEvents/webinars` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.update_webinar` (Destructive) | `PATCH /solutions/virtualEvents/webinars/{webinar_id}` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.publish_webinar` (Destructive) | `POST /solutions/virtualEvents/webinars/{webinar_id}/publish` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.cancel_webinar` (Destructive) | `POST /solutions/virtualEvents/webinars/{webinar_id}/cancel` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.set_webinar_external_id` (Destructive) | `POST /solutions/virtualEvents/webinars/{webinar_id}/setExternalEventInformation` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.list_webinar_sessions` | `GET /solutions/virtualEvents/webinars/{webinar_id}/sessions` | `VirtualEvent.Read`, `offline_access` |
| `teams.get_webinar_session` | `GET /solutions/virtualEvents/webinars/{webinar_id}/sessions/{session_id}` | `VirtualEvent.Read`, `offline_access` |
| `teams.list_webinar_presenters` | `GET /solutions/virtualEvents/webinars/{webinar_id}/presenters` | `VirtualEvent.Read`, `offline_access` |
| `teams.get_webinar_presenter` | `GET /solutions/virtualEvents/webinars/{webinar_id}/presenters/{presenter_id}` | `VirtualEvent.Read`, `offline_access` |
| `teams.add_webinar_presenter` (Destructive) | `POST /solutions/virtualEvents/webinars/{webinar_id}/presenters` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.update_webinar_presenter` (Destructive) | `PATCH /solutions/virtualEvents/webinars/{webinar_id}/presenters/{presenter_id}` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.remove_webinar_presenter` (Destructive) | `DELETE /solutions/virtualEvents/webinars/{webinar_id}/presenters/{presenter_id}` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.get_webinar_registration_config` | `GET /solutions/virtualEvents/webinars/{webinar_id}/registrationConfiguration` | `VirtualEvent.Read`, `offline_access` |
| `teams.list_webinar_registration_questions` | `GET /solutions/virtualEvents/webinars/{webinar_id}/registrationConfiguration/questions` | `VirtualEvent.Read`, `offline_access` |
| `teams.add_webinar_registration_question` (Destructive) | `POST /solutions/virtualEvents/webinars/{webinar_id}/registrationConfiguration/questions` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.delete_webinar_registration_question` (Destructive) | `DELETE /solutions/virtualEvents/webinars/{webinar_id}/registrationConfiguration/questions/{question_id}` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.register_for_webinar` (Destructive) | `POST /solutions/virtualEvents/webinars/{webinar_id}/registrations` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.get_webinar_registration` | `GET /solutions/virtualEvents/webinars/{webinar_id}/registrations/{registration_id}` | `VirtualEvent.Read`, `offline_access` |
| `teams.cancel_webinar_registration` (Destructive) | `POST /solutions/virtualEvents/webinars/{webinar_id}/registrations/{registration_id}/cancel` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.list_webinar_attendance_reports` | `GET /solutions/virtualEvents/webinars/{webinar_id}/sessions/{session_id}/attendanceReports` | `OnlineMeetingArtifact.Read.All`, `offline_access` |
| `teams.get_webinar_attendance_report` | `GET /solutions/virtualEvents/webinars/{webinar_id}/sessions/{session_id}/attendanceReports/{report_id}` | `OnlineMeetingArtifact.Read.All`, `offline_access` |
| `teams.list_webinar_attendance_records` | `GET /solutions/virtualEvents/webinars/{webinar_id}/sessions/{session_id}/attendanceReports/{report_id}/attendanceRecords` | `OnlineMeetingArtifact.Read.All`, `offline_access` |
| `teams.list_my_townhalls` | `GET /solutions/virtualEvents/townhalls/getByUserRole(role='{role}')` | `VirtualEvent.Read`, `offline_access` |
| `teams.get_townhall` | `GET /solutions/virtualEvents/townhalls/{townhall_id}` | `VirtualEvent.Read`, `offline_access` |
| `teams.create_townhall` (Destructive) | `POST /solutions/virtualEvents/townhalls` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.update_townhall` (Destructive) | `PATCH /solutions/virtualEvents/townhalls/{townhall_id}` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.publish_townhall` (Destructive) | `POST /solutions/virtualEvents/townhalls/{townhall_id}/publish` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.cancel_townhall` (Destructive) | `POST /solutions/virtualEvents/townhalls/{townhall_id}/cancel` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.set_townhall_external_id` (Destructive) | `POST /solutions/virtualEvents/townhalls/{townhall_id}/setExternalEventInformation` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.list_townhall_sessions` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/sessions` | `VirtualEvent.Read`, `offline_access` |
| `teams.get_townhall_session` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/sessions/{session_id}` | `VirtualEvent.Read`, `offline_access` |
| `teams.list_townhall_presenters` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/presenters` | `VirtualEvent.Read`, `offline_access` |
| `teams.get_townhall_presenter` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/presenters/{presenter_id}` | `VirtualEvent.Read`, `offline_access` |
| `teams.add_townhall_presenter` (Destructive) | `POST /solutions/virtualEvents/townhalls/{townhall_id}/presenters` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.remove_townhall_presenter` (Destructive) | `DELETE /solutions/virtualEvents/townhalls/{townhall_id}/presenters/{presenter_id}` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.get_townhall_registration_config` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/registrationConfiguration` | `VirtualEvent.Read`, `offline_access` |
| `teams.get_townhall_registration` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/registrations/{registration_id}` | `VirtualEvent.Read`, `offline_access` |
| `teams.cancel_townhall_registration` (Destructive) | `POST /solutions/virtualEvents/townhalls/{townhall_id}/registrations/{registration_id}/cancel` | `VirtualEvent.ReadWrite`, `offline_access` |
| `teams.list_townhall_attendance_reports` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/sessions/{session_id}/attendanceReports` | `OnlineMeetingArtifact.Read.All`, `offline_access` |
| `teams.get_townhall_attendance_report` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/sessions/{session_id}/attendanceReports/{report_id}` | `OnlineMeetingArtifact.Read.All`, `offline_access` |
| `teams.list_townhall_attendance_records` | `GET /solutions/virtualEvents/townhalls/{townhall_id}/sessions/{session_id}/attendanceReports/{report_id}/attendanceRecords` | `OnlineMeetingArtifact.Read.All`, `offline_access` |
| `teams.set_work_location` (Destructive) | `POST /me/presence/setManualLocation` | `Presence.ReadWrite`, `offline_access` |
| `teams.set_automatic_work_location` (Destructive) | `POST /me/presence/setAutomaticLocation` | `Presence.ReadWrite`, `offline_access` |
| `teams.clear_work_location` (Destructive) | `POST /me/presence/clearLocation` | `Presence.ReadWrite`, `offline_access` |
| `teams.clear_automatic_work_location` (Destructive) | `POST /me/presence/clearAutomaticLocation` | `Presence.ReadWrite`, `offline_access` |
| `teams.delete_chat` (Destructive) | `DELETE /chats/{chat_id}` | `Chat.ManageDeletion.All`, `offline_access` |
| `teams.restore_deleted_chat` (Destructive) | `POST /teamwork/deletedChats/{chat_id}/undoDelete` | `Chat.ManageDeletion.All`, `offline_access` |
| `teams.remove_chat_access_for_user` (Destructive) | `POST /chats/{chat_id}/removeAllAccessForUser` | `Chat.ReadWrite.All`, `offline_access` |
| `teams.reply_with_quote` (Destructive) | `POST /chats/{chat_id}/messages/replyWithQuote` | `ChatMessage.Send`, `offline_access` |
| `teams.list_all_channel_members` | `GET /teams/{team_id}/channels/{channel_id}/allMembers` | `ChannelMember.Read.All`, `offline_access` |
| `teams.list_channel_enabled_apps` | `GET /teams/{team_id}/channels/{channel_id}/enabledApps` | `TeamsAppInstallation.ReadForTeam`, `offline_access` |
| `teams.enable_channel_app` (Destructive) | `POST /teams/{team_id}/channels/{channel_id}/enabledApps/$ref` | `TeamsAppInstallation.ManageSelectedForTeam`, `offline_access` |
| `teams.disable_channel_app` (Destructive) | `DELETE /teams/{team_id}/channels/{channel_id}/enabledApps/{app_id}/$ref` | `TeamsAppInstallation.ManageSelectedForTeam`, `offline_access` |
| `teams.remove_incoming_channel` (Destructive) | `DELETE /teams/{team_id}/incomingChannels/{channel_id}/$ref` | `Channel.Delete.All`, `offline_access` |
| `teams.get_teamwork_settings` | `GET /teamwork` | `Teamwork.Read.All`, `offline_access` |
| `teams.get_user_teamwork` | `GET /users/{user_id}/teamwork` | `UserTeamwork.Read`, `offline_access` |
| `teams.get_team_photo` | `GET /teams/{team_id}/photo` | `Team.ReadBasic.All`, `offline_access` |
| `teams.list_team_permission_grants` | `GET /teams/{team_id}/permissionGrants` | `TeamsAppInstallation.ReadForTeam`, `offline_access` |
| `teams.list_chat_permission_grants` | `GET /chats/{chat_id}/permissionGrants` | `TeamsAppInstallation.ReadForChat`, `offline_access` |
| `teams.get_catalog_app_bot` | `GET /appCatalogs/teamsApps/{app_id}/appDefinitions/{definition_id}/bot` | `AppCatalog.Read.All`, `offline_access` |
| `teams.delete_targeted_chat_message` (Destructive) | `DELETE /users/{user_id}/chats/{chat_id}/targetedMessages/{message_id}` | `TeamworkTargetedMessage.ReadWrite`, `offline_access` |
| `teams.delete_targeted_channel_message` (Destructive) | `POST /users/{user_id}/teamwork/deleteTargetedMessage` | `TeamworkTargetedMessage.ReadWrite`, `offline_access` |

Message bodies accept `body_type` = `text` (default) or `html`. Channel messages also support `subject` and `importance` (`normal`/`high`/`urgent`).

## Scope options

| Scope | Default | Covers |
|---|---|---|
| `https://graph.microsoft.com/Team.ReadBasic.All` | yes | Teams/channel/message listing + channel send |
| `https://graph.microsoft.com/ChannelMessage.Read.All` | yes | `list_channel_messages` |
| `https://graph.microsoft.com/ChannelMessage.Send` | no | `send_channel_message` |
| `https://graph.microsoft.com/Chat.Read` | yes | Chat list + chat-message list |
| `https://graph.microsoft.com/Chat.ReadWrite` | no | `send_chat_message`, `create_chat` |
| `https://graph.microsoft.com/OnlineMeetings.Read` | no | Read meetings/attendance |
| `https://graph.microsoft.com/OnlineMeetingArtifact.Read.All` | no | Attendance report records |
| `https://graph.microsoft.com/OnlineMeetings.ReadWrite` | no | Create/update/delete meetings |
| `https://graph.microsoft.com/TeamMember.Read.All` | no | `list_team_members` |
| `https://graph.microsoft.com/ChatMember.Read` | no | `list_chat_members` |
| `https://graph.microsoft.com/User.Read` | yes | `get_me` |
| `https://graph.microsoft.com/Presence.Read` | no | `get_my_presence` |
| `https://graph.microsoft.com/Presence.Read.All` | no | Other users' presence |
| `https://graph.microsoft.com/Presence.ReadWrite` | no | Set preferred presence and status message |
| `https://graph.microsoft.com/Team.Create` | no | Create and clone teams |
| `https://graph.microsoft.com/TeamSettings.ReadWrite.All` | no | Update, archive, unarchive teams |
| `https://graph.microsoft.com/TeamMember.ReadWrite.All` | no | Add, update, remove team members |
| `https://graph.microsoft.com/ChannelMessage.ReadWrite` | no | Edit, delete, restore channel messages |
| `https://graph.microsoft.com/Channel.ReadBasic.All` | yes | Read channel details |
| `https://graph.microsoft.com/Channel.Create` | no | `create_channel` |
| `https://graph.microsoft.com/ChannelSettings.ReadWrite.All` | no | Rename, archive, unarchive channels |
| `https://graph.microsoft.com/Channel.Delete.All` | no | `delete_channel` |
| `https://graph.microsoft.com/ChannelMember.Read.All` | no | Read channel members |
| `https://graph.microsoft.com/ChannelMember.ReadWrite.All` | no | Add, update, remove channel members |
| `https://graph.microsoft.com/Files.Read.All` | no | `get_channel_files_folder` |
| `https://graph.microsoft.com/ChatMember.ReadWrite` | no | Add and remove chat members |
| `https://graph.microsoft.com/OnlineMeetingTranscript.Read.All` | no | Meeting transcripts and VTT text |
| `https://graph.microsoft.com/OnlineMeetingRecording.Read.All` | no | Meeting recording metadata |
| `https://graph.microsoft.com/TeamsActivity.Send` | no | Activity feed notifications |
| `https://graph.microsoft.com/AppCatalog.Read.All` | no | Read the Teams app catalog |
| `https://graph.microsoft.com/AppCatalog.ReadWrite.All` | no | Remove custom apps from the catalog |
| `https://graph.microsoft.com/TeamsAppInstallation.ReadForTeam` | no | Read apps installed in teams |
| `https://graph.microsoft.com/TeamsAppInstallation.ReadWriteForTeam` | no | Install, upgrade, remove team apps |
| `https://graph.microsoft.com/TeamsAppInstallation.ReadForChat` | no | Read apps installed in chats |
| `https://graph.microsoft.com/TeamsAppInstallation.ReadWriteForChat` | no | Install, upgrade, remove chat apps |
| `https://graph.microsoft.com/TeamsAppInstallation.ReadForUser` | no | Read personal apps |
| `https://graph.microsoft.com/TeamsAppInstallation.ReadWriteForUser` | no | Install, upgrade, remove personal apps |
| `https://graph.microsoft.com/TeamworkAppSettings.Read.All` | no | Read tenant-wide app settings |
| `https://graph.microsoft.com/TeamworkAppSettings.ReadWrite.All` | no | Change tenant-wide app settings |
| `https://graph.microsoft.com/TeamsTab.Read.All` | no | Read channel and chat tabs |
| `https://graph.microsoft.com/TeamsTab.Create` | no | Pin tabs |
| `https://graph.microsoft.com/TeamsTab.ReadWrite.All` | no | Change and remove tabs |
| `https://graph.microsoft.com/TeamworkTag.Read` | no | Read tags and tag members |
| `https://graph.microsoft.com/TeamworkTag.ReadWrite` | no | Create, change, delete tags and members |
| `https://graph.microsoft.com/Group.ReadWrite.All` | no | `delete_team` |
| `https://graph.microsoft.com/Schedule.Read.All` | no | Read Shifts schedules, shifts, time off, requests, time cards |
| `https://graph.microsoft.com/Schedule.ReadWrite.All` | no | Manage Shifts schedules, requests, and the time clock |
| `https://graph.microsoft.com/User.Read.All` | no | `get_shift_preferences` |
| `https://graph.microsoft.com/User.ReadWrite.All` | no | `update_shift_preferences` |
| `https://graph.microsoft.com/WorkforceIntegration.Read.All` | no | Read Shifts workforce integrations |
| `https://graph.microsoft.com/WorkforceIntegration.ReadWrite.All` | no | Manage Shifts workforce integrations |
| `https://graph.microsoft.com/VirtualEvent.Read` | no | Read webinars, town halls, sessions, presenters, registrations |
| `https://graph.microsoft.com/VirtualEvent.ReadWrite` | no | Create, publish, cancel and edit webinars and town halls |
| `https://graph.microsoft.com/Chat.ManageDeletion.All` | no | `delete_chat`, `restore_deleted_chat` |
| `https://graph.microsoft.com/Chat.ReadWrite.All` | no | `remove_chat_access_for_user` |
| `https://graph.microsoft.com/ChatMessage.Send` | no | `reply_with_quote` |
| `https://graph.microsoft.com/TeamsAppInstallation.ManageSelectedForTeam` | no | Enable and disable apps in channels |
| `https://graph.microsoft.com/Teamwork.Read.All` | no | `get_teamwork_settings` |
| `https://graph.microsoft.com/UserTeamwork.Read` | no | `get_user_teamwork` |
| `https://graph.microsoft.com/TeamworkTargetedMessage.ReadWrite` | no | Delete targeted bot messages |
| `offline_access` | always | Refresh-token issuance |

## Verify method

**Probe:** `teams.get_me` (`GET https://graph.microsoft.com/v1.0/me`). Exposed as a tool capability and reused as the verify hook. Confirms the token works for the signed-in user with only `User.Read`.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowMicrosoftOAuth` refresh runs before verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (admin consent revoked).
- 429 → `RATE_LIMITED` (transient; Graph returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Delegated only.** Adapter posts as the signed-in user via `/me/...`. Application-permission (bot persona) posting is intentionally out of scope; that needs the Resource-Specific Consent flow and a separate connector.
- **Channel send permission is one-way.** Granting `ChannelMessage.Send` does not grant read; the operator must pick `ChannelMessage.Read.All` separately.
- **Attendance reports need admin consent.** `OnlineMeetingArtifact.Read.All` is admin-consent only in most tenants — surface this in the UX.
- **Tenant pinning.** The same `MS_CLIENT_ID` is reused across Microsoft connectors; `MS_TENANT=common` accepts multi-tenant logins, `MS_TENANT=<tenant-id>` pins to a single tenant.
- **Online meetings are independent of calendar events.** `create_meeting` creates a standalone meeting with its own join URL; it does not appear on the user's calendar.
- **Path segments are encoded.** IDs are percent-encoded before they go into the URL path (`:` and `@` stay literal for thread IDs); `.` and `..` are rejected.
- **Preferred presence.** `set_preferred_presence` takes the availability only; the matching activity is filled in (`Offline` maps to `OffWork`). Setting the presence of another user (`setPresence`) needs application permissions and is out of scope.
- **Async team operations.** `create_team`, `clone_team`, `archive_team` and `unarchive_team` return `202` with `team_id` and `operation_id` parsed from the `Location` header. Poll `get_team_operation` until `status` is `succeeded` or `failed`.
- **Membership IDs.** Team and chat member updates and removals take the membership `id` from the members list, not the user's `user_id`.
- **Channel message delta.** `list_channel_messages_delta` returns one page. Pass back `skip_token` until it is null, then keep `delta_token` for the next sync. `since` only applies to the first call.
- **Message shape.** Messages include `reactions`, `mentions` and `attachments` (attachment metadata only; hosted content bytes are not fetched).
- **Per-user chat state.** `hide_chat`, `unhide_chat`, `mark_chat_read` and `mark_chat_unread` need the caller's user ID and tenant ID. When they are not passed, the adapter reads them from `GET /me` and `GET /organization` (both covered by `User.Read`).
- **Pinned messages.** `unpin_chat_message` takes the pinned entry `id` from `list_pinned_messages`, not the message ID.
- **Idempotent meeting creation.** `create_or_get_meeting` keys on `external_id`; repeating the call returns the same meeting instead of a duplicate.
- **Transcripts and recordings.** Only meetings the signed-in user organized. Transcript text comes back as WebVTT in `content`. Recording video bytes are not downloaded; `get_recording` returns metadata and `recording_content_url`.
- **Activity feed needs a Teams app.** `activity_type` and `template_parameters` must match an activity declared in the manifest of a Teams app installed for the recipient. Without one, Graph returns 400.
- **Installed apps.** `install_*_app` takes the catalog `app_id`; upgrade and uninstall take the installation `id` from the matching list. Pass `rsc_permissions` when the app's `authorization` (from `list_catalog_apps`) asks for application resource-specific permissions. User-scope app caps default `user_id` to the signed-in user. Uploading or updating an app package (`.zip`) is out of scope.
- **Tabs need an installed app.** `create_*_tab` binds the catalog `app_id`; the app must already be installed in the team or chat (`install_team_app`, `install_chat_app`). Static tabs take their name and configuration from the manifest, so leave those fields out for them.
- **Tags.** `create_tag` needs 1 to 25 team members (`user_id` from `list_team_members`). Tag member removal takes the tag member `id`, not the user ID.
- **Shared channels.** `list_channel_shared_teams`, `list_shared_team_allowed_members` and `unshare_channel` only work on channels with `membership_type` `shared`. `check_channel_access` takes `user_id` or `user_principal_name`, plus `tenant_id` for external users.
- **Hosted contents.** The hosted contents lists return IDs and content types only; the `$value` bytes are not downloaded.
- **Bulk membership.** `add_team_members` and `remove_team_members` take up to 200 user IDs and return one `{user_id, error}` result per user; a partial failure does not fail the call.
- **Deleting a team.** `delete_team` deletes the underlying Microsoft 365 group (`DELETE /groups/{id}`). The group stays restorable from Entra deleted items for 30 days.
- **Shifts drafts.** Shift, open shift, time off and day note writes go to the shared (visible) version by default. Pass `draft: true` to write the manager-only draft instead, then call `share_schedule` to publish drafts in a time range.
- **Shifts updates are read-modify-write.** Graph replaces shifts, open shifts, time off, time off reasons, scheduling groups and time cards with `PUT`. The `update_*` caps read the current item, apply only the fields you pass, and write it back, so omitted fields keep their values.
- **Shifts deletes.** Deleting a scheduling group or a time off reason only marks it inactive; Graph keeps it for history.
- **Approve and decline.** One `approve_*`/`decline_*` cap serves both the coworker and the manager step; Graph decides which step the signed-in user is acting on. `list_offer_shift_requests` needs `Schedule.ReadWrite.All`, unlike the other request lists.
- **Workforce integration secret.** `create_workforce_integration` and `update_workforce_integration` take `shared_secret`; responses never include `encryption.secret`.
- **Workforce integration entities.** `timeCard`, `timeOff`, `timeOffRequest` and `timeOffReason` are evolvable Graph enum values, so every workforce integration call sends `Prefer: include-unknown-enum-members`.
- **Chat deletion.** `delete_chat` and `restore_deleted_chat` work only for tenant admins and Teams service admins. A deleted chat can be restored for 7 days.
- **Virtual events.** Delegated tokens cannot list every webinar or town hall in the tenant; `list_my_webinars` and `list_my_townhalls` return events where the signed-in user is organizer or co-organizer, and `list_user_webinars` does the same for another user. Listing all registrations is application-only, so registration IDs come from `register_for_webinar` or the registration email. Session attendance reports need `OnlineMeetingArtifact.Read.All`. Presenter profile details and sign-up questions are webinar-only.
- **Mentions.** `send_channel_message`, `reply_to_channel_message` and `send_chat_message` take optional `mentions` (`user_id` and `text`). The body must be `html` and contain `<at id="N">text</at>` for each entry, where `N` is its position in the list.
- **Adaptive Cards.** The same three caps take optional `adaptive_card` (card JSON). The adapter attaches it and appends the matching `<attachment>` tag to the html body.
- **Work location.** `set_work_location` overrides the location Teams detects; `set_automatic_work_location` sets the detected one. Clearing the manual value falls back to the automatic one.
- **Targeted messages.** Bots can send a message in a chat or channel that only one user sees. The delete caps remove it for that user and default `user_id` to the signed-in user.
- **Channel apps.** `enable_channel_app` and `disable_channel_app` work only on shared channels; the app must already be installed in the team. `list_channel_enabled_apps` reads any channel.
- **Pagination.** Lists return `next_link` when Graph has more results. Pass it back as `next_link`, with the same IDs, to get the next page. The adapter accepts only `https://graph.microsoft.com/v1.0/` links and reuses their query string on the capability's own path.

## Out of scope

- Calls and call records: application permissions only.
- `getAllMessages` exports, `deletedTeams`, `setPresence` for another user, channel `completeMigration`: application permissions only.
- Recording video and hosted content bytes: binary downloads the JSON contract cannot carry.
- App catalog publishing and app package updates: `.zip` uploads the JSON contract cannot carry.
- `/subscriptions` change notifications: generic Graph webhooks that need a public notification URL.
- Tenant-wide webinar and town hall lists, registration lists, `getAllTranscripts`/`getAllRecordings`, ad hoc call artifacts, `getAllOnlineMeetingMessages`, `getAllTargetedMessages`, `getAllRetainedMessages`, chat `getAllMessages/delta`, channel and chat `startMigration`, and working time schedules: application permissions only.
- Team photo and presenter photo bytes: binary downloads the JSON contract cannot carry.
- Hosted content metadata by ID (`hostedContents/{id}` without `$value`): covered by the hosted contents lists.
- `/teamwork/teamTemplates`: beta only.
- Viva Engage communities and roles under `/employeeExperience`: a separate product, not Teams.

