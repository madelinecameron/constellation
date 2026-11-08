# Canvas LMS — Agent Permissioning Field Catalog

- **Connector path:** `svc-education/connector-canvas`
- **Provider docs reviewed:**
  - https://canvas.instructure.com/doc/api/
  - https://canvas.instructure.com/doc/api/courses.html
  - https://canvas.instructure.com/doc/api/assignments.html
  - https://canvas.instructure.com/doc/api/submissions.html
  - https://canvas.instructure.com/doc/api/announcements.html
  - https://canvas.instructure.com/doc/api/modules.html
  - https://canvas.instructure.com/doc/api/enrollments.html
- **Capabilities covered:** 353 (181 read, 172 destructive writes). Full list in `../canvas.md`.

## Summary

Canvas is a multi-tenant LMS — every institution runs at its own subdomain
(`canvas.instructure.com`, `mycollege.instructure.com`, ...) and the operator
account is institution-local. Auth is a bearer access token generated from
user settings ("+ New Access Token"); OAuth 2.0 via developer keys is also
supported but the bearer flow is simpler and works identically against the
REST API.

The permissioning posture is dominated by student PII and academic records.
Every read endpoint that returns student-shaped data is FERPA-relevant. Names,
emails, SIS IDs, current grades, submission content (essays, code, file
uploads, quiz responses), and enrollment status all flow through this
connector. Operators granting capabilities to low-trust agents should:

1. Pin `canvas_domain` at the credential layer (institution fence).
2. Allowlist `course_id` to a single course (or small set).
3. Treat `list_students`, `list_submissions`, `get_submission`, and
   `list_grades` as the highest-sensitivity capabilities — they're the ones
   that return identified student records. Consider denying these to agents
   without a documented teaching/TA use case.
4. Apply name/email/SIS-ID redaction policies before letting any of the
   list responses reach an LLM.

**Writes are opt-in.** Grading, announcements, conversations, enrollment
and curriculum changes carry both regulatory risk (grade tampering,
communication to students) and reputational risk (an agent posting to a
student-facing channel is a much louder failure than an agent posting to a
Slack workspace). Every write is `destructive: true` and sits under a
scope option that is off by default. Grant them one at a time, pin
`course_id`, and prefer the read capabilities for anything advisory.

## Credentials

| Field | Purpose | Suggested constraint |
|-------|---------|---------------------|
| `access_token` | Bearer token from user settings. | secret |
| `canvas_domain` | Institution subdomain (e.g. `mycollege.instructure.com`). The institution fence — pin per credential, NOT per call. | fixed per credential |

The adapter validates `canvas_domain` against `^[A-Za-z0-9.\-]+$` to block
URL-injection attempts (e.g. a token-grant for `canvas.instructure.com`
being redirected to `evil.com/api/v1/...`).

## Capabilities

### `canvas.list_courses` — List enrolled courses

Source for the `course_id` resolver binding.

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `enrollment_state` | Optional filter (active / invited_or_pending / completed). | enum |
| `enrollment_type` | Optional filter (teacher / student / ta / observer / designer). | enum |
| `per_page` | Bounded 1-100. Adapter auto-follows up to 10 pages. | range |

---

### `canvas.get_course` — Get course details

**Should-be-enum (bound)**

| Field | Type | Source |
|-------|------|--------|
| `course_id` | `string` | `canvas.list_courses` |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Connector-wide allowlist root. | `allowlist` |

---

### `canvas.list_assignments` — List assignments in a course

Source for the `assignment_id` resolver binding (depends on `course_id`).

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Course allowlist hinge. | `allowlist` |
| `per_page` | Bounded. | range |

---

### `canvas.get_assignment` — Get assignment details

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Course hinge. | `allowlist` |
| `assignment_id` | Per-course; bound to `list_assignments`. | `allowlist` |

---

### `canvas.list_submissions` — List submissions for an assignment

**High-sensitivity read.** Response embeds student work content: essay text,
code, file URLs, quiz answers, grading comments. Each row includes
`user_id` and (depending on enrollment role) student names.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Course hinge. | `allowlist` |
| `assignment_id` | Per-course. | `allowlist` |
| `per_page` | Bounded. Auto-follow can pull a full assignment's worth of student work in one call. | range; consider lowering the auto-follow cap for low-trust grants |

Flag for capability-level deny in low-trust grants.

---

### `canvas.get_submission` — Get a single student's submission

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Course hinge. | `allowlist` |
| `assignment_id` | Per-course. | `allowlist` |
| `user_id` | Runtime opaque. Canvas accepts SIS forms (`sis_user_id:abc`); document but don't expose as a separate parameter. The connector does not source-list users — pulling a roster to permission a single submission read is a worse PII tradeoff than passing the ID through. | none |

