"""Tests for the Amadeus effect annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_every_capability_is_read_only():
    assert {cap["effect"] for cap in CAPABILITIES} == {"read"}
    assert not any(cap.get("destructive") for cap in CAPABILITIES)


def test_no_scope_roles_or_scoped_params():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        for prop in cap["parameter_schema"].get("properties", {}).values():
            assert "x-scope" not in prop, cap["capability_id"]


def test_airline_lookup_is_unscoped_and_search_is_not():
    assert BY_ID["amadeus.airline_lookup"].get("unscoped") is True
    assert not BY_ID["amadeus.flight_offers_search"].get("unscoped")
    assert not BY_ID["amadeus.airport_search"].get("unscoped")


def test_pricing_an_offer_is_a_read():
    assert BY_ID["amadeus.flight_offers_price"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
