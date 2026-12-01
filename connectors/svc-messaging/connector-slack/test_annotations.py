"""Tests for the Slack effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["channel"]


def test_every_channel_id_is_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if props.get("channel_id", {}).get("type") == "string":
            assert props["channel_id"].get("x-scope") == "channel", cap["capability_id"]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._CHANNEL_ID


def test_send_message_scopes_channel():
    assert _scopes("slack.send_message") == {"channel_id": "channel"}
    assert BY_ID["slack.send_message"]["effect"] == "write"


def test_member_to_remove_is_not_a_scope():
    assert _scopes("slack.remove_from_channel") == {"channel_id": "channel"}


def test_identity_and_block_validation_are_unscoped():
    for cap_id in ("slack.get_me", "slack.validate_blocks"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped_and_has_no_scope_param():
    assert not BY_ID["slack.search_workspace"].get("unscoped")
    assert _scopes("slack.search_workspace") == {}


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_deletes_and_replacements_are_destructive():
    for cap_id in (
        "slack.delete_message",
        "slack.remove_from_channel",
        "slack.set_usergroup_members",
        "slack.set_featured_workflows",
        "slack.edit_canvas",
        "slack.disconnect_external_team",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
