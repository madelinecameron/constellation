# Zoom Connector Spec

**Provider ID:** `zoom`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Manage Zoom meetings via the Zoom REST v2 API: meetings and their registrants, polls, surveys, live streams, AI Companion summaries and transcripts; past meeting reports; cloud recordings and their sharing settings; webinars with registrants, panelists and polls; user administration (profiles, settings, assistants, schedulers, presence, TSP and PAC accounts); groups, divisions and contact groups; usage reports and dashboard metrics; account administration (settings, roles, SSO, information barriers, data export requests, managed surveys); meeting archiving, in-meeting controls, webinar branding and tracking fields; device management (Zoom Device Management, H.323/SIP devices, SIP phones); Team Chat (channels, messages, shared spaces, contacts, legal hold, migration); Zoom Mail and Zoom Calendar; Whiteboard; Clips; and Scheduler. Standard Zoom OAuth user-delegated app.

## Provider config

```go
"zoom": {
    ID:              "zoom",
    DisplayName:     "Zoom",
    Description:     "Manage Zoom meetings and recordings",
    Category:        CategoryCommunication,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://zoom.us/oauth/authorize",
    TokenURL:        "https://zoom.us/oauth/token",
    ClientIDEnv:     "ZOOM_CLIENT_ID",
    ClientSecretEnv: "ZOOM_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Sign in at https://marketplace.zoom.us → Develop → Build App.
2. Choose **OAuth** (User-managed) app type. (Zoom also has Server-to-Server OAuth for backend-only apps and a deprecated JWT type; do not use those for end-user OAuth.)
3. Set the OAuth redirect URI to `{host}/v1/integrations/zoom/connect/callback`.
4. Add the scopes the connector needs (see Scope options). Zoom's scope nomenclature changed in 2024 — every scope now suffixes `:admin` (account-level) or `:master` (cross-account, partners only). The capabilities pin `:admin` variants.
5. Submit the app for Zoom Marketplace review if you want non-account users to connect; internal-only apps can stay unpublished.
6. Populate `ZOOM_CLIENT_ID` and `ZOOM_CLIENT_SECRET`.

## Capabilities

Base URL: `https://api.zoom.us/v2`. `Authorization: Bearer <access_token>`. `user_id` accepts an email, a Zoom user ID, or the literal `me` (defaults to the authenticated user).

### Capability index

Every capability below is implemented in `connector-zoom/adapter.py`. Destructive capabilities are prefixed with a confirm hint by the SDK.

#### Meetings

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_meetings` | `GET /users/{userId}/meetings` | `meeting:read:list_meetings:admin` | no |
| `zoom.get_meeting` | `GET /meetings/{meetingId}` | `meeting:read:meeting:admin` | no |
| `zoom.create_meeting` | `POST /users/{userId}/meetings` | `meeting:write:meeting:admin` | yes |
| `zoom.update_meeting` | `PATCH /meetings/{meetingId}` | `meeting:update:meeting:admin` | yes |
| `zoom.delete_meeting` | `DELETE /meetings/{meetingId}` | `meeting:delete:meeting:admin` | yes |
| `zoom.list_upcoming_meetings` | `GET /users/{userId}/upcoming_meetings` | `meeting:read:list_upcoming_meetings:admin` | no |
| `zoom.update_meeting_status` | `PUT /meetings/{meetingId}/status` | `meeting:update:status:admin` | yes |
| `zoom.get_meeting_invitation` | `GET /meetings/{meetingId}/invitation` | `meeting:read:invitation:admin` | no |
| `zoom.create_meeting_invite_links` | `POST /meetings/{meetingId}/invite_links` | `meeting:write:invite_links:admin` | yes |
| `zoom.get_past_meeting` | `GET /past_meetings/{meetingId}` | `meeting:read:past_meeting:admin` | no |
| `zoom.list_past_meeting_instances` | `GET /past_meetings/{meetingId}/instances` | `meeting:read:list_past_instances:admin` | no |
| `zoom.list_past_meeting_participants` | `GET /past_meetings/{meetingId}/participants` | `meeting:read:list_past_participants:admin` | no |
| `zoom.get_past_meeting_qa` | `GET /past_meetings/{meetingId}/qa` | `meeting:read:past_qa:admin` | no |
| `zoom.get_past_meeting_poll_results` | `GET /past_meetings/{meetingId}/polls` | `meeting:read:list_poll_results:admin` | no |
| `zoom.list_meeting_templates` | `GET /users/{userId}/meeting_templates` | `meeting:read:list_templates:admin` | no |
| `zoom.create_meeting_template` | `POST /users/{userId}/meeting_templates` | `meeting:write:template:admin` | yes |
| `zoom.list_meeting_registrants` | `GET /meetings/{meetingId}/registrants` | `meeting:read:list_registrants:admin` | no |
| `zoom.add_meeting_registrant` | `POST /meetings/{meetingId}/registrants` | `meeting:write:registrant:admin` | yes |
| `zoom.get_meeting_registrant` | `GET /meetings/{meetingId}/registrants/{registrantId}` | `meeting:read:registrant:admin` | no |
| `zoom.delete_meeting_registrant` | `DELETE /meetings/{meetingId}/registrants/{registrantId}` | `meeting:delete:registrant:admin` | yes |
| `zoom.update_meeting_registrant_status` | `PUT /meetings/{meetingId}/registrants/status` | `meeting:update:registrant_status:admin` | yes |
| `zoom.batch_add_meeting_registrants` | `POST /meetings/{meetingId}/batch_registrants` | `meeting:write:batch_registrants:admin` | yes |
| `zoom.list_meeting_registration_questions` | `GET /meetings/{meetingId}/registrants/questions` | `meeting:read:list_registration_questions:admin` | no |
| `zoom.update_meeting_registration_questions` | `PATCH /meetings/{meetingId}/registrants/questions` | `meeting:update:registration_question:admin` | yes |
| `zoom.list_meeting_polls` | `GET /meetings/{meetingId}/polls` | `meeting:read:list_polls:admin` | no |
| `zoom.create_meeting_poll` | `POST /meetings/{meetingId}/polls` | `meeting:write:poll:admin` | yes |
| `zoom.get_meeting_poll` | `GET /meetings/{meetingId}/polls/{pollId}` | `meeting:read:poll:admin` | no |
| `zoom.update_meeting_poll` | `PUT /meetings/{meetingId}/polls/{pollId}` | `meeting:update:poll:admin` | yes |
| `zoom.delete_meeting_poll` | `DELETE /meetings/{meetingId}/polls/{pollId}` | `meeting:delete:poll:admin` | yes |
| `zoom.get_meeting_survey` | `GET /meetings/{meetingId}/survey` | `meeting:read:survey:admin` | no |
| `zoom.update_meeting_survey` | `PATCH /meetings/{meetingId}/survey` | `meeting:update:survey:admin` | yes |
| `zoom.delete_meeting_survey` | `DELETE /meetings/{meetingId}/survey` | `meeting:delete:survey:admin` | yes |
| `zoom.get_meeting_livestream` | `GET /meetings/{meetingId}/livestream` | `meeting:read:livestream:admin` | no |
| `zoom.update_meeting_livestream` | `PATCH /meetings/{meetingId}/livestream` | `meeting:update:livestream:admin` | yes |
| `zoom.update_meeting_livestream_status` | `PATCH /meetings/{meetingId}/livestream/status` | `meeting:update:livestream_status:admin` | yes |
| `zoom.list_meeting_summaries` | `GET /users/{userId}/meeting_summaries` | `meeting:read:list_summaries:admin` | no |
| `zoom.list_account_meeting_summaries` | `GET /meetings/meeting_summaries` | `meeting:read:list_summaries:admin` | no |
| `zoom.get_meeting_summary` | `GET /meetings/{meetingId}/meeting_summary` | `meeting:read:summary:admin` | no |
| `zoom.delete_meeting_summary` | `DELETE /meetings/{meetingId}/meeting_summary` | `meeting:delete:summary:admin` | yes |

#### Cloud recording and transcripts

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_recordings` | `GET /users/{userId}/recordings` | `cloud_recording:read:list_user_recordings:admin` | no |
| `zoom.get_meeting_transcript` | `GET /meetings/{meetingId}/transcript` | `cloud_recording:read:meeting_transcript:admin` | no |
| `zoom.delete_meeting_transcript` | `DELETE /meetings/{meetingId}/transcript` | `cloud_recording:delete:meeting_transcript:admin` | yes |
| `zoom.get_meeting_recordings` | `GET /meetings/{meetingId}/recordings` | `cloud_recording:read:list_recording_files:admin` | no |
| `zoom.delete_meeting_recordings` | `DELETE /meetings/{meetingId}/recordings` | `cloud_recording:delete:meeting_recording:admin` | yes |
| `zoom.delete_recording_file` | `DELETE /meetings/{meetingId}/recordings/{recordingId}` | `cloud_recording:delete:recording_file:admin` | yes |
| `zoom.recover_meeting_recordings` | `PUT /meetings/{meetingUUID}/recordings/status` | `cloud_recording:update:recover_meeting_recordings:admin` | yes |
| `zoom.recover_recording_file` | `PUT /meetings/{meetingId}/recordings/{recordingId}/status` | `cloud_recording:update:recover_single_recording:admin` | yes |
| `zoom.get_recording_settings` | `GET /meetings/{meetingId}/recordings/settings` | `cloud_recording:read:recording_settings:admin` | no |
| `zoom.update_recording_settings` | `PATCH /meetings/{meetingId}/recordings/settings` | `cloud_recording:update:recording_settings:admin` | yes |
| `zoom.get_recording_analytics_summary` | `GET /meetings/{meetingId}/recordings/analytics_summary` | `cloud_recording:read:recording_analytics_summary:admin` | no |
| `zoom.get_recording_analytics_details` | `GET /meetings/{meetingId}/recordings/analytics_details` | `cloud_recording:read:recording_analytics_details:admin` | no |
| `zoom.list_recording_registrants` | `GET /meetings/{meetingId}/recordings/registrants` | `cloud_recording:read:list_recording_registrants:admin` | no |
| `zoom.add_recording_registrant` | `POST /meetings/{meetingId}/recordings/registrants` | `cloud_recording:write:recording_registrant:admin` | yes |
| `zoom.update_recording_registrant_status` | `PUT /meetings/{meetingId}/recordings/registrants/status` | `cloud_recording:update:registrant_status:admin` | yes |
| `zoom.get_recording_registration_questions` | `GET /meetings/{meetingId}/recordings/registrants/questions` | `cloud_recording:read:registration_questions:admin` | no |
| `zoom.update_recording_registration_questions` | `PATCH /meetings/{meetingId}/recordings/registrants/questions` | `cloud_recording:update:registration_questions:admin` | yes |

