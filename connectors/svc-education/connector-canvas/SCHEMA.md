# Canvas LMS Connector — Target Schema Spec

Target `parameter_schema` for every Canvas capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/canvas.md`](../docs/agent-permissioning/canvas.md)
- Provider docs: <https://canvas.instructure.com/doc/api/>

## Design decisions (settled)

1. **Writes are destructive and opt-in.** Grading, posting, roster and
   curriculum changes, and messaging set `destructive: true` and sit under a
   separate `write` scope option with `default: False`, and require the
   `write` scope. Reads stay under the default-on `default` option. The two
   keys must differ, because the platform merges options that share one. The blast radius on student academic records is high
   and the FERPA exposure is real, so grants should add writes one by one.
2. **`canvas_domain` is a credential, not a parameter.** Each Canvas
   institution has its own subdomain (`canvas.instructure.com`,
   `mycollege.instructure.com`). The institution fence belongs in the
   credential layer — operators bind one connector instance per institution.
3. **`course_id` resolver-binds to `canvas.list_courses`.** The outermost
   permissioning hinge — operator accounts may carry teacher/TA/student
   enrollments across many courses; agents should be pinned to one (or a
   small allowlist).
4. **`assignment_id` resolver-binds to `canvas.list_assignments`** with
   `x-enum-depends-on: [course_id]` and
   `x-enum-from-args: {course_id: $param:course_id}`. Per-course enum.
5. **`user_id` is runtime opaque.** No source-list binding — operators
   would have to grant `canvas.list_students` to populate it, which is a
   broad PII pull. SIS forms (`sis_user_id:...`) are accepted by the API
   but not surfaced as a parameter shape; agents pass whatever the upstream
   system gave them.
6. **`per_page` clamped 1-100** (Canvas's max). Default 50.
7. **Pagination is RFC 5988 `Link` headers**, unusual vs. other connectors
   that return cursor tokens in JSON bodies. The adapter auto-follows
   `rel="next"` up to a 10-page cap and returns `next_page_url` if the cap
   trips. Callers may pass `page_url` to resume. The adapter rejects a
   cursor on another host or on a different path than the capability's
   route, so a cursor cannot reach a course the grant did not pin.

## Shared property builders

```python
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
```

## Per-capability target schemas

### `canvas.list_courses`

```python
{
    "type": "object",
    "properties": {
        "enrollment_state": {
            "type": "string",
            "enum": ["active", "invited_or_pending", "completed"],
        },
        "enrollment_type": {
            "type": "string",
            "enum": ["teacher", "student", "ta", "observer", "designer"],
        },
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "page_url": {"type": "string"},
    },
}
```

Source for `course_id` binding.

---

### `canvas.get_course`

```python
{
    "type": "object",
    "properties": {"course_id": _course_id_prop()},
    "required": ["course_id"],
}
```

---

### `canvas.list_assignments`

```python
{
    "type": "object",
    "properties": {
        "course_id": _course_id_prop(),
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "page_url": {"type": "string"},
    },
    "required": ["course_id"],
}
```

Source for `assignment_id` binding.

---

### `canvas.get_assignment`

```python
{
    "type": "object",
    "properties": {
        "course_id": _course_id_prop(),
        "assignment_id": _assignment_id_prop(),
    },
    "required": ["course_id", "assignment_id"],
}
```

---

### `canvas.list_submissions`

```python
{
    "type": "object",
    "properties": {
        "course_id": _course_id_prop(),
        "assignment_id": _assignment_id_prop(),
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "page_url": {"type": "string"},
    },
    "required": ["course_id", "assignment_id"],
}
```

Response carries student work content (essays, code, file uploads).
FERPA-relevant — broad PII surface.

---

### `canvas.get_submission`

```python
{
    "type": "object",
    "properties": {
        "course_id": _course_id_prop(),
        "assignment_id": _assignment_id_prop(),
        "user_id": {
            "type": "string",
            "description": "Runtime — Canvas user ID or 'self'",
        },
    },
    "required": ["course_id", "assignment_id", "user_id"],
}
```

---

### `canvas.list_students`

```python
{
    "type": "object",
    "properties": {
        "course_id": _course_id_prop(),
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "page_url": {"type": "string"},
    },
    "required": ["course_id"],
}
```

Returns names, emails, SIS IDs. Granting this is granting roster PII.

---

### `canvas.list_announcements`

```python
{
    "type": "object",
    "properties": {
        "course_id": _course_id_prop(),
        "start_date": {"type": "string", "format": "date"},
        "end_date": {"type": "string", "format": "date"},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "page_url": {"type": "string"},
    },
    "required": ["course_id"],
}
```

---

### `canvas.list_modules`

```python
{
    "type": "object",
    "properties": {
        "course_id": _course_id_prop(),
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "page_url": {"type": "string"},
    },
    "required": ["course_id"],
}
```

---

### `canvas.list_grades`

```python
{
    "type": "object",
    "properties": {
        "course_id": _course_id_prop(),
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
        "page_url": {"type": "string"},
    },
    "required": ["course_id"],
}
```

FERPA-relevant — academic records.

## Capabilities added after v1

The parameter schemas live in `capabilities.py`; they are built from these
shared helpers so the same field has the same shape everywhere:

- `_read(...)` / `_write(...)` build the declaration; `_write` adds
  `destructive: True`. `_paged(...)` adds `per_page` and `page_url`.
- ID props resolver-bind to their list capability:
  `section_id` -> `canvas.list_sections`, `enrollment_id` ->
  `canvas.list_enrollments`, `account_id` -> `canvas.list_accounts`,
  `group_id` -> `canvas.list_my_groups`, `assignment_group_id` ->
  `canvas.list_assignment_groups`, `rubric_id` -> `canvas.list_rubrics`,
  `topic_id` -> `canvas.list_discussion_topics`, `module_id` ->
  `canvas.list_modules`, `page_url` -> `canvas.list_pages` (`$.pages[*].url`),
  `file_id` -> `canvas.list_course_files`, `event_id` ->
  `canvas.list_calendar_events`, `conversation_id` ->
  `canvas.list_conversations`. Course-scoped ones carry
  `x-enum-depends-on: [course_id]`.
- Account-scoped IDs `term_id`, `role_id`, `notification_id`,
  and `report` bind to their lists with
  `x-enum-depends-on: [account_id]`; `override_id` binds per assignment and
  `question_id`/`report_id` per quiz (two-level `depends-on`); `tab_id`,
  `quiz_id` (New Quizzes), `item_id`, `folder_id`, `export_id`,
  `migration_id`, `outcome_group_id`, `group_category_id`,
  `grading_standard_id`, `column_id`, and `tool_id` bind per course;
  `appointment_group_id`, `note_id`, `override_id` (planner),
  `bookmark_id`, and `share_id` bind to the token holder's own lists.
  Channel, membership, submission, comment, and outcome IDs stay opaque.
- Lists of rows (`extensions`, `assignments`, `criteria`, `answers`,
  `slots`, `grading_scheme`) and maps (`grades`, `permissions`) are typed
  object schemas; free-form `object` is used only where Canvas defines the
  shape per type (`interaction_data`, `scoring_data`, report
  `parameters`).
- `user_id` stays runtime opaque, as in v1. `entry_id` is runtime opaque
  (entries are per-topic and deeply nested).
- Array filters (`include`, `enrollment_type`, `state`, `context_codes`,
  `content_types`, `course_ids`, `filter`) are sent as Canvas `name[]` keys.
- Date-time fields use `format: date-time`; `start_date`/`end_date` on
  calendar events use `format: date`.

See `docs/canvas.md` for the full capability table with HTTP routes.

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] No runtime-only `user_id` carries `x-enum-from`.
- [ ] `start_date`, `end_date` carry `format: date`.
- [ ] `per_page` clamped 1-100 with default 50.
- [ ] `canvas_domain` lives in credentials, never in `parameter_schema`.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **`user_id` binding** stays off even though `canvas.list_course_users`
   now exists: pulling a full roster to permission a single submission
   lookup is a poor tradeoff.
2. **Remaining API areas** and exclusions are listed under Roadmap in
   `docs/canvas.md`.
