"""Tests for the Intercom effect annotations."""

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


def test_only_get_me_is_unscoped():
    assert {cid for cid, cap in BY_ID.items() if cap.get("unscoped")} == {
        "intercom.get_me"
    }
    assert not BY_ID["intercom.search_contacts"].get("unscoped")


def test_deletes_merges_and_redactions_are_destructive():
    for cap_id in (
        "intercom.delete_contact",
        "intercom.merge_contacts",
        "intercom.block_contact",
        "intercom.redact_conversation_part",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_replies_and_archives_are_write():
    for cap_id in (
        "intercom.reply_conversation",
        "intercom.send_outbound_message",
        "intercom.archive_contact",
        "intercom.unarchive_contact",
        "intercom.untag_contact",
        "intercom.untag_ticket",
        "intercom.detach_contact_company",
        "intercom.remove_contact_subscription",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id
