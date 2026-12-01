"""Tests for the Instacart effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_no_roles():
    assert SCOPE_ROLES == []


def test_retailer_catalog_is_unscoped():
    assert BY_ID["instacart.list_retailers"]["effect"] == "read"
    assert BY_ID["instacart.list_retailers"].get("unscoped") is True


def test_hosted_pages_are_write_and_scoped():
    for cap_id in ("instacart.create_recipe_page", "instacart.create_products_link_page"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
