"""Tests for the Google Contacts effect and scope annotations."""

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


def test_no_roles_and_no_scopes():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]


def test_own_profile_is_unscoped_and_search_is_not():
    assert BY_ID["google_contacts.get_me"].get("unscoped") is True
    assert not BY_ID["google_contacts.search_contacts"].get("unscoped")
    assert not BY_ID["google_contacts.search_directory_people"].get("unscoped")


def test_deletes_and_photo_overwrites_are_destructive():
    for cap_id in (
        "google_contacts.delete_contact",
        "google_contacts.batch_delete_contacts",
        "google_contacts.delete_group",
        "google_contacts.update_contact_photo",
        "google_contacts.delete_contact_photo",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_edits_are_write():
    for cap_id in (
        "google_contacts.update_contact",
        "google_contacts.batch_update_contacts",
        "google_contacts.modify_group_members",
        "google_contacts.copy_other_contact",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["google_contacts.batch_get_contacts"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
