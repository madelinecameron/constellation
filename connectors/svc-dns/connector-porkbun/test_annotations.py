"""Tests for the Porkbun effect and scope annotations."""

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


def test_dns_tools_scope_domain_only():
    assert _scopes("porkbun.create_dns_record") == {"domain": "domain"}
    assert _scopes("porkbun.delete_dns_record") == {"domain": "domain"}
    assert _scopes("porkbun.list_domains") == {"domain": "domain"}


def test_update_auto_renew_is_not_scoped_because_it_takes_a_domain_list():
    assert _scopes("porkbun.update_auto_renew") == {}
    assert not BY_ID["porkbun.update_auto_renew"].get("unscoped")


def test_domains_being_bought_are_not_scopes():
    for cap_id in (
        "porkbun.register_domain",
        "porkbun.transfer_domain",
        "porkbun.buy_closeout",
        "porkbun.check_domain_availability",
    ):
        assert _scopes(cap_id) == {}, cap_id


def test_public_lookups_are_unscoped():
    for cap_id in ("porkbun.ping", "porkbun.get_tld_pricing", "porkbun.check_domains"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    for cap_id in ("porkbun.search_closeouts", "porkbun.search_aftermarket"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_charges_and_overwrites_are_destructive():
    for cap_id in (
        "porkbun.register_domain",
        "porkbun.renew_domain",
        "porkbun.topup_account",
        "porkbun.create_hosting",
        "porkbun.update_domain_nameservers",
        "porkbun.update_dns_records_by_type",
        "porkbun.deploy_hosting_files",
        "porkbun.restore_dns",
        "porkbun.rotate_webhook_secret",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_record_changes_are_write():
    for cap_id in (
        "porkbun.create_dns_record",
        "porkbun.update_dns_record",
        "porkbun.update_auto_renew",
        "porkbun.cloudflare_set_proxy",
        "porkbun.create_crypto_topup",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
