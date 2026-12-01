"""Tests for the OpsGenie effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["team"]


def test_team_tools_scope_team_id():
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        props = cap["parameter_schema"].get("properties", {})
        if (
            cid.startswith(("opsgenie.teams.", "opsgenie.policies."))
            and "team_id" in props
        ):
            assert props["team_id"].get("x-scope") == "team", cid


def test_integrations_list_takes_team_id_or_name():
    assert _scopes("opsgenie.integrations.list") == {
        "team_id": "team",
        "team_name": "team",
    }


def test_members_and_alert_teams_are_not_scopes():
    assert _scopes("opsgenie.teams.add_member") == {"team_id": "team"}
    assert _scopes("opsgenie.teams.remove_member") == {"team_id": "team"}
    assert _scopes("opsgenie.alerts.add_team") == {}


def test_account_is_unscoped():
    assert BY_ID["opsgenie.get_account"].get("unscoped") is True


def test_search_is_not_unscoped():
    assert not BY_ID["opsgenie.deployments.search"].get("unscoped")


def test_deletes_and_resetting_replacements_are_destructive():
    for cap_id in (
        "opsgenie.alerts.delete",
        "opsgenie.teams.remove_member",
        "opsgenie.integrations.update",
        "opsgenie.integrations.update_actions",
        "opsgenie.users.copy_notification_rules",
        "opsgenie.maintenance.cancel",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    for cap_id in ("opsgenie.alerts.acknowledge", "opsgenie.alerts.close"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
