"""Tests for the Outlook Calendar effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["calendar", "owner", "group"]


def test_place_params_are_scoped():
    roles = {"calendar_id": "calendar", "user_id": "owner", "group_id": "group"}
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for arg, role in roles.items():
            if arg in props:
                assert props[arg].get("x-scope") == role, (cap["capability_id"], arg)


def test_calendar_id_is_required_where_scoped():
    for cap in CAPABILITIES:
        schema = cap["parameter_schema"]
        if "calendar_id" in schema.get("properties", {}):
            assert "calendar_id" in schema.get("required", []), cap["capability_id"]


def test_shared_event_scopes_owner_and_calendar():
    assert _scopes("outlook_calendar.create_shared_event") == {
        "user_id": "owner",
        "calendar_id": "calendar",
    }
    assert _scopes("outlook_calendar.get_shared_event") == {"user_id": "owner"}


def test_share_recipient_is_not_a_scope():
    assert _scopes("outlook_calendar.create_calendar_permission") == {
        "calendar_id": "calendar"
    }


def test_static_lists_and_own_profile_are_unscoped():
    for cap_id in (
        "outlook_calendar.get_me",
        "outlook_calendar.list_time_zones",
        "outlook_calendar.list_supported_languages",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_free_busy_lookup_is_not_unscoped():
    assert not BY_ID["outlook_calendar.get_schedule"].get("unscoped")
    assert _scopes("outlook_calendar.get_schedule") == {}


def test_deletes_cancels_and_unsharing_are_destructive():
    for cap_id in (
        "outlook_calendar.cancel_event",
        "outlook_calendar.cancel_shared_event",
        "outlook_calendar.permanent_delete_event",
        "outlook_calendar.delete_calendar",
        "outlook_calendar.delete_calendar_permission",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    for cap_id in ("outlook_calendar.update_event", "outlook_calendar.respond_event"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
