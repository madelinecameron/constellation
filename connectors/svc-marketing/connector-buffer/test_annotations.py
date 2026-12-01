"""Tests for the Buffer effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["organization", "channel"]


def test_organization_and_channel_ids_are_always_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "organization_id" in props:
            assert props["organization_id"].get("x-scope") == "organization", cap[
                "capability_id"
            ]
        if "channel_id" in props:
            assert props["channel_id"].get("x-scope") == "channel", cap["capability_id"]


def test_list_posts_scopes_channel_and_organization():
    assert _scopes("buffer.list_posts") == {
        "channel_id": "channel",
        "organization_id": "organization",
    }


def test_snippet_id_is_not_a_scope():
    assert _scopes("buffer.update_snippet") == {"organization_id": "organization"}


def test_create_post_channel_list_is_not_scoped():
    assert _scopes("buffer.create_post") == {}
    assert BY_ID["buffer.create_post"]["effect"] == "write"


def test_account_is_unscoped_and_search_is_not():
    assert BY_ID["buffer.get_account"].get("unscoped") is True
    assert not BY_ID["buffer.search_instagram_audio"].get("unscoped")


def test_deletes_and_full_draft_replacement_are_destructive():
    for cap_id in (
        "buffer.delete_post",
        "buffer.delete_content_item",
        "buffer.update_content_item_draft",
        "buffer.promote_content_item_draft",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_queue_changes_are_write():
    for cap_id in ("buffer.share_now", "buffer.move_to_top", "buffer.update_tag"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
