"""Tests for the LastPass effect annotations."""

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


def test_one_enterprise_account_has_no_scope_roles():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_user_and_group_are_targets_not_scopes():
    assert BY_ID["lastpass.add_user_to_group"]["effect"] == "write"
    assert _scopes("lastpass.add_user_to_group") == {}


def test_access_removals_are_destructive():
    for cap_id in (
        "lastpass.delete_user",
        "lastpass.remove_user_from_group",
        "lastpass.disable_mfa",
        "lastpass.destroy_user_sessions",
        "lastpass.require_password_change",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_user_changes_are_writes():
    for cap_id in ("lastpass.disable_user", "lastpass.enable_user", "lastpass.update_user"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