#### Webinars

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_webinars` | `GET /users/{userId}/webinars` | `webinar:read:list_webinars:admin` | no |
| `zoom.create_webinar` | `POST /users/{userId}/webinars` | `webinar:write:webinar:admin` | yes |
| `zoom.get_webinar` | `GET /webinars/{webinarId}` | `webinar:read:webinar:admin` | no |
| `zoom.update_webinar` | `PATCH /webinars/{webinarId}` | `webinar:update:webinar:admin` | yes |
| `zoom.delete_webinar` | `DELETE /webinars/{webinarId}` | `webinar:delete:webinar:admin` | yes |
| `zoom.end_webinar` | `PUT /webinars/{webinarId}/status` | `webinar:update:status:admin` | yes |
| `zoom.list_webinar_registrants` | `GET /webinars/{webinarId}/registrants` | `webinar:read:list_registrants:admin` | no |
| `zoom.add_webinar_registrant` | `POST /webinars/{webinarId}/registrants` | `webinar:write:registrant:admin` | yes |
| `zoom.get_webinar_registrant` | `GET /webinars/{webinarId}/registrants/{registrantId}` | `webinar:read:registrant:admin` | no |
| `zoom.delete_webinar_registrant` | `DELETE /webinars/{webinarId}/registrants/{registrantId}` | `webinar:delete:registrant:admin` | yes |
| `zoom.update_webinar_registrant_status` | `PUT /webinars/{webinarId}/registrants/status` | `webinar:update:registrant_status:admin` | yes |
| `zoom.batch_add_webinar_registrants` | `POST /webinars/{webinarId}/batch_registrants` | `webinar:write:batch_registrants:admin` | yes |
| `zoom.list_webinar_registration_questions` | `GET /webinars/{webinarId}/registrants/questions` | `webinar:read:list_registration_questions:admin` | no |
| `zoom.update_webinar_registration_questions` | `PATCH /webinars/{webinarId}/registrants/questions` | `webinar:update:registration_question:admin` | yes |
| `zoom.list_webinar_panelists` | `GET /webinars/{webinarId}/panelists` | `webinar:read:list_panelists:admin` | no |
| `zoom.add_webinar_panelists` | `POST /webinars/{webinarId}/panelists` | `webinar:write:panelist:admin` | yes |
| `zoom.remove_webinar_panelist` | `DELETE /webinars/{webinarId}/panelists/{panelistId}` | `webinar:delete:panelist:admin` | yes |
| `zoom.remove_all_webinar_panelists` | `DELETE /webinars/{webinarId}/panelists` | `webinar:delete:panelist:admin` | yes |
| `zoom.list_webinar_polls` | `GET /webinars/{webinarId}/polls` | `webinar:read:list_polls:admin` | no |
| `zoom.create_webinar_poll` | `POST /webinars/{webinarId}/polls` | `webinar:write:poll:admin` | yes |
| `zoom.get_webinar_poll` | `GET /webinars/{webinarId}/polls/{pollId}` | `webinar:read:poll:admin` | no |
| `zoom.update_webinar_poll` | `PUT /webinars/{webinarId}/polls/{pollId}` | `webinar:update:poll:admin` | yes |
| `zoom.delete_webinar_poll` | `DELETE /webinars/{webinarId}/polls/{pollId}` | `webinar:delete:poll:admin` | yes |
| `zoom.get_webinar_survey` | `GET /webinars/{webinarId}/survey` | `webinar:read:survey:admin` | no |
| `zoom.update_webinar_survey` | `PATCH /webinars/{webinarId}/survey` | `webinar:update:survey:admin` | yes |
| `zoom.delete_webinar_survey` | `DELETE /webinars/{webinarId}/survey` | `webinar:delete:survey:admin` | yes |
| `zoom.get_webinar_livestream` | `GET /webinars/{webinarId}/livestream` | `webinar:read:livestream:admin` | no |
| `zoom.update_webinar_livestream` | `PATCH /webinars/{webinarId}/livestream` | `webinar:update:livestream:admin` | yes |
| `zoom.update_webinar_livestream_status` | `PATCH /webinars/{webinarId}/livestream/status` | `webinar:update:livestream_status:admin` | yes |
| `zoom.create_webinar_invite_links` | `POST /webinars/{webinarId}/invite_links` | `webinar:write:invite_links:admin` | yes |
| `zoom.list_webinar_tracking_sources` | `GET /webinars/{webinarId}/tracking_sources` | `webinar:read:list_tracking_sources:admin` | no |
| `zoom.list_webinar_templates` | `GET /users/{userId}/webinar_templates` | `webinar:read:list_templates:admin` | no |
| `zoom.create_webinar_template` | `POST /users/{userId}/webinar_templates` | `webinar:write:template:admin` | yes |
| `zoom.list_past_webinar_instances` | `GET /past_webinars/{webinarId}/instances` | `webinar:read:list_past_instances:admin` | no |
| `zoom.list_past_webinar_participants` | `GET /past_webinars/{webinarId}/participants` | `webinar:read:list_past_participants:admin` | no |
| `zoom.list_webinar_absentees` | `GET /past_webinars/{webinarId}/absentees` | `webinar:read:list_absentees:admin` | no |
| `zoom.get_past_webinar_poll_results` | `GET /past_webinars/{webinarId}/polls` | `webinar:read:list_past_polls:admin` | no |
| `zoom.get_past_webinar_qa` | `GET /past_webinars/{webinarId}/qa` | `webinar:read:past_qa:admin` | no |

#### Users

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_users` | `GET /users` | `user:read:list_users:admin` | no |
| `zoom.get_user` | `GET /users/{userId}` | `user:read:user:admin` | no |
| `zoom.create_user` | `POST /users` | `user:write:user:admin` | yes |
| `zoom.update_user` | `PATCH /users/{userId}` | `user:update:user:admin` | yes |
| `zoom.delete_user` | `DELETE /users/{userId}` | `user:delete:user:admin` | yes |
| `zoom.update_user_status` | `PUT /users/{userId}/status` | `user:update:status:admin` | yes |
| `zoom.update_user_email` | `PUT /users/{userId}/email` | `user:update:email:admin` | yes |
| `zoom.check_user_email` | `GET /users/email` | `user:read:email:admin` | no |
| `zoom.check_vanity_name` | `GET /users/vanity_name` | `user:read:pm_room:admin` | no |
| `zoom.get_user_summary` | `GET /users/summary` | `user:read:summary:admin` | no |
| `zoom.get_user_settings` | `GET /users/{userId}/settings` | `user:read:settings:admin` | no |
| `zoom.update_user_settings` | `PATCH /users/{userId}/settings` | `user:update:settings:admin` | yes |
| `zoom.get_user_permissions` | `GET /users/{userId}/permissions` | `user:read:list_permissions:admin` | no |
| `zoom.get_meeting_summary_templates` | `GET /users/{userId}/meeting_summary_templates` | `user:read:settings:admin` | no |
| `zoom.list_user_assistants` | `GET /users/{userId}/assistants` | `user:read:list_assistants:admin` | no |
| `zoom.add_user_assistants` | `POST /users/{userId}/assistants` | `user:write:assistant:admin` | yes |
| `zoom.delete_user_assistant` | `DELETE /users/{userId}/assistants/{assistantId}` | `user:delete:assistant:admin` | yes |
| `zoom.delete_all_user_assistants` | `DELETE /users/{userId}/assistants` | `user:delete:assistant:admin` | yes |
| `zoom.list_user_schedulers` | `GET /users/{userId}/schedulers` | `user:read:list_schedulers:admin` | no |
| `zoom.delete_user_scheduler` | `DELETE /users/{userId}/schedulers/{schedulerId}` | `user:delete:scheduler:admin` | yes |
| `zoom.delete_all_user_schedulers` | `DELETE /users/{userId}/schedulers` | `user:delete:scheduler:admin` | yes |
| `zoom.get_user_presence_status` | `GET /users/{userId}/presence_status` | `user:read:presence_status:admin` | no |
| `zoom.update_user_presence_status` | `PUT /users/{userId}/presence_status` | `user:update:presence_status:admin` | yes |
| `zoom.list_collaboration_devices` | `GET /users/{userId}/collaboration_devices` | `user:read:list_collaboration_devices:admin` | no |
| `zoom.get_collaboration_device` | `GET /users/{userId}/collaboration_devices/{collaborationDeviceId}` | `user:read:collaboration_device:admin` | no |

#### Groups, divisions, and contact groups

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_groups` | `GET /groups` | `group:read:list_groups:admin` | no |
| `zoom.create_group` | `POST /groups` | `group:write:group:admin` | yes |
| `zoom.get_group` | `GET /groups/{groupId}` | `group:read:group:admin` | no |
| `zoom.update_group` | `PATCH /groups/{groupId}` | `group:update:group:admin` | yes |
| `zoom.delete_group` | `DELETE /groups/{groupId}` | `group:delete:group:admin` | yes |
| `zoom.list_group_admins` | `GET /groups/{groupId}/admins` | `group:read:administrator:admin` | no |
| `zoom.add_group_admins` | `POST /groups/{groupId}/admins` | `group:write:administrator:admin` | yes |
| `zoom.delete_group_admin` | `DELETE /groups/{groupId}/admins/{userId}` | `group:delete:administrator:admin` | yes |
| `zoom.list_group_channels` | `GET /groups/{groupId}/channels` | `group:read:list_channels:admin` | no |
| `zoom.get_group_lock_settings` | `GET /groups/{groupId}/lock_settings` | `group:read:lock_settings:admin` | no |
| `zoom.update_group_lock_settings` | `PATCH /groups/{groupId}/lock_settings` | `group:update:lock_settings:admin` | yes |
| `zoom.list_group_members` | `GET /groups/{groupId}/members` | `group:read:list_members:admin` | no |
| `zoom.add_group_members` | `POST /groups/{groupId}/members` | `group:write:member:admin` | yes |
| `zoom.delete_group_member` | `DELETE /groups/{groupId}/members/{memberId}` | `group:delete:member:admin` | yes |
| `zoom.update_group_member` | `PATCH /groups/{groupId}/members/{memberId}` | `group:update:member:admin` | yes |
| `zoom.get_group_settings` | `GET /groups/{groupId}/settings` | `group:read:settings:admin` | no |
| `zoom.update_group_settings` | `PATCH /groups/{groupId}/settings` | `group:update:settings:admin` | yes |
| `zoom.get_group_registration_settings` | `GET /groups/{groupId}/settings/registration` | `group:read:registration_settings:admin` | no |
| `zoom.update_group_registration_settings` | `PATCH /groups/{groupId}/settings/registration` | `group:update:registration_settings:admin` | yes |
| `zoom.delete_group_virtual_backgrounds` | `DELETE /groups/{groupId}/settings/virtual_backgrounds` | `group:delete:virtual_background_files:admin` | yes |
| `zoom.list_divisions` | `GET /divisions` | `division:read:list_divisions:admin` | no |
| `zoom.create_division` | `POST /divisions` | `division:write:division:admin` | yes |
| `zoom.get_division` | `GET /divisions/{divisionId}` | `division:read:division:admin` | no |
| `zoom.update_division` | `PATCH /divisions/{divisionId}` | `division:update:division:admin` | yes |
| `zoom.delete_division` | `DELETE /divisions/{divisionId}` | `division:delete:division:admin` | yes |
| `zoom.list_division_members` | `GET /divisions/{divisionId}/users` | `division:read:member:admin` | no |
| `zoom.assign_division_members` | `POST /divisions/{divisionId}/users` | `division:write:member:admin` | yes |
| `zoom.list_contact_groups` | `GET /contacts/groups` | `contact_group:read:admin` | no |
| `zoom.create_contact_group` | `POST /contacts/groups` | `contact_group:write:admin` | yes |
| `zoom.get_contact_group` | `GET /contacts/groups/{groupId}` | `contact_group:write:admin` | no |
| `zoom.update_contact_group` | `PATCH /contacts/groups/{groupId}` | `contact_group:write:admin` | yes |
| `zoom.delete_contact_group` | `DELETE /contacts/groups/{groupId}` | `contact_group:write:admin` | yes |
| `zoom.list_contact_group_members` | `GET /contacts/groups/{groupId}/members` | `contact_group:read:admin` | no |
| `zoom.add_contact_group_members` | `POST /contacts/groups/{groupId}/members` | `contact_group:write:admin` | yes |
| `zoom.remove_contact_group_members` | `DELETE /contacts/groups/{groupId}/members` | `contact_group:write:admin` | yes |

#### Reports

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.get_daily_usage_report` | `GET /report/daily` | `report:read:admin` | no |
| `zoom.get_active_hosts_report` | `GET /report/users` | `report:read:list_users:admin` | no |
| `zoom.list_user_meeting_reports` | `GET /report/users/{userId}/meetings` | `report:read:user:admin` | no |
| `zoom.get_meeting_report` | `GET /report/meetings/{meetingId}` | `report:read:meeting:admin` | no |
| `zoom.list_meeting_report_participants` | `GET /report/meetings/{meetingId}/participants` | `report:read:list_meeting_participants:admin` | no |
| `zoom.get_meeting_poll_report` | `GET /report/meetings/{meetingId}/polls` | `report:read:list_meeting_polls:admin` | no |
| `zoom.get_meeting_qa_report` | `GET /report/meetings/{meetingId}/qa` | `report:read:meeting_qna:admin` | no |
| `zoom.get_meeting_survey_report` | `GET /report/meetings/{meetingId}/survey` | `report:read:meeting_survey:admin` | no |
| `zoom.get_webinar_report` | `GET /report/webinars/{webinarId}` | `report:read:webinar:admin` | no |
| `zoom.list_webinar_report_participants` | `GET /report/webinars/{webinarId}/participants` | `report:read:list_webinar_participants:admin` | no |
| `zoom.get_webinar_poll_report` | `GET /report/webinars/{webinarId}/polls` | `report:read:list_webinar_polls:admin` | no |
| `zoom.get_webinar_qa_report` | `GET /report/webinars/{webinarId}/qa` | `report:read:webinar_qna:admin` | no |
| `zoom.get_webinar_survey_report` | `GET /report/webinars/{webinarId}/survey` | `report:read:webinar_survey:admin` | no |
| `zoom.get_telephone_report` | `GET /report/telephone` | `report:read:telephone:admin` | no |
| `zoom.get_cloud_recording_report` | `GET /report/cloud_recording` | `report:read:admin` | no |
| `zoom.get_operation_logs_report` | `GET /report/operationlogs` | `report:read:operation_logs:admin` | no |
| `zoom.get_sign_in_activity_report` | `GET /report/activities` | `report:read:user_activities:admin` | no |
| `zoom.get_billing_report` | `GET /report/billing` | `report:read:billing:admin` | no |
| `zoom.get_billing_invoices_report` | `GET /report/billing/invoices` | `report:read:billing_invoice:admin` | no |
| `zoom.get_upcoming_events_report` | `GET /report/upcoming_events` | `report:read:upcoming_meetings_webinars:admin` | no |
| `zoom.get_history_meetings_report` | `GET /report/history_meetings` | `report:read:list_history_meetings:admin` | no |
| `zoom.get_meeting_activities_report` | `GET /report/meeting_activities` | `report:read:meeting_activity_log:admin` | no |
| `zoom.get_disclaimer_report` | `GET /report/disclaimer` | `report:read:disclaimer:admin` | no |
| `zoom.get_remote_support_report` | `GET /report/remote_support` | `report:read:remote_support:admin` | no |

