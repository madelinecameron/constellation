# Canvas LMS Connector Spec

**Provider ID:** `canvas`
**Category:** `CategoryOther`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Read and manage courses, rosters, accounts, assignments, submissions, grades, rubrics, outcomes, classic and New Quizzes, discussions, pages, modules, files, groups, calendars and scheduler, inbox, planner, and analytics across Canvas LMS for a single institution. Reads sit under the default scope option. Writes are marked destructive and sit under a separate scope option that is off by default, so each grant opts in. The `canvas_domain` credential pins each connector instance to one institution's Canvas hostname (`canvas.instructure.com`, `mycollege.instructure.com`, etc.).

## Provider config

```go
"canvas": {
    ID:          "canvas",
    DisplayName: "Canvas LMS",
    Description: "Read courses, assignments, submissions, students, and grades",
    Category:    CategoryOther,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", HelpText: "Generated under Account → Settings → Approved Integrations → New Access Token.", DocURL: "https://community.canvaslms.com/t5/Admin-Guide/How-do-I-manage-API-access-tokens-as-an-admin/ta-p/89"},
        {Name: "canvas_domain", HelpText: "Your institution's Canvas hostname only, e.g. canvas.school.edu (no https:// or trailing path)."},
    },
},
```

## Auth setup (operator notes)

No platform setup required. Each user:

1. Sign in to your institution's Canvas.
2. Account → Settings → Approved Integrations → **+ New Access Token**.
3. Give it a label (e.g. "Constellation"). Copy the token immediately — Canvas shows it once.
4. Paste the token plus the Canvas hostname (`canvas.school.edu`, no scheme, no path) into the Connect modal.

The adapter sends `Authorization: Bearer <token>` and `Accept: application/json+canvas-string-ids` (avoids the float-precision issue on the default integer IDs). Base URL is `https://{canvas_domain}/api/v1`.

## Capabilities

353 capabilities: 181 read, 172 write. The full table is below; the original 12 reads keep their detailed entries. Pagination is RFC 5988 `Link` headers with `rel="next"` — adapter auto-follows up to 10 pages and returns `next_page_url` if the cap trips. Callers may pass `page_url` to resume from a `next_page_url` cursor. The cursor must be https on the `canvas_domain` host and have the same path as the capability's own route, so it cannot reach another course or endpoint. `per_page` clamped 1-100 (Canvas max), default 50.

### Full capability table

"Write" capabilities are `destructive: true` and listed under the write scope option.

