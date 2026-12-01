"""Tests for the Notion effect annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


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
    for cap in CAPABILITIES:
        for prop in cap["parameter_schema"].get("properties", {}).values():
            assert "x-scope" not in prop, cap["capability_id"]


def test_bot_user_is_unscoped_and_search_is_not():
    assert BY_ID["notion.get_me"].get("unscoped") is True
    assert not BY_ID["notion.search"].get("unscoped")


def test_content_overwrites_are_destructive():
    for cap_id in (
        "notion.update_page",
        "notion.update_page_markdown",
        "notion.update_database",
        "notion.update_data_source",
        "notion.delete_block",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "notion.archive_page",
        "notion.update_page_properties",
        "notion.append_block_children",
        "notion.move_page",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
