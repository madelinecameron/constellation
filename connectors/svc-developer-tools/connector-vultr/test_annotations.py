"""Tests for the Vultr effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["domain"]
    assert SCOPE_ROLES[0]["case_insensitive"] is True


def test_dns_domain_is_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "_dns_" in cap["capability_id"] and "domain" in props:
            assert props["domain"].get("x-scope") == "domain", cap["capability_id"]


def test_dns_record_id_and_cdn_vanity_domain_are_not_scopes():
    assert _scopes("vultr.delete_dns_record") == {"domain": "domain"}
    assert _scopes("vultr.create_cdn_pull_zone") == {}


def test_catalogs_are_unscoped():
    for cap_id in ("vultr.list_regions", "vultr.list_plans", "vultr.list_os"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["vultr.list_instances"].get("unscoped")


def test_wipes_and_revocations_are_destructive():
    for cap_id in (
        "vultr.delete_instance",
        "vultr.reinstall_instance",
        "vultr.restore_instance",
        "vultr.regenerate_object_storage_keys",
        "vultr.purge_cdn_pull_zone",
        "vultr.detach_role_policy",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    for cap_id in ("vultr.halt_instance", "vultr.detach_block"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
