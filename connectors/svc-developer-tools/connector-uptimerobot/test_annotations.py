"""Tests for the UptimeRobot effect annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_no_scope_roles_or_scoped_params():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        for prop in cap["parameter_schema"].get("properties", {}).values():
            assert "x-scope" not in prop, cap["capability_id"]


def test_reads_are_get_tools():
    for cap in CAPABILITIES:
        is_get = cap["capability_id"].startswith("uptimerobot.get_")
        assert (cap["effect"] == "read") is is_get, cap["capability_id"]


def test_account_profile_is_unscoped():
    for cap_id in ("uptimerobot.get_account_details", "uptimerobot.get_user"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["uptimerobot.get_monitors_v3"].get("unscoped")


def test_irreversible_changes_are_destructive():
    for cap_id in (
        "uptimerobot.reset_monitor",
        "uptimerobot.bulk_edit_monitors",
        "uptimerobot.delete_tag",
        "uptimerobot.delete_integration",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    for cap_id in ("uptimerobot.pause_monitor", "uptimerobot.edit_monitor_v3"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
