"""Tests for the Apple Contacts effect and scope annotations."""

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


def test_scope_role_is_the_address_book():
    assert [r["name"] for r in SCOPE_ROLES] == ["addressbook"]
    assert not SCOPE_ROLES[0]["case_insensitive"]


def test_addressbook_url_is_scoped():
    for cap_id in (
        "apple_contacts.list_contacts",
        "apple_contacts.create_contact",
        "apple_contacts.search_contacts",
        "apple_contacts.sync_contacts",
    ):
        assert _scopes(cap_id) == {"addressbook_url": "addressbook"}, cap_id


def test_contact_and_group_urls_are_not_scopes():
    assert _scopes("apple_contacts.update_contact") == {}
    assert _scopes("apple_contacts.modify_group_members") == {}


def test_principal_is_unscoped_and_search_is_not():
    assert BY_ID["apple_contacts.get_principal"].get("unscoped") is True
    assert not BY_ID["apple_contacts.search_contacts"].get("unscoped")


def test_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "apple_contacts.delete_contact",
        "apple_contacts.delete_group",
        "apple_contacts.set_contact_photo",
        "apple_contacts.remove_contact_photo",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_group_membership_is_write():
    assert BY_ID["apple_contacts.modify_group_members"]["effect"] == "write"


def test_creates_and_updates_are_write():
    for cap_id in (
        "apple_contacts.create_contact",
        "apple_contacts.update_contact",
        "apple_contacts.create_group",
        "apple_contacts.update_group",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