| Capability | HTTP | Write | Description |
|---|---|---|---|
| `canvas.list_courses` | `GET /courses` |  | List courses the authenticated user is enrolled in |
| `canvas.get_course` | `GET /courses/{course_id}` |  | Get detailed information about a course |
| `canvas.list_assignments` | `GET /courses/{course_id}/assignments` |  | List assignments in a course |
| `canvas.get_assignment` | `GET /courses/{course_id}/assignments/{assignment_id}` |  | Get detailed information about an assignment |
| `canvas.list_submissions` | `GET /courses/{course_id}/assignments/{assignment_id}/submissions` |  | List submissions for an assignment. Response includes student work content (essays, code, file uploads). FERPA-relevant PII. |
| `canvas.get_submission` | `GET /courses/{course_id}/assignments/{assignment_id}/submissions/{user_id}` |  | Get a single student's submission for an assignment |
| `canvas.list_students` | `GET /courses/{course_id}/users?enrollment_type[]=student` |  | List students enrolled in a course. Returns names and (when permitted) emails and SIS IDs. Student PII. |
| `canvas.list_announcements` | `GET /announcements?context_codes[]=course_{course_id}` |  | List announcements posted in a course |
| `canvas.list_modules` | `GET /courses/{course_id}/modules` |  | List modules in a course |
| `canvas.list_grades` | `GET /courses/{course_id}/enrollments?type[]=StudentEnrollment` |  | List student enrollments with current grades for a course. FERPA-relevant academic records. |
| `canvas.list_quizzes` | `GET /courses/{course_id}/quizzes` |  | List quizzes for a course |
| `canvas.get_quiz` | `GET /courses/{course_id}/quizzes/{quiz_id}` |  | Get a single quiz by ID |
| `canvas.get_self` | `GET /users/self` |  | Get the Canvas user that owns the access token |
| `canvas.get_user_profile` | `GET /users/{user_id}/profile` |  | Get a user's profile (name, email, bio, time zone) |
| `canvas.list_course_users` | `GET /courses/{course_id}/users` |  | List users in a course with optional role, state, and name filters. Roster PII. |
| `canvas.get_course_user` | `GET /courses/{course_id}/users/{user_id}` |  | Get one user in a course |
| `canvas.update_course` | `PUT /courses/{course_id}` | yes | Update course details or publish, conclude, or delete the course |
| `canvas.get_course_settings` | `GET /courses/{course_id}/settings` |  | Get a course's settings (discussion, grading, and visibility options) |
| `canvas.list_sections` | `GET /courses/{course_id}/sections` |  | List sections in a course |
| `canvas.get_section` | `GET /courses/{course_id}/sections/{section_id}` |  | Get one section of a course |
| `canvas.create_section` | `POST /courses/{course_id}/sections` | yes | Create a section in a course |
| `canvas.list_enrollments` | `GET /courses/{course_id}/enrollments` |  | List enrollments in a course with role and state filters. Roster PII. |
| `canvas.enroll_user` | `POST /courses/{course_id}/enrollments` | yes | Enroll a user in a course with a given role |
| `canvas.remove_enrollment` | `DELETE /courses/{course_id}/enrollments/{enrollment_id}?task=` | yes | Conclude, deactivate, or delete a course enrollment |
| `canvas.list_accounts` | `GET /accounts` |  | List accounts the token holder can administer |
| `canvas.get_account` | `GET /accounts/{account_id}` |  | Get one account |
| `canvas.list_my_groups` | `GET /users/self/groups` |  | List groups the token holder belongs to |
| `canvas.list_course_groups` | `GET /courses/{course_id}/groups` |  | List groups in a course |
| `canvas.get_group` | `GET /groups/{group_id}` |  | Get one group |
| `canvas.list_group_users` | `GET /groups/{group_id}/users` |  | List members of a group |
| `canvas.create_assignment` | `POST /courses/{course_id}/assignments` | yes | Create an assignment in a course |
| `canvas.update_assignment` | `PUT /courses/{course_id}/assignments/{assignment_id}` | yes | Update an assignment's details, dates, or published state |
| `canvas.delete_assignment` | `DELETE /courses/{course_id}/assignments/{assignment_id}` | yes | Delete an assignment and its submissions from a course |
| `canvas.list_assignment_groups` | `GET /courses/{course_id}/assignment_groups` |  | List assignment groups (grade categories and weights) in a course |
| `canvas.grade_submission` | `PUT /courses/{course_id}/assignments/{assignment_id}/submissions/{user_id}` | yes | Grade or excuse a student's submission and optionally leave a comment |
| `canvas.submit_assignment` | `POST /courses/{course_id}/assignments/{assignment_id}/submissions` | yes | Submit text or a URL for an assignment as the token holder |
| `canvas.list_missing_submissions` | `GET /users/{user_id}/missing_submissions` |  | List past-due assignments a student has not submitted |
| `canvas.create_quiz` | `POST /courses/{course_id}/quizzes` | yes | Create a classic quiz in a course |
| `canvas.update_quiz` | `PUT /courses/{course_id}/quizzes/{quiz_id}` | yes | Update a classic quiz's details, dates, or published state |
| `canvas.delete_quiz` | `DELETE /courses/{course_id}/quizzes/{quiz_id}` | yes | Delete a classic quiz from a course |
| `canvas.list_quiz_submissions` | `GET /courses/{course_id}/quizzes/{quiz_id}/submissions` |  | List student attempts for a classic quiz. FERPA-relevant. |
| `canvas.list_rubrics` | `GET /courses/{course_id}/rubrics` |  | List rubrics in a course |
| `canvas.get_rubric` | `GET /courses/{course_id}/rubrics/{rubric_id}` |  | Get a rubric's criteria, optionally with its assessments |
| `canvas.list_grading_periods` | `GET /courses/{course_id}/grading_periods` |  | List grading periods (terms or quarters) for a course |
| `canvas.list_discussion_topics` | `GET /courses/{course_id}/discussion_topics` |  | List discussion topics in a course |
| `canvas.get_discussion_topic` | `GET /courses/{course_id}/discussion_topics/{topic_id}` |  | Get one discussion topic |
| `canvas.get_discussion_view` | `GET /courses/{course_id}/discussion_topics/{topic_id}/view` |  | Get a topic's full threaded entries and participants in one response |
| `canvas.create_discussion_topic` | `POST /courses/{course_id}/discussion_topics` | yes | Create a discussion topic in a course |
| `canvas.create_announcement` | `POST /courses/{course_id}/discussion_topics (is_announcement)` | yes | Post an announcement to a course. Students are notified. |
| `canvas.update_discussion_topic` | `PUT /courses/{course_id}/discussion_topics/{topic_id}` | yes | Update a discussion topic or announcement |
| `canvas.delete_discussion_topic` | `DELETE /courses/{course_id}/discussion_topics/{topic_id}` | yes | Delete a discussion topic or announcement and its replies |
| `canvas.list_discussion_entries` | `GET /courses/{course_id}/discussion_topics/{topic_id}/entries` |  | List top-level entries in a discussion topic |
| `canvas.list_discussion_replies` | `GET /courses/{course_id}/discussion_topics/{topic_id}/entries/{entry_id}/replies` |  | List replies to one discussion entry |
| `canvas.post_discussion_entry` | `POST /courses/{course_id}/discussion_topics/{topic_id}/entries` | yes | Post a new top-level entry to a discussion topic |
| `canvas.reply_to_discussion_entry` | `POST /courses/{course_id}/discussion_topics/{topic_id}/entries/{entry_id}/replies` | yes | Reply to an entry in a discussion topic |
| `canvas.list_pages` | `GET /courses/{course_id}/pages` |  | List wiki pages in a course |
| `canvas.get_page` | `GET /courses/{course_id}/pages/{page_url}` |  | Get a wiki page including its body |
| `canvas.create_page` | `POST /courses/{course_id}/pages` | yes | Create a wiki page in a course |
| `canvas.update_page` | `PUT /courses/{course_id}/pages/{page_url}` | yes | Update a wiki page's title, body, or settings |
| `canvas.delete_page` | `DELETE /courses/{course_id}/pages/{page_url}` | yes | Delete a wiki page from a course |
| `canvas.get_module` | `GET /courses/{course_id}/modules/{module_id}` |  | Get one module, optionally with its items |
| `canvas.list_module_items` | `GET /courses/{course_id}/modules/{module_id}/items` |  | List items (pages, assignments, files, links) in a module |
| `canvas.create_module` | `POST /courses/{course_id}/modules` | yes | Create a module in a course |
| `canvas.update_module` | `PUT /courses/{course_id}/modules/{module_id}` | yes | Update or publish a module |
| `canvas.delete_module` | `DELETE /courses/{course_id}/modules/{module_id}` | yes | Delete a module (its content stays in the course) |
| `canvas.create_module_item` | `POST /courses/{course_id}/modules/{module_id}/items` | yes | Add an existing page, assignment, file, quiz, or link to a module |
| `canvas.list_course_files` | `GET /courses/{course_id}/files` |  | List files in a course |
| `canvas.get_file` | `GET /courses/{course_id}/files/{file_id}` |  | Get a file's metadata and download URL |
| `canvas.list_course_folders` | `GET /courses/{course_id}/folders` |  | List all folders in a course |
| `canvas.delete_file` | `GET /courses/{course_id}/files/{file_id}, then DELETE /files/{file_id}` | yes | Delete a file from a course |
| `canvas.list_calendar_events` | `GET /calendar_events` |  | List calendar events or assignment due dates in a date range |
| `canvas.get_calendar_event` | `GET /calendar_events/{event_id}` |  | Get one calendar event |
| `canvas.create_calendar_event` | `POST /calendar_events` | yes | Create a calendar event on a course, group, or user calendar |
| `canvas.update_calendar_event` | `PUT /calendar_events/{event_id}` | yes | Update a calendar event |
| `canvas.delete_calendar_event` | `DELETE /calendar_events/{event_id}` | yes | Delete a calendar event and notify attendees |
| `canvas.list_conversations` | `GET /conversations` |  | List the token holder's inbox conversations |
| `canvas.get_conversation` | `GET /conversations/{conversation_id}` |  | Get a conversation with its messages |
| `canvas.create_conversation` | `POST /conversations` | yes | Send a new inbox message to users, a course, or a group |
| `canvas.add_conversation_message` | `POST /conversations/{conversation_id}/add_message` | yes | Reply in an existing conversation |
| `canvas.update_conversation` | `PUT /conversations/{conversation_id}` | yes | Mark a conversation read, unread, archived, or starred |
| `canvas.delete_conversation` | `DELETE /conversations/{conversation_id}` | yes | Delete a conversation from the token holder's inbox |
| `canvas.list_planner_items` | `GET /planner/items` |  | List the token holder's planner items (due work, events, notes) |
| `canvas.list_todo_items` | `GET /users/self/todo` |  | List the token holder's to-do items (work to submit or grade) |
| `canvas.list_upcoming_events` | `GET /users/self/upcoming_events` |  | List the token holder's upcoming events and due assignments |
| `canvas.create_course` | `POST /accounts/{account_id}/courses` | yes | Create a course in an account (admin) |
| `canvas.delete_course` | `DELETE /courses/{course_id}?event=conclude|delete` | yes | Conclude or permanently delete a course |
| `canvas.update_course_settings` | `PUT /courses/{course_id}/settings` | yes | Change course settings such as student permissions and visibility |
| `canvas.reset_course_content` | `POST /courses/{course_id}/reset_content` | yes | Delete all course content and return a fresh course shell |
| `canvas.list_course_activity_stream` | `GET /courses/{course_id}/activity_stream` |  | List recent activity in a course for the token holder |
| `canvas.list_course_todo` | `GET /courses/{course_id}/todo` |  | List the token holder's to-do items in one course |
| `canvas.get_course_permissions` | `GET /courses/{course_id}/permissions` |  | Check which permissions the token holder has in a course |
| `canvas.list_course_tabs` | `GET /courses/{course_id}/tabs` |  | List navigation tabs in a course |
| `canvas.update_course_tab` | `PUT /courses/{course_id}/tabs/{tab_id}` | yes | Move or hide a course navigation tab |
| `canvas.get_late_policy` | `GET /courses/{course_id}/late_policy` |  | Get a course's late and missing submission policy |
| `canvas.update_late_policy` | `PATCH /courses/{course_id}/late_policy (POST if none exists)` | yes | Set a course's late and missing submission policy |
| `canvas.list_effective_due_dates` | `GET /courses/{course_id}/effective_due_dates` |  | Get each student's effective due date per assignment |
| `canvas.list_course_features` | `GET /courses/{course_id}/features` |  | List feature flags for a course |
| `canvas.set_course_feature` | `PUT /courses/{course_id}/features/flags/{feature}` | yes | Turn a feature flag on or off for a course |
| `canvas.list_user_courses` | `GET /users/{user_id}/courses` |  | List courses for a user (observer or admin view) |
| `canvas.search_course_catalog` | `GET /search/all_courses` |  | Search the institution's public course catalog |
| `canvas.update_section` | `GET /courses/{course_id}/sections/{section_id}, then PUT /sections/{section_id}` | yes | Rename or change the dates of a section |
| `canvas.delete_section` | `GET /courses/{course_id}/sections/{section_id}, then DELETE /sections/{section_id}` | yes | Delete a section from a course |
| `canvas.crosslist_section` | `GET /courses/{course_id}/sections/{section_id}, then POST /sections/{section_id}/crosslist/{new_course_id}` | yes | Move a section into another course |
| `canvas.uncrosslist_section` | `GET /courses/{course_id}/sections/{section_id}, then DELETE /sections/{section_id}/crosslist` | yes | Return a cross-listed section to its original course |
| `canvas.list_section_enrollments` | `GET /courses/{course_id}/sections/{section_id}, then GET /sections/{section_id}/enrollments` |  | List enrollments in one section |
| `canvas.list_user_enrollments` | `GET /users/{user_id}/enrollments` |  | List all enrollments for one user |
| `canvas.accept_enrollment` | `POST /courses/{course_id}/enrollments/{enrollment_id}/accept` | yes | Accept a pending course invitation for the token holder |
| `canvas.reject_enrollment` | `POST /courses/{course_id}/enrollments/{enrollment_id}/reject` | yes | Decline a pending course invitation for the token holder |
| `canvas.reactivate_enrollment` | `PUT /courses/{course_id}/enrollments/{enrollment_id}/reactivate` | yes | Reactivate a deactivated enrollment |
| `canvas.set_last_attended` | `PUT /courses/{course_id}/users/{user_id}/last_attended` | yes | Record the last date a student attended a course |
| `canvas.list_account_users` | `GET /accounts/{account_id}/users` |  | List users in an account (admin) |
| `canvas.create_user` | `POST /accounts/{account_id}/users` | yes | Create a user with a login in an account (admin) |
| `canvas.update_user` | `PUT /users/{user_id}` | yes | Update a user's name, email, time zone, or profile |
| `canvas.list_page_views` | `GET /users/{user_id}/page_views` |  | List a user's page views (admin or self) |
| `canvas.list_activity_stream` | `GET /users/self/activity_stream` |  | List the token holder's recent activity across courses |
| `canvas.get_activity_stream_summary` | `GET /users/self/activity_stream/summary` |  | Count the token holder's recent activity by type |
| `canvas.list_recent_history` | `GET /users/self/history` |  | List pages the token holder recently visited |
| `canvas.list_observees` | `GET /users/{user_id}/observees` |  | List students a user observes |
| `canvas.add_observee` | `PUT /users/{user_id}/observees/{observee_id}` | yes | Let a user observe a student (admin) |
| `canvas.remove_observee` | `DELETE /users/{user_id}/observees/{observee_id}` | yes | Stop a user observing a student |
| `canvas.list_communication_channels` | `GET /users/{user_id}/communication_channels` |  | List a user's email and SMS contact channels |
| `canvas.create_communication_channel` | `POST /users/{user_id}/communication_channels` | yes | Add an email or SMS contact channel to a user |
| `canvas.delete_communication_channel` | `DELETE /users/{user_id}/communication_channels/{channel_id}` | yes | Remove a contact channel from a user |
| `canvas.list_notification_preferences` | `GET /users/{user_id}/communication_channels/{channel_id}/notification_preferences` |  | List notification settings for one contact channel |
| `canvas.update_notification_preference` | `PUT /users/self/communication_channels/{channel_id}/notification_preferences/{notification}` | yes | Set how often the token holder hears about one notification |
| `canvas.update_account` | `PUT /accounts/{account_id}` | yes | Rename an account or change its defaults (admin) |
| `canvas.list_sub_accounts` | `GET /accounts/{account_id}/sub_accounts` |  | List sub-accounts of an account |
| `canvas.create_sub_account` | `POST /accounts/{account_id}/sub_accounts` | yes | Create a sub-account (admin) |
| `canvas.list_account_courses` | `GET /accounts/{account_id}/courses` |  | List courses in an account (admin) |
| `canvas.list_enrollment_terms` | `GET /accounts/{account_id}/terms` |  | List enrollment terms in an account |
| `canvas.create_enrollment_term` | `POST /accounts/{account_id}/terms` | yes | Create an enrollment term (admin) |
| `canvas.update_enrollment_term` | `PUT /accounts/{account_id}/terms/{term_id}` | yes | Rename or change the dates of an enrollment term |
| `canvas.delete_enrollment_term` | `DELETE /accounts/{account_id}/terms/{term_id}` | yes | Delete an enrollment term |
| `canvas.list_account_admins` | `GET /accounts/{account_id}/admins` |  | List admins of an account |
| `canvas.add_account_admin` | `POST /accounts/{account_id}/admins` | yes | Make a user an admin of an account |
| `canvas.remove_account_admin` | `DELETE /accounts/{account_id}/admins/{user_id}` | yes | Remove a user's admin role on an account |
| `canvas.list_roles` | `GET /accounts/{account_id}/roles` |  | List roles defined in an account |
| `canvas.get_role` | `GET /accounts/{account_id}/roles/{role_id}` |  | Get a role and its permissions |
| `canvas.create_role` | `POST /accounts/{account_id}/roles` | yes | Create a custom account or course role |
| `canvas.update_role` | `PUT /accounts/{account_id}/roles/{role_id}` | yes | Rename a role or change its permissions |
| `canvas.deactivate_role` | `DELETE /accounts/{account_id}/roles/{role_id}` | yes | Deactivate a custom role |
| `canvas.list_account_notifications` | `GET /accounts/{account_id}/account_notifications` |  | List global announcements shown to account users |
| `canvas.create_account_notification` | `POST /accounts/{account_id}/account_notifications` | yes | Post a global announcement to account users (admin) |
| `canvas.update_account_notification` | `PUT /accounts/{account_id}/account_notifications/{notification_id}` | yes | Edit a global announcement (admin) |
| `canvas.close_account_notification` | `DELETE /accounts/{account_id}/account_notifications/{notification_id}` | yes | Dismiss a global announcement for the token holder |
| `canvas.list_account_reports` | `GET /accounts/{account_id}/reports` |  | List report types available in an account |
| `canvas.start_account_report` | `POST /accounts/{account_id}/reports/{report}` | yes | Start generating an account report (admin) |
| `canvas.list_account_report_runs` | `GET /accounts/{account_id}/reports/{report}` |  | List past runs of one account report |
| `canvas.get_account_report` | `GET /accounts/{account_id}/reports/{report}/{report_id}` |  | Get the status and file of an account report run |
| `canvas.delete_account_report` | `DELETE /accounts/{account_id}/reports/{report}/{report_id}` | yes | Delete an account report run |
| `canvas.list_account_calendars` | `GET /account_calendars` |  | List account calendars the token holder can see |
| `canvas.get_blueprint_template` | `GET /courses/{course_id}/blueprint_templates/default` |  | Get a blueprint course's sync template |
| `canvas.list_blueprint_associations` | `GET /courses/{course_id}/blueprint_templates/default/associated_courses` |  | List courses linked to a blueprint course |
| `canvas.update_blueprint_associations` | `PUT /courses/{course_id}/blueprint_templates/default/update_associations` | yes | Add or remove courses linked to a blueprint course |
| `canvas.sync_blueprint` | `POST /courses/{course_id}/blueprint_templates/default/migrations` | yes | Push blueprint changes to linked courses |
| `canvas.list_blueprint_migrations` | `GET /courses/{course_id}/blueprint_templates/default/migrations` |  | List past blueprint syncs |
| `canvas.list_assignment_overrides` | `GET /courses/{course_id}/assignments/{assignment_id}/overrides` |  | List per-student, section, or group date overrides on an assignment |
| `canvas.get_assignment_override` | `GET /courses/{course_id}/assignments/{assignment_id}/overrides/{override_id}` |  | Get one assignment date override |
| `canvas.create_assignment_override` | `POST /courses/{course_id}/assignments/{assignment_id}/overrides` | yes | Give students, a section, or a group different assignment dates |
| `canvas.update_assignment_override` | `PUT /courses/{course_id}/assignments/{assignment_id}/overrides/{override_id}` | yes | Change the dates or students of an assignment override |
| `canvas.delete_assignment_override` | `DELETE /courses/{course_id}/assignments/{assignment_id}/overrides/{override_id}` | yes | Remove an assignment date override |
| `canvas.duplicate_assignment` | `POST /courses/{course_id}/assignments/{assignment_id}/duplicate` | yes | Make a copy of an assignment in the same course |
| `canvas.list_user_assignments` | `GET /users/{user_id}/courses/{course_id}/assignments` |  | List a student's assignments in a course (observer or self view) |
| `canvas.bulk_update_assignment_dates` | `PUT /courses/{course_id}/assignments/bulk_update` | yes | Change the base dates of many assignments in one call |
| `canvas.create_assignment_extensions` | `POST /courses/{course_id}/assignments/{assignment_id}/extensions` | yes | Give students extra submission attempts on an assignment |
| `canvas.get_assignment_score_statistics` | `GET /courses/{course_id}/assignments/{assignment_id}/statistics` |  | Get min, max, mean, and quartile scores for an assignment |
| `canvas.get_assignment_group` | `GET /courses/{course_id}/assignment_groups/{assignment_group_id}` |  | Get one assignment group |
| `canvas.create_assignment_group` | `POST /courses/{course_id}/assignment_groups` | yes | Create an assignment group (grade category) |
| `canvas.update_assignment_group` | `PUT /courses/{course_id}/assignment_groups/{assignment_group_id}` | yes | Rename, reweight, or change drop rules of an assignment group |
| `canvas.delete_assignment_group` | `DELETE /courses/{course_id}/assignment_groups/{assignment_group_id}` | yes | Delete an assignment group and its assignments, or move them first |
| `canvas.list_course_submissions` | `GET /courses/{course_id}/students/submissions` |  | List submissions across many students and assignments. FERPA-relevant. |
| `canvas.bulk_grade_submissions` | `POST /courses/{course_id}/assignments/{assignment_id}/submissions/update_grades` | yes | Grade or comment on many students' submissions at once |
| `canvas.get_submission_summary` | `GET /courses/{course_id}/assignments/{assignment_id}/submission_summary` |  | Count graded, ungraded, and missing submissions for an assignment |
| `canvas.list_gradeable_students` | `GET /courses/{course_id}/assignments/{assignment_id}/gradeable_students` |  | List students who can be graded on an assignment |
| `canvas.set_submission_read` | `PUT or DELETE /courses/{course_id}/assignments/{assignment_id}/submissions/{user_id}/read` | yes | Mark a submission's feedback read or unread for the token holder |
| `canvas.update_submission_comment` | `PUT /courses/{course_id}/assignments/{assignment_id}/submissions/{user_id}/comments/{comment_id}` | yes | Edit a comment on a submission |
| `canvas.delete_submission_comment` | `DELETE /courses/{course_id}/assignments/{assignment_id}/submissions/{user_id}/comments/{comment_id}` | yes | Delete a comment on a submission |
| `canvas.list_peer_reviews` | `GET /courses/{course_id}/assignments/{assignment_id}/peer_reviews` |  | List peer review assignments for an assignment |
| `canvas.create_peer_review` | `POST /courses/{course_id}/assignments/{assignment_id}/submissions/{submission_id}/peer_reviews` | yes | Assign a student to review another student's submission |
| `canvas.delete_peer_review` | `DELETE /courses/{course_id}/assignments/{assignment_id}/submissions/{submission_id}/peer_reviews` | yes | Remove a peer review assignment |
| `canvas.create_rubric` | `POST /courses/{course_id}/rubrics` | yes | Create a rubric and optionally attach it to an assignment |
| `canvas.update_rubric` | `PUT /courses/{course_id}/rubrics/{rubric_id}` | yes | Change a rubric's title, criteria, or attachment |
| `canvas.delete_rubric` | `DELETE /courses/{course_id}/rubrics/{rubric_id}` | yes | Delete a rubric |
| `canvas.get_quiz_submission` | `GET /courses/{course_id}/quizzes/{quiz_id}/submissions/{submission_id}` |  | Get one quiz attempt |
| `canvas.list_quiz_submission_events` | `GET /courses/{course_id}/quizzes/{quiz_id}/submissions/{submission_id}/events` |  | List the answer and focus log of a quiz attempt |
| `canvas.list_quiz_questions` | `GET /courses/{course_id}/quizzes/{quiz_id}/questions` |  | List questions in a classic quiz |
| `canvas.get_quiz_question` | `GET /courses/{course_id}/quizzes/{quiz_id}/questions/{question_id}` |  | Get one classic quiz question |
| `canvas.create_quiz_question` | `POST /courses/{course_id}/quizzes/{quiz_id}/questions` | yes | Add a question to a classic quiz |
| `canvas.update_quiz_question` | `PUT /courses/{course_id}/quizzes/{quiz_id}/questions/{question_id}` | yes | Edit a classic quiz question |
| `canvas.delete_quiz_question` | `DELETE /courses/{course_id}/quizzes/{quiz_id}/questions/{question_id}` | yes | Remove a question from a classic quiz |
| `canvas.get_quiz_group` | `GET /courses/{course_id}/quizzes/{quiz_id}/groups/{quiz_group_id}` |  | Get a classic quiz question group |
| `canvas.create_quiz_group` | `POST /courses/{course_id}/quizzes/{quiz_id}/groups` | yes | Create a question group that draws random questions |
| `canvas.update_quiz_group` | `PUT /courses/{course_id}/quizzes/{quiz_id}/groups/{quiz_group_id}` | yes | Change a quiz question group |
| `canvas.delete_quiz_group` | `DELETE /courses/{course_id}/quizzes/{quiz_id}/groups/{quiz_group_id}` | yes | Delete a quiz question group |
| `canvas.list_quiz_reports` | `GET /courses/{course_id}/quizzes/{quiz_id}/reports` |  | List generated reports for a classic quiz |
| `canvas.get_quiz_report` | `GET /courses/{course_id}/quizzes/{quiz_id}/reports/{report_id}` |  | Get a quiz report's status and file |
| `canvas.create_quiz_report` | `POST /courses/{course_id}/quizzes/{quiz_id}/reports` | yes | Start generating a student or item analysis report |
| `canvas.get_quiz_statistics` | `GET /courses/{course_id}/quizzes/{quiz_id}/statistics` |  | Get answer statistics for a classic quiz |
| `canvas.create_quiz_extensions` | `POST /courses/{course_id}/quizzes/{quiz_id}/extensions` | yes | Give students extra time or attempts on a classic quiz |
| `canvas.list_new_quizzes` | `GET /api/quiz/v1/courses/{course_id}/quizzes` |  | List New Quizzes in a course |
| `canvas.get_new_quiz` | `GET /api/quiz/v1/courses/{course_id}/quizzes/{quiz_id}` |  | Get one New Quiz |
| `canvas.create_new_quiz` | `POST /api/quiz/v1/courses/{course_id}/quizzes` | yes | Create a New Quiz |
| `canvas.update_new_quiz` | `PATCH /api/quiz/v1/courses/{course_id}/quizzes/{quiz_id}` | yes | Update a New Quiz's settings |
| `canvas.delete_new_quiz` | `DELETE /api/quiz/v1/courses/{course_id}/quizzes/{quiz_id}` | yes | Delete a New Quiz |
| `canvas.list_new_quiz_items` | `GET /api/quiz/v1/courses/{course_id}/quizzes/{quiz_id}/items` |  | List questions and stimuli in a New Quiz |
| `canvas.get_new_quiz_item` | `GET /api/quiz/v1/courses/{course_id}/quizzes/{quiz_id}/items/{item_id}` |  | Get one New Quiz question |
| `canvas.create_new_quiz_item` | `POST /api/quiz/v1/courses/{course_id}/quizzes/{quiz_id}/items` | yes | Add a question to a New Quiz |
| `canvas.update_new_quiz_item` | `PATCH /api/quiz/v1/courses/{course_id}/quizzes/{quiz_id}/items/{item_id}` | yes | Edit a New Quiz question |
| `canvas.delete_new_quiz_item` | `DELETE /api/quiz/v1/courses/{course_id}/quizzes/{quiz_id}/items/{item_id}` | yes | Remove a question from a New Quiz |
| `canvas.list_grading_standards` | `GET /courses/{course_id}/grading_standards` |  | List grading schemes available in a course |
| `canvas.get_grading_standard` | `GET /courses/{course_id}/grading_standards/{grading_standard_id}` |  | Get one grading scheme |
| `canvas.create_grading_standard` | `POST /courses/{course_id}/grading_standards` | yes | Create a letter-grade scheme in a course |
| `canvas.list_custom_columns` | `GET /courses/{course_id}/custom_gradebook_columns` |  | List custom gradebook columns, such as Notes |
| `canvas.create_custom_column` | `POST /courses/{course_id}/custom_gradebook_columns` | yes | Add a custom gradebook column |
| `canvas.update_custom_column` | `PUT /courses/{course_id}/custom_gradebook_columns/{column_id}` | yes | Rename, move, or hide a custom gradebook column |
| `canvas.delete_custom_column` | `DELETE /courses/{course_id}/custom_gradebook_columns/{column_id}` | yes | Delete a custom gradebook column and its data |
| `canvas.list_custom_column_data` | `GET /courses/{course_id}/custom_gradebook_columns/{column_id}/data` |  | List every student's entry in a custom gradebook column |
| `canvas.update_custom_column_entry` | `PUT /courses/{course_id}/custom_gradebook_columns/{column_id}/data/{user_id}` | yes | Set one student's entry in a custom gradebook column |
| `canvas.list_gradebook_history_days` | `GET /courses/{course_id}/gradebook_history/days` |  | List days with grading activity in a course |
| `canvas.list_gradebook_history_feed` | `GET /courses/{course_id}/gradebook_history/feed` |  | List every grade version in a course, newest first |
| `canvas.list_grade_change_events` | `GET /audit/grade_change/courses/{course_id}` |  | List the grade change audit log for a course |
| `canvas.list_course_audit_events` | `GET /audit/course/courses/{course_id}` |  | List the course change audit log (admin) |
| `canvas.set_discussion_topic_read` | `PUT or DELETE /courses/{course_id}/discussion_topics/{topic_id}/read (or /read_all)` | yes | Mark a topic, and optionally all its replies, read or unread |
| `canvas.set_discussion_subscription` | `PUT or DELETE /courses/{course_id}/discussion_topics/{topic_id}/subscribed` | yes | Subscribe to or unsubscribe from a discussion topic |
| `canvas.update_discussion_entry` | `PUT /courses/{course_id}/discussion_topics/{topic_id}/entries/{entry_id}` | yes | Edit a discussion post |
| `canvas.delete_discussion_entry` | `DELETE /courses/{course_id}/discussion_topics/{topic_id}/entries/{entry_id}` | yes | Delete a discussion post |
| `canvas.rate_discussion_entry` | `POST /courses/{course_id}/discussion_topics/{topic_id}/entries/{entry_id}/rating` | yes | Like or unlike a discussion post |
| `canvas.set_discussion_entry_read` | `PUT or DELETE /courses/{course_id}/discussion_topics/{topic_id}/entries/{entry_id}/read` | yes | Mark one discussion post read or unread |
| `canvas.list_group_discussion_topics` | `GET /groups/{group_id}/discussion_topics` |  | List discussion topics in a group |
| `canvas.list_page_revisions` | `GET /courses/{course_id}/pages/{page_url}/revisions` |  | List saved versions of a page |
| `canvas.get_page_revision` | `GET /courses/{course_id}/pages/{page_url}/revisions/{revision_id}` |  | Get one saved version of a page |
| `canvas.revert_page` | `POST /courses/{course_id}/pages/{page_url}/revisions/{revision_id}` | yes | Restore a page to an earlier version |
| `canvas.get_front_page` | `GET /courses/{course_id}/front_page` |  | Get the course front page |
| `canvas.get_module_item` | `GET /courses/{course_id}/modules/{module_id}/items/{item_id}` |  | Get one module item |
| `canvas.update_module_item` | `PUT /courses/{course_id}/modules/{module_id}/items/{item_id}` | yes | Rename, move, indent, or publish a module item |
| `canvas.delete_module_item` | `DELETE /courses/{course_id}/modules/{module_id}/items/{item_id}` | yes | Remove an item from a module (the content stays in the course) |
| `canvas.set_module_item_done` | `PUT or DELETE /courses/{course_id}/modules/{module_id}/items/{item_id}/done` | yes | Mark a must-mark-done module item done or not done |
| `canvas.mark_module_item_read` | `POST /courses/{course_id}/modules/{module_id}/items/{item_id}/mark_read` | yes | Mark a must-view module item viewed |
| `canvas.select_mastery_path` | `POST /courses/{course_id}/modules/{module_id}/items/{item_id}/select_mastery_path` | yes | Choose a mastery path option on a module item |
| `canvas.get_module_item_sequence` | `GET /courses/{course_id}/module_item_sequence` |  | Get the previous and next module items around a piece of content |
| `canvas.update_file` | `GET /courses/{course_id}/files/{file_id}, then PUT /files/{file_id}` | yes | Rename, move, lock, or hide a course file |
| `canvas.get_folder` | `GET /courses/{course_id}/folders/{folder_id}` |  | Get one course folder |
| `canvas.list_folder_files` | `GET /courses/{course_id}/folders/{folder_id}, then GET /folders/{folder_id}/files` |  | List files in one course folder |
| `canvas.list_folder_subfolders` | `GET /courses/{course_id}/folders/{folder_id}, then GET /folders/{folder_id}/folders` |  | List folders inside one course folder |
| `canvas.create_folder` | `POST /courses/{course_id}/folders` | yes | Create a folder in a course |
| `canvas.update_folder` | `GET /courses/{course_id}/folders/{folder_id}, then PUT /folders/{folder_id}` | yes | Rename, move, lock, or hide a course folder |
| `canvas.delete_folder` | `GET /courses/{course_id}/folders/{folder_id}, then DELETE /folders/{folder_id}` | yes | Delete a course folder |
| `canvas.copy_file_to_folder` | `GET /courses/{course_id}/files/{source_file_id}, then GET /courses/{course_id}/folders/{folder_id}, then POST /folders/{folder_id}/copy_file` | yes | Copy a course file into a course folder |
| `canvas.get_course_files_quota` | `GET /courses/{course_id}/files/quota` |  | Get a course's file storage quota and usage |
| `canvas.list_my_files` | `GET /users/self/files` |  | List the token holder's personal files |
| `canvas.get_my_files_quota` | `GET /users/self/files/quota` |  | Get the token holder's personal file quota and usage |
| `canvas.set_usage_rights` | `PUT /courses/{course_id}/usage_rights` | yes | Set copyright and license info on course files |
| `canvas.list_content_licenses` | `GET /courses/{course_id}/content_licenses` |  | List licenses that can be set on course files |
| `canvas.list_content_exports` | `GET /courses/{course_id}/content_exports` |  | List course exports |
| `canvas.get_content_export` | `GET /courses/{course_id}/content_exports/{export_id}` |  | Get an export's progress and download link |
| `canvas.create_content_export` | `POST /courses/{course_id}/content_exports` | yes | Start exporting a course as a Common Cartridge, QTI, or zip file |
| `canvas.list_content_migrations` | `GET /courses/{course_id}/content_migrations` |  | List imports and course copies into a course |
| `canvas.get_content_migration` | `GET /courses/{course_id}/content_migrations/{migration_id}` |  | Get an import or course copy's progress |
| `canvas.get_progress` | `GET /progress/{progress_id}` |  | Check whether a bulk or background job finished |
| `canvas.list_migration_issues` | `GET /courses/{course_id}/content_migrations/{migration_id}/migration_issues` |  | List warnings and errors from an import or course copy |
| `canvas.list_migrators` | `GET /courses/{course_id}/content_migrations/migrators` |  | List import types the course supports |
| `canvas.copy_course_content` | `POST /courses/{course_id}/content_migrations` | yes | Copy all content from another course into this one |
| `canvas.list_content_shares` | `GET /users/self/content_shares/{received|sent}` |  | List content other teachers shared with, or received from, the token holder |
| `canvas.create_content_share` | `POST /users/self/content_shares` | yes | Send a copy of an assignment, page, quiz, or module to other teachers |
| `canvas.update_content_share` | `PUT /users/self/content_shares/{share_id}` | yes | Mark a received content share read or unread |
| `canvas.delete_content_share` | `DELETE /users/self/content_shares/{share_id}` | yes | Remove a content share from the token holder's list |
| `canvas.get_root_outcome_group` | `GET /courses/{course_id}/root_outcome_group` |  | Get a course's top-level outcome group |
| `canvas.list_outcome_groups` | `GET /courses/{course_id}/outcome_groups` |  | List all outcome groups in a course |
| `canvas.get_outcome_group` | `GET /courses/{course_id}/outcome_groups/{outcome_group_id}` |  | Get one outcome group |
| `canvas.list_outcome_group_links` | `GET /courses/{course_id}/outcome_group_links` |  | List every outcome linked anywhere in a course |
| `canvas.list_outcome_group_outcomes` | `GET /courses/{course_id}/outcome_groups/{outcome_group_id}/outcomes` |  | List outcomes linked in one outcome group |
| `canvas.list_outcome_subgroups` | `GET /courses/{course_id}/outcome_groups/{outcome_group_id}/subgroups` |  | List child groups of an outcome group |
| `canvas.create_outcome_subgroup` | `POST /courses/{course_id}/outcome_groups/{outcome_group_id}/subgroups` | yes | Create an outcome group inside another |
| `canvas.update_outcome_group` | `PUT /courses/{course_id}/outcome_groups/{outcome_group_id}` | yes | Rename or move an outcome group |
| `canvas.delete_outcome_group` | `DELETE /courses/{course_id}/outcome_groups/{outcome_group_id}` | yes | Delete an outcome group and its links |
| `canvas.create_outcome` | `POST /courses/{course_id}/outcome_groups/{outcome_group_id}/outcomes` | yes | Create a learning outcome in an outcome group |
| `canvas.link_outcome` | `PUT /courses/{course_id}/outcome_groups/{outcome_group_id}/outcomes/{outcome_id}` | yes | Link an existing outcome into an outcome group |
| `canvas.remove_outcome_link` | `DELETE /courses/{course_id}/outcome_groups/{outcome_group_id}/outcomes/{outcome_id}` | yes | Remove an outcome from an outcome group |
| `canvas.get_outcome` | `GET /outcomes/{outcome_id}` |  | Get a learning outcome |
| `canvas.update_outcome` | `PUT /outcomes/{outcome_id}` | yes | Edit a learning outcome |
| `canvas.list_outcome_results` | `GET /courses/{course_id}/outcome_results` |  | List students' scores on outcomes. FERPA-relevant. |
| `canvas.list_outcome_rollups` | `GET /courses/{course_id}/outcome_rollups` |  | List each student's mastery rollup per outcome. FERPA-relevant. |
| `canvas.list_outcome_alignments` | `GET /courses/{course_id}/outcome_alignments` |  | List outcome alignments for a student's assignments |
| `canvas.get_outcome_proficiency` | `GET /accounts/{account_id}/outcome_proficiency` |  | Get an account's default mastery scale |
| `canvas.list_group_categories` | `GET /courses/{course_id}/group_categories` |  | List group sets in a course |
| `canvas.get_group_category` | `GET /group_categories/{group_category_id}` |  | Get one group set |
| `canvas.create_group_category` | `POST /courses/{course_id}/group_categories` | yes | Create a group set in a course |
| `canvas.update_group_category` | `PUT /group_categories/{group_category_id}` | yes | Change a group set's name or sign-up rules |
| `canvas.delete_group_category` | `DELETE /group_categories/{group_category_id}` | yes | Delete a group set and its groups |
| `canvas.list_category_groups` | `GET /group_categories/{group_category_id}/groups` |  | List groups in a group set |
| `canvas.list_category_users` | `GET /group_categories/{group_category_id}/users` |  | List users in a group set, or those not yet in a group |
| `canvas.assign_unassigned_members` | `POST /group_categories/{group_category_id}/assign_unassigned_members` | yes | Spread students without a group across the set's groups |
| `canvas.create_group` | `POST /group_categories/{group_category_id}/groups` | yes | Create a group in a group set |
| `canvas.update_group` | `PUT /groups/{group_id}` | yes | Rename a group, change how users join, or replace its members |
| `canvas.delete_group` | `DELETE /groups/{group_id}` | yes | Delete a group |
| `canvas.list_group_memberships` | `GET /groups/{group_id}/memberships` |  | List memberships in a group |
| `canvas.add_group_member` | `POST /groups/{group_id}/memberships` | yes | Add a user to a group |
| `canvas.update_group_membership` | `PUT /groups/{group_id}/memberships/{membership_id}` | yes | Accept a group request or make a member the moderator |
| `canvas.remove_group_member` | `DELETE /groups/{group_id}/memberships/{membership_id}` | yes | Remove a member from a group |
| `canvas.invite_to_group` | `POST /groups/{group_id}/invite` | yes | Invite people to a group by email |
| `canvas.reserve_time_slot` | `POST /calendar_events/{event_id}/reservations[/{participant_id}]` | yes | Book an appointment slot for the token holder or a student |
| `canvas.list_appointment_groups` | `GET /appointment_groups` |  | List appointment groups (scheduler sign-up slots) |
| `canvas.get_appointment_group` | `GET /appointment_groups/{appointment_group_id}` |  | Get one appointment group and its slots |
| `canvas.create_appointment_group` | `POST /appointment_groups` | yes | Create bookable appointment slots for one or more courses |
| `canvas.update_appointment_group` | `PUT /appointment_groups/{appointment_group_id}` | yes | Change an appointment group or add slots |
| `canvas.delete_appointment_group` | `DELETE /appointment_groups/{appointment_group_id}` | yes | Delete an appointment group and cancel its bookings |
| `canvas.list_appointment_group_users` | `GET /appointment_groups/{appointment_group_id}/users` |  | List users who can book, or have booked, an appointment group |
| `canvas.get_next_appointment` | `GET /appointment_groups/next_appointment` |  | Get the token holder's next booked appointment |
| `canvas.get_unread_count` | `GET /conversations/unread_count` |  | Count the token holder's unread conversations |
| `canvas.batch_update_conversations` | `PUT /conversations` | yes | Mark, star, archive, or delete many conversations at once |
| `canvas.mark_all_conversations_read` | `POST /conversations/mark_all_as_read` | yes | Mark every conversation in the inbox read |
| `canvas.add_conversation_recipients` | `POST /conversations/{conversation_id}/add_recipients` | yes | Add people to a group conversation |
| `canvas.remove_conversation_messages` | `POST /conversations/{conversation_id}/remove_messages` | yes | Delete messages from a conversation in the token holder's inbox |
| `canvas.find_recipients` | `GET /search/recipients` |  | Search people and courses the token holder can message |
| `canvas.list_planner_notes` | `GET /planner_notes` |  | List the token holder's planner notes |
| `canvas.get_planner_note` | `GET /planner_notes/{note_id}` |  | Get one planner note |
| `canvas.create_planner_note` | `POST /planner_notes` | yes | Add a personal to-do note to the token holder's planner |
| `canvas.update_planner_note` | `PUT /planner_notes/{note_id}` | yes | Edit a planner note |
| `canvas.delete_planner_note` | `DELETE /planner_notes/{note_id}` | yes | Delete a planner note |
| `canvas.list_planner_overrides` | `GET /planner/overrides` |  | List items the token holder marked done or dismissed in the planner |
| `canvas.create_planner_override` | `POST /planner/overrides` | yes | Mark a planner item done or dismiss it |
| `canvas.update_planner_override` | `PUT /planner/overrides/{override_id}` | yes | Change whether a planner item is done or dismissed |
| `canvas.delete_planner_override` | `DELETE /planner/overrides/{override_id}` | yes | Clear a planner done or dismissed mark |
| `canvas.list_favorite_courses` | `GET /users/self/favorites/courses` |  | List courses on the token holder's dashboard |
| `canvas.add_favorite_course` | `POST /users/self/favorites/courses/{course_id}` | yes | Add a course to the token holder's dashboard |
| `canvas.remove_favorite_course` | `DELETE /users/self/favorites/courses/{course_id}` | yes | Remove a course from the token holder's dashboard |
| `canvas.list_favorite_groups` | `GET /users/self/favorites/groups` |  | List the token holder's favorite groups |
| `canvas.add_favorite_group` | `POST /users/self/favorites/groups/{group_id}` | yes | Add a group to the token holder's favorites |
| `canvas.remove_favorite_group` | `DELETE /users/self/favorites/groups/{group_id}` | yes | Remove a group from the token holder's favorites |
| `canvas.list_bookmarks` | `GET /users/self/bookmarks` |  | List the token holder's Canvas bookmarks |
| `canvas.get_bookmark` | `GET /users/self/bookmarks/{bookmark_id}` |  | Get one bookmark |
| `canvas.create_bookmark` | `POST /users/self/bookmarks` | yes | Bookmark a Canvas page for the token holder |
| `canvas.update_bookmark` | `PUT /users/self/bookmarks/{bookmark_id}` | yes | Rename, move, or repoint a bookmark |
| `canvas.delete_bookmark` | `DELETE /users/self/bookmarks/{bookmark_id}` | yes | Delete a bookmark |
| `canvas.get_course_activity_analytics` | `GET /courses/{course_id}/analytics/activity` |  | Get daily page views and participation for a course |
| `canvas.get_course_assignment_analytics` | `GET /courses/{course_id}/analytics/assignments` |  | Get score distribution and on-time rates per assignment |
| `canvas.list_student_summaries` | `GET /courses/{course_id}/analytics/student_summaries` |  | List page views, participation, and tardiness per student. FERPA-relevant. |
| `canvas.get_student_activity_analytics` | `GET /courses/{course_id}/analytics/users/{student_id}/activity` |  | Get one student's page views and participation in a course |
| `canvas.get_student_assignment_analytics` | `GET /courses/{course_id}/analytics/users/{student_id}/assignments` |  | Get one student's submission timing and scores in a course |
| `canvas.get_student_messaging_analytics` | `GET /courses/{course_id}/analytics/users/{student_id}/communication` |  | Get message counts between a student and instructors |
| `canvas.get_account_analytics` | `GET /accounts/{account_id}/analytics/{current|completed|terms/{term_id}}/{kind}` |  | Get account-wide activity, grade, or usage statistics for a term (admin) |
| `canvas.list_external_tools` | `GET /courses/{course_id}/external_tools` |  | List LTI tools installed in a course (signing secrets removed) |
| `canvas.get_external_tool` | `GET /courses/{course_id}/external_tools/{tool_id}` |  | Get one LTI tool's settings (signing secrets removed) |
| `canvas.delete_external_tool` | `DELETE /courses/{course_id}/external_tools/{tool_id}` | yes | Remove an LTI tool from a course |
| `canvas.list_course_conferences` | `GET /courses/{course_id}/conferences` |  | List web conferences in a course |
| `canvas.list_my_conferences` | `GET /conferences` |  | List web conferences the token holder can join |
| `canvas.list_course_collaborations` | `GET /courses/{course_id}/collaborations` |  | List shared documents (collaborations) in a course |
| `canvas.list_collaboration_members` | `GET /collaborations/{collaboration_id}/members` |  | List people and groups on a collaboration |
| `canvas.list_eportfolios` | `GET /users/{user_id}/eportfolios` |  | List a user's ePortfolios |
| `canvas.get_eportfolio` | `GET /eportfolios/{eportfolio_id}` |  | Get one ePortfolio |
| `canvas.list_eportfolio_pages` | `GET /eportfolios/{eportfolio_id}/pages` |  | List pages in an ePortfolio |
| `canvas.list_course_media_objects` | `GET /courses/{course_id}/media_objects` |  | List audio and video recordings in a course |
| `canvas.search_course_content` | `GET /courses/{course_id}/smartsearch` |  | Search a course's pages, assignments, and discussions by meaning |

