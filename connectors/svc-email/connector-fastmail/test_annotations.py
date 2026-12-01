"""Tests for the Fastmail effect and scope annotations."""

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


def test_no_scope_roles_and_no_x_scope():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_recipient_and_account_are_not_scopes():
    assert (
        "x-scope"
        not in BY_ID["fastmail.send_email"]["parameter_schema"]["properties"]["to"]
    )
    assert _scopes("fastmail.list_emails") == {}


def test_session_is_unscoped_and_search_is_not():
    assert BY_ID["fastmail.get_session"].get("unscoped") is True
    assert not BY_ID["fastmail.search"].get("unscoped")


def test_sending_and_filing_are_write():
    for cap_id in (
        "fastmail.send_email",
        "fastmail.send_draft",
        "fastmail.trash_email",
        "fastmail.move_email",
        "fastmail.flag_email",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_and_cancels_are_destructive():
    for cap_id in (
        "fastmail.delete_email",
        "fastmail.delete_contact",
        "fastmail.cancel_submission",
        "fastmail.copy_email",
        "fastmail.copy_contact",
        "fastmail.update_masked_email",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
