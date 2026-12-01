"""Tests for the Statuspage effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["organization", "page"]


def test_page_id_is_always_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "page_id" in props:
            assert props["page_id"].get("x-scope") == "page", cap["capability_id"]


def test_team_member_is_a_target_not_a_scope():
    assert _scopes("statuspage.delete_user") == {"organization_id": "organization"}


def test_list_pages_is_not_unscoped():
    assert not BY_ID["statuspage.list_pages"].get("unscoped")
    assert _scopes("statuspage.list_pages") == {}


def test_deletes_and_access_replacements_are_destructive():
    for cap_id in (
        "statuspage.delete_incident",
        "statuspage.reset_metric_data",
        "statuspage.unsubscribe_subscribers",
        "statuspage.replace_page_access_user_components",
        "statuspage.update_user_permissions",
        "statuspage.create_postmortem",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_incident_updates_are_write():
    for cap_id in (
        "statuspage.create_incident",
        "statuspage.update_incident",
        "statuspage.update_component",
        "statuspage.publish_postmortem",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
