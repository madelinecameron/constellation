"""Tests for the Gmail effect annotations."""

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


def test_no_scope_roles_or_scoped_args():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_recipients_and_send_as_are_not_scopes():
    assert _scopes("gmail.send") == {}
    assert _scopes("gmail.update_send_as") == {}


def test_own_profile_is_unscoped():
    assert BY_ID["gmail.get_profile"].get("unscoped") is True


def test_search_and_mail_are_not_unscoped():
    for cap_id in ("gmail.list_messages", "gmail.list_threads", "gmail.read_subjects"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_permanent_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "gmail.delete_message",
        "gmail.batch_delete_messages",
        "gmail.delete_thread",
        "gmail.delete_label",
        "gmail.delete_filter",
        "gmail.update_draft",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_sending_and_reversible_changes_are_write():
    for cap_id in (
        "gmail.send",
        "gmail.send_draft",
        "gmail.trash_message",
        "gmail.untrash_message",
        "gmail.modify_labels",
        "gmail.create_filter",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