Every handler quotes each path segment built from a parameter (`:` is kept so `sis_user_id:...` and `page_id:...` forms work) and reject `.`/`..`. List calls go through the same Link-header pager as the originals. Wrapped list bodies (`quiz_submissions`, `grading_periods`) are flattened across pages. `delete_file` first reads the file through `/courses/{course_id}/files/{file_id}` so a file outside the allowlisted course 404s before the bare-ID delete runs. `submit_assignment` supports `online_text_entry` and `online_url` only; file uploads are a multi-step binary flow and are out of scope.

More of Canvas's write routes take a bare ID (`/sections/{id}`, `/files/{id}`, `/folders/{id}`). Those capabilities still take `course_id` and first GET the resource through its course-scoped route (`/courses/{course_id}/sections/{id}`, `/files/{id}`, `/folders/{id}`), so a section, file, or folder in another course 404s before the write runs. Moving a file or folder also checks the target folder. Group set capabilities that act on one set (`get_`, `update_`, `delete_group_category`, `list_category_groups`, `list_category_users`, `assign_unassigned_members`, `create_group`) require `course_id` and first read the set, refusing it with NOT_FOUND unless its `course_id` is that course; account-level group sets are not reachable. Group, outcome, ePortfolio, and appointment group routes are bare-ID in Canvas with no course-scoped read, so the token holder's Canvas role is the only fence there.

