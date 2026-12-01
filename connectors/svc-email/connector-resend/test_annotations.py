"""Tests for the Resend effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["inbox"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_inbox_id_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "inbox_id" in props:
            assert props["inbox_id"].get("x-scope") == "inbox", cap["capability_id"]


def test_thread_and_label_targets_are_not_scoped():
    assert _scopes("resend.remove_inbox_thread_label") == {"inbox_id": "inbox"}
    assert _scopes("resend.reply_inbox_thread_email") == {"inbox_id": "inbox"}


def test_search_is_scoped_not_unscoped():
    assert not BY_ID["resend.search_inbox_threads"].get("unscoped")
    assert _scopes("resend.search_inbox_threads") == {"inbox_id": "inbox"}


def test_usage_is_unscoped():
    assert BY_ID["resend.get_usage"].get("unscoped") is True
    assert not BY_ID["resend.list_emails"].get("unscoped")


def test_sends_are_write():
    for cap_id in (
        "resend.send_email",
        "resend.send_batch",
        "resend.send_broadcast",
        "resend.send_inbox_draft",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_revocations_and_overwrites_are_destructive():
    for cap_id in (
        "resend.delete_api_key",
        "resend.revoke_oauth_grant",
        "resend.rotate_webhook_signing_secret",
        "resend.set_inbox_thread_labels",
        "resend.remove_suppression",
        "resend.create_contact_import",
        "resend.cancel_broadcast",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