#### Dashboards

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_dashboard_meetings` | `GET /metrics/meetings` | `dashboard:read:list_meetings:admin` | no |
| `zoom.list_dashboard_webinars` | `GET /metrics/webinars` | `dashboard:read:list_webinars:admin` | no |
| `zoom.get_dashboard_meeting` | `GET /metrics/meetings/{meetingId}` | `dashboard:read:meeting:admin` | no |
| `zoom.list_dashboard_meeting_participants` | `GET /metrics/meetings/{meetingId}/participants` | `dashboard:read:list_meeting_participants:admin` | no |
| `zoom.list_dashboard_meeting_participants_qos` | `GET /metrics/meetings/{meetingId}/participants/qos` | `dashboard:read:list_meeting_participants_qos:admin` | no |
| `zoom.get_dashboard_meeting_participant_qos` | `GET /metrics/meetings/{meetingId}/participants/{participantId}/qos` | `dashboard:read:meeting_participant_qos:admin` | no |
| `zoom.get_dashboard_meeting_feedback` | `GET /metrics/meetings/{meetingId}/participants/satisfaction` | `dashboard:read:post_meeting_feedback:admin` | no |
| `zoom.get_dashboard_meeting_sharing` | `GET /metrics/meetings/{meetingId}/participants/sharing` | `dashboard:read:meeting_sharing:admin` | no |
| `zoom.get_dashboard_webinar` | `GET /metrics/webinars/{webinarId}` | `dashboard:read:webinar:admin` | no |
| `zoom.list_dashboard_webinar_participants` | `GET /metrics/webinars/{webinarId}/participants` | `dashboard:read:list_webinar_participants:admin` | no |
| `zoom.list_dashboard_webinar_participants_qos` | `GET /metrics/webinars/{webinarId}/participants/qos` | `dashboard:read:list_webinar_participants_qos:admin` | no |
| `zoom.get_dashboard_webinar_participant_qos` | `GET /metrics/webinars/{webinarId}/participants/{participantId}/qos` | `dashboard:read:webinar_participant_qos:admin` | no |
| `zoom.get_dashboard_webinar_feedback` | `GET /metrics/webinars/{webinarId}/participants/satisfaction` | `dashboard:read:post_webinar_feedback:admin` | no |
| `zoom.get_dashboard_webinar_sharing` | `GET /metrics/webinars/{webinarId}/participants/sharing` | `dashboard:read:webinar_sharing:admin` | no |
| `zoom.list_dashboard_zoom_rooms` | `GET /metrics/zoomrooms` | `dashboard:read:list_zoomrooms:admin` | no |
| `zoom.get_dashboard_zoom_room` | `GET /metrics/zoomrooms/{zoomroomId}` | `dashboard:read:zoomroom:admin` | no |
| `zoom.get_top_zoom_room_issues` | `GET /metrics/zoomrooms/issues` | `dashboard:read:issues_zoomroom:admin` | no |
| `zoom.list_top_zoom_rooms_with_issues` | `GET /metrics/issues/zoomrooms` | `dashboard:read:list_zoomrooms:admin` | no |
| `zoom.get_zoom_room_issues` | `GET /metrics/issues/zoomrooms/{zoomroomId}` | `dashboard:read:issues_zoomroom:admin` | no |
| `zoom.get_crc_port_usage` | `GET /metrics/crc` | `dashboard:read:crc_port_usage:admin` | no |
| `zoom.get_chat_metrics` | `GET /metrics/chat` | `dashboard:read:chat:admin` | no |
| `zoom.list_client_feedback` | `GET /metrics/client/feedback` | `dashboard:read:list_meetings_feedback:admin` | no |
| `zoom.get_client_feedback_details` | `GET /metrics/client/feedback/{feedbackId}` | `dashboard:read:meeting_feedback:admin` | no |
| `zoom.list_client_satisfaction` | `GET /metrics/client/satisfaction` | `dashboard:read:meeting_survey:admin` | no |
| `zoom.list_client_versions` | `GET /metrics/client_versions` | `dashboard:read:client_versions:admin` | no |
| `zoom.get_meeting_quality_scores` | `GET /metrics/quality` | `dashboard:read:meeting_quality_score:admin` | no |
| `zoom.get_ai_adoption` | `GET /metrics/ai/adoption` | `dashboard:read:ai_adoption:admin` | no |
| `zoom.get_ai_kpis` | `GET /metrics/ai/kpis` | `dashboard:read:ai_kpi:admin` | no |
| `zoom.get_ai_usage_details` | `GET /metrics/ai/usage/details` | `dashboard:read:ai_usage_details:admin` | no |
| `zoom.get_ai_usage_trend` | `GET /metrics/ai/usage/trend` | `dashboard:read:ai_usage_trend:admin` | no |
| `zoom.get_ai_companion_roi_kpis` | `GET /metrics/aic/roi/kpis` | `dashboard:read:aic_roi_kpi:admin` | no |
| `zoom.get_ai_companion_summary_usage` | `GET /metrics/aic/roi/meeting_summary_usage` | `dashboard:read:aic_roi_meeting_summary_usage:admin` | no |

#### Account settings, roles, SSO, information barriers, data requests, surveys

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.get_account_settings` | `GET /accounts/me/settings` | `account:read:settings:admin` | no |
| `zoom.update_account_settings` | `PATCH /accounts/me/settings` | `account:update:settings:admin` | yes |
| `zoom.update_account_lock_settings` | `PATCH /accounts/me/lock_settings` | `account:update:lock_settings:admin` | yes |
| `zoom.update_account_owner` | `PUT /accounts/me/owner` | `account:update:owner:admin` | yes |
| `zoom.delete_account_virtual_backgrounds` | `DELETE /accounts/me/settings/virtual_backgrounds` | `account:delete:virtual_background_files:admin` | yes |
| `zoom.list_roles` | `GET /roles` | `role:read:list_roles:admin` | no |
| `zoom.create_role` | `POST /roles` | `role:write:role:admin` | yes |
| `zoom.get_role` | `GET /roles/{roleId}` | `role:read:role:admin` | no |
| `zoom.update_role` | `PATCH /roles/{roleId}` | `role:update:role:admin` | yes |
| `zoom.delete_role` | `DELETE /roles/{roleId}` | `role:delete:role:admin` | yes |
| `zoom.list_role_members` | `GET /roles/{roleId}/members` | `role:read:list_members:admin` | no |
| `zoom.assign_role_members` | `POST /roles/{roleId}/members` | `role:write:member:admin` | yes |
| `zoom.unassign_role_member` | `DELETE /roles/{roleId}/members/{memberId}` | `role:delete:member:admin` | yes |
| `zoom.get_sso_capabilities` | `GET /sso/capabilities` | `sso:read:capabilities:admin` | no |
| `zoom.list_sso_configurations` | `GET /sso/configurations` | `sso:read:config:admin` | no |
| `zoom.create_sso_configuration` | `POST /sso/configurations` | `sso:write:config:admin` | yes |
| `zoom.get_sso_configuration` | `GET /sso/configurations/{config_id}` | `sso:read:config:admin` | no |
| `zoom.update_sso_configuration` | `PATCH /sso/configurations/{config_id}` | `sso:update:config:admin` | yes |
| `zoom.delete_sso_configuration` | `DELETE /sso/configurations/{config_id}` | `sso:delete:config:admin` | yes |
| `zoom.update_sso_configuration_status` | `PATCH /sso/configurations/{config_id}/status` | `sso:update:config_status:admin` | yes |
| `zoom.list_sso_certificates` | `GET /sso/configurations/{config_id}/certificates` | `sso:read:certificate:admin` | no |
| `zoom.create_sso_certificate` | `POST /sso/configurations/{config_id}/certificates` | `sso:write:certificate:admin` | yes |
| `zoom.update_sso_certificate` | `PATCH /sso/configurations/{config_id}/certificates/{certificate_id}` | `sso:update:certificate:admin` | yes |
| `zoom.delete_sso_certificate` | `DELETE /sso/configurations/{config_id}/certificates/{certificate_id}` | `sso:delete:certificate:admin` | yes |
| `zoom.get_sso_mapping` | `GET /sso/configurations/{config_id}/mapping` | `sso:read:mapping:admin` | no |
| `zoom.update_sso_mapping` | `PATCH /sso/configurations/{config_id}/mapping` | `sso:update:mapping:admin` | yes |
| `zoom.list_sso_login_logs` | `GET /sso/login_logs` | `sso:read:list_login_logs:admin` | no |
| `zoom.get_sso_login_log` | `GET /sso/login_logs/{tracking_id}` | `sso:read:login_log:admin` | no |
| `zoom.get_sso_settings` | `GET /sso/settings` | `sso:read:settings:admin` | no |
| `zoom.update_sso_settings` | `PATCH /sso/settings` | `sso:update:settings:admin` | yes |
| `zoom.get_sso_status` | `GET /sso/status` | `sso:read:status:admin` | no |
| `zoom.update_sso_status` | `PATCH /sso/status` | `sso:update:status:admin` | yes |
| `zoom.list_information_barrier_policies` | `GET /information_barriers/policies` | `information_barrier:read:list_policies:admin` | no |
| `zoom.create_information_barrier_policy` | `POST /information_barriers/policies` | `information_barrier:write:policy:admin` | yes |
| `zoom.get_information_barrier_policy` | `GET /information_barriers/policies/{policyId}` | `information_barrier:read:policy:admin` | no |
| `zoom.update_information_barrier_policy` | `PATCH /information_barriers/policies/{policyId}` | `information_barrier:update:policy:admin` | yes |
| `zoom.delete_information_barrier_policy` | `DELETE /information_barriers/policies/{policyId}` | `information_barrier:delete:policy:admin` | yes |
| `zoom.list_data_requests` | `GET /data_requests/requests` | `data_request:read:history:admin` | no |
| `zoom.create_data_request` | `POST /data_requests/requests` | `data_request:write:request:admin` | yes |
| `zoom.list_data_request_files` | `GET /data_requests/requests/{requestId}` | `data_request:read:download:admin` | no |
| `zoom.get_data_request_file_url` | `GET /data_requests/files/{fileId}/url` | `data_request:read:download:admin` | no |
| `zoom.cancel_data_request` | `DELETE /data_requests/requests/{requestId}` | `data_request:delete:request:admin` | yes |
| `zoom.list_managed_surveys` | `GET /surveys` | `survey_management:read:list_surveys:admin` | no |
| `zoom.get_managed_survey` | `GET /surveys/{surveyId}` | `survey_management:read:survey:admin` | no |
| `zoom.list_managed_survey_instances` | `GET /surveys/{surveyId}/instances` | `survey_management:read:list_survey_instances:admin` | no |
| `zoom.list_managed_survey_answers` | `GET /surveys/{surveyId}/answers` | `survey_management:read:list_survey_answers:admin` | no |
| `zoom.list_channel_survey_instances` | `GET /surveys/channels/{channelId}/instances` | `survey_management:read:list_survey_instances:admin` | no |

