"""Tests for the Backblaze B2 effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["bucket", "bucket_id"]


def test_list_buckets_takes_name_or_id():
    assert _scopes("backblaze_b2.list_buckets") == {
        "bucket_id": "bucket_id",
        "bucket_name": "bucket",
    }


def test_file_by_name_scopes_bucket_name():
    assert _scopes("backblaze_b2.download_file_by_name") == {"bucket_name": "bucket"}


def test_copy_file_is_not_scoped():
    assert _scopes("backblaze_b2.copy_file") == {}


def test_new_names_and_key_restrictions_are_not_scopes():
    assert _scopes("backblaze_b2.create_bucket") == {}
    assert _scopes("backblaze_b2.create_application_key") == {}


def test_account_info_is_unscoped():
    assert BY_ID["backblaze_b2.get_account_info"].get("unscoped") is True


def test_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "backblaze_b2.delete_bucket",
        "backblaze_b2.delete_file_version",
        "backblaze_b2.delete_application_key",
        "backblaze_b2.cancel_large_file",
        "backblaze_b2.set_bucket_notification_rules",
        "backblaze_b2.update_file_retention",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    assert BY_ID["backblaze_b2.upload_file"]["effect"] == "write"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
