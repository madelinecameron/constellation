"""Canvas LMS connector capability declarations.

Reads sit under the default scope option. Writes (grading, posting, roster and
curriculum changes, messaging) live under a separate, non-default scope option
so operators opt in per grant. Student records are
FERPA-relevant either way.
"""


def _course_id_prop():
    return {
        "type": "string",
        "description": "Canvas course ID (per-institution)",
        "x-enum-from": "canvas.list_courses",
        "x-enum-value-path": "$.courses[*].id",
        "x-enum-label-path": "$.courses[*].name",
    }


def _assignment_id_prop():
    return {
        "type": "string",
        "description": "Canvas assignment ID (per-course)",
        "x-enum-from": "canvas.list_assignments",
        "x-enum-from-args": {"course_id": "$param:course_id"},
        "x-enum-value-path": "$.assignments[*].id",
        "x-enum-label-path": "$.assignments[*].name",
        "x-enum-depends-on": ["course_id"],
    }


def _quiz_id_prop():
    return {
        "type": "string",
        "description": "Canvas quiz ID (per-course)",
        "x-enum-from": "canvas.list_quizzes",
        "x-enum-from-args": {"course_id": "$param:course_id"},
        "x-enum-value-path": "$.quizzes[*].id",
        "x-enum-label-path": "$.quizzes[*].title",
        "x-enum-depends-on": ["course_id"],
    }


def _user_id_prop(where: str = "a roster or upstream system"):
    return {
        "type": "string",
        "description": f"Canvas user ID, 'self', or 'sis_user_id:...' from {where}",
    }


def _section_id_prop():
    return {
        "type": "string",
        "description": "Section ID from canvas.list_sections",
        "x-enum-from": "canvas.list_sections",
        "x-enum-from-args": {"course_id": "$param:course_id"},
        "x-enum-value-path": "$.sections[*].id",
        "x-enum-label-path": "$.sections[*].name",
        "x-enum-depends-on": ["course_id"],
    }


def _enrollment_id_prop():
    return {
        "type": "string",
        "description": "Enrollment ID from canvas.list_enrollments",
        "x-enum-from": "canvas.list_enrollments",
        "x-enum-from-args": {"course_id": "$param:course_id"},
        "x-enum-value-path": "$.enrollments[*].id",
        "x-enum-label-path": "$.enrollments[*].user.name",
        "x-enum-depends-on": ["course_id"],
    }


def _account_id_prop():
    return {
        "type": "string",
        "description": "Account ID from canvas.list_accounts",
        "x-enum-from": "canvas.list_accounts",
        "x-enum-value-path": "$.accounts[*].id",
        "x-enum-label-path": "$.accounts[*].name",
    }


def _group_id_prop():
    return {
        "type": "string",
        "description": "Group ID from canvas.list_my_groups",
        "x-enum-from": "canvas.list_my_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name",
    }


def _datetime_prop(description: str):
    return {"type": "string", "format": "date-time", "description": description}


def _text_prop(description: str):
    return {"type": "string", "description": description}


def _bool_prop(description: str):
    return {"type": "boolean", "description": description}


def _enum_array_prop(values: list, description: str):
    return {
        "type": "array",
        "items": {"type": "string", "enum": values},
        "description": description,
    }


def _search_term_prop():
    return _text_prop("Partial name or text to match, at least 2 characters")


def _paged(properties: dict) -> dict:
    return {**properties, "per_page": _PER_PAGE_PROP, "page_url": _PAGE_URL_PROP}


def _read(capability_id: str, description: str, properties: dict, required=None):
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return {
        "capability_id": capability_id,
        "provider": "canvas",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": ["default"],
    }


def _write(capability_id: str, description: str, properties: dict, required=None):
    return {
        **_read(capability_id, description, properties, required),
        "required_scopes": ["write"],
    }


def _assignment_group_id_prop():
    return {
        "type": "string",
        "description": "Assignment group ID from canvas.list_assignment_groups",
        "x-enum-from": "canvas.list_assignment_groups",
        "x-enum-from-args": {"course_id": "$param:course_id"},
        "x-enum-value-path": "$.assignment_groups[*].id",
        "x-enum-label-path": "$.assignment_groups[*].name",
        "x-enum-depends-on": ["course_id"],
    }


def _rubric_id_prop():
    return {
        "type": "string",
        "description": "Rubric ID from canvas.list_rubrics",
        "x-enum-from": "canvas.list_rubrics",
        "x-enum-from-args": {"course_id": "$param:course_id"},
        "x-enum-value-path": "$.rubrics[*].id",
        "x-enum-label-path": "$.rubrics[*].title",
        "x-enum-depends-on": ["course_id"],
    }


def _schedule_props(what: str) -> dict:
    return {
        "due_at": _datetime_prop(f"When the {what} is due, in ISO 8601"),
        "unlock_at": _datetime_prop(f"When the {what} becomes available, in ISO 8601"),
        "lock_at": _datetime_prop(f"When the {what} stops accepting work, in ISO 8601"),
    }


def _assignment_props() -> dict:
    return {
        "name": _text_prop("Shown to students, e.g. Lab 4 Report"),
        "description": _text_prop("Assignment instructions as HTML"),
        "points_possible": {
            "type": "number",
            "minimum": 0,
            "description": "Maximum points",
        },
        "grading_type": {
            "type": "string",
            "enum": [
                "points",
                "percent",
                "pass_fail",
                "letter_grade",
                "gpa_scale",
                "not_graded",
            ],
            "description": "How the grade is shown to students",
        },
        "submission_types": _enum_array_prop(
            [
                "online_text_entry",
                "online_url",
                "online_upload",
                "media_recording",
                "discussion_topic",
                "online_quiz",
                "on_paper",
                "external_tool",
                "none",
            ],
            "How students turn in work",
        ),
        "allowed_attempts": {
            "type": "integer",
            "minimum": -1,
            "description": "Submission attempts allowed; -1 means unlimited",
        },
        **_schedule_props("assignment"),
        "assignment_group_id": _assignment_group_id_prop(),
        "position": {
            "type": "integer",
            "minimum": 1,
            "description": "Position in its group",
        },
        "published": _bool_prop("Whether students can see the assignment"),
    }


def _quiz_props() -> dict:
    return {
        "title": _text_prop("Shown to students, e.g. Week 3 Check-in"),
        "description": _text_prop("Quiz instructions as HTML"),
        "quiz_type": {
            "type": "string",
            "enum": ["practice_quiz", "assignment", "graded_survey", "survey"],
            "description": "Kind of quiz; assignment counts toward the grade",
        },
        "time_limit": {
            "type": "integer",
            "minimum": 1,
            "description": "Time limit in minutes",
        },
        "allowed_attempts": {
            "type": "integer",
            "minimum": -1,
            "description": "Attempts allowed; -1 means unlimited",
        },
        "shuffle_answers": _bool_prop("Shuffle answer order for each student"),
        **_schedule_props("quiz"),
        "assignment_group_id": _assignment_group_id_prop(),
        "published": _bool_prop("Whether students can see the quiz"),
    }


_SUBMISSION_USER_ID = {
    "type": "string",
    "description": "Canvas user ID, or 'sis_user_id:...', of the student being graded",
}


def _course_child_prop(name: str, source: str, key: str, value: str, label: str):
    return {
        "type": "string",
        "description": f"{name} from {source}",
        "x-enum-from": source,
        "x-enum-from-args": {"course_id": "$param:course_id"},
        "x-enum-value-path": f"$.{key}[*].{value}",
        "x-enum-label-path": f"$.{key}[*].{label}",
        "x-enum-depends-on": ["course_id"],
    }


def _topic_id_prop():
    return _course_child_prop(
        "Discussion topic ID",
        "canvas.list_discussion_topics",
        "discussion_topics",
        "id",
        "title",
    )


def _module_id_prop():
    return _course_child_prop(
        "Module ID", "canvas.list_modules", "modules", "id", "name"
    )


def _page_url_prop():
    return _course_child_prop(
        "Page URL slug (or 'page_id:123')", "canvas.list_pages", "pages", "url", "title"
    )


def _file_id_prop():
    return _course_child_prop(
        "File ID", "canvas.list_course_files", "files", "id", "display_name"
    )


_ENTRY_ID_PROP = {
    "type": "string",
    "description": "Discussion entry ID from canvas.list_discussion_entries",
}


def _topic_props() -> dict:
    return {
        "title": _text_prop("Shown to students, e.g. Week 2 Discussion"),
        "message": _text_prop("Topic body as HTML"),
        "discussion_type": {
            "type": "string",
            "enum": ["side_comment", "threaded", "not_threaded"],
            "description": "Reply layout; threaded allows nested replies",
        },
        "published": _bool_prop("Whether students can see the topic"),
        "delayed_post_at": _datetime_prop("Hold the topic until this ISO 8601 time"),
        "lock_at": _datetime_prop("Stop accepting replies at this ISO 8601 time"),
        "pinned": _bool_prop("Pin the topic to the top of the list"),
        "require_initial_post": _bool_prop("Students must post before seeing replies"),
        "allow_rating": _bool_prop("Let users like or rate entries"),
    }


def _page_props() -> dict:
    return {
        "title": _text_prop(
            "Shown to students and used for the page URL slug, e.g. Course Syllabus"
        ),
        "body": _text_prop("Page content as HTML"),
        "editing_roles": {
            "type": "string",
            "enum": ["teachers", "students", "members", "public"],
            "description": "Who may edit the page",
        },
        "published": _bool_prop("Whether students can see the page"),
        "front_page": _bool_prop("Make this the course front page"),
    }


def _module_props() -> dict:
    return {
        "name": _text_prop("Shown on the Modules page, e.g. Week 1 Cells"),
        "position": {
            "type": "integer",
            "minimum": 1,
            "description": "Position in the course",
        },
        "unlock_at": _datetime_prop("When the module unlocks, in ISO 8601"),
        "require_sequential_progress": _bool_prop(
            "Students must complete items in order"
        ),
    }


_SORT_ORDER_PROP = {
    "type": "string",
    "enum": ["asc", "desc"],
    "description": "Sort direction",
}


def _event_id_prop():
    return {
        "type": "string",
        "description": "Calendar event ID from canvas.list_calendar_events",
        "x-enum-from": "canvas.list_calendar_events",
        "x-enum-value-path": "$.events[*].id",
        "x-enum-label-path": "$.events[*].title",
    }


def _conversation_id_prop():
    return {
        "type": "string",
        "description": "Conversation ID from canvas.list_conversations",
        "x-enum-from": "canvas.list_conversations",
        "x-enum-value-path": "$.conversations[*].id",
        "x-enum-label-path": "$.conversations[*].subject",
    }


def _context_codes_prop(description: str):
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": description,
    }


def _event_props() -> dict:
    return {
        "context_code": _text_prop(
            "Calendar owner, e.g. course_123 or user_456, from list_courses"
        ),
        "title": _text_prop("Shown on the calendar, e.g. Office hours"),
        "description": _text_prop("Event details as HTML"),
        "start_at": _datetime_prop("Start time in ISO 8601"),
        "end_at": _datetime_prop("End time in ISO 8601"),
        "location_name": _text_prop("Where the event happens"),
        "location_address": _text_prop("Street address of the location"),
        "all_day": _bool_prop("Whether this is an all-day event"),
    }


_RECIPIENTS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "User IDs, or course_123 / group_456 codes, from roster capabilities",
}


_ENROLLMENT_TYPES = [
    "StudentEnrollment",
    "TeacherEnrollment",
    "TaEnrollment",
    "ObserverEnrollment",
    "DesignerEnrollment",
]


_PER_PAGE_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 50,
    "description": "Items per page (Canvas caps at 100). Adapter auto-follows up to 10 pages.",
}

_PAGE_URL_PROP = {
    "type": "string",
    "description": "Resume cursor: the next_page_url returned by a prior call to this capability",
}


def _int_prop(description: str, minimum: int = 0):
    return {"type": "integer", "minimum": minimum, "description": description}


def _number_prop(description: str):
    return {"type": "number", "minimum": 0, "description": description}


def _choice_prop(values: list, description: str):
    return {"type": "string", "enum": values, "description": description}


def _ids_prop(description: str):
    return {"type": "array", "items": {"type": "string"}, "description": description}


def _date_prop(description: str):
    return {"type": "string", "format": "date", "description": description}


def _account_child_prop(name: str, source: str, key: str, label: str):
    return {
        "type": "string",
        "description": f"{name} from {source}",
        "x-enum-from": source,
        "x-enum-from-args": {"account_id": "$param:account_id"},
        "x-enum-value-path": f"$.{key}[*].id",
        "x-enum-label-path": f"$.{key}[*].{label}",
        "x-enum-depends-on": ["account_id"],
    }


def _term_id_prop():
    return _account_child_prop(
        "Enrollment term ID", "canvas.list_enrollment_terms", "enrollment_terms", "name"
    )


def _role_id_prop():
    return _account_child_prop("Role ID", "canvas.list_roles", "roles", "label")


def _notification_id_prop():
    return _account_child_prop(
        "Notification ID",
        "canvas.list_account_notifications",
        "notifications",
        "subject",
    )


def _report_type_prop():
    return {
        "type": "string",
        "description": "Report type, e.g. grade_export_csv, from canvas.list_account_reports",
        "x-enum-from": "canvas.list_account_reports",
        "x-enum-from-args": {"account_id": "$param:account_id"},
        "x-enum-value-path": "$.reports[*].report",
        "x-enum-label-path": "$.reports[*].title",
        "x-enum-depends-on": ["account_id"],
    }


def _course_setting_props() -> dict:
    flags = {
        "allow_student_discussion_topics": "Students may start discussion topics",
        "allow_student_forum_attachments": "Students may attach files to discussions",
        "allow_student_discussion_editing": "Students may edit their own discussion posts",
        "allow_student_organized_groups": "Students may create their own groups",
        "hide_final_grades": "Hide totals in the student grades summary",
        "hide_distribution_graphs": "Hide grade distribution graphs from students",
        "lock_all_announcements": "Stop replies to announcements",
        "restrict_student_past_view": "Students cannot see the course after it ends",
        "restrict_student_future_view": "Students cannot see the course before it starts",
        "show_announcements_on_home_page": "Show recent announcements on the home page",
        "syllabus_course_summary": "Show the course summary on the syllabus page",
    }
    props = {k: _bool_prop(v) for k, v in flags.items()}
    props["home_page_announcement_limit"] = _int_prop(
        "How many announcements to show on the home page", 1
    )
    return props


def _late_policy_props() -> dict:
    return {
        "late_submission_deduction_enabled": _bool_prop("Deduct points for late work"),
        "late_submission_deduction": _number_prop("Percent deducted per interval late"),
        "late_submission_interval": _choice_prop(
            ["hour", "day"], "Interval the late deduction applies to"
        ),
        "late_submission_minimum_percent_enabled": _bool_prop(
            "Keep late grades above a floor"
        ),
        "late_submission_minimum_percent": _number_prop(
            "Lowest percent a late submission can get"
        ),
        "missing_submission_deduction_enabled": _bool_prop(
            "Give missing work an automatic grade"
        ),
        "missing_submission_deduction": _number_prop(
            "Percent deducted from missing submissions"
        ),
    }


def _section_write_props() -> dict:
    return {
        "name": _text_prop(
            "Shown on the roster and in the gradebook, e.g. Section 002"
        ),
        "start_at": _datetime_prop("Section start time in ISO 8601"),
        "end_at": _datetime_prop("Section end time in ISO 8601"),
        "restrict_enrollments_to_section_dates": _bool_prop(
            "Limit access to the section dates"
        ),
    }


def _user_write_props() -> dict:
    return {
        "name": _text_prop("The user's full name, e.g. Ada Lovelace"),
        "short_name": _text_prop("Name shown in discussions and the inbox, e.g. Ada"),
        "sortable_name": _text_prop("Name used for sorting, e.g. Doe, Jane"),
        "time_zone": _text_prop("IANA time zone, e.g. America/Denver"),
        "locale": _text_prop("Language code, e.g. en or es"),
    }


def _account_write_props() -> dict:
    return {
        "name": _text_prop("Shown in the admin account list, e.g. School of Science"),
        "default_time_zone": _text_prop("IANA time zone, e.g. America/Denver"),
        "default_storage_quota_mb": _int_prop("Default course storage quota in MB"),
        "default_user_storage_quota_mb": _int_prop("Default user storage quota in MB"),
        "default_group_storage_quota_mb": _int_prop(
            "Default group storage quota in MB"
        ),
    }


def _term_props() -> dict:
    return {
        "name": _text_prop("Shown in course lists, e.g. Fall 2026"),
        "start_at": _datetime_prop("Term start time in ISO 8601"),
        "end_at": _datetime_prop("Term end time in ISO 8601"),
        "sis_term_id": _text_prop("SIS ID for the term"),
    }


def _notice_props() -> dict:
    return {
        "subject": _text_prop("Notification headline"),
        "message": _text_prop("Notification body as HTML"),
        "start_at": _datetime_prop("When to start showing it, in ISO 8601"),
        "end_at": _datetime_prop("When to stop showing it, in ISO 8601"),
        "icon": _choice_prop(
            ["warning", "information", "question", "error", "calendar"],
            "Icon shown next to the notification",
        ),
    }


_PERMISSIONS_PROP = {
    "type": "object",
    "additionalProperties": {
        "type": "object",
        "properties": {
            "enabled": {"type": "boolean", "description": "Grant the permission"},
            "locked": {
                "type": "boolean",
                "description": "Stop sub-accounts changing it",
            },
        },
    },
    "description": "Permission names, e.g. manage_courses, mapped to enabled and locked",
}

_TAB_ID_PROP = _course_child_prop(
    "Tab ID", "canvas.list_course_tabs", "tabs", "id", "label"
)

_CHANNEL_ID_PROP = {
    "type": "string",
    "description": "Communication channel ID from canvas.list_communication_channels",
}

_ROLE_TYPES = [
    "AccountMembership",
    "StudentEnrollment",
    "TeacherEnrollment",
    "TaEnrollment",
    "ObserverEnrollment",
    "DesignerEnrollment",
]

_ENROLLMENT_STATES = ["active", "invited", "creation_pending", "inactive", "completed"]

_REPORT_RUN_ID_PROP = {
    "type": "string",
    "description": "Report run ID from canvas.list_account_report_runs",
}


def _assignment_child_prop(name: str, source: str, key: str, label: str):
    return {
        "type": "string",
        "description": f"{name} from {source}",
        "x-enum-from": source,
        "x-enum-from-args": {
            "course_id": "$param:course_id",
            "assignment_id": "$param:assignment_id",
        },
        "x-enum-value-path": f"$.{key}[*].id",
        "x-enum-label-path": f"$.{key}[*].{label}",
        "x-enum-depends-on": ["course_id", "assignment_id"],
    }


