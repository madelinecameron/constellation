"""Tests for the SendGrid effect and scope annotations."""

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


def test_no_scope_roles():
    # on_behalf_of is optional, and leaving it out acts on the parent account,
    # so a subuser limit could not be enforced.
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        assert _scopes(cap["capability_id"]) == {}, cap["capability_id"]


def test_prebuilt_designs_are_unscoped():
    unscoped = {c["capability_id"] for c in CAPABILITIES if c.get("unscoped")}
    assert unscoped == {
        "sendgrid.list_prebuilt_designs",
        "sendgrid.get_prebuilt_design",
    }
    assert not BY_ID["sendgrid.search_contacts"].get("unscoped")


def test_deletes_purchases_and_overwrites_are_destructive():
    for cap_id in (
        "sendgrid.delete_api_key",
        "sendgrid.update_api_key",
        "sendgrid.add_ips",
        "sendgrid.add_send_ip",
        "sendgrid.erase_recipient_data",
        "sendgrid.update_subuser_ips",
        "sendgrid.create_scheduled_send",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_sending_is_write():
    assert BY_ID["sendgrid.send_mail"]["effect"] == "write"
    assert BY_ID["sendgrid.schedule_single_send"]["effect"] == "write"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
