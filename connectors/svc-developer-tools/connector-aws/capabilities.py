"""AWS capability declarations.

Covers STS, S3, EC2, Lambda, IAM, CloudWatch (metrics and Logs), RDS,
Route 53, DynamoDB, SQS, SNS, ECS, CloudFormation, Secrets Manager, KMS,
ECR, Systems Manager, CloudFront, ACM, Elastic Load Balancing v2,
EC2 Auto Scaling, Step Functions, EventBridge, EKS, Cost Explorer,
CloudTrail, Kinesis Data Streams, Athena, CodeBuild, CodePipeline, SES v2,
ElastiCache, API Gateway v2, AWS Backup and EFS.

AWS uses an API-key (access_key_id + secret_access_key) auth flow (FlowAPIKey)
with no OAuth scopes. ``required_scopes`` and ``scope_options`` are left empty
everywhere; the IAM policy on the key and capability-level grants are the
permissioning levers. Every capability that creates, changes, deletes, sends
or launches something is marked ``destructive``.
"""

CAPABILITIES = [
    # --- Identity / Verify ---
    {
        "capability_id": "aws.get_caller_identity",
        "provider": "aws",
        "description": "Return the account, ARN and user ID for the configured credentials (STS GetCallerIdentity)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "aws.sts.get_access_key_info",
        "provider": "aws",
        "description": "Find which AWS account owns an access key ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_key_id": {
                    "type": "string",
                    "description": "Access key ID, such as one from aws.iam.list_access_keys",
                },
            },
            "required": ["access_key_id"],
        },
        "required_scopes": [],
    },
    # --- S3 ---
    {
        "capability_id": "aws.s3.list_buckets",
        "provider": "aws",
        "description": "List all S3 buckets owned by the authenticated account",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "aws.s3.list_objects",
        "provider": "aws",
        "description": "List objects in an S3 bucket with optional prefix filtering",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string", "description": "Bucket name"},
                "prefix": {"type": "string", "description": "Key prefix to filter"},
                "max_keys": {"type": "integer", "minimum": 1, "maximum": 1000},
                "continuation_token": {"type": "string"},
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_object_metadata",
        "provider": "aws",
        "description": "Fetch headers / metadata for an S3 object (HEAD request)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string"},
                "key": {"type": "string"},
            },
            "required": ["bucket", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_object",
        "provider": "aws",
        "destructive": True,
        "description": "Delete an object from an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string"},
                "key": {"type": "string"},
            },
            "required": ["bucket", "key"],
        },
        "required_scopes": [],
    },
    # --- EC2 ---
    {
        "capability_id": "aws.ec2.list_instances",
        "provider": "aws",
        "description": "List EC2 instances in the configured region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_ids": {"type": "array", "items": {"type": "string"}},
                "max_results": {"type": "integer", "minimum": 5, "maximum": 1000},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.describe_instance",
        "provider": "aws",
        "description": "Describe a single EC2 instance",
        "parameter_schema": {
            "type": "object",
            "properties": {"instance_id": {"type": "string"}},
            "required": ["instance_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.start_instance",
        "provider": "aws",
        "destructive": True,
        "description": "Start a stopped EC2 instance",
        "parameter_schema": {
            "type": "object",
            "properties": {"instance_id": {"type": "string"}},
            "required": ["instance_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.stop_instance",
        "provider": "aws",
        "destructive": True,
        "description": "Stop a running EC2 instance",
        "parameter_schema": {
            "type": "object",
            "properties": {"instance_id": {"type": "string"}},
            "required": ["instance_id"],
        },
        "required_scopes": [],
    },
    # --- Lambda ---
    {
        "capability_id": "aws.lambda.list_functions",
        "provider": "aws",
        "description": "List Lambda functions in the configured region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_items": {"type": "integer", "minimum": 1, "maximum": 1000},
                "marker": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.get_function",
        "provider": "aws",
        "description": "Get a Lambda function's configuration and code location",
        "parameter_schema": {
            "type": "object",
            "properties": {"function_name": {"type": "string"}},
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.invoke",
        "provider": "aws",
        "destructive": True,
        "description": "Invoke a Lambda function synchronously or asynchronously",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {"type": "string"},
                "invocation_type": {
                    "type": "string",
                    "enum": ["RequestResponse", "Event", "DryRun"],
                },
                "payload": {
                    "description": "JSON-serializable payload, or a pre-serialized string",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    # --- IAM ---
    {
        "capability_id": "aws.iam.list_users",
        "provider": "aws",
        "description": "List IAM users in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_items": {"type": "integer", "minimum": 1, "maximum": 1000},
                "marker": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_roles",
        "provider": "aws",
        "description": "List IAM roles in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_items": {"type": "integer", "minimum": 1, "maximum": 1000},
                "marker": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    # --- CloudWatch Logs ---
    {
        "capability_id": "aws.logs.list_log_groups",
        "provider": "aws",
        "description": "List CloudWatch log groups, optionally filtered by name prefix",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prefix": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.filter_log_events",
        "provider": "aws",
        "description": "Filter log events across a CloudWatch log group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {"type": "string"},
                "filter_pattern": {"type": "string"},
                "start_time": {"type": "integer", "description": "epoch ms"},
                "end_time": {"type": "integer", "description": "epoch ms"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 10000},
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["log_group_name"],
        },
        "required_scopes": [],
    },
    # --- S3 (extra) ---
    {
        "capability_id": "aws.s3.get_object",
        "provider": "aws",
        "description": "Download an S3 object body (size-capped; base64 if binary)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string", "x-enum-from": "aws.s3.list_buckets"},
                "key": {"type": "string"},
                "range": {"type": "string"},
                "as": {"type": "string", "enum": ["text", "base64"]},
            },
            "required": ["bucket", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.put_object",
        "provider": "aws",
        "description": "Upload an object to S3. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string", "x-enum-from": "aws.s3.list_buckets"},
                "key": {"type": "string"},
                "content": {
                    "type": "string",
                    "description": "Body content; base64-encoded if binary",
                },
                "content_encoding": {"type": "string"},
                "content_type": {"type": "string"},
                "metadata": {"type": "object"},
            },
            "required": ["bucket", "key", "content"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.create_bucket",
        "provider": "aws",
        "description": "Create a new S3 bucket. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string"},
                "region": {"type": "string"},
                "acl": {"type": "string"},
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_bucket",
        "provider": "aws",
        "description": "Delete an empty S3 bucket. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {"type": "string", "x-enum-from": "aws.s3.list_buckets"},
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    # --- EC2 (extra) ---
    {
        "capability_id": "aws.ec2.reboot_instance",
        "provider": "aws",
        "description": "Reboot an EC2 instance. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_id": {
                    "type": "string",
                    "x-enum-from": "aws.ec2.list_instances",
                },
            },
            "required": ["instance_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.terminate_instance",
        "provider": "aws",
        "description": "Terminate an EC2 instance permanently. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_id": {
                    "type": "string",
                    "x-enum-from": "aws.ec2.list_instances",
                },
            },
            "required": ["instance_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_security_groups",
        "provider": "aws",
        "description": "List EC2 security groups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_ids": {"type": "array", "items": {"type": "string"}},
                "filters": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "boto3 Filters list",
                },
                "max_results": {"type": "integer", "minimum": 5, "maximum": 1000},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_volumes",
        "provider": "aws",
        "description": "List EBS volumes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "volume_ids": {"type": "array", "items": {"type": "string"}},
                "filters": {"type": "array", "items": {"type": "object"}},
                "max_results": {"type": "integer", "minimum": 5, "maximum": 1000},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.create_snapshot",
        "provider": "aws",
        "description": "Create an EBS snapshot of a volume. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string", "x-enum-from": "aws.ec2.list_volumes"},
                "description": {"type": "string"},
            },
            "required": ["volume_id"],
        },
        "required_scopes": [],
    },
    # --- Lambda (extra) ---
    {
        "capability_id": "aws.lambda.update_function_code",
        "provider": "aws",
        "description": "Update a Lambda function's code (zip or S3). Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "zip_file": {
                    "type": "string",
                    "description": "Base64-encoded zip bytes",
                },
                "s3_bucket": {"type": "string"},
                "s3_key": {"type": "string"},
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    # --- RDS ---
    {
        "capability_id": "aws.rds.describe_db_instances",
        "provider": "aws",
        "description": "List RDS DB instances",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {"type": "string"},
                "max_records": {"type": "integer", "minimum": 20, "maximum": 100},
                "marker": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.start_db_instance",
        "provider": "aws",
        "description": "Start a stopped RDS instance. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "x-enum-from": "aws.rds.describe_db_instances",
                },
            },
            "required": ["db_instance_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.stop_db_instance",
        "provider": "aws",
        "description": "Stop a running RDS instance. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "x-enum-from": "aws.rds.describe_db_instances",
                },
            },
            "required": ["db_instance_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.create_db_snapshot",
        "provider": "aws",
        "description": "Take a snapshot of an RDS instance. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "x-enum-from": "aws.rds.describe_db_instances",
                },
                "db_snapshot_identifier": {"type": "string"},
            },
            "required": [
                "db_instance_identifier",
                "db_snapshot_identifier",
            ],
        },
        "required_scopes": [],
    },
    # --- CloudWatch ---
    {
        "capability_id": "aws.cloudwatch.get_metric_statistics",
        "provider": "aws",
        "description": "Fetch a CloudWatch metric statistic series",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "namespace": {"type": "string"},
                "metric_name": {"type": "string"},
                "start_time": {
                    "type": "string",
                    "description": "ISO 8601 start time",
                },
                "end_time": {"type": "string", "description": "ISO 8601 end time"},
                "period": {"type": "integer", "minimum": 1},
                "statistics": {"type": "array", "items": {"type": "string"}},
                "dimensions": {"type": "array", "items": {"type": "object"}},
            },
            "required": [
                "namespace",
                "metric_name",
                "start_time",
                "end_time",
                "period",
                "statistics",
            ],
        },
        "required_scopes": [],
    },
    # --- Route53 ---
    {
        "capability_id": "aws.route53.list_hosted_zones",
        "provider": "aws",
        "description": "List Route53 hosted zones",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_items": {"type": "integer", "minimum": 1, "maximum": 100},
                "marker": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.list_resource_record_sets",
        "provider": "aws",
        "description": "List DNS records in a Route53 hosted zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hosted_zone_id": {
                    "type": "string",
                    "x-enum-from": "aws.route53.list_hosted_zones",
                },
                "start_record_name": {"type": "string"},
                "start_record_type": {"type": "string"},
                "start_record_identifier": {
                    "type": "string",
                    "description": "next_record_identifier from the previous page",
                },
                "max_items": {"type": "integer", "minimum": 1, "maximum": 100},
            },
            "required": ["hosted_zone_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.change_resource_record_sets",
        "provider": "aws",
        "description": "Apply a Route53 DNS changeset (CREATE/UPSERT/DELETE). Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hosted_zone_id": {
                    "type": "string",
                    "x-enum-from": "aws.route53.list_hosted_zones",
                },
                "changes": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "ChangeBatch.Changes payload per boto3",
                },
            },
            "required": ["hosted_zone_id", "changes"],
        },
        "required_scopes": [],
    },
    # --- S3 (bucket configuration and batch) ---
    {
        "capability_id": "aws.s3.copy_object",
        "provider": "aws",
        "description": "Copy an S3 object to a new bucket or key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_bucket": {
                    "type": "string",
                    "description": "Bucket to copy from, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "source_key": {
                    "type": "string",
                    "description": "Key to copy, from aws.s3.list_objects",
                },
                "source_version_id": {
                    "type": "string",
                    "description": "Version to copy, from aws.s3.list_object_versions",
                },
                "bucket": {
                    "type": "string",
                    "description": "Destination bucket, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "key": {"type": "string", "description": "Destination object key"},
                "storage_class": {
                    "type": "string",
                    "description": "Storage class for the copy, such as STANDARD_IA",
                },
                "metadata": {
                    "type": "object",
                    "description": "Replacement user metadata; omit to keep the source metadata",
                },
                "content_type": {
                    "type": "string",
                    "description": "Content-Type for the copy; omit to keep the source type",
                },
            },
            "required": ["source_bucket", "source_key", "bucket", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_objects",
        "provider": "aws",
        "description": "Delete up to 1000 objects from an S3 bucket in one request",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 1000,
                    "description": "Object keys to delete, from aws.s3.list_objects",
                },
            },
            "required": ["bucket", "keys"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.list_object_versions",
        "provider": "aws",
        "description": "List object versions and delete markers in a versioned S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "prefix": {
                    "type": "string",
                    "description": "Only list keys with this prefix",
                },
                "max_keys": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum versions to return",
                },
                "key_marker": {
                    "type": "string",
                    "description": "next_key_marker from the previous page",
                },
                "version_id_marker": {
                    "type": "string",
                    "description": "next_version_id_marker from the previous page",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_bucket_location",
        "provider": "aws",
        "description": "Get the AWS region an S3 bucket lives in",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_bucket_versioning",
        "provider": "aws",
        "description": "Get the versioning status of an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.put_bucket_versioning",
        "provider": "aws",
        "description": "Enable or suspend versioning on an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "status": {
                    "type": "string",
                    "enum": ["Enabled", "Suspended"],
                    "description": "New versioning state",
                },
            },
            "required": ["bucket", "status"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_bucket_tagging",
        "provider": "aws",
        "description": "Get the tags on an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.put_bucket_tagging",
        "provider": "aws",
        "description": "Replace all tags on an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map that replaces the current tag set",
                },
            },
            "required": ["bucket", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_bucket_tagging",
        "provider": "aws",
        "description": "Remove all tags from an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_bucket_policy",
        "provider": "aws",
        "description": "Get the bucket policy document attached to an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.put_bucket_policy",
        "provider": "aws",
        "description": "Replace the bucket policy on an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "policy": {
                    "type": ["object", "string"],
                    "description": "IAM policy document as JSON object or JSON string",
                },
            },
            "required": ["bucket", "policy"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_bucket_policy",
        "provider": "aws",
        "description": "Remove the bucket policy from an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_bucket_lifecycle",
        "provider": "aws",
        "description": "Get the lifecycle rules configured on an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.put_bucket_lifecycle",
        "provider": "aws",
        "description": "Replace the lifecycle rules on an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "rules": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Lifecycle Rules list in the S3 API shape",
                },
            },
            "required": ["bucket", "rules"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_bucket_lifecycle",
        "provider": "aws",
        "description": "Remove all lifecycle rules from an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_bucket_encryption",
        "provider": "aws",
        "description": "Get the default server-side encryption settings of an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_public_access_block",
        "provider": "aws",
        "description": "Get the public access block settings of an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.put_public_access_block",
        "provider": "aws",
        "description": "Set the public access block on an S3 bucket; every flag defaults to true",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "block_public_acls": {
                    "type": "boolean",
                    "description": "Reject requests that add public ACLs",
                },
                "ignore_public_acls": {
                    "type": "boolean",
                    "description": "Ignore public ACLs already on the bucket and objects",
                },
                "block_public_policy": {
                    "type": "boolean",
                    "description": "Reject bucket policies that grant public access",
                },
                "restrict_public_buckets": {
                    "type": "boolean",
                    "description": "Limit access to buckets with public policies to AWS principals",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_public_access_block",
        "provider": "aws",
        "description": "Remove the public access block from an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_bucket_cors",
        "provider": "aws",
        "description": "Get the CORS rules configured on an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.put_bucket_cors",
        "provider": "aws",
        "description": "Replace the CORS rules on an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "cors_rules": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "CORSRules list in the S3 API shape",
                },
            },
            "required": ["bucket", "cors_rules"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_bucket_cors",
        "provider": "aws",
        "description": "Remove all CORS rules from an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.get_object_tagging",
        "provider": "aws",
        "description": "Get the tags on an S3 object",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "key": {
                    "type": "string",
                    "description": "Object key, from aws.s3.list_objects",
                },
                "version_id": {
                    "type": "string",
                    "description": "Object version, from aws.s3.list_object_versions",
                },
            },
            "required": ["bucket", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.put_object_tagging",
        "provider": "aws",
        "description": "Replace all tags on an S3 object",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "key": {
                    "type": "string",
                    "description": "Object key, from aws.s3.list_objects",
                },
                "version_id": {
                    "type": "string",
                    "description": "Object version, from aws.s3.list_object_versions",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map that replaces the current tag set",
                },
            },
            "required": ["bucket", "key", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.delete_object_tagging",
        "provider": "aws",
        "description": "Remove all tags from an S3 object",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "key": {
                    "type": "string",
                    "description": "Object key, from aws.s3.list_objects",
                },
                "version_id": {
                    "type": "string",
                    "description": "Object version, from aws.s3.list_object_versions",
                },
            },
            "required": ["bucket", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.list_multipart_uploads",
        "provider": "aws",
        "description": "List in-progress multipart uploads in an S3 bucket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "prefix": {
                    "type": "string",
                    "description": "Only list keys with this prefix",
                },
                "max_uploads": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum uploads to return",
                },
                "key_marker": {
                    "type": "string",
                    "description": "next_key_marker from the previous page",
                },
                "upload_id_marker": {
                    "type": "string",
                    "description": "next_upload_id_marker from the previous page",
                },
            },
            "required": ["bucket"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.s3.abort_multipart_upload",
        "provider": "aws",
        "description": "Abort an in-progress multipart upload and discard its parts",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket": {
                    "type": "string",
                    "description": "Bucket name, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "key": {
                    "type": "string",
                    "description": "Object key of the upload, from aws.s3.list_multipart_uploads",
                },
                "upload_id": {
                    "type": "string",
                    "description": "Upload ID, from aws.s3.list_multipart_uploads",
                },
            },
            "required": ["bucket", "key", "upload_id"],
        },
        "required_scopes": [],
    },
    # --- EC2 (inventory, networking, volumes, images) ---
    {
        "capability_id": "aws.ec2.list_images",
        "provider": "aws",
        "description": "List AMIs; defaults to images owned by this account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "owners": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Owner account IDs or aliases such as self or amazon; defaults to self",
                },
                "image_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "AMI IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_vpcs",
        "provider": "aws",
        "description": "List VPCs in the configured region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vpc_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "VPC IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_subnets",
        "provider": "aws",
        "description": "List subnets in the configured region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subnet_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Subnet IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_key_pairs",
        "provider": "aws",
        "description": "List EC2 key pairs (public metadata only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Key pair names to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_snapshots",
        "provider": "aws",
        "description": "List EBS snapshots; defaults to snapshots owned by this account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "owner_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Owner account IDs or self; defaults to self",
                },
                "snapshot_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Snapshot IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_addresses",
        "provider": "aws",
        "description": "List Elastic IP addresses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allocation_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Allocation IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_regions",
        "provider": "aws",
        "description": "List AWS regions enabled for the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "all_regions": {
                    "type": "boolean",
                    "description": "Include regions not enabled for the account",
                }
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_availability_zones",
        "provider": "aws",
        "description": "List availability zones in the configured region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "all_availability_zones": {
                    "type": "boolean",
                    "description": "Include Local Zones and Wavelength Zones",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_route_tables",
        "provider": "aws",
        "description": "List VPC route tables",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "route_table_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Route table IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_internet_gateways",
        "provider": "aws",
        "description": "List internet gateways",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "internet_gateway_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Internet gateway IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_nat_gateways",
        "provider": "aws",
        "description": "List NAT gateways",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "nat_gateway_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "NAT gateway IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_network_interfaces",
        "provider": "aws",
        "description": "List elastic network interfaces",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_interface_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Network interface IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_launch_templates",
        "provider": "aws",
        "description": "List EC2 launch templates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "launch_template_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Launch template IDs to describe",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_instance_status",
        "provider": "aws",
        "description": "List instance state and status check results",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Instance IDs, from aws.ec2.list_instances",
                },
                "include_all_instances": {
                    "type": "boolean",
                    "description": "Include instances that are not running",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.list_instance_types",
        "provider": "aws",
        "description": "List EC2 instance types with CPU, memory and network specs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Instance type names to describe, such as t3.micro",
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Name", "Values"],
                    },
                    "description": "EC2 filters as Name and Values objects, such as tag:Name",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.get_console_output",
        "provider": "aws",
        "description": "Get the serial console output of an EC2 instance",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_id": {
                    "type": "string",
                    "description": "Instance ID, from aws.ec2.list_instances",
                    "x-enum-from": "aws.ec2.list_instances",
                },
                "latest": {
                    "type": "boolean",
                    "description": "Return the most recent output on Nitro instances",
                },
            },
            "required": ["instance_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.run_instances",
        "provider": "aws",
        "description": "Launch one or more EC2 instances from an AMI",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "image_id": {
                    "type": "string",
                    "description": "AMI ID, from aws.ec2.list_images",
                    "x-enum-from": "aws.ec2.list_images",
                },
                "instance_type": {
                    "type": "string",
                    "description": "Instance type, such as t3.micro, from aws.ec2.list_instance_types",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Number of instances to launch",
                },
                "key_name": {
                    "type": "string",
                    "description": "Key pair name, from aws.ec2.list_key_pairs",
                    "x-enum-from": "aws.ec2.list_key_pairs",
                },
                "security_group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Security group IDs, from aws.ec2.list_security_groups",
                },
                "subnet_id": {
                    "type": "string",
                    "description": "Subnet ID, from aws.ec2.list_subnets",
                    "x-enum-from": "aws.ec2.list_subnets",
                },
                "user_data": {
                    "type": "string",
                    "description": "Plain-text user data script; boto3 base64-encodes it",
                },
                "iam_instance_profile_name": {
                    "type": "string",
                    "description": "Instance profile name, from aws.iam.list_instance_profiles",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tags applied to the new instances",
                },
                "client_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry without launching twice",
                },
            },
            "required": ["image_id", "instance_type", "client_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.create_tags",
        "provider": "aws",
        "description": "Add or overwrite tags on EC2 resources",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "IDs of instances, volumes, snapshots or other EC2 resources",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["resource_ids", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.delete_tags",
        "provider": "aws",
        "description": "Remove tags from EC2 resources",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "IDs of instances, volumes, snapshots or other EC2 resources",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["resource_ids", "tag_keys"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.create_security_group",
        "provider": "aws",
        "description": "Create a security group in a VPC",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_name": {
                    "type": "string",
                    "description": "Name for the new security group",
                },
                "description": {
                    "type": "string",
                    "description": "Description shown in the console",
                },
                "vpc_id": {
                    "type": "string",
                    "description": "VPC ID, from aws.ec2.list_vpcs",
                    "x-enum-from": "aws.ec2.list_vpcs",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["group_name", "description"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.delete_security_group",
        "provider": "aws",
        "description": "Delete a security group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "string",
                    "description": "Security group ID, from aws.ec2.list_security_groups",
                    "x-enum-from": "aws.ec2.list_security_groups",
                }
            },
            "required": ["group_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.authorize_security_group_ingress",
        "provider": "aws",
        "description": "Add inbound rules to a security group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "string",
                    "description": "Security group ID, from aws.ec2.list_security_groups",
                    "x-enum-from": "aws.ec2.list_security_groups",
                },
                "ip_permissions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "IpPermissions list in the EC2 API shape (IpProtocol, FromPort, ToPort, IpRanges)",
                },
            },
            "required": ["group_id", "ip_permissions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.revoke_security_group_ingress",
        "provider": "aws",
        "description": "Remove inbound rules from a security group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "string",
                    "description": "Security group ID, from aws.ec2.list_security_groups",
                    "x-enum-from": "aws.ec2.list_security_groups",
                },
                "ip_permissions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "IpPermissions list in the EC2 API shape (IpProtocol, FromPort, ToPort, IpRanges)",
                },
            },
            "required": ["group_id", "ip_permissions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.authorize_security_group_egress",
        "provider": "aws",
        "description": "Add outbound rules to a security group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "string",
                    "description": "Security group ID, from aws.ec2.list_security_groups",
                    "x-enum-from": "aws.ec2.list_security_groups",
                },
                "ip_permissions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "IpPermissions list in the EC2 API shape (IpProtocol, FromPort, ToPort, IpRanges)",
                },
            },
            "required": ["group_id", "ip_permissions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.revoke_security_group_egress",
        "provider": "aws",
        "description": "Remove outbound rules from a security group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "string",
                    "description": "Security group ID, from aws.ec2.list_security_groups",
                    "x-enum-from": "aws.ec2.list_security_groups",
                },
                "ip_permissions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "IpPermissions list in the EC2 API shape (IpProtocol, FromPort, ToPort, IpRanges)",
                },
            },
            "required": ["group_id", "ip_permissions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.create_volume",
        "provider": "aws",
        "description": "Create an EBS volume",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "availability_zone": {
                    "type": "string",
                    "description": "Zone name, from aws.ec2.list_availability_zones",
                },
                "size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 65536,
                    "description": "Size in GiB",
                },
                "volume_type": {
                    "type": "string",
                    "description": "EBS storage type; gp3 is the general purpose default",
                    "enum": ["gp2", "gp3", "io1", "io2", "st1", "sc1", "standard"],
                },
                "snapshot_id": {
                    "type": "string",
                    "description": "Snapshot ID, from aws.ec2.list_snapshots",
                    "x-enum-from": "aws.ec2.list_snapshots",
                },
                "iops": {
                    "type": "integer",
                    "minimum": 100,
                    "description": "Provisioned IOPS for gp3, io1 and io2",
                },
                "encrypted": {"type": "boolean", "description": "Encrypt the volume"},
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
                "client_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry without creating twice",
                },
            },
            "required": ["availability_zone"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.delete_volume",
        "provider": "aws",
        "description": "Delete an unattached EBS volume",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "volume_id": {
                    "type": "string",
                    "description": "Volume ID, from aws.ec2.list_volumes",
                    "x-enum-from": "aws.ec2.list_volumes",
                }
            },
            "required": ["volume_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.attach_volume",
        "provider": "aws",
        "description": "Attach an EBS volume to an instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "volume_id": {
                    "type": "string",
                    "description": "Volume ID, from aws.ec2.list_volumes",
                    "x-enum-from": "aws.ec2.list_volumes",
                },
                "instance_id": {
                    "type": "string",
                    "description": "Instance ID, from aws.ec2.list_instances",
                    "x-enum-from": "aws.ec2.list_instances",
                },
                "device": {
                    "type": "string",
                    "description": "Device name exposed to the instance, such as /dev/sdf",
                },
            },
            "required": ["volume_id", "instance_id", "device"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.detach_volume",
        "provider": "aws",
        "description": "Detach an EBS volume from its instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "volume_id": {
                    "type": "string",
                    "description": "Volume ID, from aws.ec2.list_volumes",
                    "x-enum-from": "aws.ec2.list_volumes",
                },
                "force": {
                    "type": "boolean",
                    "description": "Force detachment if a graceful detach fails",
                },
            },
            "required": ["volume_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.delete_snapshot",
        "provider": "aws",
        "description": "Delete an EBS snapshot",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "snapshot_id": {
                    "type": "string",
                    "description": "Snapshot ID, from aws.ec2.list_snapshots",
                    "x-enum-from": "aws.ec2.list_snapshots",
                }
            },
            "required": ["snapshot_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.allocate_address",
        "provider": "aws",
        "description": "Allocate a new Elastic IP address in the VPC scope",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                }
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.release_address",
        "provider": "aws",
        "description": "Release an Elastic IP address",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allocation_id": {
                    "type": "string",
                    "description": "Allocation ID, from aws.ec2.list_addresses",
                    "x-enum-from": "aws.ec2.list_addresses",
                }
            },
            "required": ["allocation_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.associate_address",
        "provider": "aws",
        "description": "Associate an Elastic IP with an instance or network interface",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allocation_id": {
                    "type": "string",
                    "description": "Allocation ID, from aws.ec2.list_addresses",
                    "x-enum-from": "aws.ec2.list_addresses",
                },
                "instance_id": {
                    "type": "string",
                    "description": "Instance ID, from aws.ec2.list_instances",
                    "x-enum-from": "aws.ec2.list_instances",
                },
                "network_interface_id": {
                    "type": "string",
                    "description": "Network interface ID, from aws.ec2.list_network_interfaces",
                    "x-enum-from": "aws.ec2.list_network_interfaces",
                },
                "allow_reassociation": {
                    "type": "boolean",
                    "description": "Move the address even if it is already associated",
                },
            },
            "required": ["allocation_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.disassociate_address",
        "provider": "aws",
        "description": "Disassociate an Elastic IP from its instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "association_id": {
                    "type": "string",
                    "description": "Association ID, from aws.ec2.list_addresses",
                }
            },
            "required": ["association_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.import_key_pair",
        "provider": "aws",
        "description": "Import an existing public key as an EC2 key pair",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_name": {"type": "string", "description": "Name for the key pair"},
                "public_key_material": {
                    "type": "string",
                    "description": "OpenSSH public key text, such as ssh-ed25519 AAAA...",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["key_name", "public_key_material"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.delete_key_pair",
        "provider": "aws",
        "description": "Delete an EC2 key pair",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_name": {
                    "type": "string",
                    "description": "Key pair name, from aws.ec2.list_key_pairs",
                    "x-enum-from": "aws.ec2.list_key_pairs",
                }
            },
            "required": ["key_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.create_image",
        "provider": "aws",
        "description": "Create an AMI from an EC2 instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_id": {
                    "type": "string",
                    "description": "Instance ID, from aws.ec2.list_instances",
                    "x-enum-from": "aws.ec2.list_instances",
                },
                "name": {"type": "string", "description": "Name for the new AMI"},
                "description": {
                    "type": "string",
                    "description": "Description for the new AMI",
                },
                "no_reboot": {
                    "type": "boolean",
                    "description": "Skip the instance reboot before imaging",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["instance_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.deregister_image",
        "provider": "aws",
        "description": "Deregister an AMI so it can no longer launch instances",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "image_id": {
                    "type": "string",
                    "description": "AMI ID, from aws.ec2.list_images",
                    "x-enum-from": "aws.ec2.list_images",
                }
            },
            "required": ["image_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ec2.modify_instance_type",
        "provider": "aws",
        "description": "Change the instance type of a stopped EC2 instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_id": {
                    "type": "string",
                    "description": "Instance ID, from aws.ec2.list_instances",
                    "x-enum-from": "aws.ec2.list_instances",
                },
                "instance_type": {
                    "type": "string",
                    "description": "New instance type, such as t3.large",
                },
            },
            "required": ["instance_id", "instance_type"],
        },
        "required_scopes": [],
    },
    # --- Lambda (configuration, versions, aliases, concurrency) ---
    {
        "capability_id": "aws.lambda.get_function_configuration",
        "provider": "aws",
        "description": "Get a Lambda function's settings; env var names only, values withheld",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "qualifier": {
                    "type": "string",
                    "description": "Version number or alias name; defaults to $LATEST",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.update_function_configuration",
        "provider": "aws",
        "description": "Update a Lambda function's memory, timeout, handler, runtime, role or env vars",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "memory_size": {
                    "type": "integer",
                    "minimum": 128,
                    "maximum": 10240,
                    "description": "Memory in MB",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 900,
                    "description": "Timeout in seconds",
                },
                "handler": {
                    "type": "string",
                    "description": "Handler entry point, such as app.handler",
                },
                "runtime": {
                    "type": "string",
                    "description": "Runtime identifier, such as python3.12",
                },
                "role": {
                    "type": "string",
                    "description": "Execution role ARN, from aws.iam.list_roles",
                },
                "description": {
                    "type": "string",
                    "description": "Function description",
                },
                "environment": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Environment variables; replaces the whole set on the function",
                },
                "layers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Layer version ARNs, from aws.lambda.list_layers",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.create_function",
        "provider": "aws",
        "description": "Create a Lambda function from a zip, an S3 object or a container image",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Name for the new function",
                },
                "role": {
                    "type": "string",
                    "description": "Execution role ARN, from aws.iam.list_roles",
                },
                "runtime": {
                    "type": "string",
                    "description": "Runtime identifier for zip packages, such as python3.12",
                },
                "handler": {
                    "type": "string",
                    "description": "Handler entry point for zip packages, such as app.handler",
                },
                "zip_file": {
                    "type": "string",
                    "description": "Base64-encoded deployment zip",
                },
                "s3_bucket": {
                    "type": "string",
                    "description": "Bucket holding the deployment zip, from aws.s3.list_buckets",
                },
                "s3_key": {
                    "type": "string",
                    "description": "Key of the deployment zip, from aws.s3.list_objects",
                },
                "image_uri": {
                    "type": "string",
                    "description": "ECR image URI for container functions",
                },
                "memory_size": {
                    "type": "integer",
                    "minimum": 128,
                    "maximum": 10240,
                    "description": "Memory in MB",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 900,
                    "description": "Timeout in seconds",
                },
                "description": {
                    "type": "string",
                    "description": "Function description",
                },
                "environment": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Environment variables for the function",
                },
                "architectures": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Instruction set: x86_64 or arm64",
                    "maxItems": 1,
                },
                "publish": {
                    "type": "boolean",
                    "description": "Publish version 1 on create",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["function_name", "role"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.delete_function",
        "provider": "aws",
        "description": "Delete a Lambda function, or one version when qualifier is set",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "qualifier": {
                    "type": "string",
                    "description": "Version number to delete; omit to delete the function",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.publish_version",
        "provider": "aws",
        "description": "Publish the current code and settings of a Lambda function as a new version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "description": {"type": "string", "description": "Version description"},
                "code_sha256": {
                    "type": "string",
                    "description": "Only publish if the code hash matches this value",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.list_versions_by_function",
        "provider": "aws",
        "description": "List published versions of a Lambda function",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum items per page",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.list_aliases",
        "provider": "aws",
        "description": "List aliases of a Lambda function",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "function_version": {
                    "type": "string",
                    "description": "Only aliases pointing to this version",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum items per page",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.create_alias",
        "provider": "aws",
        "description": "Create an alias that points to a Lambda function version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "name": {"type": "string", "description": "Alias name, such as prod"},
                "function_version": {
                    "type": "string",
                    "description": "Version the alias points to, from aws.lambda.list_versions_by_function",
                },
                "description": {"type": "string", "description": "Alias description"},
            },
            "required": ["function_name", "name", "function_version"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.update_alias",
        "provider": "aws",
        "description": "Point a Lambda alias at a different version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "name": {
                    "type": "string",
                    "description": "Alias name, from aws.lambda.list_aliases",
                },
                "function_version": {
                    "type": "string",
                    "description": "Version the alias points to, from aws.lambda.list_versions_by_function",
                },
                "description": {"type": "string", "description": "Alias description"},
            },
            "required": ["function_name", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.delete_alias",
        "provider": "aws",
        "description": "Delete a Lambda alias",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "name": {
                    "type": "string",
                    "description": "Alias name, from aws.lambda.list_aliases",
                },
            },
            "required": ["function_name", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.list_event_source_mappings",
        "provider": "aws",
        "description": "List event source mappings such as SQS, Kinesis or DynamoDB triggers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "event_source_arn": {
                    "type": "string",
                    "description": "Only mappings for this source ARN",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum items per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.put_function_concurrency",
        "provider": "aws",
        "description": "Set reserved concurrency for a Lambda function",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "reserved_concurrent_executions": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Reserved concurrent executions; 0 throttles the function",
                },
            },
            "required": ["function_name", "reserved_concurrent_executions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.delete_function_concurrency",
        "provider": "aws",
        "description": "Remove reserved concurrency from a Lambda function",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                }
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.get_policy",
        "provider": "aws",
        "description": "Get the resource-based policy of a Lambda function",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "qualifier": {
                    "type": "string",
                    "description": "Version number or alias name; defaults to $LATEST",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.list_layers",
        "provider": "aws",
        "description": "List Lambda layers and their latest version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "compatible_runtime": {
                    "type": "string",
                    "description": "Only layers compatible with this runtime, such as python3.12",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum items per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.list_tags",
        "provider": "aws",
        "description": "List tags on a Lambda function",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_arn": {
                    "type": "string",
                    "description": "Function ARN, from aws.lambda.list_functions or aws.lambda.get_function",
                }
            },
            "required": ["function_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.tag_resource",
        "provider": "aws",
        "description": "Add or overwrite tags on a Lambda function",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_arn": {
                    "type": "string",
                    "description": "Function ARN, from aws.lambda.list_functions or aws.lambda.get_function",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["function_arn", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.untag_resource",
        "provider": "aws",
        "description": "Remove tags from a Lambda function",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_arn": {
                    "type": "string",
                    "description": "Function ARN, from aws.lambda.list_functions or aws.lambda.get_function",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["function_arn", "tag_keys"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.list_function_url_configs",
        "provider": "aws",
        "description": "List function URLs configured for a Lambda function",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum items per page",
                },
            },
            "required": ["function_name"],
        },
        "required_scopes": [],
    },
    # --- IAM (identities, policies, access keys) ---
    {
        "capability_id": "aws.iam.get_user",
        "provider": "aws",
        "description": "Get an IAM user; defaults to the user that owns the credentials",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                }
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.get_role",
        "provider": "aws",
        "description": "Get an IAM role including its trust policy",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                }
            },
            "required": ["role_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_groups",
        "provider": "aws",
        "description": "List IAM groups in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path_prefix": {
                    "type": "string",
                    "description": "Only groups under this path, such as /admins/",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_policies",
        "provider": "aws",
        "description": "List IAM managed policies; defaults to customer managed policies",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "string",
                    "description": "Which policies to list",
                    "enum": ["All", "AWS", "Local"],
                },
                "only_attached": {
                    "type": "boolean",
                    "description": "Only policies attached to a user, group or role",
                },
                "path_prefix": {
                    "type": "string",
                    "description": "Only policies under this path",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.get_policy",
        "provider": "aws",
        "description": "Get metadata for an IAM managed policy",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_arn": {
                    "type": "string",
                    "description": "Managed policy ARN, from aws.iam.list_policies",
                    "x-enum-from": "aws.iam.list_policies",
                }
            },
            "required": ["policy_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.get_policy_version",
        "provider": "aws",
        "description": "Get the document of an IAM managed policy version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_arn": {
                    "type": "string",
                    "description": "Managed policy ARN, from aws.iam.list_policies",
                    "x-enum-from": "aws.iam.list_policies",
                },
                "version_id": {
                    "type": "string",
                    "description": "Version ID such as v3; defaults to the policy's default version",
                },
            },
            "required": ["policy_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_attached_user_policies",
        "provider": "aws",
        "description": "List managed policies attached to an IAM user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
            "required": ["user_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_attached_role_policies",
        "provider": "aws",
        "description": "List managed policies attached to an IAM role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
            "required": ["role_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_user_policies",
        "provider": "aws",
        "description": "List inline policy names embedded in an IAM user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
            "required": ["user_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_role_policies",
        "provider": "aws",
        "description": "List inline policy names embedded in an IAM role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
            "required": ["role_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_access_keys",
        "provider": "aws",
        "description": "List access key IDs and status for an IAM user; secrets are never returned",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.get_account_summary",
        "provider": "aws",
        "description": "Get IAM entity counts and quotas for the account",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_mfa_devices",
        "provider": "aws",
        "description": "List MFA devices assigned to an IAM user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_groups_for_user",
        "provider": "aws",
        "description": "List the IAM groups a user belongs to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
            "required": ["user_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.list_instance_profiles",
        "provider": "aws",
        "description": "List IAM instance profiles",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path_prefix": {
                    "type": "string",
                    "description": "Only instance profiles under this path",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.attach_role_policy",
        "provider": "aws",
        "description": "Attach a managed policy to an IAM role",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "policy_arn": {
                    "type": "string",
                    "description": "Managed policy ARN, from aws.iam.list_policies",
                    "x-enum-from": "aws.iam.list_policies",
                },
            },
            "required": ["role_name", "policy_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.detach_role_policy",
        "provider": "aws",
        "description": "Detach a managed policy from an IAM role",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "policy_arn": {
                    "type": "string",
                    "description": "Managed policy ARN, from aws.iam.list_policies",
                    "x-enum-from": "aws.iam.list_policies",
                },
            },
            "required": ["role_name", "policy_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.attach_user_policy",
        "provider": "aws",
        "description": "Attach a managed policy to an IAM user",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "policy_arn": {
                    "type": "string",
                    "description": "Managed policy ARN, from aws.iam.list_policies",
                    "x-enum-from": "aws.iam.list_policies",
                },
            },
            "required": ["user_name", "policy_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.detach_user_policy",
        "provider": "aws",
        "description": "Detach a managed policy from an IAM user",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "policy_arn": {
                    "type": "string",
                    "description": "Managed policy ARN, from aws.iam.list_policies",
                    "x-enum-from": "aws.iam.list_policies",
                },
            },
            "required": ["user_name", "policy_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.create_role",
        "provider": "aws",
        "description": "Create an IAM role with a trust policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {"type": "string", "description": "Name for the new role"},
                "assume_role_policy": {
                    "type": ["object", "string"],
                    "description": "Trust policy naming who may assume the role, as JSON",
                },
                "description": {"type": "string", "description": "Role description"},
                "path": {
                    "type": "string",
                    "description": "Path for the role, such as /service/",
                },
                "max_session_duration": {
                    "type": "integer",
                    "minimum": 3600,
                    "maximum": 43200,
                    "description": "Maximum session length in seconds",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["role_name", "assume_role_policy"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.delete_role",
        "provider": "aws",
        "description": "Delete an IAM role that has no attached policies or instance profiles",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                }
            },
            "required": ["role_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.create_user",
        "provider": "aws",
        "description": "Create an IAM user without console password or access keys",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {"type": "string", "description": "Name for the new user"},
                "path": {"type": "string", "description": "Path for the user"},
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["user_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.delete_user",
        "provider": "aws",
        "description": "Delete an IAM user that has no keys, policies or group memberships",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                }
            },
            "required": ["user_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.add_user_to_group",
        "provider": "aws",
        "description": "Add an IAM user to a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_name": {
                    "type": "string",
                    "description": "IAM group name, from aws.iam.list_groups",
                    "x-enum-from": "aws.iam.list_groups",
                },
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
            },
            "required": ["group_name", "user_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.remove_user_from_group",
        "provider": "aws",
        "description": "Remove an IAM user from a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_name": {
                    "type": "string",
                    "description": "IAM group name, from aws.iam.list_groups",
                    "x-enum-from": "aws.iam.list_groups",
                },
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
            },
            "required": ["group_name", "user_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.update_access_key",
        "provider": "aws",
        "description": "Activate or deactivate an IAM access key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "access_key_id": {
                    "type": "string",
                    "description": "Access key ID, from aws.iam.list_access_keys",
                },
                "status": {
                    "type": "string",
                    "description": "New key status",
                    "enum": ["Active", "Inactive"],
                },
            },
            "required": ["access_key_id", "status"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.delete_access_key",
        "provider": "aws",
        "description": "Delete an IAM access key permanently",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_name": {
                    "type": "string",
                    "description": "IAM user name, from aws.iam.list_users",
                    "x-enum-from": "aws.iam.list_users",
                },
                "access_key_id": {
                    "type": "string",
                    "description": "Access key ID, from aws.iam.list_access_keys",
                },
            },
            "required": ["access_key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.create_policy",
        "provider": "aws",
        "description": "Create a customer managed IAM policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_name": {
                    "type": "string",
                    "description": "Name for the new policy",
                },
                "policy_document": {
                    "type": ["object", "string"],
                    "description": "IAM policy document as JSON object or JSON string",
                },
                "description": {"type": "string", "description": "Policy description"},
                "path": {"type": "string", "description": "Path for the policy"},
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["policy_name", "policy_document"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.delete_policy",
        "provider": "aws",
        "description": "Delete a customer managed IAM policy that is not attached anywhere",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_arn": {
                    "type": "string",
                    "description": "Managed policy ARN, from aws.iam.list_policies",
                    "x-enum-from": "aws.iam.list_policies",
                }
            },
            "required": ["policy_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.update_assume_role_policy",
        "provider": "aws",
        "description": "Replace the trust policy of an IAM role",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "policy_document": {
                    "type": ["object", "string"],
                    "description": "IAM policy document as JSON object or JSON string",
                },
            },
            "required": ["role_name", "policy_document"],
        },
        "required_scopes": [],
    },
    # --- CloudWatch Logs (streams, events, Insights, retention) ---
    {
        "capability_id": "aws.logs.describe_log_streams",
        "provider": "aws",
        "description": "List log streams in a CloudWatch log group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                },
                "prefix": {
                    "type": "string",
                    "description": "Only streams whose name starts with this prefix",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort key; prefix only works with LogStreamName",
                    "enum": ["LogStreamName", "LastEventTime"],
                },
                "descending": {
                    "type": "boolean",
                    "description": "Sort newest or last name first",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum streams per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["log_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.get_log_events",
        "provider": "aws",
        "description": "Read events from one CloudWatch log stream",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                },
                "log_stream_name": {
                    "type": "string",
                    "description": "Log stream name, from aws.logs.describe_log_streams",
                },
                "start_time": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Start of the range in epoch milliseconds",
                },
                "end_time": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "End of the range in epoch milliseconds",
                },
                "start_from_head": {
                    "type": "boolean",
                    "description": "Read oldest events first instead of newest",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum events to return",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_forward_token or next_backward_token from the previous call",
                },
            },
            "required": ["log_group_name", "log_stream_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.create_log_group",
        "provider": "aws",
        "description": "Create a CloudWatch log group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Name for the new log group, such as /app/web",
                },
                "kms_key_id": {
                    "type": "string",
                    "description": "KMS key ARN used to encrypt the log data",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["log_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.delete_log_group",
        "provider": "aws",
        "description": "Delete a CloudWatch log group and all of its events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                }
            },
            "required": ["log_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.put_retention_policy",
        "provider": "aws",
        "description": "Set how many days a CloudWatch log group keeps events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                },
                "retention_in_days": {
                    "type": "integer",
                    "enum": [
                        1,
                        3,
                        5,
                        7,
                        14,
                        30,
                        60,
                        90,
                        120,
                        150,
                        180,
                        365,
                        400,
                        545,
                        731,
                        1096,
                        1827,
                        2192,
                        2557,
                        2922,
                        3288,
                        3653,
                    ],
                    "description": "Retention period in days",
                },
            },
            "required": ["log_group_name", "retention_in_days"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.delete_retention_policy",
        "provider": "aws",
        "description": "Remove the retention policy so a log group keeps events forever",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                }
            },
            "required": ["log_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.start_query",
        "provider": "aws",
        "description": "Start a CloudWatch Logs Insights query; poll with aws.logs.get_query_results",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Log group names to query, from aws.logs.list_log_groups",
                    "maxItems": 50,
                },
                "query_string": {
                    "type": "string",
                    "description": "Logs Insights query, such as fields @message | limit 20",
                },
                "start_time": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Start of the range in epoch seconds",
                },
                "end_time": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "End of the range in epoch seconds",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum log events to return",
                },
            },
            "required": ["log_group_names", "query_string", "start_time", "end_time"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.get_query_results",
        "provider": "aws",
        "description": "Get the status and results of a CloudWatch Logs Insights query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query_id": {
                    "type": "string",
                    "description": "Query ID returned by aws.logs.start_query",
                }
            },
            "required": ["query_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.stop_query",
        "provider": "aws",
        "description": "Stop a running CloudWatch Logs Insights query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query_id": {
                    "type": "string",
                    "description": "Query ID returned by aws.logs.start_query",
                }
            },
            "required": ["query_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.describe_metric_filters",
        "provider": "aws",
        "description": "List metric filters on CloudWatch log groups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                },
                "filter_name_prefix": {
                    "type": "string",
                    "description": "Only filters whose name starts with this prefix",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum filters per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.describe_subscription_filters",
        "provider": "aws",
        "description": "List subscription filters on a CloudWatch log group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                },
                "filter_name_prefix": {
                    "type": "string",
                    "description": "Only filters whose name starts with this prefix",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum filters per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["log_group_name"],
        },
        "required_scopes": [],
    },
    # --- CloudWatch (metrics, alarms, dashboards) ---
    {
        "capability_id": "aws.cloudwatch.list_metrics",
        "provider": "aws",
        "description": "List CloudWatch metrics, optionally by namespace, name or dimension",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "namespace": {
                    "type": "string",
                    "description": "Metric namespace, such as AWS/EC2",
                },
                "metric_name": {
                    "type": "string",
                    "description": "Metric name, such as CPUUtilization",
                },
                "dimensions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Value": {"type": "string"},
                        },
                        "required": ["Name", "Value"],
                    },
                    "description": "Dimensions as Name and Value objects, such as InstanceId",
                },
                "recently_active": {
                    "type": "boolean",
                    "description": "Only metrics with data in the past three hours",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.get_metric_data",
        "provider": "aws",
        "description": "Fetch one or more metric series or math expressions in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "metric_data_queries": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MetricDataQueries list in the CloudWatch API shape",
                    "maxItems": 500,
                },
                "start_time": {"type": "string", "description": "ISO 8601 start time"},
                "end_time": {"type": "string", "description": "ISO 8601 end time"},
                "scan_by": {
                    "type": "string",
                    "description": "Datapoint order",
                    "enum": ["TimestampDescending", "TimestampAscending"],
                },
                "max_datapoints": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100800,
                    "description": "Maximum datapoints to return",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["metric_data_queries", "start_time", "end_time"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.describe_alarms",
        "provider": "aws",
        "description": "List CloudWatch metric alarms and their state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alarm_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Alarm names, from aws.cloudwatch.describe_alarms",
                    "maxItems": 100,
                },
                "alarm_name_prefix": {
                    "type": "string",
                    "description": "Only alarms whose name starts with this prefix",
                },
                "state_value": {
                    "type": "string",
                    "description": "Only alarms in this state",
                    "enum": ["OK", "ALARM", "INSUFFICIENT_DATA"],
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum alarms per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.describe_alarm_history",
        "provider": "aws",
        "description": "List state changes and updates for CloudWatch alarms",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alarm_name": {
                    "type": "string",
                    "description": "Alarm name, from aws.cloudwatch.describe_alarms",
                    "x-enum-from": "aws.cloudwatch.describe_alarms",
                },
                "history_item_type": {
                    "type": "string",
                    "description": "Kind of history item",
                    "enum": ["ConfigurationUpdate", "StateUpdate", "Action"],
                },
                "start_date": {"type": "string", "description": "ISO 8601 start time"},
                "end_date": {"type": "string", "description": "ISO 8601 end time"},
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.put_metric_alarm",
        "provider": "aws",
        "description": "Create or replace a CloudWatch metric alarm",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alarm_name": {
                    "type": "string",
                    "description": "Alarm name; an existing alarm with this name is replaced",
                },
                "alarm_description": {
                    "type": "string",
                    "description": "Free text shown with the alarm and in its notifications",
                },
                "namespace": {
                    "type": "string",
                    "description": "Metric namespace, such as AWS/EC2",
                },
                "metric_name": {
                    "type": "string",
                    "description": "Metric name, such as CPUUtilization",
                },
                "dimensions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Name": {"type": "string"},
                            "Value": {"type": "string"},
                        },
                        "required": ["Name", "Value"],
                    },
                    "description": "Dimensions as Name and Value objects, such as InstanceId",
                },
                "statistic": {
                    "type": "string",
                    "description": "Statistic to evaluate",
                    "enum": ["SampleCount", "Average", "Sum", "Minimum", "Maximum"],
                },
                "period": {
                    "type": "integer",
                    "minimum": 10,
                    "description": "Evaluation period in seconds",
                },
                "evaluation_periods": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Number of periods to evaluate",
                },
                "datapoints_to_alarm": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Breaching datapoints needed to alarm",
                },
                "threshold": {
                    "type": "number",
                    "description": "Value the statistic is compared against",
                },
                "comparison_operator": {
                    "type": "string",
                    "description": "How the statistic is compared to the threshold",
                    "enum": [
                        "GreaterThanOrEqualToThreshold",
                        "GreaterThanThreshold",
                        "LessThanThreshold",
                        "LessThanOrEqualToThreshold",
                    ],
                },
                "treat_missing_data": {
                    "type": "string",
                    "description": "How missing data is treated",
                    "enum": ["breaching", "notBreaching", "ignore", "missing"],
                },
                "alarm_actions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "ARNs notified on ALARM, such as SNS topic ARNs from aws.sns.list_topics",
                },
                "ok_actions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "ARNs notified on OK",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": [
                "alarm_name",
                "namespace",
                "metric_name",
                "statistic",
                "period",
                "evaluation_periods",
                "threshold",
                "comparison_operator",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.delete_alarms",
        "provider": "aws",
        "description": "Delete CloudWatch alarms",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alarm_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Alarm names, from aws.cloudwatch.describe_alarms",
                    "maxItems": 100,
                }
            },
            "required": ["alarm_names"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.set_alarm_state",
        "provider": "aws",
        "description": "Temporarily force a CloudWatch alarm into a state to test its actions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alarm_name": {
                    "type": "string",
                    "description": "Alarm name, from aws.cloudwatch.describe_alarms",
                    "x-enum-from": "aws.cloudwatch.describe_alarms",
                },
                "state_value": {
                    "type": "string",
                    "description": "State to set",
                    "enum": ["OK", "ALARM", "INSUFFICIENT_DATA"],
                },
                "state_reason": {
                    "type": "string",
                    "description": "Reason recorded in the alarm history",
                },
            },
            "required": ["alarm_name", "state_value", "state_reason"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.enable_alarm_actions",
        "provider": "aws",
        "description": "Enable notifications and actions for CloudWatch alarms",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alarm_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Alarm names, from aws.cloudwatch.describe_alarms",
                    "maxItems": 100,
                }
            },
            "required": ["alarm_names"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.disable_alarm_actions",
        "provider": "aws",
        "description": "Disable notifications and actions for CloudWatch alarms",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alarm_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Alarm names, from aws.cloudwatch.describe_alarms",
                    "maxItems": 100,
                }
            },
            "required": ["alarm_names"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.put_metric_data",
        "provider": "aws",
        "description": "Publish custom metric datapoints to CloudWatch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "namespace": {
                    "type": "string",
                    "description": "Custom namespace; must not start with AWS/",
                },
                "metric_data": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MetricData list in the CloudWatch API shape",
                    "maxItems": 1000,
                },
            },
            "required": ["namespace", "metric_data"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.list_dashboards",
        "provider": "aws",
        "description": "List CloudWatch dashboards",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_name_prefix": {
                    "type": "string",
                    "description": "Only dashboards whose name starts with this prefix",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.get_dashboard",
        "provider": "aws",
        "description": "Get the body of a CloudWatch dashboard",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_name": {
                    "type": "string",
                    "description": "Dashboard name, from aws.cloudwatch.list_dashboards",
                    "x-enum-from": "aws.cloudwatch.list_dashboards",
                }
            },
            "required": ["dashboard_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.put_dashboard",
        "provider": "aws",
        "description": "Create or replace a CloudWatch dashboard",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_name": {
                    "type": "string",
                    "description": "Dashboard name; an existing dashboard with this name is replaced",
                },
                "dashboard_body": {
                    "type": ["object", "string"],
                    "description": "Dashboard body JSON with a widgets array",
                },
            },
            "required": ["dashboard_name", "dashboard_body"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudwatch.delete_dashboards",
        "provider": "aws",
        "description": "Delete CloudWatch dashboards",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Dashboard names, from aws.cloudwatch.list_dashboards",
                }
            },
            "required": ["dashboard_names"],
        },
        "required_scopes": [],
    },
    # --- RDS (snapshots, clusters, lifecycle, events) ---
    {
        "capability_id": "aws.rds.reboot_db_instance",
        "provider": "aws",
        "description": "Reboot an RDS DB instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "description": "DB instance identifier, from aws.rds.describe_db_instances",
                    "x-enum-from": "aws.rds.describe_db_instances",
                },
                "force_failover": {
                    "type": "boolean",
                    "description": "Fail over to the Multi-AZ standby during reboot",
                },
            },
            "required": ["db_instance_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.describe_db_snapshots",
        "provider": "aws",
        "description": "List RDS DB snapshots",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "description": "DB instance identifier, from aws.rds.describe_db_instances",
                    "x-enum-from": "aws.rds.describe_db_instances",
                },
                "db_snapshot_identifier": {
                    "type": "string",
                    "description": "Snapshot identifier to describe",
                },
                "snapshot_type": {
                    "type": "string",
                    "description": "Only return snapshots created this way",
                    "enum": ["automated", "manual", "shared", "public", "awsbackup"],
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 100,
                    "description": "Maximum records per page",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.delete_db_snapshot",
        "provider": "aws",
        "description": "Delete a manual RDS DB snapshot",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_snapshot_identifier": {
                    "type": "string",
                    "description": "DB snapshot identifier, from aws.rds.describe_db_snapshots",
                    "x-enum-from": "aws.rds.describe_db_snapshots",
                }
            },
            "required": ["db_snapshot_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.describe_db_clusters",
        "provider": "aws",
        "description": "List Aurora and Multi-AZ DB clusters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_cluster_identifier": {
                    "type": "string",
                    "description": "Cluster identifier to describe",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 100,
                    "description": "Maximum records per page",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.start_db_cluster",
        "provider": "aws",
        "description": "Start a stopped Aurora DB cluster",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_cluster_identifier": {
                    "type": "string",
                    "description": "DB cluster identifier, from aws.rds.describe_db_clusters",
                    "x-enum-from": "aws.rds.describe_db_clusters",
                }
            },
            "required": ["db_cluster_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.stop_db_cluster",
        "provider": "aws",
        "description": "Stop a running Aurora DB cluster",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_cluster_identifier": {
                    "type": "string",
                    "description": "DB cluster identifier, from aws.rds.describe_db_clusters",
                    "x-enum-from": "aws.rds.describe_db_clusters",
                }
            },
            "required": ["db_cluster_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.create_db_cluster_snapshot",
        "provider": "aws",
        "description": "Take a snapshot of a DB cluster",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_cluster_identifier": {
                    "type": "string",
                    "description": "DB cluster identifier, from aws.rds.describe_db_clusters",
                    "x-enum-from": "aws.rds.describe_db_clusters",
                },
                "db_cluster_snapshot_identifier": {
                    "type": "string",
                    "description": "Name for the new cluster snapshot",
                },
            },
            "required": ["db_cluster_identifier", "db_cluster_snapshot_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.describe_db_cluster_snapshots",
        "provider": "aws",
        "description": "List DB cluster snapshots",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_cluster_identifier": {
                    "type": "string",
                    "description": "DB cluster identifier, from aws.rds.describe_db_clusters",
                    "x-enum-from": "aws.rds.describe_db_clusters",
                },
                "snapshot_type": {
                    "type": "string",
                    "description": "Only return snapshots created this way",
                    "enum": ["automated", "manual", "shared", "public", "awsbackup"],
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 100,
                    "description": "Maximum records per page",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.modify_db_instance",
        "provider": "aws",
        "description": "Change the class, storage, backups, Multi-AZ or protection of an RDS instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "description": "DB instance identifier, from aws.rds.describe_db_instances",
                    "x-enum-from": "aws.rds.describe_db_instances",
                },
                "db_instance_class": {
                    "type": "string",
                    "description": "New instance class, such as db.t3.medium",
                },
                "allocated_storage": {
                    "type": "integer",
                    "minimum": 20,
                    "description": "New storage size in GiB; can only grow",
                },
                "backup_retention_period": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 35,
                    "description": "Days to keep automated backups; 0 disables them",
                },
                "multi_az": {
                    "type": "boolean",
                    "description": "Run a standby in another availability zone",
                },
                "deletion_protection": {
                    "type": "boolean",
                    "description": "Block deletion of the instance",
                },
                "apply_immediately": {
                    "type": "boolean",
                    "description": "Apply now instead of in the next maintenance window",
                },
            },
            "required": ["db_instance_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.delete_db_instance",
        "provider": "aws",
        "description": "Delete an RDS DB instance, taking a final snapshot unless skipped",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "description": "DB instance identifier, from aws.rds.describe_db_instances",
                    "x-enum-from": "aws.rds.describe_db_instances",
                },
                "final_db_snapshot_identifier": {
                    "type": "string",
                    "description": "Name for the final snapshot; required unless skip_final_snapshot",
                },
                "skip_final_snapshot": {
                    "type": "boolean",
                    "description": "Delete without a final snapshot; data is lost",
                },
                "delete_automated_backups": {
                    "type": "boolean",
                    "description": "Also delete automated backups",
                },
            },
            "required": ["db_instance_identifier"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.describe_events",
        "provider": "aws",
        "description": "List RDS events such as failovers, reboots and backups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_identifier": {
                    "type": "string",
                    "description": "Instance, cluster or snapshot identifier to filter by",
                },
                "source_type": {
                    "type": "string",
                    "description": "Kind of source",
                    "enum": [
                        "db-instance",
                        "db-cluster",
                        "db-snapshot",
                        "db-cluster-snapshot",
                        "db-parameter-group",
                    ],
                },
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20160,
                    "description": "Minutes of history to return",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 100,
                    "description": "Maximum records per page",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.describe_db_subnet_groups",
        "provider": "aws",
        "description": "List RDS DB subnet groups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_subnet_group_name": {
                    "type": "string",
                    "description": "Subnet group name to describe",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 100,
                    "description": "Maximum records per page",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.restore_db_instance_from_db_snapshot",
        "provider": "aws",
        "description": "Create a new RDS instance from a DB snapshot",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "description": "Identifier for the new instance",
                },
                "db_snapshot_identifier": {
                    "type": "string",
                    "description": "DB snapshot identifier, from aws.rds.describe_db_snapshots",
                    "x-enum-from": "aws.rds.describe_db_snapshots",
                },
                "db_instance_class": {
                    "type": "string",
                    "description": "Instance class, such as db.t3.medium",
                },
                "db_subnet_group_name": {
                    "type": "string",
                    "description": "Subnet group, from aws.rds.describe_db_subnet_groups",
                    "x-enum-from": "aws.rds.describe_db_subnet_groups",
                },
                "multi_az": {
                    "type": "boolean",
                    "description": "Run a standby in another availability zone",
                },
                "publicly_accessible": {
                    "type": "boolean",
                    "description": "Give the instance a public endpoint",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["db_instance_identifier", "db_snapshot_identifier"],
        },
        "required_scopes": [],
    },
    # --- Route53 (zones, changes, health checks) ---
    {
        "capability_id": "aws.route53.get_hosted_zone",
        "provider": "aws",
        "description": "Get a Route 53 hosted zone and its name servers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hosted_zone_id": {
                    "type": "string",
                    "description": "Hosted zone ID, from aws.route53.list_hosted_zones",
                    "x-enum-from": "aws.route53.list_hosted_zones",
                }
            },
            "required": ["hosted_zone_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.create_hosted_zone",
        "provider": "aws",
        "description": "Create a public or private Route 53 hosted zone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Domain name for the zone, such as example.com",
                },
                "caller_reference": {
                    "type": "string",
                    "description": "Unique idempotency string; reuse it to retry safely",
                },
                "comment": {"type": "string", "description": "Zone comment"},
                "vpc_id": {
                    "type": "string",
                    "description": "VPC to associate for a private zone, from aws.ec2.list_vpcs",
                },
                "vpc_region": {
                    "type": "string",
                    "description": "Region of the VPC for a private zone, such as us-east-1",
                },
            },
            "required": ["name", "caller_reference"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.delete_hosted_zone",
        "provider": "aws",
        "description": "Delete an empty Route 53 hosted zone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hosted_zone_id": {
                    "type": "string",
                    "description": "Hosted zone ID, from aws.route53.list_hosted_zones",
                    "x-enum-from": "aws.route53.list_hosted_zones",
                }
            },
            "required": ["hosted_zone_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.get_change",
        "provider": "aws",
        "description": "Get the propagation status of a Route 53 change",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "change_id": {
                    "type": "string",
                    "description": "Change ID, from aws.route53.change_resource_record_sets",
                }
            },
            "required": ["change_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.list_health_checks",
        "provider": "aws",
        "description": "List Route 53 health checks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.get_health_check_status",
        "provider": "aws",
        "description": "Get the latest results of a Route 53 health check from each checker",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "health_check_id": {
                    "type": "string",
                    "description": "Health check ID, from aws.route53.list_health_checks",
                    "x-enum-from": "aws.route53.list_health_checks",
                }
            },
            "required": ["health_check_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.create_health_check",
        "provider": "aws",
        "description": "Create a Route 53 health check for an endpoint",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "caller_reference": {
                    "type": "string",
                    "description": "Unique idempotency string; reuse it to retry safely",
                },
                "type": {
                    "type": "string",
                    "description": "Check type",
                    "enum": [
                        "HTTP",
                        "HTTPS",
                        "HTTP_STR_MATCH",
                        "HTTPS_STR_MATCH",
                        "TCP",
                    ],
                },
                "fqdn": {
                    "type": "string",
                    "description": "Domain name to check, such as api.example.com",
                },
                "ip_address": {
                    "type": "string",
                    "description": "IP address to check when fqdn is not set",
                },
                "port": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 65535,
                    "description": "Port to check",
                },
                "resource_path": {
                    "type": "string",
                    "description": "Path requested for HTTP checks, such as /health",
                },
                "search_string": {
                    "type": "string",
                    "description": "Text the response must contain for STR_MATCH checks",
                },
                "request_interval": {
                    "type": "integer",
                    "enum": [10, 30],
                    "description": "Seconds between checks",
                },
                "failure_threshold": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Consecutive failures before unhealthy",
                },
            },
            "required": ["caller_reference", "type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.route53.delete_health_check",
        "provider": "aws",
        "description": "Delete a Route 53 health check",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "health_check_id": {
                    "type": "string",
                    "description": "Health check ID, from aws.route53.list_health_checks",
                    "x-enum-from": "aws.route53.list_health_checks",
                }
            },
            "required": ["health_check_id"],
        },
        "required_scopes": [],
    },
    # --- DynamoDB (tables, items, queries, backups) ---
    {
        "capability_id": "aws.dynamodb.list_tables",
        "provider": "aws",
        "description": "List DynamoDB tables in the configured region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "exclusive_start_table_name": {
                    "type": "string",
                    "description": "last_evaluated_table_name from the previous page",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum tables per page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.describe_table",
        "provider": "aws",
        "description": "Get a DynamoDB table's keys, indexes, throughput, size and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                }
            },
            "required": ["table_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.get_item",
        "provider": "aws",
        "description": "Read one item from a DynamoDB table by primary key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "key": {
                    "type": "object",
                    "description": "Primary key in DynamoDB JSON, such as {id: {S: 42}}",
                },
                "consistent_read": {
                    "type": "boolean",
                    "description": "Use a strongly consistent read",
                },
                "projection_expression": {
                    "type": "string",
                    "description": "Attributes to return, such as id, #s",
                },
                "expression_attribute_names": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Placeholder map for attribute names, such as {#s: status}",
                },
            },
            "required": ["table_name", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.put_item",
        "provider": "aws",
        "description": "Create or replace an item in a DynamoDB table",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "item": {
                    "type": "object",
                    "description": "Full item in DynamoDB JSON, including the primary key",
                },
                "condition_expression": {
                    "type": "string",
                    "description": "Condition that must hold for the write to succeed",
                },
                "expression_attribute_names": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Placeholder map for attribute names, such as {#s: status}",
                },
                "expression_attribute_values": {
                    "type": "object",
                    "description": "Placeholder map for values in DynamoDB JSON, such as {:v: {S: done}}",
                },
                "return_values": {
                    "type": "string",
                    "description": "Return the replaced item",
                    "enum": ["NONE", "ALL_OLD"],
                },
            },
            "required": ["table_name", "item"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.update_item",
        "provider": "aws",
        "description": "Update attributes of a DynamoDB item with an update expression",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "key": {
                    "type": "object",
                    "description": "Primary key in DynamoDB JSON, such as {id: {S: 42}}",
                },
                "update_expression": {
                    "type": "string",
                    "description": "Update expression, such as SET #s = :v",
                },
                "condition_expression": {
                    "type": "string",
                    "description": "Condition that must hold for the write to succeed",
                },
                "expression_attribute_names": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Placeholder map for attribute names, such as {#s: status}",
                },
                "expression_attribute_values": {
                    "type": "object",
                    "description": "Placeholder map for values in DynamoDB JSON, such as {:v: {S: done}}",
                },
                "return_values": {
                    "type": "string",
                    "description": "Item attributes to return",
                    "enum": [
                        "NONE",
                        "ALL_OLD",
                        "UPDATED_OLD",
                        "ALL_NEW",
                        "UPDATED_NEW",
                    ],
                },
            },
            "required": ["table_name", "key", "update_expression"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.delete_item",
        "provider": "aws",
        "description": "Delete one item from a DynamoDB table by primary key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "key": {
                    "type": "object",
                    "description": "Primary key in DynamoDB JSON, such as {id: {S: 42}}",
                },
                "condition_expression": {
                    "type": "string",
                    "description": "Condition that must hold for the write to succeed",
                },
                "expression_attribute_names": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Placeholder map for attribute names, such as {#s: status}",
                },
                "expression_attribute_values": {
                    "type": "object",
                    "description": "Placeholder map for values in DynamoDB JSON, such as {:v: {S: done}}",
                },
                "return_values": {
                    "type": "string",
                    "description": "Return the deleted item",
                    "enum": ["NONE", "ALL_OLD"],
                },
            },
            "required": ["table_name", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.query",
        "provider": "aws",
        "description": "Query a DynamoDB table or index by partition key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "key_condition_expression": {
                    "type": "string",
                    "description": "Key condition, such as pk = :pk AND begins_with(sk, :p)",
                },
                "filter_expression": {
                    "type": "string",
                    "description": "Filter applied after the key condition",
                },
                "index_name": {
                    "type": "string",
                    "description": "Secondary index name, from aws.dynamodb.describe_table",
                },
                "expression_attribute_names": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Placeholder map for attribute names, such as {#s: status}",
                },
                "expression_attribute_values": {
                    "type": "object",
                    "description": "Placeholder map for values in DynamoDB JSON, such as {:v: {S: done}}",
                },
                "projection_expression": {
                    "type": "string",
                    "description": "Attributes to return, such as id, #s",
                },
                "scan_index_forward": {
                    "type": "boolean",
                    "description": "Ascending sort key order; false for descending",
                },
                "consistent_read": {
                    "type": "boolean",
                    "description": "Use a strongly consistent read",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items to evaluate per page",
                },
                "exclusive_start_key": {
                    "type": "object",
                    "description": "last_evaluated_key from the previous page",
                },
            },
            "required": [
                "table_name",
                "key_condition_expression",
                "expression_attribute_values",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.scan",
        "provider": "aws",
        "description": "Scan every item in a DynamoDB table or index, optionally filtered",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "filter_expression": {
                    "type": "string",
                    "description": "Filter applied to each scanned item",
                },
                "index_name": {
                    "type": "string",
                    "description": "Secondary index name, from aws.dynamodb.describe_table",
                },
                "expression_attribute_names": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Placeholder map for attribute names, such as {#s: status}",
                },
                "expression_attribute_values": {
                    "type": "object",
                    "description": "Placeholder map for values in DynamoDB JSON, such as {:v: {S: done}}",
                },
                "projection_expression": {
                    "type": "string",
                    "description": "Attributes to return, such as id, #s",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items to evaluate per page",
                },
                "exclusive_start_key": {
                    "type": "object",
                    "description": "last_evaluated_key from the previous page",
                },
                "segment": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Segment number for a parallel scan",
                },
                "total_segments": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000000,
                    "description": "Total segments for a parallel scan",
                },
            },
            "required": ["table_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.create_table",
        "provider": "aws",
        "description": "Create a DynamoDB table; on-demand billing unless throughput is given",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Name for the new table",
                },
                "attribute_definitions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Key attributes as AttributeName and AttributeType (S, N or B) objects",
                },
                "key_schema": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Key schema as AttributeName and KeyType (HASH or RANGE) objects",
                },
                "global_secondary_indexes": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "GlobalSecondaryIndexes list in the DynamoDB API shape",
                },
                "read_capacity_units": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Provisioned read capacity; switches billing to PROVISIONED",
                },
                "write_capacity_units": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Provisioned write capacity; switches billing to PROVISIONED",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["table_name", "attribute_definitions", "key_schema"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.delete_table",
        "provider": "aws",
        "description": "Delete a DynamoDB table and all of its items",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                }
            },
            "required": ["table_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.describe_time_to_live",
        "provider": "aws",
        "description": "Get the TTL setting of a DynamoDB table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                }
            },
            "required": ["table_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.update_time_to_live",
        "provider": "aws",
        "description": "Enable or disable TTL expiry on a DynamoDB table attribute",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "attribute_name": {
                    "type": "string",
                    "description": "Attribute holding the expiry time in epoch seconds",
                },
                "enabled": {"type": "boolean", "description": "Turn TTL on or off"},
            },
            "required": ["table_name", "attribute_name", "enabled"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.list_backups",
        "provider": "aws",
        "description": "List on-demand DynamoDB backups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum backups per page",
                },
                "exclusive_start_backup_arn": {
                    "type": "string",
                    "description": "last_evaluated_backup_arn from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.create_backup",
        "provider": "aws",
        "description": "Create an on-demand backup of a DynamoDB table",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Table name, from aws.dynamodb.list_tables",
                    "x-enum-from": "aws.dynamodb.list_tables",
                },
                "backup_name": {
                    "type": "string",
                    "description": "Unique backup name, shown in aws.dynamodb.list_backups",
                },
            },
            "required": ["table_name", "backup_name"],
        },
        "required_scopes": [],
    },
    # --- SQS (queues and messages) ---
    {
        "capability_id": "aws.sqs.list_queues",
        "provider": "aws",
        "description": "List SQS queues in the configured region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_name_prefix": {
                    "type": "string",
                    "description": "Only queues whose name starts with this prefix",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum queues per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.get_queue_url",
        "provider": "aws",
        "description": "Look up the URL of an SQS queue by name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_name": {
                    "type": "string",
                    "description": "Queue name, such as jobs or jobs.fifo",
                }
            },
            "required": ["queue_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.get_queue_attributes",
        "provider": "aws",
        "description": "Get SQS queue settings and approximate message counts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                },
                "attribute_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Attribute names to return; defaults to All",
                },
            },
            "required": ["queue_url"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.send_message",
        "provider": "aws",
        "description": "Send a message to an SQS queue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                },
                "message_body": {
                    "type": "string",
                    "description": "Message body text, up to 256 KiB",
                },
                "delay_seconds": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 900,
                    "description": "Seconds to delay delivery",
                },
                "message_attributes": {
                    "type": "object",
                    "description": "MessageAttributes map in the API shape (DataType and StringValue)",
                },
                "message_group_id": {
                    "type": "string",
                    "description": "Message group for FIFO queues",
                },
                "message_deduplication_id": {
                    "type": "string",
                    "description": "Deduplication ID for FIFO queues without content dedup",
                },
            },
            "required": ["queue_url", "message_body"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.receive_message",
        "provider": "aws",
        "description": "Receive messages from an SQS queue; they are hidden until the visibility timeout",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                },
                "max_number_of_messages": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Messages to return",
                },
                "wait_time_seconds": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 20,
                    "description": "Long-poll wait in seconds",
                },
                "visibility_timeout": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 43200,
                    "description": "Seconds the messages stay hidden from other consumers",
                },
                "message_attribute_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Message attribute names to return; use All for every one",
                },
            },
            "required": ["queue_url"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.delete_message",
        "provider": "aws",
        "description": "Delete a received message from an SQS queue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                },
                "receipt_handle": {
                    "type": "string",
                    "description": "Receipt handle, from aws.sqs.receive_message",
                },
            },
            "required": ["queue_url", "receipt_handle"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.change_message_visibility",
        "provider": "aws",
        "description": "Change how long a received SQS message stays hidden",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                },
                "receipt_handle": {
                    "type": "string",
                    "description": "Receipt handle, from aws.sqs.receive_message",
                },
                "visibility_timeout": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 43200,
                    "description": "New timeout in seconds; 0 makes it visible now",
                },
            },
            "required": ["queue_url", "receipt_handle", "visibility_timeout"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.purge_queue",
        "provider": "aws",
        "description": "Delete every message in an SQS queue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                }
            },
            "required": ["queue_url"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.create_queue",
        "provider": "aws",
        "description": "Create an SQS queue; names ending in .fifo create a FIFO queue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_name": {
                    "type": "string",
                    "description": "Name for the new queue",
                },
                "attributes": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Attribute name to string value map, such as VisibilityTimeout",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["queue_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.delete_queue",
        "provider": "aws",
        "description": "Delete an SQS queue and its messages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                }
            },
            "required": ["queue_url"],
        },
        "required_scopes": [],
    },
    # --- SNS (topics, subscriptions, publish) ---
    {
        "capability_id": "aws.sns.list_topics",
        "provider": "aws",
        "description": "List SNS topics in the configured region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                }
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sns.get_topic_attributes",
        "provider": "aws",
        "description": "Get SNS topic settings and subscription counts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "topic_arn": {
                    "type": "string",
                    "description": "Topic ARN, from aws.sns.list_topics",
                    "x-enum-from": "aws.sns.list_topics",
                }
            },
            "required": ["topic_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sns.list_subscriptions",
        "provider": "aws",
        "description": "List all SNS subscriptions in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                }
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sns.list_subscriptions_by_topic",
        "provider": "aws",
        "description": "List subscriptions to one SNS topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "topic_arn": {
                    "type": "string",
                    "description": "Topic ARN, from aws.sns.list_topics",
                    "x-enum-from": "aws.sns.list_topics",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["topic_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sns.publish",
        "provider": "aws",
        "description": "Publish a message to an SNS topic or platform endpoint",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "topic_arn": {
                    "type": "string",
                    "description": "Topic ARN, from aws.sns.list_topics",
                    "x-enum-from": "aws.sns.list_topics",
                },
                "target_arn": {
                    "type": "string",
                    "description": "Platform endpoint ARN; use instead of topic_arn",
                },
                "message": {
                    "type": "string",
                    "description": "Message text, up to 256 KiB",
                },
                "subject": {
                    "type": "string",
                    "description": "Subject line for email subscribers",
                },
                "message_attributes": {
                    "type": "object",
                    "description": "MessageAttributes map in the API shape (DataType and StringValue)",
                },
                "message_group_id": {
                    "type": "string",
                    "description": "Message group for FIFO topics",
                },
                "message_deduplication_id": {
                    "type": "string",
                    "description": "Deduplication ID for FIFO topics without content dedup",
                },
            },
            "required": ["message"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sns.create_topic",
        "provider": "aws",
        "description": "Create an SNS topic; names ending in .fifo create a FIFO topic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name for the new topic"},
                "attributes": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Attribute name to string value map, such as VisibilityTimeout",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sns.delete_topic",
        "provider": "aws",
        "description": "Delete an SNS topic and all of its subscriptions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "topic_arn": {
                    "type": "string",
                    "description": "Topic ARN, from aws.sns.list_topics",
                    "x-enum-from": "aws.sns.list_topics",
                }
            },
            "required": ["topic_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sns.subscribe",
        "provider": "aws",
        "description": "Subscribe an endpoint to an SNS topic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "topic_arn": {
                    "type": "string",
                    "description": "Topic ARN, from aws.sns.list_topics",
                    "x-enum-from": "aws.sns.list_topics",
                },
                "protocol": {
                    "type": "string",
                    "description": "Delivery protocol",
                    "enum": [
                        "http",
                        "https",
                        "email",
                        "email-json",
                        "sms",
                        "sqs",
                        "application",
                        "lambda",
                        "firehose",
                    ],
                },
                "endpoint": {
                    "type": "string",
                    "description": "Endpoint for the protocol, such as an SQS queue ARN or email address",
                },
                "attributes": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Attribute name to string value map, such as VisibilityTimeout",
                },
            },
            "required": ["topic_arn", "protocol", "endpoint"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sns.unsubscribe",
        "provider": "aws",
        "description": "Remove an SNS subscription",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_arn": {
                    "type": "string",
                    "description": "Subscription ARN, from aws.sns.list_subscriptions_by_topic",
                }
            },
            "required": ["subscription_arn"],
        },
        "required_scopes": [],
    },
    # --- ECS (clusters, services, tasks) ---
    {
        "capability_id": "aws.ecs.list_clusters",
        "provider": "aws",
        "description": "List ECS clusters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.describe_clusters",
        "provider": "aws",
        "description": "Describe ECS clusters with task and service counts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "clusters": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Cluster names or ARNs, from aws.ecs.list_clusters",
                    "maxItems": 100,
                }
            },
            "required": ["clusters"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.list_services",
        "provider": "aws",
        "description": "List services in an ECS cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster": {
                    "type": "string",
                    "description": "Cluster name or ARN, from aws.ecs.list_clusters",
                    "x-enum-from": "aws.ecs.list_clusters",
                },
                "launch_type": {
                    "type": "string",
                    "description": "Only services with this launch type",
                    "enum": ["EC2", "FARGATE", "EXTERNAL"],
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["cluster"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.describe_services",
        "provider": "aws",
        "description": "Describe ECS services with deployments and recent events",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster": {
                    "type": "string",
                    "description": "Cluster name or ARN, from aws.ecs.list_clusters",
                    "x-enum-from": "aws.ecs.list_clusters",
                },
                "services": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Service names or ARNs, from aws.ecs.list_services",
                    "maxItems": 10,
                },
            },
            "required": ["cluster", "services"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.update_service",
        "provider": "aws",
        "description": "Scale an ECS service, change its task definition or force a new deployment",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster": {
                    "type": "string",
                    "description": "Cluster name or ARN, from aws.ecs.list_clusters",
                    "x-enum-from": "aws.ecs.list_clusters",
                },
                "service": {
                    "type": "string",
                    "description": "Service name or ARN, from aws.ecs.list_services",
                },
                "desired_count": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of tasks to keep running",
                },
                "task_definition": {
                    "type": "string",
                    "description": "Task definition family:revision or ARN, from aws.ecs.list_task_definitions",
                    "x-enum-from": "aws.ecs.list_task_definitions",
                },
                "force_new_deployment": {
                    "type": "boolean",
                    "description": "Restart tasks even if nothing else changed",
                },
            },
            "required": ["cluster", "service"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.list_tasks",
        "provider": "aws",
        "description": "List tasks in an ECS cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster": {
                    "type": "string",
                    "description": "Cluster name or ARN, from aws.ecs.list_clusters",
                    "x-enum-from": "aws.ecs.list_clusters",
                },
                "service_name": {
                    "type": "string",
                    "description": "Only tasks of this service, from aws.ecs.list_services",
                },
                "family": {
                    "type": "string",
                    "description": "Only tasks of this task definition family",
                },
                "desired_status": {
                    "type": "string",
                    "description": "Desired status filter",
                    "enum": ["RUNNING", "PENDING", "STOPPED"],
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["cluster"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.describe_tasks",
        "provider": "aws",
        "description": "Describe ECS tasks with container status and stop reasons",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster": {
                    "type": "string",
                    "description": "Cluster name or ARN, from aws.ecs.list_clusters",
                    "x-enum-from": "aws.ecs.list_clusters",
                },
                "tasks": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Task IDs or ARNs, from aws.ecs.list_tasks",
                    "maxItems": 100,
                },
            },
            "required": ["cluster", "tasks"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.run_task",
        "provider": "aws",
        "description": "Start tasks from an ECS task definition",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster": {
                    "type": "string",
                    "description": "Cluster name or ARN, from aws.ecs.list_clusters",
                    "x-enum-from": "aws.ecs.list_clusters",
                },
                "task_definition": {
                    "type": "string",
                    "description": "Task definition family:revision or ARN, from aws.ecs.list_task_definitions",
                    "x-enum-from": "aws.ecs.list_task_definitions",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Number of tasks to start",
                },
                "launch_type": {
                    "type": "string",
                    "description": "Capacity to run the tasks on; omit to use the cluster default",
                    "enum": ["EC2", "FARGATE", "EXTERNAL"],
                },
                "subnets": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Subnet IDs for awsvpc networking, from aws.ec2.list_subnets",
                },
                "security_groups": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Security group IDs, from aws.ec2.list_security_groups",
                },
                "assign_public_ip": {
                    "type": "boolean",
                    "description": "Give Fargate tasks a public IP",
                },
                "started_by": {
                    "type": "string",
                    "description": "Free-form tag recorded as startedBy on the tasks",
                },
                "client_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry without starting twice",
                },
            },
            "required": ["cluster", "task_definition", "client_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.stop_task",
        "provider": "aws",
        "description": "Stop a running ECS task",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster": {
                    "type": "string",
                    "description": "Cluster name or ARN, from aws.ecs.list_clusters",
                    "x-enum-from": "aws.ecs.list_clusters",
                },
                "task": {
                    "type": "string",
                    "description": "Task ID or ARN, from aws.ecs.list_tasks",
                },
                "reason": {
                    "type": "string",
                    "description": "Reason shown in the task's stopped reason",
                },
            },
            "required": ["cluster", "task"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.list_task_definitions",
        "provider": "aws",
        "description": "List ECS task definition ARNs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "family_prefix": {
                    "type": "string",
                    "description": "Only this task definition family",
                },
                "status": {
                    "type": "string",
                    "description": "Status filter",
                    "enum": ["ACTIVE", "INACTIVE", "DELETE_IN_PROGRESS"],
                },
                "sort": {
                    "type": "string",
                    "description": "Sort order by revision",
                    "enum": ["ASC", "DESC"],
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.describe_task_definition",
        "provider": "aws",
        "description": "Describe an ECS task definition; env var names only, values withheld",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_definition": {
                    "type": "string",
                    "description": "Task definition family:revision or ARN, from aws.ecs.list_task_definitions",
                    "x-enum-from": "aws.ecs.list_task_definitions",
                }
            },
            "required": ["task_definition"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.list_container_instances",
        "provider": "aws",
        "description": "List EC2 container instances registered to an ECS cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster": {
                    "type": "string",
                    "description": "Cluster name or ARN, from aws.ecs.list_clusters",
                    "x-enum-from": "aws.ecs.list_clusters",
                },
                "status": {
                    "type": "string",
                    "description": "Status filter",
                    "enum": [
                        "ACTIVE",
                        "DRAINING",
                        "REGISTERING",
                        "DEREGISTERING",
                        "REGISTRATION_FAILED",
                    ],
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["cluster"],
        },
        "required_scopes": [],
    },
    # --- CloudFormation (stacks, templates, drift) ---
    {
        "capability_id": "aws.cloudformation.list_stacks",
        "provider": "aws",
        "description": "List CloudFormation stacks, including recently deleted ones",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_status_filter": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only stacks in these statuses, such as CREATE_COMPLETE",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.describe_stacks",
        "provider": "aws",
        "description": "Describe CloudFormation stacks with parameters, outputs and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.describe_stack_events",
        "provider": "aws",
        "description": "List recent events for a CloudFormation stack, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["stack_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.list_stack_resources",
        "provider": "aws",
        "description": "List the resources a CloudFormation stack manages",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["stack_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.get_template",
        "provider": "aws",
        "description": "Get the template body of a CloudFormation stack",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "template_stage": {
                    "type": "string",
                    "description": "Processed returns the template with transforms applied",
                    "enum": ["Original", "Processed"],
                },
            },
            "required": ["stack_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.validate_template",
        "provider": "aws",
        "description": "Validate a CloudFormation template and list its parameters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_body": {
                    "type": ["object", "string"],
                    "description": "Template as a JSON object, or JSON or YAML text",
                },
                "template_url": {
                    "type": "string",
                    "description": "HTTPS URL of a template stored in S3",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.create_stack",
        "provider": "aws",
        "description": "Create a CloudFormation stack from a template",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Name for the new stack",
                },
                "template_body": {
                    "type": ["object", "string"],
                    "description": "Template as a JSON object, or JSON or YAML text",
                },
                "template_url": {
                    "type": "string",
                    "description": "HTTPS URL of a template stored in S3",
                },
                "parameters": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Template parameter name to value map",
                },
                "capabilities": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "CAPABILITY_IAM",
                            "CAPABILITY_NAMED_IAM",
                            "CAPABILITY_AUTO_EXPAND",
                        ],
                    },
                    "description": "Acknowledged capabilities, such as CAPABILITY_IAM or CAPABILITY_NAMED_IAM",
                },
                "on_failure": {
                    "type": "string",
                    "description": "What to do if creation fails",
                    "enum": ["DO_NOTHING", "ROLLBACK", "DELETE"],
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["stack_name", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.update_stack",
        "provider": "aws",
        "description": "Update a CloudFormation stack with a new template or parameters",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "template_body": {
                    "type": ["object", "string"],
                    "description": "Template as a JSON object, or JSON or YAML text",
                },
                "template_url": {
                    "type": "string",
                    "description": "HTTPS URL of a template stored in S3",
                },
                "use_previous_template": {
                    "type": "boolean",
                    "description": "Keep the current template and change only parameters",
                },
                "parameters": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Template parameter name to value map",
                },
                "capabilities": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "CAPABILITY_IAM",
                            "CAPABILITY_NAMED_IAM",
                            "CAPABILITY_AUTO_EXPAND",
                        ],
                    },
                    "description": "Acknowledged capabilities, such as CAPABILITY_IAM or CAPABILITY_NAMED_IAM",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["stack_name", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.delete_stack",
        "provider": "aws",
        "description": "Delete a CloudFormation stack and the resources it manages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "retain_resources": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Logical IDs of resources to keep; only for DELETE_FAILED stacks",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["stack_name", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.detect_stack_drift",
        "provider": "aws",
        "description": "Start drift detection on a CloudFormation stack",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                }
            },
            "required": ["stack_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.describe_stack_drift_detection_status",
        "provider": "aws",
        "description": "Get the result of a CloudFormation drift detection run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_drift_detection_id": {
                    "type": "string",
                    "description": "Detection ID, from aws.cloudformation.detect_stack_drift",
                }
            },
            "required": ["stack_drift_detection_id"],
        },
        "required_scopes": [],
    },
    # --- Secrets Manager (metadata, values written, never read) ---
    {
        "capability_id": "aws.secretsmanager.list_secrets",
        "provider": "aws",
        "description": "List Secrets Manager secrets (metadata only, never values)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name_prefix": {
                    "type": "string",
                    "description": "Only secrets whose name starts with this text",
                },
                "include_planned_deletion": {
                    "type": "boolean",
                    "description": "Include secrets scheduled for deletion",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum secrets per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.describe_secret",
        "provider": "aws",
        "description": "Get a secret's metadata, rotation settings and version stages",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                }
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.list_secret_version_ids",
        "provider": "aws",
        "description": "List the versions of a secret and their staging labels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                },
                "include_deprecated": {
                    "type": "boolean",
                    "description": "Include versions without a staging label",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum versions per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.create_secret",
        "provider": "aws",
        "description": "Create a Secrets Manager secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Secret name, such as prod/db/password",
                },
                "secret_string": {
                    "type": "string",
                    "description": "New secret value as text, often a JSON string",
                },
                "description": {"type": "string", "description": "Secret description"},
                "kms_key_id": {
                    "type": "string",
                    "description": "KMS key ID, ARN or alias for encryption, from aws.kms.list_keys",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token of 32 to 64 characters; reuse it to retry safely",
                    "minLength": 32,
                    "maxLength": 64,
                },
            },
            "required": ["name", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.put_secret_value",
        "provider": "aws",
        "description": "Store a new value for a secret as a new version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                },
                "secret_string": {
                    "type": "string",
                    "description": "New secret value as text, often a JSON string",
                },
                "version_stages": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Staging labels for the new version; defaults to AWSCURRENT",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token of 32 to 64 characters; reuse it to retry safely",
                    "minLength": 32,
                    "maxLength": 64,
                },
            },
            "required": ["secret_id", "secret_string", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.update_secret",
        "provider": "aws",
        "description": "Change a secret's description or encryption key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                },
                "description": {"type": "string", "description": "New description"},
                "kms_key_id": {
                    "type": "string",
                    "description": "KMS key ID, ARN or alias for encryption, from aws.kms.list_keys",
                },
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.delete_secret",
        "provider": "aws",
        "description": "Schedule a secret for deletion after a recovery window",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                },
                "recovery_window_in_days": {
                    "type": "integer",
                    "minimum": 7,
                    "maximum": 30,
                    "description": "Days before permanent deletion",
                },
                "force_delete_without_recovery": {
                    "type": "boolean",
                    "description": "Delete immediately with no recovery window; cannot be undone",
                },
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.restore_secret",
        "provider": "aws",
        "description": "Cancel the scheduled deletion of a secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                }
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.rotate_secret",
        "provider": "aws",
        "description": "Configure rotation for a secret and optionally rotate it now",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                },
                "rotation_lambda_arn": {
                    "type": "string",
                    "description": "ARN of the rotation function, from aws.lambda.list_functions",
                },
                "automatically_after_days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Rotate every this many days",
                },
                "schedule_expression": {
                    "type": "string",
                    "description": "Rotation schedule, such as rate(10 days) or cron(0 16 1,15 * ? *)",
                },
                "rotate_immediately": {
                    "type": "boolean",
                    "description": "Rotate right away; defaults to true",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token of 32 to 64 characters; reuse it to retry safely",
                    "minLength": 32,
                    "maxLength": 64,
                },
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.cancel_rotate_secret",
        "provider": "aws",
        "description": "Turn off automatic rotation for a secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                }
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.get_resource_policy",
        "provider": "aws",
        "description": "Get the resource policy attached to a secret",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                }
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.put_resource_policy",
        "provider": "aws",
        "description": "Attach a resource policy to a secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                },
                "policy": {
                    "type": ["object", "string"],
                    "description": "Resource policy as a JSON object or JSON text",
                },
                "block_public_policy": {
                    "type": "boolean",
                    "description": "Reject policies that grant public access",
                },
            },
            "required": ["secret_id", "policy"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.delete_resource_policy",
        "provider": "aws",
        "description": "Remove the resource policy from a secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                }
            },
            "required": ["secret_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.tag_resource",
        "provider": "aws",
        "description": "Add or overwrite tags on a secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["secret_id", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.secretsmanager.untag_resource",
        "provider": "aws",
        "description": "Remove tags from a secret",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "secret_id": {
                    "type": "string",
                    "description": "Secret name or ARN, from aws.secretsmanager.list_secrets",
                    "x-enum-from": "aws.secretsmanager.list_secrets",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["secret_id", "tag_keys"],
        },
        "required_scopes": [],
    },
    # --- KMS (keys, aliases, policies, encrypt) ---
    {
        "capability_id": "aws.kms.list_keys",
        "provider": "aws",
        "description": "List KMS keys in the region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.describe_key",
        "provider": "aws",
        "description": "Get a KMS key's state, usage, spec and origin",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID, ARN or alias name, from aws.kms.list_keys or list_aliases",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.list_aliases",
        "provider": "aws",
        "description": "List KMS key aliases, optionally for one key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.create_key",
        "provider": "aws",
        "description": "Create a customer managed KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {"type": "string", "description": "Key description"},
                "key_usage": {
                    "type": "string",
                    "description": "What the key is for; defaults to ENCRYPT_DECRYPT",
                    "enum": [
                        "ENCRYPT_DECRYPT",
                        "SIGN_VERIFY",
                        "GENERATE_VERIFY_MAC",
                        "KEY_AGREEMENT",
                    ],
                },
                "key_spec": {
                    "type": "string",
                    "description": "Key spec, such as SYMMETRIC_DEFAULT, RSA_2048 or ECC_NIST_P256",
                },
                "multi_region": {
                    "type": "boolean",
                    "description": "Create a multi-Region primary key",
                },
                "policy": {
                    "type": ["object", "string"],
                    "description": "Key policy as a JSON object or JSON text",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.enable_key",
        "provider": "aws",
        "description": "Enable a disabled KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.disable_key",
        "provider": "aws",
        "description": "Disable a KMS key so it cannot be used",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.schedule_key_deletion",
        "provider": "aws",
        "description": "Schedule a KMS key for deletion; data it encrypted becomes unrecoverable",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "pending_window_in_days": {
                    "type": "integer",
                    "minimum": 7,
                    "maximum": 30,
                    "description": "Waiting period in days; defaults to 30",
                },
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.cancel_key_deletion",
        "provider": "aws",
        "description": "Cancel the scheduled deletion of a KMS key; it stays disabled",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.create_alias",
        "provider": "aws",
        "description": "Create an alias for a KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alias_name": {
                    "type": "string",
                    "description": "Alias name starting with alias/, such as alias/app",
                },
                "target_key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
            },
            "required": ["alias_name", "target_key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.update_alias",
        "provider": "aws",
        "description": "Point an existing alias at a different KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alias_name": {
                    "type": "string",
                    "description": "Alias name starting with alias/, such as alias/app",
                },
                "target_key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
            },
            "required": ["alias_name", "target_key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.delete_alias",
        "provider": "aws",
        "description": "Delete a KMS key alias; the key itself is kept",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alias_name": {
                    "type": "string",
                    "description": "Alias name starting with alias/, such as alias/app",
                }
            },
            "required": ["alias_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.get_key_rotation_status",
        "provider": "aws",
        "description": "Check whether automatic rotation is on for a KMS key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.enable_key_rotation",
        "provider": "aws",
        "description": "Turn on automatic rotation for a symmetric KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "rotation_period_in_days": {
                    "type": "integer",
                    "minimum": 90,
                    "maximum": 2560,
                    "description": "Days between rotations",
                },
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.disable_key_rotation",
        "provider": "aws",
        "description": "Turn off automatic rotation for a KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.get_key_policy",
        "provider": "aws",
        "description": "Get the key policy of a KMS key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.put_key_policy",
        "provider": "aws",
        "description": "Replace the key policy of a KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "policy": {
                    "type": ["object", "string"],
                    "description": "Key policy as a JSON object or JSON text",
                },
                "bypass_policy_lockout_safety_check": {
                    "type": "boolean",
                    "description": "Skip the check that you keep access; risks locking the key",
                },
            },
            "required": ["key_id", "policy"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.list_grants",
        "provider": "aws",
        "description": "List grants on a KMS key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum grants per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.list_resource_tags",
        "provider": "aws",
        "description": "List tags on a KMS key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum tags per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.tag_resource",
        "provider": "aws",
        "description": "Add or overwrite tags on a KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["key_id", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.untag_resource",
        "provider": "aws",
        "description": "Remove tags from a KMS key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID or ARN, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["key_id", "tag_keys"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.encrypt",
        "provider": "aws",
        "description": "Encrypt up to 4 KB of text with a KMS key and return base64 ciphertext",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID, ARN or alias name, from aws.kms.list_keys or list_aliases",
                },
                "plaintext": {
                    "type": "string",
                    "description": "Text to encrypt, up to 4096 bytes",
                    "maxLength": 4096,
                },
                "encryption_context": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Encryption context key to value map; needed again to decrypt",
                },
            },
            "required": ["key_id", "plaintext"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kms.get_public_key",
        "provider": "aws",
        "description": "Get the public half of an asymmetric KMS key as base64 DER",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "KMS key ID, ARN or alias name, from aws.kms.list_keys or list_aliases",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    # --- ECR (repositories, images, policies, scans) ---
    {
        "capability_id": "aws.ecr.describe_repositories",
        "provider": "aws",
        "description": "List ECR repositories with their URIs and settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these repository names",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum repositories per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.create_repository",
        "provider": "aws",
        "description": "Create an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, such as team/web",
                },
                "image_tag_mutability": {
                    "type": "string",
                    "description": "Whether tags can be overwritten",
                    "enum": ["MUTABLE", "IMMUTABLE"],
                },
                "scan_on_push": {
                    "type": "boolean",
                    "description": "Scan images for vulnerabilities when pushed",
                },
                "kms_key": {
                    "type": "string",
                    "description": "KMS key ARN for KMS encryption, from aws.kms.list_keys",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.delete_repository",
        "provider": "aws",
        "description": "Delete an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "force": {
                    "type": "boolean",
                    "description": "Also delete every image in the repository",
                },
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.list_images",
        "provider": "aws",
        "description": "List image tags and digests in an ECR repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "tag_status": {
                    "type": "string",
                    "description": "Only tagged or untagged images",
                    "enum": ["TAGGED", "UNTAGGED", "ANY"],
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum images per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.describe_images",
        "provider": "aws",
        "description": "Describe ECR images with size, push time and scan summary",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "image_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Image tags, such as latest or v1.2.3; from aws.ecr.list_images",
                },
                "image_digests": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Image digests starting with sha256:, from aws.ecr.list_images",
                },
                "tag_status": {
                    "type": "string",
                    "description": "Only tagged or untagged images",
                    "enum": ["TAGGED", "UNTAGGED", "ANY"],
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum images per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.batch_delete_image",
        "provider": "aws",
        "description": "Delete images from an ECR repository by tag or digest",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "image_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Image tags, such as latest or v1.2.3; from aws.ecr.list_images",
                },
                "image_digests": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Image digests starting with sha256:, from aws.ecr.list_images",
                },
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.get_lifecycle_policy",
        "provider": "aws",
        "description": "Get the lifecycle policy of an ECR repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                }
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.put_lifecycle_policy",
        "provider": "aws",
        "description": "Set the lifecycle policy that expires old images in an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "lifecycle_policy": {
                    "type": ["object", "string"],
                    "description": "Policy as a JSON object or JSON text",
                },
            },
            "required": ["repository_name", "lifecycle_policy"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.delete_lifecycle_policy",
        "provider": "aws",
        "description": "Remove the lifecycle policy from an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                }
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.get_repository_policy",
        "provider": "aws",
        "description": "Get the access policy of an ECR repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                }
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.set_repository_policy",
        "provider": "aws",
        "description": "Replace the access policy of an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "policy": {
                    "type": ["object", "string"],
                    "description": "Policy as a JSON object or JSON text",
                },
            },
            "required": ["repository_name", "policy"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.delete_repository_policy",
        "provider": "aws",
        "description": "Remove the access policy from an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                }
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.put_image_tag_mutability",
        "provider": "aws",
        "description": "Allow or block overwriting image tags in an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "image_tag_mutability": {
                    "type": "string",
                    "description": "New tag setting",
                    "enum": ["MUTABLE", "IMMUTABLE"],
                },
            },
            "required": ["repository_name", "image_tag_mutability"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.put_image_scanning_configuration",
        "provider": "aws",
        "description": "Turn scan on push on or off for an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "scan_on_push": {
                    "type": "boolean",
                    "description": "Scan images when pushed",
                },
            },
            "required": ["repository_name", "scan_on_push"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.start_image_scan",
        "provider": "aws",
        "description": "Start a vulnerability scan of one ECR image",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "image_tag": {
                    "type": "string",
                    "description": "Image tag, from aws.ecr.list_images",
                },
                "image_digest": {
                    "type": "string",
                    "description": "Image digest, from aws.ecr.list_images",
                },
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.describe_image_scan_findings",
        "provider": "aws",
        "description": "Get vulnerability scan findings for one ECR image",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository_name": {
                    "type": "string",
                    "description": "Repository name, from aws.ecr.describe_repositories",
                    "x-enum-from": "aws.ecr.describe_repositories",
                },
                "image_tag": {
                    "type": "string",
                    "description": "Image tag, from aws.ecr.list_images",
                },
                "image_digest": {
                    "type": "string",
                    "description": "Image digest, from aws.ecr.list_images",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum findings per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["repository_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.list_tags_for_resource",
        "provider": "aws",
        "description": "List tags on an ECR repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Repository ARN, from aws.ecr.describe_repositories",
                }
            },
            "required": ["resource_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.tag_resource",
        "provider": "aws",
        "description": "Add or overwrite tags on an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Repository ARN, from aws.ecr.describe_repositories",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["resource_arn", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecr.untag_resource",
        "provider": "aws",
        "description": "Remove tags from an ECR repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Repository ARN, from aws.ecr.describe_repositories",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["resource_arn", "tag_keys"],
        },
        "required_scopes": [],
    },
    # --- Systems Manager (parameters, Run Command, Automation) ---
    {
        "capability_id": "aws.ssm.describe_parameters",
        "provider": "aws",
        "description": "List Parameter Store parameters (metadata only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name_prefix": {
                    "type": "string",
                    "description": "Only parameters whose name starts with this, such as /prod/",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.get_parameter",
        "provider": "aws",
        "description": "Get a parameter value; SecureString values are never decrypted",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Parameter name, from aws.ssm.describe_parameters",
                    "x-enum-from": "aws.ssm.describe_parameters",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.get_parameters_by_path",
        "provider": "aws",
        "description": "Get parameters under a path; SecureString values are withheld",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Hierarchy path starting with /, such as /prod/web",
                },
                "recursive": {
                    "type": "boolean",
                    "description": "Include parameters in nested paths",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Maximum parameters per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["path"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.get_parameter_history",
        "provider": "aws",
        "description": "List the versions of a parameter; SecureString values are withheld",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Parameter name, from aws.ssm.describe_parameters",
                    "x-enum-from": "aws.ssm.describe_parameters",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.put_parameter",
        "provider": "aws",
        "description": "Create or overwrite a Parameter Store parameter",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Parameter name, such as /prod/web/log_level",
                },
                "value": {"type": "string", "description": "Parameter value"},
                "type": {
                    "type": "string",
                    "description": "Parameter type; required when creating",
                    "enum": ["String", "StringList", "SecureString"],
                },
                "description": {
                    "type": "string",
                    "description": "Parameter description",
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Replace the value if the parameter exists",
                },
                "key_id": {
                    "type": "string",
                    "description": "KMS key for SecureString values, from aws.kms.list_keys",
                },
                "tier": {
                    "type": "string",
                    "description": "Storage tier",
                    "enum": ["Standard", "Advanced", "Intelligent-Tiering"],
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tags for a new parameter; not allowed with overwrite",
                },
            },
            "required": ["name", "value"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.delete_parameter",
        "provider": "aws",
        "description": "Delete a Parameter Store parameter",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Parameter name, from aws.ssm.describe_parameters",
                    "x-enum-from": "aws.ssm.describe_parameters",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.delete_parameters",
        "provider": "aws",
        "description": "Delete up to 10 Parameter Store parameters",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Parameter names, from aws.ssm.describe_parameters",
                    "maxItems": 10,
                }
            },
            "required": ["names"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.describe_instance_information",
        "provider": "aws",
        "description": "List instances managed by Systems Manager with agent and ping status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Key": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Key", "Values"],
                    },
                    "description": "Filters as Key and Values objects, as in the SSM API",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 50,
                    "description": "Maximum instances per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.send_command",
        "provider": "aws",
        "description": "Run an SSM document, such as AWS-RunShellScript, on managed instances",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "document_name": {
                    "type": "string",
                    "description": "SSM document name, from aws.ssm.list_documents",
                    "x-enum-from": "aws.ssm.list_documents",
                },
                "instance_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Managed instance IDs, from aws.ssm.describe_instance_information",
                    "maxItems": 50,
                },
                "parameters": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "description": "Document parameter name to list of values, such as commands",
                },
                "comment": {
                    "type": "string",
                    "description": "Comment shown in the command history",
                },
                "timeout_seconds": {
                    "type": "integer",
                    "minimum": 30,
                    "maximum": 2592000,
                    "description": "Seconds to wait for delivery before failing",
                },
                "output_s3_bucket_name": {
                    "type": "string",
                    "description": "S3 bucket for full output, from aws.s3.list_buckets",
                },
                "output_s3_key_prefix": {
                    "type": "string",
                    "description": "Key prefix for output objects",
                },
            },
            "required": ["document_name", "instance_ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.list_commands",
        "provider": "aws",
        "description": "List recent Run Command invocations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "command_id": {"type": "string", "description": "Only this command ID"},
                "instance_id": {
                    "type": "string",
                    "description": "Managed instance ID, from aws.ssm.describe_instance_information",
                    "x-enum-from": "aws.ssm.describe_instance_information",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.list_command_invocations",
        "provider": "aws",
        "description": "List per-instance results of Run Command invocations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "command_id": {
                    "type": "string",
                    "description": "Command ID, from aws.ssm.list_commands",
                    "x-enum-from": "aws.ssm.list_commands",
                },
                "instance_id": {
                    "type": "string",
                    "description": "Managed instance ID, from aws.ssm.describe_instance_information",
                    "x-enum-from": "aws.ssm.describe_instance_information",
                },
                "details": {
                    "type": "boolean",
                    "description": "Include per-plugin output",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.get_command_invocation",
        "provider": "aws",
        "description": "Get the status and output of a command on one instance",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "command_id": {
                    "type": "string",
                    "description": "Command ID, from aws.ssm.list_commands",
                    "x-enum-from": "aws.ssm.list_commands",
                },
                "instance_id": {
                    "type": "string",
                    "description": "Managed instance ID, from aws.ssm.describe_instance_information",
                    "x-enum-from": "aws.ssm.describe_instance_information",
                },
                "plugin_name": {
                    "type": "string",
                    "description": "Plugin step name for multi-step documents",
                },
            },
            "required": ["command_id", "instance_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.cancel_command",
        "provider": "aws",
        "description": "Cancel a running Run Command invocation",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "command_id": {
                    "type": "string",
                    "description": "Command ID, from aws.ssm.list_commands",
                    "x-enum-from": "aws.ssm.list_commands",
                },
                "instance_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only cancel on these instance IDs",
                },
            },
            "required": ["command_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.list_documents",
        "provider": "aws",
        "description": "List SSM documents such as Run Command and Automation runbooks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Key": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Key", "Values"],
                    },
                    "description": "Filters as Key and Values objects, as in the SSM API",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum documents per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.describe_document",
        "provider": "aws",
        "description": "Describe an SSM document and its parameters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "SSM document name, from aws.ssm.list_documents",
                    "x-enum-from": "aws.ssm.list_documents",
                },
                "document_version": {
                    "type": "string",
                    "description": "Document version; defaults to the default version",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.start_automation_execution",
        "provider": "aws",
        "description": "Start an Automation runbook",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "document_name": {
                    "type": "string",
                    "description": "SSM document name, from aws.ssm.list_documents",
                    "x-enum-from": "aws.ssm.list_documents",
                },
                "parameters": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "description": "Document parameter name to list of values, such as commands",
                },
                "document_version": {
                    "type": "string",
                    "description": "Runbook version; defaults to the default version",
                },
                "client_token": {
                    "type": "string",
                    "description": "Idempotency token, a UUID; reuse it to retry safely",
                    "minLength": 36,
                    "maxLength": 36,
                },
            },
            "required": ["document_name", "client_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.describe_automation_executions",
        "provider": "aws",
        "description": "List Automation runbook executions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "Key": {"type": "string"},
                            "Values": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["Key", "Values"],
                    },
                    "description": "Filters as Key and Values objects, as in the SSM API",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.get_automation_execution",
        "provider": "aws",
        "description": "Get the status, steps and outputs of an Automation execution",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_execution_id": {
                    "type": "string",
                    "description": "Automation execution ID, from aws.ssm.describe_automation_executions",
                    "x-enum-from": "aws.ssm.describe_automation_executions",
                }
            },
            "required": ["automation_execution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ssm.stop_automation_execution",
        "provider": "aws",
        "description": "Stop a running Automation execution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_execution_id": {
                    "type": "string",
                    "description": "Automation execution ID, from aws.ssm.describe_automation_executions",
                    "x-enum-from": "aws.ssm.describe_automation_executions",
                },
                "type": {
                    "type": "string",
                    "description": "Stop now or cancel cleanly",
                    "enum": ["Complete", "Cancel"],
                },
            },
            "required": ["automation_execution_id"],
        },
        "required_scopes": [],
    },
    # --- CloudFront (distributions, invalidations) ---
    {
        "capability_id": "aws.cloudfront.list_distributions",
        "provider": "aws",
        "description": "List CloudFront distributions with domains, origins and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.get_distribution",
        "provider": "aws",
        "description": "Get a CloudFront distribution's settings and deployment status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "distribution_id": {
                    "type": "string",
                    "description": "Distribution ID, from aws.cloudfront.list_distributions",
                    "x-enum-from": "aws.cloudfront.list_distributions",
                }
            },
            "required": ["distribution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.set_distribution_enabled",
        "provider": "aws",
        "description": "Enable or disable a CloudFront distribution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "distribution_id": {
                    "type": "string",
                    "description": "Distribution ID, from aws.cloudfront.list_distributions",
                    "x-enum-from": "aws.cloudfront.list_distributions",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "True to serve traffic, false to stop it",
                },
            },
            "required": ["distribution_id", "enabled"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.delete_distribution",
        "provider": "aws",
        "description": "Delete a disabled, fully deployed CloudFront distribution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "distribution_id": {
                    "type": "string",
                    "description": "Distribution ID, from aws.cloudfront.list_distributions",
                    "x-enum-from": "aws.cloudfront.list_distributions",
                }
            },
            "required": ["distribution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.create_invalidation",
        "provider": "aws",
        "description": "Invalidate cached paths on a CloudFront distribution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "distribution_id": {
                    "type": "string",
                    "description": "Distribution ID, from aws.cloudfront.list_distributions",
                    "x-enum-from": "aws.cloudfront.list_distributions",
                },
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Paths to invalidate, such as /index.html or /images/*",
                    "maxItems": 3000,
                },
                "caller_reference": {
                    "type": "string",
                    "description": "Unique idempotency value; reuse it to retry the same request",
                },
            },
            "required": ["distribution_id", "paths", "caller_reference"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.list_invalidations",
        "provider": "aws",
        "description": "List cache invalidations for a CloudFront distribution",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "distribution_id": {
                    "type": "string",
                    "description": "Distribution ID, from aws.cloudfront.list_distributions",
                    "x-enum-from": "aws.cloudfront.list_distributions",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
            "required": ["distribution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.get_invalidation",
        "provider": "aws",
        "description": "Get the status and paths of one CloudFront invalidation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "distribution_id": {
                    "type": "string",
                    "description": "Distribution ID, from aws.cloudfront.list_distributions",
                    "x-enum-from": "aws.cloudfront.list_distributions",
                },
                "invalidation_id": {
                    "type": "string",
                    "description": "Invalidation ID, from aws.cloudfront.list_invalidations",
                },
            },
            "required": ["distribution_id", "invalidation_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.list_cache_policies",
        "provider": "aws",
        "description": "List CloudFront cache policies",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Only managed or custom policies",
                    "enum": ["managed", "custom"],
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.list_origin_access_controls",
        "provider": "aws",
        "description": "List CloudFront origin access controls",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.list_functions",
        "provider": "aws",
        "description": "List CloudFront Functions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stage": {
                    "type": "string",
                    "description": "Only functions in this stage",
                    "enum": ["DEVELOPMENT", "LIVE"],
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.list_tags_for_resource",
        "provider": "aws",
        "description": "List tags on a CloudFront distribution",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Distribution ARN, from aws.cloudfront.list_distributions",
                }
            },
            "required": ["resource_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.tag_resource",
        "provider": "aws",
        "description": "Add or overwrite tags on a CloudFront distribution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Distribution ARN, from aws.cloudfront.list_distributions",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["resource_arn", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudfront.untag_resource",
        "provider": "aws",
        "description": "Remove tags from a CloudFront distribution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Distribution ARN, from aws.cloudfront.list_distributions",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["resource_arn", "tag_keys"],
        },
        "required_scopes": [],
    },
    # --- ACM (certificates; private keys never exported) ---
    {
        "capability_id": "aws.acm.list_certificates",
        "provider": "aws",
        "description": "List ACM certificates with domain, status and expiry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "statuses": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only certificates in these statuses, such as ISSUED or PENDING_VALIDATION",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum certificates per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.describe_certificate",
        "provider": "aws",
        "description": "Get an ACM certificate's details, validation records and renewal status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_arn": {
                    "type": "string",
                    "description": "Certificate ARN, from aws.acm.list_certificates",
                    "x-enum-from": "aws.acm.list_certificates",
                }
            },
            "required": ["certificate_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.get_certificate",
        "provider": "aws",
        "description": "Get the public PEM certificate and chain; private keys are never returned",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_arn": {
                    "type": "string",
                    "description": "Certificate ARN, from aws.acm.list_certificates",
                    "x-enum-from": "aws.acm.list_certificates",
                }
            },
            "required": ["certificate_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.request_certificate",
        "provider": "aws",
        "description": "Request a public ACM certificate for one or more domains",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_name": {
                    "type": "string",
                    "description": "Primary domain, such as example.com or *.example.com",
                },
                "subject_alternative_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Extra domains on the certificate",
                    "maxItems": 100,
                },
                "validation_method": {
                    "type": "string",
                    "description": "How to prove domain ownership",
                    "enum": ["DNS", "EMAIL"],
                },
                "key_algorithm": {
                    "type": "string",
                    "description": "Key algorithm; defaults to RSA_2048",
                    "enum": ["RSA_2048", "EC_prime256v1", "EC_secp384r1"],
                },
                "idempotency_token": {
                    "type": "string",
                    "description": "Idempotency token up to 32 letters or digits; reuse it to retry safely",
                    "maxLength": 32,
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["domain_name", "idempotency_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.delete_certificate",
        "provider": "aws",
        "description": "Delete an ACM certificate that no resource is using",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_arn": {
                    "type": "string",
                    "description": "Certificate ARN, from aws.acm.list_certificates",
                    "x-enum-from": "aws.acm.list_certificates",
                }
            },
            "required": ["certificate_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.renew_certificate",
        "provider": "aws",
        "description": "Start renewal of an eligible private ACM certificate",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_arn": {
                    "type": "string",
                    "description": "Certificate ARN, from aws.acm.list_certificates",
                    "x-enum-from": "aws.acm.list_certificates",
                }
            },
            "required": ["certificate_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.resend_validation_email",
        "provider": "aws",
        "description": "Resend the validation email for an ACM certificate domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_arn": {
                    "type": "string",
                    "description": "Certificate ARN, from aws.acm.list_certificates",
                    "x-enum-from": "aws.acm.list_certificates",
                },
                "domain": {
                    "type": "string",
                    "description": "Domain on the certificate, such as www.example.com",
                },
                "validation_domain": {
                    "type": "string",
                    "description": "Domain whose admin addresses get the email, such as example.com",
                },
            },
            "required": ["certificate_arn", "domain", "validation_domain"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.list_tags_for_certificate",
        "provider": "aws",
        "description": "List tags on an ACM certificate",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_arn": {
                    "type": "string",
                    "description": "Certificate ARN, from aws.acm.list_certificates",
                    "x-enum-from": "aws.acm.list_certificates",
                }
            },
            "required": ["certificate_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.add_tags_to_certificate",
        "provider": "aws",
        "description": "Add or overwrite tags on an ACM certificate",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_arn": {
                    "type": "string",
                    "description": "Certificate ARN, from aws.acm.list_certificates",
                    "x-enum-from": "aws.acm.list_certificates",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["certificate_arn", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.acm.remove_tags_from_certificate",
        "provider": "aws",
        "description": "Remove tags from an ACM certificate",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_arn": {
                    "type": "string",
                    "description": "Certificate ARN, from aws.acm.list_certificates",
                    "x-enum-from": "aws.acm.list_certificates",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["certificate_arn", "tag_keys"],
        },
        "required_scopes": [],
    },
    # --- Elastic Load Balancing v2 (ALB, NLB, target groups) ---
    {
        "capability_id": "aws.elbv2.describe_load_balancers",
        "provider": "aws",
        "description": "List Application, Network and Gateway load balancers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these load balancer names",
                },
                "load_balancer_arns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these load balancer ARNs",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 400,
                    "description": "Maximum results per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.describe_target_groups",
        "provider": "aws",
        "description": "List target groups, optionally for one load balancer",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "load_balancer_arn": {
                    "type": "string",
                    "description": "Load balancer ARN, from aws.elbv2.describe_load_balancers",
                    "x-enum-from": "aws.elbv2.describe_load_balancers",
                },
                "names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these target group names",
                },
                "target_group_arns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these target group ARNs",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 400,
                    "description": "Maximum results per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.describe_target_health",
        "provider": "aws",
        "description": "Get the health of each target in a target group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_group_arn": {
                    "type": "string",
                    "description": "Target group ARN, from aws.elbv2.describe_target_groups",
                    "x-enum-from": "aws.elbv2.describe_target_groups",
                }
            },
            "required": ["target_group_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.describe_listeners",
        "provider": "aws",
        "description": "List listeners of a load balancer with their default actions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "load_balancer_arn": {
                    "type": "string",
                    "description": "Load balancer ARN, from aws.elbv2.describe_load_balancers",
                    "x-enum-from": "aws.elbv2.describe_load_balancers",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 400,
                    "description": "Maximum results per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
            "required": ["load_balancer_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.describe_rules",
        "provider": "aws",
        "description": "List routing rules of a load balancer listener",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "listener_arn": {
                    "type": "string",
                    "description": "Listener ARN, from aws.elbv2.describe_listeners",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 400,
                    "description": "Maximum results per page",
                },
                "marker": {
                    "type": "string",
                    "description": "next_marker from the previous page",
                },
            },
            "required": ["listener_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.describe_tags",
        "provider": "aws",
        "description": "Get tags for load balancers or target groups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Load balancer or target group ARNs",
                    "maxItems": 20,
                }
            },
            "required": ["resource_arns"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.register_targets",
        "provider": "aws",
        "description": "Add targets to a target group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_group_arn": {
                    "type": "string",
                    "description": "Target group ARN, from aws.elbv2.describe_target_groups",
                    "x-enum-from": "aws.elbv2.describe_target_groups",
                },
                "targets": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "port": {"type": "integer"},
                            "availability_zone": {"type": "string"},
                        },
                        "required": ["id"],
                    },
                    "description": "Targets as id (instance ID, IP or Lambda ARN) and optional port",
                    "maxItems": 1000,
                },
            },
            "required": ["target_group_arn", "targets"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.deregister_targets",
        "provider": "aws",
        "description": "Remove targets from a target group; traffic drains first",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_group_arn": {
                    "type": "string",
                    "description": "Target group ARN, from aws.elbv2.describe_target_groups",
                    "x-enum-from": "aws.elbv2.describe_target_groups",
                },
                "targets": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "port": {"type": "integer"},
                            "availability_zone": {"type": "string"},
                        },
                        "required": ["id"],
                    },
                    "description": "Targets as id (instance ID, IP or Lambda ARN) and optional port",
                    "maxItems": 1000,
                },
            },
            "required": ["target_group_arn", "targets"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.create_target_group",
        "provider": "aws",
        "description": "Create a target group for a load balancer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Target group name, up to 32 letters, digits or hyphens",
                    "maxLength": 32,
                },
                "protocol": {
                    "type": "string",
                    "description": "Traffic protocol",
                    "enum": ["HTTP", "HTTPS", "TCP", "TLS", "UDP", "TCP_UDP", "GENEVE"],
                },
                "port": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 65535,
                    "description": "Port targets receive traffic on",
                },
                "vpc_id": {
                    "type": "string",
                    "description": "VPC ID, from aws.ec2.list_vpcs",
                    "x-enum-from": "aws.ec2.list_vpcs",
                },
                "target_type": {
                    "type": "string",
                    "description": "Kind of target",
                    "enum": ["instance", "ip", "lambda", "alb"],
                },
                "health_check_path": {
                    "type": "string",
                    "description": "Health check path for HTTP checks, such as /health",
                },
                "health_check_protocol": {
                    "type": "string",
                    "description": "Protocol the load balancer uses to check target health",
                    "enum": ["HTTP", "HTTPS", "TCP"],
                },
                "health_check_port": {
                    "type": "string",
                    "description": "Health check port, or traffic-port",
                },
                "health_check_interval_seconds": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 300,
                    "description": "Seconds between checks",
                },
                "healthy_threshold_count": {
                    "type": "integer",
                    "minimum": 2,
                    "maximum": 10,
                    "description": "Passes before a target is healthy",
                },
                "unhealthy_threshold_count": {
                    "type": "integer",
                    "minimum": 2,
                    "maximum": 10,
                    "description": "Failures before a target is unhealthy",
                },
                "matcher_http_code": {
                    "type": "string",
                    "description": "Healthy HTTP codes, such as 200 or 200-299",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.modify_target_group",
        "provider": "aws",
        "description": "Change the health check settings of a target group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_group_arn": {
                    "type": "string",
                    "description": "Target group ARN, from aws.elbv2.describe_target_groups",
                    "x-enum-from": "aws.elbv2.describe_target_groups",
                },
                "health_check_path": {
                    "type": "string",
                    "description": "Health check path for HTTP checks, such as /health",
                },
                "health_check_protocol": {
                    "type": "string",
                    "description": "Protocol the load balancer uses to check target health",
                    "enum": ["HTTP", "HTTPS", "TCP"],
                },
                "health_check_port": {
                    "type": "string",
                    "description": "Health check port, or traffic-port",
                },
                "health_check_interval_seconds": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 300,
                    "description": "Seconds between checks",
                },
                "healthy_threshold_count": {
                    "type": "integer",
                    "minimum": 2,
                    "maximum": 10,
                    "description": "Passes before a target is healthy",
                },
                "unhealthy_threshold_count": {
                    "type": "integer",
                    "minimum": 2,
                    "maximum": 10,
                    "description": "Failures before a target is unhealthy",
                },
                "matcher_http_code": {
                    "type": "string",
                    "description": "Healthy HTTP codes, such as 200 or 200-299",
                },
            },
            "required": ["target_group_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.delete_target_group",
        "provider": "aws",
        "description": "Delete a target group that no listener uses",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_group_arn": {
                    "type": "string",
                    "description": "Target group ARN, from aws.elbv2.describe_target_groups",
                    "x-enum-from": "aws.elbv2.describe_target_groups",
                }
            },
            "required": ["target_group_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.modify_listener_default_target",
        "provider": "aws",
        "description": "Point a listener's default action at a target group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "listener_arn": {
                    "type": "string",
                    "description": "Listener ARN, from aws.elbv2.describe_listeners",
                },
                "target_group_arn": {
                    "type": "string",
                    "description": "Target group ARN, from aws.elbv2.describe_target_groups",
                    "x-enum-from": "aws.elbv2.describe_target_groups",
                },
            },
            "required": ["listener_arn", "target_group_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.delete_load_balancer",
        "provider": "aws",
        "description": "Delete a load balancer and its listeners",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "load_balancer_arn": {
                    "type": "string",
                    "description": "Load balancer ARN, from aws.elbv2.describe_load_balancers",
                    "x-enum-from": "aws.elbv2.describe_load_balancers",
                }
            },
            "required": ["load_balancer_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.add_tags",
        "provider": "aws",
        "description": "Add or overwrite tags on load balancers or target groups",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Load balancer or target group ARNs",
                    "maxItems": 20,
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["resource_arns", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elbv2.remove_tags",
        "provider": "aws",
        "description": "Remove tags from load balancers or target groups",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Load balancer or target group ARNs",
                    "maxItems": 20,
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["resource_arns", "tag_keys"],
        },
        "required_scopes": [],
    },
    # --- EC2 Auto Scaling (groups, refreshes, schedules) ---
    {
        "capability_id": "aws.autoscaling.describe_auto_scaling_groups",
        "provider": "aws",
        "description": "List EC2 Auto Scaling groups with capacity and instances",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these group names",
                    "maxItems": 100,
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.describe_auto_scaling_instances",
        "provider": "aws",
        "description": "List instances in Auto Scaling groups with lifecycle and health state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these EC2 instance IDs",
                    "maxItems": 50,
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.update_auto_scaling_group",
        "provider": "aws",
        "description": "Change an Auto Scaling group's size limits, launch template or health checks",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "min_size": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Minimum instance count",
                },
                "max_size": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Maximum instance count",
                },
                "desired_capacity": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Target instance count",
                },
                "launch_template_id": {
                    "type": "string",
                    "description": "Launch template ID, from aws.ec2.list_launch_templates",
                    "x-enum-from": "aws.ec2.list_launch_templates",
                },
                "launch_template_version": {
                    "type": "string",
                    "description": "Template version number, $Latest or $Default",
                },
                "health_check_type": {
                    "type": "string",
                    "description": "Health check source",
                    "enum": ["EC2", "ELB", "VPC_LATTICE", "EBS"],
                },
                "health_check_grace_period": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Seconds before health checks start on new instances",
                },
                "default_cooldown": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Seconds between scaling activities",
                },
            },
            "required": ["auto_scaling_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.set_desired_capacity",
        "provider": "aws",
        "description": "Scale an Auto Scaling group to a set number of instances",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "desired_capacity": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Target instance count",
                },
                "honor_cooldown": {
                    "type": "boolean",
                    "description": "Wait for the cooldown period to end first",
                },
            },
            "required": ["auto_scaling_group_name", "desired_capacity"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.terminate_instance_in_auto_scaling_group",
        "provider": "aws",
        "description": "Terminate one instance in an Auto Scaling group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "instance_id": {
                    "type": "string",
                    "description": "EC2 instance ID, from aws.autoscaling.describe_auto_scaling_instances",
                },
                "should_decrement_desired_capacity": {
                    "type": "boolean",
                    "description": "Lower desired capacity instead of replacing it",
                },
            },
            "required": ["instance_id", "should_decrement_desired_capacity"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.set_instance_protection",
        "provider": "aws",
        "description": "Turn scale-in protection on or off for instances in a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "instance_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "EC2 instance IDs in the group, from aws.autoscaling.describe_auto_scaling_instances",
                    "maxItems": 50,
                },
                "protected_from_scale_in": {
                    "type": "boolean",
                    "description": "True to protect, false to remove protection",
                },
            },
            "required": [
                "auto_scaling_group_name",
                "instance_ids",
                "protected_from_scale_in",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.enter_standby",
        "provider": "aws",
        "description": "Move instances in a group to Standby so they stop getting traffic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "instance_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "EC2 instance IDs in the group, from aws.autoscaling.describe_auto_scaling_instances",
                    "maxItems": 50,
                },
                "should_decrement_desired_capacity": {
                    "type": "boolean",
                    "description": "Lower desired capacity instead of launching replacements",
                },
            },
            "required": [
                "auto_scaling_group_name",
                "instance_ids",
                "should_decrement_desired_capacity",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.exit_standby",
        "provider": "aws",
        "description": "Return Standby instances in a group to service",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "instance_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "EC2 instance IDs in the group, from aws.autoscaling.describe_auto_scaling_instances",
                    "maxItems": 50,
                },
            },
            "required": ["auto_scaling_group_name", "instance_ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.describe_scaling_activities",
        "provider": "aws",
        "description": "List recent scaling activities and their causes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.start_instance_refresh",
        "provider": "aws",
        "description": "Start a rolling replacement of the instances in a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "min_healthy_percentage": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Share of capacity kept healthy during the refresh",
                },
                "instance_warmup": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Seconds a new instance needs before it counts as healthy",
                },
                "skip_matching": {
                    "type": "boolean",
                    "description": "Skip instances that already match the desired config",
                },
            },
            "required": ["auto_scaling_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.describe_instance_refreshes",
        "provider": "aws",
        "description": "List instance refreshes of a group with progress",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["auto_scaling_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.cancel_instance_refresh",
        "provider": "aws",
        "description": "Cancel the running instance refresh of a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                }
            },
            "required": ["auto_scaling_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.suspend_processes",
        "provider": "aws",
        "description": "Pause Auto Scaling processes such as Launch or HealthCheck for a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "scaling_processes": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "Launch",
                            "Terminate",
                            "AddToLoadBalancer",
                            "AlarmNotification",
                            "AZRebalance",
                            "HealthCheck",
                            "InstanceRefresh",
                            "ReplaceUnhealthy",
                            "ScheduledActions",
                        ],
                    },
                    "description": "Processes such as Launch, Terminate, HealthCheck or AZRebalance; empty means all",
                },
            },
            "required": ["auto_scaling_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.resume_processes",
        "provider": "aws",
        "description": "Resume suspended Auto Scaling processes for a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "scaling_processes": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "Launch",
                            "Terminate",
                            "AddToLoadBalancer",
                            "AlarmNotification",
                            "AZRebalance",
                            "HealthCheck",
                            "InstanceRefresh",
                            "ReplaceUnhealthy",
                            "ScheduledActions",
                        ],
                    },
                    "description": "Processes such as Launch, Terminate, HealthCheck or AZRebalance; empty means all",
                },
            },
            "required": ["auto_scaling_group_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.describe_policies",
        "provider": "aws",
        "description": "List scaling policies, optionally for one group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.execute_policy",
        "provider": "aws",
        "description": "Run a scaling policy now",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "policy_name": {
                    "type": "string",
                    "description": "Policy name, from aws.autoscaling.describe_policies",
                },
                "honor_cooldown": {
                    "type": "boolean",
                    "description": "Wait for the cooldown period to end first",
                },
            },
            "required": ["auto_scaling_group_name", "policy_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.describe_scheduled_actions",
        "provider": "aws",
        "description": "List scheduled scaling actions, optionally for one group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.put_scheduled_update_group_action",
        "provider": "aws",
        "description": "Create or replace a scheduled scaling action",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "scheduled_action_name": {
                    "type": "string",
                    "description": "Unique name for this schedule in the group; reuse it to update",
                },
                "recurrence": {
                    "type": "string",
                    "description": "Cron expression in UTC or time_zone, such as 0 9 * * 1-5",
                },
                "start_time": {
                    "type": "string",
                    "description": "First run as ISO 8601 UTC, such as 2026-11-01T09:00:00Z",
                },
                "end_time": {
                    "type": "string",
                    "description": "Stop repeating after this ISO 8601 UTC time",
                },
                "time_zone": {
                    "type": "string",
                    "description": "IANA time zone for recurrence, such as Europe/Copenhagen",
                },
                "min_size": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Minimum instance count to set",
                },
                "max_size": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Maximum instance count to set",
                },
                "desired_capacity": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Desired instance count to set",
                },
            },
            "required": ["auto_scaling_group_name", "scheduled_action_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.autoscaling.delete_scheduled_action",
        "provider": "aws",
        "description": "Delete a scheduled scaling action",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_scaling_group_name": {
                    "type": "string",
                    "description": "Auto Scaling group name, from aws.autoscaling.describe_auto_scaling_groups",
                    "x-enum-from": "aws.autoscaling.describe_auto_scaling_groups",
                },
                "scheduled_action_name": {
                    "type": "string",
                    "description": "Scheduled action name, from aws.autoscaling.describe_scheduled_actions",
                },
            },
            "required": ["auto_scaling_group_name", "scheduled_action_name"],
        },
        "required_scopes": [],
    },
    # --- Step Functions (state machines, executions, callbacks) ---
    {
        "capability_id": "aws.stepfunctions.list_state_machines",
        "provider": "aws",
        "description": "List Step Functions state machines",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.describe_state_machine",
        "provider": "aws",
        "description": "Get a state machine's definition, role and logging settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state_machine_arn": {
                    "type": "string",
                    "description": "State machine ARN, from aws.stepfunctions.list_state_machines",
                    "x-enum-from": "aws.stepfunctions.list_state_machines",
                }
            },
            "required": ["state_machine_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.create_state_machine",
        "provider": "aws",
        "description": "Create a Step Functions state machine",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "State machine name, up to 80 characters",
                    "maxLength": 80,
                },
                "definition": {
                    "type": ["object", "string"],
                    "description": "Amazon States Language definition as a JSON object or JSON text",
                },
                "role_arn": {
                    "type": "string",
                    "description": "IAM role ARN the state machine runs as, from aws.iam.list_roles",
                },
                "type": {
                    "type": "string",
                    "description": "Workflow type; defaults to STANDARD",
                    "enum": ["STANDARD", "EXPRESS"],
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["name", "definition", "role_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.update_state_machine",
        "provider": "aws",
        "description": "Change a state machine's definition or role",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state_machine_arn": {
                    "type": "string",
                    "description": "State machine ARN, from aws.stepfunctions.list_state_machines",
                    "x-enum-from": "aws.stepfunctions.list_state_machines",
                },
                "definition": {
                    "type": ["object", "string"],
                    "description": "Amazon States Language definition as a JSON object or JSON text",
                },
                "role_arn": {
                    "type": "string",
                    "description": "New IAM role ARN, from aws.iam.list_roles",
                },
            },
            "required": ["state_machine_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.delete_state_machine",
        "provider": "aws",
        "description": "Delete a state machine; running executions are stopped",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state_machine_arn": {
                    "type": "string",
                    "description": "State machine ARN, from aws.stepfunctions.list_state_machines",
                    "x-enum-from": "aws.stepfunctions.list_state_machines",
                }
            },
            "required": ["state_machine_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.start_execution",
        "provider": "aws",
        "description": "Start a state machine execution; the name makes retries idempotent",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state_machine_arn": {
                    "type": "string",
                    "description": "State machine ARN, from aws.stepfunctions.list_state_machines",
                    "x-enum-from": "aws.stepfunctions.list_state_machines",
                },
                "name": {
                    "type": "string",
                    "description": "Unique execution name, up to 80 characters; reuse it to retry safely",
                    "maxLength": 80,
                },
                "input": {
                    "type": ["object", "array", "string", "number", "boolean", "null"],
                    "description": "JSON value; objects are sent as JSON text",
                },
            },
            "required": ["state_machine_arn", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.stop_execution",
        "provider": "aws",
        "description": "Stop a running state machine execution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_arn": {
                    "type": "string",
                    "description": "Execution ARN, from aws.stepfunctions.list_executions",
                },
                "error": {
                    "type": "string",
                    "description": "Error code recorded on the stopped execution",
                },
                "cause": {
                    "type": "string",
                    "description": "Human-readable reason recorded on the stopped execution",
                },
            },
            "required": ["execution_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.list_executions",
        "provider": "aws",
        "description": "List executions of a state machine",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state_machine_arn": {
                    "type": "string",
                    "description": "State machine ARN, from aws.stepfunctions.list_state_machines",
                    "x-enum-from": "aws.stepfunctions.list_state_machines",
                },
                "status_filter": {
                    "type": "string",
                    "description": "Only executions in this status",
                    "enum": [
                        "RUNNING",
                        "SUCCEEDED",
                        "FAILED",
                        "TIMED_OUT",
                        "ABORTED",
                        "PENDING_REDRIVE",
                    ],
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["state_machine_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.describe_execution",
        "provider": "aws",
        "description": "Get the status, input and output of an execution",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_arn": {
                    "type": "string",
                    "description": "Execution ARN, from aws.stepfunctions.list_executions",
                }
            },
            "required": ["execution_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.get_execution_history",
        "provider": "aws",
        "description": "List the step-by-step events of an execution",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_arn": {
                    "type": "string",
                    "description": "Execution ARN, from aws.stepfunctions.list_executions",
                },
                "reverse_order": {
                    "type": "boolean",
                    "description": "Newest events first",
                },
                "include_execution_data": {
                    "type": "boolean",
                    "description": "Include state input and output; defaults to true",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["execution_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.list_activities",
        "provider": "aws",
        "description": "List Step Functions activities",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.send_task_success",
        "provider": "aws",
        "description": "Report that a waiting callback task succeeded",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_token": {
                    "type": "string",
                    "description": "Task token passed to the waiting task, up to 2048 characters",
                    "maxLength": 2048,
                },
                "output": {
                    "type": ["object", "array", "string", "number", "boolean", "null"],
                    "description": "JSON value; objects are sent as JSON text",
                },
            },
            "required": ["task_token", "output"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.send_task_failure",
        "provider": "aws",
        "description": "Report that a waiting callback task failed",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_token": {
                    "type": "string",
                    "description": "Task token passed to the waiting task, up to 2048 characters",
                    "maxLength": 2048,
                },
                "error": {"type": "string", "description": "Error code"},
                "cause": {"type": "string", "description": "Failure details"},
            },
            "required": ["task_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.send_task_heartbeat",
        "provider": "aws",
        "description": "Tell Step Functions a callback task is still working",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_token": {
                    "type": "string",
                    "description": "Task token passed to the waiting task, up to 2048 characters",
                    "maxLength": 2048,
                }
            },
            "required": ["task_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.list_tags_for_resource",
        "provider": "aws",
        "description": "List tags on a state machine or activity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "State machine or activity ARN, from aws.stepfunctions.list_state_machines",
                }
            },
            "required": ["resource_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.tag_resource",
        "provider": "aws",
        "description": "Add or overwrite tags on a state machine or activity",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "State machine or activity ARN, from aws.stepfunctions.list_state_machines",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["resource_arn", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.stepfunctions.untag_resource",
        "provider": "aws",
        "description": "Remove tags from a state machine or activity",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "State machine or activity ARN, from aws.stepfunctions.list_state_machines",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["resource_arn", "tag_keys"],
        },
        "required_scopes": [],
    },
    # --- EventBridge (buses, rules, targets, events) ---
    {
        "capability_id": "aws.events.list_event_buses",
        "provider": "aws",
        "description": "List EventBridge event buses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name_prefix": {
                    "type": "string",
                    "description": "Only buses whose name starts with this",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.describe_event_bus",
        "provider": "aws",
        "description": "Get an EventBridge event bus and its resource policy",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                }
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.create_event_bus",
        "provider": "aws",
        "description": "Create a custom EventBridge event bus",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Event bus name"},
                "description": {
                    "type": "string",
                    "description": "Event bus description",
                },
                "kms_key_identifier": {
                    "type": "string",
                    "description": "KMS key for encryption, from aws.kms.list_keys",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.delete_event_bus",
        "provider": "aws",
        "description": "Delete a custom EventBridge event bus",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.list_rules",
        "provider": "aws",
        "description": "List EventBridge rules on an event bus",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
                "name_prefix": {
                    "type": "string",
                    "description": "Only rules whose name starts with this",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.describe_rule",
        "provider": "aws",
        "description": "Get an EventBridge rule's pattern or schedule and state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Rule name, from aws.events.list_rules",
                    "x-enum-from": "aws.events.list_rules",
                },
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.put_rule",
        "provider": "aws",
        "description": "Create or update an EventBridge rule with a pattern or schedule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Rule name"},
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
                "event_pattern": {
                    "type": ["object", "string"],
                    "description": "Event pattern as a JSON object or JSON text",
                },
                "schedule_expression": {
                    "type": "string",
                    "description": "Schedule, such as rate(5 minutes) or cron(0 12 * * ? *)",
                },
                "state": {
                    "type": "string",
                    "description": "Rule state",
                    "enum": ["ENABLED", "DISABLED"],
                },
                "description": {"type": "string", "description": "Rule description"},
                "role_arn": {
                    "type": "string",
                    "description": "IAM role ARN the rule uses, from aws.iam.list_roles",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.delete_rule",
        "provider": "aws",
        "description": "Delete an EventBridge rule; remove its targets first",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Rule name, from aws.events.list_rules",
                    "x-enum-from": "aws.events.list_rules",
                },
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
                "force": {
                    "type": "boolean",
                    "description": "Also delete rules managed by an AWS service",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.enable_rule",
        "provider": "aws",
        "description": "Enable an EventBridge rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Rule name, from aws.events.list_rules",
                    "x-enum-from": "aws.events.list_rules",
                },
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.disable_rule",
        "provider": "aws",
        "description": "Disable an EventBridge rule so it stops matching events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Rule name, from aws.events.list_rules",
                    "x-enum-from": "aws.events.list_rules",
                },
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.list_targets_by_rule",
        "provider": "aws",
        "description": "List the targets of an EventBridge rule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule": {
                    "type": "string",
                    "description": "Rule name, from aws.events.list_rules",
                    "x-enum-from": "aws.events.list_rules",
                },
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["rule"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.put_targets",
        "provider": "aws",
        "description": "Add or update targets on an EventBridge rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule": {
                    "type": "string",
                    "description": "Rule name, from aws.events.list_rules",
                    "x-enum-from": "aws.events.list_rules",
                },
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
                "targets": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "arn": {"type": "string"},
                            "input": {"type": "string"},
                            "input_path": {"type": "string"},
                            "role_arn": {"type": "string"},
                        },
                        "required": ["id", "arn"],
                    },
                    "description": "Targets with id, arn and optional input (JSON text) or role_arn",
                    "maxItems": 10,
                },
            },
            "required": ["rule", "targets"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.remove_targets",
        "provider": "aws",
        "description": "Remove targets from an EventBridge rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule": {
                    "type": "string",
                    "description": "Rule name, from aws.events.list_rules",
                    "x-enum-from": "aws.events.list_rules",
                },
                "event_bus_name": {
                    "type": "string",
                    "description": "Event bus name or ARN; defaults to default. From aws.events.list_event_buses",
                    "x-enum-from": "aws.events.list_event_buses",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Target IDs, from aws.events.list_targets_by_rule",
                    "maxItems": 100,
                },
                "force": {
                    "type": "boolean",
                    "description": "Also remove targets from rules managed by an AWS service",
                },
            },
            "required": ["rule", "ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.events.put_events",
        "provider": "aws",
        "description": "Send up to 10 custom events to EventBridge",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entries": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "source": {"type": "string"},
                            "detail_type": {"type": "string"},
                            "detail": {"type": ["object", "string"]},
                            "event_bus_name": {"type": "string"},
                            "resources": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["source", "detail_type", "detail"],
                    },
                    "description": "Events with source, detail_type, detail (JSON) and optional event_bus_name, resources",
                    "maxItems": 10,
                }
            },
            "required": ["entries"],
        },
        "required_scopes": [],
    },
    # --- EKS (clusters, node groups, add-ons) ---
    {
        "capability_id": "aws.eks.list_clusters",
        "provider": "aws",
        "description": "List EKS clusters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.describe_cluster",
        "provider": "aws",
        "description": "Get an EKS cluster's version, endpoint, networking and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.list_nodegroups",
        "provider": "aws",
        "description": "List managed node groups in an EKS cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["cluster_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.describe_nodegroup",
        "provider": "aws",
        "description": "Get a managed node group's scaling, instance types and health",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "nodegroup_name": {
                    "type": "string",
                    "description": "Node group name, from aws.eks.list_nodegroups",
                },
            },
            "required": ["cluster_name", "nodegroup_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.update_nodegroup_config",
        "provider": "aws",
        "description": "Change the size limits or labels of a managed node group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "nodegroup_name": {
                    "type": "string",
                    "description": "Node group name, from aws.eks.list_nodegroups",
                },
                "min_size": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Minimum node count",
                },
                "max_size": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum node count",
                },
                "desired_size": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Target node count",
                },
                "add_labels": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Kubernetes labels to add or change",
                },
                "remove_labels": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Kubernetes label keys to remove",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["cluster_name", "nodegroup_name", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.update_nodegroup_version",
        "provider": "aws",
        "description": "Upgrade a managed node group to a Kubernetes version or AMI release",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "nodegroup_name": {
                    "type": "string",
                    "description": "Node group name, from aws.eks.list_nodegroups",
                },
                "version": {
                    "type": "string",
                    "description": "Kubernetes version, such as 1.31; defaults to the cluster version",
                },
                "release_version": {
                    "type": "string",
                    "description": "AMI release version; defaults to the latest",
                },
                "force": {
                    "type": "boolean",
                    "description": "Upgrade even if pods cannot be drained",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["cluster_name", "nodegroup_name", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.delete_nodegroup",
        "provider": "aws",
        "description": "Delete a managed node group and its nodes",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "nodegroup_name": {
                    "type": "string",
                    "description": "Node group name, from aws.eks.list_nodegroups",
                },
            },
            "required": ["cluster_name", "nodegroup_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.update_cluster_version",
        "provider": "aws",
        "description": "Upgrade an EKS cluster control plane to the next Kubernetes version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "version": {
                    "type": "string",
                    "description": "Target Kubernetes version, such as 1.31",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["name", "version", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.list_updates",
        "provider": "aws",
        "description": "List updates of an EKS cluster, node group or add-on",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "nodegroup_name": {
                    "type": "string",
                    "description": "Only updates of this node group, from aws.eks.list_nodegroups",
                },
                "addon_name": {
                    "type": "string",
                    "description": "Only updates of this add-on, from aws.eks.list_addons",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.describe_update",
        "provider": "aws",
        "description": "Get the status and errors of an EKS update",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "update_id": {
                    "type": "string",
                    "description": "Update ID, from aws.eks.list_updates",
                },
                "nodegroup_name": {
                    "type": "string",
                    "description": "Node group the update belongs to",
                },
                "addon_name": {
                    "type": "string",
                    "description": "Add-on the update belongs to",
                },
            },
            "required": ["name", "update_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.list_addons",
        "provider": "aws",
        "description": "List add-ons installed in an EKS cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["cluster_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.describe_addon",
        "provider": "aws",
        "description": "Get an EKS add-on's version, status and health",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "addon_name": {
                    "type": "string",
                    "description": "Add-on name, from aws.eks.list_addons",
                },
            },
            "required": ["cluster_name", "addon_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.list_fargate_profiles",
        "provider": "aws",
        "description": "List Fargate profiles in an EKS cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["cluster_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.describe_fargate_profile",
        "provider": "aws",
        "description": "Get an EKS Fargate profile's selectors and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "fargate_profile_name": {
                    "type": "string",
                    "description": "Fargate profile name, from aws.eks.list_fargate_profiles",
                },
            },
            "required": ["cluster_name", "fargate_profile_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.list_access_entries",
        "provider": "aws",
        "description": "List IAM principals with access entries in an EKS cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_name": {
                    "type": "string",
                    "description": "EKS cluster name, from aws.eks.list_clusters",
                    "x-enum-from": "aws.eks.list_clusters",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["cluster_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.list_tags_for_resource",
        "provider": "aws",
        "description": "List tags on an EKS cluster or node group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Cluster or node group ARN, from aws.eks.describe_cluster",
                }
            },
            "required": ["resource_arn"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.tag_resource",
        "provider": "aws",
        "description": "Add or overwrite tags on an EKS cluster or node group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Cluster or node group ARN, from aws.eks.describe_cluster",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["resource_arn", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.eks.untag_resource",
        "provider": "aws",
        "description": "Remove tags from an EKS cluster or node group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_arn": {
                    "type": "string",
                    "description": "Cluster or node group ARN, from aws.eks.describe_cluster",
                },
                "tag_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag keys to remove",
                },
            },
            "required": ["resource_arn", "tag_keys"],
        },
        "required_scopes": [],
    },
    # --- Cost Explorer (cost, forecast, anomalies) ---
    {
        "capability_id": "aws.ce.get_cost_and_usage",
        "provider": "aws",
        "description": "Get AWS cost and usage for a date range, optionally grouped (each call costs USD 0.01)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {
                    "type": "string",
                    "description": "Start date, inclusive, as YYYY-MM-DD",
                },
                "end": {
                    "type": "string",
                    "description": "End date, exclusive, as YYYY-MM-DD",
                },
                "granularity": {
                    "type": "string",
                    "description": "Time bucket size",
                    "enum": ["DAILY", "MONTHLY", "HOURLY"],
                },
                "metrics": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Metrics such as UnblendedCost, AmortizedCost or UsageQuantity; defaults to UnblendedCost",
                },
                "group_by": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["DIMENSION", "TAG", "COST_CATEGORY"],
                            },
                            "key": {"type": "string"},
                        },
                        "required": ["type", "key"],
                    },
                    "description": "Up to two groupings with type DIMENSION, TAG or COST_CATEGORY and a key, such as SERVICE",
                    "maxItems": 2,
                },
                "filter": {
                    "type": "object",
                    "description": "Filter Expression in the Cost Explorer API shape, such as Dimensions or Tags",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "next_page_token from the previous page",
                },
            },
            "required": ["start", "end"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ce.get_cost_forecast",
        "provider": "aws",
        "description": "Forecast AWS spend for a future date range (each call costs USD 0.01)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {
                    "type": "string",
                    "description": "Forecast start date as YYYY-MM-DD, today or later",
                },
                "end": {
                    "type": "string",
                    "description": "End date, exclusive, as YYYY-MM-DD",
                },
                "metric": {
                    "type": "string",
                    "description": "Cost metric to forecast",
                    "enum": [
                        "UNBLENDED_COST",
                        "AMORTIZED_COST",
                        "BLENDED_COST",
                        "NET_UNBLENDED_COST",
                        "NET_AMORTIZED_COST",
                    ],
                },
                "granularity": {
                    "type": "string",
                    "description": "Time bucket size",
                    "enum": ["DAILY", "MONTHLY"],
                },
                "filter": {
                    "type": "object",
                    "description": "Filter Expression in the Cost Explorer API shape, such as Dimensions or Tags",
                },
            },
            "required": ["start", "end"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ce.get_dimension_values",
        "provider": "aws",
        "description": "List values of a cost dimension, such as services or linked accounts (each call costs USD 0.01)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {
                    "type": "string",
                    "description": "Start date, inclusive, as YYYY-MM-DD",
                },
                "end": {
                    "type": "string",
                    "description": "End date, exclusive, as YYYY-MM-DD",
                },
                "dimension": {
                    "type": "string",
                    "description": "Dimension, such as SERVICE, LINKED_ACCOUNT, REGION or USAGE_TYPE",
                },
                "search_string": {
                    "type": "string",
                    "description": "Only values containing this text",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "next_page_token from the previous page",
                },
            },
            "required": ["start", "end", "dimension"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ce.get_tags",
        "provider": "aws",
        "description": "List cost allocation tag keys, or values of one key, seen in a date range (each call costs USD 0.01)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {
                    "type": "string",
                    "description": "Start date, inclusive, as YYYY-MM-DD",
                },
                "end": {
                    "type": "string",
                    "description": "End date, exclusive, as YYYY-MM-DD",
                },
                "tag_key": {
                    "type": "string",
                    "description": "Return values of this tag key instead of the keys",
                },
                "search_string": {
                    "type": "string",
                    "description": "Only tags containing this text",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "next_page_token from the previous page",
                },
            },
            "required": ["start", "end"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ce.get_anomalies",
        "provider": "aws",
        "description": "List cost anomalies detected in a date range (each call costs USD 0.01)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {
                    "type": "string",
                    "description": "Start date, inclusive, as YYYY-MM-DD",
                },
                "end": {"type": "string", "description": "End date as YYYY-MM-DD"},
                "monitor_arn": {
                    "type": "string",
                    "description": "Only anomalies from this anomaly monitor ARN",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum anomalies per page",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "next_page_token from the previous page",
                },
            },
            "required": ["start"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ce.list_cost_allocation_tags",
        "provider": "aws",
        "description": "List cost allocation tags and whether they are active (each call costs USD 0.01)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "description": "Only tags with this status",
                    "enum": ["Active", "Inactive"],
                },
                "type": {
                    "type": "string",
                    "description": "Only tags of this type",
                    "enum": ["AWSGenerated", "UserDefined"],
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum tags per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    # --- CloudTrail (event history and trails) ---
    {
        "capability_id": "aws.cloudtrail.lookup_events",
        "provider": "aws",
        "description": "Search the last 90 days of CloudTrail management events",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attribute_key": {
                    "type": "string",
                    "description": "Field to match on",
                    "enum": [
                        "EventId",
                        "EventName",
                        "ReadOnly",
                        "Username",
                        "ResourceType",
                        "ResourceName",
                        "EventSource",
                        "AccessKeyId",
                    ],
                },
                "attribute_value": {
                    "type": "string",
                    "description": "Value the field must equal, such as RunInstances",
                },
                "start_time": {
                    "type": "string",
                    "description": "Earliest event time as ISO 8601, such as 2026-01-01T00:00:00Z",
                },
                "end_time": {
                    "type": "string",
                    "description": "Latest event time as ISO 8601",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum events per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudtrail.list_trails",
        "provider": "aws",
        "description": "List CloudTrail trails visible in the account and region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                }
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudtrail.describe_trails",
        "provider": "aws",
        "description": "Get settings for CloudTrail trails, such as bucket and multi-region flag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trail_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Trail names or ARNs; omit for all trails in the region",
                },
                "include_shadow_trails": {
                    "type": "boolean",
                    "description": "Include multi-region trails from other regions",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudtrail.get_trail_status",
        "provider": "aws",
        "description": "Get whether a trail is logging and its latest delivery errors",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Trail name or ARN, from aws.cloudtrail.list_trails",
                    "x-enum-from": "aws.cloudtrail.list_trails",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudtrail.get_event_selectors",
        "provider": "aws",
        "description": "Get the event selectors that pick which events a trail records",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trail_name": {
                    "type": "string",
                    "description": "Trail name or ARN, from aws.cloudtrail.list_trails",
                    "x-enum-from": "aws.cloudtrail.list_trails",
                }
            },
            "required": ["trail_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudtrail.create_trail",
        "provider": "aws",
        "description": "Create a CloudTrail trail that delivers logs to an S3 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "New trail name, 3 to 128 letters, digits, dots, dashes or underscores",
                },
                "s3_bucket_name": {
                    "type": "string",
                    "description": "Bucket that receives log files, from aws.s3.list_buckets",
                    "x-enum-from": "aws.s3.list_buckets",
                },
                "s3_key_prefix": {
                    "type": "string",
                    "description": "Key prefix for log files inside the bucket",
                },
                "is_multi_region_trail": {
                    "type": "boolean",
                    "description": "Record events from every region",
                },
                "include_global_service_events": {
                    "type": "boolean",
                    "description": "Record IAM and other global service events",
                },
                "enable_log_file_validation": {
                    "type": "boolean",
                    "description": "Write digest files to detect log tampering",
                },
                "kms_key_id": {
                    "type": "string",
                    "description": "KMS key used to encrypt log files, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["name", "s3_bucket_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudtrail.delete_trail",
        "provider": "aws",
        "description": "Delete a CloudTrail trail; already delivered logs stay in S3",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Trail name or ARN, from aws.cloudtrail.list_trails",
                    "x-enum-from": "aws.cloudtrail.list_trails",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudtrail.start_logging",
        "provider": "aws",
        "description": "Start recording events on a CloudTrail trail",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Trail name or ARN, from aws.cloudtrail.list_trails",
                    "x-enum-from": "aws.cloudtrail.list_trails",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudtrail.stop_logging",
        "provider": "aws",
        "description": "Stop recording events on a CloudTrail trail",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Trail name or ARN, from aws.cloudtrail.list_trails",
                    "x-enum-from": "aws.cloudtrail.list_trails",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    # --- Kinesis Data Streams ---
    {
        "capability_id": "aws.kinesis.list_streams",
        "provider": "aws",
        "description": "List Kinesis data streams with status and capacity mode",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum streams per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kinesis.describe_stream_summary",
        "provider": "aws",
        "description": "Get a Kinesis stream's status, shard count, retention and encryption",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_name": {
                    "type": "string",
                    "description": "Stream name, from aws.kinesis.list_streams",
                    "x-enum-from": "aws.kinesis.list_streams",
                }
            },
            "required": ["stream_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kinesis.list_shards",
        "provider": "aws",
        "description": "List the shards of a Kinesis stream",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_name": {
                    "type": "string",
                    "description": "Stream name, from aws.kinesis.list_streams",
                    "x-enum-from": "aws.kinesis.list_streams",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum shards per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page; do not send stream_name with it",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kinesis.create_stream",
        "provider": "aws",
        "description": "Create a Kinesis data stream",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_name": {
                    "type": "string",
                    "description": "New stream name, up to 128 letters, digits, dots, dashes or underscores",
                },
                "stream_mode": {
                    "type": "string",
                    "description": "Capacity mode; defaults to PROVISIONED",
                    "enum": ["PROVISIONED", "ON_DEMAND"],
                },
                "shard_count": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Shard count, required for PROVISIONED mode",
                },
            },
            "required": ["stream_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kinesis.delete_stream",
        "provider": "aws",
        "description": "Delete a Kinesis stream and every record in it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_name": {
                    "type": "string",
                    "description": "Stream name, from aws.kinesis.list_streams",
                    "x-enum-from": "aws.kinesis.list_streams",
                },
                "enforce_consumer_deletion": {
                    "type": "boolean",
                    "description": "Also deregister enhanced fan-out consumers",
                },
            },
            "required": ["stream_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kinesis.update_shard_count",
        "provider": "aws",
        "description": "Scale a provisioned Kinesis stream to a new shard count",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_name": {
                    "type": "string",
                    "description": "Stream name, from aws.kinesis.list_streams",
                    "x-enum-from": "aws.kinesis.list_streams",
                },
                "target_shard_count": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Shard count to scale to",
                },
            },
            "required": ["stream_name", "target_shard_count"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kinesis.put_record",
        "provider": "aws",
        "description": "Write one record to a Kinesis stream",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_name": {
                    "type": "string",
                    "description": "Stream name, from aws.kinesis.list_streams",
                    "x-enum-from": "aws.kinesis.list_streams",
                },
                "data": {
                    "type": "string",
                    "description": "Record payload as UTF-8 text, up to 1 MB",
                },
                "data_base64": {
                    "type": "string",
                    "description": "Record payload as base64 for binary data; use instead of data",
                },
                "partition_key": {
                    "type": "string",
                    "description": "Partition key that picks the shard, such as a customer ID",
                },
            },
            "required": ["stream_name", "partition_key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kinesis.get_shard_iterator",
        "provider": "aws",
        "description": "Get an iterator for reading records from one shard",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_name": {
                    "type": "string",
                    "description": "Stream name, from aws.kinesis.list_streams",
                    "x-enum-from": "aws.kinesis.list_streams",
                },
                "shard_id": {
                    "type": "string",
                    "description": "Shard ID, from aws.kinesis.list_shards",
                },
                "shard_iterator_type": {
                    "type": "string",
                    "description": "Where to start reading",
                    "enum": [
                        "TRIM_HORIZON",
                        "LATEST",
                        "AT_SEQUENCE_NUMBER",
                        "AFTER_SEQUENCE_NUMBER",
                        "AT_TIMESTAMP",
                    ],
                },
                "starting_sequence_number": {
                    "type": "string",
                    "description": "Sequence number for the AT or AFTER_SEQUENCE_NUMBER types",
                },
                "timestamp": {
                    "type": "string",
                    "description": "Start time as ISO 8601 for the AT_TIMESTAMP type",
                },
            },
            "required": ["stream_name", "shard_id", "shard_iterator_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.kinesis.get_records",
        "provider": "aws",
        "description": "Read records from a shard using an iterator; payloads come back as base64",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shard_iterator": {
                    "type": "string",
                    "description": "Iterator from aws.kinesis.get_shard_iterator or the last read",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Maximum records to read",
                },
            },
            "required": ["shard_iterator"],
        },
        "required_scopes": [],
    },
    # --- Athena (SQL queries over S3) ---
    {
        "capability_id": "aws.athena.list_work_groups",
        "provider": "aws",
        "description": "List Athena workgroups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum workgroups per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.athena.list_data_catalogs",
        "provider": "aws",
        "description": "List Athena data catalogs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 2,
                    "maximum": 50,
                    "description": "Maximum catalogs per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.athena.list_databases",
        "provider": "aws",
        "description": "List databases in an Athena data catalog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "catalog_name": {
                    "type": "string",
                    "description": "Data catalog name, from aws.athena.list_data_catalogs; defaults to AwsDataCatalog",
                    "x-enum-from": "aws.athena.list_data_catalogs",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum databases per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.athena.list_table_metadata",
        "provider": "aws",
        "description": "List tables and their columns in an Athena database",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "catalog_name": {
                    "type": "string",
                    "description": "Data catalog name, from aws.athena.list_data_catalogs; defaults to AwsDataCatalog",
                    "x-enum-from": "aws.athena.list_data_catalogs",
                },
                "database_name": {
                    "type": "string",
                    "description": "Database name, from aws.athena.list_databases",
                },
                "expression": {
                    "type": "string",
                    "description": "Regex that table names must match, such as orders.*",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum tables per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["database_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.athena.start_query_execution",
        "provider": "aws",
        "description": "Run a SQL query in Athena; queries are billed by data scanned",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query_string": {
                    "type": "string",
                    "description": "SQL to run, such as SELECT * FROM orders LIMIT 10",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token of 32 to 128 characters; reuse it to retry safely",
                    "minLength": 32,
                    "maxLength": 128,
                },
                "work_group": {
                    "type": "string",
                    "description": "Workgroup name, from aws.athena.list_work_groups",
                    "x-enum-from": "aws.athena.list_work_groups",
                },
                "database": {
                    "type": "string",
                    "description": "Default database for unqualified table names",
                },
                "catalog": {
                    "type": "string",
                    "description": "Data catalog name, from aws.athena.list_data_catalogs; defaults to AwsDataCatalog",
                    "x-enum-from": "aws.athena.list_data_catalogs",
                },
                "output_location": {
                    "type": "string",
                    "description": "S3 URI for results, such as s3://bucket/path/; needed without a workgroup default",
                },
            },
            "required": ["query_string", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.athena.get_query_execution",
        "provider": "aws",
        "description": "Get an Athena query's state, timing and data scanned",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query_execution_id": {
                    "type": "string",
                    "description": "Query execution ID, from aws.athena.start_query_execution or list_query_executions",
                }
            },
            "required": ["query_execution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.athena.get_query_results",
        "provider": "aws",
        "description": "Read result rows of a finished Athena query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query_execution_id": {
                    "type": "string",
                    "description": "Query execution ID, from aws.athena.start_query_execution or list_query_executions",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum rows per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["query_execution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.athena.stop_query_execution",
        "provider": "aws",
        "description": "Cancel a running Athena query",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query_execution_id": {
                    "type": "string",
                    "description": "Query execution ID, from aws.athena.start_query_execution or list_query_executions",
                }
            },
            "required": ["query_execution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.athena.list_query_executions",
        "provider": "aws",
        "description": "List recent Athena query execution IDs in a workgroup",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "work_group": {
                    "type": "string",
                    "description": "Workgroup name, from aws.athena.list_work_groups",
                    "x-enum-from": "aws.athena.list_work_groups",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum IDs per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    # --- CodeBuild (projects and builds) ---
    {
        "capability_id": "aws.codebuild.list_projects",
        "provider": "aws",
        "description": "List CodeBuild project names",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sort_by": {
                    "type": "string",
                    "description": "Field to sort by",
                    "enum": ["NAME", "CREATED_TIME", "LAST_MODIFIED_TIME"],
                },
                "sort_order": {
                    "type": "string",
                    "description": "Sort direction",
                    "enum": ["ASCENDING", "DESCENDING"],
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codebuild.get_project",
        "provider": "aws",
        "description": "Get a CodeBuild project's source, environment and settings; env values are withheld",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "CodeBuild project name, from aws.codebuild.list_projects",
                    "x-enum-from": "aws.codebuild.list_projects",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codebuild.list_builds_for_project",
        "provider": "aws",
        "description": "List build IDs for a CodeBuild project, newest first by default",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "CodeBuild project name, from aws.codebuild.list_projects",
                    "x-enum-from": "aws.codebuild.list_projects",
                },
                "sort_order": {
                    "type": "string",
                    "description": "Sort direction",
                    "enum": ["ASCENDING", "DESCENDING"],
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["project_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codebuild.get_build",
        "provider": "aws",
        "description": "Get a CodeBuild build's status, phases and log location; env values are withheld",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Build ID such as my-project:1234abcd, from aws.codebuild.list_builds_for_project",
                }
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codebuild.start_build",
        "provider": "aws",
        "description": "Start a CodeBuild build for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "CodeBuild project name, from aws.codebuild.list_projects",
                    "x-enum-from": "aws.codebuild.list_projects",
                },
                "idempotency_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it within 5 minutes to retry without a second build",
                    "maxLength": 64,
                },
                "source_version": {
                    "type": "string",
                    "description": "Branch, tag, commit ID or pull request ref to build",
                },
                "environment_variables_override": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "value": {"type": "string"},
                            "type": {
                                "type": "string",
                                "enum": [
                                    "PLAINTEXT",
                                    "PARAMETER_STORE",
                                    "SECRETS_MANAGER",
                                ],
                            },
                        },
                        "required": ["name", "value"],
                    },
                    "description": "Extra environment variables for this build only",
                },
                "buildspec_override": {
                    "type": "string",
                    "description": "Inline buildspec YAML or a path to use instead of the project's",
                },
                "timeout_in_minutes_override": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 2160,
                    "description": "Build timeout in minutes",
                },
            },
            "required": ["project_name", "idempotency_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codebuild.stop_build",
        "provider": "aws",
        "description": "Stop a running CodeBuild build",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Build ID such as my-project:1234abcd, from aws.codebuild.list_builds_for_project",
                }
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codebuild.retry_build",
        "provider": "aws",
        "description": "Start a new CodeBuild build with the same settings as an earlier one",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Build ID such as my-project:1234abcd, from aws.codebuild.list_builds_for_project",
                },
                "idempotency_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it within 5 minutes to retry without a second build",
                    "maxLength": 64,
                },
            },
            "required": ["id", "idempotency_token"],
        },
        "required_scopes": [],
    },
    # --- CodePipeline (pipelines and executions) ---
    {
        "capability_id": "aws.codepipeline.list_pipelines",
        "provider": "aws",
        "description": "List CodePipeline pipelines",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum pipelines per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.get_pipeline",
        "provider": "aws",
        "description": "Get a pipeline's stages and actions; OAuth tokens in action config are withheld",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.get_pipeline_state",
        "provider": "aws",
        "description": "Get the latest status of every stage and action in a pipeline",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.list_pipeline_executions",
        "provider": "aws",
        "description": "List recent executions of a pipeline",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pipeline_name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum executions per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["pipeline_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.get_pipeline_execution",
        "provider": "aws",
        "description": "Get one pipeline execution's status and source revisions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pipeline_name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                },
                "pipeline_execution_id": {
                    "type": "string",
                    "description": "Pipeline execution ID, from aws.codepipeline.list_pipeline_executions",
                },
            },
            "required": ["pipeline_name", "pipeline_execution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.start_pipeline_execution",
        "provider": "aws",
        "description": "Start a pipeline run from the latest source revision",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token of letters, digits and dashes; reuse it to retry safely",
                    "maxLength": 128,
                },
            },
            "required": ["name", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.stop_pipeline_execution",
        "provider": "aws",
        "description": "Stop a running pipeline execution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pipeline_name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                },
                "pipeline_execution_id": {
                    "type": "string",
                    "description": "Pipeline execution ID, from aws.codepipeline.list_pipeline_executions",
                },
                "abandon": {
                    "type": "boolean",
                    "description": "Stop at once without waiting for in-progress actions to finish",
                },
                "reason": {
                    "type": "string",
                    "description": "Why the execution was stopped, shown in the console",
                },
            },
            "required": ["pipeline_name", "pipeline_execution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.retry_stage_execution",
        "provider": "aws",
        "description": "Retry a failed stage in a pipeline execution",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pipeline_name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                },
                "stage_name": {
                    "type": "string",
                    "description": "Stage name, from aws.codepipeline.get_pipeline",
                },
                "pipeline_execution_id": {
                    "type": "string",
                    "description": "Pipeline execution ID, from aws.codepipeline.list_pipeline_executions",
                },
                "retry_mode": {
                    "type": "string",
                    "description": "Which actions to rerun; defaults to FAILED_ACTIONS",
                    "enum": ["FAILED_ACTIONS", "ALL_ACTIONS"],
                },
            },
            "required": ["pipeline_name", "stage_name", "pipeline_execution_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.enable_stage_transition",
        "provider": "aws",
        "description": "Allow revisions to flow into or out of a pipeline stage again",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pipeline_name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                },
                "stage_name": {
                    "type": "string",
                    "description": "Stage name, from aws.codepipeline.get_pipeline",
                },
                "transition_type": {
                    "type": "string",
                    "description": "Which side of the stage",
                    "enum": ["Inbound", "Outbound"],
                },
            },
            "required": ["pipeline_name", "stage_name", "transition_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.codepipeline.disable_stage_transition",
        "provider": "aws",
        "description": "Block revisions from flowing into or out of a pipeline stage",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pipeline_name": {
                    "type": "string",
                    "description": "Pipeline name, from aws.codepipeline.list_pipelines",
                    "x-enum-from": "aws.codepipeline.list_pipelines",
                },
                "stage_name": {
                    "type": "string",
                    "description": "Stage name, from aws.codepipeline.get_pipeline",
                },
                "transition_type": {
                    "type": "string",
                    "description": "Which side of the stage",
                    "enum": ["Inbound", "Outbound"],
                },
                "reason": {
                    "type": "string",
                    "description": "Why the transition is blocked, shown in the console",
                    "maxLength": 300,
                },
            },
            "required": ["pipeline_name", "stage_name", "transition_type", "reason"],
        },
        "required_scopes": [],
    },
    # --- SES v2 (identities, sending, suppression) ---
    {
        "capability_id": "aws.ses.get_account",
        "provider": "aws",
        "description": "Get SES sending status, quotas and whether the account is in the sandbox",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.list_email_identities",
        "provider": "aws",
        "description": "List SES email address and domain identities with verification status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum identities per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.get_email_identity",
        "provider": "aws",
        "description": "Get an SES identity's verification, DKIM records and feedback settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_identity": {
                    "type": "string",
                    "description": "Email address or domain identity, from aws.ses.list_email_identities",
                    "x-enum-from": "aws.ses.list_email_identities",
                }
            },
            "required": ["email_identity"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.create_email_identity",
        "provider": "aws",
        "description": "Start verifying an email address or domain for sending with SES",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_identity": {
                    "type": "string",
                    "description": "Email address or domain to verify, such as example.com",
                },
                "configuration_set_name": {
                    "type": "string",
                    "description": "Default configuration set, from aws.ses.list_configuration_sets",
                    "x-enum-from": "aws.ses.list_configuration_sets",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["email_identity"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.delete_email_identity",
        "provider": "aws",
        "description": "Delete an SES identity so it can no longer send",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_identity": {
                    "type": "string",
                    "description": "Email address or domain identity, from aws.ses.list_email_identities",
                    "x-enum-from": "aws.ses.list_email_identities",
                }
            },
            "required": ["email_identity"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.send_email",
        "provider": "aws",
        "description": "Send an email through SES from a verified identity",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_address": {
                    "type": "string",
                    "description": "Sender address on a verified identity, such as noreply@example.com",
                },
                "to": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Recipient addresses",
                    "maxItems": 50,
                },
                "cc": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "CC addresses",
                    "maxItems": 50,
                },
                "bcc": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "BCC addresses",
                    "maxItems": 50,
                },
                "reply_to": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Reply-to addresses",
                    "maxItems": 50,
                },
                "subject": {"type": "string", "description": "Subject line"},
                "text_body": {"type": "string", "description": "Plain text body"},
                "html_body": {
                    "type": "string",
                    "description": "HTML version of the message, shown by mail clients that render HTML",
                },
                "configuration_set_name": {
                    "type": "string",
                    "description": "Configuration set for event tracking, from aws.ses.list_configuration_sets",
                    "x-enum-from": "aws.ses.list_configuration_sets",
                },
            },
            "required": ["from_address", "subject"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.list_configuration_sets",
        "provider": "aws",
        "description": "List SES configuration sets",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum configuration sets per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.list_suppressed_destinations",
        "provider": "aws",
        "description": "List addresses on the SES account suppression list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "reasons": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["BOUNCE", "COMPLAINT"]},
                    "description": "Only these reasons",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum addresses per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.put_suppressed_destination",
        "provider": "aws",
        "description": "Add an address to the SES suppression list so mail is not sent to it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_address": {
                    "type": "string",
                    "description": "Address to suppress",
                },
                "reason": {
                    "type": "string",
                    "description": "Why the address is suppressed",
                    "enum": ["BOUNCE", "COMPLAINT"],
                },
            },
            "required": ["email_address", "reason"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ses.delete_suppressed_destination",
        "provider": "aws",
        "description": "Remove an address from the SES suppression list",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_address": {
                    "type": "string",
                    "description": "Suppressed address, from aws.ses.list_suppressed_destinations",
                }
            },
            "required": ["email_address"],
        },
        "required_scopes": [],
    },
    # --- ElastiCache (clusters, replication groups, backups) ---
    {
        "capability_id": "aws.elasticache.list_cache_clusters",
        "provider": "aws",
        "description": "List ElastiCache cache clusters with engine, node type and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cache_cluster_id": {
                    "type": "string",
                    "description": "Only this cluster ID",
                },
                "show_cache_node_info": {
                    "type": "boolean",
                    "description": "Include per-node endpoints and status",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 100,
                    "description": "Maximum records per page, 20 to 100",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elasticache.list_replication_groups",
        "provider": "aws",
        "description": "List ElastiCache Redis or Valkey replication groups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "replication_group_id": {
                    "type": "string",
                    "description": "Only this replication group ID",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 100,
                    "description": "Maximum records per page, 20 to 100",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elasticache.list_snapshots",
        "provider": "aws",
        "description": "List ElastiCache backups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "replication_group_id": {
                    "type": "string",
                    "description": "Replication group ID, from aws.elasticache.list_replication_groups",
                    "x-enum-from": "aws.elasticache.list_replication_groups",
                },
                "cache_cluster_id": {
                    "type": "string",
                    "description": "Cache cluster ID, from aws.elasticache.list_cache_clusters",
                    "x-enum-from": "aws.elasticache.list_cache_clusters",
                },
                "snapshot_name": {
                    "type": "string",
                    "description": "Only this snapshot name",
                },
                "snapshot_source": {
                    "type": "string",
                    "description": "Who made the snapshot",
                    "enum": ["user", "system"],
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 50,
                    "description": "Maximum snapshots per page, 20 to 50",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elasticache.create_snapshot",
        "provider": "aws",
        "description": "Back up an ElastiCache replication group or cluster",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "snapshot_name": {"type": "string", "description": "New snapshot name"},
                "replication_group_id": {
                    "type": "string",
                    "description": "Replication group ID, from aws.elasticache.list_replication_groups",
                    "x-enum-from": "aws.elasticache.list_replication_groups",
                },
                "cache_cluster_id": {
                    "type": "string",
                    "description": "Cache cluster ID, from aws.elasticache.list_cache_clusters",
                    "x-enum-from": "aws.elasticache.list_cache_clusters",
                },
                "kms_key_id": {
                    "type": "string",
                    "description": "KMS key to encrypt the snapshot, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
            },
            "required": ["snapshot_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elasticache.delete_snapshot",
        "provider": "aws",
        "description": "Delete an ElastiCache backup",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "snapshot_name": {
                    "type": "string",
                    "description": "Snapshot name, from aws.elasticache.list_snapshots",
                    "x-enum-from": "aws.elasticache.list_snapshots",
                }
            },
            "required": ["snapshot_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elasticache.reboot_cache_cluster",
        "provider": "aws",
        "description": "Reboot nodes in an ElastiCache cluster; cached data may be lost",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cache_cluster_id": {
                    "type": "string",
                    "description": "Cache cluster ID, from aws.elasticache.list_cache_clusters",
                    "x-enum-from": "aws.elasticache.list_cache_clusters",
                },
                "cache_node_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Node IDs to reboot, such as 0001",
                },
            },
            "required": ["cache_cluster_id", "cache_node_ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elasticache.test_failover",
        "provider": "aws",
        "description": "Fail over the primary of a node group to test resilience",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "replication_group_id": {
                    "type": "string",
                    "description": "Replication group ID, from aws.elasticache.list_replication_groups",
                    "x-enum-from": "aws.elasticache.list_replication_groups",
                },
                "node_group_id": {
                    "type": "string",
                    "description": "Node group (shard) ID such as 0001, from list_replication_groups",
                },
            },
            "required": ["replication_group_id", "node_group_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.elasticache.list_events",
        "provider": "aws",
        "description": "List recent ElastiCache events such as failovers and maintenance",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_identifier": {
                    "type": "string",
                    "description": "Only events for this cluster, group or snapshot ID",
                },
                "source_type": {
                    "type": "string",
                    "description": "Kind of source",
                    "enum": [
                        "cache-cluster",
                        "cache-parameter-group",
                        "cache-security-group",
                        "cache-subnet-group",
                        "replication-group",
                        "serverless-cache",
                        "serverless-cache-snapshot",
                        "user",
                        "user-group",
                    ],
                },
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20160,
                    "description": "Minutes of history to return, up to 14 days",
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 100,
                    "description": "Maximum records per page, 20 to 100",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    # --- API Gateway v2 (HTTP and WebSocket APIs) ---
    {
        "capability_id": "aws.apigatewayv2.list_apis",
        "provider": "aws",
        "description": "List API Gateway HTTP and WebSocket APIs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.apigatewayv2.get_api",
        "provider": "aws",
        "description": "Get an API Gateway HTTP or WebSocket API's endpoint and settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_id": {
                    "type": "string",
                    "description": "HTTP or WebSocket API ID, from aws.apigatewayv2.list_apis",
                    "x-enum-from": "aws.apigatewayv2.list_apis",
                }
            },
            "required": ["api_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.apigatewayv2.list_stages",
        "provider": "aws",
        "description": "List stages of an API Gateway HTTP or WebSocket API; stage variable values are withheld",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_id": {
                    "type": "string",
                    "description": "HTTP or WebSocket API ID, from aws.apigatewayv2.list_apis",
                    "x-enum-from": "aws.apigatewayv2.list_apis",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["api_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.apigatewayv2.list_routes",
        "provider": "aws",
        "description": "List routes of an API Gateway HTTP or WebSocket API",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_id": {
                    "type": "string",
                    "description": "HTTP or WebSocket API ID, from aws.apigatewayv2.list_apis",
                    "x-enum-from": "aws.apigatewayv2.list_apis",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["api_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.apigatewayv2.list_integrations",
        "provider": "aws",
        "description": "List backend integrations of an API Gateway HTTP or WebSocket API",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_id": {
                    "type": "string",
                    "description": "HTTP or WebSocket API ID, from aws.apigatewayv2.list_apis",
                    "x-enum-from": "aws.apigatewayv2.list_apis",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["api_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.apigatewayv2.list_deployments",
        "provider": "aws",
        "description": "List deployments of an API Gateway HTTP or WebSocket API",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_id": {
                    "type": "string",
                    "description": "HTTP or WebSocket API ID, from aws.apigatewayv2.list_apis",
                    "x-enum-from": "aws.apigatewayv2.list_apis",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["api_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.apigatewayv2.create_deployment",
        "provider": "aws",
        "description": "Deploy the current routes of an API, optionally to a stage",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_id": {
                    "type": "string",
                    "description": "HTTP or WebSocket API ID, from aws.apigatewayv2.list_apis",
                    "x-enum-from": "aws.apigatewayv2.list_apis",
                },
                "stage_name": {
                    "type": "string",
                    "description": "Stage to point at the new deployment, from aws.apigatewayv2.list_stages",
                },
                "description": {
                    "type": "string",
                    "description": "Deployment description",
                },
            },
            "required": ["api_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.apigatewayv2.delete_api",
        "provider": "aws",
        "description": "Delete an API Gateway HTTP or WebSocket API and all its stages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_id": {
                    "type": "string",
                    "description": "HTTP or WebSocket API ID, from aws.apigatewayv2.list_apis",
                    "x-enum-from": "aws.apigatewayv2.list_apis",
                }
            },
            "required": ["api_id"],
        },
        "required_scopes": [],
    },
    # --- AWS Backup (vaults, plans, jobs) ---
    {
        "capability_id": "aws.backup.list_backup_vaults",
        "provider": "aws",
        "description": "List AWS Backup vaults with recovery point counts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.backup.list_backup_plans",
        "provider": "aws",
        "description": "List AWS Backup plans",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_deleted": {
                    "type": "boolean",
                    "description": "Also list deleted plans",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.backup.list_backup_jobs",
        "provider": "aws",
        "description": "List AWS Backup jobs with status and size",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "by_state": {
                    "type": "string",
                    "description": "Only jobs in this state",
                    "enum": [
                        "CREATED",
                        "PENDING",
                        "RUNNING",
                        "ABORTING",
                        "ABORTED",
                        "COMPLETED",
                        "FAILED",
                        "EXPIRED",
                        "PARTIAL",
                    ],
                },
                "by_resource_arn": {
                    "type": "string",
                    "description": "Only jobs for this resource ARN",
                },
                "by_backup_vault_name": {
                    "type": "string",
                    "description": "Backup vault name, from aws.backup.list_backup_vaults",
                    "x-enum-from": "aws.backup.list_backup_vaults",
                },
                "by_created_after": {
                    "type": "string",
                    "description": "Only jobs created after this ISO 8601 time",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.backup.describe_backup_job",
        "provider": "aws",
        "description": "Get an AWS Backup job's status, progress and recovery point",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "backup_job_id": {
                    "type": "string",
                    "description": "Backup job ID, from aws.backup.list_backup_jobs or start_backup_job",
                }
            },
            "required": ["backup_job_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.backup.start_backup_job",
        "provider": "aws",
        "description": "Start an on-demand AWS Backup job for one resource",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "backup_vault_name": {
                    "type": "string",
                    "description": "Backup vault name, from aws.backup.list_backup_vaults",
                    "x-enum-from": "aws.backup.list_backup_vaults",
                },
                "resource_arn": {
                    "type": "string",
                    "description": "ARN of the resource to back up, such as an EBS volume or RDS DB",
                },
                "iam_role_arn": {
                    "type": "string",
                    "description": "IAM role AWS Backup assumes, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "idempotency_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry without a second job",
                },
                "delete_after_days": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Days to keep the recovery point",
                },
            },
            "required": [
                "backup_vault_name",
                "resource_arn",
                "iam_role_arn",
                "idempotency_token",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.backup.stop_backup_job",
        "provider": "aws",
        "description": "Cancel a running AWS Backup job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "backup_job_id": {
                    "type": "string",
                    "description": "Backup job ID, from aws.backup.list_backup_jobs or start_backup_job",
                }
            },
            "required": ["backup_job_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.backup.list_recovery_points_by_backup_vault",
        "provider": "aws",
        "description": "List recovery points stored in an AWS Backup vault",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "backup_vault_name": {
                    "type": "string",
                    "description": "Backup vault name, from aws.backup.list_backup_vaults",
                    "x-enum-from": "aws.backup.list_backup_vaults",
                },
                "by_resource_arn": {
                    "type": "string",
                    "description": "Only recovery points for this resource ARN",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum items per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["backup_vault_name"],
        },
        "required_scopes": [],
    },
    # --- EFS (file systems) ---
    {
        "capability_id": "aws.efs.list_file_systems",
        "provider": "aws",
        "description": "List EFS file systems with size, mode and lifecycle state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_system_id": {
                    "type": "string",
                    "description": "Only this file system ID",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum file systems per page",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.efs.list_mount_targets",
        "provider": "aws",
        "description": "List the mount targets of an EFS file system",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_system_id": {
                    "type": "string",
                    "description": "File system ID such as fs-0123abcd, from aws.efs.list_file_systems",
                    "x-enum-from": "aws.efs.list_file_systems",
                },
                "max_items": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum mount targets per page",
                },
                "marker": {
                    "type": "string",
                    "description": "marker from the previous page",
                },
            },
            "required": ["file_system_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.efs.list_access_points",
        "provider": "aws",
        "description": "List the access points of an EFS file system",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_system_id": {
                    "type": "string",
                    "description": "File system ID such as fs-0123abcd, from aws.efs.list_file_systems",
                    "x-enum-from": "aws.efs.list_file_systems",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum access points per page",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["file_system_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.efs.create_file_system",
        "provider": "aws",
        "description": "Create an EFS file system",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "creation_token": {
                    "type": "string",
                    "description": "Idempotency token up to 64 characters; reuse it to retry safely",
                    "maxLength": 64,
                },
                "performance_mode": {
                    "type": "string",
                    "description": "Performance mode; defaults to generalPurpose",
                    "enum": ["generalPurpose", "maxIO"],
                },
                "throughput_mode": {
                    "type": "string",
                    "description": "Throughput mode; defaults to bursting",
                    "enum": ["bursting", "provisioned", "elastic"],
                },
                "provisioned_throughput_in_mibps": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Throughput in MiB/s for provisioned mode",
                },
                "encrypted": {"type": "boolean", "description": "Encrypt data at rest"},
                "kms_key_id": {
                    "type": "string",
                    "description": "KMS key for encryption, from aws.kms.list_keys",
                    "x-enum-from": "aws.kms.list_keys",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["creation_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.efs.delete_file_system",
        "provider": "aws",
        "description": "Delete an EFS file system and all its data; remove mount targets first",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_system_id": {
                    "type": "string",
                    "description": "File system ID such as fs-0123abcd, from aws.efs.list_file_systems",
                    "x-enum-from": "aws.efs.list_file_systems",
                }
            },
            "required": ["file_system_id"],
        },
        "required_scopes": [],
    },
    # --- SQS, Lambda and IAM additions ---
    {
        "capability_id": "aws.sqs.set_queue_attributes",
        "provider": "aws",
        "description": "Change SQS queue settings such as visibility timeout, retention or redrive policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                },
                "attributes": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Attribute name to string value map, such as VisibilityTimeout to 60",
                },
            },
            "required": ["queue_url", "attributes"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.add_permission",
        "provider": "aws",
        "description": "Grant a service or account permission to invoke a Lambda function",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "statement_id": {
                    "type": "string",
                    "description": "Unique ID for the new policy statement",
                },
                "principal": {
                    "type": "string",
                    "description": "Who may invoke, such as s3.amazonaws.com or an account ID",
                },
                "action": {
                    "type": "string",
                    "description": "Action to allow; defaults to lambda:InvokeFunction",
                },
                "source_arn": {
                    "type": "string",
                    "description": "Only allow calls from this resource ARN, such as an S3 bucket",
                },
                "source_account": {
                    "type": "string",
                    "description": "Only allow calls from resources owned by this account ID",
                },
                "qualifier": {
                    "type": "string",
                    "description": "Version or alias to grant on",
                },
                "function_url_auth_type": {
                    "type": "string",
                    "description": "Auth type when the action is lambda:InvokeFunctionUrl",
                    "enum": ["NONE", "AWS_IAM"],
                },
            },
            "required": ["function_name", "statement_id", "principal"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.lambda.remove_permission",
        "provider": "aws",
        "description": "Remove a statement from a Lambda function's resource-based policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_name": {
                    "type": "string",
                    "description": "Function name or ARN, from aws.lambda.list_functions",
                    "x-enum-from": "aws.lambda.list_functions",
                },
                "statement_id": {
                    "type": "string",
                    "description": "Statement ID (Sid), from aws.lambda.get_policy",
                },
                "qualifier": {
                    "type": "string",
                    "description": "Version or alias the statement applies to",
                },
            },
            "required": ["function_name", "statement_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.get_role_policy",
        "provider": "aws",
        "description": "Get the document of an inline policy embedded in an IAM role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "policy_name": {
                    "type": "string",
                    "description": "Inline policy name, from aws.iam.list_role_policies",
                },
            },
            "required": ["role_name", "policy_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.put_role_policy",
        "provider": "aws",
        "description": "Create or replace an inline policy embedded in an IAM role",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "policy_name": {
                    "type": "string",
                    "description": "Inline policy name to create or replace",
                },
                "policy_document": {
                    "type": ["object", "string"],
                    "description": "IAM policy document as JSON object or JSON string",
                },
            },
            "required": ["role_name", "policy_name", "policy_document"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.iam.delete_role_policy",
        "provider": "aws",
        "description": "Delete an inline policy from an IAM role",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_name": {
                    "type": "string",
                    "description": "IAM role name, from aws.iam.list_roles",
                    "x-enum-from": "aws.iam.list_roles",
                },
                "policy_name": {
                    "type": "string",
                    "description": "Inline policy name, from aws.iam.list_role_policies",
                },
            },
            "required": ["role_name", "policy_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.ecs.register_task_definition",
        "provider": "aws",
        "description": "Register a new ECS task definition revision, such as one with a new image",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "family": {
                    "type": "string",
                    "description": "Task definition family, from aws.ecs.list_task_definitions",
                },
                "container_definitions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "minItems": 1,
                    "description": "containerDefinitions in the ECS API shape, as in the current revision",
                },
                "cpu": {
                    "type": "string",
                    "description": "Task CPU units, such as 256 or 1 vCPU; required for Fargate",
                },
                "memory": {
                    "type": "string",
                    "description": "Task memory in MiB, such as 512; required for Fargate",
                },
                "network_mode": {
                    "type": "string",
                    "enum": ["bridge", "host", "awsvpc", "none"],
                    "description": "Docker network mode; Fargate needs awsvpc",
                },
                "requires_compatibilities": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["EC2", "FARGATE", "EXTERNAL"]},
                    "description": "Launch types this revision must be valid for",
                },
                "task_role_arn": {
                    "type": "string",
                    "description": "IAM role ARN the containers assume, from aws.iam.list_roles",
                },
                "execution_role_arn": {
                    "type": "string",
                    "description": "IAM role ARN ECS uses to pull images and write logs",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["family", "container_definitions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.create_change_set",
        "provider": "aws",
        "description": "Create a CloudFormation change set to preview stack changes before applying",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "change_set_name": {
                    "type": "string",
                    "description": "Name for the change set, unique within the stack",
                },
                "change_set_type": {
                    "type": "string",
                    "enum": ["CREATE", "UPDATE", "IMPORT"],
                    "description": "CREATE for a new stack; defaults to UPDATE",
                },
                "template_body": {
                    "type": ["object", "string"],
                    "description": "Template as a JSON object, or JSON or YAML text",
                },
                "template_url": {
                    "type": "string",
                    "description": "HTTPS URL of a template stored in S3",
                },
                "use_previous_template": {
                    "type": "boolean",
                    "description": "Keep the current template and change only parameters",
                },
                "parameters": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Template parameter name to value map",
                },
                "capabilities": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "CAPABILITY_IAM",
                            "CAPABILITY_NAMED_IAM",
                            "CAPABILITY_AUTO_EXPAND",
                        ],
                    },
                    "description": "Acknowledged capabilities, such as CAPABILITY_IAM or CAPABILITY_NAMED_IAM",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
                "description": {
                    "type": "string",
                    "description": "Note shown with the change set in the console",
                },
                "client_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["stack_name", "change_set_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.list_change_sets",
        "provider": "aws",
        "description": "List change sets for a CloudFormation stack",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID, from aws.cloudformation.list_stacks",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["stack_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.describe_change_set",
        "provider": "aws",
        "description": "Show the resource changes a CloudFormation change set would make",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "change_set_name": {
                    "type": "string",
                    "description": "Change set name or ARN, from aws.cloudformation.list_change_sets",
                },
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID; required when change_set_name is a name",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "next_token": {
                    "type": "string",
                    "description": "next_token from the previous page",
                },
            },
            "required": ["change_set_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.execute_change_set",
        "provider": "aws",
        "description": "Apply a CloudFormation change set to its stack",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "change_set_name": {
                    "type": "string",
                    "description": "Change set name or ARN, from aws.cloudformation.list_change_sets",
                },
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID; required when change_set_name is a name",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["change_set_name", "client_request_token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.cloudformation.delete_change_set",
        "provider": "aws",
        "description": "Delete a CloudFormation change set without applying it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "change_set_name": {
                    "type": "string",
                    "description": "Change set name or ARN, from aws.cloudformation.list_change_sets",
                },
                "stack_name": {
                    "type": "string",
                    "description": "Stack name or ID; required when change_set_name is a name",
                    "x-enum-from": "aws.cloudformation.list_stacks",
                },
            },
            "required": ["change_set_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.rds.create_db_instance",
        "provider": "aws",
        "description": "Create an RDS DB instance; the master password is kept in Secrets Manager",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "db_instance_identifier": {
                    "type": "string",
                    "description": "Identifier for the new instance",
                },
                "db_instance_class": {
                    "type": "string",
                    "description": "Instance class, such as db.t3.medium",
                },
                "engine": {
                    "type": "string",
                    "description": "Database engine, such as postgres, mysql or aurora-postgresql",
                },
                "engine_version": {
                    "type": "string",
                    "description": "Engine version, such as 16.3; omit for the default",
                },
                "allocated_storage": {
                    "type": "integer",
                    "minimum": 5,
                    "description": "Storage in GiB; not used for Aurora",
                },
                "storage_type": {
                    "type": "string",
                    "enum": ["gp2", "gp3", "io1", "io2", "standard"],
                    "description": "EBS storage type; gp3 is the general purpose default",
                },
                "master_username": {
                    "type": "string",
                    "description": "Admin user name; RDS generates its password in Secrets Manager",
                },
                "db_name": {
                    "type": "string",
                    "description": "Initial database to create inside the instance",
                },
                "db_cluster_identifier": {
                    "type": "string",
                    "description": "Aurora cluster to join, from aws.rds.describe_db_clusters",
                    "x-enum-from": "aws.rds.describe_db_clusters",
                },
                "db_subnet_group_name": {
                    "type": "string",
                    "description": "Subnet group, from aws.rds.describe_db_subnet_groups",
                    "x-enum-from": "aws.rds.describe_db_subnet_groups",
                },
                "vpc_security_group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Security group IDs, from aws.ec2.list_security_groups",
                },
                "backup_retention_period": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 35,
                    "description": "Days to keep automated backups; 0 turns them off",
                },
                "multi_az": {
                    "type": "boolean",
                    "description": "Run a standby in another availability zone",
                },
                "publicly_accessible": {
                    "type": "boolean",
                    "description": "Give the instance a public endpoint",
                },
                "storage_encrypted": {
                    "type": "boolean",
                    "description": "Encrypt storage with the default RDS KMS key",
                },
                "deletion_protection": {
                    "type": "boolean",
                    "description": "Block deletes until this is turned off",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Tag key to value map",
                },
            },
            "required": ["db_instance_identifier", "db_instance_class", "engine"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.batch_get_item",
        "provider": "aws",
        "description": "Read up to 100 items from one or more DynamoDB tables",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_items": {
                    "type": "object",
                    "additionalProperties": {"type": "object"},
                    "description": "Table name to {Keys: [...]} map in DynamoDB JSON",
                },
            },
            "required": ["request_items"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.batch_write_item",
        "provider": "aws",
        "description": "Put or delete up to 25 items across DynamoDB tables",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_items": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "array",
                        "items": {"type": "object"},
                    },
                    "description": "Table name to PutRequest or DeleteRequest list in DynamoDB JSON",
                },
            },
            "required": ["request_items"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.dynamodb.transact_write_items",
        "provider": "aws",
        "description": "Apply up to 100 DynamoDB writes as one all-or-nothing transaction",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transact_items": {
                    "type": "array",
                    "items": {"type": "object"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Put, Update, Delete or ConditionCheck actions in the API shape",
                },
                "client_request_token": {
                    "type": "string",
                    "description": "Idempotency token; reuse it to retry the same request safely",
                },
            },
            "required": ["transact_items"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.send_message_batch",
        "provider": "aws",
        "description": "Send up to 10 messages to an SQS queue in one call",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                },
                "entries": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10,
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {
                                "type": "string",
                                "description": "Your ID for this entry, unique in the batch",
                            },
                            "message_body": {
                                "type": "string",
                                "description": "Message body text",
                            },
                            "delay_seconds": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 900,
                                "description": "Seconds to delay delivery",
                            },
                            "message_attributes": {
                                "type": "object",
                                "description": "MessageAttributes map in the API shape",
                            },
                            "message_group_id": {
                                "type": "string",
                                "description": "Message group for FIFO queues",
                            },
                            "message_deduplication_id": {
                                "type": "string",
                                "description": "Deduplication ID for FIFO queues without content dedup",
                            },
                        },
                        "required": ["id", "message_body"],
                    },
                    "description": "Messages to send; the whole batch is capped at 256 KiB",
                },
            },
            "required": ["queue_url", "entries"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.sqs.delete_message_batch",
        "provider": "aws",
        "description": "Delete up to 10 received messages from an SQS queue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queue_url": {
                    "type": "string",
                    "description": "Queue URL, from aws.sqs.list_queues",
                    "x-enum-from": "aws.sqs.list_queues",
                },
                "entries": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10,
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {
                                "type": "string",
                                "description": "Your ID for this entry, unique in the batch",
                            },
                            "receipt_handle": {
                                "type": "string",
                                "description": "Receipt handle, from aws.sqs.receive_message",
                            },
                        },
                        "required": ["id", "receipt_handle"],
                    },
                    "description": "Messages to delete",
                },
            },
            "required": ["queue_url", "entries"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.create_log_stream",
        "provider": "aws",
        "description": "Create a log stream in a CloudWatch log group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                },
                "log_stream_name": {
                    "type": "string",
                    "description": "Name for the new stream, unique in the group",
                },
            },
            "required": ["log_group_name", "log_stream_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "aws.logs.put_log_events",
        "provider": "aws",
        "description": "Write events to a CloudWatch log stream",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_group_name": {
                    "type": "string",
                    "description": "Log group name, from aws.logs.list_log_groups",
                    "x-enum-from": "aws.logs.list_log_groups",
                },
                "log_stream_name": {
                    "type": "string",
                    "description": "Log stream name, from aws.logs.describe_log_streams",
                },
                "events": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10000,
                    "items": {
                        "type": "object",
                        "properties": {
                            "timestamp": {
                                "type": "integer",
                                "minimum": 0,
                                "description": "Event time in epoch milliseconds",
                            },
                            "message": {
                                "type": "string",
                                "description": "Log line text",
                            },
                        },
                        "required": ["timestamp", "message"],
                    },
                    "description": "Events to write, within the last 14 days; sent oldest first",
                },
            },
            "required": ["log_group_name", "log_stream_name", "events"],
        },
        "required_scopes": [],
    },
]
