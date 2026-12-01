"""Tests for the AWS adapter. Mocks the boto3 client factory."""

import json
from unittest.mock import MagicMock, call

import pytest
from botocore.exceptions import ClientError

from adapter import AWSAdapter
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
)


CREDS = {
    "access_key_id": "AKIATEST",
    "secret_access_key": "secret",
    "region": "us-west-2",
}


def make_adapter(service_clients: dict | None = None):
    service_clients = service_clients or {}

    def factory(service, credentials):
        if service not in service_clients:
            raise AssertionError(f"unexpected service requested: {service}")
        return service_clients[service]

    return AWSAdapter(client_factory=factory)


def make_client_error(
    code: str, message: str = "boom", status: int = 400
) -> ClientError:
    return ClientError(
        {
            "Error": {"Code": code, "Message": message},
            "ResponseMetadata": {"HTTPStatusCode": status},
        },
        "Operation",
    )


# --- STS / Identity ---


class TestSTS:
    def test_get_caller_identity(self):
        sts = MagicMock()
        sts.get_caller_identity.return_value = {
            "Account": "123456789012",
            "Arn": "arn:aws:iam::123456789012:user/alice",
            "UserId": "AIDAEXAMPLE",
            "ResponseMetadata": {"HTTPStatusCode": 200},
        }
        adapter = make_adapter({"sts": sts})

        result = adapter.execute("aws.get_caller_identity", {}, CREDS)

        assert result["account"] == "123456789012"
        assert result["arn"].endswith(":user/alice")
        assert result["user_id"] == "AIDAEXAMPLE"

    def test_get_caller_identity_invalid_token(self):
        sts = MagicMock()
        sts.get_caller_identity.side_effect = make_client_error(
            "InvalidClientTokenId", status=403
        )
        adapter = make_adapter({"sts": sts})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.get_caller_identity", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestSTSAccessKeyInfo:
    def test_get_access_key_info(self):
        sts = MagicMock()
        sts.get_access_key_info.return_value = {"Account": "123456789012"}
        adapter = make_adapter({"sts": sts})

        result = adapter.execute(
            "aws.sts.get_access_key_info",
            {"access_key_id": "AKIAIOSFODNN7EXAMPLE"},
            CREDS,
        )

        sts.get_access_key_info.assert_called_once_with(
            AccessKeyId="AKIAIOSFODNN7EXAMPLE"
        )
        assert result["account"] == "123456789012"


class TestVerify:
    def test_verify_calls_get_caller_identity_once(self):
        sts = MagicMock()
        sts.get_caller_identity.return_value = {"Account": "123"}
        adapter = make_adapter({"sts": sts})

        result = adapter.verify(CREDS)

        assert sts.method_calls == [call.get_caller_identity()]
        assert result["verified"] is True
        assert result["verified_capability_id"] == "aws.get_caller_identity"

    def test_verify_invalid_token_without_fallback(self):
        sts = MagicMock()
        sts.get_caller_identity.side_effect = make_client_error(
            "InvalidClientTokenId", status=401
        )
        adapter = make_adapter({"sts": sts})

        result = adapter.verify(CREDS)

        assert sts.method_calls == [call.get_caller_identity()]
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN

    def test_verify_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "aws.get_caller_identity" in by_id
        assert not by_id["aws.get_caller_identity"].get("destructive")


class TestCapabilityDeclarations:
    def test_ids_unique_and_handled(self):
        from capabilities import CAPABILITIES

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        adapter = make_adapter()
        for cid in ids:
            try:
                adapter.execute(cid, {"__probe__": True}, CREDS)
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message, cid
            except AssertionError:
                pass

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_param_descriptions_follow_ui_copy_rules(self):
        from capabilities import CAPABILITIES

        def descriptions(schema, path):
            if schema.get("description") is not None:
                yield path, schema["description"]
            for name, prop in schema.get("properties", {}).items():
                yield from descriptions(prop, f"{path}.{name}")
            if isinstance(schema.get("items"), dict):
                yield from descriptions(schema["items"], f"{path}[]")

        for cap in CAPABILITIES:
            found = [(cap["capability_id"], cap["description"])]
            found += descriptions(cap["parameter_schema"], cap["capability_id"])
            for path, desc in found:
                assert len(desc) <= 100, path
                assert "\u2014" not in desc and "\u2013" not in desc, path


# --- S3 ---


class TestS3:
    def test_list_buckets(self):
        s3 = MagicMock()
        s3.list_buckets.return_value = {
            "Buckets": [
                {"Name": "alpha", "CreationDate": _dt("2026-01-01T00:00:00")},
                {"Name": "beta", "CreationDate": _dt("2026-02-01T00:00:00")},
            ]
        }
        adapter = make_adapter({"s3": s3})

        result = adapter.execute("aws.s3.list_buckets", {}, CREDS)

        assert [b["name"] for b in result["buckets"]] == ["alpha", "beta"]
        assert result["buckets"][0]["creation_date"].startswith("2026-01-01")

    def test_list_objects_passes_prefix(self):
        s3 = MagicMock()
        s3.list_objects_v2.return_value = {
            "Contents": [
                {
                    "Key": "logs/a",
                    "Size": 10,
                    "LastModified": _dt("2026-03-01T00:00:00"),
                    "ETag": "e1",
                }
            ],
            "IsTruncated": False,
        }
        adapter = make_adapter({"s3": s3})

        result = adapter.execute(
            "aws.s3.list_objects",
            {"bucket": "alpha", "prefix": "logs/", "max_keys": 50},
            CREDS,
        )

        s3.list_objects_v2.assert_called_once_with(
            Bucket="alpha", Prefix="logs/", MaxKeys=50
        )
        assert result["objects"][0]["key"] == "logs/a"

    def test_list_objects_missing_bucket(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.list_objects", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_object_metadata(self):
        s3 = MagicMock()
        s3.head_object.return_value = {
            "ContentLength": 42,
            "ContentType": "text/plain",
            "ETag": "abc",
            "LastModified": _dt("2026-01-05T00:00:00"),
            "Metadata": {"owner": "me"},
        }
        adapter = make_adapter({"s3": s3})

        result = adapter.execute(
            "aws.s3.get_object_metadata",
            {"bucket": "alpha", "key": "file.txt"},
            CREDS,
        )

        assert result["object"]["content_length"] == 42
        assert result["object"]["metadata"]["owner"] == "me"

    def test_delete_object(self):
        s3 = MagicMock()
        s3.delete_object.return_value = {}
        adapter = make_adapter({"s3": s3})

        result = adapter.execute(
            "aws.s3.delete_object",
            {"bucket": "alpha", "key": "file.txt"},
            CREDS,
        )

        s3.delete_object.assert_called_once_with(Bucket="alpha", Key="file.txt")
        assert result["status"] == "deleted"


# --- EC2 ---


class TestEC2:
    def test_list_instances(self):
        ec2 = MagicMock()
        ec2.describe_instances.return_value = {
            "Reservations": [
                {
                    "Instances": [
                        {
                            "InstanceId": "i-123",
                            "InstanceType": "t3.micro",
                            "State": {"Name": "running"},
                            "PrivateIpAddress": "10.0.0.1",
                            "Placement": {"AvailabilityZone": "us-west-2a"},
                            "LaunchTime": _dt("2026-01-01T00:00:00"),
                            "Tags": [{"Key": "Name", "Value": "web"}],
                        }
                    ]
                }
            ]
        }
        adapter = make_adapter({"ec2": ec2})

        result = adapter.execute("aws.ec2.list_instances", {}, CREDS)

        assert result["instances"][0]["instance_id"] == "i-123"
        assert result["instances"][0]["state"] == "running"
        assert result["instances"][0]["tags"] == {"Name": "web"}

    def test_describe_instance_not_found(self):
        ec2 = MagicMock()
        ec2.describe_instances.return_value = {"Reservations": []}
        adapter = make_adapter({"ec2": ec2})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.ec2.describe_instance", {"instance_id": "i-xx"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_start_instance(self):
        ec2 = MagicMock()
        ec2.start_instances.return_value = {
            "StartingInstances": [
                {
                    "InstanceId": "i-123",
                    "CurrentState": {"Name": "pending"},
                    "PreviousState": {"Name": "stopped"},
                }
            ]
        }
        adapter = make_adapter({"ec2": ec2})

        result = adapter.execute(
            "aws.ec2.start_instance", {"instance_id": "i-123"}, CREDS
        )

        ec2.start_instances.assert_called_once_with(InstanceIds=["i-123"])
        assert result["state_changes"][0]["current_state"] == "pending"

    def test_stop_instance(self):
        ec2 = MagicMock()
        ec2.stop_instances.return_value = {
            "StoppingInstances": [
                {
                    "InstanceId": "i-123",
                    "CurrentState": {"Name": "stopping"},
                    "PreviousState": {"Name": "running"},
                }
            ]
        }
        adapter = make_adapter({"ec2": ec2})

        result = adapter.execute(
            "aws.ec2.stop_instance", {"instance_id": "i-123"}, CREDS
        )

        assert result["state_changes"][0]["current_state"] == "stopping"


# --- Lambda ---


class TestLambda:
    def test_list_functions(self):
        lam = MagicMock()
        lam.list_functions.return_value = {
            "Functions": [
                {
                    "FunctionName": "fn-a",
                    "Runtime": "python3.12",
                    "MemorySize": 128,
                    "Timeout": 3,
                }
            ]
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute("aws.lambda.list_functions", {}, CREDS)

        assert result["functions"][0]["function_name"] == "fn-a"
        assert result["functions"][0]["runtime"] == "python3.12"

    def test_invoke_serializes_dict_payload(self):
        lam = MagicMock()

        class FakePayload:
            def read(self):
                return b'{"ok": true}'

        lam.invoke.return_value = {
            "StatusCode": 200,
            "Payload": FakePayload(),
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.invoke",
            {"function_name": "fn-a", "payload": {"x": 1}},
            CREDS,
        )

        call = lam.invoke.call_args
        assert call.kwargs["FunctionName"] == "fn-a"
        assert call.kwargs["Payload"] == b'{"x": 1}'
        assert result["status_code"] == 200
        assert result["payload"] == '{"ok": true}'


# --- IAM ---


class TestIAM:
    def test_list_users(self):
        iam = MagicMock()
        iam.list_users.return_value = {
            "Users": [
                {
                    "UserName": "alice",
                    "UserId": "AID1",
                    "Arn": "arn:aws:iam::123:user/alice",
                    "CreateDate": _dt("2026-01-01T00:00:00"),
                }
            ],
            "IsTruncated": False,
        }
        adapter = make_adapter({"iam": iam})

        result = adapter.execute("aws.iam.list_users", {}, CREDS)

        assert result["users"][0]["user_name"] == "alice"
        assert result["is_truncated"] is False


# --- Logs ---


class TestLogs:
    def test_filter_log_events_requires_group(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.logs.filter_log_events", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_filter_log_events(self):
        logs = MagicMock()
        logs.filter_log_events.return_value = {
            "events": [
                {
                    "logStreamName": "s1",
                    "timestamp": 1700000000000,
                    "message": "hi",
                    "eventId": "e1",
                }
            ]
        }
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.filter_log_events",
            {"log_group_name": "/svc/app", "filter_pattern": "ERROR", "limit": 10},
            CREDS,
        )

        logs.filter_log_events.assert_called_once_with(
            logGroupName="/svc/app",
            filterPattern="ERROR",
            limit=10,
        )
        assert result["events"][0]["message"] == "hi"

    def test_filter_log_events_passes_next_token(self):
        logs = MagicMock()
        logs.filter_log_events.return_value = {"events": [], "nextToken": "t3"}
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.filter_log_events",
            {"log_group_name": "/svc/app", "next_token": "t2"},
            CREDS,
        )

        logs.filter_log_events.assert_called_once_with(
            logGroupName="/svc/app", nextToken="t2"
        )
        assert result["next_token"] == "t3"

    def test_list_log_groups_passes_next_token(self):
        logs = MagicMock()
        logs.describe_log_groups.return_value = {
            "logGroups": [{"logGroupName": "/svc/b", "retentionInDays": 7}],
            "nextToken": "t2",
        }
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.list_log_groups",
            {"prefix": "/svc", "limit": 50, "next_token": "t1"},
            CREDS,
        )

        logs.describe_log_groups.assert_called_once_with(
            logGroupNamePrefix="/svc", limit=50, nextToken="t1"
        )
        assert result["log_groups"][0]["name"] == "/svc/b"
        assert result["next_token"] == "t2"


# --- Error mapping ---


class TestErrorMapping:
    def test_unknown_capability(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_auth_failure_maps_to_invalid_token(self):
        s3 = MagicMock()
        s3.list_buckets.side_effect = make_client_error("AuthFailure", status=403)
        adapter = make_adapter({"s3": s3})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.list_buckets", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_throttling_maps_to_rate_limited(self):
        s3 = MagicMock()
        s3.list_buckets.side_effect = make_client_error("Throttling", status=429)
        adapter = make_adapter({"s3": s3})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.list_buckets", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_no_such_bucket_maps_to_not_found(self):
        s3 = MagicMock()
        s3.list_objects_v2.side_effect = make_client_error("NoSuchBucket", status=404)
        adapter = make_adapter({"s3": s3})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.list_objects", {"bucket": "missing"}, CREDS)
        assert exc.value.code == NOT_FOUND

    @pytest.mark.parametrize(
        "cap,service,method,params,code,status",
        [
            (
                "aws.ec2.delete_volume",
                "ec2",
                "delete_volume",
                {"volume_id": "vol-1"},
                "InvalidVolume.NotFound",
                400,
            ),
            (
                "aws.ec2.delete_security_group",
                "ec2",
                "delete_security_group",
                {"group_id": "sg-1"},
                "InvalidGroup.NotFound",
                400,
            ),
            (
                "aws.cloudwatch.get_dashboard",
                "cloudwatch",
                "get_dashboard",
                {"dashboard_name": "ops"},
                "ResourceNotFound",
                404,
            ),
            (
                "aws.s3.list_objects",
                "s3",
                "list_objects_v2",
                {"bucket": "b"},
                "SomethingMissing",
                404,
            ),
        ],
    )
    def test_missing_resource_maps_to_not_found(
        self, cap, service, method, params, code, status
    ):
        client = MagicMock()
        getattr(client, method).side_effect = make_client_error(code, status=status)
        adapter = make_adapter({service: client})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, CREDS)
        assert exc.value.code == NOT_FOUND
        assert exc.value.retryable is False

    def test_500_maps_to_upstream_retryable(self):
        s3 = MagicMock()
        s3.list_buckets.side_effect = make_client_error("InternalError", status=500)
        adapter = make_adapter({"s3": s3})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.list_buckets", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_default_factory_requires_credentials(self):
        adapter = AWSAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.list_buckets", {}, {})
        assert exc.value.code == INVALID_TOKEN


# --- S3 extras ---


class TestS3Extras:
    def test_get_object_text(self):
        s3 = MagicMock()

        class FakeBody:
            def read(self):
                return b"hello"

        s3.get_object.return_value = {
            "Body": FakeBody(),
            "ContentType": "text/plain",
            "ContentLength": 5,
        }
        adapter = make_adapter({"s3": s3})
        result = adapter.execute(
            "aws.s3.get_object", {"bucket": "b", "key": "k"}, CREDS
        )
        assert result["object"]["content"] == "hello"
        assert result["object"]["encoding"] == "utf-8"

    def test_get_object_base64(self):
        s3 = MagicMock()

        class FakeBody:
            def read(self):
                return b"\x00\x01\x02"

        s3.get_object.return_value = {
            "Body": FakeBody(),
            "ContentType": "application/octet-stream",
        }
        adapter = make_adapter({"s3": s3})
        result = adapter.execute(
            "aws.s3.get_object", {"bucket": "b", "key": "k", "as": "base64"}, CREDS
        )
        assert result["object"]["encoding"] == "base64"
        assert result["object"]["content"] == "AAEC"

    def test_put_object(self):
        s3 = MagicMock()
        s3.put_object.return_value = {"ETag": '"abc"', "VersionId": "v1"}
        adapter = make_adapter({"s3": s3})
        result = adapter.execute(
            "aws.s3.put_object",
            {"bucket": "b", "key": "k", "content": "hi"},
            CREDS,
        )
        assert result["status"] == "uploaded"
        s3.put_object.assert_called_once_with(Bucket="b", Key="k", Body=b"hi")

    def test_put_object_missing(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.put_object", {"bucket": "b"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_bucket_us_east_1(self):
        s3 = MagicMock()
        s3.create_bucket.return_value = {"Location": "/b"}
        adapter = make_adapter({"s3": s3})
        result = adapter.execute(
            "aws.s3.create_bucket",
            {"bucket": "b", "region": "us-east-1"},
            CREDS,
        )
        assert result["status"] == "created"
        s3.create_bucket.assert_called_once_with(Bucket="b")

    def test_create_bucket_other_region(self):
        s3 = MagicMock()
        s3.create_bucket.return_value = {"Location": "/b"}
        adapter = make_adapter({"s3": s3})
        adapter.execute(
            "aws.s3.create_bucket",
            {"bucket": "b", "region": "eu-west-1"},
            CREDS,
        )
        call = s3.create_bucket.call_args
        assert call.kwargs["CreateBucketConfiguration"] == {
            "LocationConstraint": "eu-west-1"
        }

    def test_delete_bucket(self):
        s3 = MagicMock()
        adapter = make_adapter({"s3": s3})
        result = adapter.execute("aws.s3.delete_bucket", {"bucket": "b"}, CREDS)
        assert result["status"] == "deleted"
        s3.delete_bucket.assert_called_once_with(Bucket="b")


# --- EC2 extras ---


class TestEC2Extras:
    def test_reboot_instance(self):
        ec2 = MagicMock()
        adapter = make_adapter({"ec2": ec2})
        result = adapter.execute(
            "aws.ec2.reboot_instance",
            {"instance_id": "i-1"},
            CREDS,
        )
        assert result["status"] == "accepted"
        ec2.reboot_instances.assert_called_once_with(InstanceIds=["i-1"])

    def test_terminate_instance(self):
        ec2 = MagicMock()
        ec2.terminate_instances.return_value = {
            "TerminatingInstances": [
                {
                    "InstanceId": "i-1",
                    "CurrentState": {"Name": "shutting-down"},
                    "PreviousState": {"Name": "running"},
                }
            ]
        }
        adapter = make_adapter({"ec2": ec2})
        result = adapter.execute(
            "aws.ec2.terminate_instance",
            {"instance_id": "i-1"},
            CREDS,
        )
        assert result["state_changes"][0]["current_state"] == "shutting-down"

    def test_list_security_groups(self):
        ec2 = MagicMock()
        ec2.describe_security_groups.return_value = {
            "SecurityGroups": [
                {
                    "GroupId": "sg-1",
                    "GroupName": "default",
                    "Description": "d",
                    "VpcId": "vpc-1",
                }
            ]
        }
        adapter = make_adapter({"ec2": ec2})
        result = adapter.execute("aws.ec2.list_security_groups", {}, CREDS)
        assert result["security_groups"][0]["group_id"] == "sg-1"

    def test_list_volumes(self):
        ec2 = MagicMock()
        ec2.describe_volumes.return_value = {
            "Volumes": [
                {
                    "VolumeId": "vol-1",
                    "Size": 100,
                    "State": "in-use",
                    "AvailabilityZone": "us-west-2a",
                    "VolumeType": "gp3",
                }
            ]
        }
        adapter = make_adapter({"ec2": ec2})
        result = adapter.execute("aws.ec2.list_volumes", {}, CREDS)
        assert result["volumes"][0]["volume_id"] == "vol-1"

    def test_create_snapshot(self):
        ec2 = MagicMock()
        ec2.create_snapshot.return_value = {
            "SnapshotId": "snap-1",
            "State": "pending",
            "VolumeId": "vol-1",
            "Progress": "0%",
        }
        adapter = make_adapter({"ec2": ec2})
        result = adapter.execute(
            "aws.ec2.create_snapshot",
            {"volume_id": "vol-1", "description": "nightly"},
            CREDS,
        )
        assert result["snapshot_id"] == "snap-1"


# --- Lambda extras ---


class TestLambdaExtras:
    def test_update_function_code_zip(self):
        lam = MagicMock()
        lam.update_function_code.return_value = {
            "FunctionName": "fn",
            "Runtime": "python3.12",
        }
        adapter = make_adapter({"lambda": lam})
        import base64

        zip_b64 = base64.b64encode(b"ZIPBYTES").decode("ascii")
        result = adapter.execute(
            "aws.lambda.update_function_code",
            {"function_name": "fn", "zip_file": zip_b64},
            CREDS,
        )
        assert result["function"]["function_name"] == "fn"
        call = lam.update_function_code.call_args
        assert call.kwargs["ZipFile"] == b"ZIPBYTES"

    def test_update_function_code_s3(self):
        lam = MagicMock()
        lam.update_function_code.return_value = {"FunctionName": "fn"}
        adapter = make_adapter({"lambda": lam})
        adapter.execute(
            "aws.lambda.update_function_code",
            {
                "function_name": "fn",
                "s3_bucket": "b",
                "s3_key": "k.zip",
            },
            CREDS,
        )
        call = lam.update_function_code.call_args
        assert call.kwargs["S3Bucket"] == "b"
        assert call.kwargs["S3Key"] == "k.zip"

    def test_update_function_code_missing_source(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.lambda.update_function_code",
                {"function_name": "fn"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- RDS ---


class TestRDS:
    def test_describe_db_instances(self):
        rds = MagicMock()
        rds.describe_db_instances.return_value = {
            "DBInstances": [
                {
                    "DBInstanceIdentifier": "prod",
                    "DBInstanceClass": "db.t3.micro",
                    "Engine": "postgres",
                    "DBInstanceStatus": "available",
                    "Endpoint": {"Address": "x.rds.amazonaws.com", "Port": 5432},
                    "AllocatedStorage": 20,
                }
            ]
        }
        adapter = make_adapter({"rds": rds})
        result = adapter.execute("aws.rds.describe_db_instances", {}, CREDS)
        assert result["db_instances"][0]["endpoint"] == "x.rds.amazonaws.com"

    def test_start_db_instance(self):
        rds = MagicMock()
        rds.start_db_instance.return_value = {
            "DBInstance": {"DBInstanceStatus": "starting"}
        }
        adapter = make_adapter({"rds": rds})
        result = adapter.execute(
            "aws.rds.start_db_instance",
            {"db_instance_identifier": "prod"},
            CREDS,
        )
        assert result["current_status"] == "starting"

    def test_stop_db_instance(self):
        rds = MagicMock()
        rds.stop_db_instance.return_value = {
            "DBInstance": {"DBInstanceStatus": "stopping"}
        }
        adapter = make_adapter({"rds": rds})
        result = adapter.execute(
            "aws.rds.stop_db_instance",
            {"db_instance_identifier": "prod"},
            CREDS,
        )
        assert result["current_status"] == "stopping"

    def test_create_db_snapshot(self):
        rds = MagicMock()
        rds.create_db_snapshot.return_value = {
            "DBSnapshot": {
                "DBSnapshotIdentifier": "snap-1",
                "DBInstanceIdentifier": "prod",
                "Status": "creating",
            }
        }
        adapter = make_adapter({"rds": rds})
        result = adapter.execute(
            "aws.rds.create_db_snapshot",
            {
                "db_instance_identifier": "prod",
                "db_snapshot_identifier": "snap-1",
            },
            CREDS,
        )
        assert result["db_snapshot"]["status"] == "creating"

    def test_create_db_snapshot_missing(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.rds.create_db_snapshot",
                {"db_instance_identifier": "prod"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- CloudWatch metrics ---


class TestCloudWatch:
    def test_get_metric_statistics(self):
        cw = MagicMock()
        cw.get_metric_statistics.return_value = {
            "Label": "CPUUtilization",
            "Datapoints": [
                {
                    "Timestamp": _dt("2026-01-01T00:00:00"),
                    "Average": 12.5,
                    "Unit": "Percent",
                }
            ],
        }
        adapter = make_adapter({"cloudwatch": cw})
        result = adapter.execute(
            "aws.cloudwatch.get_metric_statistics",
            {
                "namespace": "AWS/EC2",
                "metric_name": "CPUUtilization",
                "start_time": "2026-01-01T00:00:00Z",
                "end_time": "2026-01-01T01:00:00Z",
                "period": 60,
                "statistics": ["Average"],
            },
            CREDS,
        )
        assert result["label"] == "CPUUtilization"
        assert result["datapoints"][0]["average"] == 12.5

    def test_get_metric_statistics_missing(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.cloudwatch.get_metric_statistics", {"namespace": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- Route53 ---


class TestRoute53:
    def test_list_hosted_zones(self):
        r53 = MagicMock()
        r53.list_hosted_zones.return_value = {
            "HostedZones": [
                {
                    "Id": "/hostedzone/Z1",
                    "Name": "example.com.",
                    "CallerReference": "ref",
                    "Config": {"PrivateZone": False},
                    "ResourceRecordSetCount": 3,
                }
            ],
            "IsTruncated": False,
        }
        adapter = make_adapter({"route53": r53})
        result = adapter.execute("aws.route53.list_hosted_zones", {}, CREDS)
        assert result["hosted_zones"][0]["name"] == "example.com."

    def test_list_record_sets(self):
        r53 = MagicMock()
        r53.list_resource_record_sets.return_value = {
            "ResourceRecordSets": [
                {
                    "Name": "www.example.com.",
                    "Type": "A",
                    "TTL": 300,
                    "ResourceRecords": [{"Value": "1.2.3.4"}],
                }
            ],
            "IsTruncated": False,
        }
        adapter = make_adapter({"route53": r53})
        result = adapter.execute(
            "aws.route53.list_resource_record_sets",
            {"hosted_zone_id": "Z1"},
            CREDS,
        )
        assert result["record_sets"][0]["name"] == "www.example.com."

    def test_list_record_sets_pages_by_identifier(self):
        r53 = MagicMock()
        r53.list_resource_record_sets.return_value = {
            "ResourceRecordSets": [
                {"Name": "api.example.com.", "Type": "A", "SetIdentifier": "eu"}
            ],
            "IsTruncated": True,
            "NextRecordName": "api.example.com.",
            "NextRecordType": "A",
            "NextRecordIdentifier": "us",
        }
        adapter = make_adapter({"route53": r53})

        result = adapter.execute(
            "aws.route53.list_resource_record_sets",
            {
                "hosted_zone_id": "Z1",
                "start_record_name": "api.example.com.",
                "start_record_type": "A",
                "start_record_identifier": "eu",
                "max_items": 1,
            },
            CREDS,
        )

        r53.list_resource_record_sets.assert_called_once_with(
            HostedZoneId="Z1",
            StartRecordName="api.example.com.",
            StartRecordType="A",
            StartRecordIdentifier="eu",
            MaxItems="1",
        )
        assert result["record_sets"][0]["set_identifier"] == "eu"
        assert result["next_record_identifier"] == "us"

    def test_change_record_sets(self):
        r53 = MagicMock()
        r53.change_resource_record_sets.return_value = {
            "ChangeInfo": {
                "Id": "C123",
                "Status": "PENDING",
                "SubmittedAt": _dt("2026-01-01T00:00:00"),
            }
        }
        adapter = make_adapter({"route53": r53})
        changes = [
            {
                "Action": "UPSERT",
                "ResourceRecordSet": {
                    "Name": "www.example.com.",
                    "Type": "A",
                    "TTL": 300,
                    "ResourceRecords": [{"Value": "5.6.7.8"}],
                },
            }
        ]
        result = adapter.execute(
            "aws.route53.change_resource_record_sets",
            {"hosted_zone_id": "Z1", "changes": changes},
            CREDS,
        )
        assert result["change_info"]["status"] == "PENDING"

    def test_change_record_sets_missing(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.route53.change_resource_record_sets",
                {"hosted_zone_id": "Z1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- S3 bucket configuration and batch ---


class TestS3Config:
    def test_copy_object_replaces_metadata(self):
        s3 = MagicMock()
        s3.head_object.return_value = {
            "ContentType": "text/plain",
            "CacheControl": "max-age=60",
            "Metadata": {"old": "x"},
        }
        s3.copy_object.return_value = {
            "CopyObjectResult": {
                "ETag": "e2",
                "LastModified": _dt("2026-04-01T00:00:00"),
            },
            "VersionId": "v2",
        }
        adapter = make_adapter({"s3": s3})

        result = adapter.execute(
            "aws.s3.copy_object",
            {
                "source_bucket": "alpha",
                "source_key": "a.txt",
                "bucket": "beta",
                "key": "b.txt",
                "metadata": {"k": "v"},
            },
            CREDS,
        )

        s3.copy_object.assert_called_once_with(
            Bucket="beta",
            Key="b.txt",
            CopySource={"Bucket": "alpha", "Key": "a.txt"},
            Metadata={"k": "v"},
            MetadataDirective="REPLACE",
            ContentType="text/plain",
            CacheControl="max-age=60",
        )
        s3.head_object.assert_called_once_with(Bucket="alpha", Key="a.txt")
        assert result["etag"] == "e2"
        assert result["version_id"] == "v2"

    def test_copy_object_content_type_keeps_source_metadata(self):
        s3 = MagicMock()
        s3.head_object.return_value = {
            "ContentType": "text/plain",
            "Metadata": {"old": "x"},
        }
        s3.copy_object.return_value = {"CopyObjectResult": {"ETag": "e3"}}
        adapter = make_adapter({"s3": s3})

        adapter.execute(
            "aws.s3.copy_object",
            {
                "source_bucket": "alpha",
                "source_key": "a.txt",
                "source_version_id": "v1",
                "bucket": "beta",
                "key": "b.json",
                "content_type": "application/json",
            },
            CREDS,
        )

        s3.head_object.assert_called_once_with(
            Bucket="alpha", Key="a.txt", VersionId="v1"
        )
        s3.copy_object.assert_called_once_with(
            Bucket="beta",
            Key="b.json",
            CopySource={"Bucket": "alpha", "Key": "a.txt", "VersionId": "v1"},
            Metadata={"old": "x"},
            MetadataDirective="REPLACE",
            ContentType="application/json",
        )

    def test_copy_object_requires_source(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.copy_object", {"bucket": "b", "key": "k"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_objects(self):
        s3 = MagicMock()
        s3.delete_objects.return_value = {
            "Deleted": [{"Key": "a"}],
            "Errors": [{"Key": "b", "Code": "AccessDenied", "Message": "no"}],
        }
        adapter = make_adapter({"s3": s3})

        result = adapter.execute(
            "aws.s3.delete_objects", {"bucket": "alpha", "keys": ["a", "b"]}, CREDS
        )

        s3.delete_objects.assert_called_once_with(
            Bucket="alpha",
            Delete={"Objects": [{"Key": "a"}, {"Key": "b"}], "Quiet": False},
        )
        assert result["deleted"] == ["a"]
        assert result["errors"][0]["code"] == "AccessDenied"

    def test_delete_objects_caps_batch(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.s3.delete_objects",
                {"bucket": "alpha", "keys": [str(i) for i in range(1001)]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_object_versions(self):
        s3 = MagicMock()
        s3.list_object_versions.return_value = {
            "Versions": [{"Key": "a", "VersionId": "v1", "IsLatest": True}],
            "DeleteMarkers": [{"Key": "b", "VersionId": "d1", "IsLatest": True}],
            "IsTruncated": True,
            "NextKeyMarker": "a",
            "NextVersionIdMarker": "v1",
        }
        adapter = make_adapter({"s3": s3})

        result = adapter.execute(
            "aws.s3.list_object_versions",
            {"bucket": "alpha", "prefix": "a", "max_keys": 5000},
            CREDS,
        )

        s3.list_object_versions.assert_called_once_with(
            Bucket="alpha", Prefix="a", MaxKeys=1000
        )
        assert result["versions"][0]["version_id"] == "v1"
        assert result["delete_markers"][0]["key"] == "b"
        assert result["next_version_id_marker"] == "v1"

    def test_get_bucket_location_defaults_us_east_1(self):
        s3 = MagicMock()
        s3.get_bucket_location.return_value = {"LocationConstraint": None}
        adapter = make_adapter({"s3": s3})

        result = adapter.execute("aws.s3.get_bucket_location", {"bucket": "a"}, CREDS)

        s3.get_bucket_location.assert_called_once_with(Bucket="a")
        assert result["region"] == "us-east-1"

    def test_bucket_versioning(self):
        s3 = MagicMock()
        s3.get_bucket_versioning.return_value = {}
        adapter = make_adapter({"s3": s3})

        got = adapter.execute("aws.s3.get_bucket_versioning", {"bucket": "a"}, CREDS)
        put = adapter.execute(
            "aws.s3.put_bucket_versioning", {"bucket": "a", "status": "Enabled"}, CREDS
        )

        assert got["status"] == "Disabled"
        s3.put_bucket_versioning.assert_called_once_with(
            Bucket="a", VersioningConfiguration={"Status": "Enabled"}
        )
        assert put["status"] == "updated"

    def test_put_bucket_versioning_rejects_bad_status(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.s3.put_bucket_versioning", {"bucket": "a", "status": "On"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_bucket_tagging(self):
        s3 = MagicMock()
        s3.get_bucket_tagging.return_value = {
            "TagSet": [{"Key": "env", "Value": "prod"}]
        }
        adapter = make_adapter({"s3": s3})

        got = adapter.execute("aws.s3.get_bucket_tagging", {"bucket": "a"}, CREDS)
        adapter.execute(
            "aws.s3.put_bucket_tagging", {"bucket": "a", "tags": {"env": "dev"}}, CREDS
        )
        deleted = adapter.execute(
            "aws.s3.delete_bucket_tagging", {"bucket": "a"}, CREDS
        )

        assert got["tags"] == {"env": "prod"}
        s3.put_bucket_tagging.assert_called_once_with(
            Bucket="a", Tagging={"TagSet": [{"Key": "env", "Value": "dev"}]}
        )
        s3.delete_bucket_tagging.assert_called_once_with(Bucket="a")
        assert deleted["status"] == "deleted"

    def test_no_such_tag_set_maps_to_not_found(self):
        s3 = MagicMock()
        s3.get_bucket_tagging.side_effect = make_client_error(
            "NoSuchTagSet", status=404
        )
        adapter = make_adapter({"s3": s3})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.s3.get_bucket_tagging", {"bucket": "a"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_bucket_policy(self):
        s3 = MagicMock()
        s3.get_bucket_policy.return_value = {"Policy": '{"Version": "2012-10-17"}'}
        adapter = make_adapter({"s3": s3})

        got = adapter.execute("aws.s3.get_bucket_policy", {"bucket": "a"}, CREDS)
        adapter.execute(
            "aws.s3.put_bucket_policy",
            {"bucket": "a", "policy": {"Version": "2012-10-17"}},
            CREDS,
        )
        adapter.execute("aws.s3.delete_bucket_policy", {"bucket": "a"}, CREDS)

        assert got["policy"] == {"Version": "2012-10-17"}
        s3.put_bucket_policy.assert_called_once_with(
            Bucket="a", Policy='{"Version": "2012-10-17"}'
        )
        s3.delete_bucket_policy.assert_called_once_with(Bucket="a")

    def test_bucket_lifecycle(self):
        s3 = MagicMock()
        rules = [
            {
                "ID": "expire",
                "Status": "Enabled",
                "Filter": {},
                "Expiration": {"Days": 30},
            }
        ]
        s3.get_bucket_lifecycle_configuration.return_value = {"Rules": rules}
        adapter = make_adapter({"s3": s3})

        got = adapter.execute("aws.s3.get_bucket_lifecycle", {"bucket": "a"}, CREDS)
        adapter.execute(
            "aws.s3.put_bucket_lifecycle", {"bucket": "a", "rules": rules}, CREDS
        )
        adapter.execute("aws.s3.delete_bucket_lifecycle", {"bucket": "a"}, CREDS)

        assert got["rules"][0]["ID"] == "expire"
        s3.put_bucket_lifecycle_configuration.assert_called_once_with(
            Bucket="a", LifecycleConfiguration={"Rules": rules}
        )
        s3.delete_bucket_lifecycle.assert_called_once_with(Bucket="a")

    def test_get_bucket_encryption(self):
        s3 = MagicMock()
        s3.get_bucket_encryption.return_value = {
            "ServerSideEncryptionConfiguration": {
                "Rules": [
                    {
                        "ApplyServerSideEncryptionByDefault": {
                            "SSEAlgorithm": "aws:kms",
                            "KMSMasterKeyID": "key-1",
                        },
                        "BucketKeyEnabled": True,
                    }
                ]
            }
        }
        adapter = make_adapter({"s3": s3})

        result = adapter.execute("aws.s3.get_bucket_encryption", {"bucket": "a"}, CREDS)

        s3.get_bucket_encryption.assert_called_once_with(Bucket="a")
        assert result["rules"][0]["sse_algorithm"] == "aws:kms"
        assert result["rules"][0]["bucket_key_enabled"] is True

    def test_public_access_block(self):
        s3 = MagicMock()
        s3.get_public_access_block.return_value = {
            "PublicAccessBlockConfiguration": {"BlockPublicAcls": True}
        }
        adapter = make_adapter({"s3": s3})

        got = adapter.execute("aws.s3.get_public_access_block", {"bucket": "a"}, CREDS)
        adapter.execute(
            "aws.s3.put_public_access_block",
            {"bucket": "a", "block_public_policy": False},
            CREDS,
        )
        adapter.execute("aws.s3.delete_public_access_block", {"bucket": "a"}, CREDS)

        assert got["block_public_acls"] is True
        s3.put_public_access_block.assert_called_once_with(
            Bucket="a",
            PublicAccessBlockConfiguration={
                "BlockPublicAcls": True,
                "IgnorePublicAcls": True,
                "BlockPublicPolicy": False,
                "RestrictPublicBuckets": True,
            },
        )
        s3.delete_public_access_block.assert_called_once_with(Bucket="a")

    def test_bucket_cors(self):
        s3 = MagicMock()
        rules = [{"AllowedMethods": ["GET"], "AllowedOrigins": ["*"]}]
        s3.get_bucket_cors.return_value = {"CORSRules": rules}
        adapter = make_adapter({"s3": s3})

        got = adapter.execute("aws.s3.get_bucket_cors", {"bucket": "a"}, CREDS)
        adapter.execute(
            "aws.s3.put_bucket_cors", {"bucket": "a", "cors_rules": rules}, CREDS
        )
        adapter.execute("aws.s3.delete_bucket_cors", {"bucket": "a"}, CREDS)

        assert got["cors_rules"] == rules
        s3.put_bucket_cors.assert_called_once_with(
            Bucket="a", CORSConfiguration={"CORSRules": rules}
        )
        s3.delete_bucket_cors.assert_called_once_with(Bucket="a")

    def test_object_tagging(self):
        s3 = MagicMock()
        s3.get_object_tagging.return_value = {
            "VersionId": "v1",
            "TagSet": [{"Key": "team", "Value": "ops"}],
        }
        s3.put_object_tagging.return_value = {"VersionId": "v1"}
        adapter = make_adapter({"s3": s3})

        got = adapter.execute(
            "aws.s3.get_object_tagging", {"bucket": "a", "key": "k"}, CREDS
        )
        put = adapter.execute(
            "aws.s3.put_object_tagging",
            {"bucket": "a", "key": "k", "version_id": "v1", "tags": {"team": "dev"}},
            CREDS,
        )
        adapter.execute(
            "aws.s3.delete_object_tagging", {"bucket": "a", "key": "k"}, CREDS
        )

        assert got["tags"] == {"team": "ops"}
        s3.put_object_tagging.assert_called_once_with(
            Bucket="a",
            Key="k",
            Tagging={"TagSet": [{"Key": "team", "Value": "dev"}]},
            VersionId="v1",
        )
        assert put["version_id"] == "v1"
        s3.delete_object_tagging.assert_called_once_with(Bucket="a", Key="k")

    def test_multipart_uploads(self):
        s3 = MagicMock()
        s3.list_multipart_uploads.return_value = {
            "Uploads": [{"Key": "big.bin", "UploadId": "u1"}],
            "IsTruncated": False,
        }
        adapter = make_adapter({"s3": s3})

        listed = adapter.execute(
            "aws.s3.list_multipart_uploads", {"bucket": "alpha"}, CREDS
        )
        aborted = adapter.execute(
            "aws.s3.abort_multipart_upload",
            {"bucket": "alpha", "key": "big.bin", "upload_id": "u1"},
            CREDS,
        )

        assert listed["uploads"][0]["upload_id"] == "u1"
        s3.abort_multipart_upload.assert_called_once_with(
            Bucket="alpha", Key="big.bin", UploadId="u1"
        )
        assert aborted["status"] == "aborted"


# --- EC2 inventory, networking, volumes, images ---

EC2_FILTER = [{"Name": "tag:env", "Values": ["prod"]}]

EC2_LIST_CASES = [
    (
        "aws.ec2.list_images",
        "describe_images",
        {},
        {"Owners": ["self"]},
        {"Images": [{"ImageId": "ami-1", "Name": "base"}]},
        "images",
        "image_id",
        "ami-1",
    ),
    (
        "aws.ec2.list_vpcs",
        "describe_vpcs",
        {"filters": EC2_FILTER, "max_results": 5},
        {"Filters": EC2_FILTER, "MaxResults": 5},
        {"Vpcs": [{"VpcId": "vpc-1", "Tags": [{"Key": "env", "Value": "prod"}]}]},
        "vpcs",
        "tags",
        {"env": "prod"},
    ),
    (
        "aws.ec2.list_subnets",
        "describe_subnets",
        {"subnet_ids": ["subnet-1"]},
        {"SubnetIds": ["subnet-1"]},
        {"Subnets": [{"SubnetId": "subnet-1", "VpcId": "vpc-1"}]},
        "subnets",
        "vpc_id",
        "vpc-1",
    ),
    (
        "aws.ec2.list_key_pairs",
        "describe_key_pairs",
        {"key_names": ["ops"]},
        {"KeyNames": ["ops"]},
        {"KeyPairs": [{"KeyName": "ops", "KeyFingerprint": "ab:cd"}]},
        "key_pairs",
        "key_fingerprint",
        "ab:cd",
    ),
    (
        "aws.ec2.list_snapshots",
        "describe_snapshots",
        {"next_token": "t1"},
        {"OwnerIds": ["self"], "NextToken": "t1"},
        {"Snapshots": [{"SnapshotId": "snap-1", "State": "completed"}]},
        "snapshots",
        "state",
        "completed",
    ),
    (
        "aws.ec2.list_addresses",
        "describe_addresses",
        {},
        {},
        {"Addresses": [{"PublicIp": "1.2.3.4", "AllocationId": "eipalloc-1"}]},
        "addresses",
        "allocation_id",
        "eipalloc-1",
    ),
    (
        "aws.ec2.list_availability_zones",
        "describe_availability_zones",
        {"all_availability_zones": True},
        {"AllAvailabilityZones": True},
        {"AvailabilityZones": [{"ZoneName": "us-west-2a", "State": "available"}]},
        "availability_zones",
        "zone_name",
        "us-west-2a",
    ),
    (
        "aws.ec2.list_route_tables",
        "describe_route_tables",
        {},
        {},
        {"RouteTables": [{"RouteTableId": "rtb-1", "Routes": [{"GatewayId": "igw"}]}]},
        "route_tables",
        "route_table_id",
        "rtb-1",
    ),
    (
        "aws.ec2.list_internet_gateways",
        "describe_internet_gateways",
        {},
        {},
        {"InternetGateways": [{"InternetGatewayId": "igw-1"}]},
        "internet_gateways",
        "internet_gateway_id",
        "igw-1",
    ),
    (
        "aws.ec2.list_nat_gateways",
        "describe_nat_gateways",
        {"filters": EC2_FILTER},
        {"Filter": EC2_FILTER},
        {"NatGateways": [{"NatGatewayId": "nat-1", "State": "available"}]},
        "nat_gateways",
        "nat_gateway_id",
        "nat-1",
    ),
    (
        "aws.ec2.list_network_interfaces",
        "describe_network_interfaces",
        {},
        {},
        {
            "NetworkInterfaces": [
                {
                    "NetworkInterfaceId": "eni-1",
                    "Attachment": {"InstanceId": "i-1"},
                    "Groups": [{"GroupId": "sg-1"}],
                }
            ]
        },
        "network_interfaces",
        "security_groups",
        ["sg-1"],
    ),
    (
        "aws.ec2.list_launch_templates",
        "describe_launch_templates",
        {},
        {},
        {
            "LaunchTemplates": [
                {"LaunchTemplateId": "lt-1", "LaunchTemplateName": "web"}
            ]
        },
        "launch_templates",
        "launch_template_name",
        "web",
    ),
    (
        "aws.ec2.list_instance_status",
        "describe_instance_status",
        {"include_all_instances": True},
        {"IncludeAllInstances": True},
        {
            "InstanceStatuses": [
                {
                    "InstanceId": "i-1",
                    "InstanceState": {"Name": "running"},
                    "InstanceStatus": {"Status": "ok"},
                    "SystemStatus": {"Status": "impaired"},
                }
            ]
        },
        "statuses",
        "system_status",
        "impaired",
    ),
    (
        "aws.ec2.list_instance_types",
        "describe_instance_types",
        {"instance_types": ["t3.micro"]},
        {"InstanceTypes": ["t3.micro"]},
        {
            "InstanceTypes": [
                {
                    "InstanceType": "t3.micro",
                    "VCpuInfo": {"DefaultVCpus": 2},
                    "MemoryInfo": {"SizeInMiB": 1024},
                }
            ]
        },
        "instance_types",
        "memory_mib",
        1024,
    ),
]


class TestEC2Inventory:
    @pytest.mark.parametrize(
        "cap,method,params,expected,response,key,field,value", EC2_LIST_CASES
    )
    def test_list(self, cap, method, params, expected, response, key, field, value):
        ec2 = MagicMock()
        getattr(ec2, method).return_value = {**response, "NextToken": "n2"}
        adapter = make_adapter({"ec2": ec2})

        result = adapter.execute(cap, params, CREDS)

        getattr(ec2, method).assert_called_once_with(**expected)
        assert result[key][0][field] == value

    @pytest.mark.parametrize(
        "cap,method,cap_limit",
        [
            ("aws.ec2.list_route_tables", "describe_route_tables", 100),
            ("aws.ec2.list_instance_types", "describe_instance_types", 100),
            ("aws.ec2.list_launch_templates", "describe_launch_templates", 200),
            ("aws.ec2.list_vpcs", "describe_vpcs", 1000),
        ],
    )
    def test_max_results_clamped_per_operation(self, cap, method, cap_limit):
        from capabilities import CAPABILITIES

        ec2 = MagicMock()
        getattr(ec2, method).return_value = {}
        adapter = make_adapter({"ec2": ec2})

        adapter.execute(cap, {"max_results": 5000, "next_token": "n1"}, CREDS)

        getattr(ec2, method).assert_called_once_with(
            MaxResults=cap_limit, NextToken="n1"
        )
        schema = next(c for c in CAPABILITIES if c["capability_id"] == cap)
        props = schema["parameter_schema"]["properties"]
        assert props["max_results"]["maximum"] == cap_limit

    @pytest.mark.parametrize(
        "cap,method,id_param,id_key",
        [
            (
                "aws.ec2.list_instance_status",
                "describe_instance_status",
                "instance_ids",
                "InstanceIds",
            ),
            (
                "aws.ec2.list_network_interfaces",
                "describe_network_interfaces",
                "network_interface_ids",
                "NetworkInterfaceIds",
            ),
        ],
    )
    def test_ids_drop_pagination(self, cap, method, id_param, id_key):
        ec2 = MagicMock()
        getattr(ec2, method).return_value = {}
        adapter = make_adapter({"ec2": ec2})

        adapter.execute(
            cap, {id_param: ["x-1"], "max_results": 10, "next_token": "n1"}, CREDS
        )

        getattr(ec2, method).assert_called_once_with(**{id_key: ["x-1"]})

    def test_list_images_by_id_skips_owner_default(self):
        ec2 = MagicMock()
        ec2.describe_images.return_value = {"Images": []}
        adapter = make_adapter({"ec2": ec2})

        adapter.execute("aws.ec2.list_images", {"image_ids": ["ami-9"]}, CREDS)

        ec2.describe_images.assert_called_once_with(ImageIds=["ami-9"])

    def test_list_regions(self):
        ec2 = MagicMock()
        ec2.describe_regions.return_value = {
            "Regions": [
                {"RegionName": "eu-west-1", "OptInStatus": "opt-in-not-required"}
            ]
        }
        adapter = make_adapter({"ec2": ec2})

        result = adapter.execute("aws.ec2.list_regions", {"all_regions": True}, CREDS)

        ec2.describe_regions.assert_called_once_with(AllRegions=True)
        assert result["regions"][0]["region_name"] == "eu-west-1"

    def test_get_console_output_decodes(self):
        ec2 = MagicMock()
        ec2.get_console_output.return_value = {
            "InstanceId": "i-1",
            "Output": "Ym9vdCBvaw==",
        }
        adapter = make_adapter({"ec2": ec2})

        result = adapter.execute(
            "aws.ec2.get_console_output", {"instance_id": "i-1", "latest": True}, CREDS
        )

        ec2.get_console_output.assert_called_once_with(InstanceId="i-1", Latest=True)
        assert result["output"] == "boot ok"


class TestEC2Writes:
    def test_run_instances(self):
        ec2 = MagicMock()
        ec2.run_instances.return_value = {
            "ReservationId": "r-1",
            "Instances": [{"InstanceId": "i-9", "State": {"Name": "pending"}}],
        }
        adapter = make_adapter({"ec2": ec2})

        result = adapter.execute(
            "aws.ec2.run_instances",
            {
                "image_id": "ami-1",
                "instance_type": "t3.micro",
                "count": 2,
                "subnet_id": "subnet-1",
                "iam_instance_profile_name": "web",
                "tags": {"Name": "web"},
                "client_token": "tok-1",
            },
            CREDS,
        )

        ec2.run_instances.assert_called_once_with(
            ImageId="ami-1",
            InstanceType="t3.micro",
            MinCount=2,
            MaxCount=2,
            ClientToken="tok-1",
            SubnetId="subnet-1",
            IamInstanceProfile={"Name": "web"},
            TagSpecifications=[
                {"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": "web"}]}
            ],
        )
        assert result["instances"][0]["instance_id"] == "i-9"

    def test_run_instances_requires_client_token(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ec2.run_instances",
                {"image_id": "ami-1", "instance_type": "t3.micro"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_tags(self):
        ec2 = MagicMock()
        adapter = make_adapter({"ec2": ec2})

        adapter.execute(
            "aws.ec2.create_tags",
            {"resource_ids": ["i-1"], "tags": {"env": "prod"}},
            CREDS,
        )
        adapter.execute(
            "aws.ec2.delete_tags", {"resource_ids": ["i-1"], "tag_keys": ["env"]}, CREDS
        )

        ec2.create_tags.assert_called_once_with(
            Resources=["i-1"], Tags=[{"Key": "env", "Value": "prod"}]
        )
        ec2.delete_tags.assert_called_once_with(
            Resources=["i-1"], Tags=[{"Key": "env"}]
        )

    def test_security_group_lifecycle(self):
        ec2 = MagicMock()
        ec2.create_security_group.return_value = {"GroupId": "sg-9"}
        ec2.authorize_security_group_ingress.return_value = {
            "Return": True,
            "SecurityGroupRules": [
                {"SecurityGroupRuleId": "sgr-1", "IpProtocol": "tcp", "FromPort": 443}
            ],
        }
        adapter = make_adapter({"ec2": ec2})
        perms = [
            {
                "IpProtocol": "tcp",
                "FromPort": 443,
                "ToPort": 443,
                "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
            }
        ]

        created = adapter.execute(
            "aws.ec2.create_security_group",
            {"group_name": "web", "description": "web", "vpc_id": "vpc-1"},
            CREDS,
        )
        rules = adapter.execute(
            "aws.ec2.authorize_security_group_ingress",
            {"group_id": "sg-9", "ip_permissions": perms},
            CREDS,
        )
        for cap, method in [
            ("aws.ec2.revoke_security_group_ingress", "revoke_security_group_ingress"),
            (
                "aws.ec2.authorize_security_group_egress",
                "authorize_security_group_egress",
            ),
            ("aws.ec2.revoke_security_group_egress", "revoke_security_group_egress"),
        ]:
            getattr(ec2, method).return_value = {"Return": True}
            adapter.execute(cap, {"group_id": "sg-9", "ip_permissions": perms}, CREDS)
            getattr(ec2, method).assert_called_once_with(
                GroupId="sg-9", IpPermissions=perms
            )
        deleted = adapter.execute(
            "aws.ec2.delete_security_group", {"group_id": "sg-9"}, CREDS
        )

        ec2.create_security_group.assert_called_once_with(
            GroupName="web", Description="web", VpcId="vpc-1"
        )
        assert created["group_id"] == "sg-9"
        assert rules["rules"][0]["rule_id"] == "sgr-1"
        ec2.delete_security_group.assert_called_once_with(GroupId="sg-9")
        assert deleted["status"] == "deleted"

    def test_volume_lifecycle(self):
        ec2 = MagicMock()
        ec2.create_volume.return_value = {"VolumeId": "vol-9", "State": "creating"}
        ec2.attach_volume.return_value = {
            "VolumeId": "vol-9",
            "InstanceId": "i-1",
            "Device": "/dev/sdf",
            "State": "attaching",
        }
        ec2.detach_volume.return_value = {"VolumeId": "vol-9", "State": "detaching"}
        adapter = make_adapter({"ec2": ec2})

        created = adapter.execute(
            "aws.ec2.create_volume",
            {
                "availability_zone": "us-west-2a",
                "size": 20,
                "volume_type": "gp3",
                "encrypted": True,
                "client_token": "tok-2",
            },
            CREDS,
        )
        attached = adapter.execute(
            "aws.ec2.attach_volume",
            {"volume_id": "vol-9", "instance_id": "i-1", "device": "/dev/sdf"},
            CREDS,
        )
        detached = adapter.execute(
            "aws.ec2.detach_volume", {"volume_id": "vol-9", "force": True}, CREDS
        )
        adapter.execute("aws.ec2.delete_volume", {"volume_id": "vol-9"}, CREDS)

        ec2.create_volume.assert_called_once_with(
            AvailabilityZone="us-west-2a",
            Size=20,
            VolumeType="gp3",
            Encrypted=True,
            ClientToken="tok-2",
        )
        assert created["volume_id"] == "vol-9"
        assert attached["state"] == "attaching"
        ec2.detach_volume.assert_called_once_with(VolumeId="vol-9", Force=True)
        assert detached["state"] == "detaching"
        ec2.delete_volume.assert_called_once_with(VolumeId="vol-9")

    def test_create_volume_needs_size_or_snapshot(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ec2.create_volume", {"availability_zone": "us-west-2a"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_snapshot(self):
        ec2 = MagicMock()
        adapter = make_adapter({"ec2": ec2})

        result = adapter.execute(
            "aws.ec2.delete_snapshot", {"snapshot_id": "snap-1"}, CREDS
        )

        ec2.delete_snapshot.assert_called_once_with(SnapshotId="snap-1")
        assert result["snapshot_id"] == "snap-1"

    def test_elastic_ip_lifecycle(self):
        ec2 = MagicMock()
        ec2.allocate_address.return_value = {
            "PublicIp": "3.3.3.3",
            "AllocationId": "eipalloc-9",
            "Domain": "vpc",
        }
        ec2.associate_address.return_value = {"AssociationId": "eipassoc-1"}
        adapter = make_adapter({"ec2": ec2})

        allocated = adapter.execute("aws.ec2.allocate_address", {}, CREDS)
        associated = adapter.execute(
            "aws.ec2.associate_address",
            {"allocation_id": "eipalloc-9", "instance_id": "i-1"},
            CREDS,
        )
        adapter.execute(
            "aws.ec2.disassociate_address", {"association_id": "eipassoc-1"}, CREDS
        )
        adapter.execute(
            "aws.ec2.release_address", {"allocation_id": "eipalloc-9"}, CREDS
        )

        ec2.allocate_address.assert_called_once_with(Domain="vpc")
        assert allocated["public_ip"] == "3.3.3.3"
        ec2.associate_address.assert_called_once_with(
            AllocationId="eipalloc-9", InstanceId="i-1"
        )
        assert associated["association_id"] == "eipassoc-1"
        ec2.disassociate_address.assert_called_once_with(AssociationId="eipassoc-1")
        ec2.release_address.assert_called_once_with(AllocationId="eipalloc-9")

    def test_associate_address_needs_target(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ec2.associate_address", {"allocation_id": "eipalloc-9"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_key_pairs(self):
        ec2 = MagicMock()
        ec2.import_key_pair.return_value = {
            "KeyName": "ops",
            "KeyPairId": "key-1",
            "KeyFingerprint": "ff",
        }
        adapter = make_adapter({"ec2": ec2})

        imported = adapter.execute(
            "aws.ec2.import_key_pair",
            {"key_name": "ops", "public_key_material": "ssh-ed25519 AAAA"},
            CREDS,
        )
        adapter.execute("aws.ec2.delete_key_pair", {"key_name": "ops"}, CREDS)

        ec2.import_key_pair.assert_called_once_with(
            KeyName="ops", PublicKeyMaterial=b"ssh-ed25519 AAAA"
        )
        assert imported["key_pair_id"] == "key-1"
        ec2.delete_key_pair.assert_called_once_with(KeyName="ops")

    def test_images(self):
        ec2 = MagicMock()
        ec2.create_image.return_value = {"ImageId": "ami-9"}
        adapter = make_adapter({"ec2": ec2})

        created = adapter.execute(
            "aws.ec2.create_image",
            {"instance_id": "i-1", "name": "golden", "no_reboot": True},
            CREDS,
        )
        adapter.execute("aws.ec2.deregister_image", {"image_id": "ami-9"}, CREDS)

        ec2.create_image.assert_called_once_with(
            InstanceId="i-1", Name="golden", NoReboot=True
        )
        assert created["image_id"] == "ami-9"
        ec2.deregister_image.assert_called_once_with(ImageId="ami-9")

    def test_modify_instance_type(self):
        ec2 = MagicMock()
        adapter = make_adapter({"ec2": ec2})

        adapter.execute(
            "aws.ec2.modify_instance_type",
            {"instance_id": "i-1", "instance_type": "t3.large"},
            CREDS,
        )

        ec2.modify_instance_attribute.assert_called_once_with(
            InstanceId="i-1", InstanceType={"Value": "t3.large"}
        )


# --- Lambda configuration, versions, aliases, concurrency ---


FN_ARN = "arn:aws:lambda:us-west-2:123:function:fn-a"


class TestLambdaManagement:
    def test_get_function_configuration_hides_env_values(self):
        lam = MagicMock()
        lam.get_function_configuration.return_value = {
            "FunctionName": "fn-a",
            "State": "Active",
            "Environment": {"Variables": {"DB_PASSWORD": "hunter2", "STAGE": "prod"}},
            "Layers": [{"Arn": "arn:layer:1"}],
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.get_function_configuration",
            {"function_name": "fn-a", "qualifier": "prod"},
            CREDS,
        )

        lam.get_function_configuration.assert_called_once_with(
            FunctionName="fn-a", Qualifier="prod"
        )
        fn = result["function"]
        assert fn["environment_variable_names"] == ["DB_PASSWORD", "STAGE"]
        assert "hunter2" not in str(result)
        assert fn["layers"] == ["arn:layer:1"]

    def test_update_function_configuration(self):
        lam = MagicMock()
        lam.update_function_configuration.return_value = {
            "FunctionName": "fn-a",
            "MemorySize": 512,
            "Environment": {"Variables": {"K": "secret"}},
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.update_function_configuration",
            {"function_name": "fn-a", "memory_size": 512, "environment": {"K": "v"}},
            CREDS,
        )

        lam.update_function_configuration.assert_called_once_with(
            FunctionName="fn-a", MemorySize=512, Environment={"Variables": {"K": "v"}}
        )
        assert result["function"]["memory_size"] == 512
        assert "secret" not in str(result)

    def test_update_function_configuration_needs_a_change(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.lambda.update_function_configuration",
                {"function_name": "fn-a"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_function_from_zip(self):
        lam = MagicMock()
        lam.create_function.return_value = {
            "FunctionName": "fn-new",
            "State": "Pending",
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.create_function",
            {
                "function_name": "fn-new",
                "role": "arn:aws:iam::123:role/exec",
                "runtime": "python3.12",
                "handler": "app.handler",
                "zip_file": "UEsDBA==",
                "publish": True,
            },
            CREDS,
        )

        lam.create_function.assert_called_once_with(
            FunctionName="fn-new",
            Role="arn:aws:iam::123:role/exec",
            Code={"ZipFile": b"PK\x03\x04"},
            Runtime="python3.12",
            Handler="app.handler",
            Publish=True,
        )
        assert result["function"]["state"] == "Pending"

    def test_create_function_rejects_bad_base64(self):
        lam = MagicMock()
        adapter = make_adapter({"lambda": lam})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.lambda.create_function",
                {
                    "function_name": "fn-a",
                    "role": "arn:aws:iam::123:role/exec",
                    "runtime": "python3.12",
                    "handler": "app.handler",
                    "zip_file": "not base64!",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        lam.create_function.assert_not_called()

    def test_create_function_from_image(self):
        lam = MagicMock()
        lam.create_function.return_value = {"FunctionName": "fn-img"}
        adapter = make_adapter({"lambda": lam})

        adapter.execute(
            "aws.lambda.create_function",
            {
                "function_name": "fn-img",
                "role": "arn:aws:iam::123:role/exec",
                "image_uri": "123.dkr.ecr.us-west-2.amazonaws.com/app:1",
            },
            CREDS,
        )

        call = lam.create_function.call_args.kwargs
        assert call["PackageType"] == "Image"
        assert call["Code"] == {"ImageUri": "123.dkr.ecr.us-west-2.amazonaws.com/app:1"}
        assert "Runtime" not in call

    def test_create_function_requires_code(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.lambda.create_function",
                {"function_name": "f", "role": "arn:aws:iam::123:role/r"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_function(self):
        lam = MagicMock()
        adapter = make_adapter({"lambda": lam})

        adapter.execute(
            "aws.lambda.delete_function",
            {"function_name": "fn-a", "qualifier": "3"},
            CREDS,
        )

        lam.delete_function.assert_called_once_with(FunctionName="fn-a", Qualifier="3")

    def test_versions(self):
        lam = MagicMock()
        lam.publish_version.return_value = {"FunctionName": "fn-a", "Version": "4"}
        lam.list_versions_by_function.return_value = {
            "Versions": [{"FunctionName": "fn-a", "Version": "$LATEST"}],
            "NextMarker": "m2",
        }
        adapter = make_adapter({"lambda": lam})

        published = adapter.execute(
            "aws.lambda.publish_version",
            {"function_name": "fn-a", "description": "release"},
            CREDS,
        )
        listed = adapter.execute(
            "aws.lambda.list_versions_by_function",
            {"function_name": "fn-a", "max_items": 20},
            CREDS,
        )

        lam.publish_version.assert_called_once_with(
            FunctionName="fn-a", Description="release"
        )
        assert published["function"]["version"] == "4"
        lam.list_versions_by_function.assert_called_once_with(
            FunctionName="fn-a", MaxItems=20
        )
        assert listed["next_marker"] == "m2"

    def test_aliases(self):
        lam = MagicMock()
        alias = {"Name": "prod", "FunctionVersion": "4", "AliasArn": FN_ARN + ":prod"}
        lam.list_aliases.return_value = {"Aliases": [alias]}
        lam.create_alias.return_value = alias
        lam.update_alias.return_value = {**alias, "FunctionVersion": "5"}
        adapter = make_adapter({"lambda": lam})

        listed = adapter.execute(
            "aws.lambda.list_aliases", {"function_name": "fn-a"}, CREDS
        )
        created = adapter.execute(
            "aws.lambda.create_alias",
            {"function_name": "fn-a", "name": "prod", "function_version": "4"},
            CREDS,
        )
        updated = adapter.execute(
            "aws.lambda.update_alias",
            {"function_name": "fn-a", "name": "prod", "function_version": "5"},
            CREDS,
        )
        adapter.execute(
            "aws.lambda.delete_alias", {"function_name": "fn-a", "name": "prod"}, CREDS
        )

        assert listed["aliases"][0]["name"] == "prod"
        lam.create_alias.assert_called_once_with(
            FunctionName="fn-a", Name="prod", FunctionVersion="4"
        )
        assert created["alias"]["function_version"] == "4"
        assert updated["alias"]["function_version"] == "5"
        lam.delete_alias.assert_called_once_with(FunctionName="fn-a", Name="prod")

    def test_list_event_source_mappings(self):
        lam = MagicMock()
        lam.list_event_source_mappings.return_value = {
            "EventSourceMappings": [
                {"UUID": "u1", "EventSourceArn": "arn:aws:sqs:q", "State": "Enabled"}
            ]
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.list_event_source_mappings", {"function_name": "fn-a"}, CREDS
        )

        lam.list_event_source_mappings.assert_called_once_with(FunctionName="fn-a")
        assert result["event_source_mappings"][0]["uuid"] == "u1"

    def test_concurrency(self):
        lam = MagicMock()
        lam.put_function_concurrency.return_value = {"ReservedConcurrentExecutions": 0}
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.put_function_concurrency",
            {"function_name": "fn-a", "reserved_concurrent_executions": 0},
            CREDS,
        )
        adapter.execute(
            "aws.lambda.delete_function_concurrency", {"function_name": "fn-a"}, CREDS
        )

        lam.put_function_concurrency.assert_called_once_with(
            FunctionName="fn-a", ReservedConcurrentExecutions=0
        )
        assert result["reserved_concurrent_executions"] == 0
        lam.delete_function_concurrency.assert_called_once_with(FunctionName="fn-a")

    def test_get_policy_parses_json(self):
        lam = MagicMock()
        lam.get_policy.return_value = {
            "Policy": '{"Statement": [{"Sid": "s3"}]}',
            "RevisionId": "r1",
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.get_policy", {"function_name": "fn-a"}, CREDS
        )

        lam.get_policy.assert_called_once_with(FunctionName="fn-a")
        assert result["policy"]["Statement"][0]["Sid"] == "s3"
        assert result["revision_id"] == "r1"

    def test_list_layers(self):
        lam = MagicMock()
        lam.list_layers.return_value = {
            "Layers": [
                {
                    "LayerName": "deps",
                    "LatestMatchingVersion": {"Version": 3, "LayerVersionArn": "arn:3"},
                }
            ]
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.list_layers", {"compatible_runtime": "python3.12"}, CREDS
        )

        lam.list_layers.assert_called_once_with(CompatibleRuntime="python3.12")
        assert result["layers"][0]["latest_version"] == 3

    def test_tags(self):
        lam = MagicMock()
        lam.list_tags.return_value = {"Tags": {"team": "ops"}}
        adapter = make_adapter({"lambda": lam})

        listed = adapter.execute(
            "aws.lambda.list_tags", {"function_arn": FN_ARN}, CREDS
        )
        adapter.execute(
            "aws.lambda.tag_resource",
            {"function_arn": FN_ARN, "tags": {"env": "prod"}},
            CREDS,
        )
        adapter.execute(
            "aws.lambda.untag_resource",
            {"function_arn": FN_ARN, "tag_keys": ["env"]},
            CREDS,
        )

        assert listed["tags"] == {"team": "ops"}
        lam.tag_resource.assert_called_once_with(Resource=FN_ARN, Tags={"env": "prod"})
        lam.untag_resource.assert_called_once_with(Resource=FN_ARN, TagKeys=["env"])

    def test_list_function_url_configs(self):
        lam = MagicMock()
        lam.list_function_url_configs.return_value = {
            "FunctionUrlConfigs": [
                {"FunctionUrl": "https://abc.lambda-url.aws/", "AuthType": "AWS_IAM"}
            ]
        }
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.list_function_url_configs", {"function_name": "fn-a"}, CREDS
        )

        lam.list_function_url_configs.assert_called_once_with(FunctionName="fn-a")
        assert result["function_urls"][0]["auth_type"] == "AWS_IAM"


# --- IAM identities, policies, access keys ---

POLICY_ARN = "arn:aws:iam::123:policy/ReadOnly"
TRUST = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {"Service": "ec2.amazonaws.com"},
            "Action": "sts:AssumeRole",
        }
    ],
}

IAM_LIST_CASES = [
    (
        "aws.iam.list_groups",
        "list_groups",
        {"path_prefix": "/ops/"},
        {"PathPrefix": "/ops/"},
        {"Groups": [{"GroupName": "ops"}]},
        "groups",
        "group_name",
        "ops",
    ),
    (
        "aws.iam.list_policies",
        "list_policies",
        {"only_attached": True, "max_items": 10},
        {"Scope": "Local", "OnlyAttached": True, "MaxItems": 10},
        {"Policies": [{"PolicyName": "ReadOnly", "Arn": POLICY_ARN}]},
        "policies",
        "arn",
        POLICY_ARN,
    ),
    (
        "aws.iam.list_attached_user_policies",
        "list_attached_user_policies",
        {"user_name": "alice"},
        {"UserName": "alice"},
        {"AttachedPolicies": [{"PolicyName": "ReadOnly", "PolicyArn": POLICY_ARN}]},
        "attached_policies",
        "policy_arn",
        POLICY_ARN,
    ),
    (
        "aws.iam.list_attached_role_policies",
        "list_attached_role_policies",
        {"role_name": "web", "marker": "m1"},
        {"RoleName": "web", "Marker": "m1"},
        {"AttachedPolicies": [{"PolicyName": "ReadOnly", "PolicyArn": POLICY_ARN}]},
        "attached_policies",
        "policy_name",
        "ReadOnly",
    ),
    (
        "aws.iam.list_user_policies",
        "list_user_policies",
        {"user_name": "alice"},
        {"UserName": "alice"},
        {"PolicyNames": ["inline-a"]},
        "policy_names",
        None,
        "inline-a",
    ),
    (
        "aws.iam.list_role_policies",
        "list_role_policies",
        {"role_name": "web"},
        {"RoleName": "web"},
        {"PolicyNames": ["inline-r"]},
        "policy_names",
        None,
        "inline-r",
    ),
    (
        "aws.iam.list_access_keys",
        "list_access_keys",
        {"user_name": "alice"},
        {"UserName": "alice"},
        {
            "AccessKeyMetadata": [
                {"AccessKeyId": "AKIAIOSFODNN7EXAMPLE", "Status": "Active"}
            ]
        },
        "access_keys",
        "status",
        "Active",
    ),
    (
        "aws.iam.list_mfa_devices",
        "list_mfa_devices",
        {},
        {},
        {"MFADevices": [{"UserName": "alice", "SerialNumber": "arn:mfa/alice"}]},
        "mfa_devices",
        "serial_number",
        "arn:mfa/alice",
    ),
    (
        "aws.iam.list_groups_for_user",
        "list_groups_for_user",
        {"user_name": "alice"},
        {"UserName": "alice"},
        {"Groups": [{"GroupName": "dev"}]},
        "groups",
        "group_name",
        "dev",
    ),
    (
        "aws.iam.list_instance_profiles",
        "list_instance_profiles",
        {},
        {},
        {
            "InstanceProfiles": [
                {"InstanceProfileName": "web", "Roles": [{"RoleName": "web-role"}]}
            ]
        },
        "instance_profiles",
        "roles",
        ["web-role"],
    ),
]


class TestIAMReads:
    @pytest.mark.parametrize(
        "cap,method,params,expected,response,key,field,value", IAM_LIST_CASES
    )
    def test_list(self, cap, method, params, expected, response, key, field, value):
        iam = MagicMock()
        getattr(iam, method).return_value = {
            **response,
            "IsTruncated": True,
            "Marker": "m2",
        }
        adapter = make_adapter({"iam": iam})

        result = adapter.execute(cap, params, CREDS)

        getattr(iam, method).assert_called_once_with(**expected)
        item = result[key][0]
        assert (item if field is None else item[field]) == value
        assert result["marker"] == "m2"
        assert result["is_truncated"] is True

    def test_get_user_defaults_to_caller(self):
        iam = MagicMock()
        iam.get_user.return_value = {"User": {"UserName": "me", "Arn": "arn:me"}}
        adapter = make_adapter({"iam": iam})

        result = adapter.execute("aws.iam.get_user", {}, CREDS)

        iam.get_user.assert_called_once_with()
        assert result["user"]["user_name"] == "me"

    def test_get_role_decodes_trust_policy(self):
        iam = MagicMock()
        iam.get_role.return_value = {
            "Role": {
                "RoleName": "web",
                "AssumeRolePolicyDocument": "%7B%22Version%22%3A%222012-10-17%22%7D",
            }
        }
        adapter = make_adapter({"iam": iam})

        result = adapter.execute("aws.iam.get_role", {"role_name": "web"}, CREDS)

        iam.get_role.assert_called_once_with(RoleName="web")
        assert result["role"]["assume_role_policy"] == {"Version": "2012-10-17"}

    def test_get_role_no_such_entity(self):
        iam = MagicMock()
        iam.get_role.side_effect = make_client_error("NoSuchEntity", status=404)
        adapter = make_adapter({"iam": iam})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.iam.get_role", {"role_name": "x"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_get_policy(self):
        iam = MagicMock()
        iam.get_policy.return_value = {
            "Policy": {"PolicyName": "ReadOnly", "DefaultVersionId": "v2"}
        }
        adapter = make_adapter({"iam": iam})

        result = adapter.execute(
            "aws.iam.get_policy", {"policy_arn": POLICY_ARN}, CREDS
        )

        iam.get_policy.assert_called_once_with(PolicyArn=POLICY_ARN)
        assert result["policy"]["default_version_id"] == "v2"

    def test_get_policy_version_resolves_default(self):
        iam = MagicMock()
        iam.get_policy.return_value = {"Policy": {"DefaultVersionId": "v2"}}
        iam.get_policy_version.return_value = {
            "PolicyVersion": {
                "VersionId": "v2",
                "IsDefaultVersion": True,
                "Document": "%7B%22Statement%22%3A%5B%5D%7D",
            }
        }
        adapter = make_adapter({"iam": iam})

        result = adapter.execute(
            "aws.iam.get_policy_version", {"policy_arn": POLICY_ARN}, CREDS
        )

        iam.get_policy_version.assert_called_once_with(
            PolicyArn=POLICY_ARN, VersionId="v2"
        )
        assert result["document"] == {"Statement": []}

    def test_get_account_summary(self):
        iam = MagicMock()
        iam.get_account_summary.return_value = {"SummaryMap": {"Users": 4}}
        adapter = make_adapter({"iam": iam})

        result = adapter.execute("aws.iam.get_account_summary", {}, CREDS)

        iam.get_account_summary.assert_called_once_with()
        assert result["summary"]["Users"] == 4


class TestIAMWrites:
    @pytest.mark.parametrize(
        "cap,method,params,expected",
        [
            (
                "aws.iam.attach_role_policy",
                "attach_role_policy",
                {"role_name": "web", "policy_arn": POLICY_ARN},
                {"RoleName": "web", "PolicyArn": POLICY_ARN},
            ),
            (
                "aws.iam.detach_role_policy",
                "detach_role_policy",
                {"role_name": "web", "policy_arn": POLICY_ARN},
                {"RoleName": "web", "PolicyArn": POLICY_ARN},
            ),
            (
                "aws.iam.attach_user_policy",
                "attach_user_policy",
                {"user_name": "alice", "policy_arn": POLICY_ARN},
                {"UserName": "alice", "PolicyArn": POLICY_ARN},
            ),
            (
                "aws.iam.detach_user_policy",
                "detach_user_policy",
                {"user_name": "alice", "policy_arn": POLICY_ARN},
                {"UserName": "alice", "PolicyArn": POLICY_ARN},
            ),
            (
                "aws.iam.delete_role",
                "delete_role",
                {"role_name": "web"},
                {"RoleName": "web"},
            ),
            (
                "aws.iam.delete_user",
                "delete_user",
                {"user_name": "alice"},
                {"UserName": "alice"},
            ),
            (
                "aws.iam.add_user_to_group",
                "add_user_to_group",
                {"group_name": "dev", "user_name": "alice"},
                {"GroupName": "dev", "UserName": "alice"},
            ),
            (
                "aws.iam.remove_user_from_group",
                "remove_user_from_group",
                {"group_name": "dev", "user_name": "alice"},
                {"GroupName": "dev", "UserName": "alice"},
            ),
            (
                "aws.iam.update_access_key",
                "update_access_key",
                {
                    "user_name": "alice",
                    "access_key_id": "AKIAIOSFODNN7EXAMPLE",
                    "status": "Inactive",
                },
                {
                    "UserName": "alice",
                    "AccessKeyId": "AKIAIOSFODNN7EXAMPLE",
                    "Status": "Inactive",
                },
            ),
            (
                "aws.iam.delete_access_key",
                "delete_access_key",
                {"access_key_id": "AKIAIOSFODNN7EXAMPLE"},
                {"AccessKeyId": "AKIAIOSFODNN7EXAMPLE"},
            ),
            (
                "aws.iam.delete_policy",
                "delete_policy",
                {"policy_arn": POLICY_ARN},
                {"PolicyArn": POLICY_ARN},
            ),
            (
                "aws.iam.update_assume_role_policy",
                "update_assume_role_policy",
                {"role_name": "web", "policy_document": TRUST},
                {"RoleName": "web", "PolicyDocument": json.dumps(TRUST)},
            ),
        ],
    )
    def test_simple_write(self, cap, method, params, expected):
        iam = MagicMock()
        adapter = make_adapter({"iam": iam})

        result = adapter.execute(cap, params, CREDS)

        getattr(iam, method).assert_called_once_with(**expected)
        assert result["status"]

    def test_update_access_key_rejects_bad_status(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.iam.update_access_key",
                {"access_key_id": "AKIAIOSFODNN7EXAMPLE", "status": "Off"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_role(self):
        iam = MagicMock()
        iam.create_role.return_value = {
            "Role": {"RoleName": "web", "RoleId": "AROA1", "Arn": "arn:role/web"}
        }
        adapter = make_adapter({"iam": iam})

        result = adapter.execute(
            "aws.iam.create_role",
            {"role_name": "web", "assume_role_policy": TRUST, "tags": {"team": "ops"}},
            CREDS,
        )

        iam.create_role.assert_called_once_with(
            RoleName="web",
            AssumeRolePolicyDocument=json.dumps(TRUST),
            Tags=[{"Key": "team", "Value": "ops"}],
        )
        assert result["arn"] == "arn:role/web"

    def test_create_user(self):
        iam = MagicMock()
        iam.create_user.return_value = {"User": {"UserName": "bob", "UserId": "AID2"}}
        adapter = make_adapter({"iam": iam})

        result = adapter.execute("aws.iam.create_user", {"user_name": "bob"}, CREDS)

        iam.create_user.assert_called_once_with(UserName="bob")
        assert result["user_id"] == "AID2"

    def test_create_policy_accepts_string_document(self):
        iam = MagicMock()
        iam.create_policy.return_value = {
            "Policy": {"PolicyName": "p", "Arn": "arn:policy/p"}
        }
        adapter = make_adapter({"iam": iam})

        result = adapter.execute(
            "aws.iam.create_policy",
            {"policy_name": "p", "policy_document": '{"Statement": []}'},
            CREDS,
        )

        iam.create_policy.assert_called_once_with(
            PolicyName="p", PolicyDocument='{"Statement": []}'
        )
        assert result["policy"]["arn"] == "arn:policy/p"


# --- CloudWatch Logs streams, events, Insights, retention ---


class TestLogsExtras:
    def test_describe_log_streams(self):
        logs = MagicMock()
        logs.describe_log_streams.return_value = {
            "logStreams": [{"logStreamName": "s1", "lastEventTimestamp": 1700}],
            "nextToken": "n2",
        }
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.describe_log_streams",
            {
                "log_group_name": "/svc/app",
                "order_by": "LastEventTime",
                "descending": True,
                "limit": 99,
            },
            CREDS,
        )

        logs.describe_log_streams.assert_called_once_with(
            logGroupName="/svc/app", orderBy="LastEventTime", descending=True, limit=50
        )
        assert result["log_streams"][0]["name"] == "s1"
        assert result["next_token"] == "n2"

    def test_get_log_events(self):
        logs = MagicMock()
        logs.get_log_events.return_value = {
            "events": [{"timestamp": 1, "message": "boot"}],
            "nextForwardToken": "f/1",
            "nextBackwardToken": "b/1",
        }
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.get_log_events",
            {
                "log_group_name": "/svc/app",
                "log_stream_name": "s1",
                "start_from_head": True,
                "limit": 5,
            },
            CREDS,
        )

        logs.get_log_events.assert_called_once_with(
            logGroupName="/svc/app", logStreamName="s1", startFromHead=True, limit=5
        )
        assert result["events"][0]["message"] == "boot"
        assert result["next_forward_token"] == "f/1"

    def test_log_group_lifecycle(self):
        logs = MagicMock()
        adapter = make_adapter({"logs": logs})

        adapter.execute(
            "aws.logs.create_log_group",
            {"log_group_name": "/app/web", "tags": {"env": "prod"}},
            CREDS,
        )
        adapter.execute(
            "aws.logs.put_retention_policy",
            {"log_group_name": "/app/web", "retention_in_days": 30},
            CREDS,
        )
        adapter.execute(
            "aws.logs.delete_retention_policy", {"log_group_name": "/app/web"}, CREDS
        )
        adapter.execute(
            "aws.logs.delete_log_group", {"log_group_name": "/app/web"}, CREDS
        )

        logs.create_log_group.assert_called_once_with(
            logGroupName="/app/web", tags={"env": "prod"}
        )
        logs.put_retention_policy.assert_called_once_with(
            logGroupName="/app/web", retentionInDays=30
        )
        logs.delete_retention_policy.assert_called_once_with(logGroupName="/app/web")
        logs.delete_log_group.assert_called_once_with(logGroupName="/app/web")

    def test_insights_query(self):
        logs = MagicMock()
        logs.start_query.return_value = {"queryId": "q-1"}
        logs.get_query_results.return_value = {
            "status": "Complete",
            "results": [
                [
                    {"field": "@timestamp", "value": "2026-01-01"},
                    {"field": "@message", "value": "hi"},
                ]
            ],
            "statistics": {"recordsMatched": 1.0},
        }
        logs.stop_query.return_value = {"success": True}
        adapter = make_adapter({"logs": logs})

        started = adapter.execute(
            "aws.logs.start_query",
            {
                "log_group_names": ["/svc/app"],
                "query_string": "fields @message",
                "start_time": 0,
                "end_time": 100,
            },
            CREDS,
        )
        results = adapter.execute(
            "aws.logs.get_query_results", {"query_id": "q-1"}, CREDS
        )
        stopped = adapter.execute("aws.logs.stop_query", {"query_id": "q-1"}, CREDS)

        logs.start_query.assert_called_once_with(
            logGroupNames=["/svc/app"],
            queryString="fields @message",
            startTime=0,
            endTime=100,
        )
        assert started["query_id"] == "q-1"
        assert results["results"][0] == {"@timestamp": "2026-01-01", "@message": "hi"}
        assert stopped["stopped"] is True

    def test_start_query_requires_time_range(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.logs.start_query",
                {"log_group_names": ["/a"], "query_string": "fields @message"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_describe_metric_filters(self):
        logs = MagicMock()
        logs.describe_metric_filters.return_value = {
            "metricFilters": [{"filterName": "errors", "filterPattern": "ERROR"}]
        }
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.describe_metric_filters", {"log_group_name": "/svc/app"}, CREDS
        )

        logs.describe_metric_filters.assert_called_once_with(logGroupName="/svc/app")
        assert result["metric_filters"][0]["filter_pattern"] == "ERROR"

    def test_describe_subscription_filters(self):
        logs = MagicMock()
        logs.describe_subscription_filters.return_value = {
            "subscriptionFilters": [
                {"filterName": "ship", "destinationArn": "arn:aws:kinesis:s"}
            ]
        }
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.describe_subscription_filters",
            {"log_group_name": "/svc/app"},
            CREDS,
        )

        logs.describe_subscription_filters.assert_called_once_with(
            logGroupName="/svc/app"
        )
        assert result["subscription_filters"][0]["destination_arn"].endswith(":s")


# --- CloudWatch metrics, alarms, dashboards ---


class TestCloudWatchExtras:
    def test_list_metrics(self):
        cw = MagicMock()
        cw.list_metrics.return_value = {
            "Metrics": [{"Namespace": "AWS/EC2", "MetricName": "CPUUtilization"}],
            "NextToken": "n2",
        }
        adapter = make_adapter({"cloudwatch": cw})

        result = adapter.execute(
            "aws.cloudwatch.list_metrics",
            {"namespace": "AWS/EC2", "recently_active": True},
            CREDS,
        )

        cw.list_metrics.assert_called_once_with(
            Namespace="AWS/EC2", RecentlyActive="PT3H"
        )
        assert result["metrics"][0]["metric_name"] == "CPUUtilization"
        assert result["next_token"] == "n2"

    def test_get_metric_data(self):
        cw = MagicMock()
        cw.get_metric_data.return_value = {
            "MetricDataResults": [
                {
                    "Id": "cpu",
                    "Timestamps": [_dt("2026-01-01T00:00:00")],
                    "Values": [12.5],
                    "StatusCode": "Complete",
                }
            ]
        }
        adapter = make_adapter({"cloudwatch": cw})
        queries = [
            {
                "Id": "cpu",
                "MetricStat": {
                    "Metric": {"Namespace": "AWS/EC2", "MetricName": "CPUUtilization"},
                    "Period": 300,
                    "Stat": "Average",
                },
            }
        ]

        result = adapter.execute(
            "aws.cloudwatch.get_metric_data",
            {
                "metric_data_queries": queries,
                "start_time": "2026-01-01T00:00:00Z",
                "end_time": "2026-01-02T00:00:00Z",
            },
            CREDS,
        )

        cw.get_metric_data.assert_called_once_with(
            MetricDataQueries=queries,
            StartTime="2026-01-01T00:00:00Z",
            EndTime="2026-01-02T00:00:00Z",
        )
        assert result["results"][0]["values"] == [12.5]
        assert result["results"][0]["timestamps"][0].startswith("2026-01-01")

    def test_describe_alarms(self):
        cw = MagicMock()
        cw.describe_alarms.return_value = {
            "MetricAlarms": [
                {"AlarmName": "cpu-high", "StateValue": "ALARM", "Threshold": 80.0}
            ]
        }
        adapter = make_adapter({"cloudwatch": cw})

        result = adapter.execute(
            "aws.cloudwatch.describe_alarms", {"state_value": "ALARM"}, CREDS
        )

        cw.describe_alarms.assert_called_once_with(StateValue="ALARM")
        assert result["alarms"][0]["alarm_name"] == "cpu-high"

    def test_describe_alarm_history(self):
        cw = MagicMock()
        cw.describe_alarm_history.return_value = {
            "AlarmHistoryItems": [
                {"AlarmName": "cpu-high", "HistorySummary": "OK to ALARM"}
            ]
        }
        adapter = make_adapter({"cloudwatch": cw})

        result = adapter.execute(
            "aws.cloudwatch.describe_alarm_history",
            {"alarm_name": "cpu-high", "history_item_type": "StateUpdate"},
            CREDS,
        )

        cw.describe_alarm_history.assert_called_once_with(
            AlarmName="cpu-high", HistoryItemType="StateUpdate"
        )
        assert result["history"][0]["summary"] == "OK to ALARM"

    def test_put_metric_alarm(self):
        cw = MagicMock()
        adapter = make_adapter({"cloudwatch": cw})

        result = adapter.execute(
            "aws.cloudwatch.put_metric_alarm",
            {
                "alarm_name": "cpu-high",
                "namespace": "AWS/EC2",
                "metric_name": "CPUUtilization",
                "statistic": "Average",
                "period": 300,
                "evaluation_periods": 2,
                "threshold": 80,
                "comparison_operator": "GreaterThanThreshold",
                "alarm_actions": ["arn:aws:sns:us-west-2:123:ops"],
            },
            CREDS,
        )

        cw.put_metric_alarm.assert_called_once_with(
            AlarmName="cpu-high",
            Namespace="AWS/EC2",
            MetricName="CPUUtilization",
            Statistic="Average",
            Period=300,
            EvaluationPeriods=2,
            Threshold=80.0,
            ComparisonOperator="GreaterThanThreshold",
            AlarmActions=["arn:aws:sns:us-west-2:123:ops"],
        )
        assert result["status"] == "saved"

    def test_put_metric_alarm_accepts_zero_threshold(self):
        cw = MagicMock()
        adapter = make_adapter({"cloudwatch": cw})

        adapter.execute(
            "aws.cloudwatch.put_metric_alarm",
            {
                "alarm_name": "errors",
                "namespace": "App",
                "metric_name": "Errors",
                "statistic": "Sum",
                "period": 60,
                "evaluation_periods": 1,
                "threshold": 0,
                "comparison_operator": "GreaterThanThreshold",
            },
            CREDS,
        )

        assert cw.put_metric_alarm.call_args.kwargs["Threshold"] == 0.0

    def test_alarm_management(self):
        cw = MagicMock()
        adapter = make_adapter({"cloudwatch": cw})
        names = {"alarm_names": ["cpu-high"]}

        adapter.execute("aws.cloudwatch.disable_alarm_actions", names, CREDS)
        adapter.execute("aws.cloudwatch.enable_alarm_actions", names, CREDS)
        adapter.execute(
            "aws.cloudwatch.set_alarm_state",
            {"alarm_name": "cpu-high", "state_value": "ALARM", "state_reason": "test"},
            CREDS,
        )
        adapter.execute("aws.cloudwatch.delete_alarms", names, CREDS)

        cw.disable_alarm_actions.assert_called_once_with(AlarmNames=["cpu-high"])
        cw.enable_alarm_actions.assert_called_once_with(AlarmNames=["cpu-high"])
        cw.set_alarm_state.assert_called_once_with(
            AlarmName="cpu-high", StateValue="ALARM", StateReason="test"
        )
        cw.delete_alarms.assert_called_once_with(AlarmNames=["cpu-high"])

    def test_put_metric_data(self):
        cw = MagicMock()
        adapter = make_adapter({"cloudwatch": cw})
        data = [{"MetricName": "Signups", "Value": 3, "Unit": "Count"}]

        result = adapter.execute(
            "aws.cloudwatch.put_metric_data",
            {"namespace": "App", "metric_data": data},
            CREDS,
        )

        cw.put_metric_data.assert_called_once_with(Namespace="App", MetricData=data)
        assert result["count"] == 1

    def test_put_metric_data_rejects_aws_namespace(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.cloudwatch.put_metric_data",
                {"namespace": "AWS/EC2", "metric_data": [{"MetricName": "x"}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_dashboards(self):
        cw = MagicMock()
        cw.list_dashboards.return_value = {
            "DashboardEntries": [{"DashboardName": "ops", "Size": 120}]
        }
        cw.get_dashboard.return_value = {
            "DashboardName": "ops",
            "DashboardBody": '{"widgets": []}',
        }
        cw.put_dashboard.return_value = {"DashboardValidationMessages": []}
        adapter = make_adapter({"cloudwatch": cw})

        listed = adapter.execute("aws.cloudwatch.list_dashboards", {}, CREDS)
        got = adapter.execute(
            "aws.cloudwatch.get_dashboard", {"dashboard_name": "ops"}, CREDS
        )
        put = adapter.execute(
            "aws.cloudwatch.put_dashboard",
            {"dashboard_name": "ops", "dashboard_body": {"widgets": []}},
            CREDS,
        )
        adapter.execute(
            "aws.cloudwatch.delete_dashboards", {"dashboard_names": ["ops"]}, CREDS
        )

        assert listed["dashboards"][0]["dashboard_name"] == "ops"
        assert got["dashboard_body"] == {"widgets": []}
        cw.put_dashboard.assert_called_once_with(
            DashboardName="ops", DashboardBody='{"widgets": []}'
        )
        assert put["status"] == "saved"
        cw.delete_dashboards.assert_called_once_with(DashboardNames=["ops"])


# --- RDS snapshots, clusters, lifecycle, events ---


class TestRDSExtras:
    def test_reboot_db_instance(self):
        rds = MagicMock()
        rds.reboot_db_instance.return_value = {
            "DBInstance": {
                "DBInstanceIdentifier": "db1",
                "DBInstanceStatus": "rebooting",
            }
        }
        adapter = make_adapter({"rds": rds})

        result = adapter.execute(
            "aws.rds.reboot_db_instance",
            {"db_instance_identifier": "db1", "force_failover": True},
            CREDS,
        )

        rds.reboot_db_instance.assert_called_once_with(
            DBInstanceIdentifier="db1", ForceFailover=True
        )
        assert result["db_instance"]["status"] == "rebooting"

    def test_snapshots(self):
        rds = MagicMock()
        rds.describe_db_snapshots.return_value = {
            "DBSnapshots": [{"DBSnapshotIdentifier": "s1", "Status": "available"}],
            "Marker": "m2",
        }
        rds.delete_db_snapshot.return_value = {
            "DBSnapshot": {"DBSnapshotIdentifier": "s1", "Status": "deleted"}
        }
        adapter = make_adapter({"rds": rds})

        listed = adapter.execute(
            "aws.rds.describe_db_snapshots",
            {
                "db_instance_identifier": "db1",
                "snapshot_type": "manual",
                "max_records": 5,
            },
            CREDS,
        )
        deleted = adapter.execute(
            "aws.rds.delete_db_snapshot", {"db_snapshot_identifier": "s1"}, CREDS
        )

        rds.describe_db_snapshots.assert_called_once_with(
            DBInstanceIdentifier="db1", SnapshotType="manual", MaxRecords=20
        )
        assert listed["db_snapshots"][0]["status"] == "available"
        assert listed["marker"] == "m2"
        assert deleted["db_snapshot"]["db_snapshot_identifier"] == "s1"

    def test_clusters(self):
        rds = MagicMock()
        cluster = {
            "DBClusterIdentifier": "c1",
            "Status": "available",
            "DBClusterMembers": [
                {"DBInstanceIdentifier": "c1-a", "IsClusterWriter": True}
            ],
        }
        rds.describe_db_clusters.return_value = {"DBClusters": [cluster]}
        rds.start_db_cluster.return_value = {
            "DBCluster": {**cluster, "Status": "starting"}
        }
        rds.stop_db_cluster.return_value = {
            "DBCluster": {**cluster, "Status": "stopping"}
        }
        adapter = make_adapter({"rds": rds})

        listed = adapter.execute("aws.rds.describe_db_clusters", {}, CREDS)
        started = adapter.execute(
            "aws.rds.start_db_cluster", {"db_cluster_identifier": "c1"}, CREDS
        )
        stopped = adapter.execute(
            "aws.rds.stop_db_cluster", {"db_cluster_identifier": "c1"}, CREDS
        )

        assert listed["db_clusters"][0]["members"][0]["is_writer"] is True
        rds.start_db_cluster.assert_called_once_with(DBClusterIdentifier="c1")
        assert started["db_cluster"]["status"] == "starting"
        assert stopped["db_cluster"]["status"] == "stopping"

    def test_cluster_snapshots(self):
        rds = MagicMock()
        snap = {"DBClusterSnapshotIdentifier": "cs1", "Status": "creating"}
        rds.create_db_cluster_snapshot.return_value = {"DBClusterSnapshot": snap}
        rds.describe_db_cluster_snapshots.return_value = {"DBClusterSnapshots": [snap]}
        adapter = make_adapter({"rds": rds})

        created = adapter.execute(
            "aws.rds.create_db_cluster_snapshot",
            {"db_cluster_identifier": "c1", "db_cluster_snapshot_identifier": "cs1"},
            CREDS,
        )
        listed = adapter.execute(
            "aws.rds.describe_db_cluster_snapshots",
            {"db_cluster_identifier": "c1"},
            CREDS,
        )

        rds.create_db_cluster_snapshot.assert_called_once_with(
            DBClusterIdentifier="c1", DBClusterSnapshotIdentifier="cs1"
        )
        assert created["db_cluster_snapshot"]["status"] == "creating"
        assert (
            listed["db_cluster_snapshots"][0]["db_cluster_snapshot_identifier"] == "cs1"
        )

    def test_modify_db_instance(self):
        rds = MagicMock()
        rds.modify_db_instance.return_value = {
            "DBInstance": {
                "DBInstanceIdentifier": "db1",
                "PendingModifiedValues": {"DBInstanceClass": "db.t3.large"},
            }
        }
        adapter = make_adapter({"rds": rds})

        result = adapter.execute(
            "aws.rds.modify_db_instance",
            {
                "db_instance_identifier": "db1",
                "db_instance_class": "db.t3.large",
                "backup_retention_period": 0,
                "apply_immediately": True,
            },
            CREDS,
        )

        rds.modify_db_instance.assert_called_once_with(
            DBInstanceIdentifier="db1",
            DBInstanceClass="db.t3.large",
            BackupRetentionPeriod=0,
            ApplyImmediately=True,
        )
        assert result["db_instance"]["pending_modified_values"]["DBInstanceClass"]

    def test_modify_db_instance_needs_a_change(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.rds.modify_db_instance",
                {"db_instance_identifier": "db1", "apply_immediately": True},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_db_instance_takes_final_snapshot(self):
        rds = MagicMock()
        rds.delete_db_instance.return_value = {
            "DBInstance": {
                "DBInstanceIdentifier": "db1",
                "DBInstanceStatus": "deleting",
            }
        }
        adapter = make_adapter({"rds": rds})

        result = adapter.execute(
            "aws.rds.delete_db_instance",
            {
                "db_instance_identifier": "db1",
                "final_db_snapshot_identifier": "db1-final",
            },
            CREDS,
        )

        rds.delete_db_instance.assert_called_once_with(
            DBInstanceIdentifier="db1",
            SkipFinalSnapshot=False,
            FinalDBSnapshotIdentifier="db1-final",
        )
        assert result["db_instance"]["status"] == "deleting"

    def test_delete_db_instance_requires_snapshot_choice(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.rds.delete_db_instance", {"db_instance_identifier": "db1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_describe_events(self):
        rds = MagicMock()
        rds.describe_events.return_value = {
            "Events": [{"SourceIdentifier": "db1", "Message": "Backup complete"}]
        }
        adapter = make_adapter({"rds": rds})

        result = adapter.execute(
            "aws.rds.describe_events",
            {"source_identifier": "db1", "source_type": "db-instance", "duration": 60},
            CREDS,
        )

        rds.describe_events.assert_called_once_with(
            SourceIdentifier="db1", SourceType="db-instance", Duration=60
        )
        assert result["events"][0]["message"] == "Backup complete"

    def test_describe_db_subnet_groups(self):
        rds = MagicMock()
        rds.describe_db_subnet_groups.return_value = {
            "DBSubnetGroups": [
                {
                    "DBSubnetGroupName": "default",
                    "Subnets": [{"SubnetIdentifier": "s-1"}],
                }
            ]
        }
        adapter = make_adapter({"rds": rds})

        result = adapter.execute("aws.rds.describe_db_subnet_groups", {}, CREDS)

        rds.describe_db_subnet_groups.assert_called_once_with()
        assert result["db_subnet_groups"][0]["subnet_ids"] == ["s-1"]

    def test_restore_from_snapshot(self):
        rds = MagicMock()
        rds.restore_db_instance_from_db_snapshot.return_value = {
            "DBInstance": {
                "DBInstanceIdentifier": "db2",
                "DBInstanceStatus": "creating",
            }
        }
        adapter = make_adapter({"rds": rds})

        result = adapter.execute(
            "aws.rds.restore_db_instance_from_db_snapshot",
            {
                "db_instance_identifier": "db2",
                "db_snapshot_identifier": "s1",
                "publicly_accessible": False,
            },
            CREDS,
        )

        rds.restore_db_instance_from_db_snapshot.assert_called_once_with(
            DBInstanceIdentifier="db2",
            DBSnapshotIdentifier="s1",
            PubliclyAccessible=False,
        )
        assert result["db_instance"]["status"] == "creating"

    def test_db_instance_not_found(self):
        rds = MagicMock()
        rds.reboot_db_instance.side_effect = make_client_error(
            "DBInstanceNotFound", status=404
        )
        adapter = make_adapter({"rds": rds})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.rds.reboot_db_instance", {"db_instance_identifier": "nope"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


# --- Route53 zones, changes, health checks ---


class TestRoute53Extras:
    def test_get_hosted_zone(self):
        r53 = MagicMock()
        r53.get_hosted_zone.return_value = {
            "HostedZone": {"Id": "/hostedzone/Z1", "Name": "example.com."},
            "DelegationSet": {"NameServers": ["ns-1.awsdns-00.com"]},
        }
        adapter = make_adapter({"route53": r53})

        result = adapter.execute(
            "aws.route53.get_hosted_zone", {"hosted_zone_id": "Z1"}, CREDS
        )

        r53.get_hosted_zone.assert_called_once_with(Id="Z1")
        assert result["name_servers"] == ["ns-1.awsdns-00.com"]

    def test_create_private_hosted_zone(self):
        r53 = MagicMock()
        r53.create_hosted_zone.return_value = {
            "HostedZone": {"Id": "/hostedzone/Z2", "Name": "internal."},
            "ChangeInfo": {"Id": "/change/C1", "Status": "PENDING"},
        }
        adapter = make_adapter({"route53": r53})

        result = adapter.execute(
            "aws.route53.create_hosted_zone",
            {
                "name": "internal",
                "caller_reference": "ref-1",
                "vpc_id": "vpc-1",
                "vpc_region": "us-west-2",
            },
            CREDS,
        )

        r53.create_hosted_zone.assert_called_once_with(
            Name="internal",
            CallerReference="ref-1",
            VPC={"VPCId": "vpc-1", "VPCRegion": "us-west-2"},
            HostedZoneConfig={"PrivateZone": True},
        )
        assert result["hosted_zone"]["id"] == "/hostedzone/Z2"
        assert result["change_info"]["status"] == "PENDING"

    def test_create_hosted_zone_requires_caller_reference(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.route53.create_hosted_zone", {"name": "example.com"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_hosted_zone_and_get_change(self):
        r53 = MagicMock()
        r53.delete_hosted_zone.return_value = {
            "ChangeInfo": {"Id": "/change/C2", "Status": "PENDING"}
        }
        r53.get_change.return_value = {
            "ChangeInfo": {"Id": "/change/C2", "Status": "INSYNC"}
        }
        adapter = make_adapter({"route53": r53})

        deleted = adapter.execute(
            "aws.route53.delete_hosted_zone", {"hosted_zone_id": "Z1"}, CREDS
        )
        change = adapter.execute("aws.route53.get_change", {"change_id": "C2"}, CREDS)

        r53.delete_hosted_zone.assert_called_once_with(Id="Z1")
        assert deleted["change_info"]["id"] == "/change/C2"
        r53.get_change.assert_called_once_with(Id="C2")
        assert change["change_info"]["status"] == "INSYNC"

    def test_health_checks(self):
        r53 = MagicMock()
        r53.list_health_checks.return_value = {
            "HealthChecks": [{"Id": "hc-1", "HealthCheckConfig": {"Type": "HTTPS"}}],
            "IsTruncated": False,
        }
        r53.get_health_check_status.return_value = {
            "HealthCheckObservations": [
                {"Region": "us-east-1", "StatusReport": {"Status": "Success: HTTP 200"}}
            ]
        }
        r53.create_health_check.return_value = {
            "HealthCheck": {"Id": "hc-2", "CallerReference": "ref-2"}
        }
        adapter = make_adapter({"route53": r53})

        listed = adapter.execute(
            "aws.route53.list_health_checks", {"max_items": 5000}, CREDS
        )
        status = adapter.execute(
            "aws.route53.get_health_check_status", {"health_check_id": "hc-1"}, CREDS
        )
        created = adapter.execute(
            "aws.route53.create_health_check",
            {
                "caller_reference": "ref-2",
                "type": "HTTPS",
                "fqdn": "api.example.com",
                "resource_path": "/health",
                "port": 443,
            },
            CREDS,
        )
        adapter.execute(
            "aws.route53.delete_health_check", {"health_check_id": "hc-2"}, CREDS
        )

        r53.list_health_checks.assert_called_once_with(MaxItems="1000")
        assert listed["health_checks"][0]["id"] == "hc-1"
        assert status["observations"][0]["status"].startswith("Success")
        r53.create_health_check.assert_called_once_with(
            CallerReference="ref-2",
            HealthCheckConfig={
                "Type": "HTTPS",
                "FullyQualifiedDomainName": "api.example.com",
                "Port": 443,
                "ResourcePath": "/health",
            },
        )
        assert created["health_check"]["id"] == "hc-2"
        r53.delete_health_check.assert_called_once_with(HealthCheckId="hc-2")

    def test_create_health_check_requires_target(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.route53.create_health_check",
                {"caller_reference": "r", "type": "TCP"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- DynamoDB tables, items, queries, backups ---


class TestDynamoDB:
    def test_list_tables(self):
        ddb = MagicMock()
        ddb.list_tables.return_value = {
            "TableNames": ["orders"],
            "LastEvaluatedTableName": "orders",
        }
        adapter = make_adapter({"dynamodb": ddb})

        result = adapter.execute("aws.dynamodb.list_tables", {"limit": 500}, CREDS)

        ddb.list_tables.assert_called_once_with(Limit=100)
        assert result["tables"] == [{"table_name": "orders"}]
        assert result["last_evaluated_table_name"] == "orders"

    def test_describe_table(self):
        ddb = MagicMock()
        ddb.describe_table.return_value = {
            "Table": {
                "TableName": "orders",
                "TableStatus": "ACTIVE",
                "ItemCount": 3,
                "BillingModeSummary": {"BillingMode": "PAY_PER_REQUEST"},
                "GlobalSecondaryIndexes": [{"IndexName": "by-user"}],
            }
        }
        adapter = make_adapter({"dynamodb": ddb})

        result = adapter.execute(
            "aws.dynamodb.describe_table", {"table_name": "orders"}, CREDS
        )

        ddb.describe_table.assert_called_once_with(TableName="orders")
        assert result["table"]["billing_mode"] == "PAY_PER_REQUEST"
        assert result["table"]["global_secondary_indexes"][0]["index_name"] == "by-user"

    def test_table_not_found(self):
        ddb = MagicMock()
        ddb.describe_table.side_effect = make_client_error(
            "ResourceNotFoundException", status=400
        )
        adapter = make_adapter({"dynamodb": ddb})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.dynamodb.describe_table", {"table_name": "x"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_get_item(self):
        ddb = MagicMock()
        ddb.get_item.return_value = {"Item": {"id": {"S": "1"}, "total": {"N": "5"}}}
        adapter = make_adapter({"dynamodb": ddb})

        result = adapter.execute(
            "aws.dynamodb.get_item",
            {
                "table_name": "orders",
                "key": {"id": {"S": "1"}},
                "consistent_read": True,
                "projection_expression": "id, #t",
                "expression_attribute_names": {"#t": "total"},
            },
            CREDS,
        )

        ddb.get_item.assert_called_once_with(
            TableName="orders",
            Key={"id": {"S": "1"}},
            ConsistentRead=True,
            ProjectionExpression="id, #t",
            ExpressionAttributeNames={"#t": "total"},
        )
        assert result["found"] is True
        assert result["item"]["total"] == {"N": "5"}

    def test_get_item_missing(self):
        ddb = MagicMock()
        ddb.get_item.return_value = {}
        adapter = make_adapter({"dynamodb": ddb})

        result = adapter.execute(
            "aws.dynamodb.get_item",
            {"table_name": "orders", "key": {"id": {"S": "nope"}}},
            CREDS,
        )

        ddb.get_item.assert_called_once_with(
            TableName="orders", Key={"id": {"S": "nope"}}
        )
        assert result == {"item": None, "found": False}

    def test_item_writes(self):
        ddb = MagicMock()
        ddb.put_item.return_value = {}
        ddb.update_item.return_value = {"Attributes": {"status": {"S": "shipped"}}}
        ddb.delete_item.return_value = {"Attributes": {"id": {"S": "1"}}}
        adapter = make_adapter({"dynamodb": ddb})
        key = {"id": {"S": "1"}}

        adapter.execute(
            "aws.dynamodb.put_item",
            {
                "table_name": "orders",
                "item": {"id": {"S": "1"}},
                "condition_expression": "attribute_not_exists(id)",
            },
            CREDS,
        )
        updated = adapter.execute(
            "aws.dynamodb.update_item",
            {
                "table_name": "orders",
                "key": key,
                "update_expression": "SET #s = :v",
                "expression_attribute_names": {"#s": "status"},
                "expression_attribute_values": {":v": {"S": "shipped"}},
                "return_values": "UPDATED_NEW",
            },
            CREDS,
        )
        deleted = adapter.execute(
            "aws.dynamodb.delete_item",
            {"table_name": "orders", "key": key, "return_values": "ALL_OLD"},
            CREDS,
        )

        ddb.put_item.assert_called_once_with(
            TableName="orders",
            Item={"id": {"S": "1"}},
            ConditionExpression="attribute_not_exists(id)",
        )
        ddb.update_item.assert_called_once_with(
            TableName="orders",
            Key=key,
            UpdateExpression="SET #s = :v",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":v": {"S": "shipped"}},
            ReturnValues="UPDATED_NEW",
        )
        assert updated["attributes"]["status"] == {"S": "shipped"}
        ddb.delete_item.assert_called_once_with(
            TableName="orders", Key=key, ReturnValues="ALL_OLD"
        )
        assert deleted["status"] == "deleted"

    def test_conditional_check_failure_is_bad_request(self):
        ddb = MagicMock()
        ddb.put_item.side_effect = make_client_error(
            "ConditionalCheckFailedException", status=400
        )
        adapter = make_adapter({"dynamodb": ddb})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.dynamodb.put_item",
                {"table_name": "orders", "item": {"id": {"S": "1"}}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_query(self):
        ddb = MagicMock()
        ddb.query.return_value = {
            "Items": [{"pk": {"S": "u1"}}],
            "Count": 1,
            "ScannedCount": 1,
            "LastEvaluatedKey": {"pk": {"S": "u1"}},
        }
        adapter = make_adapter({"dynamodb": ddb})

        result = adapter.execute(
            "aws.dynamodb.query",
            {
                "table_name": "orders",
                "index_name": "by-user",
                "key_condition_expression": "pk = :pk",
                "expression_attribute_values": {":pk": {"S": "u1"}},
                "scan_index_forward": False,
                "limit": 25,
            },
            CREDS,
        )

        ddb.query.assert_called_once_with(
            TableName="orders",
            KeyConditionExpression="pk = :pk",
            ScanIndexForward=False,
            IndexName="by-user",
            Limit=25,
            ExpressionAttributeValues={":pk": {"S": "u1"}},
        )
        assert result["count"] == 1
        assert result["last_evaluated_key"] == {"pk": {"S": "u1"}}

    def test_scan_parallel_segment(self):
        ddb = MagicMock()
        ddb.scan.return_value = {"Items": [], "Count": 0, "ScannedCount": 10}
        adapter = make_adapter({"dynamodb": ddb})

        result = adapter.execute(
            "aws.dynamodb.scan",
            {
                "table_name": "orders",
                "filter_expression": "total > :t",
                "expression_attribute_values": {":t": {"N": "100"}},
                "total_segments": 4,
                "segment": 2,
            },
            CREDS,
        )

        ddb.scan.assert_called_once_with(
            TableName="orders",
            TotalSegments=4,
            Segment=2,
            FilterExpression="total > :t",
            ExpressionAttributeValues={":t": {"N": "100"}},
        )
        assert result["scanned_count"] == 10

    def test_create_table_defaults_on_demand(self):
        ddb = MagicMock()
        ddb.create_table.return_value = {
            "TableDescription": {"TableName": "events", "TableStatus": "CREATING"}
        }
        adapter = make_adapter({"dynamodb": ddb})
        attrs = [{"AttributeName": "id", "AttributeType": "S"}]
        schema = [{"AttributeName": "id", "KeyType": "HASH"}]

        result = adapter.execute(
            "aws.dynamodb.create_table",
            {
                "table_name": "events",
                "attribute_definitions": attrs,
                "key_schema": schema,
            },
            CREDS,
        )

        ddb.create_table.assert_called_once_with(
            TableName="events",
            AttributeDefinitions=attrs,
            KeySchema=schema,
            BillingMode="PAY_PER_REQUEST",
        )
        assert result["table"]["status"] == "CREATING"

    def test_create_table_provisioned(self):
        ddb = MagicMock()
        ddb.create_table.return_value = {"TableDescription": {}}
        adapter = make_adapter({"dynamodb": ddb})

        adapter.execute(
            "aws.dynamodb.create_table",
            {
                "table_name": "events",
                "attribute_definitions": [
                    {"AttributeName": "id", "AttributeType": "S"}
                ],
                "key_schema": [{"AttributeName": "id", "KeyType": "HASH"}],
                "read_capacity_units": 5,
                "write_capacity_units": 5,
            },
            CREDS,
        )

        call = ddb.create_table.call_args.kwargs
        assert call["BillingMode"] == "PROVISIONED"
        assert call["ProvisionedThroughput"] == {
            "ReadCapacityUnits": 5,
            "WriteCapacityUnits": 5,
        }

    def test_delete_table(self):
        ddb = MagicMock()
        ddb.delete_table.return_value = {
            "TableDescription": {"TableName": "events", "TableStatus": "DELETING"}
        }
        adapter = make_adapter({"dynamodb": ddb})

        result = adapter.execute(
            "aws.dynamodb.delete_table", {"table_name": "events"}, CREDS
        )

        ddb.delete_table.assert_called_once_with(TableName="events")
        assert result["table"]["status"] == "DELETING"

    def test_time_to_live(self):
        ddb = MagicMock()
        ddb.describe_time_to_live.return_value = {
            "TimeToLiveDescription": {"TimeToLiveStatus": "DISABLED"}
        }
        ddb.update_time_to_live.return_value = {
            "TimeToLiveSpecification": {"Enabled": True, "AttributeName": "expires"}
        }
        adapter = make_adapter({"dynamodb": ddb})

        got = adapter.execute(
            "aws.dynamodb.describe_time_to_live", {"table_name": "orders"}, CREDS
        )
        updated = adapter.execute(
            "aws.dynamodb.update_time_to_live",
            {"table_name": "orders", "attribute_name": "expires", "enabled": True},
            CREDS,
        )

        assert got["status"] == "DISABLED"
        ddb.update_time_to_live.assert_called_once_with(
            TableName="orders",
            TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires"},
        )
        assert updated["enabled"] is True

    def test_backups(self):
        ddb = MagicMock()
        ddb.list_backups.return_value = {
            "BackupSummaries": [{"BackupArn": "arn:b1", "BackupStatus": "AVAILABLE"}]
        }
        ddb.create_backup.return_value = {
            "BackupDetails": {"BackupArn": "arn:b2", "BackupStatus": "CREATING"}
        }
        adapter = make_adapter({"dynamodb": ddb})

        listed = adapter.execute(
            "aws.dynamodb.list_backups", {"table_name": "orders"}, CREDS
        )
        created = adapter.execute(
            "aws.dynamodb.create_backup",
            {"table_name": "orders", "backup_name": "nightly"},
            CREDS,
        )

        ddb.list_backups.assert_called_once_with(TableName="orders")
        assert listed["backups"][0]["status"] == "AVAILABLE"
        ddb.create_backup.assert_called_once_with(
            TableName="orders", BackupName="nightly"
        )
        assert created["backup_arn"] == "arn:b2"


# --- SQS queues and messages ---

QUEUE_URL = "https://sqs.us-west-2.amazonaws.com/123/jobs"


class TestSQS:
    def test_list_queues(self):
        sqs = MagicMock()
        sqs.list_queues.return_value = {"QueueUrls": [QUEUE_URL], "NextToken": "n2"}
        adapter = make_adapter({"sqs": sqs})

        result = adapter.execute(
            "aws.sqs.list_queues", {"queue_name_prefix": "jo", "max_results": 10}, CREDS
        )

        sqs.list_queues.assert_called_once_with(QueueNamePrefix="jo", MaxResults=10)
        assert result["queues"] == [{"queue_url": QUEUE_URL, "queue_name": "jobs"}]
        assert result["next_token"] == "n2"

    def test_get_queue_url_and_attributes(self):
        sqs = MagicMock()
        sqs.get_queue_url.return_value = {"QueueUrl": QUEUE_URL}
        sqs.get_queue_attributes.return_value = {
            "Attributes": {"ApproximateNumberOfMessages": "7"}
        }
        adapter = make_adapter({"sqs": sqs})

        url = adapter.execute("aws.sqs.get_queue_url", {"queue_name": "jobs"}, CREDS)
        attrs = adapter.execute(
            "aws.sqs.get_queue_attributes", {"queue_url": QUEUE_URL}, CREDS
        )

        sqs.get_queue_url.assert_called_once_with(QueueName="jobs")
        assert url["queue_url"] == QUEUE_URL
        sqs.get_queue_attributes.assert_called_once_with(
            QueueUrl=QUEUE_URL, AttributeNames=["All"]
        )
        assert attrs["attributes"]["ApproximateNumberOfMessages"] == "7"

    def test_queue_not_found(self):
        sqs = MagicMock()
        sqs.get_queue_url.side_effect = make_client_error(
            "AWS.SimpleQueueService.NonExistentQueue", status=400
        )
        adapter = make_adapter({"sqs": sqs})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.sqs.get_queue_url", {"queue_name": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_send_message_fifo(self):
        sqs = MagicMock()
        sqs.send_message.return_value = {"MessageId": "m1", "SequenceNumber": "1"}
        adapter = make_adapter({"sqs": sqs})

        result = adapter.execute(
            "aws.sqs.send_message",
            {
                "queue_url": QUEUE_URL + ".fifo",
                "message_body": "hello",
                "message_group_id": "g1",
                "message_deduplication_id": "d1",
            },
            CREDS,
        )

        sqs.send_message.assert_called_once_with(
            QueueUrl=QUEUE_URL + ".fifo",
            MessageBody="hello",
            MessageGroupId="g1",
            MessageDeduplicationId="d1",
        )
        assert result["message_id"] == "m1"

    def test_receive_and_ack(self):
        sqs = MagicMock()
        sqs.receive_message.return_value = {
            "Messages": [{"MessageId": "m1", "ReceiptHandle": "rh1", "Body": "hi"}]
        }
        adapter = make_adapter({"sqs": sqs})

        received = adapter.execute(
            "aws.sqs.receive_message",
            {
                "queue_url": QUEUE_URL,
                "max_number_of_messages": 50,
                "wait_time_seconds": 0,
                "visibility_timeout": 30,
            },
            CREDS,
        )
        adapter.execute(
            "aws.sqs.change_message_visibility",
            {"queue_url": QUEUE_URL, "receipt_handle": "rh1", "visibility_timeout": 0},
            CREDS,
        )
        adapter.execute(
            "aws.sqs.delete_message",
            {"queue_url": QUEUE_URL, "receipt_handle": "rh1"},
            CREDS,
        )

        sqs.receive_message.assert_called_once_with(
            QueueUrl=QUEUE_URL,
            MaxNumberOfMessages=10,
            WaitTimeSeconds=0,
            VisibilityTimeout=30,
        )
        assert received["messages"][0]["receipt_handle"] == "rh1"
        sqs.change_message_visibility.assert_called_once_with(
            QueueUrl=QUEUE_URL, ReceiptHandle="rh1", VisibilityTimeout=0
        )
        sqs.delete_message.assert_called_once_with(
            QueueUrl=QUEUE_URL, ReceiptHandle="rh1"
        )

    def test_queue_lifecycle(self):
        sqs = MagicMock()
        sqs.create_queue.return_value = {"QueueUrl": QUEUE_URL + ".fifo"}
        adapter = make_adapter({"sqs": sqs})

        created = adapter.execute(
            "aws.sqs.create_queue",
            {"queue_name": "jobs.fifo", "attributes": {"VisibilityTimeout": "60"}},
            CREDS,
        )
        adapter.execute("aws.sqs.purge_queue", {"queue_url": QUEUE_URL}, CREDS)
        adapter.execute("aws.sqs.delete_queue", {"queue_url": QUEUE_URL}, CREDS)

        sqs.create_queue.assert_called_once_with(
            QueueName="jobs.fifo",
            Attributes={"VisibilityTimeout": "60", "FifoQueue": "true"},
        )
        assert created["queue_url"].endswith(".fifo")
        sqs.purge_queue.assert_called_once_with(QueueUrl=QUEUE_URL)
        sqs.delete_queue.assert_called_once_with(QueueUrl=QUEUE_URL)


# --- SNS topics, subscriptions, publish ---

TOPIC_ARN = "arn:aws:sns:us-west-2:123:alerts"


class TestSNS:
    def test_list_topics(self):
        sns = MagicMock()
        sns.list_topics.return_value = {"Topics": [{"TopicArn": TOPIC_ARN}]}
        adapter = make_adapter({"sns": sns})

        result = adapter.execute("aws.sns.list_topics", {}, CREDS)

        sns.list_topics.assert_called_once_with()
        assert result["topics"] == [{"topic_arn": TOPIC_ARN, "name": "alerts"}]

    def test_get_topic_attributes_parses_policy(self):
        sns = MagicMock()
        sns.get_topic_attributes.return_value = {
            "Attributes": {
                "Policy": '{"Version": "2012-10-17"}',
                "SubscriptionsConfirmed": "2",
            }
        }
        adapter = make_adapter({"sns": sns})

        result = adapter.execute(
            "aws.sns.get_topic_attributes", {"topic_arn": TOPIC_ARN}, CREDS
        )

        sns.get_topic_attributes.assert_called_once_with(TopicArn=TOPIC_ARN)
        assert result["attributes"]["Policy"] == {"Version": "2012-10-17"}
        assert result["attributes"]["SubscriptionsConfirmed"] == "2"

    def test_list_subscriptions(self):
        sns = MagicMock()
        sub = {
            "SubscriptionArn": TOPIC_ARN + ":s1",
            "TopicArn": TOPIC_ARN,
            "Protocol": "sqs",
            "Endpoint": "arn:aws:sqs:us-west-2:123:jobs",
        }
        sns.list_subscriptions.return_value = {"Subscriptions": [sub], "NextToken": "n"}
        sns.list_subscriptions_by_topic.return_value = {"Subscriptions": [sub]}
        adapter = make_adapter({"sns": sns})

        everything = adapter.execute("aws.sns.list_subscriptions", {}, CREDS)
        by_topic = adapter.execute(
            "aws.sns.list_subscriptions_by_topic",
            {"topic_arn": TOPIC_ARN, "next_token": "t"},
            CREDS,
        )

        assert everything["subscriptions"][0]["protocol"] == "sqs"
        assert everything["next_token"] == "n"
        sns.list_subscriptions_by_topic.assert_called_once_with(
            TopicArn=TOPIC_ARN, NextToken="t"
        )
        assert by_topic["subscriptions"][0]["endpoint"].endswith(":jobs")

    def test_publish(self):
        sns = MagicMock()
        sns.publish.return_value = {"MessageId": "m1"}
        adapter = make_adapter({"sns": sns})

        result = adapter.execute(
            "aws.sns.publish",
            {"topic_arn": TOPIC_ARN, "message": "disk full", "subject": "Alert"},
            CREDS,
        )

        sns.publish.assert_called_once_with(
            Message="disk full", TopicArn=TOPIC_ARN, Subject="Alert"
        )
        assert result["message_id"] == "m1"

    def test_publish_requires_one_target(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.sns.publish", {"message": "hi"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_topic_lifecycle(self):
        sns = MagicMock()
        sns.create_topic.return_value = {"TopicArn": TOPIC_ARN + ".fifo"}
        sns.subscribe.return_value = {"SubscriptionArn": TOPIC_ARN + ".fifo:s1"}
        adapter = make_adapter({"sns": sns})

        created = adapter.execute(
            "aws.sns.create_topic",
            {"name": "alerts.fifo", "tags": {"team": "ops"}},
            CREDS,
        )
        subscribed = adapter.execute(
            "aws.sns.subscribe",
            {
                "topic_arn": created["topic_arn"],
                "protocol": "sqs",
                "endpoint": "arn:aws:sqs:us-west-2:123:jobs.fifo",
            },
            CREDS,
        )
        adapter.execute(
            "aws.sns.unsubscribe",
            {"subscription_arn": subscribed["subscription_arn"]},
            CREDS,
        )
        adapter.execute(
            "aws.sns.delete_topic", {"topic_arn": created["topic_arn"]}, CREDS
        )

        sns.create_topic.assert_called_once_with(
            Name="alerts.fifo",
            Attributes={"FifoTopic": "true"},
            Tags=[{"Key": "team", "Value": "ops"}],
        )
        sns.subscribe.assert_called_once_with(
            TopicArn=TOPIC_ARN + ".fifo",
            Protocol="sqs",
            Endpoint="arn:aws:sqs:us-west-2:123:jobs.fifo",
            ReturnSubscriptionArn=True,
        )
        sns.unsubscribe.assert_called_once_with(SubscriptionArn=TOPIC_ARN + ".fifo:s1")
        sns.delete_topic.assert_called_once_with(TopicArn=TOPIC_ARN + ".fifo")


# --- ECS clusters, services, tasks ---

CLUSTER_ARN = "arn:aws:ecs:us-west-2:123:cluster/prod"


class TestECS:
    def test_clusters(self):
        ecs = MagicMock()
        ecs.list_clusters.return_value = {
            "clusterArns": [CLUSTER_ARN],
            "nextToken": "n",
        }
        ecs.describe_clusters.return_value = {
            "clusters": [
                {"clusterName": "prod", "status": "ACTIVE", "runningTasksCount": 4}
            ]
        }
        adapter = make_adapter({"ecs": ecs})

        listed = adapter.execute("aws.ecs.list_clusters", {"max_results": 500}, CREDS)
        described = adapter.execute(
            "aws.ecs.describe_clusters", {"clusters": ["prod"]}, CREDS
        )

        ecs.list_clusters.assert_called_once_with(maxResults=100)
        assert listed["clusters"] == [
            {"cluster_arn": CLUSTER_ARN, "cluster_name": "prod"}
        ]
        ecs.describe_clusters.assert_called_once_with(clusters=["prod"])
        assert described["clusters"][0]["running_tasks_count"] == 4

    def test_services(self):
        ecs = MagicMock()
        ecs.list_services.return_value = {
            "serviceArns": ["arn:aws:ecs:us-west-2:123:service/prod/web"]
        }
        ecs.describe_services.return_value = {
            "services": [
                {
                    "serviceName": "web",
                    "desiredCount": 2,
                    "runningCount": 2,
                    "deployments": [{"id": "d1", "rolloutState": "COMPLETED"}],
                    "events": [{"message": "steady state"}],
                }
            ]
        }
        adapter = make_adapter({"ecs": ecs})

        listed = adapter.execute(
            "aws.ecs.list_services",
            {"cluster": "prod", "launch_type": "FARGATE"},
            CREDS,
        )
        described = adapter.execute(
            "aws.ecs.describe_services", {"cluster": "prod", "services": ["web"]}, CREDS
        )

        ecs.list_services.assert_called_once_with(cluster="prod", launchType="FARGATE")
        assert listed["services"][0]["service_name"] == "web"
        svc = described["services"][0]
        assert svc["deployments"][0]["rollout_state"] == "COMPLETED"
        assert svc["events"][0]["message"] == "steady state"

    def test_update_service(self):
        ecs = MagicMock()
        ecs.update_service.return_value = {
            "service": {"serviceName": "web", "desiredCount": 0}
        }
        adapter = make_adapter({"ecs": ecs})

        result = adapter.execute(
            "aws.ecs.update_service",
            {
                "cluster": "prod",
                "service": "web",
                "desired_count": 0,
                "force_new_deployment": True,
            },
            CREDS,
        )

        ecs.update_service.assert_called_once_with(
            cluster="prod", service="web", desiredCount=0, forceNewDeployment=True
        )
        assert result["service"]["desired_count"] == 0

    def test_update_service_needs_a_change(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ecs.update_service", {"cluster": "prod", "service": "web"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_tasks(self):
        ecs = MagicMock()
        task_arn = "arn:aws:ecs:us-west-2:123:task/prod/abc"
        ecs.list_tasks.return_value = {"taskArns": [task_arn]}
        ecs.describe_tasks.return_value = {
            "tasks": [
                {
                    "taskArn": task_arn,
                    "lastStatus": "STOPPED",
                    "stoppedReason": "Essential container exited",
                    "containers": [{"name": "app", "exitCode": 1}],
                }
            ]
        }
        ecs.stop_task.return_value = {
            "task": {"taskArn": task_arn, "desiredStatus": "STOPPED"}
        }
        adapter = make_adapter({"ecs": ecs})

        listed = adapter.execute(
            "aws.ecs.list_tasks",
            {"cluster": "prod", "service_name": "web", "desired_status": "STOPPED"},
            CREDS,
        )
        described = adapter.execute(
            "aws.ecs.describe_tasks", {"cluster": "prod", "tasks": ["abc"]}, CREDS
        )
        stopped = adapter.execute(
            "aws.ecs.stop_task",
            {"cluster": "prod", "task": "abc", "reason": "rollback"},
            CREDS,
        )

        ecs.list_tasks.assert_called_once_with(
            cluster="prod", serviceName="web", desiredStatus="STOPPED"
        )
        assert listed["tasks"][0]["task_id"] == "abc"
        assert described["tasks"][0]["containers"][0]["exit_code"] == 1
        ecs.stop_task.assert_called_once_with(
            cluster="prod", task="abc", reason="rollback"
        )
        assert stopped["task"]["desired_status"] == "STOPPED"

    def test_run_task_fargate(self):
        ecs = MagicMock()
        ecs.run_task.return_value = {
            "tasks": [{"lastStatus": "PROVISIONING"}],
            "failures": [],
        }
        adapter = make_adapter({"ecs": ecs})

        result = adapter.execute(
            "aws.ecs.run_task",
            {
                "cluster": "prod",
                "task_definition": "migrate:3",
                "launch_type": "FARGATE",
                "subnets": ["subnet-1"],
                "security_groups": ["sg-1"],
                "assign_public_ip": False,
                "client_token": "tok-3",
            },
            CREDS,
        )

        ecs.run_task.assert_called_once_with(
            cluster="prod",
            taskDefinition="migrate:3",
            count=1,
            clientToken="tok-3",
            launchType="FARGATE",
            networkConfiguration={
                "awsvpcConfiguration": {
                    "subnets": ["subnet-1"],
                    "securityGroups": ["sg-1"],
                    "assignPublicIp": "DISABLED",
                }
            },
        )
        assert result["tasks"][0]["last_status"] == "PROVISIONING"

    def test_task_definitions_hide_env_values(self):
        ecs = MagicMock()
        ecs.list_task_definitions.return_value = {
            "taskDefinitionArns": ["arn:aws:ecs:us-west-2:123:task-definition/web:7"]
        }
        ecs.describe_task_definition.return_value = {
            "taskDefinition": {
                "family": "web",
                "revision": 7,
                "containerDefinitions": [
                    {
                        "name": "app",
                        "image": "app:7",
                        "environment": [{"name": "API_KEY", "value": "sk-live-123"}],
                        "secrets": [{"name": "DB_URL", "valueFrom": "arn:secret"}],
                    }
                ],
            }
        }
        adapter = make_adapter({"ecs": ecs})

        listed = adapter.execute(
            "aws.ecs.list_task_definitions",
            {"family_prefix": "web", "sort": "DESC"},
            CREDS,
        )
        described = adapter.execute(
            "aws.ecs.describe_task_definition", {"task_definition": "web:7"}, CREDS
        )

        ecs.list_task_definitions.assert_called_once_with(
            familyPrefix="web", sort="DESC"
        )
        assert listed["task_definitions"][0]["task_definition"] == "web:7"
        container = described["task_definition"]["containers"][0]
        assert container["environment_variable_names"] == ["API_KEY"]
        assert container["secret_names"] == ["DB_URL"]
        assert "sk-live-123" not in str(described)

    def test_list_container_instances(self):
        ecs = MagicMock()
        ecs.list_container_instances.return_value = {
            "containerInstanceArns": ["arn:ci/1"]
        }
        adapter = make_adapter({"ecs": ecs})

        result = adapter.execute(
            "aws.ecs.list_container_instances", {"cluster": "prod"}, CREDS
        )

        ecs.list_container_instances.assert_called_once_with(cluster="prod")
        assert result["container_instance_arns"] == ["arn:ci/1"]


# --- CloudFormation stacks, templates, drift ---

TEMPLATE = {"Resources": {"Bucket": {"Type": "AWS::S3::Bucket"}}}


class TestCloudFormation:
    def test_list_and_describe_stacks(self):
        cfn = MagicMock()
        cfn.list_stacks.return_value = {
            "StackSummaries": [{"StackName": "web", "StackStatus": "CREATE_COMPLETE"}]
        }
        cfn.describe_stacks.return_value = {
            "Stacks": [
                {
                    "StackName": "web",
                    "Parameters": [{"ParameterKey": "Env", "ParameterValue": "prod"}],
                    "Outputs": [{"OutputKey": "Url", "OutputValue": "https://x"}],
                }
            ]
        }
        adapter = make_adapter({"cloudformation": cfn})

        listed = adapter.execute(
            "aws.cloudformation.list_stacks",
            {"stack_status_filter": ["CREATE_COMPLETE"]},
            CREDS,
        )
        described = adapter.execute(
            "aws.cloudformation.describe_stacks", {"stack_name": "web"}, CREDS
        )

        cfn.list_stacks.assert_called_once_with(StackStatusFilter=["CREATE_COMPLETE"])
        assert listed["stacks"][0]["status"] == "CREATE_COMPLETE"
        cfn.describe_stacks.assert_called_once_with(StackName="web")
        stack = described["stacks"][0]
        assert stack["parameters"] == {"Env": "prod"}
        assert stack["outputs"][0]["value"] == "https://x"

    def test_events_and_resources(self):
        cfn = MagicMock()
        cfn.describe_stack_events.return_value = {
            "StackEvents": [
                {"LogicalResourceId": "Bucket", "ResourceStatus": "CREATE_FAILED"}
            ]
        }
        cfn.list_stack_resources.return_value = {
            "StackResourceSummaries": [
                {"LogicalResourceId": "Bucket", "PhysicalResourceId": "web-bucket-1"}
            ]
        }
        adapter = make_adapter({"cloudformation": cfn})

        events = adapter.execute(
            "aws.cloudformation.describe_stack_events", {"stack_name": "web"}, CREDS
        )
        resources = adapter.execute(
            "aws.cloudformation.list_stack_resources", {"stack_name": "web"}, CREDS
        )

        assert events["events"][0]["status"] == "CREATE_FAILED"
        cfn.list_stack_resources.assert_called_once_with(StackName="web")
        assert resources["resources"][0]["physical_resource_id"] == "web-bucket-1"

    def test_get_template(self):
        cfn = MagicMock()
        cfn.get_template.return_value = {
            "TemplateBody": json.dumps(TEMPLATE),
            "StagesAvailable": ["Original", "Processed"],
        }
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.get_template",
            {"stack_name": "web", "template_stage": "Original"},
            CREDS,
        )

        cfn.get_template.assert_called_once_with(
            StackName="web", TemplateStage="Original"
        )
        assert result["template_body"] == TEMPLATE

    def test_validate_template(self):
        cfn = MagicMock()
        cfn.validate_template.return_value = {
            "Parameters": [{"ParameterKey": "Env", "NoEcho": False}],
            "Capabilities": ["CAPABILITY_IAM"],
        }
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.validate_template", {"template_body": TEMPLATE}, CREDS
        )

        cfn.validate_template.assert_called_once_with(TemplateBody=json.dumps(TEMPLATE))
        assert result["parameters"][0]["key"] == "Env"
        assert result["capabilities"] == ["CAPABILITY_IAM"]

    def test_validate_template_requires_source(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.cloudformation.validate_template", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_stack(self):
        cfn = MagicMock()
        cfn.create_stack.return_value = {"StackId": "arn:stack/web/1"}
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.create_stack",
            {
                "stack_name": "web",
                "template_body": "Resources: {}",
                "parameters": {"Env": "prod"},
                "capabilities": ["CAPABILITY_IAM"],
                "on_failure": "ROLLBACK",
                "client_request_token": "tok-4",
            },
            CREDS,
        )

        cfn.create_stack.assert_called_once_with(
            StackName="web",
            ClientRequestToken="tok-4",
            TemplateBody="Resources: {}",
            OnFailure="ROLLBACK",
            Parameters=[{"ParameterKey": "Env", "ParameterValue": "prod"}],
            Capabilities=["CAPABILITY_IAM"],
        )
        assert result["stack_id"] == "arn:stack/web/1"

    def test_create_stack_requires_template(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.cloudformation.create_stack",
                {"stack_name": "web", "client_request_token": "t"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_stack_previous_template(self):
        cfn = MagicMock()
        cfn.update_stack.return_value = {"StackId": "arn:stack/web/1"}
        adapter = make_adapter({"cloudformation": cfn})

        adapter.execute(
            "aws.cloudformation.update_stack",
            {
                "stack_name": "web",
                "use_previous_template": True,
                "parameters": {"Env": "staging"},
                "client_request_token": "tok-5",
            },
            CREDS,
        )

        cfn.update_stack.assert_called_once_with(
            StackName="web",
            ClientRequestToken="tok-5",
            UsePreviousTemplate=True,
            Parameters=[{"ParameterKey": "Env", "ParameterValue": "staging"}],
        )

    def test_delete_stack(self):
        cfn = MagicMock()
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.delete_stack",
            {"stack_name": "web", "client_request_token": "tok-6"},
            CREDS,
        )

        cfn.delete_stack.assert_called_once_with(
            StackName="web", ClientRequestToken="tok-6"
        )
        assert result["status"] == "accepted"

    def test_drift_detection(self):
        cfn = MagicMock()
        cfn.detect_stack_drift.return_value = {"StackDriftDetectionId": "det-1"}
        cfn.describe_stack_drift_detection_status.return_value = {
            "DetectionStatus": "DETECTION_COMPLETE",
            "StackDriftStatus": "DRIFTED",
            "DriftedStackResourceCount": 2,
        }
        adapter = make_adapter({"cloudformation": cfn})

        started = adapter.execute(
            "aws.cloudformation.detect_stack_drift", {"stack_name": "web"}, CREDS
        )
        status = adapter.execute(
            "aws.cloudformation.describe_stack_drift_detection_status",
            {"stack_drift_detection_id": "det-1"},
            CREDS,
        )

        assert started["stack_drift_detection_id"] == "det-1"
        cfn.describe_stack_drift_detection_status.assert_called_once_with(
            StackDriftDetectionId="det-1"
        )
        assert status["drifted_resource_count"] == 2


# --- Secrets Manager ---

SECRET_ARN = "arn:aws:secretsmanager:us-west-2:123:secret:prod/db-AbCdEf"
SM_REF = {"ARN": SECRET_ARN, "Name": "prod/db", "VersionId": "v2"}

SM_SIMPLE_CASES = [
    (
        "aws.secretsmanager.create_secret",
        "create_secret",
        {
            "name": "prod/db",
            "secret_string": "pw",
            "description": "db",
            "kms_key_id": "alias/app",
            "tags": {"env": "prod"},
            "client_request_token": "t" * 32,
        },
        {
            "Name": "prod/db",
            "ClientRequestToken": "t" * 32,
            "SecretString": "pw",
            "Description": "db",
            "KmsKeyId": "alias/app",
            "Tags": [{"Key": "env", "Value": "prod"}],
        },
    ),
    (
        "aws.secretsmanager.update_secret",
        "update_secret",
        {"secret_id": "prod/db", "description": "new"},
        {"SecretId": "prod/db", "Description": "new"},
    ),
    (
        "aws.secretsmanager.restore_secret",
        "restore_secret",
        {"secret_id": "prod/db"},
        {"SecretId": "prod/db"},
    ),
    (
        "aws.secretsmanager.rotate_secret",
        "rotate_secret",
        {
            "secret_id": "prod/db",
            "rotation_lambda_arn": "arn:aws:lambda:us-west-2:123:function:rot",
            "automatically_after_days": 30,
            "rotate_immediately": False,
        },
        {
            "SecretId": "prod/db",
            "RotationLambdaARN": "arn:aws:lambda:us-west-2:123:function:rot",
            "RotationRules": {"AutomaticallyAfterDays": 30},
            "RotateImmediately": False,
        },
    ),
    (
        "aws.secretsmanager.cancel_rotate_secret",
        "cancel_rotate_secret",
        {"secret_id": "prod/db"},
        {"SecretId": "prod/db"},
    ),
    (
        "aws.secretsmanager.put_resource_policy",
        "put_resource_policy",
        {
            "secret_id": "prod/db",
            "policy": {"Version": "2012-10-17"},
            "block_public_policy": True,
        },
        {
            "SecretId": "prod/db",
            "ResourcePolicy": '{"Version": "2012-10-17"}',
            "BlockPublicPolicy": True,
        },
    ),
    (
        "aws.secretsmanager.delete_resource_policy",
        "delete_resource_policy",
        {"secret_id": "prod/db"},
        {"SecretId": "prod/db"},
    ),
]


class TestSecretsManager:
    def test_list_secrets_has_no_values(self):
        sm = MagicMock()
        sm.list_secrets.return_value = {
            "SecretList": [
                {
                    "Name": "prod/db",
                    "ARN": SECRET_ARN,
                    "RotationEnabled": True,
                    "Tags": [{"Key": "env", "Value": "prod"}],
                }
            ],
            "NextToken": "n2",
        }
        adapter = make_adapter({"secretsmanager": sm})

        result = adapter.execute(
            "aws.secretsmanager.list_secrets",
            {
                "name_prefix": "prod/",
                "max_results": 500,
                "include_planned_deletion": True,
            },
            CREDS,
        )

        sm.list_secrets.assert_called_once_with(
            Filters=[{"Key": "name", "Values": ["prod/"]}],
            IncludePlannedDeletion=True,
            MaxResults=100,
        )
        assert result["secrets"][0]["tags"] == {"env": "prod"}
        assert result["secrets"][0]["rotation_enabled"] is True
        assert result["next_token"] == "n2"

    def test_describe_secret_includes_versions(self):
        sm = MagicMock()
        sm.describe_secret.return_value = {
            "Name": "prod/db",
            "ARN": SECRET_ARN,
            "VersionIdsToStages": {"v1": ["AWSCURRENT"]},
            "RotationRules": {"AutomaticallyAfterDays": 30},
        }
        adapter = make_adapter({"secretsmanager": sm})

        result = adapter.execute(
            "aws.secretsmanager.describe_secret", {"secret_id": "prod/db"}, CREDS
        )

        sm.describe_secret.assert_called_once_with(SecretId="prod/db")
        assert result["secret"]["versions"] == {"v1": ["AWSCURRENT"]}
        assert result["secret"]["rotation_rules"]["AutomaticallyAfterDays"] == 30

    def test_list_secret_version_ids(self):
        sm = MagicMock()
        sm.list_secret_version_ids.return_value = {
            "Versions": [{"VersionId": "v1", "VersionStages": ["AWSPREVIOUS"]}]
        }
        adapter = make_adapter({"secretsmanager": sm})

        result = adapter.execute(
            "aws.secretsmanager.list_secret_version_ids",
            {"secret_id": "prod/db", "include_deprecated": True},
            CREDS,
        )

        sm.list_secret_version_ids.assert_called_once_with(
            SecretId="prod/db", IncludeDeprecated=True
        )
        assert result["versions"][0]["version_stages"] == ["AWSPREVIOUS"]

    @pytest.mark.parametrize("cap,method,params,expected", SM_SIMPLE_CASES)
    def test_simple_calls(self, cap, method, params, expected):
        sm = MagicMock()
        getattr(sm, method).return_value = dict(SM_REF)
        adapter = make_adapter({"secretsmanager": sm})

        result = adapter.execute(cap, params, CREDS)

        getattr(sm, method).assert_called_once_with(**expected)
        assert result["arn"] == SECRET_ARN
        assert result["version_id"] == "v2"

    def test_put_secret_value_never_echoes_value(self):
        sm = MagicMock()
        sm.put_secret_value.return_value = {**SM_REF, "VersionStages": ["AWSCURRENT"]}
        adapter = make_adapter({"secretsmanager": sm})

        result = adapter.execute(
            "aws.secretsmanager.put_secret_value",
            {
                "secret_id": "prod/db",
                "secret_string": "hunter2",
                "client_request_token": "k" * 32,
            },
            CREDS,
        )

        sm.put_secret_value.assert_called_once_with(
            SecretId="prod/db", SecretString="hunter2", ClientRequestToken="k" * 32
        )
        assert "hunter2" not in json.dumps(result)
        assert result["version_stages"] == ["AWSCURRENT"]

    def test_create_secret_requires_token(self):
        adapter = make_adapter({"secretsmanager": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.secretsmanager.create_secret", {"name": "prod/db"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_secret_needs_a_change(self):
        adapter = make_adapter({"secretsmanager": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.secretsmanager.update_secret", {"secret_id": "prod/db"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_secret(self):
        sm = MagicMock()
        sm.delete_secret.return_value = {
            **SM_REF,
            "DeletionDate": _dt("2026-11-04T00:00:00"),
        }
        adapter = make_adapter({"secretsmanager": sm})

        result = adapter.execute(
            "aws.secretsmanager.delete_secret",
            {"secret_id": "prod/db", "recovery_window_in_days": 7},
            CREDS,
        )

        sm.delete_secret.assert_called_once_with(
            SecretId="prod/db", RecoveryWindowInDays=7
        )
        assert result["deletion_date"] == "2026-11-04T00:00:00"

    def test_delete_secret_rejects_conflicting_options(self):
        adapter = make_adapter({"secretsmanager": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.secretsmanager.delete_secret",
                {
                    "secret_id": "prod/db",
                    "recovery_window_in_days": 7,
                    "force_delete_without_recovery": True,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_resource_policy_parses_json(self):
        sm = MagicMock()
        sm.get_resource_policy.return_value = {**SM_REF, "ResourcePolicy": '{"a": 1}'}
        adapter = make_adapter({"secretsmanager": sm})

        result = adapter.execute(
            "aws.secretsmanager.get_resource_policy", {"secret_id": "prod/db"}, CREDS
        )

        sm.get_resource_policy.assert_called_once_with(SecretId="prod/db")
        assert result["policy"] == {"a": 1}

    def test_tags(self):
        sm = MagicMock()
        adapter = make_adapter({"secretsmanager": sm})

        adapter.execute(
            "aws.secretsmanager.tag_resource",
            {"secret_id": "prod/db", "tags": {"env": "prod"}},
            CREDS,
        )
        result = adapter.execute(
            "aws.secretsmanager.untag_resource",
            {"secret_id": "prod/db", "tag_keys": ["env"]},
            CREDS,
        )

        sm.tag_resource.assert_called_once_with(
            SecretId="prod/db", Tags=[{"Key": "env", "Value": "prod"}]
        )
        sm.untag_resource.assert_called_once_with(SecretId="prod/db", TagKeys=["env"])
        assert result["status"] == "untagged"

    def test_missing_secret_maps_to_not_found(self):
        sm = MagicMock()
        sm.describe_secret.side_effect = make_client_error("ResourceNotFoundException")
        adapter = make_adapter({"secretsmanager": sm})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.secretsmanager.describe_secret", {"secret_id": "nope"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


# --- KMS ---

KEY_ID = "1234abcd-12ab-34cd-56ef-1234567890ab"

KMS_STATUS_CASES = [
    (
        "aws.kms.enable_key",
        "enable_key",
        {"key_id": KEY_ID},
        {"KeyId": KEY_ID},
        "enabled",
    ),
    (
        "aws.kms.disable_key",
        "disable_key",
        {"key_id": KEY_ID},
        {"KeyId": KEY_ID},
        "disabled",
    ),
    (
        "aws.kms.enable_key_rotation",
        "enable_key_rotation",
        {"key_id": KEY_ID, "rotation_period_in_days": 180},
        {"KeyId": KEY_ID, "RotationPeriodInDays": 180},
        "rotation_enabled",
    ),
    (
        "aws.kms.disable_key_rotation",
        "disable_key_rotation",
        {"key_id": KEY_ID},
        {"KeyId": KEY_ID},
        "rotation_disabled",
    ),
    (
        "aws.kms.create_alias",
        "create_alias",
        {"alias_name": "app", "target_key_id": KEY_ID},
        {"AliasName": "alias/app", "TargetKeyId": KEY_ID},
        "created",
    ),
    (
        "aws.kms.update_alias",
        "update_alias",
        {"alias_name": "alias/app", "target_key_id": KEY_ID},
        {"AliasName": "alias/app", "TargetKeyId": KEY_ID},
        "updated",
    ),
    (
        "aws.kms.delete_alias",
        "delete_alias",
        {"alias_name": "alias/app"},
        {"AliasName": "alias/app"},
        "deleted",
    ),
    (
        "aws.kms.put_key_policy",
        "put_key_policy",
        {"key_id": KEY_ID, "policy": {"Version": "2012-10-17"}},
        {
            "KeyId": KEY_ID,
            "PolicyName": "default",
            "Policy": '{"Version": "2012-10-17"}',
        },
        "updated",
    ),
    (
        "aws.kms.tag_resource",
        "tag_resource",
        {"key_id": KEY_ID, "tags": {"env": "prod"}},
        {"KeyId": KEY_ID, "Tags": [{"TagKey": "env", "TagValue": "prod"}]},
        "tagged",
    ),
    (
        "aws.kms.untag_resource",
        "untag_resource",
        {"key_id": KEY_ID, "tag_keys": ["env"]},
        {"KeyId": KEY_ID, "TagKeys": ["env"]},
        "untagged",
    ),
]


class TestKMS:
    def test_list_keys_paginates(self):
        kms = MagicMock()
        kms.list_keys.return_value = {
            "Keys": [{"KeyId": KEY_ID, "KeyArn": "arn:k"}],
            "Truncated": True,
            "NextMarker": "m2",
        }
        adapter = make_adapter({"kms": kms})

        result = adapter.execute(
            "aws.kms.list_keys", {"limit": 5000, "marker": "m1"}, CREDS
        )

        kms.list_keys.assert_called_once_with(Limit=1000, Marker="m1")
        assert result == {
            "keys": [{"key_id": KEY_ID, "key_arn": "arn:k"}],
            "next_marker": "m2",
        }

    def test_describe_key(self):
        kms = MagicMock()
        kms.describe_key.return_value = {
            "KeyMetadata": {
                "KeyId": KEY_ID,
                "KeyState": "Enabled",
                "KeySpec": "SYMMETRIC_DEFAULT",
            }
        }
        adapter = make_adapter({"kms": kms})

        result = adapter.execute("aws.kms.describe_key", {"key_id": "alias/app"}, CREDS)

        kms.describe_key.assert_called_once_with(KeyId="alias/app")
        assert result["key"]["key_state"] == "Enabled"

    def test_list_aliases_for_key(self):
        kms = MagicMock()
        kms.list_aliases.return_value = {
            "Aliases": [{"AliasName": "alias/app", "TargetKeyId": KEY_ID}],
            "Truncated": False,
            "NextMarker": "ignored",
        }
        adapter = make_adapter({"kms": kms})

        result = adapter.execute("aws.kms.list_aliases", {"key_id": KEY_ID}, CREDS)

        kms.list_aliases.assert_called_once_with(KeyId=KEY_ID)
        assert result["aliases"][0]["alias_name"] == "alias/app"
        assert result["next_marker"] is None

    def test_create_key(self):
        kms = MagicMock()
        kms.create_key.return_value = {
            "KeyMetadata": {"KeyId": KEY_ID, "Enabled": True}
        }
        adapter = make_adapter({"kms": kms})

        result = adapter.execute(
            "aws.kms.create_key",
            {
                "description": "app",
                "key_spec": "RSA_2048",
                "key_usage": "SIGN_VERIFY",
                "tags": {"env": "prod"},
            },
            CREDS,
        )

        kms.create_key.assert_called_once_with(
            Description="app",
            KeyUsage="SIGN_VERIFY",
            KeySpec="RSA_2048",
            Tags=[{"TagKey": "env", "TagValue": "prod"}],
        )
        assert result["key"]["key_id"] == KEY_ID

    @pytest.mark.parametrize("cap,method,params,expected,status", KMS_STATUS_CASES)
    def test_status_calls(self, cap, method, params, expected, status):
        kms = MagicMock()
        adapter = make_adapter({"kms": kms})

        result = adapter.execute(cap, params, CREDS)

        getattr(kms, method).assert_called_once_with(**expected)
        assert result["status"] == status

    def test_alias_under_aws_prefix_is_rejected(self):
        adapter = make_adapter({"kms": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.kms.create_alias",
                {"alias_name": "alias/aws/s3", "target_key_id": KEY_ID},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_schedule_and_cancel_key_deletion(self):
        kms = MagicMock()
        kms.schedule_key_deletion.return_value = {
            "KeyId": KEY_ID,
            "KeyState": "PendingDeletion",
            "DeletionDate": _dt("2026-11-28T00:00:00"),
            "PendingWindowInDays": 30,
        }
        kms.cancel_key_deletion.return_value = {"KeyId": KEY_ID}
        adapter = make_adapter({"kms": kms})

        scheduled = adapter.execute(
            "aws.kms.schedule_key_deletion",
            {"key_id": KEY_ID, "pending_window_in_days": 30},
            CREDS,
        )
        cancelled = adapter.execute(
            "aws.kms.cancel_key_deletion", {"key_id": KEY_ID}, CREDS
        )

        kms.schedule_key_deletion.assert_called_once_with(
            KeyId=KEY_ID, PendingWindowInDays=30
        )
        assert scheduled["key_state"] == "PendingDeletion"
        assert scheduled["deletion_date"] == "2026-11-28T00:00:00"
        assert cancelled["status"] == "deletion_cancelled"

    def test_rotation_status(self):
        kms = MagicMock()
        kms.get_key_rotation_status.return_value = {
            "KeyRotationEnabled": True,
            "RotationPeriodInDays": 365,
        }
        adapter = make_adapter({"kms": kms})

        result = adapter.execute(
            "aws.kms.get_key_rotation_status", {"key_id": KEY_ID}, CREDS
        )

        kms.get_key_rotation_status.assert_called_once_with(KeyId=KEY_ID)
        assert result["rotation_enabled"] is True

    def test_get_key_policy(self):
        kms = MagicMock()
        kms.get_key_policy.return_value = {"Policy": '{"Version": "2012-10-17"}'}
        adapter = make_adapter({"kms": kms})

        result = adapter.execute("aws.kms.get_key_policy", {"key_id": KEY_ID}, CREDS)

        kms.get_key_policy.assert_called_once_with(KeyId=KEY_ID, PolicyName="default")
        assert result["policy"] == {"Version": "2012-10-17"}

    def test_list_grants_and_tags(self):
        kms = MagicMock()
        kms.list_grants.return_value = {
            "Grants": [{"GrantId": "g1", "Operations": ["Decrypt"]}],
            "Truncated": False,
        }
        kms.list_resource_tags.return_value = {
            "Tags": [{"TagKey": "env", "TagValue": "prod"}]
        }
        adapter = make_adapter({"kms": kms})

        grants = adapter.execute(
            "aws.kms.list_grants", {"key_id": KEY_ID, "limit": 500}, CREDS
        )
        tags = adapter.execute("aws.kms.list_resource_tags", {"key_id": KEY_ID}, CREDS)

        kms.list_grants.assert_called_once_with(KeyId=KEY_ID, Limit=100)
        assert grants["grants"][0]["operations"] == ["Decrypt"]
        assert tags["tags"] == {"env": "prod"}

    def test_encrypt_returns_base64(self):
        kms = MagicMock()
        kms.encrypt.return_value = {
            "KeyId": "arn:k",
            "CiphertextBlob": b"\x01\x02",
            "EncryptionAlgorithm": "SYMMETRIC_DEFAULT",
        }
        adapter = make_adapter({"kms": kms})

        result = adapter.execute(
            "aws.kms.encrypt",
            {
                "key_id": "alias/app",
                "plaintext": "hi",
                "encryption_context": {"app": "web"},
            },
            CREDS,
        )

        kms.encrypt.assert_called_once_with(
            KeyId="alias/app", Plaintext=b"hi", EncryptionContext={"app": "web"}
        )
        assert result["ciphertext_base64"] == "AQI="

    def test_encrypt_rejects_large_plaintext(self):
        adapter = make_adapter({"kms": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.kms.encrypt", {"key_id": KEY_ID, "plaintext": "x" * 4097}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_public_key(self):
        kms = MagicMock()
        kms.get_public_key.return_value = {
            "KeyId": "arn:k",
            "PublicKey": b"\x30\x82",
            "KeySpec": "RSA_2048",
            "SigningAlgorithms": ["RSASSA_PSS_SHA_256"],
        }
        adapter = make_adapter({"kms": kms})

        result = adapter.execute("aws.kms.get_public_key", {"key_id": KEY_ID}, CREDS)

        kms.get_public_key.assert_called_once_with(KeyId=KEY_ID)
        assert result["public_key_base64"] == "MII="
        assert result["signing_algorithms"] == ["RSASSA_PSS_SHA_256"]


# --- ECR ---

ECR_REPO = {
    "repositoryName": "team/web",
    "repositoryArn": "arn:aws:ecr:us-west-2:123:repository/team/web",
    "repositoryUri": "123.dkr.ecr.us-west-2.amazonaws.com/team/web",
    "imageTagMutability": "IMMUTABLE",
    "imageScanningConfiguration": {"scanOnPush": True},
}
ECR_ARN = ECR_REPO["repositoryArn"]
ECR_LIFECYCLE = {
    "rules": [
        {
            "rulePriority": 1,
            "selection": {
                "tagStatus": "untagged",
                "countType": "imageCountMoreThan",
                "countNumber": 5,
            },
            "action": {"type": "expire"},
        }
    ]
}

ECR_REPO_CASES = [
    (
        "aws.ecr.put_lifecycle_policy",
        "put_lifecycle_policy",
        {"repository_name": "team/web", "lifecycle_policy": ECR_LIFECYCLE},
        {
            "repositoryName": "team/web",
            "lifecyclePolicyText": json.dumps(ECR_LIFECYCLE),
        },
        "status",
        "updated",
    ),
    (
        "aws.ecr.delete_lifecycle_policy",
        "delete_lifecycle_policy",
        {"repository_name": "team/web"},
        {"repositoryName": "team/web"},
        "status",
        "deleted",
    ),
    (
        "aws.ecr.set_repository_policy",
        "set_repository_policy",
        {"repository_name": "team/web", "policy": '{"Version": "2012-10-17"}'},
        {"repositoryName": "team/web", "policyText": '{"Version": "2012-10-17"}'},
        "status",
        "updated",
    ),
    (
        "aws.ecr.delete_repository_policy",
        "delete_repository_policy",
        {"repository_name": "team/web"},
        {"repositoryName": "team/web"},
        "status",
        "deleted",
    ),
    (
        "aws.ecr.put_image_tag_mutability",
        "put_image_tag_mutability",
        {"repository_name": "team/web", "image_tag_mutability": "MUTABLE"},
        {"repositoryName": "team/web", "imageTagMutability": "MUTABLE"},
        "repository_name",
        "team/web",
    ),
    (
        "aws.ecr.put_image_scanning_configuration",
        "put_image_scanning_configuration",
        {"repository_name": "team/web", "scan_on_push": False},
        {
            "repositoryName": "team/web",
            "imageScanningConfiguration": {"scanOnPush": False},
        },
        "repository_name",
        "team/web",
    ),
]


class TestECR:
    def test_describe_repositories(self):
        ecr = MagicMock()
        ecr.describe_repositories.return_value = {
            "repositories": [ECR_REPO],
            "nextToken": "n2",
        }
        adapter = make_adapter({"ecr": ecr})

        result = adapter.execute(
            "aws.ecr.describe_repositories",
            {"max_results": 5000, "next_token": "n1"},
            CREDS,
        )

        ecr.describe_repositories.assert_called_once_with(
            maxResults=1000, nextToken="n1"
        )
        repo = result["repositories"][0]
        assert repo["repository_uri"].endswith("/team/web")
        assert repo["scan_on_push"] is True
        assert result["next_token"] == "n2"

    def test_create_repository(self):
        ecr = MagicMock()
        ecr.create_repository.return_value = {"repository": ECR_REPO}
        adapter = make_adapter({"ecr": ecr})

        result = adapter.execute(
            "aws.ecr.create_repository",
            {
                "repository_name": "team/web",
                "image_tag_mutability": "IMMUTABLE",
                "scan_on_push": True,
                "kms_key": "arn:aws:kms:us-west-2:123:key/k",
                "tags": {"env": "prod"},
            },
            CREDS,
        )

        ecr.create_repository.assert_called_once_with(
            repositoryName="team/web",
            imageTagMutability="IMMUTABLE",
            imageScanningConfiguration={"scanOnPush": True},
            encryptionConfiguration={
                "encryptionType": "KMS",
                "kmsKey": "arn:aws:kms:us-west-2:123:key/k",
            },
            tags=[{"Key": "env", "Value": "prod"}],
        )
        assert result["repository"]["repository_name"] == "team/web"

    def test_delete_repository_force(self):
        ecr = MagicMock()
        ecr.delete_repository.return_value = {"repository": ECR_REPO}
        adapter = make_adapter({"ecr": ecr})

        result = adapter.execute(
            "aws.ecr.delete_repository",
            {"repository_name": "team/web", "force": True},
            CREDS,
        )

        ecr.delete_repository.assert_called_once_with(
            repositoryName="team/web", force=True
        )
        assert result["status"] == "deleted"

    def test_list_images(self):
        ecr = MagicMock()
        ecr.list_images.return_value = {
            "imageIds": [{"imageTag": "v1", "imageDigest": "sha256:a"}]
        }
        adapter = make_adapter({"ecr": ecr})

        result = adapter.execute(
            "aws.ecr.list_images",
            {"repository_name": "team/web", "tag_status": "TAGGED"},
            CREDS,
        )

        ecr.list_images.assert_called_once_with(
            repositoryName="team/web", filter={"tagStatus": "TAGGED"}
        )
        assert result["images"] == [{"image_tag": "v1", "image_digest": "sha256:a"}]

    def test_describe_images_by_id_skips_paging(self):
        ecr = MagicMock()
        ecr.describe_images.return_value = {
            "imageDetails": [
                {
                    "imageDigest": "sha256:a",
                    "imageTags": ["v1"],
                    "imageSizeInBytes": 1024,
                    "imagePushedAt": _dt("2026-10-01T00:00:00"),
                    "imageScanStatus": {"status": "COMPLETE"},
                    "imageScanFindingsSummary": {"findingSeverityCounts": {"HIGH": 2}},
                }
            ]
        }
        adapter = make_adapter({"ecr": ecr})

        result = adapter.execute(
            "aws.ecr.describe_images",
            {"repository_name": "team/web", "image_tags": ["v1"], "max_results": 10},
            CREDS,
        )

        ecr.describe_images.assert_called_once_with(
            repositoryName="team/web", imageIds=[{"imageTag": "v1"}]
        )
        image = result["images"][0]
        assert image["pushed_at"] == "2026-10-01T00:00:00"
        assert image["finding_counts"] == {"HIGH": 2}

    def test_batch_delete_image(self):
        ecr = MagicMock()
        ecr.batch_delete_image.return_value = {
            "imageIds": [{"imageDigest": "sha256:a"}],
            "failures": [
                {"imageId": {"imageTag": "v9"}, "failureCode": "ImageNotFound"}
            ],
        }
        adapter = make_adapter({"ecr": ecr})

        result = adapter.execute(
            "aws.ecr.batch_delete_image",
            {
                "repository_name": "team/web",
                "image_tags": ["v9"],
                "image_digests": ["sha256:a"],
            },
            CREDS,
        )

        ecr.batch_delete_image.assert_called_once_with(
            repositoryName="team/web",
            imageIds=[{"imageTag": "v9"}, {"imageDigest": "sha256:a"}],
        )
        assert result["deleted"][0]["image_digest"] == "sha256:a"
        assert result["failures"][0]["failureCode"] == "ImageNotFound"

    def test_batch_delete_image_needs_ids(self):
        adapter = make_adapter({"ecr": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ecr.batch_delete_image", {"repository_name": "team/web"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_policies(self):
        ecr = MagicMock()
        ecr.get_lifecycle_policy.return_value = {
            "repositoryName": "team/web",
            "lifecyclePolicyText": '{"rules": []}',
        }
        ecr.get_repository_policy.return_value = {
            "repositoryName": "team/web",
            "policyText": '{"Statement": []}',
        }
        adapter = make_adapter({"ecr": ecr})

        lifecycle = adapter.execute(
            "aws.ecr.get_lifecycle_policy", {"repository_name": "team/web"}, CREDS
        )
        access = adapter.execute(
            "aws.ecr.get_repository_policy", {"repository_name": "team/web"}, CREDS
        )

        ecr.get_lifecycle_policy.assert_called_once_with(repositoryName="team/web")
        assert lifecycle["lifecycle_policy"] == {"rules": []}
        assert access["policy"] == {"Statement": []}

    @pytest.mark.parametrize("cap,method,params,expected,field,value", ECR_REPO_CASES)
    def test_repository_settings(self, cap, method, params, expected, field, value):
        ecr = MagicMock()
        getattr(ecr, method).return_value = {"repositoryName": "team/web"}
        adapter = make_adapter({"ecr": ecr})

        result = adapter.execute(cap, params, CREDS)

        getattr(ecr, method).assert_called_once_with(**expected)
        assert result[field] == value

    def test_scan_and_findings(self):
        ecr = MagicMock()
        ecr.start_image_scan.return_value = {
            "repositoryName": "team/web",
            "imageId": {"imageDigest": "sha256:a"},
            "imageScanStatus": {"status": "IN_PROGRESS"},
        }
        ecr.describe_image_scan_findings.return_value = {
            "imageScanStatus": {"status": "COMPLETE"},
            "imageScanFindings": {
                "findingSeverityCounts": {"CRITICAL": 1},
                "findings": [{"name": "CVE-2026-1", "severity": "CRITICAL"}],
            },
        }
        adapter = make_adapter({"ecr": ecr})

        started = adapter.execute(
            "aws.ecr.start_image_scan",
            {"repository_name": "team/web", "image_tag": "v1"},
            CREDS,
        )
        findings = adapter.execute(
            "aws.ecr.describe_image_scan_findings",
            {"repository_name": "team/web", "image_digest": "sha256:a"},
            CREDS,
        )

        ecr.start_image_scan.assert_called_once_with(
            repositoryName="team/web", imageId={"imageTag": "v1"}
        )
        ecr.describe_image_scan_findings.assert_called_once_with(
            repositoryName="team/web", imageId={"imageDigest": "sha256:a"}
        )
        assert started["status"] == "IN_PROGRESS"
        assert findings["findings"][0]["name"] == "CVE-2026-1"
        assert findings["severity_counts"] == {"CRITICAL": 1}

    def test_scan_needs_image(self):
        adapter = make_adapter({"ecr": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ecr.start_image_scan", {"repository_name": "team/web"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_tags(self):
        ecr = MagicMock()
        ecr.list_tags_for_resource.return_value = {
            "tags": [{"Key": "env", "Value": "prod"}]
        }
        adapter = make_adapter({"ecr": ecr})

        listed = adapter.execute(
            "aws.ecr.list_tags_for_resource", {"resource_arn": ECR_ARN}, CREDS
        )
        adapter.execute(
            "aws.ecr.tag_resource",
            {"resource_arn": ECR_ARN, "tags": {"team": "web"}},
            CREDS,
        )
        adapter.execute(
            "aws.ecr.untag_resource",
            {"resource_arn": ECR_ARN, "tag_keys": ["team"]},
            CREDS,
        )

        assert listed["tags"] == {"env": "prod"}
        ecr.tag_resource.assert_called_once_with(
            resourceArn=ECR_ARN, tags=[{"Key": "team", "Value": "web"}]
        )
        ecr.untag_resource.assert_called_once_with(
            resourceArn=ECR_ARN, tagKeys=["team"]
        )

    def test_missing_repository_maps_to_not_found(self):
        ecr = MagicMock()
        ecr.list_images.side_effect = make_client_error("RepositoryNotFoundException")
        adapter = make_adapter({"ecr": ecr})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.ecr.list_images", {"repository_name": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND


# --- Systems Manager ---

COMMAND_ID = "c0ffee00-1111-2222-3333-444444444444"
SSM_CMD = {
    "CommandId": COMMAND_ID,
    "DocumentName": "AWS-RunShellScript",
    "Status": "Pending",
    "InstanceIds": ["i-1"],
    "Parameters": {"commands": ["uptime"]},
}
AUTOMATION_ID = "a1b2c3d4-5678-90ab-cdef-111111111111"


class TestSSM:
    def test_describe_parameters(self):
        ssm = MagicMock()
        ssm.describe_parameters.return_value = {
            "Parameters": [{"Name": "/prod/db", "Type": "SecureString", "Version": 3}],
            "NextToken": "n2",
        }
        adapter = make_adapter({"ssm": ssm})

        result = adapter.execute(
            "aws.ssm.describe_parameters",
            {"name_prefix": "/prod/", "max_results": 99},
            CREDS,
        )

        ssm.describe_parameters.assert_called_once_with(
            ParameterFilters=[
                {"Key": "Name", "Option": "BeginsWith", "Values": ["/prod/"]}
            ],
            MaxResults=50,
        )
        assert result["parameters"][0]["type"] == "SecureString"
        assert result["next_token"] == "n2"

    def test_get_parameter_never_decrypts(self):
        ssm = MagicMock()
        ssm.get_parameter.return_value = {
            "Parameter": {
                "Name": "/prod/level",
                "Type": "String",
                "Value": "info",
                "Version": 1,
            }
        }
        adapter = make_adapter({"ssm": ssm})

        result = adapter.execute(
            "aws.ssm.get_parameter", {"name": "/prod/level"}, CREDS
        )

        ssm.get_parameter.assert_called_once_with(
            Name="/prod/level", WithDecryption=False
        )
        assert result["parameter"]["value"] == "info"
        assert result["parameter"]["value_withheld"] is False

    def test_secure_string_values_withheld(self):
        ssm = MagicMock()
        ssm.get_parameters_by_path.return_value = {
            "Parameters": [
                {
                    "Name": "/prod/pw",
                    "Type": "SecureString",
                    "Value": "AQICAHciphertext",
                },
                {"Name": "/prod/host", "Type": "String", "Value": "db.local"},
            ]
        }
        ssm.get_parameter_history.return_value = {
            "Parameters": [
                {
                    "Name": "/prod/pw",
                    "Type": "SecureString",
                    "Value": "AQIold",
                    "Labels": ["v1"],
                }
            ]
        }
        adapter = make_adapter({"ssm": ssm})

        by_path = adapter.execute(
            "aws.ssm.get_parameters_by_path",
            {"path": "/prod", "recursive": True, "max_results": 50},
            CREDS,
        )
        history = adapter.execute(
            "aws.ssm.get_parameter_history", {"name": "/prod/pw"}, CREDS
        )

        ssm.get_parameters_by_path.assert_called_once_with(
            Path="/prod", WithDecryption=False, Recursive=True, MaxResults=10
        )
        ssm.get_parameter_history.assert_called_once_with(
            Name="/prod/pw", WithDecryption=False
        )
        assert by_path["parameters"][0]["value"] is None
        assert by_path["parameters"][0]["value_withheld"] is True
        assert by_path["parameters"][1]["value"] == "db.local"
        assert "AQI" not in json.dumps(history)
        assert history["history"][0]["labels"] == ["v1"]

    def test_put_parameter(self):
        ssm = MagicMock()
        ssm.put_parameter.return_value = {"Version": 4, "Tier": "Standard"}
        adapter = make_adapter({"ssm": ssm})

        result = adapter.execute(
            "aws.ssm.put_parameter",
            {
                "name": "/prod/level",
                "value": "debug",
                "type": "String",
                "overwrite": True,
            },
            CREDS,
        )

        ssm.put_parameter.assert_called_once_with(
            Name="/prod/level", Value="debug", Type="String", Overwrite=True
        )
        assert result == {"name": "/prod/level", "version": 4, "tier": "Standard"}

    def test_put_parameter_rejects_tags_with_overwrite(self):
        adapter = make_adapter({"ssm": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ssm.put_parameter",
                {"name": "/a", "value": "b", "overwrite": True, "tags": {"k": "v"}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_parameters(self):
        ssm = MagicMock()
        ssm.delete_parameters.return_value = {
            "DeletedParameters": ["/a"],
            "InvalidParameters": ["/b"],
        }
        adapter = make_adapter({"ssm": ssm})

        one = adapter.execute("aws.ssm.delete_parameter", {"name": "/a"}, CREDS)
        many = adapter.execute(
            "aws.ssm.delete_parameters", {"names": ["/a", "/b"]}, CREDS
        )

        ssm.delete_parameter.assert_called_once_with(Name="/a")
        ssm.delete_parameters.assert_called_once_with(Names=["/a", "/b"])
        assert one["status"] == "deleted"
        assert many == {"deleted": ["/a"], "invalid": ["/b"]}

    def test_describe_instance_information(self):
        ssm = MagicMock()
        ssm.describe_instance_information.return_value = {
            "InstanceInformationList": [
                {"InstanceId": "i-1", "PingStatus": "Online", "PlatformType": "Linux"}
            ]
        }
        adapter = make_adapter({"ssm": ssm})

        result = adapter.execute(
            "aws.ssm.describe_instance_information", {"max_results": 1}, CREDS
        )

        ssm.describe_instance_information.assert_called_once_with(MaxResults=5)
        assert result["instances"][0]["ping_status"] == "Online"

    def test_send_command(self):
        ssm = MagicMock()
        ssm.send_command.return_value = {"Command": SSM_CMD}
        adapter = make_adapter({"ssm": ssm})

        result = adapter.execute(
            "aws.ssm.send_command",
            {
                "document_name": "AWS-RunShellScript",
                "instance_ids": ["i-1"],
                "parameters": {"commands": ["uptime"]},
                "comment": "check",
                "timeout_seconds": 60,
            },
            CREDS,
        )

        ssm.send_command.assert_called_once_with(
            DocumentName="AWS-RunShellScript",
            InstanceIds=["i-1"],
            Parameters={"commands": ["uptime"]},
            Comment="check",
            TimeoutSeconds=60,
        )
        assert result["command"]["command_id"] == COMMAND_ID
        assert "parameters" not in result["command"]

    def test_list_commands_and_invocations(self):
        ssm = MagicMock()
        ssm.list_commands.return_value = {"Commands": [SSM_CMD]}
        ssm.list_command_invocations.return_value = {
            "CommandInvocations": [
                {
                    "CommandId": COMMAND_ID,
                    "InstanceId": "i-1",
                    "Status": "Success",
                    "CommandPlugins": [
                        {"Name": "aws:runShellScript", "Output": "up 3 days"}
                    ],
                }
            ]
        }
        adapter = make_adapter({"ssm": ssm})

        commands = adapter.execute(
            "aws.ssm.list_commands", {"instance_id": "i-1"}, CREDS
        )
        invocations = adapter.execute(
            "aws.ssm.list_command_invocations",
            {"command_id": COMMAND_ID, "details": True},
            CREDS,
        )

        ssm.list_commands.assert_called_once_with(InstanceId="i-1")
        ssm.list_command_invocations.assert_called_once_with(
            CommandId=COMMAND_ID, Details=True
        )
        assert commands["commands"][0]["status"] == "Pending"
        assert invocations["invocations"][0]["plugins"][0]["output"] == "up 3 days"

    def test_get_command_invocation(self):
        ssm = MagicMock()
        ssm.get_command_invocation.return_value = {
            "CommandId": COMMAND_ID,
            "InstanceId": "i-1",
            "Status": "Success",
            "ResponseCode": 0,
            "StandardOutputContent": "ok",
        }
        adapter = make_adapter({"ssm": ssm})

        result = adapter.execute(
            "aws.ssm.get_command_invocation",
            {"command_id": COMMAND_ID, "instance_id": "i-1"},
            CREDS,
        )

        ssm.get_command_invocation.assert_called_once_with(
            CommandId=COMMAND_ID, InstanceId="i-1"
        )
        assert result["standard_output"] == "ok"
        assert result["response_code"] == 0

    def test_cancel_command(self):
        ssm = MagicMock()
        adapter = make_adapter({"ssm": ssm})

        result = adapter.execute(
            "aws.ssm.cancel_command",
            {"command_id": COMMAND_ID, "instance_ids": ["i-1"]},
            CREDS,
        )

        ssm.cancel_command.assert_called_once_with(
            CommandId=COMMAND_ID, InstanceIds=["i-1"]
        )
        assert result["status"] == "cancel_requested"

    def test_documents(self):
        ssm = MagicMock()
        ssm.list_documents.return_value = {
            "DocumentIdentifiers": [
                {"Name": "AWS-RunShellScript", "DocumentType": "Command"}
            ]
        }
        ssm.describe_document.return_value = {
            "Document": {
                "Name": "AWS-RunShellScript",
                "Parameters": [{"Name": "commands", "Type": "StringList"}],
            }
        }
        adapter = make_adapter({"ssm": ssm})
        filters = [{"Key": "DocumentType", "Values": ["Command"]}]

        listed = adapter.execute("aws.ssm.list_documents", {"filters": filters}, CREDS)
        described = adapter.execute(
            "aws.ssm.describe_document",
            {"name": "AWS-RunShellScript", "document_version": "1"},
            CREDS,
        )

        ssm.list_documents.assert_called_once_with(Filters=filters)
        ssm.describe_document.assert_called_once_with(
            Name="AWS-RunShellScript", DocumentVersion="1"
        )
        assert listed["documents"][0]["document_type"] == "Command"
        assert described["document"]["parameters"][0]["name"] == "commands"

    def test_automation_lifecycle(self):
        ssm = MagicMock()
        ssm.start_automation_execution.return_value = {
            "AutomationExecutionId": AUTOMATION_ID
        }
        ssm.describe_automation_executions.return_value = {
            "AutomationExecutionMetadataList": [
                {
                    "AutomationExecutionId": AUTOMATION_ID,
                    "AutomationExecutionStatus": "InProgress",
                }
            ]
        }
        ssm.get_automation_execution.return_value = {
            "AutomationExecution": {
                "AutomationExecutionId": AUTOMATION_ID,
                "AutomationExecutionStatus": "Success",
                "StepExecutions": [{"StepName": "restart", "StepStatus": "Success"}],
            }
        }
        adapter = make_adapter({"ssm": ssm})
        token = "11111111-2222-3333-4444-555555555555"

        started = adapter.execute(
            "aws.ssm.start_automation_execution",
            {
                "document_name": "AWS-RestartEC2Instance",
                "parameters": {"InstanceId": "i-1"},
                "client_token": token,
            },
            CREDS,
        )
        listed = adapter.execute("aws.ssm.describe_automation_executions", {}, CREDS)
        detail = adapter.execute(
            "aws.ssm.get_automation_execution",
            {"automation_execution_id": AUTOMATION_ID},
            CREDS,
        )
        stopped = adapter.execute(
            "aws.ssm.stop_automation_execution",
            {"automation_execution_id": AUTOMATION_ID, "type": "Cancel"},
            CREDS,
        )

        ssm.start_automation_execution.assert_called_once_with(
            DocumentName="AWS-RestartEC2Instance",
            ClientToken=token,
            Parameters={"InstanceId": ["i-1"]},
        )
        ssm.stop_automation_execution.assert_called_once_with(
            AutomationExecutionId=AUTOMATION_ID, Type="Cancel"
        )
        assert started["automation_execution_id"] == AUTOMATION_ID
        assert listed["executions"][0]["status"] == "InProgress"
        assert detail["execution"]["steps"][0]["status"] == "Success"
        assert stopped["status"] == "stop_requested"

    def test_start_automation_requires_client_token(self):
        adapter = make_adapter({"ssm": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ssm.start_automation_execution", {"document_name": "AWS-X"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_parameter_maps_to_not_found(self):
        ssm = MagicMock()
        ssm.get_parameter.side_effect = make_client_error("ParameterNotFound")
        adapter = make_adapter({"ssm": ssm})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.ssm.get_parameter", {"name": "/nope"}, CREDS)
        assert exc.value.code == NOT_FOUND


# --- CloudFront ---

CF_ARN = "arn:aws:cloudfront::123:distribution/E123"
CF_DIST = {
    "Id": "E123",
    "ARN": CF_ARN,
    "DomainName": "d1.cloudfront.net",
    "Status": "Deployed",
    "Enabled": True,
    "Aliases": {"Quantity": 1, "Items": ["www.example.com"]},
    "Origins": {
        "Quantity": 1,
        "Items": [{"Id": "s3", "DomainName": "b.s3.amazonaws.com"}],
    },
}
CF_CONFIG = {
    "CallerReference": "ref",
    "Comment": "site",
    "Enabled": True,
    "Origins": CF_DIST["Origins"],
    "DefaultCacheBehavior": {
        "TargetOriginId": "s3",
        "ViewerProtocolPolicy": "allow-all",
    },
}


class TestCloudFront:
    def test_list_distributions(self):
        cf = MagicMock()
        cf.list_distributions.return_value = {
            "DistributionList": {
                "Items": [CF_DIST],
                "IsTruncated": True,
                "NextMarker": "m2",
            }
        }
        adapter = make_adapter({"cloudfront": cf})

        result = adapter.execute(
            "aws.cloudfront.list_distributions", {"max_items": 50}, CREDS
        )

        cf.list_distributions.assert_called_once_with(MaxItems="50")
        dist = result["distributions"][0]
        assert dist["aliases"] == ["www.example.com"]
        assert dist["origins"] == [{"id": "s3", "domain_name": "b.s3.amazonaws.com"}]
        assert result["next_marker"] == "m2"

    def test_get_distribution(self):
        cf = MagicMock()
        cf.get_distribution.return_value = {
            "ETag": "E1",
            "Distribution": {
                "Id": "E123",
                "Status": "InProgress",
                "DomainName": "d1.cloudfront.net",
                "DistributionConfig": CF_CONFIG,
            },
        }
        adapter = make_adapter({"cloudfront": cf})

        result = adapter.execute(
            "aws.cloudfront.get_distribution", {"distribution_id": "E123"}, CREDS
        )

        cf.get_distribution.assert_called_once_with(Id="E123")
        dist = result["distribution"]
        assert dist["etag"] == "E1"
        assert dist["enabled"] is True
        assert dist["status"] == "InProgress"
        assert dist["default_cache_behavior"]["TargetOriginId"] == "s3"

    def test_set_distribution_enabled_round_trips_config(self):
        cf = MagicMock()
        cf.get_distribution_config.return_value = {
            "ETag": "E1",
            "DistributionConfig": CF_CONFIG,
        }
        cf.update_distribution.return_value = {
            "Distribution": {**CF_DIST, "Status": "InProgress"}
        }
        adapter = make_adapter({"cloudfront": cf})

        result = adapter.execute(
            "aws.cloudfront.set_distribution_enabled",
            {"distribution_id": "E123", "enabled": False},
            CREDS,
        )

        cf.update_distribution.assert_called_once_with(
            Id="E123", IfMatch="E1", DistributionConfig={**CF_CONFIG, "Enabled": False}
        )
        assert result["distribution"]["status"] == "InProgress"

    def test_remove_distribution_uses_etag(self):
        cf = MagicMock()
        cf.get_distribution.return_value = {
            "ETag": "E2",
            "Distribution": {
                "Id": "E123",
                "DistributionConfig": {**CF_CONFIG, "Enabled": False},
            },
        }
        adapter = make_adapter({"cloudfront": cf})

        result = adapter.execute(
            "aws.cloudfront.delete_distribution", {"distribution_id": "E123"}, CREDS
        )

        cf.delete_distribution.assert_called_once_with(Id="E123", IfMatch="E2")
        assert result["status"] == "deleted"

    def test_remove_enabled_distribution_is_rejected(self):
        cf = MagicMock()
        cf.get_distribution.return_value = {
            "ETag": "E2",
            "Distribution": {"Id": "E123", "DistributionConfig": CF_CONFIG},
        }
        adapter = make_adapter({"cloudfront": cf})

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.cloudfront.delete_distribution", {"distribution_id": "E123"}, CREDS
            )

        assert exc.value.code == BAD_REQUEST
        cf.delete_distribution.assert_not_called()

    def test_create_invalidation(self):
        cf = MagicMock()
        cf.create_invalidation.return_value = {
            "Invalidation": {
                "Id": "I1",
                "Status": "InProgress",
                "InvalidationBatch": {
                    "Paths": {"Quantity": 2, "Items": ["/index.html", "/img/*"]},
                    "CallerReference": "deploy-42",
                },
            }
        }
        adapter = make_adapter({"cloudfront": cf})

        result = adapter.execute(
            "aws.cloudfront.create_invalidation",
            {
                "distribution_id": "E123",
                "paths": ["/index.html", "img/*"],
                "caller_reference": "deploy-42",
            },
            CREDS,
        )

        cf.create_invalidation.assert_called_once_with(
            DistributionId="E123",
            InvalidationBatch={
                "Paths": {"Quantity": 2, "Items": ["/index.html", "/img/*"]},
                "CallerReference": "deploy-42",
            },
        )
        assert result["invalidation"]["invalidation_id"] == "I1"
        assert result["invalidation"]["paths"] == ["/index.html", "/img/*"]

    def test_list_and_get_invalidation(self):
        cf = MagicMock()
        cf.list_invalidations.return_value = {
            "InvalidationList": {
                "Items": [{"Id": "I1", "Status": "Completed"}],
                "IsTruncated": False,
            }
        }
        cf.get_invalidation.return_value = {
            "Invalidation": {"Id": "I1", "Status": "Completed"}
        }
        adapter = make_adapter({"cloudfront": cf})

        listed = adapter.execute(
            "aws.cloudfront.list_invalidations",
            {"distribution_id": "E123", "marker": "m"},
            CREDS,
        )
        one = adapter.execute(
            "aws.cloudfront.get_invalidation",
            {"distribution_id": "E123", "invalidation_id": "I1"},
            CREDS,
        )

        cf.list_invalidations.assert_called_once_with(DistributionId="E123", Marker="m")
        cf.get_invalidation.assert_called_once_with(DistributionId="E123", Id="I1")
        assert listed["invalidations"][0]["status"] == "Completed"
        assert listed["next_marker"] is None
        assert one["invalidation"]["status"] == "Completed"

    def test_list_cache_policies(self):
        cf = MagicMock()
        cf.list_cache_policies.return_value = {
            "CachePolicyList": {
                "Items": [
                    {
                        "Type": "managed",
                        "CachePolicy": {
                            "Id": "p1",
                            "CachePolicyConfig": {
                                "Name": "CachingOptimized",
                                "DefaultTTL": 86400,
                            },
                        },
                    }
                ]
            }
        }
        adapter = make_adapter({"cloudfront": cf})

        result = adapter.execute(
            "aws.cloudfront.list_cache_policies", {"type": "managed"}, CREDS
        )

        cf.list_cache_policies.assert_called_once_with(Type="managed")
        assert result["cache_policies"][0]["name"] == "CachingOptimized"

    def test_list_origin_access_controls(self):
        cf = MagicMock()
        cf.list_origin_access_controls.return_value = {
            "OriginAccessControlList": {
                "Items": [
                    {"Id": "oac1", "Name": "s3", "OriginAccessControlOriginType": "s3"}
                ]
            }
        }
        adapter = make_adapter({"cloudfront": cf})

        result = adapter.execute(
            "aws.cloudfront.list_origin_access_controls", {}, CREDS
        )

        cf.list_origin_access_controls.assert_called_once_with()
        assert result["origin_access_controls"][0]["origin_type"] == "s3"

    def test_list_functions(self):
        cf = MagicMock()
        cf.list_functions.return_value = {
            "FunctionList": {
                "Items": [
                    {
                        "Name": "rewrite",
                        "Status": "DEPLOYED",
                        "FunctionMetadata": {"Stage": "LIVE", "FunctionARN": "arn:f"},
                        "FunctionConfig": {
                            "Runtime": "cloudfront-js-2.0",
                            "Comment": "",
                        },
                    }
                ]
            }
        }
        adapter = make_adapter({"cloudfront": cf})

        result = adapter.execute(
            "aws.cloudfront.list_functions", {"stage": "LIVE"}, CREDS
        )

        cf.list_functions.assert_called_once_with(Stage="LIVE")
        assert result["functions"][0]["runtime"] == "cloudfront-js-2.0"

    def test_tags(self):
        cf = MagicMock()
        cf.list_tags_for_resource.return_value = {
            "Tags": {"Items": [{"Key": "env", "Value": "prod"}]}
        }
        adapter = make_adapter({"cloudfront": cf})

        listed = adapter.execute(
            "aws.cloudfront.list_tags_for_resource", {"resource_arn": CF_ARN}, CREDS
        )
        adapter.execute(
            "aws.cloudfront.tag_resource",
            {"resource_arn": CF_ARN, "tags": {"team": "web"}},
            CREDS,
        )
        adapter.execute(
            "aws.cloudfront.untag_resource",
            {"resource_arn": CF_ARN, "tag_keys": ["team"]},
            CREDS,
        )

        assert listed["tags"] == {"env": "prod"}
        cf.tag_resource.assert_called_once_with(
            Resource=CF_ARN, Tags={"Items": [{"Key": "team", "Value": "web"}]}
        )
        cf.untag_resource.assert_called_once_with(
            Resource=CF_ARN, TagKeys={"Items": ["team"]}
        )

    def test_missing_distribution_maps_to_not_found(self):
        cf = MagicMock()
        cf.get_distribution.side_effect = make_client_error(
            "NoSuchDistribution", status=404
        )
        adapter = make_adapter({"cloudfront": cf})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.cloudfront.get_distribution", {"distribution_id": "E0"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


# --- ACM ---

CERT_ARN = "arn:aws:acm:us-west-2:123:certificate/abcd-1234"

ACM_STATUS_CASES = [
    (
        "aws.acm.delete_certificate",
        "delete_certificate",
        {"certificate_arn": CERT_ARN},
        {"CertificateArn": CERT_ARN},
        "deleted",
    ),
    (
        "aws.acm.renew_certificate",
        "renew_certificate",
        {"certificate_arn": CERT_ARN},
        {"CertificateArn": CERT_ARN},
        "renewal_started",
    ),
    (
        "aws.acm.resend_validation_email",
        "resend_validation_email",
        {
            "certificate_arn": CERT_ARN,
            "domain": "www.example.com",
            "validation_domain": "example.com",
        },
        {
            "CertificateArn": CERT_ARN,
            "Domain": "www.example.com",
            "ValidationDomain": "example.com",
        },
        "sent",
    ),
    (
        "aws.acm.add_tags_to_certificate",
        "add_tags_to_certificate",
        {"certificate_arn": CERT_ARN, "tags": {"env": "prod"}},
        {"CertificateArn": CERT_ARN, "Tags": [{"Key": "env", "Value": "prod"}]},
        "tagged",
    ),
    (
        "aws.acm.remove_tags_from_certificate",
        "remove_tags_from_certificate",
        {"certificate_arn": CERT_ARN, "tag_keys": ["env"]},
        {"CertificateArn": CERT_ARN, "Tags": [{"Key": "env"}]},
        "untagged",
    ),
]


class TestACM:
    def test_list_certificates(self):
        acm = MagicMock()
        acm.list_certificates.return_value = {
            "CertificateSummaryList": [
                {
                    "CertificateArn": CERT_ARN,
                    "DomainName": "example.com",
                    "Status": "ISSUED",
                    "NotAfter": _dt("2027-01-01T00:00:00"),
                }
            ],
            "NextToken": "n2",
        }
        adapter = make_adapter({"acm": acm})

        result = adapter.execute(
            "aws.acm.list_certificates",
            {"statuses": ["ISSUED"], "max_items": 10},
            CREDS,
        )

        acm.list_certificates.assert_called_once_with(
            CertificateStatuses=["ISSUED"], MaxItems=10
        )
        assert result["certificates"][0]["not_after"] == "2027-01-01T00:00:00"
        assert result["next_token"] == "n2"

    def test_describe_certificate(self):
        acm = MagicMock()
        acm.describe_certificate.return_value = {
            "Certificate": {
                "CertificateArn": CERT_ARN,
                "DomainName": "example.com",
                "Status": "PENDING_VALIDATION",
                "DomainValidationOptions": [
                    {
                        "DomainName": "example.com",
                        "ValidationStatus": "PENDING_VALIDATION",
                        "ResourceRecord": {
                            "Name": "_x.example.com.",
                            "Type": "CNAME",
                            "Value": "_y.acm.",
                        },
                    }
                ],
            }
        }
        adapter = make_adapter({"acm": acm})

        result = adapter.execute(
            "aws.acm.describe_certificate", {"certificate_arn": CERT_ARN}, CREDS
        )

        acm.describe_certificate.assert_called_once_with(CertificateArn=CERT_ARN)
        record = result["certificate"]["domain_validation"][0]["resource_record"]
        assert record["Type"] == "CNAME"

    def test_get_certificate_has_no_private_key(self):
        acm = MagicMock()
        acm.get_certificate.return_value = {
            "Certificate": "-----BEGIN CERTIFICATE-----",
            "CertificateChain": "-----BEGIN CERTIFICATE-----chain",
        }
        adapter = make_adapter({"acm": acm})

        result = adapter.execute(
            "aws.acm.get_certificate", {"certificate_arn": CERT_ARN}, CREDS
        )

        acm.get_certificate.assert_called_once_with(CertificateArn=CERT_ARN)
        assert result["certificate_chain"].endswith("chain")
        assert "private_key" not in result

    def test_request_certificate(self):
        acm = MagicMock()
        acm.request_certificate.return_value = {"CertificateArn": CERT_ARN}
        adapter = make_adapter({"acm": acm})

        result = adapter.execute(
            "aws.acm.request_certificate",
            {
                "domain_name": "example.com",
                "subject_alternative_names": ["www.example.com"],
                "idempotency_token": "deploy42",
                "tags": {"env": "prod"},
            },
            CREDS,
        )

        acm.request_certificate.assert_called_once_with(
            DomainName="example.com",
            IdempotencyToken="deploy42",
            ValidationMethod="DNS",
            SubjectAlternativeNames=["www.example.com"],
            Tags=[{"Key": "env", "Value": "prod"}],
        )
        assert result["certificate_arn"] == CERT_ARN

    def test_request_certificate_rejects_bad_token(self):
        adapter = make_adapter({"acm": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.acm.request_certificate",
                {"domain_name": "example.com", "idempotency_token": "has-dash"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("cap,method,params,expected,status", ACM_STATUS_CASES)
    def test_status_calls(self, cap, method, params, expected, status):
        acm = MagicMock()
        adapter = make_adapter({"acm": acm})

        result = adapter.execute(cap, params, CREDS)

        getattr(acm, method).assert_called_once_with(**expected)
        assert result["status"] == status

    def test_list_tags_for_certificate(self):
        acm = MagicMock()
        acm.list_tags_for_certificate.return_value = {
            "Tags": [{"Key": "env", "Value": "prod"}]
        }
        adapter = make_adapter({"acm": acm})

        result = adapter.execute(
            "aws.acm.list_tags_for_certificate", {"certificate_arn": CERT_ARN}, CREDS
        )

        acm.list_tags_for_certificate.assert_called_once_with(CertificateArn=CERT_ARN)
        assert result["tags"] == {"env": "prod"}


# --- Elastic Load Balancing v2 ---

LB_ARN = "arn:aws:elasticloadbalancing:us-west-2:123:loadbalancer/app/web/abc"
TG_ARN = "arn:aws:elasticloadbalancing:us-west-2:123:targetgroup/web/def"
LISTENER_ARN = "arn:aws:elasticloadbalancing:us-west-2:123:listener/app/web/abc/ghi"
TG = {
    "TargetGroupArn": TG_ARN,
    "TargetGroupName": "web",
    "Protocol": "HTTP",
    "Port": 80,
}


class TestELBv2:
    def test_describe_load_balancers(self):
        elb = MagicMock()
        elb.describe_load_balancers.return_value = {
            "LoadBalancers": [
                {
                    "LoadBalancerArn": LB_ARN,
                    "LoadBalancerName": "web",
                    "DNSName": "web-1.elb.amazonaws.com",
                    "State": {"Code": "active"},
                    "AvailabilityZones": [{"ZoneName": "us-west-2a"}],
                }
            ],
            "NextMarker": "m2",
        }
        adapter = make_adapter({"elbv2": elb})

        result = adapter.execute(
            "aws.elbv2.describe_load_balancers",
            {"names": ["web"], "page_size": 999},
            CREDS,
        )

        elb.describe_load_balancers.assert_called_once_with(Names=["web"], PageSize=400)
        lb = result["load_balancers"][0]
        assert lb["state"] == "active"
        assert lb["availability_zones"] == ["us-west-2a"]
        assert result["next_marker"] == "m2"

    def test_describe_target_groups_and_health(self):
        elb = MagicMock()
        elb.describe_target_groups.return_value = {"TargetGroups": [TG]}
        elb.describe_target_health.return_value = {
            "TargetHealthDescriptions": [
                {
                    "Target": {"Id": "i-1", "Port": 80},
                    "TargetHealth": {"State": "unhealthy", "Reason": "Target.Timeout"},
                }
            ]
        }
        adapter = make_adapter({"elbv2": elb})

        groups = adapter.execute(
            "aws.elbv2.describe_target_groups", {"load_balancer_arn": LB_ARN}, CREDS
        )
        health = adapter.execute(
            "aws.elbv2.describe_target_health", {"target_group_arn": TG_ARN}, CREDS
        )

        elb.describe_target_groups.assert_called_once_with(LoadBalancerArn=LB_ARN)
        elb.describe_target_health.assert_called_once_with(TargetGroupArn=TG_ARN)
        assert groups["target_groups"][0]["name"] == "web"
        assert health["targets"][0] == {
            "id": "i-1",
            "port": 80,
            "state": "unhealthy",
            "reason": "Target.Timeout",
            "description": None,
        }

    def test_describe_listeners_and_rules(self):
        elb = MagicMock()
        elb.describe_listeners.return_value = {
            "Listeners": [
                {
                    "ListenerArn": LISTENER_ARN,
                    "Port": 443,
                    "Protocol": "HTTPS",
                    "Certificates": [{"CertificateArn": "arn:cert"}],
                    "DefaultActions": [{"Type": "forward", "TargetGroupArn": TG_ARN}],
                }
            ]
        }
        elb.describe_rules.return_value = {
            "Rules": [{"RuleArn": "arn:rule", "Priority": "default", "IsDefault": True}]
        }
        adapter = make_adapter({"elbv2": elb})

        listeners = adapter.execute(
            "aws.elbv2.describe_listeners", {"load_balancer_arn": LB_ARN}, CREDS
        )
        rules = adapter.execute(
            "aws.elbv2.describe_rules",
            {"listener_arn": LISTENER_ARN, "marker": "m"},
            CREDS,
        )

        elb.describe_rules.assert_called_once_with(ListenerArn=LISTENER_ARN, Marker="m")
        assert listeners["listeners"][0]["certificates"] == ["arn:cert"]
        assert rules["rules"][0]["is_default"] is True

    def test_describe_tags(self):
        elb = MagicMock()
        elb.describe_tags.return_value = {
            "TagDescriptions": [
                {"ResourceArn": LB_ARN, "Tags": [{"Key": "env", "Value": "prod"}]}
            ]
        }
        adapter = make_adapter({"elbv2": elb})

        result = adapter.execute(
            "aws.elbv2.describe_tags", {"resource_arns": [LB_ARN]}, CREDS
        )

        elb.describe_tags.assert_called_once_with(ResourceArns=[LB_ARN])
        assert result["tags"] == {LB_ARN: {"env": "prod"}}

    def test_register_and_deregister_targets(self):
        elb = MagicMock()
        adapter = make_adapter({"elbv2": elb})
        targets = [{"id": "i-1", "port": 8080}, {"id": "i-2"}]

        added = adapter.execute(
            "aws.elbv2.register_targets",
            {"target_group_arn": TG_ARN, "targets": targets},
            CREDS,
        )
        removed = adapter.execute(
            "aws.elbv2.deregister_targets",
            {"target_group_arn": TG_ARN, "targets": targets},
            CREDS,
        )

        expected = [{"Id": "i-1", "Port": 8080}, {"Id": "i-2"}]
        elb.register_targets.assert_called_once_with(
            TargetGroupArn=TG_ARN, Targets=expected
        )
        elb.deregister_targets.assert_called_once_with(
            TargetGroupArn=TG_ARN, Targets=expected
        )
        assert added == {"status": "registered", "target_count": 2}
        assert removed["status"] == "deregistered"

    def test_register_targets_needs_ids(self):
        adapter = make_adapter({"elbv2": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.elbv2.register_targets",
                {"target_group_arn": TG_ARN, "targets": [{"port": 80}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_target_group(self):
        elb = MagicMock()
        elb.create_target_group.return_value = {"TargetGroups": [TG]}
        adapter = make_adapter({"elbv2": elb})

        result = adapter.execute(
            "aws.elbv2.create_target_group",
            {
                "name": "web",
                "protocol": "HTTP",
                "port": 80,
                "vpc_id": "vpc-1",
                "target_type": "ip",
                "health_check_path": "/health",
                "matcher_http_code": "200-299",
                "tags": {"env": "prod"},
            },
            CREDS,
        )

        elb.create_target_group.assert_called_once_with(
            Name="web",
            Protocol="HTTP",
            Port=80,
            VpcId="vpc-1",
            TargetType="ip",
            HealthCheckPath="/health",
            Matcher={"HttpCode": "200-299"},
            Tags=[{"Key": "env", "Value": "prod"}],
        )
        assert result["target_group"]["target_group_arn"] == TG_ARN

    def test_modify_target_group(self):
        elb = MagicMock()
        elb.modify_target_group.return_value = {"TargetGroups": [TG]}
        adapter = make_adapter({"elbv2": elb})

        adapter.execute(
            "aws.elbv2.modify_target_group",
            {"target_group_arn": TG_ARN, "health_check_interval_seconds": 10},
            CREDS,
        )

        elb.modify_target_group.assert_called_once_with(
            TargetGroupArn=TG_ARN, HealthCheckIntervalSeconds=10
        )

    def test_modify_target_group_needs_a_setting(self):
        adapter = make_adapter({"elbv2": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.elbv2.modify_target_group", {"target_group_arn": TG_ARN}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_modify_listener_default_target(self):
        elb = MagicMock()
        action = {"Type": "forward", "TargetGroupArn": TG_ARN}
        elb.modify_listener.return_value = {"Listeners": [{"DefaultActions": [action]}]}
        adapter = make_adapter({"elbv2": elb})

        result = adapter.execute(
            "aws.elbv2.modify_listener_default_target",
            {"listener_arn": LISTENER_ARN, "target_group_arn": TG_ARN},
            CREDS,
        )

        elb.modify_listener.assert_called_once_with(
            ListenerArn=LISTENER_ARN, DefaultActions=[action]
        )
        assert result["default_actions"] == [action]

    def test_remove_resources(self):
        elb = MagicMock()
        adapter = make_adapter({"elbv2": elb})

        tg = adapter.execute(
            "aws.elbv2.delete_target_group", {"target_group_arn": TG_ARN}, CREDS
        )
        lb = adapter.execute(
            "aws.elbv2.delete_load_balancer", {"load_balancer_arn": LB_ARN}, CREDS
        )

        elb.delete_target_group.assert_called_once_with(TargetGroupArn=TG_ARN)
        elb.delete_load_balancer.assert_called_once_with(LoadBalancerArn=LB_ARN)
        assert tg["status"] == lb["status"] == "deleted"

    def test_tags(self):
        elb = MagicMock()
        adapter = make_adapter({"elbv2": elb})

        adapter.execute(
            "aws.elbv2.add_tags",
            {"resource_arns": [LB_ARN], "tags": {"env": "prod"}},
            CREDS,
        )
        adapter.execute(
            "aws.elbv2.remove_tags",
            {"resource_arns": [LB_ARN], "tag_keys": ["env"]},
            CREDS,
        )

        elb.add_tags.assert_called_once_with(
            ResourceArns=[LB_ARN], Tags=[{"Key": "env", "Value": "prod"}]
        )
        elb.remove_tags.assert_called_once_with(ResourceArns=[LB_ARN], TagKeys=["env"])

    def test_missing_target_group_maps_to_not_found(self):
        elb = MagicMock()
        elb.describe_target_health.side_effect = make_client_error(
            "TargetGroupNotFound"
        )
        adapter = make_adapter({"elbv2": elb})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.elbv2.describe_target_health", {"target_group_arn": TG_ARN}, CREDS
            )
        assert exc.value.code == NOT_FOUND


# --- EC2 Auto Scaling ---

ASG = "web-asg"
ASG_ACTIVITY = {
    "ActivityId": "act-1",
    "StatusCode": "InProgress",
    "Cause": "user request",
}


class TestAutoScaling:
    def test_describe_auto_scaling_groups(self):
        asg = MagicMock()
        asg.describe_auto_scaling_groups.return_value = {
            "AutoScalingGroups": [
                {
                    "AutoScalingGroupName": ASG,
                    "MinSize": 1,
                    "MaxSize": 4,
                    "DesiredCapacity": 2,
                    "Instances": [{"InstanceId": "i-1", "LifecycleState": "InService"}],
                    "SuspendedProcesses": [{"ProcessName": "AZRebalance"}],
                    "Tags": [{"Key": "env", "Value": "prod"}],
                }
            ],
            "NextToken": "n2",
        }
        adapter = make_adapter({"autoscaling": asg})

        result = adapter.execute(
            "aws.autoscaling.describe_auto_scaling_groups",
            {"names": [ASG], "max_records": 500},
            CREDS,
        )

        asg.describe_auto_scaling_groups.assert_called_once_with(
            AutoScalingGroupNames=[ASG], MaxRecords=100
        )
        group = result["auto_scaling_groups"][0]
        assert group["desired_capacity"] == 2
        assert group["instances"][0]["lifecycle_state"] == "InService"
        assert group["suspended_processes"] == ["AZRebalance"]
        assert group["tags"] == {"env": "prod"}

    def test_describe_auto_scaling_instances(self):
        asg = MagicMock()
        asg.describe_auto_scaling_instances.return_value = {
            "AutoScalingInstances": [
                {
                    "InstanceId": "i-1",
                    "AutoScalingGroupName": ASG,
                    "HealthStatus": "HEALTHY",
                }
            ]
        }
        adapter = make_adapter({"autoscaling": asg})

        result = adapter.execute(
            "aws.autoscaling.describe_auto_scaling_instances",
            {"instance_ids": ["i-1"], "max_records": 99},
            CREDS,
        )

        asg.describe_auto_scaling_instances.assert_called_once_with(
            InstanceIds=["i-1"], MaxRecords=50
        )
        assert result["instances"][0]["health_status"] == "HEALTHY"

    def test_update_auto_scaling_group(self):
        asg = MagicMock()
        adapter = make_adapter({"autoscaling": asg})

        result = adapter.execute(
            "aws.autoscaling.update_auto_scaling_group",
            {
                "auto_scaling_group_name": ASG,
                "min_size": 0,
                "max_size": 6,
                "launch_template_id": "lt-1",
            },
            CREDS,
        )

        asg.update_auto_scaling_group.assert_called_once_with(
            AutoScalingGroupName=ASG,
            MinSize=0,
            MaxSize=6,
            LaunchTemplate={"LaunchTemplateId": "lt-1", "Version": "$Latest"},
        )
        assert result["status"] == "updated"

    def test_update_auto_scaling_group_needs_a_change(self):
        adapter = make_adapter({"autoscaling": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.autoscaling.update_auto_scaling_group",
                {"auto_scaling_group_name": ASG},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_desired_capacity_allows_zero(self):
        asg = MagicMock()
        adapter = make_adapter({"autoscaling": asg})

        result = adapter.execute(
            "aws.autoscaling.set_desired_capacity",
            {
                "auto_scaling_group_name": ASG,
                "desired_capacity": 0,
                "honor_cooldown": True,
            },
            CREDS,
        )

        asg.set_desired_capacity.assert_called_once_with(
            AutoScalingGroupName=ASG, DesiredCapacity=0, HonorCooldown=True
        )
        assert result["desired_capacity"] == 0

    def test_terminate_instance(self):
        asg = MagicMock()
        asg.terminate_instance_in_auto_scaling_group.return_value = {
            "Activity": ASG_ACTIVITY
        }
        adapter = make_adapter({"autoscaling": asg})

        result = adapter.execute(
            "aws.autoscaling.terminate_instance_in_auto_scaling_group",
            {"instance_id": "i-1", "should_decrement_desired_capacity": False},
            CREDS,
        )

        asg.terminate_instance_in_auto_scaling_group.assert_called_once_with(
            InstanceId="i-1", ShouldDecrementDesiredCapacity=False
        )
        assert result["activity"]["activity_id"] == "act-1"

    def test_instance_protection_and_standby(self):
        asg = MagicMock()
        asg.enter_standby.return_value = {"Activities": [ASG_ACTIVITY]}
        asg.exit_standby.return_value = {"Activities": [ASG_ACTIVITY]}
        adapter = make_adapter({"autoscaling": asg})
        base = {"auto_scaling_group_name": ASG, "instance_ids": ["i-1"]}

        adapter.execute(
            "aws.autoscaling.set_instance_protection",
            {**base, "protected_from_scale_in": True},
            CREDS,
        )
        entered = adapter.execute(
            "aws.autoscaling.enter_standby",
            {**base, "should_decrement_desired_capacity": True},
            CREDS,
        )
        exited = adapter.execute("aws.autoscaling.exit_standby", base, CREDS)

        asg.set_instance_protection.assert_called_once_with(
            AutoScalingGroupName=ASG, InstanceIds=["i-1"], ProtectedFromScaleIn=True
        )
        asg.enter_standby.assert_called_once_with(
            AutoScalingGroupName=ASG,
            InstanceIds=["i-1"],
            ShouldDecrementDesiredCapacity=True,
        )
        asg.exit_standby.assert_called_once_with(
            AutoScalingGroupName=ASG, InstanceIds=["i-1"]
        )
        assert entered["activities"][0]["status_code"] == "InProgress"
        assert exited["activities"][0]["cause"] == "user request"

    def test_describe_scaling_activities(self):
        asg = MagicMock()
        asg.describe_scaling_activities.return_value = {"Activities": [ASG_ACTIVITY]}
        adapter = make_adapter({"autoscaling": asg})

        result = adapter.execute(
            "aws.autoscaling.describe_scaling_activities",
            {"auto_scaling_group_name": ASG},
            CREDS,
        )

        asg.describe_scaling_activities.assert_called_once_with(
            AutoScalingGroupName=ASG
        )
        assert result["activities"][0]["activity_id"] == "act-1"

    def test_instance_refresh_lifecycle(self):
        asg = MagicMock()
        asg.start_instance_refresh.return_value = {"InstanceRefreshId": "r-1"}
        asg.describe_instance_refreshes.return_value = {
            "InstanceRefreshes": [
                {
                    "InstanceRefreshId": "r-1",
                    "Status": "InProgress",
                    "PercentageComplete": 40,
                }
            ]
        }
        asg.cancel_instance_refresh.return_value = {"InstanceRefreshId": "r-1"}
        adapter = make_adapter({"autoscaling": asg})

        started = adapter.execute(
            "aws.autoscaling.start_instance_refresh",
            {
                "auto_scaling_group_name": ASG,
                "min_healthy_percentage": 90,
                "instance_warmup": 60,
            },
            CREDS,
        )
        listed = adapter.execute(
            "aws.autoscaling.describe_instance_refreshes",
            {"auto_scaling_group_name": ASG},
            CREDS,
        )
        cancelled = adapter.execute(
            "aws.autoscaling.cancel_instance_refresh",
            {"auto_scaling_group_name": ASG},
            CREDS,
        )

        asg.start_instance_refresh.assert_called_once_with(
            AutoScalingGroupName=ASG,
            Preferences={"MinHealthyPercentage": 90, "InstanceWarmup": 60},
        )
        assert started["instance_refresh_id"] == "r-1"
        assert listed["instance_refreshes"][0]["percentage_complete"] == 40
        assert cancelled["status"] == "cancelling"

    def test_suspend_and_resume_processes(self):
        asg = MagicMock()
        adapter = make_adapter({"autoscaling": asg})

        suspended = adapter.execute(
            "aws.autoscaling.suspend_processes",
            {"auto_scaling_group_name": ASG, "scaling_processes": ["Launch"]},
            CREDS,
        )
        resumed = adapter.execute(
            "aws.autoscaling.resume_processes", {"auto_scaling_group_name": ASG}, CREDS
        )

        asg.suspend_processes.assert_called_once_with(
            AutoScalingGroupName=ASG, ScalingProcesses=["Launch"]
        )
        asg.resume_processes.assert_called_once_with(AutoScalingGroupName=ASG)
        assert suspended["scaling_processes"] == ["Launch"]
        assert resumed["scaling_processes"] == "all"

    def test_policies(self):
        asg = MagicMock()
        asg.describe_policies.return_value = {
            "ScalingPolicies": [
                {
                    "PolicyName": "cpu",
                    "PolicyType": "TargetTrackingScaling",
                    "Alarms": [{"AlarmName": "hi"}],
                }
            ]
        }
        adapter = make_adapter({"autoscaling": asg})

        listed = adapter.execute(
            "aws.autoscaling.describe_policies", {"auto_scaling_group_name": ASG}, CREDS
        )
        executed = adapter.execute(
            "aws.autoscaling.execute_policy",
            {"auto_scaling_group_name": ASG, "policy_name": "cpu"},
            CREDS,
        )

        asg.execute_policy.assert_called_once_with(
            AutoScalingGroupName=ASG, PolicyName="cpu"
        )
        assert listed["policies"][0]["alarms"] == ["hi"]
        assert executed["status"] == "executed"

    def test_scheduled_actions(self):
        asg = MagicMock()
        asg.describe_scheduled_actions.return_value = {
            "ScheduledUpdateGroupActions": [
                {
                    "ScheduledActionName": "night",
                    "Recurrence": "0 22 * * *",
                    "DesiredCapacity": 1,
                }
            ]
        }
        adapter = make_adapter({"autoscaling": asg})

        listed = adapter.execute(
            "aws.autoscaling.describe_scheduled_actions",
            {"auto_scaling_group_name": ASG},
            CREDS,
        )
        put = adapter.execute(
            "aws.autoscaling.put_scheduled_update_group_action",
            {
                "auto_scaling_group_name": ASG,
                "scheduled_action_name": "night",
                "recurrence": "0 22 * * *",
                "time_zone": "Europe/Copenhagen",
                "desired_capacity": 0,
            },
            CREDS,
        )
        removed = adapter.execute(
            "aws.autoscaling.delete_scheduled_action",
            {"auto_scaling_group_name": ASG, "scheduled_action_name": "night"},
            CREDS,
        )

        asg.put_scheduled_update_group_action.assert_called_once_with(
            AutoScalingGroupName=ASG,
            ScheduledActionName="night",
            Recurrence="0 22 * * *",
            TimeZone="Europe/Copenhagen",
            DesiredCapacity=0,
        )
        asg.delete_scheduled_action.assert_called_once_with(
            AutoScalingGroupName=ASG, ScheduledActionName="night"
        )
        assert listed["scheduled_actions"][0]["desired_capacity"] == 1
        assert put["status"] == "scheduled"
        assert removed["status"] == "deleted"

    def test_scheduled_action_needs_capacity(self):
        adapter = make_adapter({"autoscaling": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.autoscaling.put_scheduled_update_group_action",
                {
                    "auto_scaling_group_name": ASG,
                    "scheduled_action_name": "x",
                    "recurrence": "* * * * *",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Step Functions ---

SM_ARN = "arn:aws:states:us-west-2:123:stateMachine:orders"
EXEC_ARN = "arn:aws:states:us-west-2:123:execution:orders:run-1"
SFN_DEF = {"StartAt": "A", "States": {"A": {"Type": "Pass", "End": True}}}


class TestStepFunctions:
    def test_list_state_machines(self):
        sfn = MagicMock()
        sfn.list_state_machines.return_value = {
            "stateMachines": [
                {"stateMachineArn": SM_ARN, "name": "orders", "type": "STANDARD"}
            ],
            "nextToken": "n2",
        }
        adapter = make_adapter({"stepfunctions": sfn})

        result = adapter.execute(
            "aws.stepfunctions.list_state_machines", {"max_results": 5000}, CREDS
        )

        sfn.list_state_machines.assert_called_once_with(maxResults=1000)
        assert result["state_machines"][0]["name"] == "orders"
        assert result["next_token"] == "n2"

    def test_describe_state_machine_parses_definition(self):
        sfn = MagicMock()
        sfn.describe_state_machine.return_value = {
            "stateMachineArn": SM_ARN,
            "name": "orders",
            "definition": json.dumps(SFN_DEF),
            "roleArn": "arn:role",
        }
        adapter = make_adapter({"stepfunctions": sfn})

        result = adapter.execute(
            "aws.stepfunctions.describe_state_machine",
            {"state_machine_arn": SM_ARN},
            CREDS,
        )

        sfn.describe_state_machine.assert_called_once_with(stateMachineArn=SM_ARN)
        assert result["state_machine"]["definition"] == SFN_DEF

    def test_create_state_machine(self):
        sfn = MagicMock()
        sfn.create_state_machine.return_value = {"stateMachineArn": SM_ARN}
        adapter = make_adapter({"stepfunctions": sfn})

        result = adapter.execute(
            "aws.stepfunctions.create_state_machine",
            {
                "name": "orders",
                "definition": SFN_DEF,
                "role_arn": "arn:aws:iam::123:role/sfn",
                "type": "EXPRESS",
                "tags": {"env": "prod"},
            },
            CREDS,
        )

        sfn.create_state_machine.assert_called_once_with(
            name="orders",
            definition=json.dumps(SFN_DEF),
            roleArn="arn:aws:iam::123:role/sfn",
            type="EXPRESS",
            tags=[{"key": "env", "value": "prod"}],
        )
        assert result["state_machine_arn"] == SM_ARN

    def test_update_state_machine(self):
        sfn = MagicMock()
        sfn.update_state_machine.return_value = {"revisionId": "r2"}
        adapter = make_adapter({"stepfunctions": sfn})

        result = adapter.execute(
            "aws.stepfunctions.update_state_machine",
            {"state_machine_arn": SM_ARN, "definition": json.dumps(SFN_DEF)},
            CREDS,
        )

        sfn.update_state_machine.assert_called_once_with(
            stateMachineArn=SM_ARN, definition=json.dumps(SFN_DEF)
        )
        assert result["revision_id"] == "r2"

    def test_update_state_machine_needs_a_change(self):
        adapter = make_adapter({"stepfunctions": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.stepfunctions.update_state_machine",
                {"state_machine_arn": SM_ARN},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_state_machine(self):
        sfn = MagicMock()
        adapter = make_adapter({"stepfunctions": sfn})

        result = adapter.execute(
            "aws.stepfunctions.delete_state_machine",
            {"state_machine_arn": SM_ARN},
            CREDS,
        )

        sfn.delete_state_machine.assert_called_once_with(stateMachineArn=SM_ARN)
        assert result["status"] == "deleting"

    def test_start_and_stop_execution(self):
        sfn = MagicMock()
        sfn.start_execution.return_value = {"executionArn": EXEC_ARN}
        sfn.stop_execution.return_value = {"stopDate": _dt("2026-10-28T12:00:00")}
        adapter = make_adapter({"stepfunctions": sfn})

        started = adapter.execute(
            "aws.stepfunctions.start_execution",
            {"state_machine_arn": SM_ARN, "name": "run-1", "input": {"order": 7}},
            CREDS,
        )
        stopped = adapter.execute(
            "aws.stepfunctions.stop_execution",
            {"execution_arn": EXEC_ARN, "error": "Manual", "cause": "bad data"},
            CREDS,
        )

        sfn.start_execution.assert_called_once_with(
            stateMachineArn=SM_ARN, name="run-1", input='{"order": 7}'
        )
        sfn.stop_execution.assert_called_once_with(
            executionArn=EXEC_ARN, error="Manual", cause="bad data"
        )
        assert started["execution_arn"] == EXEC_ARN
        assert stopped["stop_date"] == "2026-10-28T12:00:00"

    def test_start_execution_requires_name(self):
        adapter = make_adapter({"stepfunctions": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.stepfunctions.start_execution",
                {"state_machine_arn": SM_ARN},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_and_describe_execution(self):
        sfn = MagicMock()
        sfn.list_executions.return_value = {
            "executions": [
                {"executionArn": EXEC_ARN, "name": "run-1", "status": "FAILED"}
            ]
        }
        sfn.describe_execution.return_value = {
            "executionArn": EXEC_ARN,
            "status": "FAILED",
            "input": '{"order": 7}',
            "error": "States.TaskFailed",
        }
        adapter = make_adapter({"stepfunctions": sfn})

        listed = adapter.execute(
            "aws.stepfunctions.list_executions",
            {"state_machine_arn": SM_ARN, "status_filter": "FAILED"},
            CREDS,
        )
        described = adapter.execute(
            "aws.stepfunctions.describe_execution", {"execution_arn": EXEC_ARN}, CREDS
        )

        sfn.list_executions.assert_called_once_with(
            stateMachineArn=SM_ARN, statusFilter="FAILED"
        )
        assert listed["executions"][0]["status"] == "FAILED"
        assert described["execution"]["input"] == {"order": 7}
        assert described["execution"]["error"] == "States.TaskFailed"

    def test_get_execution_history(self):
        sfn = MagicMock()
        sfn.get_execution_history.return_value = {
            "events": [
                {
                    "id": 2,
                    "previousEventId": 1,
                    "type": "TaskFailed",
                    "timestamp": _dt("2026-10-28T12:00:00"),
                    "taskFailedEventDetails": {"error": "Boom"},
                }
            ]
        }
        adapter = make_adapter({"stepfunctions": sfn})

        result = adapter.execute(
            "aws.stepfunctions.get_execution_history",
            {
                "execution_arn": EXEC_ARN,
                "reverse_order": True,
                "include_execution_data": False,
            },
            CREDS,
        )

        sfn.get_execution_history.assert_called_once_with(
            executionArn=EXEC_ARN, reverseOrder=True, includeExecutionData=False
        )
        assert result["events"][0]["details"] == {"error": "Boom"}

    def test_list_activities(self):
        sfn = MagicMock()
        sfn.list_activities.return_value = {
            "activities": [{"activityArn": "arn:act", "name": "approve"}]
        }
        adapter = make_adapter({"stepfunctions": sfn})

        result = adapter.execute("aws.stepfunctions.list_activities", {}, CREDS)

        sfn.list_activities.assert_called_once_with()
        assert result["activities"][0]["name"] == "approve"

    def test_task_callbacks(self):
        sfn = MagicMock()
        adapter = make_adapter({"stepfunctions": sfn})

        adapter.execute(
            "aws.stepfunctions.send_task_success",
            {"task_token": "tok", "output": {"approved": True}},
            CREDS,
        )
        adapter.execute(
            "aws.stepfunctions.send_task_failure",
            {"task_token": "tok", "error": "Rejected"},
            CREDS,
        )
        result = adapter.execute(
            "aws.stepfunctions.send_task_heartbeat", {"task_token": "tok"}, CREDS
        )

        sfn.send_task_success.assert_called_once_with(
            taskToken="tok", output='{"approved": true}'
        )
        sfn.send_task_failure.assert_called_once_with(taskToken="tok", error="Rejected")
        sfn.send_task_heartbeat.assert_called_once_with(taskToken="tok")
        assert result["status"] == "sent"

    def test_tags(self):
        sfn = MagicMock()
        sfn.list_tags_for_resource.return_value = {
            "tags": [{"key": "env", "value": "prod"}]
        }
        adapter = make_adapter({"stepfunctions": sfn})

        listed = adapter.execute(
            "aws.stepfunctions.list_tags_for_resource", {"resource_arn": SM_ARN}, CREDS
        )
        adapter.execute(
            "aws.stepfunctions.tag_resource",
            {"resource_arn": SM_ARN, "tags": {"team": "x"}},
            CREDS,
        )
        adapter.execute(
            "aws.stepfunctions.untag_resource",
            {"resource_arn": SM_ARN, "tag_keys": ["team"]},
            CREDS,
        )

        assert listed["tags"] == {"env": "prod"}
        sfn.tag_resource.assert_called_once_with(
            resourceArn=SM_ARN, tags=[{"key": "team", "value": "x"}]
        )
        sfn.untag_resource.assert_called_once_with(resourceArn=SM_ARN, tagKeys=["team"])

    def test_missing_execution_maps_to_not_found(self):
        sfn = MagicMock()
        sfn.describe_execution.side_effect = make_client_error("ExecutionDoesNotExist")
        adapter = make_adapter({"stepfunctions": sfn})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.stepfunctions.describe_execution",
                {"execution_arn": EXEC_ARN},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND


# --- EventBridge ---

RULE_ARN = "arn:aws:events:us-west-2:123:rule/nightly"
EVENTS_PATTERN = {"source": ["aws.ec2"]}

EVENTS_RULE_CASES = [
    (
        "aws.events.delete_rule",
        "delete_rule",
        {"name": "nightly", "force": True},
        {"Name": "nightly", "Force": True},
        "deleted",
    ),
    (
        "aws.events.enable_rule",
        "enable_rule",
        {"name": "nightly", "event_bus_name": "orders"},
        {"Name": "nightly", "EventBusName": "orders"},
        "enabled",
    ),
    (
        "aws.events.disable_rule",
        "disable_rule",
        {"name": "nightly"},
        {"Name": "nightly"},
        "disabled",
    ),
]


class TestEventBridge:
    def test_event_buses(self):
        ev = MagicMock()
        ev.list_event_buses.return_value = {
            "EventBuses": [{"Name": "default", "Arn": "arn:bus"}],
            "NextToken": "n2",
        }
        ev.describe_event_bus.return_value = {
            "Name": "orders",
            "Policy": '{"Statement": []}',
        }
        adapter = make_adapter({"events": ev})

        listed = adapter.execute(
            "aws.events.list_event_buses", {"name_prefix": "d", "limit": 500}, CREDS
        )
        described = adapter.execute(
            "aws.events.describe_event_bus", {"name": "orders"}, CREDS
        )

        ev.list_event_buses.assert_called_once_with(NamePrefix="d", Limit=100)
        ev.describe_event_bus.assert_called_once_with(Name="orders")
        assert listed["event_buses"][0]["name"] == "default"
        assert listed["next_token"] == "n2"
        assert described["event_bus"]["policy"] == {"Statement": []}

    def test_create_and_remove_event_bus(self):
        ev = MagicMock()
        ev.create_event_bus.return_value = {"EventBusArn": "arn:bus/orders"}
        adapter = make_adapter({"events": ev})

        created = adapter.execute(
            "aws.events.create_event_bus",
            {"name": "orders", "tags": {"env": "prod"}},
            CREDS,
        )
        removed = adapter.execute(
            "aws.events.delete_event_bus", {"name": "orders"}, CREDS
        )

        ev.create_event_bus.assert_called_once_with(
            Name="orders", Tags=[{"Key": "env", "Value": "prod"}]
        )
        ev.delete_event_bus.assert_called_once_with(Name="orders")
        assert created["event_bus_arn"] == "arn:bus/orders"
        assert removed["status"] == "deleted"

    def test_default_bus_cannot_be_removed(self):
        adapter = make_adapter({"events": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.events.delete_event_bus", {"name": "default"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_and_describe_rules(self):
        ev = MagicMock()
        rule = {
            "Name": "nightly",
            "Arn": RULE_ARN,
            "State": "ENABLED",
            "EventPattern": json.dumps(EVENTS_PATTERN),
        }
        ev.list_rules.return_value = {"Rules": [rule]}
        ev.describe_rule.return_value = {**rule, "CreatedBy": "123"}
        adapter = make_adapter({"events": ev})

        listed = adapter.execute(
            "aws.events.list_rules",
            {"event_bus_name": "orders", "name_prefix": "n"},
            CREDS,
        )
        described = adapter.execute(
            "aws.events.describe_rule", {"name": "nightly"}, CREDS
        )

        ev.list_rules.assert_called_once_with(EventBusName="orders", NamePrefix="n")
        ev.describe_rule.assert_called_once_with(Name="nightly")
        assert listed["rules"][0]["event_pattern"] == EVENTS_PATTERN
        assert described["rule"]["created_by"] == "123"

    def test_put_rule(self):
        ev = MagicMock()
        ev.put_rule.return_value = {"RuleArn": RULE_ARN}
        adapter = make_adapter({"events": ev})

        result = adapter.execute(
            "aws.events.put_rule",
            {"name": "nightly", "event_pattern": EVENTS_PATTERN, "state": "ENABLED"},
            CREDS,
        )

        ev.put_rule.assert_called_once_with(
            Name="nightly", EventPattern=json.dumps(EVENTS_PATTERN), State="ENABLED"
        )
        assert result["rule_arn"] == RULE_ARN

    def test_put_rule_needs_pattern_or_schedule(self):
        adapter = make_adapter({"events": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.events.put_rule", {"name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("cap,method,params,expected,status", EVENTS_RULE_CASES)
    def test_rule_state_calls(self, cap, method, params, expected, status):
        ev = MagicMock()
        adapter = make_adapter({"events": ev})

        result = adapter.execute(cap, params, CREDS)

        getattr(ev, method).assert_called_once_with(**expected)
        assert result["status"] == status

    def test_targets(self):
        ev = MagicMock()
        ev.list_targets_by_rule.return_value = {
            "Targets": [
                {
                    "Id": "t1",
                    "Arn": "arn:lambda",
                    "DeadLetterConfig": {"Arn": "arn:dlq"},
                }
            ]
        }
        ev.put_targets.return_value = {"FailedEntryCount": 0, "FailedEntries": []}
        ev.remove_targets.return_value = {"FailedEntryCount": 0, "FailedEntries": []}
        adapter = make_adapter({"events": ev})

        listed = adapter.execute(
            "aws.events.list_targets_by_rule", {"rule": "nightly"}, CREDS
        )
        put = adapter.execute(
            "aws.events.put_targets",
            {
                "rule": "nightly",
                "targets": [{"id": "t1", "arn": "arn:lambda", "input": {"a": 1}}],
            },
            CREDS,
        )
        removed = adapter.execute(
            "aws.events.remove_targets", {"rule": "nightly", "ids": ["t1"]}, CREDS
        )

        ev.list_targets_by_rule.assert_called_once_with(Rule="nightly")
        ev.put_targets.assert_called_once_with(
            Rule="nightly",
            Targets=[{"Id": "t1", "Arn": "arn:lambda", "Input": '{"a": 1}'}],
        )
        ev.remove_targets.assert_called_once_with(Rule="nightly", Ids=["t1"])
        assert listed["targets"][0]["dead_letter_arn"] == "arn:dlq"
        assert put["failed_entry_count"] == 0
        assert removed["failed_entries"] == []

    def test_put_targets_needs_id_and_arn(self):
        adapter = make_adapter({"events": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.events.put_targets",
                {"rule": "r", "targets": [{"id": "t1"}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_put_events(self):
        ev = MagicMock()
        ev.put_events.return_value = {
            "FailedEntryCount": 1,
            "Entries": [
                {"EventId": "e1"},
                {"ErrorCode": "Throttled", "ErrorMessage": "slow"},
            ],
        }
        adapter = make_adapter({"events": ev})

        result = adapter.execute(
            "aws.events.put_events",
            {
                "entries": [
                    {
                        "source": "app.orders",
                        "detail_type": "OrderPlaced",
                        "detail": {"id": 7},
                    },
                    {
                        "source": "app.orders",
                        "detail_type": "OrderPlaced",
                        "detail": '{"id": 8}',
                        "event_bus_name": "orders",
                    },
                ]
            },
            CREDS,
        )

        ev.put_events.assert_called_once_with(
            Entries=[
                {
                    "Source": "app.orders",
                    "DetailType": "OrderPlaced",
                    "Detail": '{"id": 7}',
                },
                {
                    "Source": "app.orders",
                    "DetailType": "OrderPlaced",
                    "Detail": '{"id": 8}',
                    "EventBusName": "orders",
                },
            ]
        )
        assert result["failed_entry_count"] == 1
        assert result["entries"][1]["error_code"] == "Throttled"

    def test_put_events_validates_entries(self):
        adapter = make_adapter({"events": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.events.put_events", {"entries": [{"source": "x"}]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- EKS ---

EKS_ARN = "arn:aws:eks:us-west-2:123:cluster/prod"
EKS_UPDATE = {
    "id": "u-1",
    "status": "InProgress",
    "type": "ConfigUpdate",
    "params": [{"type": "DesiredSize", "value": "3"}],
}

EKS_LIST_CASES = [
    (
        "aws.eks.list_clusters",
        "list_clusters",
        {"max_results": 500},
        {"maxResults": 100},
        {"clusters": ["prod"]},
        "clusters",
    ),
    (
        "aws.eks.list_nodegroups",
        "list_nodegroups",
        {"cluster_name": "prod"},
        {"clusterName": "prod"},
        {"nodegroups": ["ng-1"]},
        "nodegroups",
    ),
    (
        "aws.eks.list_addons",
        "list_addons",
        {"cluster_name": "prod", "next_token": "t"},
        {"clusterName": "prod", "nextToken": "t"},
        {"addons": ["vpc-cni"]},
        "addons",
    ),
    (
        "aws.eks.list_fargate_profiles",
        "list_fargate_profiles",
        {"cluster_name": "prod"},
        {"clusterName": "prod"},
        {"fargateProfileNames": ["fp"]},
        "fargate_profiles",
    ),
    (
        "aws.eks.list_access_entries",
        "list_access_entries",
        {"cluster_name": "prod"},
        {"clusterName": "prod"},
        {"accessEntries": ["arn:aws:iam::123:role/admin"]},
        "principal_arns",
    ),
    (
        "aws.eks.list_updates",
        "list_updates",
        {"name": "prod", "nodegroup_name": "ng-1"},
        {"name": "prod", "nodegroupName": "ng-1"},
        {"updateIds": ["u-1"]},
        "update_ids",
    ),
]


class TestEKS:
    @pytest.mark.parametrize("cap,method,params,expected,response,key", EKS_LIST_CASES)
    def test_lists(self, cap, method, params, expected, response, key):
        eks = MagicMock()
        getattr(eks, method).return_value = {**response, "nextToken": "n2"}
        adapter = make_adapter({"eks": eks})

        result = adapter.execute(cap, params, CREDS)

        getattr(eks, method).assert_called_once_with(**expected)
        assert result[key] == next(iter(response.values()))
        assert result["next_token"] == "n2"

    def test_describe_cluster(self):
        eks = MagicMock()
        eks.describe_cluster.return_value = {
            "cluster": {
                "name": "prod",
                "version": "1.31",
                "status": "ACTIVE",
                "endpoint": "https://abc.eks.amazonaws.com",
                "resourcesVpcConfig": {
                    "subnetIds": ["subnet-1"],
                    "endpointPublicAccess": False,
                },
                "identity": {"oidc": {"issuer": "https://oidc.eks/abc"}},
            }
        }
        adapter = make_adapter({"eks": eks})

        result = adapter.execute("aws.eks.describe_cluster", {"name": "prod"}, CREDS)

        eks.describe_cluster.assert_called_once_with(name="prod")
        cluster = result["cluster"]
        assert cluster["version"] == "1.31"
        assert cluster["subnet_ids"] == ["subnet-1"]
        assert cluster["oidc_issuer"] == "https://oidc.eks/abc"

    def test_describe_nodegroup(self):
        eks = MagicMock()
        eks.describe_nodegroup.return_value = {
            "nodegroup": {
                "nodegroupName": "ng-1",
                "status": "ACTIVE",
                "scalingConfig": {"minSize": 1, "maxSize": 5, "desiredSize": 2},
                "instanceTypes": ["m7g.large"],
            }
        }
        adapter = make_adapter({"eks": eks})

        result = adapter.execute(
            "aws.eks.describe_nodegroup",
            {"cluster_name": "prod", "nodegroup_name": "ng-1"},
            CREDS,
        )

        eks.describe_nodegroup.assert_called_once_with(
            clusterName="prod", nodegroupName="ng-1"
        )
        assert result["nodegroup"]["scaling_config"]["desiredSize"] == 2

    def test_update_nodegroup_config(self):
        eks = MagicMock()
        eks.update_nodegroup_config.return_value = {"update": EKS_UPDATE}
        adapter = make_adapter({"eks": eks})

        result = adapter.execute(
            "aws.eks.update_nodegroup_config",
            {
                "cluster_name": "prod",
                "nodegroup_name": "ng-1",
                "desired_size": 3,
                "add_labels": {"tier": "web"},
                "client_request_token": "tok",
            },
            CREDS,
        )

        eks.update_nodegroup_config.assert_called_once_with(
            clusterName="prod",
            nodegroupName="ng-1",
            clientRequestToken="tok",
            scalingConfig={"desiredSize": 3},
            labels={"addOrUpdateLabels": {"tier": "web"}},
        )
        assert result["update"]["params"] == {"DesiredSize": "3"}

    def test_update_nodegroup_config_needs_a_change(self):
        adapter = make_adapter({"eks": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.eks.update_nodegroup_config",
                {
                    "cluster_name": "prod",
                    "nodegroup_name": "ng-1",
                    "client_request_token": "t",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_version_upgrades(self):
        eks = MagicMock()
        eks.update_nodegroup_version.return_value = {"update": EKS_UPDATE}
        eks.update_cluster_version.return_value = {
            "update": {**EKS_UPDATE, "type": "VersionUpdate"}
        }
        adapter = make_adapter({"eks": eks})

        adapter.execute(
            "aws.eks.update_nodegroup_version",
            {
                "cluster_name": "prod",
                "nodegroup_name": "ng-1",
                "force": True,
                "client_request_token": "a",
            },
            CREDS,
        )
        cluster = adapter.execute(
            "aws.eks.update_cluster_version",
            {"name": "prod", "version": "1.32", "client_request_token": "b"},
            CREDS,
        )

        eks.update_nodegroup_version.assert_called_once_with(
            clusterName="prod", nodegroupName="ng-1", clientRequestToken="a", force=True
        )
        eks.update_cluster_version.assert_called_once_with(
            name="prod", version="1.32", clientRequestToken="b"
        )
        assert cluster["update"]["type"] == "VersionUpdate"

    def test_cluster_upgrade_requires_token(self):
        adapter = make_adapter({"eks": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.eks.update_cluster_version",
                {"name": "prod", "version": "1.32"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_nodegroup(self):
        eks = MagicMock()
        eks.delete_nodegroup.return_value = {
            "nodegroup": {"nodegroupName": "ng-1", "status": "DELETING"}
        }
        adapter = make_adapter({"eks": eks})

        result = adapter.execute(
            "aws.eks.delete_nodegroup",
            {"cluster_name": "prod", "nodegroup_name": "ng-1"},
            CREDS,
        )

        eks.delete_nodegroup.assert_called_once_with(
            clusterName="prod", nodegroupName="ng-1"
        )
        assert result["status"] == "DELETING"

    def test_describe_update(self):
        eks = MagicMock()
        eks.describe_update.return_value = {
            "update": {**EKS_UPDATE, "status": "Failed", "errors": [{"errorCode": "X"}]}
        }
        adapter = make_adapter({"eks": eks})

        result = adapter.execute(
            "aws.eks.describe_update",
            {"name": "prod", "update_id": "u-1", "addon_name": "vpc-cni"},
            CREDS,
        )

        eks.describe_update.assert_called_once_with(
            name="prod", updateId="u-1", addonName="vpc-cni"
        )
        assert result["update"]["errors"] == [{"errorCode": "X"}]

    def test_describe_addon_and_fargate_profile(self):
        eks = MagicMock()
        eks.describe_addon.return_value = {
            "addon": {
                "addonName": "vpc-cni",
                "addonVersion": "v1.18",
                "status": "ACTIVE",
            }
        }
        eks.describe_fargate_profile.return_value = {
            "fargateProfile": {
                "fargateProfileName": "fp",
                "selectors": [{"namespace": "jobs"}],
            }
        }
        adapter = make_adapter({"eks": eks})

        addon = adapter.execute(
            "aws.eks.describe_addon",
            {"cluster_name": "prod", "addon_name": "vpc-cni"},
            CREDS,
        )
        profile = adapter.execute(
            "aws.eks.describe_fargate_profile",
            {"cluster_name": "prod", "fargate_profile_name": "fp"},
            CREDS,
        )

        eks.describe_addon.assert_called_once_with(
            clusterName="prod", addonName="vpc-cni"
        )
        eks.describe_fargate_profile.assert_called_once_with(
            clusterName="prod", fargateProfileName="fp"
        )
        assert addon["addon"]["addon_version"] == "v1.18"
        assert profile["fargate_profile"]["selectors"] == [{"namespace": "jobs"}]

    def test_tags(self):
        eks = MagicMock()
        eks.list_tags_for_resource.return_value = {"tags": {"env": "prod"}}
        adapter = make_adapter({"eks": eks})

        listed = adapter.execute(
            "aws.eks.list_tags_for_resource", {"resource_arn": EKS_ARN}, CREDS
        )
        adapter.execute(
            "aws.eks.tag_resource",
            {"resource_arn": EKS_ARN, "tags": {"team": "x"}},
            CREDS,
        )
        adapter.execute(
            "aws.eks.untag_resource",
            {"resource_arn": EKS_ARN, "tag_keys": ["team"]},
            CREDS,
        )

        assert listed["tags"] == {"env": "prod"}
        eks.tag_resource.assert_called_once_with(
            resourceArn=EKS_ARN, tags={"team": "x"}
        )
        eks.untag_resource.assert_called_once_with(
            resourceArn=EKS_ARN, tagKeys=["team"]
        )


# --- Cost Explorer ---


class TestCostExplorer:
    def test_get_cost_and_usage_grouped(self):
        ce = MagicMock()
        ce.get_cost_and_usage.return_value = {
            "ResultsByTime": [
                {
                    "TimePeriod": {"Start": "2026-09-01", "End": "2026-10-01"},
                    "Estimated": False,
                    "Groups": [
                        {
                            "Keys": ["Amazon EC2"],
                            "Metrics": {
                                "UnblendedCost": {"Amount": "12.5", "Unit": "USD"}
                            },
                        }
                    ],
                }
            ],
            "NextPageToken": "p2",
        }
        adapter = make_adapter({"ce": ce})
        service_filter = {"Dimensions": {"Key": "REGION", "Values": ["us-west-2"]}}

        result = adapter.execute(
            "aws.ce.get_cost_and_usage",
            {
                "start": "2026-09-01",
                "end": "2026-10-01",
                "group_by": [{"type": "DIMENSION", "key": "SERVICE"}],
                "filter": service_filter,
            },
            CREDS,
        )

        ce.get_cost_and_usage.assert_called_once_with(
            TimePeriod={"Start": "2026-09-01", "End": "2026-10-01"},
            Granularity="MONTHLY",
            Metrics=["UnblendedCost"],
            GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
            Filter=service_filter,
        )
        group = result["results"][0]["groups"][0]
        assert group["keys"] == ["Amazon EC2"]
        assert group["metrics"]["UnblendedCost"]["Amount"] == "12.5"
        assert result["next_page_token"] == "p2"

    def test_get_cost_forecast(self):
        ce = MagicMock()
        ce.get_cost_forecast.return_value = {
            "Total": {"Amount": "300", "Unit": "USD"},
            "ForecastResultsByTime": [
                {
                    "TimePeriod": {"Start": "2026-11-01", "End": "2026-12-01"},
                    "MeanValue": "300",
                }
            ],
        }
        adapter = make_adapter({"ce": ce})

        result = adapter.execute(
            "aws.ce.get_cost_forecast",
            {"start": "2026-11-01", "end": "2026-12-01", "metric": "AMORTIZED_COST"},
            CREDS,
        )

        ce.get_cost_forecast.assert_called_once_with(
            TimePeriod={"Start": "2026-11-01", "End": "2026-12-01"},
            Metric="AMORTIZED_COST",
            Granularity="MONTHLY",
        )
        assert result["total"]["Amount"] == "300"
        assert result["forecast"][0]["mean"] == "300"

    def test_get_dimension_values(self):
        ce = MagicMock()
        ce.get_dimension_values.return_value = {
            "DimensionValues": [{"Value": "Amazon S3", "Attributes": {}}],
            "TotalSize": 1,
        }
        adapter = make_adapter({"ce": ce})

        result = adapter.execute(
            "aws.ce.get_dimension_values",
            {
                "start": "2026-09-01",
                "end": "2026-10-01",
                "dimension": "SERVICE",
                "search_string": "S3",
            },
            CREDS,
        )

        ce.get_dimension_values.assert_called_once_with(
            TimePeriod={"Start": "2026-09-01", "End": "2026-10-01"},
            Dimension="SERVICE",
            SearchString="S3",
        )
        assert result["values"][0]["value"] == "Amazon S3"

    def test_get_tags(self):
        ce = MagicMock()
        ce.get_tags.return_value = {"Tags": ["prod", "dev"], "TotalSize": 2}
        adapter = make_adapter({"ce": ce})

        result = adapter.execute(
            "aws.ce.get_tags",
            {"start": "2026-09-01", "end": "2026-10-01", "tag_key": "env"},
            CREDS,
        )

        ce.get_tags.assert_called_once_with(
            TimePeriod={"Start": "2026-09-01", "End": "2026-10-01"}, TagKey="env"
        )
        assert result["tags"] == ["prod", "dev"]

    def test_get_anomalies(self):
        ce = MagicMock()
        ce.get_anomalies.return_value = {
            "Anomalies": [
                {
                    "AnomalyId": "a1",
                    "DimensionValue": "Amazon EC2",
                    "MonitorArn": "arn:monitor",
                    "AnomalyScore": {"MaxScore": 0.9, "CurrentScore": 0.8},
                    "Impact": {"MaxImpact": 40.0, "TotalImpact": 55.0},
                }
            ]
        }
        adapter = make_adapter({"ce": ce})

        result = adapter.execute(
            "aws.ce.get_anomalies", {"start": "2026-10-01", "max_results": 500}, CREDS
        )

        ce.get_anomalies.assert_called_once_with(
            DateInterval={"StartDate": "2026-10-01"}, MaxResults=100
        )
        assert result["anomalies"][0]["impact"]["TotalImpact"] == 55.0

    def test_list_cost_allocation_tags(self):
        ce = MagicMock()
        ce.list_cost_allocation_tags.return_value = {
            "CostAllocationTags": [
                {"TagKey": "env", "Type": "UserDefined", "Status": "Active"}
            ]
        }
        adapter = make_adapter({"ce": ce})

        result = adapter.execute(
            "aws.ce.list_cost_allocation_tags", {"status": "Active"}, CREDS
        )

        ce.list_cost_allocation_tags.assert_called_once_with(Status="Active")
        assert result["tags"][0]["tag_key"] == "env"

    def test_cost_and_usage_requires_dates(self):
        adapter = make_adapter({"ce": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.ce.get_cost_and_usage", {"start": "2026-09-01"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- CloudTrail ---

TRAIL_ARN = "arn:aws:cloudtrail:us-west-2:123456789012:trail/main"

CT_STATUS_CASES = [
    ("aws.cloudtrail.delete_trail", "delete_trail", "deleted"),
    ("aws.cloudtrail.start_logging", "start_logging", "logging"),
    ("aws.cloudtrail.stop_logging", "stop_logging", "stopped"),
]


class TestCloudTrail:
    def test_lookup_events(self):
        ct = MagicMock()
        ct.lookup_events.return_value = {
            "Events": [
                {
                    "EventId": "e1",
                    "EventName": "RunInstances",
                    "EventTime": _dt("2026-01-02T03:04:05"),
                    "Username": "alice",
                    "Resources": [
                        {"ResourceType": "AWS::EC2::Instance", "ResourceName": "i-1"}
                    ],
                    "CloudTrailEvent": '{"eventVersion": "1.08"}',
                }
            ],
            "NextToken": "n2",
        }
        adapter = make_adapter({"cloudtrail": ct})

        result = adapter.execute(
            "aws.cloudtrail.lookup_events",
            {
                "attribute_key": "EventName",
                "attribute_value": "RunInstances",
                "start_time": "2026-01-01T00:00:00Z",
                "max_results": 500,
            },
            CREDS,
        )

        ct.lookup_events.assert_called_once_with(
            LookupAttributes=[
                {"AttributeKey": "EventName", "AttributeValue": "RunInstances"}
            ],
            StartTime="2026-01-01T00:00:00Z",
            MaxResults=50,
        )
        event = result["events"][0]
        assert event["event_time"] == "2026-01-02T03:04:05"
        assert event["resources"][0]["resource_name"] == "i-1"
        assert event["cloudtrail_event"] == {"eventVersion": "1.08"}
        assert result["next_token"] == "n2"

    def test_lookup_events_requires_both_attribute_fields(self):
        adapter = make_adapter({"cloudtrail": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.cloudtrail.lookup_events", {"attribute_key": "EventName"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_trails(self):
        ct = MagicMock()
        ct.list_trails.return_value = {
            "Trails": [
                {"TrailARN": TRAIL_ARN, "Name": "main", "HomeRegion": "us-west-2"}
            ]
        }
        adapter = make_adapter({"cloudtrail": ct})

        result = adapter.execute(
            "aws.cloudtrail.list_trails", {"next_token": "t"}, CREDS
        )

        ct.list_trails.assert_called_once_with(NextToken="t")
        assert result["trails"][0] == {
            "trail_arn": TRAIL_ARN,
            "name": "main",
            "home_region": "us-west-2",
        }

    def test_describe_trails(self):
        ct = MagicMock()
        ct.describe_trails.return_value = {
            "trailList": [
                {
                    "Name": "main",
                    "S3BucketName": "logs-bucket",
                    "IsMultiRegionTrail": True,
                }
            ]
        }
        adapter = make_adapter({"cloudtrail": ct})

        result = adapter.execute(
            "aws.cloudtrail.describe_trails",
            {"trail_names": ["main"], "include_shadow_trails": False},
            CREDS,
        )

        ct.describe_trails.assert_called_once_with(
            trailNameList=["main"], includeShadowTrails=False
        )
        assert result["trails"][0]["s3_bucket_name"] == "logs-bucket"
        assert result["trails"][0]["is_multi_region_trail"] is True

    def test_get_trail_status(self):
        ct = MagicMock()
        ct.get_trail_status.return_value = {
            "IsLogging": True,
            "LatestDeliveryTime": _dt("2026-01-01T00:00:00"),
        }
        adapter = make_adapter({"cloudtrail": ct})

        result = adapter.execute(
            "aws.cloudtrail.get_trail_status", {"name": "main"}, CREDS
        )

        ct.get_trail_status.assert_called_once_with(Name="main")
        assert result["is_logging"] is True
        assert result["latest_delivery_time"] == "2026-01-01T00:00:00"

    def test_get_trail_status_not_found(self):
        ct = MagicMock()
        ct.get_trail_status.side_effect = make_client_error("TrailNotFoundException")
        adapter = make_adapter({"cloudtrail": ct})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.cloudtrail.get_trail_status", {"name": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_get_event_selectors(self):
        ct = MagicMock()
        ct.get_event_selectors.return_value = {
            "TrailARN": TRAIL_ARN,
            "EventSelectors": [{"ReadWriteType": "All"}],
        }
        adapter = make_adapter({"cloudtrail": ct})

        result = adapter.execute(
            "aws.cloudtrail.get_event_selectors", {"trail_name": "main"}, CREDS
        )

        ct.get_event_selectors.assert_called_once_with(TrailName="main")
        assert result["event_selectors"] == [{"ReadWriteType": "All"}]
        assert result["advanced_event_selectors"] == []

    def test_create_trail(self):
        ct = MagicMock()
        ct.create_trail.return_value = {"Name": "main", "TrailARN": TRAIL_ARN}
        adapter = make_adapter({"cloudtrail": ct})

        result = adapter.execute(
            "aws.cloudtrail.create_trail",
            {
                "name": "main",
                "s3_bucket_name": "logs-bucket",
                "is_multi_region_trail": True,
                "enable_log_file_validation": True,
                "tags": {"env": "prod"},
            },
            CREDS,
        )

        ct.create_trail.assert_called_once_with(
            Name="main",
            S3BucketName="logs-bucket",
            IsMultiRegionTrail=True,
            EnableLogFileValidation=True,
            TagsList=[{"Key": "env", "Value": "prod"}],
        )
        assert result["trail"]["trail_arn"] == TRAIL_ARN

    @pytest.mark.parametrize("cap,method,status", CT_STATUS_CASES)
    def test_status_calls(self, cap, method, status):
        ct = MagicMock()
        adapter = make_adapter({"cloudtrail": ct})

        result = adapter.execute(cap, {"name": "main"}, CREDS)

        getattr(ct, method).assert_called_once_with(Name="main")
        assert result == {"status": status, "name": "main"}


# --- Kinesis ---


class TestKinesis:
    def test_list_streams(self):
        k = MagicMock()
        k.list_streams.return_value = {
            "StreamSummaries": [
                {
                    "StreamName": "clicks",
                    "StreamARN": "arn:aws:kinesis:us-west-2:123:stream/clicks",
                    "StreamStatus": "ACTIVE",
                    "StreamModeDetails": {"StreamMode": "ON_DEMAND"},
                }
            ],
            "HasMoreStreams": True,
            "NextToken": "n2",
        }
        adapter = make_adapter({"kinesis": k})

        result = adapter.execute("aws.kinesis.list_streams", {"limit": 5}, CREDS)

        k.list_streams.assert_called_once_with(Limit=5)
        assert result["streams"][0]["stream_mode"] == "ON_DEMAND"
        assert result["has_more"] is True
        assert result["next_token"] == "n2"

    def test_describe_stream_summary(self):
        k = MagicMock()
        k.describe_stream_summary.return_value = {
            "StreamDescriptionSummary": {
                "StreamName": "clicks",
                "OpenShardCount": 4,
                "RetentionPeriodHours": 24,
            }
        }
        adapter = make_adapter({"kinesis": k})

        result = adapter.execute(
            "aws.kinesis.describe_stream_summary", {"stream_name": "clicks"}, CREDS
        )

        k.describe_stream_summary.assert_called_once_with(StreamName="clicks")
        assert result["stream"]["open_shard_count"] == 4

    def test_list_shards_first_page_and_continuation(self):
        k = MagicMock()
        k.list_shards.return_value = {
            "Shards": [{"ShardId": "shardId-000000000000"}],
            "NextToken": "n2",
        }
        adapter = make_adapter({"kinesis": k})

        first = adapter.execute(
            "aws.kinesis.list_shards",
            {"stream_name": "clicks", "max_results": 50},
            CREDS,
        )
        adapter.execute(
            "aws.kinesis.list_shards",
            {"stream_name": "clicks", "next_token": "n2"},
            CREDS,
        )

        assert k.list_shards.call_args_list[0].kwargs == {
            "StreamName": "clicks",
            "MaxResults": 50,
        }
        assert k.list_shards.call_args_list[1].kwargs == {"NextToken": "n2"}
        assert first["shards"][0]["shard_id"] == "shardId-000000000000"

    def test_create_stream_provisioned(self):
        k = MagicMock()
        adapter = make_adapter({"kinesis": k})

        result = adapter.execute(
            "aws.kinesis.create_stream",
            {"stream_name": "clicks", "shard_count": 2},
            CREDS,
        )

        k.create_stream.assert_called_once_with(
            StreamName="clicks",
            StreamModeDetails={"StreamMode": "PROVISIONED"},
            ShardCount=2,
        )
        assert result == {"status": "creating", "stream_name": "clicks"}

    def test_create_stream_on_demand_omits_shard_count(self):
        k = MagicMock()
        adapter = make_adapter({"kinesis": k})

        adapter.execute(
            "aws.kinesis.create_stream",
            {"stream_name": "clicks", "stream_mode": "ON_DEMAND"},
            CREDS,
        )

        k.create_stream.assert_called_once_with(
            StreamName="clicks", StreamModeDetails={"StreamMode": "ON_DEMAND"}
        )

    def test_create_stream_provisioned_requires_shard_count(self):
        adapter = make_adapter({"kinesis": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.kinesis.create_stream", {"stream_name": "clicks"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_stream(self):
        k = MagicMock()
        adapter = make_adapter({"kinesis": k})

        result = adapter.execute(
            "aws.kinesis.delete_stream",
            {"stream_name": "clicks", "enforce_consumer_deletion": True},
            CREDS,
        )

        k.delete_stream.assert_called_once_with(
            StreamName="clicks", EnforceConsumerDeletion=True
        )
        assert result["status"] == "deleting"

    def test_update_shard_count(self):
        k = MagicMock()
        k.update_shard_count.return_value = {
            "StreamName": "clicks",
            "CurrentShardCount": 2,
            "TargetShardCount": 4,
        }
        adapter = make_adapter({"kinesis": k})

        result = adapter.execute(
            "aws.kinesis.update_shard_count",
            {"stream_name": "clicks", "target_shard_count": 4},
            CREDS,
        )

        k.update_shard_count.assert_called_once_with(
            StreamName="clicks", TargetShardCount=4, ScalingType="UNIFORM_SCALING"
        )
        assert result["target_shard_count"] == 4

    def test_put_record_text(self):
        k = MagicMock()
        k.put_record.return_value = {"ShardId": "shardId-1", "SequenceNumber": "495"}
        adapter = make_adapter({"kinesis": k})

        result = adapter.execute(
            "aws.kinesis.put_record",
            {"stream_name": "clicks", "data": "héllo", "partition_key": "user-1"},
            CREDS,
        )

        k.put_record.assert_called_once_with(
            StreamName="clicks", Data="héllo".encode("utf-8"), PartitionKey="user-1"
        )
        assert result["sequence_number"] == "495"

    def test_put_record_base64(self):
        k = MagicMock()
        k.put_record.return_value = {}
        adapter = make_adapter({"kinesis": k})

        adapter.execute(
            "aws.kinesis.put_record",
            {"stream_name": "clicks", "data_base64": "AAEC", "partition_key": "p"},
            CREDS,
        )

        assert k.put_record.call_args.kwargs["Data"] == b"\x00\x01\x02"

    @pytest.mark.parametrize(
        "params",
        [
            {"stream_name": "clicks", "partition_key": "p"},
            {
                "stream_name": "clicks",
                "partition_key": "p",
                "data": "a",
                "data_base64": "YQ==",
            },
            {"stream_name": "clicks", "partition_key": "p", "data_base64": "!!"},
        ],
    )
    def test_put_record_rejects_bad_payload(self, params):
        adapter = make_adapter({"kinesis": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.kinesis.put_record", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_shard_iterator(self):
        k = MagicMock()
        k.get_shard_iterator.return_value = {"ShardIterator": "it-1"}
        adapter = make_adapter({"kinesis": k})

        result = adapter.execute(
            "aws.kinesis.get_shard_iterator",
            {
                "stream_name": "clicks",
                "shard_id": "shardId-1",
                "shard_iterator_type": "AFTER_SEQUENCE_NUMBER",
                "starting_sequence_number": "495",
            },
            CREDS,
        )

        k.get_shard_iterator.assert_called_once_with(
            StreamName="clicks",
            ShardId="shardId-1",
            ShardIteratorType="AFTER_SEQUENCE_NUMBER",
            StartingSequenceNumber="495",
        )
        assert result == {"shard_iterator": "it-1"}

    def test_get_shard_iterator_at_timestamp_requires_timestamp(self):
        adapter = make_adapter({"kinesis": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.kinesis.get_shard_iterator",
                {
                    "stream_name": "clicks",
                    "shard_id": "shardId-1",
                    "shard_iterator_type": "AT_TIMESTAMP",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_records_base64_encodes_data(self):
        k = MagicMock()
        k.get_records.return_value = {
            "Records": [{"SequenceNumber": "1", "PartitionKey": "p", "Data": b"hi"}],
            "NextShardIterator": "it-2",
            "MillisBehindLatest": 0,
        }
        adapter = make_adapter({"kinesis": k})

        result = adapter.execute(
            "aws.kinesis.get_records", {"shard_iterator": "it-1", "limit": 20000}, CREDS
        )

        k.get_records.assert_called_once_with(ShardIterator="it-1", Limit=10000)
        assert result["records"][0]["data_base64"] == "aGk="
        assert result["next_shard_iterator"] == "it-2"


# --- Athena ---

ATHENA_TOKEN = "q" * 32
ATHENA_QID = "11111111-2222-3333-4444-555555555555"


class TestAthena:
    def test_list_work_groups(self):
        a = MagicMock()
        a.list_work_groups.return_value = {
            "WorkGroups": [
                {
                    "Name": "primary",
                    "State": "ENABLED",
                    "EngineVersion": {
                        "EffectiveEngineVersion": "Athena engine version 3"
                    },
                }
            ]
        }
        adapter = make_adapter({"athena": a})

        result = adapter.execute(
            "aws.athena.list_work_groups", {"max_results": 99}, CREDS
        )

        a.list_work_groups.assert_called_once_with(MaxResults=50)
        assert result["work_groups"][0]["engine_version"] == "Athena engine version 3"

    def test_list_data_catalogs(self):
        a = MagicMock()
        a.list_data_catalogs.return_value = {
            "DataCatalogsSummary": [{"CatalogName": "AwsDataCatalog", "Type": "GLUE"}]
        }
        adapter = make_adapter({"athena": a})

        result = adapter.execute("aws.athena.list_data_catalogs", {}, CREDS)

        a.list_data_catalogs.assert_called_once_with()
        assert result["data_catalogs"] == [
            {"catalog_name": "AwsDataCatalog", "type": "GLUE"}
        ]

    def test_list_databases_defaults_catalog(self):
        a = MagicMock()
        a.list_databases.return_value = {"DatabaseList": [{"Name": "sales"}]}
        adapter = make_adapter({"athena": a})

        result = adapter.execute("aws.athena.list_databases", {}, CREDS)

        a.list_databases.assert_called_once_with(CatalogName="AwsDataCatalog")
        assert result["databases"][0]["name"] == "sales"

    def test_list_table_metadata(self):
        a = MagicMock()
        a.list_table_metadata.return_value = {
            "TableMetadataList": [
                {
                    "Name": "orders",
                    "TableType": "EXTERNAL_TABLE",
                    "Columns": [{"Name": "id", "Type": "bigint"}],
                    "PartitionKeys": [{"Name": "dt", "Type": "string"}],
                }
            ]
        }
        adapter = make_adapter({"athena": a})

        result = adapter.execute(
            "aws.athena.list_table_metadata",
            {
                "catalog_name": "AwsDataCatalog",
                "database_name": "sales",
                "expression": "ord.*",
            },
            CREDS,
        )

        a.list_table_metadata.assert_called_once_with(
            CatalogName="AwsDataCatalog", DatabaseName="sales", Expression="ord.*"
        )
        table = result["tables"][0]
        assert table["columns"] == [{"name": "id", "type": "bigint"}]
        assert table["partition_keys"] == [{"name": "dt", "type": "string"}]

    def test_start_query_execution(self):
        a = MagicMock()
        a.start_query_execution.return_value = {"QueryExecutionId": ATHENA_QID}
        adapter = make_adapter({"athena": a})

        result = adapter.execute(
            "aws.athena.start_query_execution",
            {
                "query_string": "SELECT 1",
                "client_request_token": ATHENA_TOKEN,
                "work_group": "primary",
                "database": "sales",
                "output_location": "s3://results-bucket/athena/",
            },
            CREDS,
        )

        a.start_query_execution.assert_called_once_with(
            QueryString="SELECT 1",
            ClientRequestToken=ATHENA_TOKEN,
            WorkGroup="primary",
            QueryExecutionContext={"Database": "sales"},
            ResultConfiguration={"OutputLocation": "s3://results-bucket/athena/"},
        )
        assert result == {"query_execution_id": ATHENA_QID}

    def test_start_query_execution_rejects_short_token(self):
        adapter = make_adapter({"athena": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.athena.start_query_execution",
                {"query_string": "SELECT 1", "client_request_token": "short"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_query_execution(self):
        a = MagicMock()
        a.get_query_execution.return_value = {
            "QueryExecution": {
                "QueryExecutionId": ATHENA_QID,
                "Status": {
                    "State": "SUCCEEDED",
                    "SubmissionDateTime": _dt("2026-01-01T00:00:00"),
                },
                "Statistics": {"DataScannedInBytes": 2048},
                "ResultConfiguration": {"OutputLocation": "s3://results-bucket/x.csv"},
            }
        }
        adapter = make_adapter({"athena": a})

        result = adapter.execute(
            "aws.athena.get_query_execution", {"query_execution_id": ATHENA_QID}, CREDS
        )

        a.get_query_execution.assert_called_once_with(QueryExecutionId=ATHENA_QID)
        q = result["query_execution"]
        assert q["state"] == "SUCCEEDED"
        assert q["data_scanned_bytes"] == 2048
        assert q["submitted_at"] == "2026-01-01T00:00:00"
        assert q["output_location"] == "s3://results-bucket/x.csv"

    def test_get_query_results_flattens_rows(self):
        a = MagicMock()
        a.get_query_results.return_value = {
            "ResultSet": {
                "Rows": [
                    {"Data": [{"VarCharValue": "id"}, {"VarCharValue": "name"}]},
                    {"Data": [{"VarCharValue": "1"}, {}]},
                ],
                "ResultSetMetadata": {
                    "ColumnInfo": [
                        {"Name": "id", "Type": "bigint"},
                        {"Name": "name", "Type": "varchar"},
                    ]
                },
            },
            "NextToken": "n2",
        }
        adapter = make_adapter({"athena": a})

        result = adapter.execute(
            "aws.athena.get_query_results",
            {"query_execution_id": ATHENA_QID, "max_results": 100},
            CREDS,
        )

        a.get_query_results.assert_called_once_with(
            QueryExecutionId=ATHENA_QID, MaxResults=100
        )
        assert result["columns"][1] == {"name": "name", "type": "varchar"}
        assert result["rows"] == [["id", "name"], ["1", None]]
        assert result["next_token"] == "n2"

    def test_stop_query_execution(self):
        a = MagicMock()
        adapter = make_adapter({"athena": a})

        result = adapter.execute(
            "aws.athena.stop_query_execution", {"query_execution_id": ATHENA_QID}, CREDS
        )

        a.stop_query_execution.assert_called_once_with(QueryExecutionId=ATHENA_QID)
        assert result["status"] == "cancelled"

    def test_list_query_executions(self):
        a = MagicMock()
        a.list_query_executions.return_value = {"QueryExecutionIds": [ATHENA_QID]}
        adapter = make_adapter({"athena": a})

        result = adapter.execute(
            "aws.athena.list_query_executions", {"work_group": "primary"}, CREDS
        )

        a.list_query_executions.assert_called_once_with(WorkGroup="primary")
        assert result["query_execution_ids"] == [ATHENA_QID]


# --- CodeBuild ---

CB_BUILD = {
    "id": "web:1234",
    "buildNumber": 7,
    "projectName": "web",
    "buildStatus": "IN_PROGRESS",
    "startTime": "2026-01-01T00:00:00",
    "phases": [
        {"phaseType": "BUILD", "phaseStatus": "SUCCEEDED", "durationInSeconds": 30}
    ],
    "environment": {
        "image": "aws/codebuild/standard:7.0",
        "environmentVariables": [
            {"name": "API_TOKEN", "value": "super-secret", "type": "PLAINTEXT"}
        ],
    },
    "logs": {"groupName": "/aws/codebuild/web", "streamName": "1234"},
}


class TestCodeBuild:
    def test_list_projects(self):
        cb = MagicMock()
        cb.list_projects.return_value = {"projects": ["web", "api"], "nextToken": "n2"}
        adapter = make_adapter({"codebuild": cb})

        result = adapter.execute(
            "aws.codebuild.list_projects",
            {"sort_by": "NAME", "sort_order": "ASCENDING"},
            CREDS,
        )

        cb.list_projects.assert_called_once_with(sortBy="NAME", sortOrder="ASCENDING")
        assert result == {"projects": ["web", "api"], "next_token": "n2"}

    def test_get_project_withholds_env_values(self):
        cb = MagicMock()
        cb.batch_get_projects.return_value = {
            "projects": [
                {
                    "name": "web",
                    "source": {"type": "GITHUB", "location": "https://github.com/o/r"},
                    "environment": {
                        "image": "aws/codebuild/standard:7.0",
                        "environmentVariables": [
                            {
                                "name": "DB_PASSWORD",
                                "value": "hunter2",
                                "type": "PLAINTEXT",
                            }
                        ],
                    },
                    "tags": [{"key": "env", "value": "prod"}],
                }
            ],
            "projectsNotFound": [],
        }
        adapter = make_adapter({"codebuild": cb})

        result = adapter.execute("aws.codebuild.get_project", {"name": "web"}, CREDS)

        cb.batch_get_projects.assert_called_once_with(names=["web"])
        project = result["project"]
        assert project["source_type"] == "GITHUB"
        assert project["tags"] == {"env": "prod"}
        assert project["environment"]["environment_variables"] == [
            {"name": "DB_PASSWORD", "type": "PLAINTEXT"}
        ]
        assert "hunter2" not in json.dumps(result)

    def test_get_project_not_found(self):
        cb = MagicMock()
        cb.batch_get_projects.return_value = {
            "projects": [],
            "projectsNotFound": ["nope"],
        }
        adapter = make_adapter({"codebuild": cb})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.codebuild.get_project", {"name": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_list_builds_for_project(self):
        cb = MagicMock()
        cb.list_builds_for_project.return_value = {"ids": ["web:1234"]}
        adapter = make_adapter({"codebuild": cb})

        result = adapter.execute(
            "aws.codebuild.list_builds_for_project",
            {"project_name": "web", "next_token": "t"},
            CREDS,
        )

        cb.list_builds_for_project.assert_called_once_with(
            projectName="web", nextToken="t"
        )
        assert result["ids"] == ["web:1234"]

    def test_get_build(self):
        cb = MagicMock()
        cb.batch_get_builds.return_value = {"builds": [CB_BUILD]}
        adapter = make_adapter({"codebuild": cb})

        result = adapter.execute("aws.codebuild.get_build", {"id": "web:1234"}, CREDS)

        cb.batch_get_builds.assert_called_once_with(ids=["web:1234"])
        build = result["build"]
        assert build["build_status"] == "IN_PROGRESS"
        assert build["phases"][0]["duration_in_seconds"] == 30
        assert build["log_group_name"] == "/aws/codebuild/web"
        assert "super-secret" not in json.dumps(result)

    def test_get_build_not_found(self):
        cb = MagicMock()
        cb.batch_get_builds.return_value = {"builds": [], "buildsNotFound": ["web:x"]}
        adapter = make_adapter({"codebuild": cb})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.codebuild.get_build", {"id": "web:x"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_start_build(self):
        cb = MagicMock()
        cb.start_build.return_value = {"build": CB_BUILD}
        adapter = make_adapter({"codebuild": cb})

        result = adapter.execute(
            "aws.codebuild.start_build",
            {
                "project_name": "web",
                "idempotency_token": "deploy-42",
                "source_version": "main",
                "environment_variables_override": [{"name": "STAGE", "value": "prod"}],
                "timeout_in_minutes_override": 30,
            },
            CREDS,
        )

        cb.start_build.assert_called_once_with(
            projectName="web",
            idempotencyToken="deploy-42",
            sourceVersion="main",
            timeoutInMinutesOverride=30,
            environmentVariablesOverride=[
                {"name": "STAGE", "value": "prod", "type": "PLAINTEXT"}
            ],
        )
        assert result["build"]["id"] == "web:1234"
        assert "super-secret" not in json.dumps(result)

    def test_stop_build(self):
        cb = MagicMock()
        cb.stop_build.return_value = {"build": {**CB_BUILD, "buildStatus": "STOPPED"}}
        adapter = make_adapter({"codebuild": cb})

        result = adapter.execute("aws.codebuild.stop_build", {"id": "web:1234"}, CREDS)

        cb.stop_build.assert_called_once_with(id="web:1234")
        assert result["build"]["build_status"] == "STOPPED"

    def test_retry_build(self):
        cb = MagicMock()
        cb.retry_build.return_value = {"build": CB_BUILD}
        adapter = make_adapter({"codebuild": cb})

        adapter.execute(
            "aws.codebuild.retry_build",
            {"id": "web:1234", "idempotency_token": "retry-1"},
            CREDS,
        )

        cb.retry_build.assert_called_once_with(
            id="web:1234", idempotencyToken="retry-1"
        )


# --- CodePipeline ---

CP_EXEC = "11111111-2222-3333-4444-555555555555"


class TestCodePipeline:
    def test_list_pipelines(self):
        cp = MagicMock()
        cp.list_pipelines.return_value = {
            "pipelines": [{"name": "web", "version": 3, "pipelineType": "V2"}],
            "nextToken": "n2",
        }
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.list_pipelines", {"max_results": 10}, CREDS
        )

        cp.list_pipelines.assert_called_once_with(maxResults=10)
        assert result["pipelines"][0]["pipeline_type"] == "V2"
        assert result["next_token"] == "n2"

    def test_get_pipeline_withholds_oauth_token(self):
        cp = MagicMock()
        cp.get_pipeline.return_value = {
            "pipeline": {
                "name": "web",
                "stages": [
                    {
                        "name": "Source",
                        "actions": [
                            {
                                "name": "GitHub",
                                "actionTypeId": {
                                    "category": "Source",
                                    "provider": "GitHub",
                                },
                                "configuration": {
                                    "Repo": "r",
                                    "OAuthToken": "ghp_secret",
                                },
                            }
                        ],
                    }
                ],
            },
            "metadata": {"updated": _dt("2026-01-01T00:00:00")},
        }
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.get_pipeline", {"name": "web"}, CREDS
        )

        cp.get_pipeline.assert_called_once_with(name="web")
        action = result["pipeline"]["stages"][0]["actions"][0]
        assert action["configuration"] == {"Repo": "r"}
        assert action["provider"] == "GitHub"
        assert "ghp_secret" not in json.dumps(result)
        assert result["updated"] == "2026-01-01T00:00:00"

    def test_get_pipeline_not_found(self):
        cp = MagicMock()
        cp.get_pipeline.side_effect = make_client_error("PipelineNotFoundException")
        adapter = make_adapter({"codepipeline": cp})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.codepipeline.get_pipeline", {"name": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_get_pipeline_state(self):
        cp = MagicMock()
        cp.get_pipeline_state.return_value = {
            "pipelineName": "web",
            "stageStates": [
                {
                    "stageName": "Build",
                    "inboundTransitionState": {"enabled": True},
                    "latestExecution": {
                        "pipelineExecutionId": CP_EXEC,
                        "status": "Failed",
                    },
                    "actionStates": [
                        {
                            "actionName": "CodeBuild",
                            "latestExecution": {"status": "Failed"},
                        }
                    ],
                }
            ],
        }
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.get_pipeline_state", {"name": "web"}, CREDS
        )

        cp.get_pipeline_state.assert_called_once_with(name="web")
        stage = result["stages"][0]
        assert stage["status"] == "Failed"
        assert stage["inbound_transition_enabled"] is True
        assert stage["actions"][0]["status"] == "Failed"

    def test_list_pipeline_executions(self):
        cp = MagicMock()
        cp.list_pipeline_executions.return_value = {
            "pipelineExecutionSummaries": [
                {
                    "pipelineExecutionId": CP_EXEC,
                    "status": "Succeeded",
                    "trigger": {"triggerType": "Webhook"},
                    "sourceRevisions": [
                        {"actionName": "Source", "revisionId": "abc123"}
                    ],
                }
            ]
        }
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.list_pipeline_executions",
            {"pipeline_name": "web", "max_results": 500},
            CREDS,
        )

        cp.list_pipeline_executions.assert_called_once_with(
            pipelineName="web", maxResults=100
        )
        e = result["executions"][0]
        assert e["trigger_type"] == "Webhook"
        assert e["source_revisions"][0]["revision_id"] == "abc123"

    def test_get_pipeline_execution(self):
        cp = MagicMock()
        cp.get_pipeline_execution.return_value = {
            "pipelineExecution": {
                "pipelineExecutionId": CP_EXEC,
                "status": "InProgress",
                "artifactRevisions": [
                    {"name": "SourceArtifact", "revisionId": "abc123"}
                ],
            }
        }
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.get_pipeline_execution",
            {"pipeline_name": "web", "pipeline_execution_id": CP_EXEC},
            CREDS,
        )

        cp.get_pipeline_execution.assert_called_once_with(
            pipelineName="web", pipelineExecutionId=CP_EXEC
        )
        assert result["execution"]["status"] == "InProgress"
        assert result["execution"]["artifact_revisions"][0]["revision_id"] == "abc123"

    def test_start_pipeline_execution(self):
        cp = MagicMock()
        cp.start_pipeline_execution.return_value = {"pipelineExecutionId": CP_EXEC}
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.start_pipeline_execution",
            {"name": "web", "client_request_token": "release-42"},
            CREDS,
        )

        cp.start_pipeline_execution.assert_called_once_with(
            name="web", clientRequestToken="release-42"
        )
        assert result == {"pipeline_execution_id": CP_EXEC}

    def test_start_pipeline_execution_rejects_bad_token(self):
        adapter = make_adapter({"codepipeline": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.codepipeline.start_pipeline_execution",
                {"name": "web", "client_request_token": "has space"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_stop_pipeline_execution(self):
        cp = MagicMock()
        cp.stop_pipeline_execution.return_value = {"pipelineExecutionId": CP_EXEC}
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.stop_pipeline_execution",
            {"pipeline_name": "web", "pipeline_execution_id": CP_EXEC, "reason": "bad"},
            CREDS,
        )

        cp.stop_pipeline_execution.assert_called_once_with(
            pipelineName="web", pipelineExecutionId=CP_EXEC, abandon=False, reason="bad"
        )
        assert result["status"] == "stopping"

    def test_retry_stage_execution(self):
        cp = MagicMock()
        cp.retry_stage_execution.return_value = {"pipelineExecutionId": CP_EXEC}
        adapter = make_adapter({"codepipeline": cp})

        adapter.execute(
            "aws.codepipeline.retry_stage_execution",
            {
                "pipeline_name": "web",
                "stage_name": "Build",
                "pipeline_execution_id": CP_EXEC,
            },
            CREDS,
        )

        cp.retry_stage_execution.assert_called_once_with(
            pipelineName="web",
            stageName="Build",
            pipelineExecutionId=CP_EXEC,
            retryMode="FAILED_ACTIONS",
        )

    def test_enable_stage_transition(self):
        cp = MagicMock()
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.enable_stage_transition",
            {
                "pipeline_name": "web",
                "stage_name": "Deploy",
                "transition_type": "Inbound",
            },
            CREDS,
        )

        cp.enable_stage_transition.assert_called_once_with(
            pipelineName="web", stageName="Deploy", transitionType="Inbound"
        )
        assert result == {"status": "enabled", "stage_name": "Deploy"}

    def test_disable_stage_transition(self):
        cp = MagicMock()
        adapter = make_adapter({"codepipeline": cp})

        result = adapter.execute(
            "aws.codepipeline.disable_stage_transition",
            {
                "pipeline_name": "web",
                "stage_name": "Deploy",
                "transition_type": "Inbound",
                "reason": "freeze",
            },
            CREDS,
        )

        cp.disable_stage_transition.assert_called_once_with(
            pipelineName="web",
            stageName="Deploy",
            transitionType="Inbound",
            reason="freeze",
        )
        assert result["status"] == "disabled"


# --- SES v2 ---


class TestSES:
    def test_get_account(self):
        ses = MagicMock()
        ses.get_account.return_value = {
            "SendingEnabled": True,
            "ProductionAccessEnabled": False,
            "SendQuota": {
                "Max24HourSend": 200.0,
                "MaxSendRate": 1.0,
                "SentLast24Hours": 3.0,
            },
        }
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute("aws.ses.get_account", {}, CREDS)

        ses.get_account.assert_called_once_with()
        assert result["production_access_enabled"] is False
        assert result["max_24_hour_send"] == 200.0

    def test_list_email_identities(self):
        ses = MagicMock()
        ses.list_email_identities.return_value = {
            "EmailIdentities": [
                {
                    "IdentityName": "example.com",
                    "IdentityType": "DOMAIN",
                    "SendingEnabled": True,
                    "VerificationStatus": "SUCCESS",
                }
            ],
            "NextToken": "n2",
        }
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute(
            "aws.ses.list_email_identities", {"page_size": 20}, CREDS
        )

        ses.list_email_identities.assert_called_once_with(PageSize=20)
        assert result["identities"][0]["verification_status"] == "SUCCESS"
        assert result["next_token"] == "n2"

    def test_get_email_identity(self):
        ses = MagicMock()
        ses.get_email_identity.return_value = {
            "IdentityType": "DOMAIN",
            "VerifiedForSendingStatus": True,
            "DkimAttributes": {"Status": "SUCCESS", "Tokens": ["t1", "t2"]},
            "Tags": [{"Key": "env", "Value": "prod"}],
        }
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute(
            "aws.ses.get_email_identity", {"email_identity": "example.com"}, CREDS
        )

        ses.get_email_identity.assert_called_once_with(EmailIdentity="example.com")
        assert result["dkim"]["tokens"] == ["t1", "t2"]
        assert result["tags"] == {"env": "prod"}

    def test_create_email_identity(self):
        ses = MagicMock()
        ses.create_email_identity.return_value = {
            "IdentityType": "DOMAIN",
            "VerifiedForSendingStatus": False,
            "DkimAttributes": {"Status": "PENDING", "Tokens": ["t1"]},
        }
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute(
            "aws.ses.create_email_identity",
            {"email_identity": "example.com", "tags": {"env": "prod"}},
            CREDS,
        )

        ses.create_email_identity.assert_called_once_with(
            EmailIdentity="example.com", Tags=[{"Key": "env", "Value": "prod"}]
        )
        assert result["dkim_status"] == "PENDING"
        assert result["dkim_tokens"] == ["t1"]

    def test_delete_email_identity(self):
        ses = MagicMock()
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute(
            "aws.ses.delete_email_identity", {"email_identity": "example.com"}, CREDS
        )

        ses.delete_email_identity.assert_called_once_with(EmailIdentity="example.com")
        assert result["status"] == "deleted"

    def test_send_email(self):
        ses = MagicMock()
        ses.send_email.return_value = {"MessageId": "m-1"}
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute(
            "aws.ses.send_email",
            {
                "from_address": "noreply@example.com",
                "to": ["a@example.org"],
                "bcc": ["audit@example.com"],
                "subject": "Hi",
                "text_body": "Hello",
                "html_body": "<p>Hello</p>",
                "reply_to": ["support@example.com"],
            },
            CREDS,
        )

        ses.send_email.assert_called_once_with(
            FromEmailAddress="noreply@example.com",
            Destination={
                "ToAddresses": ["a@example.org"],
                "BccAddresses": ["audit@example.com"],
            },
            Content={
                "Simple": {
                    "Subject": {"Data": "Hi", "Charset": "UTF-8"},
                    "Body": {
                        "Text": {"Data": "Hello", "Charset": "UTF-8"},
                        "Html": {"Data": "<p>Hello</p>", "Charset": "UTF-8"},
                    },
                }
            },
            ReplyToAddresses=["support@example.com"],
        )
        assert result == {"message_id": "m-1"}

    @pytest.mark.parametrize(
        "params",
        [
            {"from_address": "a@example.com", "subject": "s", "text_body": "b"},
            {"from_address": "a@example.com", "subject": "s", "to": ["b@example.com"]},
        ],
    )
    def test_send_email_requires_recipient_and_body(self, params):
        adapter = make_adapter({"sesv2": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.ses.send_email", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_configuration_sets(self):
        ses = MagicMock()
        ses.list_configuration_sets.return_value = {"ConfigurationSets": ["default"]}
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute("aws.ses.list_configuration_sets", {}, CREDS)

        ses.list_configuration_sets.assert_called_once_with()
        assert result["configuration_sets"] == ["default"]

    def test_list_suppressed_destinations(self):
        ses = MagicMock()
        ses.list_suppressed_destinations.return_value = {
            "SuppressedDestinationSummaries": [
                {
                    "EmailAddress": "bad@example.org",
                    "Reason": "BOUNCE",
                    "LastUpdateTime": _dt("2026-01-01T00:00:00"),
                }
            ]
        }
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute(
            "aws.ses.list_suppressed_destinations", {"reasons": ["BOUNCE"]}, CREDS
        )

        ses.list_suppressed_destinations.assert_called_once_with(Reasons=["BOUNCE"])
        assert result["destinations"][0]["last_update_time"] == "2026-01-01T00:00:00"

    def test_put_suppressed_destination(self):
        ses = MagicMock()
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute(
            "aws.ses.put_suppressed_destination",
            {"email_address": "bad@example.org", "reason": "COMPLAINT"},
            CREDS,
        )

        ses.put_suppressed_destination.assert_called_once_with(
            EmailAddress="bad@example.org", Reason="COMPLAINT"
        )
        assert result["status"] == "suppressed"

    def test_delete_suppressed_destination(self):
        ses = MagicMock()
        adapter = make_adapter({"sesv2": ses})

        result = adapter.execute(
            "aws.ses.delete_suppressed_destination",
            {"email_address": "bad@example.org"},
            CREDS,
        )

        ses.delete_suppressed_destination.assert_called_once_with(
            EmailAddress="bad@example.org"
        )
        assert result["status"] == "unsuppressed"


# --- ElastiCache ---


class TestElastiCache:
    def test_list_cache_clusters(self):
        ec = MagicMock()
        ec.describe_cache_clusters.return_value = {
            "CacheClusters": [
                {
                    "CacheClusterId": "sessions-001",
                    "CacheClusterStatus": "available",
                    "Engine": "redis",
                    "CacheNodes": [
                        {
                            "CacheNodeId": "0001",
                            "CacheNodeStatus": "available",
                            "Endpoint": {"Address": "h", "Port": 6379},
                        }
                    ],
                }
            ],
            "Marker": "m2",
        }
        adapter = make_adapter({"elasticache": ec})

        result = adapter.execute(
            "aws.elasticache.list_cache_clusters",
            {"show_cache_node_info": True, "max_records": 500},
            CREDS,
        )

        ec.describe_cache_clusters.assert_called_once_with(
            ShowCacheNodeInfo=True, MaxRecords=100
        )
        c = result["cache_clusters"][0]
        assert c["status"] == "available"
        assert c["cache_nodes"][0]["endpoint"] == {"Address": "h", "Port": 6379}
        assert result["marker"] == "m2"

    def test_list_replication_groups(self):
        ec = MagicMock()
        ec.describe_replication_groups.return_value = {
            "ReplicationGroups": [
                {
                    "ReplicationGroupId": "sessions",
                    "Status": "available",
                    "NodeGroups": [{"NodeGroupId": "0001", "Status": "available"}],
                }
            ]
        }
        adapter = make_adapter({"elasticache": ec})

        result = adapter.execute(
            "aws.elasticache.list_replication_groups",
            {"replication_group_id": "sessions"},
            CREDS,
        )

        ec.describe_replication_groups.assert_called_once_with(
            ReplicationGroupId="sessions"
        )
        assert (
            result["replication_groups"][0]["node_groups"][0]["node_group_id"] == "0001"
        )

    def test_list_snapshots(self):
        ec = MagicMock()
        ec.describe_snapshots.return_value = {
            "Snapshots": [{"SnapshotName": "nightly", "SnapshotStatus": "available"}]
        }
        adapter = make_adapter({"elasticache": ec})

        result = adapter.execute(
            "aws.elasticache.list_snapshots",
            {"replication_group_id": "sessions", "snapshot_source": "user"},
            CREDS,
        )

        ec.describe_snapshots.assert_called_once_with(
            ReplicationGroupId="sessions", SnapshotSource="user"
        )
        assert result["snapshots"][0]["snapshot_status"] == "available"

    def test_create_snapshot(self):
        ec = MagicMock()
        ec.create_snapshot.return_value = {
            "Snapshot": {"SnapshotName": "pre-upgrade", "SnapshotStatus": "creating"}
        }
        adapter = make_adapter({"elasticache": ec})

        result = adapter.execute(
            "aws.elasticache.create_snapshot",
            {"snapshot_name": "pre-upgrade", "replication_group_id": "sessions"},
            CREDS,
        )

        ec.create_snapshot.assert_called_once_with(
            SnapshotName="pre-upgrade", ReplicationGroupId="sessions"
        )
        assert result["snapshot"]["snapshot_status"] == "creating"

    @pytest.mark.parametrize(
        "params",
        [
            {"snapshot_name": "s"},
            {
                "snapshot_name": "s",
                "replication_group_id": "g",
                "cache_cluster_id": "c",
            },
        ],
    )
    def test_create_snapshot_needs_one_source(self, params):
        adapter = make_adapter({"elasticache": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.elasticache.create_snapshot", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_snapshot(self):
        ec = MagicMock()
        ec.delete_snapshot.return_value = {
            "Snapshot": {"SnapshotName": "nightly", "SnapshotStatus": "deleting"}
        }
        adapter = make_adapter({"elasticache": ec})

        result = adapter.execute(
            "aws.elasticache.delete_snapshot", {"snapshot_name": "nightly"}, CREDS
        )

        ec.delete_snapshot.assert_called_once_with(SnapshotName="nightly")
        assert result["snapshot"]["snapshot_status"] == "deleting"

    def test_delete_snapshot_not_found(self):
        ec = MagicMock()
        ec.delete_snapshot.side_effect = make_client_error("SnapshotNotFoundFault")
        adapter = make_adapter({"elasticache": ec})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.elasticache.delete_snapshot", {"snapshot_name": "x"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_reboot_cache_cluster(self):
        ec = MagicMock()
        ec.reboot_cache_cluster.return_value = {
            "CacheCluster": {"CacheClusterStatus": "rebooting cache cluster nodes"}
        }
        adapter = make_adapter({"elasticache": ec})

        result = adapter.execute(
            "aws.elasticache.reboot_cache_cluster",
            {"cache_cluster_id": "sessions-001", "cache_node_ids": ["0001"]},
            CREDS,
        )

        ec.reboot_cache_cluster.assert_called_once_with(
            CacheClusterId="sessions-001", CacheNodeIdsToReboot=["0001"]
        )
        assert result["status"] == "rebooting cache cluster nodes"

    def test_test_failover(self):
        ec = MagicMock()
        ec.test_failover.return_value = {"ReplicationGroup": {"Status": "modifying"}}
        adapter = make_adapter({"elasticache": ec})

        result = adapter.execute(
            "aws.elasticache.test_failover",
            {"replication_group_id": "sessions", "node_group_id": "0001"},
            CREDS,
        )

        ec.test_failover.assert_called_once_with(
            ReplicationGroupId="sessions", NodeGroupId="0001"
        )
        assert result["status"] == "modifying"

    def test_list_events(self):
        ec = MagicMock()
        ec.describe_events.return_value = {
            "Events": [
                {
                    "SourceIdentifier": "sessions-001",
                    "SourceType": "cache-cluster",
                    "Message": "Failover complete",
                    "Date": _dt("2026-01-01T00:00:00"),
                }
            ]
        }
        adapter = make_adapter({"elasticache": ec})

        result = adapter.execute(
            "aws.elasticache.list_events",
            {"source_type": "cache-cluster", "duration": 60},
            CREDS,
        )

        ec.describe_events.assert_called_once_with(
            SourceType="cache-cluster", Duration=60
        )
        assert result["events"][0]["date"] == "2026-01-01T00:00:00"


# --- API Gateway v2 ---


class TestAPIGatewayV2:
    def test_list_apis(self):
        gw = MagicMock()
        gw.get_apis.return_value = {
            "Items": [
                {
                    "ApiId": "a1b2c3",
                    "Name": "web",
                    "ProtocolType": "HTTP",
                    "ApiEndpoint": "https://a1b2c3.execute-api.us-west-2.amazonaws.com",
                }
            ],
            "NextToken": "n2",
        }
        adapter = make_adapter({"apigatewayv2": gw})

        result = adapter.execute(
            "aws.apigatewayv2.list_apis", {"max_results": 900}, CREDS
        )

        gw.get_apis.assert_called_once_with(MaxResults="500")
        assert result["items"][0]["protocol_type"] == "HTTP"
        assert result["next_token"] == "n2"

    def test_get_api(self):
        gw = MagicMock()
        gw.get_api.return_value = {
            "ApiId": "a1b2c3",
            "Name": "web",
            "Tags": {"env": "prod"},
        }
        adapter = make_adapter({"apigatewayv2": gw})

        result = adapter.execute(
            "aws.apigatewayv2.get_api", {"api_id": "a1b2c3"}, CREDS
        )

        gw.get_api.assert_called_once_with(ApiId="a1b2c3")
        assert result["api"]["tags"] == {"env": "prod"}

    def test_get_api_not_found(self):
        gw = MagicMock()
        gw.get_api.side_effect = make_client_error("NotFoundException", status=404)
        adapter = make_adapter({"apigatewayv2": gw})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("aws.apigatewayv2.get_api", {"api_id": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_list_stages_withholds_variable_values(self):
        gw = MagicMock()
        gw.get_stages.return_value = {
            "Items": [
                {
                    "StageName": "prod",
                    "AutoDeploy": True,
                    "StageVariables": {"backendKey": "sk_live_secret", "region": "us"},
                }
            ]
        }
        adapter = make_adapter({"apigatewayv2": gw})

        result = adapter.execute(
            "aws.apigatewayv2.list_stages",
            {"api_id": "a1b2c3", "next_token": "t"},
            CREDS,
        )

        gw.get_stages.assert_called_once_with(ApiId="a1b2c3", NextToken="t")
        stage = result["items"][0]
        assert stage["stage_variable_names"] == ["backendKey", "region"]
        assert "sk_live_secret" not in json.dumps(result)

    def test_list_routes(self):
        gw = MagicMock()
        gw.get_routes.return_value = {
            "Items": [
                {"RouteId": "r1", "RouteKey": "GET /items", "Target": "integrations/i1"}
            ]
        }
        adapter = make_adapter({"apigatewayv2": gw})

        result = adapter.execute(
            "aws.apigatewayv2.list_routes", {"api_id": "a1b2c3"}, CREDS
        )

        gw.get_routes.assert_called_once_with(ApiId="a1b2c3")
        assert result["items"][0]["route_key"] == "GET /items"

    def test_list_integrations(self):
        gw = MagicMock()
        gw.get_integrations.return_value = {
            "Items": [{"IntegrationId": "i1", "IntegrationType": "AWS_PROXY"}]
        }
        adapter = make_adapter({"apigatewayv2": gw})

        result = adapter.execute(
            "aws.apigatewayv2.list_integrations",
            {"api_id": "a1b2c3", "max_results": 10},
            CREDS,
        )

        gw.get_integrations.assert_called_once_with(ApiId="a1b2c3", MaxResults="10")
        assert result["items"][0]["integration_type"] == "AWS_PROXY"

    def test_list_deployments(self):
        gw = MagicMock()
        gw.get_deployments.return_value = {
            "Items": [{"DeploymentId": "d1", "DeploymentStatus": "DEPLOYED"}]
        }
        adapter = make_adapter({"apigatewayv2": gw})

        result = adapter.execute(
            "aws.apigatewayv2.list_deployments", {"api_id": "a1b2c3"}, CREDS
        )

        gw.get_deployments.assert_called_once_with(ApiId="a1b2c3")
        assert result["items"][0]["deployment_status"] == "DEPLOYED"

    def test_create_deployment(self):
        gw = MagicMock()
        gw.create_deployment.return_value = {
            "DeploymentId": "d2",
            "DeploymentStatus": "PENDING",
            "CreatedDate": _dt("2026-01-01T00:00:00"),
        }
        adapter = make_adapter({"apigatewayv2": gw})

        result = adapter.execute(
            "aws.apigatewayv2.create_deployment",
            {"api_id": "a1b2c3", "stage_name": "prod", "description": "release 42"},
            CREDS,
        )

        gw.create_deployment.assert_called_once_with(
            ApiId="a1b2c3", StageName="prod", Description="release 42"
        )
        assert result["deployment"]["deployment_id"] == "d2"
        assert result["deployment"]["created_date"] == "2026-01-01T00:00:00"

    def test_delete_api(self):
        gw = MagicMock()
        adapter = make_adapter({"apigatewayv2": gw})

        result = adapter.execute(
            "aws.apigatewayv2.delete_api", {"api_id": "a1b2c3"}, CREDS
        )

        gw.delete_api.assert_called_once_with(ApiId="a1b2c3")
        assert result == {"status": "deleted", "api_id": "a1b2c3"}


# --- AWS Backup ---

BACKUP_ROLE = "arn:aws:iam::123456789012:role/backup"
BACKUP_RES = "arn:aws:ec2:us-west-2:123456789012:volume/vol-1"


class TestBackup:
    def test_list_backup_vaults(self):
        b = MagicMock()
        b.list_backup_vaults.return_value = {
            "BackupVaultList": [
                {"BackupVaultName": "Default", "NumberOfRecoveryPoints": 4}
            ],
            "NextToken": "n2",
        }
        adapter = make_adapter({"backup": b})

        result = adapter.execute(
            "aws.backup.list_backup_vaults", {"max_results": 10}, CREDS
        )

        b.list_backup_vaults.assert_called_once_with(MaxResults=10)
        assert result["backup_vaults"][0]["number_of_recovery_points"] == 4
        assert result["next_token"] == "n2"

    def test_list_backup_plans(self):
        b = MagicMock()
        b.list_backup_plans.return_value = {
            "BackupPlansList": [{"BackupPlanId": "p1", "BackupPlanName": "daily"}]
        }
        adapter = make_adapter({"backup": b})

        result = adapter.execute(
            "aws.backup.list_backup_plans", {"include_deleted": False}, CREDS
        )

        b.list_backup_plans.assert_called_once_with(IncludeDeleted=False)
        assert result["backup_plans"][0]["backup_plan_name"] == "daily"

    def test_list_backup_jobs(self):
        b = MagicMock()
        b.list_backup_jobs.return_value = {
            "BackupJobs": [
                {"BackupJobId": "j1", "State": "FAILED", "StatusMessage": "denied"}
            ]
        }
        adapter = make_adapter({"backup": b})

        result = adapter.execute(
            "aws.backup.list_backup_jobs",
            {"by_state": "FAILED", "by_backup_vault_name": "Default"},
            CREDS,
        )

        b.list_backup_jobs.assert_called_once_with(
            ByState="FAILED", ByBackupVaultName="Default"
        )
        assert result["backup_jobs"][0]["status_message"] == "denied"

    def test_describe_backup_job(self):
        b = MagicMock()
        b.describe_backup_job.return_value = {
            "BackupJobId": "j1",
            "State": "RUNNING",
            "PercentDone": "40.0",
            "CreationDate": _dt("2026-01-01T00:00:00"),
        }
        adapter = make_adapter({"backup": b})

        result = adapter.execute(
            "aws.backup.describe_backup_job", {"backup_job_id": "j1"}, CREDS
        )

        b.describe_backup_job.assert_called_once_with(BackupJobId="j1")
        assert result["backup_job"]["percent_done"] == "40.0"
        assert result["backup_job"]["created_at"] == "2026-01-01T00:00:00"

    def test_start_backup_job(self):
        b = MagicMock()
        b.start_backup_job.return_value = {
            "BackupJobId": "j2",
            "RecoveryPointArn": "rp",
        }
        adapter = make_adapter({"backup": b})

        result = adapter.execute(
            "aws.backup.start_backup_job",
            {
                "backup_vault_name": "Default",
                "resource_arn": BACKUP_RES,
                "iam_role_arn": BACKUP_ROLE,
                "idempotency_token": "pre-migration-1",
                "delete_after_days": 30,
            },
            CREDS,
        )

        b.start_backup_job.assert_called_once_with(
            BackupVaultName="Default",
            ResourceArn=BACKUP_RES,
            IamRoleArn=BACKUP_ROLE,
            IdempotencyToken="pre-migration-1",
            Lifecycle={"DeleteAfterDays": 30},
        )
        assert result["backup_job_id"] == "j2"

    def test_start_backup_job_requires_idempotency_token(self):
        adapter = make_adapter({"backup": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.backup.start_backup_job",
                {
                    "backup_vault_name": "Default",
                    "resource_arn": BACKUP_RES,
                    "iam_role_arn": BACKUP_ROLE,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_stop_backup_job(self):
        b = MagicMock()
        adapter = make_adapter({"backup": b})

        result = adapter.execute(
            "aws.backup.stop_backup_job", {"backup_job_id": "j1"}, CREDS
        )

        b.stop_backup_job.assert_called_once_with(BackupJobId="j1")
        assert result["status"] == "aborting"

    def test_list_recovery_points_by_backup_vault(self):
        b = MagicMock()
        b.list_recovery_points_by_backup_vault.return_value = {
            "RecoveryPoints": [
                {
                    "RecoveryPointArn": "rp",
                    "Status": "COMPLETED",
                    "BackupSizeInBytes": 10,
                }
            ]
        }
        adapter = make_adapter({"backup": b})

        result = adapter.execute(
            "aws.backup.list_recovery_points_by_backup_vault",
            {"backup_vault_name": "Default", "by_resource_arn": BACKUP_RES},
            CREDS,
        )

        b.list_recovery_points_by_backup_vault.assert_called_once_with(
            BackupVaultName="Default", ByResourceArn=BACKUP_RES
        )
        assert result["recovery_points"][0]["status"] == "COMPLETED"


# --- EFS ---

EFS_ID = "fs-0123abcd"


class TestEFS:
    def test_list_file_systems(self):
        efs = MagicMock()
        efs.describe_file_systems.return_value = {
            "FileSystems": [
                {
                    "FileSystemId": EFS_ID,
                    "LifeCycleState": "available",
                    "SizeInBytes": {"Value": 6144},
                    "Tags": [{"Key": "Name", "Value": "shared"}],
                }
            ],
            "NextMarker": "m2",
        }
        adapter = make_adapter({"efs": efs})

        result = adapter.execute("aws.efs.list_file_systems", {"max_items": 500}, CREDS)

        efs.describe_file_systems.assert_called_once_with(MaxItems=100)
        fs = result["file_systems"][0]
        assert fs["size_in_bytes"] == 6144
        assert fs["tags"] == {"Name": "shared"}
        assert result["marker"] == "m2"

    def test_list_mount_targets(self):
        efs = MagicMock()
        efs.describe_mount_targets.return_value = {
            "MountTargets": [
                {
                    "MountTargetId": "fsmt-1",
                    "SubnetId": "subnet-1",
                    "LifeCycleState": "available",
                }
            ]
        }
        adapter = make_adapter({"efs": efs})

        result = adapter.execute(
            "aws.efs.list_mount_targets", {"file_system_id": EFS_ID}, CREDS
        )

        efs.describe_mount_targets.assert_called_once_with(FileSystemId=EFS_ID)
        assert result["mount_targets"][0]["subnet_id"] == "subnet-1"

    def test_list_access_points(self):
        efs = MagicMock()
        efs.describe_access_points.return_value = {
            "AccessPoints": [
                {"AccessPointId": "fsap-1", "RootDirectory": {"Path": "/app"}}
            ]
        }
        adapter = make_adapter({"efs": efs})

        result = adapter.execute(
            "aws.efs.list_access_points",
            {"file_system_id": EFS_ID, "max_results": 5},
            CREDS,
        )

        efs.describe_access_points.assert_called_once_with(
            FileSystemId=EFS_ID, MaxResults=5
        )
        assert result["access_points"][0]["root_directory"] == "/app"

    def test_create_file_system(self):
        efs = MagicMock()
        efs.create_file_system.return_value = {
            "FileSystemId": EFS_ID,
            "LifeCycleState": "creating",
        }
        adapter = make_adapter({"efs": efs})

        result = adapter.execute(
            "aws.efs.create_file_system",
            {
                "creation_token": "shared-1",
                "throughput_mode": "provisioned",
                "provisioned_throughput_in_mibps": 64,
                "encrypted": True,
                "tags": {"Name": "shared"},
            },
            CREDS,
        )

        efs.create_file_system.assert_called_once_with(
            CreationToken="shared-1",
            ThroughputMode="provisioned",
            ProvisionedThroughputInMibps=64.0,
            Encrypted=True,
            Tags=[{"Key": "Name", "Value": "shared"}],
        )
        assert result["file_system"]["lifecycle_state"] == "creating"

    def test_create_file_system_provisioned_needs_throughput(self):
        adapter = make_adapter({"efs": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.efs.create_file_system",
                {"creation_token": "t", "throughput_mode": "provisioned"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_file_system(self):
        efs = MagicMock()
        adapter = make_adapter({"efs": efs})

        result = adapter.execute(
            "aws.efs.delete_file_system", {"file_system_id": EFS_ID}, CREDS
        )

        efs.delete_file_system.assert_called_once_with(FileSystemId=EFS_ID)
        assert result == {"status": "deleting", "file_system_id": EFS_ID}

    def test_delete_file_system_not_found(self):
        efs = MagicMock()
        efs.delete_file_system.side_effect = make_client_error(
            "FileSystemNotFound", status=404
        )
        adapter = make_adapter({"efs": efs})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.efs.delete_file_system", {"file_system_id": EFS_ID}, CREDS
            )
        assert exc.value.code == NOT_FOUND


# --- SQS, Lambda and IAM additions ---

P3_QUEUE = "https://sqs.us-west-2.amazonaws.com/123456789012/jobs"


class TestPolicyAndAttributeWrites:
    def test_sqs_set_queue_attributes_stringifies_values(self):
        sqs = MagicMock()
        adapter = make_adapter({"sqs": sqs})

        result = adapter.execute(
            "aws.sqs.set_queue_attributes",
            {
                "queue_url": P3_QUEUE,
                "attributes": {
                    "VisibilityTimeout": 60,
                    "RedrivePolicy": {
                        "deadLetterTargetArn": "arn:dlq",
                        "maxReceiveCount": 5,
                    },
                },
            },
            CREDS,
        )

        sqs.set_queue_attributes.assert_called_once_with(
            QueueUrl=P3_QUEUE,
            Attributes={
                "VisibilityTimeout": "60",
                "RedrivePolicy": '{"deadLetterTargetArn": "arn:dlq", "maxReceiveCount": 5}',
            },
        )
        assert result["attribute_names"] == ["RedrivePolicy", "VisibilityTimeout"]

    def test_lambda_add_permission(self):
        lam = MagicMock()
        lam.add_permission.return_value = {"Statement": '{"Sid": "s3-invoke"}'}
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.add_permission",
            {
                "function_name": "resize",
                "statement_id": "s3-invoke",
                "principal": "s3.amazonaws.com",
                "source_arn": "arn:aws:s3:::uploads-bucket",
                "source_account": "123456789012",
            },
            CREDS,
        )

        lam.add_permission.assert_called_once_with(
            FunctionName="resize",
            StatementId="s3-invoke",
            Action="lambda:InvokeFunction",
            Principal="s3.amazonaws.com",
            SourceArn="arn:aws:s3:::uploads-bucket",
            SourceAccount="123456789012",
        )
        assert result["statement"] == {"Sid": "s3-invoke"}

    def test_lambda_remove_permission(self):
        lam = MagicMock()
        adapter = make_adapter({"lambda": lam})

        result = adapter.execute(
            "aws.lambda.remove_permission",
            {
                "function_name": "resize",
                "statement_id": "s3-invoke",
                "qualifier": "live",
            },
            CREDS,
        )

        lam.remove_permission.assert_called_once_with(
            FunctionName="resize", StatementId="s3-invoke", Qualifier="live"
        )
        assert result == {"status": "removed", "statement_id": "s3-invoke"}

    def test_iam_get_role_policy_decodes_document(self):
        iam = MagicMock()
        iam.get_role_policy.return_value = {
            "RoleName": "app",
            "PolicyName": "s3-read",
            "PolicyDocument": "%7B%22Version%22%3A%222012-10-17%22%7D",
        }
        adapter = make_adapter({"iam": iam})

        result = adapter.execute(
            "aws.iam.get_role_policy",
            {"role_name": "app", "policy_name": "s3-read"},
            CREDS,
        )

        iam.get_role_policy.assert_called_once_with(
            RoleName="app", PolicyName="s3-read"
        )
        assert result["policy_document"] == {"Version": "2012-10-17"}

    def test_iam_get_role_policy_not_found(self):
        iam = MagicMock()
        iam.get_role_policy.side_effect = make_client_error("NoSuchEntity", status=404)
        adapter = make_adapter({"iam": iam})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.iam.get_role_policy",
                {"role_name": "app", "policy_name": "x"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    def test_iam_put_role_policy(self):
        iam = MagicMock()
        adapter = make_adapter({"iam": iam})
        doc = {"Version": "2012-10-17", "Statement": []}

        result = adapter.execute(
            "aws.iam.put_role_policy",
            {"role_name": "app", "policy_name": "s3-read", "policy_document": doc},
            CREDS,
        )

        iam.put_role_policy.assert_called_once_with(
            RoleName="app", PolicyName="s3-read", PolicyDocument=json.dumps(doc)
        )
        assert result["status"] == "saved"

    def test_iam_delete_role_policy(self):
        iam = MagicMock()
        adapter = make_adapter({"iam": iam})

        result = adapter.execute(
            "aws.iam.delete_role_policy",
            {"role_name": "app", "policy_name": "s3-read"},
            CREDS,
        )

        iam.delete_role_policy.assert_called_once_with(
            RoleName="app", PolicyName="s3-read"
        )
        assert result["status"] == "deleted"


# --- Deploy and batch data operations ---


class TestECSRegisterTaskDefinition:
    def test_register_task_definition_hides_env_values(self):
        ecs = MagicMock()
        ecs.register_task_definition.return_value = {
            "taskDefinition": {
                "taskDefinitionArn": "arn:aws:ecs:us-west-2:123:task-definition/web:8",
                "family": "web",
                "revision": 8,
                "containerDefinitions": [
                    {
                        "name": "app",
                        "image": "repo/app:2",
                        "environment": [{"name": "DB_PASS", "value": "hunter2"}],
                    }
                ],
            }
        }
        adapter = make_adapter({"ecs": ecs})
        containers = [
            {
                "name": "app",
                "image": "repo/app:2",
                "environment": [{"name": "DB_PASS", "value": "hunter2"}],
            }
        ]

        result = adapter.execute(
            "aws.ecs.register_task_definition",
            {
                "family": "web",
                "container_definitions": containers,
                "cpu": 256,
                "memory": "512",
                "network_mode": "awsvpc",
                "requires_compatibilities": ["FARGATE"],
                "execution_role_arn": "arn:aws:iam::123:role/exec",
                "tags": {"team": "web"},
            },
            CREDS,
        )

        ecs.register_task_definition.assert_called_once_with(
            family="web",
            containerDefinitions=containers,
            cpu="256",
            memory="512",
            networkMode="awsvpc",
            requiresCompatibilities=["FARGATE"],
            executionRoleArn="arn:aws:iam::123:role/exec",
            tags=[{"key": "team", "value": "web"}],
        )
        td = result["task_definition"]
        assert td["revision"] == 8
        assert td["containers"][0]["environment_variable_names"] == ["DB_PASS"]
        assert "hunter2" not in json.dumps(result)

    def test_register_task_definition_requires_containers(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.ecs.register_task_definition", {"family": "web"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCloudFormationChangeSets:
    def test_create_change_set(self):
        cfn = MagicMock()
        cfn.create_change_set.return_value = {"Id": "arn:cs-1", "StackId": "arn:st-1"}
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.create_change_set",
            {
                "stack_name": "web",
                "change_set_name": "bump-image",
                "use_previous_template": True,
                "parameters": {"ImageTag": "2"},
                "capabilities": ["CAPABILITY_IAM"],
                "client_token": "tok-1",
            },
            CREDS,
        )

        cfn.create_change_set.assert_called_once_with(
            StackName="web",
            ChangeSetName="bump-image",
            UsePreviousTemplate=True,
            ClientToken="tok-1",
            Parameters=[{"ParameterKey": "ImageTag", "ParameterValue": "2"}],
            Capabilities=["CAPABILITY_IAM"],
        )
        assert result == {
            "status": "accepted",
            "change_set_id": "arn:cs-1",
            "stack_id": "arn:st-1",
        }

    def test_create_change_set_requires_template(self):
        adapter = make_adapter({"cloudformation": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.cloudformation.create_change_set",
                {"stack_name": "web", "change_set_name": "cs"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_change_sets(self):
        cfn = MagicMock()
        cfn.list_change_sets.return_value = {
            "Summaries": [
                {
                    "ChangeSetName": "bump-image",
                    "Status": "CREATE_COMPLETE",
                    "ExecutionStatus": "AVAILABLE",
                }
            ],
            "NextToken": "n2",
        }
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.list_change_sets",
            {"stack_name": "web", "next_token": "n1"},
            CREDS,
        )

        cfn.list_change_sets.assert_called_once_with(StackName="web", NextToken="n1")
        assert result["change_sets"][0]["execution_status"] == "AVAILABLE"
        assert result["next_token"] == "n2"

    def test_describe_change_set(self):
        cfn = MagicMock()
        cfn.describe_change_set.return_value = {
            "ChangeSetName": "bump-image",
            "Status": "CREATE_COMPLETE",
            "ExecutionStatus": "AVAILABLE",
            "Changes": [
                {
                    "Type": "Resource",
                    "ResourceChange": {
                        "Action": "Modify",
                        "LogicalResourceId": "Service",
                        "ResourceType": "AWS::ECS::Service",
                        "Replacement": "False",
                        "Scope": ["Properties"],
                    },
                }
            ],
        }
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.describe_change_set",
            {"change_set_name": "bump-image", "stack_name": "web"},
            CREDS,
        )

        cfn.describe_change_set.assert_called_once_with(
            ChangeSetName="bump-image", StackName="web"
        )
        assert result["changes"][0] == {
            "action": "Modify",
            "logical_resource_id": "Service",
            "physical_resource_id": None,
            "resource_type": "AWS::ECS::Service",
            "replacement": "False",
            "scope": ["Properties"],
        }

    def test_execute_change_set(self):
        cfn = MagicMock()
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.execute_change_set",
            {
                "change_set_name": "bump-image",
                "stack_name": "web",
                "client_request_token": "tok-2",
            },
            CREDS,
        )

        cfn.execute_change_set.assert_called_once_with(
            ChangeSetName="bump-image", ClientRequestToken="tok-2", StackName="web"
        )
        assert result["status"] == "accepted"

    def test_execute_change_set_requires_token(self):
        adapter = make_adapter({"cloudformation": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.cloudformation.execute_change_set",
                {"change_set_name": "bump-image"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_change_set(self):
        cfn = MagicMock()
        adapter = make_adapter({"cloudformation": cfn})

        result = adapter.execute(
            "aws.cloudformation.delete_change_set",
            {"change_set_name": "arn:cs-1"},
            CREDS,
        )

        cfn.delete_change_set.assert_called_once_with(ChangeSetName="arn:cs-1")
        assert result["status"] == "deleted"


class TestRDSCreateDBInstance:
    def test_create_db_instance_uses_managed_password(self):
        rds = MagicMock()
        rds.create_db_instance.return_value = {
            "DBInstance": {
                "DBInstanceIdentifier": "orders",
                "DBInstanceStatus": "creating",
                "Engine": "postgres",
                "MasterUserSecret": {
                    "SecretArn": "arn:aws:secretsmanager:us-west-2:123:secret:rds-1",
                    "SecretStatus": "creating",
                },
            }
        }
        adapter = make_adapter({"rds": rds})

        result = adapter.execute(
            "aws.rds.create_db_instance",
            {
                "db_instance_identifier": "orders",
                "db_instance_class": "db.t3.medium",
                "engine": "postgres",
                "allocated_storage": 20,
                "master_username": "admin",
                "vpc_security_group_ids": ["sg-1"],
                "backup_retention_period": 0,
                "storage_encrypted": True,
                "tags": {"env": "dev"},
            },
            CREDS,
        )

        rds.create_db_instance.assert_called_once_with(
            DBInstanceIdentifier="orders",
            DBInstanceClass="db.t3.medium",
            Engine="postgres",
            MasterUsername="admin",
            ManageMasterUserPassword=True,
            AllocatedStorage=20,
            VpcSecurityGroupIds=["sg-1"],
            BackupRetentionPeriod=0,
            StorageEncrypted=True,
            Tags=[{"Key": "env", "Value": "dev"}],
        )
        assert result["db_instance"]["status"] == "creating"
        assert result["master_user_secret_arn"].endswith("secret:rds-1")

    def test_create_db_instance_requires_engine(self):
        adapter = make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.rds.create_db_instance",
                {"db_instance_identifier": "orders", "db_instance_class": "db.t3"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDynamoDBBatch:
    def test_batch_get_item(self):
        ddb = MagicMock()
        ddb.batch_get_item.return_value = {
            "Responses": {"orders": [{"id": {"S": "1"}}]},
            "UnprocessedKeys": {},
        }
        adapter = make_adapter({"dynamodb": ddb})
        request = {"orders": {"Keys": [{"id": {"S": "1"}}, {"id": {"S": "2"}}]}}

        result = adapter.execute(
            "aws.dynamodb.batch_get_item", {"request_items": request}, CREDS
        )

        ddb.batch_get_item.assert_called_once_with(RequestItems=request)
        assert result["responses"]["orders"][0]["id"] == {"S": "1"}
        assert result["unprocessed_keys"] == {}

    def test_batch_get_item_rejects_over_100_keys(self):
        adapter = make_adapter({"dynamodb": MagicMock()})
        request = {"orders": {"Keys": [{"id": {"S": str(i)}} for i in range(101)]}}
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.dynamodb.batch_get_item", {"request_items": request}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_batch_write_item(self):
        ddb = MagicMock()
        unprocessed = {"orders": [{"DeleteRequest": {"Key": {"id": {"S": "2"}}}}]}
        ddb.batch_write_item.return_value = {"UnprocessedItems": unprocessed}
        adapter = make_adapter({"dynamodb": ddb})
        request = {
            "orders": [
                {"PutRequest": {"Item": {"id": {"S": "1"}}}},
                {"DeleteRequest": {"Key": {"id": {"S": "2"}}}},
            ]
        }

        result = adapter.execute(
            "aws.dynamodb.batch_write_item", {"request_items": request}, CREDS
        )

        ddb.batch_write_item.assert_called_once_with(RequestItems=request)
        assert result["unprocessed_items"] == unprocessed

    def test_batch_write_item_rejects_over_25(self):
        adapter = make_adapter({"dynamodb": MagicMock()})
        request = {"orders": [{"PutRequest": {"Item": {}}}] * 26}
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.dynamodb.batch_write_item", {"request_items": request}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_transact_write_items(self):
        ddb = MagicMock()
        ddb.transact_write_items.return_value = {}
        adapter = make_adapter({"dynamodb": ddb})
        items = [
            {"Put": {"TableName": "orders", "Item": {"id": {"S": "1"}}}},
            {"Delete": {"TableName": "carts", "Key": {"id": {"S": "1"}}}},
        ]

        result = adapter.execute(
            "aws.dynamodb.transact_write_items",
            {"transact_items": items, "client_request_token": "tok-1"},
            CREDS,
        )

        ddb.transact_write_items.assert_called_once_with(
            TransactItems=items, ClientRequestToken="tok-1"
        )
        assert result == {"status": "committed", "count": 2}


class TestSQSBatch:
    def test_send_message_batch(self):
        sqs = MagicMock()
        sqs.send_message_batch.return_value = {
            "Successful": [{"Id": "a", "MessageId": "m-1"}],
            "Failed": [
                {"Id": "b", "Code": "InvalidMessageContents", "SenderFault": True}
            ],
        }
        adapter = make_adapter({"sqs": sqs})

        result = adapter.execute(
            "aws.sqs.send_message_batch",
            {
                "queue_url": QUEUE_URL,
                "entries": [
                    {"id": "a", "message_body": "hi", "delay_seconds": 5},
                    {"id": "b", "message_body": "yo", "message_group_id": "g"},
                ],
            },
            CREDS,
        )

        sqs.send_message_batch.assert_called_once_with(
            QueueUrl=QUEUE_URL,
            Entries=[
                {"Id": "a", "MessageBody": "hi", "DelaySeconds": 5},
                {"Id": "b", "MessageBody": "yo", "MessageGroupId": "g"},
            ],
        )
        assert result["successful"][0]["message_id"] == "m-1"
        assert result["failed"][0] == {
            "id": "b",
            "code": "InvalidMessageContents",
            "message": None,
            "sender_fault": True,
        }

    def test_send_message_batch_rejects_over_10(self):
        adapter = make_adapter({"sqs": MagicMock()})
        entries = [{"id": str(i), "message_body": "x"} for i in range(11)]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.sqs.send_message_batch",
                {"queue_url": QUEUE_URL, "entries": entries},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_message_batch(self):
        sqs = MagicMock()
        sqs.delete_message_batch.return_value = {
            "Successful": [{"Id": "a"}],
            "Failed": [{"Id": "b", "Code": "ReceiptHandleIsInvalid"}],
        }
        adapter = make_adapter({"sqs": sqs})

        result = adapter.execute(
            "aws.sqs.delete_message_batch",
            {
                "queue_url": QUEUE_URL,
                "entries": [
                    {"id": "a", "receipt_handle": "rh-a"},
                    {"id": "b", "receipt_handle": "rh-b"},
                ],
            },
            CREDS,
        )

        sqs.delete_message_batch.assert_called_once_with(
            QueueUrl=QUEUE_URL,
            Entries=[
                {"Id": "a", "ReceiptHandle": "rh-a"},
                {"Id": "b", "ReceiptHandle": "rh-b"},
            ],
        )
        assert result["deleted"] == ["a"]
        assert result["failed"][0]["code"] == "ReceiptHandleIsInvalid"

    def test_delete_message_batch_requires_receipt_handle(self):
        adapter = make_adapter({"sqs": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.sqs.delete_message_batch",
                {"queue_url": QUEUE_URL, "entries": [{"id": "a"}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestLogsWrite:
    def test_create_log_stream(self):
        logs = MagicMock()
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.create_log_stream",
            {"log_group_name": "/svc/app", "log_stream_name": "run-1"},
            CREDS,
        )

        logs.create_log_stream.assert_called_once_with(
            logGroupName="/svc/app", logStreamName="run-1"
        )
        assert result["status"] == "created"

    def test_put_log_events_sorts_by_timestamp(self):
        logs = MagicMock()
        logs.put_log_events.return_value = {
            "rejectedLogEventsInfo": {"tooOldLogEventEndIndex": 0}
        }
        adapter = make_adapter({"logs": logs})

        result = adapter.execute(
            "aws.logs.put_log_events",
            {
                "log_group_name": "/svc/app",
                "log_stream_name": "run-1",
                "events": [
                    {"timestamp": 1700000002000, "message": "second"},
                    {"timestamp": 1700000001000, "message": "first"},
                ],
            },
            CREDS,
        )

        logs.put_log_events.assert_called_once_with(
            logGroupName="/svc/app",
            logStreamName="run-1",
            logEvents=[
                {"timestamp": 1700000001000, "message": "first"},
                {"timestamp": 1700000002000, "message": "second"},
            ],
        )
        assert result["count"] == 2
        assert result["too_old_end_index"] == 0
        assert result["too_new_start_index"] is None

    def test_put_log_events_requires_message(self):
        adapter = make_adapter({"logs": MagicMock()})
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "aws.logs.put_log_events",
                {
                    "log_group_name": "/svc/app",
                    "log_stream_name": "run-1",
                    "events": [{"timestamp": 1}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- helpers ---


def _dt(s: str):
    from datetime import datetime

    return datetime.fromisoformat(s)
