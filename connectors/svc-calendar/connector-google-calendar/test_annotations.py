"""Tests for the Google Calendar effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["calendar"]


def test_calendar_id_is_always_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "calendar_id" in props:
            assert props["calendar_id"].get("x-scope") == "calendar", cap[
                "capability_id"
            ]


def test_calendar_id_is_required_where_scoped():
    for cap in CAPABILITIES:
        schema = cap["parameter_schema"]
        if "calendar_id" in schema.get("properties", {}):
            assert "calendar_id" in schema.get("required", []), cap["capability_id"]


def test_move_event_scopes_both_calendars():
    assert _scopes("google_calendar.move_event") == {
        "calendar_id": "calendar",
        "destination_calendar_id": "calendar",
    }


def test_new_owner_is_not_a_scope():
    assert _scopes("google_calendar.transfer_calendar_ownership") == {
        "calendar_id": "calendar"
    }


def test_settings_and_colors_are_unscoped():
    for cap_id in (
        "google_calendar.list_colors",
        "google_calendar.list_settings",
        "google_calendar.get_setting",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_free_busy_is_not_unscoped():
    assert not BY_ID["google_calendar.free_busy"].get("unscoped")
    assert _scopes("google_calendar.free_busy") == {}


def test_deletes_and_revocations_are_destructive():
    for cap_id in (
        "google_calendar.delete_event",
        "google_calendar.clear_calendar",
        "google_calendar.transfer_calendar_ownership",
        "google_calendar.delete_acl_rule",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    assert BY_ID["google_calendar.create_event"]["effect"] == "write"
    assert BY_ID["google_calendar.unsubscribe_calendar"]["effect"] == "write"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
