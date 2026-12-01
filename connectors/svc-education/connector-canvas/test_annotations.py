"""Tests for the Canvas effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["account", "course"]


def test_course_and_account_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "course_id" in props:
            assert props["course_id"].get("x-scope") == "course", cap["capability_id"]
        if "account_id" in props:
            assert props["account_id"].get("x-scope") == "account", cap["capability_id"]


def test_copy_and_crosslist_scope_both_courses():
    assert _scopes("canvas.copy_course_content") == {
        "course_id": "course",
        "source_course_id": "course",
    }
    assert _scopes("canvas.crosslist_section") == {
        "course_id": "course",
        "new_course_id": "course",
    }


def test_enrolled_user_is_not_a_scope():
    assert _scopes("canvas.enroll_user") == {"course_id": "course"}
    assert _scopes("canvas.add_account_admin") == {"account_id": "account"}


def test_only_self_is_unscoped():
    unscoped = {c["capability_id"] for c in CAPABILITIES if c.get("unscoped")}
    assert unscoped == {"canvas.get_self"}
    assert not BY_ID["canvas.search_course_catalog"].get("unscoped")


def test_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "canvas.delete_course",
        "canvas.update_course",
        "canvas.reset_course_content",
        "canvas.remove_enrollment",
        "canvas.sync_blueprint",
        "canvas.batch_update_conversations",
        "canvas.copy_file_to_folder",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_grading_and_posting_are_write():
    for cap_id in (
        "canvas.grade_submission",
        "canvas.create_announcement",
        "canvas.create_conversation",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
