"""Tests for the Trakt effect annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def _effects(effect):
    return {cid for cid, cap in BY_ID.items() if cap["effect"] == effect}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    assert list(ANNOTATIONS) == sorted(ANNOTATIONS)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_no_scope_roles_and_no_scoped_params():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_identity_and_static_catalogs_are_unscoped():
    for cap_id in ("trakt.get_me", "trakt.list_genres", "trakt.list_networks"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_and_history_are_not_unscoped():
    for cap_id in ("trakt.search", "trakt.list_history", "trakt.list_chart"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_removals_blocks_and_sync_undo_are_destructive():
    for cap_id in (
        "trakt.remove_from_history",
        "trakt.delete_list",
        "trakt.block_user",
        "trakt.undo_data_sync",
        "trakt.disconnect_plex",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_toggles_are_write():
    for cap_id in (
        "trakt.follow_user",
        "trakt.unfollow_user",
        "trakt.unblock_user",
        "trakt.like_list",
        "trakt.unlike_list",
        "trakt.hide_items",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
