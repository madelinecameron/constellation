"""Canvas LMS connector adapter — pure business logic, no gRPC/proto.

Canvas LMS REST API v1. Auth: Bearer access token (``Authorization: Bearer <token>``).
Pagination: RFC 5988 ``Link`` header with ``rel="next"``. This adapter auto-follows
``next`` links up to ``MAX_PAGES`` and aggregates results. Callers may also pass
``page_url`` to resume from a specific cursor URL.

Multi-tenant: each Canvas institution has its own domain (e.g.
``canvas.instructure.com``, ``mycollege.instructure.com``). The ``canvas_domain``
credential pins the institution per credential.

Docs: https://canvas.instructure.com/doc/api/
"""

import re
from typing import Any, Optional
from urllib.parse import quote, unquote, urlparse

from constellation_connector import (
    BAD_REQUEST,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
    scrub,
    probe_verify,
)

# Per-page cap (Canvas default is 10; most endpoints permit up to 100).
DEFAULT_PER_PAGE = 50
MAX_PER_PAGE = 100

# Safety cap on Link-header auto-follow. Operators wanting more results
# should narrow filters or pass ``page_url`` explicitly to resume.
MAX_PAGES = 10

_API_PATH = "/api/v1"

_DOMAIN_RE = re.compile(r"^[A-Za-z0-9.\-]+$")
_LINK_NEXT_RE = re.compile(r'<([^>]+)>\s*;\s*rel="next"')


class CanvasAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "canvas.get_self", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "canvas.list_courses": self._list_courses,
            "canvas.get_course": self._get_course,
            "canvas.list_assignments": self._list_assignments,
            "canvas.get_assignment": self._get_assignment,
            "canvas.list_submissions": self._list_submissions,
            "canvas.get_submission": self._get_submission,
            "canvas.list_students": self._list_students,
            "canvas.list_announcements": self._list_announcements,
            "canvas.list_modules": self._list_modules,
            "canvas.list_grades": self._list_grades,
            "canvas.list_quizzes": self._list_quizzes,
            "canvas.get_quiz": self._get_quiz,
            "canvas.get_self": self._get_self,
            "canvas.get_user_profile": self._get_user_profile,
            "canvas.list_course_users": self._list_course_users,
            "canvas.get_course_user": self._get_course_user,
            "canvas.update_course": self._update_course,
            "canvas.get_course_settings": self._get_course_settings,
            "canvas.list_sections": self._list_sections,
            "canvas.get_section": self._get_section,
            "canvas.create_section": self._create_section,
            "canvas.list_enrollments": self._list_enrollments,
            "canvas.enroll_user": self._enroll_user,
            "canvas.remove_enrollment": self._remove_enrollment,
            "canvas.list_accounts": self._list_accounts,
            "canvas.get_account": self._get_account,
            "canvas.list_my_groups": self._list_my_groups,
            "canvas.list_course_groups": self._list_course_groups,
            "canvas.get_group": self._get_group,
            "canvas.list_group_users": self._list_group_users,
            "canvas.create_assignment": self._create_assignment,
            "canvas.update_assignment": self._update_assignment,
            "canvas.delete_assignment": self._delete_assignment,
            "canvas.list_assignment_groups": self._list_assignment_groups,
            "canvas.grade_submission": self._grade_submission,
            "canvas.submit_assignment": self._submit_assignment,
            "canvas.list_missing_submissions": self._list_missing_submissions,
            "canvas.create_quiz": self._create_quiz,
            "canvas.update_quiz": self._update_quiz,
            "canvas.delete_quiz": self._delete_quiz,
            "canvas.list_quiz_submissions": self._list_quiz_submissions,
            "canvas.list_rubrics": self._list_rubrics,
            "canvas.get_rubric": self._get_rubric,
            "canvas.list_grading_periods": self._list_grading_periods,
            "canvas.list_discussion_topics": self._list_discussion_topics,
            "canvas.get_discussion_topic": self._get_discussion_topic,
            "canvas.get_discussion_view": self._get_discussion_view,
            "canvas.create_discussion_topic": self._create_discussion_topic,
            "canvas.create_announcement": self._create_announcement,
            "canvas.update_discussion_topic": self._update_discussion_topic,
            "canvas.delete_discussion_topic": self._delete_discussion_topic,
            "canvas.list_discussion_entries": self._list_discussion_entries,
            "canvas.list_discussion_replies": self._list_discussion_replies,
            "canvas.post_discussion_entry": self._post_discussion_entry,
            "canvas.reply_to_discussion_entry": self._reply_to_discussion_entry,
            "canvas.list_pages": self._list_pages,
            "canvas.get_page": self._get_page,
            "canvas.create_page": self._create_page,
            "canvas.update_page": self._update_page,
            "canvas.delete_page": self._delete_page,
            "canvas.get_module": self._get_module,
            "canvas.list_module_items": self._list_module_items,
            "canvas.create_module": self._create_module,
            "canvas.update_module": self._update_module,
            "canvas.delete_module": self._delete_module,
            "canvas.create_module_item": self._create_module_item,
            "canvas.list_course_files": self._list_course_files,
            "canvas.get_file": self._get_file,
            "canvas.list_course_folders": self._list_course_folders,
            "canvas.delete_file": self._delete_file,
            "canvas.list_calendar_events": self._list_calendar_events,
            "canvas.get_calendar_event": self._get_calendar_event,
            "canvas.create_calendar_event": self._create_calendar_event,
            "canvas.update_calendar_event": self._update_calendar_event,
            "canvas.delete_calendar_event": self._delete_calendar_event,
            "canvas.list_conversations": self._list_conversations,
            "canvas.get_conversation": self._get_conversation,
            "canvas.create_conversation": self._create_conversation,
            "canvas.add_conversation_message": self._add_conversation_message,
            "canvas.update_conversation": self._update_conversation,
            "canvas.delete_conversation": self._delete_conversation,
            "canvas.list_planner_items": self._list_planner_items,
            "canvas.list_todo_items": self._list_todo_items,
            "canvas.list_upcoming_events": self._list_upcoming_events,
            "canvas.create_course": self._create_course,
            "canvas.delete_course": self._delete_course,
            "canvas.update_course_settings": self._update_course_settings,
            "canvas.reset_course_content": self._reset_course_content,
            "canvas.list_course_activity_stream": self._list_course_activity_stream,
            "canvas.list_course_todo": self._list_course_todo,
            "canvas.get_course_permissions": self._get_course_permissions,
            "canvas.list_course_tabs": self._list_course_tabs,
            "canvas.update_course_tab": self._update_course_tab,
            "canvas.get_late_policy": self._get_late_policy,
            "canvas.update_late_policy": self._update_late_policy,
            "canvas.list_effective_due_dates": self._list_effective_due_dates,
            "canvas.list_course_features": self._list_course_features,
            "canvas.set_course_feature": self._set_course_feature,
            "canvas.list_user_courses": self._list_user_courses,
            "canvas.search_course_catalog": self._search_course_catalog,
            "canvas.update_section": self._update_section,
            "canvas.delete_section": self._delete_section,
            "canvas.crosslist_section": self._crosslist_section,
            "canvas.uncrosslist_section": self._uncrosslist_section,
            "canvas.list_section_enrollments": self._list_section_enrollments,
            "canvas.list_user_enrollments": self._list_user_enrollments,
            "canvas.accept_enrollment": self._accept_enrollment,
            "canvas.reject_enrollment": self._reject_enrollment,
            "canvas.reactivate_enrollment": self._reactivate_enrollment,
            "canvas.set_last_attended": self._set_last_attended,
            "canvas.list_account_users": self._list_account_users,
            "canvas.create_user": self._create_user,
            "canvas.update_user": self._update_user,
            "canvas.list_page_views": self._list_page_views,
            "canvas.list_activity_stream": self._list_activity_stream,
            "canvas.get_activity_stream_summary": self._get_activity_stream_summary,
            "canvas.list_recent_history": self._list_recent_history,
            "canvas.list_observees": self._list_observees,
            "canvas.add_observee": self._add_observee,
            "canvas.remove_observee": self._remove_observee,
            "canvas.list_communication_channels": self._list_communication_channels,
            "canvas.create_communication_channel": self._create_communication_channel,
            "canvas.delete_communication_channel": self._delete_communication_channel,
            "canvas.list_notification_preferences": self._list_notification_preferences,
            "canvas.update_notification_preference": self._update_notification_preference,
            "canvas.update_account": self._update_account,
            "canvas.list_sub_accounts": self._list_sub_accounts,
            "canvas.create_sub_account": self._create_sub_account,
            "canvas.list_account_courses": self._list_account_courses,
            "canvas.list_enrollment_terms": self._list_enrollment_terms,
            "canvas.create_enrollment_term": self._create_enrollment_term,
            "canvas.update_enrollment_term": self._update_enrollment_term,
            "canvas.delete_enrollment_term": self._delete_enrollment_term,
            "canvas.list_account_admins": self._list_account_admins,
            "canvas.add_account_admin": self._add_account_admin,
            "canvas.remove_account_admin": self._remove_account_admin,
            "canvas.list_roles": self._list_roles,
            "canvas.get_role": self._get_role,
            "canvas.create_role": self._create_role,
            "canvas.update_role": self._update_role,
            "canvas.deactivate_role": self._deactivate_role,
            "canvas.list_account_notifications": self._list_account_notifications,
            "canvas.create_account_notification": self._create_account_notification,
            "canvas.update_account_notification": self._update_account_notification,
            "canvas.close_account_notification": self._close_account_notification,
            "canvas.list_account_reports": self._list_account_reports,
            "canvas.start_account_report": self._start_account_report,
            "canvas.list_account_report_runs": self._list_account_report_runs,
            "canvas.get_account_report": self._get_account_report,
            "canvas.delete_account_report": self._delete_account_report,
            "canvas.list_account_calendars": self._list_account_calendars,
            "canvas.get_blueprint_template": self._get_blueprint_template,
            "canvas.list_blueprint_associations": self._list_blueprint_associations,
            "canvas.update_blueprint_associations": self._update_blueprint_associations,
            "canvas.sync_blueprint": self._sync_blueprint,
            "canvas.list_blueprint_migrations": self._list_blueprint_migrations,
            "canvas.list_assignment_overrides": self._list_assignment_overrides,
            "canvas.get_assignment_override": self._get_assignment_override,
            "canvas.create_assignment_override": self._create_assignment_override,
            "canvas.update_assignment_override": self._update_assignment_override,
            "canvas.delete_assignment_override": self._delete_assignment_override,
            "canvas.duplicate_assignment": self._duplicate_assignment,
            "canvas.list_user_assignments": self._list_user_assignments,
            "canvas.bulk_update_assignment_dates": self._bulk_update_assignment_dates,
            "canvas.create_assignment_extensions": self._create_assignment_extensions,
            "canvas.get_assignment_score_statistics": self._get_assignment_score_statistics,
            "canvas.get_assignment_group": self._get_assignment_group,
            "canvas.create_assignment_group": self._create_assignment_group,
            "canvas.update_assignment_group": self._update_assignment_group,
            "canvas.delete_assignment_group": self._delete_assignment_group,
            "canvas.list_course_submissions": self._list_course_submissions,
            "canvas.bulk_grade_submissions": self._bulk_grade_submissions,
            "canvas.get_submission_summary": self._get_submission_summary,
            "canvas.list_gradeable_students": self._list_gradeable_students,
            "canvas.set_submission_read": self._set_submission_read,
            "canvas.update_submission_comment": self._update_submission_comment,
            "canvas.delete_submission_comment": self._delete_submission_comment,
            "canvas.list_peer_reviews": self._list_peer_reviews,
            "canvas.create_peer_review": self._create_peer_review,
            "canvas.delete_peer_review": self._delete_peer_review,
            "canvas.create_rubric": self._create_rubric,
            "canvas.update_rubric": self._update_rubric,
            "canvas.delete_rubric": self._delete_rubric,
            "canvas.get_quiz_submission": self._get_quiz_submission,
            "canvas.list_quiz_submission_events": self._list_quiz_submission_events,
            "canvas.list_quiz_questions": self._list_quiz_questions,
            "canvas.get_quiz_question": self._get_quiz_question,
            "canvas.create_quiz_question": self._create_quiz_question,
            "canvas.update_quiz_question": self._update_quiz_question,
            "canvas.delete_quiz_question": self._delete_quiz_question,
            "canvas.get_quiz_group": self._get_quiz_group,
            "canvas.create_quiz_group": self._create_quiz_group,
            "canvas.update_quiz_group": self._update_quiz_group,
            "canvas.delete_quiz_group": self._delete_quiz_group,
            "canvas.list_quiz_reports": self._list_quiz_reports,
            "canvas.get_quiz_report": self._get_quiz_report,
            "canvas.create_quiz_report": self._create_quiz_report,
            "canvas.get_quiz_statistics": self._get_quiz_statistics,
            "canvas.create_quiz_extensions": self._create_quiz_extensions,
            "canvas.list_new_quizzes": self._list_new_quizzes,
            "canvas.get_new_quiz": self._get_new_quiz,
            "canvas.create_new_quiz": self._create_new_quiz,
            "canvas.update_new_quiz": self._update_new_quiz,
            "canvas.delete_new_quiz": self._delete_new_quiz,
            "canvas.list_new_quiz_items": self._list_new_quiz_items,
            "canvas.get_new_quiz_item": self._get_new_quiz_item,
            "canvas.create_new_quiz_item": self._create_new_quiz_item,
            "canvas.update_new_quiz_item": self._update_new_quiz_item,
            "canvas.delete_new_quiz_item": self._delete_new_quiz_item,
            "canvas.list_grading_standards": self._list_grading_standards,
            "canvas.get_grading_standard": self._get_grading_standard,
            "canvas.create_grading_standard": self._create_grading_standard,
            "canvas.list_custom_columns": self._list_custom_columns,
            "canvas.create_custom_column": self._create_custom_column,
            "canvas.update_custom_column": self._update_custom_column,
            "canvas.delete_custom_column": self._delete_custom_column,
            "canvas.list_custom_column_data": self._list_custom_column_data,
            "canvas.update_custom_column_entry": self._update_custom_column_entry,
            "canvas.list_gradebook_history_days": self._list_gradebook_history_days,
            "canvas.list_gradebook_history_feed": self._list_gradebook_history_feed,
            "canvas.list_grade_change_events": self._list_grade_change_events,
            "canvas.list_course_audit_events": self._list_course_audit_events,
            "canvas.set_discussion_topic_read": self._set_discussion_topic_read,
            "canvas.set_discussion_subscription": self._set_discussion_subscription,
            "canvas.update_discussion_entry": self._update_discussion_entry,
            "canvas.delete_discussion_entry": self._delete_discussion_entry,
            "canvas.rate_discussion_entry": self._rate_discussion_entry,
            "canvas.set_discussion_entry_read": self._set_discussion_entry_read,
            "canvas.list_group_discussion_topics": self._list_group_discussion_topics,
            "canvas.list_page_revisions": self._list_page_revisions,
            "canvas.get_page_revision": self._get_page_revision,
            "canvas.revert_page": self._revert_page,
            "canvas.get_front_page": self._get_front_page,
            "canvas.get_module_item": self._get_module_item,
            "canvas.update_module_item": self._update_module_item,
            "canvas.delete_module_item": self._delete_module_item,
            "canvas.set_module_item_done": self._set_module_item_done,
            "canvas.mark_module_item_read": self._mark_module_item_read,
            "canvas.select_mastery_path": self._select_mastery_path,
            "canvas.get_module_item_sequence": self._get_module_item_sequence,
            "canvas.update_file": self._update_file,
            "canvas.get_folder": self._get_folder,
            "canvas.list_folder_files": self._list_folder_files,
            "canvas.list_folder_subfolders": self._list_folder_subfolders,
            "canvas.create_folder": self._create_folder,
            "canvas.update_folder": self._update_folder,
            "canvas.delete_folder": self._delete_folder,
            "canvas.copy_file_to_folder": self._copy_file_to_folder,
            "canvas.get_course_files_quota": self._get_course_files_quota,
            "canvas.list_my_files": self._list_my_files,
            "canvas.get_my_files_quota": self._get_my_files_quota,
            "canvas.set_usage_rights": self._set_usage_rights,
            "canvas.list_content_licenses": self._list_content_licenses,
            "canvas.list_content_exports": self._list_content_exports,
            "canvas.get_content_export": self._get_content_export,
            "canvas.create_content_export": self._create_content_export,
            "canvas.list_content_migrations": self._list_content_migrations,
            "canvas.get_content_migration": self._get_content_migration,
            "canvas.get_progress": self._get_progress,
            "canvas.list_migration_issues": self._list_migration_issues,
            "canvas.list_migrators": self._list_migrators,
            "canvas.copy_course_content": self._copy_course_content,
            "canvas.list_content_shares": self._list_content_shares,
            "canvas.create_content_share": self._create_content_share,
            "canvas.update_content_share": self._update_content_share,
            "canvas.delete_content_share": self._delete_content_share,
            "canvas.get_root_outcome_group": self._get_root_outcome_group,
            "canvas.list_outcome_groups": self._list_outcome_groups,
            "canvas.get_outcome_group": self._get_outcome_group,
            "canvas.list_outcome_group_links": self._list_outcome_group_links,
            "canvas.list_outcome_group_outcomes": self._list_outcome_group_outcomes,
            "canvas.list_outcome_subgroups": self._list_outcome_subgroups,
            "canvas.create_outcome_subgroup": self._create_outcome_subgroup,
            "canvas.update_outcome_group": self._update_outcome_group,
            "canvas.delete_outcome_group": self._delete_outcome_group,
            "canvas.create_outcome": self._create_outcome,
            "canvas.link_outcome": self._link_outcome,
            "canvas.remove_outcome_link": self._remove_outcome_link,
            "canvas.get_outcome": self._get_outcome,
            "canvas.update_outcome": self._update_outcome,
            "canvas.list_outcome_results": self._list_outcome_results,
            "canvas.list_outcome_rollups": self._list_outcome_rollups,
            "canvas.list_outcome_alignments": self._list_outcome_alignments,
            "canvas.get_outcome_proficiency": self._get_outcome_proficiency,
            "canvas.list_group_categories": self._list_group_categories,
            "canvas.get_group_category": self._get_group_category,
            "canvas.create_group_category": self._create_group_category,
            "canvas.update_group_category": self._update_group_category,
            "canvas.delete_group_category": self._delete_group_category,
            "canvas.list_category_groups": self._list_category_groups,
            "canvas.list_category_users": self._list_category_users,
            "canvas.assign_unassigned_members": self._assign_unassigned_members,
            "canvas.create_group": self._create_group,
            "canvas.update_group": self._update_group,
            "canvas.delete_group": self._delete_group,
            "canvas.list_group_memberships": self._list_group_memberships,
            "canvas.add_group_member": self._add_group_member,
            "canvas.update_group_membership": self._update_group_membership,
            "canvas.remove_group_member": self._remove_group_member,
            "canvas.invite_to_group": self._invite_to_group,
            "canvas.reserve_time_slot": self._reserve_time_slot,
            "canvas.list_appointment_groups": self._list_appointment_groups,
            "canvas.get_appointment_group": self._get_appointment_group,
            "canvas.create_appointment_group": self._create_appointment_group,
            "canvas.update_appointment_group": self._update_appointment_group,
            "canvas.delete_appointment_group": self._delete_appointment_group,
            "canvas.list_appointment_group_users": self._list_appointment_group_users,
            "canvas.get_next_appointment": self._get_next_appointment,
            "canvas.get_unread_count": self._get_unread_count,
            "canvas.batch_update_conversations": self._batch_update_conversations,
            "canvas.mark_all_conversations_read": self._mark_all_conversations_read,
            "canvas.add_conversation_recipients": self._add_conversation_recipients,
            "canvas.remove_conversation_messages": self._remove_conversation_messages,
            "canvas.find_recipients": self._find_recipients,
            "canvas.list_planner_notes": self._list_planner_notes,
            "canvas.get_planner_note": self._get_planner_note,
            "canvas.create_planner_note": self._create_planner_note,
            "canvas.update_planner_note": self._update_planner_note,
            "canvas.delete_planner_note": self._delete_planner_note,
            "canvas.list_planner_overrides": self._list_planner_overrides,
            "canvas.create_planner_override": self._create_planner_override,
            "canvas.update_planner_override": self._update_planner_override,
            "canvas.delete_planner_override": self._delete_planner_override,
            "canvas.list_favorite_courses": self._list_favorite_courses,
            "canvas.add_favorite_course": self._add_favorite_course,
            "canvas.remove_favorite_course": self._remove_favorite_course,
            "canvas.list_favorite_groups": self._list_favorite_groups,
            "canvas.add_favorite_group": self._add_favorite_group,
            "canvas.remove_favorite_group": self._remove_favorite_group,
            "canvas.list_bookmarks": self._list_bookmarks,
            "canvas.get_bookmark": self._get_bookmark,
            "canvas.create_bookmark": self._create_bookmark,
            "canvas.update_bookmark": self._update_bookmark,
            "canvas.delete_bookmark": self._delete_bookmark,
            "canvas.get_course_activity_analytics": self._get_course_activity_analytics,
            "canvas.get_course_assignment_analytics": self._get_course_assignment_analytics,
            "canvas.list_student_summaries": self._list_student_summaries,
            "canvas.get_student_activity_analytics": self._get_student_activity_analytics,
            "canvas.get_student_assignment_analytics": self._get_student_assignment_analytics,
            "canvas.get_student_messaging_analytics": self._get_student_messaging_analytics,
            "canvas.get_account_analytics": self._get_account_analytics,
            "canvas.list_external_tools": self._list_external_tools,
            "canvas.get_external_tool": self._get_external_tool,
            "canvas.delete_external_tool": self._delete_external_tool,
            "canvas.list_course_conferences": self._list_course_conferences,
            "canvas.list_my_conferences": self._list_my_conferences,
            "canvas.list_course_collaborations": self._list_course_collaborations,
            "canvas.list_collaboration_members": self._list_collaboration_members,
            "canvas.list_eportfolios": self._list_eportfolios,
            "canvas.get_eportfolio": self._get_eportfolio,
            "canvas.list_eportfolio_pages": self._list_eportfolio_pages,
            "canvas.list_course_media_objects": self._list_course_media_objects,
            "canvas.search_course_content": self._search_course_content,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing --------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        base_url = f"{_root(credentials)}{_API_PATH}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json+canvas-string-ids",
        }
        return self._http_factory(base_url), headers

    def _paged_get(
        self,
        http: HTTPClient,
        path: str,
        headers: dict,
        params: dict,
        max_pages: int = MAX_PAGES,
    ) -> tuple[list, Optional[str]]:
        """GET ``path`` and auto-follow Link rel=next up to ``max_pages``.

        Returns (aggregated_items, next_page_url_if_capped).
        """
        items: list = []
        url: Optional[str] = _same_host(path, http.base_url)
        query: Optional[dict] = params
        for _ in range(max_pages):
            resp = http.request("GET", url, params=query, headers=headers)
            body = resp.json() if resp.content else []
            if isinstance(body, list):
                items.extend(body)
            else:
                items.append(body)
            next_url = _parse_next_link(
                resp.headers.get("Link") or resp.headers.get("link")
            )
            url = _same_host(next_url, http.base_url) if next_url else None
            query = None  # next URL embeds its own query string
            if not url:
                return items, None
        return items, url

    def _list(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        query: Optional[dict] = None,
    ) -> dict:
        start_query = {"per_page": _per_page(params), **(query or {})}
        http, headers = self._http(credentials)
        path, start_query = _start(params, path, start_query)
        items, next_url = self._paged_get(http, path, headers, start_query)
        return {key: items, "next_page_url": next_url}

    def _fetch(
        self, credentials: dict, path: str, key: str, query: Optional[dict] = None
    ) -> dict:
        http, headers = self._http(credentials)
        body = http.get_json(path, params=query, headers=headers)
        return {key: body or {}}

    def _send(
        self,
        credentials: dict,
        method: str,
        path: str,
        key: str,
        body: Optional[dict] = None,
        query: Optional[dict] = None,
    ) -> dict:
        http, headers = self._http(credentials)
        resp = http.request(method, path, json=body, params=query, headers=headers)
        return {key: (resp.json() if resp.content else None) or {}}

    # -- Courses --------------------------------------------------------------

    def _list_courses(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        path, query = _start(params, "/courses", {"per_page": _per_page(params)})
        if params.get("enrollment_state"):
            query["enrollment_state"] = str(params["enrollment_state"])
        if params.get("enrollment_type"):
            query["enrollment_type"] = str(params["enrollment_type"])
        courses, next_url = self._paged_get(http, path, headers, query)
        return {"courses": courses, "next_page_url": next_url}

    def _get_course(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        http, headers = self._http(credentials)
        body = http.get_json(f"/courses/{course_id}", headers=headers)
        return {"course": body or {}}

    # -- Assignments ----------------------------------------------------------

    def _list_assignments(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        http, headers = self._http(credentials)
        path, query = _start(
            params, f"/courses/{course_id}/assignments", {"per_page": _per_page(params)}
        )
        assignments, next_url = self._paged_get(http, path, headers, query)
        return {"assignments": assignments, "next_page_url": next_url}

    def _get_assignment(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        assignment_id = _seg(params, "assignment_id")
        http, headers = self._http(credentials)
        body = http.get_json(
            f"/courses/{course_id}/assignments/{assignment_id}", headers=headers
        )
        return {"assignment": body or {}}

    # -- Submissions ----------------------------------------------------------

    def _list_submissions(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        assignment_id = _seg(params, "assignment_id")
        http, headers = self._http(credentials)
        path, query = _start(
            params,
            f"/courses/{course_id}/assignments/{assignment_id}/submissions",
            {"per_page": _per_page(params)},
        )
        submissions, next_url = self._paged_get(http, path, headers, query)
        return {"submissions": submissions, "next_page_url": next_url}

    def _get_submission(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        assignment_id = _seg(params, "assignment_id")
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        body = http.get_json(
            f"/courses/{course_id}/assignments/{assignment_id}/submissions/{user_id}",
            headers=headers,
        )
        return {"submission": body or {}}

    # -- Students -------------------------------------------------------------

    def _list_students(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        http, headers = self._http(credentials)
        path, query = _start(
            params,
            f"/courses/{course_id}/users",
            {"per_page": _per_page(params), "enrollment_type[]": "student"},
        )
        students, next_url = self._paged_get(http, path, headers, query)
        return {"students": students, "next_page_url": next_url}

    # -- Announcements --------------------------------------------------------

    def _list_announcements(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        http, headers = self._http(credentials)
        path, query = _start(
            params,
            "/announcements",
            {
                "per_page": _per_page(params),
                "context_codes[]": f"course_{course_id}",
            },
        )
        if params.get("start_date"):
            query["start_date"] = str(params["start_date"])
        if params.get("end_date"):
            query["end_date"] = str(params["end_date"])
        announcements, next_url = self._paged_get(http, path, headers, query)
        return {"announcements": announcements, "next_page_url": next_url}

    # -- Modules --------------------------------------------------------------

    def _list_modules(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        http, headers = self._http(credentials)
        path, query = _start(
            params,
            f"/courses/{course_id}/modules",
            {"per_page": _per_page(params)},
        )
        modules, next_url = self._paged_get(http, path, headers, query)
        return {"modules": modules, "next_page_url": next_url}

    # -- Grades (enrollments) -------------------------------------------------

    def _list_grades(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        http, headers = self._http(credentials)
        path, query = _start(
            params,
            f"/courses/{course_id}/enrollments",
            {
                "per_page": _per_page(params),
                "type[]": "StudentEnrollment",
                "include[]": "current_grade",
            },
        )
        enrollments, next_url = self._paged_get(http, path, headers, query)
        return {"enrollments": enrollments, "next_page_url": next_url}

    # -- Quizzes --------------------------------------------------------------

    def _list_quizzes(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        http, headers = self._http(credentials)
        path, query = _start(
            params,
            f"/courses/{course_id}/quizzes",
            {"per_page": _per_page(params)},
        )
        quizzes, next_url = self._paged_get(http, path, headers, query)
        return {"quizzes": quizzes, "next_page_url": next_url}

    def _get_quiz(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        quiz_id = _seg(params, "quiz_id")
        http, headers = self._http(credentials)
        body = http.get_json(f"/courses/{course_id}/quizzes/{quiz_id}", headers=headers)
        return {"quiz": body or {}}

    # -- Users ----------------------------------------------------------------

    def _get_self(self, params: dict, credentials: dict) -> dict:
        return self._fetch(credentials, "/users/self", "user")

    def _get_user_profile(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        return self._fetch(credentials, f"/users/{user_id}/profile", "profile")

    def _list_course_users(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(params, ["search_term"])
        query.update(
            _arrays(params, ["enrollment_type", "enrollment_state", "include"])
        )
        return self._list(
            params, credentials, f"/courses/{course_id}/users", "users", query
        )

    def _get_course_user(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        user_id = _seg(params, "user_id")
        return self._fetch(credentials, f"/courses/{course_id}/users/{user_id}", "user")

    # -- Course management ----------------------------------------------------

    def _update_course(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        fields = _pick(
            params,
            [
                "name",
                "course_code",
                "start_at",
                "end_at",
                "syllabus_body",
                "public_description",
                "default_view",
                "is_public",
                "event",
            ],
        )
        body = {"course": _nonempty(fields)}
        return self._send(credentials, "PUT", f"/courses/{course_id}", "course", body)

    def _get_course_settings(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._fetch(credentials, f"/courses/{course_id}/settings", "settings")

    # -- Sections -------------------------------------------------------------

    def _list_sections(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/sections",
            "sections",
            _arrays(params, ["include"]),
        )

    def _get_section(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        section_id = _seg(params, "section_id")
        return self._fetch(
            credentials, f"/courses/{course_id}/sections/{section_id}", "section"
        )

    def _create_section(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "name")
        fields = _pick(
            params,
            ["name", "start_at", "end_at", "restrict_enrollments_to_section_dates"],
        )
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/sections",
            "section",
            {"course_section": fields},
        )

    # -- Enrollments ----------------------------------------------------------

    def _list_enrollments(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(params, ["user_id"])
        query.update(_arrays(params, ["type", "state", "include"]))
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/enrollments",
            "enrollments",
            query,
        )

    def _enroll_user(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "user_id")
        _required(params, "type")
        fields = _pick(
            params,
            [
                "user_id",
                "type",
                "enrollment_state",
                "course_section_id",
                "notify",
                "limit_privileges_to_course_section",
            ],
        )
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/enrollments",
            "enrollment",
            {"enrollment": fields},
        )

    def _remove_enrollment(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        enrollment_id = _seg(params, "enrollment_id")
        return self._send(
            credentials,
            "DELETE",
            f"/courses/{course_id}/enrollments/{enrollment_id}",
            "enrollment",
            query={"task": str(params.get("task") or "conclude")},
        )

    # -- Accounts -------------------------------------------------------------

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        return self._list(params, credentials, "/accounts", "accounts")

    def _get_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._fetch(credentials, f"/accounts/{account_id}", "account")

    # -- Groups ---------------------------------------------------------------

    def _list_my_groups(self, params: dict, credentials: dict) -> dict:
        return self._list(
            params,
            credentials,
            "/users/self/groups",
            "groups",
            _pick(params, ["context_type"]),
        )

    def _list_course_groups(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(params, credentials, f"/courses/{course_id}/groups", "groups")

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._fetch(credentials, f"/groups/{group_id}", "group")

    def _list_group_users(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._list(
            params,
            credentials,
            f"/groups/{group_id}/users",
            "users",
            _pick(params, ["search_term"]),
        )

    # -- Assignment writes ----------------------------------------------------

    def _create_assignment(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "name")
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/assignments",
            "assignment",
            {"assignment": _pick(params, _ASSIGNMENT_FIELDS)},
        )

    def _update_assignment(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        assignment_id = _seg(params, "assignment_id")
        fields = _nonempty(_pick(params, _ASSIGNMENT_FIELDS))
        return self._send(
            credentials,
            "PUT",
            f"/courses/{course_id}/assignments/{assignment_id}",
            "assignment",
            {"assignment": fields},
        )

    def _delete_assignment(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        assignment_id = _seg(params, "assignment_id")
        return self._send(
            credentials,
            "DELETE",
            f"/courses/{course_id}/assignments/{assignment_id}",
            "assignment",
        )

    def _list_assignment_groups(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = (
            {"include[]": "assignments"} if params.get("include_assignments") else {}
        )
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/assignment_groups",
            "assignment_groups",
            query,
        )

    # -- Submission writes ----------------------------------------------------

    def _grade_submission(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        assignment_id = _seg(params, "assignment_id")
        user_id = _seg(params, "user_id")
        body = {}
        submission = _pick(params, ["posted_grade", "excuse"])
        if submission:
            body["submission"] = submission
        if params.get("text_comment"):
            body["comment"] = {"text_comment": str(params["text_comment"])}
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide posted_grade, excuse, or text_comment"
            )
        return self._send(
            credentials,
            "PUT",
            f"/courses/{course_id}/assignments/{assignment_id}/submissions/{user_id}",
            "submission",
            body,
        )

    def _submit_assignment(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        assignment_id = _seg(params, "assignment_id")
        submission_type = _required(params, "submission_type")
        content_field = _SUBMISSION_CONTENT_FIELD.get(submission_type)
        if not content_field:
            raise ExecutionError(
                BAD_REQUEST, f"unsupported submission_type: {submission_type}"
            )
        submission = {
            "submission_type": submission_type,
            content_field: _required(params, content_field),
        }
        body = {"submission": submission}
        if params.get("text_comment"):
            body["comment"] = {"text_comment": str(params["text_comment"])}
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/assignments/{assignment_id}/submissions",
            "submission",
            body,
        )

    def _list_missing_submissions(self, params: dict, credentials: dict) -> dict:
        user_id = quote(str(params.get("user_id") or "self"), safe=":")
        if user_id in (".", ".."):
            raise ExecutionError(BAD_REQUEST, f"invalid user_id: {user_id!r}")
        query = _pick(params, ["filter"])
        query.update(_arrays(params, ["course_ids"]))
        return self._list(
            params,
            credentials,
            f"/users/{user_id}/missing_submissions",
            "submissions",
            query,
        )

    # -- Quiz writes ----------------------------------------------------------

    def _create_quiz(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "title")
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/quizzes",
            "quiz",
            {"quiz": _pick(params, _QUIZ_FIELDS)},
        )

    def _update_quiz(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        quiz_id = _seg(params, "quiz_id")
        fields = _nonempty(_pick(params, _QUIZ_FIELDS))
        return self._send(
            credentials,
            "PUT",
            f"/courses/{course_id}/quizzes/{quiz_id}",
            "quiz",
            {"quiz": fields},
        )

    def _delete_quiz(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        quiz_id = _seg(params, "quiz_id")
        return self._send(
            credentials, "DELETE", f"/courses/{course_id}/quizzes/{quiz_id}", "quiz"
        )

    def _list_quiz_submissions(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        quiz_id = _seg(params, "quiz_id")
        result = self._list(
            params,
            credentials,
            f"/courses/{course_id}/quizzes/{quiz_id}/submissions",
            "quiz_submissions",
        )
        return _unwrap(result, "quiz_submissions")

    # -- Rubrics --------------------------------------------------------------

    def _list_rubrics(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params, credentials, f"/courses/{course_id}/rubrics", "rubrics"
        )

    def _get_rubric(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        rubric_id = _seg(params, "rubric_id")
        return self._fetch(
            credentials,
            f"/courses/{course_id}/rubrics/{rubric_id}",
            "rubric",
            _pick(params, ["include"]) or None,
        )

    # -- Grading periods ------------------------------------------------------

    def _list_grading_periods(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        result = self._list(
            params,
            credentials,
            f"/courses/{course_id}/grading_periods",
            "grading_periods",
        )
        return _unwrap(result, "grading_periods")

    # -- Discussions ----------------------------------------------------------

    def _topic_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        topic_id = _seg(params, "topic_id")
        return f"/courses/{course_id}/discussion_topics/{topic_id}"

    def _list_discussion_topics(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(
            params, ["search_term", "scope", "order_by", "only_announcements"]
        )
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/discussion_topics",
            "discussion_topics",
            query,
        )

    def _get_discussion_topic(self, params: dict, credentials: dict) -> dict:
        return self._fetch(credentials, self._topic_path(params), "discussion_topic")

    def _get_discussion_view(self, params: dict, credentials: dict) -> dict:
        return self._fetch(credentials, f"{self._topic_path(params)}/view", "view")

    def _create_discussion_topic(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "title")
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/discussion_topics",
            "discussion_topic",
            _pick(params, _TOPIC_FIELDS),
        )

    def _create_announcement(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "title")
        _required(params, "message")
        body = _pick(params, ["title", "message", "delayed_post_at", "published"])
        body["is_announcement"] = True
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/discussion_topics",
            "announcement",
            body,
        )

    def _update_discussion_topic(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        fields = _nonempty(_pick(params, _TOPIC_FIELDS))
        return self._send(credentials, "PUT", path, "discussion_topic", fields)

    def _delete_discussion_topic(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        return self._send(credentials, "DELETE", path, "discussion_topic")

    def _list_discussion_entries(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        return self._list(params, credentials, f"{path}/entries", "entries")

    def _list_discussion_replies(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        entry_id = _seg(params, "entry_id")
        return self._list(
            params, credentials, f"{path}/entries/{entry_id}/replies", "replies"
        )

    def _post_discussion_entry(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        message = _required(params, "message")
        return self._send(
            credentials, "POST", f"{path}/entries", "entry", {"message": message}
        )

    def _reply_to_discussion_entry(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        entry_id = _seg(params, "entry_id")
        message = _required(params, "message")
        return self._send(
            credentials,
            "POST",
            f"{path}/entries/{entry_id}/replies",
            "reply",
            {"message": message},
        )

    # -- Pages ----------------------------------------------------------------

    def _page_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        page_url = _seg(params, "page_url")
        return f"/courses/{course_id}/pages/{page_url}"

    def _list_pages(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(params, ["search_term", "sort", "order", "published"])
        return self._list(
            params, credentials, f"/courses/{course_id}/pages", "pages", query
        )

    def _get_page(self, params: dict, credentials: dict) -> dict:
        return self._fetch(credentials, self._page_path(params), "page")

    def _create_page(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "title")
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/pages",
            "page",
            {"wiki_page": _pick(params, _PAGE_FIELDS)},
        )

    def _update_page(self, params: dict, credentials: dict) -> dict:
        path = self._page_path(params)
        fields = _nonempty(_pick(params, _PAGE_FIELDS))
        return self._send(credentials, "PUT", path, "page", {"wiki_page": fields})

    def _delete_page(self, params: dict, credentials: dict) -> dict:
        return self._send(credentials, "DELETE", self._page_path(params), "page")

    # -- Module writes and items ----------------------------------------------

    def _module_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        module_id = _seg(params, "module_id")
        return f"/courses/{course_id}/modules/{module_id}"

    def _get_module(self, params: dict, credentials: dict) -> dict:
        query = _arrays(params, ["include"]) or None
        return self._fetch(credentials, self._module_path(params), "module", query)

    def _list_module_items(self, params: dict, credentials: dict) -> dict:
        path = self._module_path(params)
        query = _pick(params, ["search_term"])
        query.update(_arrays(params, ["include"]))
        return self._list(params, credentials, f"{path}/items", "items", query)

    def _create_module(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "name")
        fields = _pick(params, _MODULE_FIELDS)
        fields.pop("published", None)
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/modules",
            "module",
            {"module": fields},
        )

    def _update_module(self, params: dict, credentials: dict) -> dict:
        path = self._module_path(params)
        fields = _nonempty(_pick(params, _MODULE_FIELDS))
        return self._send(credentials, "PUT", path, "module", {"module": fields})

    def _delete_module(self, params: dict, credentials: dict) -> dict:
        return self._send(credentials, "DELETE", self._module_path(params), "module")

    def _create_module_item(self, params: dict, credentials: dict) -> dict:
        path = self._module_path(params)
        _required(params, "type")
        fields = _pick(
            params,
            [
                "type",
                "content_id",
                "title",
                "position",
                "indent",
                "page_url",
                "external_url",
                "new_tab",
            ],
        )
        return self._send(
            credentials, "POST", f"{path}/items", "item", {"module_item": fields}
        )

    # -- Files ----------------------------------------------------------------

    def _list_course_files(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(params, ["search_term", "sort", "order"])
        query.update(_arrays(params, ["content_types"]))
        return self._list(
            params, credentials, f"/courses/{course_id}/files", "files", query
        )

    def _get_file(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        file_id = _seg(params, "file_id")
        return self._fetch(credentials, f"/courses/{course_id}/files/{file_id}", "file")

    def _list_course_folders(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params, credentials, f"/courses/{course_id}/folders", "folders"
        )

    def _delete_file(self, params: dict, credentials: dict) -> dict:
        file_id = self._file_check(params, credentials)
        return self._send(credentials, "DELETE", f"/files/{file_id}", "file")

    # -- Calendar -------------------------------------------------------------

    def _list_calendar_events(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params, ["type", "start_date", "end_date", "all_events", "undated"]
        )
        query.update(_arrays(params, ["context_codes"]))
        return self._list(params, credentials, "/calendar_events", "events", query)

    def _get_calendar_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        return self._fetch(credentials, f"/calendar_events/{event_id}", "event")

    def _create_calendar_event(self, params: dict, credentials: dict) -> dict:
        _required(params, "context_code")
        _required(params, "title")
        return self._send(
            credentials,
            "POST",
            "/calendar_events",
            "event",
            {"calendar_event": _pick(params, _EVENT_FIELDS)},
        )

    def _update_calendar_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        fields = _nonempty(_pick(params, _EVENT_FIELDS))
        return self._send(
            credentials,
            "PUT",
            f"/calendar_events/{event_id}",
            "event",
            {"calendar_event": fields},
        )

    def _delete_calendar_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        return self._send(
            credentials,
            "DELETE",
            f"/calendar_events/{event_id}",
            "event",
            query=_pick(params, ["cancel_reason"]) or None,
        )

    # -- Conversations --------------------------------------------------------

    def _list_conversations(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["scope"])
        query.update(_arrays(params, ["filter"]))
        return self._list(params, credentials, "/conversations", "conversations", query)

    def _get_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(params, "conversation_id")
        return self._fetch(
            credentials, f"/conversations/{conversation_id}", "conversation"
        )

    def _create_conversation(self, params: dict, credentials: dict) -> dict:
        recipients = _required(params, "recipients")
        if not isinstance(recipients, list):
            raise ExecutionError(BAD_REQUEST, "recipients must be a list of IDs")
        _required(params, "body")
        body = _pick(
            params,
            ["subject", "body", "context_code", "group_conversation", "force_new"],
        )
        body["recipients"] = [str(r) for r in recipients]
        http, headers = self._http(credentials)
        resp = http.request("POST", "/conversations", json=body, headers=headers)
        created = resp.json() if resp.content else []
        return {"conversations": created if isinstance(created, list) else [created]}

    def _add_conversation_message(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(params, "conversation_id")
        _required(params, "body")
        body = _pick(params, ["body"])
        if params.get("recipients"):
            body["recipients"] = [str(r) for r in params["recipients"]]
        return self._send(
            credentials,
            "POST",
            f"/conversations/{conversation_id}/add_message",
            "conversation",
            body,
        )

    def _update_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(params, "conversation_id")
        fields = _nonempty(_pick(params, ["workflow_state", "starred", "subscribed"]))
        return self._send(
            credentials,
            "PUT",
            f"/conversations/{conversation_id}",
            "conversation",
            {"conversation": fields},
        )

    def _delete_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(params, "conversation_id")
        return self._send(
            credentials, "DELETE", f"/conversations/{conversation_id}", "conversation"
        )

    # -- Planner --------------------------------------------------------------

    def _list_planner_items(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["start_date", "end_date", "filter"])
        query.update(_arrays(params, ["context_codes"]))
        return self._list(params, credentials, "/planner/items", "items", query)

    def _list_todo_items(self, params: dict, credentials: dict) -> dict:
        return self._list(
            params,
            credentials,
            "/users/self/todo",
            "todo",
            _arrays(params, ["include"]),
        )

    def _list_upcoming_events(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        body = http.get_json("/users/self/upcoming_events", headers=headers)
        return {"events": body or []}

    # -- Shared shapes --------------------------------------------------------

    def _in_course(self, credentials: dict, path: str) -> None:
        """Bare-ID Canvas routes ignore the course; this course-scoped GET 404s
        unless the resource belongs to course_id, keeping the allowlist real."""
        self._fetch(credentials, path, "checked")

    def _toggle(self, credentials: dict, on: Any, path: str, key: str) -> dict:
        method = "PUT" if on in (None, True) else "DELETE"
        return self._send(credentials, method, path, key)

    # -- Course lifecycle and settings ----------------------------------------

    def _create_course(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        _required(params, "name")
        body = {"course": _pick(params, _COURSE_FIELDS)}
        body.update(_pick(params, ["enroll_me", "offer"]))
        return self._send(
            credentials, "POST", f"/accounts/{account_id}/courses", "course", body
        )

    def _delete_course(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        event = _required(params, "event")
        if event not in ("delete", "conclude"):
            raise ExecutionError(BAD_REQUEST, "event must be delete or conclude")
        return self._send(
            credentials,
            "DELETE",
            f"/courses/{course_id}",
            "result",
            query={"event": event},
        )

    def _update_course_settings(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        fields = _nonempty(_pick(params, _COURSE_SETTING_FIELDS))
        return self._send(
            credentials, "PUT", f"/courses/{course_id}/settings", "settings", fields
        )

    def _reset_course_content(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._send(
            credentials, "POST", f"/courses/{course_id}/reset_content", "course"
        )

    def _list_course_activity_stream(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params, credentials, f"/courses/{course_id}/activity_stream", "items"
        )

    def _list_course_todo(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(params, credentials, f"/courses/{course_id}/todo", "todo")

    def _get_course_permissions(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._fetch(
            credentials,
            f"/courses/{course_id}/permissions",
            "permissions",
            _arrays(params, ["permissions"]) or None,
        )

    def _list_course_tabs(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(params, credentials, f"/courses/{course_id}/tabs", "tabs")

    def _update_course_tab(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        tab_id = _seg(params, "tab_id")
        fields = _nonempty(_pick(params, ["position", "hidden"]))
        return self._send(
            credentials, "PUT", f"/courses/{course_id}/tabs/{tab_id}", "tab", fields
        )

    def _get_late_policy(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        result = self._fetch(
            credentials, f"/courses/{course_id}/late_policy", "late_policy"
        )
        return _lift(result, "late_policy", "late_policy")

    def _update_late_policy(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        path = f"/courses/{course_id}/late_policy"
        body = {"late_policy": _nonempty(_pick(params, _LATE_POLICY_FIELDS))}
        try:
            self._send(credentials, "PATCH", path, "late_policy", body)
        except ExecutionError as err:
            if err.code != NOT_FOUND:
                raise
            result = self._send(credentials, "POST", path, "late_policy", body)
            return _lift(result, "late_policy", "late_policy")
        # PATCH succeeds with an empty body, so read the policy back.
        return self._get_late_policy(params, credentials)

    def _list_effective_due_dates(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._fetch(
            credentials,
            f"/courses/{course_id}/effective_due_dates",
            "due_dates",
            _arrays(params, ["assignment_ids"]) or None,
        )

    def _list_course_features(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params, credentials, f"/courses/{course_id}/features", "features"
        )

    def _set_course_feature(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        feature = _seg(params, "feature")
        return self._send(
            credentials,
            "PUT",
            f"/courses/{course_id}/features/flags/{feature}",
            "feature_flag",
            {"state": _required(params, "state")},
        )

    def _list_user_courses(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _pick(params, ["enrollment_state", "state"])
        query.update(_arrays(params, ["include"]))
        return self._list(
            params, credentials, f"/users/{user_id}/courses", "courses", query
        )

    def _search_course_catalog(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["search", "public_only", "open_enrollment_only"])
        return self._list(params, credentials, "/search/all_courses", "courses", query)

    # -- Section writes -------------------------------------------------------

    def _section_check(self, params: dict, credentials: dict) -> str:
        course_id = _seg(params, "course_id")
        section_id = _seg(params, "section_id")
        self._in_course(credentials, f"/courses/{course_id}/sections/{section_id}")
        return f"/sections/{section_id}"

    def _update_section(self, params: dict, credentials: dict) -> dict:
        fields = _nonempty(_pick(params, _SECTION_FIELDS))
        path = self._section_check(params, credentials)
        return self._send(
            credentials, "PUT", path, "section", {"course_section": fields}
        )

    def _delete_section(self, params: dict, credentials: dict) -> dict:
        path = self._section_check(params, credentials)
        return self._send(credentials, "DELETE", path, "section")

    def _crosslist_section(self, params: dict, credentials: dict) -> dict:
        new_course_id = _seg(params, "new_course_id")
        path = self._section_check(params, credentials)
        return self._send(
            credentials, "POST", f"{path}/crosslist/{new_course_id}", "section"
        )

    def _uncrosslist_section(self, params: dict, credentials: dict) -> dict:
        path = self._section_check(params, credentials)
        return self._send(credentials, "DELETE", f"{path}/crosslist", "section")

    def _list_section_enrollments(self, params: dict, credentials: dict) -> dict:
        path = self._section_check(params, credentials)
        query = _arrays(params, ["type", "state", "include"])
        return self._list(
            params, credentials, f"{path}/enrollments", "enrollments", query
        )

    # -- Enrollment lifecycle -------------------------------------------------

    def _enrollment_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        enrollment_id = _seg(params, "enrollment_id")
        return f"/courses/{course_id}/enrollments/{enrollment_id}"

    def _list_user_enrollments(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _arrays(params, ["type", "state", "include"])
        return self._list(
            params, credentials, f"/users/{user_id}/enrollments", "enrollments", query
        )

    def _accept_enrollment(self, params: dict, credentials: dict) -> dict:
        path = self._enrollment_path(params)
        return self._send(credentials, "POST", f"{path}/accept", "result")

    def _reject_enrollment(self, params: dict, credentials: dict) -> dict:
        path = self._enrollment_path(params)
        return self._send(credentials, "POST", f"{path}/reject", "result")

    def _reactivate_enrollment(self, params: dict, credentials: dict) -> dict:
        path = self._enrollment_path(params)
        return self._send(credentials, "PUT", f"{path}/reactivate", "enrollment")

    def _set_last_attended(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        user_id = _seg(params, "user_id")
        return self._send(
            credentials,
            "PUT",
            f"/courses/{course_id}/users/{user_id}/last_attended",
            "result",
            {"date": _required(params, "date")},
        )

    # -- User management ------------------------------------------------------

    def _list_account_users(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        query = _pick(params, ["search_term", "enrollment_type", "sort", "order"])
        return self._list(
            params, credentials, f"/accounts/{account_id}/users", "users", query
        )

    def _create_user(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        _required(params, "name")
        _required(params, "unique_id")
        body = {
            "user": _pick(params, _USER_FIELDS + ["skip_registration"]),
            "pseudonym": _pick(
                params, ["unique_id", "sis_user_id", "send_confirmation"]
            ),
        }
        return self._send(
            credentials, "POST", f"/accounts/{account_id}/users", "user", body
        )

    def _update_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        fields = _nonempty(
            _pick(params, _USER_FIELDS + ["email", "bio", "pronouns", "title"])
        )
        return self._send(
            credentials, "PUT", f"/users/{user_id}", "user", {"user": fields}
        )

    def _list_page_views(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _pick(params, ["start_time", "end_time"])
        return self._list(
            params, credentials, f"/users/{user_id}/page_views", "page_views", query
        )

    def _list_activity_stream(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["only_active_courses"])
        return self._list(
            params, credentials, "/users/self/activity_stream", "items", query
        )

    def _get_activity_stream_summary(self, params: dict, credentials: dict) -> dict:
        return self._fetch(
            credentials, "/users/self/activity_stream/summary", "summary"
        )

    def _list_recent_history(self, params: dict, credentials: dict) -> dict:
        return self._list(params, credentials, "/users/self/history", "history")

    def _list_observees(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        return self._list(
            params,
            credentials,
            f"/users/{user_id}/observees",
            "observees",
            _arrays(params, ["include"]),
        )

    def _add_observee(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        observee_id = _seg(params, "observee_id")
        return self._send(
            credentials, "PUT", f"/users/{user_id}/observees/{observee_id}", "observee"
        )

    def _remove_observee(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        observee_id = _seg(params, "observee_id")
        return self._send(
            credentials,
            "DELETE",
            f"/users/{user_id}/observees/{observee_id}",
            "observee",
        )

    def _list_communication_channels(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        return self._list(
            params, credentials, f"/users/{user_id}/communication_channels", "channels"
        )

    def _create_communication_channel(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        _required(params, "address")
        if params.get("type") not in ("email", "sms"):
            raise ExecutionError(BAD_REQUEST, "type must be email or sms")
        body = {"communication_channel": _pick(params, ["address", "type"])}
        body.update(_pick(params, ["skip_confirmation"]))
        return self._send(
            credentials,
            "POST",
            f"/users/{user_id}/communication_channels",
            "channel",
            body,
        )

    def _delete_communication_channel(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        channel_id = _seg(params, "channel_id")
        return self._send(
            credentials,
            "DELETE",
            f"/users/{user_id}/communication_channels/{channel_id}",
            "channel",
        )

    def _list_notification_preferences(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        channel_id = _seg(params, "channel_id")
        result = self._fetch(
            credentials,
            f"/users/{user_id}/communication_channels/{channel_id}/notification_preferences",
            "notification_preferences",
        )
        return _lift(result, "notification_preferences", "notification_preferences")

    def _update_notification_preference(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        notification = _seg(params, "notification")
        frequency = _required(params, "frequency")
        result = self._send(
            credentials,
            "PUT",
            f"/users/self/communication_channels/{channel_id}"
            f"/notification_preferences/{notification}",
            "notification_preferences",
            {"notification_preferences": {"frequency": frequency}},
        )
        return _lift(result, "notification_preferences", "notification_preferences")

    # -- Account administration -----------------------------------------------

    def _update_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        fields = _nonempty(_pick(params, _ACCOUNT_FIELDS))
        return self._send(
            credentials,
            "PUT",
            f"/accounts/{account_id}",
            "account",
            {"account": fields},
        )

    def _list_sub_accounts(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._list(
            params,
            credentials,
            f"/accounts/{account_id}/sub_accounts",
            "accounts",
            _pick(params, ["recursive"]),
        )

    def _create_sub_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        _required(params, "name")
        fields = _pick(params, _ACCOUNT_FIELDS + ["sis_account_id"])
        return self._send(
            credentials,
            "POST",
            f"/accounts/{account_id}/sub_accounts",
            "account",
            {"account": fields},
        )

    def _list_account_courses(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        query = _pick(
            params,
            [
                "search_term",
                "enrollment_term_id",
                "published",
                "completed",
                "blueprint",
                "with_enrollments",
                "sort",
                "order",
            ],
        )
        query.update(_arrays(params, ["state", "include"]))
        return self._list(
            params, credentials, f"/accounts/{account_id}/courses", "courses", query
        )

    def _list_enrollment_terms(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        result = self._list(
            params,
            credentials,
            f"/accounts/{account_id}/terms",
            "enrollment_terms",
            _arrays(params, ["workflow_state"]),
        )
        return _unwrap(result, "enrollment_terms")

    def _create_enrollment_term(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        _required(params, "name")
        return self._send(
            credentials,
            "POST",
            f"/accounts/{account_id}/terms",
            "enrollment_term",
            {"enrollment_term": _pick(params, _TERM_FIELDS)},
        )

    def _update_enrollment_term(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        term_id = _seg(params, "term_id")
        fields = _nonempty(_pick(params, _TERM_FIELDS))
        return self._send(
            credentials,
            "PUT",
            f"/accounts/{account_id}/terms/{term_id}",
            "enrollment_term",
            {"enrollment_term": fields},
        )

    def _delete_enrollment_term(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        term_id = _seg(params, "term_id")
        return self._send(
            credentials,
            "DELETE",
            f"/accounts/{account_id}/terms/{term_id}",
            "enrollment_term",
        )

    def _list_account_admins(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._list(
            params,
            credentials,
            f"/accounts/{account_id}/admins",
            "admins",
            _arrays(params, ["user_id"]),
        )

    def _add_account_admin(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        _required(params, "user_id")
        body = _pick(params, ["user_id", "role_id", "send_confirmation"])
        return self._send(
            credentials, "POST", f"/accounts/{account_id}/admins", "admin", body
        )

    def _remove_account_admin(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        user_id = _seg(params, "user_id")
        return self._send(
            credentials,
            "DELETE",
            f"/accounts/{account_id}/admins/{user_id}",
            "admin",
            query=_pick(params, ["role_id"]) or None,
        )

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        query = _pick(params, ["show_inherited"])
        query.update(_arrays(params, ["state"]))
        return self._list(
            params, credentials, f"/accounts/{account_id}/roles", "roles", query
        )

    def _get_role(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        role_id = _seg(params, "role_id")
        return self._fetch(
            credentials, f"/accounts/{account_id}/roles/{role_id}", "role"
        )

    def _create_role(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        _required(params, "label")
        body = _pick(params, ["label", "base_role_type"])
        if params.get("permissions"):
            body["permissions"] = _role_permissions(params["permissions"])
        return self._send(
            credentials, "POST", f"/accounts/{account_id}/roles", "role", body
        )

    def _update_role(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        role_id = _seg(params, "role_id")
        body = _pick(params, ["label"])
        if params.get("permissions"):
            body["permissions"] = _role_permissions(params["permissions"])
        return self._send(
            credentials,
            "PUT",
            f"/accounts/{account_id}/roles/{role_id}",
            "role",
            _nonempty(body),
        )

    def _deactivate_role(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        role_id = _seg(params, "role_id")
        return self._send(
            credentials, "DELETE", f"/accounts/{account_id}/roles/{role_id}", "role"
        )

    def _list_account_notifications(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._list(
            params,
            credentials,
            f"/accounts/{account_id}/account_notifications",
            "notifications",
            _pick(params, ["include_past"]),
        )

    def _create_account_notification(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        for name in ("subject", "message", "start_at", "end_at"):
            _required(params, name)
        return self._send(
            credentials,
            "POST",
            f"/accounts/{account_id}/account_notifications",
            "notification",
            {"account_notification": _pick(params, _NOTICE_FIELDS)},
        )

    def _update_account_notification(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        notification_id = _seg(params, "notification_id")
        fields = _nonempty(_pick(params, _NOTICE_FIELDS))
        return self._send(
            credentials,
            "PUT",
            f"/accounts/{account_id}/account_notifications/{notification_id}",
            "notification",
            {"account_notification": fields},
        )

    def _close_account_notification(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        notification_id = _seg(params, "notification_id")
        return self._send(
            credentials,
            "DELETE",
            f"/accounts/{account_id}/account_notifications/{notification_id}",
            "notification",
        )

    def _list_account_reports(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._list(
            params, credentials, f"/accounts/{account_id}/reports", "reports"
        )

    def _start_account_report(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        report = _seg(params, "report")
        body = {"parameters": params.get("parameters") or {}}
        return self._send(
            credentials,
            "POST",
            f"/accounts/{account_id}/reports/{report}",
            "report",
            body,
        )

    def _list_account_report_runs(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        report = _seg(params, "report")
        return self._list(
            params, credentials, f"/accounts/{account_id}/reports/{report}", "reports"
        )

    def _get_account_report(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        report = _seg(params, "report")
        report_id = _seg(params, "report_id")
        return self._fetch(
            credentials,
            f"/accounts/{account_id}/reports/{report}/{report_id}",
            "report",
        )

    def _delete_account_report(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        report = _seg(params, "report")
        report_id = _seg(params, "report_id")
        return self._send(
            credentials,
            "DELETE",
            f"/accounts/{account_id}/reports/{report}/{report_id}",
            "report",
        )

    def _list_account_calendars(self, params: dict, credentials: dict) -> dict:
        result = self._list(
            params,
            credentials,
            "/account_calendars",
            "account_calendars",
            _pick(params, ["search_term"]),
        )
        return _unwrap(result, "account_calendars")

    # -- Blueprint courses ----------------------------------------------------

    def _blueprint_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        return f"/courses/{course_id}/blueprint_templates/default"

    def _get_blueprint_template(self, params: dict, credentials: dict) -> dict:
        return self._fetch(credentials, self._blueprint_path(params), "template")

    def _list_blueprint_associations(self, params: dict, credentials: dict) -> dict:
        path = self._blueprint_path(params)
        return self._list(params, credentials, f"{path}/associated_courses", "courses")

    def _update_blueprint_associations(self, params: dict, credentials: dict) -> dict:
        path = self._blueprint_path(params)
        body = _nonempty(
            {
                k: [str(v) for v in params[k]]
                for k in ("course_ids_to_add", "course_ids_to_remove")
                if params.get(k)
            }
        )
        return self._send(
            credentials, "PUT", f"{path}/update_associations", "result", body
        )

    def _sync_blueprint(self, params: dict, credentials: dict) -> dict:
        path = self._blueprint_path(params)
        body = _pick(params, ["comment", "send_notification", "copy_settings"])
        return self._send(credentials, "POST", f"{path}/migrations", "migration", body)

    def _list_blueprint_migrations(self, params: dict, credentials: dict) -> dict:
        path = self._blueprint_path(params)
        return self._list(params, credentials, f"{path}/migrations", "migrations")

    # -- Assignment overrides, groups, and extras -----------------------------

    def _assignment_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        assignment_id = _seg(params, "assignment_id")
        return f"/courses/{course_id}/assignments/{assignment_id}"

    def _list_assignment_overrides(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        return self._list(params, credentials, f"{path}/overrides", "overrides")

    def _get_assignment_override(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        override_id = _seg(params, "override_id")
        return self._fetch(credentials, f"{path}/overrides/{override_id}", "override")

    def _create_assignment_override(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        fields = _override_fields(params)
        if not any(
            k in fields for k in ("student_ids", "course_section_id", "group_id")
        ):
            raise ExecutionError(
                BAD_REQUEST, "provide student_ids, course_section_id, or group_id"
            )
        return self._send(
            credentials,
            "POST",
            f"{path}/overrides",
            "override",
            {"assignment_override": fields},
        )

    def _update_assignment_override(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        override_id = _seg(params, "override_id")
        fields = _nonempty(_override_fields(params))
        return self._send(
            credentials,
            "PUT",
            f"{path}/overrides/{override_id}",
            "override",
            {"assignment_override": fields},
        )

    def _delete_assignment_override(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        override_id = _seg(params, "override_id")
        return self._send(
            credentials, "DELETE", f"{path}/overrides/{override_id}", "override"
        )

    def _duplicate_assignment(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        return self._send(credentials, "POST", f"{path}/duplicate", "assignment")

    def _list_user_assignments(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        course_id = _seg(params, "course_id")
        query = _pick(params, ["bucket"])
        return self._list(
            params,
            credentials,
            f"/users/{user_id}/courses/{course_id}/assignments",
            "assignments",
            query,
        )

    def _bulk_update_assignment_dates(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        rows = _required(params, "assignments")
        if not isinstance(rows, list):
            raise ExecutionError(BAD_REQUEST, "assignments must be a list")
        body = []
        for row in rows:
            if not isinstance(row, dict) or not row.get("id"):
                raise ExecutionError(BAD_REQUEST, "each assignment needs an id")
            dates = _pick(row, ["due_at", "unlock_at", "lock_at"])
            body.append({"id": str(row["id"]), "all_dates": [{"base": True, **dates}]})
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/courses/{course_id}/assignments/bulk_update",
            json=body,
            headers=headers,
        )
        return {"progress": (resp.json() if resp.content else None) or {}}

    def _create_assignment_extensions(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        rows = _extension_rows(params, ["user_id", "extra_attempts"])
        result = self._send(
            credentials,
            "POST",
            f"{path}/extensions",
            "extensions",
            {"assignment_extensions": rows},
        )
        return _lift(result, "extensions", "assignment_extensions")

    def _get_assignment_score_statistics(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        return self._fetch(credentials, f"{path}/statistics", "statistics")

    def _get_assignment_group(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        group_id = _seg(params, "assignment_group_id")
        return self._fetch(
            credentials,
            f"/courses/{course_id}/assignment_groups/{group_id}",
            "assignment_group",
            _arrays(params, ["include"]) or None,
        )

    def _create_assignment_group(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "name")
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/assignment_groups",
            "assignment_group",
            _assignment_group_fields(params),
        )

    def _update_assignment_group(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        group_id = _seg(params, "assignment_group_id")
        return self._send(
            credentials,
            "PUT",
            f"/courses/{course_id}/assignment_groups/{group_id}",
            "assignment_group",
            _nonempty(_assignment_group_fields(params)),
        )

    def _delete_assignment_group(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        group_id = _seg(params, "assignment_group_id")
        return self._send(
            credentials,
            "DELETE",
            f"/courses/{course_id}/assignment_groups/{group_id}",
            "assignment_group",
            query=_pick(params, ["move_assignments_to"]) or None,
        )

    # -- Submissions across a course ------------------------------------------

    def _list_course_submissions(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(
            params, ["grouped", "workflow_state", "enrollment_state", "graded_since"]
        )
        query.update(_arrays(params, ["student_ids", "assignment_ids", "include"]))
        if "student_ids[]" not in query:
            query["student_ids[]"] = "all"
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/students/submissions",
            "submissions",
            query,
        )

    def _bulk_grade_submissions(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        grades = _required(params, "grades")
        if not isinstance(grades, dict):
            raise ExecutionError(BAD_REQUEST, "grades must map user IDs to grades")
        grade_data = {
            str(user_id): _nonempty(
                _pick(entry or {}, ["posted_grade", "excuse", "text_comment"])
            )
            for user_id, entry in grades.items()
        }
        return self._send(
            credentials,
            "POST",
            f"{path}/submissions/update_grades",
            "progress",
            {"grade_data": grade_data},
        )

    def _get_submission_summary(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        return self._fetch(credentials, f"{path}/submission_summary", "summary")

    def _list_gradeable_students(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        return self._list(params, credentials, f"{path}/gradeable_students", "students")

    def _set_submission_read(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        user_id = _seg(params, "user_id")
        return self._toggle(
            credentials,
            params.get("read"),
            f"{path}/submissions/{user_id}/read",
            "result",
        )

    def _update_submission_comment(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        user_id = _seg(params, "user_id")
        comment_id = _seg(params, "comment_id")
        text = _required(params, "text_comment")
        return self._send(
            credentials,
            "PUT",
            f"{path}/submissions/{user_id}/comments/{comment_id}",
            "comment",
            {"comment": {"text_comment": text}},
        )

    def _delete_submission_comment(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        user_id = _seg(params, "user_id")
        comment_id = _seg(params, "comment_id")
        return self._send(
            credentials,
            "DELETE",
            f"{path}/submissions/{user_id}/comments/{comment_id}",
            "comment",
        )

    # -- Peer reviews ---------------------------------------------------------

    def _list_peer_reviews(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        return self._list(
            params,
            credentials,
            f"{path}/peer_reviews",
            "peer_reviews",
            _arrays(params, ["include"]),
        )

    def _create_peer_review(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        submission_id = _seg(params, "submission_id")
        reviewer = _required(params, "user_id")
        return self._send(
            credentials,
            "POST",
            f"{path}/submissions/{submission_id}/peer_reviews",
            "peer_review",
            {"user_id": str(reviewer)},
        )

    def _delete_peer_review(self, params: dict, credentials: dict) -> dict:
        path = self._assignment_path(params)
        submission_id = _seg(params, "submission_id")
        reviewer = _required(params, "user_id")
        return self._send(
            credentials,
            "DELETE",
            f"{path}/submissions/{submission_id}/peer_reviews",
            "peer_review",
            query={"user_id": str(reviewer)},
        )

    # -- Rubric writes --------------------------------------------------------

    def _create_rubric(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "title")
        _required(params, "criteria")
        result = self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/rubrics",
            "rubric",
            _rubric_body(params),
        )
        return _rubric_result(result)

    def _update_rubric(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        rubric_id = _seg(params, "rubric_id")
        body = _rubric_body(params)
        _nonempty(body.get("rubric") or {})
        result = self._send(
            credentials,
            "PUT",
            f"/courses/{course_id}/rubrics/{rubric_id}",
            "rubric",
            body,
        )
        return _rubric_result(result)

    def _delete_rubric(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        rubric_id = _seg(params, "rubric_id")
        return self._send(
            credentials, "DELETE", f"/courses/{course_id}/rubrics/{rubric_id}", "rubric"
        )

    # -- Classic quiz internals -----------------------------------------------

    def _quiz_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        quiz_id = _seg(params, "quiz_id")
        return f"/courses/{course_id}/quizzes/{quiz_id}"

    def _get_quiz_submission(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        submission_id = _seg(params, "submission_id")
        result = self._fetch(
            credentials, f"{path}/submissions/{submission_id}", "quiz_submission"
        )
        return _first(
            _lift(result, "quiz_submission", "quiz_submissions"), "quiz_submission"
        )

    def _list_quiz_submission_events(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        submission_id = _seg(params, "submission_id")
        result = self._list(
            params,
            credentials,
            f"{path}/submissions/{submission_id}/events",
            "quiz_submission_events",
        )
        return _unwrap(result, "quiz_submission_events")

    def _list_quiz_questions(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        return self._list(params, credentials, f"{path}/questions", "questions")

    def _get_quiz_question(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        question_id = _seg(params, "question_id")
        return self._fetch(credentials, f"{path}/questions/{question_id}", "question")

    def _create_quiz_question(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        _required(params, "question_text")
        return self._send(
            credentials,
            "POST",
            f"{path}/questions",
            "question",
            {"question": _question_fields(params)},
        )

    def _update_quiz_question(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        question_id = _seg(params, "question_id")
        return self._send(
            credentials,
            "PUT",
            f"{path}/questions/{question_id}",
            "question",
            {"question": _nonempty(_question_fields(params))},
        )

    def _delete_quiz_question(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        question_id = _seg(params, "question_id")
        return self._send(
            credentials, "DELETE", f"{path}/questions/{question_id}", "question"
        )

    def _get_quiz_group(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        group_id = _seg(params, "quiz_group_id")
        return self._fetch(credentials, f"{path}/groups/{group_id}", "quiz_group")

    def _create_quiz_group(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        _required(params, "name")
        result = self._send(
            credentials,
            "POST",
            f"{path}/groups",
            "quiz_group",
            {"quiz_groups": [_pick(params, _QUIZ_GROUP_FIELDS)]},
        )
        return _first(_lift(result, "quiz_group", "quiz_groups"), "quiz_group")

    def _update_quiz_group(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        group_id = _seg(params, "quiz_group_id")
        fields = _nonempty(_pick(params, _QUIZ_GROUP_FIELDS))
        result = self._send(
            credentials,
            "PUT",
            f"{path}/groups/{group_id}",
            "quiz_group",
            {"quiz_groups": [fields]},
        )
        return _first(_lift(result, "quiz_group", "quiz_groups"), "quiz_group")

    def _delete_quiz_group(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        group_id = _seg(params, "quiz_group_id")
        return self._send(
            credentials, "DELETE", f"{path}/groups/{group_id}", "quiz_group"
        )

    def _list_quiz_reports(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        return self._list(
            params,
            credentials,
            f"{path}/reports",
            "reports",
            _pick(params, ["includes_all_versions"]),
        )

    def _get_quiz_report(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        report_id = _seg(params, "report_id")
        return self._fetch(credentials, f"{path}/reports/{report_id}", "report")

    def _create_quiz_report(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        _required(params, "report_type")
        return self._send(
            credentials,
            "POST",
            f"{path}/reports",
            "report",
            {"quiz_report": _pick(params, ["report_type", "includes_all_versions"])},
        )

    def _get_quiz_statistics(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        result = self._fetch(
            credentials,
            f"{path}/statistics",
            "quiz_statistics",
            _pick(params, ["all_versions"]) or None,
        )
        return _lift(result, "quiz_statistics", "quiz_statistics")

    def _create_quiz_extensions(self, params: dict, credentials: dict) -> dict:
        path = self._quiz_path(params)
        rows = _extension_rows(
            params,
            [
                "user_id",
                "extra_attempts",
                "extra_time",
                "manually_unlocked",
                "extend_from_now",
                "extend_from_end_at",
            ],
        )
        result = self._send(
            credentials,
            "POST",
            f"{path}/extensions",
            "extensions",
            {"quiz_extensions": rows},
        )
        return _lift(result, "extensions", "quiz_extensions")

    # -- New Quizzes (/api/quiz/v1) -------------------------------------------

    def _new_quiz_url(self, params: dict, credentials: dict, suffix: str = "") -> str:
        course_id = _seg(params, "course_id")
        root = _root(credentials)
        return f"{root}/api/quiz/v1/courses/{course_id}/quizzes{suffix}"

    def _new_quiz_item_url(
        self, params: dict, credentials: dict, suffix: str = ""
    ) -> str:
        quiz_id = _seg(params, "quiz_id")
        return self._new_quiz_url(params, credentials, f"/{quiz_id}/items{suffix}")

    def _list_new_quizzes(self, params: dict, credentials: dict) -> dict:
        url = self._new_quiz_url(params, credentials)
        return self._list(params, credentials, url, "quizzes")

    def _get_new_quiz(self, params: dict, credentials: dict) -> dict:
        quiz_id = _seg(params, "quiz_id")
        url = self._new_quiz_url(params, credentials, f"/{quiz_id}")
        return self._fetch(credentials, url, "quiz")

    def _create_new_quiz(self, params: dict, credentials: dict) -> dict:
        _required(params, "title")
        url = self._new_quiz_url(params, credentials)
        return self._send(
            credentials, "POST", url, "quiz", {"quiz": _pick(params, _NEW_QUIZ_FIELDS)}
        )

    def _update_new_quiz(self, params: dict, credentials: dict) -> dict:
        quiz_id = _seg(params, "quiz_id")
        url = self._new_quiz_url(params, credentials, f"/{quiz_id}")
        fields = _nonempty(_pick(params, _NEW_QUIZ_FIELDS))
        return self._send(credentials, "PATCH", url, "quiz", {"quiz": fields})

    def _delete_new_quiz(self, params: dict, credentials: dict) -> dict:
        quiz_id = _seg(params, "quiz_id")
        url = self._new_quiz_url(params, credentials, f"/{quiz_id}")
        return self._send(credentials, "DELETE", url, "quiz")

    def _list_new_quiz_items(self, params: dict, credentials: dict) -> dict:
        url = self._new_quiz_item_url(params, credentials)
        return self._list(params, credentials, url, "items")

    def _get_new_quiz_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "item_id")
        url = self._new_quiz_item_url(params, credentials, f"/{item_id}")
        return self._fetch(credentials, url, "item")

    def _create_new_quiz_item(self, params: dict, credentials: dict) -> dict:
        _required(params, "item_body")
        _required(params, "interaction_type_slug")
        url = self._new_quiz_item_url(params, credentials)
        return self._send(credentials, "POST", url, "item", _new_quiz_item_body(params))

    def _update_new_quiz_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "item_id")
        url = self._new_quiz_item_url(params, credentials, f"/{item_id}")
        body = _new_quiz_item_body(params)
        _nonempty(body["item"])
        return self._send(credentials, "PATCH", url, "item", body)

    def _delete_new_quiz_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "item_id")
        url = self._new_quiz_item_url(params, credentials, f"/{item_id}")
        return self._send(credentials, "DELETE", url, "item")

    # -- Grading setup and history --------------------------------------------

    def _list_grading_standards(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/grading_standards",
            "grading_standards",
        )

    def _get_grading_standard(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        standard_id = _seg(params, "grading_standard_id")
        return self._fetch(
            credentials,
            f"/courses/{course_id}/grading_standards/{standard_id}",
            "grading_standard",
        )

    def _create_grading_standard(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "title")
        scheme = _required(params, "grading_scheme")
        if not isinstance(scheme, list):
            raise ExecutionError(BAD_REQUEST, "grading_scheme must be a list")
        body = _pick(params, ["title", "points_based", "scaling_factor"])
        body["grading_scheme_entry"] = [_pick(row, ["name", "value"]) for row in scheme]
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/grading_standards",
            "grading_standard",
            body,
        )

    def _column_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        column_id = _seg(params, "column_id")
        return f"/courses/{course_id}/custom_gradebook_columns/{column_id}"

    def _list_custom_columns(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/custom_gradebook_columns",
            "columns",
            _pick(params, ["include_hidden"]),
        )

    def _create_custom_column(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "title")
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/custom_gradebook_columns",
            "column",
            {"column": _pick(params, _COLUMN_FIELDS)},
        )

    def _update_custom_column(self, params: dict, credentials: dict) -> dict:
        fields = _nonempty(_pick(params, _COLUMN_FIELDS))
        return self._send(
            credentials, "PUT", self._column_path(params), "column", {"column": fields}
        )

    def _delete_custom_column(self, params: dict, credentials: dict) -> dict:
        return self._send(credentials, "DELETE", self._column_path(params), "column")

    def _list_custom_column_data(self, params: dict, credentials: dict) -> dict:
        path = self._column_path(params)
        return self._list(
            params,
            credentials,
            f"{path}/data",
            "data",
            _pick(params, ["include_hidden"]),
        )

    def _update_custom_column_entry(self, params: dict, credentials: dict) -> dict:
        path = self._column_path(params)
        user_id = _seg(params, "user_id")
        content = params.get("content")
        if content is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: content")
        return self._send(
            credentials,
            "PUT",
            f"{path}/data/{user_id}",
            "entry",
            {"column_data": {"content": str(content)}},
        )

    def _list_gradebook_history_days(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params, credentials, f"/courses/{course_id}/gradebook_history/days", "days"
        )

    def _list_gradebook_history_feed(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(params, ["assignment_id", "user_id", "ascending"])
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/gradebook_history/feed",
            "versions",
            query,
        )

    def _list_grade_change_events(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        result = self._list(
            params,
            credentials,
            f"/audit/grade_change/courses/{course_id}",
            "events",
            _pick(params, ["start_time", "end_time"]),
        )
        return _unwrap(result, "events")

    def _list_course_audit_events(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        result = self._list(
            params,
            credentials,
            f"/audit/course/courses/{course_id}",
            "events",
            _pick(params, ["start_time", "end_time"]),
        )
        return _unwrap(result, "events")

    # -- Discussion state and entry edits -------------------------------------

    def _set_discussion_topic_read(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        suffix = "read_all" if params.get("include_entries") else "read"
        return self._toggle(
            credentials, params.get("read"), f"{path}/{suffix}", "result"
        )

    def _set_discussion_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        return self._toggle(
            credentials, params.get("subscribed"), f"{path}/subscribed", "result"
        )

    def _update_discussion_entry(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        entry_id = _seg(params, "entry_id")
        message = _required(params, "message")
        return self._send(
            credentials,
            "PUT",
            f"{path}/entries/{entry_id}",
            "entry",
            {"message": message},
        )

    def _delete_discussion_entry(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        entry_id = _seg(params, "entry_id")
        return self._send(credentials, "DELETE", f"{path}/entries/{entry_id}", "entry")

    def _rate_discussion_entry(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        entry_id = _seg(params, "entry_id")
        rating = 1 if params.get("liked", True) else 0
        return self._send(
            credentials,
            "POST",
            f"{path}/entries/{entry_id}/rating",
            "result",
            {"rating": rating},
        )

    def _set_discussion_entry_read(self, params: dict, credentials: dict) -> dict:
        path = self._topic_path(params)
        entry_id = _seg(params, "entry_id")
        return self._toggle(
            credentials, params.get("read"), f"{path}/entries/{entry_id}/read", "result"
        )

    def _list_group_discussion_topics(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        query = _pick(
            params, ["search_term", "scope", "order_by", "only_announcements"]
        )
        return self._list(
            params,
            credentials,
            f"/groups/{group_id}/discussion_topics",
            "discussion_topics",
            query,
        )

    # -- Page history ---------------------------------------------------------

    def _list_page_revisions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        path, query = _start(
            params,
            f"{self._page_path(params)}/revisions",
            {"per_page": _per_page(params)},
            cursor="revisions_page_url",
        )
        revisions, next_url = self._paged_get(http, path, headers, query)
        return {"revisions": revisions, "next_page_url": next_url}

    def _get_page_revision(self, params: dict, credentials: dict) -> dict:
        path = self._page_path(params)
        revision_id = _seg(params, "revision_id")
        return self._fetch(
            credentials,
            f"{path}/revisions/{revision_id}",
            "revision",
            _pick(params, ["summary"]) or None,
        )

    def _revert_page(self, params: dict, credentials: dict) -> dict:
        path = self._page_path(params)
        revision_id = _seg(params, "revision_id")
        return self._send(
            credentials, "POST", f"{path}/revisions/{revision_id}", "revision"
        )

    def _get_front_page(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._fetch(credentials, f"/courses/{course_id}/front_page", "page")

    # -- Module items ---------------------------------------------------------

    def _module_item_path(self, params: dict) -> str:
        item_id = _seg(params, "item_id")
        return f"{self._module_path(params)}/items/{item_id}"

    def _get_module_item(self, params: dict, credentials: dict) -> dict:
        return self._fetch(
            credentials,
            self._module_item_path(params),
            "item",
            _arrays(params, ["include"]) or None,
        )

    def _update_module_item(self, params: dict, credentials: dict) -> dict:
        path = self._module_item_path(params)
        fields = _pick(params, _MODULE_ITEM_FIELDS)
        if params.get("move_to_module_id"):
            fields["module_id"] = str(params["move_to_module_id"])
        fields = _nonempty(fields)
        return self._send(credentials, "PUT", path, "item", {"module_item": fields})

    def _delete_module_item(self, params: dict, credentials: dict) -> dict:
        return self._send(credentials, "DELETE", self._module_item_path(params), "item")

    def _set_module_item_done(self, params: dict, credentials: dict) -> dict:
        path = self._module_item_path(params)
        return self._toggle(credentials, params.get("done"), f"{path}/done", "result")

    def _mark_module_item_read(self, params: dict, credentials: dict) -> dict:
        path = self._module_item_path(params)
        return self._send(credentials, "POST", f"{path}/mark_read", "result")

    def _select_mastery_path(self, params: dict, credentials: dict) -> dict:
        path = self._module_item_path(params)
        assignment_set_id = _required(params, "assignment_set_id")
        return self._send(
            credentials,
            "POST",
            f"{path}/select_mastery_path",
            "result",
            {"assignment_set_id": str(assignment_set_id)},
        )

    def _get_module_item_sequence(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "asset_type")
        _required(params, "asset_id")
        return self._fetch(
            credentials,
            f"/courses/{course_id}/module_item_sequence",
            "sequence",
            _pick(params, ["asset_type", "asset_id"]),
        )

    # -- Files and folders ----------------------------------------------------

    def _file_check(
        self, params: dict, credentials: dict, name: str = "file_id"
    ) -> str:
        course_id = _seg(params, "course_id")
        file_id = _seg(params, name)
        self._in_course(credentials, f"/courses/{course_id}/files/{file_id}")
        return file_id

    def _folder_check(
        self, params: dict, credentials: dict, name: str = "folder_id"
    ) -> str:
        course_id = _seg(params, "course_id")
        folder_id = _seg(params, name)
        self._in_course(credentials, f"/courses/{course_id}/folders/{folder_id}")
        return folder_id

    def _update_file(self, params: dict, credentials: dict) -> dict:
        fields = _nonempty(_pick(params, _FILE_FIELDS))
        if "parent_folder_id" in fields:
            self._folder_check(params, credentials, "parent_folder_id")
        file_id = self._file_check(params, credentials)
        return self._send(credentials, "PUT", f"/files/{file_id}", "file", fields)

    def _get_folder(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        folder_id = _seg(params, "folder_id")
        return self._fetch(
            credentials, f"/courses/{course_id}/folders/{folder_id}", "folder"
        )

    def _list_folder_files(self, params: dict, credentials: dict) -> dict:
        folder_id = self._folder_check(params, credentials)
        query = _pick(params, ["search_term", "sort", "order"])
        query.update(_arrays(params, ["content_types"]))
        return self._list(
            params, credentials, f"/folders/{folder_id}/files", "files", query
        )

    def _list_folder_subfolders(self, params: dict, credentials: dict) -> dict:
        folder_id = self._folder_check(params, credentials)
        return self._list(
            params, credentials, f"/folders/{folder_id}/folders", "folders"
        )

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "name")
        fields = _pick(params, _FOLDER_FIELDS + ["parent_folder_path"])
        return self._send(
            credentials, "POST", f"/courses/{course_id}/folders", "folder", fields
        )

    def _update_folder(self, params: dict, credentials: dict) -> dict:
        fields = _nonempty(_pick(params, _FOLDER_FIELDS))
        if "parent_folder_id" in fields:
            self._folder_check(params, credentials, "parent_folder_id")
        folder_id = self._folder_check(params, credentials)
        return self._send(credentials, "PUT", f"/folders/{folder_id}", "folder", fields)

    def _delete_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = self._folder_check(params, credentials)
        return self._send(
            credentials,
            "DELETE",
            f"/folders/{folder_id}",
            "folder",
            query={"force": "true"} if params.get("force") else None,
        )

    def _copy_file_to_folder(self, params: dict, credentials: dict) -> dict:
        source_id = self._file_check(params, credentials, "source_file_id")
        folder_id = self._folder_check(params, credentials)
        body = {"source_file_id": source_id}
        body.update(_pick(params, ["on_duplicate"]))
        return self._send(
            credentials, "POST", f"/folders/{folder_id}/copy_file", "file", body
        )

    def _get_course_files_quota(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._fetch(credentials, f"/courses/{course_id}/files/quota", "quota")

    def _list_my_files(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["search_term", "sort", "order"])
        query.update(_arrays(params, ["content_types"]))
        return self._list(params, credentials, "/users/self/files", "files", query)

    def _get_my_files_quota(self, params: dict, credentials: dict) -> dict:
        return self._fetch(credentials, "/users/self/files/quota", "quota")

    def _set_usage_rights(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        file_ids = _required(params, "file_ids")
        _required(params, "use_justification")
        body = {
            "file_ids": [str(f) for f in file_ids],
            "usage_rights": _pick(
                params, ["use_justification", "legal_copyright", "license"]
            ),
        }
        if params.get("folder_ids"):
            body["folder_ids"] = [str(f) for f in params["folder_ids"]]
        body.update(_pick(params, ["publish"]))
        return self._send(
            credentials,
            "PUT",
            f"/courses/{course_id}/usage_rights",
            "usage_rights",
            body,
        )

    def _list_content_licenses(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params, credentials, f"/courses/{course_id}/content_licenses", "licenses"
        )

    # -- Content exports, course copy, and sharing ----------------------------

    def _list_content_exports(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params, credentials, f"/courses/{course_id}/content_exports", "exports"
        )

    def _get_progress(self, params: dict, credentials: dict) -> dict:
        progress_id = _seg(params, "progress_id")
        return self._fetch(credentials, f"/progress/{progress_id}", "progress")

    def _get_content_export(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        export_id = _seg(params, "export_id")
        return self._fetch(
            credentials, f"/courses/{course_id}/content_exports/{export_id}", "export"
        )

    def _create_content_export(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "export_type")
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/content_exports",
            "export",
            _pick(params, ["export_type", "skip_notifications"]),
        )

    def _list_content_migrations(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/content_migrations",
            "migrations",
        )

    def _get_content_migration(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        migration_id = _seg(params, "migration_id")
        return self._fetch(
            credentials,
            f"/courses/{course_id}/content_migrations/{migration_id}",
            "migration",
        )

    def _list_migration_issues(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        migration_id = _seg(params, "migration_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/content_migrations/{migration_id}/migration_issues",
            "issues",
        )

    def _list_migrators(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/content_migrations/migrators",
            "migrators",
        )

    def _copy_course_content(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        source = _required(params, "source_course_id")
        body = {
            "migration_type": "course_copy_importer",
            "settings": {"source_course_id": str(source)},
        }
        shift = _pick(params, _DATE_SHIFT_FIELDS)
        if shift:
            body["date_shift_options"] = shift
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/content_migrations",
            "migration",
            body,
        )

    def _list_content_shares(self, params: dict, credentials: dict) -> dict:
        direction = params.get("direction") or "received"
        if direction not in ("received", "sent"):
            raise ExecutionError(BAD_REQUEST, "direction must be received or sent")
        return self._list(
            params, credentials, f"/users/self/content_shares/{direction}", "shares"
        )

    def _create_content_share(self, params: dict, credentials: dict) -> dict:
        receivers = _required(params, "receiver_ids")
        _required(params, "content_type")
        _required(params, "content_id")
        body = _pick(params, ["content_type", "content_id"])
        body["receiver_ids"] = [str(r) for r in receivers]
        return self._send(
            credentials, "POST", "/users/self/content_shares", "share", body
        )

    def _update_content_share(self, params: dict, credentials: dict) -> dict:
        share_id = _seg(params, "share_id")
        return self._send(
            credentials,
            "PUT",
            f"/users/self/content_shares/{share_id}",
            "share",
            {"read_state": _required(params, "read_state")},
        )

    def _delete_content_share(self, params: dict, credentials: dict) -> dict:
        share_id = _seg(params, "share_id")
        return self._send(
            credentials, "DELETE", f"/users/self/content_shares/{share_id}", "share"
        )

    # -- Outcomes -------------------------------------------------------------

    def _outcome_group_path(self, params: dict) -> str:
        course_id = _seg(params, "course_id")
        group_id = _seg(params, "outcome_group_id")
        return f"/courses/{course_id}/outcome_groups/{group_id}"

    def _get_root_outcome_group(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._fetch(
            credentials, f"/courses/{course_id}/root_outcome_group", "outcome_group"
        )

    def _list_outcome_groups(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/outcome_groups",
            "outcome_groups",
        )

    def _get_outcome_group(self, params: dict, credentials: dict) -> dict:
        return self._fetch(
            credentials, self._outcome_group_path(params), "outcome_group"
        )

    def _list_outcome_group_links(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params, credentials, f"/courses/{course_id}/outcome_group_links", "links"
        )

    def _list_outcome_group_outcomes(self, params: dict, credentials: dict) -> dict:
        path = self._outcome_group_path(params)
        return self._list(
            params,
            credentials,
            f"{path}/outcomes",
            "links",
            _pick(params, ["outcome_style"]),
        )

    def _list_outcome_subgroups(self, params: dict, credentials: dict) -> dict:
        path = self._outcome_group_path(params)
        return self._list(params, credentials, f"{path}/subgroups", "outcome_groups")

    def _create_outcome_subgroup(self, params: dict, credentials: dict) -> dict:
        path = self._outcome_group_path(params)
        _required(params, "title")
        return self._send(
            credentials,
            "POST",
            f"{path}/subgroups",
            "outcome_group",
            _pick(params, ["title", "description", "vendor_guid"]),
        )

    def _update_outcome_group(self, params: dict, credentials: dict) -> dict:
        fields = _nonempty(
            _pick(
                params,
                ["title", "description", "vendor_guid", "parent_outcome_group_id"],
            )
        )
        return self._send(
            credentials,
            "PUT",
            self._outcome_group_path(params),
            "outcome_group",
            fields,
        )

    def _delete_outcome_group(self, params: dict, credentials: dict) -> dict:
        return self._send(
            credentials, "DELETE", self._outcome_group_path(params), "outcome_group"
        )

    def _create_outcome(self, params: dict, credentials: dict) -> dict:
        path = self._outcome_group_path(params)
        _required(params, "title")
        return self._send(
            credentials, "POST", f"{path}/outcomes", "link", _outcome_fields(params)
        )

    def _link_outcome(self, params: dict, credentials: dict) -> dict:
        path = self._outcome_group_path(params)
        outcome_id = _seg(params, "outcome_id")
        return self._send(credentials, "PUT", f"{path}/outcomes/{outcome_id}", "link")

    def _remove_outcome_link(self, params: dict, credentials: dict) -> dict:
        path = self._outcome_group_path(params)
        outcome_id = _seg(params, "outcome_id")
        return self._send(
            credentials, "DELETE", f"{path}/outcomes/{outcome_id}", "link"
        )

    def _get_outcome(self, params: dict, credentials: dict) -> dict:
        outcome_id = _seg(params, "outcome_id")
        return self._fetch(credentials, f"/outcomes/{outcome_id}", "outcome")

    def _update_outcome(self, params: dict, credentials: dict) -> dict:
        outcome_id = _seg(params, "outcome_id")
        fields = _nonempty(_outcome_fields(params))
        return self._send(
            credentials, "PUT", f"/outcomes/{outcome_id}", "outcome", fields
        )

    def _list_outcome_results(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _arrays(params, ["user_ids", "outcome_ids", "include"])
        result = self._list(
            params,
            credentials,
            f"/courses/{course_id}/outcome_results",
            "outcome_results",
            query,
        )
        return _unwrap(result, "outcome_results")

    def _list_outcome_rollups(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(params, ["aggregate"])
        query.update(_arrays(params, ["user_ids", "outcome_ids", "include"]))
        result = self._list(
            params,
            credentials,
            f"/courses/{course_id}/outcome_rollups",
            "rollups",
            query,
        )
        return _unwrap(result, "rollups")

    def _list_outcome_alignments(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "student_id")
        return self._fetch(
            credentials,
            f"/courses/{course_id}/outcome_alignments",
            "alignments",
            _pick(params, ["student_id", "assignment_id"]),
        )

    def _get_outcome_proficiency(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._fetch(
            credentials, f"/accounts/{account_id}/outcome_proficiency", "proficiency"
        )

    # -- Groups and group categories ------------------------------------------

    def _list_group_categories(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/group_categories",
            "group_categories",
        )

    def _category_check(self, params: dict, credentials: dict) -> tuple[str, dict]:
        """Group set routes are bare-ID; 404 unless the set belongs to course_id."""
        course_id = _seg(params, "course_id")
        category_id = _seg(params, "group_category_id")
        category = self._fetch(
            credentials, f"/group_categories/{category_id}", "group_category"
        )["group_category"]
        owner = str(category.get("course_id") or "")
        if owner != unquote(course_id):
            course = self._fetch(credentials, f"/courses/{course_id}", "course")
            if not owner or owner != str(course["course"].get("id")):
                raise ExecutionError(
                    NOT_FOUND, f"group set {category_id} is not in course {course_id}"
                )
        return category_id, category

    def _get_group_category(self, params: dict, credentials: dict) -> dict:
        _, category = self._category_check(params, credentials)
        return {"group_category": category}

    def _create_group_category(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        _required(params, "name")
        return self._send(
            credentials,
            "POST",
            f"/courses/{course_id}/group_categories",
            "group_category",
            _pick(params, _GROUP_CATEGORY_FIELDS),
        )

    def _update_group_category(self, params: dict, credentials: dict) -> dict:
        fields = _nonempty(_pick(params, _GROUP_CATEGORY_FIELDS))
        category_id, _ = self._category_check(params, credentials)
        return self._send(
            credentials,
            "PUT",
            f"/group_categories/{category_id}",
            "group_category",
            fields,
        )

    def _delete_group_category(self, params: dict, credentials: dict) -> dict:
        category_id, _ = self._category_check(params, credentials)
        return self._send(
            credentials, "DELETE", f"/group_categories/{category_id}", "group_category"
        )

    def _list_category_groups(self, params: dict, credentials: dict) -> dict:
        category_id, _ = self._category_check(params, credentials)
        return self._list(
            params, credentials, f"/group_categories/{category_id}/groups", "groups"
        )

    def _list_category_users(self, params: dict, credentials: dict) -> dict:
        category_id, _ = self._category_check(params, credentials)
        query = _pick(params, ["search_term", "unassigned"])
        return self._list(
            params,
            credentials,
            f"/group_categories/{category_id}/users",
            "users",
            query,
        )

    def _assign_unassigned_members(self, params: dict, credentials: dict) -> dict:
        category_id, _ = self._category_check(params, credentials)
        return self._send(
            credentials,
            "POST",
            f"/group_categories/{category_id}/assign_unassigned_members",
            "progress",
            _pick(params, ["sync"]) or None,
        )

    def _create_group(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        category_id, _ = self._category_check(params, credentials)
        return self._send(
            credentials,
            "POST",
            f"/group_categories/{category_id}/groups",
            "group",
            _pick(params, _GROUP_FIELDS),
        )

    def _update_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        fields = _pick(params, _GROUP_FIELDS)
        if params.get("members") is not None:
            fields["members"] = [str(m) for m in params["members"]]
        return self._send(
            credentials, "PUT", f"/groups/{group_id}", "group", _nonempty(fields)
        )

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._send(credentials, "DELETE", f"/groups/{group_id}", "group")

    def _list_group_memberships(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._list(
            params,
            credentials,
            f"/groups/{group_id}/memberships",
            "memberships",
            _arrays(params, ["filter_states"]),
        )

    def _add_group_member(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        user_id = _required(params, "user_id")
        return self._send(
            credentials,
            "POST",
            f"/groups/{group_id}/memberships",
            "membership",
            {"user_id": str(user_id)},
        )

    def _update_group_membership(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        membership_id = _seg(params, "membership_id")
        fields = _nonempty(_pick(params, ["workflow_state", "moderator"]))
        return self._send(
            credentials,
            "PUT",
            f"/groups/{group_id}/memberships/{membership_id}",
            "membership",
            fields,
        )

    def _remove_group_member(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        membership_id = _seg(params, "membership_id")
        return self._send(
            credentials,
            "DELETE",
            f"/groups/{group_id}/memberships/{membership_id}",
            "membership",
        )

    def _invite_to_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        invitees = _required(params, "invitees")
        return self._send(
            credentials,
            "POST",
            f"/groups/{group_id}/invite",
            "invitations",
            {"invitees": [str(i) for i in invitees]},
        )

    # -- Appointment groups and reservations ----------------------------------

    def _reserve_time_slot(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        path = f"/calendar_events/{event_id}/reservations"
        if params.get("participant_id"):
            path += "/" + _seg(params, "participant_id")
        body = _pick(params, ["comments", "cancel_existing"])
        return self._send(credentials, "POST", path, "event", body or None)

    def _list_appointment_groups(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["scope", "include_past_appointments"])
        query.update(_arrays(params, ["context_codes", "include"]))
        return self._list(
            params, credentials, "/appointment_groups", "appointment_groups", query
        )

    def _get_appointment_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "appointment_group_id")
        return self._fetch(
            credentials,
            f"/appointment_groups/{group_id}",
            "appointment_group",
            _arrays(params, ["include"]) or None,
        )

    def _create_appointment_group(self, params: dict, credentials: dict) -> dict:
        _required(params, "context_codes")
        _required(params, "title")
        return self._send(
            credentials,
            "POST",
            "/appointment_groups",
            "appointment_group",
            {"appointment_group": _appointment_fields(params)},
        )

    def _update_appointment_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "appointment_group_id")
        fields = _nonempty(_appointment_fields(params))
        return self._send(
            credentials,
            "PUT",
            f"/appointment_groups/{group_id}",
            "appointment_group",
            {"appointment_group": fields},
        )

    def _delete_appointment_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "appointment_group_id")
        return self._send(
            credentials,
            "DELETE",
            f"/appointment_groups/{group_id}",
            "appointment_group",
            query=_pick(params, ["cancel_reason"]) or None,
        )

    def _list_appointment_group_users(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "appointment_group_id")
        return self._list(
            params,
            credentials,
            f"/appointment_groups/{group_id}/users",
            "users",
            _pick(params, ["registration_status"]),
        )

    def _get_next_appointment(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        body = http.get_json(
            "/appointment_groups/next_appointment",
            params=_arrays(params, ["appointment_group_ids"]) or None,
            headers=headers,
        )
        return {"events": body or []}

    # -- Inbox extras ---------------------------------------------------------

    def _get_unread_count(self, params: dict, credentials: dict) -> dict:
        result = self._fetch(credentials, "/conversations/unread_count", "unread_count")
        return _lift(result, "unread_count", "unread_count")

    def _batch_update_conversations(self, params: dict, credentials: dict) -> dict:
        ids = _required(params, "conversation_ids")
        event = _required(params, "event")
        return self._send(
            credentials,
            "PUT",
            "/conversations",
            "progress",
            {"conversation_ids": [str(i) for i in ids], "event": event},
        )

    def _mark_all_conversations_read(self, params: dict, credentials: dict) -> dict:
        return self._send(
            credentials, "POST", "/conversations/mark_all_as_read", "result"
        )

    def _add_conversation_recipients(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(params, "conversation_id")
        recipients = _required(params, "recipients")
        return self._send(
            credentials,
            "POST",
            f"/conversations/{conversation_id}/add_recipients",
            "conversation",
            {"recipients": [str(r) for r in recipients]},
        )

    def _remove_conversation_messages(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(params, "conversation_id")
        message_ids = _required(params, "message_ids")
        return self._send(
            credentials,
            "POST",
            f"/conversations/{conversation_id}/remove_messages",
            "conversation",
            {"remove": [str(m) for m in message_ids]},
        )

    def _find_recipients(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["search", "context", "type", "user_id"])
        query.update(_arrays(params, ["exclude"]))
        return self._list(
            params, credentials, "/search/recipients", "recipients", query
        )

    # -- Planner notes and overrides ------------------------------------------

    def _list_planner_notes(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["start_date", "end_date"])
        query.update(_arrays(params, ["context_codes"]))
        return self._list(params, credentials, "/planner_notes", "notes", query)

    def _get_planner_note(self, params: dict, credentials: dict) -> dict:
        note_id = _seg(params, "note_id")
        return self._fetch(credentials, f"/planner_notes/{note_id}", "note")

    def _create_planner_note(self, params: dict, credentials: dict) -> dict:
        _required(params, "title")
        _required(params, "todo_date")
        return self._send(
            credentials,
            "POST",
            "/planner_notes",
            "note",
            _pick(params, _PLANNER_NOTE_FIELDS),
        )

    def _update_planner_note(self, params: dict, credentials: dict) -> dict:
        note_id = _seg(params, "note_id")
        fields = _nonempty(_pick(params, _PLANNER_NOTE_FIELDS))
        return self._send(
            credentials, "PUT", f"/planner_notes/{note_id}", "note", fields
        )

    def _delete_planner_note(self, params: dict, credentials: dict) -> dict:
        note_id = _seg(params, "note_id")
        return self._send(credentials, "DELETE", f"/planner_notes/{note_id}", "note")

    def _list_planner_overrides(self, params: dict, credentials: dict) -> dict:
        return self._list(params, credentials, "/planner/overrides", "overrides")

    def _create_planner_override(self, params: dict, credentials: dict) -> dict:
        _required(params, "plannable_type")
        _required(params, "plannable_id")
        body = _pick(
            params, ["plannable_type", "plannable_id", "marked_complete", "dismissed"]
        )
        return self._send(credentials, "POST", "/planner/overrides", "override", body)

    def _update_planner_override(self, params: dict, credentials: dict) -> dict:
        override_id = _seg(params, "override_id")
        fields = _nonempty(_pick(params, ["marked_complete", "dismissed"]))
        return self._send(
            credentials, "PUT", f"/planner/overrides/{override_id}", "override", fields
        )

    def _delete_planner_override(self, params: dict, credentials: dict) -> dict:
        override_id = _seg(params, "override_id")
        return self._send(
            credentials, "DELETE", f"/planner/overrides/{override_id}", "override"
        )

    # -- Favorites and bookmarks ----------------------------------------------

    def _list_favorite_courses(self, params: dict, credentials: dict) -> dict:
        return self._list(
            params, credentials, "/users/self/favorites/courses", "courses"
        )

    def _add_favorite_course(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._send(
            credentials,
            "POST",
            f"/users/self/favorites/courses/{course_id}",
            "favorite",
        )

    def _remove_favorite_course(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._send(
            credentials,
            "DELETE",
            f"/users/self/favorites/courses/{course_id}",
            "favorite",
        )

    def _list_favorite_groups(self, params: dict, credentials: dict) -> dict:
        return self._list(params, credentials, "/users/self/favorites/groups", "groups")

    def _add_favorite_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._send(
            credentials, "POST", f"/users/self/favorites/groups/{group_id}", "favorite"
        )

    def _remove_favorite_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._send(
            credentials,
            "DELETE",
            f"/users/self/favorites/groups/{group_id}",
            "favorite",
        )

    def _list_bookmarks(self, params: dict, credentials: dict) -> dict:
        return self._list(params, credentials, "/users/self/bookmarks", "bookmarks")

    def _get_bookmark(self, params: dict, credentials: dict) -> dict:
        bookmark_id = _seg(params, "bookmark_id")
        return self._fetch(
            credentials, f"/users/self/bookmarks/{bookmark_id}", "bookmark"
        )

    def _create_bookmark(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        _required(params, "url")
        return self._send(
            credentials,
            "POST",
            "/users/self/bookmarks",
            "bookmark",
            _pick(params, ["name", "url", "position"]),
        )

    def _update_bookmark(self, params: dict, credentials: dict) -> dict:
        bookmark_id = _seg(params, "bookmark_id")
        fields = _nonempty(_pick(params, ["name", "url", "position"]))
        return self._send(
            credentials,
            "PUT",
            f"/users/self/bookmarks/{bookmark_id}",
            "bookmark",
            fields,
        )

    def _delete_bookmark(self, params: dict, credentials: dict) -> dict:
        bookmark_id = _seg(params, "bookmark_id")
        return self._send(
            credentials, "DELETE", f"/users/self/bookmarks/{bookmark_id}", "bookmark"
        )

    # -- Analytics ------------------------------------------------------------

    def _course_analytics(self, params: dict, credentials: dict, suffix: str) -> dict:
        course_id = _seg(params, "course_id")
        return self._fetch(
            credentials, f"/courses/{course_id}/analytics/{suffix}", "analytics"
        )

    def _student_analytics(self, params: dict, credentials: dict, suffix: str) -> dict:
        user_id = _seg(params, "student_id")
        return self._course_analytics(params, credentials, f"users/{user_id}/{suffix}")

    def _get_course_activity_analytics(self, params: dict, credentials: dict) -> dict:
        return self._course_analytics(params, credentials, "activity")

    def _get_course_assignment_analytics(self, params: dict, credentials: dict) -> dict:
        return self._course_analytics(params, credentials, "assignments")

    def _list_student_summaries(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(params, ["sort_column", "student_id"])
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/analytics/student_summaries",
            "summaries",
            query,
        )

    def _get_student_activity_analytics(self, params: dict, credentials: dict) -> dict:
        return self._student_analytics(params, credentials, "activity")

    def _get_student_assignment_analytics(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._student_analytics(params, credentials, "assignments")

    def _get_student_messaging_analytics(self, params: dict, credentials: dict) -> dict:
        return self._student_analytics(params, credentials, "communication")

    def _get_account_analytics(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        kind = _required(params, "kind")
        if kind not in ("activity", "grades", "statistics"):
            raise ExecutionError(
                BAD_REQUEST, "kind must be activity, grades, or statistics"
            )
        term = (
            f"terms/{_seg(params, 'term_id')}"
            if params.get("term_id")
            else str(params.get("period") or "current")
        )
        if term not in ("current", "completed") and not term.startswith("terms/"):
            raise ExecutionError(BAD_REQUEST, "period must be current or completed")
        return self._fetch(
            credentials, f"/accounts/{account_id}/analytics/{term}/{kind}", "analytics"
        )

    # -- External tools -------------------------------------------------------

    def _list_external_tools(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(
            params, ["search_term", "selectable", "include_parents", "placement"]
        )
        result = self._list(
            params,
            credentials,
            f"/courses/{course_id}/external_tools",
            "tools",
            query,
        )
        return {**result, "tools": [_scrub_tool(t) for t in result["tools"]]}

    def _get_external_tool(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        tool_id = _seg(params, "tool_id")
        result = self._fetch(
            credentials, f"/courses/{course_id}/external_tools/{tool_id}", "tool"
        )
        return {"tool": _scrub_tool(result["tool"])}

    def _delete_external_tool(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        tool_id = _seg(params, "tool_id")
        result = self._send(
            credentials,
            "DELETE",
            f"/courses/{course_id}/external_tools/{tool_id}",
            "tool",
        )
        return {"tool": _scrub_tool(result["tool"])}

    # -- Conferences, collaborations, ePortfolios, media ----------------------

    def _list_course_conferences(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        result = self._list(
            params, credentials, f"/courses/{course_id}/conferences", "conferences"
        )
        return _unwrap(result, "conferences")

    def _list_my_conferences(self, params: dict, credentials: dict) -> dict:
        result = self._list(
            params,
            credentials,
            "/conferences",
            "conferences",
            _pick(params, ["state"]),
        )
        return _unwrap(result, "conferences")

    def _list_course_collaborations(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/collaborations",
            "collaborations",
        )

    def _list_collaboration_members(self, params: dict, credentials: dict) -> dict:
        collaboration_id = _seg(params, "collaboration_id")
        return self._list(
            params,
            credentials,
            f"/collaborations/{collaboration_id}/members",
            "members",
            _arrays(params, ["include"]),
        )

    def _list_eportfolios(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        return self._list(
            params,
            credentials,
            f"/users/{user_id}/eportfolios",
            "eportfolios",
            _arrays(params, ["include"]),
        )

    def _get_eportfolio(self, params: dict, credentials: dict) -> dict:
        eportfolio_id = _seg(params, "eportfolio_id")
        return self._fetch(credentials, f"/eportfolios/{eportfolio_id}", "eportfolio")

    def _list_eportfolio_pages(self, params: dict, credentials: dict) -> dict:
        eportfolio_id = _seg(params, "eportfolio_id")
        return self._list(
            params, credentials, f"/eportfolios/{eportfolio_id}/pages", "pages"
        )

    def _list_course_media_objects(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = _pick(params, ["sort", "order"])
        query.update(_arrays(params, ["exclude"]))
        return self._list(
            params,
            credentials,
            f"/courses/{course_id}/media_objects",
            "media_objects",
            query,
        )

    def _search_course_content(self, params: dict, credentials: dict) -> dict:
        course_id = _seg(params, "course_id")
        query = {"q": _required(params, "q")}
        query.update(_arrays(params, ["filter"]))
        result = self._fetch(
            credentials, f"/courses/{course_id}/smartsearch", "results", query
        )
        return _lift(result, "results", "results")


# ---- Module helpers ---------------------------------------------------------

_ASSIGNMENT_FIELDS = [
    "name",
    "description",
    "points_possible",
    "grading_type",
    "submission_types",
    "allowed_attempts",
    "due_at",
    "unlock_at",
    "lock_at",
    "assignment_group_id",
    "position",
    "published",
]

_QUIZ_FIELDS = [
    "title",
    "description",
    "quiz_type",
    "time_limit",
    "allowed_attempts",
    "shuffle_answers",
    "due_at",
    "unlock_at",
    "lock_at",
    "assignment_group_id",
    "published",
]

_TOPIC_FIELDS = [
    "title",
    "message",
    "discussion_type",
    "published",
    "delayed_post_at",
    "lock_at",
    "pinned",
    "require_initial_post",
    "allow_rating",
]

_PAGE_FIELDS = ["title", "body", "editing_roles", "published", "front_page"]

_MODULE_FIELDS = [
    "name",
    "position",
    "unlock_at",
    "require_sequential_progress",
    "published",
]

_EVENT_FIELDS = [
    "context_code",
    "title",
    "description",
    "start_at",
    "end_at",
    "location_name",
    "location_address",
    "all_day",
]

_SUBMISSION_CONTENT_FIELD = {"online_text_entry": "body", "online_url": "url"}


_COURSE_FIELDS = [
    "name",
    "course_code",
    "start_at",
    "end_at",
    "is_public",
    "public_description",
    "term_id",
    "sis_course_id",
    "default_view",
    "time_zone",
]

_COURSE_SETTING_FIELDS = [
    "allow_student_discussion_topics",
    "allow_student_forum_attachments",
    "allow_student_discussion_editing",
    "allow_student_organized_groups",
    "hide_final_grades",
    "hide_distribution_graphs",
    "lock_all_announcements",
    "restrict_student_past_view",
    "restrict_student_future_view",
    "show_announcements_on_home_page",
    "home_page_announcement_limit",
    "syllabus_course_summary",
]

_LATE_POLICY_FIELDS = [
    "late_submission_deduction_enabled",
    "late_submission_deduction",
    "late_submission_interval",
    "late_submission_minimum_percent_enabled",
    "late_submission_minimum_percent",
    "missing_submission_deduction_enabled",
    "missing_submission_deduction",
]

_SECTION_FIELDS = [
    "name",
    "start_at",
    "end_at",
    "restrict_enrollments_to_section_dates",
]

_USER_FIELDS = ["name", "short_name", "sortable_name", "time_zone", "locale"]

_ACCOUNT_FIELDS = [
    "name",
    "default_time_zone",
    "default_storage_quota_mb",
    "default_user_storage_quota_mb",
    "default_group_storage_quota_mb",
]

_TERM_FIELDS = ["name", "start_at", "end_at", "sis_term_id"]

_NOTICE_FIELDS = ["subject", "message", "start_at", "end_at", "icon"]


def _lift(result: dict, key: str, inner: str) -> dict:
    """Unwrap ``result[key]`` when Canvas nests the payload under ``inner``."""
    value = result[key]
    if isinstance(value, dict) and inner in value:
        value = value[inner]
    return {**result, key: value}


def _first(result: dict, key: str) -> dict:
    """Canvas returns some single objects as a one-item list."""
    value = result[key]
    if isinstance(value, list):
        value = value[0] if value else {}
    return {**result, key: value}


def _role_permissions(permissions: dict) -> dict:
    if not isinstance(permissions, dict):
        raise ExecutionError(BAD_REQUEST, "permissions must be an object")
    out = {}
    for name, setting in permissions.items():
        setting = setting if isinstance(setting, dict) else {"enabled": bool(setting)}
        out[str(name)] = {"explicit": True, **_pick(setting, ["enabled", "locked"])}
    return out


_OVERRIDE_FIELDS = [
    "course_section_id",
    "group_id",
    "title",
    "due_at",
    "unlock_at",
    "lock_at",
]

_QUESTION_FIELDS = [
    "question_name",
    "question_text",
    "question_type",
    "points_possible",
    "position",
    "quiz_group_id",
    "correct_comments",
    "incorrect_comments",
    "neutral_comments",
]

_ANSWER_FIELDS = [
    "answer_text",
    "answer_html",
    "answer_weight",
    "answer_comments",
    "answer_match_left",
    "answer_match_right",
    "numerical_answer_type",
    "exact",
    "margin",
    "blank_id",
]

_QUIZ_GROUP_FIELDS = ["name", "pick_count", "question_points", "position"]

_NEW_QUIZ_FIELDS = [
    "title",
    "instructions",
    "points_possible",
    "due_at",
    "unlock_at",
    "lock_at",
    "assignment_group_id",
    "grading_type",
]

_NEW_QUIZ_ENTRY_FIELDS = [
    "title",
    "item_body",
    "interaction_type_slug",
    "interaction_data",
    "scoring_algorithm",
    "scoring_data",
    "properties",
    "calculator_type",
]

_COLUMN_FIELDS = ["title", "position", "hidden", "teacher_notes", "read_only"]


def _override_fields(params: dict) -> dict:
    fields = _pick(params, _OVERRIDE_FIELDS)
    if params.get("student_ids"):
        fields["student_ids"] = [str(s) for s in params["student_ids"]]
    return fields


def _extension_rows(params: dict, allowed: list) -> list:
    rows = _required(params, "extensions")
    if not isinstance(rows, list):
        raise ExecutionError(BAD_REQUEST, "extensions must be a list")
    out = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("user_id"):
            raise ExecutionError(BAD_REQUEST, "each extension needs a user_id")
        out.append({**_pick(row, allowed), "user_id": str(row["user_id"])})
    return out


def _assignment_group_fields(params: dict) -> dict:
    fields = _pick(params, ["name", "position", "group_weight"])
    rules = _pick(params, ["drop_lowest", "drop_highest"])
    if params.get("never_drop"):
        rules["never_drop"] = [str(a) for a in params["never_drop"]]
    if rules:
        fields["rules"] = rules
    return fields


def _indexed(rows: list) -> dict:
    """Canvas rubric criteria and ratings are hashes keyed by position."""
    return {str(i): row for i, row in enumerate(rows)}


def _rubric_body(params: dict) -> dict:
    rubric = _pick(params, ["title", "free_form_criterion_comments"])
    criteria = params.get("criteria")
    if criteria is not None:
        if not isinstance(criteria, list):
            raise ExecutionError(BAD_REQUEST, "criteria must be a list")
        rubric["criteria"] = _indexed(
            [
                {
                    **_pick(c, ["description", "long_description", "points"]),
                    "ratings": _indexed(
                        [
                            _pick(r, ["description", "long_description", "points"])
                            for r in c.get("ratings") or []
                        ]
                    ),
                }
                for c in criteria
            ]
        )
    body = {"rubric": rubric}
    association = _pick(
        params, ["association_id", "association_type", "use_for_grading", "purpose"]
    )
    if association:
        body["rubric_association"] = association
    return body


def _rubric_result(result: dict) -> dict:
    payload = result["rubric"]
    if isinstance(payload, dict) and "rubric" in payload:
        return {
            "rubric": payload["rubric"],
            "rubric_association": payload.get("rubric_association"),
        }
    return result


def _question_fields(params: dict) -> dict:
    fields = _pick(params, _QUESTION_FIELDS)
    answers = params.get("answers")
    if answers is not None:
        if not isinstance(answers, list):
            raise ExecutionError(BAD_REQUEST, "answers must be a list")
        fields["answers"] = [_pick(a, _ANSWER_FIELDS) for a in answers]
    return fields


def _new_quiz_item_body(params: dict) -> dict:
    item = _pick(params, ["position", "points_possible"])
    entry = _pick(params, _NEW_QUIZ_ENTRY_FIELDS)
    if entry:
        item["entry_type"] = "Item"
        item["entry"] = entry
    return {"item": item}


_MODULE_ITEM_FIELDS = [
    "title",
    "position",
    "indent",
    "external_url",
    "new_tab",
    "published",
]

_FILE_FIELDS = [
    "name",
    "parent_folder_id",
    "on_duplicate",
    "lock_at",
    "unlock_at",
    "locked",
    "hidden",
]

_FOLDER_FIELDS = [
    "name",
    "parent_folder_id",
    "lock_at",
    "unlock_at",
    "locked",
    "hidden",
    "position",
]

_DATE_SHIFT_FIELDS = [
    "shift_dates",
    "old_start_date",
    "old_end_date",
    "new_start_date",
    "new_end_date",
    "remove_dates",
]

_OUTCOME_FIELDS = [
    "title",
    "display_name",
    "description",
    "vendor_guid",
    "mastery_points",
    "calculation_method",
    "calculation_int",
]


def _outcome_fields(params: dict) -> dict:
    fields = _pick(params, _OUTCOME_FIELDS)
    ratings = params.get("ratings")
    if ratings is not None:
        if not isinstance(ratings, list):
            raise ExecutionError(BAD_REQUEST, "ratings must be a list")
        fields["ratings"] = [_pick(r, ["description", "points"]) for r in ratings]
    return fields


_GROUP_CATEGORY_FIELDS = [
    "name",
    "self_signup",
    "auto_leader",
    "group_limit",
    "create_group_count",
]

_GROUP_FIELDS = ["name", "description", "is_public", "join_level", "storage_quota_mb"]

_APPOINTMENT_FIELDS = [
    "title",
    "description",
    "location_name",
    "location_address",
    "participants_per_appointment",
    "min_appointments_per_participant",
    "max_appointments_per_participant",
    "participant_visibility",
    "publish",
]

_PLANNER_NOTE_FIELDS = [
    "title",
    "details",
    "todo_date",
    "course_id",
    "linked_object_type",
    "linked_object_id",
]


def _appointment_fields(params: dict) -> dict:
    fields = _pick(params, _APPOINTMENT_FIELDS)
    if params.get("context_codes"):
        fields["context_codes"] = [str(c) for c in params["context_codes"]]
    if params.get("sub_context_codes"):
        fields["sub_context_codes"] = [str(c) for c in params["sub_context_codes"]]
    slots = params.get("slots")
    if slots:
        if not isinstance(slots, list) or not all(
            isinstance(s, dict) and s.get("start_at") and s.get("end_at") for s in slots
        ):
            raise ExecutionError(BAD_REQUEST, "each slot needs start_at and end_at")
        fields["new_appointments"] = _indexed(
            [[s["start_at"], s["end_at"]] for s in slots]
        )
    return fields


def _scrub_tool(tool: Any) -> Any:
    # consumer_key and shared_secret are the LTI 1.1 signing credentials.
    return scrub.drop(tool, ["consumer_key", "shared_secret"])


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str) -> str:
    """Required param as a single URL path segment; never a traversal or new path."""
    raw = str(_required(params, name)).strip()
    if raw in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {raw!r}")
    return quote(raw, safe=":")


def _pick(params: dict, names: list) -> dict:
    return {
        n: params[n] for n in names if params.get(n) is not None and params[n] != ""
    }


def _arrays(params: dict, names: list) -> dict:
    """Map list params to Canvas's ``name[]`` repeated query keys."""
    out = {}
    for n in names:
        value = params.get(n)
        if value in (None, "", []):
            continue
        out[f"{n}[]"] = (
            [str(v) for v in value] if isinstance(value, list) else str(value)
        )
    return out


def _unwrap(result: dict, key: str) -> dict:
    """Flatten pages shaped ``{key: [...]}`` into one list under ``key``."""
    flat: list = []
    for page in result[key]:
        if isinstance(page, dict) and isinstance(page.get(key), list):
            flat.extend(page[key])
        else:
            flat.append(page)
    return {**result, key: flat}


def _nonempty(fields: dict) -> dict:
    if not fields:
        raise ExecutionError(BAD_REQUEST, "no fields to update were provided")
    return fields


def _per_page(params: dict) -> int:
    raw = params.get("per_page", DEFAULT_PER_PAGE)
    try:
        n = int(raw)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"per_page must be an integer, got {raw!r}")
    return max(1, min(n, MAX_PER_PAGE))


def _root(credentials: dict) -> str:
    domain = credentials.get("canvas_domain")
    if not domain:
        raise ExecutionError(
            BAD_REQUEST,
            "missing canvas_domain in credentials (e.g. 'canvas.instructure.com')",
        )
    if not _DOMAIN_RE.match(domain):
        raise ExecutionError(BAD_REQUEST, f"invalid canvas_domain: {domain}")
    return f"https://{domain}"


def _start(
    params: dict, default_path: str, default_query: dict, cursor: str = "page_url"
) -> tuple[str, dict]:
    """Resolve a starting URL + query for a paged list.

    If the caller passes a cursor (a URL returned in a prior ``next_page_url``),
    use it with no extra query — Canvas's next-link URLs embed their full state.
    Otherwise use the default path/query.
    """
    page_url = params.get(cursor)
    if page_url:
        return _same_route(str(page_url), default_path, cursor), {}
    return default_path, dict(default_query)


def _same_route(page_url: str, default_path: str, cursor: str) -> str:
    """Reject a cursor whose path is not the route this capability lists.

    Canvas next links keep the request path and change only the query, so any
    other path is a jump to a different course, user or endpoint.
    """

    def api_path(url: str) -> str:
        path = urlparse(url).path
        if not url.startswith("http"):
            path = f"{_API_PATH}{path}"
        return unquote(path).rstrip("/")

    if api_path(page_url) != api_path(default_path):
        raise ExecutionError(
            BAD_REQUEST,
            f"{cursor} must be a next_page_url returned by this capability "
            "with the same parameters.",
        )
    return page_url


def _same_host(url: str, base_url: str) -> str:
    """Reject an absolute URL that does not belong to this tenant's Canvas.

    Every request through ``_paged_get`` carries ``Authorization: Bearer
    <access_token>``. ``page_url`` is caller-supplied and Link headers come off
    the wire, so an absolute URL reaching ``http.request`` unchecked is a
    request to send the institution's Canvas token wherever it points.

    Relative paths are left alone — ``HTTPClient`` resolves those against
    ``base_url`` itself.
    """
    if not url.startswith("http"):
        return url
    expected = urlparse(base_url).netloc
    got = urlparse(url)
    if got.scheme != "https" or got.netloc != expected:
        raise ExecutionError(
            BAD_REQUEST,
            f"page_url must be an absolute URL on https://{expected} "
            f"(got {got.scheme}://{got.netloc}). Pass the next_page_url "
            "returned by a prior call on this same connection.",
        )
    return url


def _parse_next_link(link_header: Optional[str]) -> Optional[str]:
    """Extract ``rel="next"`` URL from an RFC 5988 Link header."""
    if not link_header:
        return None
    match = _LINK_NEXT_RE.search(link_header)
    return match.group(1) if match else None
