"""Tests for the Wave effect and scope annotations."""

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


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["business"]
    assert SCOPE_ROLES[0]["case_insensitive"] is False


def test_business_id_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "business_id" in props:
            assert props["business_id"].get("x-scope") == "business", cap[
                "capability_id"
            ]


def test_records_inside_a_business_are_not_scopes():
    assert _scopes("wave.get_customer") == {"business_id": "business"}
    assert _scopes("wave.get_account") == {"business_id": "business"}


def test_reference_data_is_unscoped_and_businesses_are_not():
    for cap_id in ("wave.get_me", "wave.list_currencies", "wave.get_province"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["wave.list_businesses"].get("unscoped")


def test_sending_and_recording_payments_are_write():
    for cap_id in (
        "wave.send_invoice",
        "wave.record_invoice_payment",
        "wave.archive_product",
        "wave.approve_invoice",
        "wave.generate_estimate_pdf",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_raw_queries_and_item_replacement_are_destructive():
    for cap_id in (
        "wave.delete_invoice",
        "wave.delete_customer",
        "wave.run_query",
        "wave.update_invoice",
        "wave.update_estimate",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
