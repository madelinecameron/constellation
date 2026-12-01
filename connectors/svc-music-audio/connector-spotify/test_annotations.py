"""Tests for the Spotify effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["playlist"]
    assert not SCOPE_ROLES[0]["case_insensitive"]


def test_playlist_id_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "playlist_id" in props:
            assert props["playlist_id"].get("x-scope") == "playlist", cap["capability_id"]
    assert _scopes("spotify.add_to_playlist") == {"playlist_id": "playlist"}


def test_devices_and_followed_users_are_not_scopes():
    assert _scopes("spotify.transfer_playback") == {}
    assert _scopes("spotify.follow") == {}


def test_catalog_and_own_profile_are_unscoped():
    for cap_id in (
        "spotify.get_me",
        "spotify.get_track",
        "spotify.get_album",
        "spotify.get_artist_albums",
        "spotify.get_show_episodes",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_and_library_are_not_unscoped():
    for cap_id in ("spotify.search", "spotify.get_saved_tracks", "spotify.get_playlists"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_removals_and_replacements_are_destructive():
    for cap_id in (
        "spotify.remove_from_playlist",
        "spotify.replace_playlist_items",
        "spotify.remove_saved_tracks",
        "spotify.remove_from_library",
        "spotify.unfollow_playlist",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_playback_and_reversible_changes_are_write():
    for cap_id in (
        "spotify.play",
        "spotify.set_volume",
        "spotify.add_to_playlist",
        "spotify.save_tracks",
        "spotify.unfollow",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