#### Archiving, in-meeting controls, webinar branding, tracking fields

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_archived_files` | `GET /archive_files` | `archiving:read:list_archived_files:admin` | no |
| `zoom.list_archive_download_audit` | `GET /archive_files/download_audit` | `recording:read:admin` | no |
| `zoom.get_archived_file_statistics` | `GET /archive_files/statistics` | `archiving:read:archived_file_statistics:admin` | no |
| `zoom.update_archived_file_auto_delete` | `PATCH /archive_files/{fileId}` | `archiving:update:archived_file_auto_delete_status:admin` | yes |
| `zoom.get_meeting_archived_files` | `GET /past_meetings/{meetingUUID}/archive_files` | `archiving:read:archived_files:admin` | no |
| `zoom.delete_meeting_archived_files` | `DELETE /past_meetings/{meetingUUID}/archive_files` | `archiving:delete:archived_files:admin` | yes |
| `zoom.add_meeting_app` | `POST /meetings/{meetingId}/open_apps` | `meeting:write:open_app:admin` | yes |
| `zoom.delete_meeting_app` | `DELETE /meetings/{meetingId}/open_apps` | `meeting:delete:open_app:admin` | yes |
| `zoom.delete_live_meeting_message` | `DELETE /live_meetings/{meetingId}/chat/messages/{messageId}` | `meeting:delete:live_meeting_chat_message:admin` | yes |
| `zoom.update_live_meeting_message` | `PATCH /live_meetings/{meetingId}/chat/messages/{messageId}` | `meeting:update:live_meeting_chat_message:admin` | yes |
| `zoom.control_live_meeting` | `PATCH /live_meetings/{meetingId}/events` | `meeting:update:in_meeting_controls:admin` | yes |
| `zoom.update_live_meeting_rtms_app_status` | `PATCH /live_meetings/{meetingId}/rtms_app/status` | `meeting:update:participant_rtms_app_status:admin` | yes |
| `zoom.delete_live_webinar_message` | `DELETE /live_webinars/{webinarId}/chat/messages/{messageId}` | `webinar:delete:live_webinar_chat_message:admin` | yes |
| `zoom.batch_create_meeting_polls` | `POST /meetings/{meetingId}/batch_polls` | `meeting:write:batch_polls:admin` | yes |
| `zoom.get_webinar_branding` | `GET /webinars/{webinarId}/branding` | `webinar:read:branding:admin` | no |
| `zoom.create_webinar_name_tag` | `POST /webinars/{webinarId}/branding/name_tags` | `webinar:write:branding_name_tag:admin` | yes |
| `zoom.delete_webinar_name_tags` | `DELETE /webinars/{webinarId}/branding/name_tags` | `webinar:delete:branding_name_tag:admin` | yes |
| `zoom.update_webinar_name_tag` | `PATCH /webinars/{webinarId}/branding/name_tags/{nameTagId}` | `webinar:update:branding_name_tag:admin` | yes |
| `zoom.delete_webinar_virtual_backgrounds` | `DELETE /webinars/{webinarId}/branding/virtual_backgrounds` | `webinar:delete:branding_virtual_background:admin` | yes |
| `zoom.set_webinar_default_virtual_background` | `PATCH /webinars/{webinarId}/branding/virtual_backgrounds` | `webinar:update:branding_virtual_background:admin` | yes |
| `zoom.delete_webinar_wallpaper` | `DELETE /webinars/{webinarId}/branding/wallpaper` | `webinar:delete:branding_wallpaper:admin` | yes |
| `zoom.list_tracking_fields` | `GET /tracking_fields` | `tracking_field:read:list_tracking_fields:admin` | no |
| `zoom.create_tracking_field` | `POST /tracking_fields` | `tracking_field:write:tracking_field:admin` | yes |
| `zoom.get_tracking_field` | `GET /tracking_fields/{fieldId}` | `tracking_field:read:tracking_field:admin` | no |
| `zoom.update_tracking_field` | `PATCH /tracking_fields/{fieldId}` | `tracking_field:update:tracking_field:admin` | yes |
| `zoom.delete_tracking_field` | `DELETE /tracking_fields/{fieldId}` | `tracking_field:delete:tracking_field:admin` | yes |

#### User features, PAC, and TSP accounts

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.bulk_update_user_features` | `POST /users/features` | `user:write:feature:admin` | yes |
| `zoom.get_meeting_template` | `GET /users/{userId}/meeting_templates/{meetingTemplateId}` | `user:read:admin` | no |
| `zoom.delete_user_picture` | `DELETE /users/{userId}/picture` | `user:write:admin` | yes |
| `zoom.get_user_sensitive_label_settings` | `GET /users/{userId}/settings/sensitive_label` | `user:read:settings:admin` | no |
| `zoom.delete_user_virtual_backgrounds` | `DELETE /users/{userId}/settings/virtual_backgrounds` | `user:delete:virtual_background_files:admin` | yes |
| `zoom.revoke_user_sso_token` | `DELETE /users/{userId}/token` | `user:delete:token:admin` | yes |
| `zoom.list_user_pac_accounts` | `GET /users/{userId}/pac` | `pac:read:list_pac_accounts:admin` | no |
| `zoom.get_account_tsp` | `GET /tsp` | `tsp:read:tsp:admin` | no |
| `zoom.update_account_tsp` | `PATCH /tsp` | `tsp:update:tsp:admin` | yes |
| `zoom.list_user_tsp_accounts` | `GET /users/{userId}/tsp` | `tsp:read:list_tsp_accounts:admin` | no |
| `zoom.add_user_tsp_account` | `POST /users/{userId}/tsp` | `tsp:write:tsp_account:admin` | yes |
| `zoom.get_user_tsp_account` | `GET /users/{userId}/tsp/{tspId}` | `tsp:read:tsp_account:admin` | no |
| `zoom.update_user_tsp_account` | `PATCH /users/{userId}/tsp/{tspId}` | `tsp:update:tsp_account:admin` | yes |
| `zoom.delete_user_tsp_account` | `DELETE /users/{userId}/tsp/{tspId}` | `tsp:delete:tsp_account:admin` | yes |
| `zoom.update_user_tsp_settings` | `PATCH /users/{userId}/tsp/settings` | `tsp:update:tsp_settings:admin` | yes |