def _quiz_child_prop(name: str, source: str, key: str, label: str):
    return {
        "type": "string",
        "description": f"{name} from {source}",
        "x-enum-from": source,
        "x-enum-from-args": {
            "course_id": "$param:course_id",
            "quiz_id": "$param:quiz_id",
        },
        "x-enum-value-path": f"$.{key}[*].id",
        "x-enum-label-path": f"$.{key}[*].{label}",
        "x-enum-depends-on": ["course_id", "quiz_id"],
    }


def _override_id_prop():
    return _assignment_child_prop(
        "Override ID", "canvas.list_assignment_overrides", "overrides", "title"
    )


def _question_id_prop():
    return _quiz_child_prop(
        "Question ID", "canvas.list_quiz_questions", "questions", "question_name"
    )


def _quiz_report_id_prop():
    return _quiz_child_prop(
        "Quiz report ID", "canvas.list_quiz_reports", "reports", "report_type"
    )


def _new_quiz_id_prop():
    return _course_child_prop(
        "New Quiz ID (its assignment ID)",
        "canvas.list_new_quizzes",
        "quizzes",
        "id",
        "title",
    )


def _new_quiz_item_id_prop():
    return {
        "type": "string",
        "description": "Quiz item ID from canvas.list_new_quiz_items",
        "x-enum-from": "canvas.list_new_quiz_items",
        "x-enum-from-args": {
            "course_id": "$param:course_id",
            "quiz_id": "$param:quiz_id",
        },
        "x-enum-value-path": "$.items[*].id",
        "x-enum-label-path": "$.items[*].entry.title",
        "x-enum-depends-on": ["course_id", "quiz_id"],
    }


def _grading_standard_id_prop():
    return _course_child_prop(
        "Grading scheme ID",
        "canvas.list_grading_standards",
        "grading_standards",
        "id",
        "title",
    )


def _column_id_prop():
    return _course_child_prop(
        "Gradebook column ID", "canvas.list_custom_columns", "columns", "id", "title"
    )


_QUIZ_SUBMISSION_ID_PROP = {
    "type": "string",
    "description": "Quiz submission ID from canvas.list_quiz_submissions",
}

_QUIZ_GROUP_ID_PROP = {
    "type": "string",
    "description": "Question group ID, from create_quiz_group or a question's quiz_group_id",
}

_SUBMISSION_ID_PROP = {
    "type": "string",
    "description": "Submission ID (not user ID) from canvas.list_submissions",
}


def _override_props() -> dict:
    return {
        "student_ids": _ids_prop("Students this override applies to, from the roster"),
        "course_section_id": _section_id_prop(),
        "group_id": _text_prop(
            "Group ID, for group assignments, from list_course_groups"
        ),
        "title": _text_prop("Override name; required when using student_ids"),
        **_schedule_props("override"),
    }


def _assignment_group_props() -> dict:
    return {
        "name": _text_prop("Assignment group name"),
        "position": _int_prop("Position among the course's groups", 1),
        "group_weight": _number_prop(
            "Percent of the final grade, if groups are weighted"
        ),
        "drop_lowest": _int_prop("Drop this many lowest scores"),
        "drop_highest": _int_prop("Drop this many highest scores"),
        "never_drop": _ids_prop("Assignment IDs never dropped, from list_assignments"),
    }


def _extensions_prop(fields: dict, what: str):
    return {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "user_id": _text_prop("Canvas user ID of the student"),
                **fields,
            },
            "required": ["user_id"],
        },
        "description": f"One row per student getting extra {what}",
    }


_RUBRIC_RATING = {
    "type": "object",
    "properties": {
        "description": _text_prop("Rating name, e.g. Full marks"),
        "long_description": _text_prop("Rating details"),
        "points": _number_prop("Points for this rating"),
    },
}


def _rubric_props() -> dict:
    return {
        "title": _text_prop("Shown above the rubric, e.g. Lab Report Rubric"),
        "criteria": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "description": _text_prop("Criterion name"),
                    "long_description": _text_prop("Criterion details"),
                    "points": _number_prop("Maximum points for the criterion"),
                    "ratings": {
                        "type": "array",
                        "items": _RUBRIC_RATING,
                        "description": "Rating levels, highest first",
                    },
                },
                "required": ["description", "points"],
            },
            "description": "Criteria in display order",
        },
        "free_form_criterion_comments": _bool_prop(
            "Graders write comments instead of picking ratings"
        ),
        "association_id": _text_prop("Assignment or course ID to attach the rubric to"),
        "association_type": _choice_prop(
            ["Assignment", "Course", "Account"], "Kind of object association_id is"
        ),
        "use_for_grading": _bool_prop("Use rubric scores as the assignment grade"),
        "purpose": _choice_prop(
            ["grading", "bookmark"], "grading attaches it to grade"
        ),
    }


_QUESTION_TYPES = [
    "multiple_choice_question",
    "true_false_question",
    "short_answer_question",
    "fill_in_multiple_blanks_question",
    "multiple_answers_question",
    "multiple_dropdowns_question",
    "matching_question",
    "numerical_question",
    "calculated_question",
    "essay_question",
    "file_upload_question",
    "text_only_question",
]


def _question_props() -> dict:
    return {
        "question_name": _text_prop("Label shown in quiz results, e.g. Question 3"),
        "question_text": _text_prop("Question body as HTML"),
        "question_type": _choice_prop(_QUESTION_TYPES, "Kind of question"),
        "points_possible": _number_prop("Points the question is worth"),
        "position": _int_prop("Position in the quiz", 1),
        "quiz_group_id": _QUIZ_GROUP_ID_PROP,
        "correct_comments": _text_prop("Feedback for a correct answer"),
        "incorrect_comments": _text_prop("Feedback for a wrong answer"),
        "neutral_comments": _text_prop("Feedback shown either way"),
        "answers": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "answer_text": _text_prop("Answer text"),
                    "answer_html": _text_prop("Answer as HTML"),
                    "answer_weight": _number_prop("100 for correct, 0 for wrong"),
                    "answer_comments": _text_prop("Feedback when picked"),
                    "answer_match_left": _text_prop("Left side, for matching"),
                    "answer_match_right": _text_prop("Right side, for matching"),
                    "numerical_answer_type": _choice_prop(
                        ["exact_answer", "range_answer", "precision_answer"],
                        "How a numerical answer is checked",
                    ),
                    "exact": _number_prop("Exact value, for numerical answers"),
                    "margin": _number_prop("Allowed error, for numerical answers"),
                    "blank_id": _text_prop(
                        "Blank this answer fills, for fill-in-blanks"
                    ),
                },
            },
            "description": "Answer choices",
        },
    }


def _quiz_group_props() -> dict:
    return {
        "name": _text_prop("Question group name"),
        "pick_count": _int_prop("How many questions to draw from the group", 1),
        "question_points": _number_prop("Points for each drawn question"),
        "position": _int_prop("Position in the quiz", 1),
    }


def _new_quiz_props() -> dict:
    return {
        "title": _text_prop("Shown to students, e.g. Week 3 Check-in"),
        "instructions": _text_prop("Instructions as HTML"),
        "points_possible": _number_prop("Maximum points"),
        **_schedule_props("quiz"),
        "assignment_group_id": _assignment_group_id_prop(),
        "grading_type": _choice_prop(
            ["pass_fail", "percent", "letter_grade", "gpa_scale", "points"],
            "How the grade is shown",
        ),
    }


def _new_quiz_item_props() -> dict:
    return {
        "position": _int_prop("Position in the quiz", 1),
        "points_possible": _number_prop("Points for the item"),
        "title": _text_prop("Label shown in the item list, e.g. Question 1"),
        "item_body": _text_prop("Question body as HTML"),
        "interaction_type_slug": _choice_prop(
            [
                "choice",
                "true-false",
                "essay",
                "multi-answer",
                "matching",
                "categorization",
                "fill-blank",
                "file-upload",
                "formula",
                "ordering",
                "rich-fill-blank",
                "hot-spot",
                "numeric",
            ],
            "Question type",
        ),
        "interaction_data": {
            "type": "object",
            "description": "Choices and layout for the question type, per the New Quizzes API",
        },
        "scoring_algorithm": _text_prop(
            "Scoring rule, e.g. Equivalence or AllOrNothing"
        ),
        "scoring_data": {
            "type": "object",
            "description": "Correct answer data for the question type, e.g. {value: choice_id}",
        },
        "properties": {
            "type": "object",
            "description": "Extra type options, e.g. shuffle rules",
        },
        "calculator_type": _choice_prop(
            ["none", "basic", "scientific"], "Calculator offered to students"
        ),
    }


def _column_props() -> dict:
    return {
        "title": _text_prop("Gradebook column header, e.g. Attendance notes"),
        "position": _int_prop("Position among custom columns", 1),
        "hidden": _bool_prop("Hide the column in the gradebook"),
        "teacher_notes": _bool_prop("Make this the Notes column"),
        "read_only": _bool_prop("Stop edits from the gradebook"),
    }


def _module_item_id_prop():
    return {
        "type": "string",
        "description": "Module item ID from canvas.list_module_items",
        "x-enum-from": "canvas.list_module_items",
        "x-enum-from-args": {
            "course_id": "$param:course_id",
            "module_id": "$param:module_id",
        },
        "x-enum-value-path": "$.items[*].id",
        "x-enum-label-path": "$.items[*].title",
        "x-enum-depends-on": ["course_id", "module_id"],
    }


def _folder_id_prop(description: str = ""):
    prop = _course_child_prop(
        "Folder ID", "canvas.list_course_folders", "folders", "id", "full_name"
    )
    if description:
        prop["description"] = description
    return prop


def _export_id_prop():
    return _course_child_prop(
        "Export ID", "canvas.list_content_exports", "exports", "id", "export_type"
    )


def _migration_id_prop():
    return _course_child_prop(
        "Migration ID",
        "canvas.list_content_migrations",
        "migrations",
        "id",
        "migration_type",
    )


def _outcome_group_id_prop():
    return _course_child_prop(
        "Outcome group ID",
        "canvas.list_outcome_groups",
        "outcome_groups",
        "id",
        "title",
    )


_REVISION_ID_PROP = {
    "type": "string",
    "description": "Revision number from canvas.list_page_revisions, or latest",
}

_SHARE_ID_PROP = {
    "type": "string",
    "description": "Content share ID from canvas.list_content_shares",
    "x-enum-from": "canvas.list_content_shares",
    "x-enum-value-path": "$.shares[*].id",
    "x-enum-label-path": "$.shares[*].name",
}

_OUTCOME_ID_PROP = {
    "type": "string",
    "description": "Outcome ID from canvas.list_outcome_group_outcomes",
}


def _file_write_props() -> dict:
    return {
        "name": _text_prop(
            "File name shown in Files, with extension, e.g. syllabus.pdf"
        ),
        "parent_folder_id": _folder_id_prop(
            "Folder to move it into, from list_course_folders"
        ),
        "on_duplicate": _choice_prop(
            ["overwrite", "rename"], "What to do if the name is taken"
        ),
        "lock_at": _datetime_prop("Lock the file at this ISO 8601 time"),
        "unlock_at": _datetime_prop("Unlock the file at this ISO 8601 time"),
        "locked": _bool_prop("Lock the file now"),
        "hidden": _bool_prop("Hide the file from the file list"),
    }


def _folder_write_props() -> dict:
    return {
        "name": _text_prop("Shown in the Files tab, e.g. Lab Handouts"),
        "parent_folder_id": _folder_id_prop("Parent folder, from list_course_folders"),
        "lock_at": _datetime_prop("Lock the folder at this ISO 8601 time"),
        "unlock_at": _datetime_prop("Unlock the folder at this ISO 8601 time"),
        "locked": _bool_prop("Lock the folder now"),
        "hidden": _bool_prop("Hide the folder from the file list"),
        "position": _int_prop("Position among sibling folders", 1),
    }


def _file_filter_props() -> dict:
    return {
        "search_term": _search_term_prop(),
        "content_types": _ids_prop("Only these MIME types or prefixes, e.g. image"),
        "sort": _choice_prop(
            ["name", "size", "created_at", "updated_at", "content_type"],
            "Field to sort files by",
        ),
        "order": _SORT_ORDER_PROP,
    }


def _outcome_props() -> dict:
    return {
        "title": _text_prop("Shown in the outcomes list, e.g. Analyze primary sources"),
        "display_name": _text_prop("Short name shown in the gradebook"),
        "description": _text_prop("Outcome details as HTML"),
        "vendor_guid": _text_prop("External ID for the outcome"),
        "mastery_points": _number_prop("Score that counts as mastery"),
        "ratings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "description": _text_prop("Rating name, e.g. Exceeds"),
                    "points": _number_prop("Points for this rating"),
                },
            },
            "description": "Rating levels, highest first",
        },
        "calculation_method": _choice_prop(
            ["decaying_average", "n_mastery", "latest", "highest", "average"],
            "How scores combine into mastery",
        ),
        "calculation_int": _int_prop("Weight or count used by the calculation method"),
    }


def _outcome_filter_props() -> dict:
    return {
        "user_ids": _ids_prop("Only these students' Canvas user IDs"),
        "outcome_ids": _ids_prop("Only these outcome IDs"),
        "include": _ids_prop("Extra data, e.g. outcomes, users, or alignments"),
    }


def _group_category_id_prop():
    return _course_child_prop(
        "Group set ID",
        "canvas.list_group_categories",
        "group_categories",
        "id",
        "name",
    )


def _appointment_group_id_prop():
    return {
        "type": "string",
        "description": "Appointment group ID from canvas.list_appointment_groups",
        "x-enum-from": "canvas.list_appointment_groups",
        "x-enum-value-path": "$.appointment_groups[*].id",
        "x-enum-label-path": "$.appointment_groups[*].title",
    }


def _planner_note_id_prop():
    return {
        "type": "string",
        "description": "Planner note ID from canvas.list_planner_notes",
        "x-enum-from": "canvas.list_planner_notes",
        "x-enum-value-path": "$.notes[*].id",
        "x-enum-label-path": "$.notes[*].title",
    }


def _planner_override_id_prop():
    return {
        "type": "string",
        "description": "Planner override ID from canvas.list_planner_overrides",
        "x-enum-from": "canvas.list_planner_overrides",
        "x-enum-value-path": "$.overrides[*].id",
        "x-enum-label-path": "$.overrides[*].plannable_type",
    }


def _bookmark_id_prop():
    return {
        "type": "string",
        "description": "Bookmark ID from canvas.list_bookmarks",
        "x-enum-from": "canvas.list_bookmarks",
        "x-enum-value-path": "$.bookmarks[*].id",
        "x-enum-label-path": "$.bookmarks[*].name",
    }


_MEMBERSHIP_ID_PROP = {
    "type": "string",
    "description": "Membership ID from canvas.list_group_memberships",
}


def _group_category_props() -> dict:
    return {
        "name": _text_prop("Group set name"),
        "self_signup": _choice_prop(
            ["enabled", "restricted"],
            "Let students join groups; restricted keeps sections apart",
        ),
        "auto_leader": _choice_prop(
            ["first", "random"], "Pick a group leader automatically"
        ),
        "group_limit": _int_prop("Most members per group, for self sign-up", 1),
        "create_group_count": _int_prop("Create this many empty groups", 1),
    }


def _group_props() -> dict:
    return {
        "name": _text_prop("Shown to group members, e.g. Lab Team A"),
        "description": _text_prop("Shown on the group's home page"),
        "is_public": _bool_prop("Anyone can see the group"),
        "join_level": _choice_prop(
            ["parent_context_auto_join", "parent_context_request", "invitation_only"],
            "How users join",
        ),
        "storage_quota_mb": _int_prop("File storage quota in MB"),
    }


def _appointment_props() -> dict:
    return {
        "context_codes": _ids_prop("Courses offering the slots, e.g. course_123"),
        "sub_context_codes": _ids_prop("Limit to sections, e.g. course_section_456"),
        "title": _text_prop("Appointment group title"),
        "description": _text_prop("Details shown to students"),
        "location_name": _text_prop("Where appointments happen"),
        "location_address": _text_prop("Street address of the location"),
        "participants_per_appointment": _int_prop("Most people per slot", 1),
        "min_appointments_per_participant": _int_prop("Slots each student must book"),
        "max_appointments_per_participant": _int_prop(
            "Most slots each student may book", 1
        ),
        "participant_visibility": _choice_prop(
            ["private", "protected"], "protected lets students see who else signed up"
        ),
        "publish": _bool_prop("Open the slots for booking now"),
        "slots": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "start_at": _datetime_prop("Slot start in ISO 8601"),
                    "end_at": _datetime_prop("Slot end in ISO 8601"),
                },
                "required": ["start_at", "end_at"],
            },
            "description": "Time slots to add",
        },
    }


def _planner_note_props() -> dict:
    return {
        "title": _text_prop("Shown in the planner, e.g. Read chapter 4"),
        "details": _text_prop("Body text of the planner note"),
        "todo_date": _datetime_prop("When the note shows in the planner, in ISO 8601"),
        "course_id": _course_id_prop()
        | {"description": "Course to file the note under, from canvas.list_courses"},
        "linked_object_type": _choice_prop(
            ["announcement", "assignment", "discussion_topic", "wiki_page", "quiz"],
            "Kind of item the note is about",
        ),
        "linked_object_id": _text_prop("ID of the item the note is about"),
    }


_PLANNABLE_TYPES = [
    "announcement",
    "assignment",
    "discussion_topic",
    "quiz",
    "wiki_page",
    "planner_note",
    "calendar_event",
    "assessment_request",
    "sub_assignment",
]


def _bookmark_props() -> dict:
    return {
        "name": _text_prop("Label in your bookmark list, e.g. Bio 200 grades"),
        "url": _text_prop("Canvas path to bookmark, e.g. /courses/123"),
        "position": _int_prop("Position in the bookmark list", 1),
    }


def _tool_id_prop():
    return _course_child_prop(
        "External tool ID", "canvas.list_external_tools", "tools", "id", "name"
    )


_STUDENT_ID_PROP = {
    "type": "string",
    "description": "Canvas user ID of the student, from canvas.list_students",
}

_EPORTFOLIO_ID_PROP = {
    "type": "string",
    "description": "ePortfolio ID from canvas.list_eportfolios",
}


