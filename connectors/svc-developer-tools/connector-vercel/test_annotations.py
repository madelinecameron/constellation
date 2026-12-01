"""Tests for the Vercel effect and scope annotations."""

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
    by_name = {r["name"]: r for r in SCOPE_ROLES}
    assert set(by_name) == {"project", "domain"}
    assert by_name["project"]["case_insensitive"] is False
    assert by_name["domain"]["case_insensitive"] is True


def test_project_id_is_always_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "project_id" in props:
            assert props["project_id"].get("x-scope") == "project", cap["capability_id"]


def test_deployments_create_scopes_project_and_name():
    assert _scopes("vercel.deployments.create") == {"project": "project", "name": "project"}


def test_domains_move_scopes_both_projects():
    assert _scopes("vercel.domains.move") == {
        "domain": "domain",
        "project_id": "project",
        "target_project_id": "project",
    }


def test_dns_records_scope_domain_but_not_record_name():
    assert _scopes("vercel.dns_records.create") == {"domain": "domain"}


def test_firewall_bypass_domain_is_a_target():
    assert _scopes("vercel.firewall.add_bypass") == {"project_id": "project"}


def test_team_id_is_never_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "team_id" in props:
            assert "x-scope" not in props["team_id"], cap["capability_id"]


def test_registrar_lookups_are_unscoped():
    for cap_id in ("vercel.registrar.get_availability", "vercel.registrar.get_price"):
        assert BY_ID[cap_id].get("unscoped") is True
        assert _scopes(cap_id) == {}


def test_search_and_team_lists_are_not_unscoped():
    for cap_id in ("vercel.projects.list", "vercel.teams.list", "vercel.ci.search_logs"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_money_and_overwrites_are_destructive():
    for cap_id in (
        "vercel.registrar.buy",
        "vercel.registrar.renew",
        "vercel.billing.buy_credits",
        "vercel.dns_records.replace",
        "vercel.envvars.update",
        "vercel.deployments.cancel",
        "vercel.apex_domains.move_out",
        "vercel.kms.create_signing_key",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_creates_and_releases_are_write():
    for cap_id in (
        "vercel.projects.create",
        "vercel.projects.promote",
        "vercel.deployments.create",
        "vercel.aliases.assign",
        "vercel.edge_cache.invalidate_by_tags",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert not BY_ID[cap_id].get("destructive"), cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
