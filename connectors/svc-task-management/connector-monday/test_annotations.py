"""Tests for the Monday.com effect and scope annotations."""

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


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["workspace", "board"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


WORKSPACE_NOT_SCOPED = {
    "monday.update_folder",
    "monday.update_dashboard",
    "monday.update_dashboard_hierarchy",
    "monday.create_doc",
}


def test_board_and_workspace_ids_are_scoped():
    for cap in CAPABILITIES:
        cap_id = cap["capability_id"]
        props = cap["parameter_schema"].get("properties", {})
        if "board_id" in props:
            assert props["board_id"].get("x-scope") == "board", cap_id
        if "workspace_id" in props and cap_id not in WORKSPACE_NOT_SCOPED:
            assert props["workspace_id"].get("x-scope") == "workspace", cap_id


def test_workspace_move_targets_and_alternatives_are_not_scoped():
    for cap_id in WORKSPACE_NOT_SCOPED:
        assert "workspace_id" not in _scopes(cap_id), cap_id


def test_creates_require_their_scoped_workspace():
    for cap_id, arg in (
        ("monday.create_board", "workspace_id"),
        ("monday.create_object", "workspace_id"),
        ("monday.create_project", "workspace_id"),
        ("monday.create_portfolio", "workspace_id"),
        ("monday.use_template", "destination_workspace_id"),
    ):
        assert _scopes(cap_id) == {arg: "workspace"}, cap_id
        assert arg in BY_ID[cap_id]["parameter_schema"]["required"], cap_id


def test_portfolio_link_scopes_both_boards():
    assert _scopes("monday.connect_project_to_portfolio") == {
        "project_board_id": "board",
        "portfolio_board_id": "board",
    }


def test_users_added_to_a_board_are_not_scoped():
    assert _scopes("monday.add_users_to_board") == {"board_id": "board"}


def test_schema_tools_are_unscoped():
    for cap_id in (
        "monday.get_me",
        "monday.get_column_type_schema",
        "monday.get_complexity",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["monday.search_items"].get("unscoped")


def test_deletes_are_destructive_and_archives_are_write():
    for cap_id in (
        "monday.delete_board",
        "monday.bulk_delete_items",
        "monday.update_item_assets",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    for cap_id in ("monday.archive_board", "monday.archive_item", "monday.create_item"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["monday.aggregate_board"]["effect"] == "read"