#### Devices, H.323 devices, and SIP phones

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_devices` | `GET /devices` | `device:read:admin` | no |
| `zoom.add_device` | `POST /devices` | `device:write:admin` | yes |
| `zoom.get_device` | `GET /devices/{deviceId}` | `device:read:admin` | no |
| `zoom.update_device` | `PATCH /devices/{deviceId}` | `device:write:admin` | yes |
| `zoom.delete_device` | `DELETE /devices/{deviceId}` | `device:write:admin` | yes |
| `zoom.assign_device_to_group` | `PATCH /devices/{deviceId}/assign_group` | `device:write:group:admin` | yes |
| `zoom.update_device_assignment` | `PATCH /devices/{deviceId}/assignment` | `device:update:zdm_device_assignment:admin` | yes |
| `zoom.list_device_groups` | `GET /devices/groups` | `device:read:list_groups:admin` | no |
| `zoom.assign_phone_appliance` | `POST /devices/zpa/assignment` | `device:write:zpa_device:admin` | yes |
| `zoom.get_phone_appliance_settings` | `GET /devices/zpa/settings` | `device:read:user_setting:admin` | no |
| `zoom.upgrade_phone_appliances` | `POST /devices/zpa/upgrade` | `device:write:zpa_os_app:admin` | yes |
| `zoom.delete_phone_appliance` | `DELETE /devices/zpa/vendors/{vendor}/mac_addresses/{macAddress}` | `device:delete:zpa_device:admin` | yes |
| `zoom.list_phone_appliance_versions` | `GET /devices/zpa/zdm_groups/{zdmGroupId}/versions` | `device:read:list_zpa_versions:admin` | no |
| `zoom.list_h323_devices` | `GET /h323/devices` | `h323_device:read:list_devices:admin` | no |
| `zoom.create_h323_device` | `POST /h323/devices` | `h323_device:write:device:admin` | yes |
| `zoom.update_h323_device` | `PATCH /h323/devices/{deviceId}` | `h323_device:update:device:admin` | yes |
| `zoom.delete_h323_device` | `DELETE /h323/devices/{deviceId}` | `h323_device:delete:device:admin` | yes |
| `zoom.list_sip_phones` | `GET /sip_phones/phones` | `sip_phone:read:list_sip_phones:admin` | no |
| `zoom.create_sip_phone` | `POST /sip_phones/phones` | `sip_phone:write:sip_phone:admin` | yes |
| `zoom.update_sip_phone` | `PATCH /sip_phones/phones/{phoneId}` | `sip_phone:update:sip_phone:admin` | yes |
| `zoom.delete_sip_phone` | `DELETE /sip_phones/phones/{phoneId}` | `sip_phone:delete:sip_phone:admin` | yes |

#### Team Chat

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_channel_mention_groups` | `GET /chat/channels/{channelId}/mention_group` | `team_chat:read:mention_group:admin` | no |
| `zoom.create_channel_mention_group` | `POST /chat/channels/{channelId}/mention_group` | `team_chat:write:mention_group:admin` | yes |
| `zoom.delete_channel_mention_group` | `DELETE /chat/channels/{channelId}/mention_group/{mentionGroupId}` | `team_chat:delete:mention_group:admin` | yes |
| `zoom.update_channel_mention_group` | `PATCH /chat/channels/{channelId}/mention_group/{mentionGroupId}` | `team_chat:update:mention_group:admin` | yes |
| `zoom.list_mention_group_members` | `GET /chat/channels/{channelId}/mention_group/{mentionGroupId}/members` | `team_chat:read:mention_group:admin` | no |
| `zoom.add_mention_group_members` | `POST /chat/channels/{channelId}/mention_group/{mentionGroupId}/members` | `team_chat:update:mention_group:admin` | yes |
| `zoom.remove_mention_group_members` | `DELETE /chat/channels/{channelId}/mention_group/{mentionGroupId}/members` | `team_chat:update:mention_group:admin` | yes |
| `zoom.list_chat_channel_activity_logs` | `GET /chat/activities/channels` | `team_chat:read:list_channel_activity_logs:admin` | no |
| `zoom.archive_chat_channels` | `PATCH /chat/channels/events` | `team_chat:update:archive_channels:admin` | yes |
| `zoom.get_chat_channel` | `GET /chat/channels/{channelId}` | `team_chat:read:channel:admin` | no |
| `zoom.delete_chat_channel` | `DELETE /chat/channels/{channelId}` | `team_chat:delete:channel:admin` | yes |
| `zoom.update_chat_channel` | `PATCH /chat/channels/{channelId}` | `team_chat:update:channel:admin` | yes |
| `zoom.list_chat_channel_members` | `GET /chat/channels/{channelId}/members` | `team_chat:read:list_members:admin` | no |
| `zoom.invite_chat_channel_members` | `POST /chat/channels/{channelId}/members` | `team_chat:write:members:admin` | yes |
| `zoom.remove_chat_channel_members` | `DELETE /chat/channels/{channelId}/members` | `team_chat:delete:batch_members:admin` | yes |
| `zoom.list_chat_channel_member_groups` | `GET /chat/channels/{channelId}/members/groups` | `team_chat:read:list_groups:admin` | no |
| `zoom.invite_chat_channel_member_groups` | `POST /chat/channels/{channelId}/members/groups` | `team_chat:write:groups:admin` | yes |
| `zoom.remove_chat_channel_member_group` | `DELETE /chat/channels/{channelId}/members/groups/{groupId}` | `team_chat:delete:group:admin` | yes |
| `zoom.join_chat_channel` | `POST /chat/channels/{channelId}/members/me` | `team_chat:write:member` | yes |
| `zoom.leave_chat_channel` | `DELETE /chat/channels/{channelId}/members/me` | `team_chat:delete:member:admin` | yes |
| `zoom.remove_chat_channel_member` | `DELETE /chat/channels/{channelId}/members/{identifier}` | `team_chat:delete:member:admin` | yes |
| `zoom.list_user_chat_channels` | `GET /chat/users/{userId}/channels` | `team_chat:read:list_user_channels:admin` | no |
| `zoom.create_chat_channel` | `POST /chat/users/{userId}/channels` | `team_chat:write:user_channel:admin` | yes |
| `zoom.delete_user_chat_channels` | `DELETE /chat/users/{userId}/channels` | `team_chat:delete:channels:admin` | yes |
| `zoom.add_chat_session_tab` | `POST /zoomchat/chat_sessions/{chat_session_id}/tabs` | `zoom_chat:write:chat_tab` | yes |
| `zoom.remove_chat_session_tab` | `DELETE /zoomchat/chat_sessions/{chat_session_id}/tabs/{tab_id}` | `zoom_chat:delete:chat_tab` | yes |
| `zoom.update_chat_session_tab` | `PATCH /zoomchat/chat_sessions/{chat_session_id}/tabs/{tab_id}` | `zoom_chat:update:chat_tab` | yes |
| `zoom.list_account_chat_channels` | `GET /chat/channels` | `team_chat:read:list_channels:admin` | no |
| `zoom.search_chat_channels` | `POST /chat/channels/search` | `team_chat:write:search_channels:admin` | no |
| `zoom.list_chat_channel_activities` | `GET /chat/channels/{channelId}/activities` | `team_chat:read:list_channel_activity_logs:admin` | no |
| `zoom.assign_chat_channel_owner` | `PATCH /chat/channels/{channelId}/owner/{identifier}` | `team_chat:update:channel_owner:admin` | yes |
| `zoom.get_chat_channel_retention` | `GET /chat/channels/{channelId}/retention` | `team_chat:read:retention:admin` | no |
| `zoom.update_chat_channel_retention` | `PATCH /chat/channels/{channelId}/retention` | `team_chat:update:retention:admin` | yes |
| `zoom.get_user_chat_channel` | `GET /chat/users/{userId}/channels/{channelId}` | `team_chat:read:user_channel:admin` | no |
| `zoom.delete_user_chat_channel` | `DELETE /chat/users/{userId}/channels/{channelId}` | `team_chat:delete:user_channel:admin` | yes |
| `zoom.update_user_chat_channel` | `PATCH /chat/users/{userId}/channels/{channelId}` | `team_chat:update:user_channel:admin` | yes |
| `zoom.list_chat_channel_admins` | `GET /chat/users/{userId}/channels/{channelId}/admins` | `team_chat:read:list_administrators:admin` | no |
| `zoom.promote_chat_channel_admins` | `POST /chat/users/{userId}/channels/{channelId}/admins` | `team_chat:write:administrator:admin` | yes |
| `zoom.demote_chat_channel_admins` | `DELETE /chat/users/{userId}/channels/{channelId}/admins` | `team_chat:delete:batch_administrators:admin` | yes |
| `zoom.list_user_chat_channel_members` | `GET /chat/users/{userId}/channels/{channelId}/members` | `team_chat:read:list_members:admin` | no |
| `zoom.invite_user_chat_channel_members` | `POST /chat/users/{userId}/channels/{channelId}/members` | `team_chat:write:members:admin` | yes |
| `zoom.remove_user_chat_channel_members` | `DELETE /chat/users/{userId}/channels/{channelId}/members` | `team_chat:delete:member:admin` | yes |
| `zoom.remove_user_chat_channel_member` | `DELETE /chat/users/{userId}/channels/{channelId}/members/{identifier}` | `team_chat:delete:member:admin` | yes |
| `zoom.list_custom_emojis` | `GET /chat/emoji` | `team_chat:read:list_custom_emojis:admin` | no |
| `zoom.delete_custom_emoji` | `DELETE /chat/emoji/{fileId}` | `team_chat:delete:custom_emoji:admin` | yes |
| `zoom.list_external_chat_accounts` | `GET /zoomchat/external_connections/accounts` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.list_external_account_channels` | `GET /zoomchat/external_connections/accounts/{external_account_ref}/channels` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.list_external_account_direct_chats` | `GET /zoomchat/external_connections/accounts/{external_account_ref}/direct_chats` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.list_external_chat_users` | `GET /zoomchat/external_connections/external_users` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.list_external_user_channels` | `GET /zoomchat/external_connections/external_users/{member_id}/channels` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.list_external_user_direct_chats` | `GET /zoomchat/external_connections/external_users/{member_id}/direct_chats` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.list_internal_chat_users_with_external` | `GET /zoomchat/external_connections/internal_users` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.list_internal_user_external_channels` | `GET /zoomchat/external_connections/internal_users/{user_id}/channels` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.list_internal_user_external_direct_chats` | `GET /zoomchat/external_connections/internal_users/{user_id}/direct_chats` | `zoom_chat:read:list_external_connections:admin` | no |
| `zoom.get_chat_file` | `GET /chat/files/{fileId}` | `team_chat:read:file:admin` | no |
| `zoom.delete_chat_file` | `DELETE /chat/files/{fileId}` | `team_chat:delete:file:admin` | yes |
| `zoom.pin_chat_channel_message` | `PATCH /chat/channel/message/events` | `team_chat:update:pin_message` | yes |
| `zoom.list_pinned_chat_messages` | `GET /chat/channels/{channelId}/pinned` | `team_chat:read:list_pinned_messages` | no |
| `zoom.get_forwarded_chat_message` | `GET /chat/forwarded_message/{forwardId}` | `team_chat:read:user_message:admin` | no |
| `zoom.list_chat_bookmarks` | `GET /chat/messages/bookmarks` | `team_chat:read:list_bookmarks` | no |
| `zoom.update_chat_bookmark` | `PATCH /chat/messages/bookmarks` | `team_chat:update:bookmark` | yes |
| `zoom.list_scheduled_chat_messages` | `GET /chat/messages/schedule` | `team_chat:read:list_scheduled_messages` | no |
| `zoom.delete_scheduled_chat_message` | `DELETE /chat/messages/schedule/{draftId}` | `team_chat:delete:scheduled_message` | yes |
| `zoom.list_chat_messages` | `GET /chat/users/{userId}/messages` | `team_chat:read:list_user_messages:admin` | no |
| `zoom.send_chat_message` | `POST /chat/users/{userId}/messages` | `team_chat:write:user_message:admin` | yes |
| `zoom.get_chat_message` | `GET /chat/users/{userId}/messages/{messageId}` | `team_chat:read:user_message:admin` | no |
| `zoom.update_chat_message` | `PUT /chat/users/{userId}/messages/{messageId}` | `team_chat:update:user_message:admin` | yes |
| `zoom.delete_chat_message` | `DELETE /chat/users/{userId}/messages/{messageId}` | `team_chat:delete:user_message:admin` | yes |
| `zoom.react_to_chat_message` | `PATCH /chat/users/{userId}/messages/{messageId}/emoji_reactions` | `team_chat:update:message_emoji:admin` | yes |
| `zoom.mark_chat_message` | `PATCH /chat/users/{userId}/messages/{messageId}/status` | `team_chat:update:message_status:admin` | yes |
| `zoom.get_chat_message_thread` | `GET /chat/users/{userId}/messages/{messageId}/thread` | `team_chat:read:thread_message:admin` | no |
| `zoom.migrate_chat_channel_members` | `POST /chat/migration/channels/{channelId}/members` | `team_chat:write:migrate_channel_members:admin` | yes |
| `zoom.migrate_chat_channel_tab` | `POST /chat/migration/channels/{channelId}/tabs` | `team_chat:write:migrate_channel_tab:admin` | yes |
| `zoom.delete_migrated_chat_channel_tab` | `DELETE /chat/migration/channels/{channelId}/tabs` | `team_chat:delete:channel_tab:admin` | yes |
| `zoom.migrate_chat_reactions` | `POST /chat/migration/emoji_reactions` | `team_chat:write:migrate_chat_message_reactions:admin` | yes |
| `zoom.get_migrated_chat_channel_ids` | `GET /chat/migration/mappings/channels` | `team_chat:read:migrated_channels:admin` | no |
| `zoom.get_migrated_chat_user_ids` | `GET /chat/migration/mappings/users` | `team_chat:read:migrated_users:admin` | no |
| `zoom.migrate_chat_messages` | `POST /chat/migration/messages` | `team_chat:write:migrate_chat_messages:admin` | yes |
| `zoom.migrate_shared_space` | `POST /chat/migration/spaces` | `team_chat:write:migrate_shared_spaces:admin` | yes |
| `zoom.migrate_chat_channel` | `POST /chat/migration/users/{identifier}/channels` | `team_chat:write:migrate_a_chat_channel:admin` | yes |
| `zoom.create_chat_reminder` | `POST /chat/messages/{messageId}/reminder` | `team_chat:write:reminder` | yes |
| `zoom.delete_chat_reminder` | `DELETE /chat/messages/{messageId}/reminder` | `team_chat:delete:reminder` | yes |
| `zoom.list_chat_reminders` | `GET /chat/reminder` | `team_chat:read:list_reminders` | no |
| `zoom.star_chat_session` | `PATCH /chat/users/{userId}/events` | `team_chat:update:chat_control:admin` | yes |
| `zoom.list_chat_sessions` | `GET /chat/users/{userId}/sessions` | `team_chat:read:list_user_sessions:admin` | no |
| `zoom.list_chat_contacts` | `GET /chat/users/me/contacts` | `team_chat:read:list_contacts` | no |
| `zoom.get_chat_contact` | `GET /chat/users/me/contacts/{identifier}` | `team_chat:read:contact` | no |
| `zoom.search_company_contacts` | `GET /contacts` | `contact:read:list_contacts:admin` | no |
| `zoom.create_personal_contact` | `POST /contacts/user/{user_id}/personal` | `zoom_chat:write:personal_contact:admin` | yes |
| `zoom.delete_personal_contact` | `DELETE /contacts/user/{user_id}/personal/{contact_id}` | `zoom_chat:delete:personal_contact:admin` | yes |
| `zoom.update_personal_contact` | `PATCH /contacts/user/{user_id}/personal/{contact_id}` | `zoom_chat:update:personal_contact:admin` | yes |
| `zoom.list_im_groups` | `GET /im/groups` | `contact_group:read:list_groups:admin` | no |
| `zoom.create_im_group` | `POST /im/groups` | `contact_group:write:group:admin` | yes |
| `zoom.get_im_group` | `GET /im/groups/{groupId}` | `contact_group:read:group:admin` | no |
| `zoom.delete_im_group` | `DELETE /im/groups/{groupId}` | `contact_group:delete:group:admin` | yes |
| `zoom.update_im_group` | `PATCH /im/groups/{groupId}` | `contact_group:update:group:admin` | yes |
| `zoom.list_im_group_members` | `GET /im/groups/{groupId}/members` | `contact_group:read:list_members:admin` | no |
| `zoom.add_im_group_members` | `POST /im/groups/{groupId}/members` | `contact_group:write:member:admin` | yes |
| `zoom.delete_im_group_member` | `DELETE /im/groups/{groupId}/members/{memberId}` | `contact_group:delete:member:admin` | yes |
| `zoom.send_chat_contact_invitation` | `POST /chat/users/{userId}/invitations` | `team_chat:write:contact_information:admin` | yes |
| `zoom.list_legal_hold_matters` | `GET /chat/legalhold/matters` | `team_chat:read:list_legal_hold_matters:admin` | no |
| `zoom.create_legal_hold_matter` | `POST /chat/legalhold/matters` | `team_chat:write:legal_hold_matter:admin` | yes |
| `zoom.delete_legal_hold_matter` | `DELETE /chat/legalhold/matters/{matterId}` | `team_chat:delete:legal_hold_matter:admin` | yes |
| `zoom.update_legal_hold_matter` | `PATCH /chat/legalhold/matters/{matterId}` | `team_chat:update:legal_hold_matter:admin` | yes |
| `zoom.list_legal_hold_files` | `GET /chat/legalhold/matters/{matterId}/files` | `team_chat:read:list_legal_hold_matter_files:admin` | no |
| `zoom.get_chat_sessions_report` | `GET /report/chat/sessions` | `report:read:list_chat_sessions:admin` | no |
| `zoom.get_chat_messages_report` | `GET /report/chat/sessions/{sessionId}` | `report:read:chat_session:admin` | no |
| `zoom.list_shared_spaces` | `GET /chat/spaces` | `team_chat:read:list_shared_spaces:admin` | no |
| `zoom.create_shared_space` | `POST /chat/spaces` | `team_chat:write:shared_space:admin` | yes |
| `zoom.get_shared_space` | `GET /chat/spaces/{spaceId}` | `team_chat:read:shared_space:admin` | no |
| `zoom.delete_shared_space` | `DELETE /chat/spaces/{spaceId}` | `team_chat:delete:shared_space:admin` | yes |
| `zoom.update_shared_space` | `PATCH /chat/spaces/{spaceId}` | `team_chat:update:shared_space:admin` | yes |
| `zoom.promote_shared_space_admins` | `POST /chat/spaces/{spaceId}/admins` | `team_chat:write:shared_space_administrators:admin` | yes |
| `zoom.demote_shared_space_admins` | `DELETE /chat/spaces/{spaceId}/admins` | `team_chat:delete:shared_space_administrators:admin` | yes |
| `zoom.list_shared_space_channels` | `GET /chat/spaces/{spaceId}/channels` | `team_chat:read:list_shared_space_channels:admin` | no |
| `zoom.move_shared_space_channels` | `PATCH /chat/spaces/{spaceId}/channels` | `team_chat:update:shared_space_channels` | yes |
| `zoom.list_shared_space_members` | `GET /chat/spaces/{spaceId}/members` | `team_chat:read:list_shared_space_members:admin` | no |
| `zoom.add_shared_space_members` | `POST /chat/spaces/{spaceId}/members` | `team_chat:write:shared_space_members:admin` | yes |
| `zoom.remove_shared_space_members` | `DELETE /chat/spaces/{spaceId}/members` | `team_chat:delete:shared_space_members:admin` | yes |
| `zoom.transfer_shared_space_owner` | `PATCH /chat/spaces/{spaceId}/owner` | `team_chat:update:shared_space_owner:admin` | yes |

