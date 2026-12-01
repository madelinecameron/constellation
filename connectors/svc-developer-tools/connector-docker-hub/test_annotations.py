"""Tests for the Docker Hub effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["namespace", "repository"]


def test_namespace_and_repository_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name, role in (
            ("namespace", "namespace"),
            ("org_name", "namespace"),
            ("repository_name", "repository"),
        ):
            if name in props:
                assert props[name].get("x-scope") == role, cap["capability_id"]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._NAMESPACE
    assert "x-scope" not in capabilities._REPOSITORY_NAME


def test_get_repository_is_scoped():
    assert _scopes("docker_hub.get_repository") == {
        "namespace": "namespace",
        "repository_name": "repository",
    }


def test_member_to_remove_is_not_a_scope():
    assert _scopes("docker_hub.remove_org_member") == {"org_name": "namespace"}
    assert _scopes("docker_hub.add_team_member") == {"org_name": "namespace"}


def test_whoami_is_unscoped():
    assert BY_ID["docker_hub.whoami"].get("unscoped") is True


def test_search_is_not_unscoped():
    assert not BY_ID["docker_hub.search_repositories"].get("unscoped")
    assert _scopes("docker_hub.search_repositories") == {}


def test_deletes_and_revocations_are_destructive():
    for cap_id in (
        "docker_hub.delete_repository",
        "docker_hub.delete_tag",
        "docker_hub.remove_org_member",
        "docker_hub.cancel_org_invite",
        "docker_hub.delete_org_access_token",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "docker_hub.set_repository_visibility",
        "docker_hub.update_personal_access_token",
        "docker_hub.add_team_member",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