_DEFAULT_SCOPE_OPTIONS = [
    {
        "scope": "default",
        "label": "Read courses, assignments, submissions, students, announcements, modules, and grades",
        "capabilities": [
            "canvas.list_courses",
            "canvas.get_course",
            "canvas.list_assignments",
            "canvas.get_assignment",
            "canvas.list_submissions",
            "canvas.get_submission",
            "canvas.list_students",
            "canvas.list_announcements",
            "canvas.list_modules",
            "canvas.list_grades",
            "canvas.list_quizzes",
            "canvas.get_quiz",
            "canvas.get_self",
            "canvas.get_user_profile",
            "canvas.list_course_users",
            "canvas.get_course_user",
            "canvas.get_course_settings",
            "canvas.list_sections",
            "canvas.get_section",
            "canvas.list_enrollments",
            "canvas.list_accounts",
            "canvas.get_account",
            "canvas.list_my_groups",
            "canvas.list_course_groups",
            "canvas.get_group",
            "canvas.list_group_users",
            "canvas.list_assignment_groups",
            "canvas.list_missing_submissions",
            "canvas.list_quiz_submissions",
            "canvas.list_rubrics",
            "canvas.get_rubric",
            "canvas.list_grading_periods",
            "canvas.list_discussion_topics",
            "canvas.get_discussion_topic",
            "canvas.get_discussion_view",
            "canvas.list_discussion_entries",
            "canvas.list_discussion_replies",
            "canvas.list_pages",
            "canvas.get_page",
            "canvas.get_module",
            "canvas.list_module_items",
            "canvas.list_course_files",
            "canvas.get_file",
            "canvas.list_course_folders",
            "canvas.list_calendar_events",
            "canvas.get_calendar_event",
            "canvas.list_conversations",
            "canvas.get_conversation",
            "canvas.list_planner_items",
            "canvas.list_todo_items",
            "canvas.list_upcoming_events",
            "canvas.list_course_activity_stream",
            "canvas.list_course_todo",
            "canvas.get_course_permissions",
            "canvas.list_course_tabs",
            "canvas.get_late_policy",
            "canvas.list_effective_due_dates",
            "canvas.list_course_features",
            "canvas.list_user_courses",
            "canvas.search_course_catalog",
            "canvas.list_section_enrollments",
            "canvas.list_user_enrollments",
            "canvas.list_account_users",
            "canvas.list_page_views",
            "canvas.list_activity_stream",
            "canvas.get_activity_stream_summary",
            "canvas.list_recent_history",
            "canvas.list_observees",
            "canvas.list_communication_channels",
            "canvas.list_notification_preferences",
            "canvas.list_sub_accounts",
            "canvas.list_account_courses",
            "canvas.list_enrollment_terms",
            "canvas.list_account_admins",
            "canvas.list_roles",
            "canvas.get_role",
            "canvas.list_account_notifications",
            "canvas.list_account_reports",
            "canvas.list_account_report_runs",
            "canvas.get_account_report",
            "canvas.list_account_calendars",
            "canvas.get_blueprint_template",
            "canvas.list_blueprint_associations",
            "canvas.list_blueprint_migrations",
            "canvas.list_assignment_overrides",
            "canvas.get_assignment_override",
            "canvas.list_user_assignments",
            "canvas.get_assignment_score_statistics",
            "canvas.get_assignment_group",
            "canvas.list_course_submissions",
            "canvas.get_submission_summary",
            "canvas.list_gradeable_students",
            "canvas.list_peer_reviews",
            "canvas.get_quiz_submission",
            "canvas.list_quiz_submission_events",
            "canvas.list_quiz_questions",
            "canvas.get_quiz_question",
            "canvas.get_quiz_group",
            "canvas.list_quiz_reports",
            "canvas.get_quiz_report",
            "canvas.get_quiz_statistics",
            "canvas.list_new_quizzes",
            "canvas.get_new_quiz",
            "canvas.list_new_quiz_items",
            "canvas.get_new_quiz_item",
            "canvas.list_grading_standards",
            "canvas.get_grading_standard",
            "canvas.list_custom_columns",
            "canvas.list_custom_column_data",
            "canvas.list_gradebook_history_days",
            "canvas.list_gradebook_history_feed",
            "canvas.list_grade_change_events",
            "canvas.list_course_audit_events",
            "canvas.list_group_discussion_topics",
            "canvas.list_page_revisions",
            "canvas.get_page_revision",
            "canvas.get_front_page",
            "canvas.get_module_item",
            "canvas.get_module_item_sequence",
            "canvas.get_folder",
            "canvas.list_folder_files",
            "canvas.list_folder_subfolders",
            "canvas.get_course_files_quota",
            "canvas.list_my_files",
            "canvas.get_my_files_quota",
            "canvas.list_content_licenses",
            "canvas.list_content_exports",
            "canvas.get_content_export",
            "canvas.list_content_migrations",
            "canvas.get_content_migration",
            "canvas.get_progress",
            "canvas.list_migration_issues",
            "canvas.list_migrators",
            "canvas.list_content_shares",
            "canvas.get_root_outcome_group",
            "canvas.list_outcome_groups",
            "canvas.get_outcome_group",
            "canvas.list_outcome_group_links",
            "canvas.list_outcome_group_outcomes",
            "canvas.list_outcome_subgroups",
            "canvas.get_outcome",
            "canvas.list_outcome_results",
            "canvas.list_outcome_rollups",
            "canvas.list_outcome_alignments",
            "canvas.get_outcome_proficiency",
            "canvas.list_group_categories",
            "canvas.get_group_category",
            "canvas.list_category_groups",
            "canvas.list_category_users",
            "canvas.list_group_memberships",
            "canvas.list_appointment_groups",
            "canvas.get_appointment_group",
            "canvas.list_appointment_group_users",
            "canvas.get_next_appointment",
            "canvas.get_unread_count",
            "canvas.find_recipients",
            "canvas.list_planner_notes",
            "canvas.get_planner_note",
            "canvas.list_planner_overrides",
            "canvas.list_favorite_courses",
            "canvas.list_favorite_groups",
            "canvas.list_bookmarks",
            "canvas.get_bookmark",
            "canvas.get_course_activity_analytics",
            "canvas.get_course_assignment_analytics",
            "canvas.list_student_summaries",
            "canvas.get_student_activity_analytics",
            "canvas.get_student_assignment_analytics",
            "canvas.get_student_messaging_analytics",
            "canvas.get_account_analytics",
            "canvas.list_external_tools",
            "canvas.get_external_tool",
            "canvas.list_course_conferences",
            "canvas.list_my_conferences",
            "canvas.list_course_collaborations",
            "canvas.list_collaboration_members",
            "canvas.list_eportfolios",
            "canvas.get_eportfolio",
            "canvas.list_eportfolio_pages",
            "canvas.list_course_media_objects",
            "canvas.search_course_content",
        ],
        "default": True,
    },
    {
        "scope": "write",
        "label": "Change courses, rosters, and coursework, post content, and send messages",
        "capabilities": [
            "canvas.update_course",
            "canvas.create_section",
            "canvas.enroll_user",
            "canvas.remove_enrollment",
            "canvas.create_assignment",
            "canvas.update_assignment",
            "canvas.delete_assignment",
            "canvas.grade_submission",
            "canvas.submit_assignment",
            "canvas.create_quiz",
            "canvas.update_quiz",
            "canvas.delete_quiz",
            "canvas.create_discussion_topic",
            "canvas.create_announcement",
            "canvas.update_discussion_topic",
            "canvas.delete_discussion_topic",
            "canvas.post_discussion_entry",
            "canvas.reply_to_discussion_entry",
            "canvas.create_page",
            "canvas.update_page",
            "canvas.delete_page",
            "canvas.create_module",
            "canvas.update_module",
            "canvas.delete_module",
            "canvas.create_module_item",
            "canvas.delete_file",
            "canvas.create_calendar_event",
            "canvas.update_calendar_event",
            "canvas.delete_calendar_event",
            "canvas.create_conversation",
            "canvas.add_conversation_message",
            "canvas.update_conversation",
            "canvas.delete_conversation",
            "canvas.create_course",
            "canvas.delete_course",
            "canvas.update_course_settings",
            "canvas.reset_course_content",
            "canvas.update_course_tab",
            "canvas.update_late_policy",
            "canvas.set_course_feature",
            "canvas.update_section",
            "canvas.delete_section",
            "canvas.crosslist_section",
            "canvas.uncrosslist_section",
            "canvas.accept_enrollment",
            "canvas.reject_enrollment",
            "canvas.reactivate_enrollment",
            "canvas.set_last_attended",
            "canvas.create_user",
            "canvas.update_user",
            "canvas.add_observee",
            "canvas.remove_observee",
            "canvas.create_communication_channel",
            "canvas.delete_communication_channel",
            "canvas.update_notification_preference",
            "canvas.update_account",
            "canvas.create_sub_account",
            "canvas.create_enrollment_term",
            "canvas.update_enrollment_term",
            "canvas.delete_enrollment_term",
            "canvas.add_account_admin",
            "canvas.remove_account_admin",
            "canvas.create_role",
            "canvas.update_role",
            "canvas.deactivate_role",
            "canvas.create_account_notification",
            "canvas.update_account_notification",
            "canvas.close_account_notification",
            "canvas.start_account_report",
            "canvas.delete_account_report",
            "canvas.update_blueprint_associations",
            "canvas.sync_blueprint",
            "canvas.create_assignment_override",
            "canvas.update_assignment_override",
            "canvas.delete_assignment_override",
            "canvas.duplicate_assignment",
            "canvas.bulk_update_assignment_dates",
            "canvas.create_assignment_extensions",
            "canvas.create_assignment_group",
            "canvas.update_assignment_group",
            "canvas.delete_assignment_group",
            "canvas.bulk_grade_submissions",
            "canvas.set_submission_read",
            "canvas.update_submission_comment",
            "canvas.delete_submission_comment",
            "canvas.create_peer_review",
            "canvas.delete_peer_review",
            "canvas.create_rubric",
            "canvas.update_rubric",
            "canvas.delete_rubric",
            "canvas.create_quiz_question",
            "canvas.update_quiz_question",
            "canvas.delete_quiz_question",
            "canvas.create_quiz_group",
            "canvas.update_quiz_group",
            "canvas.delete_quiz_group",
            "canvas.create_quiz_report",
            "canvas.create_quiz_extensions",
            "canvas.create_new_quiz",
            "canvas.update_new_quiz",
            "canvas.delete_new_quiz",
            "canvas.create_new_quiz_item",
            "canvas.update_new_quiz_item",
            "canvas.delete_new_quiz_item",
            "canvas.create_grading_standard",
            "canvas.create_custom_column",
            "canvas.update_custom_column",
            "canvas.delete_custom_column",
            "canvas.update_custom_column_entry",
            "canvas.set_discussion_topic_read",
            "canvas.set_discussion_subscription",
            "canvas.update_discussion_entry",
            "canvas.delete_discussion_entry",
            "canvas.rate_discussion_entry",
            "canvas.set_discussion_entry_read",
            "canvas.revert_page",
            "canvas.update_module_item",
            "canvas.delete_module_item",
            "canvas.set_module_item_done",
            "canvas.mark_module_item_read",
            "canvas.select_mastery_path",
            "canvas.update_file",
            "canvas.create_folder",
            "canvas.update_folder",
            "canvas.delete_folder",
            "canvas.copy_file_to_folder",
            "canvas.set_usage_rights",
            "canvas.create_content_export",
            "canvas.copy_course_content",
            "canvas.create_content_share",
            "canvas.update_content_share",
            "canvas.delete_content_share",
            "canvas.create_outcome_subgroup",
            "canvas.update_outcome_group",
            "canvas.delete_outcome_group",
            "canvas.create_outcome",
            "canvas.link_outcome",
            "canvas.remove_outcome_link",
            "canvas.update_outcome",
            "canvas.create_group_category",
            "canvas.update_group_category",
            "canvas.delete_group_category",
            "canvas.assign_unassigned_members",
            "canvas.create_group",
            "canvas.update_group",
            "canvas.delete_group",
            "canvas.add_group_member",
            "canvas.update_group_membership",
            "canvas.remove_group_member",
            "canvas.invite_to_group",
            "canvas.reserve_time_slot",
            "canvas.create_appointment_group",
            "canvas.update_appointment_group",
            "canvas.delete_appointment_group",
            "canvas.batch_update_conversations",
            "canvas.mark_all_conversations_read",
            "canvas.add_conversation_recipients",
            "canvas.remove_conversation_messages",
            "canvas.create_planner_note",
            "canvas.update_planner_note",
            "canvas.delete_planner_note",
            "canvas.create_planner_override",
            "canvas.update_planner_override",
            "canvas.delete_planner_override",
            "canvas.add_favorite_course",
            "canvas.remove_favorite_course",
            "canvas.add_favorite_group",
            "canvas.remove_favorite_group",
            "canvas.create_bookmark",
            "canvas.update_bookmark",
            "canvas.delete_bookmark",
            "canvas.delete_external_tool",
        ],
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "canvas.list_courses",
        "provider": "canvas",
        "description": "List courses the authenticated user is enrolled in",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enrollment_state": {
                    "type": "string",
                    "enum": ["active", "invited_or_pending", "completed"],
                    "description": "Filter by enrollment state",
                },
                "enrollment_type": {
                    "type": "string",
                    "enum": ["teacher", "student", "ta", "observer", "designer"],
                    "description": "Filter by enrollment role",
                },
                "per_page": _PER_PAGE_PROP,
                "page_url": _PAGE_URL_PROP,
            },
        },
        "required_scopes": ["default"],
        "scope_options": _DEFAULT_SCOPE_OPTIONS,
    },
    {
        "capability_id": "canvas.get_course",
        "provider": "canvas",
        "description": "Get detailed information about a course",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
            },
            "required": ["course_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.list_assignments",
        "provider": "canvas",
        "description": "List assignments in a course",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "per_page": _PER_PAGE_PROP,
                "page_url": _PAGE_URL_PROP,
            },
            "required": ["course_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.get_assignment",
        "provider": "canvas",
        "description": "Get detailed information about an assignment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "assignment_id": _assignment_id_prop(),
            },
            "required": ["course_id", "assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.list_submissions",
        "provider": "canvas",
        "description": (
            "List submissions for an assignment. Response includes student work content "
            "(essays, code, file uploads). FERPA-relevant PII."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "assignment_id": _assignment_id_prop(),
                "per_page": _PER_PAGE_PROP,
                "page_url": _PAGE_URL_PROP,
            },
            "required": ["course_id", "assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.get_submission",
        "provider": "canvas",
        "description": "Get a single student's submission for an assignment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "assignment_id": _assignment_id_prop(),
                "user_id": {
                    "type": "string",
                    "description": (
                        "Student's user ID from canvas.list_students, 'self', or 'sis_user_id:...'"
                    ),
                },
            },
            "required": ["course_id", "assignment_id", "user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.list_students",
        "provider": "canvas",
        "description": (
            "List students enrolled in a course. Returns names and (when permitted) "
            "emails and SIS IDs. Student PII."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "per_page": _PER_PAGE_PROP,
                "page_url": _PAGE_URL_PROP,
            },
            "required": ["course_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.list_announcements",
        "provider": "canvas",
        "description": "List announcements posted in a course",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "start_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Only return announcements posted on or after this date",
                },
                "end_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Only return announcements posted on or before this date",
                },
                "per_page": _PER_PAGE_PROP,
                "page_url": _PAGE_URL_PROP,
            },
            "required": ["course_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.list_modules",
        "provider": "canvas",
        "description": "List modules in a course",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "per_page": _PER_PAGE_PROP,
                "page_url": _PAGE_URL_PROP,
            },
            "required": ["course_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.list_grades",
        "provider": "canvas",
        "description": (
            "List student enrollments with current grades for a course. "
            "FERPA-relevant academic records."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "per_page": _PER_PAGE_PROP,
                "page_url": _PAGE_URL_PROP,
            },
            "required": ["course_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.list_quizzes",
        "provider": "canvas",
        "description": "List quizzes for a course",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "per_page": _PER_PAGE_PROP,
                "page_url": _PAGE_URL_PROP,
            },
            "required": ["course_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "canvas.get_quiz",
        "provider": "canvas",
        "description": "Get a single quiz by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "course_id": _course_id_prop(),
                "quiz_id": _quiz_id_prop(),
            },
            "required": ["course_id", "quiz_id"],
        },
        "required_scopes": ["default"],
    },
    # ---- Users ---------------------------------------------------------------
    _read("canvas.get_self", "Get the Canvas user that owns the access token", {}),
    _read(
        "canvas.get_user_profile",
        "Get a user's profile (name, email, bio, time zone)",
        {"user_id": _user_id_prop()},
        ["user_id"],
    ),
    _read(
        "canvas.list_course_users",
        "List users in a course with optional role, state, and name filters. Roster PII.",
        _paged(
            {
                "course_id": _course_id_prop(),
                "search_term": _search_term_prop(),
                "enrollment_type": _enum_array_prop(
                    [
                        "teacher",
                        "student",
                        "student_view",
                        "ta",
                        "observer",
                        "designer",
                    ],
                    "Only return users with these course roles",
                ),
                "enrollment_state": _enum_array_prop(
                    ["active", "invited", "rejected", "completed", "inactive"],
                    "Only return users whose enrollment is in these states",
                ),
                "include": _enum_array_prop(
                    ["enrollments", "avatar_url", "email", "bio", "test_student"],
                    "Extra fields to include on each user",
                ),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.get_course_user",
        "Get one user in a course",
        {
            "course_id": _course_id_prop(),
            "user_id": _user_id_prop("canvas.list_course_users"),
        },
        ["course_id", "user_id"],
    ),
    # ---- Course management ---------------------------------------------------
    _write(
        "canvas.update_course",
        "Update course details or publish, conclude, or delete the course",
        {
            "course_id": _course_id_prop(),
            "name": _text_prop("Full name shown on the dashboard, e.g. Biology 200"),
            "course_code": _text_prop("New short course code, e.g. BIO-101"),
            "start_at": _datetime_prop("Course start time in ISO 8601"),
            "end_at": _datetime_prop("Course end time in ISO 8601"),
            "syllabus_body": _text_prop("Syllabus as HTML"),
            "public_description": _text_prop(
                "Public description shown in the course catalog"
            ),
            "default_view": {
                "type": "string",
                "enum": ["feed", "wiki", "modules", "syllabus", "assignments"],
                "description": "Page students land on when they open the course",
            },
            "is_public": _bool_prop(
                "Whether anyone can view the course without logging in"
            ),
            "event": {
                "type": "string",
                "enum": ["offer", "claim", "conclude", "delete", "undelete"],
                "description": "State change: offer publishes, claim unpublishes, delete removes",
            },
        },
        ["course_id"],
    ),
    _read(
        "canvas.get_course_settings",
        "Get a course's settings (discussion, grading, and visibility options)",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    # ---- Sections ------------------------------------------------------------
    _read(
        "canvas.list_sections",
        "List sections in a course",
        _paged(
            {
                "course_id": _course_id_prop(),
                "include": _enum_array_prop(
                    ["students", "total_students", "enrollments"],
                    "Extra data to include on each section",
                ),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.get_section",
        "Get one section of a course",
        {"course_id": _course_id_prop(), "section_id": _section_id_prop()},
        ["course_id", "section_id"],
    ),
    _write(
        "canvas.create_section",
        "Create a section in a course",
        {
            "course_id": _course_id_prop(),
            "name": _text_prop(
                "Shown on the roster and in the gradebook, e.g. Section 002"
            ),
            "start_at": _datetime_prop("Section start time in ISO 8601"),
            "end_at": _datetime_prop("Section end time in ISO 8601"),
            "restrict_enrollments_to_section_dates": _bool_prop(
                "Limit student access to the section start and end dates"
            ),
        },
        ["course_id", "name"],
    ),
    # ---- Enrollments ---------------------------------------------------------
    _read(
        "canvas.list_enrollments",
        "List enrollments in a course with role and state filters. Roster PII.",
        _paged(
            {
                "course_id": _course_id_prop(),
                "type": _enum_array_prop(
                    _ENROLLMENT_TYPES, "Only return these enrollment types"
                ),
                "state": _enum_array_prop(
                    [
                        "active",
                        "invited",
                        "creation_pending",
                        "deleted",
                        "rejected",
                        "completed",
                        "inactive",
                    ],
                    "Only return enrollments in these states",
                ),
                "user_id": _user_id_prop(),
                "include": _enum_array_prop(
                    ["avatar_url", "group_ids", "current_points", "uuid"],
                    "Extra fields to include on each enrollment",
                ),
            }
        ),
        ["course_id"],
    ),
    _write(
        "canvas.enroll_user",
        "Enroll a user in a course with a given role",
        {
            "course_id": _course_id_prop(),
            "user_id": _user_id_prop(),
            "type": {
                "type": "string",
                "enum": _ENROLLMENT_TYPES,
                "description": "Role the user gets in the course",
            },
            "enrollment_state": {
                "type": "string",
                "enum": ["active", "invited", "inactive"],
                "description": "Start state; invited sends the user an invitation",
            },
            "course_section_id": _section_id_prop(),
            "notify": _bool_prop("Email the user about the enrollment"),
            "limit_privileges_to_course_section": _bool_prop(
                "Restrict the user to their own section"
            ),
        },
        ["course_id", "user_id", "type"],
    ),
    _write(
        "canvas.remove_enrollment",
        "Conclude, deactivate, or delete a course enrollment",
        {
            "course_id": _course_id_prop(),
            "enrollment_id": _enrollment_id_prop(),
            "task": {
                "type": "string",
                "enum": ["conclude", "delete", "inactivate", "deactivate"],
                "default": "conclude",
                "description": "What to do with the enrollment; conclude keeps the record",
            },
        },
        ["course_id", "enrollment_id"],
    ),
    # ---- Accounts ------------------------------------------------------------
    _read(
        "canvas.list_accounts",
        "List accounts the token holder can administer",
        _paged({}),
    ),
    _read(
        "canvas.get_account",
        "Get one account",
        {"account_id": _account_id_prop()},
        ["account_id"],
    ),
    # ---- Groups --------------------------------------------------------------
    _read(
        "canvas.list_my_groups",
        "List groups the token holder belongs to",
        _paged(
            {
                "context_type": {
                    "type": "string",
                    "enum": ["Account", "Course"],
                    "description": "Only return groups in courses or in accounts",
                }
            }
        ),
    ),
    _read(
        "canvas.list_course_groups",
        "List groups in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_group",
        "Get one group",
        {"group_id": _group_id_prop()},
        ["group_id"],
    ),
    _read(
        "canvas.list_group_users",
        "List members of a group",
        _paged({"group_id": _group_id_prop(), "search_term": _search_term_prop()}),
        ["group_id"],
    ),
    # ---- Assignment writes ---------------------------------------------------
    _write(
        "canvas.create_assignment",
        "Create an assignment in a course",
        {"course_id": _course_id_prop(), **_assignment_props()},
        ["course_id", "name"],
    ),
    _write(
        "canvas.update_assignment",
        "Update an assignment's details, dates, or published state",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            **_assignment_props(),
        },
        ["course_id", "assignment_id"],
    ),
    _write(
        "canvas.delete_assignment",
        "Delete an assignment and its submissions from a course",
        {"course_id": _course_id_prop(), "assignment_id": _assignment_id_prop()},
        ["course_id", "assignment_id"],
    ),
    _read(
        "canvas.list_assignment_groups",
        "List assignment groups (grade categories and weights) in a course",
        _paged(
            {
                "course_id": _course_id_prop(),
                "include_assignments": _bool_prop("Include each group's assignments"),
            }
        ),
        ["course_id"],
    ),
    # ---- Submission writes ---------------------------------------------------
    _write(
        "canvas.grade_submission",
        "Grade or excuse a student's submission and optionally leave a comment",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "user_id": _SUBMISSION_USER_ID,
            "posted_grade": _text_prop(
                "Grade to post, e.g. 92, 92%, A-, pass, or complete"
            ),
            "excuse": _bool_prop("Excuse the student from this assignment"),
            "text_comment": _text_prop("Comment to add to the submission"),
        },
        ["course_id", "assignment_id", "user_id"],
    ),
    _write(
        "canvas.submit_assignment",
        "Submit text or a URL for an assignment as the token holder",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "submission_type": {
                "type": "string",
                "enum": ["online_text_entry", "online_url"],
                "description": "online_text_entry needs body; online_url needs url",
            },
            "body": _text_prop("Submission text as HTML, for online_text_entry"),
            "url": _text_prop("Link being submitted, for online_url"),
            "text_comment": _text_prop("Comment to attach to the submission"),
        },
        ["course_id", "assignment_id", "submission_type"],
    ),
    _read(
        "canvas.list_missing_submissions",
        "List past-due assignments a student has not submitted",
        _paged(
            {
                "user_id": {
                    "type": "string",
                    "default": "self",
                    "description": "Student's Canvas user ID, or 'self' for the token holder",
                },
                "course_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only include these course IDs from canvas.list_courses",
                },
                "filter": {
                    "type": "string",
                    "enum": ["submittable", "current_grading_period"],
                    "description": "Limit to assignments still open or in the current period",
                },
            }
        ),
    ),
    # ---- Quiz writes ---------------------------------------------------------
    _write(
        "canvas.create_quiz",
        "Create a classic quiz in a course",
        {"course_id": _course_id_prop(), **_quiz_props()},
        ["course_id", "title"],
    ),
    _write(
        "canvas.update_quiz",
        "Update a classic quiz's details, dates, or published state",
        {"course_id": _course_id_prop(), "quiz_id": _quiz_id_prop(), **_quiz_props()},
        ["course_id", "quiz_id"],
    ),
    _write(
        "canvas.delete_quiz",
        "Delete a classic quiz from a course",
        {"course_id": _course_id_prop(), "quiz_id": _quiz_id_prop()},
        ["course_id", "quiz_id"],
    ),
    _read(
        "canvas.list_quiz_submissions",
        "List student attempts for a classic quiz. FERPA-relevant.",
        _paged({"course_id": _course_id_prop(), "quiz_id": _quiz_id_prop()}),
        ["course_id", "quiz_id"],
    ),
    # ---- Rubrics and grading periods -----------------------------------------
    _read(
        "canvas.list_rubrics",
        "List rubrics in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_rubric",
        "Get a rubric's criteria, optionally with its assessments",
        {
            "course_id": _course_id_prop(),
            "rubric_id": _rubric_id_prop(),
            "include": {
                "type": "string",
                "enum": ["assessments", "graded_assessments", "peer_assessments"],
                "description": "Include completed rubric assessments of this kind",
            },
        },
        ["course_id", "rubric_id"],
    ),
    _read(
        "canvas.list_grading_periods",
        "List grading periods (terms or quarters) for a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    # ---- Discussions ---------------------------------------------------------
    _read(
        "canvas.list_discussion_topics",
        "List discussion topics in a course",
        _paged(
            {
                "course_id": _course_id_prop(),
                "search_term": _search_term_prop(),
                "scope": {
                    "type": "string",
                    "enum": ["locked", "unlocked", "pinned", "unpinned"],
                    "description": "Only return topics in this state",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["position", "recent_activity", "title"],
                    "description": "Sort order for the topics",
                },
                "only_announcements": _bool_prop(
                    "Return announcements instead of discussions"
                ),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.get_discussion_topic",
        "Get one discussion topic",
        {"course_id": _course_id_prop(), "topic_id": _topic_id_prop()},
        ["course_id", "topic_id"],
    ),
    _read(
        "canvas.get_discussion_view",
        "Get a topic's full threaded entries and participants in one response",
        {"course_id": _course_id_prop(), "topic_id": _topic_id_prop()},
        ["course_id", "topic_id"],
    ),
    _write(
        "canvas.create_discussion_topic",
        "Create a discussion topic in a course",
        {"course_id": _course_id_prop(), **_topic_props()},
        ["course_id", "title"],
    ),
    _write(
        "canvas.create_announcement",
        "Post an announcement to a course. Students are notified.",
        {
            "course_id": _course_id_prop(),
            "title": _text_prop("Shown to students, e.g. Exam moved to Friday"),
            "message": _text_prop("Announcement body as HTML"),
            "delayed_post_at": _datetime_prop(
                "Hold the announcement until this ISO 8601 time"
            ),
            "published": _bool_prop("Publish now; false saves a draft where allowed"),
        },
        ["course_id", "title", "message"],
    ),
    _write(
        "canvas.update_discussion_topic",
        "Update a discussion topic or announcement",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            **_topic_props(),
        },
        ["course_id", "topic_id"],
    ),
    _write(
        "canvas.delete_discussion_topic",
        "Delete a discussion topic or announcement and its replies",
        {"course_id": _course_id_prop(), "topic_id": _topic_id_prop()},
        ["course_id", "topic_id"],
    ),
    _read(
        "canvas.list_discussion_entries",
        "List top-level entries in a discussion topic",
        _paged({"course_id": _course_id_prop(), "topic_id": _topic_id_prop()}),
        ["course_id", "topic_id"],
    ),
    _read(
        "canvas.list_discussion_replies",
        "List replies to one discussion entry",
        _paged(
            {
                "course_id": _course_id_prop(),
                "topic_id": _topic_id_prop(),
                "entry_id": _ENTRY_ID_PROP,
            }
        ),
        ["course_id", "topic_id", "entry_id"],
    ),
    _write(
        "canvas.post_discussion_entry",
        "Post a new top-level entry to a discussion topic",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            "message": _text_prop("Entry text as HTML"),
        },
        ["course_id", "topic_id", "message"],
    ),
    _write(
        "canvas.reply_to_discussion_entry",
        "Reply to an entry in a discussion topic",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            "entry_id": _ENTRY_ID_PROP,
            "message": _text_prop("Reply text as HTML"),
        },
        ["course_id", "topic_id", "entry_id", "message"],
    ),
    # ---- Pages ---------------------------------------------------------------
    _read(
        "canvas.list_pages",
        "List wiki pages in a course",
        _paged(
            {
                "course_id": _course_id_prop(),
                "search_term": _search_term_prop(),
                "sort": {
                    "type": "string",
                    "enum": ["title", "created_at", "updated_at"],
                    "description": "Field to sort pages by",
                },
                "order": _SORT_ORDER_PROP,
                "published": _bool_prop(
                    "Only return published (true) or unpublished (false) pages"
                ),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.get_page",
        "Get a wiki page including its body",
        {"course_id": _course_id_prop(), "page_url": _page_url_prop()},
        ["course_id", "page_url"],
    ),
    _write(
        "canvas.create_page",
        "Create a wiki page in a course",
        {"course_id": _course_id_prop(), **_page_props()},
        ["course_id", "title"],
    ),
    _write(
        "canvas.update_page",
        "Update a wiki page's title, body, or settings",
        {"course_id": _course_id_prop(), "page_url": _page_url_prop(), **_page_props()},
        ["course_id", "page_url"],
    ),
    _write(
        "canvas.delete_page",
        "Delete a wiki page from a course",
        {"course_id": _course_id_prop(), "page_url": _page_url_prop()},
        ["course_id", "page_url"],
    ),
    # ---- Module writes and items ---------------------------------------------
    _read(
        "canvas.get_module",
        "Get one module, optionally with its items",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            "include": _enum_array_prop(
                ["items", "content_details"], "Extra data to include on the module"
            ),
        },
        ["course_id", "module_id"],
    ),
    _read(
        "canvas.list_module_items",
        "List items (pages, assignments, files, links) in a module",
        _paged(
            {
                "course_id": _course_id_prop(),
                "module_id": _module_id_prop(),
                "search_term": _search_term_prop(),
                "include": _enum_array_prop(
                    ["content_details"], "Include due dates and points for each item"
                ),
            }
        ),
        ["course_id", "module_id"],
    ),
    _write(
        "canvas.create_module",
        "Create a module in a course",
        {"course_id": _course_id_prop(), **_module_props()},
        ["course_id", "name"],
    ),
    _write(
        "canvas.update_module",
        "Update or publish a module",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            **_module_props(),
            "published": _bool_prop("Whether students can see the module"),
        },
        ["course_id", "module_id"],
    ),
    _write(
        "canvas.delete_module",
        "Delete a module (its content stays in the course)",
        {"course_id": _course_id_prop(), "module_id": _module_id_prop()},
        ["course_id", "module_id"],
    ),
    _write(
        "canvas.create_module_item",
        "Add an existing page, assignment, file, quiz, or link to a module",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            "type": {
                "type": "string",
                "enum": [
                    "File",
                    "Page",
                    "Discussion",
                    "Assignment",
                    "Quiz",
                    "SubHeader",
                    "ExternalUrl",
                    "ExternalTool",
                ],
                "description": "Kind of item to add",
            },
            "content_id": _text_prop(
                "ID of the file, assignment, quiz, or topic to add"
            ),
            "title": _text_prop("Item title; required for SubHeader and ExternalUrl"),
            "position": {
                "type": "integer",
                "minimum": 1,
                "description": "Position in the module",
            },
            "indent": {
                "type": "integer",
                "minimum": 0,
                "description": "Indent level, 0 for none",
            },
            "page_url": _text_prop(
                "Page URL slug from canvas.list_pages, for Page items"
            ),
            "external_url": _text_prop(
                "Link target, for ExternalUrl and ExternalTool items"
            ),
            "new_tab": _bool_prop("Open ExternalTool items in a new tab"),
        },
        ["course_id", "module_id", "type"],
    ),
    # ---- Files ---------------------------------------------------------------
    _read(
        "canvas.list_course_files",
        "List files in a course",
        _paged(
            {
                "course_id": _course_id_prop(),
                "search_term": _search_term_prop(),
                "content_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these MIME types or prefixes, e.g. image or application/pdf",
                },
                "sort": {
                    "type": "string",
                    "enum": [
                        "name",
                        "size",
                        "created_at",
                        "updated_at",
                        "content_type",
                    ],
                    "description": "Field to sort files by",
                },
                "order": _SORT_ORDER_PROP,
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.get_file",
        "Get a file's metadata and download URL",
        {"course_id": _course_id_prop(), "file_id": _file_id_prop()},
        ["course_id", "file_id"],
    ),
    _read(
        "canvas.list_course_folders",
        "List all folders in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _write(
        "canvas.delete_file",
        "Delete a file from a course",
        {"course_id": _course_id_prop(), "file_id": _file_id_prop()},
        ["course_id", "file_id"],
    ),
    # ---- Calendar ------------------------------------------------------------
    _read(
        "canvas.list_calendar_events",
        "List calendar events or assignment due dates in a date range",
        _paged(
            {
                "type": {
                    "type": "string",
                    "enum": ["event", "assignment"],
                    "default": "event",
                    "description": "List calendar events or assignment due dates",
                },
                "start_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Only return items on or after this date",
                },
                "end_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Only return items before this date",
                },
                "context_codes": _context_codes_prop(
                    "Calendars to read, e.g. course_123 or user_456; defaults to your own"
                ),
                "all_events": _bool_prop("Return every event, ignoring the date range"),
                "undated": _bool_prop("Only return items without a date"),
            }
        ),
    ),
    _read(
        "canvas.get_calendar_event",
        "Get one calendar event",
        {"event_id": _event_id_prop()},
        ["event_id"],
    ),
    _write(
        "canvas.create_calendar_event",
        "Create a calendar event on a course, group, or user calendar",
        _event_props(),
        ["context_code", "title"],
    ),
    _write(
        "canvas.update_calendar_event",
        "Update a calendar event",
        {"event_id": _event_id_prop(), **_event_props()},
        ["event_id"],
    ),
    _write(
        "canvas.delete_calendar_event",
        "Delete a calendar event and notify attendees",
        {
            "event_id": _event_id_prop(),
            "cancel_reason": _text_prop("Reason shown to people who were signed up"),
        },
        ["event_id"],
    ),
    # ---- Conversations -------------------------------------------------------
    _read(
        "canvas.list_conversations",
        "List the token holder's inbox conversations",
        _paged(
            {
                "scope": {
                    "type": "string",
                    "enum": ["unread", "starred", "archived", "sent"],
                    "description": "Which mailbox to list; omit for the inbox",
                },
                "filter": _context_codes_prop(
                    "Only conversations with these, e.g. course_123 or user_456"
                ),
            }
        ),
    ),
    _read(
        "canvas.get_conversation",
        "Get a conversation with its messages",
        {"conversation_id": _conversation_id_prop()},
        ["conversation_id"],
    ),
    _write(
        "canvas.create_conversation",
        "Send a new inbox message to users, a course, or a group",
        {
            "recipients": _RECIPIENTS_PROP,
            "subject": _text_prop("Subject line recipients see in their inbox"),
            "body": _text_prop("Message text"),
            "context_code": _text_prop(
                "Course or group the message is about, e.g. course_123"
            ),
            "group_conversation": _bool_prop(
                "Send one shared thread instead of one per recipient"
            ),
            "force_new": _bool_prop(
                "Start a new thread even if one with these people exists"
            ),
        },
        ["recipients", "body"],
    ),
    _write(
        "canvas.add_conversation_message",
        "Reply in an existing conversation",
        {
            "conversation_id": _conversation_id_prop(),
            "body": _text_prop("Message text"),
            "recipients": _RECIPIENTS_PROP,
        },
        ["conversation_id", "body"],
    ),
    _write(
        "canvas.update_conversation",
        "Mark a conversation read, unread, archived, or starred",
        {
            "conversation_id": _conversation_id_prop(),
            "workflow_state": {
                "type": "string",
                "enum": ["read", "unread", "archived"],
                "description": "New state of the conversation",
            },
            "starred": _bool_prop("Star or unstar the conversation"),
            "subscribed": _bool_prop("Get notified about new messages in it"),
        },
        ["conversation_id"],
    ),
    _write(
        "canvas.delete_conversation",
        "Delete a conversation from the token holder's inbox",
        {"conversation_id": _conversation_id_prop()},
        ["conversation_id"],
    ),
    # ---- Planner -------------------------------------------------------------
    _read(
        "canvas.list_planner_items",
        "List the token holder's planner items (due work, events, notes)",
        _paged(
            {
                "start_date": _datetime_prop(
                    "Only items on or after this ISO 8601 time"
                ),
                "end_date": _datetime_prop("Only items before this ISO 8601 time"),
                "context_codes": _context_codes_prop(
                    "Only items from these, e.g. course_123 or user_456"
                ),
                "filter": {
                    "type": "string",
                    "enum": ["new_activity", "incomplete_items", "complete_items"],
                    "description": "Only items with new activity, or by completion",
                },
            }
        ),
    ),
    _read(
        "canvas.list_todo_items",
        "List the token holder's to-do items (work to submit or grade)",
        _paged(
            {
                "include": _enum_array_prop(
                    ["ungraded_quizzes"], "Also include ungraded quizzes"
                )
            }
        ),
    ),
    _read(
        "canvas.list_upcoming_events",
        "List the token holder's upcoming events and due assignments",
        {},
    ),
    # ---- Course lifecycle and settings ---------------------------------------
    _write(
        "canvas.create_course",
        "Create a course in an account (admin)",
        {
            "account_id": _account_id_prop(),
            "name": _text_prop("Full name shown on the dashboard, e.g. Biology 200"),
            "course_code": _text_prop("Short course code, e.g. BIO-101"),
            "start_at": _datetime_prop("Course start time in ISO 8601"),
            "end_at": _datetime_prop("Course end time in ISO 8601"),
            "is_public": _bool_prop("Anyone can view the course"),
            "public_description": _text_prop("Description shown in the public catalog"),
            "term_id": _term_id_prop(),
            "sis_course_id": _text_prop("SIS ID for the course"),
            "default_view": _choice_prop(
                ["feed", "wiki", "modules", "assignments", "syllabus"],
                "Course home page layout",
            ),
            "time_zone": _text_prop("IANA time zone, e.g. America/Denver"),
            "enroll_me": _bool_prop("Enroll the token holder as teacher"),
            "offer": _bool_prop("Publish the course right away"),
        },
        ["account_id", "name"],
    ),
    _write(
        "canvas.delete_course",
        "Conclude or permanently delete a course",
        {
            "course_id": _course_id_prop(),
            "event": _choice_prop(
                ["conclude", "delete"], "conclude ends the course; delete removes it"
            ),
        },
        ["course_id", "event"],
    ),
    _write(
        "canvas.update_course_settings",
        "Change course settings such as student permissions and visibility",
        {"course_id": _course_id_prop(), **_course_setting_props()},
        ["course_id"],
    ),
    _write(
        "canvas.reset_course_content",
        "Delete all course content and return a fresh course shell",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _read(
        "canvas.list_course_activity_stream",
        "List recent activity in a course for the token holder",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.list_course_todo",
        "List the token holder's to-do items in one course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_course_permissions",
        "Check which permissions the token holder has in a course",
        {
            "course_id": _course_id_prop(),
            "permissions": _ids_prop("Permission names to check, e.g. manage_grades"),
        },
        ["course_id"],
    ),
    _read(
        "canvas.list_course_tabs",
        "List navigation tabs in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _write(
        "canvas.update_course_tab",
        "Move or hide a course navigation tab",
        {
            "course_id": _course_id_prop(),
            "tab_id": _TAB_ID_PROP,
            "position": _int_prop("New position in the navigation", 1),
            "hidden": _bool_prop("Hide the tab from students"),
        },
        ["course_id", "tab_id"],
    ),
    _read(
        "canvas.get_late_policy",
        "Get a course's late and missing submission policy",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _write(
        "canvas.update_late_policy",
        "Set a course's late and missing submission policy",
        {"course_id": _course_id_prop(), **_late_policy_props()},
        ["course_id"],
    ),
    _read(
        "canvas.list_effective_due_dates",
        "Get each student's effective due date per assignment",
        {
            "course_id": _course_id_prop(),
            "assignment_ids": _ids_prop(
                "Only these assignment IDs, from list_assignments"
            ),
        },
        ["course_id"],
    ),
    _read(
        "canvas.list_course_features",
        "List feature flags for a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _write(
        "canvas.set_course_feature",
        "Turn a feature flag on or off for a course",
        {
            "course_id": _course_id_prop(),
            "feature": _text_prop("Feature name from canvas.list_course_features"),
            "state": _choice_prop(["on", "off", "allowed"], "New state of the feature"),
        },
        ["course_id", "feature", "state"],
    ),
    _read(
        "canvas.list_user_courses",
        "List courses for a user (observer or admin view)",
        _paged(
            {
                "user_id": _user_id_prop(),
                "enrollment_state": _choice_prop(
                    ["active", "invited_or_pending", "completed"],
                    "Filter by enrollment state",
                ),
                "include": _ids_prop("Extra fields, e.g. term or total_scores"),
            }
        ),
        ["user_id"],
    ),
    _read(
        "canvas.search_course_catalog",
        "Search the institution's public course catalog",
        _paged(
            {
                "search": _text_prop("Words to match in course names"),
                "public_only": _bool_prop("Return only courses open to the public"),
                "open_enrollment_only": _bool_prop(
                    "Only courses open for self-enrollment"
                ),
            }
        ),
    ),
    # ---- Section writes ------------------------------------------------------
    _write(
        "canvas.update_section",
        "Rename or change the dates of a section",
        {
            "course_id": _course_id_prop(),
            "section_id": _section_id_prop(),
            **_section_write_props(),
        },
        ["course_id", "section_id"],
    ),
    _write(
        "canvas.delete_section",
        "Delete a section from a course",
        {"course_id": _course_id_prop(), "section_id": _section_id_prop()},
        ["course_id", "section_id"],
    ),
    _write(
        "canvas.crosslist_section",
        "Move a section into another course",
        {
            "course_id": _course_id_prop(),
            "section_id": _section_id_prop(),
            "new_course_id": _course_id_prop()
            | {"description": "Course to move the section into, from list_courses"},
        },
        ["course_id", "section_id", "new_course_id"],
    ),
    _write(
        "canvas.uncrosslist_section",
        "Return a cross-listed section to its original course",
        {
            "course_id": _course_id_prop()
            | {"description": "Course the section is cross-listed into now"},
            "section_id": _section_id_prop(),
        },
        ["course_id", "section_id"],
    ),
    _read(
        "canvas.list_section_enrollments",
        "List enrollments in one section",
        _paged(
            {
                "course_id": _course_id_prop(),
                "section_id": _section_id_prop(),
                "type": _enum_array_prop(
                    _ENROLLMENT_TYPES, "Only these enrollment types"
                ),
                "state": _enum_array_prop(
                    _ENROLLMENT_STATES, "Only enrollments in these states"
                ),
                "include": _ids_prop("Extra fields, e.g. avatar_url or current_points"),
            }
        ),
        ["course_id", "section_id"],
    ),
    # ---- Enrollment lifecycle ------------------------------------------------
    _read(
        "canvas.list_user_enrollments",
        "List all enrollments for one user",
        _paged(
            {
                "user_id": _user_id_prop(),
                "type": _enum_array_prop(
                    _ENROLLMENT_TYPES, "Only these enrollment types"
                ),
                "state": _enum_array_prop(
                    _ENROLLMENT_STATES, "Only enrollments in these states"
                ),
                "include": _ids_prop("Extra fields, e.g. current_points"),
            }
        ),
        ["user_id"],
    ),
    _write(
        "canvas.accept_enrollment",
        "Accept a pending course invitation for the token holder",
        {"course_id": _course_id_prop(), "enrollment_id": _enrollment_id_prop()},
        ["course_id", "enrollment_id"],
    ),
    _write(
        "canvas.reject_enrollment",
        "Decline a pending course invitation for the token holder",
        {"course_id": _course_id_prop(), "enrollment_id": _enrollment_id_prop()},
        ["course_id", "enrollment_id"],
    ),
    _write(
        "canvas.reactivate_enrollment",
        "Reactivate a deactivated enrollment",
        {"course_id": _course_id_prop(), "enrollment_id": _enrollment_id_prop()},
        ["course_id", "enrollment_id"],
    ),
    _write(
        "canvas.set_last_attended",
        "Record the last date a student attended a course",
        {
            "course_id": _course_id_prop(),
            "user_id": _SUBMISSION_USER_ID,
            "date": _datetime_prop("Last attended time in ISO 8601"),
        },
        ["course_id", "user_id", "date"],
    ),
    # ---- User management -----------------------------------------------------
    _read(
        "canvas.list_account_users",
        "List users in an account (admin)",
        _paged(
            {
                "account_id": _account_id_prop(),
                "search_term": _search_term_prop(),
                "enrollment_type": _choice_prop(
                    ["student", "teacher", "ta", "observer", "designer"],
                    "Only users with this enrollment role",
                ),
                "sort": _choice_prop(
                    ["username", "email", "sis_id", "last_login"], "Field to sort by"
                ),
                "order": _SORT_ORDER_PROP,
            }
        ),
        ["account_id"],
    ),
    _write(
        "canvas.create_user",
        "Create a user with a login in an account (admin)",
        {
            "account_id": _account_id_prop(),
            **_user_write_props(),
            "unique_id": _text_prop("Login ID, usually an email address"),
            "sis_user_id": _text_prop("SIS ID for the user"),
            "send_confirmation": _bool_prop("Email the user a confirmation"),
            "skip_registration": _bool_prop("Mark the user as registered right away"),
        },
        ["account_id", "name", "unique_id"],
    ),
    _write(
        "canvas.update_user",
        "Update a user's name, email, time zone, or profile",
        {
            "user_id": _user_id_prop(),
            **_user_write_props(),
            "email": _text_prop("Default email address"),
            "bio": _text_prop("Short bio shown on the user's profile page"),
            "pronouns": _text_prop("Pronouns, from the account's allowed list"),
            "title": _text_prop("Title shown on the profile, e.g. Lecturer"),
        },
        ["user_id"],
    ),
    _read(
        "canvas.list_page_views",
        "List a user's page views (admin or self)",
        _paged(
            {
                "user_id": _user_id_prop(),
                "start_time": _datetime_prop(
                    "Only views on or after this ISO 8601 time"
                ),
                "end_time": _datetime_prop("Only views before this ISO 8601 time"),
            }
        ),
        ["user_id"],
    ),
    _read(
        "canvas.list_activity_stream",
        "List the token holder's recent activity across courses",
        _paged(
            {"only_active_courses": _bool_prop("Only activity from active courses")}
        ),
    ),
    _read(
        "canvas.get_activity_stream_summary",
        "Count the token holder's recent activity by type",
        {},
    ),
    _read(
        "canvas.list_recent_history",
        "List pages the token holder recently visited",
        _paged({}),
    ),
    _read(
        "canvas.list_observees",
        "List students a user observes",
        _paged(
            {
                "user_id": _user_id_prop(),
                "include": _enum_array_prop(["avatar_url"], "Extra fields to include"),
            }
        ),
        ["user_id"],
    ),
    _write(
        "canvas.add_observee",
        "Let a user observe a student (admin)",
        {
            "user_id": _user_id_prop(),
            "observee_id": _text_prop("Canvas user ID of the student to observe"),
        },
        ["user_id", "observee_id"],
    ),
    _write(
        "canvas.remove_observee",
        "Stop a user observing a student",
        {
            "user_id": _user_id_prop(),
            "observee_id": _text_prop("Canvas user ID from canvas.list_observees"),
        },
        ["user_id", "observee_id"],
    ),
    _read(
        "canvas.list_communication_channels",
        "List a user's email and SMS contact channels",
        _paged({"user_id": _user_id_prop()}),
        ["user_id"],
    ),
    _write(
        "canvas.create_communication_channel",
        "Add an email or SMS contact channel to a user",
        {
            "user_id": _user_id_prop(),
            "address": _text_prop("Email address or phone number"),
            "type": _choice_prop(["email", "sms"], "Kind of channel"),
            "skip_confirmation": _bool_prop(
                "Mark it confirmed without a check (admin)"
            ),
        },
        ["user_id", "address", "type"],
    ),
    _write(
        "canvas.delete_communication_channel",
        "Remove a contact channel from a user",
        {"user_id": _user_id_prop(), "channel_id": _CHANNEL_ID_PROP},
        ["user_id", "channel_id"],
    ),
    _read(
        "canvas.list_notification_preferences",
        "List notification settings for one contact channel",
        {"user_id": _user_id_prop(), "channel_id": _CHANNEL_ID_PROP},
        ["user_id", "channel_id"],
    ),
    _write(
        "canvas.update_notification_preference",
        "Set how often the token holder hears about one notification",
        {
            "channel_id": _CHANNEL_ID_PROP,
            "notification": _text_prop(
                "Notification name from list_notification_preferences"
            ),
            "frequency": _choice_prop(
                ["immediately", "daily", "weekly", "never"], "How often to notify"
            ),
        },
        ["channel_id", "notification", "frequency"],
    ),
    # ---- Account administration ----------------------------------------------
    _write(
        "canvas.update_account",
        "Rename an account or change its defaults (admin)",
        {"account_id": _account_id_prop(), **_account_write_props()},
        ["account_id"],
    ),
    _read(
        "canvas.list_sub_accounts",
        "List sub-accounts of an account",
        _paged(
            {
                "account_id": _account_id_prop(),
                "recursive": _bool_prop("Include every level below, not just children"),
            }
        ),
        ["account_id"],
    ),
    _write(
        "canvas.create_sub_account",
        "Create a sub-account (admin)",
        {
            "account_id": _account_id_prop(),
            **_account_write_props(),
            "sis_account_id": _text_prop("SIS ID for the sub-account"),
        },
        ["account_id", "name"],
    ),
    _read(
        "canvas.list_account_courses",
        "List courses in an account (admin)",
        _paged(
            {
                "account_id": _account_id_prop(),
                "search_term": _search_term_prop(),
                "enrollment_term_id": _term_id_prop(),
                "published": _bool_prop("Only published, or only unpublished, courses"),
                "completed": _bool_prop("Only concluded, or only active, courses"),
                "blueprint": _bool_prop(
                    "Only blueprint, or only non-blueprint, courses"
                ),
                "with_enrollments": _bool_prop(
                    "Only courses with, or without, enrollments"
                ),
                "state": _enum_array_prop(
                    ["created", "claimed", "available", "completed", "deleted", "all"],
                    "Only courses in these states",
                ),
                "include": _ids_prop("Extra fields, e.g. teachers or total_students"),
                "sort": _choice_prop(
                    ["course_name", "sis_course_id", "teacher", "account_name"],
                    "Field to sort by",
                ),
                "order": _SORT_ORDER_PROP,
            }
        ),
        ["account_id"],
    ),
    _read(
        "canvas.list_enrollment_terms",
        "List enrollment terms in an account",
        _paged(
            {
                "account_id": _account_id_prop(),
                "workflow_state": _enum_array_prop(
                    ["active", "deleted", "all"], "Only terms in these states"
                ),
            }
        ),
        ["account_id"],
    ),
    _write(
        "canvas.create_enrollment_term",
        "Create an enrollment term (admin)",
        {"account_id": _account_id_prop(), **_term_props()},
        ["account_id", "name"],
    ),
    _write(
        "canvas.update_enrollment_term",
        "Rename or change the dates of an enrollment term",
        {
            "account_id": _account_id_prop(),
            "term_id": _term_id_prop(),
            **_term_props(),
        },
        ["account_id", "term_id"],
    ),
    _write(
        "canvas.delete_enrollment_term",
        "Delete an enrollment term",
        {"account_id": _account_id_prop(), "term_id": _term_id_prop()},
        ["account_id", "term_id"],
    ),
    _read(
        "canvas.list_account_admins",
        "List admins of an account",
        _paged(
            {
                "account_id": _account_id_prop(),
                "user_id": _ids_prop("Only these Canvas user IDs"),
            }
        ),
        ["account_id"],
    ),
    _write(
        "canvas.add_account_admin",
        "Make a user an admin of an account",
        {
            "account_id": _account_id_prop(),
            "user_id": _user_id_prop(),
            "role_id": _role_id_prop(),
            "send_confirmation": _bool_prop("Email the user about the new role"),
        },
        ["account_id", "user_id"],
    ),
    _write(
        "canvas.remove_account_admin",
        "Remove a user's admin role on an account",
        {
            "account_id": _account_id_prop(),
            "user_id": _text_prop("Canvas user ID from canvas.list_account_admins"),
            "role_id": _role_id_prop(),
        },
        ["account_id", "user_id"],
    ),
    _read(
        "canvas.list_roles",
        "List roles defined in an account",
        _paged(
            {
                "account_id": _account_id_prop(),
                "state": _enum_array_prop(
                    ["active", "inactive"], "Only roles in these states"
                ),
                "show_inherited": _bool_prop("Include roles from parent accounts"),
            }
        ),
        ["account_id"],
    ),
    _read(
        "canvas.get_role",
        "Get a role and its permissions",
        {"account_id": _account_id_prop(), "role_id": _role_id_prop()},
        ["account_id", "role_id"],
    ),
    _write(
        "canvas.create_role",
        "Create a custom account or course role",
        {
            "account_id": _account_id_prop(),
            "label": _text_prop("Role name"),
            "base_role_type": _choice_prop(
                _ROLE_TYPES, "Built-in role this one is based on"
            ),
            "permissions": _PERMISSIONS_PROP,
        },
        ["account_id", "label"],
    ),
    _write(
        "canvas.update_role",
        "Rename a role or change its permissions",
        {
            "account_id": _account_id_prop(),
            "role_id": _role_id_prop(),
            "label": _text_prop("New role name"),
            "permissions": _PERMISSIONS_PROP,
        },
        ["account_id", "role_id"],
    ),
    _write(
        "canvas.deactivate_role",
        "Deactivate a custom role",
        {"account_id": _account_id_prop(), "role_id": _role_id_prop()},
        ["account_id", "role_id"],
    ),
    _read(
        "canvas.list_account_notifications",
        "List global announcements shown to account users",
        _paged(
            {
                "account_id": _account_id_prop(),
                "include_past": _bool_prop("Include expired notifications"),
            }
        ),
        ["account_id"],
    ),
    _write(
        "canvas.create_account_notification",
        "Post a global announcement to account users (admin)",
        {"account_id": _account_id_prop(), **_notice_props()},
        ["account_id", "subject", "message", "start_at", "end_at"],
    ),
    _write(
        "canvas.update_account_notification",
        "Edit a global announcement (admin)",
        {
            "account_id": _account_id_prop(),
            "notification_id": _notification_id_prop(),
            **_notice_props(),
        },
        ["account_id", "notification_id"],
    ),
    _write(
        "canvas.close_account_notification",
        "Dismiss a global announcement for the token holder",
        {
            "account_id": _account_id_prop(),
            "notification_id": _notification_id_prop(),
        },
        ["account_id", "notification_id"],
    ),
    _read(
        "canvas.list_account_reports",
        "List report types available in an account",
        _paged({"account_id": _account_id_prop()}),
        ["account_id"],
    ),
    _write(
        "canvas.start_account_report",
        "Start generating an account report (admin)",
        {
            "account_id": _account_id_prop(),
            "report": _report_type_prop(),
            "parameters": {
                "type": "object",
                "description": "Report options from list_account_reports, e.g. enrollment_term_id",
            },
        },
        ["account_id", "report"],
    ),
    _read(
        "canvas.list_account_report_runs",
        "List past runs of one account report",
        _paged({"account_id": _account_id_prop(), "report": _report_type_prop()}),
        ["account_id", "report"],
    ),
    _read(
        "canvas.get_account_report",
        "Get the status and file of an account report run",
        {
            "account_id": _account_id_prop(),
            "report": _report_type_prop(),
            "report_id": _REPORT_RUN_ID_PROP,
        },
        ["account_id", "report", "report_id"],
    ),
    _write(
        "canvas.delete_account_report",
        "Delete an account report run",
        {
            "account_id": _account_id_prop(),
            "report": _report_type_prop(),
            "report_id": _REPORT_RUN_ID_PROP,
        },
        ["account_id", "report", "report_id"],
    ),
    _read(
        "canvas.list_account_calendars",
        "List account calendars the token holder can see",
        _paged({"search_term": _search_term_prop()}),
    ),
    # ---- Blueprint courses ---------------------------------------------------
    _read(
        "canvas.get_blueprint_template",
        "Get a blueprint course's sync template",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _read(
        "canvas.list_blueprint_associations",
        "List courses linked to a blueprint course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _write(
        "canvas.update_blueprint_associations",
        "Add or remove courses linked to a blueprint course",
        {
            "course_id": _course_id_prop(),
            "course_ids_to_add": _ids_prop(
                "Course IDs to link, from list_account_courses"
            ),
            "course_ids_to_remove": _ids_prop(
                "Course IDs to drop, from list_blueprint_associations"
            ),
        },
        ["course_id"],
    ),
    _write(
        "canvas.sync_blueprint",
        "Push blueprint changes to linked courses",
        {
            "course_id": _course_id_prop(),
            "comment": _text_prop("Note shown in the sync history"),
            "send_notification": _bool_prop("Notify teachers of linked courses"),
            "copy_settings": _bool_prop("Also copy course settings"),
        },
        ["course_id"],
    ),
    _read(
        "canvas.list_blueprint_migrations",
        "List past blueprint syncs",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    # ---- Assignment overrides, groups, and extras ----------------------------
    _read(
        "canvas.list_assignment_overrides",
        "List per-student, section, or group date overrides on an assignment",
        _paged(
            {"course_id": _course_id_prop(), "assignment_id": _assignment_id_prop()}
        ),
        ["course_id", "assignment_id"],
    ),
    _read(
        "canvas.get_assignment_override",
        "Get one assignment date override",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "override_id": _override_id_prop(),
        },
        ["course_id", "assignment_id", "override_id"],
    ),
    _write(
        "canvas.create_assignment_override",
        "Give students, a section, or a group different assignment dates",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            **_override_props(),
        },
        ["course_id", "assignment_id"],
    ),
    _write(
        "canvas.update_assignment_override",
        "Change the dates or students of an assignment override",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "override_id": _override_id_prop(),
            **_override_props(),
        },
        ["course_id", "assignment_id", "override_id"],
    ),
    _write(
        "canvas.delete_assignment_override",
        "Remove an assignment date override",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "override_id": _override_id_prop(),
        },
        ["course_id", "assignment_id", "override_id"],
    ),
    _write(
        "canvas.duplicate_assignment",
        "Make a copy of an assignment in the same course",
        {"course_id": _course_id_prop(), "assignment_id": _assignment_id_prop()},
        ["course_id", "assignment_id"],
    ),
    _read(
        "canvas.list_user_assignments",
        "List a student's assignments in a course (observer or self view)",
        _paged(
            {
                "user_id": _user_id_prop(),
                "course_id": _course_id_prop(),
                "bucket": _choice_prop(
                    [
                        "past",
                        "overdue",
                        "undated",
                        "ungraded",
                        "unsubmitted",
                        "upcoming",
                        "future",
                    ],
                    "Only assignments in this due-date bucket",
                ),
            }
        ),
        ["user_id", "course_id"],
    ),
    _write(
        "canvas.bulk_update_assignment_dates",
        "Change the base dates of many assignments in one call",
        {
            "course_id": _course_id_prop(),
            "assignments": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": _text_prop("Assignment ID from canvas.list_assignments"),
                        **_schedule_props("assignment"),
                    },
                    "required": ["id"],
                },
                "description": "Assignments and their new dates",
            },
        },
        ["course_id", "assignments"],
    ),
    _write(
        "canvas.create_assignment_extensions",
        "Give students extra submission attempts on an assignment",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "extensions": _extensions_prop(
                {"extra_attempts": _int_prop("Extra attempts allowed", 1)}, "attempts"
            ),
        },
        ["course_id", "assignment_id", "extensions"],
    ),
    _read(
        "canvas.get_assignment_score_statistics",
        "Get min, max, mean, and quartile scores for an assignment",
        {"course_id": _course_id_prop(), "assignment_id": _assignment_id_prop()},
        ["course_id", "assignment_id"],
    ),
    _read(
        "canvas.get_assignment_group",
        "Get one assignment group",
        {
            "course_id": _course_id_prop(),
            "assignment_group_id": _assignment_group_id_prop(),
            "include": _enum_array_prop(
                ["assignments", "discussion_topic", "assignment_visibility"],
                "Extra data to include",
            ),
        },
        ["course_id", "assignment_group_id"],
    ),
    _write(
        "canvas.create_assignment_group",
        "Create an assignment group (grade category)",
        {"course_id": _course_id_prop(), **_assignment_group_props()},
        ["course_id", "name"],
    ),
    _write(
        "canvas.update_assignment_group",
        "Rename, reweight, or change drop rules of an assignment group",
        {
            "course_id": _course_id_prop(),
            "assignment_group_id": _assignment_group_id_prop(),
            **_assignment_group_props(),
        },
        ["course_id", "assignment_group_id"],
    ),
    _write(
        "canvas.delete_assignment_group",
        "Delete an assignment group and its assignments, or move them first",
        {
            "course_id": _course_id_prop(),
            "assignment_group_id": _assignment_group_id_prop(),
            "move_assignments_to": _assignment_group_id_prop()
            | {"description": "Group to move the assignments into before deleting"},
        },
        ["course_id", "assignment_group_id"],
    ),
    # ---- Submissions across a course -----------------------------------------
    _read(
        "canvas.list_course_submissions",
        "List submissions across many students and assignments. FERPA-relevant.",
        _paged(
            {
                "course_id": _course_id_prop(),
                "student_ids": _ids_prop("Student user IDs; omit for every student"),
                "assignment_ids": _ids_prop("Only these assignment IDs"),
                "grouped": _bool_prop("Group results by student"),
                "workflow_state": _choice_prop(
                    ["submitted", "unsubmitted", "graded", "pending_review"],
                    "Only submissions in this state",
                ),
                "enrollment_state": _choice_prop(
                    ["active", "concluded"], "Only students with this enrollment state"
                ),
                "graded_since": _datetime_prop("Only graded after this ISO 8601 time"),
                "include": _enum_array_prop(
                    [
                        "submission_history",
                        "submission_comments",
                        "rubric_assessment",
                        "assignment",
                        "total_scores",
                        "user",
                    ],
                    "Extra data to include",
                ),
            }
        ),
        ["course_id"],
    ),
    _write(
        "canvas.bulk_grade_submissions",
        "Grade or comment on many students' submissions at once",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "grades": {
                "type": "object",
                "additionalProperties": {
                    "type": "object",
                    "properties": {
                        "posted_grade": _text_prop("Grade, e.g. 90, A-, or pass"),
                        "excuse": _bool_prop("Excuse the student"),
                        "text_comment": _text_prop("Comment to add"),
                    },
                },
                "description": "Student user IDs mapped to grade, excuse, or comment",
            },
        },
        ["course_id", "assignment_id", "grades"],
    ),
    _read(
        "canvas.get_submission_summary",
        "Count graded, ungraded, and missing submissions for an assignment",
        {"course_id": _course_id_prop(), "assignment_id": _assignment_id_prop()},
        ["course_id", "assignment_id"],
    ),
    _read(
        "canvas.list_gradeable_students",
        "List students who can be graded on an assignment",
        _paged(
            {"course_id": _course_id_prop(), "assignment_id": _assignment_id_prop()}
        ),
        ["course_id", "assignment_id"],
    ),
    _write(
        "canvas.set_submission_read",
        "Mark a submission's feedback read or unread for the token holder",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "user_id": _SUBMISSION_USER_ID,
            "read": _bool_prop("true marks read, false marks unread"),
        },
        ["course_id", "assignment_id", "user_id"],
    ),
    _write(
        "canvas.update_submission_comment",
        "Edit a comment on a submission",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "user_id": _SUBMISSION_USER_ID,
            "comment_id": _text_prop(
                "Comment ID from get_submission with submission_comments"
            ),
            "text_comment": _text_prop("Replacement text for the comment"),
        },
        ["course_id", "assignment_id", "user_id", "comment_id", "text_comment"],
    ),
    _write(
        "canvas.delete_submission_comment",
        "Delete a comment on a submission",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "user_id": _SUBMISSION_USER_ID,
            "comment_id": _text_prop(
                "Comment ID from get_submission with submission_comments"
            ),
        },
        ["course_id", "assignment_id", "user_id", "comment_id"],
    ),
    # ---- Peer reviews --------------------------------------------------------
    _read(
        "canvas.list_peer_reviews",
        "List peer review assignments for an assignment",
        _paged(
            {
                "course_id": _course_id_prop(),
                "assignment_id": _assignment_id_prop(),
                "include": _enum_array_prop(
                    ["submission_comments", "user"], "Extra data to include"
                ),
            }
        ),
        ["course_id", "assignment_id"],
    ),
    _write(
        "canvas.create_peer_review",
        "Assign a student to review another student's submission",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "submission_id": _SUBMISSION_ID_PROP,
            "user_id": _text_prop("Canvas user ID of the reviewer"),
        },
        ["course_id", "assignment_id", "submission_id", "user_id"],
    ),
    _write(
        "canvas.delete_peer_review",
        "Remove a peer review assignment",
        {
            "course_id": _course_id_prop(),
            "assignment_id": _assignment_id_prop(),
            "submission_id": _SUBMISSION_ID_PROP,
            "user_id": _text_prop("Canvas user ID of the reviewer"),
        },
        ["course_id", "assignment_id", "submission_id", "user_id"],
    ),
    # ---- Rubric writes -------------------------------------------------------
    _write(
        "canvas.create_rubric",
        "Create a rubric and optionally attach it to an assignment",
        {"course_id": _course_id_prop(), **_rubric_props()},
        ["course_id", "title", "criteria"],
    ),
    _write(
        "canvas.update_rubric",
        "Change a rubric's title, criteria, or attachment",
        {
            "course_id": _course_id_prop(),
            "rubric_id": _rubric_id_prop(),
            **_rubric_props(),
        },
        ["course_id", "rubric_id"],
    ),
    _write(
        "canvas.delete_rubric",
        "Delete a rubric",
        {"course_id": _course_id_prop(), "rubric_id": _rubric_id_prop()},
        ["course_id", "rubric_id"],
    ),
    # ---- Classic quiz internals ----------------------------------------------
    _read(
        "canvas.get_quiz_submission",
        "Get one quiz attempt",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "submission_id": _QUIZ_SUBMISSION_ID_PROP,
        },
        ["course_id", "quiz_id", "submission_id"],
    ),
    _read(
        "canvas.list_quiz_submission_events",
        "List the answer and focus log of a quiz attempt",
        _paged(
            {
                "course_id": _course_id_prop(),
                "quiz_id": _quiz_id_prop(),
                "submission_id": _QUIZ_SUBMISSION_ID_PROP,
            }
        ),
        ["course_id", "quiz_id", "submission_id"],
    ),
    _read(
        "canvas.list_quiz_questions",
        "List questions in a classic quiz",
        _paged({"course_id": _course_id_prop(), "quiz_id": _quiz_id_prop()}),
        ["course_id", "quiz_id"],
    ),
    _read(
        "canvas.get_quiz_question",
        "Get one classic quiz question",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "question_id": _question_id_prop(),
        },
        ["course_id", "quiz_id", "question_id"],
    ),
    _write(
        "canvas.create_quiz_question",
        "Add a question to a classic quiz",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            **_question_props(),
        },
        ["course_id", "quiz_id", "question_text"],
    ),
    _write(
        "canvas.update_quiz_question",
        "Edit a classic quiz question",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "question_id": _question_id_prop(),
            **_question_props(),
        },
        ["course_id", "quiz_id", "question_id"],
    ),
    _write(
        "canvas.delete_quiz_question",
        "Remove a question from a classic quiz",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "question_id": _question_id_prop(),
        },
        ["course_id", "quiz_id", "question_id"],
    ),
    _read(
        "canvas.get_quiz_group",
        "Get a classic quiz question group",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "quiz_group_id": _QUIZ_GROUP_ID_PROP,
        },
        ["course_id", "quiz_id", "quiz_group_id"],
    ),
    _write(
        "canvas.create_quiz_group",
        "Create a question group that draws random questions",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            **_quiz_group_props(),
        },
        ["course_id", "quiz_id", "name"],
    ),
    _write(
        "canvas.update_quiz_group",
        "Change a quiz question group",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "quiz_group_id": _QUIZ_GROUP_ID_PROP,
            **_quiz_group_props(),
        },
        ["course_id", "quiz_id", "quiz_group_id"],
    ),
    _write(
        "canvas.delete_quiz_group",
        "Delete a quiz question group",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "quiz_group_id": _QUIZ_GROUP_ID_PROP,
        },
        ["course_id", "quiz_id", "quiz_group_id"],
    ),
    _read(
        "canvas.list_quiz_reports",
        "List generated reports for a classic quiz",
        _paged(
            {
                "course_id": _course_id_prop(),
                "quiz_id": _quiz_id_prop(),
                "includes_all_versions": _bool_prop("Reports covering every attempt"),
            }
        ),
        ["course_id", "quiz_id"],
    ),
    _read(
        "canvas.get_quiz_report",
        "Get a quiz report's status and file",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "report_id": _quiz_report_id_prop(),
        },
        ["course_id", "quiz_id", "report_id"],
    ),
    _write(
        "canvas.create_quiz_report",
        "Start generating a student or item analysis report",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "report_type": _choice_prop(
                ["student_analysis", "item_analysis"], "Kind of report"
            ),
            "includes_all_versions": _bool_prop(
                "Cover every attempt, not just the latest"
            ),
        },
        ["course_id", "quiz_id", "report_type"],
    ),
    _read(
        "canvas.get_quiz_statistics",
        "Get answer statistics for a classic quiz",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "all_versions": _bool_prop("Count every attempt, not just the latest"),
        },
        ["course_id", "quiz_id"],
    ),
    _write(
        "canvas.create_quiz_extensions",
        "Give students extra time or attempts on a classic quiz",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _quiz_id_prop(),
            "extensions": _extensions_prop(
                {
                    "extra_attempts": _int_prop("Extra attempts allowed", 1),
                    "extra_time": _int_prop("Extra minutes per attempt", 1),
                    "manually_unlocked": _bool_prop("Unlock the quiz for this student"),
                    "extend_from_now": _int_prop(
                        "Minutes from now to extend an attempt", 1
                    ),
                    "extend_from_end_at": _int_prop(
                        "Minutes past the attempt's end to extend", 1
                    ),
                },
                "time or attempts",
            ),
        },
        ["course_id", "quiz_id", "extensions"],
    ),
    # ---- New Quizzes ---------------------------------------------------------
    _read(
        "canvas.list_new_quizzes",
        "List New Quizzes in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_new_quiz",
        "Get one New Quiz",
        {"course_id": _course_id_prop(), "quiz_id": _new_quiz_id_prop()},
        ["course_id", "quiz_id"],
    ),
    _write(
        "canvas.create_new_quiz",
        "Create a New Quiz",
        {"course_id": _course_id_prop(), **_new_quiz_props()},
        ["course_id", "title"],
    ),
    _write(
        "canvas.update_new_quiz",
        "Update a New Quiz's settings",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _new_quiz_id_prop(),
            **_new_quiz_props(),
        },
        ["course_id", "quiz_id"],
    ),
    _write(
        "canvas.delete_new_quiz",
        "Delete a New Quiz",
        {"course_id": _course_id_prop(), "quiz_id": _new_quiz_id_prop()},
        ["course_id", "quiz_id"],
    ),
    _read(
        "canvas.list_new_quiz_items",
        "List questions and stimuli in a New Quiz",
        _paged({"course_id": _course_id_prop(), "quiz_id": _new_quiz_id_prop()}),
        ["course_id", "quiz_id"],
    ),
    _read(
        "canvas.get_new_quiz_item",
        "Get one New Quiz question",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _new_quiz_id_prop(),
            "item_id": _new_quiz_item_id_prop(),
        },
        ["course_id", "quiz_id", "item_id"],
    ),
    _write(
        "canvas.create_new_quiz_item",
        "Add a question to a New Quiz",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _new_quiz_id_prop(),
            **_new_quiz_item_props(),
        },
        ["course_id", "quiz_id", "item_body", "interaction_type_slug"],
    ),
    _write(
        "canvas.update_new_quiz_item",
        "Edit a New Quiz question",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _new_quiz_id_prop(),
            "item_id": _new_quiz_item_id_prop(),
            **_new_quiz_item_props(),
        },
        ["course_id", "quiz_id", "item_id"],
    ),
    _write(
        "canvas.delete_new_quiz_item",
        "Remove a question from a New Quiz",
        {
            "course_id": _course_id_prop(),
            "quiz_id": _new_quiz_id_prop(),
            "item_id": _new_quiz_item_id_prop(),
        },
        ["course_id", "quiz_id", "item_id"],
    ),
    # ---- Grading setup and history -------------------------------------------
    _read(
        "canvas.list_grading_standards",
        "List grading schemes available in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_grading_standard",
        "Get one grading scheme",
        {
            "course_id": _course_id_prop(),
            "grading_standard_id": _grading_standard_id_prop(),
        },
        ["course_id", "grading_standard_id"],
    ),
    _write(
        "canvas.create_grading_standard",
        "Create a letter-grade scheme in a course",
        {
            "course_id": _course_id_prop(),
            "title": _text_prop("Scheme name"),
            "grading_scheme": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": _text_prop("Grade label, e.g. A"),
                        "value": _number_prop("Lowest percent for this grade"),
                    },
                    "required": ["name", "value"],
                },
                "description": "Grade labels with their lowest percent, highest first",
            },
            "points_based": _bool_prop("Use points instead of percents"),
            "scaling_factor": _number_prop("Points scale when points_based is set"),
        },
        ["course_id", "title", "grading_scheme"],
    ),
    _read(
        "canvas.list_custom_columns",
        "List custom gradebook columns, such as Notes",
        _paged(
            {
                "course_id": _course_id_prop(),
                "include_hidden": _bool_prop(
                    "Also return columns hidden from the gradebook view"
                ),
            }
        ),
        ["course_id"],
    ),
    _write(
        "canvas.create_custom_column",
        "Add a custom gradebook column",
        {"course_id": _course_id_prop(), **_column_props()},
        ["course_id", "title"],
    ),
    _write(
        "canvas.update_custom_column",
        "Rename, move, or hide a custom gradebook column",
        {
            "course_id": _course_id_prop(),
            "column_id": _column_id_prop(),
            **_column_props(),
        },
        ["course_id", "column_id"],
    ),
    _write(
        "canvas.delete_custom_column",
        "Delete a custom gradebook column and its data",
        {"course_id": _course_id_prop(), "column_id": _column_id_prop()},
        ["course_id", "column_id"],
    ),
    _read(
        "canvas.list_custom_column_data",
        "List every student's entry in a custom gradebook column",
        _paged(
            {
                "course_id": _course_id_prop(),
                "column_id": _column_id_prop(),
                "include_hidden": _bool_prop("Include entries for hidden students"),
            }
        ),
        ["course_id", "column_id"],
    ),
    _write(
        "canvas.update_custom_column_entry",
        "Set one student's entry in a custom gradebook column",
        {
            "course_id": _course_id_prop(),
            "column_id": _column_id_prop(),
            "user_id": _SUBMISSION_USER_ID,
            "content": _text_prop("Text to store; empty string clears it"),
        },
        ["course_id", "column_id", "user_id", "content"],
    ),
    _read(
        "canvas.list_gradebook_history_days",
        "List days with grading activity in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.list_gradebook_history_feed",
        "List every grade version in a course, newest first",
        _paged(
            {
                "course_id": _course_id_prop(),
                "assignment_id": _assignment_id_prop(),
                "user_id": _text_prop("Only this student's Canvas user ID"),
                "ascending": _bool_prop("Oldest first"),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.list_grade_change_events",
        "List the grade change audit log for a course",
        _paged(
            {
                "course_id": _course_id_prop(),
                "start_time": _datetime_prop(
                    "Only changes on or after this ISO 8601 time"
                ),
                "end_time": _datetime_prop("Only changes before this ISO 8601 time"),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.list_course_audit_events",
        "List the course change audit log (admin)",
        _paged(
            {
                "course_id": _course_id_prop(),
                "start_time": _datetime_prop(
                    "Only changes on or after this ISO 8601 time"
                ),
                "end_time": _datetime_prop("Only changes before this ISO 8601 time"),
            }
        ),
        ["course_id"],
    ),
    # ---- Discussion state and entry edits ------------------------------------
    _write(
        "canvas.set_discussion_topic_read",
        "Mark a topic, and optionally all its replies, read or unread",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            "read": _bool_prop("true marks read, false marks unread"),
            "include_entries": _bool_prop("Also mark every reply"),
        },
        ["course_id", "topic_id"],
    ),
    _write(
        "canvas.set_discussion_subscription",
        "Subscribe to or unsubscribe from a discussion topic",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            "subscribed": _bool_prop("true subscribes, false unsubscribes"),
        },
        ["course_id", "topic_id"],
    ),
    _write(
        "canvas.update_discussion_entry",
        "Edit a discussion post",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            "entry_id": _ENTRY_ID_PROP,
            "message": _text_prop("New post body as HTML"),
        },
        ["course_id", "topic_id", "entry_id", "message"],
    ),
    _write(
        "canvas.delete_discussion_entry",
        "Delete a discussion post",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            "entry_id": _ENTRY_ID_PROP,
        },
        ["course_id", "topic_id", "entry_id"],
    ),
    _write(
        "canvas.rate_discussion_entry",
        "Like or unlike a discussion post",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            "entry_id": _ENTRY_ID_PROP,
            "liked": _bool_prop("true likes the post, false removes the like"),
        },
        ["course_id", "topic_id", "entry_id"],
    ),
    _write(
        "canvas.set_discussion_entry_read",
        "Mark one discussion post read or unread",
        {
            "course_id": _course_id_prop(),
            "topic_id": _topic_id_prop(),
            "entry_id": _ENTRY_ID_PROP,
            "read": _bool_prop("true marks read, false marks unread"),
        },
        ["course_id", "topic_id", "entry_id"],
    ),
    _read(
        "canvas.list_group_discussion_topics",
        "List discussion topics in a group",
        _paged(
            {
                "group_id": _group_id_prop(),
                "search_term": _search_term_prop(),
                "scope": _choice_prop(
                    ["locked", "unlocked", "pinned", "unpinned"], "Only these topics"
                ),
                "order_by": _choice_prop(
                    ["position", "recent_activity", "title"], "Sort order"
                ),
                "only_announcements": _bool_prop(
                    "Return announcements only, not regular discussion topics"
                ),
            }
        ),
        ["group_id"],
    ),
    # ---- Page history --------------------------------------------------------
    _read(
        "canvas.list_page_revisions",
        "List saved versions of a page",
        {
            "course_id": _course_id_prop(),
            "page_url": _page_url_prop(),
            "per_page": _PER_PAGE_PROP,
            "revisions_page_url": _PAGE_URL_PROP,
        },
        ["course_id", "page_url"],
    ),
    _read(
        "canvas.get_page_revision",
        "Get one saved version of a page",
        {
            "course_id": _course_id_prop(),
            "page_url": _page_url_prop(),
            "revision_id": _REVISION_ID_PROP,
            "summary": _bool_prop("Leave out the page body"),
        },
        ["course_id", "page_url", "revision_id"],
    ),
    _write(
        "canvas.revert_page",
        "Restore a page to an earlier version",
        {
            "course_id": _course_id_prop(),
            "page_url": _page_url_prop(),
            "revision_id": _REVISION_ID_PROP,
        },
        ["course_id", "page_url", "revision_id"],
    ),
    _read(
        "canvas.get_front_page",
        "Get the course front page",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    # ---- Module items --------------------------------------------------------
    _read(
        "canvas.get_module_item",
        "Get one module item",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            "item_id": _module_item_id_prop(),
            "include": _enum_array_prop(
                ["content_details"], "Also include due dates and points"
            ),
        },
        ["course_id", "module_id", "item_id"],
    ),
    _write(
        "canvas.update_module_item",
        "Rename, move, indent, or publish a module item",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            "item_id": _module_item_id_prop(),
            "title": _text_prop("Label shown in the item list, e.g. Question 1"),
            "position": _int_prop("Position in the module", 1),
            "indent": _int_prop("Indent level, 0 for none"),
            "external_url": _text_prop("Link target, for ExternalUrl items"),
            "new_tab": _bool_prop("Open ExternalTool items in a new tab"),
            "published": _bool_prop("Whether students can see the item"),
            "move_to_module_id": _module_id_prop()
            | {"description": "Module to move the item into, from canvas.list_modules"},
        },
        ["course_id", "module_id", "item_id"],
    ),
    _write(
        "canvas.delete_module_item",
        "Remove an item from a module (the content stays in the course)",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            "item_id": _module_item_id_prop(),
        },
        ["course_id", "module_id", "item_id"],
    ),
    _write(
        "canvas.set_module_item_done",
        "Mark a must-mark-done module item done or not done",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            "item_id": _module_item_id_prop(),
            "done": _bool_prop("true marks done, false marks not done"),
        },
        ["course_id", "module_id", "item_id"],
    ),
    _write(
        "canvas.mark_module_item_read",
        "Mark a must-view module item viewed",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            "item_id": _module_item_id_prop(),
        },
        ["course_id", "module_id", "item_id"],
    ),
    _write(
        "canvas.select_mastery_path",
        "Choose a mastery path option on a module item",
        {
            "course_id": _course_id_prop(),
            "module_id": _module_id_prop(),
            "item_id": _module_item_id_prop(),
            "assignment_set_id": _text_prop(
                "Option ID from the item's mastery_paths in get_module_item"
            ),
        },
        ["course_id", "module_id", "item_id", "assignment_set_id"],
    ),
    _read(
        "canvas.get_module_item_sequence",
        "Get the previous and next module items around a piece of content",
        {
            "course_id": _course_id_prop(),
            "asset_type": _choice_prop(
                [
                    "ModuleItem",
                    "File",
                    "Page",
                    "Discussion",
                    "Assignment",
                    "Quiz",
                    "ExternalTool",
                ],
                "Kind of content asset_id refers to",
            ),
            "asset_id": _text_prop("ID of the content, or module item, to look up"),
        },
        ["course_id", "asset_type", "asset_id"],
    ),
    # ---- Files and folders ---------------------------------------------------
    _write(
        "canvas.update_file",
        "Rename, move, lock, or hide a course file",
        {
            "course_id": _course_id_prop(),
            "file_id": _file_id_prop(),
            **_file_write_props(),
        },
        ["course_id", "file_id"],
    ),
    _read(
        "canvas.get_folder",
        "Get one course folder",
        {"course_id": _course_id_prop(), "folder_id": _folder_id_prop()},
        ["course_id", "folder_id"],
    ),
    _read(
        "canvas.list_folder_files",
        "List files in one course folder",
        _paged(
            {
                "course_id": _course_id_prop(),
                "folder_id": _folder_id_prop(),
                **_file_filter_props(),
            }
        ),
        ["course_id", "folder_id"],
    ),
    _read(
        "canvas.list_folder_subfolders",
        "List folders inside one course folder",
        _paged({"course_id": _course_id_prop(), "folder_id": _folder_id_prop()}),
        ["course_id", "folder_id"],
    ),
    _write(
        "canvas.create_folder",
        "Create a folder in a course",
        {
            "course_id": _course_id_prop(),
            **_folder_write_props(),
            "parent_folder_path": _text_prop(
                "Parent path, e.g. week1/readings; created if missing"
            ),
        },
        ["course_id", "name"],
    ),
    _write(
        "canvas.update_folder",
        "Rename, move, lock, or hide a course folder",
        {
            "course_id": _course_id_prop(),
            "folder_id": _folder_id_prop(),
            **_folder_write_props(),
        },
        ["course_id", "folder_id"],
    ),
    _write(
        "canvas.delete_folder",
        "Delete a course folder",
        {
            "course_id": _course_id_prop(),
            "folder_id": _folder_id_prop(),
            "force": _bool_prop("Also delete the files and folders inside it"),
        },
        ["course_id", "folder_id"],
    ),
    _write(
        "canvas.copy_file_to_folder",
        "Copy a course file into a course folder",
        {
            "course_id": _course_id_prop(),
            "source_file_id": _file_id_prop(),
            "folder_id": _folder_id_prop(
                "Destination folder, from list_course_folders"
            ),
            "on_duplicate": _choice_prop(
                ["overwrite", "rename"], "What to do if the name is taken"
            ),
        },
        ["course_id", "source_file_id", "folder_id"],
    ),
    _read(
        "canvas.get_course_files_quota",
        "Get a course's file storage quota and usage",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _read(
        "canvas.list_my_files",
        "List the token holder's personal files",
        _paged(_file_filter_props()),
    ),
    _read(
        "canvas.get_my_files_quota",
        "Get the token holder's personal file quota and usage",
        {},
    ),
    _write(
        "canvas.set_usage_rights",
        "Set copyright and license info on course files",
        {
            "course_id": _course_id_prop(),
            "file_ids": _ids_prop("File IDs from canvas.list_course_files"),
            "folder_ids": _ids_prop("Folder IDs whose files also get these rights"),
            "use_justification": _choice_prop(
                [
                    "own_copyright",
                    "used_by_permission",
                    "fair_use",
                    "public_domain",
                    "creative_commons",
                ],
                "Why the course may use the files",
            ),
            "legal_copyright": _text_prop("Copyright line, e.g. (C) 2026 Jane Doe"),
            "license": _text_prop("License ID from canvas.list_content_licenses"),
            "publish": _bool_prop("Publish the files after setting rights"),
        },
        ["course_id", "file_ids", "use_justification"],
    ),
    _read(
        "canvas.list_content_licenses",
        "List licenses that can be set on course files",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    # ---- Content exports, course copy, and sharing ---------------------------
    _read(
        "canvas.list_content_exports",
        "List course exports",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_content_export",
        "Get an export's progress and download link",
        {"course_id": _course_id_prop(), "export_id": _export_id_prop()},
        ["course_id", "export_id"],
    ),
    _write(
        "canvas.create_content_export",
        "Start exporting a course as a Common Cartridge, QTI, or zip file",
        {
            "course_id": _course_id_prop(),
            "export_type": _choice_prop(
                ["common_cartridge", "qti", "zip"], "Export file format"
            ),
            "skip_notifications": _bool_prop(
                "Do not notify the token holder when done"
            ),
        },
        ["course_id", "export_type"],
    ),
    _read(
        "canvas.list_content_migrations",
        "List imports and course copies into a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_content_migration",
        "Get an import or course copy's progress",
        {"course_id": _course_id_prop(), "migration_id": _migration_id_prop()},
        ["course_id", "migration_id"],
    ),
    _read(
        "canvas.get_progress",
        "Check whether a bulk or background job finished",
        {
            "progress_id": {
                "type": "string",
                "description": "The id of the progress object a bulk write returned",
            }
        },
        ["progress_id"],
    ),
    _read(
        "canvas.list_migration_issues",
        "List warnings and errors from an import or course copy",
        _paged({"course_id": _course_id_prop(), "migration_id": _migration_id_prop()}),
        ["course_id", "migration_id"],
    ),
    _read(
        "canvas.list_migrators",
        "List import types the course supports",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _write(
        "canvas.copy_course_content",
        "Copy all content from another course into this one",
        {
            "course_id": _course_id_prop()
            | {"description": "Destination course, from canvas.list_courses"},
            "source_course_id": _course_id_prop()
            | {"description": "Course to copy from, from canvas.list_courses"},
            "shift_dates": _bool_prop("Shift due dates to the new term"),
            "old_start_date": _date_prop("Source course start date"),
            "old_end_date": _date_prop("Source course end date"),
            "new_start_date": _date_prop("Destination course start date"),
            "new_end_date": _date_prop("Destination course end date"),
            "remove_dates": _bool_prop("Clear all dates on copied content"),
        },
        ["course_id", "source_course_id"],
    ),
    _read(
        "canvas.list_content_shares",
        "List content other teachers shared with, or received from, the token holder",
        _paged(
            {
                "direction": _choice_prop(
                    ["received", "sent"], "Shares received (default) or sent"
                )
            }
        ),
    ),
    _write(
        "canvas.create_content_share",
        "Send a copy of an assignment, page, quiz, or module to other teachers",
        {
            "receiver_ids": _ids_prop("Canvas user IDs of the teachers to share with"),
            "content_type": _choice_prop(
                [
                    "assignment",
                    "discussion_topic",
                    "page",
                    "quiz",
                    "module",
                    "module_item",
                ],
                "Kind of content to share",
            ),
            "content_id": _text_prop("ID of the content, from its list capability"),
        },
        ["receiver_ids", "content_type", "content_id"],
    ),
    _write(
        "canvas.update_content_share",
        "Mark a received content share read or unread",
        {
            "share_id": _SHARE_ID_PROP,
            "read_state": _choice_prop(
                ["read", "unread"], "Mark the share read or unread"
            ),
        },
        ["share_id", "read_state"],
    ),
    _write(
        "canvas.delete_content_share",
        "Remove a content share from the token holder's list",
        {"share_id": _SHARE_ID_PROP},
        ["share_id"],
    ),
    # ---- Outcomes ------------------------------------------------------------
    _read(
        "canvas.get_root_outcome_group",
        "Get a course's top-level outcome group",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _read(
        "canvas.list_outcome_groups",
        "List all outcome groups in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_outcome_group",
        "Get one outcome group",
        {"course_id": _course_id_prop(), "outcome_group_id": _outcome_group_id_prop()},
        ["course_id", "outcome_group_id"],
    ),
    _read(
        "canvas.list_outcome_group_links",
        "List every outcome linked anywhere in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.list_outcome_group_outcomes",
        "List outcomes linked in one outcome group",
        _paged(
            {
                "course_id": _course_id_prop(),
                "outcome_group_id": _outcome_group_id_prop(),
                "outcome_style": _choice_prop(
                    ["abbrev", "full"], "full includes ratings and description"
                ),
            }
        ),
        ["course_id", "outcome_group_id"],
    ),
    _read(
        "canvas.list_outcome_subgroups",
        "List child groups of an outcome group",
        _paged(
            {
                "course_id": _course_id_prop(),
                "outcome_group_id": _outcome_group_id_prop(),
            }
        ),
        ["course_id", "outcome_group_id"],
    ),
    _write(
        "canvas.create_outcome_subgroup",
        "Create an outcome group inside another",
        {
            "course_id": _course_id_prop(),
            "outcome_group_id": _outcome_group_id_prop(),
            "title": _text_prop("Outcome group heading, e.g. Writing skills"),
            "description": _text_prop("Group description as HTML"),
            "vendor_guid": _text_prop("External ID for the group"),
        },
        ["course_id", "outcome_group_id", "title"],
    ),
    _write(
        "canvas.update_outcome_group",
        "Rename or move an outcome group",
        {
            "course_id": _course_id_prop(),
            "outcome_group_id": _outcome_group_id_prop(),
            "title": _text_prop("Outcome group heading, e.g. Writing skills"),
            "description": _text_prop("Group description as HTML"),
            "vendor_guid": _text_prop("External ID for the group"),
            "parent_outcome_group_id": _outcome_group_id_prop()
            | {"description": "New parent group, from canvas.list_outcome_groups"},
        },
        ["course_id", "outcome_group_id"],
    ),
    _write(
        "canvas.delete_outcome_group",
        "Delete an outcome group and its links",
        {"course_id": _course_id_prop(), "outcome_group_id": _outcome_group_id_prop()},
        ["course_id", "outcome_group_id"],
    ),
    _write(
        "canvas.create_outcome",
        "Create a learning outcome in an outcome group",
        {
            "course_id": _course_id_prop(),
            "outcome_group_id": _outcome_group_id_prop(),
            **_outcome_props(),
        },
        ["course_id", "outcome_group_id", "title"],
    ),
    _write(
        "canvas.link_outcome",
        "Link an existing outcome into an outcome group",
        {
            "course_id": _course_id_prop(),
            "outcome_group_id": _outcome_group_id_prop(),
            "outcome_id": _OUTCOME_ID_PROP,
        },
        ["course_id", "outcome_group_id", "outcome_id"],
    ),
    _write(
        "canvas.remove_outcome_link",
        "Remove an outcome from an outcome group",
        {
            "course_id": _course_id_prop(),
            "outcome_group_id": _outcome_group_id_prop(),
            "outcome_id": _OUTCOME_ID_PROP,
        },
        ["course_id", "outcome_group_id", "outcome_id"],
    ),
    _read(
        "canvas.get_outcome",
        "Get a learning outcome",
        {"outcome_id": _OUTCOME_ID_PROP},
        ["outcome_id"],
    ),
    _write(
        "canvas.update_outcome",
        "Edit a learning outcome",
        {"outcome_id": _OUTCOME_ID_PROP, **_outcome_props()},
        ["outcome_id"],
    ),
    _read(
        "canvas.list_outcome_results",
        "List students' scores on outcomes. FERPA-relevant.",
        _paged({"course_id": _course_id_prop(), **_outcome_filter_props()}),
        ["course_id"],
    ),
    _read(
        "canvas.list_outcome_rollups",
        "List each student's mastery rollup per outcome. FERPA-relevant.",
        _paged(
            {
                "course_id": _course_id_prop(),
                "aggregate": _choice_prop(["course"], "Roll up the whole course"),
                **_outcome_filter_props(),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.list_outcome_alignments",
        "List outcome alignments for a student's assignments",
        {
            "course_id": _course_id_prop(),
            "student_id": _text_prop("Canvas user ID of the student"),
            "assignment_id": _assignment_id_prop(),
        },
        ["course_id", "student_id"],
    ),
    _read(
        "canvas.get_outcome_proficiency",
        "Get an account's default mastery scale",
        {"account_id": _account_id_prop()},
        ["account_id"],
    ),
    # ---- Groups and group sets -----------------------------------------------
    _read(
        "canvas.list_group_categories",
        "List group sets in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.get_group_category",
        "Get one group set",
        {
            "course_id": _course_id_prop(),
            "group_category_id": _group_category_id_prop(),
        },
        ["course_id", "group_category_id"],
    ),
    _write(
        "canvas.create_group_category",
        "Create a group set in a course",
        {"course_id": _course_id_prop(), **_group_category_props()},
        ["course_id", "name"],
    ),
    _write(
        "canvas.update_group_category",
        "Change a group set's name or sign-up rules",
        {
            "course_id": _course_id_prop(),
            "group_category_id": _group_category_id_prop(),
            **_group_category_props(),
        },
        ["course_id", "group_category_id"],
    ),
    _write(
        "canvas.delete_group_category",
        "Delete a group set and its groups",
        {
            "course_id": _course_id_prop(),
            "group_category_id": _group_category_id_prop(),
        },
        ["course_id", "group_category_id"],
    ),
    _read(
        "canvas.list_category_groups",
        "List groups in a group set",
        _paged(
            {
                "course_id": _course_id_prop(),
                "group_category_id": _group_category_id_prop(),
            }
        ),
        ["course_id", "group_category_id"],
    ),
    _read(
        "canvas.list_category_users",
        "List users in a group set, or those not yet in a group",
        _paged(
            {
                "course_id": _course_id_prop(),
                "group_category_id": _group_category_id_prop(),
                "search_term": _search_term_prop(),
                "unassigned": _bool_prop("Only users not in any group of the set"),
            }
        ),
        ["course_id", "group_category_id"],
    ),
    _write(
        "canvas.assign_unassigned_members",
        "Spread students without a group across the set's groups",
        {
            "course_id": _course_id_prop(),
            "group_category_id": _group_category_id_prop(),
            "sync": _bool_prop("Wait and return the new memberships"),
        },
        ["course_id", "group_category_id"],
    ),
    _write(
        "canvas.create_group",
        "Create a group in a group set",
        {
            "course_id": _course_id_prop(),
            "group_category_id": _group_category_id_prop(),
            **_group_props(),
        },
        ["course_id", "group_category_id", "name"],
    ),
    _write(
        "canvas.update_group",
        "Rename a group, change how users join, or replace its members",
        {
            "group_id": _group_id_prop(),
            **_group_props(),
            "members": _ids_prop("Canvas user IDs; replaces the whole member list"),
        },
        ["group_id"],
    ),
    _write(
        "canvas.delete_group",
        "Delete a group",
        {"group_id": _group_id_prop()},
        ["group_id"],
    ),
    _read(
        "canvas.list_group_memberships",
        "List memberships in a group",
        _paged(
            {
                "group_id": _group_id_prop(),
                "filter_states": _enum_array_prop(
                    ["accepted", "invited", "requested"],
                    "Only memberships in these states",
                ),
            }
        ),
        ["group_id"],
    ),
    _write(
        "canvas.add_group_member",
        "Add a user to a group",
        {"group_id": _group_id_prop(), "user_id": _user_id_prop()},
        ["group_id", "user_id"],
    ),
    _write(
        "canvas.update_group_membership",
        "Accept a group request or make a member the moderator",
        {
            "group_id": _group_id_prop(),
            "membership_id": _MEMBERSHIP_ID_PROP,
            "workflow_state": _choice_prop(["accepted"], "Accept a pending request"),
            "moderator": _bool_prop("Make or unmake the member a moderator"),
        },
        ["group_id", "membership_id"],
    ),
    _write(
        "canvas.remove_group_member",
        "Remove a member from a group",
        {"group_id": _group_id_prop(), "membership_id": _MEMBERSHIP_ID_PROP},
        ["group_id", "membership_id"],
    ),
    _write(
        "canvas.invite_to_group",
        "Invite people to a group by email",
        {
            "group_id": _group_id_prop(),
            "invitees": _ids_prop("Email addresses to invite"),
        },
        ["group_id", "invitees"],
    ),
    # ---- Appointment groups --------------------------------------------------
    _write(
        "canvas.reserve_time_slot",
        "Book an appointment slot for the token holder or a student",
        {
            "event_id": _text_prop("Slot event ID from get_appointment_group"),
            "participant_id": _text_prop(
                "User or group ID to book for; defaults to you"
            ),
            "comments": _text_prop("Note for the slot owner"),
            "cancel_existing": _bool_prop(
                "Drop the user's other bookings in the group"
            ),
        },
        ["event_id"],
    ),
    _read(
        "canvas.list_appointment_groups",
        "List appointment groups (scheduler sign-up slots)",
        _paged(
            {
                "scope": _choice_prop(
                    ["reservable", "manageable"],
                    "Slots you can book (default) or that you manage",
                ),
                "context_codes": _ids_prop("Only these courses, e.g. course_123"),
                "include_past_appointments": _bool_prop("Include slots in the past"),
                "include": _enum_array_prop(
                    [
                        "appointments",
                        "child_events",
                        "participant_count",
                        "reserved_times",
                        "all_context_codes",
                    ],
                    "Extra data to include",
                ),
            }
        ),
    ),
    _read(
        "canvas.get_appointment_group",
        "Get one appointment group and its slots",
        {
            "appointment_group_id": _appointment_group_id_prop(),
            "include": _enum_array_prop(
                ["child_events", "appointments", "all_context_codes"],
                "Extra data to include",
            ),
        },
        ["appointment_group_id"],
    ),
    _write(
        "canvas.create_appointment_group",
        "Create bookable appointment slots for one or more courses",
        _appointment_props(),
        ["context_codes", "title"],
    ),
    _write(
        "canvas.update_appointment_group",
        "Change an appointment group or add slots",
        {"appointment_group_id": _appointment_group_id_prop(), **_appointment_props()},
        ["appointment_group_id"],
    ),
    _write(
        "canvas.delete_appointment_group",
        "Delete an appointment group and cancel its bookings",
        {
            "appointment_group_id": _appointment_group_id_prop(),
            "cancel_reason": _text_prop("Reason shown to people who booked"),
        },
        ["appointment_group_id"],
    ),
    _read(
        "canvas.list_appointment_group_users",
        "List users who can book, or have booked, an appointment group",
        _paged(
            {
                "appointment_group_id": _appointment_group_id_prop(),
                "registration_status": _choice_prop(
                    ["all", "registered"], "Everyone, or only those who booked"
                ),
            }
        ),
        ["appointment_group_id"],
    ),
    _read(
        "canvas.get_next_appointment",
        "Get the token holder's next booked appointment",
        {
            "appointment_group_ids": _ids_prop(
                "Only these groups, from canvas.list_appointment_groups"
            )
        },
    ),
    # ---- Inbox extras --------------------------------------------------------
    _read(
        "canvas.get_unread_count",
        "Count the token holder's unread conversations",
        {},
    ),
    _write(
        "canvas.batch_update_conversations",
        "Mark, star, archive, or delete many conversations at once",
        {
            "conversation_ids": _ids_prop("Conversation IDs from list_conversations"),
            "event": _choice_prop(
                [
                    "mark_as_read",
                    "mark_as_unread",
                    "star",
                    "unstar",
                    "archive",
                    "destroy",
                ],
                "What to do to every listed conversation",
            ),
        },
        ["conversation_ids", "event"],
    ),
    _write(
        "canvas.mark_all_conversations_read",
        "Mark every conversation in the inbox read",
        {},
    ),
    _write(
        "canvas.add_conversation_recipients",
        "Add people to a group conversation",
        {"conversation_id": _conversation_id_prop(), "recipients": _RECIPIENTS_PROP},
        ["conversation_id", "recipients"],
    ),
    _write(
        "canvas.remove_conversation_messages",
        "Delete messages from a conversation in the token holder's inbox",
        {
            "conversation_id": _conversation_id_prop(),
            "message_ids": _ids_prop("Message IDs from canvas.get_conversation"),
        },
        ["conversation_id", "message_ids"],
    ),
    _read(
        "canvas.find_recipients",
        "Search people and courses the token holder can message",
        _paged(
            {
                "search": _text_prop("Name to search for"),
                "context": _text_prop("Limit to a course or group, e.g. course_123"),
                "type": _choice_prop(
                    ["user", "context"], "Only people, or only courses"
                ),
                "user_id": _text_prop("Return just this user if messageable"),
                "exclude": _ids_prop("User IDs or context codes to leave out"),
            }
        ),
    ),
    # ---- Planner notes and overrides -----------------------------------------
    _read(
        "canvas.list_planner_notes",
        "List the token holder's planner notes",
        _paged(
            {
                "start_date": _datetime_prop(
                    "Only notes on or after this ISO 8601 time"
                ),
                "end_date": _datetime_prop("Only notes before this ISO 8601 time"),
                "context_codes": _context_codes_prop(
                    "Only notes for these, e.g. course_123 or user_456"
                ),
            }
        ),
    ),
    _read(
        "canvas.get_planner_note",
        "Get one planner note",
        {"note_id": _planner_note_id_prop()},
        ["note_id"],
    ),
    _write(
        "canvas.create_planner_note",
        "Add a personal to-do note to the token holder's planner",
        _planner_note_props(),
        ["title", "todo_date"],
    ),
    _write(
        "canvas.update_planner_note",
        "Edit a planner note",
        {"note_id": _planner_note_id_prop(), **_planner_note_props()},
        ["note_id"],
    ),
    _write(
        "canvas.delete_planner_note",
        "Delete a planner note",
        {"note_id": _planner_note_id_prop()},
        ["note_id"],
    ),
    _read(
        "canvas.list_planner_overrides",
        "List items the token holder marked done or dismissed in the planner",
        _paged({}),
    ),
    _write(
        "canvas.create_planner_override",
        "Mark a planner item done or dismiss it",
        {
            "plannable_type": _choice_prop(_PLANNABLE_TYPES, "Kind of planner item"),
            "plannable_id": _text_prop("Item ID from canvas.list_planner_items"),
            "marked_complete": _bool_prop("Mark the item done"),
            "dismissed": _bool_prop("Hide the item from the opportunities list"),
        },
        ["plannable_type", "plannable_id"],
    ),
    _write(
        "canvas.update_planner_override",
        "Change whether a planner item is done or dismissed",
        {
            "override_id": _planner_override_id_prop(),
            "marked_complete": _bool_prop("Mark the item done"),
            "dismissed": _bool_prop("Hide the item from the opportunities list"),
        },
        ["override_id"],
    ),
    _write(
        "canvas.delete_planner_override",
        "Clear a planner done or dismissed mark",
        {"override_id": _planner_override_id_prop()},
        ["override_id"],
    ),
    # ---- Favorites and bookmarks ---------------------------------------------
    _read(
        "canvas.list_favorite_courses",
        "List courses on the token holder's dashboard",
        _paged({}),
    ),
    _write(
        "canvas.add_favorite_course",
        "Add a course to the token holder's dashboard",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _write(
        "canvas.remove_favorite_course",
        "Remove a course from the token holder's dashboard",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _read(
        "canvas.list_favorite_groups",
        "List the token holder's favorite groups",
        _paged({}),
    ),
    _write(
        "canvas.add_favorite_group",
        "Add a group to the token holder's favorites",
        {"group_id": _group_id_prop()},
        ["group_id"],
    ),
    _write(
        "canvas.remove_favorite_group",
        "Remove a group from the token holder's favorites",
        {"group_id": _group_id_prop()},
        ["group_id"],
    ),
    _read(
        "canvas.list_bookmarks",
        "List the token holder's Canvas bookmarks",
        _paged({}),
    ),
    _read(
        "canvas.get_bookmark",
        "Get one bookmark",
        {"bookmark_id": _bookmark_id_prop()},
        ["bookmark_id"],
    ),
    _write(
        "canvas.create_bookmark",
        "Bookmark a Canvas page for the token holder",
        _bookmark_props(),
        ["name", "url"],
    ),
    _write(
        "canvas.update_bookmark",
        "Rename, move, or repoint a bookmark",
        {"bookmark_id": _bookmark_id_prop(), **_bookmark_props()},
        ["bookmark_id"],
    ),
    _write(
        "canvas.delete_bookmark",
        "Delete a bookmark",
        {"bookmark_id": _bookmark_id_prop()},
        ["bookmark_id"],
    ),
    # ---- Analytics -----------------------------------------------------------
    _read(
        "canvas.get_course_activity_analytics",
        "Get daily page views and participation for a course",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _read(
        "canvas.get_course_assignment_analytics",
        "Get score distribution and on-time rates per assignment",
        {"course_id": _course_id_prop()},
        ["course_id"],
    ),
    _read(
        "canvas.list_student_summaries",
        "List page views, participation, and tardiness per student. FERPA-relevant.",
        _paged(
            {
                "course_id": _course_id_prop(),
                "sort_column": _choice_prop(
                    [
                        "name",
                        "name_descending",
                        "score",
                        "score_descending",
                        "participations",
                        "participations_descending",
                        "page_views",
                        "page_views_descending",
                    ],
                    "Sort order",
                ),
                "student_id": _text_prop("Only this student's Canvas user ID"),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.get_student_activity_analytics",
        "Get one student's page views and participation in a course",
        {"course_id": _course_id_prop(), "student_id": _STUDENT_ID_PROP},
        ["course_id", "student_id"],
    ),
    _read(
        "canvas.get_student_assignment_analytics",
        "Get one student's submission timing and scores in a course",
        {"course_id": _course_id_prop(), "student_id": _STUDENT_ID_PROP},
        ["course_id", "student_id"],
    ),
    _read(
        "canvas.get_student_messaging_analytics",
        "Get message counts between a student and instructors",
        {"course_id": _course_id_prop(), "student_id": _STUDENT_ID_PROP},
        ["course_id", "student_id"],
    ),
    _read(
        "canvas.get_account_analytics",
        "Get account-wide activity, grade, or usage statistics for a term (admin)",
        {
            "account_id": _account_id_prop(),
            "kind": _choice_prop(
                ["activity", "grades", "statistics"], "Which analytics to get"
            ),
            "term_id": _term_id_prop(),
            "period": _choice_prop(
                ["current", "completed"], "Term period when term_id is not given"
            ),
        },
        ["account_id", "kind"],
    ),
    # ---- External tools ------------------------------------------------------
    _read(
        "canvas.list_external_tools",
        "List LTI tools installed in a course (signing secrets removed)",
        _paged(
            {
                "course_id": _course_id_prop(),
                "search_term": _search_term_prop(),
                "selectable": _bool_prop("Only tools that can be picked as content"),
                "include_parents": _bool_prop("Include tools from parent accounts"),
                "placement": _text_prop(
                    "Only tools with this placement, e.g. editor_button"
                ),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.get_external_tool",
        "Get one LTI tool's settings (signing secrets removed)",
        {"course_id": _course_id_prop(), "tool_id": _tool_id_prop()},
        ["course_id", "tool_id"],
    ),
    _write(
        "canvas.delete_external_tool",
        "Remove an LTI tool from a course",
        {"course_id": _course_id_prop(), "tool_id": _tool_id_prop()},
        ["course_id", "tool_id"],
    ),
    # ---- Conferences, collaborations, ePortfolios, media ---------------------
    _read(
        "canvas.list_course_conferences",
        "List web conferences in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.list_my_conferences",
        "List web conferences the token holder can join",
        _paged({"state": _choice_prop(["live"], "Only conferences happening now")}),
    ),
    _read(
        "canvas.list_course_collaborations",
        "List shared documents (collaborations) in a course",
        _paged({"course_id": _course_id_prop()}),
        ["course_id"],
    ),
    _read(
        "canvas.list_collaboration_members",
        "List people and groups on a collaboration",
        _paged(
            {
                "collaboration_id": _text_prop(
                    "Collaboration ID from canvas.list_course_collaborations"
                ),
                "include": _enum_array_prop(
                    ["collaborator_lti_id", "avatar_image_url"], "Extra fields"
                ),
            }
        ),
        ["collaboration_id"],
    ),
    _read(
        "canvas.list_eportfolios",
        "List a user's ePortfolios",
        _paged(
            {
                "user_id": _user_id_prop(),
                "include": _enum_array_prop(
                    ["deleted", "spam_status"], "Extra portfolios or fields"
                ),
            }
        ),
        ["user_id"],
    ),
    _read(
        "canvas.get_eportfolio",
        "Get one ePortfolio",
        {"eportfolio_id": _EPORTFOLIO_ID_PROP},
        ["eportfolio_id"],
    ),
    _read(
        "canvas.list_eportfolio_pages",
        "List pages in an ePortfolio",
        _paged({"eportfolio_id": _EPORTFOLIO_ID_PROP}),
        ["eportfolio_id"],
    ),
    _read(
        "canvas.list_course_media_objects",
        "List audio and video recordings in a course",
        _paged(
            {
                "course_id": _course_id_prop(),
                "sort": _choice_prop(["title", "created_at"], "Field to sort media by"),
                "order": _SORT_ORDER_PROP,
                "exclude": _enum_array_prop(
                    ["sources", "tracks"], "Fields to leave out"
                ),
            }
        ),
        ["course_id"],
    ),
    _read(
        "canvas.search_course_content",
        "Search a course's pages, assignments, and discussions by meaning",
        {
            "course_id": _course_id_prop(),
            "q": _text_prop("What to search for"),
            "filter": _enum_array_prop(
                ["pages", "assignments", "announcements", "discussion_topics"],
                "Only these content types",
            ),
        },
        ["course_id", "q"],
    ),
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
