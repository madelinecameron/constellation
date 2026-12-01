"""Tests for the Mastodon effect annotations."""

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


def test_no_scope_roles_or_scoped_args():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_accounts_acted_on_are_not_scopes():
    for cap_id in ("mastodon.follow", "mastodon.block", "mastodon.list_followers"):
        assert "account_id" not in _scopes(cap_id), cap_id


def test_instance_metadata_and_own_profile_are_unscoped():
    for cap_id in (
        "mastodon.get_instance",
        "mastodon.list_custom_emojis",
        "mastodon.verify_credentials",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_and_timelines_are_not_unscoped():
    for cap_id in (
        "mastodon.search",
        "mastodon.search_accounts",
        "mastodon.read_public_timeline",
        "mastodon.trending_statuses",
        "mastodon.read_notifications",
    ):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletions_and_lost_relationships_are_destructive():
    for cap_id in (
        "mastodon.delete_status",
        "mastodon.clear_notifications",
        "mastodon.remove_from_followers",
        "mastodon.block",
        "mastodon.block_domain",
        "mastodon.update_filter",
        "mastodon.cancel_scheduled_status",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_posts_and_toggles_are_write():
    for cap_id in (
        "mastodon.post_status",
        "mastodon.edit_status",
        "mastodon.favourite_status",
        "mastodon.unfavourite",
        "mastodon.follow",
        "mastodon.unfollow",
        "mastodon.unblock",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
