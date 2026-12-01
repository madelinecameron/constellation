"""Tests for the Netlify effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["team", "site", "dns_zone"]


def test_site_and_team_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "site_id" in props:
            assert props["site_id"].get("x-scope") == "site", cap["capability_id"]
        for name in ("account_id", "account_slug"):
            if name in props:
                assert props[name].get("x-scope") == "team", cap["capability_id"]


def test_member_to_add_or_remove_is_not_a_scope():
    assert _scopes("netlify.members.add") == {"account_slug": "team"}
    assert _scopes("netlify.members.remove") == {"account_slug": "team"}


def test_zone_transfer_pins_both_teams_but_not_the_recipient():
    assert _scopes("netlify.dns_zones.transfer") == {
        "zone_id": "dns_zone",
        "account_id": "team",
        "transfer_account_id": "team",
    }


def test_static_catalogs_are_unscoped():
    for cap_id in (
        "netlify.get_user",
        "netlify.accounts.list_types",
        "netlify.ai_gateway.list_providers",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["netlify.sites.list"].get("unscoped")


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_reversible_changes_are_write():
    for cap_id in (
        "netlify.deploys.restore",
        "netlify.deploys.lock",
        "netlify.sites.disable",
        "netlify.env.set_var_value",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_data_loss_and_billing_are_destructive():
    for cap_id in (
        "netlify.sites.delete",
        "netlify.members.remove",
        "netlify.env.update_var",
        "netlify.dns_zones.transfer",
        "netlify.database.restore_snapshot",
        "netlify.database.run_migrations",
        "netlify.accounts.create",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
