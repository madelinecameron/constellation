"""Tests for the GCP effect and scope annotations."""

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


def test_scope_roles_are_case_sensitive():
    assert [r["name"] for r in SCOPE_ROLES] == ["project", "bucket"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_project_id_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "project_id" in props:
            assert props["project_id"].get("x-scope") == "project", cap["capability_id"]


def test_storage_bucket_is_scoped_only_in_storage():
    for cap in CAPABILITIES:
        cap_id = cap["capability_id"]
        roles = set(_scopes(cap_id).values())
        if cap_id.startswith("gcp.storage."):
            if "bucket" in cap["parameter_schema"].get("properties", {}):
                assert _scopes(cap_id)["bucket"] == "bucket", cap_id
        else:
            assert "bucket" not in roles, cap_id


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._PROJECT
    assert "x-scope" not in capabilities._BUCKET


def test_create_bucket_scopes_new_bucket_name():
    assert _scopes("gcp.storage.create_bucket") == {
        "name": "bucket",
        "project_id": "project",
    }


def test_two_pair_tools_scope_both_sides():
    assert _scopes("gcp.storage.copy_object") == {
        "source_bucket": "bucket",
        "destination_bucket": "bucket",
    }
    assert _scopes("gcp.bigquery.copy_table") == {
        "project_id": "project",
        "source_project_id": "project",
        "destination_project_id": "project",
    }


def test_image_project_is_an_alternative_to_project_id():
    for cap_id in ("gcp.compute.list_images", "gcp.compute.get_image"):
        assert _scopes(cap_id) == {"project_id": "project", "image_project": "project"}


def test_targets_and_inputs_are_not_scoped():
    assert "zone" not in _scopes("gcp.compute.start_instance")
    assert "member" not in _scopes("gcp.projects.add_iam_binding")
    assert "source_bucket" not in _scopes("gcp.functions.create")
    assert "source_bucket" not in _scopes("gcp.cloudbuild.create_build")


def test_only_public_catalog_and_token_tools_are_unscoped():
    unscoped = {cap["capability_id"] for cap in CAPABILITIES if cap.get("unscoped")}
    assert unscoped == {
        "gcp.tokeninfo",
        "gcp.billing.list_services",
        "gcp.billing.list_skus",
    }


def test_project_search_is_scoped_but_has_no_scope_param():
    assert not BY_ID["gcp.projects.search"].get("unscoped")
    assert _scopes("gcp.projects.search") == {}


def test_overwrites_and_irreversible_calls_are_destructive():
    for cap_id in (
        "gcp.projects.set_iam_policy",
        "gcp.storage.put_object",
        "gcp.storage.lock_retention_policy",
        "gcp.bigquery.query",
        "gcp.compute.set_instance_labels",
        "gcp.sql.restore_backup",
        "gcp.pubsub.acknowledge",
        "gcp.serviceusage.disable_service",
        "gcp.projects.delete",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "gcp.compute.stop_instance",
        "gcp.cloudbuild.cancel_build",
        "gcp.iam.disable_service_account",
        "gcp.storage.create_bucket",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id


def test_kms_encrypt_is_read():
    assert BY_ID["gcp.kms.encrypt"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
