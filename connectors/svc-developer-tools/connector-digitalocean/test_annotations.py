"""Tests for the DigitalOcean effect and scope annotations."""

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


def test_domain_role_is_case_insensitive():
    assert [r["name"] for r in SCOPE_ROLES] == ["domain"]
    assert SCOPE_ROLES[0]["case_insensitive"] is True


def test_domain_name_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "domain_name" in props:
            assert props["domain_name"].get("x-scope") == "domain", cap["capability_id"]
    assert _scopes("digitalocean.domains.create") == {"name": "domain"}


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._DOMAIN


def test_cdn_custom_domain_is_not_a_scope():
    assert _scopes("digitalocean.cdn.create_endpoint") == {}


def test_account_and_catalogs_are_unscoped():
    for cap_id in (
        "digitalocean.get_account",
        "digitalocean.regions.list",
        "digitalocean.sizes.list",
        "digitalocean.kubernetes.get_options",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_log_search_is_not_unscoped():
    assert not BY_ID["digitalocean.insights.search_logs"].get("unscoped")
    assert BY_ID["digitalocean.insights.search_logs"]["effect"] == "read"


def test_destroys_and_overwrites_are_destructive():
    for cap_id in (
        "digitalocean.droplets.delete",
        "digitalocean.droplets.action",
        "digitalocean.droplets.destroy_with_all_resources",
        "digitalocean.firewalls.update",
        "digitalocean.databases.update_firewall_rules",
        "digitalocean.databases.reset_user_auth",
        "digitalocean.microvms.run_command",
        "digitalocean.domains.records.delete",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_creates_and_reversible_changes_are_write():
    for cap_id in (
        "digitalocean.droplets.create",
        "digitalocean.domains.records.create",
        "digitalocean.domains.records.update",
        "digitalocean.firewalls.add_rules",
        "digitalocean.microvms.pause",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_write_scoped_reads_are_read():
    assert BY_ID["digitalocean.functions.get_namespace"]["effect"] == "read"
    assert BY_ID["digitalocean.apps.propose"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
