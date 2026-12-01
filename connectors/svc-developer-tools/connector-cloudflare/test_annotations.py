"""Tests for the Cloudflare effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["account", "zone"]


ACCOUNT_WIDE_ZONE_FILTERS = {"cloudflare.workers.list_domains"}


def test_account_and_zone_ids_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "account_id" in props:
            assert props["account_id"].get("x-scope") == "account", cap["capability_id"]
        if "zone_id" in props and cap["capability_id"] not in ACCOUNT_WIDE_ZONE_FILTERS:
            assert props["zone_id"].get("x-scope") == "zone", cap["capability_id"]


def test_optional_zone_filter_on_account_listing_is_not_a_scope():
    assert _scopes("cloudflare.workers.list_domains") == {"account_id": "account"}


def test_dns_record_scopes_only_the_zone():
    assert _scopes("cloudflare.dns.create_record") == {"zone_id": "zone"}


def test_member_and_delegated_accounts_are_not_scopes():
    assert _scopes("cloudflare.addressing.add_address_map_account") == {
        "account_id": "account"
    }
    assert _scopes("cloudflare.addressing.create_delegation") == {
        "account_id": "account"
    }


def test_origin_certificates_scope_the_filter_zone():
    assert _scopes("cloudflare.ssl.list_origin_certificates") == {
        "filter_zone_id": "zone"
    }


def test_public_data_and_own_profile_are_unscoped():
    for cap_id in (
        "cloudflare.ips.list",
        "cloudflare.verify_token",
        "cloudflare.user.get",
        "cloudflare.radar.get_tcp_resets_timeouts_summary",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["cloudflare.zones.list"].get("unscoped")


def test_purges_replacements_and_charges_are_destructive():
    for cap_id in (
        "cloudflare.dns.delete_record",
        "cloudflare.dns.overwrite_record",
        "cloudflare.zones.purge_cache",
        "cloudflare.d1.query",
        "cloudflare.registrar.create_registration",
        "cloudflare.shares.update_recipients",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    for cap_id in ("cloudflare.dns.create_record", "cloudflare.dns.update_record"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_rendering_is_read():
    assert BY_ID["cloudflare.browser.render_markdown"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
