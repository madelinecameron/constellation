"""Tests for the Zendesk effect and scope annotations."""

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


def test_no_scope_roles_and_no_scoped_params():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]


def test_static_lookups_are_unscoped_but_search_is_not():
    assert BY_ID["zendesk.get_me"].get("unscoped") is True
    assert BY_ID["zendesk.list_locales"].get("unscoped") is True
    assert not BY_ID["zendesk.search_all"].get("unscoped")
    assert not BY_ID["zendesk.search_tickets"].get("unscoped")


def test_macro_previews_are_reads():
    for cap_id in ("zendesk.apply_macro", "zendesk.preview_macro"):
        assert BY_ID[cap_id]["effect"] == "read", cap_id


def test_replies_and_tag_deltas_are_writes():
    for cap_id in (
        "zendesk.reply_ticket",
        "zendesk.add_ticket_tags",
        "zendesk.remove_ticket_tags",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_irreversible_changes_are_destructive():
    for cap_id in (
        "zendesk.set_ticket_tags",
        "zendesk.merge_tickets",
        "zendesk.make_comment_private",
        "zendesk.redact_comment_string",
        "zendesk.mark_ticket_spam",
        "zendesk.create_deletion_schedule",
        "zendesk.permanently_delete_ticket",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
