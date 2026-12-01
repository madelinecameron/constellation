"""Tests for the Bluesky effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["conversation"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_convo_id_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "convoId" in props:
            scope = props["convoId"].get("x-scope")
            assert scope == "conversation", cap["capability_id"]


def test_member_and_actor_targets_are_not_scoped():
    assert _scopes("bluesky.approve_join_request") == {"convoId": "conversation"}
    assert _scopes("bluesky.follow") == {}
    assert _scopes("bluesky.add_list_member") == {}


def test_search_is_not_unscoped():
    for cap_id in ("bluesky.search_posts", "bluesky.search_actors"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_identity_lookups_are_unscoped():
    for cap_id in (
        "bluesky.get_session",
        "bluesky.resolve_handle",
        "bluesky.describe_server",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_undoable_social_actions_are_write():
    for cap_id in (
        "bluesky.like",
        "bluesky.unlike",
        "bluesky.follow",
        "bluesky.unfollow",
        "bluesky.remove_reaction",
        "bluesky.delete_bookmark",
        "bluesky.clear_status",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert BY_ID[cap_id].get("destructive") is not True, cap_id


def test_deletes_and_replacements_are_destructive():
    for cap_id in (
        "bluesky.delete_post",
        "bluesky.put_preferences",
        "bluesky.leave_convo",
        "bluesky.set_postgate",
        "bluesky.remove_group_members",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