---

### `canvas.list_students` — Roster pull

**Highest-sensitivity read.** Returns student names, login IDs, emails (when
permitted), SIS IDs, avatar URLs. This is the canonical roster export.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Course hinge. | `allowlist` |
| `per_page` | Bounded. | range |

Flag for capability-level deny in low-trust grants. Apply name / email /
SIS-ID redaction policies before any LLM hop.

---

### `canvas.list_announcements` — List announcements posted to a course

Lower sensitivity (announcements are class-visible by construction) but still
includes posting author metadata.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Course hinge. | `allowlist` |
| `start_date` | Optional date filter (`format: date`). | format |
| `end_date` | Optional date filter (`format: date`). | format |

---

### `canvas.list_modules` — List course modules (curriculum structure)

Low sensitivity — module metadata, not student data.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Course hinge. | `allowlist` |
| `per_page` | Bounded. | range |

---

### `canvas.list_grades` — Enrollments with current grade

**High-sensitivity read.** Returns per-student current grades for the course.
FERPA-relevant academic records.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `course_id` | Course hinge. | `allowlist` |
| `per_page` | Bounded. | range |

Flag for capability-level deny in low-trust grants.

## Cross-capability themes

- **`canvas_domain` is the outermost fence**, scoped to credentials not
  parameters. One credential = one institution.
- **`course_id` is the universal hinge** — appears on every capability except
  `list_courses`. Bind to `canvas.list_courses` and allowlist per agent.
- **`assignment_id` depends on `course_id`** and resolves per-course.
- **`user_id` stays runtime opaque.** Source-listing users to populate it
  would mean granting a full roster pull to permission a single record
  lookup — a worse tradeoff than asking the caller to pass the ID through.
- **Integer vs. SIS IDs:** Canvas accepts both forms (`123`, `sis_user_id:abc`,
  `sis_course_id:CHEM-101-F26`). The schema is `string` to admit either;
  agents pass whatever the upstream system gave them.
- **Link-header pagination** is unusual versus other connectors. The adapter
  auto-follows up to 10 pages and surfaces `next_page_url` when capped.
  A `page_url` cursor must match the capability's own route on the
  institution's host, so pinning `course_id` also pins the cursor.
  Operators tuning for cost should know this — a `list_submissions` call on
  a large class can produce 10 × 100 = 1,000 student records per agent
  invocation.

## FERPA notice

The Family Educational Rights and Privacy Act (20 U.S.C. § 1232g) regulates
disclosure of student education records by U.S. institutions receiving
Department of Education funding. Submissions, grades, and roster data
returned by this connector are education records. Operators bear the
compliance responsibility for:

- Limiting agent access to records the underlying user has a legitimate
  educational interest in viewing.
- Logging which agent accessed which student's records.
- Honoring student opt-outs for directory-information disclosure.
- Applying retention and deletion policies to any cached responses.

The connector does not enforce FERPA — it executes whatever the bearer
token is authorized for. Permissioning policy lives in the grant layer.

## Write capabilities

The highest-risk writes, in rough order:

- `canvas.grade_submission`: changes a student's grade of record. Pin
  `course_id` and `assignment_id`.
- `canvas.enroll_user` / `canvas.remove_enrollment`: roster mutation.
  `remove_enrollment` defaults to `task=conclude`; constrain `task` to
  `conclude` for most grants.
- `canvas.update_course` with `event=delete`, `canvas.delete_assignment`,
  `canvas.delete_quiz`, `canvas.delete_page`, `canvas.delete_module`,
  `canvas.delete_file`, `canvas.delete_discussion_topic`: content removal.
- `canvas.create_announcement`, `canvas.create_conversation`,
  `canvas.add_conversation_message`, discussion posts: reach students
  directly and send notifications. Constrain `recipients` and
  `context_code` where the grant layer allows it.
- `canvas.submit_assignment`: submits work as the token holder; only
  meaningful on a student token.

`canvas.delete_file` reads the file through the course first, so a file
outside the allowlisted `course_id` fails with NOT_FOUND before the delete.

## Read capabilities added after v1

`list_course_users`, `get_course_user`, `get_user_profile`,
`list_enrollments`, `list_quiz_submissions`, `list_missing_submissions`,
`get_rubric` with assessments, `list_conversations`, `get_conversation`,
and `get_discussion_view` all return identified student data. Treat them
like `list_students` and `list_submissions`.