#### Zoom Mail

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_mail_drafts` | `GET /emails/mailboxes/{email}/drafts` | `email:read:list_drafts:admin` | no |
| `zoom.create_mail_draft` | `POST /emails/mailboxes/{email}/drafts` | `email:write:draft:admin` | yes |
| `zoom.send_mail_draft` | `POST /emails/mailboxes/{email}/drafts/send` | `email:write:send_draft:admin` | yes |
| `zoom.get_mail_draft` | `GET /emails/mailboxes/{email}/drafts/{draftId}` | `email:read:draft:admin` | no |
| `zoom.update_mail_draft` | `PUT /emails/mailboxes/{email}/drafts/{draftId}` | `email:update:draft:admin` | yes |
| `zoom.delete_mail_draft` | `DELETE /emails/mailboxes/{email}/drafts/{draftId}` | `email:delete:draft:admin` | yes |
| `zoom.list_mail_history` | `GET /emails/mailboxes/{email}/history` | `email:read:history:admin` | no |
| `zoom.list_mail_labels` | `GET /emails/mailboxes/{email}/labels` | `email:read:list_labels:admin` | no |
| `zoom.create_mail_label` | `POST /emails/mailboxes/{email}/labels` | `email:write:label:admin` | yes |
| `zoom.get_mail_label` | `GET /emails/mailboxes/{email}/labels/{labelId}` | `email:read:label:admin` | no |
| `zoom.replace_mail_label` | `PUT /emails/mailboxes/{email}/labels/{labelId}` | `email:update:label:admin` | yes |
| `zoom.delete_mail_label` | `DELETE /emails/mailboxes/{email}/labels/{labelId}` | `email:delete:label:admin` | yes |
| `zoom.update_mail_label` | `PATCH /emails/mailboxes/{email}/labels/{labelId}` | `email:update:label:admin` | yes |
| `zoom.get_mailbox_profile` | `GET /emails/mailboxes/{email}/profile` | `email:read:profile:admin` | no |
| `zoom.list_mail_messages` | `GET /emails/mailboxes/{email}/messages` | `email:read:list_msgs:admin` | no |
| `zoom.create_mail_message` | `POST /emails/mailboxes/{email}/messages` | `email:write:msg:admin` | yes |
| `zoom.batch_delete_mail_messages` | `POST /emails/mailboxes/{email}/messages/batchDelete` | `email:write:batch_delete_msgs:admin` | yes |
| `zoom.batch_modify_mail_messages` | `POST /emails/mailboxes/{email}/messages/batchModify` | `email:write:batch_modify_msgs:admin` | yes |
| `zoom.send_mail_message` | `POST /emails/mailboxes/{email}/messages/send` | `email:write:send_msg:admin` | yes |
| `zoom.get_mail_message` | `GET /emails/mailboxes/{email}/messages/{messageId}` | `email:read:msg:admin` | no |
| `zoom.delete_mail_message` | `DELETE /emails/mailboxes/{email}/messages/{messageId}` | `email:delete:msg:admin` | yes |
| `zoom.modify_mail_message` | `POST /emails/mailboxes/{email}/messages/{messageId}/modify` | `email:write:modify_msg:admin` | yes |
| `zoom.trash_mail_message` | `POST /emails/mailboxes/{email}/messages/{messageId}/trash` | `email:write:trash_msg:admin` | yes |
| `zoom.untrash_mail_message` | `POST /emails/mailboxes/{email}/messages/{messageId}/untrash` | `email:write:untrash_msg:admin` | yes |
| `zoom.get_mail_attachment` | `GET /emails/mailboxes/{email}/messages/{messageId}/attachments/{attachmentId}` | `email:read:attachment:admin` | no |
| `zoom.get_mail_vacation_setting` | `GET /emails/mailboxes/{email}/settings/vacation` | `email:read:setting_vacation:admin` | no |
| `zoom.update_mail_vacation_setting` | `PUT /emails/mailboxes/{email}/settings/vacation` | `email:update:setting_vacation:admin` | yes |
| `zoom.list_mail_delegates` | `GET /emails/mailboxes/{email}/settings/delegates` | `email:read:list_setting_delegates:admin` | no |
| `zoom.add_mail_delegate` | `POST /emails/mailboxes/{email}/settings/delegates` | `email:write:setting_delegate:admin` | yes |
| `zoom.get_mail_delegate` | `GET /emails/mailboxes/{email}/settings/delegates/{delegateEmail}` | `email:read:setting_delegate:admin` | no |
| `zoom.remove_mail_delegate` | `DELETE /emails/mailboxes/{email}/settings/delegates/{delegateEmail}` | `email:delete:setting_delegate:admin` | yes |
| `zoom.list_mail_filters` | `GET /emails/mailboxes/{email}/settings/filters` | `email:read:list_setting_filters:admin` | no |
| `zoom.create_mail_filter` | `POST /emails/mailboxes/{email}/settings/filters` | `email:write:setting_filter:admin` | yes |
| `zoom.get_mail_filter` | `GET /emails/mailboxes/{email}/settings/filters/{filterId}` | `email:read:setting_filter:admin` | no |
| `zoom.delete_mail_filter` | `DELETE /emails/mailboxes/{email}/settings/filters/{filterId}` | `email:delete:setting_filter:admin` | yes |
| `zoom.list_mail_threads` | `GET /emails/mailboxes/{email}/threads` | `email:read:list_threads:admin` | no |
| `zoom.get_mail_thread` | `GET /emails/mailboxes/{email}/threads/{threadId}` | `email:read:thread:admin` | no |
| `zoom.delete_mail_thread` | `DELETE /emails/mailboxes/{email}/threads/{threadId}` | `email:delete:thread:admin` | yes |
| `zoom.modify_mail_thread` | `POST /emails/mailboxes/{email}/threads/{threadId}/modify` | `email:write:thread:admin` | yes |
| `zoom.trash_mail_thread` | `POST /emails/mailboxes/{email}/threads/{threadId}/trash` | `email:write:trash_thread:admin` | yes |
| `zoom.untrash_mail_thread` | `POST /emails/mailboxes/{email}/threads/{threadId}/untrash` | `email:write:untrash_thread:admin` | yes |

#### Zoom Calendar

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_calendar_acl` | `GET /calendars/{calId}/acl` | `calendar:read:list_acl:admin` | no |
| `zoom.create_calendar_acl` | `POST /calendars/{calId}/acl` | `calendar:write:acl:admin` | yes |
| `zoom.get_calendar_acl` | `GET /calendars/{calId}/acl/{aclId}` | `calendar:read:acl:admin` | no |
| `zoom.delete_calendar_acl` | `DELETE /calendars/{calId}/acl/{aclId}` | `calendar:delete:acl:admin` | yes |
| `zoom.update_calendar_acl` | `PATCH /calendars/{calId}/acl/{aclId}` | `calendar:update:acl:admin` | yes |
| `zoom.list_calendar_list` | `GET /calendars/users/{userIdentifier}/calendarList` | `calendar:read:list_calendar_lists` | no |
| `zoom.add_calendar_list_entry` | `POST /calendars/users/{userIdentifier}/calendarList` | `calendar:write:calendar_list` | yes |
| `zoom.get_calendar_list_entry` | `GET /calendars/users/{userIdentifier}/calendarList/{calendarId}` | `calendar:read:calendar_list` | no |
| `zoom.remove_calendar_list_entry` | `DELETE /calendars/users/{userIdentifier}/calendarList/{calendarId}` | `calendar:delete:calendar_list` | yes |
| `zoom.update_calendar_list_entry` | `PATCH /calendars/users/{userIdentifier}/calendarList/{calendarId}` | `calendar:update:calendar_list` | yes |
| `zoom.create_calendar` | `POST /calendars` | `calendar:write:calendar:admin` | yes |
| `zoom.get_calendar` | `GET /calendars/{calId}` | `calendar:read:calendar:admin` | no |
| `zoom.delete_calendar` | `DELETE /calendars/{calId}` | `calendar:delete:calendar:admin` | yes |
| `zoom.update_calendar` | `PATCH /calendars/{calId}` | `calendar:update:calendar:admin` | yes |
| `zoom.get_calendar_colors` | `GET /calendars/colors` | `calendar:read:color:admin` | no |
| `zoom.list_calendar_events` | `GET /calendars/{calId}/events` | `calendar:read:list_events:admin` | no |
| `zoom.create_calendar_event` | `POST /calendars/{calId}/events` | `calendar:write:event:admin` | yes |
| `zoom.import_calendar_event` | `POST /calendars/{calId}/events/import` | `calendar:write:import_event:admin` | yes |
| `zoom.quick_add_calendar_event` | `POST /calendars/{calId}/events/quickAdd` | `calendar:write:quick_add_event:admin` | yes |
| `zoom.get_calendar_event` | `GET /calendars/{calId}/events/{eventId}` | `calendar:read:event:admin` | no |
| `zoom.delete_calendar_event` | `DELETE /calendars/{calId}/events/{eventId}` | `calendar:delete:event:admin` | yes |
| `zoom.update_calendar_event` | `PATCH /calendars/{calId}/events/{eventId}` | `calendar:update:event:admin` | yes |
| `zoom.list_calendar_event_instances` | `GET /calendars/{calId}/events/{eventId}/instances` | `calendar:read:instance_event:admin` | no |
| `zoom.move_calendar_event` | `POST /calendars/{calId}/events/{eventId}/move` | `calendar:write:move_event:admin` | yes |
| `zoom.query_calendar_free_busy` | `POST /calendars/freeBusy` | `calendar:read:list_events:admin` | no |
| `zoom.list_calendar_settings` | `GET /calendars/users/{userIdentifier}/settings` | `calendar:read:list_settings` | no |
| `zoom.get_calendar_setting` | `GET /calendars/users/{userIdentifier}/settings/{settingId}` | `calendar:read:setting` | no |
| `zoom.update_calendar_setting` | `PATCH /calendars/users/{userIdentifier}/settings/{settingId}` | `calendar:update:setting:admin` | yes |

