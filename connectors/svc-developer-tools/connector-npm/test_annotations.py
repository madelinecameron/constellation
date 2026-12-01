"""Tests for the npm Registry effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["account", "package"]


def test_package_name_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "package_name" in props:
            assert props["package_name"].get("x-scope") == "package", cap[
                "capability_id"
            ]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._PACKAGE_NAME
    assert "x-scope" not in capabilities._ORG_NAME


def test_org_tools_scope_org_name():
    assert _scopes("npm.list_org_members") == {"org_name": "account"}
    assert _scopes("npm.list_user_packages") == {"username": "account"}


def test_grantee_team_is_not_a_scope():
    for cap_id in ("npm.grant_package_access", "npm.revoke_package_access"):
        assert _scopes(cap_id) == {"package_name": "package"}


def test_member_to_remove_is_not_a_scope():
    assert _scopes("npm.remove_org_member") == {"org_name": "account"}
    assert _scopes("npm.remove_maintainer") == {"package_name": "package"}


def test_whoami_and_ping_are_unscoped():
    for cap_id in (
        "npm.whoami",
        "npm.ping",
        "npm.list_registry_keys",
        "npm.get_profile",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    assert not BY_ID["npm.search"].get("unscoped")
    assert _scopes("npm.search") == {}


def test_unpublish_and_revocations_are_destructive():
    for cap_id in (
        "npm.unpublish_version",
        "npm.unpublish_package",
        "npm.revoke_token",
        "npm.revoke_package_access",
        "npm.remove_maintainer",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "npm.star_package",
        "npm.unstar_package",
        "npm.set_dist_tag",
        "npm.deprecate_version",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
