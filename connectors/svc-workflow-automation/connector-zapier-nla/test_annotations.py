"""Tests for the Zapier NLA effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_no_roles_and_nothing_unscoped():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        assert not cap.get("unscoped"), cap["capability_id"]


def test_executing_an_arbitrary_action_is_destructive():
    assert BY_ID["zapier_nla.execute_action"]["effect"] == "destructive"


def test_preview_does_not_run_the_action():
    assert BY_ID["zapier_nla.preview_action"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
