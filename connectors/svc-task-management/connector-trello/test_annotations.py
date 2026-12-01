"""Tests for the Trello effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["workspace", "board"]


def test_board_and_workspace_are_scoped():
    assert _scopes("trello.get_board") == {"board_id": "board"}
    assert _scopes("trello.list_organization_boards") == {
        "organization_id": "workspace"
    }
    assert _scopes("trello.create_board") == {"id_organization": "workspace"}


def test_board_id_the_api_never_sees_is_not_a_scope():
    for cap_id in ("trello.update_card", "trello.create_card", "trello.vote_on_card"):
        assert _scopes(cap_id) == {}, cap_id


def test_list_cards_is_not_pinned_by_board_since_list_id_bypasses_it():
    assert _scopes("trello.list_cards") == {}


def test_member_to_remove_is_not_a_scope():
    assert _scopes("trello.remove_board_member") == {"board_id": "board"}
    assert _scopes("trello.remove_organization_member") == {
        "organization_id": "workspace"
    }


def test_identity_and_emoji_are_unscoped():
    for cap_id in ("trello.get_me", "trello.get_token", "trello.list_emoji"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    for cap_id in ("trello.search", "trello.search_members"):
        assert not BY_ID[cap_id].get("unscoped")
        assert _scopes(cap_id) == {}


def test_deletes_removals_and_key_rotations_are_destructive():
    for cap_id in (
        "trello.delete_board",
        "trello.delete_card",
        "trello.remove_board_member",
        "trello.regenerate_board_email_key",
        "trello.delete_organization_invite_restrict",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in ("trello.archive_card", "trello.update_board", "trello.unstar_board"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
