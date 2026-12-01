"""Tests for the Gusto effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["company"]


def test_company_uuid_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "company_uuid" in props:
            assert props["company_uuid"].get("x-scope") == "company", cap[
                "capability_id"
            ]


def test_employee_is_a_target_not_a_scope():
    assert _scopes("gusto.get_employee") == {"company_uuid": "company"}
    assert _scopes("gusto.create_employee_termination") == {"company_uuid": "company"}


def test_catalogs_and_own_token_are_unscoped():
    for cap_id in (
        "gusto.get_current_user",
        "gusto.get_token_info",
        "gusto.list_supported_benefits",
        "gusto.get_child_support_data",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_company_listing_is_not_unscoped():
    assert not BY_ID["gusto.list_companies"].get("unscoped")


def test_money_movement_and_irreversible_changes_are_destructive():
    for cap_id in (
        "gusto.run_payroll",
        "gusto.cancel_payroll",
        "gusto.delete_employee",
        "gusto.create_employee_termination",
        "gusto.remove_department_people",
        "gusto.accept_salary_estimate",
        "gusto.update_company",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_versioned_updates_are_write():
    for cap_id in (
        "gusto.update_employee",
        "gusto.update_payroll",
        "gusto.create_garnishment",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
