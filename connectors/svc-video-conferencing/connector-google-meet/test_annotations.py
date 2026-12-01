"""Tests for the Google Meet effect and scope annotations."""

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


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["space", "calendar"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_space_name_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "space_name" in props:
            assert props["space_name"].get("x-scope") == "space", cap["capability_id"]


def test_shared_space_name_fragment_is_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._SPACE_NAME


def test_calendar_id_is_scoped():
    for cap_id in ("google_meet.create_meeting", "google_meet.add_meet_to_event"):
        assert _scopes(cap_id) == {"calendar_id": "calendar"}
        assert "calendar_id" in BY_ID[cap_id]["parameter_schema"]["required"]


def test_member_email_is_not_a_scope():
    assert _scopes("google_meet.create_space_member") == {"space_name": "space"}


def test_nothing_is_unscoped():
    assert not any(cap.get("unscoped") for cap in CAPABILITIES)


def test_removals_and_overwrites_are_destructive():
    for cap_id in (
        "google_meet.delete_space_member",
        "google_meet.end_active_conference",
        "google_meet.add_meet_to_event",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_role_changes_are_write():
    for cap_id in (
        "google_meet.update_space",
        "google_meet.update_space_member",
        "google_meet.batch_update_space_members",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