#### Whiteboard

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_whiteboard_sessions` | `GET /whiteboards/sessions` | `whiteboard:read:list_sessions:admin` | no |
| `zoom.list_whiteboard_session_activities` | `GET /whiteboards/sessions/{seesionId}` | `whiteboard:read:session:admin` | no |
| `zoom.list_whiteboard_classification_labels` | `GET /whiteboards/classification_labels` | `whiteboard:read:list_classification_labels:admin` | no |
| `zoom.create_whiteboard_classification_label` | `POST /whiteboards/classification_labels` | `whiteboard:write:classification_labels:admin` | yes |
| `zoom.get_whiteboard_classification_label` | `GET /whiteboards/classification_labels/{classificationId}` | `whiteboard:read:classification_labels:admin` | no |
| `zoom.delete_whiteboard_classification_label` | `DELETE /whiteboards/classification_labels/{classificationId}` | `whiteboard:delete:classification_labels:admin` | yes |
| `zoom.update_whiteboard_classification_label` | `PATCH /whiteboards/classification_labels/{classificationId}` | `whiteboard:update:classification_labels:admin` | yes |
| `zoom.apply_whiteboard_classification` | `PUT /whiteboards/{whiteboardId}/classification` | `whiteboard:update:whiteboard_classification:admin` | yes |
| `zoom.remove_whiteboard_classification` | `DELETE /whiteboards/{whiteboardId}/classification` | `whiteboard:delete:whiteboard_classification:admin` | yes |
| `zoom.list_whiteboard_collaborators` | `GET /whiteboards/{whiteboardId}/collaborator` | `whiteboard:read:list_collaborators:admin` | no |
| `zoom.share_whiteboard` | `POST /whiteboards/{whiteboardId}/collaborator` | `whiteboard:write:collaborator:admin` | yes |
| `zoom.update_whiteboard_collaborators` | `PATCH /whiteboards/{whiteboardId}/collaborator` | `whiteboard:update:collaborator:admin` | yes |
| `zoom.remove_whiteboard_collaborator` | `DELETE /whiteboards/{whiteboardId}/collaborator/{collaboratorId}` | `whiteboard:delete:collaborator:admin` | yes |
| `zoom.get_whiteboard_content` | `GET /whiteboards/{whiteboardId}/content` | `whiteboard:read:content` | no |
| `zoom.save_whiteboard_content` | `POST /whiteboards/{whiteboardId}/content` | `whiteboard:write:content` | yes |
| `zoom.delete_whiteboard_content` | `DELETE /whiteboards/{whiteboardId}/content` | `whiteboard:delete:content` | yes |
| `zoom.list_whiteboards` | `GET /whiteboards` | `whiteboard:read:list_whiteboards:admin` | no |
| `zoom.create_whiteboard` | `POST /whiteboards` | `whiteboard:write:whiteboard` | yes |
| `zoom.get_whiteboard` | `GET /whiteboards/{whiteboardId}` | `whiteboard:read:whiteboard:admin` | no |
| `zoom.update_whiteboard` | `PUT /whiteboards/{whiteboardId}` | `whiteboard:update:whiteboard:admin` | yes |
| `zoom.delete_whiteboard` | `DELETE /whiteboards/{whiteboardId}` | `whiteboard:delete:whiteboard:admin` | yes |
| `zoom.create_whiteboard_export` | `POST /whiteboards/export` | `whiteboard:write:export:admin` | yes |
| `zoom.get_whiteboard_export_status` | `GET /whiteboards/export/task/{taskId}/status` | `whiteboard:read:export:admin` | no |
| `zoom.import_whiteboard` | `POST /whiteboards/import` | `whiteboard:write:import:admin` | yes |
| `zoom.get_whiteboard_import_status` | `GET /whiteboards/import/{taskId}/status` | `whiteboard:read:import:admin` | no |
| `zoom.list_whiteboard_projects` | `GET /whiteboards/projects` | `whiteboard:read:list_projects:admin` | no |
| `zoom.create_whiteboard_project` | `POST /whiteboards/projects` | `whiteboard:write:project:admin` | yes |
| `zoom.get_whiteboard_project` | `GET /whiteboards/projects/{projectId}` | `whiteboard:read:project:admin` | no |
| `zoom.delete_whiteboard_project` | `DELETE /whiteboards/projects/{projectId}` | `whiteboard:delete:project:admin` | yes |
| `zoom.update_whiteboard_project` | `PATCH /whiteboards/projects/{projectId}` | `whiteboard:update:project:admin` | yes |
| `zoom.list_whiteboard_project_collaborators` | `GET /whiteboards/projects/{projectId}/collaborators` | `whiteboard:read:project_collaborator:admin` | no |
| `zoom.share_whiteboard_project` | `POST /whiteboards/projects/{projectId}/collaborators` | `whiteboard:write:project_collaborator:admin` | yes |
| `zoom.update_whiteboard_project_collaborators` | `PATCH /whiteboards/projects/{projectId}/collaborators` | `whiteboard:update:project_collaborator:admin` | yes |
| `zoom.remove_whiteboard_project_collaborator` | `DELETE /whiteboards/projects/{projectId}/collaborators/{collaboratorId}` | `whiteboard:delete:project_collaborator:admin` | yes |
| `zoom.list_whiteboard_subprojects` | `GET /whiteboards/projects/{projectId}/subprojects` | `whiteboard:read:subproject:admin` | no |
| `zoom.create_whiteboard_subproject` | `POST /whiteboards/projects/{projectId}/subprojects` | `whiteboard:write:subproject:admin` | yes |
| `zoom.move_whiteboards_to_project` | `POST /whiteboards/projects/{projectId}/whiteboards` | `whiteboard:write:project_whiteboard:admin` | yes |
| `zoom.remove_whiteboards_from_project` | `DELETE /whiteboards/projects/{projectId}/whiteboards` | `whiteboard:delete:project_whiteboard:admin` | yes |
| `zoom.update_whiteboard_share_setting` | `PATCH /whiteboards/{whiteboardId}/share_setting` | `whiteboard:update:share_setting:admin` | yes |

#### Clips

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.list_clips` | `GET /clips` | `clips:read:list_user_clips:admin` | no |
| `zoom.star_clips` | `POST /clips/starred` | `clips:write:star_clips:admin` | yes |
| `zoom.list_clip_collaborators` | `GET /clips/{clipId}/collaborators` | `clips:read:list_collaborator:admin` | no |
| `zoom.share_clip` | `POST /clips/{clipId}/collaborators` | `clips:write:collaborators:admin` | yes |
| `zoom.remove_clip_collaborators` | `DELETE /clips/{clipId}/collaborators` | `clips:delete:collaborators:admin` | yes |
| `zoom.list_clip_comments` | `GET /clips/{clipId}/comments` | `clips:read:list_comments:admin` | no |
| `zoom.delete_clip_comment` | `DELETE /clips/{clipId}/comments/{commentId}` | `clips:delete:comment:admin` | yes |
| `zoom.get_clip` | `GET /clips/{clipId}` | `clips:read:clip:admin` | no |
| `zoom.delete_clip` | `DELETE /clips/{clipId}` | `clips:delete:clip:admin` | yes |
| `zoom.update_clip` | `PATCH /clips/{clipId}` | `clips:update:clip:admin` | yes |
| `zoom.get_clip_chapters` | `GET /clips/{clipId}/chapters` | `clips:read:chapters:admin` | no |
| `zoom.create_clip_chapters` | `POST /clips/{clipId}/chapters` | `clips:write:chapters:admin` | yes |
| `zoom.duplicate_clip` | `POST /clips/{clipId}/duplicate` | `clips:write:duplicate` | yes |
| `zoom.update_clip_share_settings` | `PATCH /clips/{clipId}/share_settings` | `clips:update:share_setting:admin` | yes |
| `zoom.transfer_clips` | `POST /clips/transfers` | `clips:write:transfer_owner:admin` | yes |
| `zoom.get_clip_transfer_status` | `GET /clips/transfers/{taskId}` | `clips:read:transfer_task_status:admin` | no |

#### Scheduler

| Capability | HTTP | Required scope | Destructive |
|---|---|---|---|
| `zoom.get_scheduler_routing_response` | `GET /scheduler/routing/forms/{formId}/response/{responseId}` | `scheduler:read:routing:admin` | no |
| `zoom.list_scheduler_routing_responses` | `GET /scheduler/routing/responses` | `scheduler:read:routing:admin` | no |
| `zoom.get_scheduler_analytics` | `GET /scheduler/analytics` | `scheduler:read:analytics:admin` | no |
| `zoom.list_scheduler_availability` | `GET /scheduler/availability` | `scheduler:read:list_availability:admin` | no |
| `zoom.create_scheduler_availability` | `POST /scheduler/availability` | `scheduler:write:availability:admin` | yes |
| `zoom.get_scheduler_availability` | `GET /scheduler/availability/{availabilityId}` | `scheduler:read:availability:admin` | no |
| `zoom.delete_scheduler_availability` | `DELETE /scheduler/availability/{availabilityId}` | `scheduler:delete:availability:admin` | yes |
| `zoom.update_scheduler_availability` | `PATCH /scheduler/availability/{availabilityId}` | `scheduler:update:availability:admin` | yes |
| `zoom.book_scheduler_slot` | `POST /scheduler/attendee` | `scheduler:write:scheduled_event:admin` | yes |
| `zoom.list_scheduler_events` | `GET /scheduler/events` | `scheduler:read:list_scheduled_events:admin` | no |
| `zoom.get_scheduler_event` | `GET /scheduler/events/{eventId}` | `scheduler:read:scheduled_event:admin` | no |
| `zoom.delete_scheduler_event` | `DELETE /scheduler/events/{eventId}` | `scheduler:delete:scheduled_event:admin` | yes |
| `zoom.update_scheduler_event` | `PATCH /scheduler/events/{eventId}` | `scheduler:update:scheduled_event:admin` | yes |
| `zoom.get_scheduler_event_attendee` | `GET /scheduler/events/{eventId}/attendees/{attendeeId}` | `scheduler:read:scheduled_event_attendee:admin` | no |
| `zoom.list_scheduler_schedules` | `GET /scheduler/schedules` | `scheduler:read:list_schedule:admin` | no |
| `zoom.create_scheduler_schedule` | `POST /scheduler/schedules` | `scheduler:write:insert_schedule:admin` | yes |
| `zoom.get_scheduler_schedule` | `GET /scheduler/schedules/{scheduleId}` | `scheduler:read:get_schedule:admin` | no |
| `zoom.delete_scheduler_schedule` | `DELETE /scheduler/schedules/{scheduleId}` | `scheduler:delete:delete_schedule:admin` | yes |
| `zoom.update_scheduler_schedule` | `PATCH /scheduler/schedules/{scheduleId}` | `scheduler:update:patch_schedule:admin` | yes |
| `zoom.list_scheduler_available_times` | `GET /scheduler/schedules/{scheduleId}/available_times` | `scheduler:read:get_schedule:admin` | no |
| `zoom.create_scheduler_single_use_link` | `POST /scheduler/schedules/single_use_link` | `scheduler:write:single_use_link:admin` | yes |
| `zoom.create_scheduler_share` | `POST /scheduler/shares` | `scheduler:write:share:admin` | yes |
| `zoom.list_scheduler_teams` | `GET /scheduler/teams` | `scheduler:read:get_schedule:admin` | no |
| `zoom.get_scheduler_user` | `GET /scheduler/users/{userId}` | `scheduler:read:user:admin` | no |

