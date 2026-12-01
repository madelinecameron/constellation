"""Tests for the Xero effect and scope annotations."""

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


def test_no_legacy_flags_remain():
    assert not [c["capability_id"] for c in CAPABILITIES if "destructive" in c]


def test_tenant_id_is_scoped_everywhere():
    assert [r["name"] for r in SCOPE_ROLES] == ["tenant"]
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "tenant_id" in props:
            assert props["tenant_id"].get("x-scope") == "tenant", cap["capability_id"]
            assert "tenant_id" in cap["parameter_schema"]["required"], cap["capability_id"]


def test_shared_tenant_fragment_is_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._TENANT_ID


def test_ledger_account_and_contact_are_not_scopes():
    assert _scopes("xero.create_payment") == {"tenant_id": "tenant"}
    assert _scopes("xero.update_contact") == {"tenant_id": "tenant"}


def test_list_tenants_is_unscoped():
    unscoped = {c["capability_id"] for c in CAPABILITIES if c.get("unscoped")}
    assert unscoped == {"xero.list_tenants"}
    assert not BY_ID["xero.list_contacts"].get("unscoped")


def test_voids_posts_and_disconnects_are_destructive():
    for cap_id in (
        "xero.disconnect_tenant",
        "xero.update_invoice",
        "xero.update_manual_journal",
        "xero.update_payroll_au_pay_run",
        "xero.update_setup",
        "xero.delete_payment",
        "xero.create_payroll_uk_payment_method",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_records_and_allocations_are_write():
    for cap_id in (
        "xero.create_invoice",
        "xero.create_payment",
        "xero.allocate_credit_note",
        "xero.email_invoice",
        "xero.update_contact",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
