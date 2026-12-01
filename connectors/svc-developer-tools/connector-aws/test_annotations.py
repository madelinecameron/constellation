"""Tests for the AWS effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}

UNSCOPED = {
    "aws.get_caller_identity",
    "aws.sts.get_access_key_info",
    "aws.ec2.list_regions",
    "aws.ec2.list_availability_zones",
}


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
    assert [r["name"] for r in SCOPE_ROLES] == ["bucket", "hosted_zone"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_s3_bucket_and_route53_zone_params_are_scoped():
    for cap in CAPABILITIES:
        cap_id = cap["capability_id"]
        props = cap["parameter_schema"].get("properties", {})
        if cap_id.startswith("aws.s3.") and "bucket" in props:
            assert props["bucket"].get("x-scope") == "bucket", cap_id
        if cap_id.startswith("aws.route53.") and "hosted_zone_id" in props:
            assert props["hosted_zone_id"].get("x-scope") == "hosted_zone", cap_id


def test_only_s3_and_route53_have_scopes():
    for cap_id in BY_ID:
        if _scopes(cap_id):
            assert cap_id.startswith(("aws.s3.", "aws.route53.")), cap_id


def test_copy_object_scopes_both_buckets():
    assert _scopes("aws.s3.copy_object") == {
        "bucket": "bucket",
        "source_bucket": "bucket",
    }


def test_buckets_used_by_other_services_are_not_scoped():
    for cap_id in (
        "aws.lambda.create_function",
        "aws.lambda.update_function_code",
        "aws.cloudtrail.create_trail",
        "aws.ssm.send_command",
        "aws.athena.start_query_execution",
    ):
        assert _scopes(cap_id) == {}, cap_id


def test_create_hosted_zone_name_is_not_a_scope():
    assert _scopes("aws.route53.create_hosted_zone") == {}


def test_unscoped_tools():
    assert {c for c, cap in BY_ID.items() if cap.get("unscoped")} == UNSCOPED


def test_account_wide_lists_are_not_unscoped():
    for cap_id in (
        "aws.s3.list_buckets",
        "aws.route53.list_hosted_zones",
        "aws.iam.get_account_summary",
    ):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_overwrites_and_deletes_are_destructive():
    for cap_id in (
        "aws.s3.delete_bucket",
        "aws.s3.put_object",
        "aws.s3.copy_object",
        "aws.s3.put_bucket_policy",
        "aws.route53.change_resource_record_sets",
        "aws.lambda.update_function_code",
        "aws.ssm.send_command",
        "aws.ssm.start_automation_execution",
        "aws.iam.detach_role_policy",
        "aws.iam.detach_user_policy",
        "aws.kms.schedule_key_deletion",
        "aws.ec2.terminate_instance",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "aws.ec2.stop_instance",
        "aws.dynamodb.update_item",
        "aws.s3.put_bucket_versioning",
        "aws.kms.cancel_key_deletion",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