Paths in the table are relative to `/api/v1`, except New Quizzes, which live under `/api/quiz/v1` on the same host. The New Quizzes API has no publish field; publish a New Quiz by calling `canvas.update_assignment` with `published: true` on the quiz's `assignment_id`. `list_external_tools`, `get_external_tool`, and `delete_external_tool` drop `consumer_key` and `shared_secret` (the LTI 1.1 signing pair) from every tool. Toggle capabilities (`set_*_read`, `set_discussion_subscription`, `set_module_item_done`) send PUT for true or omitted and DELETE for false. `list_page_revisions` resumes with `revisions_page_url`, because `page_url` names the page. Bulk grading, bulk date changes, conversation batch updates, and group auto-assign return a Canvas `progress` object; poll it with `canvas.get_progress` until `workflow_state` is `completed` or `failed`. Progress IDs are bare-ID with no course route, so `get_progress` is fenced only by the token holder's Canvas role; a progress object holds job state, not course content.

### `canvas.list_courses`
- **HTTP:** `GET /courses`
- **Schema:** `{enrollment_state: enum[active, invited_or_pending, completed], enrollment_type: enum[teacher, student, ta, observer, designer], per_page, page_url}`
- **Returns:** `{courses, next_page_url}`. Source for `course_id` resolver binding.

