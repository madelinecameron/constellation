"""Tests for the PagerDuty effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def _effects(effect):
    return {cid for cid, cap in BY_ID.items() if cap["effect"] == effect}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    assert list(ANNOTATIONS) == sorted(ANNOTATIONS)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["service", "team"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


NEW_OWNER_TEAM = {
    "pagerduty.business_services.update",
    "pagerduty.incident_workflows.update",
    "pagerduty.event_orchestrations.update",
    "pagerduty.event_enrichments.update",
}


def test_service_and_team_params_are_scoped():
    for cap_id, cap in BY_ID.items():
        props = cap["parameter_schema"].get("properties", {})
        if "service_id" in props and cap_id != "pagerduty.status_pages.get_service":
            assert props["service_id"].get("x-scope") == "service", cap_id
        if "team_id" in props and cap_id not in NEW_OWNER_TEAM:
            assert props["team_id"].get("x-scope") == "team", cap_id


def test_new_owner_team_on_update_is_not_a_scope():
    for cap_id in NEW_OWNER_TEAM:
        assert _scopes(cap_id) == {}, cap_id
    assert _scopes("pagerduty.business_services.create") == {"team_id": "team"}


def test_status_page_service_is_not_a_technical_service():
    assert _scopes("pagerduty.status_pages.get_service") == {}


def test_members_and_reassignment_teams_are_targets():
    assert _scopes("pagerduty.teams.add_user") == {"team_id": "team"}
    assert _scopes("pagerduty.teams.delete") == {"team_id": "team"}


def test_unscoped_tools():
    assert BY_ID["pagerduty.get_current_user"].get("unscoped") is True
    assert BY_ID["pagerduty.vendors.list"].get("unscoped") is True
    assert not BY_ID["pagerduty.incidents.list"].get("unscoped")
    assert _scopes("pagerduty.incidents.list") == {}


def test_merges_replacements_and_key_rotation_are_destructive():
    for cap_id in (
        "pagerduty.incidents.merge",
        "pagerduty.schedules.update",
        "pagerduty.event_orchestrations.update_router",
        "pagerduty.users.regenerate_private_url_key",
        "pagerduty.services.delete",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_incident_handling_is_write():
    for cap_id in (
        "pagerduty.incidents.create",
        "pagerduty.incidents.update",
        "pagerduty.incidents.snooze",
        "pagerduty.teams.unsubscribe",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id
