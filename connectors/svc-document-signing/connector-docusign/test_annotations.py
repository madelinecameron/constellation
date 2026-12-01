"""Tests for the DocuSign effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["account"]


def test_account_id_is_always_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "account_id" in props:
            assert props["account_id"].get("x-scope") == "account", cap["capability_id"]


def test_users_and_recipients_are_targets_not_scopes():
    assert _scopes("docusign.update_user") == {"account_id": "account"}
    assert _scopes("docusign.delete_recipient") == {"account_id": "account"}


def test_service_metadata_is_unscoped():
    for cap_id in ("docusign.get_service_information", "docusign.list_api_resources"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    assert not BY_ID["docusign.search_envelopes"].get("unscoped")
    assert _scopes("docusign.search_envelopes") == {"account_id": "account"}


def test_voids_purges_and_replacements_are_destructive():
    for cap_id in (
        "docusign.void_envelope",
        "docusign.purge_envelope_documents",
        "docusign.move_envelopes",
        "docusign.update_envelope_document",
        "docusign.apply_bulk_send_batch_action",
        "docusign.close_users",
        "docusign.delete_user_authorization",
        "docusign.unshare_template_from_groups",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_sending_to_recipients_is_destructive():
    for cap_id in (
        "docusign.send_envelope",
        "docusign.create_envelope",
        "docusign.send_bulk_send_list",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_locks_and_signatures_are_write():
    for cap_id in (
        "docusign.delete_envelope_lock",
        "docusign.update_user_signature",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_preview_views_are_read():
    for cap_id in (
        "docusign.create_recipient_preview_view",
        "docusign.test_bulk_send_list",
    ):
        assert BY_ID[cap_id]["effect"] == "read", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
