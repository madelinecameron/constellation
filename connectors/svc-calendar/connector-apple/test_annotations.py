"""Tests for the Apple Calendar effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from clawband_connector.servicer import ConnectorServicer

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


def test_calendar_url_is_always_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "calendar_url" in props:
            assert props["calendar_url"].get("x-scope") == "calendar", cap[
                "capability_id"
            ]


def test_move_event_scopes_the_destination():
    assert _scopes("apple_calendar.move_event") == {
        "destination_calendar_url": "calendar"
    }


def test_sharees_are_not_scopes():
    assert _scopes("apple_calendar.share_calendar") == {"calendar_url": "calendar"}
    assert _scopes("apple_calendar.unshare_calendar") == {"calendar_url": "calendar"}


def test_principal_is_unscoped():
    assert BY_ID["apple_calendar.get_principal"].get("unscoped") is True


def test_search_events_is_not_unscoped():
    assert not BY_ID["apple_calendar.search_events"].get("unscoped")


def test_deletes_and_revocations_are_destructive():
    for cap_id in (
        "apple_calendar.delete_calendar",
        "apple_calendar.delete_event",
        "apple_calendar.unshare_calendar",
        "apple_calendar.unpublish_calendar",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    assert BY_ID["apple_calendar.create_event"]["effect"] == "write"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