### `canvas.get_course`
- **HTTP:** `GET /courses/{course_id}`
- **Schema:** `{course_id*}`

### `canvas.list_assignments`
- **HTTP:** `GET /courses/{course_id}/assignments`
- **Schema:** `{course_id*, per_page, page_url}` — source for `assignment_id` with `x-enum-depends-on: [course_id]`.

### `canvas.get_assignment`
- **HTTP:** `GET /courses/{course_id}/assignments/{assignment_id}`
- **Schema:** `{course_id*, assignment_id*}`

### `canvas.list_submissions`
- **HTTP:** `GET /courses/{course_id}/assignments/{assignment_id}/submissions`
- **Schema:** `{course_id*, assignment_id*, per_page, page_url}`
- **Note:** Response includes student work content (essays, code, file uploads). FERPA-relevant.

### `canvas.get_submission`
- **HTTP:** `GET /courses/{course_id}/assignments/{assignment_id}/submissions/{user_id}`
- **Schema:** `{course_id*, assignment_id*, user_id*}` — `user_id` is runtime; accepts numeric, `self`, or `sis_user_id:abc123`. Not resolver-bound (avoids forcing a `list_students` grant just to look up one submission).

### `canvas.list_students`
- **HTTP:** `GET /courses/{course_id}/users?enrollment_type[]=student`
- **Schema:** `{course_id*, per_page, page_url}`
- **Note:** Returns names, emails, SIS IDs. Roster PII.

