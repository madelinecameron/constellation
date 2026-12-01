"""Tests for the Privacy.com effect and scope annotations."""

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
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_closing_and_sharing_cards_are_destructive():
    assert BY_ID["privacy.create_card"]["effect"] == "write"
    assert BY_ID["privacy.update_card"]["effect"] == "destructive"
    assert BY_ID["privacy.share_card"]["effect"] == "destructive"


def test_share_recipient_is_not_a_scope():
    assert (
        "x-scope"
        not in BY_ID["privacy.share_card"]["parameter_schema"]["properties"][
            "recipient_email"
        ]
    )


def test_only_status_is_unscoped():
    unscoped = {c["capability_id"] for c in CAPABILITIES if c.get("unscoped")}
    assert unscoped == {"privacy.get_status"}
    assert not BY_ID["privacy.list_transactions"].get("unscoped")


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
