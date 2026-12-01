"""Tests for the Tailscale effect and scope annotations."""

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


def test_tailnet_comes_from_the_credential_so_there_are_no_roles():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_user_target_is_not_a_scope():
    assert _scopes("tailscale.delete_user") == {}


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_deletes_revocations_and_replacements_are_destructive():
    for cap_id in (
        "tailscale.delete_device",
        "tailscale.expire_device_key",
        "tailscale.revoke_key",
        "tailscale.update_acl",
        "tailscale.set_device_tags",
        "tailscale.set_split_dns",
        "tailscale.rotate_webhook_secret",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "tailscale.authorize_device",
        "tailscale.suspend_user",
        "tailscale.restore_user",
        "tailscale.set_device_name",
        "tailscale.update_tailnet_settings",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
