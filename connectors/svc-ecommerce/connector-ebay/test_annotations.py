"""Tests for the eBay effect and scope annotations."""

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


def test_no_scope_roles():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_marketplace_metadata_is_unscoped():
    for cap_id in (
        "ebay.get_me",
        "ebay.get_marketplace_currencies",
        "ebay.get_taxonomy_item_aspects",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    for cap_id in ("ebay.browse_search", "ebay.search_returns"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_refunds_cancellations_and_full_replacements_are_destructive():
    for cap_id in (
        "ebay.issue_refund",
        "ebay.issue_return_refund",
        "ebay.accept_payment_dispute",
        "ebay.create_cancellation",
        "ebay.end_campaign",
        "ebay.withdraw_offer",
        "ebay.create_or_update_inventory_item",
        "ebay.update_offer",
        "ebay.bulk_delete_ads_by_listing_id",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_listing_and_campaign_changes_are_write():
    for cap_id in (
        "ebay.create_offer",
        "ebay.publish_offer",
        "ebay.pause_campaign",
        "ebay.send_message",
        "ebay.create_fulfillment_policy",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_reads_are_read():
    for cap_id in ("ebay.suggest_budget", "ebay.get_email_report", "ebay.translate"):
        assert BY_ID[cap_id]["effect"] == "read", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