### `canvas.list_announcements`
- **HTTP:** `GET /announcements?context_codes[]=course_{course_id}`
- **Schema:** `{course_id*, start_date (date), end_date (date), per_page, page_url}`

### `canvas.list_modules`
- **HTTP:** `GET /courses/{course_id}/modules`
- **Schema:** `{course_id*, per_page, page_url}`

### `canvas.list_grades`
- **HTTP:** `GET /courses/{course_id}/enrollments?type[]=StudentEnrollment&include[]=current_grade`
- **Schema:** `{course_id*, per_page, page_url}`
- **Note:** FERPA-relevant academic records.

### `canvas.list_quizzes`
- **HTTP:** `GET /courses/{course_id}/quizzes`
- **Schema:** `{course_id*, per_page, page_url}` — source for `quiz_id` with `x-enum-depends-on: [course_id]`.

### `canvas.get_quiz`
- **HTTP:** `GET /courses/{course_id}/quizzes/{quiz_id}`
- **Schema:** `{course_id*, quiz_id*}`

## Scope options

| Scope option | Default | Capabilities |
|---|---|---|
| `default`: read | yes | all 181 read capabilities |
| `write`: change courses, rosters, coursework, posts, messages | no | all 172 write capabilities |

The two options have different scope keys. The platform merges options that share a key, so a shared key would put every write under the default-on read option. Reads require `default`; writes require `write`.

