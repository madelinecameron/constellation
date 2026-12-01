"""Tests for the Canvas LMS adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import CanvasAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> CanvasAdapter:
    adapter = CanvasAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK", "canvas_domain": "canvas.instructure.com"}


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "canvas.list_courses", {}, {"canvas_domain": "x.instructure.com"}
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_domain(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("canvas.list_courses", {}, {"access_token": "TOK"})
        assert exc.value.code == BAD_REQUEST

    def test_invalid_domain(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "canvas.list_courses",
                {},
                {"access_token": "TOK", "canvas_domain": "evil domain/path"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("canvas.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_probes_users_self_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": "1"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "canvas.get_self"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == (
            "GET",
            "https://canvas.instructure.com/api/v1/users/self",
        )

    def test_verify_401_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": [{"message": "bad token"}]})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "canvas.get_self")
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": [{"message": "bad token"}]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("canvas.list_courses", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"errors": [{"message": "missing"}]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("canvas.get_course", {"course_id": "999"}, _credentials())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("canvas.list_courses", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestCourses:
    def test_list_sends_bearer_and_domain(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "1", "name": "Math 101"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.list_courses",
            {"enrollment_state": "active", "per_page": 10},
            _credentials(),
        )
        assert result["courses"][0]["name"] == "Math 101"
        assert result["next_page_url"] is None
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == "https://canvas.instructure.com/api/v1/courses"
        headers = call.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"
        params = call.kwargs["params"]
        assert params["enrollment_state"] == "active"
        assert params["per_page"] == 10

    def test_list_uses_credential_domain(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "canvas.list_courses",
            {},
            {"access_token": "TOK", "canvas_domain": "mycollege.instructure.com"},
        )
        url = session.request.call_args.args[1]
        assert url.startswith("https://mycollege.instructure.com/api/v1/")

    def test_list_auto_follows_link_next(self):
        page1 = FakeResponse(
            200,
            json_body=[{"id": "1"}],
            headers={
                "Link": '<https://canvas.instructure.com/api/v1/courses?page=2&per_page=50>; rel="next", '
                '<https://canvas.instructure.com/api/v1/courses?page=1&per_page=50>; rel="first"'
            },
        )
        page2 = FakeResponse(200, json_body=[{"id": "2"}])
        session = fake_session([page1, page2])
        adapter = _adapter_with(session)
        result = adapter.execute("canvas.list_courses", {}, _credentials())
        assert [c["id"] for c in result["courses"]] == ["1", "2"]
        assert result["next_page_url"] is None
        # Second call must hit the absolute next URL with no extra params.
        second_call = session.request.call_args_list[1]
        assert second_call.args[1].startswith(
            "https://canvas.instructure.com/api/v1/courses?page=2"
        )
        assert second_call.kwargs.get("params") is None

    def test_list_resume_via_page_url(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "9"}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "canvas.list_courses",
            {"page_url": "https://canvas.instructure.com/api/v1/courses?page=5"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == "https://canvas.instructure.com/api/v1/courses?page=5"
        assert call.kwargs.get("params") == {}

    def test_page_url_on_another_host_is_rejected(self):
        """The token rides on every paged GET; page_url must not redirect it."""
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "canvas.list_courses",
                {"page_url": "https://attacker.example/collect"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_page_url_on_lookalike_host_is_rejected(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "canvas.list_courses",
                {"page_url": "https://canvas.instructure.com.attacker.example/x"},
                _credentials(),
            )
        assert session.request.call_count == 0

    def test_page_url_downgraded_to_http_is_rejected(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "canvas.list_courses",
                {"page_url": "http://canvas.instructure.com/api/v1/courses"},
                _credentials(),
            )
        assert session.request.call_count == 0

    def test_page_url_respects_the_tenant_domain(self):
        """A cursor from one institution must not be replayed against another."""
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "canvas.list_courses",
                {"page_url": "https://canvas.instructure.com/api/v1/courses"},
                {"access_token": "TOK", "canvas_domain": "mycollege.instructure.com"},
            )
        assert session.request.call_count == 0

    def test_offsite_next_link_is_not_followed(self):
        """Link headers come off the wire too."""
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "1"}],
                    headers={"Link": '<https://attacker.example/p2>; rel="next"'},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError):
            adapter.execute("canvas.list_courses", {}, _credentials())

    @pytest.mark.parametrize(
        "page_url",
        [
            "https://canvas.instructure.com/api/v1/courses/2/files?page=2",
            "https://canvas.instructure.com/api/v1/conversations?page=2",
            "https://canvas.instructure.com/api/v1/courses/1/files/../../2/files",
            "/courses/2/files?page=2",
        ],
    )
    def test_page_url_on_another_route_is_rejected(self, page_url):
        """A cursor must not reach a course or endpoint the grant did not name."""
        session = fake_session([FakeResponse(200, json_body=[])])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.list_course_files",
                {"course_id": "1", "page_url": page_url},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_page_url_on_the_same_route_is_followed(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "f"}])])
        url = "https://canvas.instructure.com/api/v1/courses/1/files?page=2"
        result = _adapter_with(session).execute(
            "canvas.list_course_files",
            {"course_id": "1", "page_url": url},
            _credentials(),
        )
        assert session.request.call_args.args == ("GET", url)
        assert result["files"] == [{"id": "f"}]

    def test_new_quizzes_page_url_keeps_quiz_api_route(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        url = "https://canvas.instructure.com/api/quiz/v1/courses/1/quizzes?page=2"
        _adapter_with(session).execute(
            "canvas.list_new_quizzes",
            {"course_id": "1", "page_url": url},
            _credentials(),
        )
        assert session.request.call_args.args == ("GET", url)
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "canvas.list_new_quizzes",
                {
                    "course_id": "1",
                    "page_url": "https://canvas.instructure.com/api/v1/courses/1/quizzes",
                },
                _credentials(),
            )

    def test_page_revisions_resume_with_their_own_cursor(self):
        session = fake_session([FakeResponse(200, json_body=[{"revision_id": 1}])])
        url = f"{BASE}/courses/10/pages/syllabus/revisions?page=2"
        result = _adapter_with(session).execute(
            "canvas.list_page_revisions",
            {"course_id": "10", "page_url": "syllabus", "revisions_page_url": url},
            _credentials(),
        )
        assert session.request.call_args.args == ("GET", url)
        assert result["revisions"] == [{"revision_id": 1}]

    def test_course_id_cannot_traverse(self):
        session = fake_session([_ok({})])
        _adapter_with(session).execute(
            "canvas.get_course", {"course_id": "../conversations"}, _credentials()
        )
        assert session.request.call_args.args[1] == (
            "https://canvas.instructure.com/api/v1/courses/..%2Fconversations"
        )

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "42", "name": "Bio 200"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.get_course", {"course_id": "42"}, _credentials()
        )
        assert result["course"]["name"] == "Bio 200"
        assert session.request.call_args.args[1].endswith("/courses/42")

    def test_get_requires_course_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("canvas.get_course", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestAssignments:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "a1", "name": "HW1"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.list_assignments", {"course_id": "10"}, _credentials()
        )
        assert result["assignments"][0]["id"] == "a1"
        assert session.request.call_args.args[1].endswith("/courses/10/assignments")

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "a1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.get_assignment",
            {"course_id": "10", "assignment_id": "a1"},
            _credentials(),
        )
        assert result["assignment"]["id"] == "a1"

    def test_get_requires_both_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "canvas.get_assignment", {"course_id": "10"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestSubmissions:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "s1", "user_id": "u1"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.list_submissions",
            {"course_id": "10", "assignment_id": "a1"},
            _credentials(),
        )
        assert result["submissions"][0]["id"] == "s1"
        assert session.request.call_args.args[1].endswith(
            "/courses/10/assignments/a1/submissions"
        )

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "s1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.get_submission",
            {"course_id": "10", "assignment_id": "a1", "user_id": "self"},
            _credentials(),
        )
        assert result["submission"]["id"] == "s1"
        assert session.request.call_args.args[1].endswith(
            "/courses/10/assignments/a1/submissions/self"
        )


class TestStudents:
    def test_list_filters_to_students(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "u1", "name": "Alice"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.list_students", {"course_id": "10"}, _credentials()
        )
        assert result["students"][0]["name"] == "Alice"
        params = session.request.call_args.kwargs["params"]
        assert params["enrollment_type[]"] == "student"


class TestAnnouncements:
    def test_list_uses_context_code(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "an1"}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "canvas.list_announcements",
            {"course_id": "10", "start_date": "2026-01-01"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/announcements")
        params = call.kwargs["params"]
        assert params["context_codes[]"] == "course_10"
        assert params["start_date"] == "2026-01-01"


class TestModules:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "m1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.list_modules", {"course_id": "10"}, _credentials()
        )
        assert result["modules"][0]["id"] == "m1"


class TestGrades:
    def test_list_includes_current_grade(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "e1", "current_grade": "A"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.list_grades", {"course_id": "10"}, _credentials()
        )
        assert result["enrollments"][0]["current_grade"] == "A"
        params = session.request.call_args.kwargs["params"]
        assert params["type[]"] == "StudentEnrollment"
        assert params["include[]"] == "current_grade"


class TestQuizzes:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "q1", "title": "Pop Quiz"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.list_quizzes", {"course_id": "10"}, _credentials()
        )
        assert result["quizzes"][0]["id"] == "q1"
        assert session.request.call_args.args[1].endswith("/courses/10/quizzes")

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "q1", "title": "Pop Quiz"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "canvas.get_quiz",
            {"course_id": "10", "quiz_id": "q1"},
            _credentials(),
        )
        assert result["quiz"]["title"] == "Pop Quiz"
        assert session.request.call_args.args[1].endswith("/courses/10/quizzes/q1")

    def test_get_requires_both_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("canvas.get_quiz", {"course_id": "10"}, _credentials())
        assert exc.value.code == BAD_REQUEST


def test_capabilities_module_loads():
    """Smoke-check capability declarations are well-formed."""
    import json
    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("canvas.") for i in ids)
    json.dumps(CAPABILITIES)


def test_write_option_has_its_own_scope_key():
    """The platform merges scope options that share a scope string."""
    from capabilities import _DEFAULT_SCOPE_OPTIONS

    read_option, write_option = _DEFAULT_SCOPE_OPTIONS
    assert read_option["scope"] != write_option["scope"]
    assert read_option["default"] is True
    assert write_option["default"] is False


def test_every_capability_has_a_handler_and_scope_option():
    from capabilities import CAPABILITIES, _DEFAULT_SCOPE_OPTIONS

    read_option, write_option = _DEFAULT_SCOPE_OPTIONS
    adapter = _adapter_with(fake_session([]))
    for c in CAPABILITIES:
        cap_id = c["capability_id"]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap_id, {}, {})
        assert "unknown capability" not in exc.value.message
        if c["effect"] != "read":
            assert cap_id in write_option["capabilities"]
            assert c["required_scopes"] == [write_option["scope"]]
        else:
            assert cap_id in read_option["capabilities"]
            assert c["required_scopes"] == [read_option["scope"]]
    listed = read_option["capabilities"] + write_option["capabilities"]
    assert sorted(listed) == sorted(c["capability_id"] for c in CAPABILITIES)
    assert write_option["default"] is False


def test_new_parameter_descriptions_are_short_ui_copy():
    from capabilities import CAPABILITIES

    for c in CAPABILITIES:
        for name, prop in c["parameter_schema"]["properties"].items():
            desc = prop.get("description", "")
            assert desc, f"{c['capability_id']}.{name} has no description"
            assert len(desc) <= 100, f"{c['capability_id']}.{name}"
            assert "\u2014" not in desc and "\u2013" not in desc


class TestPerPageClamp:
    def test_clamps_above_max(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("canvas.list_courses", {"per_page": 9999}, _credentials())
        assert session.request.call_args.kwargs["params"]["per_page"] == 100

    def test_clamps_below_min(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("canvas.list_courses", {"per_page": 0}, _credentials())
        assert session.request.call_args.kwargs["params"]["per_page"] == 1

    def test_rejects_non_integer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("canvas.list_courses", {"per_page": "lots"}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestPaginationCap:
    def test_returns_next_page_url_when_capped(self):
        # 10 pages, each with a next link → adapter stops at MAX_PAGES and surfaces the next URL.
        responses = []
        for i in range(10):
            next_url = f"https://canvas.instructure.com/api/v1/courses?page={i + 2}"
            responses.append(
                FakeResponse(
                    200,
                    json_body=[{"id": f"c{i}"}],
                    headers={"Link": f'<{next_url}>; rel="next"'},
                )
            )
        session = fake_session(responses)
        adapter = _adapter_with(session)
        result = adapter.execute("canvas.list_courses", {}, _credentials())
        assert len(result["courses"]) == 10
        assert result["next_page_url"] == (
            "https://canvas.instructure.com/api/v1/courses?page=11"
        )


def _ok(body, headers=None):
    return FakeResponse(200, json_body=body, headers=headers or {})


def _run(capability, params, body):
    session = fake_session([_ok(body)])
    result = _adapter_with(session).execute(capability, params, _credentials())
    return result, session.request.call_args


BASE = "https://canvas.instructure.com/api/v1"


class TestPathSegments:
    def test_ids_are_escaped(self):
        _, call = _run(
            "canvas.get_section", {"course_id": "1/../2", "section_id": "s"}, {}
        )
        assert call.args[1] == f"{BASE}/courses/1%2F..%2F2/sections/s"

    def test_sis_ids_keep_colon(self):
        _, call = _run(
            "canvas.get_course_user",
            {"course_id": "1", "user_id": "sis_user_id:ab"},
            {},
        )
        assert call.args[1] == f"{BASE}/courses/1/users/sis_user_id:ab"

    def test_dot_segment_rejected(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.get_group", {"group_id": ".."}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestUsers:
    def test_get_self(self):
        result, call = _run("canvas.get_self", {}, {"id": "7", "name": "Ada"})
        assert call.args == ("GET", f"{BASE}/users/self")
        assert result == {"user": {"id": "7", "name": "Ada"}}

    def test_get_user_profile(self):
        result, call = _run("canvas.get_user_profile", {"user_id": "self"}, {"id": "7"})
        assert call.args[1] == f"{BASE}/users/self/profile"
        assert result["profile"]["id"] == "7"

    def test_list_course_users_filters(self):
        result, call = _run(
            "canvas.list_course_users",
            {
                "course_id": "10",
                "search_term": "ada",
                "enrollment_type": ["teacher", "ta"],
                "include": ["email"],
            },
            [{"id": "7"}],
        )
        assert call.args == ("GET", f"{BASE}/courses/10/users")
        params = call.kwargs["params"]
        assert params["search_term"] == "ada"
        assert params["enrollment_type[]"] == ["teacher", "ta"]
        assert params["include[]"] == ["email"]
        assert result == {"users": [{"id": "7"}], "next_page_url": None}

    def test_get_course_user(self):
        result, call = _run(
            "canvas.get_course_user", {"course_id": "10", "user_id": "7"}, {"id": "7"}
        )
        assert call.args[1] == f"{BASE}/courses/10/users/7"
        assert result["user"]["id"] == "7"


class TestCourseManagement:
    def test_update_course(self):
        result, call = _run(
            "canvas.update_course",
            {
                "course_id": "10",
                "name": "Bio 201",
                "event": "offer",
                "is_public": False,
            },
            {"id": "10", "name": "Bio 201"},
        )
        assert call.args == ("PUT", f"{BASE}/courses/10")
        assert call.kwargs["json"] == {
            "course": {"name": "Bio 201", "event": "offer", "is_public": False}
        }
        assert result["course"]["name"] == "Bio 201"

    def test_update_course_requires_a_field(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.update_course", {"course_id": "10"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_get_course_settings(self):
        result, call = _run(
            "canvas.get_course_settings",
            {"course_id": "10"},
            {"hide_final_grades": True},
        )
        assert call.args[1] == f"{BASE}/courses/10/settings"
        assert result["settings"]["hide_final_grades"] is True


class TestSections:
    def test_list(self):
        result, call = _run(
            "canvas.list_sections",
            {"course_id": "10", "include": ["total_students"]},
            [{"id": "s1"}],
        )
        assert call.args[1] == f"{BASE}/courses/10/sections"
        assert call.kwargs["params"]["include[]"] == ["total_students"]
        assert result["sections"] == [{"id": "s1"}]

    def test_get(self):
        result, call = _run(
            "canvas.get_section", {"course_id": "10", "section_id": "s1"}, {"id": "s1"}
        )
        assert call.args[1] == f"{BASE}/courses/10/sections/s1"
        assert result["section"]["id"] == "s1"

    def test_create(self):
        result, call = _run(
            "canvas.create_section", {"course_id": "10", "name": "Lab A"}, {"id": "s2"}
        )
        assert call.args == ("POST", f"{BASE}/courses/10/sections")
        assert call.kwargs["json"] == {"course_section": {"name": "Lab A"}}
        assert result["section"]["id"] == "s2"


class TestEnrollments:
    def test_list(self):
        result, call = _run(
            "canvas.list_enrollments",
            {"course_id": "10", "type": ["TeacherEnrollment"], "state": ["active"]},
            [{"id": "e1"}],
        )
        assert call.args[1] == f"{BASE}/courses/10/enrollments"
        params = call.kwargs["params"]
        assert params["type[]"] == ["TeacherEnrollment"]
        assert params["state[]"] == ["active"]
        assert result["enrollments"] == [{"id": "e1"}]

    def test_enroll_user(self):
        result, call = _run(
            "canvas.enroll_user",
            {
                "course_id": "10",
                "user_id": "7",
                "type": "StudentEnrollment",
                "notify": True,
            },
            {"id": "e2"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/enrollments")
        assert call.kwargs["json"] == {
            "enrollment": {"user_id": "7", "type": "StudentEnrollment", "notify": True}
        }
        assert result["enrollment"]["id"] == "e2"

    def test_enroll_user_requires_type(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "canvas.enroll_user",
                {"course_id": "10", "user_id": "7"},
                _credentials(),
            )

    def test_remove_defaults_to_conclude(self):
        result, call = _run(
            "canvas.remove_enrollment",
            {"course_id": "10", "enrollment_id": "e1"},
            {"id": "e1"},
        )
        assert call.args == ("DELETE", f"{BASE}/courses/10/enrollments/e1")
        assert call.kwargs["params"] == {"task": "conclude"}
        assert result["enrollment"]["id"] == "e1"


class TestAccounts:
    def test_list(self):
        result, call = _run("canvas.list_accounts", {}, [{"id": "1"}])
        assert call.args[1] == f"{BASE}/accounts"
        assert result["accounts"] == [{"id": "1"}]

    def test_get(self):
        result, call = _run("canvas.get_account", {"account_id": "1"}, {"id": "1"})
        assert call.args[1] == f"{BASE}/accounts/1"
        assert result["account"]["id"] == "1"


class TestGroups:
    def test_list_mine(self):
        result, call = _run(
            "canvas.list_my_groups", {"context_type": "Course"}, [{"id": "g1"}]
        )
        assert call.args[1] == f"{BASE}/users/self/groups"
        assert call.kwargs["params"]["context_type"] == "Course"
        assert result["groups"] == [{"id": "g1"}]

    def test_list_course_groups(self):
        _, call = _run("canvas.list_course_groups", {"course_id": "10"}, [])
        assert call.args[1] == f"{BASE}/courses/10/groups"

    def test_get(self):
        result, call = _run("canvas.get_group", {"group_id": "g1"}, {"id": "g1"})
        assert call.args[1] == f"{BASE}/groups/g1"
        assert result["group"]["id"] == "g1"

    def test_list_users(self):
        result, call = _run(
            "canvas.list_group_users", {"group_id": "g1"}, [{"id": "7"}]
        )
        assert call.args[1] == f"{BASE}/groups/g1/users"
        assert result["users"] == [{"id": "7"}]


class TestAssignmentWrites:
    def test_create(self):
        result, call = _run(
            "canvas.create_assignment",
            {
                "course_id": "10",
                "name": "Essay 1",
                "points_possible": 20,
                "submission_types": ["online_text_entry"],
                "published": False,
            },
            {"id": "a9"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/assignments")
        assert call.kwargs["json"] == {
            "assignment": {
                "name": "Essay 1",
                "points_possible": 20,
                "submission_types": ["online_text_entry"],
                "published": False,
            }
        }
        assert result["assignment"]["id"] == "a9"

    def test_create_requires_name(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "canvas.create_assignment", {"course_id": "10"}, _credentials()
            )

    def test_update(self):
        _, call = _run(
            "canvas.update_assignment",
            {
                "course_id": "10",
                "assignment_id": "a9",
                "due_at": "2026-11-01T23:59:00Z",
            },
            {"id": "a9"},
        )
        assert call.args == ("PUT", f"{BASE}/courses/10/assignments/a9")
        assert call.kwargs["json"] == {"assignment": {"due_at": "2026-11-01T23:59:00Z"}}

    def test_delete(self):
        result, call = _run(
            "canvas.delete_assignment",
            {"course_id": "10", "assignment_id": "a9"},
            {"id": "a9"},
        )
        assert call.args == ("DELETE", f"{BASE}/courses/10/assignments/a9")
        assert result["assignment"]["id"] == "a9"

    def test_list_groups_with_assignments(self):
        result, call = _run(
            "canvas.list_assignment_groups",
            {"course_id": "10", "include_assignments": True},
            [{"id": "g1", "group_weight": 40}],
        )
        assert call.args[1] == f"{BASE}/courses/10/assignment_groups"
        assert call.kwargs["params"]["include[]"] == "assignments"
        assert result["assignment_groups"][0]["group_weight"] == 40


class TestSubmissionWrites:
    def test_grade_with_comment(self):
        result, call = _run(
            "canvas.grade_submission",
            {
                "course_id": "10",
                "assignment_id": "a1",
                "user_id": "7",
                "posted_grade": "18",
                "text_comment": "Nice work",
            },
            {"id": "s1", "score": 18},
        )
        assert call.args == ("PUT", f"{BASE}/courses/10/assignments/a1/submissions/7")
        assert call.kwargs["json"] == {
            "submission": {"posted_grade": "18"},
            "comment": {"text_comment": "Nice work"},
        }
        assert result["submission"]["score"] == 18

    def test_grade_needs_something_to_do(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.grade_submission",
                {"course_id": "10", "assignment_id": "a1", "user_id": "7"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_submit_text(self):
        _, call = _run(
            "canvas.submit_assignment",
            {
                "course_id": "10",
                "assignment_id": "a1",
                "submission_type": "online_text_entry",
                "body": "<p>Answer</p>",
            },
            {"id": "s2"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/assignments/a1/submissions")
        assert call.kwargs["json"] == {
            "submission": {
                "submission_type": "online_text_entry",
                "body": "<p>Answer</p>",
            }
        }

    def test_submit_url_requires_url(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "canvas.submit_assignment",
                {
                    "course_id": "10",
                    "assignment_id": "a1",
                    "submission_type": "online_url",
                },
                _credentials(),
            )
        assert "url" in exc.value.message

    def test_submit_rejects_upload_type(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "canvas.submit_assignment",
                {
                    "course_id": "10",
                    "assignment_id": "a1",
                    "submission_type": "online_upload",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_defaults_to_self(self):
        result, call = _run(
            "canvas.list_missing_submissions",
            {"course_ids": ["10", "11"]},
            [{"id": "a1"}],
        )
        assert call.args[1] == f"{BASE}/users/self/missing_submissions"
        assert call.kwargs["params"]["course_ids[]"] == ["10", "11"]
        assert result["submissions"] == [{"id": "a1"}]


class TestQuizWrites:
    def test_create(self):
        _, call = _run(
            "canvas.create_quiz",
            {
                "course_id": "10",
                "title": "Quiz 2",
                "quiz_type": "assignment",
                "time_limit": 30,
            },
            {"id": "q2"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/quizzes")
        assert call.kwargs["json"] == {
            "quiz": {"title": "Quiz 2", "quiz_type": "assignment", "time_limit": 30}
        }

    def test_update(self):
        _, call = _run(
            "canvas.update_quiz",
            {"course_id": "10", "quiz_id": "q2", "published": True},
            {},
        )
        assert call.args == ("PUT", f"{BASE}/courses/10/quizzes/q2")
        assert call.kwargs["json"] == {"quiz": {"published": True}}

    def test_delete(self):
        _, call = _run("canvas.delete_quiz", {"course_id": "10", "quiz_id": "q2"}, {})
        assert call.args == ("DELETE", f"{BASE}/courses/10/quizzes/q2")

    def test_list_submissions_unwraps_pages(self):
        page1 = _ok(
            {"quiz_submissions": [{"id": "qs1"}]},
            {"Link": f'<{BASE}/courses/10/quizzes/q1/submissions?page=2>; rel="next"'},
        )
        page2 = _ok({"quiz_submissions": [{"id": "qs2"}]})
        session = fake_session([page1, page2])
        result = _adapter_with(session).execute(
            "canvas.list_quiz_submissions",
            {"course_id": "10", "quiz_id": "q1"},
            _credentials(),
        )
        assert result["quiz_submissions"] == [{"id": "qs1"}, {"id": "qs2"}]
        assert session.request.call_args_list[0].args[1] == (
            f"{BASE}/courses/10/quizzes/q1/submissions"
        )


class TestRubricsAndGradingPeriods:
    def test_list_rubrics(self):
        result, call = _run("canvas.list_rubrics", {"course_id": "10"}, [{"id": "r1"}])
        assert call.args[1] == f"{BASE}/courses/10/rubrics"
        assert result["rubrics"] == [{"id": "r1"}]

    def test_get_rubric_with_assessments(self):
        result, call = _run(
            "canvas.get_rubric",
            {"course_id": "10", "rubric_id": "r1", "include": "assessments"},
            {"id": "r1"},
        )
        assert call.args[1] == f"{BASE}/courses/10/rubrics/r1"
        assert call.kwargs["params"] == {"include": "assessments"}
        assert result["rubric"]["id"] == "r1"

    def test_list_grading_periods_unwraps(self):
        result, call = _run(
            "canvas.list_grading_periods",
            {"course_id": "10"},
            {"grading_periods": [{"id": "gp1"}], "meta": {}},
        )
        assert call.args[1] == f"{BASE}/courses/10/grading_periods"
        assert result["grading_periods"] == [{"id": "gp1"}]


TOPIC = {"course_id": "10", "topic_id": "t1"}


class TestDiscussions:
    def test_list(self):
        result, call = _run(
            "canvas.list_discussion_topics",
            {"course_id": "10", "scope": "pinned", "only_announcements": False},
            [{"id": "t1"}],
        )
        assert call.args[1] == f"{BASE}/courses/10/discussion_topics"
        assert call.kwargs["params"]["scope"] == "pinned"
        assert call.kwargs["params"]["only_announcements"] is False
        assert result["discussion_topics"] == [{"id": "t1"}]

    def test_get(self):
        result, call = _run("canvas.get_discussion_topic", TOPIC, {"id": "t1"})
        assert call.args[1] == f"{BASE}/courses/10/discussion_topics/t1"
        assert result["discussion_topic"]["id"] == "t1"

    def test_view(self):
        result, call = _run("canvas.get_discussion_view", TOPIC, {"view": []})
        assert call.args[1] == f"{BASE}/courses/10/discussion_topics/t1/view"
        assert result["view"] == {"view": []}

    def test_create(self):
        _, call = _run(
            "canvas.create_discussion_topic",
            {"course_id": "10", "title": "Week 1", "discussion_type": "threaded"},
            {"id": "t2"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/discussion_topics")
        assert call.kwargs["json"] == {"title": "Week 1", "discussion_type": "threaded"}

    def test_create_announcement_sets_flag(self):
        result, call = _run(
            "canvas.create_announcement",
            {"course_id": "10", "title": "No class", "message": "<p>Snow day</p>"},
            {"id": "t3"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/discussion_topics")
        assert call.kwargs["json"] == {
            "title": "No class",
            "message": "<p>Snow day</p>",
            "is_announcement": True,
        }
        assert result["announcement"]["id"] == "t3"

    def test_announcement_requires_message(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "canvas.create_announcement",
                {"course_id": "10", "title": "x"},
                _credentials(),
            )

    def test_update(self):
        _, call = _run("canvas.update_discussion_topic", {**TOPIC, "pinned": True}, {})
        assert call.args == ("PUT", f"{BASE}/courses/10/discussion_topics/t1")
        assert call.kwargs["json"] == {"pinned": True}

    def test_delete(self):
        _, call = _run("canvas.delete_discussion_topic", TOPIC, {})
        assert call.args == ("DELETE", f"{BASE}/courses/10/discussion_topics/t1")

    def test_list_entries(self):
        result, call = _run("canvas.list_discussion_entries", TOPIC, [{"id": "e1"}])
        assert call.args[1] == f"{BASE}/courses/10/discussion_topics/t1/entries"
        assert result["entries"] == [{"id": "e1"}]

    def test_list_replies(self):
        result, call = _run(
            "canvas.list_discussion_replies",
            {**TOPIC, "entry_id": "e1"},
            [{"id": "r1"}],
        )
        assert (
            call.args[1] == f"{BASE}/courses/10/discussion_topics/t1/entries/e1/replies"
        )
        assert result["replies"] == [{"id": "r1"}]

    def test_post_entry(self):
        result, call = _run(
            "canvas.post_discussion_entry", {**TOPIC, "message": "hi"}, {"id": "e2"}
        )
        assert call.args == ("POST", f"{BASE}/courses/10/discussion_topics/t1/entries")
        assert call.kwargs["json"] == {"message": "hi"}
        assert result["entry"]["id"] == "e2"

    def test_reply(self):
        result, call = _run(
            "canvas.reply_to_discussion_entry",
            {**TOPIC, "entry_id": "e1", "message": "agreed"},
            {"id": "r2"},
        )
        assert call.args == (
            "POST",
            f"{BASE}/courses/10/discussion_topics/t1/entries/e1/replies",
        )
        assert call.kwargs["json"] == {"message": "agreed"}
        assert result["reply"]["id"] == "r2"


class TestPages:
    def test_list(self):
        result, call = _run(
            "canvas.list_pages",
            {"course_id": "10", "sort": "title", "order": "asc"},
            [{"url": "intro"}],
        )
        assert call.args[1] == f"{BASE}/courses/10/pages"
        assert call.kwargs["params"]["sort"] == "title"
        assert result["pages"] == [{"url": "intro"}]

    def test_get(self):
        result, call = _run(
            "canvas.get_page",
            {"course_id": "10", "page_url": "intro"},
            {"url": "intro"},
        )
        assert call.args[1] == f"{BASE}/courses/10/pages/intro"
        assert result["page"]["url"] == "intro"

    def test_get_by_page_id_keeps_colon(self):
        _, call = _run(
            "canvas.get_page", {"course_id": "10", "page_url": "page_id:5"}, {}
        )
        assert call.args[1] == f"{BASE}/courses/10/pages/page_id:5"

    def test_create(self):
        _, call = _run(
            "canvas.create_page",
            {
                "course_id": "10",
                "title": "Intro",
                "body": "<p>x</p>",
                "published": True,
            },
            {"url": "intro"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/pages")
        assert call.kwargs["json"] == {
            "wiki_page": {"title": "Intro", "body": "<p>x</p>", "published": True}
        }

    def test_update(self):
        _, call = _run(
            "canvas.update_page",
            {"course_id": "10", "page_url": "intro", "front_page": True},
            {},
        )
        assert call.args == ("PUT", f"{BASE}/courses/10/pages/intro")
        assert call.kwargs["json"] == {"wiki_page": {"front_page": True}}

    def test_delete(self):
        _, call = _run(
            "canvas.delete_page", {"course_id": "10", "page_url": "intro"}, {}
        )
        assert call.args == ("DELETE", f"{BASE}/courses/10/pages/intro")


MODULE = {"course_id": "10", "module_id": "m1"}


class TestModuleItems:
    def test_get(self):
        result, call = _run(
            "canvas.get_module", {**MODULE, "include": ["items"]}, {"id": "m1"}
        )
        assert call.args[1] == f"{BASE}/courses/10/modules/m1"
        assert call.kwargs["params"] == {"include[]": ["items"]}
        assert result["module"]["id"] == "m1"

    def test_list_items(self):
        result, call = _run("canvas.list_module_items", MODULE, [{"id": "i1"}])
        assert call.args[1] == f"{BASE}/courses/10/modules/m1/items"
        assert result["items"] == [{"id": "i1"}]

    def test_create_drops_published(self):
        _, call = _run(
            "canvas.create_module",
            {"course_id": "10", "name": "Week 1", "published": True},
            {"id": "m2"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/modules")
        assert call.kwargs["json"] == {"module": {"name": "Week 1"}}

    def test_update_publishes(self):
        _, call = _run("canvas.update_module", {**MODULE, "published": True}, {})
        assert call.args == ("PUT", f"{BASE}/courses/10/modules/m1")
        assert call.kwargs["json"] == {"module": {"published": True}}

    def test_delete(self):
        _, call = _run("canvas.delete_module", MODULE, {})
        assert call.args == ("DELETE", f"{BASE}/courses/10/modules/m1")

    def test_create_item(self):
        result, call = _run(
            "canvas.create_module_item",
            {**MODULE, "type": "Assignment", "content_id": "a1", "indent": 1},
            {"id": "i2"},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/modules/m1/items")
        assert call.kwargs["json"] == {
            "module_item": {"type": "Assignment", "content_id": "a1", "indent": 1}
        }
        assert result["item"]["id"] == "i2"


class TestFiles:
    def test_list(self):
        result, call = _run(
            "canvas.list_course_files",
            {"course_id": "10", "content_types": ["application/pdf"]},
            [{"id": "f1"}],
        )
        assert call.args[1] == f"{BASE}/courses/10/files"
        assert call.kwargs["params"]["content_types[]"] == ["application/pdf"]
        assert result["files"] == [{"id": "f1"}]

    def test_get(self):
        result, call = _run(
            "canvas.get_file", {"course_id": "10", "file_id": "f1"}, {"id": "f1"}
        )
        assert call.args[1] == f"{BASE}/courses/10/files/f1"
        assert result["file"]["id"] == "f1"

    def test_list_folders(self):
        _, call = _run("canvas.list_course_folders", {"course_id": "10"}, [])
        assert call.args[1] == f"{BASE}/courses/10/folders"

    def test_delete_checks_course_first(self):
        session = fake_session([_ok({"id": "f1"}), _ok({"id": "f1", "deleted": True})])
        result = _adapter_with(session).execute(
            "canvas.delete_file", {"course_id": "10", "file_id": "f1"}, _credentials()
        )
        first, second = session.request.call_args_list
        assert first.args == ("GET", f"{BASE}/courses/10/files/f1")
        assert second.args == ("DELETE", f"{BASE}/files/f1")
        assert result["file"]["deleted"] is True

    def test_delete_refuses_file_outside_course(self):
        session = fake_session([FakeResponse(404, json_body={"errors": []})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.delete_file",
                {"course_id": "10", "file_id": "f9"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1


class TestCalendar:
    def test_list(self):
        result, call = _run(
            "canvas.list_calendar_events",
            {
                "type": "assignment",
                "start_date": "2026-11-01",
                "context_codes": ["course_10"],
            },
            [{"id": "ev1"}],
        )
        assert call.args == ("GET", f"{BASE}/calendar_events")
        params = call.kwargs["params"]
        assert params["type"] == "assignment"
        assert params["context_codes[]"] == ["course_10"]
        assert result["events"] == [{"id": "ev1"}]

    def test_get(self):
        result, call = _run(
            "canvas.get_calendar_event", {"event_id": "ev1"}, {"id": "ev1"}
        )
        assert call.args[1] == f"{BASE}/calendar_events/ev1"
        assert result["event"]["id"] == "ev1"

    def test_create(self):
        _, call = _run(
            "canvas.create_calendar_event",
            {
                "context_code": "course_10",
                "title": "Review",
                "start_at": "2026-11-02T15:00:00Z",
            },
            {"id": "ev2"},
        )
        assert call.args == ("POST", f"{BASE}/calendar_events")
        assert call.kwargs["json"] == {
            "calendar_event": {
                "context_code": "course_10",
                "title": "Review",
                "start_at": "2026-11-02T15:00:00Z",
            }
        }

    def test_create_requires_context(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "canvas.create_calendar_event", {"title": "x"}, _credentials()
            )

    def test_update(self):
        _, call = _run(
            "canvas.update_calendar_event",
            {"event_id": "ev1", "location_name": "Room 4"},
            {},
        )
        assert call.args == ("PUT", f"{BASE}/calendar_events/ev1")
        assert call.kwargs["json"] == {"calendar_event": {"location_name": "Room 4"}}

    def test_delete_with_reason(self):
        _, call = _run(
            "canvas.delete_calendar_event",
            {"event_id": "ev1", "cancel_reason": "sick"},
            {},
        )
        assert call.args == ("DELETE", f"{BASE}/calendar_events/ev1")
        assert call.kwargs["params"] == {"cancel_reason": "sick"}


class TestConversations:
    def test_list(self):
        result, call = _run(
            "canvas.list_conversations",
            {"scope": "unread", "filter": ["course_10"]},
            [{"id": "c1"}],
        )
        assert call.args[1] == f"{BASE}/conversations"
        assert call.kwargs["params"]["scope"] == "unread"
        assert call.kwargs["params"]["filter[]"] == ["course_10"]
        assert result["conversations"] == [{"id": "c1"}]

    def test_get(self):
        result, call = _run(
            "canvas.get_conversation", {"conversation_id": "c1"}, {"id": "c1"}
        )
        assert call.args[1] == f"{BASE}/conversations/c1"
        assert result["conversation"]["id"] == "c1"

    def test_create(self):
        result, call = _run(
            "canvas.create_conversation",
            {"recipients": ["7", "course_10"], "subject": "Hi", "body": "Hello"},
            [{"id": "c2"}],
        )
        assert call.args == ("POST", f"{BASE}/conversations")
        assert call.kwargs["json"] == {
            "subject": "Hi",
            "body": "Hello",
            "recipients": ["7", "course_10"],
        }
        assert result == {"conversations": [{"id": "c2"}]}

    def test_create_rejects_non_list_recipients(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.create_conversation",
                {"recipients": "7", "body": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_add_message(self):
        _, call = _run(
            "canvas.add_conversation_message",
            {"conversation_id": "c1", "body": "Thanks"},
            {},
        )
        assert call.args == ("POST", f"{BASE}/conversations/c1/add_message")
        assert call.kwargs["json"] == {"body": "Thanks"}

    def test_update(self):
        _, call = _run(
            "canvas.update_conversation",
            {"conversation_id": "c1", "workflow_state": "archived"},
            {},
        )
        assert call.args == ("PUT", f"{BASE}/conversations/c1")
        assert call.kwargs["json"] == {"conversation": {"workflow_state": "archived"}}

    def test_delete(self):
        _, call = _run("canvas.delete_conversation", {"conversation_id": "c1"}, {})
        assert call.args == ("DELETE", f"{BASE}/conversations/c1")


class TestPlanner:
    def test_planner_items(self):
        result, call = _run(
            "canvas.list_planner_items",
            {"start_date": "2026-11-01T00:00:00Z", "filter": "incomplete_items"},
            [{"plannable_id": "a1"}],
        )
        assert call.args[1] == f"{BASE}/planner/items"
        assert call.kwargs["params"]["filter"] == "incomplete_items"
        assert result["items"] == [{"plannable_id": "a1"}]

    def test_todo(self):
        result, call = _run("canvas.list_todo_items", {}, [{"type": "submitting"}])
        assert call.args[1] == f"{BASE}/users/self/todo"
        assert result["todo"] == [{"type": "submitting"}]

    def test_upcoming(self):
        result, call = _run("canvas.list_upcoming_events", {}, [{"id": "ev1"}])
        assert call.args[1] == f"{BASE}/users/self/upcoming_events"
        assert result == {"events": [{"id": "ev1"}]}


def _check(case):
    """Run one table case: (capability, params, reply, method, path, sent, result)."""
    capability, params, reply, method, path, sent, expected = case
    result, call = _run(capability, params, reply)
    url = path if path.startswith("http") else f"{BASE}{path}"
    assert call.args == (method, url)
    if "json" in sent:
        assert call.kwargs["json"] == sent["json"]
    for key, value in sent.get("params", {}).items():
        assert call.kwargs["params"][key] == value
    for key, value in expected.items():
        assert result[key] == value


def _run_all(responses, capability, params):
    session = fake_session([_ok(r) for r in responses])
    result = _adapter_with(session).execute(capability, params, _credentials())
    return result, session.request.call_args_list


C10 = {"course_id": "10"}
A1 = {"account_id": "1"}

COURSE_ADMIN_CASES = [
    (
        "canvas.create_course",
        {**A1, "name": "Bio", "course_code": "BIO", "offer": True},
        {"id": "10"},
        "POST",
        "/accounts/1/courses",
        {"json": {"course": {"name": "Bio", "course_code": "BIO"}, "offer": True}},
        {"course": {"id": "10"}},
    ),
    (
        "canvas.delete_course",
        {**C10, "event": "conclude"},
        {"conclude": True},
        "DELETE",
        "/courses/10",
        {"params": {"event": "conclude"}},
        {"result": {"conclude": True}},
    ),
    (
        "canvas.update_course_settings",
        {**C10, "hide_final_grades": True},
        {"hide_final_grades": True},
        "PUT",
        "/courses/10/settings",
        {"json": {"hide_final_grades": True}},
        {"settings": {"hide_final_grades": True}},
    ),
    (
        "canvas.reset_course_content",
        C10,
        {"id": "11"},
        "POST",
        "/courses/10/reset_content",
        {},
        {"course": {"id": "11"}},
    ),
    (
        "canvas.list_course_activity_stream",
        C10,
        [{"id": "s1"}],
        "GET",
        "/courses/10/activity_stream",
        {},
        {"items": [{"id": "s1"}]},
    ),
    (
        "canvas.list_course_todo",
        C10,
        [{"type": "grading"}],
        "GET",
        "/courses/10/todo",
        {},
        {"todo": [{"type": "grading"}]},
    ),
    (
        "canvas.get_course_permissions",
        {**C10, "permissions": ["manage_grades"]},
        {"manage_grades": True},
        "GET",
        "/courses/10/permissions",
        {"params": {"permissions[]": ["manage_grades"]}},
        {"permissions": {"manage_grades": True}},
    ),
    (
        "canvas.list_course_tabs",
        C10,
        [{"id": "home"}],
        "GET",
        "/courses/10/tabs",
        {},
        {"tabs": [{"id": "home"}]},
    ),
    (
        "canvas.update_course_tab",
        {**C10, "tab_id": "files", "hidden": True},
        {"id": "files"},
        "PUT",
        "/courses/10/tabs/files",
        {"json": {"hidden": True}},
        {"tab": {"id": "files"}},
    ),
    (
        "canvas.get_late_policy",
        C10,
        {"late_policy": {"id": "lp1"}},
        "GET",
        "/courses/10/late_policy",
        {},
        {"late_policy": {"id": "lp1"}},
    ),
    (
        "canvas.list_effective_due_dates",
        {**C10, "assignment_ids": ["5"]},
        {"5": {"7": {"due_at": None}}},
        "GET",
        "/courses/10/effective_due_dates",
        {"params": {"assignment_ids[]": ["5"]}},
        {"due_dates": {"5": {"7": {"due_at": None}}}},
    ),
    (
        "canvas.list_course_features",
        C10,
        [{"feature": "f1"}],
        "GET",
        "/courses/10/features",
        {},
        {"features": [{"feature": "f1"}]},
    ),
    (
        "canvas.set_course_feature",
        {**C10, "feature": "new_gradebook", "state": "on"},
        {"state": "on"},
        "PUT",
        "/courses/10/features/flags/new_gradebook",
        {"json": {"state": "on"}},
        {"feature_flag": {"state": "on"}},
    ),
    (
        "canvas.list_user_courses",
        {"user_id": "7", "enrollment_state": "active", "include": ["term"]},
        [{"id": "10"}],
        "GET",
        "/users/7/courses",
        {"params": {"enrollment_state": "active", "include[]": ["term"]}},
        {"courses": [{"id": "10"}]},
    ),
    (
        "canvas.search_course_catalog",
        {"search": "bio", "public_only": True},
        [{"id": "10"}],
        "GET",
        "/search/all_courses",
        {"params": {"search": "bio", "public_only": True}},
        {"courses": [{"id": "10"}]},
    ),
    (
        "canvas.list_user_enrollments",
        {"user_id": "7", "state": ["active"]},
        [{"id": "e1"}],
        "GET",
        "/users/7/enrollments",
        {"params": {"state[]": ["active"]}},
        {"enrollments": [{"id": "e1"}]},
    ),
    (
        "canvas.accept_enrollment",
        {**C10, "enrollment_id": "e1"},
        {"success": True},
        "POST",
        "/courses/10/enrollments/e1/accept",
        {},
        {"result": {"success": True}},
    ),
    (
        "canvas.reject_enrollment",
        {**C10, "enrollment_id": "e1"},
        {"success": True},
        "POST",
        "/courses/10/enrollments/e1/reject",
        {},
        {"result": {"success": True}},
    ),
    (
        "canvas.reactivate_enrollment",
        {**C10, "enrollment_id": "e1"},
        {"id": "e1"},
        "PUT",
        "/courses/10/enrollments/e1/reactivate",
        {},
        {"enrollment": {"id": "e1"}},
    ),
    (
        "canvas.set_last_attended",
        {**C10, "user_id": "7", "date": "2026-10-01T00:00:00Z"},
        {"id": "e1"},
        "PUT",
        "/courses/10/users/7/last_attended",
        {"json": {"date": "2026-10-01T00:00:00Z"}},
        {"result": {"id": "e1"}},
    ),
    (
        "canvas.list_account_users",
        {**A1, "search_term": "jo", "sort": "email"},
        [{"id": "7"}],
        "GET",
        "/accounts/1/users",
        {"params": {"search_term": "jo", "sort": "email"}},
        {"users": [{"id": "7"}]},
    ),
    (
        "canvas.update_user",
        {"user_id": "7", "time_zone": "America/Denver", "pronouns": "she/her"},
        {"id": "7"},
        "PUT",
        "/users/7",
        {"json": {"user": {"time_zone": "America/Denver", "pronouns": "she/her"}}},
        {"user": {"id": "7"}},
    ),
    (
        "canvas.list_page_views",
        {"user_id": "7", "start_time": "2026-10-01T00:00:00Z"},
        [{"url": "/x"}],
        "GET",
        "/users/7/page_views",
        {"params": {"start_time": "2026-10-01T00:00:00Z"}},
        {"page_views": [{"url": "/x"}]},
    ),
    (
        "canvas.list_activity_stream",
        {"only_active_courses": True},
        [{"id": "s1"}],
        "GET",
        "/users/self/activity_stream",
        {"params": {"only_active_courses": True}},
        {"items": [{"id": "s1"}]},
    ),
    (
        "canvas.get_activity_stream_summary",
        {},
        [{"type": "Message", "count": 2}],
        "GET",
        "/users/self/activity_stream/summary",
        {},
        {"summary": [{"type": "Message", "count": 2}]},
    ),
    (
        "canvas.list_recent_history",
        {},
        [{"asset_code": "a"}],
        "GET",
        "/users/self/history",
        {},
        {"history": [{"asset_code": "a"}]},
    ),
    (
        "canvas.list_observees",
        {"user_id": "7", "include": ["avatar_url"]},
        [{"id": "8"}],
        "GET",
        "/users/7/observees",
        {"params": {"include[]": ["avatar_url"]}},
        {"observees": [{"id": "8"}]},
    ),
    (
        "canvas.add_observee",
        {"user_id": "7", "observee_id": "8"},
        {"id": "8"},
        "PUT",
        "/users/7/observees/8",
        {},
        {"observee": {"id": "8"}},
    ),
    (
        "canvas.remove_observee",
        {"user_id": "7", "observee_id": "8"},
        {"id": "8"},
        "DELETE",
        "/users/7/observees/8",
        {},
        {"observee": {"id": "8"}},
    ),
    (
        "canvas.list_communication_channels",
        {"user_id": "self"},
        [{"id": "cc1"}],
        "GET",
        "/users/self/communication_channels",
        {},
        {"channels": [{"id": "cc1"}]},
    ),
    (
        "canvas.create_communication_channel",
        {"user_id": "7", "address": "a@b.edu", "type": "email"},
        {"id": "cc2"},
        "POST",
        "/users/7/communication_channels",
        {"json": {"communication_channel": {"address": "a@b.edu", "type": "email"}}},
        {"channel": {"id": "cc2"}},
    ),
    (
        "canvas.delete_communication_channel",
        {"user_id": "7", "channel_id": "cc2"},
        {"id": "cc2"},
        "DELETE",
        "/users/7/communication_channels/cc2",
        {},
        {"channel": {"id": "cc2"}},
    ),
    (
        "canvas.list_notification_preferences",
        {"user_id": "self", "channel_id": "cc1"},
        {"notification_preferences": [{"notification": "new_announcement"}]},
        "GET",
        "/users/self/communication_channels/cc1/notification_preferences",
        {},
        {"notification_preferences": [{"notification": "new_announcement"}]},
    ),
    (
        "canvas.update_notification_preference",
        {"channel_id": "cc1", "notification": "new_announcement", "frequency": "daily"},
        {"notification_preferences": [{"frequency": "daily"}]},
        "PUT",
        "/users/self/communication_channels/cc1/notification_preferences/new_announcement",
        {"json": {"notification_preferences": {"frequency": "daily"}}},
        {"notification_preferences": [{"frequency": "daily"}]},
    ),
    (
        "canvas.update_account",
        {**A1, "name": "School"},
        {"id": "1"},
        "PUT",
        "/accounts/1",
        {"json": {"account": {"name": "School"}}},
        {"account": {"id": "1"}},
    ),
    (
        "canvas.list_sub_accounts",
        {**A1, "recursive": True},
        [{"id": "2"}],
        "GET",
        "/accounts/1/sub_accounts",
        {"params": {"recursive": True}},
        {"accounts": [{"id": "2"}]},
    ),
    (
        "canvas.create_sub_account",
        {**A1, "name": "Science", "sis_account_id": "SCI"},
        {"id": "3"},
        "POST",
        "/accounts/1/sub_accounts",
        {"json": {"account": {"name": "Science", "sis_account_id": "SCI"}}},
        {"account": {"id": "3"}},
    ),
    (
        "canvas.list_account_courses",
        {**A1, "enrollment_term_id": "t1", "state": ["available"], "published": True},
        [{"id": "10"}],
        "GET",
        "/accounts/1/courses",
        {
            "params": {
                "enrollment_term_id": "t1",
                "state[]": ["available"],
                "published": True,
            }
        },
        {"courses": [{"id": "10"}]},
    ),
    (
        "canvas.list_enrollment_terms",
        {**A1, "workflow_state": ["active", "deleted"]},
        {"enrollment_terms": [{"id": "t1"}]},
        "GET",
        "/accounts/1/terms",
        {"params": {"workflow_state[]": ["active", "deleted"]}},
        {"enrollment_terms": [{"id": "t1"}]},
    ),
    (
        "canvas.create_enrollment_term",
        {**A1, "name": "Fall"},
        {"id": "t2"},
        "POST",
        "/accounts/1/terms",
        {"json": {"enrollment_term": {"name": "Fall"}}},
        {"enrollment_term": {"id": "t2"}},
    ),
    (
        "canvas.update_enrollment_term",
        {**A1, "term_id": "t2", "end_at": "2026-12-20T00:00:00Z"},
        {"id": "t2"},
        "PUT",
        "/accounts/1/terms/t2",
        {"json": {"enrollment_term": {"end_at": "2026-12-20T00:00:00Z"}}},
        {"enrollment_term": {"id": "t2"}},
    ),
    (
        "canvas.delete_enrollment_term",
        {**A1, "term_id": "t2"},
        {"id": "t2"},
        "DELETE",
        "/accounts/1/terms/t2",
        {},
        {"enrollment_term": {"id": "t2"}},
    ),
    (
        "canvas.list_account_admins",
        {**A1, "user_id": ["7"]},
        [{"id": "ad1"}],
        "GET",
        "/accounts/1/admins",
        {"params": {"user_id[]": ["7"]}},
        {"admins": [{"id": "ad1"}]},
    ),
    (
        "canvas.add_account_admin",
        {**A1, "user_id": "7", "role_id": "r1"},
        {"id": "ad1"},
        "POST",
        "/accounts/1/admins",
        {"json": {"user_id": "7", "role_id": "r1"}},
        {"admin": {"id": "ad1"}},
    ),
    (
        "canvas.remove_account_admin",
        {**A1, "user_id": "7", "role_id": "r1"},
        {"id": "ad1"},
        "DELETE",
        "/accounts/1/admins/7",
        {"params": {"role_id": "r1"}},
        {"admin": {"id": "ad1"}},
    ),
    (
        "canvas.list_roles",
        {**A1, "state": ["active"], "show_inherited": True},
        [{"id": "r1"}],
        "GET",
        "/accounts/1/roles",
        {"params": {"state[]": ["active"], "show_inherited": True}},
        {"roles": [{"id": "r1"}]},
    ),
    (
        "canvas.get_role",
        {**A1, "role_id": "r1"},
        {"id": "r1"},
        "GET",
        "/accounts/1/roles/r1",
        {},
        {"role": {"id": "r1"}},
    ),
    (
        "canvas.update_role",
        {**A1, "role_id": "r1", "label": "Grader"},
        {"id": "r1"},
        "PUT",
        "/accounts/1/roles/r1",
        {"json": {"label": "Grader"}},
        {"role": {"id": "r1"}},
    ),
    (
        "canvas.deactivate_role",
        {**A1, "role_id": "r1"},
        {"id": "r1"},
        "DELETE",
        "/accounts/1/roles/r1",
        {},
        {"role": {"id": "r1"}},
    ),
    (
        "canvas.list_account_notifications",
        {**A1, "include_past": True},
        [{"id": "n1"}],
        "GET",
        "/accounts/1/account_notifications",
        {"params": {"include_past": True}},
        {"notifications": [{"id": "n1"}]},
    ),
    (
        "canvas.create_account_notification",
        {
            **A1,
            "subject": "Snow day",
            "message": "Closed",
            "start_at": "2026-12-01T00:00:00Z",
            "end_at": "2026-12-02T00:00:00Z",
            "icon": "warning",
        },
        {"id": "n2"},
        "POST",
        "/accounts/1/account_notifications",
        {
            "json": {
                "account_notification": {
                    "subject": "Snow day",
                    "message": "Closed",
                    "start_at": "2026-12-01T00:00:00Z",
                    "end_at": "2026-12-02T00:00:00Z",
                    "icon": "warning",
                }
            }
        },
        {"notification": {"id": "n2"}},
    ),
    (
        "canvas.update_account_notification",
        {**A1, "notification_id": "n2", "subject": "Two snow days"},
        {"id": "n2"},
        "PUT",
        "/accounts/1/account_notifications/n2",
        {"json": {"account_notification": {"subject": "Two snow days"}}},
        {"notification": {"id": "n2"}},
    ),
    (
        "canvas.close_account_notification",
        {**A1, "notification_id": "n2"},
        {"id": "n2"},
        "DELETE",
        "/accounts/1/account_notifications/n2",
        {},
        {"notification": {"id": "n2"}},
    ),
    (
        "canvas.list_account_reports",
        A1,
        [{"report": "grade_export_csv"}],
        "GET",
        "/accounts/1/reports",
        {},
        {"reports": [{"report": "grade_export_csv"}]},
    ),
    (
        "canvas.start_account_report",
        {
            **A1,
            "report": "grade_export_csv",
            "parameters": {"enrollment_term_id": "t1"},
        },
        {"id": "rr1", "status": "created"},
        "POST",
        "/accounts/1/reports/grade_export_csv",
        {"json": {"parameters": {"enrollment_term_id": "t1"}}},
        {"report": {"id": "rr1", "status": "created"}},
    ),
    (
        "canvas.list_account_report_runs",
        {**A1, "report": "grade_export_csv"},
        [{"id": "rr1"}],
        "GET",
        "/accounts/1/reports/grade_export_csv",
        {},
        {"reports": [{"id": "rr1"}]},
    ),
    (
        "canvas.get_account_report",
        {**A1, "report": "grade_export_csv", "report_id": "rr1"},
        {"id": "rr1", "status": "complete"},
        "GET",
        "/accounts/1/reports/grade_export_csv/rr1",
        {},
        {"report": {"id": "rr1", "status": "complete"}},
    ),
    (
        "canvas.delete_account_report",
        {**A1, "report": "grade_export_csv", "report_id": "rr1"},
        {"id": "rr1"},
        "DELETE",
        "/accounts/1/reports/grade_export_csv/rr1",
        {},
        {"report": {"id": "rr1"}},
    ),
    (
        "canvas.list_account_calendars",
        {"search_term": "ath"},
        {"account_calendars": [{"id": "1"}], "total_results": 1},
        "GET",
        "/account_calendars",
        {"params": {"search_term": "ath"}},
        {"account_calendars": [{"id": "1"}]},
    ),
    (
        "canvas.get_blueprint_template",
        C10,
        {"id": "bt1"},
        "GET",
        "/courses/10/blueprint_templates/default",
        {},
        {"template": {"id": "bt1"}},
    ),
    (
        "canvas.list_blueprint_associations",
        C10,
        [{"id": "20"}],
        "GET",
        "/courses/10/blueprint_templates/default/associated_courses",
        {},
        {"courses": [{"id": "20"}]},
    ),
    (
        "canvas.update_blueprint_associations",
        {**C10, "course_ids_to_add": [20, "21"]},
        {"success": True},
        "PUT",
        "/courses/10/blueprint_templates/default/update_associations",
        {"json": {"course_ids_to_add": ["20", "21"]}},
        {"result": {"success": True}},
    ),
    (
        "canvas.sync_blueprint",
        {**C10, "comment": "Week 3", "send_notification": True},
        {"id": "m1"},
        "POST",
        "/courses/10/blueprint_templates/default/migrations",
        {"json": {"comment": "Week 3", "send_notification": True}},
        {"migration": {"id": "m1"}},
    ),
    (
        "canvas.list_blueprint_migrations",
        C10,
        [{"id": "m1"}],
        "GET",
        "/courses/10/blueprint_templates/default/migrations",
        {},
        {"migrations": [{"id": "m1"}]},
    ),
]


@pytest.mark.parametrize("case", COURSE_ADMIN_CASES, ids=lambda c: c[0])
def test_course_and_admin_capabilities(case):
    _check(case)


class TestCourseAdminEdges:
    def test_delete_course_rejects_unknown_event(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.delete_course", {**C10, "event": "archive"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_update_late_policy_reads_back_after_empty_patch(self):
        session = fake_session(
            [
                FakeResponse(204),
                _ok({"late_policy": {"id": "lp1", "late_submission_deduction": 10}}),
            ]
        )
        result = _adapter_with(session).execute(
            "canvas.update_late_policy",
            {**C10, "late_submission_deduction": 10},
            _credentials(),
        )
        calls = session.request.call_args_list
        assert calls[0].args == ("PATCH", f"{BASE}/courses/10/late_policy")
        assert calls[0].kwargs["json"] == {
            "late_policy": {"late_submission_deduction": 10}
        }
        assert calls[1].args == ("GET", f"{BASE}/courses/10/late_policy")
        assert result == {"late_policy": {"id": "lp1", "late_submission_deduction": 10}}

    def test_update_late_policy_creates_when_missing(self):
        session = fake_session(
            [
                FakeResponse(404, json_body={"errors": [{"message": "not found"}]}),
                _ok({"late_policy": {"id": "lp1"}}),
            ]
        )
        result = _adapter_with(session).execute(
            "canvas.update_late_policy",
            {**C10, "missing_submission_deduction_enabled": True},
            _credentials(),
        )
        calls = session.request.call_args_list
        assert [c.args[0] for c in calls] == ["PATCH", "POST"]
        assert calls[1].args[1] == f"{BASE}/courses/10/late_policy"
        assert result == {"late_policy": {"id": "lp1"}}

    def test_section_writes_check_course_first(self):
        result, calls = _run_all(
            [{"id": "s1"}, {"id": "s1", "name": "B"}],
            "canvas.update_section",
            {**C10, "section_id": "s1", "name": "B"},
        )
        assert calls[0].args == ("GET", f"{BASE}/courses/10/sections/s1")
        assert calls[1].args == ("PUT", f"{BASE}/sections/s1")
        assert calls[1].kwargs["json"] == {"course_section": {"name": "B"}}
        assert result == {"section": {"id": "s1", "name": "B"}}

    @pytest.mark.parametrize(
        "capability,extra,method,suffix,key",
        [
            ("canvas.delete_section", {}, "DELETE", "", "section"),
            (
                "canvas.crosslist_section",
                {"new_course_id": "20"},
                "POST",
                "/crosslist/20",
                "section",
            ),
            ("canvas.uncrosslist_section", {}, "DELETE", "/crosslist", "section"),
            (
                "canvas.list_section_enrollments",
                {"state": ["active"]},
                "GET",
                "/enrollments",
                "enrollments",
            ),
        ],
    )
    def test_section_routes(self, capability, extra, method, suffix, key):
        result, calls = _run_all(
            [{"id": "s1"}, {"id": "x"}],
            capability,
            {**C10, "section_id": "s1", **extra},
        )
        assert calls[0].args == ("GET", f"{BASE}/courses/10/sections/s1")
        assert calls[1].args == (method, f"{BASE}/sections/s1{suffix}")
        assert key in result

    def test_section_outside_course_is_not_touched(self):
        session = fake_session(
            [FakeResponse(404, json_body={"errors": [{"message": "missing"}]})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.delete_section", {**C10, "section_id": "s9"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1

    def test_create_user_splits_user_and_login(self):
        _, call = _run(
            "canvas.create_user",
            {**A1, "name": "Jo", "unique_id": "jo@x.edu", "send_confirmation": True},
            {"id": "7"},
        )
        assert call.args == ("POST", f"{BASE}/accounts/1/users")
        assert call.kwargs["json"] == {
            "user": {"name": "Jo"},
            "pseudonym": {"unique_id": "jo@x.edu", "send_confirmation": True},
        }

    def test_create_role_marks_permissions_explicit(self):
        _, call = _run(
            "canvas.create_role",
            {
                **A1,
                "label": "Grader",
                "base_role_type": "TaEnrollment",
                "permissions": {"manage_grades": {"enabled": True, "locked": False}},
            },
            {"id": "r2"},
        )
        assert call.args == ("POST", f"{BASE}/accounts/1/roles")
        assert call.kwargs["json"] == {
            "label": "Grader",
            "base_role_type": "TaEnrollment",
            "permissions": {
                "manage_grades": {"explicit": True, "enabled": True, "locked": False}
            },
        }

    def test_push_channels_are_rejected(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.create_communication_channel",
                {"user_id": "7", "address": "tok", "type": "push"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


CA = {"course_id": "10", "assignment_id": "5"}
CQ = {"course_id": "10", "quiz_id": "3"}
AP = "/courses/10/assignments/5"
QP = "/courses/10/quizzes/3"
NQ = "https://canvas.instructure.com/api/quiz/v1/courses/10/quizzes"

COURSEWORK_CASES = [
    (
        "canvas.list_assignment_overrides",
        CA,
        [{"id": "o1"}],
        "GET",
        f"{AP}/overrides",
        {},
        {"overrides": [{"id": "o1"}]},
    ),
    (
        "canvas.get_assignment_override",
        {**CA, "override_id": "o1"},
        {"id": "o1"},
        "GET",
        f"{AP}/overrides/o1",
        {},
        {"override": {"id": "o1"}},
    ),
    (
        "canvas.create_assignment_override",
        {
            **CA,
            "student_ids": [7, "8"],
            "title": "Extra",
            "due_at": "2026-11-01T00:00:00Z",
        },
        {"id": "o2"},
        "POST",
        f"{AP}/overrides",
        {
            "json": {
                "assignment_override": {
                    "title": "Extra",
                    "due_at": "2026-11-01T00:00:00Z",
                    "student_ids": ["7", "8"],
                }
            }
        },
        {"override": {"id": "o2"}},
    ),
    (
        "canvas.update_assignment_override",
        {**CA, "override_id": "o2", "lock_at": "2026-11-02T00:00:00Z"},
        {"id": "o2"},
        "PUT",
        f"{AP}/overrides/o2",
        {"json": {"assignment_override": {"lock_at": "2026-11-02T00:00:00Z"}}},
        {"override": {"id": "o2"}},
    ),
    (
        "canvas.delete_assignment_override",
        {**CA, "override_id": "o2"},
        {"id": "o2"},
        "DELETE",
        f"{AP}/overrides/o2",
        {},
        {"override": {"id": "o2"}},
    ),
    (
        "canvas.duplicate_assignment",
        CA,
        {"id": "6"},
        "POST",
        f"{AP}/duplicate",
        {},
        {"assignment": {"id": "6"}},
    ),
    (
        "canvas.list_user_assignments",
        {"user_id": "7", "course_id": "10", "bucket": "overdue"},
        [{"id": "5"}],
        "GET",
        "/users/7/courses/10/assignments",
        {"params": {"bucket": "overdue"}},
        {"assignments": [{"id": "5"}]},
    ),
    (
        "canvas.bulk_update_assignment_dates",
        {
            "course_id": "10",
            "assignments": [{"id": 5, "due_at": "2026-11-01T00:00:00Z"}],
        },
        {"id": "p1", "workflow_state": "queued"},
        "PUT",
        "/courses/10/assignments/bulk_update",
        {
            "json": [
                {
                    "id": "5",
                    "all_dates": [{"base": True, "due_at": "2026-11-01T00:00:00Z"}],
                }
            ]
        },
        {"progress": {"id": "p1", "workflow_state": "queued"}},
    ),
    (
        "canvas.create_assignment_extensions",
        {**CA, "extensions": [{"user_id": 7, "extra_attempts": 2}]},
        {"assignment_extensions": [{"user_id": "7", "extra_attempts": 2}]},
        "POST",
        f"{AP}/extensions",
        {"json": {"assignment_extensions": [{"user_id": "7", "extra_attempts": 2}]}},
        {"extensions": [{"user_id": "7", "extra_attempts": 2}]},
    ),
    (
        "canvas.get_assignment_score_statistics",
        CA,
        [{"mean": 80}],
        "GET",
        f"{AP}/statistics",
        {},
        {"statistics": [{"mean": 80}]},
    ),
    (
        "canvas.get_assignment_group",
        {"course_id": "10", "assignment_group_id": "g1", "include": ["assignments"]},
        {"id": "g1"},
        "GET",
        "/courses/10/assignment_groups/g1",
        {"params": {"include[]": ["assignments"]}},
        {"assignment_group": {"id": "g1"}},
    ),
    (
        "canvas.create_assignment_group",
        {"course_id": "10", "name": "Labs", "group_weight": 20, "drop_lowest": 1},
        {"id": "g2"},
        "POST",
        "/courses/10/assignment_groups",
        {"json": {"name": "Labs", "group_weight": 20, "rules": {"drop_lowest": 1}}},
        {"assignment_group": {"id": "g2"}},
    ),
    (
        "canvas.update_assignment_group",
        {"course_id": "10", "assignment_group_id": "g2", "never_drop": [5]},
        {"id": "g2"},
        "PUT",
        "/courses/10/assignment_groups/g2",
        {"json": {"rules": {"never_drop": ["5"]}}},
        {"assignment_group": {"id": "g2"}},
    ),
    (
        "canvas.delete_assignment_group",
        {"course_id": "10", "assignment_group_id": "g2", "move_assignments_to": "g1"},
        {"id": "g2"},
        "DELETE",
        "/courses/10/assignment_groups/g2",
        {"params": {"move_assignments_to": "g1"}},
        {"assignment_group": {"id": "g2"}},
    ),
    (
        "canvas.list_course_submissions",
        {"course_id": "10", "assignment_ids": ["5"], "workflow_state": "submitted"},
        [{"id": "s1"}],
        "GET",
        "/courses/10/students/submissions",
        {
            "params": {
                "student_ids[]": "all",
                "assignment_ids[]": ["5"],
                "workflow_state": "submitted",
            }
        },
        {"submissions": [{"id": "s1"}]},
    ),
    (
        "canvas.bulk_grade_submissions",
        {**CA, "grades": {"7": {"posted_grade": "90"}, 8: {"excuse": True}}},
        {"id": "p2"},
        "POST",
        f"{AP}/submissions/update_grades",
        {"json": {"grade_data": {"7": {"posted_grade": "90"}, "8": {"excuse": True}}}},
        {"progress": {"id": "p2"}},
    ),
    (
        "canvas.get_submission_summary",
        CA,
        {"graded": 3, "ungraded": 1, "not_submitted": 2},
        "GET",
        f"{AP}/submission_summary",
        {},
        {"summary": {"graded": 3, "ungraded": 1, "not_submitted": 2}},
    ),
    (
        "canvas.list_gradeable_students",
        CA,
        [{"id": "7"}],
        "GET",
        f"{AP}/gradeable_students",
        {},
        {"students": [{"id": "7"}]},
    ),
    (
        "canvas.set_submission_read",
        {**CA, "user_id": "7", "read": True},
        {},
        "PUT",
        f"{AP}/submissions/7/read",
        {},
        {"result": {}},
    ),
    (
        "canvas.set_submission_read",
        {**CA, "user_id": "7", "read": False},
        {},
        "DELETE",
        f"{AP}/submissions/7/read",
        {},
        {"result": {}},
    ),
    (
        "canvas.update_submission_comment",
        {**CA, "user_id": "7", "comment_id": "c1", "text_comment": "Nice"},
        {"id": "c1"},
        "PUT",
        f"{AP}/submissions/7/comments/c1",
        {"json": {"comment": {"text_comment": "Nice"}}},
        {"comment": {"id": "c1"}},
    ),
    (
        "canvas.delete_submission_comment",
        {**CA, "user_id": "7", "comment_id": "c1"},
        {"id": "c1"},
        "DELETE",
        f"{AP}/submissions/7/comments/c1",
        {},
        {"comment": {"id": "c1"}},
    ),
    (
        "canvas.list_peer_reviews",
        {**CA, "include": ["user"]},
        [{"id": "pr1"}],
        "GET",
        f"{AP}/peer_reviews",
        {"params": {"include[]": ["user"]}},
        {"peer_reviews": [{"id": "pr1"}]},
    ),
    (
        "canvas.create_peer_review",
        {**CA, "submission_id": "s1", "user_id": 8},
        {"id": "pr2"},
        "POST",
        f"{AP}/submissions/s1/peer_reviews",
        {"json": {"user_id": "8"}},
        {"peer_review": {"id": "pr2"}},
    ),
    (
        "canvas.delete_peer_review",
        {**CA, "submission_id": "s1", "user_id": "8"},
        {"id": "pr2"},
        "DELETE",
        f"{AP}/submissions/s1/peer_reviews",
        {"params": {"user_id": "8"}},
        {"peer_review": {"id": "pr2"}},
    ),
    (
        "canvas.update_rubric",
        {"course_id": "10", "rubric_id": "r1", "title": "Essay v2"},
        {"rubric": {"id": "r1"}},
        "PUT",
        "/courses/10/rubrics/r1",
        {"json": {"rubric": {"title": "Essay v2"}}},
        {"rubric": {"id": "r1"}, "rubric_association": None},
    ),
    (
        "canvas.delete_rubric",
        {"course_id": "10", "rubric_id": "r1"},
        {"id": "r1"},
        "DELETE",
        "/courses/10/rubrics/r1",
        {},
        {"rubric": {"id": "r1"}},
    ),
    (
        "canvas.get_quiz_submission",
        {**CQ, "submission_id": "qs1"},
        {"quiz_submissions": [{"id": "qs1"}]},
        "GET",
        f"{QP}/submissions/qs1",
        {},
        {"quiz_submission": {"id": "qs1"}},
    ),
    (
        "canvas.list_quiz_submission_events",
        {**CQ, "submission_id": "qs1"},
        {"quiz_submission_events": [{"event_type": "page_blurred"}]},
        "GET",
        f"{QP}/submissions/qs1/events",
        {},
        {"quiz_submission_events": [{"event_type": "page_blurred"}]},
    ),
    (
        "canvas.list_quiz_questions",
        CQ,
        [{"id": "q1"}],
        "GET",
        f"{QP}/questions",
        {},
        {"questions": [{"id": "q1"}]},
    ),
    (
        "canvas.get_quiz_question",
        {**CQ, "question_id": "q1"},
        {"id": "q1"},
        "GET",
        f"{QP}/questions/q1",
        {},
        {"question": {"id": "q1"}},
    ),
    (
        "canvas.create_quiz_question",
        {
            **CQ,
            "question_text": "2+2?",
            "question_type": "multiple_choice_question",
            "answers": [
                {"answer_text": "4", "answer_weight": 100, "junk": 1},
                {"answer_text": "5", "answer_weight": 0},
            ],
        },
        {"id": "q2"},
        "POST",
        f"{QP}/questions",
        {
            "json": {
                "question": {
                    "question_text": "2+2?",
                    "question_type": "multiple_choice_question",
                    "answers": [
                        {"answer_text": "4", "answer_weight": 100},
                        {"answer_text": "5", "answer_weight": 0},
                    ],
                }
            }
        },
        {"question": {"id": "q2"}},
    ),
    (
        "canvas.update_quiz_question",
        {**CQ, "question_id": "q2", "points_possible": 2},
        {"id": "q2"},
        "PUT",
        f"{QP}/questions/q2",
        {"json": {"question": {"points_possible": 2}}},
        {"question": {"id": "q2"}},
    ),
    (
        "canvas.delete_quiz_question",
        {**CQ, "question_id": "q2"},
        {},
        "DELETE",
        f"{QP}/questions/q2",
        {},
        {"question": {}},
    ),
    (
        "canvas.get_quiz_group",
        {**CQ, "quiz_group_id": "qg1"},
        {"id": "qg1"},
        "GET",
        f"{QP}/groups/qg1",
        {},
        {"quiz_group": {"id": "qg1"}},
    ),
    (
        "canvas.create_quiz_group",
        {**CQ, "name": "Pool", "pick_count": 2, "question_points": 5},
        {"quiz_groups": [{"id": "qg2"}]},
        "POST",
        f"{QP}/groups",
        {
            "json": {
                "quiz_groups": [{"name": "Pool", "pick_count": 2, "question_points": 5}]
            }
        },
        {"quiz_group": {"id": "qg2"}},
    ),
    (
        "canvas.update_quiz_group",
        {**CQ, "quiz_group_id": "qg2", "pick_count": 3},
        {"quiz_groups": [{"id": "qg2", "pick_count": 3}]},
        "PUT",
        f"{QP}/groups/qg2",
        {"json": {"quiz_groups": [{"pick_count": 3}]}},
        {"quiz_group": {"id": "qg2", "pick_count": 3}},
    ),
    (
        "canvas.delete_quiz_group",
        {**CQ, "quiz_group_id": "qg2"},
        {},
        "DELETE",
        f"{QP}/groups/qg2",
        {},
        {"quiz_group": {}},
    ),
    (
        "canvas.list_quiz_reports",
        CQ,
        [{"id": "qr1"}],
        "GET",
        f"{QP}/reports",
        {},
        {"reports": [{"id": "qr1"}]},
    ),
    (
        "canvas.get_quiz_report",
        {**CQ, "report_id": "qr1"},
        {"id": "qr1"},
        "GET",
        f"{QP}/reports/qr1",
        {},
        {"report": {"id": "qr1"}},
    ),
    (
        "canvas.create_quiz_report",
        {**CQ, "report_type": "item_analysis"},
        {"id": "qr2"},
        "POST",
        f"{QP}/reports",
        {"json": {"quiz_report": {"report_type": "item_analysis"}}},
        {"report": {"id": "qr2"}},
    ),
    (
        "canvas.get_quiz_statistics",
        CQ,
        {"quiz_statistics": [{"id": "st1"}]},
        "GET",
        f"{QP}/statistics",
        {},
        {"quiz_statistics": [{"id": "st1"}]},
    ),
    (
        "canvas.create_quiz_extensions",
        {**CQ, "extensions": [{"user_id": "7", "extra_time": 30}]},
        {"quiz_extensions": [{"user_id": "7", "extra_time": 30}]},
        "POST",
        f"{QP}/extensions",
        {"json": {"quiz_extensions": [{"user_id": "7", "extra_time": 30}]}},
        {"extensions": [{"user_id": "7", "extra_time": 30}]},
    ),
    (
        "canvas.list_new_quizzes",
        {"course_id": "10"},
        [{"id": "50"}],
        "GET",
        NQ,
        {},
        {"quizzes": [{"id": "50"}]},
    ),
    (
        "canvas.get_new_quiz",
        {"course_id": "10", "quiz_id": "50"},
        {"id": "50"},
        "GET",
        f"{NQ}/50",
        {},
        {"quiz": {"id": "50"}},
    ),
    (
        "canvas.create_new_quiz",
        {
            "course_id": "10",
            "title": "Unit 1",
            "points_possible": 10,
            "published": True,
        },
        {"id": "51"},
        "POST",
        NQ,
        {"json": {"quiz": {"title": "Unit 1", "points_possible": 10}}},
        {"quiz": {"id": "51"}},
    ),
    (
        "canvas.update_new_quiz",
        {"course_id": "10", "quiz_id": "51", "instructions": "<p>Go</p>"},
        {"id": "51"},
        "PATCH",
        f"{NQ}/51",
        {"json": {"quiz": {"instructions": "<p>Go</p>"}}},
        {"quiz": {"id": "51"}},
    ),
    (
        "canvas.delete_new_quiz",
        {"course_id": "10", "quiz_id": "51"},
        {"id": "51"},
        "DELETE",
        f"{NQ}/51",
        {},
        {"quiz": {"id": "51"}},
    ),
    (
        "canvas.list_new_quiz_items",
        {"course_id": "10", "quiz_id": "50"},
        [{"id": "i1"}],
        "GET",
        f"{NQ}/50/items",
        {},
        {"items": [{"id": "i1"}]},
    ),
    (
        "canvas.get_new_quiz_item",
        {"course_id": "10", "quiz_id": "50", "item_id": "i1"},
        {"id": "i1"},
        "GET",
        f"{NQ}/50/items/i1",
        {},
        {"item": {"id": "i1"}},
    ),
    (
        "canvas.create_new_quiz_item",
        {
            "course_id": "10",
            "quiz_id": "50",
            "position": 1,
            "item_body": "<p>True?</p>",
            "interaction_type_slug": "true-false",
            "scoring_data": {"value": True},
            "scoring_algorithm": "Equivalence",
        },
        {"id": "i2"},
        "POST",
        f"{NQ}/50/items",
        {
            "json": {
                "item": {
                    "position": 1,
                    "entry_type": "Item",
                    "entry": {
                        "item_body": "<p>True?</p>",
                        "interaction_type_slug": "true-false",
                        "scoring_algorithm": "Equivalence",
                        "scoring_data": {"value": True},
                    },
                }
            }
        },
        {"item": {"id": "i2"}},
    ),
    (
        "canvas.update_new_quiz_item",
        {"course_id": "10", "quiz_id": "50", "item_id": "i2", "points_possible": 2},
        {"id": "i2"},
        "PATCH",
        f"{NQ}/50/items/i2",
        {"json": {"item": {"points_possible": 2}}},
        {"item": {"id": "i2"}},
    ),
    (
        "canvas.delete_new_quiz_item",
        {"course_id": "10", "quiz_id": "50", "item_id": "i2"},
        {"id": "i2"},
        "DELETE",
        f"{NQ}/50/items/i2",
        {},
        {"item": {"id": "i2"}},
    ),
    (
        "canvas.list_grading_standards",
        {"course_id": "10"},
        [{"id": "gs1"}],
        "GET",
        "/courses/10/grading_standards",
        {},
        {"grading_standards": [{"id": "gs1"}]},
    ),
    (
        "canvas.get_grading_standard",
        {"course_id": "10", "grading_standard_id": "gs1"},
        {"id": "gs1"},
        "GET",
        "/courses/10/grading_standards/gs1",
        {},
        {"grading_standard": {"id": "gs1"}},
    ),
    (
        "canvas.create_grading_standard",
        {
            "course_id": "10",
            "title": "Pass/Fail plus",
            "grading_scheme": [{"name": "P", "value": 60}, {"name": "F", "value": 0}],
        },
        {"id": "gs2"},
        "POST",
        "/courses/10/grading_standards",
        {
            "json": {
                "title": "Pass/Fail plus",
                "grading_scheme_entry": [
                    {"name": "P", "value": 60},
                    {"name": "F", "value": 0},
                ],
            }
        },
        {"grading_standard": {"id": "gs2"}},
    ),
    (
        "canvas.list_custom_columns",
        {"course_id": "10", "include_hidden": True},
        [{"id": "col1"}],
        "GET",
        "/courses/10/custom_gradebook_columns",
        {"params": {"include_hidden": True}},
        {"columns": [{"id": "col1"}]},
    ),
    (
        "canvas.create_custom_column",
        {"course_id": "10", "title": "Notes", "teacher_notes": True},
        {"id": "col2"},
        "POST",
        "/courses/10/custom_gradebook_columns",
        {"json": {"column": {"title": "Notes", "teacher_notes": True}}},
        {"column": {"id": "col2"}},
    ),
    (
        "canvas.update_custom_column",
        {"course_id": "10", "column_id": "col2", "hidden": True},
        {"id": "col2"},
        "PUT",
        "/courses/10/custom_gradebook_columns/col2",
        {"json": {"column": {"hidden": True}}},
        {"column": {"id": "col2"}},
    ),
    (
        "canvas.delete_custom_column",
        {"course_id": "10", "column_id": "col2"},
        {"id": "col2"},
        "DELETE",
        "/courses/10/custom_gradebook_columns/col2",
        {},
        {"column": {"id": "col2"}},
    ),
    (
        "canvas.list_custom_column_data",
        {"course_id": "10", "column_id": "col1"},
        [{"user_id": "7", "content": "late"}],
        "GET",
        "/courses/10/custom_gradebook_columns/col1/data",
        {},
        {"data": [{"user_id": "7", "content": "late"}]},
    ),
    (
        "canvas.update_custom_column_entry",
        {"course_id": "10", "column_id": "col1", "user_id": "7", "content": ""},
        {"content": ""},
        "PUT",
        "/courses/10/custom_gradebook_columns/col1/data/7",
        {"json": {"column_data": {"content": ""}}},
        {"entry": {"content": ""}},
    ),
    (
        "canvas.list_gradebook_history_days",
        {"course_id": "10"},
        [{"date": "2026-10-01"}],
        "GET",
        "/courses/10/gradebook_history/days",
        {},
        {"days": [{"date": "2026-10-01"}]},
    ),
    (
        "canvas.list_gradebook_history_feed",
        {"course_id": "10", "assignment_id": "5", "ascending": True},
        [{"id": "v1"}],
        "GET",
        "/courses/10/gradebook_history/feed",
        {"params": {"assignment_id": "5", "ascending": True}},
        {"versions": [{"id": "v1"}]},
    ),
    (
        "canvas.list_grade_change_events",
        {"course_id": "10", "start_time": "2026-10-01T00:00:00Z"},
        {"events": [{"id": "ev1"}], "linked": {}},
        "GET",
        "/audit/grade_change/courses/10",
        {"params": {"start_time": "2026-10-01T00:00:00Z"}},
        {"events": [{"id": "ev1"}]},
    ),
    (
        "canvas.list_course_audit_events",
        {"course_id": "10"},
        {"events": [{"id": "ev2"}], "linked": {}},
        "GET",
        "/audit/course/courses/10",
        {},
        {"events": [{"id": "ev2"}]},
    ),
]


@pytest.mark.parametrize("case", COURSEWORK_CASES, ids=lambda c: c[0])
def test_coursework_and_grading_capabilities(case):
    _check(case)


class TestCourseworkEdges:
    def test_override_needs_a_target(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.create_assignment_override",
                {**CA, "due_at": "2026-11-01T00:00:00Z"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_bulk_dates_rejects_rows_without_id(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.bulk_update_assignment_dates",
                {"course_id": "10", "assignments": [{"due_at": "2026-11-01"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_bulk_grade_rejects_empty_entry(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.bulk_grade_submissions",
                {**CA, "grades": {"7": {}}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_create_rubric_indexes_criteria_and_ratings(self):
        result, call = _run(
            "canvas.create_rubric",
            {
                "course_id": "10",
                "title": "Essay",
                "criteria": [
                    {
                        "description": "Thesis",
                        "points": 5,
                        "ratings": [
                            {"description": "Clear", "points": 5},
                            {"description": "Missing", "points": 0},
                        ],
                    }
                ],
                "association_id": "5",
                "association_type": "Assignment",
                "use_for_grading": True,
                "purpose": "grading",
            },
            {"rubric": {"id": "r2"}, "rubric_association": {"id": "ra1"}},
        )
        assert call.args == ("POST", f"{BASE}/courses/10/rubrics")
        assert call.kwargs["json"] == {
            "rubric": {
                "title": "Essay",
                "criteria": {
                    "0": {
                        "description": "Thesis",
                        "points": 5,
                        "ratings": {
                            "0": {"description": "Clear", "points": 5},
                            "1": {"description": "Missing", "points": 0},
                        },
                    }
                },
            },
            "rubric_association": {
                "association_id": "5",
                "association_type": "Assignment",
                "use_for_grading": True,
                "purpose": "grading",
            },
        }
        assert result == {"rubric": {"id": "r2"}, "rubric_association": {"id": "ra1"}}

    def test_new_quizzes_stay_on_the_tenant_host(self):
        session = fake_session([_ok([])])
        _adapter_with(session).execute(
            "canvas.list_new_quizzes",
            {"course_id": "../../x"},
            {"access_token": "TOK", "canvas_domain": "mycollege.instructure.com"},
        )
        url = session.request.call_args.args[1]
        assert url == (
            "https://mycollege.instructure.com/api/quiz/v1/courses/..%2F..%2Fx/quizzes"
        )

    def test_extensions_need_user_ids(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.create_quiz_extensions",
                {**CQ, "extensions": [{"extra_time": 5}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


CT = {"course_id": "10", "topic_id": "t1"}
TP = "/courses/10/discussion_topics/t1"
CP = {"course_id": "10", "page_url": "syllabus"}
PP = "/courses/10/pages/syllabus"
CM = {"course_id": "10", "module_id": "m1", "item_id": "i1"}
MP = "/courses/10/modules/m1/items/i1"
CO = {"course_id": "10", "outcome_group_id": "og1"}
OG = "/courses/10/outcome_groups/og1"

CONTENT_CASES = [
    (
        "canvas.set_discussion_topic_read",
        {**CT, "read": True},
        {},
        "PUT",
        f"{TP}/read",
        {},
        {"result": {}},
    ),
    (
        "canvas.set_discussion_topic_read",
        {**CT, "read": False, "include_entries": True},
        {},
        "DELETE",
        f"{TP}/read_all",
        {},
        {"result": {}},
    ),
    (
        "canvas.set_discussion_subscription",
        {**CT, "subscribed": False},
        {},
        "DELETE",
        f"{TP}/subscribed",
        {},
        {"result": {}},
    ),
    (
        "canvas.update_discussion_entry",
        {**CT, "entry_id": "e1", "message": "Edited"},
        {"id": "e1"},
        "PUT",
        f"{TP}/entries/e1",
        {"json": {"message": "Edited"}},
        {"entry": {"id": "e1"}},
    ),
    (
        "canvas.delete_discussion_entry",
        {**CT, "entry_id": "e1"},
        {},
        "DELETE",
        f"{TP}/entries/e1",
        {},
        {"entry": {}},
    ),
    (
        "canvas.rate_discussion_entry",
        {**CT, "entry_id": "e1", "liked": False},
        {},
        "POST",
        f"{TP}/entries/e1/rating",
        {"json": {"rating": 0}},
        {"result": {}},
    ),
    (
        "canvas.set_discussion_entry_read",
        {**CT, "entry_id": "e1"},
        {},
        "PUT",
        f"{TP}/entries/e1/read",
        {},
        {"result": {}},
    ),
    (
        "canvas.list_group_discussion_topics",
        {"group_id": "g1", "order_by": "recent_activity"},
        [{"id": "t9"}],
        "GET",
        "/groups/g1/discussion_topics",
        {"params": {"order_by": "recent_activity"}},
        {"discussion_topics": [{"id": "t9"}]},
    ),
    (
        "canvas.list_page_revisions",
        CP,
        [{"revision_id": 3}],
        "GET",
        f"{PP}/revisions",
        {},
        {"revisions": [{"revision_id": 3}]},
    ),
    (
        "canvas.get_page_revision",
        {**CP, "revision_id": "latest", "summary": True},
        {"revision_id": 3},
        "GET",
        f"{PP}/revisions/latest",
        {"params": {"summary": True}},
        {"revision": {"revision_id": 3}},
    ),
    (
        "canvas.revert_page",
        {**CP, "revision_id": "2"},
        {"revision_id": 4},
        "POST",
        f"{PP}/revisions/2",
        {},
        {"revision": {"revision_id": 4}},
    ),
    (
        "canvas.get_front_page",
        {"course_id": "10"},
        {"url": "home"},
        "GET",
        "/courses/10/front_page",
        {},
        {"page": {"url": "home"}},
    ),
    (
        "canvas.get_module_item",
        {**CM, "include": ["content_details"]},
        {"id": "i1"},
        "GET",
        MP,
        {"params": {"include[]": ["content_details"]}},
        {"item": {"id": "i1"}},
    ),
    (
        "canvas.update_module_item",
        {**CM, "indent": 1, "move_to_module_id": "m2"},
        {"id": "i1"},
        "PUT",
        MP,
        {"json": {"module_item": {"indent": 1, "module_id": "m2"}}},
        {"item": {"id": "i1"}},
    ),
    (
        "canvas.delete_module_item",
        CM,
        {"id": "i1"},
        "DELETE",
        MP,
        {},
        {"item": {"id": "i1"}},
    ),
    (
        "canvas.set_module_item_done",
        {**CM, "done": True},
        {},
        "PUT",
        f"{MP}/done",
        {},
        {"result": {}},
    ),
    (
        "canvas.mark_module_item_read",
        CM,
        {},
        "POST",
        f"{MP}/mark_read",
        {},
        {"result": {}},
    ),
    (
        "canvas.select_mastery_path",
        {**CM, "assignment_set_id": 9},
        {"assignments": []},
        "POST",
        f"{MP}/select_mastery_path",
        {"json": {"assignment_set_id": "9"}},
        {"result": {"assignments": []}},
    ),
    (
        "canvas.get_module_item_sequence",
        {"course_id": "10", "asset_type": "Assignment", "asset_id": "5"},
        {"items": []},
        "GET",
        "/courses/10/module_item_sequence",
        {"params": {"asset_type": "Assignment", "asset_id": "5"}},
        {"sequence": {"items": []}},
    ),
    (
        "canvas.get_folder",
        {"course_id": "10", "folder_id": "f1"},
        {"id": "f1"},
        "GET",
        "/courses/10/folders/f1",
        {},
        {"folder": {"id": "f1"}},
    ),
    (
        "canvas.create_folder",
        {"course_id": "10", "name": "Week 1", "parent_folder_path": "units"},
        {"id": "f2"},
        "POST",
        "/courses/10/folders",
        {"json": {"name": "Week 1", "parent_folder_path": "units"}},
        {"folder": {"id": "f2"}},
    ),
    (
        "canvas.get_course_files_quota",
        {"course_id": "10"},
        {"quota": 500, "quota_used": 20},
        "GET",
        "/courses/10/files/quota",
        {},
        {"quota": {"quota": 500, "quota_used": 20}},
    ),
    (
        "canvas.list_my_files",
        {"search_term": "cv", "sort": "name"},
        [{"id": "u1"}],
        "GET",
        "/users/self/files",
        {"params": {"search_term": "cv", "sort": "name"}},
        {"files": [{"id": "u1"}]},
    ),
    (
        "canvas.get_my_files_quota",
        {},
        {"quota": 50},
        "GET",
        "/users/self/files/quota",
        {},
        {"quota": {"quota": 50}},
    ),
    (
        "canvas.set_usage_rights",
        {
            "course_id": "10",
            "file_ids": [1, "2"],
            "use_justification": "creative_commons",
            "license": "cc_by",
            "publish": True,
        },
        {"use_justification": "creative_commons"},
        "PUT",
        "/courses/10/usage_rights",
        {
            "json": {
                "file_ids": ["1", "2"],
                "usage_rights": {
                    "use_justification": "creative_commons",
                    "license": "cc_by",
                },
                "publish": True,
            }
        },
        {"usage_rights": {"use_justification": "creative_commons"}},
    ),
    (
        "canvas.list_content_licenses",
        {"course_id": "10"},
        [{"id": "cc_by"}],
        "GET",
        "/courses/10/content_licenses",
        {},
        {"licenses": [{"id": "cc_by"}]},
    ),
    (
        "canvas.list_content_exports",
        {"course_id": "10"},
        [{"id": "x1"}],
        "GET",
        "/courses/10/content_exports",
        {},
        {"exports": [{"id": "x1"}]},
    ),
    (
        "canvas.get_content_export",
        {"course_id": "10", "export_id": "x1"},
        {"id": "x1", "workflow_state": "exported"},
        "GET",
        "/courses/10/content_exports/x1",
        {},
        {"export": {"id": "x1", "workflow_state": "exported"}},
    ),
    (
        "canvas.get_progress",
        {"progress_id": "p3"},
        {"id": "p3", "workflow_state": "completed", "completion": 100},
        "GET",
        "/progress/p3",
        {},
        {"progress": {"id": "p3", "workflow_state": "completed", "completion": 100}},
    ),
    (
        "canvas.create_content_export",
        {"course_id": "10", "export_type": "common_cartridge"},
        {"id": "x2"},
        "POST",
        "/courses/10/content_exports",
        {"json": {"export_type": "common_cartridge"}},
        {"export": {"id": "x2"}},
    ),
    (
        "canvas.list_content_migrations",
        {"course_id": "10"},
        [{"id": "mg1"}],
        "GET",
        "/courses/10/content_migrations",
        {},
        {"migrations": [{"id": "mg1"}]},
    ),
    (
        "canvas.get_content_migration",
        {"course_id": "10", "migration_id": "mg1"},
        {"id": "mg1"},
        "GET",
        "/courses/10/content_migrations/mg1",
        {},
        {"migration": {"id": "mg1"}},
    ),
    (
        "canvas.list_migration_issues",
        {"course_id": "10", "migration_id": "mg1"},
        [{"id": "is1"}],
        "GET",
        "/courses/10/content_migrations/mg1/migration_issues",
        {},
        {"issues": [{"id": "is1"}]},
    ),
    (
        "canvas.list_migrators",
        {"course_id": "10"},
        [{"type": "course_copy_importer"}],
        "GET",
        "/courses/10/content_migrations/migrators",
        {},
        {"migrators": [{"type": "course_copy_importer"}]},
    ),
    (
        "canvas.copy_course_content",
        {
            "course_id": "10",
            "source_course_id": 9,
            "shift_dates": True,
            "new_start_date": "2027-01-10",
        },
        {"id": "mg2"},
        "POST",
        "/courses/10/content_migrations",
        {
            "json": {
                "migration_type": "course_copy_importer",
                "settings": {"source_course_id": "9"},
                "date_shift_options": {
                    "shift_dates": True,
                    "new_start_date": "2027-01-10",
                },
            }
        },
        {"migration": {"id": "mg2"}},
    ),
    (
        "canvas.list_content_shares",
        {"direction": "sent"},
        [{"id": "sh1"}],
        "GET",
        "/users/self/content_shares/sent",
        {},
        {"shares": [{"id": "sh1"}]},
    ),
    (
        "canvas.create_content_share",
        {"receiver_ids": [8], "content_type": "page", "content_id": "p1"},
        {"id": "sh2"},
        "POST",
        "/users/self/content_shares",
        {"json": {"content_type": "page", "content_id": "p1", "receiver_ids": ["8"]}},
        {"share": {"id": "sh2"}},
    ),
    (
        "canvas.update_content_share",
        {"share_id": "sh2", "read_state": "read"},
        {"id": "sh2"},
        "PUT",
        "/users/self/content_shares/sh2",
        {"json": {"read_state": "read"}},
        {"share": {"id": "sh2"}},
    ),
    (
        "canvas.delete_content_share",
        {"share_id": "sh2"},
        {},
        "DELETE",
        "/users/self/content_shares/sh2",
        {},
        {"share": {}},
    ),
    (
        "canvas.get_root_outcome_group",
        {"course_id": "10"},
        {"id": "og0"},
        "GET",
        "/courses/10/root_outcome_group",
        {},
        {"outcome_group": {"id": "og0"}},
    ),
    (
        "canvas.list_outcome_groups",
        {"course_id": "10"},
        [{"id": "og1"}],
        "GET",
        "/courses/10/outcome_groups",
        {},
        {"outcome_groups": [{"id": "og1"}]},
    ),
    (
        "canvas.get_outcome_group",
        CO,
        {"id": "og1"},
        "GET",
        OG,
        {},
        {"outcome_group": {"id": "og1"}},
    ),
    (
        "canvas.list_outcome_group_links",
        {"course_id": "10"},
        [{"outcome": {"id": "o1"}}],
        "GET",
        "/courses/10/outcome_group_links",
        {},
        {"links": [{"outcome": {"id": "o1"}}]},
    ),
    (
        "canvas.list_outcome_group_outcomes",
        {**CO, "outcome_style": "full"},
        [{"outcome": {"id": "o1"}}],
        "GET",
        f"{OG}/outcomes",
        {"params": {"outcome_style": "full"}},
        {"links": [{"outcome": {"id": "o1"}}]},
    ),
    (
        "canvas.list_outcome_subgroups",
        CO,
        [{"id": "og2"}],
        "GET",
        f"{OG}/subgroups",
        {},
        {"outcome_groups": [{"id": "og2"}]},
    ),
    (
        "canvas.create_outcome_subgroup",
        {**CO, "title": "Writing"},
        {"id": "og3"},
        "POST",
        f"{OG}/subgroups",
        {"json": {"title": "Writing"}},
        {"outcome_group": {"id": "og3"}},
    ),
    (
        "canvas.update_outcome_group",
        {**CO, "parent_outcome_group_id": "og0"},
        {"id": "og1"},
        "PUT",
        OG,
        {"json": {"parent_outcome_group_id": "og0"}},
        {"outcome_group": {"id": "og1"}},
    ),
    (
        "canvas.delete_outcome_group",
        CO,
        {"id": "og1"},
        "DELETE",
        OG,
        {},
        {"outcome_group": {"id": "og1"}},
    ),
    (
        "canvas.create_outcome",
        {
            **CO,
            "title": "Argue a claim",
            "mastery_points": 3,
            "ratings": [{"description": "Meets", "points": 3, "x": 1}],
            "calculation_method": "highest",
        },
        {"outcome": {"id": "o2"}},
        "POST",
        f"{OG}/outcomes",
        {
            "json": {
                "title": "Argue a claim",
                "mastery_points": 3,
                "calculation_method": "highest",
                "ratings": [{"description": "Meets", "points": 3}],
            }
        },
        {"link": {"outcome": {"id": "o2"}}},
    ),
    (
        "canvas.link_outcome",
        {**CO, "outcome_id": "o2"},
        {"outcome": {"id": "o2"}},
        "PUT",
        f"{OG}/outcomes/o2",
        {},
        {"link": {"outcome": {"id": "o2"}}},
    ),
    (
        "canvas.remove_outcome_link",
        {**CO, "outcome_id": "o2"},
        {"outcome": {"id": "o2"}},
        "DELETE",
        f"{OG}/outcomes/o2",
        {},
        {"link": {"outcome": {"id": "o2"}}},
    ),
    (
        "canvas.get_outcome",
        {"outcome_id": "o2"},
        {"id": "o2"},
        "GET",
        "/outcomes/o2",
        {},
        {"outcome": {"id": "o2"}},
    ),
    (
        "canvas.update_outcome",
        {"outcome_id": "o2", "display_name": "Claims"},
        {"id": "o2"},
        "PUT",
        "/outcomes/o2",
        {"json": {"display_name": "Claims"}},
        {"outcome": {"id": "o2"}},
    ),
    (
        "canvas.list_outcome_results",
        {"course_id": "10", "user_ids": ["7"], "include": ["outcomes"]},
        {"outcome_results": [{"id": "or1"}], "linked": {}},
        "GET",
        "/courses/10/outcome_results",
        {"params": {"user_ids[]": ["7"], "include[]": ["outcomes"]}},
        {"outcome_results": [{"id": "or1"}]},
    ),
    (
        "canvas.list_outcome_rollups",
        {"course_id": "10", "aggregate": "course"},
        {"rollups": [{"scores": []}], "linked": {}},
        "GET",
        "/courses/10/outcome_rollups",
        {"params": {"aggregate": "course"}},
        {"rollups": [{"scores": []}]},
    ),
    (
        "canvas.list_outcome_alignments",
        {"course_id": "10", "student_id": "7"},
        [{"id": "al1"}],
        "GET",
        "/courses/10/outcome_alignments",
        {"params": {"student_id": "7"}},
        {"alignments": [{"id": "al1"}]},
    ),
    (
        "canvas.get_outcome_proficiency",
        {"account_id": "1"},
        {"ratings": []},
        "GET",
        "/accounts/1/outcome_proficiency",
        {},
        {"proficiency": {"ratings": []}},
    ),
]


@pytest.mark.parametrize("case", CONTENT_CASES, ids=lambda c: c[0])
def test_content_capabilities(case):
    _check(case)


class TestFolderFence:
    def test_update_file_checks_course_then_puts_bare_id(self):
        result, calls = _run_all(
            [{"id": "9"}, {"id": "9", "locked": True}],
            "canvas.update_file",
            {"course_id": "10", "file_id": "9", "locked": True},
        )
        assert calls[0].args == ("GET", f"{BASE}/courses/10/files/9")
        assert calls[1].args == ("PUT", f"{BASE}/files/9")
        assert calls[1].kwargs["json"] == {"locked": True}
        assert result == {"file": {"id": "9", "locked": True}}

    def test_moving_a_file_checks_the_target_folder_too(self):
        _, calls = _run_all(
            [{"id": "f2"}, {"id": "9"}, {"id": "9"}],
            "canvas.update_file",
            {"course_id": "10", "file_id": "9", "parent_folder_id": "f2"},
        )
        assert [c.args for c in calls] == [
            ("GET", f"{BASE}/courses/10/folders/f2"),
            ("GET", f"{BASE}/courses/10/files/9"),
            ("PUT", f"{BASE}/files/9"),
        ]

    @pytest.mark.parametrize(
        "capability,extra,method,path,key",
        [
            ("canvas.list_folder_files", {}, "GET", "/folders/f1/files", "files"),
            (
                "canvas.list_folder_subfolders",
                {},
                "GET",
                "/folders/f1/folders",
                "folders",
            ),
            ("canvas.update_folder", {"hidden": True}, "PUT", "/folders/f1", "folder"),
            (
                "canvas.delete_folder",
                {"force": True},
                "DELETE",
                "/folders/f1",
                "folder",
            ),
        ],
    )
    def test_folder_routes(self, capability, extra, method, path, key):
        result, calls = _run_all(
            [{"id": "f1"}, {"id": "x"}],
            capability,
            {"course_id": "10", "folder_id": "f1", **extra},
        )
        assert calls[0].args == ("GET", f"{BASE}/courses/10/folders/f1")
        assert calls[1].args == (method, f"{BASE}{path}")
        assert key in result

    def test_delete_folder_force_flag(self):
        _, calls = _run_all(
            [{"id": "f1"}, {}],
            "canvas.delete_folder",
            {"course_id": "10", "folder_id": "f1", "force": True},
        )
        assert calls[1].kwargs["params"] == {"force": "true"}

    def test_copy_file_checks_source_and_target(self):
        result, calls = _run_all(
            [{"id": "9"}, {"id": "f1"}, {"id": "12"}],
            "canvas.copy_file_to_folder",
            {"course_id": "10", "source_file_id": "9", "folder_id": "f1"},
        )
        assert [c.args for c in calls] == [
            ("GET", f"{BASE}/courses/10/files/9"),
            ("GET", f"{BASE}/courses/10/folders/f1"),
            ("POST", f"{BASE}/folders/f1/copy_file"),
        ]
        assert calls[2].kwargs["json"] == {"source_file_id": "9"}
        assert result == {"file": {"id": "12"}}

    def test_folder_outside_course_stops_before_write(self):
        session = fake_session(
            [FakeResponse(404, json_body={"errors": [{"message": "missing"}]})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.delete_folder",
                {"course_id": "10", "folder_id": "f9"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1

    def test_content_share_direction_is_checked(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.list_content_shares", {"direction": "../x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


GC = {"course_id": "10", "group_category_id": "gc1"}
GC_IN_10 = {"id": "gc1", "course_id": "10"}


class TestGroupCategoryFence:
    @pytest.mark.parametrize(
        "capability,extra,body,method,path,kwargs,key",
        [
            (
                "canvas.update_group_category",
                {"auto_leader": "random"},
                {"id": "gc1"},
                "PUT",
                "/group_categories/gc1",
                {"json": {"auto_leader": "random"}},
                "group_category",
            ),
            (
                "canvas.delete_group_category",
                {},
                {"id": "gc1"},
                "DELETE",
                "/group_categories/gc1",
                {},
                "group_category",
            ),
            (
                "canvas.list_category_groups",
                {},
                [{"id": "g1"}],
                "GET",
                "/group_categories/gc1/groups",
                {},
                "groups",
            ),
            (
                "canvas.list_category_users",
                {"unassigned": True},
                [{"id": "7"}],
                "GET",
                "/group_categories/gc1/users",
                {"params": {"unassigned": True}},
                "users",
            ),
            (
                "canvas.assign_unassigned_members",
                {},
                {"id": "p3"},
                "POST",
                "/group_categories/gc1/assign_unassigned_members",
                {},
                "progress",
            ),
            (
                "canvas.create_group",
                {"name": "Team A", "join_level": "invitation_only"},
                {"id": "g2"},
                "POST",
                "/group_categories/gc1/groups",
                {"json": {"name": "Team A", "join_level": "invitation_only"}},
                "group",
            ),
        ],
    )
    def test_checks_course_then_calls_bare_id(
        self, capability, extra, body, method, path, kwargs, key
    ):
        result, calls = _run_all([GC_IN_10, body], capability, {**GC, **extra})
        assert calls[0].args == ("GET", f"{BASE}/group_categories/gc1")
        assert calls[1].args == (method, f"{BASE}{path}")
        for name, value in kwargs.items():
            sent = calls[1].kwargs[name]
            if name == "params":
                sent = {k: v for k, v in sent.items() if k != "per_page"}
            assert sent == value
        assert result[key] == body

    def test_get_returns_the_checked_set(self):
        result, calls = _run_all([GC_IN_10], "canvas.get_group_category", GC)
        assert len(calls) == 1
        assert result == {"group_category": GC_IN_10}

    def test_sis_course_id_resolves_before_comparing(self):
        _, calls = _run_all(
            [GC_IN_10, {"id": "10"}, {}],
            "canvas.delete_group_category",
            {"course_id": "sis_course_id:BIO", "group_category_id": "gc1"},
        )
        assert calls[1].args == ("GET", f"{BASE}/courses/sis_course_id:BIO")
        assert calls[2].args == ("DELETE", f"{BASE}/group_categories/gc1")

    @pytest.mark.parametrize(
        "category", [{"id": "gc1", "course_id": "99"}, {"id": "gc1", "account_id": "1"}]
    )
    def test_set_outside_the_course_is_refused(self, category):
        session = fake_session([_ok(category), _ok({"id": "10"})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.delete_group_category", GC, _credentials()
            )
        assert exc.value.code == NOT_FOUND
        assert all(c.args[0] == "GET" for c in session.request.call_args_list)

    def test_course_id_is_required(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "canvas.delete_group_category",
                {"group_category_id": "gc1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


COLLAB_CASES = [
    (
        "canvas.list_group_categories",
        {"course_id": "10"},
        [{"id": "gc1"}],
        "GET",
        "/courses/10/group_categories",
        {},
        {"group_categories": [{"id": "gc1"}]},
    ),
    (
        "canvas.create_group_category",
        {"course_id": "10", "name": "Labs", "self_signup": "enabled", "group_limit": 4},
        {"id": "gc2"},
        "POST",
        "/courses/10/group_categories",
        {"json": {"name": "Labs", "self_signup": "enabled", "group_limit": 4}},
        {"group_category": {"id": "gc2"}},
    ),
    (
        "canvas.update_group",
        {"group_id": "g2", "members": [7, 8]},
        {"id": "g2"},
        "PUT",
        "/groups/g2",
        {"json": {"members": ["7", "8"]}},
        {"group": {"id": "g2"}},
    ),
    (
        "canvas.delete_group",
        {"group_id": "g2"},
        {"id": "g2"},
        "DELETE",
        "/groups/g2",
        {},
        {"group": {"id": "g2"}},
    ),
    (
        "canvas.list_group_memberships",
        {"group_id": "g1", "filter_states": ["requested"]},
        [{"id": "gm1"}],
        "GET",
        "/groups/g1/memberships",
        {"params": {"filter_states[]": ["requested"]}},
        {"memberships": [{"id": "gm1"}]},
    ),
    (
        "canvas.add_group_member",
        {"group_id": "g1", "user_id": 7},
        {"id": "gm2"},
        "POST",
        "/groups/g1/memberships",
        {"json": {"user_id": "7"}},
        {"membership": {"id": "gm2"}},
    ),
    (
        "canvas.update_group_membership",
        {"group_id": "g1", "membership_id": "gm2", "moderator": True},
        {"id": "gm2"},
        "PUT",
        "/groups/g1/memberships/gm2",
        {"json": {"moderator": True}},
        {"membership": {"id": "gm2"}},
    ),
    (
        "canvas.remove_group_member",
        {"group_id": "g1", "membership_id": "gm2"},
        {},
        "DELETE",
        "/groups/g1/memberships/gm2",
        {},
        {"membership": {}},
    ),
    (
        "canvas.invite_to_group",
        {"group_id": "g1", "invitees": ["a@b.edu"]},
        [{"id": "gm3"}],
        "POST",
        "/groups/g1/invite",
        {"json": {"invitees": ["a@b.edu"]}},
        {"invitations": [{"id": "gm3"}]},
    ),
    (
        "canvas.reserve_time_slot",
        {"event_id": "ev5", "comments": "Office hours"},
        {"id": "ev6"},
        "POST",
        "/calendar_events/ev5/reservations",
        {"json": {"comments": "Office hours"}},
        {"event": {"id": "ev6"}},
    ),
    (
        "canvas.reserve_time_slot",
        {"event_id": "ev5", "participant_id": "7"},
        {"id": "ev6"},
        "POST",
        "/calendar_events/ev5/reservations/7",
        {"json": None},
        {"event": {"id": "ev6"}},
    ),
    (
        "canvas.list_appointment_groups",
        {"scope": "manageable", "context_codes": ["course_10"]},
        [{"id": "ag1"}],
        "GET",
        "/appointment_groups",
        {"params": {"scope": "manageable", "context_codes[]": ["course_10"]}},
        {"appointment_groups": [{"id": "ag1"}]},
    ),
    (
        "canvas.get_appointment_group",
        {"appointment_group_id": "ag1", "include": ["child_events"]},
        {"id": "ag1"},
        "GET",
        "/appointment_groups/ag1",
        {"params": {"include[]": ["child_events"]}},
        {"appointment_group": {"id": "ag1"}},
    ),
    (
        "canvas.create_appointment_group",
        {
            "context_codes": ["course_10"],
            "title": "Conferences",
            "participants_per_appointment": 1,
            "slots": [
                {"start_at": "2026-11-02T15:00:00Z", "end_at": "2026-11-02T15:15:00Z"}
            ],
        },
        {"id": "ag2"},
        "POST",
        "/appointment_groups",
        {
            "json": {
                "appointment_group": {
                    "title": "Conferences",
                    "participants_per_appointment": 1,
                    "context_codes": ["course_10"],
                    "new_appointments": {
                        "0": ["2026-11-02T15:00:00Z", "2026-11-02T15:15:00Z"]
                    },
                }
            }
        },
        {"appointment_group": {"id": "ag2"}},
    ),
    (
        "canvas.update_appointment_group",
        {"appointment_group_id": "ag2", "publish": True},
        {"id": "ag2"},
        "PUT",
        "/appointment_groups/ag2",
        {"json": {"appointment_group": {"publish": True}}},
        {"appointment_group": {"id": "ag2"}},
    ),
    (
        "canvas.delete_appointment_group",
        {"appointment_group_id": "ag2", "cancel_reason": "Sick"},
        {"id": "ag2"},
        "DELETE",
        "/appointment_groups/ag2",
        {"params": {"cancel_reason": "Sick"}},
        {"appointment_group": {"id": "ag2"}},
    ),
    (
        "canvas.list_appointment_group_users",
        {"appointment_group_id": "ag1", "registration_status": "registered"},
        [{"id": "7"}],
        "GET",
        "/appointment_groups/ag1/users",
        {"params": {"registration_status": "registered"}},
        {"users": [{"id": "7"}]},
    ),
    (
        "canvas.get_next_appointment",
        {"appointment_group_ids": ["ag1"]},
        [{"id": "ev6"}],
        "GET",
        "/appointment_groups/next_appointment",
        {"params": {"appointment_group_ids[]": ["ag1"]}},
        {"events": [{"id": "ev6"}]},
    ),
    (
        "canvas.get_unread_count",
        {},
        {"unread_count": "3"},
        "GET",
        "/conversations/unread_count",
        {},
        {"unread_count": "3"},
    ),
    (
        "canvas.batch_update_conversations",
        {"conversation_ids": [1, 2], "event": "archive"},
        {"id": "p4"},
        "PUT",
        "/conversations",
        {"json": {"conversation_ids": ["1", "2"], "event": "archive"}},
        {"progress": {"id": "p4"}},
    ),
    (
        "canvas.mark_all_conversations_read",
        {},
        {},
        "POST",
        "/conversations/mark_all_as_read",
        {},
        {"result": {}},
    ),
    (
        "canvas.add_conversation_recipients",
        {"conversation_id": "c1", "recipients": ["9"]},
        {"id": "c1"},
        "POST",
        "/conversations/c1/add_recipients",
        {"json": {"recipients": ["9"]}},
        {"conversation": {"id": "c1"}},
    ),
    (
        "canvas.remove_conversation_messages",
        {"conversation_id": "c1", "message_ids": [4]},
        {"id": "c1"},
        "POST",
        "/conversations/c1/remove_messages",
        {"json": {"remove": ["4"]}},
        {"conversation": {"id": "c1"}},
    ),
    (
        "canvas.find_recipients",
        {"search": "jo", "context": "course_10", "type": "user"},
        [{"id": "7"}],
        "GET",
        "/search/recipients",
        {"params": {"search": "jo", "context": "course_10", "type": "user"}},
        {"recipients": [{"id": "7"}]},
    ),
    (
        "canvas.list_planner_notes",
        {"context_codes": ["course_10"]},
        [{"id": "n1"}],
        "GET",
        "/planner_notes",
        {"params": {"context_codes[]": ["course_10"]}},
        {"notes": [{"id": "n1"}]},
    ),
    (
        "canvas.get_planner_note",
        {"note_id": "n1"},
        {"id": "n1"},
        "GET",
        "/planner_notes/n1",
        {},
        {"note": {"id": "n1"}},
    ),
    (
        "canvas.create_planner_note",
        {"title": "Read ch 3", "todo_date": "2026-11-03T00:00:00Z", "course_id": "10"},
        {"id": "n2"},
        "POST",
        "/planner_notes",
        {
            "json": {
                "title": "Read ch 3",
                "todo_date": "2026-11-03T00:00:00Z",
                "course_id": "10",
            }
        },
        {"note": {"id": "n2"}},
    ),
    (
        "canvas.update_planner_note",
        {"note_id": "n2", "details": "pp 40-60"},
        {"id": "n2"},
        "PUT",
        "/planner_notes/n2",
        {"json": {"details": "pp 40-60"}},
        {"note": {"id": "n2"}},
    ),
    (
        "canvas.delete_planner_note",
        {"note_id": "n2"},
        {"id": "n2"},
        "DELETE",
        "/planner_notes/n2",
        {},
        {"note": {"id": "n2"}},
    ),
    (
        "canvas.list_planner_overrides",
        {},
        [{"id": "po1"}],
        "GET",
        "/planner/overrides",
        {},
        {"overrides": [{"id": "po1"}]},
    ),
    (
        "canvas.create_planner_override",
        {"plannable_type": "assignment", "plannable_id": "5", "marked_complete": True},
        {"id": "po2"},
        "POST",
        "/planner/overrides",
        {
            "json": {
                "plannable_type": "assignment",
                "plannable_id": "5",
                "marked_complete": True,
            }
        },
        {"override": {"id": "po2"}},
    ),
    (
        "canvas.update_planner_override",
        {"override_id": "po2", "dismissed": True},
        {"id": "po2"},
        "PUT",
        "/planner/overrides/po2",
        {"json": {"dismissed": True}},
        {"override": {"id": "po2"}},
    ),
    (
        "canvas.delete_planner_override",
        {"override_id": "po2"},
        {"id": "po2"},
        "DELETE",
        "/planner/overrides/po2",
        {},
        {"override": {"id": "po2"}},
    ),
    (
        "canvas.list_favorite_courses",
        {},
        [{"id": "10"}],
        "GET",
        "/users/self/favorites/courses",
        {},
        {"courses": [{"id": "10"}]},
    ),
    (
        "canvas.add_favorite_course",
        {"course_id": "10"},
        {"context_id": "10"},
        "POST",
        "/users/self/favorites/courses/10",
        {},
        {"favorite": {"context_id": "10"}},
    ),
    (
        "canvas.remove_favorite_course",
        {"course_id": "10"},
        {"context_id": "10"},
        "DELETE",
        "/users/self/favorites/courses/10",
        {},
        {"favorite": {"context_id": "10"}},
    ),
    (
        "canvas.list_favorite_groups",
        {},
        [{"id": "g1"}],
        "GET",
        "/users/self/favorites/groups",
        {},
        {"groups": [{"id": "g1"}]},
    ),
    (
        "canvas.add_favorite_group",
        {"group_id": "g1"},
        {"context_id": "g1"},
        "POST",
        "/users/self/favorites/groups/g1",
        {},
        {"favorite": {"context_id": "g1"}},
    ),
    (
        "canvas.remove_favorite_group",
        {"group_id": "g1"},
        {"context_id": "g1"},
        "DELETE",
        "/users/self/favorites/groups/g1",
        {},
        {"favorite": {"context_id": "g1"}},
    ),
    (
        "canvas.list_bookmarks",
        {},
        [{"id": "b1"}],
        "GET",
        "/users/self/bookmarks",
        {},
        {"bookmarks": [{"id": "b1"}]},
    ),
    (
        "canvas.get_bookmark",
        {"bookmark_id": "b1"},
        {"id": "b1"},
        "GET",
        "/users/self/bookmarks/b1",
        {},
        {"bookmark": {"id": "b1"}},
    ),
    (
        "canvas.create_bookmark",
        {"name": "Bio", "url": "/courses/10"},
        {"id": "b2"},
        "POST",
        "/users/self/bookmarks",
        {"json": {"name": "Bio", "url": "/courses/10"}},
        {"bookmark": {"id": "b2"}},
    ),
    (
        "canvas.update_bookmark",
        {"bookmark_id": "b2", "position": 1},
        {"id": "b2"},
        "PUT",
        "/users/self/bookmarks/b2",
        {"json": {"position": 1}},
        {"bookmark": {"id": "b2"}},
    ),
    (
        "canvas.delete_bookmark",
        {"bookmark_id": "b2"},
        {},
        "DELETE",
        "/users/self/bookmarks/b2",
        {},
        {"bookmark": {}},
    ),
]


@pytest.mark.parametrize("case", COLLAB_CASES, ids=lambda c: c[0])
def test_group_scheduling_inbox_planner_capabilities(case):
    _check(case)


def test_appointment_slots_need_both_ends():
    session = fake_session([])
    with pytest.raises(ExecutionError) as exc:
        _adapter_with(session).execute(
            "canvas.create_appointment_group",
            {
                "context_codes": ["course_10"],
                "title": "x",
                "slots": [{"start_at": "2026-11-02T15:00:00Z"}],
            },
            _credentials(),
        )
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0


INSIGHT_CASES = [
    (
        "canvas.get_course_activity_analytics",
        {"course_id": "10"},
        [{"date": "2026-10-01", "views": 5}],
        "GET",
        "/courses/10/analytics/activity",
        {},
        {"analytics": [{"date": "2026-10-01", "views": 5}]},
    ),
    (
        "canvas.get_course_assignment_analytics",
        {"course_id": "10"},
        [{"assignment_id": "5"}],
        "GET",
        "/courses/10/analytics/assignments",
        {},
        {"analytics": [{"assignment_id": "5"}]},
    ),
    (
        "canvas.list_student_summaries",
        {"course_id": "10", "sort_column": "score"},
        [{"id": "7"}],
        "GET",
        "/courses/10/analytics/student_summaries",
        {"params": {"sort_column": "score"}},
        {"summaries": [{"id": "7"}]},
    ),
    (
        "canvas.get_student_activity_analytics",
        {"course_id": "10", "student_id": "7"},
        {"page_views": {}},
        "GET",
        "/courses/10/analytics/users/7/activity",
        {},
        {"analytics": {"page_views": {}}},
    ),
    (
        "canvas.get_student_assignment_analytics",
        {"course_id": "10", "student_id": "7"},
        [{"assignment_id": "5"}],
        "GET",
        "/courses/10/analytics/users/7/assignments",
        {},
        {"analytics": [{"assignment_id": "5"}]},
    ),
    (
        "canvas.get_student_messaging_analytics",
        {"course_id": "10", "student_id": "7"},
        {"2026-10-01": {"studentMessages": 1}},
        "GET",
        "/courses/10/analytics/users/7/communication",
        {},
        {"analytics": {"2026-10-01": {"studentMessages": 1}}},
    ),
    (
        "canvas.get_account_analytics",
        {"account_id": "1", "kind": "statistics"},
        {"courses": 4},
        "GET",
        "/accounts/1/analytics/current/statistics",
        {},
        {"analytics": {"courses": 4}},
    ),
    (
        "canvas.get_account_analytics",
        {"account_id": "1", "kind": "grades", "term_id": "t1"},
        {"0": 1},
        "GET",
        "/accounts/1/analytics/terms/t1/grades",
        {},
        {"analytics": {"0": 1}},
    ),
    (
        "canvas.list_course_conferences",
        {"course_id": "10"},
        {"conferences": [{"id": "wc1"}]},
        "GET",
        "/courses/10/conferences",
        {},
        {"conferences": [{"id": "wc1"}]},
    ),
    (
        "canvas.list_my_conferences",
        {"state": "live"},
        {"conferences": [{"id": "wc2"}]},
        "GET",
        "/conferences",
        {"params": {"state": "live"}},
        {"conferences": [{"id": "wc2"}]},
    ),
    (
        "canvas.list_course_collaborations",
        {"course_id": "10"},
        [{"id": "cb1"}],
        "GET",
        "/courses/10/collaborations",
        {},
        {"collaborations": [{"id": "cb1"}]},
    ),
    (
        "canvas.list_collaboration_members",
        {"collaboration_id": "cb1"},
        [{"id": "7"}],
        "GET",
        "/collaborations/cb1/members",
        {},
        {"members": [{"id": "7"}]},
    ),
    (
        "canvas.list_eportfolios",
        {"user_id": "self"},
        [{"id": "ep1"}],
        "GET",
        "/users/self/eportfolios",
        {},
        {"eportfolios": [{"id": "ep1"}]},
    ),
    (
        "canvas.get_eportfolio",
        {"eportfolio_id": "ep1"},
        {"id": "ep1"},
        "GET",
        "/eportfolios/ep1",
        {},
        {"eportfolio": {"id": "ep1"}},
    ),
    (
        "canvas.list_eportfolio_pages",
        {"eportfolio_id": "ep1"},
        [{"id": "epp1"}],
        "GET",
        "/eportfolios/ep1/pages",
        {},
        {"pages": [{"id": "epp1"}]},
    ),
    (
        "canvas.list_course_media_objects",
        {"course_id": "10", "exclude": ["sources"]},
        [{"media_id": "m_1"}],
        "GET",
        "/courses/10/media_objects",
        {"params": {"exclude[]": ["sources"]}},
        {"media_objects": [{"media_id": "m_1"}]},
    ),
    (
        "canvas.search_course_content",
        {"course_id": "10", "q": "photosynthesis", "filter": ["pages"]},
        {"results": [{"content_id": "p1"}]},
        "GET",
        "/courses/10/smartsearch",
        {"params": {"q": "photosynthesis", "filter[]": ["pages"]}},
        {"results": [{"content_id": "p1"}]},
    ),
]


@pytest.mark.parametrize("case", INSIGHT_CASES, ids=lambda c: c[0])
def test_analytics_and_tool_capabilities(case):
    _check(case)


class TestExternalTools:
    TOOL = {
        "id": "lt1",
        "name": "Turnitin",
        "consumer_key": "KEY",
        "shared_secret": "SECRET",
        "url": "https://lti.example/launch",
    }

    def test_list_scrubs_signing_credentials(self):
        result, call = _run(
            "canvas.list_external_tools",
            {"course_id": "10", "include_parents": True},
            [self.TOOL],
        )
        assert call.args == ("GET", f"{BASE}/courses/10/external_tools")
        assert call.kwargs["params"]["include_parents"] is True
        assert result["tools"] == [
            {"id": "lt1", "name": "Turnitin", "url": "https://lti.example/launch"}
        ]

    def test_get_scrubs_signing_credentials(self):
        result, call = _run(
            "canvas.get_external_tool", {"course_id": "10", "tool_id": "lt1"}, self.TOOL
        )
        assert call.args == ("GET", f"{BASE}/courses/10/external_tools/lt1")
        assert "consumer_key" not in result["tool"]
        assert "shared_secret" not in result["tool"]

    def test_delete_scrubs_signing_credentials(self):
        result, call = _run(
            "canvas.delete_external_tool",
            {"course_id": "10", "tool_id": "lt1"},
            self.TOOL,
        )
        assert call.args == ("DELETE", f"{BASE}/courses/10/external_tools/lt1")
        assert result["tool"]["id"] == "lt1"
        assert "consumer_key" not in result["tool"]


@pytest.mark.parametrize(
    "params",
    [
        {"account_id": "1", "kind": "users"},
        {"account_id": "1", "kind": "grades", "period": "../x"},
    ],
)
def test_account_analytics_rejects_unknown_routes(params):
    session = fake_session([])
    with pytest.raises(ExecutionError) as exc:
        _adapter_with(session).execute(
            "canvas.get_account_analytics", params, _credentials()
        )
    assert exc.value.code == BAD_REQUEST
    assert session.request.call_count == 0
