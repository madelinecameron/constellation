"""Tests for the PrintNode effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["account", "computer", "printer"]


def test_print_job_scopes_printer_and_child_account():
    assert _scopes("printnode.create_print_job") == {
        "printer_id": "printer",
        "child_account_id": "account",
        "child_account_email": "account",
    }


def test_job_and_webhook_targets_are_not_scoped():
    assert "job_id" not in _scopes("printnode.cancel_print_job")
    assert _scopes("printnode.delete_webhook") == {}


def test_client_catalog_is_unscoped():
    assert BY_ID["printnode.get_latest_client_download"].get("unscoped") is True
    assert not BY_ID["printnode.list_client_downloads"].get("unscoped")


def test_deletes_and_cancellations_are_destructive():
    for cap_id in (
        "printnode.delete_computer",
        "printnode.delete_child_account",
        "printnode.cancel_printer_jobs",
        "printnode.delete_api_key",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    assert BY_ID["printnode.create_print_job"]["effect"] == "write"
