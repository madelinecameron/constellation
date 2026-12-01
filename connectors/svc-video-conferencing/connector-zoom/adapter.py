"""Zoom provider adapter — pure business logic, no gRPC/proto imports."""

from typing import Any, Iterable, Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)


def _seg(value: Any) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="@")


def _uuid_seg(value: Any) -> str:
    """Zoom requires double-encoding UUIDs that start with '/' or contain '//'."""
    text = str(value)
    if text.startswith("/") or "//" in text:
        text = quote(text, safe="")
    return _seg(text)


def _require(params: dict, key: str) -> Any:
    value = params.get(key)
    if value is None or value == "" or value == []:
        raise ExecutionError(BAD_REQUEST, f"{key} is required")
    return value


def _query_value(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


class ZoomAdapter:
    def __init__(
        self,
        base_url: str = "https://api.zoom.us/v2",
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url
        self._http_factory = lambda: HTTPClient(base_url=base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "zoom.get_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "zoom.list_meetings": self._list_meetings,
            "zoom.get_meeting": self._get_meeting,
            "zoom.create_meeting": self._create_meeting,
            "zoom.update_meeting": self._update_meeting,
            "zoom.delete_meeting": self._delete_meeting,
            "zoom.list_recordings": self._list_recordings,
            "zoom.list_users": self._list_users,
            "zoom.get_user": self._get_user,
            "zoom.list_webinars": self._list_webinars,
            "zoom.list_upcoming_meetings": self._list_upcoming_meetings,
            "zoom.update_meeting_status": self._update_meeting_status,
            "zoom.get_meeting_invitation": self._get_meeting_invitation,
            "zoom.create_meeting_invite_links": self._create_meeting_invite_links,
            "zoom.get_past_meeting": self._get_past_meeting,
            "zoom.list_past_meeting_instances": self._list_past_meeting_instances,
            "zoom.list_past_meeting_participants": self._list_past_meeting_participants,
            "zoom.get_past_meeting_qa": self._get_past_meeting_qa,
            "zoom.get_past_meeting_poll_results": self._get_past_meeting_poll_results,
            "zoom.list_meeting_templates": self._list_meeting_templates,
            "zoom.create_meeting_template": self._create_meeting_template,
            "zoom.list_meeting_registrants": self._list_meeting_registrants,
            "zoom.add_meeting_registrant": self._add_meeting_registrant,
            "zoom.get_meeting_registrant": self._get_meeting_registrant,
            "zoom.delete_meeting_registrant": self._delete_meeting_registrant,
            "zoom.update_meeting_registrant_status": self._update_meeting_registrant_status,
            "zoom.batch_add_meeting_registrants": self._batch_add_meeting_registrants,
            "zoom.list_meeting_registration_questions": self._list_meeting_registration_questions,
            "zoom.update_meeting_registration_questions": self._update_meeting_registration_questions,
            "zoom.list_meeting_polls": self._list_meeting_polls,
            "zoom.create_meeting_poll": self._create_meeting_poll,
            "zoom.get_meeting_poll": self._get_meeting_poll,
            "zoom.update_meeting_poll": self._update_meeting_poll,
            "zoom.delete_meeting_poll": self._delete_meeting_poll,
            "zoom.get_meeting_survey": self._get_meeting_survey,
            "zoom.update_meeting_survey": self._update_meeting_survey,
            "zoom.delete_meeting_survey": self._delete_meeting_survey,
            "zoom.get_meeting_livestream": self._get_meeting_livestream,
            "zoom.update_meeting_livestream": self._update_meeting_livestream,
            "zoom.update_meeting_livestream_status": self._update_meeting_livestream_status,
            "zoom.list_meeting_summaries": self._list_meeting_summaries,
            "zoom.list_account_meeting_summaries": self._list_account_meeting_summaries,
            "zoom.get_meeting_summary": self._get_meeting_summary,
            "zoom.delete_meeting_summary": self._delete_meeting_summary,
            "zoom.get_meeting_transcript": self._get_meeting_transcript,
            "zoom.delete_meeting_transcript": self._delete_meeting_transcript,
            "zoom.get_meeting_recordings": self._get_meeting_recordings,
            "zoom.delete_meeting_recordings": self._delete_meeting_recordings,
            "zoom.delete_recording_file": self._delete_recording_file,
            "zoom.recover_meeting_recordings": self._recover_meeting_recordings,
            "zoom.recover_recording_file": self._recover_recording_file,
            "zoom.get_recording_settings": self._get_recording_settings,
            "zoom.update_recording_settings": self._update_recording_settings,
            "zoom.get_recording_analytics_summary": self._get_recording_analytics_summary,
            "zoom.get_recording_analytics_details": self._get_recording_analytics_details,
            "zoom.list_recording_registrants": self._list_recording_registrants,
            "zoom.add_recording_registrant": self._add_recording_registrant,
            "zoom.update_recording_registrant_status": self._update_recording_registrant_status,
            "zoom.get_recording_registration_questions": self._get_recording_registration_questions,
            "zoom.update_recording_registration_questions": self._update_recording_registration_questions,
            "zoom.create_webinar": self._create_webinar,
            "zoom.get_webinar": self._get_webinar,
            "zoom.update_webinar": self._update_webinar,
            "zoom.delete_webinar": self._delete_webinar,
            "zoom.end_webinar": self._end_webinar,
            "zoom.list_webinar_registrants": self._list_webinar_registrants,
            "zoom.add_webinar_registrant": self._add_webinar_registrant,
            "zoom.get_webinar_registrant": self._get_webinar_registrant,
            "zoom.delete_webinar_registrant": self._delete_webinar_registrant,
            "zoom.update_webinar_registrant_status": self._update_webinar_registrant_status,
            "zoom.batch_add_webinar_registrants": self._batch_add_webinar_registrants,
            "zoom.list_webinar_registration_questions": self._list_webinar_registration_questions,
            "zoom.update_webinar_registration_questions": self._update_webinar_registration_questions,
            "zoom.list_webinar_panelists": self._list_webinar_panelists,
            "zoom.add_webinar_panelists": self._add_webinar_panelists,
            "zoom.remove_webinar_panelist": self._remove_webinar_panelist,
            "zoom.remove_all_webinar_panelists": self._remove_all_webinar_panelists,
            "zoom.list_webinar_polls": self._list_webinar_polls,
            "zoom.create_webinar_poll": self._create_webinar_poll,
            "zoom.get_webinar_poll": self._get_webinar_poll,
            "zoom.update_webinar_poll": self._update_webinar_poll,
            "zoom.delete_webinar_poll": self._delete_webinar_poll,
            "zoom.get_webinar_survey": self._get_webinar_survey,
            "zoom.update_webinar_survey": self._update_webinar_survey,
            "zoom.delete_webinar_survey": self._delete_webinar_survey,
            "zoom.get_webinar_livestream": self._get_webinar_livestream,
            "zoom.update_webinar_livestream": self._update_webinar_livestream,
            "zoom.update_webinar_livestream_status": self._update_webinar_livestream_status,
            "zoom.create_webinar_invite_links": self._create_webinar_invite_links,
            "zoom.list_webinar_tracking_sources": self._list_webinar_tracking_sources,
            "zoom.list_webinar_templates": self._list_webinar_templates,
            "zoom.create_webinar_template": self._create_webinar_template,
            "zoom.list_past_webinar_instances": self._list_past_webinar_instances,
            "zoom.list_past_webinar_participants": self._list_past_webinar_participants,
            "zoom.list_webinar_absentees": self._list_webinar_absentees,
            "zoom.get_past_webinar_poll_results": self._get_past_webinar_poll_results,
            "zoom.get_past_webinar_qa": self._get_past_webinar_qa,
            "zoom.create_user": self._create_user,
            "zoom.update_user": self._update_user,
            "zoom.delete_user": self._delete_user,
            "zoom.update_user_status": self._update_user_status,
            "zoom.update_user_email": self._update_user_email,
            "zoom.check_user_email": self._check_user_email,
            "zoom.check_vanity_name": self._check_vanity_name,
            "zoom.get_user_summary": self._get_user_summary,
            "zoom.get_user_settings": self._get_user_settings,
            "zoom.update_user_settings": self._update_user_settings,
            "zoom.get_user_permissions": self._get_user_permissions,
            "zoom.get_meeting_summary_templates": self._get_meeting_summary_templates,
            "zoom.list_user_assistants": self._list_user_assistants,
            "zoom.add_user_assistants": self._add_user_assistants,
            "zoom.delete_user_assistant": self._delete_user_assistant,
            "zoom.delete_all_user_assistants": self._delete_all_user_assistants,
            "zoom.list_user_schedulers": self._list_user_schedulers,
            "zoom.delete_user_scheduler": self._delete_user_scheduler,
            "zoom.delete_all_user_schedulers": self._delete_all_user_schedulers,
            "zoom.get_user_presence_status": self._get_user_presence_status,
            "zoom.update_user_presence_status": self._update_user_presence_status,
            "zoom.list_collaboration_devices": self._list_collaboration_devices,
            "zoom.get_collaboration_device": self._get_collaboration_device,
            "zoom.list_groups": self._list_groups,
            "zoom.create_group": self._create_group,
            "zoom.get_group": self._get_group,
            "zoom.update_group": self._update_group,
            "zoom.delete_group": self._delete_group,
            "zoom.list_group_admins": self._list_group_admins,
            "zoom.add_group_admins": self._add_group_admins,
            "zoom.delete_group_admin": self._delete_group_admin,
            "zoom.list_group_channels": self._list_group_channels,
            "zoom.get_group_lock_settings": self._get_group_lock_settings,
            "zoom.update_group_lock_settings": self._update_group_lock_settings,
            "zoom.list_group_members": self._list_group_members,
            "zoom.add_group_members": self._add_group_members,
            "zoom.delete_group_member": self._delete_group_member,
            "zoom.update_group_member": self._update_group_member,
            "zoom.get_group_settings": self._get_group_settings,
            "zoom.update_group_settings": self._update_group_settings,
            "zoom.get_group_registration_settings": self._get_group_registration_settings,
            "zoom.update_group_registration_settings": self._update_group_registration_settings,
            "zoom.delete_group_virtual_backgrounds": self._delete_group_virtual_backgrounds,
            "zoom.list_divisions": self._list_divisions,
            "zoom.create_division": self._create_division,
            "zoom.get_division": self._get_division,
            "zoom.update_division": self._update_division,
            "zoom.delete_division": self._delete_division,
            "zoom.list_division_members": self._list_division_members,
            "zoom.assign_division_members": self._assign_division_members,
            "zoom.list_contact_groups": self._list_contact_groups,
            "zoom.create_contact_group": self._create_contact_group,
            "zoom.get_contact_group": self._get_contact_group,
            "zoom.update_contact_group": self._update_contact_group,
            "zoom.delete_contact_group": self._delete_contact_group,
            "zoom.list_contact_group_members": self._list_contact_group_members,
            "zoom.add_contact_group_members": self._add_contact_group_members,
            "zoom.remove_contact_group_members": self._remove_contact_group_members,
            "zoom.get_daily_usage_report": self._get_daily_usage_report,
            "zoom.get_active_hosts_report": self._get_active_hosts_report,
            "zoom.list_user_meeting_reports": self._list_user_meeting_reports,
            "zoom.get_meeting_report": self._get_meeting_report,
            "zoom.list_meeting_report_participants": self._list_meeting_report_participants,
            "zoom.get_meeting_poll_report": self._get_meeting_poll_report,
            "zoom.get_meeting_qa_report": self._get_meeting_qa_report,
            "zoom.get_meeting_survey_report": self._get_meeting_survey_report,
            "zoom.get_webinar_report": self._get_webinar_report,
            "zoom.list_webinar_report_participants": self._list_webinar_report_participants,
            "zoom.get_webinar_poll_report": self._get_webinar_poll_report,
            "zoom.get_webinar_qa_report": self._get_webinar_qa_report,
            "zoom.get_webinar_survey_report": self._get_webinar_survey_report,
            "zoom.get_telephone_report": self._get_telephone_report,
            "zoom.get_cloud_recording_report": self._get_cloud_recording_report,
            "zoom.get_operation_logs_report": self._get_operation_logs_report,
            "zoom.get_sign_in_activity_report": self._get_sign_in_activity_report,
            "zoom.get_billing_report": self._get_billing_report,
            "zoom.get_billing_invoices_report": self._get_billing_invoices_report,
            "zoom.get_upcoming_events_report": self._get_upcoming_events_report,
            "zoom.get_history_meetings_report": self._get_history_meetings_report,
            "zoom.get_meeting_activities_report": self._get_meeting_activities_report,
            "zoom.get_disclaimer_report": self._get_disclaimer_report,
            "zoom.get_remote_support_report": self._get_remote_support_report,
            "zoom.list_dashboard_meetings": self._list_dashboard_meetings,
            "zoom.list_dashboard_webinars": self._list_dashboard_webinars,
            "zoom.get_dashboard_meeting": self._get_dashboard_meeting,
            "zoom.list_dashboard_meeting_participants": self._list_dashboard_meeting_participants,
            "zoom.list_dashboard_meeting_participants_qos": self._list_dashboard_meeting_participants_qos,
            "zoom.get_dashboard_meeting_participant_qos": self._get_dashboard_meeting_participant_qos,
            "zoom.get_dashboard_meeting_feedback": self._get_dashboard_meeting_feedback,
            "zoom.get_dashboard_meeting_sharing": self._get_dashboard_meeting_sharing,
            "zoom.get_dashboard_webinar": self._get_dashboard_webinar,
            "zoom.list_dashboard_webinar_participants": self._list_dashboard_webinar_participants,
            "zoom.list_dashboard_webinar_participants_qos": self._list_dashboard_webinar_participants_qos,
            "zoom.get_dashboard_webinar_participant_qos": self._get_dashboard_webinar_participant_qos,
            "zoom.get_dashboard_webinar_feedback": self._get_dashboard_webinar_feedback,
            "zoom.get_dashboard_webinar_sharing": self._get_dashboard_webinar_sharing,
            "zoom.list_dashboard_zoom_rooms": self._list_dashboard_zoom_rooms,
            "zoom.get_dashboard_zoom_room": self._get_dashboard_zoom_room,
            "zoom.get_top_zoom_room_issues": self._get_top_zoom_room_issues,
            "zoom.list_top_zoom_rooms_with_issues": self._list_top_zoom_rooms_with_issues,
            "zoom.get_zoom_room_issues": self._get_zoom_room_issues,
            "zoom.get_crc_port_usage": self._get_crc_port_usage,
            "zoom.get_chat_metrics": self._get_chat_metrics,
            "zoom.list_client_feedback": self._list_client_feedback,
            "zoom.get_client_feedback_details": self._get_client_feedback_details,
            "zoom.list_client_satisfaction": self._list_client_satisfaction,
            "zoom.list_client_versions": self._list_client_versions,
            "zoom.get_meeting_quality_scores": self._get_meeting_quality_scores,
            "zoom.get_ai_adoption": self._get_ai_adoption,
            "zoom.get_ai_kpis": self._get_ai_kpis,
            "zoom.get_ai_usage_details": self._get_ai_usage_details,
            "zoom.get_ai_usage_trend": self._get_ai_usage_trend,
            "zoom.get_ai_companion_roi_kpis": self._get_ai_companion_roi_kpis,
            "zoom.get_ai_companion_summary_usage": self._get_ai_companion_summary_usage,
            "zoom.get_account_settings": self._get_account_settings,
            "zoom.update_account_settings": self._update_account_settings,
            "zoom.update_account_lock_settings": self._update_account_lock_settings,
            "zoom.update_account_owner": self._update_account_owner,
            "zoom.delete_account_virtual_backgrounds": self._delete_account_virtual_backgrounds,
            "zoom.list_roles": self._list_roles,
            "zoom.create_role": self._create_role,
            "zoom.get_role": self._get_role,
            "zoom.update_role": self._update_role,
            "zoom.delete_role": self._delete_role,
            "zoom.list_role_members": self._list_role_members,
            "zoom.assign_role_members": self._assign_role_members,
            "zoom.unassign_role_member": self._unassign_role_member,
            "zoom.get_sso_capabilities": self._get_sso_capabilities,
            "zoom.list_sso_configurations": self._list_sso_configurations,
            "zoom.create_sso_configuration": self._create_sso_configuration,
            "zoom.get_sso_configuration": self._get_sso_configuration,
            "zoom.update_sso_configuration": self._update_sso_configuration,
            "zoom.delete_sso_configuration": self._delete_sso_configuration,
            "zoom.update_sso_configuration_status": self._update_sso_configuration_status,
            "zoom.list_sso_certificates": self._list_sso_certificates,
            "zoom.create_sso_certificate": self._create_sso_certificate,
            "zoom.update_sso_certificate": self._update_sso_certificate,
            "zoom.delete_sso_certificate": self._delete_sso_certificate,
            "zoom.get_sso_mapping": self._get_sso_mapping,
            "zoom.update_sso_mapping": self._update_sso_mapping,
            "zoom.list_sso_login_logs": self._list_sso_login_logs,
            "zoom.get_sso_login_log": self._get_sso_login_log,
            "zoom.get_sso_settings": self._get_sso_settings,
            "zoom.update_sso_settings": self._update_sso_settings,
            "zoom.get_sso_status": self._get_sso_status,
            "zoom.update_sso_status": self._update_sso_status,
            "zoom.list_information_barrier_policies": self._list_information_barrier_policies,
            "zoom.create_information_barrier_policy": self._create_information_barrier_policy,
            "zoom.get_information_barrier_policy": self._get_information_barrier_policy,
            "zoom.update_information_barrier_policy": self._update_information_barrier_policy,
            "zoom.delete_information_barrier_policy": self._delete_information_barrier_policy,
            "zoom.list_data_requests": self._list_data_requests,
            "zoom.create_data_request": self._create_data_request,
            "zoom.list_data_request_files": self._list_data_request_files,
            "zoom.get_data_request_file_url": self._get_data_request_file_url,
            "zoom.cancel_data_request": self._cancel_data_request,
            "zoom.list_managed_surveys": self._list_managed_surveys,
            "zoom.get_managed_survey": self._get_managed_survey,
            "zoom.list_managed_survey_instances": self._list_managed_survey_instances,
            "zoom.list_managed_survey_answers": self._list_managed_survey_answers,
            "zoom.list_channel_survey_instances": self._list_channel_survey_instances,
            "zoom.list_archived_files": self._list_archived_files,
            "zoom.list_archive_download_audit": self._list_archive_download_audit,
            "zoom.get_archived_file_statistics": self._get_archived_file_statistics,
            "zoom.update_archived_file_auto_delete": self._update_archived_file_auto_delete,
            "zoom.get_meeting_archived_files": self._get_meeting_archived_files,
            "zoom.delete_meeting_archived_files": self._delete_meeting_archived_files,
            "zoom.add_meeting_app": self._add_meeting_app,
            "zoom.delete_meeting_app": self._delete_meeting_app,
            "zoom.delete_live_meeting_message": self._delete_live_meeting_message,
            "zoom.update_live_meeting_message": self._update_live_meeting_message,
            "zoom.control_live_meeting": self._control_live_meeting,
            "zoom.update_live_meeting_rtms_app_status": self._update_live_meeting_rtms_app_status,
            "zoom.delete_live_webinar_message": self._delete_live_webinar_message,
            "zoom.batch_create_meeting_polls": self._batch_create_meeting_polls,
            "zoom.get_webinar_branding": self._get_webinar_branding,
            "zoom.create_webinar_name_tag": self._create_webinar_name_tag,
            "zoom.delete_webinar_name_tags": self._delete_webinar_name_tags,
            "zoom.update_webinar_name_tag": self._update_webinar_name_tag,
            "zoom.delete_webinar_virtual_backgrounds": self._delete_webinar_virtual_backgrounds,
            "zoom.set_webinar_default_virtual_background": self._set_webinar_default_virtual_background,
            "zoom.delete_webinar_wallpaper": self._delete_webinar_wallpaper,
            "zoom.bulk_update_user_features": self._bulk_update_user_features,
            "zoom.get_meeting_template": self._get_meeting_template,
            "zoom.delete_user_picture": self._delete_user_picture,
            "zoom.get_user_sensitive_label_settings": self._get_user_sensitive_label_settings,
            "zoom.delete_user_virtual_backgrounds": self._delete_user_virtual_backgrounds,
            "zoom.revoke_user_sso_token": self._revoke_user_sso_token,
            "zoom.list_user_pac_accounts": self._list_user_pac_accounts,
            "zoom.list_tracking_fields": self._list_tracking_fields,
            "zoom.create_tracking_field": self._create_tracking_field,
            "zoom.get_tracking_field": self._get_tracking_field,
            "zoom.update_tracking_field": self._update_tracking_field,
            "zoom.delete_tracking_field": self._delete_tracking_field,
            "zoom.get_account_tsp": self._get_account_tsp,
            "zoom.update_account_tsp": self._update_account_tsp,
            "zoom.list_user_tsp_accounts": self._list_user_tsp_accounts,
            "zoom.add_user_tsp_account": self._add_user_tsp_account,
            "zoom.get_user_tsp_account": self._get_user_tsp_account,
            "zoom.update_user_tsp_account": self._update_user_tsp_account,
            "zoom.delete_user_tsp_account": self._delete_user_tsp_account,
            "zoom.update_user_tsp_settings": self._update_user_tsp_settings,
            "zoom.list_devices": self._list_devices,
            "zoom.add_device": self._add_device,
            "zoom.get_device": self._get_device,
            "zoom.update_device": self._update_device,
            "zoom.delete_device": self._delete_device,
            "zoom.assign_device_to_group": self._assign_device_to_group,
            "zoom.update_device_assignment": self._update_device_assignment,
            "zoom.list_device_groups": self._list_device_groups,
            "zoom.assign_phone_appliance": self._assign_phone_appliance,
            "zoom.get_phone_appliance_settings": self._get_phone_appliance_settings,
            "zoom.upgrade_phone_appliances": self._upgrade_phone_appliances,
            "zoom.delete_phone_appliance": self._delete_phone_appliance,
            "zoom.list_phone_appliance_versions": self._list_phone_appliance_versions,
            "zoom.list_h323_devices": self._list_h323_devices,
            "zoom.create_h323_device": self._create_h323_device,
            "zoom.update_h323_device": self._update_h323_device,
            "zoom.delete_h323_device": self._delete_h323_device,
            "zoom.list_sip_phones": self._list_sip_phones,
            "zoom.create_sip_phone": self._create_sip_phone,
            "zoom.update_sip_phone": self._update_sip_phone,
            "zoom.delete_sip_phone": self._delete_sip_phone,
            "zoom.list_channel_mention_groups": self._list_channel_mention_groups,
            "zoom.create_channel_mention_group": self._create_channel_mention_group,
            "zoom.delete_channel_mention_group": self._delete_channel_mention_group,
            "zoom.update_channel_mention_group": self._update_channel_mention_group,
            "zoom.list_mention_group_members": self._list_mention_group_members,
            "zoom.add_mention_group_members": self._add_mention_group_members,
            "zoom.remove_mention_group_members": self._remove_mention_group_members,
            "zoom.list_chat_channel_activity_logs": self._list_chat_channel_activity_logs,
            "zoom.archive_chat_channels": self._archive_chat_channels,
            "zoom.get_chat_channel": self._get_chat_channel,
            "zoom.delete_chat_channel": self._delete_chat_channel,
            "zoom.update_chat_channel": self._update_chat_channel,
            "zoom.list_chat_channel_members": self._list_chat_channel_members,
            "zoom.invite_chat_channel_members": self._invite_chat_channel_members,
            "zoom.remove_chat_channel_members": self._remove_chat_channel_members,
            "zoom.list_chat_channel_member_groups": self._list_chat_channel_member_groups,
            "zoom.invite_chat_channel_member_groups": self._invite_chat_channel_member_groups,
            "zoom.remove_chat_channel_member_group": self._remove_chat_channel_member_group,
            "zoom.join_chat_channel": self._join_chat_channel,
            "zoom.leave_chat_channel": self._leave_chat_channel,
            "zoom.remove_chat_channel_member": self._remove_chat_channel_member,
            "zoom.list_user_chat_channels": self._list_user_chat_channels,
            "zoom.create_chat_channel": self._create_chat_channel,
            "zoom.delete_user_chat_channels": self._delete_user_chat_channels,
            "zoom.add_chat_session_tab": self._add_chat_session_tab,
            "zoom.remove_chat_session_tab": self._remove_chat_session_tab,
            "zoom.update_chat_session_tab": self._update_chat_session_tab,
            "zoom.list_account_chat_channels": self._list_account_chat_channels,
            "zoom.search_chat_channels": self._search_chat_channels,
            "zoom.list_chat_channel_activities": self._list_chat_channel_activities,
            "zoom.assign_chat_channel_owner": self._assign_chat_channel_owner,
            "zoom.get_chat_channel_retention": self._get_chat_channel_retention,
            "zoom.update_chat_channel_retention": self._update_chat_channel_retention,
            "zoom.get_user_chat_channel": self._get_user_chat_channel,
            "zoom.delete_user_chat_channel": self._delete_user_chat_channel,
            "zoom.update_user_chat_channel": self._update_user_chat_channel,
            "zoom.list_chat_channel_admins": self._list_chat_channel_admins,
            "zoom.promote_chat_channel_admins": self._promote_chat_channel_admins,
            "zoom.demote_chat_channel_admins": self._demote_chat_channel_admins,
            "zoom.list_user_chat_channel_members": self._list_user_chat_channel_members,
            "zoom.invite_user_chat_channel_members": self._invite_user_chat_channel_members,
            "zoom.remove_user_chat_channel_members": self._remove_user_chat_channel_members,
            "zoom.remove_user_chat_channel_member": self._remove_user_chat_channel_member,
            "zoom.list_custom_emojis": self._list_custom_emojis,
            "zoom.delete_custom_emoji": self._delete_custom_emoji,
            "zoom.list_external_chat_accounts": self._list_external_chat_accounts,
            "zoom.list_external_account_channels": self._list_external_account_channels,
            "zoom.list_external_account_direct_chats": self._list_external_account_direct_chats,
            "zoom.list_external_chat_users": self._list_external_chat_users,
            "zoom.list_external_user_channels": self._list_external_user_channels,
            "zoom.list_external_user_direct_chats": self._list_external_user_direct_chats,
            "zoom.list_internal_chat_users_with_external": self._list_internal_chat_users_with_external,
            "zoom.list_internal_user_external_channels": self._list_internal_user_external_channels,
            "zoom.list_internal_user_external_direct_chats": self._list_internal_user_external_direct_chats,
            "zoom.get_chat_file": self._get_chat_file,
            "zoom.delete_chat_file": self._delete_chat_file,
            "zoom.pin_chat_channel_message": self._pin_chat_channel_message,
            "zoom.list_pinned_chat_messages": self._list_pinned_chat_messages,
            "zoom.get_forwarded_chat_message": self._get_forwarded_chat_message,
            "zoom.list_chat_bookmarks": self._list_chat_bookmarks,
            "zoom.update_chat_bookmark": self._update_chat_bookmark,
            "zoom.list_scheduled_chat_messages": self._list_scheduled_chat_messages,
            "zoom.delete_scheduled_chat_message": self._delete_scheduled_chat_message,
            "zoom.list_chat_messages": self._list_chat_messages,
            "zoom.send_chat_message": self._send_chat_message,
            "zoom.get_chat_message": self._get_chat_message,
            "zoom.update_chat_message": self._update_chat_message,
            "zoom.delete_chat_message": self._delete_chat_message,
            "zoom.react_to_chat_message": self._react_to_chat_message,
            "zoom.mark_chat_message": self._mark_chat_message,
            "zoom.get_chat_message_thread": self._get_chat_message_thread,
            "zoom.migrate_chat_channel_members": self._migrate_chat_channel_members,
            "zoom.migrate_chat_channel_tab": self._migrate_chat_channel_tab,
            "zoom.delete_migrated_chat_channel_tab": self._delete_migrated_chat_channel_tab,
            "zoom.migrate_chat_reactions": self._migrate_chat_reactions,
            "zoom.get_migrated_chat_channel_ids": self._get_migrated_chat_channel_ids,
            "zoom.get_migrated_chat_user_ids": self._get_migrated_chat_user_ids,
            "zoom.migrate_chat_messages": self._migrate_chat_messages,
            "zoom.migrate_shared_space": self._migrate_shared_space,
            "zoom.migrate_chat_channel": self._migrate_chat_channel,
            "zoom.create_chat_reminder": self._create_chat_reminder,
            "zoom.delete_chat_reminder": self._delete_chat_reminder,
            "zoom.list_chat_reminders": self._list_chat_reminders,
            "zoom.star_chat_session": self._star_chat_session,
            "zoom.list_chat_sessions": self._list_chat_sessions,
            "zoom.list_chat_contacts": self._list_chat_contacts,
            "zoom.get_chat_contact": self._get_chat_contact,
            "zoom.search_company_contacts": self._search_company_contacts,
            "zoom.create_personal_contact": self._create_personal_contact,
            "zoom.delete_personal_contact": self._delete_personal_contact,
            "zoom.update_personal_contact": self._update_personal_contact,
            "zoom.list_im_groups": self._list_im_groups,
            "zoom.create_im_group": self._create_im_group,
            "zoom.get_im_group": self._get_im_group,
            "zoom.delete_im_group": self._delete_im_group,
            "zoom.update_im_group": self._update_im_group,
            "zoom.list_im_group_members": self._list_im_group_members,
            "zoom.add_im_group_members": self._add_im_group_members,
            "zoom.delete_im_group_member": self._delete_im_group_member,
            "zoom.send_chat_contact_invitation": self._send_chat_contact_invitation,
            "zoom.list_legal_hold_matters": self._list_legal_hold_matters,
            "zoom.create_legal_hold_matter": self._create_legal_hold_matter,
            "zoom.delete_legal_hold_matter": self._delete_legal_hold_matter,
            "zoom.update_legal_hold_matter": self._update_legal_hold_matter,
            "zoom.list_legal_hold_files": self._list_legal_hold_files,
            "zoom.get_chat_sessions_report": self._get_chat_sessions_report,
            "zoom.get_chat_messages_report": self._get_chat_messages_report,
            "zoom.list_shared_spaces": self._list_shared_spaces,
            "zoom.create_shared_space": self._create_shared_space,
            "zoom.get_shared_space": self._get_shared_space,
            "zoom.delete_shared_space": self._delete_shared_space,
            "zoom.update_shared_space": self._update_shared_space,
            "zoom.promote_shared_space_admins": self._promote_shared_space_admins,
            "zoom.demote_shared_space_admins": self._demote_shared_space_admins,
            "zoom.list_shared_space_channels": self._list_shared_space_channels,
            "zoom.move_shared_space_channels": self._move_shared_space_channels,
            "zoom.list_shared_space_members": self._list_shared_space_members,
            "zoom.add_shared_space_members": self._add_shared_space_members,
            "zoom.remove_shared_space_members": self._remove_shared_space_members,
            "zoom.transfer_shared_space_owner": self._transfer_shared_space_owner,
            "zoom.list_mail_drafts": self._list_mail_drafts,
            "zoom.create_mail_draft": self._create_mail_draft,
            "zoom.send_mail_draft": self._send_mail_draft,
            "zoom.get_mail_draft": self._get_mail_draft,
            "zoom.update_mail_draft": self._update_mail_draft,
            "zoom.delete_mail_draft": self._delete_mail_draft,
            "zoom.list_mail_history": self._list_mail_history,
            "zoom.list_mail_labels": self._list_mail_labels,
            "zoom.create_mail_label": self._create_mail_label,
            "zoom.get_mail_label": self._get_mail_label,
            "zoom.replace_mail_label": self._replace_mail_label,
            "zoom.delete_mail_label": self._delete_mail_label,
            "zoom.update_mail_label": self._update_mail_label,
            "zoom.get_mailbox_profile": self._get_mailbox_profile,
            "zoom.list_mail_messages": self._list_mail_messages,
            "zoom.create_mail_message": self._create_mail_message,
            "zoom.batch_delete_mail_messages": self._batch_delete_mail_messages,
            "zoom.batch_modify_mail_messages": self._batch_modify_mail_messages,
            "zoom.send_mail_message": self._send_mail_message,
            "zoom.get_mail_message": self._get_mail_message,
            "zoom.delete_mail_message": self._delete_mail_message,
            "zoom.modify_mail_message": self._modify_mail_message,
            "zoom.trash_mail_message": self._trash_mail_message,
            "zoom.untrash_mail_message": self._untrash_mail_message,
            "zoom.get_mail_attachment": self._get_mail_attachment,
            "zoom.get_mail_vacation_setting": self._get_mail_vacation_setting,
            "zoom.update_mail_vacation_setting": self._update_mail_vacation_setting,
            "zoom.list_mail_delegates": self._list_mail_delegates,
            "zoom.add_mail_delegate": self._add_mail_delegate,
            "zoom.get_mail_delegate": self._get_mail_delegate,
            "zoom.remove_mail_delegate": self._remove_mail_delegate,
            "zoom.list_mail_filters": self._list_mail_filters,
            "zoom.create_mail_filter": self._create_mail_filter,
            "zoom.get_mail_filter": self._get_mail_filter,
            "zoom.delete_mail_filter": self._delete_mail_filter,
            "zoom.list_mail_threads": self._list_mail_threads,
            "zoom.get_mail_thread": self._get_mail_thread,
            "zoom.delete_mail_thread": self._delete_mail_thread,
            "zoom.modify_mail_thread": self._modify_mail_thread,
            "zoom.trash_mail_thread": self._trash_mail_thread,
            "zoom.untrash_mail_thread": self._untrash_mail_thread,
            "zoom.list_calendar_acl": self._list_calendar_acl,
            "zoom.create_calendar_acl": self._create_calendar_acl,
            "zoom.get_calendar_acl": self._get_calendar_acl,
            "zoom.delete_calendar_acl": self._delete_calendar_acl,
            "zoom.update_calendar_acl": self._update_calendar_acl,
            "zoom.list_calendar_list": self._list_calendar_list,
            "zoom.add_calendar_list_entry": self._add_calendar_list_entry,
            "zoom.get_calendar_list_entry": self._get_calendar_list_entry,
            "zoom.remove_calendar_list_entry": self._remove_calendar_list_entry,
            "zoom.update_calendar_list_entry": self._update_calendar_list_entry,
            "zoom.create_calendar": self._create_calendar,
            "zoom.get_calendar": self._get_calendar,
            "zoom.delete_calendar": self._delete_calendar,
            "zoom.update_calendar": self._update_calendar,
            "zoom.get_calendar_colors": self._get_calendar_colors,
            "zoom.list_calendar_events": self._list_calendar_events,
            "zoom.create_calendar_event": self._create_calendar_event,
            "zoom.import_calendar_event": self._import_calendar_event,
            "zoom.quick_add_calendar_event": self._quick_add_calendar_event,
            "zoom.get_calendar_event": self._get_calendar_event,
            "zoom.delete_calendar_event": self._delete_calendar_event,
            "zoom.update_calendar_event": self._update_calendar_event,
            "zoom.list_calendar_event_instances": self._list_calendar_event_instances,
            "zoom.move_calendar_event": self._move_calendar_event,
            "zoom.query_calendar_free_busy": self._query_calendar_free_busy,
            "zoom.list_calendar_settings": self._list_calendar_settings,
            "zoom.get_calendar_setting": self._get_calendar_setting,
            "zoom.update_calendar_setting": self._update_calendar_setting,
            "zoom.list_whiteboard_sessions": self._list_whiteboard_sessions,
            "zoom.list_whiteboard_session_activities": self._list_whiteboard_session_activities,
            "zoom.list_whiteboard_classification_labels": self._list_whiteboard_classification_labels,
            "zoom.create_whiteboard_classification_label": self._create_whiteboard_classification_label,
            "zoom.get_whiteboard_classification_label": self._get_whiteboard_classification_label,
            "zoom.delete_whiteboard_classification_label": self._delete_whiteboard_classification_label,
            "zoom.update_whiteboard_classification_label": self._update_whiteboard_classification_label,
            "zoom.apply_whiteboard_classification": self._apply_whiteboard_classification,
            "zoom.remove_whiteboard_classification": self._remove_whiteboard_classification,
            "zoom.list_whiteboard_collaborators": self._list_whiteboard_collaborators,
            "zoom.share_whiteboard": self._share_whiteboard,
            "zoom.update_whiteboard_collaborators": self._update_whiteboard_collaborators,
            "zoom.remove_whiteboard_collaborator": self._remove_whiteboard_collaborator,
            "zoom.get_whiteboard_content": self._get_whiteboard_content,
            "zoom.save_whiteboard_content": self._save_whiteboard_content,
            "zoom.delete_whiteboard_content": self._delete_whiteboard_content,
            "zoom.list_whiteboards": self._list_whiteboards,
            "zoom.create_whiteboard": self._create_whiteboard,
            "zoom.get_whiteboard": self._get_whiteboard,
            "zoom.update_whiteboard": self._update_whiteboard,
            "zoom.delete_whiteboard": self._delete_whiteboard,
            "zoom.create_whiteboard_export": self._create_whiteboard_export,
            "zoom.get_whiteboard_export_status": self._get_whiteboard_export_status,
            "zoom.import_whiteboard": self._import_whiteboard,
            "zoom.get_whiteboard_import_status": self._get_whiteboard_import_status,
            "zoom.list_whiteboard_projects": self._list_whiteboard_projects,
            "zoom.create_whiteboard_project": self._create_whiteboard_project,
            "zoom.get_whiteboard_project": self._get_whiteboard_project,
            "zoom.delete_whiteboard_project": self._delete_whiteboard_project,
            "zoom.update_whiteboard_project": self._update_whiteboard_project,
            "zoom.list_whiteboard_project_collaborators": self._list_whiteboard_project_collaborators,
            "zoom.share_whiteboard_project": self._share_whiteboard_project,
            "zoom.update_whiteboard_project_collaborators": self._update_whiteboard_project_collaborators,
            "zoom.remove_whiteboard_project_collaborator": self._remove_whiteboard_project_collaborator,
            "zoom.list_whiteboard_subprojects": self._list_whiteboard_subprojects,
            "zoom.create_whiteboard_subproject": self._create_whiteboard_subproject,
            "zoom.move_whiteboards_to_project": self._move_whiteboards_to_project,
            "zoom.remove_whiteboards_from_project": self._remove_whiteboards_from_project,
            "zoom.update_whiteboard_share_setting": self._update_whiteboard_share_setting,
            "zoom.list_clips": self._list_clips,
            "zoom.star_clips": self._star_clips,
            "zoom.list_clip_collaborators": self._list_clip_collaborators,
            "zoom.share_clip": self._share_clip,
            "zoom.remove_clip_collaborators": self._remove_clip_collaborators,
            "zoom.list_clip_comments": self._list_clip_comments,
            "zoom.delete_clip_comment": self._delete_clip_comment,
            "zoom.get_clip": self._get_clip,
            "zoom.delete_clip": self._delete_clip,
            "zoom.update_clip": self._update_clip,
            "zoom.get_clip_chapters": self._get_clip_chapters,
            "zoom.create_clip_chapters": self._create_clip_chapters,
            "zoom.duplicate_clip": self._duplicate_clip,
            "zoom.update_clip_share_settings": self._update_clip_share_settings,
            "zoom.transfer_clips": self._transfer_clips,
            "zoom.get_clip_transfer_status": self._get_clip_transfer_status,
            "zoom.get_scheduler_routing_response": self._get_scheduler_routing_response,
            "zoom.list_scheduler_routing_responses": self._list_scheduler_routing_responses,
            "zoom.get_scheduler_analytics": self._get_scheduler_analytics,
            "zoom.list_scheduler_availability": self._list_scheduler_availability,
            "zoom.create_scheduler_availability": self._create_scheduler_availability,
            "zoom.get_scheduler_availability": self._get_scheduler_availability,
            "zoom.delete_scheduler_availability": self._delete_scheduler_availability,
            "zoom.update_scheduler_availability": self._update_scheduler_availability,
            "zoom.book_scheduler_slot": self._book_scheduler_slot,
            "zoom.list_scheduler_events": self._list_scheduler_events,
            "zoom.get_scheduler_event": self._get_scheduler_event,
            "zoom.delete_scheduler_event": self._delete_scheduler_event,
            "zoom.update_scheduler_event": self._update_scheduler_event,
            "zoom.get_scheduler_event_attendee": self._get_scheduler_event_attendee,
            "zoom.list_scheduler_schedules": self._list_scheduler_schedules,
            "zoom.create_scheduler_schedule": self._create_scheduler_schedule,
            "zoom.get_scheduler_schedule": self._get_scheduler_schedule,
            "zoom.delete_scheduler_schedule": self._delete_scheduler_schedule,
            "zoom.update_scheduler_schedule": self._update_scheduler_schedule,
            "zoom.list_scheduler_available_times": self._list_scheduler_available_times,
            "zoom.create_scheduler_single_use_link": self._create_scheduler_single_use_link,
            "zoom.create_scheduler_share": self._create_scheduler_share,
            "zoom.list_scheduler_teams": self._list_scheduler_teams,
            "zoom.get_scheduler_user": self._get_scheduler_user,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # ── HTTP helper ──────────────────────────────────────────────

    @staticmethod
    def _auth_headers(credentials: dict) -> dict:
        return {"Authorization": f"Bearer {credentials['access_token']}"}

    @staticmethod
    def _query(params: dict, keys: Iterable[str]) -> dict:
        query: dict = {}
        for key in keys:
            value = params.get(key)
            if value is None or value == "":
                continue
            query[key] = _query_value(value)
        return query

    @staticmethod
    def _date_range(params: dict) -> dict:
        query: dict = {}
        if params.get("from_date"):
            query["from"] = params["from_date"]
        if params.get("to_date"):
            query["to"] = params["to_date"]
        return query

    def _page_query(self, params: dict, keys: Iterable[str] = ()) -> dict:
        query = {"page_size": min(params.get("page_size", 30), 300)}
        query.update(self._query(params, ("next_page_token", *keys)))
        query.update(self._date_range(params))
        return query

    @staticmethod
    def _page(data: Optional[dict], key: str) -> dict:
        data = data or {}
        return {
            key: data.get(key) or [],
            "next_page_token": data.get("next_page_token", ""),
            "total_records": data.get("total_records", 0),
        }

    @staticmethod
    def _body(params: dict, keys: Iterable[str]) -> dict:
        return {k: params[k] for k in keys if params.get(k) is not None}

    @staticmethod
    def _body_as(params: dict, names: dict) -> dict:
        return {
            wire: params[key]
            for key, wire in names.items()
            if params.get(key) is not None
        }

    def _query_as(self, params: dict, names: dict) -> dict:
        query = self._query(params, names)
        return {names[key]: value for key, value in query.items()}

    def _get(self, path: str, credentials: dict, query: Optional[dict] = None) -> Any:
        return (
            self._http_factory().get_json(
                path, params=query or None, headers=self._auth_headers(credentials)
            )
            or {}
        )

    def _send(
        self,
        method: str,
        path: str,
        credentials: dict,
        body: Optional[Any] = None,
        query: Optional[dict] = None,
    ) -> Any:
        headers = self._auth_headers(credentials)
        kwargs: dict = {"params": query or None, "headers": headers}
        if body is not None:
            headers["Content-Type"] = "application/json"
            kwargs["json"] = body
        resp = self._http_factory().request(method, path, **kwargs)
        return resp.json() if resp.content else {}

    # ── Capabilities ─────────────────────────────────────────────

    def _list_meetings(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        query = {
            "type": params.get("type", "scheduled"),
            "page_size": min(params.get("page_size", 30), 300),
        }
        if params.get("next_page_token"):
            query["next_page_token"] = params["next_page_token"]
        query.update(self._date_range(params))
        if params.get("timezone"):
            query["timezone"] = params["timezone"]

        data = self._http_factory().get_json(
            f"/users/{_seg(user_id)}/meetings",
            params=query,
            headers=self._auth_headers(credentials),
        )
        return {
            "meetings": [
                {
                    "id": m["id"],
                    "topic": m.get("topic", ""),
                    "type": m.get("type"),
                    "start_time": m.get("start_time", ""),
                    "duration": m.get("duration"),
                    "timezone": m.get("timezone", ""),
                    "join_url": m.get("join_url", ""),
                    "status": m.get("status", ""),
                }
                for m in data.get("meetings", [])
            ],
            "next_page_token": data.get("next_page_token", ""),
            "total_records": data.get("total_records", 0),
        }

    def _get_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = params.get("meeting_id")
        if not meeting_id:
            raise ExecutionError(BAD_REQUEST, "meeting_id is required")

        query = self._query(params, ("occurrence_id", "show_previous_occurrences"))
        data = self._http_factory().get_json(
            f"/meetings/{_uuid_seg(meeting_id)}",
            params=query or None,
            headers=self._auth_headers(credentials),
        )
        return {
            "id": data["id"],
            "topic": data.get("topic", ""),
            "type": data.get("type"),
            "start_time": data.get("start_time", ""),
            "duration": data.get("duration"),
            "timezone": data.get("timezone", ""),
            "agenda": data.get("agenda", ""),
            "join_url": data.get("join_url", ""),
            "start_url": data.get("start_url", ""),
            "password": data.get("password", ""),
            "status": data.get("status", ""),
            "settings": {
                "host_video": data.get("settings", {}).get("host_video"),
                "participant_video": data.get("settings", {}).get("participant_video"),
                "join_before_host": data.get("settings", {}).get("join_before_host"),
                "mute_upon_entry": data.get("settings", {}).get("mute_upon_entry"),
                "waiting_room": data.get("settings", {}).get("waiting_room"),
                "auto_recording": data.get("settings", {}).get(
                    "auto_recording", "none"
                ),
            },
        }

    def _create_meeting(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        body = {
            "topic": params.get("topic", "New Meeting"),
            "type": params.get("type", 2),  # 1=instant, 2=scheduled
            "duration": params.get("duration", 60),
        }
        if params.get("start_time"):
            body["start_time"] = params["start_time"]
        if params.get("timezone"):
            body["timezone"] = params["timezone"]
        if params.get("agenda"):
            body["agenda"] = params["agenda"]
        if params.get("password"):
            body["password"] = params["password"]

        settings = {}
        if params.get("waiting_room") is not None:
            settings["waiting_room"] = params["waiting_room"]
        if params.get("auto_recording"):
            settings["auto_recording"] = params["auto_recording"]
        if params.get("join_before_host") is not None:
            settings["join_before_host"] = params["join_before_host"]
        if settings:
            body["settings"] = settings

        data = self._http_factory().post_json(
            f"/users/{_seg(user_id)}/meetings",
            json=body,
            headers=self._auth_headers(credentials),
        )
        return {
            "id": data["id"],
            "topic": data.get("topic", ""),
            "start_time": data.get("start_time", ""),
            "duration": data.get("duration"),
            "join_url": data.get("join_url", ""),
            "start_url": data.get("start_url", ""),
            "password": data.get("password", ""),
        }

    def _update_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = params.get("meeting_id")
        if not meeting_id:
            raise ExecutionError(BAD_REQUEST, "meeting_id is required")
        body: dict = {}
        for src in (
            "topic",
            "type",
            "start_time",
            "duration",
            "timezone",
            "agenda",
            "password",
        ):
            if src in params and params[src] is not None:
                body[src] = params[src]
        settings = dict(params.get("settings") or {})
        if params.get("waiting_room") is not None:
            settings["waiting_room"] = params["waiting_room"]
        if params.get("auto_recording"):
            settings["auto_recording"] = params["auto_recording"]
        if params.get("join_before_host") is not None:
            settings["join_before_host"] = params["join_before_host"]
        if settings:
            body["settings"] = settings
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")

        query: dict = {}
        if params.get("occurrence_id"):
            query["occurrence_id"] = params["occurrence_id"]

        self._http_factory().patch(
            f"/meetings/{_uuid_seg(meeting_id)}",
            json=body,
            params=query or None,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return {"updated": True, "meeting_id": meeting_id}

    def _delete_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = params.get("meeting_id")
        if not meeting_id:
            raise ExecutionError(BAD_REQUEST, "meeting_id is required")

        query = self._query(
            params,
            ("occurrence_id", "schedule_for_reminder", "cancel_meeting_reminder"),
        )
        self._http_factory().delete(
            f"/meetings/{_uuid_seg(meeting_id)}",
            params=query or None,
            headers=self._auth_headers(credentials),
        )
        return {"deleted": True, "meeting_id": meeting_id}

    def _list_recordings(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        query = {}
        if params.get("from_date"):
            query["from"] = params["from_date"]
        if params.get("to_date"):
            query["to"] = params["to_date"]
        if params.get("next_page_token"):
            query["next_page_token"] = params["next_page_token"]
        query["page_size"] = min(params.get("page_size", 30), 300)

        data = self._http_factory().get_json(
            f"/users/{_seg(user_id)}/recordings",
            params=query,
            headers=self._auth_headers(credentials),
        )
        meetings = []
        for m in data.get("meetings", []):
            recordings = []
            for r in m.get("recording_files", []):
                recordings.append(
                    {
                        "id": r.get("id", ""),
                        "recording_type": r.get("recording_type", ""),
                        "file_size": r.get("file_size"),
                        "download_url": r.get("download_url", ""),
                        "play_url": r.get("play_url", ""),
                        "status": r.get("status", ""),
                        "recording_start": r.get("recording_start", ""),
                        "recording_end": r.get("recording_end", ""),
                    }
                )
            meetings.append(
                {
                    "meeting_id": m.get("id"),
                    "topic": m.get("topic", ""),
                    "start_time": m.get("start_time", ""),
                    "duration": m.get("duration"),
                    "recording_count": m.get("recording_count", len(recordings)),
                    "recording_files": recordings,
                }
            )

        return {
            "meetings": meetings,
            "next_page_token": data.get("next_page_token", ""),
            "total_records": data.get("total_records", 0),
        }

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query: dict = {
            "status": params.get("status", "active"),
            "page_size": min(params.get("page_size", 30), 300),
        }
        if params.get("role_id"):
            query["role_id"] = params["role_id"]
        if params.get("next_page_token"):
            query["next_page_token"] = params["next_page_token"]
        if params.get("include_fields"):
            query["include_fields"] = params["include_fields"]
        data = self._http_factory().get_json(
            "/users",
            params=query,
            headers=self._auth_headers(credentials),
        )
        return {
            "users": [
                {
                    "id": u.get("id", ""),
                    "email": u.get("email", ""),
                    "first_name": u.get("first_name", ""),
                    "last_name": u.get("last_name", ""),
                    "type": u.get("type"),
                    "status": u.get("status", ""),
                    "role_id": u.get("role_id", ""),
                }
                for u in data.get("users", [])
            ],
            "next_page_token": data.get("next_page_token", ""),
            "total_records": data.get("total_records", 0),
        }

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        query: dict = {}
        if params.get("login_type"):
            query["login_type"] = params["login_type"]
        if params.get("encrypted_email") is not None:
            query["encrypted_email"] = "true" if params["encrypted_email"] else "false"
        data = self._http_factory().get_json(
            f"/users/{_seg(user_id)}",
            params=query or None,
            headers=self._auth_headers(credentials),
        )
        return {
            "id": data.get("id", ""),
            "email": data.get("email", ""),
            "first_name": data.get("first_name", ""),
            "last_name": data.get("last_name", ""),
            "display_name": data.get("display_name", ""),
            "type": data.get("type"),
            "role_name": data.get("role_name", ""),
            "status": data.get("status", ""),
            "timezone": data.get("timezone", ""),
            "account_id": data.get("account_id", ""),
        }

    def _list_webinars(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        query: dict = {
            "type": params.get("type", "scheduled"),
            "page_size": min(params.get("page_size", 30), 300),
        }
        if params.get("next_page_token"):
            query["next_page_token"] = params["next_page_token"]
        data = self._http_factory().get_json(
            f"/users/{_seg(user_id)}/webinars",
            params=query,
            headers=self._auth_headers(credentials),
        )
        return {
            "webinars": [
                {
                    "id": w.get("id"),
                    "uuid": w.get("uuid", ""),
                    "topic": w.get("topic", ""),
                    "type": w.get("type"),
                    "start_time": w.get("start_time", ""),
                    "duration": w.get("duration"),
                    "timezone": w.get("timezone", ""),
                    "join_url": w.get("join_url", ""),
                }
                for w in data.get("webinars", [])
            ],
            "next_page_token": data.get("next_page_token", ""),
            "total_records": data.get("total_records", 0),
        }

    # ── Meetings: lifecycle, past meetings, templates ────────────

    def _list_upcoming_meetings(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/upcoming_meetings", credentials)
        return {
            "meetings": data.get("meetings") or [],
            "total_records": data.get("total_records", 0),
        }

    def _update_meeting_status(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        action = _require(params, "action")
        self._send(
            "PUT",
            f"/meetings/{_uuid_seg(meeting_id)}/status",
            credentials,
            body={"action": action},
        )
        return {"updated": True, "meeting_id": meeting_id, "action": action}

    def _get_meeting_invitation(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(f"/meetings/{_uuid_seg(meeting_id)}/invitation", credentials)
        return {
            "invitation": data.get("invitation", ""),
            "sip_links": data.get("sip_links") or [],
        }

    def _create_meeting_invite_links(self, params: dict, credentials: dict) -> dict:
        return self._create_invite_links("meetings", "meeting_id", params, credentials)

    def _create_invite_links(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        attendees = _require(params, "attendees")
        body: dict = {"attendees": attendees}
        if params.get("ttl") is not None:
            body["ttl"] = params["ttl"]
        data = self._send(
            "POST",
            f"/{kind}/{_uuid_seg(resource_id)}/invite_links",
            credentials,
            body=body,
        )
        return {"attendees": data.get("attendees") or []}

    def _get_past_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(f"/past_meetings/{_uuid_seg(meeting_id)}", credentials)

    def _list_past_meeting_instances(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/past_meetings/{_uuid_seg(meeting_id)}/instances",
            credentials,
            self._date_range(params),
        )
        return {"meetings": data.get("meetings") or []}

    def _list_past_meeting_participants(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/past_meetings/{_uuid_seg(meeting_id)}/participants",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "participants")

    def _get_past_meeting_qa(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(f"/past_meetings/{_uuid_seg(meeting_id)}/qa", credentials)

    def _get_past_meeting_poll_results(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(f"/past_meetings/{_uuid_seg(meeting_id)}/polls", credentials)

    def _list_meeting_templates(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/meeting_templates", credentials)
        return {
            "templates": data.get("templates") or [],
            "total_records": data.get("total_records", 0),
        }

    def _create_meeting_template(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "meeting_id")
        _require(params, "name")
        body = self._body(
            params, ("meeting_id", "name", "save_recurrence", "overwrite")
        )
        data = self._send(
            "POST", f"/users/{_seg(user_id)}/meeting_templates", credentials, body=body
        )
        return {"id": data.get("id", ""), "name": data.get("name", "")}

    # ── Registrants (shared by meetings and webinars) ────────────

    _REGISTRANT_FIELDS = (
        "email",
        "first_name",
        "last_name",
        "address",
        "city",
        "state",
        "zip",
        "country",
        "phone",
        "industry",
        "org",
        "job_title",
        "comments",
        "custom_questions",
        "language",
    )

    def _list_registrants(
        self, kind: str, id_key: str, params: dict, credentials: dict, extra=()
    ) -> dict:
        resource_id = _require(params, id_key)
        data = self._get(
            f"/{kind}/{_uuid_seg(resource_id)}/registrants",
            credentials,
            self._page_query(params, ("occurrence_id", "status", *extra)),
        )
        return self._page(data, "registrants")

    def _add_registrant(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        _require(params, "email")
        _require(params, "first_name")
        body = self._body(params, self._REGISTRANT_FIELDS)
        data = self._send(
            "POST",
            f"/{kind}/{_uuid_seg(resource_id)}/registrants",
            credentials,
            body=body,
            query=self._query(params, ("occurrence_ids",)),
        )
        return {
            "id": data.get("id"),
            "registrant_id": data.get("registrant_id", ""),
            "topic": data.get("topic", ""),
            "start_time": data.get("start_time", ""),
            "join_url": data.get("join_url", ""),
            "occurrences": data.get("occurrences") or [],
        }

    def _get_registrant(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        registrant_id = _require(params, "registrant_id")
        return self._get(
            f"/{kind}/{_uuid_seg(resource_id)}/registrants/{_seg(registrant_id)}",
            credentials,
            self._query(params, ("occurrence_id",)),
        )

    def _delete_registrant(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        registrant_id = _require(params, "registrant_id")
        self._send(
            "DELETE",
            f"/{kind}/{_uuid_seg(resource_id)}/registrants/{_seg(registrant_id)}",
            credentials,
            query=self._query(params, ("occurrence_id",)),
        )
        return {"deleted": True, id_key: resource_id, "registrant_id": registrant_id}

    def _update_registrant_status(
        self, path: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = params[id_key]
        action = _require(params, "action")
        body: dict = {"action": action}
        if params.get("registrants"):
            body["registrants"] = params["registrants"]
        self._send(
            "PUT",
            path,
            credentials,
            body=body,
            query=self._query(params, ("occurrence_id",)),
        )
        return {"updated": True, id_key: resource_id, "action": action}

    def _batch_add_registrants(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        _require(params, "registrants")
        body = self._body(
            params, ("registrants", "auto_approve", "registrants_confirmation_email")
        )
        data = self._send(
            "POST",
            f"/{kind}/{_uuid_seg(resource_id)}/batch_registrants",
            credentials,
            body=body,
        )
        return {"registrants": data.get("registrants") or []}

    def _get_registration_questions(self, path: str, credentials: dict) -> dict:
        data = self._get(path, credentials)
        return {
            "questions": data.get("questions") or [],
            "custom_questions": data.get("custom_questions") or [],
        }

    def _update_registration_questions(
        self, path: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        body = self._body(params, ("questions", "custom_questions"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "questions or custom_questions required")
        self._send("PATCH", path, credentials, body=body)
        return {"updated": True, id_key: params[id_key]}

    def _list_meeting_registrants(self, params: dict, credentials: dict) -> dict:
        return self._list_registrants("meetings", "meeting_id", params, credentials)

    def _add_meeting_registrant(self, params: dict, credentials: dict) -> dict:
        return self._add_registrant("meetings", "meeting_id", params, credentials)

    def _get_meeting_registrant(self, params: dict, credentials: dict) -> dict:
        return self._get_registrant("meetings", "meeting_id", params, credentials)

    def _delete_meeting_registrant(self, params: dict, credentials: dict) -> dict:
        return self._delete_registrant("meetings", "meeting_id", params, credentials)

    def _update_meeting_registrant_status(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._update_registrant_status(
            f"/meetings/{_uuid_seg(meeting_id)}/registrants/status",
            "meeting_id",
            params,
            credentials,
        )

    def _batch_add_meeting_registrants(self, params: dict, credentials: dict) -> dict:
        return self._batch_add_registrants(
            "meetings", "meeting_id", params, credentials
        )

    def _list_meeting_registration_questions(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get_registration_questions(
            f"/meetings/{_uuid_seg(meeting_id)}/registrants/questions", credentials
        )

    def _update_meeting_registration_questions(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._update_registration_questions(
            f"/meetings/{_uuid_seg(meeting_id)}/registrants/questions",
            "meeting_id",
            params,
            credentials,
        )

    # ── Polls (shared by meetings and webinars) ──────────────────

    _POLL_FIELDS = ("title", "poll_type", "anonymous", "questions")

    def _list_polls(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        data = self._get(
            f"/{kind}/{_uuid_seg(resource_id)}/polls",
            credentials,
            self._query(params, ("anonymous",)),
        )
        return {
            "polls": data.get("polls") or [],
            "total_records": data.get("total_records", 0),
        }

    def _create_poll(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        _require(params, "questions")
        data = self._send(
            "POST",
            f"/{kind}/{_uuid_seg(resource_id)}/polls",
            credentials,
            body=self._body(params, self._POLL_FIELDS),
        )
        return {
            "id": data.get("id", ""),
            "title": data.get("title", ""),
            "status": data.get("status", ""),
            "questions": data.get("questions") or [],
        }

    def _get_poll(self, kind: str, id_key: str, params: dict, credentials: dict):
        resource_id = _require(params, id_key)
        poll_id = _require(params, "poll_id")
        return self._get(
            f"/{kind}/{_uuid_seg(resource_id)}/polls/{_seg(poll_id)}", credentials
        )

    def _update_poll(self, kind: str, id_key: str, params: dict, credentials: dict):
        resource_id = _require(params, id_key)
        poll_id = _require(params, "poll_id")
        body = self._body(params, self._POLL_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PUT",
            f"/{kind}/{_uuid_seg(resource_id)}/polls/{_seg(poll_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, id_key: resource_id, "poll_id": poll_id}

    def _delete_poll(self, kind: str, id_key: str, params: dict, credentials: dict):
        resource_id = _require(params, id_key)
        poll_id = _require(params, "poll_id")
        self._send(
            "DELETE",
            f"/{kind}/{_uuid_seg(resource_id)}/polls/{_seg(poll_id)}",
            credentials,
        )
        return {"deleted": True, id_key: resource_id, "poll_id": poll_id}

    def _list_meeting_polls(self, params: dict, credentials: dict) -> dict:
        return self._list_polls("meetings", "meeting_id", params, credentials)

    def _create_meeting_poll(self, params: dict, credentials: dict) -> dict:
        return self._create_poll("meetings", "meeting_id", params, credentials)

    def _get_meeting_poll(self, params: dict, credentials: dict) -> dict:
        return self._get_poll("meetings", "meeting_id", params, credentials)

    def _update_meeting_poll(self, params: dict, credentials: dict) -> dict:
        return self._update_poll("meetings", "meeting_id", params, credentials)

    def _delete_meeting_poll(self, params: dict, credentials: dict) -> dict:
        return self._delete_poll("meetings", "meeting_id", params, credentials)

    # ── Surveys and live streams (shared by meetings and webinars) ─

    def _get_survey(self, kind: str, id_key: str, params: dict, credentials: dict):
        resource_id = _require(params, id_key)
        return self._get(f"/{kind}/{_uuid_seg(resource_id)}/survey", credentials)

    def _update_survey(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        body = self._body(
            params,
            (
                "custom_survey",
                "show_in_the_browser",
                "show_in_the_follow_up_email",
                "third_party_survey",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH", f"/{kind}/{_uuid_seg(resource_id)}/survey", credentials, body=body
        )
        return {"updated": True, id_key: resource_id}

    def _delete_survey(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        self._send("DELETE", f"/{kind}/{_uuid_seg(resource_id)}/survey", credentials)
        return {"deleted": True, id_key: resource_id}

    def _get_livestream(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        data = self._get(f"/{kind}/{_uuid_seg(resource_id)}/livestream", credentials)
        # stream_key: RTMP publish key that lets the holder push a stream.
        return scrub.drop(data, ["stream_key"])

    def _update_livestream(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        for key in ("stream_url", "stream_key", "page_url"):
            _require(params, key)
        body = self._body(
            params, ("stream_url", "stream_key", "page_url", "resolution")
        )
        self._send(
            "PATCH",
            f"/{kind}/{_uuid_seg(resource_id)}/livestream",
            credentials,
            body=body,
        )
        return {"updated": True, id_key: resource_id}

    def _update_livestream_status(
        self, kind: str, id_key: str, params: dict, credentials: dict
    ) -> dict:
        resource_id = _require(params, id_key)
        action = _require(params, "action")
        body = self._body(params, ("action", "settings"))
        self._send(
            "PATCH",
            f"/{kind}/{_uuid_seg(resource_id)}/livestream/status",
            credentials,
            body=body,
        )
        return {"updated": True, id_key: resource_id, "action": action}

    def _get_meeting_survey(self, params: dict, credentials: dict) -> dict:
        return self._get_survey("meetings", "meeting_id", params, credentials)

    def _update_meeting_survey(self, params: dict, credentials: dict) -> dict:
        return self._update_survey("meetings", "meeting_id", params, credentials)

    def _delete_meeting_survey(self, params: dict, credentials: dict) -> dict:
        return self._delete_survey("meetings", "meeting_id", params, credentials)

    def _get_meeting_livestream(self, params: dict, credentials: dict) -> dict:
        return self._get_livestream("meetings", "meeting_id", params, credentials)

    def _update_meeting_livestream(self, params: dict, credentials: dict) -> dict:
        return self._update_livestream("meetings", "meeting_id", params, credentials)

    def _update_meeting_livestream_status(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._update_livestream_status(
            "meetings", "meeting_id", params, credentials
        )

    # ── AI Companion summaries and transcripts ───────────────────

    def _list_meeting_summaries(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(
            f"/users/{_seg(user_id)}/meeting_summaries",
            credentials,
            self._page_query(params, ("time_filter_field",)),
        )
        return self._page(data, "summaries")

    def _list_account_meeting_summaries(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/meetings/meeting_summaries",
            credentials,
            self._page_query(params, ("time_filter_field",)),
        )
        return self._page(data, "summaries")

    def _get_meeting_summary(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(
            f"/meetings/{_uuid_seg(meeting_id)}/meeting_summary", credentials
        )

    def _delete_meeting_summary(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        self._send(
            "DELETE", f"/meetings/{_uuid_seg(meeting_id)}/meeting_summary", credentials
        )
        return {"deleted": True, "meeting_id": meeting_id}

    def _get_meeting_transcript(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(f"/meetings/{_uuid_seg(meeting_id)}/transcript", credentials)

    def _delete_meeting_transcript(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        self._send(
            "DELETE", f"/meetings/{_uuid_seg(meeting_id)}/transcript", credentials
        )
        return {"deleted": True, "meeting_id": meeting_id}

    # ── Cloud recording ──────────────────────────────────────────

    def _get_meeting_recordings(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/meetings/{_uuid_seg(meeting_id)}/recordings",
            credentials,
            self._query(params, ("ttl",)),
        )
        # download_access_token: bearer token that authorizes file downloads.
        return scrub.drop(data, ["download_access_token"])

    def _delete_meeting_recordings(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        action = params.get("action", "trash")
        self._send(
            "DELETE",
            f"/meetings/{_uuid_seg(meeting_id)}/recordings",
            credentials,
            query={"action": action},
        )
        return {"deleted": True, "meeting_id": meeting_id, "action": action}

    def _delete_recording_file(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        recording_id = _require(params, "recording_id")
        action = params.get("action", "trash")
        self._send(
            "DELETE",
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/{_seg(recording_id)}",
            credentials,
            query={"action": action},
        )
        return {
            "deleted": True,
            "meeting_id": meeting_id,
            "recording_id": recording_id,
            "action": action,
        }

    def _recover_meeting_recordings(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        self._send(
            "PUT",
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/status",
            credentials,
            body={"action": "recover"},
        )
        return {"recovered": True, "meeting_id": meeting_id}

    def _recover_recording_file(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        recording_id = _require(params, "recording_id")
        self._send(
            "PUT",
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/{_seg(recording_id)}/status",
            credentials,
            body={"action": "recover"},
        )
        return {
            "recovered": True,
            "meeting_id": meeting_id,
            "recording_id": recording_id,
        }

    _RECORDING_SETTING_FIELDS = (
        "share_recording",
        "recording_authentication",
        "authentication_option",
        "authentication_domains",
        "viewer_download",
        "password",
        "on_demand",
        "approval_type",
        "send_email_to_host",
        "show_social_share_buttons",
        "topic",
        "auto_delete",
    )

    def _get_recording_settings(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/settings", credentials
        )

    def _update_recording_settings(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        body = self._body(params, self._RECORDING_SETTING_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/settings",
            credentials,
            body=body,
        )
        return {"updated": True, "meeting_id": meeting_id}

    def _get_recording_analytics_summary(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/analytics_summary",
            credentials,
            self._date_range(params),
        )
        return {
            "from": data.get("from", ""),
            "to": data.get("to", ""),
            "analytics_summary": data.get("analytics_summary") or [],
        }

    def _get_recording_analytics_details(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/analytics_details",
            credentials,
            self._page_query(params, ("type",)),
        )
        return self._page(data, "analytics_details")

    def _list_recording_registrants(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/registrants",
            credentials,
            self._page_query(params, ("status",)),
        )
        return self._page(data, "registrants")

    def _add_recording_registrant(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        _require(params, "email")
        _require(params, "first_name")
        data = self._send(
            "POST",
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/registrants",
            credentials,
            body=self._body(params, self._REGISTRANT_FIELDS),
        )
        return {
            "id": data.get("id"),
            "registrant_id": data.get("registrant_id", ""),
            "topic": data.get("topic", ""),
            "share_url": data.get("share_url", ""),
        }

    def _update_recording_registrant_status(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._update_registrant_status(
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/registrants/status",
            "meeting_id",
            params,
            credentials,
        )

    def _get_recording_registration_questions(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get_registration_questions(
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/registrants/questions",
            credentials,
        )

    def _update_recording_registration_questions(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._update_registration_questions(
            f"/meetings/{_uuid_seg(meeting_id)}/recordings/registrants/questions",
            "meeting_id",
            params,
            credentials,
        )

    # ── Webinars ─────────────────────────────────────────────────

    _WEBINAR_FIELDS = (
        "topic",
        "type",
        "start_time",
        "duration",
        "timezone",
        "agenda",
        "password",
        "recurrence",
        "settings",
        "schedule_for",
        "template_id",
        "tracking_fields",
    )

    def _create_webinar(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        body = self._body(params, self._WEBINAR_FIELDS)
        body.setdefault("topic", "New Webinar")
        body.setdefault("type", 5)
        data = self._send(
            "POST", f"/users/{_seg(user_id)}/webinars", credentials, body=body
        )
        return {
            "id": data.get("id"),
            "uuid": data.get("uuid", ""),
            "topic": data.get("topic", ""),
            "type": data.get("type"),
            "start_time": data.get("start_time", ""),
            "duration": data.get("duration"),
            "timezone": data.get("timezone", ""),
            "join_url": data.get("join_url", ""),
            "registration_url": data.get("registration_url", ""),
            "start_url": data.get("start_url", ""),
            "password": data.get("password", ""),
        }

    def _get_webinar(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(
            f"/webinars/{_uuid_seg(webinar_id)}",
            credentials,
            self._query(params, ("occurrence_id", "show_previous_occurrences")),
        )

    def _update_webinar(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        body = self._body(
            params,
            tuple(f for f in self._WEBINAR_FIELDS if f != "template_id"),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/webinars/{_uuid_seg(webinar_id)}",
            credentials,
            body=body,
            query=self._query(params, ("occurrence_id",)),
        )
        return {"updated": True, "webinar_id": webinar_id}

    def _delete_webinar(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        self._send(
            "DELETE",
            f"/webinars/{_uuid_seg(webinar_id)}",
            credentials,
            query=self._query(params, ("occurrence_id", "cancel_webinar_reminder")),
        )
        return {"deleted": True, "webinar_id": webinar_id}

    def _end_webinar(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        self._send(
            "PUT",
            f"/webinars/{_uuid_seg(webinar_id)}/status",
            credentials,
            body={"action": "end"},
        )
        return {"ended": True, "webinar_id": webinar_id}

    def _list_webinar_registrants(self, params: dict, credentials: dict) -> dict:
        return self._list_registrants(
            "webinars", "webinar_id", params, credentials, ("tracking_source_id",)
        )

    def _add_webinar_registrant(self, params: dict, credentials: dict) -> dict:
        return self._add_registrant("webinars", "webinar_id", params, credentials)

    def _get_webinar_registrant(self, params: dict, credentials: dict) -> dict:
        return self._get_registrant("webinars", "webinar_id", params, credentials)

    def _delete_webinar_registrant(self, params: dict, credentials: dict) -> dict:
        return self._delete_registrant("webinars", "webinar_id", params, credentials)

    def _update_webinar_registrant_status(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._update_registrant_status(
            f"/webinars/{_uuid_seg(webinar_id)}/registrants/status",
            "webinar_id",
            params,
            credentials,
        )

    def _batch_add_webinar_registrants(self, params: dict, credentials: dict) -> dict:
        return self._batch_add_registrants(
            "webinars", "webinar_id", params, credentials
        )

    def _list_webinar_registration_questions(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get_registration_questions(
            f"/webinars/{_uuid_seg(webinar_id)}/registrants/questions", credentials
        )

    def _update_webinar_registration_questions(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._update_registration_questions(
            f"/webinars/{_uuid_seg(webinar_id)}/registrants/questions",
            "webinar_id",
            params,
            credentials,
        )

    def _list_webinar_panelists(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(f"/webinars/{_uuid_seg(webinar_id)}/panelists", credentials)
        return {
            "panelists": data.get("panelists") or [],
            "total_records": data.get("total_records", 0),
        }

    def _add_webinar_panelists(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        panelists = _require(params, "panelists")
        data = self._send(
            "POST",
            f"/webinars/{_uuid_seg(webinar_id)}/panelists",
            credentials,
            body={"panelists": panelists},
        )
        return {"id": data.get("id", ""), "updated_at": data.get("updated_at", "")}

    def _remove_webinar_panelist(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        panelist_id = _require(params, "panelist_id")
        self._send(
            "DELETE",
            f"/webinars/{_uuid_seg(webinar_id)}/panelists/{_seg(panelist_id)}",
            credentials,
        )
        return {"removed": True, "webinar_id": webinar_id, "panelist_id": panelist_id}

    def _remove_all_webinar_panelists(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        self._send(
            "DELETE", f"/webinars/{_uuid_seg(webinar_id)}/panelists", credentials
        )
        return {"removed": True, "webinar_id": webinar_id}

    def _list_webinar_polls(self, params: dict, credentials: dict) -> dict:
        return self._list_polls("webinars", "webinar_id", params, credentials)

    def _create_webinar_poll(self, params: dict, credentials: dict) -> dict:
        return self._create_poll("webinars", "webinar_id", params, credentials)

    def _get_webinar_poll(self, params: dict, credentials: dict) -> dict:
        return self._get_poll("webinars", "webinar_id", params, credentials)

    def _update_webinar_poll(self, params: dict, credentials: dict) -> dict:
        return self._update_poll("webinars", "webinar_id", params, credentials)

    def _delete_webinar_poll(self, params: dict, credentials: dict) -> dict:
        return self._delete_poll("webinars", "webinar_id", params, credentials)

    def _get_webinar_survey(self, params: dict, credentials: dict) -> dict:
        return self._get_survey("webinars", "webinar_id", params, credentials)

    def _update_webinar_survey(self, params: dict, credentials: dict) -> dict:
        return self._update_survey("webinars", "webinar_id", params, credentials)

    def _delete_webinar_survey(self, params: dict, credentials: dict) -> dict:
        return self._delete_survey("webinars", "webinar_id", params, credentials)

    def _get_webinar_livestream(self, params: dict, credentials: dict) -> dict:
        return self._get_livestream("webinars", "webinar_id", params, credentials)

    def _update_webinar_livestream(self, params: dict, credentials: dict) -> dict:
        return self._update_livestream("webinars", "webinar_id", params, credentials)

    def _update_webinar_livestream_status(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._update_livestream_status(
            "webinars", "webinar_id", params, credentials
        )

    def _create_webinar_invite_links(self, params: dict, credentials: dict) -> dict:
        return self._create_invite_links("webinars", "webinar_id", params, credentials)

    def _list_webinar_tracking_sources(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/webinars/{_uuid_seg(webinar_id)}/tracking_sources", credentials
        )
        return {
            "tracking_sources": data.get("tracking_sources") or [],
            "total_records": data.get("total_records", 0),
        }

    def _list_webinar_templates(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/webinar_templates", credentials)
        return {
            "templates": data.get("templates") or [],
            "total_records": data.get("total_records", 0),
        }

    def _create_webinar_template(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "webinar_id")
        _require(params, "name")
        body = self._body(
            params, ("webinar_id", "name", "save_recurrence", "overwrite")
        )
        data = self._send(
            "POST", f"/users/{_seg(user_id)}/webinar_templates", credentials, body=body
        )
        return {"id": data.get("id", ""), "name": data.get("name", "")}

    def _list_past_webinar_instances(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/past_webinars/{_uuid_seg(webinar_id)}/instances", credentials
        )
        return {"webinars": data.get("webinars") or []}

    def _list_past_webinar_participants(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/past_webinars/{_uuid_seg(webinar_id)}/participants",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "participants")

    def _list_webinar_absentees(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/past_webinars/{_uuid_seg(webinar_id)}/absentees",
            credentials,
            self._page_query(params, ("occurrence_id",)),
        )
        return self._page(data, "registrants")

    def _get_past_webinar_poll_results(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(f"/past_webinars/{_uuid_seg(webinar_id)}/polls", credentials)

    def _get_past_webinar_qa(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(f"/past_webinars/{_uuid_seg(webinar_id)}/qa", credentials)

    # ── Users ────────────────────────────────────────────────────

    def _create_user(self, params: dict, credentials: dict) -> dict:
        email = _require(params, "email")
        user_info = {"email": email, "type": params.get("type", 1)}
        user_info.update(
            self._body(params, ("first_name", "last_name", "display_name"))
        )
        data = self._send(
            "POST",
            "/users",
            credentials,
            body={"action": params.get("action", "create"), "user_info": user_info},
        )
        return {
            "id": data.get("id", ""),
            "email": data.get("email", ""),
            "first_name": data.get("first_name", ""),
            "last_name": data.get("last_name", ""),
            "type": data.get("type"),
        }

    _USER_UPDATE_FIELDS = (
        "first_name",
        "last_name",
        "display_name",
        "type",
        "dept",
        "job_title",
        "company",
        "location",
        "language",
        "timezone",
        "pmi",
        "use_pmi",
        "vanity_name",
        "manager",
        "cost_center",
        "group_id",
        "about_me",
        "linkedin_url",
    )

    def _update_user(self, params: dict, credentials: dict) -> dict:
        user_id = _require(params, "user_id")
        body = self._body(params, self._USER_UPDATE_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/users/{_seg(user_id)}",
            credentials,
            body=body,
            query=self._query(params, ("login_type",)),
        )
        return {"updated": True, "user_id": user_id}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        user_id = _require(params, "user_id")
        query = {"action": params.get("action", "disassociate")}
        query.update(
            self._query(
                params,
                (
                    "transfer_email",
                    "transfer_meeting",
                    "transfer_webinar",
                    "transfer_recording",
                    "transfer_whiteboard",
                ),
            )
        )
        self._send("DELETE", f"/users/{_seg(user_id)}", credentials, query=query)
        return {"deleted": True, "user_id": user_id, "action": query["action"]}

    def _update_user_status(self, params: dict, credentials: dict) -> dict:
        user_id = _require(params, "user_id")
        action = _require(params, "action")
        body = self._body(params, ("action", "transfer_email"))
        self._send("PUT", f"/users/{_seg(user_id)}/status", credentials, body=body)
        return {"updated": True, "user_id": user_id, "action": action}

    def _update_user_email(self, params: dict, credentials: dict) -> dict:
        user_id = _require(params, "user_id")
        email = _require(params, "email")
        self._send(
            "PUT", f"/users/{_seg(user_id)}/email", credentials, body={"email": email}
        )
        return {"updated": True, "user_id": user_id, "email": email}

    def _check_user_email(self, params: dict, credentials: dict) -> dict:
        email = _require(params, "email")
        data = self._get("/users/email", credentials, {"email": email})
        return {"email": email, "existed_email": bool(data.get("existed_email"))}

    def _check_vanity_name(self, params: dict, credentials: dict) -> dict:
        vanity_name = _require(params, "vanity_name")
        data = self._get(
            "/users/vanity_name", credentials, {"vanity_name": vanity_name}
        )
        return {"vanity_name": vanity_name, "existed": bool(data.get("existed"))}

    def _get_user_summary(self, params: dict, credentials: dict) -> dict:
        return self._get("/users/summary", credentials)

    def _get_user_settings(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        return self._get(
            f"/users/{_seg(user_id)}/settings",
            credentials,
            self._query(params, ("option", "login_type", "custom_query_fields")),
        )

    def _update_user_settings(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        settings = _require(params, "settings")
        self._send(
            "PATCH",
            f"/users/{_seg(user_id)}/settings",
            credentials,
            body=settings,
            query=self._query(params, ("option",)),
        )
        return {"updated": True, "user_id": user_id}

    def _get_user_permissions(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/permissions", credentials)
        return {"permissions": data.get("permissions") or []}

    def _get_meeting_summary_templates(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(
            f"/users/{_seg(user_id)}/meeting_summary_templates", credentials
        )
        return {"templates": data if isinstance(data, list) else []}

    def _list_user_assistants(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/assistants", credentials)
        return {"assistants": data.get("assistants") or []}

    def _add_user_assistants(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        assistants = _require(params, "assistants")
        data = self._send(
            "POST",
            f"/users/{_seg(user_id)}/assistants",
            credentials,
            body={"assistants": assistants},
        )
        return {"ids": data.get("ids", ""), "add_at": data.get("add_at", "")}

    def _delete_user_assistant(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        assistant_id = _require(params, "assistant_id")
        self._send(
            "DELETE",
            f"/users/{_seg(user_id)}/assistants/{_seg(assistant_id)}",
            credentials,
        )
        return {"deleted": True, "user_id": user_id, "assistant_id": assistant_id}

    def _delete_all_user_assistants(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        self._send("DELETE", f"/users/{_seg(user_id)}/assistants", credentials)
        return {"deleted": True, "user_id": user_id}

    def _list_user_schedulers(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/schedulers", credentials)
        return {"schedulers": data.get("schedulers") or []}

    def _delete_user_scheduler(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        scheduler_id = _require(params, "scheduler_id")
        self._send(
            "DELETE",
            f"/users/{_seg(user_id)}/schedulers/{_seg(scheduler_id)}",
            credentials,
        )
        return {"deleted": True, "user_id": user_id, "scheduler_id": scheduler_id}

    def _delete_all_user_schedulers(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        self._send("DELETE", f"/users/{_seg(user_id)}/schedulers", credentials)
        return {"deleted": True, "user_id": user_id}

    def _get_user_presence_status(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/presence_status", credentials)
        return {
            "status": data.get("status", ""),
            "end_time": data.get("end_time", ""),
            "remaining_time": data.get("remaining_time"),
        }

    def _update_user_presence_status(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        status = _require(params, "status")
        body: dict = {"status": status}
        if params.get("duration") is not None:
            body["duration"] = params["duration"]
        self._send(
            "PUT", f"/users/{_seg(user_id)}/presence_status", credentials, body=body
        )
        return {"updated": True, "user_id": user_id, "status": status}

    def _list_collaboration_devices(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/collaboration_devices", credentials)
        return {
            "collaboration_devices": data.get("collaboration_devices") or [],
            "total_records": data.get("total_records", 0),
        }

    def _get_collaboration_device(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        device_id = _require(params, "collaboration_device_id")
        return self._get(
            f"/users/{_seg(user_id)}/collaboration_devices/{_seg(device_id)}",
            credentials,
        )

    # ── Groups, divisions, and contact groups ────────────────────

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        data = self._get("/groups", credentials, self._page_query(params))
        return self._page(data, "groups")

    def _create_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        body = self._body(params, ("name",))
        return self._send("POST", "/groups", credentials, body=body)

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        return self._get(f"/groups/{_seg(group_id)}", credentials)

    def _update_group(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        _require(params, "name")
        body = self._body(params, ("name",))
        self._send("PATCH", f"/groups/{_seg(group_id)}", credentials, body=body)
        return {"updated": True, "group_id": group_id}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        self._send("DELETE", f"/groups/{_seg(group_id)}", credentials)
        return {"deleted": True, "group_id": group_id}

    def _list_group_admins(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        data = self._get(
            f"/groups/{_seg(group_id)}/admins", credentials, self._page_query(params)
        )
        return self._page(data, "admins")

    def _add_group_admins(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        _require(params, "admins")
        body = self._body(params, ("admins",))
        return self._send(
            "POST", f"/groups/{_seg(group_id)}/admins", credentials, body=body
        )

    def _delete_group_admin(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        admin_id = _require(params, "admin_id")
        self._send(
            "DELETE", f"/groups/{_seg(group_id)}/admins/{_seg(admin_id)}", credentials
        )
        return {"deleted": True, "group_id": group_id, "admin_id": admin_id}

    def _list_group_channels(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        data = self._get(f"/groups/{_seg(group_id)}/channels", credentials)
        return {"channels": data.get("channels") or []}

    def _get_group_lock_settings(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        return self._get(
            f"/groups/{_seg(group_id)}/lock_settings",
            credentials,
            self._query(params, ("option",)),
        )

    def _update_group_lock_settings(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        settings = _require(params, "settings")
        self._send(
            "PATCH",
            f"/groups/{_seg(group_id)}/lock_settings",
            credentials,
            body=settings,
            query=self._query(params, ("option",)),
        )
        return {"updated": True, "group_id": group_id}

    def _list_group_members(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        data = self._get(
            f"/groups/{_seg(group_id)}/members", credentials, self._page_query(params)
        )
        return self._page(data, "members")

    def _add_group_members(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        _require(params, "members")
        body = self._body(params, ("members",))
        return self._send(
            "POST", f"/groups/{_seg(group_id)}/members", credentials, body=body
        )

    def _delete_group_member(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        member_id = _require(params, "member_id")
        self._send(
            "DELETE", f"/groups/{_seg(group_id)}/members/{_seg(member_id)}", credentials
        )
        return {"deleted": True, "group_id": group_id, "member_id": member_id}

    def _update_group_member(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        member_id = _require(params, "member_id")
        _require(params, "action")
        body = self._body(params, ("action", "target_group_id"))
        self._send(
            "PATCH",
            f"/groups/{_seg(group_id)}/members/{_seg(member_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "group_id": group_id, "member_id": member_id}

    def _get_group_settings(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        return self._get(
            f"/groups/{_seg(group_id)}/settings",
            credentials,
            self._query(params, ("option", "custom_query_fields")),
        )

    def _update_group_settings(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        settings = _require(params, "settings")
        self._send(
            "PATCH",
            f"/groups/{_seg(group_id)}/settings",
            credentials,
            body=settings,
            query=self._query(params, ("option",)),
        )
        return {"updated": True, "group_id": group_id}

    def _get_group_registration_settings(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        return self._get(
            f"/groups/{_seg(group_id)}/settings/registration",
            credentials,
            self._query(params, ("type",)),
        )

    def _update_group_registration_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _require(params, "group_id")
        body = self._body(
            params, ("approve_type", "questions", "custom_questions", "options")
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/groups/{_seg(group_id)}/settings/registration",
            credentials,
            body=body,
            query=self._query(params, ("type",)),
        )
        return {"updated": True, "group_id": group_id}

    def _delete_group_virtual_backgrounds(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _require(params, "group_id")
        self._send(
            "DELETE",
            f"/groups/{_seg(group_id)}/settings/virtual_backgrounds",
            credentials,
            query=self._query(params, ("file_ids",)),
        )
        return {"deleted": True, "group_id": group_id}

    def _list_divisions(self, params: dict, credentials: dict) -> dict:
        data = self._get("/divisions", credentials, self._page_query(params))
        return self._page(data, "divisions")

    def _create_division(self, params: dict, credentials: dict) -> dict:
        _require(params, "division_name")
        body = self._body(params, ("division_name", "division_description"))
        return self._send("POST", "/divisions", credentials, body=body)

    def _get_division(self, params: dict, credentials: dict) -> dict:
        division_id = _require(params, "division_id")
        return self._get(f"/divisions/{_seg(division_id)}", credentials)

    def _update_division(self, params: dict, credentials: dict) -> dict:
        division_id = _require(params, "division_id")
        body = self._body(params, ("division_name", "division_description"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send("PATCH", f"/divisions/{_seg(division_id)}", credentials, body=body)
        return {"updated": True, "division_id": division_id}

    def _delete_division(self, params: dict, credentials: dict) -> dict:
        division_id = _require(params, "division_id")
        self._send("DELETE", f"/divisions/{_seg(division_id)}", credentials)
        return {"deleted": True, "division_id": division_id}

    def _list_division_members(self, params: dict, credentials: dict) -> dict:
        division_id = _require(params, "division_id")
        data = self._get(
            f"/divisions/{_seg(division_id)}/users",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "users")

    def _assign_division_members(self, params: dict, credentials: dict) -> dict:
        division_id = _require(params, "division_id")
        _require(params, "users")
        body = self._body(params, ("users",))
        return self._send(
            "POST", f"/divisions/{_seg(division_id)}/users", credentials, body=body
        )

    def _list_contact_groups(self, params: dict, credentials: dict) -> dict:
        data = self._get("/contacts/groups", credentials, self._page_query(params))
        return self._page(data, "groups")

    def _create_contact_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "group_name")
        body = self._body(
            params, ("group_name", "description", "group_privacy", "group_members")
        )
        return self._send("POST", "/contacts/groups", credentials, body=body)

    def _get_contact_group(self, params: dict, credentials: dict) -> dict:
        contact_group_id = _require(params, "contact_group_id")
        return self._get(f"/contacts/groups/{_seg(contact_group_id)}", credentials)

    def _update_contact_group(self, params: dict, credentials: dict) -> dict:
        contact_group_id = _require(params, "contact_group_id")
        body = self._body(params, ("name", "description", "privacy"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/contacts/groups/{_seg(contact_group_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "contact_group_id": contact_group_id}

    def _delete_contact_group(self, params: dict, credentials: dict) -> dict:
        contact_group_id = _require(params, "contact_group_id")
        self._send("DELETE", f"/contacts/groups/{_seg(contact_group_id)}", credentials)
        return {"deleted": True, "contact_group_id": contact_group_id}

    def _list_contact_group_members(self, params: dict, credentials: dict) -> dict:
        contact_group_id = _require(params, "contact_group_id")
        data = self._get(
            f"/contacts/groups/{_seg(contact_group_id)}/members",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "group_members")

    def _add_contact_group_members(self, params: dict, credentials: dict) -> dict:
        contact_group_id = _require(params, "contact_group_id")
        _require(params, "group_members")
        body = self._body(params, ("group_members",))
        return self._send(
            "POST",
            f"/contacts/groups/{_seg(contact_group_id)}/members",
            credentials,
            body=body,
        )

    def _remove_contact_group_members(self, params: dict, credentials: dict) -> dict:
        contact_group_id = _require(params, "contact_group_id")
        _require(params, "member_ids")
        self._send(
            "DELETE",
            f"/contacts/groups/{_seg(contact_group_id)}/members",
            credentials,
            query=self._query(params, ("member_ids",)),
        )
        return {"removed": True, "contact_group_id": contact_group_id}

    # ── Reports ──────────────────────────────────────────────────

    def _get_daily_usage_report(self, params: dict, credentials: dict) -> dict:
        return self._get(
            "/report/daily",
            credentials,
            self._query(params, ("year", "month", "group_id")),
        )

    def _get_active_hosts_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/report/users", credentials, self._page_query(params, ("type", "group_id"))
        )
        return self._page(data, "users")

    def _list_user_meeting_reports(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            f"/report/users/{_seg(user_id)}/meetings",
            credentials,
            self._page_query(params, ("type",)),
        )
        return self._page(data, "meetings")

    def _get_meeting_report(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(f"/report/meetings/{_uuid_seg(meeting_id)}", credentials)

    def _list_meeting_report_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/report/meetings/{_uuid_seg(meeting_id)}/participants",
            credentials,
            self._page_query(params, ("include_fields",)),
        )
        return self._page(data, "participants")

    def _get_meeting_poll_report(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(f"/report/meetings/{_uuid_seg(meeting_id)}/polls", credentials)

    def _get_meeting_qa_report(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(f"/report/meetings/{_uuid_seg(meeting_id)}/qa", credentials)

    def _get_meeting_survey_report(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(
            f"/report/meetings/{_uuid_seg(meeting_id)}/survey", credentials
        )

    def _get_webinar_report(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(f"/report/webinars/{_uuid_seg(webinar_id)}", credentials)

    def _list_webinar_report_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/report/webinars/{_uuid_seg(webinar_id)}/participants",
            credentials,
            self._page_query(params, ("include_fields",)),
        )
        return self._page(data, "participants")

    def _get_webinar_poll_report(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(f"/report/webinars/{_uuid_seg(webinar_id)}/polls", credentials)

    def _get_webinar_qa_report(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(f"/report/webinars/{_uuid_seg(webinar_id)}/qa", credentials)

    def _get_webinar_survey_report(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(
            f"/report/webinars/{_uuid_seg(webinar_id)}/survey", credentials
        )

    def _get_telephone_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/report/telephone",
            credentials,
            self._page_query(params, ("type", "query_date_type")),
        )
        return self._page(data, "telephony_usage")

    def _get_cloud_recording_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        query = self._query(params, ("group_id",))
        query.update(self._date_range(params))
        return self._get("/report/cloud_recording", credentials, query)

    def _get_operation_logs_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/report/operationlogs",
            credentials,
            self._page_query(params, ("category_type",)),
        )
        return self._page(data, "operation_logs")

    def _get_sign_in_activity_report(self, params: dict, credentials: dict) -> dict:
        data = self._get("/report/activities", credentials, self._page_query(params))
        return self._page(data, "activity_logs")

    def _get_billing_report(self, params: dict, credentials: dict) -> dict:
        return self._get("/report/billing", credentials)

    def _get_billing_invoices_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "billing_id")
        return self._get(
            "/report/billing/invoices",
            credentials,
            self._query(params, ("billing_id",)),
        )

    def _get_upcoming_events_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/report/upcoming_events",
            credentials,
            self._page_query(params, ("type", "group_id")),
        )
        return self._page(data, "upcoming_events")

    def _get_history_meetings_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/report/history_meetings",
            credentials,
            self._page_query(
                params,
                (
                    "date_type",
                    "meeting_type",
                    "report_type",
                    "search_key",
                    "group_id",
                    "meeting_feature",
                ),
            ),
        )
        return self._page(data, "history_meetings")

    def _get_meeting_activities_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        _require(params, "activity_type")
        data = self._get(
            "/report/meeting_activities",
            credentials,
            self._page_query(params, ("activity_type", "meeting_number", "search_key")),
        )
        return self._page(data, "meeting_activity_logs")

    def _get_disclaimer_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/report/disclaimer",
            credentials,
            self._page_query(params, ("search_value", "disclaimer_type", "group_id")),
        )
        return self._page(data, "disclaimer_records")

    def _get_remote_support_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/report/remote_support", credentials, self._page_query(params)
        )
        return self._page(data, "remote_support_logs")

    # ── Dashboards ───────────────────────────────────────────────

    def _list_dashboard_meetings(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/metrics/meetings",
            credentials,
            self._page_query(
                params,
                (
                    "type",
                    "group_id",
                    "group_include_participant",
                    "include_fields",
                    "query_date_type",
                ),
            ),
        )
        return self._page(data, "meetings")

    def _list_dashboard_webinars(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/metrics/webinars",
            credentials,
            self._page_query(
                params,
                ("type", "group_id", "group_include_participant", "query_date_type"),
            ),
        )
        return self._page(data, "webinars")

    def _get_dashboard_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        return self._get(
            f"/metrics/meetings/{_uuid_seg(meeting_id)}",
            credentials,
            self._query(params, ("type",)),
        )

    def _list_dashboard_meeting_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/metrics/meetings/{_uuid_seg(meeting_id)}/participants",
            credentials,
            self._page_query(params, ("type", "include_fields")),
        )
        return self._page(data, "participants")

    def _list_dashboard_meeting_participants_qos(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/metrics/meetings/{_uuid_seg(meeting_id)}/participants/qos",
            credentials,
            self._query(params, ("type", "page_size", "next_page_token")),
        )
        return self._page(data, "participants")

    def _get_dashboard_meeting_participant_qos(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        participant_id = _require(params, "participant_id")
        return self._get(
            f"/metrics/meetings/{_uuid_seg(meeting_id)}/participants/{_seg(participant_id)}/qos",
            credentials,
            self._query(params, ("type",)),
        )

    def _get_dashboard_meeting_feedback(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/metrics/meetings/{_uuid_seg(meeting_id)}/participants/satisfaction",
            credentials,
            self._page_query(params, ("type",)),
        )
        return self._page(data, "participants")

    def _get_dashboard_meeting_sharing(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        data = self._get(
            f"/metrics/meetings/{_uuid_seg(meeting_id)}/participants/sharing",
            credentials,
            self._page_query(params, ("type",)),
        )
        return self._page(data, "participants")

    def _get_dashboard_webinar(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(
            f"/metrics/webinars/{_uuid_seg(webinar_id)}",
            credentials,
            self._query(params, ("type",)),
        )

    def _list_dashboard_webinar_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/metrics/webinars/{_uuid_seg(webinar_id)}/participants",
            credentials,
            self._page_query(params, ("type", "include_fields")),
        )
        return self._page(data, "participants")

    def _list_dashboard_webinar_participants_qos(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/metrics/webinars/{_uuid_seg(webinar_id)}/participants/qos",
            credentials,
            self._query(params, ("type", "page_size", "next_page_token")),
        )
        return self._page(data, "participants")

    def _get_dashboard_webinar_participant_qos(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        participant_id = _require(params, "participant_id")
        return self._get(
            f"/metrics/webinars/{_uuid_seg(webinar_id)}/participants/{_seg(participant_id)}/qos",
            credentials,
            self._query(params, ("type",)),
        )

    def _get_dashboard_webinar_feedback(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/metrics/webinars/{_uuid_seg(webinar_id)}/participants/satisfaction",
            credentials,
            self._page_query(params, ("type",)),
        )
        return self._page(data, "participants")

    def _get_dashboard_webinar_sharing(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        data = self._get(
            f"/metrics/webinars/{_uuid_seg(webinar_id)}/participants/sharing",
            credentials,
            self._page_query(params, ("type",)),
        )
        return self._page(data, "participants")

    def _list_dashboard_zoom_rooms(self, params: dict, credentials: dict) -> dict:
        data = self._get("/metrics/zoomrooms", credentials, self._page_query(params))
        return self._page(data, "zoom_rooms")

    def _get_dashboard_zoom_room(self, params: dict, credentials: dict) -> dict:
        zoom_room_id = _require(params, "zoom_room_id")
        _require(params, "from_date")
        _require(params, "to_date")
        return self._get(
            f"/metrics/zoomrooms/{_seg(zoom_room_id)}",
            credentials,
            self._page_query(params),
        )

    def _get_top_zoom_room_issues(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        query = self._date_range(params)
        return self._get("/metrics/zoomrooms/issues", credentials, query)

    def _list_top_zoom_rooms_with_issues(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        query = self._date_range(params)
        return self._get("/metrics/issues/zoomrooms", credentials, query)

    def _get_zoom_room_issues(self, params: dict, credentials: dict) -> dict:
        zoom_room_id = _require(params, "zoom_room_id")
        _require(params, "from_date")
        _require(params, "to_date")
        return self._get(
            f"/metrics/issues/zoomrooms/{_seg(zoom_room_id)}",
            credentials,
            self._page_query(params),
        )

    def _get_crc_port_usage(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        query = self._date_range(params)
        return self._get("/metrics/crc", credentials, query)

    def _get_chat_metrics(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get("/metrics/chat", credentials, self._page_query(params))
        return self._page(data, "users")

    def _list_client_feedback(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        query = self._date_range(params)
        data = self._get("/metrics/client/feedback", credentials, query)
        return {
            "client_feedbacks": data.get("client_feedbacks") or [],
            "total_records": data.get("total_records", 0),
        }

    def _get_client_feedback_details(self, params: dict, credentials: dict) -> dict:
        feedback_id = _require(params, "feedback_id")
        data = self._get(
            f"/metrics/client/feedback/{_seg(feedback_id)}",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "client_feedback_details")

    def _list_client_satisfaction(self, params: dict, credentials: dict) -> dict:
        query = self._date_range(params)
        data = self._get("/metrics/client/satisfaction", credentials, query)
        return {
            "client_satisfaction": data.get("client_satisfaction") or [],
            "total_records": data.get("total_records", 0),
        }

    def _list_client_versions(self, params: dict, credentials: dict) -> dict:
        data = self._get("/metrics/client_versions", credentials)
        return {"client_versions": data.get("client_versions") or []}

    def _get_meeting_quality_scores(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        query = self._query(params, ("type",))
        query.update(self._date_range(params))
        return self._get("/metrics/quality", credentials, query)

    def _get_ai_adoption(self, params: dict, credentials: dict) -> dict:
        return self._get("/metrics/ai/adoption", credentials)

    def _get_ai_kpis(self, params: dict, credentials: dict) -> dict:
        return self._get(
            "/metrics/ai/kpis",
            credentials,
            self._query(params, ("group_id", "dept", "range_type")),
        )

    def _get_ai_usage_details(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/metrics/ai/usage/details",
            credentials,
            self._page_query(params, ("group_id", "dept", "order_by")),
        )
        return self._page(data, "details")

    def _get_ai_usage_trend(self, params: dict, credentials: dict) -> dict:
        query = self._query(params, ("group_id", "dept", "feature"))
        query.update(self._date_range(params))
        return self._get("/metrics/ai/usage/trend", credentials, query)

    def _get_ai_companion_roi_kpis(self, params: dict, credentials: dict) -> dict:
        return self._get(
            "/metrics/aic/roi/kpis",
            credentials,
            self._query(
                params,
                (
                    "group_id",
                    "dept",
                    "range_type",
                    "host_saving_factor",
                    "participant_saving_factor",
                    "benefiting_meetings_percent",
                ),
            ),
        )

    def _get_ai_companion_summary_usage(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/metrics/aic/roi/meeting_summary_usage",
            credentials,
            self._page_query(
                params,
                (
                    "group_id",
                    "dept",
                    "host_saving_factor",
                    "participant_saving_factor",
                    "benefiting_meetings_percent",
                ),
            ),
        )
        return self._page(data, "meeting_summary_usage")

    # ── Account administration ───────────────────────────────────

    def _get_account_settings(self, params: dict, credentials: dict) -> dict:
        return self._get(
            "/accounts/me/settings",
            credentials,
            self._query(params, ("option", "custom_query_fields")),
        )

    def _update_account_settings(self, params: dict, credentials: dict) -> dict:
        settings = _require(params, "settings")
        self._send(
            "PATCH",
            "/accounts/me/settings",
            credentials,
            body=settings,
            query=self._query(params, ("option",)),
        )
        return {"updated": True}

    def _update_account_lock_settings(self, params: dict, credentials: dict) -> dict:
        settings = _require(params, "settings")
        self._send("PATCH", "/accounts/me/lock_settings", credentials, body=settings)
        return {"updated": True}

    def _update_account_owner(self, params: dict, credentials: dict) -> dict:
        _require(params, "email")
        body = self._body(params, ("email",))
        self._send("PUT", "/accounts/me/owner", credentials, body=body)
        return {"updated": True}

    def _delete_account_virtual_backgrounds(
        self, params: dict, credentials: dict
    ) -> dict:
        self._send(
            "DELETE",
            "/accounts/me/settings/virtual_backgrounds",
            credentials,
            query=self._query(params, ("file_ids",)),
        )
        return {"deleted": True}

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        data = self._get("/roles", credentials, self._query(params, ("type",)))
        return {
            "roles": data.get("roles") or [],
            "total_records": data.get("total_records", 0),
        }

    def _create_role(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        body = self._body(params, ("name", "description", "privileges", "type"))
        return self._send("POST", "/roles", credentials, body=body)

    def _get_role(self, params: dict, credentials: dict) -> dict:
        role_id = _require(params, "role_id")
        return self._get(f"/roles/{_seg(role_id)}", credentials)

    def _update_role(self, params: dict, credentials: dict) -> dict:
        role_id = _require(params, "role_id")
        body = self._body(
            params, ("name", "description", "privileges", "sub_account_privileges")
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send("PATCH", f"/roles/{_seg(role_id)}", credentials, body=body)
        return {"updated": True, "role_id": role_id}

    def _delete_role(self, params: dict, credentials: dict) -> dict:
        role_id = _require(params, "role_id")
        self._send("DELETE", f"/roles/{_seg(role_id)}", credentials)
        return {"deleted": True, "role_id": role_id}

    def _list_role_members(self, params: dict, credentials: dict) -> dict:
        role_id = _require(params, "role_id")
        data = self._get(
            f"/roles/{_seg(role_id)}/members", credentials, self._page_query(params)
        )
        return self._page(data, "members")

    def _assign_role_members(self, params: dict, credentials: dict) -> dict:
        role_id = _require(params, "role_id")
        _require(params, "members")
        body = self._body(params, ("members",))
        return self._send(
            "POST", f"/roles/{_seg(role_id)}/members", credentials, body=body
        )

    def _unassign_role_member(self, params: dict, credentials: dict) -> dict:
        role_id = _require(params, "role_id")
        member_id = _require(params, "member_id")
        self._send(
            "DELETE", f"/roles/{_seg(role_id)}/members/{_seg(member_id)}", credentials
        )
        return {"removed": True, "role_id": role_id, "member_id": member_id}

    def _get_sso_capabilities(self, params: dict, credentials: dict) -> dict:
        return self._get("/sso/capabilities", credentials)

    def _list_sso_configurations(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/sso/configurations",
            credentials,
            self._query(params, ("config_type", "status")),
        )
        return {
            "configurations": data.get("configurations") or [],
            "total_records": data.get("total_records", 0),
        }

    def _create_sso_configuration(self, params: dict, credentials: dict) -> dict:
        _require(params, "config_type")
        _require(params, "saml")
        body = self._body(
            params,
            (
                "config_type",
                "saml",
                "title",
                "description",
                "save_response_log_enabled",
                "security",
                "visibility",
            ),
        )
        return self._send("POST", "/sso/configurations", credentials, body=body)

    def _get_sso_configuration(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        return self._get(f"/sso/configurations/{_seg(config_id)}", credentials)

    def _update_sso_configuration(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        _require(params, "saml")
        body = self._body(
            params,
            (
                "config_type",
                "saml",
                "title",
                "description",
                "save_response_log_enabled",
                "security",
                "visibility",
            ),
        )
        return self._send(
            "PATCH", f"/sso/configurations/{_seg(config_id)}", credentials, body=body
        )

    def _delete_sso_configuration(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        self._send("DELETE", f"/sso/configurations/{_seg(config_id)}", credentials)
        return {"deleted": True, "config_id": config_id}

    def _update_sso_configuration_status(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        _require(params, "status")
        body = self._body(params, ("status",))
        return self._send(
            "PATCH",
            f"/sso/configurations/{_seg(config_id)}/status",
            credentials,
            body=body,
        )

    def _list_sso_certificates(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        data = self._get(
            f"/sso/configurations/{_seg(config_id)}/certificates",
            credentials,
            self._query(params, ("type",)),
        )
        return {
            "certificates": data.get("certificates") or [],
            "total_records": data.get("total_records", 0),
        }

    def _create_sso_certificate(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        _require(params, "name")
        body = self._body(params, ("name", "key_size", "valid_years"))
        return self._send(
            "POST",
            f"/sso/configurations/{_seg(config_id)}/certificates",
            credentials,
            body=body,
        )

    def _update_sso_certificate(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        certificate_id = _require(params, "certificate_id")
        _require(params, "name")
        body = self._body(params, ("name",))
        return self._send(
            "PATCH",
            f"/sso/configurations/{_seg(config_id)}/certificates/{_seg(certificate_id)}",
            credentials,
            body=body,
        )

    def _delete_sso_certificate(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        certificate_id = _require(params, "certificate_id")
        self._send(
            "DELETE",
            f"/sso/configurations/{_seg(config_id)}/certificates/{_seg(certificate_id)}",
            credentials,
        )
        return {
            "deleted": True,
            "config_id": config_id,
            "certificate_id": certificate_id,
        }

    def _get_sso_mapping(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        return self._get(f"/sso/configurations/{_seg(config_id)}/mapping", credentials)

    def _update_sso_mapping(self, params: dict, credentials: dict) -> dict:
        config_id = _require(params, "config_id")
        body = self._body(params, ("basic", "default_license"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        return self._send(
            "PATCH",
            f"/sso/configurations/{_seg(config_id)}/mapping",
            credentials,
            body=body,
        )

    def _list_sso_login_logs(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/sso/login_logs",
            credentials,
            self._page_query(
                params,
                (
                    "query_start_time",
                    "query_end_time",
                    "login_status",
                    "error_code",
                    "config_id",
                    "email",
                ),
            ),
        )
        return self._page(data, "logs")

    def _get_sso_login_log(self, params: dict, credentials: dict) -> dict:
        tracking_id = _require(params, "tracking_id")
        return self._get(f"/sso/login_logs/{_seg(tracking_id)}", credentials)

    def _get_sso_settings(self, params: dict, credentials: dict) -> dict:
        return self._get("/sso/settings", credentials)

    def _update_sso_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_provisioning")
        body = self._body(params, ("user_provisioning",))
        return self._send("PATCH", "/sso/settings", credentials, body=body)

    def _get_sso_status(self, params: dict, credentials: dict) -> dict:
        return self._get("/sso/status", credentials)

    def _update_sso_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "sso_enabled")
        body = self._body(params, ("sso_enabled",))
        return self._send("PATCH", "/sso/status", credentials, body=body)

    def _list_information_barrier_policies(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._get(
            "/information_barriers/policies", credentials, self._page_query(params)
        )
        return self._page(data, "policies")

    def _create_information_barrier_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "policy_id")
        _require(params, "policy_name")
        _require(params, "assigned_group_id")
        _require(params, "to_group_id")
        _require(params, "type")
        _require(params, "status")
        _require(params, "settings")
        body = self._body(
            params,
            (
                "policy_name",
                "assigned_group_id",
                "to_group_id",
                "type",
                "status",
                "settings",
            ),
        )
        body["id"] = params["policy_id"]
        return self._send(
            "POST", "/information_barriers/policies", credentials, body=body
        )

    def _get_information_barrier_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _require(params, "policy_id")
        return self._get(
            f"/information_barriers/policies/{_seg(policy_id)}", credentials
        )

    def _update_information_barrier_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        policy_id = _require(params, "policy_id")
        _require(params, "policy_name")
        _require(params, "assigned_group_id")
        _require(params, "to_group_id")
        _require(params, "type")
        _require(params, "status")
        _require(params, "settings")
        body = self._body(
            params,
            (
                "policy_name",
                "assigned_group_id",
                "to_group_id",
                "type",
                "status",
                "settings",
            ),
        )
        body["id"] = params["policy_id"]
        return self._send(
            "PATCH",
            f"/information_barriers/policies/{_seg(policy_id)}",
            credentials,
            body=body,
        )

    def _delete_information_barrier_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        policy_id = _require(params, "policy_id")
        self._send(
            "DELETE", f"/information_barriers/policies/{_seg(policy_id)}", credentials
        )
        return {"deleted": True, "policy_id": policy_id}

    def _list_data_requests(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/data_requests/requests", credentials, self._page_query(params)
        )
        return self._page(data, "records")

    def _create_data_request(self, params: dict, credentials: dict) -> dict:
        _require(params, "emails")
        _require(params, "start_date")
        _require(params, "end_date")
        body = self._body(params, ("emails", "start_date", "end_date"))
        body["request_type"] = "EXPORT"
        return self._send("POST", "/data_requests/requests", credentials, body=body)

    def _list_data_request_files(self, params: dict, credentials: dict) -> dict:
        request_id = _require(params, "request_id")
        data = self._get(
            f"/data_requests/requests/{_seg(request_id)}",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "file_records")

    def _get_data_request_file_url(self, params: dict, credentials: dict) -> dict:
        file_id = _require(params, "file_id")
        return self._get(f"/data_requests/files/{_seg(file_id)}/url", credentials)

    def _cancel_data_request(self, params: dict, credentials: dict) -> dict:
        request_id = _require(params, "request_id")
        self._send("DELETE", f"/data_requests/requests/{_seg(request_id)}", credentials)
        return {"cancelled": True, "request_id": request_id}

    def _list_managed_surveys(self, params: dict, credentials: dict) -> dict:
        data = self._get("/surveys", credentials, self._page_query(params))
        return self._page(data, "surveys")

    def _get_managed_survey(self, params: dict, credentials: dict) -> dict:
        survey_id = _require(params, "survey_id")
        return self._get(f"/surveys/{_seg(survey_id)}", credentials)

    def _list_managed_survey_instances(self, params: dict, credentials: dict) -> dict:
        survey_id = _require(params, "survey_id")
        data = self._get(
            f"/surveys/{_seg(survey_id)}/instances",
            credentials,
            self._page_query(params, ("instance_id",)),
        )
        return self._page(data, "survey_instances")

    def _list_managed_survey_answers(self, params: dict, credentials: dict) -> dict:
        survey_id = _require(params, "survey_id")
        data = self._get(
            f"/surveys/{_seg(survey_id)}/answers",
            credentials,
            self._page_query(
                params, ("instance_id", "submit_time_start", "submit_time_end")
            ),
        )
        return self._page(data, "survey_answers")

    def _list_channel_survey_instances(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        data = self._get(
            f"/surveys/channels/{_seg(channel_id)}/instances",
            credentials,
            self._page_query(params, ("survey_id",)),
        )
        return self._page(data, "survey_instances")

    # ── Archiving, in-meeting controls, webinar branding ─────────

    def _list_archived_files(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/archive_files",
            credentials,
            self._page_query(
                params, ("query_date_type", "group_id", "group_ids", "file_type")
            ),
        )
        return self._page(data, "meetings")

    def _list_archive_download_audit(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/archive_files/download_audit", credentials, self._page_query(params)
        )
        return self._page(data, "meetings")

    def _get_archived_file_statistics(self, params: dict, credentials: dict) -> dict:
        query = self._date_range(params)
        return self._get("/archive_files/statistics", credentials, query)

    def _update_archived_file_auto_delete(
        self, params: dict, credentials: dict
    ) -> dict:
        archive_file_id = _require(params, "archive_file_id")
        _require(params, "auto_delete")
        body = self._body(params, ("auto_delete",))
        self._send(
            "PATCH", f"/archive_files/{_seg(archive_file_id)}", credentials, body=body
        )
        return {"updated": True, "archive_file_id": archive_file_id}

    def _get_meeting_archived_files(self, params: dict, credentials: dict) -> dict:
        meeting_uuid = _require(params, "meeting_uuid")
        return self._get(
            f"/past_meetings/{_uuid_seg(meeting_uuid)}/archive_files", credentials
        )

    def _delete_meeting_archived_files(self, params: dict, credentials: dict) -> dict:
        meeting_uuid = _require(params, "meeting_uuid")
        self._send(
            "DELETE",
            f"/past_meetings/{_uuid_seg(meeting_uuid)}/archive_files",
            credentials,
        )
        return {"deleted": True, "meeting_uuid": meeting_uuid}

    def _add_meeting_app(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        body = self._body(params, ("target", "user_ids", "share_with"))
        return self._send(
            "POST",
            f"/meetings/{_uuid_seg(meeting_id)}/open_apps",
            credentials,
            body=body,
        )

    def _delete_meeting_app(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        self._send(
            "DELETE", f"/meetings/{_uuid_seg(meeting_id)}/open_apps", credentials
        )
        return {"deleted": True, "meeting_id": meeting_id}

    def _delete_live_meeting_message(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        message_id = _require(params, "message_id")
        self._send(
            "DELETE",
            f"/live_meetings/{_uuid_seg(meeting_id)}/chat/messages/{_seg(message_id)}",
            credentials,
            query=self._query(params, ("file_ids",)),
        )
        return {"deleted": True, "meeting_id": meeting_id, "message_id": message_id}

    def _update_live_meeting_message(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        message_id = _require(params, "message_id")
        _require(params, "message_content")
        body = self._body(params, ("message_content",))
        self._send(
            "PATCH",
            f"/live_meetings/{_uuid_seg(meeting_id)}/chat/messages/{_seg(message_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "meeting_id": meeting_id, "message_id": message_id}

    def _control_live_meeting(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        _require(params, "method")
        body = self._body(params, ("method", "params"))
        self._send(
            "PATCH",
            f"/live_meetings/{_uuid_seg(meeting_id)}/events",
            credentials,
            body=body,
        )
        return {"accepted": True, "meeting_id": meeting_id}

    def _update_live_meeting_rtms_app_status(
        self, params: dict, credentials: dict
    ) -> dict:
        meeting_id = _require(params, "meeting_id")
        _require(params, "action")
        body = self._body(params, ("action", "settings"))
        self._send(
            "PATCH",
            f"/live_meetings/{_uuid_seg(meeting_id)}/rtms_app/status",
            credentials,
            body=body,
        )
        return {"updated": True, "meeting_id": meeting_id}

    def _delete_live_webinar_message(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        message_id = _require(params, "message_id")
        self._send(
            "DELETE",
            f"/live_webinars/{_uuid_seg(webinar_id)}/chat/messages/{_seg(message_id)}",
            credentials,
            query=self._query(params, ("file_ids",)),
        )
        return {"deleted": True, "webinar_id": webinar_id, "message_id": message_id}

    def _batch_create_meeting_polls(self, params: dict, credentials: dict) -> dict:
        meeting_id = _require(params, "meeting_id")
        _require(params, "polls")
        body = self._body(params, ("polls",))
        data = self._send(
            "POST",
            f"/meetings/{_uuid_seg(meeting_id)}/batch_polls",
            credentials,
            body=body,
        )
        return {"polls": data.get("polls") or []}

    def _get_webinar_branding(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        return self._get(f"/webinars/{_uuid_seg(webinar_id)}/branding", credentials)

    def _create_webinar_name_tag(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        for key in ("name", "text_color", "accent_color", "background_color"):
            _require(params, key)
        body = self._body(
            params,
            (
                "name",
                "text_color",
                "accent_color",
                "background_color",
                "is_default",
                "set_default_for_all_panelists",
            ),
        )
        return self._send(
            "POST",
            f"/webinars/{_uuid_seg(webinar_id)}/branding/name_tags",
            credentials,
            body=body,
        )

    def _delete_webinar_name_tags(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        _require(params, "name_tag_ids")
        self._send(
            "DELETE",
            f"/webinars/{_uuid_seg(webinar_id)}/branding/name_tags",
            credentials,
            query=self._query(params, ("name_tag_ids",)),
        )
        return {"deleted": True, "webinar_id": webinar_id}

    def _update_webinar_name_tag(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        name_tag_id = _require(params, "name_tag_id")
        body = self._body(
            params,
            (
                "name",
                "text_color",
                "accent_color",
                "background_color",
                "is_default",
                "set_default_for_all_panelists",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/webinars/{_uuid_seg(webinar_id)}/branding/name_tags/{_seg(name_tag_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "webinar_id": webinar_id, "name_tag_id": name_tag_id}

    def _delete_webinar_virtual_backgrounds(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        _require(params, "virtual_background_ids")
        query = {"ids": params["virtual_background_ids"]}
        self._send(
            "DELETE",
            f"/webinars/{_uuid_seg(webinar_id)}/branding/virtual_backgrounds",
            credentials,
            query=query,
        )
        return {"deleted": True, "webinar_id": webinar_id}

    def _set_webinar_default_virtual_background(
        self, params: dict, credentials: dict
    ) -> dict:
        webinar_id = _require(params, "webinar_id")
        _require(params, "virtual_background_id")
        query = {"id": params["virtual_background_id"]}
        query.update(self._query(params, ("set_default_for_all_panelists",)))
        self._send(
            "PATCH",
            f"/webinars/{_uuid_seg(webinar_id)}/branding/virtual_backgrounds",
            credentials,
            query=query,
        )
        return {"updated": True, "webinar_id": webinar_id}

    def _delete_webinar_wallpaper(self, params: dict, credentials: dict) -> dict:
        webinar_id = _require(params, "webinar_id")
        self._send(
            "DELETE",
            f"/webinars/{_uuid_seg(webinar_id)}/branding/wallpaper",
            credentials,
        )
        return {"deleted": True, "webinar_id": webinar_id}

    def _list_tracking_fields(self, params: dict, credentials: dict) -> dict:
        data = self._get("/tracking_fields", credentials)
        return {
            "tracking_fields": data.get("tracking_fields") or [],
            "total_records": data.get("total_records", 0),
        }

    def _create_tracking_field(self, params: dict, credentials: dict) -> dict:
        _require(params, "field")
        body = self._body(
            params, ("field", "required", "visible", "recommended_values")
        )
        return self._send("POST", "/tracking_fields", credentials, body=body)

    def _get_tracking_field(self, params: dict, credentials: dict) -> dict:
        field_id = _require(params, "field_id")
        return self._get(f"/tracking_fields/{_seg(field_id)}", credentials)

    def _update_tracking_field(self, params: dict, credentials: dict) -> dict:
        field_id = _require(params, "field_id")
        body = self._body(
            params, ("field", "required", "visible", "recommended_values")
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH", f"/tracking_fields/{_seg(field_id)}", credentials, body=body
        )
        return {"updated": True, "field_id": field_id}

    def _delete_tracking_field(self, params: dict, credentials: dict) -> dict:
        field_id = _require(params, "field_id")
        self._send("DELETE", f"/tracking_fields/{_seg(field_id)}", credentials)
        return {"deleted": True, "field_id": field_id}

    # ── User features, PAC, and TSP accounts ─────────────────────

    def _bulk_update_user_features(self, params: dict, credentials: dict) -> dict:
        _require(params, "feature_type")
        _require(params, "feature_value")
        _require(params, "users")
        body = self._body(
            params,
            (
                "feature_type",
                "feature_value",
                "users",
                "subscription_id",
                "license_info_list",
            ),
        )
        return self._send("POST", "/users/features", credentials, body=body)

    def _get_meeting_template(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        template_id = _require(params, "template_id")
        return self._get(
            f"/users/{_seg(user_id)}/meeting_templates/{_seg(template_id)}", credentials
        )

    def _delete_user_picture(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        self._send("DELETE", f"/users/{_seg(user_id)}/picture", credentials)
        return {"deleted": True, "user_id": user_id}

    def _get_user_sensitive_label_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "label_id")
        return self._get(
            f"/users/{_seg(user_id)}/settings/sensitive_label",
            credentials,
            self._query(params, ("label_id",)),
        )

    def _delete_user_virtual_backgrounds(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        self._send(
            "DELETE",
            f"/users/{_seg(user_id)}/settings/virtual_backgrounds",
            credentials,
            query=self._query(params, ("file_ids",)),
        )
        return {"deleted": True, "user_id": user_id}

    def _revoke_user_sso_token(self, params: dict, credentials: dict) -> dict:
        user_id = _require(params, "user_id")
        self._send("DELETE", f"/users/{_seg(user_id)}/token", credentials)
        return {"revoked": True, "user_id": user_id}

    def _list_user_pac_accounts(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/pac", credentials)
        # participant_password and listen_only_password: PAC dial in PINs.
        return {
            "pac_accounts": [
                scrub.drop(item, ["participant_password", "listen_only_password"])
                for item in data.get("pac_accounts") or []
            ]
        }

    def _get_account_tsp(self, params: dict, credentials: dict) -> dict:
        return self._get("/tsp", credentials)

    def _update_account_tsp(self, params: dict, credentials: dict) -> dict:
        body = self._body(
            params,
            (
                "tsp_provider",
                "enable",
                "tsp_enabled",
                "tsp_bridge",
                "dial_in_number_unrestricted",
                "master_account_setting_extended",
                "modify_credential_forbidden",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send("PATCH", "/tsp", credentials, body=body)
        return {"updated": True}

    def _list_user_tsp_accounts(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(f"/users/{_seg(user_id)}/tsp", credentials)
        # leader_pin: host PIN that starts the user's TSP audio conference.
        return {
            "tsp_accounts": [
                scrub.drop(item, ["leader_pin"])
                for item in data.get("tsp_accounts") or []
            ]
        }

    def _add_user_tsp_account(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "conference_code")
        _require(params, "leader_pin")
        body = self._body(
            params, ("conference_code", "leader_pin", "tsp_bridge", "dial_in_numbers")
        )
        return self._send("POST", f"/users/{_seg(user_id)}/tsp", credentials, body=body)

    def _get_user_tsp_account(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        tsp_id = _require(params, "tsp_id")
        data = self._get(f"/users/{_seg(user_id)}/tsp/{_seg(tsp_id)}", credentials)
        # leader_pin: host PIN that starts the user's TSP audio conference.
        return scrub.drop(data, ["leader_pin"])

    def _update_user_tsp_account(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        tsp_id = _require(params, "tsp_id")
        _require(params, "conference_code")
        _require(params, "leader_pin")
        body = self._body(
            params, ("conference_code", "leader_pin", "tsp_bridge", "dial_in_numbers")
        )
        self._send(
            "PATCH",
            f"/users/{_seg(user_id)}/tsp/{_seg(tsp_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "user_id": user_id, "tsp_id": tsp_id}

    def _delete_user_tsp_account(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        tsp_id = _require(params, "tsp_id")
        self._send("DELETE", f"/users/{_seg(user_id)}/tsp/{_seg(tsp_id)}", credentials)
        return {"deleted": True, "user_id": user_id, "tsp_id": tsp_id}

    def _update_user_tsp_settings(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "audio_url")
        body = self._body(params, ("audio_url",))
        self._send(
            "PATCH", f"/users/{_seg(user_id)}/tsp/settings", credentials, body=body
        )
        return {"updated": True, "user_id": user_id}

    # ── Devices, H.323 devices, and SIP phones ───────────────────

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/devices",
            credentials,
            self._page_query(
                params,
                (
                    "search_text",
                    "platform_os",
                    "is_enrolled_in_zdm",
                    "device_type",
                    "device_vendor",
                    "device_model",
                    "device_status",
                ),
            ),
        )
        return self._page(data, "devices")

    def _add_device(self, params: dict, credentials: dict) -> dict:
        _require(params, "device_name")
        _require(params, "device_type")
        _require(params, "mac_address")
        _require(params, "serial_number")
        _require(params, "vendor")
        _require(params, "model")
        body = self._body(
            params,
            (
                "device_name",
                "device_type",
                "mac_address",
                "serial_number",
                "vendor",
                "model",
                "room_id",
                "user_email",
                "extension_number",
                "tag",
                "zdm_group_id",
            ),
        )
        self._send("POST", "/devices", credentials, body=body)
        return {"added": True}

    def _get_device(self, params: dict, credentials: dict) -> dict:
        device_id = _require(params, "device_id")
        return self._get(f"/devices/{_seg(device_id)}", credentials)

    def _update_device(self, params: dict, credentials: dict) -> dict:
        device_id = _require(params, "device_id")
        _require(params, "device_name")
        body = self._body(params, ("device_name", "device_type", "room_id", "tag"))
        self._send("PATCH", f"/devices/{_seg(device_id)}", credentials, body=body)
        return {"updated": True, "device_id": device_id}

    def _delete_device(self, params: dict, credentials: dict) -> dict:
        device_id = _require(params, "device_id")
        self._send("DELETE", f"/devices/{_seg(device_id)}", credentials)
        return {"deleted": True, "device_id": device_id}

    def _assign_device_to_group(self, params: dict, credentials: dict) -> dict:
        device_id = _require(params, "device_id")
        _require(params, "zdm_group_id")
        query = {"group_id": params["zdm_group_id"]}
        self._send(
            "PATCH",
            f"/devices/{_seg(device_id)}/assign_group",
            credentials,
            query=query,
        )
        return {"updated": True, "device_id": device_id}

    def _update_device_assignment(self, params: dict, credentials: dict) -> dict:
        device_id = _require(params, "device_id")
        body = self._body(params, ("app_type", "room_id"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH", f"/devices/{_seg(device_id)}/assignment", credentials, body=body
        )
        return {"updated": True, "device_id": device_id}

    def _list_device_groups(self, params: dict, credentials: dict) -> dict:
        data = self._get("/devices/groups", credentials, self._page_query(params))
        return self._page(data, "groups")

    def _assign_phone_appliance(self, params: dict, credentials: dict) -> dict:
        _require(params, "mac_address")
        _require(params, "vendor")
        body = self._body(params, ("mac_address", "vendor", "extension_number"))
        self._send("POST", "/devices/zpa/assignment", credentials, body=body)
        return {"assigned": True}

    def _get_phone_appliance_settings(self, params: dict, credentials: dict) -> dict:
        return self._get(
            "/devices/zpa/settings", credentials, self._query(params, ("user_id",))
        )

    def _upgrade_phone_appliances(self, params: dict, credentials: dict) -> dict:
        _require(params, "zdm_group_id")
        _require(params, "data")
        body = self._body(params, ("zdm_group_id", "data"))
        self._send("POST", "/devices/zpa/upgrade", credentials, body=body)
        return {"accepted": True}

    def _delete_phone_appliance(self, params: dict, credentials: dict) -> dict:
        vendor = _require(params, "vendor")
        mac_address = _require(params, "mac_address")
        self._send(
            "DELETE",
            f"/devices/zpa/vendors/{_seg(vendor)}/mac_addresses/{_seg(mac_address)}",
            credentials,
        )
        return {"deleted": True, "vendor": vendor, "mac_address": mac_address}

    def _list_phone_appliance_versions(self, params: dict, credentials: dict) -> dict:
        zdm_group_id = _require(params, "zdm_group_id")
        return self._get(
            f"/devices/zpa/zdm_groups/{_seg(zdm_group_id)}/versions", credentials
        )

    def _list_h323_devices(self, params: dict, credentials: dict) -> dict:
        data = self._get("/h323/devices", credentials, self._page_query(params))
        return self._page(data, "devices")

    def _create_h323_device(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        _require(params, "protocol")
        _require(params, "ip")
        _require(params, "encryption")
        body = self._body(params, ("name", "protocol", "ip", "encryption"))
        return self._send("POST", "/h323/devices", credentials, body=body)

    def _update_h323_device(self, params: dict, credentials: dict) -> dict:
        h323_device_id = _require(params, "h323_device_id")
        _require(params, "name")
        _require(params, "protocol")
        _require(params, "ip")
        _require(params, "encryption")
        body = self._body(params, ("name", "protocol", "ip", "encryption"))
        self._send(
            "PATCH", f"/h323/devices/{_seg(h323_device_id)}", credentials, body=body
        )
        return {"updated": True, "h323_device_id": h323_device_id}

    def _delete_h323_device(self, params: dict, credentials: dict) -> dict:
        h323_device_id = _require(params, "h323_device_id")
        self._send("DELETE", f"/h323/devices/{_seg(h323_device_id)}", credentials)
        return {"deleted": True, "h323_device_id": h323_device_id}

    def _list_sip_phones(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/sip_phones/phones", credentials, self._page_query(params, ("search_key",))
        )
        page = self._page(data, "phones")
        # password: SIP registration secret for the user's phone line.
        page["phones"] = [scrub.drop(item, ["password"]) for item in page["phones"]]
        return page

    def _create_sip_phone(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_email")
        _require(params, "user_name")
        _require(params, "authorization_name")
        _require(params, "domain")
        _require(params, "password")
        _require(params, "server")
        body = self._body(
            params,
            (
                "user_email",
                "user_name",
                "authorization_name",
                "domain",
                "password",
                "server",
                "server_2",
                "server_3",
                "display_number",
                "registration_expire_time",
                "voice_mail",
            ),
        )
        data = self._send("POST", "/sip_phones/phones", credentials, body=body)
        # password: SIP registration secret for the user's phone line.
        return scrub.drop(data, ["password"])

    def _update_sip_phone(self, params: dict, credentials: dict) -> dict:
        phone_id = _require(params, "phone_id")
        body = self._body(
            params,
            (
                "user_name",
                "authorization_name",
                "domain",
                "password",
                "server",
                "server_2",
                "server_3",
                "display_number",
                "registration_expire_time",
                "voice_mail",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH", f"/sip_phones/phones/{_seg(phone_id)}", credentials, body=body
        )
        return {"updated": True, "phone_id": phone_id}

    def _delete_sip_phone(self, params: dict, credentials: dict) -> dict:
        phone_id = _require(params, "phone_id")
        self._send("DELETE", f"/sip_phones/phones/{_seg(phone_id)}", credentials)
        return {"deleted": True, "phone_id": phone_id}

    # ── Team Chat ────────────────────────────────────────────────

    def _list_channel_mention_groups(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        return self._get(
            f"/chat/channels/{_seg(channel_id)}/mention_group", credentials
        )

    def _create_channel_mention_group(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        _require(params, "identifiers")
        _require(params, "mention_group_name")
        body = self._body(
            params, ("identifiers", "mention_group_name", "mention_group_description")
        )
        return self._send(
            "POST",
            f"/chat/channels/{_seg(channel_id)}/mention_group",
            credentials,
            body=body,
        )

    def _delete_channel_mention_group(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        mention_group_id = _require(params, "mention_group_id")
        self._send(
            "DELETE",
            f"/chat/channels/{_seg(channel_id)}/mention_group/{_seg(mention_group_id)}",
            credentials,
        )
        return {
            "deleted": True,
            "channel_id": channel_id,
            "mention_group_id": mention_group_id,
        }

    def _update_channel_mention_group(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        mention_group_id = _require(params, "mention_group_id")
        body = self._body(params, ("mention_group_description", "mention_group_name"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/chat/channels/{_seg(channel_id)}/mention_group/{_seg(mention_group_id)}",
            credentials,
            body=body,
        )
        return {
            "updated": True,
            "channel_id": channel_id,
            "mention_group_id": mention_group_id,
        }

    def _list_mention_group_members(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        mention_group_id = _require(params, "mention_group_id")
        data = self._get(
            f"/chat/channels/{_seg(channel_id)}/mention_group/{_seg(mention_group_id)}/members",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "members")

    def _add_mention_group_members(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        mention_group_id = _require(params, "mention_group_id")
        _require(params, "identifiers")
        body = self._body(params, ("identifiers",))
        return self._send(
            "POST",
            f"/chat/channels/{_seg(channel_id)}/mention_group/{_seg(mention_group_id)}/members",
            credentials,
            body=body,
        )

    def _remove_mention_group_members(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        mention_group_id = _require(params, "mention_group_id")
        _require(params, "identifiers")
        self._send(
            "DELETE",
            f"/chat/channels/{_seg(channel_id)}/mention_group/{_seg(mention_group_id)}/members",
            credentials,
            query=self._query(params, ("identifiers",)),
        )
        return {
            "removed": True,
            "channel_id": channel_id,
            "mention_group_id": mention_group_id,
        }

    def _list_chat_channel_activity_logs(self, params: dict, credentials: dict) -> dict:
        _require(params, "start_date")
        _require(params, "end_date")
        data = self._get(
            "/chat/activities/channels",
            credentials,
            self._page_query(
                params, ("activity_type", "start_date", "end_date", "channel_id")
            ),
        )
        return self._page(data, "channel_activity_logs")

    def _archive_chat_channels(self, params: dict, credentials: dict) -> dict:
        _require(params, "channel_ids")
        _require(params, "method")
        body = self._body(params, ("channel_ids", "method"))
        return self._send("PATCH", "/chat/channels/events", credentials, body=body)

    def _get_chat_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        return self._get(f"/chat/channels/{_seg(channel_id)}", credentials)

    def _delete_chat_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        self._send("DELETE", f"/chat/channels/{_seg(channel_id)}", credentials)
        return {"deleted": True, "channel_id": channel_id}

    def _update_chat_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        body = self._body(params, ("channel_settings", "name", "type"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH", f"/chat/channels/{_seg(channel_id)}", credentials, body=body
        )
        return {"updated": True, "channel_id": channel_id}

    def _list_chat_channel_members(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        data = self._get(
            f"/chat/channels/{_seg(channel_id)}/members",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "members")

    def _invite_chat_channel_members(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        body = self._body(params, ("members",))
        return self._send(
            "POST", f"/chat/channels/{_seg(channel_id)}/members", credentials, body=body
        )

    def _remove_chat_channel_members(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        query = self._query(params, ("member_ids", "user_ids"))
        if not query:
            raise ExecutionError(BAD_REQUEST, "member_ids or user_ids is required")
        self._send(
            "DELETE",
            f"/chat/channels/{_seg(channel_id)}/members",
            credentials,
            query=query,
        )
        return {"removed": True, "channel_id": channel_id}

    def _list_chat_channel_member_groups(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        return self._get(
            f"/chat/channels/{_seg(channel_id)}/members/groups", credentials
        )

    def _invite_chat_channel_member_groups(
        self, params: dict, credentials: dict
    ) -> dict:
        channel_id = _require(params, "channel_id")
        body = self._body(params, ("groups",))
        return self._send(
            "POST",
            f"/chat/channels/{_seg(channel_id)}/members/groups",
            credentials,
            body=body,
        )

    def _remove_chat_channel_member_group(
        self, params: dict, credentials: dict
    ) -> dict:
        channel_id = _require(params, "channel_id")
        group_id = _require(params, "group_id")
        self._send(
            "DELETE",
            f"/chat/channels/{_seg(channel_id)}/members/groups/{_seg(group_id)}",
            credentials,
        )
        return {"removed": True, "channel_id": channel_id, "group_id": group_id}

    def _join_chat_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        return self._send(
            "POST", f"/chat/channels/{_seg(channel_id)}/members/me", credentials
        )

    def _leave_chat_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        self._send(
            "DELETE", f"/chat/channels/{_seg(channel_id)}/members/me", credentials
        )
        return {"left": True, "channel_id": channel_id}

    def _remove_chat_channel_member(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        member = _require(params, "member")
        self._send(
            "DELETE",
            f"/chat/channels/{_seg(channel_id)}/members/{_seg(member)}",
            credentials,
        )
        return {"removed": True, "channel_id": channel_id, "member": member}

    def _list_user_chat_channels(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(
            f"/chat/users/{_seg(user_id)}/channels",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "channels")

    def _create_chat_channel(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        body = self._body(
            params, ("channel_settings", "members", "name", "shared_space", "type")
        )
        return self._send(
            "POST", f"/chat/users/{_seg(user_id)}/channels", credentials, body=body
        )

    def _delete_user_chat_channels(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "channel_ids")
        return self._send(
            "DELETE",
            f"/chat/users/{_seg(user_id)}/channels",
            credentials,
            query=self._query(params, ("channel_ids",)),
        )

    def _add_chat_session_tab(self, params: dict, credentials: dict) -> dict:
        chat_session_id = _require(params, "chat_session_id")
        _require(params, "tab_url")
        body = self._body(
            params,
            (
                "tab_url",
                "icon",
                "open_in_external_browser",
                "position",
                "tab_name",
                "tab_type",
            ),
        )
        return self._send(
            "POST",
            f"/zoomchat/chat_sessions/{_seg(chat_session_id)}/tabs",
            credentials,
            body=body,
        )

    def _remove_chat_session_tab(self, params: dict, credentials: dict) -> dict:
        chat_session_id = _require(params, "chat_session_id")
        tab_id = _require(params, "tab_id")
        self._send(
            "DELETE",
            f"/zoomchat/chat_sessions/{_seg(chat_session_id)}/tabs/{_seg(tab_id)}",
            credentials,
        )
        return {"removed": True, "chat_session_id": chat_session_id, "tab_id": tab_id}

    def _update_chat_session_tab(self, params: dict, credentials: dict) -> dict:
        chat_session_id = _require(params, "chat_session_id")
        tab_id = _require(params, "tab_id")
        body = self._body(
            params,
            (
                "icon",
                "open_in_external_browser",
                "position",
                "tab_name",
                "tab_type",
                "tab_url",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/zoomchat/chat_sessions/{_seg(chat_session_id)}/tabs/{_seg(tab_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "chat_session_id": chat_session_id, "tab_id": tab_id}

    def _list_account_chat_channels(self, params: dict, credentials: dict) -> dict:
        data = self._get("/chat/channels", credentials, self._page_query(params))
        return self._page(data, "channels")

    def _search_chat_channels(self, params: dict, credentials: dict) -> dict:
        _require(params, "haystack")
        _require(params, "needle")
        body = self._body(
            params,
            (
                "haystack",
                "needle",
                "include_archived",
                "next_page_token",
                "page_size",
                "user_id",
            ),
        )
        return self._send("POST", "/chat/channels/search", credentials, body=body)

    def _list_chat_channel_activities(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        _require(params, "start_date")
        _require(params, "end_date")
        data = self._get(
            f"/chat/channels/{_seg(channel_id)}/activities",
            credentials,
            self._page_query(params, ("activity_type", "start_date", "end_date")),
        )
        return self._page(data, "channel_activity_logs")

    def _assign_chat_channel_owner(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        new_owner = _require(params, "new_owner")
        self._send(
            "PATCH",
            f"/chat/channels/{_seg(channel_id)}/owner/{_seg(new_owner)}",
            credentials,
        )
        return {"assigned": True, "channel_id": channel_id, "new_owner": new_owner}

    def _get_chat_channel_retention(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        return self._get(f"/chat/channels/{_seg(channel_id)}/retention", credentials)

    def _update_chat_channel_retention(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        _require(params, "cloud_retention")
        body = self._body(params, ("cloud_retention",))
        self._send(
            "PATCH",
            f"/chat/channels/{_seg(channel_id)}/retention",
            credentials,
            body=body,
        )
        return {"updated": True, "channel_id": channel_id}

    def _get_user_chat_channel(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        return self._get(
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}", credentials
        )

    def _delete_user_chat_channel(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        self._send(
            "DELETE",
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}",
            credentials,
        )
        return {"deleted": True, "user_id": user_id, "channel_id": channel_id}

    def _update_user_chat_channel(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        body = self._body(params, ("channel_settings", "name", "type"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "user_id": user_id, "channel_id": channel_id}

    def _list_chat_channel_admins(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        data = self._get(
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}/admins",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "admins")

    def _promote_chat_channel_admins(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        body = self._body(params, ("admins",))
        return self._send(
            "POST",
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}/admins",
            credentials,
            body=body,
        )

    def _demote_chat_channel_admins(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        query = self._query(params, ("admin_ids", "user_ids"))
        if not query:
            raise ExecutionError(BAD_REQUEST, "admin_ids or user_ids is required")
        self._send(
            "DELETE",
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}/admins",
            credentials,
            query=query,
        )
        return {"demoted": True, "user_id": user_id, "channel_id": channel_id}

    def _list_user_chat_channel_members(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        data = self._get(
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}/members",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "members")

    def _invite_user_chat_channel_members(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        body = self._body(params, ("members",))
        return self._send(
            "POST",
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}/members",
            credentials,
            body=body,
        )

    def _remove_user_chat_channel_members(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        _require(params, "identifiers")
        self._send(
            "DELETE",
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}/members",
            credentials,
            query=self._query(params, ("identifiers",)),
        )
        return {"removed": True, "user_id": user_id, "channel_id": channel_id}

    def _remove_user_chat_channel_member(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        channel_id = _require(params, "channel_id")
        member = _require(params, "member")
        self._send(
            "DELETE",
            f"/chat/users/{_seg(user_id)}/channels/{_seg(channel_id)}/members/{_seg(member)}",
            credentials,
        )
        return {
            "removed": True,
            "user_id": user_id,
            "channel_id": channel_id,
            "member": member,
        }

    def _list_custom_emojis(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/chat/emoji", credentials, self._page_query(params, ("search_key",))
        )
        return self._page(data, "emojis")

    def _delete_custom_emoji(self, params: dict, credentials: dict) -> dict:
        file_id = _require(params, "file_id")
        self._send("DELETE", f"/chat/emoji/{_seg(file_id)}", credentials)
        return {"deleted": True, "file_id": file_id}

    def _list_external_chat_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/zoomchat/external_connections/accounts",
            credentials,
            self._query(
                params, ("keyword", "sort_by", "sort_order", "next_page_token", "limit")
            ),
        )
        return self._page(data, "external_accounts")

    def _list_external_account_channels(self, params: dict, credentials: dict) -> dict:
        external_account_ref = _require(params, "external_account_ref")
        data = self._get(
            f"/zoomchat/external_connections/accounts/{_seg(external_account_ref)}/channels",
            credentials,
            self._query(params, ("sort_by", "sort_order", "next_page_token", "limit")),
        )
        return self._page(data, "chats")

    def _list_external_account_direct_chats(
        self, params: dict, credentials: dict
    ) -> dict:
        external_account_ref = _require(params, "external_account_ref")
        data = self._get(
            f"/zoomchat/external_connections/accounts/{_seg(external_account_ref)}/direct_chats",
            credentials,
            self._query(params, ("sort_by", "sort_order", "next_page_token", "limit")),
        )
        return self._page(data, "external_users")

    def _list_external_chat_users(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/zoomchat/external_connections/external_users",
            credentials,
            self._query(
                params, ("keyword", "sort_by", "sort_order", "next_page_token", "limit")
            ),
        )
        return self._page(data, "external_users")

    def _list_external_user_channels(self, params: dict, credentials: dict) -> dict:
        member_id = _require(params, "member_id")
        data = self._get(
            f"/zoomchat/external_connections/external_users/{_seg(member_id)}/channels",
            credentials,
            self._query(params, ("sort_by", "sort_order", "next_page_token", "limit")),
        )
        return self._page(data, "chats")

    def _list_external_user_direct_chats(self, params: dict, credentials: dict) -> dict:
        member_id = _require(params, "member_id")
        data = self._get(
            f"/zoomchat/external_connections/external_users/{_seg(member_id)}/direct_chats",
            credentials,
            self._query(params, ("sort_by", "sort_order", "next_page_token", "limit")),
        )
        return self._page(data, "internal_users")

    def _list_internal_chat_users_with_external(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._get(
            "/zoomchat/external_connections/internal_users",
            credentials,
            self._query(
                params, ("keyword", "sort_by", "sort_order", "next_page_token", "limit")
            ),
        )
        return self._page(data, "internal_users")

    def _list_internal_user_external_channels(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(
            f"/zoomchat/external_connections/internal_users/{_seg(user_id)}/channels",
            credentials,
            self._query(params, ("sort_by", "sort_order", "next_page_token", "limit")),
        )
        return self._page(data, "chats")

    def _list_internal_user_external_direct_chats(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(
            f"/zoomchat/external_connections/internal_users/{_seg(user_id)}/direct_chats",
            credentials,
            self._query(params, ("sort_by", "sort_order", "next_page_token", "limit")),
        )
        return self._page(data, "external_users")

    def _get_chat_file(self, params: dict, credentials: dict) -> dict:
        file_id = _require(params, "file_id")
        return self._get(f"/chat/files/{_seg(file_id)}", credentials)

    def _delete_chat_file(self, params: dict, credentials: dict) -> dict:
        file_id = _require(params, "file_id")
        self._send("DELETE", f"/chat/files/{_seg(file_id)}", credentials)
        return {"deleted": True, "file_id": file_id}

    def _pin_chat_channel_message(self, params: dict, credentials: dict) -> dict:
        _require(params, "channel_id")
        _require(params, "message_id")
        _require(params, "method")
        body = self._body(params, ("channel_id", "message_id", "method"))
        self._send("PATCH", "/chat/channel/message/events", credentials, body=body)
        return {"updated": True}

    def _list_pinned_chat_messages(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        data = self._get(
            f"/chat/channels/{_seg(channel_id)}/pinned",
            credentials,
            self._page_query(params, ("include_history",)),
        )
        return self._page(data, "messages")

    def _get_forwarded_chat_message(self, params: dict, credentials: dict) -> dict:
        forward_id = _require(params, "forward_id")
        return self._get(f"/chat/forwarded_message/{_seg(forward_id)}", credentials)

    def _list_chat_bookmarks(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/chat/messages/bookmarks",
            credentials,
            self._page_query(params, ("to_contact", "to_channel")),
        )
        return self._page(data, "bookmarks")

    def _update_chat_bookmark(self, params: dict, credentials: dict) -> dict:
        _require(params, "message_id")
        _require(params, "action")
        body = self._body(params, ("action", "to_channel", "to_contact"))
        self._send(
            "PATCH",
            "/chat/messages/bookmarks",
            credentials,
            body=body,
            query=self._query(params, ("message_id",)),
        )
        return {"updated": True}

    def _list_scheduled_chat_messages(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/chat/messages/schedule",
            credentials,
            self._page_query(params, ("to_contact", "to_channel")),
        )
        return self._page(data, "messages")

    def _delete_scheduled_chat_message(self, params: dict, credentials: dict) -> dict:
        draft_id = _require(params, "draft_id")
        self._send(
            "DELETE",
            f"/chat/messages/schedule/{_seg(draft_id)}",
            credentials,
            query=self._query(params, ("to_contact", "to_channel")),
        )
        return {"deleted": True, "draft_id": draft_id}

    def _list_chat_messages(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(
            f"/chat/users/{_seg(user_id)}/messages",
            credentials,
            self._page_query(
                params,
                (
                    "to_contact",
                    "to_channel",
                    "date",
                    "include_deleted_and_edited_message",
                    "search_type",
                    "search_key",
                    "exclude_child_message",
                    "download_file_formats",
                ),
            ),
        )
        return self._page(data, "messages")

    def _send_chat_message(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "message")
        body = self._body(
            params,
            (
                "message",
                "at_items",
                "file_ids",
                "interactive_cards",
                "reply_main_message_id",
                "rich_text",
                "scheduled_time",
                "to_channel",
                "to_contact",
            ),
        )
        return self._send(
            "POST", f"/chat/users/{_seg(user_id)}/messages", credentials, body=body
        )

    def _get_chat_message(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        message_id = _require(params, "message_id")
        return self._get(
            f"/chat/users/{_seg(user_id)}/messages/{_seg(message_id)}",
            credentials,
            self._query(params, ("to_contact", "to_channel", "download_file_formats")),
        )

    def _update_chat_message(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        message_id = _require(params, "message_id")
        body = self._body(
            params,
            ("file_ids", "interactive_cards", "message", "to_channel", "to_contact"),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PUT",
            f"/chat/users/{_seg(user_id)}/messages/{_seg(message_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "user_id": user_id, "message_id": message_id}

    def _delete_chat_message(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        message_id = _require(params, "message_id")
        self._send(
            "DELETE",
            f"/chat/users/{_seg(user_id)}/messages/{_seg(message_id)}",
            credentials,
            query=self._query(params, ("to_contact",)),
        )
        return {"deleted": True, "user_id": user_id, "message_id": message_id}

    def _react_to_chat_message(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        message_id = _require(params, "message_id")
        body = self._body(
            params,
            (
                "action",
                "custom_emoji",
                "custom_emoji_id",
                "emoji",
                "to_channel",
                "to_contact",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/chat/users/{_seg(user_id)}/messages/{_seg(message_id)}/emoji_reactions",
            credentials,
            body=body,
        )
        return {"updated": True, "user_id": user_id, "message_id": message_id}

    def _mark_chat_message(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        message_id = _require(params, "message_id")
        body = self._body(params, ("action", "timestamp", "to_channel", "to_contact"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/chat/users/{_seg(user_id)}/messages/{_seg(message_id)}/status",
            credentials,
            body=body,
        )
        return {"updated": True, "user_id": user_id, "message_id": message_id}

    def _get_chat_message_thread(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        message_id = _require(params, "message_id")
        _require(params, "from_date")
        query = self._query(
            params,
            (
                "to_channel",
                "to_contact",
                "limit",
                "sort",
                "need_main_message",
                "need_emoji",
                "need_attachment",
                "need_rich_text",
                "need_at_items",
            ),
        )
        query.update(self._date_range(params))
        return self._get(
            f"/chat/users/{_seg(user_id)}/messages/{_seg(message_id)}/thread",
            credentials,
            query,
        )

    def _migrate_chat_channel_members(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        _require(params, "members")
        body = self._body(params, ("members",))
        self._send(
            "POST",
            f"/chat/migration/channels/{_seg(channel_id)}/members",
            credentials,
            body=body,
        )
        return {"migrated": True, "channel_id": channel_id}

    def _migrate_chat_channel_tab(self, params: dict, credentials: dict) -> dict:
        channel_id = _require(params, "channel_id")
        _require(params, "name")
        _require(params, "web_link")
        body = self._body(params, ("name", "web_link"))
        return self._send(
            "POST",
            f"/chat/migration/channels/{_seg(channel_id)}/tabs",
            credentials,
            body=body,
        )

    def _delete_migrated_chat_channel_tab(
        self, params: dict, credentials: dict
    ) -> dict:
        channel_id = _require(params, "channel_id")
        tab_id = _require(params, "tab_id")
        self._send(
            "DELETE",
            f"/chat/migration/channels/{_seg(channel_id)}/tabs",
            credentials,
            body={"tab_id": tab_id},
        )
        return {"deleted": True, "channel_id": channel_id}

    def _migrate_chat_reactions(self, params: dict, credentials: dict) -> dict:
        _require(params, "reactions")
        body = self._body(params, ("reactions",))
        self._send("POST", "/chat/migration/emoji_reactions", credentials, body=body)
        return {"migrated": True}

    def _get_migrated_chat_channel_ids(self, params: dict, credentials: dict) -> dict:
        _require(params, "origin_platform")
        _require(params, "origin_team_id")
        _require(params, "origin_channel_ids")
        return self._get(
            "/chat/migration/mappings/channels",
            credentials,
            self._query(
                params, ("origin_platform", "origin_team_id", "origin_channel_ids")
            ),
        )

    def _get_migrated_chat_user_ids(self, params: dict, credentials: dict) -> dict:
        _require(params, "origin_platform")
        _require(params, "origin_user_ids")
        return self._get(
            "/chat/migration/mappings/users",
            credentials,
            self._query(
                params, ("origin_platform", "origin_team_id", "origin_user_ids")
            ),
        )

    def _migrate_chat_messages(self, params: dict, credentials: dict) -> dict:
        _require(params, "messages")
        body = self._body(params, ("messages",))
        return self._send("POST", "/chat/migration/messages", credentials, body=body)

    def _migrate_shared_space(self, params: dict, credentials: dict) -> dict:
        _require(params, "created_time")
        _require(params, "owner")
        _require(params, "space_name")
        body = self._body(
            params,
            (
                "created_time",
                "owner",
                "space_name",
                "description",
                "members",
                "metadata",
                "space_options",
            ),
        )
        return self._send("POST", "/chat/migration/spaces", credentials, body=body)

    def _migrate_chat_channel(self, params: dict, credentials: dict) -> dict:
        owner = _require(params, "owner")
        _require(params, "created_time")
        _require(params, "members")
        _require(params, "name")
        _require(params, "type")
        body = self._body(
            params, ("created_time", "members", "name", "type", "shared_space")
        )
        return self._send(
            "POST",
            f"/chat/migration/users/{_seg(owner)}/channels",
            credentials,
            body=body,
        )

    def _create_chat_reminder(self, params: dict, credentials: dict) -> dict:
        message_id = _require(params, "message_id")
        body = self._body(
            params,
            (
                "delay_seconds",
                "remind_time",
                "reminder_note",
                "to_channel",
                "to_contact",
            ),
        )
        self._send(
            "POST",
            f"/chat/messages/{_seg(message_id)}/reminder",
            credentials,
            body=body,
        )
        return {"created": True, "message_id": message_id}

    def _delete_chat_reminder(self, params: dict, credentials: dict) -> dict:
        message_id = _require(params, "message_id")
        self._send(
            "DELETE",
            f"/chat/messages/{_seg(message_id)}/reminder",
            credentials,
            query=self._query(params, ("to_contact", "to_channel")),
        )
        return {"deleted": True, "message_id": message_id}

    def _list_chat_reminders(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/chat/reminder",
            credentials,
            self._page_query(params, ("to_contact", "to_channel")),
        )
        return self._page(data, "reminders")

    def _star_chat_session(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "method")
        _require(params, "params")
        body = self._body(params, ("method", "params"))
        self._send(
            "PATCH", f"/chat/users/{_seg(user_id)}/events", credentials, body=body
        )
        return {"updated": True, "user_id": user_id}

    def _list_chat_sessions(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        data = self._get(
            f"/chat/users/{_seg(user_id)}/sessions",
            credentials,
            self._page_query(params, ("type", "search_star")),
        )
        return self._page(data, "sessions")

    def _list_chat_contacts(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/chat/users/me/contacts", credentials, self._page_query(params, ("type",))
        )
        return self._page(data, "contacts")

    def _get_chat_contact(self, params: dict, credentials: dict) -> dict:
        contact = _require(params, "contact")
        return self._get(
            f"/chat/users/me/contacts/{_seg(contact)}",
            credentials,
            self._query(params, ("query_presence_status",)),
        )

    def _search_company_contacts(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/contacts",
            credentials,
            self._page_query(
                params,
                ("search_key", "query_presence_status", "contact_types", "user_status"),
            ),
        )
        return self._page(data, "contacts")

    def _create_personal_contact(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "display_name")
        _require(params, "personal_contact")
        body = self._body(
            params, ("display_name", "personal_contact", "email", "phone_number")
        )
        return self._send(
            "POST", f"/contacts/user/{_seg(user_id)}/personal", credentials, body=body
        )

    def _delete_personal_contact(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        contact_id = _require(params, "contact_id")
        self._send(
            "DELETE",
            f"/contacts/user/{_seg(user_id)}/personal/{_seg(contact_id)}",
            credentials,
        )
        return {"deleted": True, "user_id": user_id, "contact_id": contact_id}

    def _update_personal_contact(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        contact_id = _require(params, "contact_id")
        body = self._body(
            params, ("display_name", "email", "personal_contact", "phone_number")
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/contacts/user/{_seg(user_id)}/personal/{_seg(contact_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "user_id": user_id, "contact_id": contact_id}

    def _list_im_groups(self, params: dict, credentials: dict) -> dict:
        return self._get("/im/groups", credentials)

    def _create_im_group(self, params: dict, credentials: dict) -> dict:
        body = self._body(
            params,
            (
                "name",
                "search_by_account",
                "search_by_domain",
                "search_by_ma_account",
                "type",
            ),
        )
        return self._send("POST", "/im/groups", credentials, body=body)

    def _get_im_group(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        return self._get(f"/im/groups/{_seg(group_id)}", credentials)

    def _delete_im_group(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        self._send("DELETE", f"/im/groups/{_seg(group_id)}", credentials)
        return {"deleted": True, "group_id": group_id}

    def _update_im_group(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        body = self._body(
            params,
            (
                "name",
                "search_by_account",
                "search_by_domain",
                "search_by_ma_account",
                "type",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send("PATCH", f"/im/groups/{_seg(group_id)}", credentials, body=body)
        return {"updated": True, "group_id": group_id}

    def _list_im_group_members(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        return self._get(
            f"/im/groups/{_seg(group_id)}/members",
            credentials,
            self._query(params, ("page_size", "next_page_token")),
        )

    def _add_im_group_members(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        body = self._body(params, ("members",))
        return self._send(
            "POST", f"/im/groups/{_seg(group_id)}/members", credentials, body=body
        )

    def _delete_im_group_member(self, params: dict, credentials: dict) -> dict:
        group_id = _require(params, "group_id")
        member_id = _require(params, "member_id")
        self._send(
            "DELETE",
            f"/im/groups/{_seg(group_id)}/members/{_seg(member_id)}",
            credentials,
        )
        return {"deleted": True, "group_id": group_id, "member_id": member_id}

    def _send_chat_contact_invitation(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "email")
        body = self._body(params, ("email", "message"))
        self._send(
            "POST", f"/chat/users/{_seg(user_id)}/invitations", credentials, body=body
        )
        return {"sent": True, "user_id": user_id}

    def _list_legal_hold_matters(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/chat/legalhold/matters", credentials, self._page_query(params)
        )
        return self._page(data, "legal_hold_matters")

    def _create_legal_hold_matter(self, params: dict, credentials: dict) -> dict:
        _require(params, "identifiers")
        _require(params, "matter_name")
        body = self._body(
            params, ("identifiers", "matter_name", "end_date", "start_date")
        )
        return self._send("POST", "/chat/legalhold/matters", credentials, body=body)

    def _delete_legal_hold_matter(self, params: dict, credentials: dict) -> dict:
        matter_id = _require(params, "matter_id")
        self._send("DELETE", f"/chat/legalhold/matters/{_seg(matter_id)}", credentials)
        return {"deleted": True, "matter_id": matter_id}

    def _update_legal_hold_matter(self, params: dict, credentials: dict) -> dict:
        matter_id = _require(params, "matter_id")
        _require(params, "matter_name")
        body = self._body(params, ("matter_name",))
        self._send(
            "PATCH",
            f"/chat/legalhold/matters/{_seg(matter_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "matter_id": matter_id}

    def _list_legal_hold_files(self, params: dict, credentials: dict) -> dict:
        matter_id = _require(params, "matter_id")
        _require(params, "identifier")
        data = self._get(
            f"/chat/legalhold/matters/{_seg(matter_id)}/files",
            credentials,
            self._page_query(params, ("identifier",)),
        )
        return self._page(data, "data")

    def _get_chat_sessions_report(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_date")
        _require(params, "to_date")
        data = self._get(
            "/report/chat/sessions",
            credentials,
            self._page_query(params, ("include_reacted_sessions",)),
        )
        return self._page(data, "sessions")

    def _get_chat_messages_report(self, params: dict, credentials: dict) -> dict:
        session_id = _require(params, "session_id")
        _require(params, "from_date")
        _require(params, "to_date")
        query = self._query(
            params,
            (
                "next_page_token",
                "page_size",
                "include_fields",
                "include_bot_message",
                "include_reactions",
                "query_all_modifications",
                "include_custom_emoji_reactions",
                "include_reaction_recent_changed",
            ),
        )
        query.update(self._date_range(params))
        return self._get(
            f"/report/chat/sessions/{_seg(session_id)}", credentials, query
        )

    def _list_shared_spaces(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/chat/spaces", credentials, self._page_query(params, ("user_id",))
        )
        return self._page(data, "shared_spaces")

    def _create_shared_space(self, params: dict, credentials: dict) -> dict:
        _require(params, "space_name")
        body = self._body(
            params, ("space_name", "space_desc", "space_members", "space_settings")
        )
        return self._send("POST", "/chat/spaces", credentials, body=body)

    def _get_shared_space(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        return self._get(f"/chat/spaces/{_seg(space_id)}", credentials)

    def _delete_shared_space(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        self._send("DELETE", f"/chat/spaces/{_seg(space_id)}", credentials)
        return {"deleted": True, "space_id": space_id}

    def _update_shared_space(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        body = self._body(params, ("space_desc", "space_name", "space_settings"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send("PATCH", f"/chat/spaces/{_seg(space_id)}", credentials, body=body)
        return {"updated": True, "space_id": space_id}

    def _promote_shared_space_admins(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        _require(params, "members")
        body = self._body(params, ("members",))
        return self._send(
            "POST", f"/chat/spaces/{_seg(space_id)}/admins", credentials, body=body
        )

    def _demote_shared_space_admins(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        _require(params, "identifiers")
        return self._send(
            "DELETE",
            f"/chat/spaces/{_seg(space_id)}/admins",
            credentials,
            query=self._query(params, ("identifiers",)),
        )

    def _list_shared_space_channels(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        data = self._get(
            f"/chat/spaces/{_seg(space_id)}/channels",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "channels")

    def _move_shared_space_channels(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        _require(params, "channel_ids")
        _require(params, "move_direction")
        body = self._body(params, ("channel_ids", "move_direction"))
        return self._send(
            "PATCH", f"/chat/spaces/{_seg(space_id)}/channels", credentials, body=body
        )

    def _list_shared_space_members(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        data = self._get(
            f"/chat/spaces/{_seg(space_id)}/members",
            credentials,
            self._page_query(params, ("role", "status")),
        )
        return self._page(data, "members")

    def _add_shared_space_members(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        _require(params, "members")
        body = self._body(params, ("members",))
        return self._send(
            "POST", f"/chat/spaces/{_seg(space_id)}/members", credentials, body=body
        )

    def _remove_shared_space_members(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        _require(params, "identifiers")
        return self._send(
            "DELETE",
            f"/chat/spaces/{_seg(space_id)}/members",
            credentials,
            query=self._query(params, ("identifiers",)),
        )

    def _transfer_shared_space_owner(self, params: dict, credentials: dict) -> dict:
        space_id = _require(params, "space_id")
        _require(params, "identifier")
        self._send(
            "PATCH",
            f"/chat/spaces/{_seg(space_id)}/owner",
            credentials,
            query=self._query(params, ("identifier",)),
        )
        return {"transferred": True, "space_id": space_id}

    # ── Zoom Mail ────────────────────────────────────────────────

    def _list_mail_drafts(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        query = self._query(params, ("q",))
        query.update(
            self._query_as(
                params,
                {
                    "include_spam_trash": "includeSpamTrash",
                    "max_results": "maxResults",
                    "page_token": "pageToken",
                },
            )
        )
        return self._get(f"/emails/mailboxes/{_seg(email)}/drafts", credentials, query)

    def _create_mail_draft(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        body = self._body(params, ("message",))
        return self._send(
            "POST", f"/emails/mailboxes/{_seg(email)}/drafts", credentials, body=body
        )

    def _send_mail_draft(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "id")
        body = self._body(params, ("id", "message"))
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/drafts/send",
            credentials,
            body=body,
        )

    def _get_mail_draft(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        draft_id = _require(params, "draft_id")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/drafts/{_seg(draft_id)}",
            credentials,
            self._query(params, ("format",)),
        )

    def _update_mail_draft(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        draft_id = _require(params, "draft_id")
        _require(params, "message")
        body = self._body(params, ("message",))
        return self._send(
            "PUT",
            f"/emails/mailboxes/{_seg(email)}/drafts/{_seg(draft_id)}",
            credentials,
            body=body,
        )

    def _delete_mail_draft(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        draft_id = _require(params, "draft_id")
        self._send(
            "DELETE",
            f"/emails/mailboxes/{_seg(email)}/drafts/{_seg(draft_id)}",
            credentials,
        )
        return {"deleted": True, "email": email, "draft_id": draft_id}

    def _list_mail_history(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "start_history_id")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/history",
            credentials,
            self._query_as(
                params,
                {
                    "max_results": "maxResults",
                    "page_token": "pageToken",
                    "start_history_id": "startHistoryId",
                    "history_types": "historyTypes",
                    "exclude_history_types": "excludeHistoryTypes",
                    "label_id": "labelId",
                },
            ),
        )

    def _list_mail_labels(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/labels",
            credentials,
            self._query(params, ("format",)),
        )

    def _create_mail_label(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "name")
        _require(params, "parent_id")
        body = self._body(params, ("name", "color"))
        body.update(
            self._body_as(
                params,
                {
                    "parent_id": "parentId",
                    "label_list_visibility": "labelListVisibility",
                    "message_list_visibility": "messageListVisibility",
                },
            )
        )
        return self._send(
            "POST", f"/emails/mailboxes/{_seg(email)}/labels", credentials, body=body
        )

    def _get_mail_label(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        label_id = _require(params, "label_id")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/labels/{_seg(label_id)}", credentials
        )

    def _replace_mail_label(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        label_id = _require(params, "label_id")
        _require(params, "name")
        _require(params, "parent_id")
        body = self._body(params, ("name", "color"))
        body.update(
            self._body_as(
                params,
                {
                    "parent_id": "parentId",
                    "label_list_visibility": "labelListVisibility",
                    "message_list_visibility": "messageListVisibility",
                },
            )
        )
        return self._send(
            "PUT",
            f"/emails/mailboxes/{_seg(email)}/labels/{_seg(label_id)}",
            credentials,
            body=body,
        )

    def _delete_mail_label(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        label_id = _require(params, "label_id")
        self._send(
            "DELETE",
            f"/emails/mailboxes/{_seg(email)}/labels/{_seg(label_id)}",
            credentials,
        )
        return {"deleted": True, "email": email, "label_id": label_id}

    def _update_mail_label(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        label_id = _require(params, "label_id")
        body = self._body(params, ("name", "color"))
        body.update(
            self._body_as(
                params,
                {
                    "parent_id": "parentId",
                    "label_list_visibility": "labelListVisibility",
                    "message_list_visibility": "messageListVisibility",
                },
            )
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        return self._send(
            "PATCH",
            f"/emails/mailboxes/{_seg(email)}/labels/{_seg(label_id)}",
            credentials,
            body=body,
        )

    def _get_mailbox_profile(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        return self._get(f"/emails/mailboxes/{_seg(email)}/profile", credentials)

    def _list_mail_messages(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        query = self._query(params, ("q",))
        query.update(
            self._query_as(
                params,
                {
                    "max_results": "maxResults",
                    "page_token": "pageToken",
                    "label_ids": "labelIds",
                    "include_spam_trash": "includeSpamTrash",
                },
            )
        )
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/messages", credentials, query
        )

    def _create_mail_message(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "raw")
        body = self._body(params, ("raw",))
        body.update(self._body_as(params, {"label_ids": "labelIds"}))
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/messages",
            credentials,
            body=body,
            query=self._query(params, ("deleted",)),
        )

    def _batch_delete_mail_messages(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "ids")
        body = self._body(params, ("ids",))
        self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/messages/batchDelete",
            credentials,
            body=body,
        )
        return {"updated": True, "email": email}

    def _batch_modify_mail_messages(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "ids")
        body = self._body(params, ("ids",))
        body.update(
            self._body_as(
                params,
                {"add_label_ids": "addLabelIds", "remove_label_ids": "removeLabelIds"},
            )
        )
        self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/messages/batchModify",
            credentials,
            body=body,
        )
        return {"updated": True, "email": email}

    def _send_mail_message(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "raw")
        body = self._body(params, ("raw",))
        body.update(
            self._body_as(params, {"label_ids": "labelIds", "send_time": "sendTime"})
        )
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/messages/send",
            credentials,
            body=body,
        )

    def _get_mail_message(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        message_id = _require(params, "message_id")
        query = self._query(params, ("format",))
        query.update(self._query_as(params, {"metadata_headers": "metadataHeaders"}))
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/messages/{_seg(message_id)}",
            credentials,
            query,
        )

    def _delete_mail_message(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        message_id = _require(params, "message_id")
        self._send(
            "DELETE",
            f"/emails/mailboxes/{_seg(email)}/messages/{_seg(message_id)}",
            credentials,
        )
        return {"deleted": True, "email": email, "message_id": message_id}

    def _modify_mail_message(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        message_id = _require(params, "message_id")
        body = self._body_as(
            params,
            {"add_label_ids": "addLabelIds", "remove_label_ids": "removeLabelIds"},
        )
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/messages/{_seg(message_id)}/modify",
            credentials,
            body=body,
        )

    def _trash_mail_message(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        message_id = _require(params, "message_id")
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/messages/{_seg(message_id)}/trash",
            credentials,
        )

    def _untrash_mail_message(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        message_id = _require(params, "message_id")
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/messages/{_seg(message_id)}/untrash",
            credentials,
        )

    def _get_mail_attachment(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        message_id = _require(params, "message_id")
        attachment_id = _require(params, "attachment_id")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/messages/{_seg(message_id)}/attachments/{_seg(attachment_id)}",
            credentials,
        )

    def _get_mail_vacation_setting(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/settings/vacation", credentials
        )

    def _update_mail_vacation_setting(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "enable_auto_reply")
        body = self._body_as(
            params,
            {
                "enable_auto_reply": "enableAutoReply",
                "enable_always_respond": "enableAlwaysRespond",
                "end_time": "endTime",
                "end_time_iso": "endTimeISO",
                "response_body_html": "responseBodyHtml",
                "response_body_plain_text": "responseBodyPlainText",
                "response_subject": "responseSubject",
                "restrict_to_contacts": "restrictToContacts",
                "restrict_to_domain": "restrictToDomain",
                "start_time": "startTime",
                "start_time_iso": "startTimeISO",
            },
        )
        return self._send(
            "PUT",
            f"/emails/mailboxes/{_seg(email)}/settings/vacation",
            credentials,
            body=body,
        )

    def _list_mail_delegates(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/settings/delegates", credentials
        )

    def _add_mail_delegate(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "delegate_email")
        body = self._body_as(
            params,
            {"delegate_email": "delegateEmail", "delegate_access": "delegateAccess"},
        )
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/settings/delegates",
            credentials,
            body=body,
        )

    def _get_mail_delegate(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        delegate_email = _require(params, "delegate_email")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/settings/delegates/{_seg(delegate_email)}",
            credentials,
        )

    def _remove_mail_delegate(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        delegate_email = _require(params, "delegate_email")
        self._send(
            "DELETE",
            f"/emails/mailboxes/{_seg(email)}/settings/delegates/{_seg(delegate_email)}",
            credentials,
        )
        return {"removed": True, "email": email, "delegate_email": delegate_email}

    def _list_mail_filters(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/settings/filters", credentials
        )

    def _create_mail_filter(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        _require(params, "action")
        _require(params, "criteria")
        body = self._body(params, ("action", "criteria"))
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/settings/filters",
            credentials,
            body=body,
        )

    def _get_mail_filter(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        filter_id = _require(params, "filter_id")
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/settings/filters/{_seg(filter_id)}",
            credentials,
        )

    def _delete_mail_filter(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        filter_id = _require(params, "filter_id")
        self._send(
            "DELETE",
            f"/emails/mailboxes/{_seg(email)}/settings/filters/{_seg(filter_id)}",
            credentials,
        )
        return {"deleted": True, "email": email, "filter_id": filter_id}

    def _list_mail_threads(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        query = self._query(params, ("q",))
        query.update(
            self._query_as(
                params,
                {
                    "include_spam_trash": "includeSpamTrash",
                    "label_ids": "labelIds",
                    "max_results": "maxResults",
                    "page_token": "pageToken",
                },
            )
        )
        return self._get(f"/emails/mailboxes/{_seg(email)}/threads", credentials, query)

    def _get_mail_thread(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        thread_id = _require(params, "thread_id")
        query = self._query(params, ("format",))
        query.update(
            self._query_as(
                params,
                {
                    "metadata_headers": "metadataHeaders",
                    "max_results": "maxResults",
                    "page_token": "pageToken",
                },
            )
        )
        return self._get(
            f"/emails/mailboxes/{_seg(email)}/threads/{_seg(thread_id)}",
            credentials,
            query,
        )

    def _delete_mail_thread(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        thread_id = _require(params, "thread_id")
        self._send(
            "DELETE",
            f"/emails/mailboxes/{_seg(email)}/threads/{_seg(thread_id)}",
            credentials,
        )
        return {"deleted": True, "email": email, "thread_id": thread_id}

    def _modify_mail_thread(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        thread_id = _require(params, "thread_id")
        body = self._body_as(
            params,
            {"add_label_ids": "addLabelIds", "remove_label_ids": "removeLabelIds"},
        )
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/threads/{_seg(thread_id)}/modify",
            credentials,
            body=body,
        )

    def _trash_mail_thread(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        thread_id = _require(params, "thread_id")
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/threads/{_seg(thread_id)}/trash",
            credentials,
        )

    def _untrash_mail_thread(self, params: dict, credentials: dict) -> dict:
        email = params.get("email", "me")
        thread_id = _require(params, "thread_id")
        return self._send(
            "POST",
            f"/emails/mailboxes/{_seg(email)}/threads/{_seg(thread_id)}/untrash",
            credentials,
        )

    # ── Zoom Calendar ────────────────────────────────────────────

    def _list_calendar_acl(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        return self._get(
            f"/calendars/{_seg(calendar_id)}/acl",
            credentials,
            self._query_as(
                params,
                {
                    "max_results": "maxResults",
                    "show_deleted": "showDeleted",
                    "page_token": "pageToken",
                },
            ),
        )

    def _create_calendar_acl(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        _require(params, "role")
        _require(params, "scope")
        body = self._body(params, ("role", "scope"))
        return self._send(
            "POST", f"/calendars/{_seg(calendar_id)}/acl", credentials, body=body
        )

    def _get_calendar_acl(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        acl_id = _require(params, "acl_id")
        return self._get(
            f"/calendars/{_seg(calendar_id)}/acl/{_seg(acl_id)}", credentials
        )

    def _delete_calendar_acl(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        acl_id = _require(params, "acl_id")
        self._send(
            "DELETE", f"/calendars/{_seg(calendar_id)}/acl/{_seg(acl_id)}", credentials
        )
        return {"deleted": True, "calendar_id": calendar_id, "acl_id": acl_id}

    def _update_calendar_acl(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        acl_id = _require(params, "acl_id")
        body = self._body(params, ("role", "scope"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        return self._send(
            "PATCH",
            f"/calendars/{_seg(calendar_id)}/acl/{_seg(acl_id)}",
            credentials,
            body=body,
        )

    def _list_calendar_list(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        return self._get(
            f"/calendars/users/{_seg(user_id)}/calendarList",
            credentials,
            self._query_as(
                params,
                {
                    "max_results": "maxResults",
                    "min_access_role": "minAccessRole",
                    "page_token": "pageToken",
                    "show_deleted": "showDeleted",
                    "show_hidden": "showHidden",
                },
            ),
        )

    def _add_calendar_list_entry(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        _require(params, "id")
        body = self._body(
            params,
            (
                "id",
                "deleted",
                "description",
                "hidden",
                "location",
                "primary",
                "selected",
                "summary",
            ),
        )
        body.update(
            self._body_as(
                params,
                {
                    "access_role": "accessRole",
                    "background_color": "backgroundColor",
                    "color_id": "colorId",
                    "default_all_day_reminders": "defaultAllDayReminders",
                    "default_reminders": "defaultReminders",
                    "foreground_color": "foregroundColor",
                    "notification_settings": "notificationSettings",
                    "summary_override": "summaryOverride",
                    "time_zone": "timeZone",
                },
            )
        )
        return self._send(
            "POST",
            f"/calendars/users/{_seg(user_id)}/calendarList",
            credentials,
            body=body,
            query=self._query_as(params, {"color_rgb_format": "colorRgbFormat"}),
        )

    def _get_calendar_list_entry(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        calendar_id = _require(params, "calendar_id")
        return self._get(
            f"/calendars/users/{_seg(user_id)}/calendarList/{_seg(calendar_id)}",
            credentials,
        )

    def _remove_calendar_list_entry(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        calendar_id = _require(params, "calendar_id")
        self._send(
            "DELETE",
            f"/calendars/users/{_seg(user_id)}/calendarList/{_seg(calendar_id)}",
            credentials,
        )
        return {"removed": True, "user_id": user_id, "calendar_id": calendar_id}

    def _update_calendar_list_entry(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        calendar_id = _require(params, "calendar_id")
        _require(params, "id")
        body = self._body(
            params,
            (
                "id",
                "deleted",
                "description",
                "hidden",
                "location",
                "primary",
                "selected",
                "summary",
            ),
        )
        body.update(
            self._body_as(
                params,
                {
                    "access_role": "accessRole",
                    "background_color": "backgroundColor",
                    "color_id": "colorId",
                    "default_all_day_reminders": "defaultAllDayReminders",
                    "default_reminders": "defaultReminders",
                    "foreground_color": "foregroundColor",
                    "notification_settings": "notificationSettings",
                    "summary_override": "summaryOverride",
                    "time_zone": "timeZone",
                },
            )
        )
        return self._send(
            "PATCH",
            f"/calendars/users/{_seg(user_id)}/calendarList/{_seg(calendar_id)}",
            credentials,
            body=body,
            query=self._query_as(params, {"color_rgb_format": "colorRgbFormat"}),
        )

    def _create_calendar(self, params: dict, credentials: dict) -> dict:
        _require(params, "summary")
        body = self._body(params, ("summary",))
        return self._send("POST", "/calendars", credentials, body=body)

    def _get_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        return self._get(f"/calendars/{_seg(calendar_id)}", credentials)

    def _delete_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        self._send("DELETE", f"/calendars/{_seg(calendar_id)}", credentials)
        return {"deleted": True, "calendar_id": calendar_id}

    def _update_calendar(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        body = self._body(params, ("description", "location", "summary"))
        body.update(self._body_as(params, {"time_zone": "timeZone"}))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        return self._send(
            "PATCH", f"/calendars/{_seg(calendar_id)}", credentials, body=body
        )

    def _get_calendar_colors(self, params: dict, credentials: dict) -> dict:
        return self._get("/calendars/colors", credentials)

    def _list_calendar_events(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        return self._get(
            f"/calendars/{_seg(calendar_id)}/events",
            credentials,
            self._query_as(
                params,
                {
                    "max_results": "maxResults",
                    "order_by": "orderBy",
                    "show_deleted": "showDeleted",
                    "single_events": "singleEvents",
                    "page_token": "pageToken",
                    "time_max": "timeMax",
                    "time_min": "timeMin",
                    "time_zone": "timeZone",
                    "sync_token": "syncToken",
                },
            ),
        )

    def _create_calendar_event(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        _require(params, "end")
        _require(params, "start")
        body = self._body(
            params,
            (
                "end",
                "start",
                "attendees",
                "description",
                "location",
                "recurrence",
                "reminders",
                "status",
                "summary",
                "transparency",
                "visibility",
            ),
        )
        body.update(
            self._body_as(
                params,
                {
                    "color_id": "colorId",
                    "guests_can_invite_others": "guestsCanInviteOthers",
                    "guests_can_modify": "guestsCanModify",
                    "guests_can_see_other_guests": "guestsCanSeeOtherGuests",
                },
            )
        )
        return self._send(
            "POST",
            f"/calendars/{_seg(calendar_id)}/events",
            credentials,
            body=body,
            query=self._query_as(params, {"send_updates": "sendUpdates"}),
        )

    def _import_calendar_event(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        _require(params, "end")
        _require(params, "start")
        body = self._body(
            params,
            (
                "end",
                "start",
                "attendees",
                "description",
                "location",
                "recurrence",
                "reminders",
                "status",
                "summary",
                "transparency",
                "visibility",
            ),
        )
        body.update(
            self._body_as(
                params,
                {
                    "color_id": "colorId",
                    "guests_can_invite_others": "guestsCanInviteOthers",
                    "guests_can_modify": "guestsCanModify",
                    "guests_can_see_other_guests": "guestsCanSeeOtherGuests",
                },
            )
        )
        return self._send(
            "POST",
            f"/calendars/{_seg(calendar_id)}/events/import",
            credentials,
            body=body,
        )

    def _quick_add_calendar_event(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        _require(params, "text")
        query = self._query(params, ("text",))
        query.update(self._query_as(params, {"send_updates": "sendUpdates"}))
        return self._send(
            "POST",
            f"/calendars/{_seg(calendar_id)}/events/quickAdd",
            credentials,
            query=query,
        )

    def _get_calendar_event(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        event_id = _require(params, "event_id")
        return self._get(
            f"/calendars/{_seg(calendar_id)}/events/{_seg(event_id)}", credentials
        )

    def _delete_calendar_event(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        event_id = _require(params, "event_id")
        self._send(
            "DELETE",
            f"/calendars/{_seg(calendar_id)}/events/{_seg(event_id)}",
            credentials,
            query=self._query_as(params, {"send_updates": "sendUpdates"}),
        )
        return {"deleted": True, "calendar_id": calendar_id, "event_id": event_id}

    def _update_calendar_event(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        event_id = _require(params, "event_id")
        body = self._body(
            params,
            (
                "end",
                "start",
                "attendees",
                "description",
                "location",
                "recurrence",
                "reminders",
                "status",
                "summary",
                "transparency",
                "visibility",
            ),
        )
        body.update(
            self._body_as(
                params,
                {
                    "color_id": "colorId",
                    "guests_can_invite_others": "guestsCanInviteOthers",
                    "guests_can_modify": "guestsCanModify",
                    "guests_can_see_other_guests": "guestsCanSeeOtherGuests",
                },
            )
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        return self._send(
            "PATCH",
            f"/calendars/{_seg(calendar_id)}/events/{_seg(event_id)}",
            credentials,
            body=body,
            query=self._query_as(params, {"send_updates": "sendUpdates"}),
        )

    def _list_calendar_event_instances(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        event_id = _require(params, "event_id")
        return self._get(
            f"/calendars/{_seg(calendar_id)}/events/{_seg(event_id)}/instances",
            credentials,
            self._query_as(
                params,
                {
                    "max_results": "maxResults",
                    "show_deleted": "showDeleted",
                    "page_token": "pageToken",
                    "time_max": "timeMax",
                    "time_min": "timeMin",
                    "time_zone": "timeZone",
                },
            ),
        )

    def _move_calendar_event(self, params: dict, credentials: dict) -> dict:
        calendar_id = _require(params, "calendar_id")
        event_id = _require(params, "event_id")
        _require(params, "destination")
        query = self._query(params, ("destination",))
        query.update(self._query_as(params, {"send_updates": "sendUpdates"}))
        return self._send(
            "POST",
            f"/calendars/{_seg(calendar_id)}/events/{_seg(event_id)}/move",
            credentials,
            query=query,
        )

    def _query_calendar_free_busy(self, params: dict, credentials: dict) -> dict:
        _require(params, "time_max")
        _require(params, "time_min")
        body = self._body(params, ("items",))
        body.update(
            self._body_as(
                params,
                {
                    "time_max": "timeMax",
                    "time_min": "timeMin",
                    "calendar_expansion_max": "calendarExpansionMax",
                    "group_expansion_max": "groupExpansionMax",
                    "time_zone": "timeZone",
                },
            )
        )
        return self._send("POST", "/calendars/freeBusy", credentials, body=body)

    def _list_calendar_settings(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        return self._get(
            f"/calendars/users/{_seg(user_id)}/settings",
            credentials,
            self._query_as(
                params, {"max_results": "maxResults", "page_token": "pageToken"}
            ),
        )

    def _get_calendar_setting(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        setting_id = _require(params, "setting_id")
        return self._get(
            f"/calendars/users/{_seg(user_id)}/settings/{_seg(setting_id)}", credentials
        )

    def _update_calendar_setting(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        setting_id = _require(params, "setting_id")
        _require(params, "id")
        _require(params, "value")
        body = self._body(params, ("id", "value"))
        return self._send(
            "PATCH",
            f"/calendars/users/{_seg(user_id)}/settings/{_seg(setting_id)}",
            credentials,
            body=body,
        )

    # ── Whiteboard ───────────────────────────────────────────────

    def _list_whiteboard_sessions(self, params: dict, credentials: dict) -> dict:
        data = self._get("/whiteboards/sessions", credentials, self._page_query(params))
        return self._page(data, "sessions")

    def _list_whiteboard_session_activities(
        self, params: dict, credentials: dict
    ) -> dict:
        session_id = _require(params, "session_id")
        data = self._get(
            f"/whiteboards/sessions/{_seg(session_id)}",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "activities")

    def _list_whiteboard_classification_labels(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._get("/whiteboards/classification_labels", credentials)

    def _create_whiteboard_classification_label(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "color")
        _require(params, "name")
        _require(params, "sensitivity_level")
        body = self._body(
            params,
            (
                "color",
                "name",
                "sensitivity_level",
                "description",
                "guideline_url",
                "is_default",
            ),
        )
        return self._send(
            "POST", "/whiteboards/classification_labels", credentials, body=body
        )

    def _get_whiteboard_classification_label(
        self, params: dict, credentials: dict
    ) -> dict:
        classification_id = _require(params, "classification_id")
        return self._get(
            f"/whiteboards/classification_labels/{_seg(classification_id)}", credentials
        )

    def _delete_whiteboard_classification_label(
        self, params: dict, credentials: dict
    ) -> dict:
        classification_id = _require(params, "classification_id")
        self._send(
            "DELETE",
            f"/whiteboards/classification_labels/{_seg(classification_id)}",
            credentials,
        )
        return {"deleted": True, "classification_id": classification_id}

    def _update_whiteboard_classification_label(
        self, params: dict, credentials: dict
    ) -> dict:
        classification_id = _require(params, "classification_id")
        body = self._body(
            params,
            (
                "color",
                "description",
                "guideline_url",
                "is_default",
                "name",
                "sensitivity_level",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/whiteboards/classification_labels/{_seg(classification_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "classification_id": classification_id}

    def _apply_whiteboard_classification(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        _require(params, "classification_id")
        body = self._body(params, ("classification_id",))
        self._send(
            "PUT",
            f"/whiteboards/{_seg(whiteboard_id)}/classification",
            credentials,
            body=body,
        )
        return {"applied": True, "whiteboard_id": whiteboard_id}

    def _remove_whiteboard_classification(
        self, params: dict, credentials: dict
    ) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        self._send(
            "DELETE", f"/whiteboards/{_seg(whiteboard_id)}/classification", credentials
        )
        return {"removed": True, "whiteboard_id": whiteboard_id}

    def _list_whiteboard_collaborators(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        return self._get(
            f"/whiteboards/{_seg(whiteboard_id)}/collaborator", credentials
        )

    def _share_whiteboard(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        body = self._body(
            params, ("collaborators", "invite_message", "skip_notifications")
        )
        return self._send(
            "POST",
            f"/whiteboards/{_seg(whiteboard_id)}/collaborator",
            credentials,
            body=body,
        )

    def _update_whiteboard_collaborators(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        body = self._body(params, ("collaborators",))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/whiteboards/{_seg(whiteboard_id)}/collaborator",
            credentials,
            body=body,
        )
        return {"updated": True, "whiteboard_id": whiteboard_id}

    def _remove_whiteboard_collaborator(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        collaborator_id = _require(params, "collaborator_id")
        self._send(
            "DELETE",
            f"/whiteboards/{_seg(whiteboard_id)}/collaborator/{_seg(collaborator_id)}",
            credentials,
        )
        return {
            "removed": True,
            "whiteboard_id": whiteboard_id,
            "collaborator_id": collaborator_id,
        }

    def _get_whiteboard_content(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        return self._get(f"/whiteboards/{_seg(whiteboard_id)}/content", credentials)

    def _save_whiteboard_content(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        _require(params, "content_objects")
        body = self._body(params, ("content_objects",))
        return self._send(
            "POST",
            f"/whiteboards/{_seg(whiteboard_id)}/content",
            credentials,
            body=body,
        )

    def _delete_whiteboard_content(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        object_ids = _require(params, "object_ids")
        self._send(
            "DELETE",
            f"/whiteboards/{_seg(whiteboard_id)}/content",
            credentials,
            body={"object_ids": object_ids},
        )
        return {"deleted": True, "whiteboard_id": whiteboard_id}

    def _list_whiteboards(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/whiteboards",
            credentials,
            self._page_query(
                params, ("search_key", "user_id", "date_filter_type", "project_id")
            ),
        )
        return self._page(data, "whiteboards")

    def _create_whiteboard(self, params: dict, credentials: dict) -> dict:
        body = self._body(params, ("name",))
        return self._send("POST", "/whiteboards", credentials, body=body)

    def _get_whiteboard(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        return self._get(f"/whiteboards/{_seg(whiteboard_id)}", credentials)

    def _update_whiteboard(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        body = self._body(params, ("locked", "name"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send("PUT", f"/whiteboards/{_seg(whiteboard_id)}", credentials, body=body)
        return {"updated": True, "whiteboard_id": whiteboard_id}

    def _delete_whiteboard(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        self._send("DELETE", f"/whiteboards/{_seg(whiteboard_id)}", credentials)
        return {"deleted": True, "whiteboard_id": whiteboard_id}

    def _create_whiteboard_export(self, params: dict, credentials: dict) -> dict:
        _require(params, "whiteboard_ids")
        body = self._body(params, ("whiteboard_ids",))
        return self._send("POST", "/whiteboards/export", credentials, body=body)

    def _get_whiteboard_export_status(self, params: dict, credentials: dict) -> dict:
        task_id = _require(params, "task_id")
        return self._get(
            f"/whiteboards/export/task/{_seg(task_id)}/status", credentials
        )

    def _import_whiteboard(self, params: dict, credentials: dict) -> dict:
        _require(params, "file_id")
        _require(params, "type")
        body = self._body(
            params,
            (
                "file_id",
                "type",
                "collaborators",
                "owner_email",
                "project_id",
                "skip_notifications",
                "whiteboard_name",
            ),
        )
        return self._send("POST", "/whiteboards/import", credentials, body=body)

    def _get_whiteboard_import_status(self, params: dict, credentials: dict) -> dict:
        task_id = _require(params, "task_id")
        return self._get(f"/whiteboards/import/{_seg(task_id)}/status", credentials)

    def _list_whiteboard_projects(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/whiteboards/projects",
            credentials,
            self._page_query(params, ("search_key", "user_id")),
        )
        return self._page(data, "projects")

    def _create_whiteboard_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_name")
        body = self._body(
            params,
            (
                "project_name",
                "collaborators",
                "invite_message",
                "owner_email",
                "skip_notifications",
                "whiteboard_ids",
            ),
        )
        return self._send("POST", "/whiteboards/projects", credentials, body=body)

    def _get_whiteboard_project(self, params: dict, credentials: dict) -> dict:
        project_id = _require(params, "project_id")
        return self._get(f"/whiteboards/projects/{_seg(project_id)}", credentials)

    def _delete_whiteboard_project(self, params: dict, credentials: dict) -> dict:
        project_id = _require(params, "project_id")
        self._send("DELETE", f"/whiteboards/projects/{_seg(project_id)}", credentials)
        return {"deleted": True, "project_id": project_id}

    def _update_whiteboard_project(self, params: dict, credentials: dict) -> dict:
        project_id = _require(params, "project_id")
        body = self._body(params, ("project_name",))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH", f"/whiteboards/projects/{_seg(project_id)}", credentials, body=body
        )
        return {"updated": True, "project_id": project_id}

    def _list_whiteboard_project_collaborators(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id = _require(params, "project_id")
        return self._get(
            f"/whiteboards/projects/{_seg(project_id)}/collaborators", credentials
        )

    def _share_whiteboard_project(self, params: dict, credentials: dict) -> dict:
        project_id = _require(params, "project_id")
        _require(params, "collaborators")
        body = self._body(
            params, ("collaborators", "invite_message", "skip_notifications")
        )
        return self._send(
            "POST",
            f"/whiteboards/projects/{_seg(project_id)}/collaborators",
            credentials,
            body=body,
        )

    def _update_whiteboard_project_collaborators(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id = _require(params, "project_id")
        _require(params, "collaborators")
        body = self._body(params, ("collaborators",))
        self._send(
            "PATCH",
            f"/whiteboards/projects/{_seg(project_id)}/collaborators",
            credentials,
            body=body,
        )
        return {"updated": True, "project_id": project_id}

    def _remove_whiteboard_project_collaborator(
        self, params: dict, credentials: dict
    ) -> dict:
        project_id = _require(params, "project_id")
        collaborator_id = _require(params, "collaborator_id")
        self._send(
            "DELETE",
            f"/whiteboards/projects/{_seg(project_id)}/collaborators/{_seg(collaborator_id)}",
            credentials,
        )
        return {
            "removed": True,
            "project_id": project_id,
            "collaborator_id": collaborator_id,
        }

    def _list_whiteboard_subprojects(self, params: dict, credentials: dict) -> dict:
        project_id = _require(params, "project_id")
        return self._get(
            f"/whiteboards/projects/{_seg(project_id)}/subprojects",
            credentials,
            self._query(params, ("sort_column", "sort_asc", "search_key")),
        )

    def _create_whiteboard_subproject(self, params: dict, credentials: dict) -> dict:
        project_id = _require(params, "project_id")
        _require(params, "project_name")
        body = self._body(params, ("project_name",))
        return self._send(
            "POST",
            f"/whiteboards/projects/{_seg(project_id)}/subprojects",
            credentials,
            body=body,
        )

    def _move_whiteboards_to_project(self, params: dict, credentials: dict) -> dict:
        project_id = _require(params, "project_id")
        _require(params, "whiteboard_ids")
        body = self._body(params, ("whiteboard_ids",))
        return self._send(
            "POST",
            f"/whiteboards/projects/{_seg(project_id)}/whiteboards",
            credentials,
            body=body,
        )

    def _remove_whiteboards_from_project(self, params: dict, credentials: dict) -> dict:
        project_id = _require(params, "project_id")
        whiteboard_ids = _require(params, "whiteboard_ids")
        self._send(
            "DELETE",
            f"/whiteboards/projects/{_seg(project_id)}/whiteboards",
            credentials,
            body={"whiteboard_ids": whiteboard_ids},
        )
        return {"removed": True, "project_id": project_id}

    def _update_whiteboard_share_setting(self, params: dict, credentials: dict) -> dict:
        whiteboard_id = _require(params, "whiteboard_id")
        body = self._body(params, ("share_link_setting",))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/whiteboards/{_seg(whiteboard_id)}/share_setting",
            credentials,
            body=body,
        )
        return {"updated": True, "whiteboard_id": whiteboard_id}

    # ── Clips ────────────────────────────────────────────────────

    def _list_clips(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/clips",
            credentials,
            self._page_query(
                params, ("user_id", "search_key", "date_filter_type", "status")
            ),
        )
        return self._page(data, "data")

    def _star_clips(self, params: dict, credentials: dict) -> dict:
        _require(params, "clip_ids")
        _require(params, "starred")
        body = self._body(params, ("clip_ids", "starred", "user_id"))
        self._send("POST", "/clips/starred", credentials, body=body)
        return {"updated": True}

    def _list_clip_collaborators(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        data = self._get(
            f"/clips/{_seg(clip_id)}/collaborators",
            credentials,
            self._page_query(params),
        )
        return self._page(data, "data")

    def _share_clip(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        body = self._body(params, ("channel_id", "email", "role", "user_id"))
        return self._send(
            "POST", f"/clips/{_seg(clip_id)}/collaborators", credentials, body=body
        )

    def _remove_clip_collaborators(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        self._send(
            "DELETE",
            f"/clips/{_seg(clip_id)}/collaborators",
            credentials,
            query=self._query(params, ("user_key", "channel_id")),
        )
        return {"removed": True, "clip_id": clip_id}

    def _list_clip_comments(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        data = self._get(
            f"/clips/{_seg(clip_id)}/comments", credentials, self._page_query(params)
        )
        return self._page(data, "data")

    def _delete_clip_comment(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        comment_id = _require(params, "comment_id")
        self._send(
            "DELETE", f"/clips/{_seg(clip_id)}/comments/{_seg(comment_id)}", credentials
        )
        return {"deleted": True, "clip_id": clip_id, "comment_id": comment_id}

    def _get_clip(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        return self._get(f"/clips/{_seg(clip_id)}", credentials)

    def _delete_clip(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        self._send("DELETE", f"/clips/{_seg(clip_id)}", credentials)
        return {"deleted": True, "clip_id": clip_id}

    def _update_clip(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        body = self._body(params, ("description", "tags", "thumbnail_file_id", "title"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send("PATCH", f"/clips/{_seg(clip_id)}", credentials, body=body)
        return {"updated": True, "clip_id": clip_id}

    def _get_clip_chapters(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        return self._get(f"/clips/{_seg(clip_id)}/chapters", credentials)

    def _create_clip_chapters(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        body = self._body(params, ("chapters",))
        return self._send(
            "POST", f"/clips/{_seg(clip_id)}/chapters", credentials, body=body
        )

    def _duplicate_clip(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        body = self._body(params, ("title",))
        return self._send(
            "POST", f"/clips/{_seg(clip_id)}/duplicate", credentials, body=body
        )

    def _update_clip_share_settings(self, params: dict, credentials: dict) -> dict:
        clip_id = _require(params, "clip_id")
        body = self._body(params, ("share_scope",))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH", f"/clips/{_seg(clip_id)}/share_settings", credentials, body=body
        )
        return {"updated": True, "clip_id": clip_id}

    def _transfer_clips(self, params: dict, credentials: dict) -> dict:
        _require(params, "source_owner_user_id")
        _require(params, "target_owner_user_id")
        _require(params, "transfer_type")
        body = self._body(
            params,
            (
                "source_owner_user_id",
                "target_owner_user_id",
                "transfer_type",
                "clip_id_list",
            ),
        )
        return self._send("POST", "/clips/transfers", credentials, body=body)

    def _get_clip_transfer_status(self, params: dict, credentials: dict) -> dict:
        task_id = _require(params, "task_id")
        return self._get(f"/clips/transfers/{_seg(task_id)}", credentials)

    # ── Scheduler ────────────────────────────────────────────────

    def _get_scheduler_routing_response(self, params: dict, credentials: dict) -> dict:
        form_id = _require(params, "form_id")
        response_id = _require(params, "response_id")
        return self._get(
            f"/scheduler/routing/forms/{_seg(form_id)}/response/{_seg(response_id)}",
            credentials,
        )

    def _list_scheduler_routing_responses(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._get("/scheduler/routing/responses", credentials)

    def _get_scheduler_analytics(self, params: dict, credentials: dict) -> dict:
        query = self._query(params, ("time_zone", "user_id"))
        query.update(self._date_range(params))
        return self._get("/scheduler/analytics", credentials, query)

    def _list_scheduler_availability(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/scheduler/availability",
            credentials,
            self._page_query(params, ("user_id",)),
        )
        return self._page(data, "items")

    def _create_scheduler_availability(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        _require(params, "time_zone")
        body = self._body(
            params,
            (
                "name",
                "time_zone",
                "availability_id",
                "default",
                "owner",
                "segments",
                "segments_recurrence",
            ),
        )
        return self._send("POST", "/scheduler/availability", credentials, body=body)

    def _get_scheduler_availability(self, params: dict, credentials: dict) -> dict:
        availability_id = _require(params, "availability_id")
        return self._get(
            f"/scheduler/availability/{_seg(availability_id)}", credentials
        )

    def _delete_scheduler_availability(self, params: dict, credentials: dict) -> dict:
        availability_id = _require(params, "availability_id")
        self._send(
            "DELETE", f"/scheduler/availability/{_seg(availability_id)}", credentials
        )
        return {"deleted": True, "availability_id": availability_id}

    def _update_scheduler_availability(self, params: dict, credentials: dict) -> dict:
        availability_id = _require(params, "availability_id")
        body = self._body(
            params, ("name", "time_zone", "default", "segments", "segments_recurrence")
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/scheduler/availability/{_seg(availability_id)}",
            credentials,
            body=body,
        )
        return {"updated": True, "availability_id": availability_id}

    def _book_scheduler_slot(self, params: dict, credentials: dict) -> dict:
        _require(params, "booker")
        _require(params, "duration")
        _require(params, "schedule_id")
        _require(params, "start_date_time")
        body = self._body(
            params,
            (
                "booker",
                "duration",
                "schedule_id",
                "start_date_time",
                "location_configuration",
                "time_zone",
                "tracking",
            ),
        )
        return self._send(
            "POST",
            "/scheduler/attendee",
            credentials,
            body=body,
            query=self._query(params, ("user",)),
        )

    def _list_scheduler_events(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/scheduler/events",
            credentials,
            self._page_query(
                params,
                (
                    "order_by",
                    "time_zone",
                    "show_deleted",
                    "event_type",
                    "user_id",
                    "search",
                    "team_id",
                    "account_level",
                    "created_from",
                    "created_to",
                    "updated_from",
                    "updated_to",
                ),
            ),
        )
        return self._page(data, "items")

    def _get_scheduler_event(self, params: dict, credentials: dict) -> dict:
        event_id = _require(params, "event_id")
        return self._get(
            f"/scheduler/events/{_seg(event_id)}",
            credentials,
            self._query(params, ("user_id", "team_id")),
        )

    def _delete_scheduler_event(self, params: dict, credentials: dict) -> dict:
        event_id = _require(params, "event_id")
        self._send(
            "DELETE",
            f"/scheduler/events/{_seg(event_id)}",
            credentials,
            query=self._query(params, ("user_id",)),
        )
        return {"deleted": True, "event_id": event_id}

    def _update_scheduler_event(self, params: dict, credentials: dict) -> dict:
        event_id = _require(params, "event_id")
        body = self._body(params, ("attendees", "meeting_notes", "status"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/scheduler/events/{_seg(event_id)}",
            credentials,
            body=body,
            query=self._query(params, ("user_id",)),
        )
        return {"updated": True, "event_id": event_id}

    def _get_scheduler_event_attendee(self, params: dict, credentials: dict) -> dict:
        event_id = _require(params, "event_id")
        attendee_id = _require(params, "attendee_id")
        return self._get(
            f"/scheduler/events/{_seg(event_id)}/attendees/{_seg(attendee_id)}",
            credentials,
        )

    def _list_scheduler_schedules(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            "/scheduler/schedules",
            credentials,
            self._page_query(
                params,
                (
                    "show_deleted",
                    "time_zone",
                    "user_id",
                    "team_id",
                    "search",
                    "account_level",
                    "created_from",
                    "created_to",
                    "updated_from",
                    "updated_to",
                ),
            ),
        )
        return self._page(data, "items")

    def _create_scheduler_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "availability_override")
        _require(params, "availability_rules")
        _require(params, "capacity")
        body = self._body(
            params,
            (
                "availability_override",
                "availability_rules",
                "capacity",
                "active",
                "add_on_type",
                "booking_limit",
                "buffer",
                "color",
                "cushion",
                "custom_fields",
                "description",
                "duration",
                "end_date",
                "interval_type",
                "location",
                "schedule_type",
                "secret",
                "segments",
                "segments_recurrence",
                "slug",
                "start_date",
                "start_time_increment",
                "summary",
                "time_zone",
            ),
        )
        return self._send(
            "POST",
            "/scheduler/schedules",
            credentials,
            body=body,
            query=self._query(params, ("user_id",)),
        )

    def _get_scheduler_schedule(self, params: dict, credentials: dict) -> dict:
        schedule_id = _require(params, "schedule_id")
        return self._get(
            f"/scheduler/schedules/{_seg(schedule_id)}",
            credentials,
            self._query(params, ("user_id",)),
        )

    def _delete_scheduler_schedule(self, params: dict, credentials: dict) -> dict:
        schedule_id = _require(params, "schedule_id")
        self._send(
            "DELETE",
            f"/scheduler/schedules/{_seg(schedule_id)}",
            credentials,
            query=self._query(params, ("user_id",)),
        )
        return {"deleted": True, "schedule_id": schedule_id}

    def _update_scheduler_schedule(self, params: dict, credentials: dict) -> dict:
        schedule_id = _require(params, "schedule_id")
        body = self._body(
            params,
            (
                "active",
                "add_on_type",
                "availability_override",
                "availability_rules",
                "booking_limit",
                "buffer",
                "capacity",
                "color",
                "cushion",
                "custom_fields",
                "description",
                "duration",
                "end_date",
                "interval_type",
                "location",
                "secret",
                "segments",
                "segments_recurrence",
                "slug",
                "start_date",
                "start_time_increment",
                "status",
                "summary",
                "time_zone",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no fields supplied to update")
        self._send(
            "PATCH",
            f"/scheduler/schedules/{_seg(schedule_id)}",
            credentials,
            body=body,
            query=self._query(params, ("user_id",)),
        )
        return {"updated": True, "schedule_id": schedule_id}

    def _list_scheduler_available_times(self, params: dict, credentials: dict) -> dict:
        schedule_id = _require(params, "schedule_id")
        _require(params, "from_date")
        _require(params, "to_date")
        query = self._query(params, ("user", "time_zone"))
        query.update(self._date_range(params))
        return self._get(
            f"/scheduler/schedules/{_seg(schedule_id)}/available_times",
            credentials,
            query,
        )

    def _create_scheduler_single_use_link(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "schedule_id")
        body = self._body(params, ("schedule_id",))
        return self._send(
            "POST",
            "/scheduler/schedules/single_use_link",
            credentials,
            body=body,
            query=self._query(params, ("team_id",)),
        )

    def _create_scheduler_share(self, params: dict, credentials: dict) -> dict:
        _require(params, "schedule_id")
        body = self._body(
            params,
            (
                "schedule_id",
                "duration",
                "end_date",
                "interval_type",
                "segments",
                "segments_recurrence",
                "start_date",
                "time_zone",
            ),
        )
        return self._send("POST", "/scheduler/shares", credentials, body=body)

    def _list_scheduler_teams(self, params: dict, credentials: dict) -> dict:
        return self._get(
            "/scheduler/teams", credentials, self._query(params, ("user_id",))
        )

    def _get_scheduler_user(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id", "me")
        return self._get(f"/scheduler/users/{_seg(user_id)}", credentials)