API-key shape — Canvas access tokens carry the user's effective permissions (teacher / TA / student / observer / designer). The connector doesn't sub-scope; the Canvas role does.

## Verify method

**Probe:** `canvas.get_self` (`GET {instance_url}/api/v1/users/self`). Exposed as a tool capability and reused as the verify hook — returns the token holder's user record.

**Credentials exercised:** the stored access token in `Authorization: Bearer` AND the stored `instance_url` (verify is the canonical check that the institution-specific URL actually resolves to a reachable Canvas host).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect" (Canvas tokens don't expire by default, so a 401 usually means the operator revoked it).
- 403 → `INVALID_TOKEN` (account suspended or token's scope reduced).
- 429 → `RATE_LIMITED` (transient; Canvas returns `X-Rate-Limit-Remaining`).
- 5xx → `UPSTREAM_ERROR` (transient).
- DNS / TLS / connection-refused / timeout → `NETWORK_ERROR` with `instance_url` surfaced — institutional Canvas hosts vary, so URL typos are common.

## Provider notes

- **`canvas_domain` is institution-pinned.** Each institution runs at its own subdomain (`canvas.instructure.com`, `mycollege.instructure.com`, sometimes a vanity domain like `canvas.school.edu`). Adapter validates against `^[A-Za-z0-9.\-]+$` and prepends `https://` + appends `/api/v1`. Operators bind one connector instance per institution.
- **Writes are opt-in.** Grading, posting, roster changes, and messaging carry FERPA blast radius and reach students directly. They are `destructive`, so the gateway flags them to the agent, and they live under a non-default scope option. Canvas has no idempotency keys; retries of a create can duplicate it.
- **`Accept: application/json+canvas-string-ids`** is mandatory. Without it, Canvas returns 64-bit integer IDs that lose precision once JSON.parse'd in any JS context. Adapter sets it unconditionally.
- **`per_page` capped at 100** (Canvas default is 10 — bump to 50 unless caller specifies). Adapter auto-follows `Link rel="next"` up to 10 pages, then returns `next_page_url`. Callers wanting more should narrow filters or resume via `page_url`.
- **`user_id` accepts SIS forms** like `sis_user_id:abc123` and `self`. Pass through as-is; Canvas handles resolution.
- **Token revocation** is dashboard-only (Account → Settings → Approved Integrations → ✕). Tokens do not expire.
- **Sub-account scoping is implicit.** A teacher token sees only their courses; a sub-account admin token sees the sub-account. No explicit `account_id` filtering needed for the per-course read surface.

## Roadmap

- **Not yet covered:** course pacing, moderated grading (provisional grades), rubric associations and assessments as standalone calls, quiz IP filters, assignment and quiz override listings across a whole course, user avatars, custom colors and dashboard positions, account-level grading period sets, sandboxes and temporary enrollments, brand configs, CSP settings, error reports, and comm message audit (admin).
- **Excluded:** access tokens, developer keys, API token scopes, InstAccess and JWTs, observer pairing codes, LTI sessionless launch URLs, and creating or editing LTI tools (all credential issuance or credential input); authentication providers, logins and passwords, and the authentication log; LTI Advantage services (line items, names and roles, scores, results, asset processor, notice handlers, LTI registrations, resource links, context controls), which need LTI 1.3 client-credential auth; live events and webhook subscriptions (LTI JWT auth, streaming); GraphQL (raw query passthrough); SIS imports, outcome and group CSV imports, content migration file imports, and file and submission uploads (multipart binary); quiz submission question answering (needs a per-attempt validation token); the Polls API (deprecated).
