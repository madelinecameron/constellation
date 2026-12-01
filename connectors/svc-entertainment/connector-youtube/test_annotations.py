"""Tests for the YouTube effect annotations."""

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


def test_no_scope_roles_or_scoped_params():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_channel_to_subscribe_or_ban_is_not_a_scope():
    for cap_id in ("youtube.subscribe", "youtube.ban_live_chat_user"):
        assert _scopes(cap_id) == {}, cap_id
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_static_catalogs_are_unscoped():
    for cap_id in (
        "youtube.list_video_categories",
        "youtube.list_video_abuse_report_reasons",
        "youtube.list_i18n_languages",
        "youtube.list_i18n_regions",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    assert not BY_ID["youtube.search"].get("unscoped")
    assert BY_ID["youtube.search"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_deletes_and_irreversible_changes_are_destructive():
    for cap_id in (
        "youtube.delete_video",
        "youtube.replace_caption",
        "youtube.transition_live_broadcast",
        "youtube.remove_live_chat_moderator",
        "youtube.set_comment_moderation_status",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
