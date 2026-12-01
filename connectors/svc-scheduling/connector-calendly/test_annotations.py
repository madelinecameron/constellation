"""Tests for the Calendly effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["organization", "user"]


def test_list_event_types_scopes_user_and_organization():
    assert _scopes("calendly.list_event_types") == {
        "user": "user",
        "organization": "organization",
    }


def test_event_type_owner_and_host_are_user_scopes():
    assert _scopes("calendly.create_event_type") == {"owner": "user"}
    assert _scopes("calendly.create_one_off_event_type") == {"host": "user"}


def test_invitee_email_is_not_a_scope():
    assert _scopes("calendly.create_organization_invitation") == {
        "organization": "organization"
    }


def test_arguments_the_adapter_ignores_are_not_scopes():
    for cap_id in (
        "calendly.get_group",
        "calendly.get_routing_form",
        "calendly.revoke_organization_invitation",
        "calendly.update_event_type",
        "calendly.create_event_invitee",
    ):
        assert _scopes(cap_id) == {}, cap_id


def test_current_user_is_the_only_unscoped_tool():
    unscoped = {cap["capability_id"] for cap in CAPABILITIES if cap.get("unscoped")}
    assert unscoped == {"calendly.get_current_user"}
    assert not BY_ID["calendly.list_contacts"].get("unscoped")


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_cancellations_and_erasures_are_destructive():
    for cap_id in (
        "calendly.cancel_event",
        "calendly.remove_organization_membership",
        "calendly.revoke_organization_invitation",
        "calendly.delete_invitee_data",
        "calendly.update_event_type_availability_schedules",
        "calendly.update_contact",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_undoable_changes_are_write():
    for cap_id in (
        "calendly.create_invitee_no_show",
        "calendly.delete_invitee_no_show",
        "calendly.update_event_type",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
