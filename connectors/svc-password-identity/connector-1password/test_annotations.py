"""Tests for the 1Password Connect effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["vault"]
    assert SCOPE_ROLES[0]["case_insensitive"] is False


def test_vault_id_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "vault_id" in props:
            assert props["vault_id"].get("x-scope") == "vault", cap["capability_id"]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._VAULT_ID_PROP


def test_item_id_is_a_target_not_a_scope():
    assert _scopes("one_password.get_item") == {"vault_id": "vault"}
    assert _scopes("one_password.delete_item") == {"vault_id": "vault"}


def test_server_health_is_unscoped():
    for cap_id in ("one_password.health", "one_password.get_server_health"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_vault_listing_and_activity_are_not_unscoped():
    for cap_id in ("one_password.list_vaults", "one_password.list_activity"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id
        assert _scopes(cap_id) == {}


def test_item_overwrites_are_destructive():
    for cap_id in (
        "one_password.update_item",
        "one_password.patch_item",
        "one_password.delete_item",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    assert BY_ID["one_password.create_item"]["effect"] == "write"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