### Core capability details

### `zoom.list_meetings`
- **HTTP:** `GET /users/{user_id}/meetings`
- **Schema:** `{user_id default 'me', type: enum[scheduled, live, upcoming, upcoming_meetings, previous_meetings] default scheduled, page_size (1-300, default 30), next_page_token}`
- **Required scopes:** `meeting:read:list_meetings:admin` (or `:master`)

### `zoom.get_meeting`
- **HTTP:** `GET /meetings/{meeting_id}`
- **Schema:** `{meeting_id*}`
- **Required scopes:** `meeting:read:meeting:admin`

### `zoom.create_meeting`
- **HTTP:** `POST /users/{user_id}/meetings`
- **Schema:** `{user_id default 'me', topic, type: enum[1, 2, 3, 8] default 2, start_time (ISO 8601), duration (minutes, default 60), timezone, agenda, password (max 10 chars), waiting_room, auto_recording: enum[local, cloud, none], join_before_host}`
- **type:** 1=instant, 2=scheduled, 3=recurring (no fixed time), 8=recurring (fixed time).
- **Required scopes:** `meeting:write:meeting:admin`

### `zoom.update_meeting`
- **HTTP:** `PATCH /meetings/{meeting_id}`
- **Schema:** `{meeting_id*, topic, type, start_time, duration, timezone, agenda, password, waiting_room, auto_recording, join_before_host, occurrence_id (for recurring instance), settings}` — partial update; pass only fields to change.
- **Required scopes:** `meeting:update:meeting:admin` (granular scope; the older `meeting:write:meeting:admin` still grants during the deprecation window)

### `zoom.delete_meeting`
- **HTTP:** `DELETE /meetings/{meeting_id}`
- **Schema:** `{meeting_id*, occurrence_id, schedule_for_reminder, cancel_meeting_reminder, confirm*: boolean}`
- **Destructive:** yes. Requires `confirm: true`.
- **Required scopes:** `meeting:delete:meeting:admin`

### `zoom.list_users`
- **HTTP:** `GET /users`
- **Schema:** `{status: enum[active, inactive, pending] default active, role_id, page_size (1-300, default 30), next_page_token, include_fields: enum[custom_attributes, host_key]}`
- **Required scopes:** `user:read:list_users:admin`

### `zoom.get_user`
- **HTTP:** `GET /users/{user_id}`
- **Schema:** `{user_id default 'me', login_type, encrypted_email}` — used both as a tool capability and as the canonical verify probe.
- **Required scopes:** `user:read:user:admin`

### `zoom.list_webinars`
- **HTTP:** `GET /users/{user_id}/webinars`
- **Schema:** `{user_id default 'me', type: enum[scheduled, upcoming] default scheduled, page_size (1-300, default 30), next_page_token}`
- **Required scopes:** `webinar:read:list_webinars:admin` — requires a paid Zoom plan with the Webinar add-on; free-tier accounts get 4xx.

### `zoom.list_recordings`
- **HTTP:** `GET /users/{user_id}/recordings`
- **Schema:** `{user_id default 'me', from_date (YYYY-MM-DD; default today minus 1 month), to_date (YYYY-MM-DD; default today), page_size (1-300, default 30), next_page_token}`
- **Required scopes:** `cloud_recording:read:list_user_recordings:admin`
- Returns `{meetings: [{meeting_id, topic, start_time, recording_files: [{recording_type, download_url, play_url, status, recording_start, recording_end}]}]}`.

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `meeting:read:list_meetings:admin` | ✓ | `list_meetings` |
| `meeting:read:meeting:admin` | ✓ | `get_meeting` |
| `meeting:write:meeting:admin` | ✓ | `create_meeting` |
| `meeting:update:meeting:admin` | ✓ | `update_meeting` |
| `meeting:delete:meeting:admin` | ✓ | `delete_meeting` |
| `cloud_recording:read:list_user_recordings:admin` | ✓ | `list_recordings` |
| `user:read:list_users:admin` | ✓ | `list_users` |
| `user:read:user:admin` | ✓ | `get_user` |
| `webinar:read:list_webinars:admin` | — | `list_webinars` (paid Webinar add-on only) |

Every other capability declares its own `:admin` scope (granular, or classic where Zoom documents no granular scope) as a non-default scope option (see the capability index above), so existing installs keep the same consent screen and operators opt in per feature.

`:master` variants exist for cross-account partners; the connector pins `:admin` (account-level). If you're a Zoom partner with master scopes, the adapter will still work — scope strings just differ in the OAuth grant.

## Verify method

**Probe:** `zoom.get_user` with no params (`GET https://api.zoom.us/v2/users/me`). One call, no fallback.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (Zoom Server-to-Server OAuth access tokens are 1h-lived).

**Status mapping:**
- 200 → `verified=true` (cache `account_id` and `type` — account-scoped capabilities like webinars are gated on the user's plan).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (scope reduced or app deauthorized by the account admin).
- 429 → `RATE_LIMITED` (transient; Zoom returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Zoom's scope rename (2024).** Every scope now ends in `:admin` (account-level read/write within the user's account) or `:master` (partner cross-account). Old un-suffixed scopes (`meeting:read`) still grant during a deprecation window but new apps must use the suffixed form. Capabilities pin `:admin`.
- **Three OAuth app types, only one matches here.** User-managed OAuth (this), Server-to-Server OAuth (account-token, no user flow — use `FlowAPIKey`-style with the account credential), and JWT (deprecated June 2023, removed). The provider entry models user-managed OAuth only.
- **`meeting_id` ambiguity.** Zoom IDs come in three flavors: numeric meeting ID (default), UUID (per-occurrence for recurring meetings), and the "personal meeting ID" alias. Schema accepts string; agents resolving recurring instances should use the UUID. Document.
- **`password` is a passcode (max 10 chars).** Required if the user's account has "Require passcode" enabled (most do by default). Adapter doesn't auto-generate; surface 400 from Zoom cleanly.
- **`auto_recording: cloud` requires a paid Zoom plan.** Free accounts silently ignore. Document.
- **Recording-file `download_url`** requires an additional `?access_token=...` query param to actually download — the URL itself returns 401 without it. The adapter returns the bare URL; consumers must append the token.
- **`type=1` (instant) meetings** start immediately and don't reserve a `start_url`. For headless agents wanting a "right now" join link, this is the path.
- **Page tokens are opaque.** Pass `next_page_token` back as-is; no cursor structure to parse.
- **`list_webinars` pages by `next_page_token`.** Zoom's reference lists only the deprecated `page_number` query parameter but tells callers to page with `next_page_token`, which the response returns. The connector sends `next_page_token` and does not expose `page_number`.
- **Bulk deletes carry a body.** `delete_whiteboard_content` (`object_ids`), `remove_whiteboards_from_project` (`whiteboard_ids`) and `delete_migrated_chat_channel_tab` (`tab_id`) send a JSON body on `DELETE`, as Zoom requires. `remove_chat_channel_members` and `demote_chat_channel_admins` reject calls with no IDs before sending.
- **Path segments are escaped.** Every ID is URL-encoded before it is placed in the path. Meeting and webinar UUIDs that start with `/` or contain `//` are double-encoded, as Zoom requires.
- **Credential fields are scrubbed.** `get_meeting_livestream` / `get_webinar_livestream` drop `stream_key`; `get_meeting_recordings` drops `download_access_token`.
- **Credential-issuing endpoints are not exposed.** ZAK, join tokens (`/token`, `/jointoken/*`) and password changes are left out on purpose.
- **Webinar capabilities need the Webinar add-on**, AI Companion summaries need AI Companion enabled, and recording registrants need on-demand recordings.
- **Contact groups, devices, reports and a few user endpoints use classic scopes.** Zoom documents no granular scope for them, so those capabilities pin the classic `:admin` scope (`contact_group:read:admin`, `device:read:admin`, `report:read:admin`, `user:read:admin`, `user:write:admin`).
- **More credential fields are scrubbed.** `get_user_tsp_account` and `list_user_tsp_accounts` drop `leader_pin`; `list_user_pac_accounts` drops `participant_password` and `listen_only_password`.
- **SIP dialing URIs are not exposed.** `POST /meetings/{meetingId}/sip_dialing` and `POST /webinars/{webinarId}/sip_dialing` return a join URI with the passcode baked in, so they are left out with the join token endpoints.
- **Two scopes are assumed.** Zoom lists no scope for `GET /archive_files/download_audit` or `GET /users/{userId}/settings/sensitive_label`; the capabilities use `recording:read:admin` and `user:read:settings:admin`.
- **SIP phone passwords are write only.** `create_sip_phone` and `update_sip_phone` send the SIP password; `create_sip_phone` and `list_sip_phones` drop `password` from the response.
- **Account endpoints target `me`.** `/accounts/{accountId}/...` calls use `me`; other account IDs need partner `:master` scopes, which this connector does not hold.
- **Master-only account endpoints are not exposed.** Zoom documents only a `:master` scope for `GET /accounts/{accountId}/lock_settings`, `GET /accounts/{accountId}/managed_domains`, `GET /accounts/{accountId}/trusted_domains` and `GET`/`PATCH /accounts/{accountId}/settings/registration`. `update_account_lock_settings` has an `:admin` scope and is covered. Use `get_account_settings` to read the current setting values, and the group registration settings capabilities for registration.
- **Team Chat file transfer is not exposed.** Chat file and custom emoji uploads are multipart requests on `fileapi.zoom.us`, and legal hold downloads are binary zips; the connector keeps to JSON on `api.zoom.us`. `get_chat_file` returns file metadata.
- **Legacy IM chat is not exposed.** `POST /im/users/me/chat/messages` only has the classic `imchat:write` scope; use `send_chat_message`. IM directory groups are covered.
- **Chat migration endpoints are admin only.** The `migrate_*` capabilities import history from another chat platform; Zoom may require the migration feature on the account.
- **Zoom Mail and Calendar use camelCase on the wire.** Capability parameters are snake_case and are renamed to Zoom's names (`max_results` to `maxResults`, `page_token` to `pageToken`). Their list responses are returned as Zoom sends them, with `nextPageToken`.
- **Whiteboard and Clips binaries are not exposed.** File imports, exports and clip downloads are multipart uploads or binary streams. Export and import status calls are covered so a caller can follow the task.
- **No webhook surface yet** in this connector; Zoom emits webhooks on every meeting event but the adapter doesn't subscribe.

## Roadmap

- **Zoom Phone, Zoom Rooms, Zoom Events, Contact Center and Docs** use separate API products and scope families. They are not covered yet.
