"""Tests for the Retell effect and scope annotations."""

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


def test_scope_role_is_the_phone_number():
    assert [r["name"] for r in SCOPE_ROLES] == ["phone_number"]


def test_from_number_is_scoped_and_to_number_is_not():
    for cap_id in (
        "retell.create_phone_call",
        "retell.create_batch_call",
        "retell.create_sms_chat",
    ):
        assert _scopes(cap_id) == {"from_number": "phone_number"}, cap_id


def test_number_management_is_scoped():
    assert _scopes("retell.update_phone_number") == {"phone_number": "phone_number"}


def test_contact_phone_number_is_not_a_scope():
    assert _scopes("retell.get_contact_by_phone") == {}
    assert _scopes("retell.create_contact") == {}


def test_unscoped_tools():
    assert BY_ID["retell.get_concurrency"].get("unscoped") is True
    assert not BY_ID["retell.search_voices"].get("unscoped")


def test_purchases_and_deletes_are_destructive():
    for cap_id in (
        "retell.buy_phone_number",
        "retell.delete_agent",
        "retell.delete_call",
        "retell.delete_phone_number",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_calls_and_config_changes_are_write():
    for cap_id in (
        "retell.create_phone_call",
        "retell.create_sms_chat",
        "retell.update_agent",
        "retell.publish_agent",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
