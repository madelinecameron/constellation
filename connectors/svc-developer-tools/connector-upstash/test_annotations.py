"""Tests for the Upstash effect and scope annotations."""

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


def test_no_roles_and_no_scopes():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]


def test_qstash_ip_list_is_unscoped():
    assert BY_ID["upstash.list_qstash_ipv4"].get("unscoped") is True
    assert not BY_ID["upstash.list_audit_logs"].get("unscoped")


def test_rotations_transfers_and_restores_are_destructive():
    for cap_id in (
        "upstash.delete_database",
        "upstash.reset_database_password",
        "upstash.rotate_qstash_token",
        "upstash.restore_database_backup",
        "upstash.transfer_vector_index",
        "upstash.move_to_team",
        "upstash.remove_team_member",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_settings_toggles_are_write():
    for cap_id in (
        "upstash.rename_database",
        "upstash.enable_eviction",
        "upstash.disable_daily_backup",
        "upstash.change_database_plan",
        "upstash.add_team_member",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
