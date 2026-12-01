"""Tests for the PyPI effect and scope annotations."""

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


def test_project_role_is_case_insensitive():
    assert [r["name"] for r in SCOPE_ROLES] == ["project"]
    assert SCOPE_ROLES[0]["case_insensitive"] is True


def test_project_name_is_always_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "project_name" in props:
            assert props["project_name"].get("x-scope") == "project", cap[
                "capability_id"
            ]


def test_user_lookup_is_not_scoped():
    assert _scopes("pypi.list_user_projects") == {}
    assert not BY_ID["pypi.list_user_projects"].get("unscoped")


def test_registry_metadata_is_unscoped_and_search_is_not():
    for cap_id in (
        "pypi.list_classifiers",
        "pypi.get_index_stats",
        "pypi.get_last_serial",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["pypi.search_xmlrpc"].get("unscoped")
    assert not BY_ID["pypi.list_changelog_since_serial"].get("unscoped")


def test_release_effects():
    assert BY_ID["pypi.delete_release"]["effect"] == "destructive"
    for cap_id in ("pypi.yank_release", "pypi.unyank_release", "pypi.upload_release"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
