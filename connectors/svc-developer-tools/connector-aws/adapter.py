"""AWS adapter — pure business logic for AWS service APIs via boto3.

Covers STS, S3, EC2, Lambda, IAM, CloudWatch (metrics and Logs), RDS,
Route 53, DynamoDB, SQS, SNS, ECS, CloudFormation, Secrets Manager, KMS,
ECR, Systems Manager, CloudFront, ACM, Elastic Load Balancing v2,
EC2 Auto Scaling, Step Functions, EventBridge, EKS, Cost Explorer,
CloudTrail, Kinesis Data Streams, Athena, CodeBuild, CodePipeline, SES v2,
ElastiCache, API Gateway v2, AWS Backup and EFS.
Auth: AWS access key + secret access key (optionally a session token and region).
Credentials shape: {"access_key_id", "secret_access_key", "region",
"session_token" (optional)}.
"""

import base64
import json
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    probe_verify,
)

DEFAULT_REGION = "us-east-1"

# Transient AWS error codes that callers should retry.
_RETRYABLE_CODES = {
    "Throttling",
    "ThrottlingException",
    "RequestLimitExceeded",
    "TooManyRequestsException",
    "ProvisionedThroughputExceededException",
    "RequestThrottled",
    "SlowDown",
}

_AUTH_ERROR_CODES = {
    "AuthFailure",
    "InvalidClientTokenId",
    "SignatureDoesNotMatch",
    "ExpiredToken",
    "UnauthorizedOperation",
    "AccessDenied",
    "AccessDeniedException",
    "InvalidAccessKeyId",
}

_S3_COPY_HEADERS = (
    "ContentType",
    "CacheControl",
    "ContentDisposition",
    "ContentEncoding",
    "ContentLanguage",
)

_NOT_FOUND_CODES = {
    "ResourceNotFound",
    "NoSuchBucket",
    "NoSuchKey",
    "ResourceNotFoundException",
    "InvalidInstanceID.NotFound",
    "InvalidLambdaFunctionName",
    "NoSuchTagSet",
    "NoSuchBucketPolicy",
    "NoSuchLifecycleConfiguration",
    "NoSuchCORSConfiguration",
    "NoSuchPublicAccessBlockConfiguration",
    "ServerSideEncryptionConfigurationNotFoundError",
    "NoSuchUpload",
    "NoSuchVersion",
    "NoSuchEntity",
    "DBInstanceNotFound",
    "DBSnapshotNotFound",
    "DBClusterNotFoundFault",
    "DBClusterSnapshotNotFoundFault",
    "DBSubnetGroupNotFoundFault",
    "NoSuchHostedZone",
    "NoSuchHealthCheck",
    "NoSuchChange",
    "AWS.SimpleQueueService.NonExistentQueue",
    "QueueDoesNotExist",
    "NotFound",
    "NotFoundException",
    "ClusterNotFoundException",
    "ServiceNotFoundException",
    "RepositoryNotFoundException",
    "ImageNotFoundException",
    "LifecyclePolicyNotFoundException",
    "RepositoryPolicyNotFoundException",
    "ScanNotFoundException",
    "ParameterNotFound",
    "InvocationDoesNotExist",
    "AutomationExecutionNotFoundException",
    "NoSuchDistribution",
    "NoSuchInvalidation",
    "NoSuchResource",
    "LoadBalancerNotFound",
    "TargetGroupNotFound",
    "ListenerNotFound",
    "RuleNotFound",
    "StateMachineDoesNotExist",
    "ExecutionDoesNotExist",
    "ActivityDoesNotExist",
    "TrailNotFoundException",
    "PipelineNotFoundException",
    "PipelineExecutionNotFoundException",
    "StageNotFoundException",
    "CacheClusterNotFound",
    "ReplicationGroupNotFoundFault",
    "SnapshotNotFoundFault",
    "FileSystemNotFound",
    "MountTargetNotFound",
    "AccessPointNotFound",
}


class AWSAdapter:
    """Adapter that fans out to boto3 service clients.

    A factory hook keeps the adapter testable: tests can override
    ``client_factory`` to return mocks without monkey-patching boto3 globally.
    """

    def __init__(self, client_factory=None):
        self._client_factory = client_factory or self._default_client_factory

    # --- Public entrypoint ---------------------------------------------------

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Identity / Verify
            "aws.get_caller_identity": self._sts_get_caller_identity,
            "aws.sts.get_access_key_info": self._sts_get_access_key_info,
            # S3
            "aws.s3.list_buckets": self._s3_list_buckets,
            "aws.s3.list_objects": self._s3_list_objects,
            "aws.s3.get_object_metadata": self._s3_get_object_metadata,
            "aws.s3.get_object": self._s3_get_object,
            "aws.s3.put_object": self._s3_put_object,
            "aws.s3.delete_object": self._s3_delete_object,
            "aws.s3.create_bucket": self._s3_create_bucket,
            "aws.s3.delete_bucket": self._s3_delete_bucket,
            # EC2
            "aws.ec2.list_instances": self._ec2_list_instances,
            "aws.ec2.describe_instance": self._ec2_describe_instance,
            "aws.ec2.start_instance": self._ec2_start_instance,
            "aws.ec2.stop_instance": self._ec2_stop_instance,
            "aws.ec2.reboot_instance": self._ec2_reboot_instance,
            "aws.ec2.terminate_instance": self._ec2_terminate_instance,
            "aws.ec2.list_security_groups": self._ec2_list_security_groups,
            "aws.ec2.list_volumes": self._ec2_list_volumes,
            "aws.ec2.create_snapshot": self._ec2_create_snapshot,
            # Lambda
            "aws.lambda.list_functions": self._lambda_list_functions,
            "aws.lambda.get_function": self._lambda_get_function,
            "aws.lambda.invoke": self._lambda_invoke,
            "aws.lambda.update_function_code": self._lambda_update_function_code,
            # RDS
            "aws.rds.describe_db_instances": self._rds_describe_db_instances,
            "aws.rds.start_db_instance": self._rds_start_db_instance,
            "aws.rds.stop_db_instance": self._rds_stop_db_instance,
            "aws.rds.create_db_snapshot": self._rds_create_db_snapshot,
            # IAM
            "aws.iam.list_users": self._iam_list_users,
            "aws.iam.list_roles": self._iam_list_roles,
            # CloudWatch Logs
            "aws.logs.list_log_groups": self._logs_list_log_groups,
            "aws.logs.filter_log_events": self._logs_filter_log_events,
            # CloudWatch metrics
            "aws.cloudwatch.get_metric_statistics": self._cw_get_metric_statistics,
            # Route53
            "aws.route53.list_hosted_zones": self._r53_list_hosted_zones,
            "aws.route53.list_resource_record_sets": self._r53_list_record_sets,
            "aws.route53.change_resource_record_sets": self._r53_change_record_sets,
            "aws.s3.copy_object": self._s3_copy_object,
            "aws.s3.delete_objects": self._s3_delete_objects,
            "aws.s3.list_object_versions": self._s3_list_object_versions,
            "aws.s3.get_bucket_location": self._s3_get_bucket_location,
            "aws.s3.get_bucket_versioning": self._s3_get_bucket_versioning,
            "aws.s3.put_bucket_versioning": self._s3_put_bucket_versioning,
            "aws.s3.get_bucket_tagging": self._s3_get_bucket_tagging,
            "aws.s3.put_bucket_tagging": self._s3_put_bucket_tagging,
            "aws.s3.delete_bucket_tagging": self._s3_delete_bucket_tagging,
            "aws.s3.get_bucket_policy": self._s3_get_bucket_policy,
            "aws.s3.put_bucket_policy": self._s3_put_bucket_policy,
            "aws.s3.delete_bucket_policy": self._s3_delete_bucket_policy,
            "aws.s3.get_bucket_lifecycle": self._s3_get_bucket_lifecycle,
            "aws.s3.put_bucket_lifecycle": self._s3_put_bucket_lifecycle,
            "aws.s3.delete_bucket_lifecycle": self._s3_delete_bucket_lifecycle,
            "aws.s3.get_bucket_encryption": self._s3_get_bucket_encryption,
            "aws.s3.get_public_access_block": self._s3_get_public_access_block,
            "aws.s3.put_public_access_block": self._s3_put_public_access_block,
            "aws.s3.delete_public_access_block": self._s3_delete_public_access_block,
            "aws.s3.get_bucket_cors": self._s3_get_bucket_cors,
            "aws.s3.put_bucket_cors": self._s3_put_bucket_cors,
            "aws.s3.delete_bucket_cors": self._s3_delete_bucket_cors,
            "aws.s3.get_object_tagging": self._s3_get_object_tagging,
            "aws.s3.put_object_tagging": self._s3_put_object_tagging,
            "aws.s3.delete_object_tagging": self._s3_delete_object_tagging,
            "aws.s3.list_multipart_uploads": self._s3_list_multipart_uploads,
            "aws.s3.abort_multipart_upload": self._s3_abort_multipart_upload,
            "aws.ec2.list_images": self._ec2_list_images,
            "aws.ec2.list_vpcs": self._ec2_list_vpcs,
            "aws.ec2.list_subnets": self._ec2_list_subnets,
            "aws.ec2.list_key_pairs": self._ec2_list_key_pairs,
            "aws.ec2.list_snapshots": self._ec2_list_snapshots,
            "aws.ec2.list_addresses": self._ec2_list_addresses,
            "aws.ec2.list_regions": self._ec2_list_regions,
            "aws.ec2.list_availability_zones": self._ec2_list_availability_zones,
            "aws.ec2.list_route_tables": self._ec2_list_route_tables,
            "aws.ec2.list_internet_gateways": self._ec2_list_internet_gateways,
            "aws.ec2.list_nat_gateways": self._ec2_list_nat_gateways,
            "aws.ec2.list_network_interfaces": self._ec2_list_network_interfaces,
            "aws.ec2.list_launch_templates": self._ec2_list_launch_templates,
            "aws.ec2.list_instance_status": self._ec2_list_instance_status,
            "aws.ec2.list_instance_types": self._ec2_list_instance_types,
            "aws.ec2.get_console_output": self._ec2_get_console_output,
            "aws.ec2.run_instances": self._ec2_run_instances,
            "aws.ec2.create_tags": self._ec2_create_tags,
            "aws.ec2.delete_tags": self._ec2_delete_tags,
            "aws.ec2.create_security_group": self._ec2_create_security_group,
            "aws.ec2.delete_security_group": self._ec2_delete_security_group,
            "aws.ec2.authorize_security_group_ingress": self._ec2_authorize_sg_ingress,
            "aws.ec2.revoke_security_group_ingress": self._ec2_revoke_sg_ingress,
            "aws.ec2.authorize_security_group_egress": self._ec2_authorize_sg_egress,
            "aws.ec2.revoke_security_group_egress": self._ec2_revoke_sg_egress,
            "aws.ec2.create_volume": self._ec2_create_volume,
            "aws.ec2.delete_volume": self._ec2_delete_volume,
            "aws.ec2.attach_volume": self._ec2_attach_volume,
            "aws.ec2.detach_volume": self._ec2_detach_volume,
            "aws.ec2.delete_snapshot": self._ec2_delete_snapshot,
            "aws.ec2.allocate_address": self._ec2_allocate_address,
            "aws.ec2.release_address": self._ec2_release_address,
            "aws.ec2.associate_address": self._ec2_associate_address,
            "aws.ec2.disassociate_address": self._ec2_disassociate_address,
            "aws.ec2.import_key_pair": self._ec2_import_key_pair,
            "aws.ec2.delete_key_pair": self._ec2_delete_key_pair,
            "aws.ec2.create_image": self._ec2_create_image,
            "aws.ec2.deregister_image": self._ec2_deregister_image,
            "aws.ec2.modify_instance_type": self._ec2_modify_instance_type,
            "aws.lambda.get_function_configuration": (
                self._lambda_get_function_configuration
            ),
            "aws.lambda.update_function_configuration": (
                self._lambda_update_function_configuration
            ),
            "aws.lambda.create_function": self._lambda_create_function,
            "aws.lambda.delete_function": self._lambda_delete_function,
            "aws.lambda.publish_version": self._lambda_publish_version,
            "aws.lambda.list_versions_by_function": (
                self._lambda_list_versions_by_function
            ),
            "aws.lambda.list_aliases": self._lambda_list_aliases,
            "aws.lambda.create_alias": self._lambda_create_alias,
            "aws.lambda.update_alias": self._lambda_update_alias,
            "aws.lambda.delete_alias": self._lambda_delete_alias,
            "aws.lambda.list_event_source_mappings": (
                self._lambda_list_event_source_mappings
            ),
            "aws.lambda.put_function_concurrency": (
                self._lambda_put_function_concurrency
            ),
            "aws.lambda.delete_function_concurrency": (
                self._lambda_delete_function_concurrency
            ),
            "aws.lambda.get_policy": self._lambda_get_policy,
            "aws.lambda.list_layers": self._lambda_list_layers,
            "aws.lambda.list_tags": self._lambda_list_tags,
            "aws.lambda.tag_resource": self._lambda_tag_resource,
            "aws.lambda.untag_resource": self._lambda_untag_resource,
            "aws.lambda.list_function_url_configs": (
                self._lambda_list_function_url_configs
            ),
            "aws.iam.get_user": self._iam_get_user,
            "aws.iam.get_role": self._iam_get_role,
            "aws.iam.list_groups": self._iam_list_groups,
            "aws.iam.list_policies": self._iam_list_policies,
            "aws.iam.get_policy": self._iam_get_policy,
            "aws.iam.get_policy_version": self._iam_get_policy_version,
            "aws.iam.list_attached_user_policies": (
                self._iam_list_attached_user_policies
            ),
            "aws.iam.list_attached_role_policies": (
                self._iam_list_attached_role_policies
            ),
            "aws.iam.list_user_policies": self._iam_list_user_policies,
            "aws.iam.list_role_policies": self._iam_list_role_policies,
            "aws.iam.list_access_keys": self._iam_list_access_keys,
            "aws.iam.get_account_summary": self._iam_get_account_summary,
            "aws.iam.list_mfa_devices": self._iam_list_mfa_devices,
            "aws.iam.list_groups_for_user": self._iam_list_groups_for_user,
            "aws.iam.list_instance_profiles": self._iam_list_instance_profiles,
            "aws.iam.attach_role_policy": self._iam_attach_role_policy,
            "aws.iam.detach_role_policy": self._iam_detach_role_policy,
            "aws.iam.attach_user_policy": self._iam_attach_user_policy,
            "aws.iam.detach_user_policy": self._iam_detach_user_policy,
            "aws.iam.create_role": self._iam_create_role,
            "aws.iam.delete_role": self._iam_delete_role,
            "aws.iam.create_user": self._iam_create_user,
            "aws.iam.delete_user": self._iam_delete_user,
            "aws.iam.add_user_to_group": self._iam_add_user_to_group,
            "aws.iam.remove_user_from_group": self._iam_remove_user_from_group,
            "aws.iam.update_access_key": self._iam_update_access_key,
            "aws.iam.delete_access_key": self._iam_delete_access_key,
            "aws.iam.create_policy": self._iam_create_policy,
            "aws.iam.delete_policy": self._iam_delete_policy,
            "aws.iam.update_assume_role_policy": self._iam_update_assume_role_policy,
            "aws.logs.describe_log_streams": self._logs_describe_log_streams,
            "aws.logs.get_log_events": self._logs_get_log_events,
            "aws.logs.create_log_group": self._logs_create_log_group,
            "aws.logs.delete_log_group": self._logs_delete_log_group,
            "aws.logs.put_retention_policy": self._logs_put_retention_policy,
            "aws.logs.delete_retention_policy": self._logs_delete_retention_policy,
            "aws.logs.start_query": self._logs_start_query,
            "aws.logs.get_query_results": self._logs_get_query_results,
            "aws.logs.stop_query": self._logs_stop_query,
            "aws.logs.describe_metric_filters": self._logs_describe_metric_filters,
            "aws.logs.describe_subscription_filters": (
                self._logs_describe_subscription_filters
            ),
            "aws.cloudwatch.list_metrics": self._cw_list_metrics,
            "aws.cloudwatch.get_metric_data": self._cw_get_metric_data,
            "aws.cloudwatch.describe_alarms": self._cw_describe_alarms,
            "aws.cloudwatch.describe_alarm_history": self._cw_describe_alarm_history,
            "aws.cloudwatch.put_metric_alarm": self._cw_put_metric_alarm,
            "aws.cloudwatch.delete_alarms": self._cw_delete_alarms,
            "aws.cloudwatch.set_alarm_state": self._cw_set_alarm_state,
            "aws.cloudwatch.enable_alarm_actions": self._cw_enable_alarm_actions,
            "aws.cloudwatch.disable_alarm_actions": self._cw_disable_alarm_actions,
            "aws.cloudwatch.put_metric_data": self._cw_put_metric_data,
            "aws.cloudwatch.list_dashboards": self._cw_list_dashboards,
            "aws.cloudwatch.get_dashboard": self._cw_get_dashboard,
            "aws.cloudwatch.put_dashboard": self._cw_put_dashboard,
            "aws.cloudwatch.delete_dashboards": self._cw_delete_dashboards,
            "aws.rds.reboot_db_instance": self._rds_reboot_db_instance,
            "aws.rds.describe_db_snapshots": self._rds_describe_db_snapshots,
            "aws.rds.delete_db_snapshot": self._rds_delete_db_snapshot,
            "aws.rds.describe_db_clusters": self._rds_describe_db_clusters,
            "aws.rds.start_db_cluster": self._rds_start_db_cluster,
            "aws.rds.stop_db_cluster": self._rds_stop_db_cluster,
            "aws.rds.create_db_cluster_snapshot": self._rds_create_db_cluster_snapshot,
            "aws.rds.describe_db_cluster_snapshots": (
                self._rds_describe_db_cluster_snapshots
            ),
            "aws.rds.modify_db_instance": self._rds_modify_db_instance,
            "aws.rds.delete_db_instance": self._rds_delete_db_instance,
            "aws.rds.describe_events": self._rds_describe_events,
            "aws.rds.describe_db_subnet_groups": self._rds_describe_db_subnet_groups,
            "aws.rds.restore_db_instance_from_db_snapshot": (
                self._rds_restore_db_instance_from_db_snapshot
            ),
            "aws.route53.get_hosted_zone": self._r53_get_hosted_zone,
            "aws.route53.create_hosted_zone": self._r53_create_hosted_zone,
            "aws.route53.delete_hosted_zone": self._r53_delete_hosted_zone,
            "aws.route53.get_change": self._r53_get_change,
            "aws.route53.list_health_checks": self._r53_list_health_checks,
            "aws.route53.get_health_check_status": self._r53_get_health_check_status,
            "aws.route53.create_health_check": self._r53_create_health_check,
            "aws.route53.delete_health_check": self._r53_delete_health_check,
            "aws.dynamodb.list_tables": self._ddb_list_tables,
            "aws.dynamodb.describe_table": self._ddb_describe_table,
            "aws.dynamodb.get_item": self._ddb_get_item,
            "aws.dynamodb.put_item": self._ddb_put_item,
            "aws.dynamodb.update_item": self._ddb_update_item,
            "aws.dynamodb.delete_item": self._ddb_delete_item,
            "aws.dynamodb.query": self._ddb_query,
            "aws.dynamodb.scan": self._ddb_scan,
            "aws.dynamodb.create_table": self._ddb_create_table,
            "aws.dynamodb.delete_table": self._ddb_delete_table,
            "aws.dynamodb.describe_time_to_live": self._ddb_describe_time_to_live,
            "aws.dynamodb.update_time_to_live": self._ddb_update_time_to_live,
            "aws.dynamodb.list_backups": self._ddb_list_backups,
            "aws.dynamodb.create_backup": self._ddb_create_backup,
            "aws.sqs.list_queues": self._sqs_list_queues,
            "aws.sqs.get_queue_url": self._sqs_get_queue_url,
            "aws.sqs.get_queue_attributes": self._sqs_get_queue_attributes,
            "aws.sqs.send_message": self._sqs_send_message,
            "aws.sqs.receive_message": self._sqs_receive_message,
            "aws.sqs.delete_message": self._sqs_delete_message,
            "aws.sqs.change_message_visibility": self._sqs_change_message_visibility,
            "aws.sqs.purge_queue": self._sqs_purge_queue,
            "aws.sqs.create_queue": self._sqs_create_queue,
            "aws.sqs.delete_queue": self._sqs_delete_queue,
            "aws.sns.list_topics": self._sns_list_topics,
            "aws.sns.get_topic_attributes": self._sns_get_topic_attributes,
            "aws.sns.list_subscriptions": self._sns_list_subscriptions,
            "aws.sns.list_subscriptions_by_topic": (
                self._sns_list_subscriptions_by_topic
            ),
            "aws.sns.publish": self._sns_publish,
            "aws.sns.create_topic": self._sns_create_topic,
            "aws.sns.delete_topic": self._sns_delete_topic,
            "aws.sns.subscribe": self._sns_subscribe,
            "aws.sns.unsubscribe": self._sns_unsubscribe,
            "aws.ecs.list_clusters": self._ecs_list_clusters,
            "aws.ecs.describe_clusters": self._ecs_describe_clusters,
            "aws.ecs.list_services": self._ecs_list_services,
            "aws.ecs.describe_services": self._ecs_describe_services,
            "aws.ecs.update_service": self._ecs_update_service,
            "aws.ecs.list_tasks": self._ecs_list_tasks,
            "aws.ecs.describe_tasks": self._ecs_describe_tasks,
            "aws.ecs.run_task": self._ecs_run_task,
            "aws.ecs.stop_task": self._ecs_stop_task,
            "aws.ecs.list_task_definitions": self._ecs_list_task_definitions,
            "aws.ecs.describe_task_definition": self._ecs_describe_task_definition,
            "aws.ecs.list_container_instances": self._ecs_list_container_instances,
            "aws.cloudformation.list_stacks": self._cfn_list_stacks,
            "aws.cloudformation.describe_stacks": self._cfn_describe_stacks,
            "aws.cloudformation.describe_stack_events": self._cfn_describe_stack_events,
            "aws.cloudformation.list_stack_resources": self._cfn_list_stack_resources,
            "aws.cloudformation.get_template": self._cfn_get_template,
            "aws.cloudformation.validate_template": self._cfn_validate_template,
            "aws.cloudformation.create_stack": self._cfn_create_stack,
            "aws.cloudformation.update_stack": self._cfn_update_stack,
            "aws.cloudformation.delete_stack": self._cfn_delete_stack,
            "aws.cloudformation.detect_stack_drift": self._cfn_detect_stack_drift,
            "aws.cloudformation.describe_stack_drift_detection_status": (
                self._cfn_describe_stack_drift_detection_status
            ),
            "aws.secretsmanager.list_secrets": self._sm_list_secrets,
            "aws.secretsmanager.describe_secret": self._sm_describe_secret,
            "aws.secretsmanager.list_secret_version_ids": (
                self._sm_list_secret_version_ids
            ),
            "aws.secretsmanager.create_secret": self._sm_create_secret,
            "aws.secretsmanager.put_secret_value": self._sm_put_secret_value,
            "aws.secretsmanager.update_secret": self._sm_update_secret,
            "aws.secretsmanager.delete_secret": self._sm_delete_secret,
            "aws.secretsmanager.restore_secret": self._sm_restore_secret,
            "aws.secretsmanager.rotate_secret": self._sm_rotate_secret,
            "aws.secretsmanager.cancel_rotate_secret": self._sm_cancel_rotate_secret,
            "aws.secretsmanager.get_resource_policy": self._sm_get_resource_policy,
            "aws.secretsmanager.put_resource_policy": self._sm_put_resource_policy,
            "aws.secretsmanager.delete_resource_policy": (
                self._sm_delete_resource_policy
            ),
            "aws.secretsmanager.tag_resource": self._sm_tag_resource,
            "aws.secretsmanager.untag_resource": self._sm_untag_resource,
            "aws.kms.list_keys": self._kms_list_keys,
            "aws.kms.describe_key": self._kms_describe_key,
            "aws.kms.list_aliases": self._kms_list_aliases,
            "aws.kms.create_key": self._kms_create_key,
            "aws.kms.enable_key": self._kms_enable_key,
            "aws.kms.disable_key": self._kms_disable_key,
            "aws.kms.schedule_key_deletion": self._kms_schedule_key_deletion,
            "aws.kms.cancel_key_deletion": self._kms_cancel_key_deletion,
            "aws.kms.create_alias": self._kms_create_alias,
            "aws.kms.update_alias": self._kms_update_alias,
            "aws.kms.delete_alias": self._kms_delete_alias,
            "aws.kms.get_key_rotation_status": self._kms_get_key_rotation_status,
            "aws.kms.enable_key_rotation": self._kms_enable_key_rotation,
            "aws.kms.disable_key_rotation": self._kms_disable_key_rotation,
            "aws.kms.get_key_policy": self._kms_get_key_policy,
            "aws.kms.put_key_policy": self._kms_put_key_policy,
            "aws.kms.list_grants": self._kms_list_grants,
            "aws.kms.list_resource_tags": self._kms_list_resource_tags,
            "aws.kms.tag_resource": self._kms_tag_resource,
            "aws.kms.untag_resource": self._kms_untag_resource,
            "aws.kms.encrypt": self._kms_encrypt,
            "aws.kms.get_public_key": self._kms_get_public_key,
            "aws.ecr.describe_repositories": self._ecr_describe_repositories,
            "aws.ecr.create_repository": self._ecr_create_repository,
            "aws.ecr.delete_repository": self._ecr_delete_repository,
            "aws.ecr.list_images": self._ecr_list_images,
            "aws.ecr.describe_images": self._ecr_describe_images,
            "aws.ecr.batch_delete_image": self._ecr_batch_delete_image,
            "aws.ecr.get_lifecycle_policy": self._ecr_get_lifecycle_policy,
            "aws.ecr.put_lifecycle_policy": self._ecr_put_lifecycle_policy,
            "aws.ecr.delete_lifecycle_policy": self._ecr_delete_lifecycle_policy,
            "aws.ecr.get_repository_policy": self._ecr_get_repository_policy,
            "aws.ecr.set_repository_policy": self._ecr_set_repository_policy,
            "aws.ecr.delete_repository_policy": self._ecr_delete_repository_policy,
            "aws.ecr.put_image_tag_mutability": self._ecr_put_image_tag_mutability,
            "aws.ecr.put_image_scanning_configuration": (
                self._ecr_put_image_scanning_configuration
            ),
            "aws.ecr.start_image_scan": self._ecr_start_image_scan,
            "aws.ecr.describe_image_scan_findings": (
                self._ecr_describe_image_scan_findings
            ),
            "aws.ecr.list_tags_for_resource": self._ecr_list_tags_for_resource,
            "aws.ecr.tag_resource": self._ecr_tag_resource,
            "aws.ecr.untag_resource": self._ecr_untag_resource,
            "aws.ssm.describe_parameters": self._ssm_describe_parameters,
            "aws.ssm.get_parameter": self._ssm_get_parameter,
            "aws.ssm.get_parameters_by_path": self._ssm_get_parameters_by_path,
            "aws.ssm.get_parameter_history": self._ssm_get_parameter_history,
            "aws.ssm.put_parameter": self._ssm_put_parameter,
            "aws.ssm.delete_parameter": self._ssm_delete_parameter,
            "aws.ssm.delete_parameters": self._ssm_delete_parameters,
            "aws.ssm.describe_instance_information": (
                self._ssm_describe_instance_information
            ),
            "aws.ssm.send_command": self._ssm_send_command,
            "aws.ssm.list_commands": self._ssm_list_commands,
            "aws.ssm.list_command_invocations": self._ssm_list_command_invocations,
            "aws.ssm.get_command_invocation": self._ssm_get_command_invocation,
            "aws.ssm.cancel_command": self._ssm_cancel_command,
            "aws.ssm.list_documents": self._ssm_list_documents,
            "aws.ssm.describe_document": self._ssm_describe_document,
            "aws.ssm.start_automation_execution": self._ssm_start_automation_execution,
            "aws.ssm.describe_automation_executions": (
                self._ssm_describe_automation_executions
            ),
            "aws.ssm.get_automation_execution": self._ssm_get_automation_execution,
            "aws.ssm.stop_automation_execution": self._ssm_stop_automation_execution,
            "aws.cloudfront.list_distributions": self._cf_list_distributions,
            "aws.cloudfront.get_distribution": self._cf_get_distribution,
            "aws.cloudfront.set_distribution_enabled": (
                self._cf_set_distribution_enabled
            ),
            "aws.cloudfront.delete_distribution": self._cf_delete_distribution,
            "aws.cloudfront.create_invalidation": self._cf_create_invalidation,
            "aws.cloudfront.list_invalidations": self._cf_list_invalidations,
            "aws.cloudfront.get_invalidation": self._cf_get_invalidation,
            "aws.cloudfront.list_cache_policies": self._cf_list_cache_policies,
            "aws.cloudfront.list_origin_access_controls": (
                self._cf_list_origin_access_controls
            ),
            "aws.cloudfront.list_functions": self._cf_list_functions,
            "aws.cloudfront.list_tags_for_resource": self._cf_list_tags_for_resource,
            "aws.cloudfront.tag_resource": self._cf_tag_resource,
            "aws.cloudfront.untag_resource": self._cf_untag_resource,
            "aws.acm.list_certificates": self._acm_list_certificates,
            "aws.acm.describe_certificate": self._acm_describe_certificate,
            "aws.acm.get_certificate": self._acm_get_certificate,
            "aws.acm.request_certificate": self._acm_request_certificate,
            "aws.acm.delete_certificate": self._acm_delete_certificate,
            "aws.acm.renew_certificate": self._acm_renew_certificate,
            "aws.acm.resend_validation_email": self._acm_resend_validation_email,
            "aws.acm.list_tags_for_certificate": self._acm_list_tags_for_certificate,
            "aws.acm.add_tags_to_certificate": self._acm_add_tags_to_certificate,
            "aws.acm.remove_tags_from_certificate": (
                self._acm_remove_tags_from_certificate
            ),
            "aws.elbv2.describe_load_balancers": self._elb_describe_load_balancers,
            "aws.elbv2.describe_target_groups": self._elb_describe_target_groups,
            "aws.elbv2.describe_target_health": self._elb_describe_target_health,
            "aws.elbv2.describe_listeners": self._elb_describe_listeners,
            "aws.elbv2.describe_rules": self._elb_describe_rules,
            "aws.elbv2.describe_tags": self._elb_describe_tags,
            "aws.elbv2.register_targets": self._elb_register_targets,
            "aws.elbv2.deregister_targets": self._elb_deregister_targets,
            "aws.elbv2.create_target_group": self._elb_create_target_group,
            "aws.elbv2.modify_target_group": self._elb_modify_target_group,
            "aws.elbv2.delete_target_group": self._elb_delete_target_group,
            "aws.elbv2.modify_listener_default_target": (
                self._elb_modify_listener_default_target
            ),
            "aws.elbv2.delete_load_balancer": self._elb_delete_load_balancer,
            "aws.elbv2.add_tags": self._elb_add_tags,
            "aws.elbv2.remove_tags": self._elb_remove_tags,
            "aws.autoscaling.describe_auto_scaling_groups": (
                self._asg_describe_auto_scaling_groups
            ),
            "aws.autoscaling.describe_auto_scaling_instances": (
                self._asg_describe_auto_scaling_instances
            ),
            "aws.autoscaling.update_auto_scaling_group": (
                self._asg_update_auto_scaling_group
            ),
            "aws.autoscaling.set_desired_capacity": self._asg_set_desired_capacity,
            "aws.autoscaling.terminate_instance_in_auto_scaling_group": (
                self._asg_terminate_instance_in_auto_scaling_group
            ),
            "aws.autoscaling.set_instance_protection": (
                self._asg_set_instance_protection
            ),
            "aws.autoscaling.enter_standby": self._asg_enter_standby,
            "aws.autoscaling.exit_standby": self._asg_exit_standby,
            "aws.autoscaling.describe_scaling_activities": (
                self._asg_describe_scaling_activities
            ),
            "aws.autoscaling.start_instance_refresh": self._asg_start_instance_refresh,
            "aws.autoscaling.describe_instance_refreshes": (
                self._asg_describe_instance_refreshes
            ),
            "aws.autoscaling.cancel_instance_refresh": (
                self._asg_cancel_instance_refresh
            ),
            "aws.autoscaling.suspend_processes": self._asg_suspend_processes,
            "aws.autoscaling.resume_processes": self._asg_resume_processes,
            "aws.autoscaling.describe_policies": self._asg_describe_policies,
            "aws.autoscaling.execute_policy": self._asg_execute_policy,
            "aws.autoscaling.describe_scheduled_actions": (
                self._asg_describe_scheduled_actions
            ),
            "aws.autoscaling.put_scheduled_update_group_action": (
                self._asg_put_scheduled_update_group_action
            ),
            "aws.autoscaling.delete_scheduled_action": (
                self._asg_delete_scheduled_action
            ),
            "aws.stepfunctions.list_state_machines": self._sfn_list_state_machines,
            "aws.stepfunctions.describe_state_machine": (
                self._sfn_describe_state_machine
            ),
            "aws.stepfunctions.create_state_machine": self._sfn_create_state_machine,
            "aws.stepfunctions.update_state_machine": self._sfn_update_state_machine,
            "aws.stepfunctions.delete_state_machine": self._sfn_delete_state_machine,
            "aws.stepfunctions.start_execution": self._sfn_start_execution,
            "aws.stepfunctions.stop_execution": self._sfn_stop_execution,
            "aws.stepfunctions.list_executions": self._sfn_list_executions,
            "aws.stepfunctions.describe_execution": self._sfn_describe_execution,
            "aws.stepfunctions.get_execution_history": self._sfn_get_execution_history,
            "aws.stepfunctions.list_activities": self._sfn_list_activities,
            "aws.stepfunctions.send_task_success": self._sfn_send_task_success,
            "aws.stepfunctions.send_task_failure": self._sfn_send_task_failure,
            "aws.stepfunctions.send_task_heartbeat": self._sfn_send_task_heartbeat,
            "aws.stepfunctions.list_tags_for_resource": (
                self._sfn_list_tags_for_resource
            ),
            "aws.stepfunctions.tag_resource": self._sfn_tag_resource,
            "aws.stepfunctions.untag_resource": self._sfn_untag_resource,
            "aws.events.list_event_buses": self._events_list_event_buses,
            "aws.events.describe_event_bus": self._events_describe_event_bus,
            "aws.events.create_event_bus": self._events_create_event_bus,
            "aws.events.delete_event_bus": self._events_delete_event_bus,
            "aws.events.list_rules": self._events_list_rules,
            "aws.events.describe_rule": self._events_describe_rule,
            "aws.events.put_rule": self._events_put_rule,
            "aws.events.delete_rule": self._events_delete_rule,
            "aws.events.enable_rule": self._events_enable_rule,
            "aws.events.disable_rule": self._events_disable_rule,
            "aws.events.list_targets_by_rule": self._events_list_targets_by_rule,
            "aws.events.put_targets": self._events_put_targets,
            "aws.events.remove_targets": self._events_remove_targets,
            "aws.events.put_events": self._events_put_events,
            "aws.eks.list_clusters": self._eks_list_clusters,
            "aws.eks.describe_cluster": self._eks_describe_cluster,
            "aws.eks.list_nodegroups": self._eks_list_nodegroups,
            "aws.eks.describe_nodegroup": self._eks_describe_nodegroup,
            "aws.eks.update_nodegroup_config": self._eks_update_nodegroup_config,
            "aws.eks.update_nodegroup_version": self._eks_update_nodegroup_version,
            "aws.eks.delete_nodegroup": self._eks_delete_nodegroup,
            "aws.eks.update_cluster_version": self._eks_update_cluster_version,
            "aws.eks.list_updates": self._eks_list_updates,
            "aws.eks.describe_update": self._eks_describe_update,
            "aws.eks.list_addons": self._eks_list_addons,
            "aws.eks.describe_addon": self._eks_describe_addon,
            "aws.eks.list_fargate_profiles": self._eks_list_fargate_profiles,
            "aws.eks.describe_fargate_profile": self._eks_describe_fargate_profile,
            "aws.eks.list_access_entries": self._eks_list_access_entries,
            "aws.eks.list_tags_for_resource": self._eks_list_tags_for_resource,
            "aws.eks.tag_resource": self._eks_tag_resource,
            "aws.eks.untag_resource": self._eks_untag_resource,
            "aws.ce.get_cost_and_usage": self._ce_get_cost_and_usage,
            "aws.ce.get_cost_forecast": self._ce_get_cost_forecast,
            "aws.ce.get_dimension_values": self._ce_get_dimension_values,
            "aws.ce.get_tags": self._ce_get_tags,
            "aws.ce.get_anomalies": self._ce_get_anomalies,
            "aws.ce.list_cost_allocation_tags": self._ce_list_cost_allocation_tags,
            "aws.cloudtrail.lookup_events": self._ct_lookup_events,
            "aws.cloudtrail.list_trails": self._ct_list_trails,
            "aws.cloudtrail.describe_trails": self._ct_describe_trails,
            "aws.cloudtrail.get_trail_status": self._ct_get_trail_status,
            "aws.cloudtrail.get_event_selectors": self._ct_get_event_selectors,
            "aws.cloudtrail.create_trail": self._ct_create_trail,
            "aws.cloudtrail.delete_trail": self._ct_delete_trail,
            "aws.cloudtrail.start_logging": self._ct_start_logging,
            "aws.cloudtrail.stop_logging": self._ct_stop_logging,
            "aws.kinesis.list_streams": self._kinesis_list_streams,
            "aws.kinesis.describe_stream_summary": (
                self._kinesis_describe_stream_summary
            ),
            "aws.kinesis.list_shards": self._kinesis_list_shards,
            "aws.kinesis.create_stream": self._kinesis_create_stream,
            "aws.kinesis.delete_stream": self._kinesis_delete_stream,
            "aws.kinesis.update_shard_count": self._kinesis_update_shard_count,
            "aws.kinesis.put_record": self._kinesis_put_record,
            "aws.kinesis.get_shard_iterator": self._kinesis_get_shard_iterator,
            "aws.kinesis.get_records": self._kinesis_get_records,
            "aws.athena.list_work_groups": self._athena_list_work_groups,
            "aws.athena.list_data_catalogs": self._athena_list_data_catalogs,
            "aws.athena.list_databases": self._athena_list_databases,
            "aws.athena.list_table_metadata": self._athena_list_table_metadata,
            "aws.athena.start_query_execution": self._athena_start_query_execution,
            "aws.athena.get_query_execution": self._athena_get_query_execution,
            "aws.athena.get_query_results": self._athena_get_query_results,
            "aws.athena.stop_query_execution": self._athena_stop_query_execution,
            "aws.athena.list_query_executions": self._athena_list_query_executions,
            "aws.codebuild.list_projects": self._codebuild_list_projects,
            "aws.codebuild.get_project": self._codebuild_get_project,
            "aws.codebuild.list_builds_for_project": (
                self._codebuild_list_builds_for_project
            ),
            "aws.codebuild.get_build": self._codebuild_get_build,
            "aws.codebuild.start_build": self._codebuild_start_build,
            "aws.codebuild.stop_build": self._codebuild_stop_build,
            "aws.codebuild.retry_build": self._codebuild_retry_build,
            "aws.codepipeline.list_pipelines": self._codepipeline_list_pipelines,
            "aws.codepipeline.get_pipeline": self._codepipeline_get_pipeline,
            "aws.codepipeline.get_pipeline_state": (
                self._codepipeline_get_pipeline_state
            ),
            "aws.codepipeline.list_pipeline_executions": (
                self._codepipeline_list_pipeline_executions
            ),
            "aws.codepipeline.get_pipeline_execution": (
                self._codepipeline_get_pipeline_execution
            ),
            "aws.codepipeline.start_pipeline_execution": (
                self._codepipeline_start_pipeline_execution
            ),
            "aws.codepipeline.stop_pipeline_execution": (
                self._codepipeline_stop_pipeline_execution
            ),
            "aws.codepipeline.retry_stage_execution": (
                self._codepipeline_retry_stage_execution
            ),
            "aws.codepipeline.enable_stage_transition": (
                self._codepipeline_enable_stage_transition
            ),
            "aws.codepipeline.disable_stage_transition": (
                self._codepipeline_disable_stage_transition
            ),
            "aws.ses.get_account": self._ses_get_account,
            "aws.ses.list_email_identities": self._ses_list_email_identities,
            "aws.ses.get_email_identity": self._ses_get_email_identity,
            "aws.ses.create_email_identity": self._ses_create_email_identity,
            "aws.ses.delete_email_identity": self._ses_delete_email_identity,
            "aws.ses.send_email": self._ses_send_email,
            "aws.ses.list_configuration_sets": self._ses_list_configuration_sets,
            "aws.ses.list_suppressed_destinations": (
                self._ses_list_suppressed_destinations
            ),
            "aws.ses.put_suppressed_destination": self._ses_put_suppressed_destination,
            "aws.ses.delete_suppressed_destination": (
                self._ses_delete_suppressed_destination
            ),
            "aws.elasticache.list_cache_clusters": (
                self._elasticache_list_cache_clusters
            ),
            "aws.elasticache.list_replication_groups": (
                self._elasticache_list_replication_groups
            ),
            "aws.elasticache.list_snapshots": self._elasticache_list_snapshots,
            "aws.elasticache.create_snapshot": self._elasticache_create_snapshot,
            "aws.elasticache.delete_snapshot": self._elasticache_delete_snapshot,
            "aws.elasticache.reboot_cache_cluster": (
                self._elasticache_reboot_cache_cluster
            ),
            "aws.elasticache.test_failover": self._elasticache_test_failover,
            "aws.elasticache.list_events": self._elasticache_list_events,
            "aws.apigatewayv2.list_apis": self._apigw_list_apis,
            "aws.apigatewayv2.get_api": self._apigw_get_api,
            "aws.apigatewayv2.list_stages": self._apigw_list_stages,
            "aws.apigatewayv2.list_routes": self._apigw_list_routes,
            "aws.apigatewayv2.list_integrations": self._apigw_list_integrations,
            "aws.apigatewayv2.list_deployments": self._apigw_list_deployments,
            "aws.apigatewayv2.create_deployment": self._apigw_create_deployment,
            "aws.apigatewayv2.delete_api": self._apigw_delete_api,
            "aws.backup.list_backup_vaults": self._backup_list_backup_vaults,
            "aws.backup.list_backup_plans": self._backup_list_backup_plans,
            "aws.backup.list_backup_jobs": self._backup_list_backup_jobs,
            "aws.backup.describe_backup_job": self._backup_describe_backup_job,
            "aws.backup.start_backup_job": self._backup_start_backup_job,
            "aws.backup.stop_backup_job": self._backup_stop_backup_job,
            "aws.backup.list_recovery_points_by_backup_vault": (
                self._backup_list_recovery_points_by_backup_vault
            ),
            "aws.efs.list_file_systems": self._efs_list_file_systems,
            "aws.efs.list_mount_targets": self._efs_list_mount_targets,
            "aws.efs.list_access_points": self._efs_list_access_points,
            "aws.efs.create_file_system": self._efs_create_file_system,
            "aws.efs.delete_file_system": self._efs_delete_file_system,
            "aws.sqs.set_queue_attributes": self._sqs_set_queue_attributes,
            "aws.lambda.add_permission": self._lambda_add_permission,
            "aws.lambda.remove_permission": self._lambda_remove_permission,
            "aws.iam.get_role_policy": self._iam_get_role_policy,
            "aws.iam.put_role_policy": self._iam_put_role_policy,
            "aws.iam.delete_role_policy": self._iam_delete_role_policy,
            "aws.ecs.register_task_definition": self._ecs_register_task_definition,
            "aws.cloudformation.create_change_set": self._cfn_create_change_set,
            "aws.cloudformation.list_change_sets": self._cfn_list_change_sets,
            "aws.cloudformation.describe_change_set": self._cfn_describe_change_set,
            "aws.cloudformation.execute_change_set": self._cfn_execute_change_set,
            "aws.cloudformation.delete_change_set": self._cfn_delete_change_set,
            "aws.rds.create_db_instance": self._rds_create_db_instance,
            "aws.dynamodb.batch_get_item": self._ddb_batch_get_item,
            "aws.dynamodb.batch_write_item": self._ddb_batch_write_item,
            "aws.dynamodb.transact_write_items": self._ddb_transact_write_items,
            "aws.sqs.send_message_batch": self._sqs_send_message_batch,
            "aws.sqs.delete_message_batch": self._sqs_delete_message_batch,
            "aws.logs.create_log_stream": self._logs_create_log_stream,
            "aws.logs.put_log_events": self._logs_put_log_events,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "aws.get_caller_identity", credentials)

    # --- Client factory ------------------------------------------------------

    def _default_client_factory(self, service: str, credentials: dict):
        if not credentials.get("access_key_id") or not credentials.get(
            "secret_access_key"
        ):
            raise ExecutionError(
                INVALID_TOKEN,
                "credentials must include access_key_id and secret_access_key",
            )
        return boto3.client(
            service,
            aws_access_key_id=credentials["access_key_id"],
            aws_secret_access_key=credentials["secret_access_key"],
            aws_session_token=credentials.get("session_token"),
            region_name=credentials.get("region") or DEFAULT_REGION,
        )

    def _client(self, service: str, credentials: dict):
        return self._client_factory(service, credentials)

    def _call(self, fn, *args, **kwargs) -> Any:
        """Invoke a boto3 call and translate exceptions to ExecutionError."""
        try:
            return fn(*args, **kwargs)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            msg = exc.response.get("Error", {}).get("Message", str(exc))
            if code in _AUTH_ERROR_CODES:
                raise ExecutionError(INVALID_TOKEN, msg)
            if code in _RETRYABLE_CODES:
                raise ExecutionError(RATE_LIMITED, msg, retryable=True)
            if code in _NOT_FOUND_CODES or code.endswith(".NotFound"):
                raise ExecutionError(NOT_FOUND, msg)
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode", 0)
            if status == 404:
                raise ExecutionError(NOT_FOUND, msg)
            if status >= 500:
                raise ExecutionError(UPSTREAM_ERROR, msg, retryable=True)
            raise ExecutionError(BAD_REQUEST, f"{code}: {msg}")
        except BotoCoreError as exc:
            raise ExecutionError(UPSTREAM_ERROR, str(exc), retryable=True)

    # --- STS / Identity ------------------------------------------------------

    def _sts_get_caller_identity(self, params: dict, credentials: dict) -> dict:
        client = self._client("sts", credentials)
        data = self._call(client.get_caller_identity)
        return {
            "account": data.get("Account"),
            "arn": data.get("Arn"),
            "user_id": data.get("UserId"),
        }

    def _sts_get_access_key_info(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_key_id")
        client = self._client("sts", credentials)
        data = self._call(
            client.get_access_key_info, AccessKeyId=params["access_key_id"]
        )
        return {
            "access_key_id": params["access_key_id"],
            "account": data.get("Account"),
        }

    # --- S3 ------------------------------------------------------------------

    def _s3_list_buckets(self, params: dict, credentials: dict) -> dict:
        client = self._client("s3", credentials)
        data = self._call(client.list_buckets)
        return {
            "buckets": [
                {
                    "name": b.get("Name"),
                    "creation_date": _isoformat(b.get("CreationDate")),
                }
                for b in data.get("Buckets", [])
            ]
        }

    def _s3_list_objects(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        if not bucket:
            raise ExecutionError(BAD_REQUEST, "bucket is required")
        client = self._client("s3", credentials)
        kwargs = {"Bucket": bucket}
        if params.get("prefix"):
            kwargs["Prefix"] = params["prefix"]
        if params.get("max_keys"):
            kwargs["MaxKeys"] = min(int(params["max_keys"]), 1000)
        if params.get("continuation_token"):
            kwargs["ContinuationToken"] = params["continuation_token"]
        data = self._call(client.list_objects_v2, **kwargs)
        return {
            "objects": [
                {
                    "key": o.get("Key"),
                    "size": o.get("Size"),
                    "etag": o.get("ETag"),
                    "last_modified": _isoformat(o.get("LastModified")),
                    "storage_class": o.get("StorageClass"),
                }
                for o in data.get("Contents", [])
            ],
            "next_continuation_token": data.get("NextContinuationToken"),
            "is_truncated": data.get("IsTruncated", False),
        }

    def _s3_get_object_metadata(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        key = params.get("key")
        if not bucket or not key:
            raise ExecutionError(BAD_REQUEST, "bucket and key are required")
        client = self._client("s3", credentials)
        data = self._call(client.head_object, Bucket=bucket, Key=key)
        return {
            "object": {
                "content_length": data.get("ContentLength"),
                "content_type": data.get("ContentType"),
                "etag": data.get("ETag"),
                "last_modified": _isoformat(data.get("LastModified")),
                "storage_class": data.get("StorageClass"),
                "metadata": data.get("Metadata", {}),
            }
        }

    def _s3_delete_object(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        key = params.get("key")
        if not bucket or not key:
            raise ExecutionError(BAD_REQUEST, "bucket and key are required")
        client = self._client("s3", credentials)
        self._call(client.delete_object, Bucket=bucket, Key=key)
        return {"status": "deleted", "bucket": bucket, "key": key}

    # --- EC2 -----------------------------------------------------------------

    def _ec2_list_instances(self, params: dict, credentials: dict) -> dict:
        client = self._client("ec2", credentials)
        kwargs = {}
        if params.get("instance_ids"):
            kwargs["InstanceIds"] = params["instance_ids"]
        if params.get("max_results"):
            kwargs["MaxResults"] = min(int(params["max_results"]), 1000)
        data = self._call(client.describe_instances, **kwargs)
        instances = []
        for reservation in data.get("Reservations", []):
            for inst in reservation.get("Instances", []):
                instances.append(_ec2_instance_summary(inst))
        return {"instances": instances}

    def _ec2_describe_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = params.get("instance_id")
        if not instance_id:
            raise ExecutionError(BAD_REQUEST, "instance_id is required")
        client = self._client("ec2", credentials)
        data = self._call(client.describe_instances, InstanceIds=[instance_id])
        for reservation in data.get("Reservations", []):
            for inst in reservation.get("Instances", []):
                return {"instance": _ec2_instance_summary(inst)}
        raise ExecutionError(NOT_FOUND, f"instance {instance_id} not found")

    def _ec2_start_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = params.get("instance_id")
        if not instance_id:
            raise ExecutionError(BAD_REQUEST, "instance_id is required")
        client = self._client("ec2", credentials)
        data = self._call(client.start_instances, InstanceIds=[instance_id])
        return {
            "status": "accepted",
            "state_changes": [
                {
                    "instance_id": s.get("InstanceId"),
                    "current_state": s.get("CurrentState", {}).get("Name"),
                    "previous_state": s.get("PreviousState", {}).get("Name"),
                }
                for s in data.get("StartingInstances", [])
            ],
        }

    def _ec2_stop_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = params.get("instance_id")
        if not instance_id:
            raise ExecutionError(BAD_REQUEST, "instance_id is required")
        client = self._client("ec2", credentials)
        data = self._call(client.stop_instances, InstanceIds=[instance_id])
        return {
            "status": "accepted",
            "state_changes": [
                {
                    "instance_id": s.get("InstanceId"),
                    "current_state": s.get("CurrentState", {}).get("Name"),
                    "previous_state": s.get("PreviousState", {}).get("Name"),
                }
                for s in data.get("StoppingInstances", [])
            ],
        }

    # --- Lambda --------------------------------------------------------------

    def _lambda_list_functions(self, params: dict, credentials: dict) -> dict:
        client = self._client("lambda", credentials)
        kwargs = {}
        if params.get("max_items"):
            kwargs["MaxItems"] = min(int(params["max_items"]), 1000)
        if params.get("marker"):
            kwargs["Marker"] = params["marker"]
        data = self._call(client.list_functions, **kwargs)
        return {
            "functions": [_lambda_summary(f) for f in data.get("Functions", [])],
            "next_marker": data.get("NextMarker"),
        }

    def _lambda_get_function(self, params: dict, credentials: dict) -> dict:
        name = params.get("function_name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "function_name is required")
        client = self._client("lambda", credentials)
        data = self._call(client.get_function, FunctionName=name)
        return {
            "function": _lambda_summary(data.get("Configuration", {})),
            "code_location": data.get("Code", {}).get("Location"),
        }

    def _lambda_invoke(self, params: dict, credentials: dict) -> dict:
        name = params.get("function_name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "function_name is required")
        client = self._client("lambda", credentials)
        kwargs: dict = {
            "FunctionName": name,
            "InvocationType": params.get("invocation_type", "RequestResponse"),
        }
        if params.get("payload") is not None:
            payload = params["payload"]
            if isinstance(payload, (dict, list)):
                import json as _json

                payload = _json.dumps(payload)
            kwargs["Payload"] = (
                payload.encode("utf-8") if isinstance(payload, str) else payload
            )
        data = self._call(client.invoke, **kwargs)
        body = data.get("Payload")
        if hasattr(body, "read"):
            body = body.read()
        if isinstance(body, (bytes, bytearray)):
            body = body.decode("utf-8", errors="replace")
        return {
            "status_code": data.get("StatusCode"),
            "function_error": data.get("FunctionError"),
            "log_result": data.get("LogResult"),
            "payload": body,
        }

    # --- IAM -----------------------------------------------------------------

    def _iam_list_users(self, params: dict, credentials: dict) -> dict:
        client = self._client("iam", credentials)
        kwargs = {}
        if params.get("max_items"):
            kwargs["MaxItems"] = min(int(params["max_items"]), 1000)
        if params.get("marker"):
            kwargs["Marker"] = params["marker"]
        data = self._call(client.list_users, **kwargs)
        return {
            "users": [
                {
                    "user_name": u.get("UserName"),
                    "user_id": u.get("UserId"),
                    "arn": u.get("Arn"),
                    "create_date": _isoformat(u.get("CreateDate")),
                }
                for u in data.get("Users", [])
            ],
            "marker": data.get("Marker"),
            "is_truncated": data.get("IsTruncated", False),
        }

    def _iam_list_roles(self, params: dict, credentials: dict) -> dict:
        client = self._client("iam", credentials)
        kwargs = {}
        if params.get("max_items"):
            kwargs["MaxItems"] = min(int(params["max_items"]), 1000)
        if params.get("marker"):
            kwargs["Marker"] = params["marker"]
        data = self._call(client.list_roles, **kwargs)
        return {
            "roles": [
                {
                    "role_name": r.get("RoleName"),
                    "role_id": r.get("RoleId"),
                    "arn": r.get("Arn"),
                    "create_date": _isoformat(r.get("CreateDate")),
                }
                for r in data.get("Roles", [])
            ],
            "marker": data.get("Marker"),
            "is_truncated": data.get("IsTruncated", False),
        }

    # --- CloudWatch Logs -----------------------------------------------------

    def _logs_list_log_groups(self, params: dict, credentials: dict) -> dict:
        client = self._client("logs", credentials)
        kwargs = {}
        if params.get("prefix"):
            kwargs["logGroupNamePrefix"] = params["prefix"]
        if params.get("limit"):
            kwargs["limit"] = min(int(params["limit"]), 50)
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.describe_log_groups, **kwargs)
        return {
            "log_groups": [
                {
                    "name": g.get("logGroupName"),
                    "creation_time": g.get("creationTime"),
                    "retention_days": g.get("retentionInDays"),
                    "stored_bytes": g.get("storedBytes"),
                }
                for g in data.get("logGroups", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _logs_filter_log_events(self, params: dict, credentials: dict) -> dict:
        group = params.get("log_group_name")
        if not group:
            raise ExecutionError(BAD_REQUEST, "log_group_name is required")
        client = self._client("logs", credentials)
        kwargs = {"logGroupName": group}
        if params.get("filter_pattern"):
            kwargs["filterPattern"] = params["filter_pattern"]
        if params.get("start_time"):
            kwargs["startTime"] = int(params["start_time"])
        if params.get("end_time"):
            kwargs["endTime"] = int(params["end_time"])
        if params.get("limit"):
            kwargs["limit"] = min(int(params["limit"]), 10000)
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.filter_log_events, **kwargs)
        return {
            "events": [
                {
                    "log_stream_name": e.get("logStreamName"),
                    "timestamp": e.get("timestamp"),
                    "message": e.get("message"),
                    "event_id": e.get("eventId"),
                }
                for e in data.get("events", [])
            ],
            "next_token": data.get("nextToken"),
        }

    # --- S3 (extra) ----------------------------------------------------------

    def _s3_get_object(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        key = params.get("key")
        if not bucket or not key:
            raise ExecutionError(BAD_REQUEST, "bucket and key are required")
        client = self._client("s3", credentials)
        kwargs = {"Bucket": bucket, "Key": key}
        if params.get("range"):
            kwargs["Range"] = params["range"]
        data = self._call(client.get_object, **kwargs)
        body = data.get("Body")
        if hasattr(body, "read"):
            body = body.read()
        as_mode = params.get("as", "text")
        if as_mode == "base64" or isinstance(body, (bytes, bytearray)):
            if isinstance(body, str):
                body_bytes = body.encode("utf-8")
            else:
                body_bytes = bytes(body) if body is not None else b""
            if as_mode == "base64":
                content = base64.b64encode(body_bytes).decode("ascii")
                encoding = "base64"
            else:
                try:
                    content = body_bytes.decode("utf-8")
                    encoding = "utf-8"
                except UnicodeDecodeError:
                    content = base64.b64encode(body_bytes).decode("ascii")
                    encoding = "base64"
        else:
            content = body or ""
            encoding = "utf-8"
        return {
            "object": {
                "content": content,
                "encoding": encoding,
                "content_type": data.get("ContentType"),
                "content_length": data.get("ContentLength"),
                "etag": data.get("ETag"),
                "last_modified": _isoformat(data.get("LastModified")),
                "metadata": data.get("Metadata", {}),
            }
        }

    def _s3_put_object(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        key = params.get("key")
        content = params.get("content")
        if not bucket or not key or content is None:
            raise ExecutionError(BAD_REQUEST, "bucket, key, and content are required")
        client = self._client("s3", credentials)
        body = content.encode("utf-8") if isinstance(content, str) else content
        kwargs = {"Bucket": bucket, "Key": key, "Body": body}
        if params.get("content_encoding"):
            kwargs["ContentEncoding"] = params["content_encoding"]
        if params.get("content_type"):
            kwargs["ContentType"] = params["content_type"]
        if params.get("metadata"):
            kwargs["Metadata"] = params["metadata"]
        data = self._call(client.put_object, **kwargs)
        return {
            "status": "uploaded",
            "bucket": bucket,
            "key": key,
            "etag": data.get("ETag"),
            "version_id": data.get("VersionId"),
        }

    def _s3_create_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        if not bucket:
            raise ExecutionError(BAD_REQUEST, "bucket is required")
        client = self._client("s3", credentials)
        kwargs = {"Bucket": bucket}
        region = params.get("region")
        if region and region != "us-east-1":
            kwargs["CreateBucketConfiguration"] = {"LocationConstraint": region}
        if params.get("acl"):
            kwargs["ACL"] = params["acl"]
        data = self._call(client.create_bucket, **kwargs)
        return {
            "status": "created",
            "bucket": bucket,
            "location": data.get("Location"),
        }

    def _s3_delete_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        if not bucket:
            raise ExecutionError(BAD_REQUEST, "bucket is required")
        client = self._client("s3", credentials)
        self._call(client.delete_bucket, Bucket=bucket)
        return {"status": "deleted", "bucket": bucket}

    # --- EC2 (extra) ---------------------------------------------------------

    def _ec2_reboot_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = params.get("instance_id")
        if not instance_id:
            raise ExecutionError(BAD_REQUEST, "instance_id is required")
        client = self._client("ec2", credentials)
        self._call(client.reboot_instances, InstanceIds=[instance_id])
        return {"status": "accepted", "instance_id": instance_id}

    def _ec2_terminate_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = params.get("instance_id")
        if not instance_id:
            raise ExecutionError(BAD_REQUEST, "instance_id is required")
        client = self._client("ec2", credentials)
        data = self._call(client.terminate_instances, InstanceIds=[instance_id])
        return {
            "status": "accepted",
            "state_changes": [
                {
                    "instance_id": s.get("InstanceId"),
                    "current_state": s.get("CurrentState", {}).get("Name"),
                    "previous_state": s.get("PreviousState", {}).get("Name"),
                }
                for s in data.get("TerminatingInstances", [])
            ],
        }

    def _ec2_list_security_groups(self, params: dict, credentials: dict) -> dict:
        client = self._client("ec2", credentials)
        kwargs = {}
        if params.get("group_ids"):
            kwargs["GroupIds"] = params["group_ids"]
        if params.get("filters"):
            kwargs["Filters"] = params["filters"]
        if params.get("max_results"):
            kwargs["MaxResults"] = min(int(params["max_results"]), 1000)
        data = self._call(client.describe_security_groups, **kwargs)
        return {
            "security_groups": [
                {
                    "group_id": g.get("GroupId"),
                    "group_name": g.get("GroupName"),
                    "description": g.get("Description"),
                    "vpc_id": g.get("VpcId"),
                    "ip_permissions": g.get("IpPermissions", []),
                    "ip_permissions_egress": g.get("IpPermissionsEgress", []),
                }
                for g in data.get("SecurityGroups", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ec2_list_volumes(self, params: dict, credentials: dict) -> dict:
        client = self._client("ec2", credentials)
        kwargs = {}
        if params.get("volume_ids"):
            kwargs["VolumeIds"] = params["volume_ids"]
        if params.get("filters"):
            kwargs["Filters"] = params["filters"]
        if params.get("max_results"):
            kwargs["MaxResults"] = min(int(params["max_results"]), 1000)
        data = self._call(client.describe_volumes, **kwargs)
        return {
            "volumes": [
                {
                    "volume_id": v.get("VolumeId"),
                    "size": v.get("Size"),
                    "state": v.get("State"),
                    "availability_zone": v.get("AvailabilityZone"),
                    "volume_type": v.get("VolumeType"),
                    "encrypted": v.get("Encrypted"),
                    "iops": v.get("Iops"),
                    "create_time": _isoformat(v.get("CreateTime")),
                    "attachments": v.get("Attachments", []),
                }
                for v in data.get("Volumes", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ec2_create_snapshot(self, params: dict, credentials: dict) -> dict:
        volume_id = params.get("volume_id")
        if not volume_id:
            raise ExecutionError(BAD_REQUEST, "volume_id is required")
        client = self._client("ec2", credentials)
        kwargs = {"VolumeId": volume_id}
        if params.get("description"):
            kwargs["Description"] = params["description"]
        data = self._call(client.create_snapshot, **kwargs)
        return {
            "snapshot_id": data.get("SnapshotId"),
            "state": data.get("State"),
            "volume_id": data.get("VolumeId"),
            "start_time": _isoformat(data.get("StartTime")),
            "progress": data.get("Progress"),
        }

    # --- Lambda (extra) ------------------------------------------------------

    def _lambda_update_function_code(self, params: dict, credentials: dict) -> dict:
        name = params.get("function_name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "function_name is required")
        zip_file = params.get("zip_file")
        s3_bucket = params.get("s3_bucket")
        s3_key = params.get("s3_key")
        if not zip_file and not (s3_bucket and s3_key):
            raise ExecutionError(
                BAD_REQUEST,
                "either zip_file or both s3_bucket and s3_key are required",
            )
        client = self._client("lambda", credentials)
        kwargs: dict = {"FunctionName": name}
        if zip_file:
            kwargs["ZipFile"] = base64.b64decode(zip_file)
        else:
            kwargs["S3Bucket"] = s3_bucket
            kwargs["S3Key"] = s3_key
        data = self._call(client.update_function_code, **kwargs)
        return {"function": _lambda_summary(data)}

    # --- RDS -----------------------------------------------------------------

    def _rds_describe_db_instances(self, params: dict, credentials: dict) -> dict:
        client = self._client("rds", credentials)
        kwargs = {}
        if params.get("db_instance_identifier"):
            kwargs["DBInstanceIdentifier"] = params["db_instance_identifier"]
        if params.get("max_records"):
            kwargs["MaxRecords"] = min(int(params["max_records"]), 100)
        if params.get("marker"):
            kwargs["Marker"] = params["marker"]
        data = self._call(client.describe_db_instances, **kwargs)
        return {
            "db_instances": [
                {
                    "db_instance_identifier": d.get("DBInstanceIdentifier"),
                    "db_instance_class": d.get("DBInstanceClass"),
                    "engine": d.get("Engine"),
                    "engine_version": d.get("EngineVersion"),
                    "status": d.get("DBInstanceStatus"),
                    "endpoint": (d.get("Endpoint") or {}).get("Address"),
                    "port": (d.get("Endpoint") or {}).get("Port"),
                    "allocated_storage": d.get("AllocatedStorage"),
                    "multi_az": d.get("MultiAZ"),
                    "instance_create_time": _isoformat(d.get("InstanceCreateTime")),
                }
                for d in data.get("DBInstances", [])
            ],
            "marker": data.get("Marker"),
        }

    def _rds_start_db_instance(self, params: dict, credentials: dict) -> dict:
        ident = params.get("db_instance_identifier")
        if not ident:
            raise ExecutionError(BAD_REQUEST, "db_instance_identifier is required")
        client = self._client("rds", credentials)
        data = self._call(client.start_db_instance, DBInstanceIdentifier=ident)
        d = data.get("DBInstance", {})
        return {
            "status": "accepted",
            "db_instance_identifier": ident,
            "current_status": d.get("DBInstanceStatus"),
        }

    def _rds_stop_db_instance(self, params: dict, credentials: dict) -> dict:
        ident = params.get("db_instance_identifier")
        if not ident:
            raise ExecutionError(BAD_REQUEST, "db_instance_identifier is required")
        client = self._client("rds", credentials)
        data = self._call(client.stop_db_instance, DBInstanceIdentifier=ident)
        d = data.get("DBInstance", {})
        return {
            "status": "accepted",
            "db_instance_identifier": ident,
            "current_status": d.get("DBInstanceStatus"),
        }

    def _rds_create_db_snapshot(self, params: dict, credentials: dict) -> dict:
        ident = params.get("db_instance_identifier")
        snap = params.get("db_snapshot_identifier")
        if not ident or not snap:
            raise ExecutionError(
                BAD_REQUEST,
                "db_instance_identifier and db_snapshot_identifier are required",
            )
        client = self._client("rds", credentials)
        data = self._call(
            client.create_db_snapshot,
            DBInstanceIdentifier=ident,
            DBSnapshotIdentifier=snap,
        )
        s = data.get("DBSnapshot", {})
        return {
            "db_snapshot": {
                "db_snapshot_identifier": s.get("DBSnapshotIdentifier"),
                "db_instance_identifier": s.get("DBInstanceIdentifier"),
                "status": s.get("Status"),
                "snapshot_create_time": _isoformat(s.get("SnapshotCreateTime")),
            }
        }

    # --- CloudWatch metrics --------------------------------------------------

    def _cw_get_metric_statistics(self, params: dict, credentials: dict) -> dict:
        required = [
            "namespace",
            "metric_name",
            "start_time",
            "end_time",
            "period",
            "statistics",
        ]
        missing = [k for k in required if not params.get(k)]
        if missing:
            raise ExecutionError(
                BAD_REQUEST, f"missing required params: {', '.join(missing)}"
            )
        client = self._client("cloudwatch", credentials)
        kwargs = {
            "Namespace": params["namespace"],
            "MetricName": params["metric_name"],
            "StartTime": params["start_time"],
            "EndTime": params["end_time"],
            "Period": int(params["period"]),
            "Statistics": params["statistics"],
        }
        if params.get("dimensions"):
            kwargs["Dimensions"] = params["dimensions"]
        data = self._call(client.get_metric_statistics, **kwargs)
        return {
            "label": data.get("Label"),
            "datapoints": [
                {
                    "timestamp": _isoformat(dp.get("Timestamp")),
                    "average": dp.get("Average"),
                    "sum": dp.get("Sum"),
                    "minimum": dp.get("Minimum"),
                    "maximum": dp.get("Maximum"),
                    "sample_count": dp.get("SampleCount"),
                    "unit": dp.get("Unit"),
                }
                for dp in data.get("Datapoints", [])
            ],
        }

    # --- Route53 -------------------------------------------------------------

    def _r53_list_hosted_zones(self, params: dict, credentials: dict) -> dict:
        client = self._client("route53", credentials)
        kwargs = {}
        if params.get("max_items"):
            kwargs["MaxItems"] = str(min(int(params["max_items"]), 100))
        if params.get("marker"):
            kwargs["Marker"] = params["marker"]
        data = self._call(client.list_hosted_zones, **kwargs)
        return {
            "hosted_zones": [
                {
                    "id": z.get("Id"),
                    "name": z.get("Name"),
                    "caller_reference": z.get("CallerReference"),
                    "config": z.get("Config"),
                    "resource_record_set_count": z.get("ResourceRecordSetCount"),
                }
                for z in data.get("HostedZones", [])
            ],
            "marker": data.get("NextMarker"),
            "is_truncated": data.get("IsTruncated", False),
        }

    def _r53_list_record_sets(self, params: dict, credentials: dict) -> dict:
        zone_id = params.get("hosted_zone_id")
        if not zone_id:
            raise ExecutionError(BAD_REQUEST, "hosted_zone_id is required")
        client = self._client("route53", credentials)
        kwargs = {"HostedZoneId": zone_id}
        if params.get("start_record_name"):
            kwargs["StartRecordName"] = params["start_record_name"]
        if params.get("start_record_type"):
            kwargs["StartRecordType"] = params["start_record_type"]
        _set_if(kwargs, params, "start_record_identifier", "StartRecordIdentifier")
        if params.get("max_items"):
            kwargs["MaxItems"] = str(min(int(params["max_items"]), 100))
        data = self._call(client.list_resource_record_sets, **kwargs)
        return {
            "record_sets": [
                {
                    "name": r.get("Name"),
                    "type": r.get("Type"),
                    "ttl": r.get("TTL"),
                    "resource_records": r.get("ResourceRecords", []),
                    "alias_target": r.get("AliasTarget"),
                    "set_identifier": r.get("SetIdentifier"),
                }
                for r in data.get("ResourceRecordSets", [])
            ],
            "is_truncated": data.get("IsTruncated", False),
            "next_record_name": data.get("NextRecordName"),
            "next_record_type": data.get("NextRecordType"),
            "next_record_identifier": data.get("NextRecordIdentifier"),
        }

    def _r53_change_record_sets(self, params: dict, credentials: dict) -> dict:
        zone_id = params.get("hosted_zone_id")
        changes = params.get("changes")
        if not zone_id or not changes:
            raise ExecutionError(BAD_REQUEST, "hosted_zone_id and changes are required")
        client = self._client("route53", credentials)
        data = self._call(
            client.change_resource_record_sets,
            HostedZoneId=zone_id,
            ChangeBatch={"Changes": changes},
        )
        info = data.get("ChangeInfo", {})
        return {
            "change_info": {
                "id": info.get("Id"),
                "status": info.get("Status"),
                "submitted_at": _isoformat(info.get("SubmittedAt")),
            }
        }

    # --- S3 (bucket configuration and batch) ---------------------------------

    def _s3_copy_object(self, params: dict, credentials: dict) -> dict:
        _require(params, "source_bucket", "source_key", "bucket", "key")
        client = self._client("s3", credentials)
        kwargs = {
            "Bucket": params["bucket"],
            "Key": params["key"],
            "CopySource": {
                "Bucket": params["source_bucket"],
                "Key": params["source_key"],
            },
        }
        if params.get("source_version_id"):
            kwargs["CopySource"]["VersionId"] = params["source_version_id"]
        _set_if(kwargs, params, "storage_class", "StorageClass")
        if params.get("metadata") is not None or params.get("content_type"):
            head = self._call(client.head_object, **kwargs["CopySource"])
            metadata = params.get("metadata")
            if metadata is None:
                metadata = head.get("Metadata") or {}
            kwargs["Metadata"] = metadata
            kwargs["MetadataDirective"] = "REPLACE"
            for header in _S3_COPY_HEADERS:
                if head.get(header):
                    kwargs[header] = head[header]
            _set_if(kwargs, params, "content_type", "ContentType")
        data = self._call(client.copy_object, **kwargs)
        result = data.get("CopyObjectResult", {})
        return {
            "status": "copied",
            "bucket": params["bucket"],
            "key": params["key"],
            "etag": result.get("ETag"),
            "last_modified": _isoformat(result.get("LastModified")),
            "version_id": data.get("VersionId"),
        }

    def _s3_delete_objects(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "keys")
        keys = params["keys"]
        if len(keys) > 1000:
            raise ExecutionError(BAD_REQUEST, "keys accepts at most 1000 entries")
        client = self._client("s3", credentials)
        data = self._call(
            client.delete_objects,
            Bucket=params["bucket"],
            Delete={"Objects": [{"Key": k} for k in keys], "Quiet": False},
        )
        return {
            "deleted": [d.get("Key") for d in data.get("Deleted", [])],
            "errors": [
                {
                    "key": e.get("Key"),
                    "code": e.get("Code"),
                    "message": e.get("Message"),
                }
                for e in data.get("Errors", [])
            ],
        }

    def _s3_list_object_versions(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        kwargs = {"Bucket": params["bucket"]}
        _set_if(kwargs, params, "prefix", "Prefix")
        _set_bounded(kwargs, params, "max_keys", "MaxKeys", 1000)
        _set_if(kwargs, params, "key_marker", "KeyMarker")
        _set_if(kwargs, params, "version_id_marker", "VersionIdMarker")
        data = self._call(client.list_object_versions, **kwargs)
        return {
            "versions": [
                {
                    "key": v.get("Key"),
                    "version_id": v.get("VersionId"),
                    "is_latest": v.get("IsLatest"),
                    "size": v.get("Size"),
                    "etag": v.get("ETag"),
                    "last_modified": _isoformat(v.get("LastModified")),
                }
                for v in data.get("Versions", [])
            ],
            "delete_markers": [
                {
                    "key": m.get("Key"),
                    "version_id": m.get("VersionId"),
                    "is_latest": m.get("IsLatest"),
                    "last_modified": _isoformat(m.get("LastModified")),
                }
                for m in data.get("DeleteMarkers", [])
            ],
            "is_truncated": data.get("IsTruncated", False),
            "next_key_marker": data.get("NextKeyMarker"),
            "next_version_id_marker": data.get("NextVersionIdMarker"),
        }

    def _s3_get_bucket_location(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        data = self._call(client.get_bucket_location, Bucket=params["bucket"])
        return {
            "bucket": params["bucket"],
            "region": data.get("LocationConstraint") or "us-east-1",
        }

    def _s3_get_bucket_versioning(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        data = self._call(client.get_bucket_versioning, Bucket=params["bucket"])
        return {
            "bucket": params["bucket"],
            "status": data.get("Status") or "Disabled",
            "mfa_delete": data.get("MFADelete"),
        }

    def _s3_put_bucket_versioning(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "status")
        if params["status"] not in ("Enabled", "Suspended"):
            raise ExecutionError(BAD_REQUEST, "status must be Enabled or Suspended")
        client = self._client("s3", credentials)
        self._call(
            client.put_bucket_versioning,
            Bucket=params["bucket"],
            VersioningConfiguration={"Status": params["status"]},
        )
        return {"status": "updated", "bucket": params["bucket"]}

    def _s3_get_bucket_tagging(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        data = self._call(client.get_bucket_tagging, Bucket=params["bucket"])
        return {"bucket": params["bucket"], "tags": _tag_dict(data.get("TagSet"))}

    def _s3_put_bucket_tagging(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "tags")
        client = self._client("s3", credentials)
        self._call(
            client.put_bucket_tagging,
            Bucket=params["bucket"],
            Tagging={"TagSet": _tag_list(params["tags"])},
        )
        return {"status": "updated", "bucket": params["bucket"]}

    def _s3_delete_bucket_tagging(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        self._call(client.delete_bucket_tagging, Bucket=params["bucket"])
        return {"status": "deleted", "bucket": params["bucket"]}

    def _s3_get_bucket_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        data = self._call(client.get_bucket_policy, Bucket=params["bucket"])
        return {"bucket": params["bucket"], "policy": _json_or_raw(data.get("Policy"))}

    def _s3_put_bucket_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "policy")
        client = self._client("s3", credentials)
        self._call(
            client.put_bucket_policy,
            Bucket=params["bucket"],
            Policy=_json_text(params["policy"]),
        )
        return {"status": "updated", "bucket": params["bucket"]}

    def _s3_delete_bucket_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        self._call(client.delete_bucket_policy, Bucket=params["bucket"])
        return {"status": "deleted", "bucket": params["bucket"]}

    def _s3_get_bucket_lifecycle(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        data = self._call(
            client.get_bucket_lifecycle_configuration, Bucket=params["bucket"]
        )
        return {"bucket": params["bucket"], "rules": data.get("Rules", [])}

    def _s3_put_bucket_lifecycle(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "rules")
        client = self._client("s3", credentials)
        self._call(
            client.put_bucket_lifecycle_configuration,
            Bucket=params["bucket"],
            LifecycleConfiguration={"Rules": params["rules"]},
        )
        return {"status": "updated", "bucket": params["bucket"]}

    def _s3_delete_bucket_lifecycle(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        self._call(client.delete_bucket_lifecycle, Bucket=params["bucket"])
        return {"status": "deleted", "bucket": params["bucket"]}

    def _s3_get_bucket_encryption(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        data = self._call(client.get_bucket_encryption, Bucket=params["bucket"])
        rules = data.get("ServerSideEncryptionConfiguration", {}).get("Rules", [])
        return {
            "bucket": params["bucket"],
            "rules": [
                {
                    "sse_algorithm": r.get(
                        "ApplyServerSideEncryptionByDefault", {}
                    ).get("SSEAlgorithm"),
                    "kms_master_key_id": r.get(
                        "ApplyServerSideEncryptionByDefault", {}
                    ).get("KMSMasterKeyID"),
                    "bucket_key_enabled": r.get("BucketKeyEnabled"),
                }
                for r in rules
            ],
        }

    def _s3_get_public_access_block(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        data = self._call(client.get_public_access_block, Bucket=params["bucket"])
        cfg = data.get("PublicAccessBlockConfiguration", {})
        return {
            "bucket": params["bucket"],
            "block_public_acls": cfg.get("BlockPublicAcls"),
            "ignore_public_acls": cfg.get("IgnorePublicAcls"),
            "block_public_policy": cfg.get("BlockPublicPolicy"),
            "restrict_public_buckets": cfg.get("RestrictPublicBuckets"),
        }

    def _s3_put_public_access_block(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        cfg = {
            "BlockPublicAcls": bool(params.get("block_public_acls", True)),
            "IgnorePublicAcls": bool(params.get("ignore_public_acls", True)),
            "BlockPublicPolicy": bool(params.get("block_public_policy", True)),
            "RestrictPublicBuckets": bool(params.get("restrict_public_buckets", True)),
        }
        self._call(
            client.put_public_access_block,
            Bucket=params["bucket"],
            PublicAccessBlockConfiguration=cfg,
        )
        return {"status": "updated", "bucket": params["bucket"]}

    def _s3_delete_public_access_block(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        self._call(client.delete_public_access_block, Bucket=params["bucket"])
        return {"status": "deleted", "bucket": params["bucket"]}

    def _s3_get_bucket_cors(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        data = self._call(client.get_bucket_cors, Bucket=params["bucket"])
        return {"bucket": params["bucket"], "cors_rules": data.get("CORSRules", [])}

    def _s3_put_bucket_cors(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "cors_rules")
        client = self._client("s3", credentials)
        self._call(
            client.put_bucket_cors,
            Bucket=params["bucket"],
            CORSConfiguration={"CORSRules": params["cors_rules"]},
        )
        return {"status": "updated", "bucket": params["bucket"]}

    def _s3_delete_bucket_cors(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        self._call(client.delete_bucket_cors, Bucket=params["bucket"])
        return {"status": "deleted", "bucket": params["bucket"]}

    def _s3_get_object_tagging(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "key")
        client = self._client("s3", credentials)
        kwargs = {"Bucket": params["bucket"], "Key": params["key"]}
        _set_if(kwargs, params, "version_id", "VersionId")
        data = self._call(client.get_object_tagging, **kwargs)
        return {
            "bucket": params["bucket"],
            "key": params["key"],
            "version_id": data.get("VersionId"),
            "tags": _tag_dict(data.get("TagSet")),
        }

    def _s3_put_object_tagging(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "key", "tags")
        client = self._client("s3", credentials)
        kwargs = {
            "Bucket": params["bucket"],
            "Key": params["key"],
            "Tagging": {"TagSet": _tag_list(params["tags"])},
        }
        _set_if(kwargs, params, "version_id", "VersionId")
        data = self._call(client.put_object_tagging, **kwargs)
        return {
            "status": "updated",
            "bucket": params["bucket"],
            "key": params["key"],
            "version_id": data.get("VersionId"),
        }

    def _s3_delete_object_tagging(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "key")
        client = self._client("s3", credentials)
        kwargs = {"Bucket": params["bucket"], "Key": params["key"]}
        _set_if(kwargs, params, "version_id", "VersionId")
        self._call(client.delete_object_tagging, **kwargs)
        return {"status": "deleted", "bucket": params["bucket"], "key": params["key"]}

    def _s3_list_multipart_uploads(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket")
        client = self._client("s3", credentials)
        kwargs = {"Bucket": params["bucket"]}
        _set_if(kwargs, params, "prefix", "Prefix")
        _set_bounded(kwargs, params, "max_uploads", "MaxUploads", 1000)
        _set_if(kwargs, params, "key_marker", "KeyMarker")
        _set_if(kwargs, params, "upload_id_marker", "UploadIdMarker")
        data = self._call(client.list_multipart_uploads, **kwargs)
        return {
            "uploads": [
                {
                    "key": u.get("Key"),
                    "upload_id": u.get("UploadId"),
                    "initiated": _isoformat(u.get("Initiated")),
                    "storage_class": u.get("StorageClass"),
                }
                for u in data.get("Uploads", [])
            ],
            "is_truncated": data.get("IsTruncated", False),
            "next_key_marker": data.get("NextKeyMarker"),
            "next_upload_id_marker": data.get("NextUploadIdMarker"),
        }

    def _s3_abort_multipart_upload(self, params: dict, credentials: dict) -> dict:
        _require(params, "bucket", "key", "upload_id")
        client = self._client("s3", credentials)
        self._call(
            client.abort_multipart_upload,
            Bucket=params["bucket"],
            Key=params["key"],
            UploadId=params["upload_id"],
        )
        return {
            "status": "aborted",
            "bucket": params["bucket"],
            "key": params["key"],
            "upload_id": params["upload_id"],
        }

    # --- EC2 (inventory, networking, volumes, images) ------------------------

    def _ec2_describe(
        self,
        params: dict,
        credentials: dict,
        method: str,
        result_key: str,
        shape,
        ids: tuple[str, str] | None = None,
        paged: bool = True,
        kwargs: dict | None = None,
        max_results_cap: int = 1000,
    ) -> dict:
        client = self._client("ec2", credentials)
        kwargs = dict(kwargs or {})
        by_id = bool(ids and params.get(ids[0]))
        if by_id:
            kwargs[ids[1]] = params[ids[0]]
        _set_if(kwargs, params, "filters", "Filters")
        if paged and not by_id:
            _set_bounded(kwargs, params, "max_results", "MaxResults", max_results_cap)
            _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(getattr(client, method), **kwargs)
        out = {result_key: [shape(item) for item in data.get(_EC2_KEYS[method], [])]}
        if paged:
            out["next_token"] = data.get("NextToken")
        return out

    def _ec2_list_images(self, params: dict, credentials: dict) -> dict:
        kwargs = {}
        if not params.get("image_ids"):
            kwargs["Owners"] = params.get("owners") or ["self"]
        return self._ec2_describe(
            params,
            credentials,
            "describe_images",
            "images",
            _ec2_image_summary,
            ("image_ids", "ImageIds"),
            kwargs=kwargs,
        )

    def _ec2_list_vpcs(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_vpcs",
            "vpcs",
            lambda v: {
                "vpc_id": v.get("VpcId"),
                "cidr_block": v.get("CidrBlock"),
                "state": v.get("State"),
                "is_default": v.get("IsDefault"),
                "tags": _tag_dict(v.get("Tags")),
            },
            ("vpc_ids", "VpcIds"),
        )

    def _ec2_list_subnets(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_subnets",
            "subnets",
            lambda s: {
                "subnet_id": s.get("SubnetId"),
                "vpc_id": s.get("VpcId"),
                "cidr_block": s.get("CidrBlock"),
                "availability_zone": s.get("AvailabilityZone"),
                "available_ip_address_count": s.get("AvailableIpAddressCount"),
                "map_public_ip_on_launch": s.get("MapPublicIpOnLaunch"),
                "state": s.get("State"),
                "tags": _tag_dict(s.get("Tags")),
            },
            ("subnet_ids", "SubnetIds"),
        )

    def _ec2_list_key_pairs(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_key_pairs",
            "key_pairs",
            lambda k: {
                "key_name": k.get("KeyName"),
                "key_pair_id": k.get("KeyPairId"),
                "key_type": k.get("KeyType"),
                "key_fingerprint": k.get("KeyFingerprint"),
                "create_time": _isoformat(k.get("CreateTime")),
                "tags": _tag_dict(k.get("Tags")),
            },
            ("key_names", "KeyNames"),
            paged=False,
        )

    def _ec2_list_snapshots(self, params: dict, credentials: dict) -> dict:
        kwargs = {}
        if not params.get("snapshot_ids"):
            kwargs["OwnerIds"] = params.get("owner_ids") or ["self"]
        return self._ec2_describe(
            params,
            credentials,
            "describe_snapshots",
            "snapshots",
            lambda s: {
                "snapshot_id": s.get("SnapshotId"),
                "volume_id": s.get("VolumeId"),
                "state": s.get("State"),
                "progress": s.get("Progress"),
                "volume_size": s.get("VolumeSize"),
                "description": s.get("Description"),
                "encrypted": s.get("Encrypted"),
                "start_time": _isoformat(s.get("StartTime")),
                "tags": _tag_dict(s.get("Tags")),
            },
            ("snapshot_ids", "SnapshotIds"),
            kwargs=kwargs,
        )

    def _ec2_list_addresses(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_addresses",
            "addresses",
            lambda a: {
                "public_ip": a.get("PublicIp"),
                "allocation_id": a.get("AllocationId"),
                "association_id": a.get("AssociationId"),
                "instance_id": a.get("InstanceId"),
                "network_interface_id": a.get("NetworkInterfaceId"),
                "private_ip": a.get("PrivateIpAddress"),
                "domain": a.get("Domain"),
                "tags": _tag_dict(a.get("Tags")),
            },
            ("allocation_ids", "AllocationIds"),
            paged=False,
        )

    def _ec2_list_regions(self, params: dict, credentials: dict) -> dict:
        client = self._client("ec2", credentials)
        kwargs = {}
        if params.get("all_regions"):
            kwargs["AllRegions"] = True
        data = self._call(client.describe_regions, **kwargs)
        return {
            "regions": [
                {
                    "region_name": r.get("RegionName"),
                    "endpoint": r.get("Endpoint"),
                    "opt_in_status": r.get("OptInStatus"),
                }
                for r in data.get("Regions", [])
            ]
        }

    def _ec2_list_availability_zones(self, params: dict, credentials: dict) -> dict:
        kwargs = {}
        if params.get("all_availability_zones"):
            kwargs["AllAvailabilityZones"] = True
        return self._ec2_describe(
            params,
            credentials,
            "describe_availability_zones",
            "availability_zones",
            lambda z: {
                "zone_name": z.get("ZoneName"),
                "zone_id": z.get("ZoneId"),
                "state": z.get("State"),
                "zone_type": z.get("ZoneType"),
                "region_name": z.get("RegionName"),
            },
            paged=False,
            kwargs=kwargs,
        )

    def _ec2_list_route_tables(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_route_tables",
            "route_tables",
            lambda t: {
                "route_table_id": t.get("RouteTableId"),
                "vpc_id": t.get("VpcId"),
                "routes": t.get("Routes", []),
                "associations": t.get("Associations", []),
                "tags": _tag_dict(t.get("Tags")),
            },
            ("route_table_ids", "RouteTableIds"),
            max_results_cap=100,
        )

    def _ec2_list_internet_gateways(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_internet_gateways",
            "internet_gateways",
            lambda g: {
                "internet_gateway_id": g.get("InternetGatewayId"),
                "attachments": g.get("Attachments", []),
                "tags": _tag_dict(g.get("Tags")),
            },
            ("internet_gateway_ids", "InternetGatewayIds"),
        )

    def _ec2_list_nat_gateways(self, params: dict, credentials: dict) -> dict:
        params = dict(params)
        client_kwargs = {}
        if params.get("filters"):
            client_kwargs["Filter"] = params.pop("filters")
        return self._ec2_describe(
            params,
            credentials,
            "describe_nat_gateways",
            "nat_gateways",
            lambda g: {
                "nat_gateway_id": g.get("NatGatewayId"),
                "vpc_id": g.get("VpcId"),
                "subnet_id": g.get("SubnetId"),
                "state": g.get("State"),
                "connectivity_type": g.get("ConnectivityType"),
                "addresses": g.get("NatGatewayAddresses", []),
                "create_time": _isoformat(g.get("CreateTime")),
                "tags": _tag_dict(g.get("Tags")),
            },
            ("nat_gateway_ids", "NatGatewayIds"),
            kwargs=client_kwargs,
        )

    def _ec2_list_network_interfaces(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_network_interfaces",
            "network_interfaces",
            lambda n: {
                "network_interface_id": n.get("NetworkInterfaceId"),
                "status": n.get("Status"),
                "interface_type": n.get("InterfaceType"),
                "vpc_id": n.get("VpcId"),
                "subnet_id": n.get("SubnetId"),
                "private_ip": n.get("PrivateIpAddress"),
                "public_ip": (n.get("Association") or {}).get("PublicIp"),
                "instance_id": (n.get("Attachment") or {}).get("InstanceId"),
                "security_groups": [g.get("GroupId") for g in n.get("Groups", [])],
                "description": n.get("Description"),
            },
            ("network_interface_ids", "NetworkInterfaceIds"),
        )

    def _ec2_list_launch_templates(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_launch_templates",
            "launch_templates",
            lambda t: {
                "launch_template_id": t.get("LaunchTemplateId"),
                "launch_template_name": t.get("LaunchTemplateName"),
                "default_version_number": t.get("DefaultVersionNumber"),
                "latest_version_number": t.get("LatestVersionNumber"),
                "create_time": _isoformat(t.get("CreateTime")),
                "tags": _tag_dict(t.get("Tags")),
            },
            ("launch_template_ids", "LaunchTemplateIds"),
            max_results_cap=200,
        )

    def _ec2_list_instance_status(self, params: dict, credentials: dict) -> dict:
        kwargs = {}
        if params.get("include_all_instances"):
            kwargs["IncludeAllInstances"] = True
        return self._ec2_describe(
            params,
            credentials,
            "describe_instance_status",
            "statuses",
            lambda s: {
                "instance_id": s.get("InstanceId"),
                "availability_zone": s.get("AvailabilityZone"),
                "state": (s.get("InstanceState") or {}).get("Name"),
                "instance_status": (s.get("InstanceStatus") or {}).get("Status"),
                "system_status": (s.get("SystemStatus") or {}).get("Status"),
                "events": s.get("Events", []),
            },
            ("instance_ids", "InstanceIds"),
            kwargs=kwargs,
        )

    def _ec2_list_instance_types(self, params: dict, credentials: dict) -> dict:
        return self._ec2_describe(
            params,
            credentials,
            "describe_instance_types",
            "instance_types",
            lambda t: {
                "instance_type": t.get("InstanceType"),
                "current_generation": t.get("CurrentGeneration"),
                "vcpus": (t.get("VCpuInfo") or {}).get("DefaultVCpus"),
                "memory_mib": (t.get("MemoryInfo") or {}).get("SizeInMiB"),
                "architectures": (t.get("ProcessorInfo") or {}).get(
                    "SupportedArchitectures", []
                ),
                "network_performance": (t.get("NetworkInfo") or {}).get(
                    "NetworkPerformance"
                ),
            },
            ("instance_types", "InstanceTypes"),
            max_results_cap=100,
        )

    def _ec2_get_console_output(self, params: dict, credentials: dict) -> dict:
        _require(params, "instance_id")
        client = self._client("ec2", credentials)
        kwargs = {"InstanceId": params["instance_id"]}
        if params.get("latest"):
            kwargs["Latest"] = True
        data = self._call(client.get_console_output, **kwargs)
        output = data.get("Output") or ""
        if output:
            output = base64.b64decode(output).decode("utf-8", errors="replace")
        return {
            "instance_id": data.get("InstanceId"),
            "timestamp": _isoformat(data.get("Timestamp")),
            "output": output,
        }

    def _ec2_run_instances(self, params: dict, credentials: dict) -> dict:
        _require(params, "image_id", "instance_type", "client_token")
        client = self._client("ec2", credentials)
        count = int(params.get("count") or 1)
        kwargs = {
            "ImageId": params["image_id"],
            "InstanceType": params["instance_type"],
            "MinCount": count,
            "MaxCount": count,
            "ClientToken": params["client_token"],
        }
        _set_if(kwargs, params, "key_name", "KeyName")
        _set_if(kwargs, params, "security_group_ids", "SecurityGroupIds")
        _set_if(kwargs, params, "subnet_id", "SubnetId")
        _set_if(kwargs, params, "user_data", "UserData")
        if params.get("iam_instance_profile_name"):
            kwargs["IamInstanceProfile"] = {"Name": params["iam_instance_profile_name"]}
        if params.get("tags"):
            kwargs["TagSpecifications"] = [
                {"ResourceType": "instance", "Tags": _tag_list(params["tags"])}
            ]
        data = self._call(client.run_instances, **kwargs)
        return {
            "reservation_id": data.get("ReservationId"),
            "instances": [_ec2_instance_summary(i) for i in data.get("Instances", [])],
        }

    def _ec2_create_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_ids", "tags")
        client = self._client("ec2", credentials)
        self._call(
            client.create_tags,
            Resources=params["resource_ids"],
            Tags=_tag_list(params["tags"]),
        )
        return {"status": "tagged", "resource_ids": params["resource_ids"]}

    def _ec2_delete_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_ids", "tag_keys")
        client = self._client("ec2", credentials)
        self._call(
            client.delete_tags,
            Resources=params["resource_ids"],
            Tags=[{"Key": k} for k in params["tag_keys"]],
        )
        return {"status": "untagged", "resource_ids": params["resource_ids"]}

    def _ec2_create_security_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "group_name", "description")
        client = self._client("ec2", credentials)
        kwargs = {
            "GroupName": params["group_name"],
            "Description": params["description"],
        }
        _set_if(kwargs, params, "vpc_id", "VpcId")
        if params.get("tags"):
            kwargs["TagSpecifications"] = [
                {"ResourceType": "security-group", "Tags": _tag_list(params["tags"])}
            ]
        data = self._call(client.create_security_group, **kwargs)
        return {"status": "created", "group_id": data.get("GroupId")}

    def _ec2_delete_security_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "group_id")
        client = self._client("ec2", credentials)
        self._call(client.delete_security_group, GroupId=params["group_id"])
        return {"status": "deleted", "group_id": params["group_id"]}

    def _ec2_sg_rules(self, params: dict, credentials: dict, method: str) -> dict:
        _require(params, "group_id", "ip_permissions")
        client = self._client("ec2", credentials)
        data = self._call(
            getattr(client, method),
            GroupId=params["group_id"],
            IpPermissions=params["ip_permissions"],
        )
        return {
            "status": "updated",
            "group_id": params["group_id"],
            "return": data.get("Return"),
            "rules": [
                {
                    "rule_id": r.get("SecurityGroupRuleId"),
                    "is_egress": r.get("IsEgress"),
                    "ip_protocol": r.get("IpProtocol"),
                    "from_port": r.get("FromPort"),
                    "to_port": r.get("ToPort"),
                    "cidr_ipv4": r.get("CidrIpv4"),
                }
                for r in data.get("SecurityGroupRules", [])
            ],
        }

    def _ec2_authorize_sg_ingress(self, params: dict, credentials: dict) -> dict:
        return self._ec2_sg_rules(
            params, credentials, "authorize_security_group_ingress"
        )

    def _ec2_revoke_sg_ingress(self, params: dict, credentials: dict) -> dict:
        return self._ec2_sg_rules(params, credentials, "revoke_security_group_ingress")

    def _ec2_authorize_sg_egress(self, params: dict, credentials: dict) -> dict:
        return self._ec2_sg_rules(
            params, credentials, "authorize_security_group_egress"
        )

    def _ec2_revoke_sg_egress(self, params: dict, credentials: dict) -> dict:
        return self._ec2_sg_rules(params, credentials, "revoke_security_group_egress")

    def _ec2_create_volume(self, params: dict, credentials: dict) -> dict:
        _require(params, "availability_zone")
        if not params.get("size") and not params.get("snapshot_id"):
            raise ExecutionError(BAD_REQUEST, "size or snapshot_id is required")
        client = self._client("ec2", credentials)
        kwargs = {"AvailabilityZone": params["availability_zone"]}
        _set_if(kwargs, params, "size", "Size", int)
        _set_if(kwargs, params, "volume_type", "VolumeType")
        _set_if(kwargs, params, "snapshot_id", "SnapshotId")
        _set_if(kwargs, params, "iops", "Iops", int)
        if params.get("encrypted") is not None:
            kwargs["Encrypted"] = bool(params["encrypted"])
        _set_if(kwargs, params, "client_token", "ClientToken")
        if params.get("tags"):
            kwargs["TagSpecifications"] = [
                {"ResourceType": "volume", "Tags": _tag_list(params["tags"])}
            ]
        data = self._call(client.create_volume, **kwargs)
        return {
            "volume_id": data.get("VolumeId"),
            "state": data.get("State"),
            "size": data.get("Size"),
            "volume_type": data.get("VolumeType"),
            "availability_zone": data.get("AvailabilityZone"),
            "create_time": _isoformat(data.get("CreateTime")),
        }

    def _ec2_delete_volume(self, params: dict, credentials: dict) -> dict:
        _require(params, "volume_id")
        client = self._client("ec2", credentials)
        self._call(client.delete_volume, VolumeId=params["volume_id"])
        return {"status": "deleted", "volume_id": params["volume_id"]}

    def _ec2_attach_volume(self, params: dict, credentials: dict) -> dict:
        _require(params, "volume_id", "instance_id", "device")
        client = self._client("ec2", credentials)
        data = self._call(
            client.attach_volume,
            VolumeId=params["volume_id"],
            InstanceId=params["instance_id"],
            Device=params["device"],
        )
        return _ec2_attachment(data)

    def _ec2_detach_volume(self, params: dict, credentials: dict) -> dict:
        _require(params, "volume_id")
        client = self._client("ec2", credentials)
        kwargs = {"VolumeId": params["volume_id"]}
        if params.get("force"):
            kwargs["Force"] = True
        data = self._call(client.detach_volume, **kwargs)
        return _ec2_attachment(data)

    def _ec2_delete_snapshot(self, params: dict, credentials: dict) -> dict:
        _require(params, "snapshot_id")
        client = self._client("ec2", credentials)
        self._call(client.delete_snapshot, SnapshotId=params["snapshot_id"])
        return {"status": "deleted", "snapshot_id": params["snapshot_id"]}

    def _ec2_allocate_address(self, params: dict, credentials: dict) -> dict:
        client = self._client("ec2", credentials)
        kwargs = {"Domain": "vpc"}
        if params.get("tags"):
            kwargs["TagSpecifications"] = [
                {"ResourceType": "elastic-ip", "Tags": _tag_list(params["tags"])}
            ]
        data = self._call(client.allocate_address, **kwargs)
        return {
            "public_ip": data.get("PublicIp"),
            "allocation_id": data.get("AllocationId"),
            "domain": data.get("Domain"),
        }

    def _ec2_release_address(self, params: dict, credentials: dict) -> dict:
        _require(params, "allocation_id")
        client = self._client("ec2", credentials)
        self._call(client.release_address, AllocationId=params["allocation_id"])
        return {"status": "released", "allocation_id": params["allocation_id"]}

    def _ec2_associate_address(self, params: dict, credentials: dict) -> dict:
        _require(params, "allocation_id")
        if not params.get("instance_id") and not params.get("network_interface_id"):
            raise ExecutionError(
                BAD_REQUEST, "instance_id or network_interface_id is required"
            )
        client = self._client("ec2", credentials)
        kwargs = {"AllocationId": params["allocation_id"]}
        _set_if(kwargs, params, "instance_id", "InstanceId")
        _set_if(kwargs, params, "network_interface_id", "NetworkInterfaceId")
        if params.get("allow_reassociation"):
            kwargs["AllowReassociation"] = True
        data = self._call(client.associate_address, **kwargs)
        return {"status": "associated", "association_id": data.get("AssociationId")}

    def _ec2_disassociate_address(self, params: dict, credentials: dict) -> dict:
        _require(params, "association_id")
        client = self._client("ec2", credentials)
        self._call(client.disassociate_address, AssociationId=params["association_id"])
        return {"status": "disassociated", "association_id": params["association_id"]}

    def _ec2_import_key_pair(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_name", "public_key_material")
        client = self._client("ec2", credentials)
        kwargs = {
            "KeyName": params["key_name"],
            "PublicKeyMaterial": params["public_key_material"].encode("utf-8"),
        }
        if params.get("tags"):
            kwargs["TagSpecifications"] = [
                {"ResourceType": "key-pair", "Tags": _tag_list(params["tags"])}
            ]
        data = self._call(client.import_key_pair, **kwargs)
        return {
            "key_name": data.get("KeyName"),
            "key_pair_id": data.get("KeyPairId"),
            "key_fingerprint": data.get("KeyFingerprint"),
        }

    def _ec2_delete_key_pair(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_name")
        client = self._client("ec2", credentials)
        self._call(client.delete_key_pair, KeyName=params["key_name"])
        return {"status": "deleted", "key_name": params["key_name"]}

    def _ec2_create_image(self, params: dict, credentials: dict) -> dict:
        _require(params, "instance_id", "name")
        client = self._client("ec2", credentials)
        kwargs = {"InstanceId": params["instance_id"], "Name": params["name"]}
        _set_if(kwargs, params, "description", "Description")
        if params.get("no_reboot"):
            kwargs["NoReboot"] = True
        if params.get("tags"):
            kwargs["TagSpecifications"] = [
                {"ResourceType": "image", "Tags": _tag_list(params["tags"])}
            ]
        data = self._call(client.create_image, **kwargs)
        return {"status": "pending", "image_id": data.get("ImageId")}

    def _ec2_deregister_image(self, params: dict, credentials: dict) -> dict:
        _require(params, "image_id")
        client = self._client("ec2", credentials)
        self._call(client.deregister_image, ImageId=params["image_id"])
        return {"status": "deregistered", "image_id": params["image_id"]}

    def _ec2_modify_instance_type(self, params: dict, credentials: dict) -> dict:
        _require(params, "instance_id", "instance_type")
        client = self._client("ec2", credentials)
        self._call(
            client.modify_instance_attribute,
            InstanceId=params["instance_id"],
            InstanceType={"Value": params["instance_type"]},
        )
        return {
            "status": "updated",
            "instance_id": params["instance_id"],
            "instance_type": params["instance_type"],
        }

    # --- Lambda (configuration, versions, aliases, concurrency) --------------

    def _lambda_get_function_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "function_name")
        client = self._client("lambda", credentials)
        kwargs = {"FunctionName": params["function_name"]}
        _set_if(kwargs, params, "qualifier", "Qualifier")
        data = self._call(client.get_function_configuration, **kwargs)
        return {"function": _lambda_detail(data)}

    def _lambda_update_function_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "function_name")
        kwargs = {"FunctionName": params["function_name"]}
        _set_if(kwargs, params, "memory_size", "MemorySize", int)
        _set_if(kwargs, params, "timeout", "Timeout", int)
        _set_if(kwargs, params, "handler", "Handler")
        _set_if(kwargs, params, "runtime", "Runtime")
        _set_if(kwargs, params, "role", "Role")
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "layers", "Layers")
        if params.get("environment") is not None:
            kwargs["Environment"] = {"Variables": params["environment"]}
        if len(kwargs) == 1:
            raise ExecutionError(
                BAD_REQUEST, "at least one setting to change is required"
            )
        client = self._client("lambda", credentials)
        data = self._call(client.update_function_configuration, **kwargs)
        return {"function": _lambda_detail(data)}

    def _lambda_create_function(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name", "role")
        code: dict = {}
        if params.get("zip_file"):
            try:
                code["ZipFile"] = base64.b64decode(params["zip_file"], validate=True)
            except ValueError:
                raise ExecutionError(BAD_REQUEST, "zip_file must be base64")
        elif params.get("s3_bucket") and params.get("s3_key"):
            code["S3Bucket"] = params["s3_bucket"]
            code["S3Key"] = params["s3_key"]
        elif params.get("image_uri"):
            code["ImageUri"] = params["image_uri"]
        else:
            raise ExecutionError(
                BAD_REQUEST, "zip_file, s3_bucket and s3_key, or image_uri is required"
            )
        kwargs = {
            "FunctionName": params["function_name"],
            "Role": params["role"],
            "Code": code,
        }
        if "ImageUri" in code:
            kwargs["PackageType"] = "Image"
        else:
            _require(params, "runtime", "handler")
            kwargs["Runtime"] = params["runtime"]
            kwargs["Handler"] = params["handler"]
        _set_if(kwargs, params, "memory_size", "MemorySize", int)
        _set_if(kwargs, params, "timeout", "Timeout", int)
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "architectures", "Architectures")
        if params.get("environment"):
            kwargs["Environment"] = {"Variables": params["environment"]}
        if params.get("publish"):
            kwargs["Publish"] = True
        _set_if(kwargs, params, "tags", "Tags")
        client = self._client("lambda", credentials)
        data = self._call(client.create_function, **kwargs)
        return {"function": _lambda_detail(data)}

    def _lambda_delete_function(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name")
        client = self._client("lambda", credentials)
        kwargs = {"FunctionName": params["function_name"]}
        _set_if(kwargs, params, "qualifier", "Qualifier")
        self._call(client.delete_function, **kwargs)
        return {"status": "deleted", "function_name": params["function_name"]}

    def _lambda_publish_version(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name")
        client = self._client("lambda", credentials)
        kwargs = {"FunctionName": params["function_name"]}
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "code_sha256", "CodeSha256")
        data = self._call(client.publish_version, **kwargs)
        return {"function": _lambda_summary(data)}

    def _lambda_list_versions_by_function(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "function_name")
        client = self._client("lambda", credentials)
        kwargs = {"FunctionName": params["function_name"]}
        _set_if(kwargs, params, "marker", "Marker")
        _set_bounded(kwargs, params, "max_items", "MaxItems", 10000)
        data = self._call(client.list_versions_by_function, **kwargs)
        return {
            "versions": [_lambda_summary(v) for v in data.get("Versions", [])],
            "next_marker": data.get("NextMarker"),
        }

    def _lambda_list_aliases(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name")
        client = self._client("lambda", credentials)
        kwargs = {"FunctionName": params["function_name"]}
        _set_if(kwargs, params, "function_version", "FunctionVersion")
        _set_if(kwargs, params, "marker", "Marker")
        _set_bounded(kwargs, params, "max_items", "MaxItems", 10000)
        data = self._call(client.list_aliases, **kwargs)
        return {
            "aliases": [_lambda_alias(a) for a in data.get("Aliases", [])],
            "next_marker": data.get("NextMarker"),
        }

    def _lambda_create_alias(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name", "name", "function_version")
        client = self._client("lambda", credentials)
        kwargs = {
            "FunctionName": params["function_name"],
            "Name": params["name"],
            "FunctionVersion": params["function_version"],
        }
        _set_if(kwargs, params, "description", "Description")
        data = self._call(client.create_alias, **kwargs)
        return {"alias": _lambda_alias(data)}

    def _lambda_update_alias(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name", "name")
        client = self._client("lambda", credentials)
        kwargs = {"FunctionName": params["function_name"], "Name": params["name"]}
        _set_if(kwargs, params, "function_version", "FunctionVersion")
        _set_if(kwargs, params, "description", "Description")
        data = self._call(client.update_alias, **kwargs)
        return {"alias": _lambda_alias(data)}

    def _lambda_delete_alias(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name", "name")
        client = self._client("lambda", credentials)
        self._call(
            client.delete_alias,
            FunctionName=params["function_name"],
            Name=params["name"],
        )
        return {"status": "deleted", "name": params["name"]}

    def _lambda_list_event_source_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        client = self._client("lambda", credentials)
        kwargs = {}
        _set_if(kwargs, params, "function_name", "FunctionName")
        _set_if(kwargs, params, "event_source_arn", "EventSourceArn")
        _set_if(kwargs, params, "marker", "Marker")
        _set_bounded(kwargs, params, "max_items", "MaxItems", 10000)
        data = self._call(client.list_event_source_mappings, **kwargs)
        return {
            "event_source_mappings": [
                {
                    "uuid": m.get("UUID"),
                    "event_source_arn": m.get("EventSourceArn"),
                    "function_arn": m.get("FunctionArn"),
                    "state": m.get("State"),
                    "batch_size": m.get("BatchSize"),
                    "last_modified": _isoformat(m.get("LastModified")),
                    "last_processing_result": m.get("LastProcessingResult"),
                }
                for m in data.get("EventSourceMappings", [])
            ],
            "next_marker": data.get("NextMarker"),
        }

    def _lambda_put_function_concurrency(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name")
        if params.get("reserved_concurrent_executions") is None:
            raise ExecutionError(
                BAD_REQUEST, "reserved_concurrent_executions is required"
            )
        client = self._client("lambda", credentials)
        data = self._call(
            client.put_function_concurrency,
            FunctionName=params["function_name"],
            ReservedConcurrentExecutions=int(params["reserved_concurrent_executions"]),
        )
        return {
            "function_name": params["function_name"],
            "reserved_concurrent_executions": data.get("ReservedConcurrentExecutions"),
        }

    def _lambda_delete_function_concurrency(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "function_name")
        client = self._client("lambda", credentials)
        self._call(
            client.delete_function_concurrency, FunctionName=params["function_name"]
        )
        return {"status": "deleted", "function_name": params["function_name"]}

    def _lambda_get_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name")
        client = self._client("lambda", credentials)
        kwargs = {"FunctionName": params["function_name"]}
        _set_if(kwargs, params, "qualifier", "Qualifier")
        data = self._call(client.get_policy, **kwargs)
        return {
            "policy": _json_or_raw(data.get("Policy")),
            "revision_id": data.get("RevisionId"),
        }

    def _lambda_list_layers(self, params: dict, credentials: dict) -> dict:
        client = self._client("lambda", credentials)
        kwargs = {}
        _set_if(kwargs, params, "compatible_runtime", "CompatibleRuntime")
        _set_if(kwargs, params, "marker", "Marker")
        _set_bounded(kwargs, params, "max_items", "MaxItems", 50)
        data = self._call(client.list_layers, **kwargs)
        return {
            "layers": [
                {
                    "layer_name": layer.get("LayerName"),
                    "layer_arn": layer.get("LayerArn"),
                    "latest_version_arn": (
                        layer.get("LatestMatchingVersion") or {}
                    ).get("LayerVersionArn"),
                    "latest_version": (layer.get("LatestMatchingVersion") or {}).get(
                        "Version"
                    ),
                    "compatible_runtimes": (
                        layer.get("LatestMatchingVersion") or {}
                    ).get("CompatibleRuntimes", []),
                }
                for layer in data.get("Layers", [])
            ],
            "next_marker": data.get("NextMarker"),
        }

    def _lambda_list_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_arn")
        client = self._client("lambda", credentials)
        data = self._call(client.list_tags, Resource=params["function_arn"])
        return {"tags": data.get("Tags", {})}

    def _lambda_tag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_arn", "tags")
        client = self._client("lambda", credentials)
        self._call(
            client.tag_resource, Resource=params["function_arn"], Tags=params["tags"]
        )
        return {"status": "tagged", "function_arn": params["function_arn"]}

    def _lambda_untag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_arn", "tag_keys")
        client = self._client("lambda", credentials)
        self._call(
            client.untag_resource,
            Resource=params["function_arn"],
            TagKeys=params["tag_keys"],
        )
        return {"status": "untagged", "function_arn": params["function_arn"]}

    def _lambda_list_function_url_configs(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "function_name")
        client = self._client("lambda", credentials)
        kwargs = {"FunctionName": params["function_name"]}
        _set_if(kwargs, params, "marker", "Marker")
        _set_bounded(kwargs, params, "max_items", "MaxItems", 50)
        data = self._call(client.list_function_url_configs, **kwargs)
        return {
            "function_urls": [
                {
                    "function_url": u.get("FunctionUrl"),
                    "function_arn": u.get("FunctionArn"),
                    "auth_type": u.get("AuthType"),
                    "invoke_mode": u.get("InvokeMode"),
                    "cors": u.get("Cors"),
                    "creation_time": u.get("CreationTime"),
                }
                for u in data.get("FunctionUrlConfigs", [])
            ],
            "next_marker": data.get("NextMarker"),
        }

    # --- IAM (identities, policies, access keys) -----------------------------

    def _iam_list(
        self,
        params: dict,
        credentials: dict,
        method: str,
        result_key: str,
        response_key: str,
        shape,
        kwargs: dict | None = None,
    ) -> dict:
        client = self._client("iam", credentials)
        kwargs = dict(kwargs or {})
        _set_if(kwargs, params, "marker", "Marker")
        _set_bounded(kwargs, params, "max_items", "MaxItems", 1000)
        data = self._call(getattr(client, method), **kwargs)
        return {
            result_key: [shape(item) for item in data.get(response_key, [])],
            "marker": data.get("Marker"),
            "is_truncated": data.get("IsTruncated", False),
        }

    def _iam_get_user(self, params: dict, credentials: dict) -> dict:
        client = self._client("iam", credentials)
        kwargs = {}
        _set_if(kwargs, params, "user_name", "UserName")
        data = self._call(client.get_user, **kwargs)
        u = data.get("User", {})
        return {
            "user": {
                "user_name": u.get("UserName"),
                "user_id": u.get("UserId"),
                "arn": u.get("Arn"),
                "path": u.get("Path"),
                "create_date": _isoformat(u.get("CreateDate")),
                "password_last_used": _isoformat(u.get("PasswordLastUsed")),
                "tags": _tag_dict(u.get("Tags")),
            }
        }

    def _iam_get_role(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name")
        client = self._client("iam", credentials)
        data = self._call(client.get_role, RoleName=params["role_name"])
        r = data.get("Role", {})
        return {
            "role": {
                "role_name": r.get("RoleName"),
                "role_id": r.get("RoleId"),
                "arn": r.get("Arn"),
                "path": r.get("Path"),
                "description": r.get("Description"),
                "max_session_duration": r.get("MaxSessionDuration"),
                "create_date": _isoformat(r.get("CreateDate")),
                "assume_role_policy": _policy_document(
                    r.get("AssumeRolePolicyDocument")
                ),
                "last_used": _isoformat(
                    (r.get("RoleLastUsed") or {}).get("LastUsedDate")
                ),
                "tags": _tag_dict(r.get("Tags")),
            }
        }

    def _iam_list_groups(self, params: dict, credentials: dict) -> dict:
        kwargs = {}
        _set_if(kwargs, params, "path_prefix", "PathPrefix")
        return self._iam_list(
            params, credentials, "list_groups", "groups", "Groups", _iam_group, kwargs
        )

    def _iam_list_policies(self, params: dict, credentials: dict) -> dict:
        kwargs = {"Scope": params.get("scope") or "Local"}
        if params.get("only_attached"):
            kwargs["OnlyAttached"] = True
        _set_if(kwargs, params, "path_prefix", "PathPrefix")
        return self._iam_list(
            params,
            credentials,
            "list_policies",
            "policies",
            "Policies",
            _iam_policy,
            kwargs,
        )

    def _iam_get_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "policy_arn")
        client = self._client("iam", credentials)
        data = self._call(client.get_policy, PolicyArn=params["policy_arn"])
        return {"policy": _iam_policy(data.get("Policy", {}))}

    def _iam_get_policy_version(self, params: dict, credentials: dict) -> dict:
        _require(params, "policy_arn")
        client = self._client("iam", credentials)
        version_id = params.get("version_id")
        if not version_id:
            policy = self._call(client.get_policy, PolicyArn=params["policy_arn"])
            version_id = policy.get("Policy", {}).get("DefaultVersionId")
        data = self._call(
            client.get_policy_version,
            PolicyArn=params["policy_arn"],
            VersionId=version_id,
        )
        v = data.get("PolicyVersion", {})
        return {
            "policy_arn": params["policy_arn"],
            "version_id": v.get("VersionId"),
            "is_default_version": v.get("IsDefaultVersion"),
            "create_date": _isoformat(v.get("CreateDate")),
            "document": _policy_document(v.get("Document")),
        }

    def _iam_list_attached_user_policies(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_name")
        return self._iam_list(
            params,
            credentials,
            "list_attached_user_policies",
            "attached_policies",
            "AttachedPolicies",
            _iam_attached,
            {"UserName": params["user_name"]},
        )

    def _iam_list_attached_role_policies(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name")
        return self._iam_list(
            params,
            credentials,
            "list_attached_role_policies",
            "attached_policies",
            "AttachedPolicies",
            _iam_attached,
            {"RoleName": params["role_name"]},
        )

    def _iam_list_user_policies(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_name")
        return self._iam_list(
            params,
            credentials,
            "list_user_policies",
            "policy_names",
            "PolicyNames",
            str,
            {"UserName": params["user_name"]},
        )

    def _iam_list_role_policies(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name")
        return self._iam_list(
            params,
            credentials,
            "list_role_policies",
            "policy_names",
            "PolicyNames",
            str,
            {"RoleName": params["role_name"]},
        )

    def _iam_list_access_keys(self, params: dict, credentials: dict) -> dict:
        kwargs = {}
        _set_if(kwargs, params, "user_name", "UserName")
        return self._iam_list(
            params,
            credentials,
            "list_access_keys",
            "access_keys",
            "AccessKeyMetadata",
            lambda k: {
                "access_key_id": k.get("AccessKeyId"),
                "user_name": k.get("UserName"),
                "status": k.get("Status"),
                "create_date": _isoformat(k.get("CreateDate")),
            },
            kwargs,
        )

    def _iam_get_account_summary(self, params: dict, credentials: dict) -> dict:
        client = self._client("iam", credentials)
        data = self._call(client.get_account_summary)
        return {"summary": data.get("SummaryMap", {})}

    def _iam_list_mfa_devices(self, params: dict, credentials: dict) -> dict:
        kwargs = {}
        _set_if(kwargs, params, "user_name", "UserName")
        return self._iam_list(
            params,
            credentials,
            "list_mfa_devices",
            "mfa_devices",
            "MFADevices",
            lambda d: {
                "user_name": d.get("UserName"),
                "serial_number": d.get("SerialNumber"),
                "enable_date": _isoformat(d.get("EnableDate")),
            },
            kwargs,
        )

    def _iam_list_groups_for_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_name")
        return self._iam_list(
            params,
            credentials,
            "list_groups_for_user",
            "groups",
            "Groups",
            _iam_group,
            {"UserName": params["user_name"]},
        )

    def _iam_list_instance_profiles(self, params: dict, credentials: dict) -> dict:
        kwargs = {}
        _set_if(kwargs, params, "path_prefix", "PathPrefix")
        return self._iam_list(
            params,
            credentials,
            "list_instance_profiles",
            "instance_profiles",
            "InstanceProfiles",
            lambda p: {
                "instance_profile_name": p.get("InstanceProfileName"),
                "instance_profile_id": p.get("InstanceProfileId"),
                "arn": p.get("Arn"),
                "roles": [r.get("RoleName") for r in p.get("Roles", [])],
                "create_date": _isoformat(p.get("CreateDate")),
            },
            kwargs,
        )

    def _iam_policy_link(
        self, params: dict, credentials: dict, method: str, entity: str
    ) -> dict:
        name_param = f"{entity}_name"
        _require(params, name_param, "policy_arn")
        client = self._client("iam", credentials)
        key = "RoleName" if entity == "role" else "UserName"
        self._call(
            getattr(client, method),
            **{key: params[name_param], "PolicyArn": params["policy_arn"]},
        )
        status = "attached" if method.startswith("attach") else "detached"
        return {
            "status": status,
            name_param: params[name_param],
            "policy_arn": params["policy_arn"],
        }

    def _iam_attach_role_policy(self, params: dict, credentials: dict) -> dict:
        return self._iam_policy_link(params, credentials, "attach_role_policy", "role")

    def _iam_detach_role_policy(self, params: dict, credentials: dict) -> dict:
        return self._iam_policy_link(params, credentials, "detach_role_policy", "role")

    def _iam_attach_user_policy(self, params: dict, credentials: dict) -> dict:
        return self._iam_policy_link(params, credentials, "attach_user_policy", "user")

    def _iam_detach_user_policy(self, params: dict, credentials: dict) -> dict:
        return self._iam_policy_link(params, credentials, "detach_user_policy", "user")

    def _iam_create_role(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name", "assume_role_policy")
        client = self._client("iam", credentials)
        kwargs = {
            "RoleName": params["role_name"],
            "AssumeRolePolicyDocument": _json_text(params["assume_role_policy"]),
        }
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "path", "Path")
        _set_if(kwargs, params, "max_session_duration", "MaxSessionDuration", int)
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_role, **kwargs)
        r = data.get("Role", {})
        return {
            "status": "created",
            "role_name": r.get("RoleName"),
            "role_id": r.get("RoleId"),
            "arn": r.get("Arn"),
        }

    def _iam_delete_role(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name")
        client = self._client("iam", credentials)
        self._call(client.delete_role, RoleName=params["role_name"])
        return {"status": "deleted", "role_name": params["role_name"]}

    def _iam_create_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_name")
        client = self._client("iam", credentials)
        kwargs = {"UserName": params["user_name"]}
        _set_if(kwargs, params, "path", "Path")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_user, **kwargs)
        u = data.get("User", {})
        return {
            "status": "created",
            "user_name": u.get("UserName"),
            "user_id": u.get("UserId"),
            "arn": u.get("Arn"),
        }

    def _iam_delete_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_name")
        client = self._client("iam", credentials)
        self._call(client.delete_user, UserName=params["user_name"])
        return {"status": "deleted", "user_name": params["user_name"]}

    def _iam_add_user_to_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "group_name", "user_name")
        client = self._client("iam", credentials)
        self._call(
            client.add_user_to_group,
            GroupName=params["group_name"],
            UserName=params["user_name"],
        )
        return {
            "status": "added",
            "group_name": params["group_name"],
            "user_name": params["user_name"],
        }

    def _iam_remove_user_from_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "group_name", "user_name")
        client = self._client("iam", credentials)
        self._call(
            client.remove_user_from_group,
            GroupName=params["group_name"],
            UserName=params["user_name"],
        )
        return {
            "status": "removed",
            "group_name": params["group_name"],
            "user_name": params["user_name"],
        }

    def _iam_update_access_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_key_id", "status")
        if params["status"] not in ("Active", "Inactive"):
            raise ExecutionError(BAD_REQUEST, "status must be Active or Inactive")
        client = self._client("iam", credentials)
        kwargs = {"AccessKeyId": params["access_key_id"], "Status": params["status"]}
        _set_if(kwargs, params, "user_name", "UserName")
        self._call(client.update_access_key, **kwargs)
        return {
            "status": "updated",
            "access_key_id": params["access_key_id"],
            "key_status": params["status"],
        }

    def _iam_delete_access_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_key_id")
        client = self._client("iam", credentials)
        kwargs = {"AccessKeyId": params["access_key_id"]}
        _set_if(kwargs, params, "user_name", "UserName")
        self._call(client.delete_access_key, **kwargs)
        return {"status": "deleted", "access_key_id": params["access_key_id"]}

    def _iam_create_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "policy_name", "policy_document")
        client = self._client("iam", credentials)
        kwargs = {
            "PolicyName": params["policy_name"],
            "PolicyDocument": _json_text(params["policy_document"]),
        }
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "path", "Path")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_policy, **kwargs)
        return {"status": "created", "policy": _iam_policy(data.get("Policy", {}))}

    def _iam_delete_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "policy_arn")
        client = self._client("iam", credentials)
        self._call(client.delete_policy, PolicyArn=params["policy_arn"])
        return {"status": "deleted", "policy_arn": params["policy_arn"]}

    def _iam_update_assume_role_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name", "policy_document")
        client = self._client("iam", credentials)
        self._call(
            client.update_assume_role_policy,
            RoleName=params["role_name"],
            PolicyDocument=_json_text(params["policy_document"]),
        )
        return {"status": "updated", "role_name": params["role_name"]}

    # --- CloudWatch Logs (streams, events, Insights, retention) --------------

    def _logs_describe_log_streams(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_name")
        client = self._client("logs", credentials)
        kwargs = {"logGroupName": params["log_group_name"]}
        _set_if(kwargs, params, "prefix", "logStreamNamePrefix")
        _set_if(kwargs, params, "order_by", "orderBy")
        if params.get("descending"):
            kwargs["descending"] = True
        _set_bounded(kwargs, params, "limit", "limit", 50)
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.describe_log_streams, **kwargs)
        return {
            "log_streams": [
                {
                    "name": s.get("logStreamName"),
                    "creation_time": s.get("creationTime"),
                    "first_event_timestamp": s.get("firstEventTimestamp"),
                    "last_event_timestamp": s.get("lastEventTimestamp"),
                    "last_ingestion_time": s.get("lastIngestionTime"),
                }
                for s in data.get("logStreams", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _logs_get_log_events(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_name", "log_stream_name")
        client = self._client("logs", credentials)
        kwargs = {
            "logGroupName": params["log_group_name"],
            "logStreamName": params["log_stream_name"],
        }
        _set_if(kwargs, params, "start_time", "startTime", int)
        _set_if(kwargs, params, "end_time", "endTime", int)
        if params.get("start_from_head"):
            kwargs["startFromHead"] = True
        _set_bounded(kwargs, params, "limit", "limit", 10000)
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.get_log_events, **kwargs)
        return {
            "events": [
                {
                    "timestamp": e.get("timestamp"),
                    "message": e.get("message"),
                    "ingestion_time": e.get("ingestionTime"),
                }
                for e in data.get("events", [])
            ],
            "next_forward_token": data.get("nextForwardToken"),
            "next_backward_token": data.get("nextBackwardToken"),
        }

    def _logs_create_log_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_name")
        client = self._client("logs", credentials)
        kwargs = {"logGroupName": params["log_group_name"]}
        _set_if(kwargs, params, "kms_key_id", "kmsKeyId")
        _set_if(kwargs, params, "tags", "tags")
        self._call(client.create_log_group, **kwargs)
        return {"status": "created", "log_group_name": params["log_group_name"]}

    def _logs_delete_log_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_name")
        client = self._client("logs", credentials)
        self._call(client.delete_log_group, logGroupName=params["log_group_name"])
        return {"status": "deleted", "log_group_name": params["log_group_name"]}

    def _logs_put_retention_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_name", "retention_in_days")
        client = self._client("logs", credentials)
        self._call(
            client.put_retention_policy,
            logGroupName=params["log_group_name"],
            retentionInDays=int(params["retention_in_days"]),
        )
        return {
            "status": "updated",
            "log_group_name": params["log_group_name"],
            "retention_in_days": int(params["retention_in_days"]),
        }

    def _logs_delete_retention_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_name")
        client = self._client("logs", credentials)
        self._call(
            client.delete_retention_policy, logGroupName=params["log_group_name"]
        )
        return {"status": "deleted", "log_group_name": params["log_group_name"]}

    def _logs_start_query(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_names", "query_string")
        for name in ("start_time", "end_time"):
            if params.get(name) is None:
                raise ExecutionError(BAD_REQUEST, f"{name} is required")
        client = self._client("logs", credentials)
        kwargs = {
            "logGroupNames": params["log_group_names"],
            "queryString": params["query_string"],
            "startTime": int(params["start_time"]),
            "endTime": int(params["end_time"]),
        }
        _set_bounded(kwargs, params, "limit", "limit", 10000)
        data = self._call(client.start_query, **kwargs)
        return {"query_id": data.get("queryId")}

    def _logs_get_query_results(self, params: dict, credentials: dict) -> dict:
        _require(params, "query_id")
        client = self._client("logs", credentials)
        data = self._call(client.get_query_results, queryId=params["query_id"])
        return {
            "status": data.get("status"),
            "results": [
                {f.get("field"): f.get("value") for f in row}
                for row in data.get("results", [])
            ],
            "statistics": data.get("statistics", {}),
        }

    def _logs_stop_query(self, params: dict, credentials: dict) -> dict:
        _require(params, "query_id")
        client = self._client("logs", credentials)
        data = self._call(client.stop_query, queryId=params["query_id"])
        return {"query_id": params["query_id"], "stopped": data.get("success", False)}

    def _logs_describe_metric_filters(self, params: dict, credentials: dict) -> dict:
        client = self._client("logs", credentials)
        kwargs = {}
        _set_if(kwargs, params, "log_group_name", "logGroupName")
        _set_if(kwargs, params, "filter_name_prefix", "filterNamePrefix")
        _set_bounded(kwargs, params, "limit", "limit", 50)
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.describe_metric_filters, **kwargs)
        return {
            "metric_filters": [
                {
                    "filter_name": f.get("filterName"),
                    "log_group_name": f.get("logGroupName"),
                    "filter_pattern": f.get("filterPattern"),
                    "metric_transformations": f.get("metricTransformations", []),
                    "creation_time": f.get("creationTime"),
                }
                for f in data.get("metricFilters", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _logs_describe_subscription_filters(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "log_group_name")
        client = self._client("logs", credentials)
        kwargs = {"logGroupName": params["log_group_name"]}
        _set_if(kwargs, params, "filter_name_prefix", "filterNamePrefix")
        _set_bounded(kwargs, params, "limit", "limit", 50)
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.describe_subscription_filters, **kwargs)
        return {
            "subscription_filters": [
                {
                    "filter_name": f.get("filterName"),
                    "log_group_name": f.get("logGroupName"),
                    "filter_pattern": f.get("filterPattern"),
                    "destination_arn": f.get("destinationArn"),
                    "role_arn": f.get("roleArn"),
                    "distribution": f.get("distribution"),
                    "creation_time": f.get("creationTime"),
                }
                for f in data.get("subscriptionFilters", [])
            ],
            "next_token": data.get("nextToken"),
        }

    # --- CloudWatch (metrics, alarms, dashboards) ----------------------------

    def _cw_list_metrics(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudwatch", credentials)
        kwargs = {}
        _set_if(kwargs, params, "namespace", "Namespace")
        _set_if(kwargs, params, "metric_name", "MetricName")
        _set_if(kwargs, params, "dimensions", "Dimensions")
        if params.get("recently_active"):
            kwargs["RecentlyActive"] = "PT3H"
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_metrics, **kwargs)
        return {
            "metrics": [
                {
                    "namespace": m.get("Namespace"),
                    "metric_name": m.get("MetricName"),
                    "dimensions": m.get("Dimensions", []),
                }
                for m in data.get("Metrics", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cw_get_metric_data(self, params: dict, credentials: dict) -> dict:
        _require(params, "metric_data_queries", "start_time", "end_time")
        client = self._client("cloudwatch", credentials)
        kwargs = {
            "MetricDataQueries": params["metric_data_queries"],
            "StartTime": params["start_time"],
            "EndTime": params["end_time"],
        }
        _set_if(kwargs, params, "scan_by", "ScanBy")
        _set_if(kwargs, params, "max_datapoints", "MaxDatapoints", int)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.get_metric_data, **kwargs)
        return {
            "results": [
                {
                    "id": r.get("Id"),
                    "label": r.get("Label"),
                    "status_code": r.get("StatusCode"),
                    "timestamps": [_isoformat(t) for t in r.get("Timestamps", [])],
                    "values": r.get("Values", []),
                }
                for r in data.get("MetricDataResults", [])
            ],
            "messages": data.get("Messages", []),
            "next_token": data.get("NextToken"),
        }

    def _cw_describe_alarms(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudwatch", credentials)
        kwargs = {}
        _set_if(kwargs, params, "alarm_names", "AlarmNames")
        _set_if(kwargs, params, "alarm_name_prefix", "AlarmNamePrefix")
        _set_if(kwargs, params, "state_value", "StateValue")
        _set_bounded(kwargs, params, "max_records", "MaxRecords", 100)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.describe_alarms, **kwargs)
        return {
            "alarms": [
                {
                    "alarm_name": a.get("AlarmName"),
                    "alarm_arn": a.get("AlarmArn"),
                    "description": a.get("AlarmDescription"),
                    "state_value": a.get("StateValue"),
                    "state_reason": a.get("StateReason"),
                    "state_updated": _isoformat(a.get("StateUpdatedTimestamp")),
                    "namespace": a.get("Namespace"),
                    "metric_name": a.get("MetricName"),
                    "dimensions": a.get("Dimensions", []),
                    "statistic": a.get("Statistic"),
                    "period": a.get("Period"),
                    "evaluation_periods": a.get("EvaluationPeriods"),
                    "threshold": a.get("Threshold"),
                    "comparison_operator": a.get("ComparisonOperator"),
                    "actions_enabled": a.get("ActionsEnabled"),
                    "alarm_actions": a.get("AlarmActions", []),
                }
                for a in data.get("MetricAlarms", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cw_describe_alarm_history(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudwatch", credentials)
        kwargs = {}
        _set_if(kwargs, params, "alarm_name", "AlarmName")
        _set_if(kwargs, params, "history_item_type", "HistoryItemType")
        _set_if(kwargs, params, "start_date", "StartDate")
        _set_if(kwargs, params, "end_date", "EndDate")
        _set_bounded(kwargs, params, "max_records", "MaxRecords", 100)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.describe_alarm_history, **kwargs)
        return {
            "history": [
                {
                    "alarm_name": h.get("AlarmName"),
                    "timestamp": _isoformat(h.get("Timestamp")),
                    "history_item_type": h.get("HistoryItemType"),
                    "summary": h.get("HistorySummary"),
                }
                for h in data.get("AlarmHistoryItems", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cw_put_metric_alarm(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "alarm_name",
            "namespace",
            "metric_name",
            "statistic",
            "period",
            "evaluation_periods",
            "comparison_operator",
        )
        if params.get("threshold") is None:
            raise ExecutionError(BAD_REQUEST, "threshold is required")
        client = self._client("cloudwatch", credentials)
        kwargs = {
            "AlarmName": params["alarm_name"],
            "Namespace": params["namespace"],
            "MetricName": params["metric_name"],
            "Statistic": params["statistic"],
            "Period": int(params["period"]),
            "EvaluationPeriods": int(params["evaluation_periods"]),
            "Threshold": float(params["threshold"]),
            "ComparisonOperator": params["comparison_operator"],
        }
        _set_if(kwargs, params, "alarm_description", "AlarmDescription")
        _set_if(kwargs, params, "dimensions", "Dimensions")
        _set_if(kwargs, params, "datapoints_to_alarm", "DatapointsToAlarm", int)
        _set_if(kwargs, params, "treat_missing_data", "TreatMissingData")
        _set_if(kwargs, params, "alarm_actions", "AlarmActions")
        _set_if(kwargs, params, "ok_actions", "OKActions")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        self._call(client.put_metric_alarm, **kwargs)
        return {"status": "saved", "alarm_name": params["alarm_name"]}

    def _cw_delete_alarms(self, params: dict, credentials: dict) -> dict:
        _require(params, "alarm_names")
        client = self._client("cloudwatch", credentials)
        self._call(client.delete_alarms, AlarmNames=params["alarm_names"])
        return {"status": "deleted", "alarm_names": params["alarm_names"]}

    def _cw_set_alarm_state(self, params: dict, credentials: dict) -> dict:
        _require(params, "alarm_name", "state_value", "state_reason")
        client = self._client("cloudwatch", credentials)
        self._call(
            client.set_alarm_state,
            AlarmName=params["alarm_name"],
            StateValue=params["state_value"],
            StateReason=params["state_reason"],
        )
        return {
            "status": "updated",
            "alarm_name": params["alarm_name"],
            "state_value": params["state_value"],
        }

    def _cw_enable_alarm_actions(self, params: dict, credentials: dict) -> dict:
        _require(params, "alarm_names")
        client = self._client("cloudwatch", credentials)
        self._call(client.enable_alarm_actions, AlarmNames=params["alarm_names"])
        return {"status": "enabled", "alarm_names": params["alarm_names"]}

    def _cw_disable_alarm_actions(self, params: dict, credentials: dict) -> dict:
        _require(params, "alarm_names")
        client = self._client("cloudwatch", credentials)
        self._call(client.disable_alarm_actions, AlarmNames=params["alarm_names"])
        return {"status": "disabled", "alarm_names": params["alarm_names"]}

    def _cw_put_metric_data(self, params: dict, credentials: dict) -> dict:
        _require(params, "namespace", "metric_data")
        if params["namespace"].startswith("AWS/"):
            raise ExecutionError(BAD_REQUEST, "namespace must not start with AWS/")
        client = self._client("cloudwatch", credentials)
        self._call(
            client.put_metric_data,
            Namespace=params["namespace"],
            MetricData=params["metric_data"],
        )
        return {
            "status": "published",
            "namespace": params["namespace"],
            "count": len(params["metric_data"]),
        }

    def _cw_list_dashboards(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudwatch", credentials)
        kwargs = {}
        _set_if(kwargs, params, "dashboard_name_prefix", "DashboardNamePrefix")
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_dashboards, **kwargs)
        return {
            "dashboards": [
                {
                    "dashboard_name": d.get("DashboardName"),
                    "dashboard_arn": d.get("DashboardArn"),
                    "last_modified": _isoformat(d.get("LastModified")),
                    "size": d.get("Size"),
                }
                for d in data.get("DashboardEntries", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cw_get_dashboard(self, params: dict, credentials: dict) -> dict:
        _require(params, "dashboard_name")
        client = self._client("cloudwatch", credentials)
        data = self._call(client.get_dashboard, DashboardName=params["dashboard_name"])
        return {
            "dashboard_name": data.get("DashboardName"),
            "dashboard_arn": data.get("DashboardArn"),
            "dashboard_body": _json_or_raw(data.get("DashboardBody")),
        }

    def _cw_put_dashboard(self, params: dict, credentials: dict) -> dict:
        _require(params, "dashboard_name", "dashboard_body")
        client = self._client("cloudwatch", credentials)
        data = self._call(
            client.put_dashboard,
            DashboardName=params["dashboard_name"],
            DashboardBody=_json_text(params["dashboard_body"]),
        )
        return {
            "status": "saved",
            "dashboard_name": params["dashboard_name"],
            "validation_messages": data.get("DashboardValidationMessages", []),
        }

    def _cw_delete_dashboards(self, params: dict, credentials: dict) -> dict:
        _require(params, "dashboard_names")
        client = self._client("cloudwatch", credentials)
        self._call(client.delete_dashboards, DashboardNames=params["dashboard_names"])
        return {"status": "deleted", "dashboard_names": params["dashboard_names"]}

    # --- RDS (snapshots, clusters, lifecycle, events) ------------------------

    def _rds_page(self, params: dict, kwargs: dict) -> dict:
        if params.get("max_records"):
            kwargs["MaxRecords"] = max(20, min(int(params["max_records"]), 100))
        _set_if(kwargs, params, "marker", "Marker")
        return kwargs

    def _rds_reboot_db_instance(self, params: dict, credentials: dict) -> dict:
        _require(params, "db_instance_identifier")
        client = self._client("rds", credentials)
        kwargs = {"DBInstanceIdentifier": params["db_instance_identifier"]}
        if params.get("force_failover"):
            kwargs["ForceFailover"] = True
        data = self._call(client.reboot_db_instance, **kwargs)
        return {
            "status": "accepted",
            "db_instance": _rds_instance_summary(data.get("DBInstance", {})),
        }

    def _rds_describe_db_snapshots(self, params: dict, credentials: dict) -> dict:
        client = self._client("rds", credentials)
        kwargs = {}
        _set_if(kwargs, params, "db_instance_identifier", "DBInstanceIdentifier")
        _set_if(kwargs, params, "db_snapshot_identifier", "DBSnapshotIdentifier")
        _set_if(kwargs, params, "snapshot_type", "SnapshotType")
        data = self._call(
            client.describe_db_snapshots, **self._rds_page(params, kwargs)
        )
        return {
            "db_snapshots": [_rds_snapshot(s) for s in data.get("DBSnapshots", [])],
            "marker": data.get("Marker"),
        }

    def _rds_delete_db_snapshot(self, params: dict, credentials: dict) -> dict:
        _require(params, "db_snapshot_identifier")
        client = self._client("rds", credentials)
        data = self._call(
            client.delete_db_snapshot,
            DBSnapshotIdentifier=params["db_snapshot_identifier"],
        )
        return {
            "status": "deleted",
            "db_snapshot": _rds_snapshot(data.get("DBSnapshot", {})),
        }

    def _rds_describe_db_clusters(self, params: dict, credentials: dict) -> dict:
        client = self._client("rds", credentials)
        kwargs = {}
        _set_if(kwargs, params, "db_cluster_identifier", "DBClusterIdentifier")
        data = self._call(client.describe_db_clusters, **self._rds_page(params, kwargs))
        return {
            "db_clusters": [_rds_cluster(c) for c in data.get("DBClusters", [])],
            "marker": data.get("Marker"),
        }

    def _rds_start_db_cluster(self, params: dict, credentials: dict) -> dict:
        _require(params, "db_cluster_identifier")
        client = self._client("rds", credentials)
        data = self._call(
            client.start_db_cluster,
            DBClusterIdentifier=params["db_cluster_identifier"],
        )
        return {
            "status": "accepted",
            "db_cluster": _rds_cluster(data.get("DBCluster", {})),
        }

    def _rds_stop_db_cluster(self, params: dict, credentials: dict) -> dict:
        _require(params, "db_cluster_identifier")
        client = self._client("rds", credentials)
        data = self._call(
            client.stop_db_cluster,
            DBClusterIdentifier=params["db_cluster_identifier"],
        )
        return {
            "status": "accepted",
            "db_cluster": _rds_cluster(data.get("DBCluster", {})),
        }

    def _rds_create_db_cluster_snapshot(self, params: dict, credentials: dict) -> dict:
        _require(params, "db_cluster_identifier", "db_cluster_snapshot_identifier")
        client = self._client("rds", credentials)
        data = self._call(
            client.create_db_cluster_snapshot,
            DBClusterIdentifier=params["db_cluster_identifier"],
            DBClusterSnapshotIdentifier=params["db_cluster_snapshot_identifier"],
        )
        return {
            "db_cluster_snapshot": _rds_cluster_snapshot(
                data.get("DBClusterSnapshot", {})
            )
        }

    def _rds_describe_db_cluster_snapshots(
        self, params: dict, credentials: dict
    ) -> dict:
        client = self._client("rds", credentials)
        kwargs = {}
        _set_if(kwargs, params, "db_cluster_identifier", "DBClusterIdentifier")
        _set_if(kwargs, params, "snapshot_type", "SnapshotType")
        data = self._call(
            client.describe_db_cluster_snapshots, **self._rds_page(params, kwargs)
        )
        return {
            "db_cluster_snapshots": [
                _rds_cluster_snapshot(s) for s in data.get("DBClusterSnapshots", [])
            ],
            "marker": data.get("Marker"),
        }

    def _rds_modify_db_instance(self, params: dict, credentials: dict) -> dict:
        _require(params, "db_instance_identifier")
        kwargs = {"DBInstanceIdentifier": params["db_instance_identifier"]}
        _set_if(kwargs, params, "db_instance_class", "DBInstanceClass")
        _set_if(kwargs, params, "allocated_storage", "AllocatedStorage", int)
        if params.get("backup_retention_period") is not None:
            kwargs["BackupRetentionPeriod"] = int(params["backup_retention_period"])
        for name, key in (
            ("multi_az", "MultiAZ"),
            ("deletion_protection", "DeletionProtection"),
            ("apply_immediately", "ApplyImmediately"),
        ):
            if params.get(name) is not None:
                kwargs[key] = bool(params[name])
        if len(kwargs) == 1 or set(kwargs) == {
            "DBInstanceIdentifier",
            "ApplyImmediately",
        }:
            raise ExecutionError(
                BAD_REQUEST, "at least one setting to change is required"
            )
        client = self._client("rds", credentials)
        data = self._call(client.modify_db_instance, **kwargs)
        return {
            "status": "accepted",
            "db_instance": _rds_instance_summary(data.get("DBInstance", {})),
        }

    def _rds_delete_db_instance(self, params: dict, credentials: dict) -> dict:
        _require(params, "db_instance_identifier")
        kwargs = {"DBInstanceIdentifier": params["db_instance_identifier"]}
        if params.get("skip_final_snapshot"):
            kwargs["SkipFinalSnapshot"] = True
        elif params.get("final_db_snapshot_identifier"):
            kwargs["SkipFinalSnapshot"] = False
            kwargs["FinalDBSnapshotIdentifier"] = params["final_db_snapshot_identifier"]
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "final_db_snapshot_identifier is required unless skip_final_snapshot",
            )
        if params.get("delete_automated_backups") is not None:
            kwargs["DeleteAutomatedBackups"] = bool(params["delete_automated_backups"])
        client = self._client("rds", credentials)
        data = self._call(client.delete_db_instance, **kwargs)
        return {
            "status": "accepted",
            "db_instance": _rds_instance_summary(data.get("DBInstance", {})),
        }

    def _rds_describe_events(self, params: dict, credentials: dict) -> dict:
        client = self._client("rds", credentials)
        kwargs = {}
        _set_if(kwargs, params, "source_identifier", "SourceIdentifier")
        _set_if(kwargs, params, "source_type", "SourceType")
        _set_if(kwargs, params, "duration", "Duration", int)
        data = self._call(client.describe_events, **self._rds_page(params, kwargs))
        return {
            "events": [
                {
                    "source_identifier": e.get("SourceIdentifier"),
                    "source_type": e.get("SourceType"),
                    "message": e.get("Message"),
                    "event_categories": e.get("EventCategories", []),
                    "date": _isoformat(e.get("Date")),
                }
                for e in data.get("Events", [])
            ],
            "marker": data.get("Marker"),
        }

    def _rds_describe_db_subnet_groups(self, params: dict, credentials: dict) -> dict:
        client = self._client("rds", credentials)
        kwargs = {}
        _set_if(kwargs, params, "db_subnet_group_name", "DBSubnetGroupName")
        data = self._call(
            client.describe_db_subnet_groups, **self._rds_page(params, kwargs)
        )
        return {
            "db_subnet_groups": [
                {
                    "name": g.get("DBSubnetGroupName"),
                    "description": g.get("DBSubnetGroupDescription"),
                    "vpc_id": g.get("VpcId"),
                    "status": g.get("SubnetGroupStatus"),
                    "subnet_ids": [
                        s.get("SubnetIdentifier") for s in g.get("Subnets", [])
                    ],
                }
                for g in data.get("DBSubnetGroups", [])
            ],
            "marker": data.get("Marker"),
        }

    def _rds_restore_db_instance_from_db_snapshot(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "db_instance_identifier", "db_snapshot_identifier")
        client = self._client("rds", credentials)
        kwargs = {
            "DBInstanceIdentifier": params["db_instance_identifier"],
            "DBSnapshotIdentifier": params["db_snapshot_identifier"],
        }
        _set_if(kwargs, params, "db_instance_class", "DBInstanceClass")
        _set_if(kwargs, params, "db_subnet_group_name", "DBSubnetGroupName")
        for name, key in (
            ("multi_az", "MultiAZ"),
            ("publicly_accessible", "PubliclyAccessible"),
        ):
            if params.get(name) is not None:
                kwargs[key] = bool(params[name])
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.restore_db_instance_from_db_snapshot, **kwargs)
        return {
            "status": "accepted",
            "db_instance": _rds_instance_summary(data.get("DBInstance", {})),
        }

    # --- Route53 (zones, changes, health checks) -----------------------------

    def _r53_get_hosted_zone(self, params: dict, credentials: dict) -> dict:
        _require(params, "hosted_zone_id")
        client = self._client("route53", credentials)
        data = self._call(client.get_hosted_zone, Id=params["hosted_zone_id"])
        z = data.get("HostedZone", {})
        return {
            "hosted_zone": {
                "id": z.get("Id"),
                "name": z.get("Name"),
                "config": z.get("Config"),
                "resource_record_set_count": z.get("ResourceRecordSetCount"),
            },
            "name_servers": (data.get("DelegationSet") or {}).get("NameServers", []),
            "vpcs": data.get("VPCs", []),
        }

    def _r53_create_hosted_zone(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "caller_reference")
        client = self._client("route53", credentials)
        kwargs = {
            "Name": params["name"],
            "CallerReference": params["caller_reference"],
        }
        config = {}
        if params.get("comment"):
            config["Comment"] = params["comment"]
        if params.get("vpc_id"):
            _require(params, "vpc_region")
            kwargs["VPC"] = {
                "VPCId": params["vpc_id"],
                "VPCRegion": params["vpc_region"],
            }
            config["PrivateZone"] = True
        if config:
            kwargs["HostedZoneConfig"] = config
        data = self._call(client.create_hosted_zone, **kwargs)
        z = data.get("HostedZone", {})
        info = data.get("ChangeInfo", {})
        return {
            "hosted_zone": {"id": z.get("Id"), "name": z.get("Name")},
            "name_servers": (data.get("DelegationSet") or {}).get("NameServers", []),
            "change_info": {"id": info.get("Id"), "status": info.get("Status")},
        }

    def _r53_delete_hosted_zone(self, params: dict, credentials: dict) -> dict:
        _require(params, "hosted_zone_id")
        client = self._client("route53", credentials)
        data = self._call(client.delete_hosted_zone, Id=params["hosted_zone_id"])
        info = data.get("ChangeInfo", {})
        return {
            "status": "deleted",
            "change_info": {"id": info.get("Id"), "status": info.get("Status")},
        }

    def _r53_get_change(self, params: dict, credentials: dict) -> dict:
        _require(params, "change_id")
        client = self._client("route53", credentials)
        data = self._call(client.get_change, Id=params["change_id"])
        info = data.get("ChangeInfo", {})
        return {
            "change_info": {
                "id": info.get("Id"),
                "status": info.get("Status"),
                "submitted_at": _isoformat(info.get("SubmittedAt")),
            }
        }

    def _r53_list_health_checks(self, params: dict, credentials: dict) -> dict:
        client = self._client("route53", credentials)
        kwargs = {}
        if params.get("max_items"):
            kwargs["MaxItems"] = str(min(int(params["max_items"]), 1000))
        _set_if(kwargs, params, "marker", "Marker")
        data = self._call(client.list_health_checks, **kwargs)
        return {
            "health_checks": [
                {
                    "id": h.get("Id"),
                    "caller_reference": h.get("CallerReference"),
                    "config": h.get("HealthCheckConfig"),
                    "version": h.get("HealthCheckVersion"),
                }
                for h in data.get("HealthChecks", [])
            ],
            "marker": data.get("NextMarker"),
            "is_truncated": data.get("IsTruncated", False),
        }

    def _r53_get_health_check_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "health_check_id")
        client = self._client("route53", credentials)
        data = self._call(
            client.get_health_check_status, HealthCheckId=params["health_check_id"]
        )
        return {
            "observations": [
                {
                    "region": o.get("Region"),
                    "ip_address": o.get("IPAddress"),
                    "status": (o.get("StatusReport") or {}).get("Status"),
                    "checked_time": _isoformat(
                        (o.get("StatusReport") or {}).get("CheckedTime")
                    ),
                }
                for o in data.get("HealthCheckObservations", [])
            ]
        }

    def _r53_create_health_check(self, params: dict, credentials: dict) -> dict:
        _require(params, "caller_reference", "type")
        if not params.get("fqdn") and not params.get("ip_address"):
            raise ExecutionError(BAD_REQUEST, "fqdn or ip_address is required")
        client = self._client("route53", credentials)
        config = {"Type": params["type"]}
        _set_if(config, params, "fqdn", "FullyQualifiedDomainName")
        _set_if(config, params, "ip_address", "IPAddress")
        _set_if(config, params, "port", "Port", int)
        _set_if(config, params, "resource_path", "ResourcePath")
        _set_if(config, params, "search_string", "SearchString")
        _set_if(config, params, "request_interval", "RequestInterval", int)
        _set_if(config, params, "failure_threshold", "FailureThreshold", int)
        data = self._call(
            client.create_health_check,
            CallerReference=params["caller_reference"],
            HealthCheckConfig=config,
        )
        h = data.get("HealthCheck", {})
        return {
            "health_check": {
                "id": h.get("Id"),
                "caller_reference": h.get("CallerReference"),
                "config": h.get("HealthCheckConfig"),
            }
        }

    def _r53_delete_health_check(self, params: dict, credentials: dict) -> dict:
        _require(params, "health_check_id")
        client = self._client("route53", credentials)
        self._call(client.delete_health_check, HealthCheckId=params["health_check_id"])
        return {"status": "deleted", "health_check_id": params["health_check_id"]}

    # --- DynamoDB (tables, items, queries, backups) --------------------------

    def _ddb_expressions(self, params: dict, kwargs: dict) -> dict:
        _set_if(kwargs, params, "condition_expression", "ConditionExpression")
        _set_if(kwargs, params, "filter_expression", "FilterExpression")
        _set_if(kwargs, params, "projection_expression", "ProjectionExpression")
        _set_if(
            kwargs, params, "expression_attribute_names", "ExpressionAttributeNames"
        )
        _set_if(
            kwargs, params, "expression_attribute_values", "ExpressionAttributeValues"
        )
        _set_if(kwargs, params, "return_values", "ReturnValues")
        return kwargs

    def _ddb_list_tables(self, params: dict, credentials: dict) -> dict:
        client = self._client("dynamodb", credentials)
        kwargs = {}
        _set_if(kwargs, params, "exclusive_start_table_name", "ExclusiveStartTableName")
        _set_bounded(kwargs, params, "limit", "Limit", 100)
        data = self._call(client.list_tables, **kwargs)
        return {
            "tables": [{"table_name": t} for t in data.get("TableNames", [])],
            "last_evaluated_table_name": data.get("LastEvaluatedTableName"),
        }

    def _ddb_describe_table(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name")
        client = self._client("dynamodb", credentials)
        data = self._call(client.describe_table, TableName=params["table_name"])
        return {"table": _ddb_table(data.get("Table", {}))}

    def _ddb_get_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name", "key")
        client = self._client("dynamodb", credentials)
        kwargs = {"TableName": params["table_name"], "Key": params["key"]}
        if params.get("consistent_read"):
            kwargs["ConsistentRead"] = True
        data = self._call(client.get_item, **self._ddb_expressions(params, kwargs))
        return {"item": data.get("Item"), "found": "Item" in data}

    def _ddb_put_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name", "item")
        client = self._client("dynamodb", credentials)
        kwargs = {"TableName": params["table_name"], "Item": params["item"]}
        data = self._call(client.put_item, **self._ddb_expressions(params, kwargs))
        return {"status": "written", "attributes": data.get("Attributes")}

    def _ddb_update_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name", "key", "update_expression")
        client = self._client("dynamodb", credentials)
        kwargs = {
            "TableName": params["table_name"],
            "Key": params["key"],
            "UpdateExpression": params["update_expression"],
        }
        data = self._call(client.update_item, **self._ddb_expressions(params, kwargs))
        return {"status": "updated", "attributes": data.get("Attributes")}

    def _ddb_delete_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name", "key")
        client = self._client("dynamodb", credentials)
        kwargs = {"TableName": params["table_name"], "Key": params["key"]}
        data = self._call(client.delete_item, **self._ddb_expressions(params, kwargs))
        return {"status": "deleted", "attributes": data.get("Attributes")}

    def _ddb_read_page(self, params: dict, kwargs: dict) -> dict:
        _set_if(kwargs, params, "index_name", "IndexName")
        _set_bounded(kwargs, params, "limit", "Limit", 1000)
        _set_if(kwargs, params, "exclusive_start_key", "ExclusiveStartKey")
        return self._ddb_expressions(params, kwargs)

    def _ddb_query(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "table_name",
            "key_condition_expression",
            "expression_attribute_values",
        )
        client = self._client("dynamodb", credentials)
        kwargs = {
            "TableName": params["table_name"],
            "KeyConditionExpression": params["key_condition_expression"],
        }
        if params.get("scan_index_forward") is not None:
            kwargs["ScanIndexForward"] = bool(params["scan_index_forward"])
        if params.get("consistent_read"):
            kwargs["ConsistentRead"] = True
        data = self._call(client.query, **self._ddb_read_page(params, kwargs))
        return _ddb_page(data)

    def _ddb_scan(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name")
        client = self._client("dynamodb", credentials)
        kwargs = {"TableName": params["table_name"]}
        if params.get("total_segments"):
            kwargs["TotalSegments"] = int(params["total_segments"])
            kwargs["Segment"] = int(params.get("segment") or 0)
        data = self._call(client.scan, **self._ddb_read_page(params, kwargs))
        return _ddb_page(data)

    def _ddb_create_table(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name", "attribute_definitions", "key_schema")
        client = self._client("dynamodb", credentials)
        kwargs = {
            "TableName": params["table_name"],
            "AttributeDefinitions": params["attribute_definitions"],
            "KeySchema": params["key_schema"],
        }
        if params.get("read_capacity_units") or params.get("write_capacity_units"):
            _require(params, "read_capacity_units", "write_capacity_units")
            kwargs["BillingMode"] = "PROVISIONED"
            kwargs["ProvisionedThroughput"] = {
                "ReadCapacityUnits": int(params["read_capacity_units"]),
                "WriteCapacityUnits": int(params["write_capacity_units"]),
            }
        else:
            kwargs["BillingMode"] = "PAY_PER_REQUEST"
        _set_if(kwargs, params, "global_secondary_indexes", "GlobalSecondaryIndexes")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_table, **kwargs)
        return {"table": _ddb_table(data.get("TableDescription", {}))}

    def _ddb_delete_table(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name")
        client = self._client("dynamodb", credentials)
        data = self._call(client.delete_table, TableName=params["table_name"])
        return {
            "status": "deleting",
            "table": _ddb_table(data.get("TableDescription", {})),
        }

    def _ddb_describe_time_to_live(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name")
        client = self._client("dynamodb", credentials)
        data = self._call(client.describe_time_to_live, TableName=params["table_name"])
        ttl = data.get("TimeToLiveDescription", {})
        return {
            "table_name": params["table_name"],
            "status": ttl.get("TimeToLiveStatus"),
            "attribute_name": ttl.get("AttributeName"),
        }

    def _ddb_update_time_to_live(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name", "attribute_name")
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "enabled is required")
        client = self._client("dynamodb", credentials)
        data = self._call(
            client.update_time_to_live,
            TableName=params["table_name"],
            TimeToLiveSpecification={
                "Enabled": bool(params["enabled"]),
                "AttributeName": params["attribute_name"],
            },
        )
        spec = data.get("TimeToLiveSpecification", {})
        return {
            "table_name": params["table_name"],
            "enabled": spec.get("Enabled"),
            "attribute_name": spec.get("AttributeName"),
        }

    def _ddb_list_backups(self, params: dict, credentials: dict) -> dict:
        client = self._client("dynamodb", credentials)
        kwargs = {}
        _set_if(kwargs, params, "table_name", "TableName")
        _set_bounded(kwargs, params, "limit", "Limit", 100)
        _set_if(kwargs, params, "exclusive_start_backup_arn", "ExclusiveStartBackupArn")
        data = self._call(client.list_backups, **kwargs)
        return {
            "backups": [
                {
                    "backup_arn": b.get("BackupArn"),
                    "backup_name": b.get("BackupName"),
                    "table_name": b.get("TableName"),
                    "status": b.get("BackupStatus"),
                    "backup_type": b.get("BackupType"),
                    "size_bytes": b.get("BackupSizeBytes"),
                    "created": _isoformat(b.get("BackupCreationDateTime")),
                }
                for b in data.get("BackupSummaries", [])
            ],
            "last_evaluated_backup_arn": data.get("LastEvaluatedBackupArn"),
        }

    def _ddb_create_backup(self, params: dict, credentials: dict) -> dict:
        _require(params, "table_name", "backup_name")
        client = self._client("dynamodb", credentials)
        data = self._call(
            client.create_backup,
            TableName=params["table_name"],
            BackupName=params["backup_name"],
        )
        b = data.get("BackupDetails", {})
        return {
            "backup_arn": b.get("BackupArn"),
            "backup_name": b.get("BackupName"),
            "status": b.get("BackupStatus"),
            "created": _isoformat(b.get("BackupCreationDateTime")),
        }

    # --- SQS (queues and messages) -------------------------------------------

    def _sqs_list_queues(self, params: dict, credentials: dict) -> dict:
        client = self._client("sqs", credentials)
        kwargs = {}
        _set_if(kwargs, params, "queue_name_prefix", "QueueNamePrefix")
        _set_bounded(kwargs, params, "max_results", "MaxResults", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_queues, **kwargs)
        return {
            "queues": [
                {"queue_url": url, "queue_name": url.rstrip("/").rsplit("/", 1)[-1]}
                for url in data.get("QueueUrls", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _sqs_get_queue_url(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_name")
        client = self._client("sqs", credentials)
        data = self._call(client.get_queue_url, QueueName=params["queue_name"])
        return {"queue_url": data.get("QueueUrl")}

    def _sqs_get_queue_attributes(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url")
        client = self._client("sqs", credentials)
        data = self._call(
            client.get_queue_attributes,
            QueueUrl=params["queue_url"],
            AttributeNames=params.get("attribute_names") or ["All"],
        )
        return {
            "queue_url": params["queue_url"],
            "attributes": data.get("Attributes", {}),
        }

    def _sqs_send_message(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url", "message_body")
        client = self._client("sqs", credentials)
        kwargs = {
            "QueueUrl": params["queue_url"],
            "MessageBody": params["message_body"],
        }
        _set_if(kwargs, params, "delay_seconds", "DelaySeconds", int)
        _set_if(kwargs, params, "message_attributes", "MessageAttributes")
        _set_if(kwargs, params, "message_group_id", "MessageGroupId")
        _set_if(kwargs, params, "message_deduplication_id", "MessageDeduplicationId")
        data = self._call(client.send_message, **kwargs)
        return {
            "message_id": data.get("MessageId"),
            "md5_of_message_body": data.get("MD5OfMessageBody"),
            "sequence_number": data.get("SequenceNumber"),
        }

    def _sqs_receive_message(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url")
        client = self._client("sqs", credentials)
        kwargs = {"QueueUrl": params["queue_url"]}
        _set_bounded(
            kwargs, params, "max_number_of_messages", "MaxNumberOfMessages", 10
        )
        if params.get("wait_time_seconds") is not None:
            kwargs["WaitTimeSeconds"] = min(int(params["wait_time_seconds"]), 20)
        if params.get("visibility_timeout") is not None:
            kwargs["VisibilityTimeout"] = int(params["visibility_timeout"])
        _set_if(kwargs, params, "message_attribute_names", "MessageAttributeNames")
        data = self._call(client.receive_message, **kwargs)
        return {
            "messages": [
                {
                    "message_id": m.get("MessageId"),
                    "receipt_handle": m.get("ReceiptHandle"),
                    "body": m.get("Body"),
                    "attributes": m.get("Attributes", {}),
                    "message_attributes": m.get("MessageAttributes", {}),
                }
                for m in data.get("Messages", [])
            ]
        }

    def _sqs_delete_message(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url", "receipt_handle")
        client = self._client("sqs", credentials)
        self._call(
            client.delete_message,
            QueueUrl=params["queue_url"],
            ReceiptHandle=params["receipt_handle"],
        )
        return {"status": "deleted"}

    def _sqs_change_message_visibility(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url", "receipt_handle")
        if params.get("visibility_timeout") is None:
            raise ExecutionError(BAD_REQUEST, "visibility_timeout is required")
        client = self._client("sqs", credentials)
        self._call(
            client.change_message_visibility,
            QueueUrl=params["queue_url"],
            ReceiptHandle=params["receipt_handle"],
            VisibilityTimeout=int(params["visibility_timeout"]),
        )
        return {
            "status": "updated",
            "visibility_timeout": int(params["visibility_timeout"]),
        }

    def _sqs_purge_queue(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url")
        client = self._client("sqs", credentials)
        self._call(client.purge_queue, QueueUrl=params["queue_url"])
        return {"status": "purged", "queue_url": params["queue_url"]}

    def _sqs_create_queue(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_name")
        client = self._client("sqs", credentials)
        kwargs = {"QueueName": params["queue_name"]}
        attributes = dict(params.get("attributes") or {})
        if params["queue_name"].endswith(".fifo"):
            attributes.setdefault("FifoQueue", "true")
        if attributes:
            kwargs["Attributes"] = {k: str(v) for k, v in attributes.items()}
        _set_if(kwargs, params, "tags", "tags")
        data = self._call(client.create_queue, **kwargs)
        return {"status": "created", "queue_url": data.get("QueueUrl")}

    def _sqs_delete_queue(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url")
        client = self._client("sqs", credentials)
        self._call(client.delete_queue, QueueUrl=params["queue_url"])
        return {"status": "deleted", "queue_url": params["queue_url"]}

    # --- SNS (topics, subscriptions, publish) --------------------------------

    def _sns_list_topics(self, params: dict, credentials: dict) -> dict:
        client = self._client("sns", credentials)
        kwargs = {}
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_topics, **kwargs)
        return {
            "topics": [
                {
                    "topic_arn": t.get("TopicArn"),
                    "name": (t.get("TopicArn") or "").rsplit(":", 1)[-1],
                }
                for t in data.get("Topics", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _sns_get_topic_attributes(self, params: dict, credentials: dict) -> dict:
        _require(params, "topic_arn")
        client = self._client("sns", credentials)
        data = self._call(client.get_topic_attributes, TopicArn=params["topic_arn"])
        attrs = dict(data.get("Attributes", {}))
        for key in ("Policy", "DeliveryPolicy", "EffectiveDeliveryPolicy"):
            if key in attrs:
                attrs[key] = _json_or_raw(attrs[key])
        return {"topic_arn": params["topic_arn"], "attributes": attrs}

    def _sns_list_subscriptions(self, params: dict, credentials: dict) -> dict:
        client = self._client("sns", credentials)
        kwargs = {}
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_subscriptions, **kwargs)
        return {
            "subscriptions": [
                _sns_subscription(s) for s in data.get("Subscriptions", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _sns_list_subscriptions_by_topic(self, params: dict, credentials: dict) -> dict:
        _require(params, "topic_arn")
        client = self._client("sns", credentials)
        kwargs = {"TopicArn": params["topic_arn"]}
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_subscriptions_by_topic, **kwargs)
        return {
            "subscriptions": [
                _sns_subscription(s) for s in data.get("Subscriptions", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _sns_publish(self, params: dict, credentials: dict) -> dict:
        _require(params, "message")
        if bool(params.get("topic_arn")) == bool(params.get("target_arn")):
            raise ExecutionError(
                BAD_REQUEST, "exactly one of topic_arn or target_arn is required"
            )
        client = self._client("sns", credentials)
        kwargs = {"Message": params["message"]}
        _set_if(kwargs, params, "topic_arn", "TopicArn")
        _set_if(kwargs, params, "target_arn", "TargetArn")
        _set_if(kwargs, params, "subject", "Subject")
        _set_if(kwargs, params, "message_attributes", "MessageAttributes")
        _set_if(kwargs, params, "message_group_id", "MessageGroupId")
        _set_if(kwargs, params, "message_deduplication_id", "MessageDeduplicationId")
        data = self._call(client.publish, **kwargs)
        return {
            "message_id": data.get("MessageId"),
            "sequence_number": data.get("SequenceNumber"),
        }

    def _sns_create_topic(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("sns", credentials)
        kwargs = {"Name": params["name"]}
        attributes = dict(params.get("attributes") or {})
        if params["name"].endswith(".fifo"):
            attributes.setdefault("FifoTopic", "true")
        if attributes:
            kwargs["Attributes"] = {k: str(v) for k, v in attributes.items()}
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_topic, **kwargs)
        return {"status": "created", "topic_arn": data.get("TopicArn")}

    def _sns_delete_topic(self, params: dict, credentials: dict) -> dict:
        _require(params, "topic_arn")
        client = self._client("sns", credentials)
        self._call(client.delete_topic, TopicArn=params["topic_arn"])
        return {"status": "deleted", "topic_arn": params["topic_arn"]}

    def _sns_subscribe(self, params: dict, credentials: dict) -> dict:
        _require(params, "topic_arn", "protocol", "endpoint")
        client = self._client("sns", credentials)
        kwargs = {
            "TopicArn": params["topic_arn"],
            "Protocol": params["protocol"],
            "Endpoint": params["endpoint"],
            "ReturnSubscriptionArn": True,
        }
        if params.get("attributes"):
            kwargs["Attributes"] = {k: str(v) for k, v in params["attributes"].items()}
        data = self._call(client.subscribe, **kwargs)
        return {"subscription_arn": data.get("SubscriptionArn")}

    def _sns_unsubscribe(self, params: dict, credentials: dict) -> dict:
        _require(params, "subscription_arn")
        client = self._client("sns", credentials)
        self._call(client.unsubscribe, SubscriptionArn=params["subscription_arn"])
        return {
            "status": "unsubscribed",
            "subscription_arn": params["subscription_arn"],
        }

    # --- ECS (clusters, services, tasks) -------------------------------------

    def _ecs_page(self, params: dict, kwargs: dict) -> dict:
        _set_bounded(kwargs, params, "max_results", "maxResults", 100)
        _set_if(kwargs, params, "next_token", "nextToken")
        return kwargs

    def _ecs_list_clusters(self, params: dict, credentials: dict) -> dict:
        client = self._client("ecs", credentials)
        data = self._call(client.list_clusters, **self._ecs_page(params, {}))
        return {
            "clusters": [
                {"cluster_arn": arn, "cluster_name": arn.rsplit("/", 1)[-1]}
                for arn in data.get("clusterArns", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _ecs_describe_clusters(self, params: dict, credentials: dict) -> dict:
        _require(params, "clusters")
        client = self._client("ecs", credentials)
        data = self._call(client.describe_clusters, clusters=params["clusters"])
        return {
            "clusters": [
                {
                    "cluster_arn": c.get("clusterArn"),
                    "cluster_name": c.get("clusterName"),
                    "status": c.get("status"),
                    "running_tasks_count": c.get("runningTasksCount"),
                    "pending_tasks_count": c.get("pendingTasksCount"),
                    "active_services_count": c.get("activeServicesCount"),
                    "registered_container_instances_count": c.get(
                        "registeredContainerInstancesCount"
                    ),
                    "capacity_providers": c.get("capacityProviders", []),
                }
                for c in data.get("clusters", [])
            ],
            "failures": data.get("failures", []),
        }

    def _ecs_list_services(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster")
        client = self._client("ecs", credentials)
        kwargs = {"cluster": params["cluster"]}
        _set_if(kwargs, params, "launch_type", "launchType")
        data = self._call(client.list_services, **self._ecs_page(params, kwargs))
        return {
            "services": [
                {"service_arn": arn, "service_name": arn.rsplit("/", 1)[-1]}
                for arn in data.get("serviceArns", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _ecs_describe_services(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster", "services")
        client = self._client("ecs", credentials)
        data = self._call(
            client.describe_services,
            cluster=params["cluster"],
            services=params["services"],
        )
        return {
            "services": [_ecs_service(s) for s in data.get("services", [])],
            "failures": data.get("failures", []),
        }

    def _ecs_update_service(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster", "service")
        kwargs = {"cluster": params["cluster"], "service": params["service"]}
        if params.get("desired_count") is not None:
            kwargs["desiredCount"] = int(params["desired_count"])
        _set_if(kwargs, params, "task_definition", "taskDefinition")
        if params.get("force_new_deployment"):
            kwargs["forceNewDeployment"] = True
        if len(kwargs) == 2:
            raise ExecutionError(
                BAD_REQUEST, "at least one setting to change is required"
            )
        client = self._client("ecs", credentials)
        data = self._call(client.update_service, **kwargs)
        return {"service": _ecs_service(data.get("service", {}))}

    def _ecs_list_tasks(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster")
        client = self._client("ecs", credentials)
        kwargs = {"cluster": params["cluster"]}
        _set_if(kwargs, params, "service_name", "serviceName")
        _set_if(kwargs, params, "family", "family")
        _set_if(kwargs, params, "desired_status", "desiredStatus")
        data = self._call(client.list_tasks, **self._ecs_page(params, kwargs))
        return {
            "tasks": [
                {"task_arn": arn, "task_id": arn.rsplit("/", 1)[-1]}
                for arn in data.get("taskArns", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _ecs_describe_tasks(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster", "tasks")
        client = self._client("ecs", credentials)
        data = self._call(
            client.describe_tasks, cluster=params["cluster"], tasks=params["tasks"]
        )
        return {
            "tasks": [_ecs_task(t) for t in data.get("tasks", [])],
            "failures": data.get("failures", []),
        }

    def _ecs_run_task(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster", "task_definition", "client_token")
        client = self._client("ecs", credentials)
        kwargs = {
            "cluster": params["cluster"],
            "taskDefinition": params["task_definition"],
            "count": int(params.get("count") or 1),
            "clientToken": params["client_token"],
        }
        _set_if(kwargs, params, "launch_type", "launchType")
        _set_if(kwargs, params, "started_by", "startedBy")
        if params.get("subnets"):
            vpc = {"subnets": params["subnets"]}
            _set_if(vpc, params, "security_groups", "securityGroups")
            if params.get("assign_public_ip") is not None:
                vpc["assignPublicIp"] = (
                    "ENABLED" if params["assign_public_ip"] else "DISABLED"
                )
            kwargs["networkConfiguration"] = {"awsvpcConfiguration": vpc}
        data = self._call(client.run_task, **kwargs)
        return {
            "tasks": [_ecs_task(t) for t in data.get("tasks", [])],
            "failures": data.get("failures", []),
        }

    def _ecs_stop_task(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster", "task")
        client = self._client("ecs", credentials)
        kwargs = {"cluster": params["cluster"], "task": params["task"]}
        _set_if(kwargs, params, "reason", "reason")
        data = self._call(client.stop_task, **kwargs)
        return {"task": _ecs_task(data.get("task", {}))}

    def _ecs_list_task_definitions(self, params: dict, credentials: dict) -> dict:
        client = self._client("ecs", credentials)
        kwargs = {}
        _set_if(kwargs, params, "family_prefix", "familyPrefix")
        _set_if(kwargs, params, "status", "status")
        _set_if(kwargs, params, "sort", "sort")
        data = self._call(
            client.list_task_definitions, **self._ecs_page(params, kwargs)
        )
        return {
            "task_definitions": [
                {
                    "task_definition_arn": arn,
                    "task_definition": arn.rsplit("/", 1)[-1],
                }
                for arn in data.get("taskDefinitionArns", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _ecs_describe_task_definition(self, params: dict, credentials: dict) -> dict:
        _require(params, "task_definition")
        client = self._client("ecs", credentials)
        data = self._call(
            client.describe_task_definition, taskDefinition=params["task_definition"]
        )
        return {"task_definition": _ecs_task_definition(data.get("taskDefinition", {}))}

    def _ecs_list_container_instances(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster")
        client = self._client("ecs", credentials)
        kwargs = {"cluster": params["cluster"]}
        _set_if(kwargs, params, "status", "status")
        data = self._call(
            client.list_container_instances, **self._ecs_page(params, kwargs)
        )
        return {
            "container_instance_arns": data.get("containerInstanceArns", []),
            "next_token": data.get("nextToken"),
        }

    # --- CloudFormation (stacks, templates, drift) ---------------------------

    def _cfn_template_kwargs(self, params: dict, kwargs: dict) -> dict:
        if params.get("template_body"):
            kwargs["TemplateBody"] = _json_text(params["template_body"])
        elif params.get("template_url"):
            kwargs["TemplateURL"] = params["template_url"]
        return kwargs

    def _cfn_change_kwargs(self, params: dict, kwargs: dict) -> dict:
        if params.get("parameters"):
            kwargs["Parameters"] = [
                {"ParameterKey": k, "ParameterValue": str(v)}
                for k, v in params["parameters"].items()
            ]
        _set_if(kwargs, params, "capabilities", "Capabilities")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        return kwargs

    def _cfn_list_stacks(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudformation", credentials)
        kwargs = {}
        _set_if(kwargs, params, "stack_status_filter", "StackStatusFilter")
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_stacks, **kwargs)
        return {
            "stacks": [
                {
                    "stack_name": s.get("StackName"),
                    "stack_id": s.get("StackId"),
                    "status": s.get("StackStatus"),
                    "status_reason": s.get("StackStatusReason"),
                    "creation_time": _isoformat(s.get("CreationTime")),
                    "last_updated_time": _isoformat(s.get("LastUpdatedTime")),
                    "drift_status": (s.get("DriftInformation") or {}).get(
                        "StackDriftStatus"
                    ),
                }
                for s in data.get("StackSummaries", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cfn_describe_stacks(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudformation", credentials)
        kwargs = {}
        _set_if(kwargs, params, "stack_name", "StackName")
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.describe_stacks, **kwargs)
        return {
            "stacks": [
                {
                    "stack_name": s.get("StackName"),
                    "stack_id": s.get("StackId"),
                    "status": s.get("StackStatus"),
                    "status_reason": s.get("StackStatusReason"),
                    "description": s.get("Description"),
                    "parameters": {
                        p.get("ParameterKey"): p.get("ParameterValue")
                        for p in s.get("Parameters", [])
                    },
                    "outputs": [
                        {
                            "key": o.get("OutputKey"),
                            "value": o.get("OutputValue"),
                            "description": o.get("Description"),
                            "export_name": o.get("ExportName"),
                        }
                        for o in s.get("Outputs", [])
                    ],
                    "capabilities": s.get("Capabilities", []),
                    "termination_protection": s.get("EnableTerminationProtection"),
                    "creation_time": _isoformat(s.get("CreationTime")),
                    "last_updated_time": _isoformat(s.get("LastUpdatedTime")),
                    "tags": _tag_dict(s.get("Tags")),
                }
                for s in data.get("Stacks", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cfn_describe_stack_events(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name")
        client = self._client("cloudformation", credentials)
        kwargs = {"StackName": params["stack_name"]}
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.describe_stack_events, **kwargs)
        return {
            "events": [
                {
                    "timestamp": _isoformat(e.get("Timestamp")),
                    "logical_resource_id": e.get("LogicalResourceId"),
                    "resource_type": e.get("ResourceType"),
                    "status": e.get("ResourceStatus"),
                    "status_reason": e.get("ResourceStatusReason"),
                }
                for e in data.get("StackEvents", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cfn_list_stack_resources(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name")
        client = self._client("cloudformation", credentials)
        kwargs = {"StackName": params["stack_name"]}
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_stack_resources, **kwargs)
        return {
            "resources": [
                {
                    "logical_resource_id": r.get("LogicalResourceId"),
                    "physical_resource_id": r.get("PhysicalResourceId"),
                    "resource_type": r.get("ResourceType"),
                    "status": r.get("ResourceStatus"),
                    "drift_status": (r.get("DriftInformation") or {}).get(
                        "StackResourceDriftStatus"
                    ),
                    "last_updated": _isoformat(r.get("LastUpdatedTimestamp")),
                }
                for r in data.get("StackResourceSummaries", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cfn_get_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name")
        client = self._client("cloudformation", credentials)
        kwargs = {"StackName": params["stack_name"]}
        _set_if(kwargs, params, "template_stage", "TemplateStage")
        data = self._call(client.get_template, **kwargs)
        return {
            "template_body": _json_or_raw(data.get("TemplateBody")),
            "stages_available": data.get("StagesAvailable", []),
        }

    def _cfn_validate_template(self, params: dict, credentials: dict) -> dict:
        kwargs = self._cfn_template_kwargs(params, {})
        if not kwargs:
            raise ExecutionError(
                BAD_REQUEST, "template_body or template_url is required"
            )
        client = self._client("cloudformation", credentials)
        data = self._call(client.validate_template, **kwargs)
        return {
            "description": data.get("Description"),
            "parameters": [
                {
                    "key": p.get("ParameterKey"),
                    "default": p.get("DefaultValue"),
                    "no_echo": p.get("NoEcho"),
                    "description": p.get("Description"),
                }
                for p in data.get("Parameters", [])
            ],
            "capabilities": data.get("Capabilities", []),
            "capabilities_reason": data.get("CapabilitiesReason"),
        }

    def _cfn_create_stack(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name", "client_request_token")
        kwargs = self._cfn_template_kwargs(
            params,
            {
                "StackName": params["stack_name"],
                "ClientRequestToken": params["client_request_token"],
            },
        )
        if "TemplateBody" not in kwargs and "TemplateURL" not in kwargs:
            raise ExecutionError(
                BAD_REQUEST, "template_body or template_url is required"
            )
        _set_if(kwargs, params, "on_failure", "OnFailure")
        client = self._client("cloudformation", credentials)
        data = self._call(
            client.create_stack, **self._cfn_change_kwargs(params, kwargs)
        )
        return {"status": "accepted", "stack_id": data.get("StackId")}

    def _cfn_update_stack(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name", "client_request_token")
        kwargs = {
            "StackName": params["stack_name"],
            "ClientRequestToken": params["client_request_token"],
        }
        if params.get("use_previous_template"):
            kwargs["UsePreviousTemplate"] = True
        else:
            self._cfn_template_kwargs(params, kwargs)
            if "TemplateBody" not in kwargs and "TemplateURL" not in kwargs:
                raise ExecutionError(
                    BAD_REQUEST,
                    "template_body, template_url, or use_previous_template is required",
                )
        client = self._client("cloudformation", credentials)
        data = self._call(
            client.update_stack, **self._cfn_change_kwargs(params, kwargs)
        )
        return {"status": "accepted", "stack_id": data.get("StackId")}

    def _cfn_delete_stack(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name", "client_request_token")
        client = self._client("cloudformation", credentials)
        kwargs = {
            "StackName": params["stack_name"],
            "ClientRequestToken": params["client_request_token"],
        }
        _set_if(kwargs, params, "retain_resources", "RetainResources")
        self._call(client.delete_stack, **kwargs)
        return {"status": "accepted", "stack_name": params["stack_name"]}

    def _cfn_detect_stack_drift(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name")
        client = self._client("cloudformation", credentials)
        data = self._call(client.detect_stack_drift, StackName=params["stack_name"])
        return {"stack_drift_detection_id": data.get("StackDriftDetectionId")}

    def _cfn_describe_stack_drift_detection_status(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "stack_drift_detection_id")
        client = self._client("cloudformation", credentials)
        data = self._call(
            client.describe_stack_drift_detection_status,
            StackDriftDetectionId=params["stack_drift_detection_id"],
        )
        return {
            "stack_id": data.get("StackId"),
            "detection_status": data.get("DetectionStatus"),
            "detection_status_reason": data.get("DetectionStatusReason"),
            "stack_drift_status": data.get("StackDriftStatus"),
            "drifted_resource_count": data.get("DriftedStackResourceCount"),
            "timestamp": _isoformat(data.get("Timestamp")),
        }

    # --- Secrets Manager (metadata and writes; values are never read) -------

    def _sm_list_secrets(self, params: dict, credentials: dict) -> dict:
        client = self._client("secretsmanager", credentials)
        kwargs = {}
        if params.get("name_prefix"):
            kwargs["Filters"] = [{"Key": "name", "Values": [params["name_prefix"]]}]
        if params.get("include_planned_deletion"):
            kwargs["IncludePlannedDeletion"] = True
        _set_bounded(kwargs, params, "max_results", "MaxResults", 100)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_secrets, **kwargs)
        return {
            "secrets": [_sm_secret(s) for s in data.get("SecretList", [])],
            "next_token": data.get("NextToken"),
        }

    def _sm_describe_secret(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        data = self._call(client.describe_secret, SecretId=params["secret_id"])
        secret = _sm_secret(data)
        secret["versions"] = data.get("VersionIdsToStages", {})
        secret["rotation_rules"] = data.get("RotationRules")
        secret["next_rotation_date"] = _isoformat(data.get("NextRotationDate"))
        return {"secret": secret}

    def _sm_list_secret_version_ids(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        kwargs = {"SecretId": params["secret_id"]}
        if params.get("include_deprecated"):
            kwargs["IncludeDeprecated"] = True
        _set_bounded(kwargs, params, "max_results", "MaxResults", 100)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_secret_version_ids, **kwargs)
        return {
            "versions": [
                {
                    "version_id": v.get("VersionId"),
                    "version_stages": v.get("VersionStages", []),
                    "created_date": _isoformat(v.get("CreatedDate")),
                    "last_accessed_date": _isoformat(v.get("LastAccessedDate")),
                }
                for v in data.get("Versions", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _sm_create_secret(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "client_request_token")
        client = self._client("secretsmanager", credentials)
        kwargs = {
            "Name": params["name"],
            "ClientRequestToken": params["client_request_token"],
        }
        _set_if(kwargs, params, "secret_string", "SecretString")
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "kms_key_id", "KmsKeyId")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        return _sm_ref(self._call(client.create_secret, **kwargs))

    def _sm_put_secret_value(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id", "secret_string", "client_request_token")
        client = self._client("secretsmanager", credentials)
        kwargs = {
            "SecretId": params["secret_id"],
            "SecretString": params["secret_string"],
            "ClientRequestToken": params["client_request_token"],
        }
        _set_if(kwargs, params, "version_stages", "VersionStages")
        data = self._call(client.put_secret_value, **kwargs)
        out = _sm_ref(data)
        out["version_stages"] = data.get("VersionStages", [])
        return out

    def _sm_update_secret(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        kwargs = {"SecretId": params["secret_id"]}
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "kms_key_id", "KmsKeyId")
        if len(kwargs) == 1:
            raise ExecutionError(BAD_REQUEST, "description or kms_key_id is required")
        return _sm_ref(self._call(client.update_secret, **kwargs))

    def _sm_delete_secret(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        kwargs = {"SecretId": params["secret_id"]}
        if params.get("force_delete_without_recovery"):
            if params.get("recovery_window_in_days"):
                raise ExecutionError(
                    BAD_REQUEST,
                    "use recovery_window_in_days or force_delete_without_recovery, not both",
                )
            kwargs["ForceDeleteWithoutRecovery"] = True
        _set_if(kwargs, params, "recovery_window_in_days", "RecoveryWindowInDays", int)
        data = self._call(client.delete_secret, **kwargs)
        out = _sm_ref(data)
        out["deletion_date"] = _isoformat(data.get("DeletionDate"))
        return out

    def _sm_restore_secret(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        return _sm_ref(self._call(client.restore_secret, SecretId=params["secret_id"]))

    def _sm_rotate_secret(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        kwargs = {"SecretId": params["secret_id"]}
        _set_if(kwargs, params, "rotation_lambda_arn", "RotationLambdaARN")
        rules = {}
        _set_if(
            rules, params, "automatically_after_days", "AutomaticallyAfterDays", int
        )
        _set_if(rules, params, "schedule_expression", "ScheduleExpression")
        if rules:
            kwargs["RotationRules"] = rules
        if params.get("rotate_immediately") is not None:
            kwargs["RotateImmediately"] = bool(params["rotate_immediately"])
        _set_if(kwargs, params, "client_request_token", "ClientRequestToken")
        return _sm_ref(self._call(client.rotate_secret, **kwargs))

    def _sm_cancel_rotate_secret(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        return _sm_ref(
            self._call(client.cancel_rotate_secret, SecretId=params["secret_id"])
        )

    def _sm_get_resource_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        data = self._call(client.get_resource_policy, SecretId=params["secret_id"])
        out = _sm_ref(data)
        out["policy"] = _json_or_raw(data.get("ResourcePolicy"))
        return out

    def _sm_put_resource_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id", "policy")
        client = self._client("secretsmanager", credentials)
        kwargs = {
            "SecretId": params["secret_id"],
            "ResourcePolicy": _json_text(params["policy"]),
        }
        if params.get("block_public_policy") is not None:
            kwargs["BlockPublicPolicy"] = bool(params["block_public_policy"])
        return _sm_ref(self._call(client.put_resource_policy, **kwargs))

    def _sm_delete_resource_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id")
        client = self._client("secretsmanager", credentials)
        return _sm_ref(
            self._call(client.delete_resource_policy, SecretId=params["secret_id"])
        )

    def _sm_tag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id", "tags")
        client = self._client("secretsmanager", credentials)
        self._call(
            client.tag_resource,
            SecretId=params["secret_id"],
            Tags=_tag_list(params["tags"]),
        )
        return {"status": "tagged", "secret_id": params["secret_id"]}

    def _sm_untag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "secret_id", "tag_keys")
        client = self._client("secretsmanager", credentials)
        self._call(
            client.untag_resource,
            SecretId=params["secret_id"],
            TagKeys=params["tag_keys"],
        )
        return {"status": "untagged", "secret_id": params["secret_id"]}

    # --- KMS (keys, aliases, policies; plaintext key material never returned)

    def _kms_page(self, params: dict, kwargs: dict, maximum: int = 1000) -> dict:
        _set_bounded(kwargs, params, "limit", "Limit", maximum)
        _set_if(kwargs, params, "marker", "Marker")
        return kwargs

    def _kms_list_keys(self, params: dict, credentials: dict) -> dict:
        client = self._client("kms", credentials)
        data = self._call(client.list_keys, **self._kms_page(params, {}))
        return {
            "keys": [
                {"key_id": k.get("KeyId"), "key_arn": k.get("KeyArn")}
                for k in data.get("Keys", [])
            ],
            "next_marker": data.get("NextMarker") if data.get("Truncated") else None,
        }

    def _kms_describe_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        data = self._call(client.describe_key, KeyId=params["key_id"])
        return {"key": _kms_key(data.get("KeyMetadata", {}))}

    def _kms_list_aliases(self, params: dict, credentials: dict) -> dict:
        client = self._client("kms", credentials)
        kwargs = {}
        _set_if(kwargs, params, "key_id", "KeyId")
        data = self._call(client.list_aliases, **self._kms_page(params, kwargs, 100))
        return {
            "aliases": [
                {
                    "alias_name": a.get("AliasName"),
                    "alias_arn": a.get("AliasArn"),
                    "target_key_id": a.get("TargetKeyId"),
                }
                for a in data.get("Aliases", [])
            ],
            "next_marker": data.get("NextMarker") if data.get("Truncated") else None,
        }

    def _kms_create_key(self, params: dict, credentials: dict) -> dict:
        client = self._client("kms", credentials)
        kwargs = {}
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "key_usage", "KeyUsage")
        _set_if(kwargs, params, "key_spec", "KeySpec")
        if params.get("multi_region"):
            kwargs["MultiRegion"] = True
        if params.get("policy"):
            kwargs["Policy"] = _json_text(params["policy"])
        if params.get("tags"):
            kwargs["Tags"] = [
                {"TagKey": str(k), "TagValue": str(v)}
                for k, v in params["tags"].items()
            ]
        data = self._call(client.create_key, **kwargs)
        return {"key": _kms_key(data.get("KeyMetadata", {}))}

    def _kms_key_action(
        self, params: dict, credentials: dict, method: str, status: str
    ) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        self._call(getattr(client, method), KeyId=params["key_id"])
        return {"status": status, "key_id": params["key_id"]}

    def _kms_enable_key(self, params: dict, credentials: dict) -> dict:
        return self._kms_key_action(params, credentials, "enable_key", "enabled")

    def _kms_disable_key(self, params: dict, credentials: dict) -> dict:
        return self._kms_key_action(params, credentials, "disable_key", "disabled")

    def _kms_schedule_key_deletion(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        kwargs = {"KeyId": params["key_id"]}
        _set_if(kwargs, params, "pending_window_in_days", "PendingWindowInDays", int)
        data = self._call(client.schedule_key_deletion, **kwargs)
        return {
            "key_id": data.get("KeyId"),
            "key_state": data.get("KeyState"),
            "deletion_date": _isoformat(data.get("DeletionDate")),
            "pending_window_in_days": data.get("PendingWindowInDays"),
        }

    def _kms_cancel_key_deletion(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        data = self._call(client.cancel_key_deletion, KeyId=params["key_id"])
        return {"status": "deletion_cancelled", "key_id": data.get("KeyId")}

    def _kms_create_alias(self, params: dict, credentials: dict) -> dict:
        _require(params, "alias_name", "target_key_id")
        client = self._client("kms", credentials)
        alias = _kms_alias_name(params["alias_name"])
        self._call(
            client.create_alias, AliasName=alias, TargetKeyId=params["target_key_id"]
        )
        return {"status": "created", "alias_name": alias}

    def _kms_update_alias(self, params: dict, credentials: dict) -> dict:
        _require(params, "alias_name", "target_key_id")
        client = self._client("kms", credentials)
        alias = _kms_alias_name(params["alias_name"])
        self._call(
            client.update_alias, AliasName=alias, TargetKeyId=params["target_key_id"]
        )
        return {"status": "updated", "alias_name": alias}

    def _kms_delete_alias(self, params: dict, credentials: dict) -> dict:
        _require(params, "alias_name")
        client = self._client("kms", credentials)
        alias = _kms_alias_name(params["alias_name"])
        self._call(client.delete_alias, AliasName=alias)
        return {"status": "deleted", "alias_name": alias}

    def _kms_get_key_rotation_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        data = self._call(client.get_key_rotation_status, KeyId=params["key_id"])
        return {
            "key_id": params["key_id"],
            "rotation_enabled": data.get("KeyRotationEnabled"),
            "rotation_period_in_days": data.get("RotationPeriodInDays"),
            "next_rotation_date": _isoformat(data.get("NextRotationDate")),
        }

    def _kms_enable_key_rotation(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        kwargs = {"KeyId": params["key_id"]}
        _set_if(kwargs, params, "rotation_period_in_days", "RotationPeriodInDays", int)
        self._call(client.enable_key_rotation, **kwargs)
        return {"status": "rotation_enabled", "key_id": params["key_id"]}

    def _kms_disable_key_rotation(self, params: dict, credentials: dict) -> dict:
        return self._kms_key_action(
            params, credentials, "disable_key_rotation", "rotation_disabled"
        )

    def _kms_get_key_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        data = self._call(
            client.get_key_policy, KeyId=params["key_id"], PolicyName="default"
        )
        return {"key_id": params["key_id"], "policy": _json_or_raw(data.get("Policy"))}

    def _kms_put_key_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id", "policy")
        client = self._client("kms", credentials)
        kwargs = {
            "KeyId": params["key_id"],
            "PolicyName": "default",
            "Policy": _json_text(params["policy"]),
        }
        if params.get("bypass_policy_lockout_safety_check"):
            kwargs["BypassPolicyLockoutSafetyCheck"] = True
        self._call(client.put_key_policy, **kwargs)
        return {"status": "updated", "key_id": params["key_id"]}

    def _kms_list_grants(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        kwargs = self._kms_page(params, {"KeyId": params["key_id"]}, 100)
        data = self._call(client.list_grants, **kwargs)
        return {
            "grants": [
                {
                    "grant_id": g.get("GrantId"),
                    "name": g.get("Name"),
                    "grantee_principal": g.get("GranteePrincipal"),
                    "retiring_principal": g.get("RetiringPrincipal"),
                    "operations": g.get("Operations", []),
                    "constraints": g.get("Constraints"),
                    "creation_date": _isoformat(g.get("CreationDate")),
                }
                for g in data.get("Grants", [])
            ],
            "next_marker": data.get("NextMarker") if data.get("Truncated") else None,
        }

    def _kms_list_resource_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        kwargs = self._kms_page(params, {"KeyId": params["key_id"]}, 50)
        data = self._call(client.list_resource_tags, **kwargs)
        return {
            "tags": {
                t["TagKey"]: t.get("TagValue")
                for t in data.get("Tags", [])
                if "TagKey" in t
            },
            "next_marker": data.get("NextMarker") if data.get("Truncated") else None,
        }

    def _kms_tag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id", "tags")
        client = self._client("kms", credentials)
        self._call(
            client.tag_resource,
            KeyId=params["key_id"],
            Tags=[
                {"TagKey": str(k), "TagValue": str(v)}
                for k, v in params["tags"].items()
            ],
        )
        return {"status": "tagged", "key_id": params["key_id"]}

    def _kms_untag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id", "tag_keys")
        client = self._client("kms", credentials)
        self._call(
            client.untag_resource, KeyId=params["key_id"], TagKeys=params["tag_keys"]
        )
        return {"status": "untagged", "key_id": params["key_id"]}

    def _kms_encrypt(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id", "plaintext")
        plaintext = str(params["plaintext"]).encode("utf-8")
        if len(plaintext) > 4096:
            raise ExecutionError(BAD_REQUEST, "plaintext must be at most 4096 bytes")
        client = self._client("kms", credentials)
        kwargs = {"KeyId": params["key_id"], "Plaintext": plaintext}
        _set_if(kwargs, params, "encryption_context", "EncryptionContext")
        data = self._call(client.encrypt, **kwargs)
        return {
            "key_id": data.get("KeyId"),
            "encryption_algorithm": data.get("EncryptionAlgorithm"),
            "ciphertext_base64": base64.b64encode(
                data.get("CiphertextBlob", b"")
            ).decode(),
        }

    def _kms_get_public_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id")
        client = self._client("kms", credentials)
        data = self._call(client.get_public_key, KeyId=params["key_id"])
        return {
            "key_id": data.get("KeyId"),
            "key_spec": data.get("KeySpec"),
            "key_usage": data.get("KeyUsage"),
            "public_key_base64": base64.b64encode(data.get("PublicKey", b"")).decode(),
            "encryption_algorithms": data.get("EncryptionAlgorithms", []),
            "signing_algorithms": data.get("SigningAlgorithms", []),
        }

    # --- ECR (repositories, images; registry auth tokens are not exposed) ----

    def _ecr_page(self, params: dict, kwargs: dict) -> dict:
        _set_bounded(kwargs, params, "max_results", "maxResults", 1000)
        _set_if(kwargs, params, "next_token", "nextToken")
        return kwargs

    def _ecr_describe_repositories(self, params: dict, credentials: dict) -> dict:
        client = self._client("ecr", credentials)
        kwargs = {}
        _set_if(kwargs, params, "repository_names", "repositoryNames")
        data = self._call(
            client.describe_repositories, **self._ecr_page(params, kwargs)
        )
        return {
            "repositories": [_ecr_repository(r) for r in data.get("repositories", [])],
            "next_token": data.get("nextToken"),
        }

    def _ecr_create_repository(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository_name")
        client = self._client("ecr", credentials)
        kwargs = {"repositoryName": params["repository_name"]}
        _set_if(kwargs, params, "image_tag_mutability", "imageTagMutability")
        if params.get("scan_on_push") is not None:
            kwargs["imageScanningConfiguration"] = {
                "scanOnPush": bool(params["scan_on_push"])
            }
        if params.get("kms_key"):
            kwargs["encryptionConfiguration"] = {
                "encryptionType": "KMS",
                "kmsKey": params["kms_key"],
            }
        if params.get("tags"):
            kwargs["tags"] = _tag_list(params["tags"])
        data = self._call(client.create_repository, **kwargs)
        return {"repository": _ecr_repository(data.get("repository", {}))}

    def _ecr_delete_repository(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository_name")
        client = self._client("ecr", credentials)
        kwargs = {"repositoryName": params["repository_name"]}
        if params.get("force"):
            kwargs["force"] = True
        data = self._call(client.delete_repository, **kwargs)
        return {
            "status": "deleted",
            "repository": _ecr_repository(data.get("repository", {})),
        }

    def _ecr_list_images(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository_name")
        client = self._client("ecr", credentials)
        kwargs = {"repositoryName": params["repository_name"]}
        if params.get("tag_status"):
            kwargs["filter"] = {"tagStatus": params["tag_status"]}
        data = self._call(client.list_images, **self._ecr_page(params, kwargs))
        return {
            "images": [
                {"image_tag": i.get("imageTag"), "image_digest": i.get("imageDigest")}
                for i in data.get("imageIds", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _ecr_describe_images(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository_name")
        client = self._client("ecr", credentials)
        kwargs = {"repositoryName": params["repository_name"]}
        ids = _ecr_image_ids(params)
        if ids:
            kwargs["imageIds"] = ids
        else:
            if params.get("tag_status"):
                kwargs["filter"] = {"tagStatus": params["tag_status"]}
            self._ecr_page(params, kwargs)
        data = self._call(client.describe_images, **kwargs)
        return {
            "images": [
                {
                    "image_digest": d.get("imageDigest"),
                    "image_tags": d.get("imageTags", []),
                    "size_bytes": d.get("imageSizeInBytes"),
                    "pushed_at": _isoformat(d.get("imagePushedAt")),
                    "last_pulled_at": _isoformat(d.get("lastRecordedPullTime")),
                    "media_type": d.get("imageManifestMediaType"),
                    "scan_status": (d.get("imageScanStatus") or {}).get("status"),
                    "finding_counts": (d.get("imageScanFindingsSummary") or {}).get(
                        "findingSeverityCounts"
                    ),
                }
                for d in data.get("imageDetails", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _ecr_batch_delete_image(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository_name")
        ids = _ecr_image_ids(params)
        if not ids:
            raise ExecutionError(BAD_REQUEST, "image_tags or image_digests is required")
        client = self._client("ecr", credentials)
        data = self._call(
            client.batch_delete_image,
            repositoryName=params["repository_name"],
            imageIds=ids,
        )
        return {
            "deleted": [
                {"image_tag": i.get("imageTag"), "image_digest": i.get("imageDigest")}
                for i in data.get("imageIds", [])
            ],
            "failures": data.get("failures", []),
        }

    def _ecr_repo_call(
        self, params: dict, credentials: dict, method: str, **extra
    ) -> dict:
        _require(params, "repository_name")
        client = self._client("ecr", credentials)
        return self._call(
            getattr(client, method), repositoryName=params["repository_name"], **extra
        )

    def _ecr_get_lifecycle_policy(self, params: dict, credentials: dict) -> dict:
        data = self._ecr_repo_call(params, credentials, "get_lifecycle_policy")
        return {
            "repository_name": data.get("repositoryName"),
            "lifecycle_policy": _json_or_raw(data.get("lifecyclePolicyText")),
            "last_evaluated_at": _isoformat(data.get("lastEvaluatedAt")),
        }

    def _ecr_put_lifecycle_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "lifecycle_policy")
        data = self._ecr_repo_call(
            params,
            credentials,
            "put_lifecycle_policy",
            lifecyclePolicyText=_json_text(params["lifecycle_policy"]),
        )
        return {"status": "updated", "repository_name": data.get("repositoryName")}

    def _ecr_delete_lifecycle_policy(self, params: dict, credentials: dict) -> dict:
        data = self._ecr_repo_call(params, credentials, "delete_lifecycle_policy")
        return {"status": "deleted", "repository_name": data.get("repositoryName")}

    def _ecr_get_repository_policy(self, params: dict, credentials: dict) -> dict:
        data = self._ecr_repo_call(params, credentials, "get_repository_policy")
        return {
            "repository_name": data.get("repositoryName"),
            "policy": _json_or_raw(data.get("policyText")),
        }

    def _ecr_set_repository_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "policy")
        data = self._ecr_repo_call(
            params,
            credentials,
            "set_repository_policy",
            policyText=_json_text(params["policy"]),
        )
        return {"status": "updated", "repository_name": data.get("repositoryName")}

    def _ecr_delete_repository_policy(self, params: dict, credentials: dict) -> dict:
        data = self._ecr_repo_call(params, credentials, "delete_repository_policy")
        return {"status": "deleted", "repository_name": data.get("repositoryName")}

    def _ecr_put_image_tag_mutability(self, params: dict, credentials: dict) -> dict:
        _require(params, "image_tag_mutability")
        data = self._ecr_repo_call(
            params,
            credentials,
            "put_image_tag_mutability",
            imageTagMutability=params["image_tag_mutability"],
        )
        return {
            "repository_name": data.get("repositoryName"),
            "image_tag_mutability": data.get("imageTagMutability"),
        }

    def _ecr_put_image_scanning_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        if params.get("scan_on_push") is None:
            raise ExecutionError(BAD_REQUEST, "scan_on_push is required")
        data = self._ecr_repo_call(
            params,
            credentials,
            "put_image_scanning_configuration",
            imageScanningConfiguration={"scanOnPush": bool(params["scan_on_push"])},
        )
        return {
            "repository_name": data.get("repositoryName"),
            "scan_on_push": (data.get("imageScanningConfiguration") or {}).get(
                "scanOnPush"
            ),
        }

    def _ecr_start_image_scan(self, params: dict, credentials: dict) -> dict:
        data = self._ecr_repo_call(
            params, credentials, "start_image_scan", imageId=_ecr_one_image(params)
        )
        return {
            "repository_name": data.get("repositoryName"),
            "image_digest": (data.get("imageId") or {}).get("imageDigest"),
            "status": (data.get("imageScanStatus") or {}).get("status"),
        }

    def _ecr_describe_image_scan_findings(
        self, params: dict, credentials: dict
    ) -> dict:
        extra = self._ecr_page(params, {"imageId": _ecr_one_image(params)})
        data = self._ecr_repo_call(
            params, credentials, "describe_image_scan_findings", **extra
        )
        findings = data.get("imageScanFindings") or {}
        return {
            "status": (data.get("imageScanStatus") or {}).get("status"),
            "scan_completed_at": _isoformat(findings.get("imageScanCompletedAt")),
            "severity_counts": findings.get("findingSeverityCounts", {}),
            "findings": [
                {
                    "name": f.get("name"),
                    "severity": f.get("severity"),
                    "description": f.get("description"),
                    "uri": f.get("uri"),
                }
                for f in findings.get("findings", [])
            ],
            "enhanced_findings": [
                {
                    "title": f.get("title"),
                    "severity": f.get("severity"),
                    "status": f.get("status"),
                    "description": f.get("description"),
                }
                for f in findings.get("enhancedFindings", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _ecr_list_tags_for_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn")
        client = self._client("ecr", credentials)
        data = self._call(
            client.list_tags_for_resource, resourceArn=params["resource_arn"]
        )
        return {"tags": _tag_dict(data.get("tags"))}

    def _ecr_tag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn", "tags")
        client = self._client("ecr", credentials)
        self._call(
            client.tag_resource,
            resourceArn=params["resource_arn"],
            tags=_tag_list(params["tags"]),
        )
        return {"status": "tagged", "resource_arn": params["resource_arn"]}

    def _ecr_untag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn", "tag_keys")
        client = self._client("ecr", credentials)
        self._call(
            client.untag_resource,
            resourceArn=params["resource_arn"],
            tagKeys=params["tag_keys"],
        )
        return {"status": "untagged", "resource_arn": params["resource_arn"]}

    # --- Systems Manager (parameters without decryption, Run Command) -------

    def _ssm_page(self, params: dict, kwargs: dict, maximum: int = 50) -> dict:
        _set_bounded(kwargs, params, "max_results", "MaxResults", maximum)
        _set_if(kwargs, params, "next_token", "NextToken")
        return kwargs

    def _ssm_describe_parameters(self, params: dict, credentials: dict) -> dict:
        client = self._client("ssm", credentials)
        kwargs = {}
        if params.get("name_prefix"):
            kwargs["ParameterFilters"] = [
                {
                    "Key": "Name",
                    "Option": "BeginsWith",
                    "Values": [params["name_prefix"]],
                }
            ]
        data = self._call(client.describe_parameters, **self._ssm_page(params, kwargs))
        return {
            "parameters": [
                {
                    "name": p.get("Name"),
                    "type": p.get("Type"),
                    "description": p.get("Description"),
                    "version": p.get("Version"),
                    "tier": p.get("Tier"),
                    "key_id": p.get("KeyId"),
                    "last_modified_date": _isoformat(p.get("LastModifiedDate")),
                    "last_modified_user": p.get("LastModifiedUser"),
                }
                for p in data.get("Parameters", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ssm_get_parameter(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("ssm", credentials)
        data = self._call(
            client.get_parameter, Name=params["name"], WithDecryption=False
        )
        return {"parameter": _ssm_parameter(data.get("Parameter", {}))}

    def _ssm_get_parameters_by_path(self, params: dict, credentials: dict) -> dict:
        _require(params, "path")
        client = self._client("ssm", credentials)
        kwargs = {"Path": params["path"], "WithDecryption": False}
        if params.get("recursive"):
            kwargs["Recursive"] = True
        data = self._call(
            client.get_parameters_by_path, **self._ssm_page(params, kwargs, 10)
        )
        return {
            "parameters": [_ssm_parameter(p) for p in data.get("Parameters", [])],
            "next_token": data.get("NextToken"),
        }

    def _ssm_get_parameter_history(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("ssm", credentials)
        kwargs = {"Name": params["name"], "WithDecryption": False}
        data = self._call(
            client.get_parameter_history, **self._ssm_page(params, kwargs)
        )
        history = []
        for p in data.get("Parameters", []):
            entry = _ssm_parameter(p)
            entry["labels"] = p.get("Labels", [])
            entry["last_modified_user"] = p.get("LastModifiedUser")
            history.append(entry)
        return {"history": history, "next_token": data.get("NextToken")}

    def _ssm_put_parameter(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "value")
        if params.get("tags") and params.get("overwrite"):
            raise ExecutionError(BAD_REQUEST, "tags cannot be combined with overwrite")
        client = self._client("ssm", credentials)
        kwargs = {"Name": params["name"], "Value": str(params["value"])}
        _set_if(kwargs, params, "type", "Type")
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "key_id", "KeyId")
        _set_if(kwargs, params, "tier", "Tier")
        if params.get("overwrite"):
            kwargs["Overwrite"] = True
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.put_parameter, **kwargs)
        return {
            "name": params["name"],
            "version": data.get("Version"),
            "tier": data.get("Tier"),
        }

    def _ssm_delete_parameter(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("ssm", credentials)
        self._call(client.delete_parameter, Name=params["name"])
        return {"status": "deleted", "name": params["name"]}

    def _ssm_delete_parameters(self, params: dict, credentials: dict) -> dict:
        _require(params, "names")
        if len(params["names"]) > 10:
            raise ExecutionError(BAD_REQUEST, "names accepts at most 10 parameters")
        client = self._client("ssm", credentials)
        data = self._call(client.delete_parameters, Names=params["names"])
        return {
            "deleted": data.get("DeletedParameters", []),
            "invalid": data.get("InvalidParameters", []),
        }

    def _ssm_describe_instance_information(
        self, params: dict, credentials: dict
    ) -> dict:
        client = self._client("ssm", credentials)
        kwargs = {}
        _set_if(kwargs, params, "filters", "Filters")
        if params.get("max_results"):
            kwargs["MaxResults"] = max(5, min(int(params["max_results"]), 50))
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.describe_instance_information, **kwargs)
        return {
            "instances": [
                {
                    "instance_id": i.get("InstanceId"),
                    "ping_status": i.get("PingStatus"),
                    "last_ping": _isoformat(i.get("LastPingDateTime")),
                    "agent_version": i.get("AgentVersion"),
                    "platform_type": i.get("PlatformType"),
                    "platform_name": i.get("PlatformName"),
                    "platform_version": i.get("PlatformVersion"),
                    "resource_type": i.get("ResourceType"),
                    "computer_name": i.get("ComputerName"),
                    "ip_address": i.get("IPAddress"),
                    "name": i.get("Name"),
                }
                for i in data.get("InstanceInformationList", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ssm_send_command(self, params: dict, credentials: dict) -> dict:
        _require(params, "document_name", "instance_ids")
        client = self._client("ssm", credentials)
        kwargs = {
            "DocumentName": params["document_name"],
            "InstanceIds": params["instance_ids"],
        }
        if params.get("parameters"):
            kwargs["Parameters"] = {
                k: [str(x) for x in (v if isinstance(v, list) else [v])]
                for k, v in params["parameters"].items()
            }
        _set_if(kwargs, params, "comment", "Comment")
        _set_if(kwargs, params, "timeout_seconds", "TimeoutSeconds", int)
        _set_if(kwargs, params, "output_s3_bucket_name", "OutputS3BucketName")
        _set_if(kwargs, params, "output_s3_key_prefix", "OutputS3KeyPrefix")
        data = self._call(client.send_command, **kwargs)
        return {"command": _ssm_command(data.get("Command", {}))}

    def _ssm_list_commands(self, params: dict, credentials: dict) -> dict:
        client = self._client("ssm", credentials)
        kwargs = {}
        _set_if(kwargs, params, "command_id", "CommandId")
        _set_if(kwargs, params, "instance_id", "InstanceId")
        data = self._call(client.list_commands, **self._ssm_page(params, kwargs))
        return {
            "commands": [_ssm_command(c) for c in data.get("Commands", [])],
            "next_token": data.get("NextToken"),
        }

    def _ssm_list_command_invocations(self, params: dict, credentials: dict) -> dict:
        client = self._client("ssm", credentials)
        kwargs = {}
        _set_if(kwargs, params, "command_id", "CommandId")
        _set_if(kwargs, params, "instance_id", "InstanceId")
        if params.get("details"):
            kwargs["Details"] = True
        data = self._call(
            client.list_command_invocations, **self._ssm_page(params, kwargs)
        )
        return {
            "invocations": [
                {
                    "command_id": i.get("CommandId"),
                    "instance_id": i.get("InstanceId"),
                    "instance_name": i.get("InstanceName"),
                    "document_name": i.get("DocumentName"),
                    "status": i.get("Status"),
                    "status_details": i.get("StatusDetails"),
                    "requested_at": _isoformat(i.get("RequestedDateTime")),
                    "plugins": [
                        {
                            "name": p.get("Name"),
                            "status": p.get("Status"),
                            "response_code": p.get("ResponseCode"),
                            "output": p.get("Output"),
                        }
                        for p in i.get("CommandPlugins", [])
                    ],
                }
                for i in data.get("CommandInvocations", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ssm_get_command_invocation(self, params: dict, credentials: dict) -> dict:
        _require(params, "command_id", "instance_id")
        client = self._client("ssm", credentials)
        kwargs = {
            "CommandId": params["command_id"],
            "InstanceId": params["instance_id"],
        }
        _set_if(kwargs, params, "plugin_name", "PluginName")
        data = self._call(client.get_command_invocation, **kwargs)
        return {
            "command_id": data.get("CommandId"),
            "instance_id": data.get("InstanceId"),
            "document_name": data.get("DocumentName"),
            "status": data.get("Status"),
            "status_details": data.get("StatusDetails"),
            "response_code": data.get("ResponseCode"),
            "execution_start": data.get("ExecutionStartDateTime"),
            "execution_end": data.get("ExecutionEndDateTime"),
            "standard_output": data.get("StandardOutputContent"),
            "standard_error": data.get("StandardErrorContent"),
        }

    def _ssm_cancel_command(self, params: dict, credentials: dict) -> dict:
        _require(params, "command_id")
        client = self._client("ssm", credentials)
        kwargs = {"CommandId": params["command_id"]}
        _set_if(kwargs, params, "instance_ids", "InstanceIds")
        self._call(client.cancel_command, **kwargs)
        return {"status": "cancel_requested", "command_id": params["command_id"]}

    def _ssm_list_documents(self, params: dict, credentials: dict) -> dict:
        client = self._client("ssm", credentials)
        kwargs = {}
        _set_if(kwargs, params, "filters", "Filters")
        data = self._call(client.list_documents, **self._ssm_page(params, kwargs))
        return {
            "documents": [
                {
                    "name": d.get("Name"),
                    "owner": d.get("Owner"),
                    "document_type": d.get("DocumentType"),
                    "document_version": d.get("DocumentVersion"),
                    "document_format": d.get("DocumentFormat"),
                    "platform_types": d.get("PlatformTypes", []),
                    "target_type": d.get("TargetType"),
                    "tags": _tag_dict(d.get("Tags")),
                }
                for d in data.get("DocumentIdentifiers", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ssm_describe_document(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("ssm", credentials)
        kwargs = {"Name": params["name"]}
        _set_if(kwargs, params, "document_version", "DocumentVersion")
        doc = self._call(client.describe_document, **kwargs).get("Document", {})
        return {
            "document": {
                "name": doc.get("Name"),
                "description": doc.get("Description"),
                "owner": doc.get("Owner"),
                "status": doc.get("Status"),
                "document_type": doc.get("DocumentType"),
                "document_version": doc.get("DocumentVersion"),
                "default_version": doc.get("DefaultVersion"),
                "latest_version": doc.get("LatestVersion"),
                "platform_types": doc.get("PlatformTypes", []),
                "parameters": [
                    {
                        "name": p.get("Name"),
                        "type": p.get("Type"),
                        "description": p.get("Description"),
                        "default_value": p.get("DefaultValue"),
                    }
                    for p in doc.get("Parameters", [])
                ],
                "created_date": _isoformat(doc.get("CreatedDate")),
            }
        }

    def _ssm_start_automation_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "document_name", "client_token")
        client = self._client("ssm", credentials)
        kwargs = {
            "DocumentName": params["document_name"],
            "ClientToken": params["client_token"],
        }
        _set_if(kwargs, params, "document_version", "DocumentVersion")
        if params.get("parameters"):
            kwargs["Parameters"] = {
                k: [str(x) for x in (v if isinstance(v, list) else [v])]
                for k, v in params["parameters"].items()
            }
        data = self._call(client.start_automation_execution, **kwargs)
        return {"automation_execution_id": data.get("AutomationExecutionId")}

    def _ssm_describe_automation_executions(
        self, params: dict, credentials: dict
    ) -> dict:
        client = self._client("ssm", credentials)
        kwargs = {}
        _set_if(kwargs, params, "filters", "Filters")
        data = self._call(
            client.describe_automation_executions, **self._ssm_page(params, kwargs)
        )
        return {
            "executions": [
                {
                    "automation_execution_id": e.get("AutomationExecutionId"),
                    "document_name": e.get("DocumentName"),
                    "document_version": e.get("DocumentVersion"),
                    "status": e.get("AutomationExecutionStatus"),
                    "executed_by": e.get("ExecutedBy"),
                    "start_time": _isoformat(e.get("ExecutionStartTime")),
                    "end_time": _isoformat(e.get("ExecutionEndTime")),
                    "failure_message": e.get("FailureMessage"),
                }
                for e in data.get("AutomationExecutionMetadataList", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ssm_get_automation_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "automation_execution_id")
        client = self._client("ssm", credentials)
        data = self._call(
            client.get_automation_execution,
            AutomationExecutionId=params["automation_execution_id"],
        )
        e = data.get("AutomationExecution", {})
        return {
            "execution": {
                "automation_execution_id": e.get("AutomationExecutionId"),
                "document_name": e.get("DocumentName"),
                "status": e.get("AutomationExecutionStatus"),
                "start_time": _isoformat(e.get("ExecutionStartTime")),
                "end_time": _isoformat(e.get("ExecutionEndTime")),
                "failure_message": e.get("FailureMessage"),
                "outputs": e.get("Outputs", {}),
                "steps": [
                    {
                        "step_name": s.get("StepName"),
                        "action": s.get("Action"),
                        "status": s.get("StepStatus"),
                        "failure_message": s.get("FailureMessage"),
                        "start_time": _isoformat(s.get("ExecutionStartTime")),
                        "end_time": _isoformat(s.get("ExecutionEndTime")),
                    }
                    for s in e.get("StepExecutions", [])
                ],
            }
        }

    def _ssm_stop_automation_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "automation_execution_id")
        client = self._client("ssm", credentials)
        kwargs = {"AutomationExecutionId": params["automation_execution_id"]}
        _set_if(kwargs, params, "type", "Type")
        self._call(client.stop_automation_execution, **kwargs)
        return {
            "status": "stop_requested",
            "automation_execution_id": params["automation_execution_id"],
        }

    # --- CloudFront (distributions, invalidations) -------------------------

    def _cf_page(self, params: dict, kwargs: dict) -> dict:
        if params.get("max_items"):
            kwargs["MaxItems"] = str(min(int(params["max_items"]), 1000))
        _set_if(kwargs, params, "marker", "Marker")
        return kwargs

    def _cf_list_distributions(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudfront", credentials)
        data = self._call(client.list_distributions, **self._cf_page(params, {}))
        page = data.get("DistributionList", {})
        return {
            "distributions": [_cf_distribution(d) for d in page.get("Items", [])],
            "next_marker": page.get("NextMarker") if page.get("IsTruncated") else None,
        }

    def _cf_get_distribution(self, params: dict, credentials: dict) -> dict:
        _require(params, "distribution_id")
        client = self._client("cloudfront", credentials)
        data = self._call(client.get_distribution, Id=params["distribution_id"])
        dist = data.get("Distribution", {})
        cfg = dist.get("DistributionConfig", {})
        out = _cf_distribution({**cfg, **dist})
        out.update(
            {
                "etag": data.get("ETag"),
                "in_progress_invalidations": dist.get("InProgressInvalidationBatches"),
                "default_root_object": cfg.get("DefaultRootObject"),
                "default_cache_behavior": cfg.get("DefaultCacheBehavior"),
                "cache_behaviors": (cfg.get("CacheBehaviors") or {}).get("Items", []),
                "logging": cfg.get("Logging"),
                "viewer_certificate": cfg.get("ViewerCertificate"),
                "web_acl_id": cfg.get("WebACLId"),
            }
        )
        return {"distribution": out}

    def _cf_set_distribution_enabled(self, params: dict, credentials: dict) -> dict:
        _require(params, "distribution_id")
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "enabled is required")
        client = self._client("cloudfront", credentials)
        current = self._call(
            client.get_distribution_config, Id=params["distribution_id"]
        )
        cfg = dict(current.get("DistributionConfig", {}))
        cfg["Enabled"] = bool(params["enabled"])
        data = self._call(
            client.update_distribution,
            Id=params["distribution_id"],
            IfMatch=current.get("ETag"),
            DistributionConfig=cfg,
        )
        return {"distribution": _cf_distribution(data.get("Distribution", {}))}

    def _cf_delete_distribution(self, params: dict, credentials: dict) -> dict:
        _require(params, "distribution_id")
        client = self._client("cloudfront", credentials)
        current = self._call(client.get_distribution, Id=params["distribution_id"])
        dist = current.get("Distribution", {})
        if dist.get("DistributionConfig", {}).get("Enabled"):
            raise ExecutionError(
                BAD_REQUEST,
                "disable the distribution and wait for Deployed status first",
            )
        self._call(
            client.delete_distribution,
            Id=params["distribution_id"],
            IfMatch=current.get("ETag"),
        )
        return {"status": "deleted", "distribution_id": params["distribution_id"]}

    def _cf_create_invalidation(self, params: dict, credentials: dict) -> dict:
        _require(params, "distribution_id", "paths", "caller_reference")
        paths = [p if str(p).startswith("/") else "/" + str(p) for p in params["paths"]]
        client = self._client("cloudfront", credentials)
        data = self._call(
            client.create_invalidation,
            DistributionId=params["distribution_id"],
            InvalidationBatch={
                "Paths": {"Quantity": len(paths), "Items": paths},
                "CallerReference": params["caller_reference"],
            },
        )
        return {"invalidation": _cf_invalidation(data.get("Invalidation", {}))}

    def _cf_list_invalidations(self, params: dict, credentials: dict) -> dict:
        _require(params, "distribution_id")
        client = self._client("cloudfront", credentials)
        kwargs = self._cf_page(params, {"DistributionId": params["distribution_id"]})
        data = self._call(client.list_invalidations, **kwargs)
        page = data.get("InvalidationList", {})
        return {
            "invalidations": [
                {
                    "invalidation_id": i.get("Id"),
                    "status": i.get("Status"),
                    "create_time": _isoformat(i.get("CreateTime")),
                }
                for i in page.get("Items", [])
            ],
            "next_marker": page.get("NextMarker") if page.get("IsTruncated") else None,
        }

    def _cf_get_invalidation(self, params: dict, credentials: dict) -> dict:
        _require(params, "distribution_id", "invalidation_id")
        client = self._client("cloudfront", credentials)
        data = self._call(
            client.get_invalidation,
            DistributionId=params["distribution_id"],
            Id=params["invalidation_id"],
        )
        return {"invalidation": _cf_invalidation(data.get("Invalidation", {}))}

    def _cf_list_cache_policies(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudfront", credentials)
        kwargs = {}
        _set_if(kwargs, params, "type", "Type")
        data = self._call(client.list_cache_policies, **self._cf_page(params, kwargs))
        page = data.get("CachePolicyList", {})
        policies = []
        for item in page.get("Items", []):
            policy = item.get("CachePolicy", {})
            cfg = policy.get("CachePolicyConfig", {})
            policies.append(
                {
                    "id": policy.get("Id"),
                    "type": item.get("Type"),
                    "name": cfg.get("Name"),
                    "comment": cfg.get("Comment"),
                    "default_ttl": cfg.get("DefaultTTL"),
                    "min_ttl": cfg.get("MinTTL"),
                    "max_ttl": cfg.get("MaxTTL"),
                }
            )
        return {"cache_policies": policies, "next_marker": page.get("NextMarker")}

    def _cf_list_origin_access_controls(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudfront", credentials)
        data = self._call(
            client.list_origin_access_controls, **self._cf_page(params, {})
        )
        page = data.get("OriginAccessControlList", {})
        return {
            "origin_access_controls": [
                {
                    "id": o.get("Id"),
                    "name": o.get("Name"),
                    "description": o.get("Description"),
                    "signing_protocol": o.get("SigningProtocol"),
                    "signing_behavior": o.get("SigningBehavior"),
                    "origin_type": o.get("OriginAccessControlOriginType"),
                }
                for o in page.get("Items", [])
            ],
            "next_marker": page.get("NextMarker") if page.get("IsTruncated") else None,
        }

    def _cf_list_functions(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudfront", credentials)
        kwargs = {}
        _set_if(kwargs, params, "stage", "Stage")
        data = self._call(client.list_functions, **self._cf_page(params, kwargs))
        page = data.get("FunctionList", {})
        return {
            "functions": [
                {
                    "name": f.get("Name"),
                    "status": f.get("Status"),
                    "stage": (f.get("FunctionMetadata") or {}).get("Stage"),
                    "function_arn": (f.get("FunctionMetadata") or {}).get(
                        "FunctionARN"
                    ),
                    "runtime": (f.get("FunctionConfig") or {}).get("Runtime"),
                    "comment": (f.get("FunctionConfig") or {}).get("Comment"),
                    "last_modified": _isoformat(
                        (f.get("FunctionMetadata") or {}).get("LastModifiedTime")
                    ),
                }
                for f in page.get("Items", [])
            ],
            "next_marker": page.get("NextMarker"),
        }

    def _cf_list_tags_for_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn")
        client = self._client("cloudfront", credentials)
        data = self._call(
            client.list_tags_for_resource, Resource=params["resource_arn"]
        )
        return {"tags": _tag_dict((data.get("Tags") or {}).get("Items"))}

    def _cf_tag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn", "tags")
        client = self._client("cloudfront", credentials)
        self._call(
            client.tag_resource,
            Resource=params["resource_arn"],
            Tags={"Items": _tag_list(params["tags"])},
        )
        return {"status": "tagged", "resource_arn": params["resource_arn"]}

    def _cf_untag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn", "tag_keys")
        client = self._client("cloudfront", credentials)
        self._call(
            client.untag_resource,
            Resource=params["resource_arn"],
            TagKeys={"Items": params["tag_keys"]},
        )
        return {"status": "untagged", "resource_arn": params["resource_arn"]}

    # --- ACM (certificates; ExportCertificate is not exposed) ---------------

    def _acm_list_certificates(self, params: dict, credentials: dict) -> dict:
        client = self._client("acm", credentials)
        kwargs = {}
        _set_if(kwargs, params, "statuses", "CertificateStatuses")
        _set_bounded(kwargs, params, "max_items", "MaxItems", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_certificates, **kwargs)
        return {
            "certificates": [
                {
                    "certificate_arn": c.get("CertificateArn"),
                    "domain_name": c.get("DomainName"),
                    "status": c.get("Status"),
                    "type": c.get("Type"),
                    "in_use": c.get("InUse"),
                    "key_algorithm": c.get("KeyAlgorithm"),
                    "renewal_eligibility": c.get("RenewalEligibility"),
                    "not_after": _isoformat(c.get("NotAfter")),
                    "subject_alternative_names": c.get(
                        "SubjectAlternativeNameSummaries", []
                    ),
                }
                for c in data.get("CertificateSummaryList", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _acm_describe_certificate(self, params: dict, credentials: dict) -> dict:
        _require(params, "certificate_arn")
        client = self._client("acm", credentials)
        data = self._call(
            client.describe_certificate, CertificateArn=params["certificate_arn"]
        )
        c = data.get("Certificate", {})
        return {
            "certificate": {
                "certificate_arn": c.get("CertificateArn"),
                "domain_name": c.get("DomainName"),
                "subject_alternative_names": c.get("SubjectAlternativeNames", []),
                "status": c.get("Status"),
                "type": c.get("Type"),
                "issuer": c.get("Issuer"),
                "key_algorithm": c.get("KeyAlgorithm"),
                "in_use_by": c.get("InUseBy", []),
                "not_before": _isoformat(c.get("NotBefore")),
                "not_after": _isoformat(c.get("NotAfter")),
                "renewal_eligibility": c.get("RenewalEligibility"),
                "renewal_status": (c.get("RenewalSummary") or {}).get("RenewalStatus"),
                "failure_reason": c.get("FailureReason"),
                "domain_validation": [
                    {
                        "domain_name": v.get("DomainName"),
                        "validation_status": v.get("ValidationStatus"),
                        "validation_method": v.get("ValidationMethod"),
                        "resource_record": v.get("ResourceRecord"),
                    }
                    for v in c.get("DomainValidationOptions", [])
                ],
            }
        }

    def _acm_get_certificate(self, params: dict, credentials: dict) -> dict:
        _require(params, "certificate_arn")
        client = self._client("acm", credentials)
        data = self._call(
            client.get_certificate, CertificateArn=params["certificate_arn"]
        )
        return {
            "certificate_arn": params["certificate_arn"],
            "certificate": data.get("Certificate"),
            "certificate_chain": data.get("CertificateChain"),
        }

    def _acm_request_certificate(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain_name", "idempotency_token")
        token = str(params["idempotency_token"])
        if not token.isalnum() or len(token) > 32:
            raise ExecutionError(
                BAD_REQUEST, "idempotency_token must be 1 to 32 letters or digits"
            )
        client = self._client("acm", credentials)
        kwargs = {
            "DomainName": params["domain_name"],
            "IdempotencyToken": token,
            "ValidationMethod": params.get("validation_method") or "DNS",
        }
        _set_if(kwargs, params, "subject_alternative_names", "SubjectAlternativeNames")
        _set_if(kwargs, params, "key_algorithm", "KeyAlgorithm")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.request_certificate, **kwargs)
        return {"certificate_arn": data.get("CertificateArn")}

    def _acm_cert_call(
        self, params: dict, credentials: dict, method: str, status: str, **extra
    ) -> dict:
        _require(params, "certificate_arn")
        client = self._client("acm", credentials)
        self._call(
            getattr(client, method), CertificateArn=params["certificate_arn"], **extra
        )
        return {"status": status, "certificate_arn": params["certificate_arn"]}

    def _acm_delete_certificate(self, params: dict, credentials: dict) -> dict:
        return self._acm_cert_call(params, credentials, "delete_certificate", "deleted")

    def _acm_renew_certificate(self, params: dict, credentials: dict) -> dict:
        return self._acm_cert_call(
            params, credentials, "renew_certificate", "renewal_started"
        )

    def _acm_resend_validation_email(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain", "validation_domain")
        return self._acm_cert_call(
            params,
            credentials,
            "resend_validation_email",
            "sent",
            Domain=params["domain"],
            ValidationDomain=params["validation_domain"],
        )

    def _acm_list_tags_for_certificate(self, params: dict, credentials: dict) -> dict:
        _require(params, "certificate_arn")
        client = self._client("acm", credentials)
        data = self._call(
            client.list_tags_for_certificate, CertificateArn=params["certificate_arn"]
        )
        return {"tags": _tag_dict(data.get("Tags"))}

    def _acm_add_tags_to_certificate(self, params: dict, credentials: dict) -> dict:
        _require(params, "tags")
        return self._acm_cert_call(
            params,
            credentials,
            "add_tags_to_certificate",
            "tagged",
            Tags=_tag_list(params["tags"]),
        )

    def _acm_remove_tags_from_certificate(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "tag_keys")
        return self._acm_cert_call(
            params,
            credentials,
            "remove_tags_from_certificate",
            "untagged",
            Tags=[{"Key": str(k)} for k in params["tag_keys"]],
        )

    # --- Elastic Load Balancing v2 (ALB, NLB, target groups) ---------------

    def _elb_page(self, params: dict, kwargs: dict) -> dict:
        _set_bounded(kwargs, params, "page_size", "PageSize", 400)
        _set_if(kwargs, params, "marker", "Marker")
        return kwargs

    def _elb_describe_load_balancers(self, params: dict, credentials: dict) -> dict:
        client = self._client("elbv2", credentials)
        kwargs = {}
        _set_if(kwargs, params, "names", "Names")
        _set_if(kwargs, params, "load_balancer_arns", "LoadBalancerArns")
        data = self._call(
            client.describe_load_balancers, **self._elb_page(params, kwargs)
        )
        return {
            "load_balancers": [
                {
                    "load_balancer_arn": lb.get("LoadBalancerArn"),
                    "name": lb.get("LoadBalancerName"),
                    "dns_name": lb.get("DNSName"),
                    "type": lb.get("Type"),
                    "scheme": lb.get("Scheme"),
                    "state": (lb.get("State") or {}).get("Code"),
                    "vpc_id": lb.get("VpcId"),
                    "availability_zones": [
                        z.get("ZoneName") for z in lb.get("AvailabilityZones", [])
                    ],
                    "security_groups": lb.get("SecurityGroups", []),
                    "ip_address_type": lb.get("IpAddressType"),
                    "created_time": _isoformat(lb.get("CreatedTime")),
                }
                for lb in data.get("LoadBalancers", [])
            ],
            "next_marker": data.get("NextMarker"),
        }

    def _elb_describe_target_groups(self, params: dict, credentials: dict) -> dict:
        client = self._client("elbv2", credentials)
        kwargs = {}
        _set_if(kwargs, params, "load_balancer_arn", "LoadBalancerArn")
        _set_if(kwargs, params, "names", "Names")
        _set_if(kwargs, params, "target_group_arns", "TargetGroupArns")
        data = self._call(
            client.describe_target_groups, **self._elb_page(params, kwargs)
        )
        return {
            "target_groups": [
                _elb_target_group(t) for t in data.get("TargetGroups", [])
            ],
            "next_marker": data.get("NextMarker"),
        }

    def _elb_describe_target_health(self, params: dict, credentials: dict) -> dict:
        _require(params, "target_group_arn")
        client = self._client("elbv2", credentials)
        data = self._call(
            client.describe_target_health, TargetGroupArn=params["target_group_arn"]
        )
        return {
            "targets": [
                {
                    "id": (d.get("Target") or {}).get("Id"),
                    "port": (d.get("Target") or {}).get("Port"),
                    "state": (d.get("TargetHealth") or {}).get("State"),
                    "reason": (d.get("TargetHealth") or {}).get("Reason"),
                    "description": (d.get("TargetHealth") or {}).get("Description"),
                }
                for d in data.get("TargetHealthDescriptions", [])
            ]
        }

    def _elb_describe_listeners(self, params: dict, credentials: dict) -> dict:
        _require(params, "load_balancer_arn")
        client = self._client("elbv2", credentials)
        kwargs = self._elb_page(
            params, {"LoadBalancerArn": params["load_balancer_arn"]}
        )
        data = self._call(client.describe_listeners, **kwargs)
        return {
            "listeners": [
                {
                    "listener_arn": li.get("ListenerArn"),
                    "port": li.get("Port"),
                    "protocol": li.get("Protocol"),
                    "ssl_policy": li.get("SslPolicy"),
                    "certificates": [
                        c.get("CertificateArn") for c in li.get("Certificates", [])
                    ],
                    "default_actions": li.get("DefaultActions", []),
                }
                for li in data.get("Listeners", [])
            ],
            "next_marker": data.get("NextMarker"),
        }

    def _elb_describe_rules(self, params: dict, credentials: dict) -> dict:
        _require(params, "listener_arn")
        client = self._client("elbv2", credentials)
        kwargs = self._elb_page(params, {"ListenerArn": params["listener_arn"]})
        data = self._call(client.describe_rules, **kwargs)
        return {
            "rules": [
                {
                    "rule_arn": r.get("RuleArn"),
                    "priority": r.get("Priority"),
                    "is_default": r.get("IsDefault"),
                    "conditions": r.get("Conditions", []),
                    "actions": r.get("Actions", []),
                }
                for r in data.get("Rules", [])
            ],
            "next_marker": data.get("NextMarker"),
        }

    def _elb_describe_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arns")
        client = self._client("elbv2", credentials)
        data = self._call(client.describe_tags, ResourceArns=params["resource_arns"])
        return {
            "tags": {
                d.get("ResourceArn"): _tag_dict(d.get("Tags"))
                for d in data.get("TagDescriptions", [])
            }
        }

    def _elb_targets_call(
        self, params: dict, credentials: dict, method: str, status: str
    ) -> dict:
        _require(params, "target_group_arn", "targets")
        targets = []
        for t in params["targets"]:
            if not isinstance(t, dict) or not t.get("id"):
                raise ExecutionError(BAD_REQUEST, "each target needs an id")
            target = {"Id": str(t["id"])}
            _set_if(target, t, "port", "Port", int)
            _set_if(target, t, "availability_zone", "AvailabilityZone")
            targets.append(target)
        client = self._client("elbv2", credentials)
        self._call(
            getattr(client, method),
            TargetGroupArn=params["target_group_arn"],
            Targets=targets,
        )
        return {"status": status, "target_count": len(targets)}

    def _elb_register_targets(self, params: dict, credentials: dict) -> dict:
        return self._elb_targets_call(
            params, credentials, "register_targets", "registered"
        )

    def _elb_deregister_targets(self, params: dict, credentials: dict) -> dict:
        return self._elb_targets_call(
            params, credentials, "deregister_targets", "deregistered"
        )

    def _elb_create_target_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("elbv2", credentials)
        kwargs = {"Name": params["name"]}
        _set_if(kwargs, params, "protocol", "Protocol")
        _set_if(kwargs, params, "port", "Port", int)
        _set_if(kwargs, params, "vpc_id", "VpcId")
        _set_if(kwargs, params, "target_type", "TargetType")
        kwargs.update(_elb_health_kwargs(params))
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_target_group, **kwargs)
        groups = data.get("TargetGroups", [])
        return {"target_group": _elb_target_group(groups[0]) if groups else None}

    def _elb_modify_target_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "target_group_arn")
        health = _elb_health_kwargs(params)
        if not health:
            raise ExecutionError(
                BAD_REQUEST, "at least one health check setting is required"
            )
        client = self._client("elbv2", credentials)
        data = self._call(
            client.modify_target_group,
            TargetGroupArn=params["target_group_arn"],
            **health,
        )
        groups = data.get("TargetGroups", [])
        return {"target_group": _elb_target_group(groups[0]) if groups else None}

    def _elb_delete_target_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "target_group_arn")
        client = self._client("elbv2", credentials)
        self._call(
            client.delete_target_group, TargetGroupArn=params["target_group_arn"]
        )
        return {"status": "deleted", "target_group_arn": params["target_group_arn"]}

    def _elb_modify_listener_default_target(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "listener_arn", "target_group_arn")
        client = self._client("elbv2", credentials)
        data = self._call(
            client.modify_listener,
            ListenerArn=params["listener_arn"],
            DefaultActions=[
                {"Type": "forward", "TargetGroupArn": params["target_group_arn"]}
            ],
        )
        listeners = data.get("Listeners", [])
        return {
            "listener_arn": params["listener_arn"],
            "default_actions": listeners[0].get("DefaultActions", [])
            if listeners
            else [],
        }

    def _elb_delete_load_balancer(self, params: dict, credentials: dict) -> dict:
        _require(params, "load_balancer_arn")
        client = self._client("elbv2", credentials)
        self._call(
            client.delete_load_balancer, LoadBalancerArn=params["load_balancer_arn"]
        )
        return {"status": "deleted", "load_balancer_arn": params["load_balancer_arn"]}

    def _elb_add_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arns", "tags")
        client = self._client("elbv2", credentials)
        self._call(
            client.add_tags,
            ResourceArns=params["resource_arns"],
            Tags=_tag_list(params["tags"]),
        )
        return {"status": "tagged", "resource_arns": params["resource_arns"]}

    def _elb_remove_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arns", "tag_keys")
        client = self._client("elbv2", credentials)
        self._call(
            client.remove_tags,
            ResourceArns=params["resource_arns"],
            TagKeys=params["tag_keys"],
        )
        return {"status": "untagged", "resource_arns": params["resource_arns"]}

    # --- EC2 Auto Scaling (groups, refreshes, schedules) --------------------

    def _asg_page(self, params: dict, kwargs: dict, maximum: int = 100) -> dict:
        _set_bounded(kwargs, params, "max_records", "MaxRecords", maximum)
        _set_if(kwargs, params, "next_token", "NextToken")
        return kwargs

    def _asg_describe_auto_scaling_groups(
        self, params: dict, credentials: dict
    ) -> dict:
        client = self._client("autoscaling", credentials)
        kwargs = {}
        _set_if(kwargs, params, "names", "AutoScalingGroupNames")
        data = self._call(
            client.describe_auto_scaling_groups, **self._asg_page(params, kwargs)
        )
        return {
            "auto_scaling_groups": [
                _asg_group(g) for g in data.get("AutoScalingGroups", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _asg_describe_auto_scaling_instances(
        self, params: dict, credentials: dict
    ) -> dict:
        client = self._client("autoscaling", credentials)
        kwargs = {}
        _set_if(kwargs, params, "instance_ids", "InstanceIds")
        data = self._call(
            client.describe_auto_scaling_instances, **self._asg_page(params, kwargs, 50)
        )
        return {
            "instances": [
                {
                    "instance_id": i.get("InstanceId"),
                    "auto_scaling_group_name": i.get("AutoScalingGroupName"),
                    "availability_zone": i.get("AvailabilityZone"),
                    "lifecycle_state": i.get("LifecycleState"),
                    "health_status": i.get("HealthStatus"),
                    "instance_type": i.get("InstanceType"),
                    "protected_from_scale_in": i.get("ProtectedFromScaleIn"),
                    "launch_template": i.get("LaunchTemplate"),
                }
                for i in data.get("AutoScalingInstances", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _asg_update_auto_scaling_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name")
        client = self._client("autoscaling", credentials)
        kwargs = {"AutoScalingGroupName": params["auto_scaling_group_name"]}
        for name, key in (
            ("min_size", "MinSize"),
            ("max_size", "MaxSize"),
            ("desired_capacity", "DesiredCapacity"),
            ("health_check_grace_period", "HealthCheckGracePeriod"),
            ("default_cooldown", "DefaultCooldown"),
        ):
            if params.get(name) is not None:
                kwargs[key] = int(params[name])
        _set_if(kwargs, params, "health_check_type", "HealthCheckType")
        if params.get("launch_template_id"):
            kwargs["LaunchTemplate"] = {
                "LaunchTemplateId": params["launch_template_id"],
                "Version": params.get("launch_template_version") or "$Latest",
            }
        if len(kwargs) == 1:
            raise ExecutionError(
                BAD_REQUEST, "at least one setting to change is required"
            )
        self._call(client.update_auto_scaling_group, **kwargs)
        return {
            "status": "updated",
            "auto_scaling_group_name": params["auto_scaling_group_name"],
        }

    def _asg_set_desired_capacity(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name")
        if params.get("desired_capacity") is None:
            raise ExecutionError(BAD_REQUEST, "desired_capacity is required")
        client = self._client("autoscaling", credentials)
        kwargs = {
            "AutoScalingGroupName": params["auto_scaling_group_name"],
            "DesiredCapacity": int(params["desired_capacity"]),
        }
        if params.get("honor_cooldown"):
            kwargs["HonorCooldown"] = True
        self._call(client.set_desired_capacity, **kwargs)
        return {
            "status": "accepted",
            "auto_scaling_group_name": params["auto_scaling_group_name"],
            "desired_capacity": kwargs["DesiredCapacity"],
        }

    def _asg_terminate_instance_in_auto_scaling_group(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "instance_id")
        if params.get("should_decrement_desired_capacity") is None:
            raise ExecutionError(
                BAD_REQUEST, "should_decrement_desired_capacity is required"
            )
        client = self._client("autoscaling", credentials)
        data = self._call(
            client.terminate_instance_in_auto_scaling_group,
            InstanceId=params["instance_id"],
            ShouldDecrementDesiredCapacity=bool(
                params["should_decrement_desired_capacity"]
            ),
        )
        return {"activity": _asg_activity(data.get("Activity", {}))}

    def _asg_set_instance_protection(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name", "instance_ids")
        if params.get("protected_from_scale_in") is None:
            raise ExecutionError(BAD_REQUEST, "protected_from_scale_in is required")
        client = self._client("autoscaling", credentials)
        self._call(
            client.set_instance_protection,
            AutoScalingGroupName=params["auto_scaling_group_name"],
            InstanceIds=params["instance_ids"],
            ProtectedFromScaleIn=bool(params["protected_from_scale_in"]),
        )
        return {"status": "updated", "instance_ids": params["instance_ids"]}

    def _asg_enter_standby(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name", "instance_ids")
        if params.get("should_decrement_desired_capacity") is None:
            raise ExecutionError(
                BAD_REQUEST, "should_decrement_desired_capacity is required"
            )
        client = self._client("autoscaling", credentials)
        data = self._call(
            client.enter_standby,
            AutoScalingGroupName=params["auto_scaling_group_name"],
            InstanceIds=params["instance_ids"],
            ShouldDecrementDesiredCapacity=bool(
                params["should_decrement_desired_capacity"]
            ),
        )
        return {"activities": [_asg_activity(a) for a in data.get("Activities", [])]}

    def _asg_exit_standby(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name", "instance_ids")
        client = self._client("autoscaling", credentials)
        data = self._call(
            client.exit_standby,
            AutoScalingGroupName=params["auto_scaling_group_name"],
            InstanceIds=params["instance_ids"],
        )
        return {"activities": [_asg_activity(a) for a in data.get("Activities", [])]}

    def _asg_describe_scaling_activities(self, params: dict, credentials: dict) -> dict:
        client = self._client("autoscaling", credentials)
        kwargs = {}
        _set_if(kwargs, params, "auto_scaling_group_name", "AutoScalingGroupName")
        data = self._call(
            client.describe_scaling_activities, **self._asg_page(params, kwargs)
        )
        return {
            "activities": [_asg_activity(a) for a in data.get("Activities", [])],
            "next_token": data.get("NextToken"),
        }

    def _asg_start_instance_refresh(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name")
        client = self._client("autoscaling", credentials)
        kwargs = {"AutoScalingGroupName": params["auto_scaling_group_name"]}
        prefs = {}
        if params.get("min_healthy_percentage") is not None:
            prefs["MinHealthyPercentage"] = int(params["min_healthy_percentage"])
        if params.get("instance_warmup") is not None:
            prefs["InstanceWarmup"] = int(params["instance_warmup"])
        if params.get("skip_matching") is not None:
            prefs["SkipMatching"] = bool(params["skip_matching"])
        if prefs:
            kwargs["Preferences"] = prefs
        data = self._call(client.start_instance_refresh, **kwargs)
        return {"instance_refresh_id": data.get("InstanceRefreshId")}

    def _asg_describe_instance_refreshes(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name")
        client = self._client("autoscaling", credentials)
        kwargs = {"AutoScalingGroupName": params["auto_scaling_group_name"]}
        data = self._call(
            client.describe_instance_refreshes, **self._asg_page(params, kwargs)
        )
        return {
            "instance_refreshes": [
                {
                    "instance_refresh_id": r.get("InstanceRefreshId"),
                    "status": r.get("Status"),
                    "status_reason": r.get("StatusReason"),
                    "percentage_complete": r.get("PercentageComplete"),
                    "instances_to_update": r.get("InstancesToUpdate"),
                    "start_time": _isoformat(r.get("StartTime")),
                    "end_time": _isoformat(r.get("EndTime")),
                }
                for r in data.get("InstanceRefreshes", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _asg_cancel_instance_refresh(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name")
        client = self._client("autoscaling", credentials)
        data = self._call(
            client.cancel_instance_refresh,
            AutoScalingGroupName=params["auto_scaling_group_name"],
        )
        return {
            "status": "cancelling",
            "instance_refresh_id": data.get("InstanceRefreshId"),
        }

    def _asg_processes_call(
        self, params: dict, credentials: dict, method: str, status: str
    ) -> dict:
        _require(params, "auto_scaling_group_name")
        client = self._client("autoscaling", credentials)
        kwargs = {"AutoScalingGroupName": params["auto_scaling_group_name"]}
        _set_if(kwargs, params, "scaling_processes", "ScalingProcesses")
        self._call(getattr(client, method), **kwargs)
        return {
            "status": status,
            "auto_scaling_group_name": params["auto_scaling_group_name"],
            "scaling_processes": params.get("scaling_processes") or "all",
        }

    def _asg_suspend_processes(self, params: dict, credentials: dict) -> dict:
        return self._asg_processes_call(
            params, credentials, "suspend_processes", "suspended"
        )

    def _asg_resume_processes(self, params: dict, credentials: dict) -> dict:
        return self._asg_processes_call(
            params, credentials, "resume_processes", "resumed"
        )

    def _asg_describe_policies(self, params: dict, credentials: dict) -> dict:
        client = self._client("autoscaling", credentials)
        kwargs = {}
        _set_if(kwargs, params, "auto_scaling_group_name", "AutoScalingGroupName")
        data = self._call(client.describe_policies, **self._asg_page(params, kwargs))
        return {
            "policies": [
                {
                    "policy_name": p.get("PolicyName"),
                    "policy_arn": p.get("PolicyARN"),
                    "policy_type": p.get("PolicyType"),
                    "auto_scaling_group_name": p.get("AutoScalingGroupName"),
                    "adjustment_type": p.get("AdjustmentType"),
                    "scaling_adjustment": p.get("ScalingAdjustment"),
                    "target_tracking": p.get("TargetTrackingConfiguration"),
                    "enabled": p.get("Enabled"),
                    "alarms": [a.get("AlarmName") for a in p.get("Alarms", [])],
                }
                for p in data.get("ScalingPolicies", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _asg_execute_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name", "policy_name")
        client = self._client("autoscaling", credentials)
        kwargs = {
            "AutoScalingGroupName": params["auto_scaling_group_name"],
            "PolicyName": params["policy_name"],
        }
        if params.get("honor_cooldown"):
            kwargs["HonorCooldown"] = True
        self._call(client.execute_policy, **kwargs)
        return {"status": "executed", "policy_name": params["policy_name"]}

    def _asg_describe_scheduled_actions(self, params: dict, credentials: dict) -> dict:
        client = self._client("autoscaling", credentials)
        kwargs = {}
        _set_if(kwargs, params, "auto_scaling_group_name", "AutoScalingGroupName")
        data = self._call(
            client.describe_scheduled_actions, **self._asg_page(params, kwargs)
        )
        return {
            "scheduled_actions": [
                {
                    "scheduled_action_name": a.get("ScheduledActionName"),
                    "auto_scaling_group_name": a.get("AutoScalingGroupName"),
                    "recurrence": a.get("Recurrence"),
                    "time_zone": a.get("TimeZone"),
                    "start_time": _isoformat(a.get("StartTime")),
                    "end_time": _isoformat(a.get("EndTime")),
                    "min_size": a.get("MinSize"),
                    "max_size": a.get("MaxSize"),
                    "desired_capacity": a.get("DesiredCapacity"),
                }
                for a in data.get("ScheduledUpdateGroupActions", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _asg_put_scheduled_update_group_action(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "auto_scaling_group_name", "scheduled_action_name")
        client = self._client("autoscaling", credentials)
        kwargs = {
            "AutoScalingGroupName": params["auto_scaling_group_name"],
            "ScheduledActionName": params["scheduled_action_name"],
        }
        _set_if(kwargs, params, "recurrence", "Recurrence")
        _set_if(kwargs, params, "time_zone", "TimeZone")
        _set_if(kwargs, params, "start_time", "StartTime")
        _set_if(kwargs, params, "end_time", "EndTime")
        for name, key in (
            ("min_size", "MinSize"),
            ("max_size", "MaxSize"),
            ("desired_capacity", "DesiredCapacity"),
        ):
            if params.get(name) is not None:
                kwargs[key] = int(params[name])
        if not any(k in kwargs for k in ("MinSize", "MaxSize", "DesiredCapacity")):
            raise ExecutionError(
                BAD_REQUEST, "min_size, max_size or desired_capacity is required"
            )
        self._call(client.put_scheduled_update_group_action, **kwargs)
        return {
            "status": "scheduled",
            "scheduled_action_name": params["scheduled_action_name"],
        }

    def _asg_delete_scheduled_action(self, params: dict, credentials: dict) -> dict:
        _require(params, "auto_scaling_group_name", "scheduled_action_name")
        client = self._client("autoscaling", credentials)
        self._call(
            client.delete_scheduled_action,
            AutoScalingGroupName=params["auto_scaling_group_name"],
            ScheduledActionName=params["scheduled_action_name"],
        )
        return {
            "status": "deleted",
            "scheduled_action_name": params["scheduled_action_name"],
        }

    # --- Step Functions (state machines, executions, callbacks) ------------

    def _sfn_page(self, params: dict, kwargs: dict) -> dict:
        _set_bounded(kwargs, params, "max_results", "maxResults", 1000)
        _set_if(kwargs, params, "next_token", "nextToken")
        return kwargs

    def _sfn_list_state_machines(self, params: dict, credentials: dict) -> dict:
        client = self._client("stepfunctions", credentials)
        data = self._call(client.list_state_machines, **self._sfn_page(params, {}))
        return {
            "state_machines": [
                {
                    "state_machine_arn": m.get("stateMachineArn"),
                    "name": m.get("name"),
                    "type": m.get("type"),
                    "creation_date": _isoformat(m.get("creationDate")),
                }
                for m in data.get("stateMachines", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _sfn_describe_state_machine(self, params: dict, credentials: dict) -> dict:
        _require(params, "state_machine_arn")
        client = self._client("stepfunctions", credentials)
        m = self._call(
            client.describe_state_machine, stateMachineArn=params["state_machine_arn"]
        )
        return {
            "state_machine": {
                "state_machine_arn": m.get("stateMachineArn"),
                "name": m.get("name"),
                "status": m.get("status"),
                "type": m.get("type"),
                "role_arn": m.get("roleArn"),
                "definition": _json_or_raw(m.get("definition")),
                "description": m.get("description"),
                "revision_id": m.get("revisionId"),
                "logging_configuration": m.get("loggingConfiguration"),
                "tracing_enabled": (m.get("tracingConfiguration") or {}).get("enabled"),
                "creation_date": _isoformat(m.get("creationDate")),
            }
        }

    def _sfn_create_state_machine(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "definition", "role_arn")
        client = self._client("stepfunctions", credentials)
        kwargs = {
            "name": params["name"],
            "definition": _json_text(params["definition"]),
            "roleArn": params["role_arn"],
        }
        _set_if(kwargs, params, "type", "type")
        if params.get("tags"):
            kwargs["tags"] = [
                {"key": str(k), "value": str(v)} for k, v in params["tags"].items()
            ]
        data = self._call(client.create_state_machine, **kwargs)
        return {
            "state_machine_arn": data.get("stateMachineArn"),
            "creation_date": _isoformat(data.get("creationDate")),
        }

    def _sfn_update_state_machine(self, params: dict, credentials: dict) -> dict:
        _require(params, "state_machine_arn")
        client = self._client("stepfunctions", credentials)
        kwargs = {"stateMachineArn": params["state_machine_arn"]}
        if params.get("definition"):
            kwargs["definition"] = _json_text(params["definition"])
        _set_if(kwargs, params, "role_arn", "roleArn")
        if len(kwargs) == 1:
            raise ExecutionError(BAD_REQUEST, "definition or role_arn is required")
        data = self._call(client.update_state_machine, **kwargs)
        return {
            "state_machine_arn": params["state_machine_arn"],
            "revision_id": data.get("revisionId"),
            "update_date": _isoformat(data.get("updateDate")),
        }

    def _sfn_delete_state_machine(self, params: dict, credentials: dict) -> dict:
        _require(params, "state_machine_arn")
        client = self._client("stepfunctions", credentials)
        self._call(
            client.delete_state_machine, stateMachineArn=params["state_machine_arn"]
        )
        return {"status": "deleting", "state_machine_arn": params["state_machine_arn"]}

    def _sfn_start_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "state_machine_arn", "name")
        client = self._client("stepfunctions", credentials)
        kwargs = {
            "stateMachineArn": params["state_machine_arn"],
            "name": params["name"],
        }
        if "input" in params and params["input"] is not None:
            kwargs["input"] = _json_text(params["input"])
        data = self._call(client.start_execution, **kwargs)
        return {
            "execution_arn": data.get("executionArn"),
            "start_date": _isoformat(data.get("startDate")),
        }

    def _sfn_stop_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "execution_arn")
        client = self._client("stepfunctions", credentials)
        kwargs = {"executionArn": params["execution_arn"]}
        _set_if(kwargs, params, "error", "error")
        _set_if(kwargs, params, "cause", "cause")
        data = self._call(client.stop_execution, **kwargs)
        return {
            "status": "stopped",
            "execution_arn": params["execution_arn"],
            "stop_date": _isoformat(data.get("stopDate")),
        }

    def _sfn_list_executions(self, params: dict, credentials: dict) -> dict:
        _require(params, "state_machine_arn")
        client = self._client("stepfunctions", credentials)
        kwargs = {"stateMachineArn": params["state_machine_arn"]}
        _set_if(kwargs, params, "status_filter", "statusFilter")
        data = self._call(client.list_executions, **self._sfn_page(params, kwargs))
        return {
            "executions": [
                {
                    "execution_arn": e.get("executionArn"),
                    "name": e.get("name"),
                    "status": e.get("status"),
                    "start_date": _isoformat(e.get("startDate")),
                    "stop_date": _isoformat(e.get("stopDate")),
                }
                for e in data.get("executions", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _sfn_describe_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "execution_arn")
        client = self._client("stepfunctions", credentials)
        e = self._call(client.describe_execution, executionArn=params["execution_arn"])
        return {
            "execution": {
                "execution_arn": e.get("executionArn"),
                "state_machine_arn": e.get("stateMachineArn"),
                "name": e.get("name"),
                "status": e.get("status"),
                "start_date": _isoformat(e.get("startDate")),
                "stop_date": _isoformat(e.get("stopDate")),
                "input": _json_or_raw(e.get("input")),
                "output": _json_or_raw(e.get("output")),
                "error": e.get("error"),
                "cause": e.get("cause"),
            }
        }

    def _sfn_get_execution_history(self, params: dict, credentials: dict) -> dict:
        _require(params, "execution_arn")
        client = self._client("stepfunctions", credentials)
        kwargs = {"executionArn": params["execution_arn"]}
        if params.get("reverse_order"):
            kwargs["reverseOrder"] = True
        if params.get("include_execution_data") is not None:
            kwargs["includeExecutionData"] = bool(params["include_execution_data"])
        data = self._call(
            client.get_execution_history, **self._sfn_page(params, kwargs)
        )
        events = []
        for ev in data.get("events", []):
            detail_key = next((k for k in ev if k.endswith("EventDetails")), None)
            events.append(
                {
                    "id": ev.get("id"),
                    "previous_event_id": ev.get("previousEventId"),
                    "type": ev.get("type"),
                    "timestamp": _isoformat(ev.get("timestamp")),
                    "details": ev.get(detail_key) if detail_key else None,
                }
            )
        return {"events": events, "next_token": data.get("nextToken")}

    def _sfn_list_activities(self, params: dict, credentials: dict) -> dict:
        client = self._client("stepfunctions", credentials)
        data = self._call(client.list_activities, **self._sfn_page(params, {}))
        return {
            "activities": [
                {
                    "activity_arn": a.get("activityArn"),
                    "name": a.get("name"),
                    "creation_date": _isoformat(a.get("creationDate")),
                }
                for a in data.get("activities", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _sfn_send_task_success(self, params: dict, credentials: dict) -> dict:
        _require(params, "task_token")
        if params.get("output") is None:
            raise ExecutionError(BAD_REQUEST, "output is required")
        client = self._client("stepfunctions", credentials)
        self._call(
            client.send_task_success,
            taskToken=params["task_token"],
            output=_json_text(params["output"]),
        )
        return {"status": "sent"}

    def _sfn_send_task_failure(self, params: dict, credentials: dict) -> dict:
        _require(params, "task_token")
        client = self._client("stepfunctions", credentials)
        kwargs = {"taskToken": params["task_token"]}
        _set_if(kwargs, params, "error", "error")
        _set_if(kwargs, params, "cause", "cause")
        self._call(client.send_task_failure, **kwargs)
        return {"status": "sent"}

    def _sfn_send_task_heartbeat(self, params: dict, credentials: dict) -> dict:
        _require(params, "task_token")
        client = self._client("stepfunctions", credentials)
        self._call(client.send_task_heartbeat, taskToken=params["task_token"])
        return {"status": "sent"}

    def _sfn_list_tags_for_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn")
        client = self._client("stepfunctions", credentials)
        data = self._call(
            client.list_tags_for_resource, resourceArn=params["resource_arn"]
        )
        return {
            "tags": {
                t["key"]: t.get("value") for t in data.get("tags", []) if "key" in t
            }
        }

    def _sfn_tag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn", "tags")
        client = self._client("stepfunctions", credentials)
        self._call(
            client.tag_resource,
            resourceArn=params["resource_arn"],
            tags=[{"key": str(k), "value": str(v)} for k, v in params["tags"].items()],
        )
        return {"status": "tagged", "resource_arn": params["resource_arn"]}

    def _sfn_untag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn", "tag_keys")
        client = self._client("stepfunctions", credentials)
        self._call(
            client.untag_resource,
            resourceArn=params["resource_arn"],
            tagKeys=params["tag_keys"],
        )
        return {"status": "untagged", "resource_arn": params["resource_arn"]}

    # --- EventBridge (buses, rules, targets, events) -----------------------

    def _events_page(self, params: dict, kwargs: dict) -> dict:
        _set_bounded(kwargs, params, "limit", "Limit", 100)
        _set_if(kwargs, params, "next_token", "NextToken")
        return kwargs

    def _events_list_event_buses(self, params: dict, credentials: dict) -> dict:
        client = self._client("events", credentials)
        kwargs = {}
        _set_if(kwargs, params, "name_prefix", "NamePrefix")
        data = self._call(client.list_event_buses, **self._events_page(params, kwargs))
        return {
            "event_buses": [
                {
                    "name": b.get("Name"),
                    "arn": b.get("Arn"),
                    "description": b.get("Description"),
                    "creation_time": _isoformat(b.get("CreationTime")),
                }
                for b in data.get("EventBuses", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _events_describe_event_bus(self, params: dict, credentials: dict) -> dict:
        client = self._client("events", credentials)
        kwargs = {}
        _set_if(kwargs, params, "name", "Name")
        data = self._call(client.describe_event_bus, **kwargs)
        return {
            "event_bus": {
                "name": data.get("Name"),
                "arn": data.get("Arn"),
                "description": data.get("Description"),
                "kms_key_identifier": data.get("KmsKeyIdentifier"),
                "policy": _json_or_raw(data.get("Policy")),
                "creation_time": _isoformat(data.get("CreationTime")),
            }
        }

    def _events_create_event_bus(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("events", credentials)
        kwargs = {"Name": params["name"]}
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "kms_key_identifier", "KmsKeyIdentifier")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_event_bus, **kwargs)
        return {"event_bus_arn": data.get("EventBusArn")}

    def _events_delete_event_bus(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        if params["name"] == "default":
            raise ExecutionError(BAD_REQUEST, "the default event bus cannot be deleted")
        client = self._client("events", credentials)
        self._call(client.delete_event_bus, Name=params["name"])
        return {"status": "deleted", "name": params["name"]}

    def _events_list_rules(self, params: dict, credentials: dict) -> dict:
        client = self._client("events", credentials)
        kwargs = {}
        _set_if(kwargs, params, "event_bus_name", "EventBusName")
        _set_if(kwargs, params, "name_prefix", "NamePrefix")
        data = self._call(client.list_rules, **self._events_page(params, kwargs))
        return {
            "rules": [_events_rule(r) for r in data.get("Rules", [])],
            "next_token": data.get("NextToken"),
        }

    def _events_describe_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("events", credentials)
        kwargs = {"Name": params["name"]}
        _set_if(kwargs, params, "event_bus_name", "EventBusName")
        data = self._call(client.describe_rule, **kwargs)
        rule = _events_rule(data)
        rule["created_by"] = data.get("CreatedBy")
        return {"rule": rule}

    def _events_put_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        if not params.get("event_pattern") and not params.get("schedule_expression"):
            raise ExecutionError(
                BAD_REQUEST, "event_pattern or schedule_expression is required"
            )
        client = self._client("events", credentials)
        kwargs = {"Name": params["name"]}
        _set_if(kwargs, params, "event_bus_name", "EventBusName")
        if params.get("event_pattern"):
            kwargs["EventPattern"] = _json_text(params["event_pattern"])
        _set_if(kwargs, params, "schedule_expression", "ScheduleExpression")
        _set_if(kwargs, params, "state", "State")
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "role_arn", "RoleArn")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.put_rule, **kwargs)
        return {"rule_arn": data.get("RuleArn")}

    def _events_rule_call(
        self, params: dict, credentials: dict, method: str, status: str
    ) -> dict:
        _require(params, "name")
        client = self._client("events", credentials)
        kwargs = {"Name": params["name"]}
        _set_if(kwargs, params, "event_bus_name", "EventBusName")
        if params.get("force"):
            kwargs["Force"] = True
        self._call(getattr(client, method), **kwargs)
        return {"status": status, "name": params["name"]}

    def _events_delete_rule(self, params: dict, credentials: dict) -> dict:
        return self._events_rule_call(params, credentials, "delete_rule", "deleted")

    def _events_enable_rule(self, params: dict, credentials: dict) -> dict:
        return self._events_rule_call(params, credentials, "enable_rule", "enabled")

    def _events_disable_rule(self, params: dict, credentials: dict) -> dict:
        return self._events_rule_call(params, credentials, "disable_rule", "disabled")

    def _events_list_targets_by_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule")
        client = self._client("events", credentials)
        kwargs = {"Rule": params["rule"]}
        _set_if(kwargs, params, "event_bus_name", "EventBusName")
        data = self._call(
            client.list_targets_by_rule, **self._events_page(params, kwargs)
        )
        return {
            "targets": [
                {
                    "id": t.get("Id"),
                    "arn": t.get("Arn"),
                    "role_arn": t.get("RoleArn"),
                    "input": t.get("Input"),
                    "input_path": t.get("InputPath"),
                    "dead_letter_arn": (t.get("DeadLetterConfig") or {}).get("Arn"),
                    "retry_policy": t.get("RetryPolicy"),
                }
                for t in data.get("Targets", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _events_put_targets(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule", "targets")
        targets = []
        for t in params["targets"]:
            if not isinstance(t, dict) or not t.get("id") or not t.get("arn"):
                raise ExecutionError(BAD_REQUEST, "each target needs an id and arn")
            target = {"Id": str(t["id"]), "Arn": str(t["arn"])}
            if t.get("input") is not None:
                target["Input"] = _json_text(t["input"])
            _set_if(target, t, "input_path", "InputPath")
            _set_if(target, t, "role_arn", "RoleArn")
            targets.append(target)
        client = self._client("events", credentials)
        kwargs = {"Rule": params["rule"], "Targets": targets}
        _set_if(kwargs, params, "event_bus_name", "EventBusName")
        data = self._call(client.put_targets, **kwargs)
        return {
            "failed_entry_count": data.get("FailedEntryCount", 0),
            "failed_entries": data.get("FailedEntries", []),
        }

    def _events_remove_targets(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule", "ids")
        client = self._client("events", credentials)
        kwargs = {"Rule": params["rule"], "Ids": params["ids"]}
        _set_if(kwargs, params, "event_bus_name", "EventBusName")
        if params.get("force"):
            kwargs["Force"] = True
        data = self._call(client.remove_targets, **kwargs)
        return {
            "failed_entry_count": data.get("FailedEntryCount", 0),
            "failed_entries": data.get("FailedEntries", []),
        }

    def _events_put_events(self, params: dict, credentials: dict) -> dict:
        _require(params, "entries")
        if len(params["entries"]) > 10:
            raise ExecutionError(BAD_REQUEST, "entries accepts at most 10 events")
        entries = []
        for e in params["entries"]:
            if not isinstance(e, dict) or not all(
                e.get(k) not in (None, "") for k in ("source", "detail_type", "detail")
            ):
                raise ExecutionError(
                    BAD_REQUEST, "each entry needs source, detail_type and detail"
                )
            entry = {
                "Source": str(e["source"]),
                "DetailType": str(e["detail_type"]),
                "Detail": _json_text(e["detail"]),
            }
            _set_if(entry, e, "event_bus_name", "EventBusName")
            _set_if(entry, e, "resources", "Resources")
            entries.append(entry)
        client = self._client("events", credentials)
        data = self._call(client.put_events, Entries=entries)
        return {
            "failed_entry_count": data.get("FailedEntryCount", 0),
            "entries": [
                {
                    "event_id": r.get("EventId"),
                    "error_code": r.get("ErrorCode"),
                    "error_message": r.get("ErrorMessage"),
                }
                for r in data.get("Entries", [])
            ],
        }

    # --- EKS (clusters, node groups, add-ons; no kubeconfig tokens) --------

    def _eks_page(self, params: dict, kwargs: dict) -> dict:
        _set_bounded(kwargs, params, "max_results", "maxResults", 100)
        _set_if(kwargs, params, "next_token", "nextToken")
        return kwargs

    def _eks_list(
        self, params: dict, credentials: dict, method: str, key: str, out: str, **base
    ) -> dict:
        client = self._client("eks", credentials)
        data = self._call(getattr(client, method), **self._eks_page(params, dict(base)))
        return {out: data.get(key, []), "next_token": data.get("nextToken")}

    def _eks_list_clusters(self, params: dict, credentials: dict) -> dict:
        return self._eks_list(
            params, credentials, "list_clusters", "clusters", "clusters"
        )

    def _eks_describe_cluster(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("eks", credentials)
        c = self._call(client.describe_cluster, name=params["name"]).get("cluster", {})
        vpc = c.get("resourcesVpcConfig") or {}
        return {
            "cluster": {
                "name": c.get("name"),
                "arn": c.get("arn"),
                "version": c.get("version"),
                "platform_version": c.get("platformVersion"),
                "status": c.get("status"),
                "endpoint": c.get("endpoint"),
                "role_arn": c.get("roleArn"),
                "subnet_ids": vpc.get("subnetIds", []),
                "security_group_ids": vpc.get("securityGroupIds", []),
                "cluster_security_group_id": vpc.get("clusterSecurityGroupId"),
                "endpoint_public_access": vpc.get("endpointPublicAccess"),
                "endpoint_private_access": vpc.get("endpointPrivateAccess"),
                "public_access_cidrs": vpc.get("publicAccessCidrs", []),
                "authentication_mode": (c.get("accessConfig") or {}).get(
                    "authenticationMode"
                ),
                "oidc_issuer": ((c.get("identity") or {}).get("oidc") or {}).get(
                    "issuer"
                ),
                "health_issues": (c.get("health") or {}).get("issues", []),
                "tags": c.get("tags", {}),
                "created_at": _isoformat(c.get("createdAt")),
            }
        }

    def _eks_list_nodegroups(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name")
        return self._eks_list(
            params,
            credentials,
            "list_nodegroups",
            "nodegroups",
            "nodegroups",
            clusterName=params["cluster_name"],
        )

    def _eks_describe_nodegroup(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name", "nodegroup_name")
        client = self._client("eks", credentials)
        n = self._call(
            client.describe_nodegroup,
            clusterName=params["cluster_name"],
            nodegroupName=params["nodegroup_name"],
        ).get("nodegroup", {})
        return {
            "nodegroup": {
                "nodegroup_name": n.get("nodegroupName"),
                "nodegroup_arn": n.get("nodegroupArn"),
                "cluster_name": n.get("clusterName"),
                "status": n.get("status"),
                "version": n.get("version"),
                "release_version": n.get("releaseVersion"),
                "capacity_type": n.get("capacityType"),
                "instance_types": n.get("instanceTypes", []),
                "ami_type": n.get("amiType"),
                "scaling_config": n.get("scalingConfig"),
                "subnets": n.get("subnets", []),
                "labels": n.get("labels", {}),
                "taints": n.get("taints", []),
                "health_issues": (n.get("health") or {}).get("issues", []),
                "tags": n.get("tags", {}),
                "created_at": _isoformat(n.get("createdAt")),
            }
        }

    def _eks_update_nodegroup_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name", "nodegroup_name", "client_request_token")
        client = self._client("eks", credentials)
        kwargs = {
            "clusterName": params["cluster_name"],
            "nodegroupName": params["nodegroup_name"],
            "clientRequestToken": params["client_request_token"],
        }
        scaling = {}
        for name, key in (
            ("min_size", "minSize"),
            ("max_size", "maxSize"),
            ("desired_size", "desiredSize"),
        ):
            if params.get(name) is not None:
                scaling[key] = int(params[name])
        if scaling:
            kwargs["scalingConfig"] = scaling
        labels = {}
        if params.get("add_labels"):
            labels["addOrUpdateLabels"] = {
                str(k): str(v) for k, v in params["add_labels"].items()
            }
        if params.get("remove_labels"):
            labels["removeLabels"] = params["remove_labels"]
        if labels:
            kwargs["labels"] = labels
        if not scaling and not labels:
            raise ExecutionError(BAD_REQUEST, "a size or label change is required")
        data = self._call(client.update_nodegroup_config, **kwargs)
        return {"update": _eks_update(data.get("update", {}))}

    def _eks_update_nodegroup_version(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name", "nodegroup_name", "client_request_token")
        client = self._client("eks", credentials)
        kwargs = {
            "clusterName": params["cluster_name"],
            "nodegroupName": params["nodegroup_name"],
            "clientRequestToken": params["client_request_token"],
        }
        _set_if(kwargs, params, "version", "version")
        _set_if(kwargs, params, "release_version", "releaseVersion")
        if params.get("force"):
            kwargs["force"] = True
        data = self._call(client.update_nodegroup_version, **kwargs)
        return {"update": _eks_update(data.get("update", {}))}

    def _eks_delete_nodegroup(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name", "nodegroup_name")
        client = self._client("eks", credentials)
        n = self._call(
            client.delete_nodegroup,
            clusterName=params["cluster_name"],
            nodegroupName=params["nodegroup_name"],
        ).get("nodegroup", {})
        return {"nodegroup_name": n.get("nodegroupName"), "status": n.get("status")}

    def _eks_update_cluster_version(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "version", "client_request_token")
        client = self._client("eks", credentials)
        data = self._call(
            client.update_cluster_version,
            name=params["name"],
            version=str(params["version"]),
            clientRequestToken=params["client_request_token"],
        )
        return {"update": _eks_update(data.get("update", {}))}

    def _eks_list_updates(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        base = {"name": params["name"]}
        _set_if(base, params, "nodegroup_name", "nodegroupName")
        _set_if(base, params, "addon_name", "addonName")
        return self._eks_list(
            params, credentials, "list_updates", "updateIds", "update_ids", **base
        )

    def _eks_describe_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "update_id")
        client = self._client("eks", credentials)
        kwargs = {"name": params["name"], "updateId": params["update_id"]}
        _set_if(kwargs, params, "nodegroup_name", "nodegroupName")
        _set_if(kwargs, params, "addon_name", "addonName")
        data = self._call(client.describe_update, **kwargs)
        return {"update": _eks_update(data.get("update", {}))}

    def _eks_list_addons(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name")
        return self._eks_list(
            params,
            credentials,
            "list_addons",
            "addons",
            "addons",
            clusterName=params["cluster_name"],
        )

    def _eks_describe_addon(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name", "addon_name")
        client = self._client("eks", credentials)
        a = self._call(
            client.describe_addon,
            clusterName=params["cluster_name"],
            addonName=params["addon_name"],
        ).get("addon", {})
        return {
            "addon": {
                "addon_name": a.get("addonName"),
                "addon_arn": a.get("addonArn"),
                "addon_version": a.get("addonVersion"),
                "status": a.get("status"),
                "service_account_role_arn": a.get("serviceAccountRoleArn"),
                "health_issues": (a.get("health") or {}).get("issues", []),
                "created_at": _isoformat(a.get("createdAt")),
                "modified_at": _isoformat(a.get("modifiedAt")),
            }
        }

    def _eks_list_fargate_profiles(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name")
        return self._eks_list(
            params,
            credentials,
            "list_fargate_profiles",
            "fargateProfileNames",
            "fargate_profiles",
            clusterName=params["cluster_name"],
        )

    def _eks_describe_fargate_profile(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name", "fargate_profile_name")
        client = self._client("eks", credentials)
        p = self._call(
            client.describe_fargate_profile,
            clusterName=params["cluster_name"],
            fargateProfileName=params["fargate_profile_name"],
        ).get("fargateProfile", {})
        return {
            "fargate_profile": {
                "fargate_profile_name": p.get("fargateProfileName"),
                "fargate_profile_arn": p.get("fargateProfileArn"),
                "status": p.get("status"),
                "pod_execution_role_arn": p.get("podExecutionRoleArn"),
                "subnets": p.get("subnets", []),
                "selectors": p.get("selectors", []),
                "created_at": _isoformat(p.get("createdAt")),
            }
        }

    def _eks_list_access_entries(self, params: dict, credentials: dict) -> dict:
        _require(params, "cluster_name")
        return self._eks_list(
            params,
            credentials,
            "list_access_entries",
            "accessEntries",
            "principal_arns",
            clusterName=params["cluster_name"],
        )

    def _eks_list_tags_for_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn")
        client = self._client("eks", credentials)
        data = self._call(
            client.list_tags_for_resource, resourceArn=params["resource_arn"]
        )
        return {"tags": data.get("tags", {})}

    def _eks_tag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn", "tags")
        client = self._client("eks", credentials)
        self._call(
            client.tag_resource,
            resourceArn=params["resource_arn"],
            tags={str(k): str(v) for k, v in params["tags"].items()},
        )
        return {"status": "tagged", "resource_arn": params["resource_arn"]}

    def _eks_untag_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "resource_arn", "tag_keys")
        client = self._client("eks", credentials)
        self._call(
            client.untag_resource,
            resourceArn=params["resource_arn"],
            tagKeys=params["tag_keys"],
        )
        return {"status": "untagged", "resource_arn": params["resource_arn"]}

    # --- Cost Explorer (cost, forecast, anomalies) -------------------------

    def _ce_get_cost_and_usage(self, params: dict, credentials: dict) -> dict:
        _require(params, "start", "end")
        client = self._client("ce", credentials)
        kwargs = {
            "TimePeriod": {"Start": params["start"], "End": params["end"]},
            "Granularity": params.get("granularity") or "MONTHLY",
            "Metrics": params.get("metrics") or ["UnblendedCost"],
        }
        if params.get("group_by"):
            kwargs["GroupBy"] = [
                {"Type": g["type"], "Key": g["key"]}
                for g in params["group_by"]
                if isinstance(g, dict) and g.get("type") and g.get("key")
            ]
        _set_if(kwargs, params, "filter", "Filter")
        _set_if(kwargs, params, "next_page_token", "NextPageToken")
        data = self._call(client.get_cost_and_usage, **kwargs)
        return {
            "results": [
                {
                    "start": (r.get("TimePeriod") or {}).get("Start"),
                    "end": (r.get("TimePeriod") or {}).get("End"),
                    "estimated": r.get("Estimated"),
                    "total": r.get("Total", {}),
                    "groups": [
                        {"keys": g.get("Keys", []), "metrics": g.get("Metrics", {})}
                        for g in r.get("Groups", [])
                    ],
                }
                for r in data.get("ResultsByTime", [])
            ],
            "next_page_token": data.get("NextPageToken"),
        }

    def _ce_get_cost_forecast(self, params: dict, credentials: dict) -> dict:
        _require(params, "start", "end")
        client = self._client("ce", credentials)
        kwargs = {
            "TimePeriod": {"Start": params["start"], "End": params["end"]},
            "Metric": params.get("metric") or "UNBLENDED_COST",
            "Granularity": params.get("granularity") or "MONTHLY",
        }
        _set_if(kwargs, params, "filter", "Filter")
        data = self._call(client.get_cost_forecast, **kwargs)
        return {
            "total": data.get("Total"),
            "forecast": [
                {
                    "start": (f.get("TimePeriod") or {}).get("Start"),
                    "end": (f.get("TimePeriod") or {}).get("End"),
                    "mean": f.get("MeanValue"),
                    "lower_bound": f.get("PredictionIntervalLowerBound"),
                    "upper_bound": f.get("PredictionIntervalUpperBound"),
                }
                for f in data.get("ForecastResultsByTime", [])
            ],
        }

    def _ce_get_dimension_values(self, params: dict, credentials: dict) -> dict:
        _require(params, "start", "end", "dimension")
        client = self._client("ce", credentials)
        kwargs = {
            "TimePeriod": {"Start": params["start"], "End": params["end"]},
            "Dimension": params["dimension"],
        }
        _set_if(kwargs, params, "search_string", "SearchString")
        _set_if(kwargs, params, "next_page_token", "NextPageToken")
        data = self._call(client.get_dimension_values, **kwargs)
        return {
            "values": [
                {"value": v.get("Value"), "attributes": v.get("Attributes", {})}
                for v in data.get("DimensionValues", [])
            ],
            "total_size": data.get("TotalSize"),
            "next_page_token": data.get("NextPageToken"),
        }

    def _ce_get_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "start", "end")
        client = self._client("ce", credentials)
        kwargs = {"TimePeriod": {"Start": params["start"], "End": params["end"]}}
        _set_if(kwargs, params, "tag_key", "TagKey")
        _set_if(kwargs, params, "search_string", "SearchString")
        _set_if(kwargs, params, "next_page_token", "NextPageToken")
        data = self._call(client.get_tags, **kwargs)
        return {
            "tags": data.get("Tags", []),
            "total_size": data.get("TotalSize"),
            "next_page_token": data.get("NextPageToken"),
        }

    def _ce_get_anomalies(self, params: dict, credentials: dict) -> dict:
        _require(params, "start")
        client = self._client("ce", credentials)
        interval = {"StartDate": params["start"]}
        _set_if(interval, params, "end", "EndDate")
        kwargs = {"DateInterval": interval}
        _set_if(kwargs, params, "monitor_arn", "MonitorArn")
        _set_bounded(kwargs, params, "max_results", "MaxResults", 100)
        _set_if(kwargs, params, "next_page_token", "NextPageToken")
        data = self._call(client.get_anomalies, **kwargs)
        return {
            "anomalies": [
                {
                    "anomaly_id": a.get("AnomalyId"),
                    "start_date": a.get("AnomalyStartDate"),
                    "end_date": a.get("AnomalyEndDate"),
                    "dimension_value": a.get("DimensionValue"),
                    "monitor_arn": a.get("MonitorArn"),
                    "impact": a.get("Impact"),
                    "score": a.get("AnomalyScore"),
                    "root_causes": a.get("RootCauses", []),
                    "feedback": a.get("Feedback"),
                }
                for a in data.get("Anomalies", [])
            ],
            "next_page_token": data.get("NextPageToken"),
        }

    def _ce_list_cost_allocation_tags(self, params: dict, credentials: dict) -> dict:
        client = self._client("ce", credentials)
        kwargs = {}
        _set_if(kwargs, params, "status", "Status")
        _set_if(kwargs, params, "type", "Type")
        _set_bounded(kwargs, params, "max_results", "MaxResults", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_cost_allocation_tags, **kwargs)
        return {
            "tags": [
                {
                    "tag_key": t.get("TagKey"),
                    "type": t.get("Type"),
                    "status": t.get("Status"),
                    "last_updated_date": t.get("LastUpdatedDate"),
                    "last_used_date": t.get("LastUsedDate"),
                }
                for t in data.get("CostAllocationTags", [])
            ],
            "next_token": data.get("NextToken"),
        }

    # --- CloudTrail (event history and trails) -------------------------------

    def _ct_lookup_events(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudtrail", credentials)
        kwargs = {}
        if params.get("attribute_key") or params.get("attribute_value"):
            _require(params, "attribute_key", "attribute_value")
            kwargs["LookupAttributes"] = [
                {
                    "AttributeKey": params["attribute_key"],
                    "AttributeValue": params["attribute_value"],
                }
            ]
        _set_if(kwargs, params, "start_time", "StartTime")
        _set_if(kwargs, params, "end_time", "EndTime")
        _set_bounded(kwargs, params, "max_results", "MaxResults", 50)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.lookup_events, **kwargs)
        return {
            "events": [
                {
                    "event_id": e.get("EventId"),
                    "event_name": e.get("EventName"),
                    "event_source": e.get("EventSource"),
                    "event_time": _isoformat(e.get("EventTime")),
                    "username": e.get("Username"),
                    "access_key_id": e.get("AccessKeyId"),
                    "read_only": e.get("ReadOnly"),
                    "resources": [
                        {
                            "resource_type": r.get("ResourceType"),
                            "resource_name": r.get("ResourceName"),
                        }
                        for r in e.get("Resources", [])
                    ],
                    "cloudtrail_event": _json_or_raw(e.get("CloudTrailEvent")),
                }
                for e in data.get("Events", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ct_list_trails(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudtrail", credentials)
        kwargs = {}
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_trails, **kwargs)
        return {
            "trails": [
                {
                    "trail_arn": t.get("TrailARN"),
                    "name": t.get("Name"),
                    "home_region": t.get("HomeRegion"),
                }
                for t in data.get("Trails", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ct_describe_trails(self, params: dict, credentials: dict) -> dict:
        client = self._client("cloudtrail", credentials)
        kwargs = {}
        _set_if(kwargs, params, "trail_names", "trailNameList")
        if params.get("include_shadow_trails") is not None:
            kwargs["includeShadowTrails"] = bool(params["include_shadow_trails"])
        data = self._call(client.describe_trails, **kwargs)
        return {"trails": [_ct_trail(t) for t in data.get("trailList", [])]}

    def _ct_get_trail_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("cloudtrail", credentials)
        data = self._call(client.get_trail_status, Name=params["name"])
        return {
            "name": params["name"],
            "is_logging": data.get("IsLogging"),
            "latest_delivery_time": _isoformat(data.get("LatestDeliveryTime")),
            "latest_delivery_error": data.get("LatestDeliveryError"),
            "latest_notification_error": data.get("LatestNotificationError"),
            "latest_digest_delivery_time": _isoformat(
                data.get("LatestDigestDeliveryTime")
            ),
            "start_logging_time": _isoformat(data.get("StartLoggingTime")),
            "stop_logging_time": _isoformat(data.get("StopLoggingTime")),
        }

    def _ct_get_event_selectors(self, params: dict, credentials: dict) -> dict:
        _require(params, "trail_name")
        client = self._client("cloudtrail", credentials)
        data = self._call(client.get_event_selectors, TrailName=params["trail_name"])
        return {
            "trail_arn": data.get("TrailARN"),
            "event_selectors": data.get("EventSelectors", []),
            "advanced_event_selectors": data.get("AdvancedEventSelectors", []),
        }

    def _ct_create_trail(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "s3_bucket_name")
        client = self._client("cloudtrail", credentials)
        kwargs = {"Name": params["name"], "S3BucketName": params["s3_bucket_name"]}
        _set_if(kwargs, params, "s3_key_prefix", "S3KeyPrefix")
        _set_if(kwargs, params, "kms_key_id", "KmsKeyId")
        for name, key in (
            ("is_multi_region_trail", "IsMultiRegionTrail"),
            ("include_global_service_events", "IncludeGlobalServiceEvents"),
            ("enable_log_file_validation", "EnableLogFileValidation"),
        ):
            if params.get(name) is not None:
                kwargs[key] = bool(params[name])
        if params.get("tags"):
            kwargs["TagsList"] = _tag_list(params["tags"])
        data = self._call(client.create_trail, **kwargs)
        return {"trail": _ct_trail(data)}

    def _ct_delete_trail(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("cloudtrail", credentials)
        self._call(client.delete_trail, Name=params["name"])
        return {"status": "deleted", "name": params["name"]}

    def _ct_start_logging(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("cloudtrail", credentials)
        self._call(client.start_logging, Name=params["name"])
        return {"status": "logging", "name": params["name"]}

    def _ct_stop_logging(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("cloudtrail", credentials)
        self._call(client.stop_logging, Name=params["name"])
        return {"status": "stopped", "name": params["name"]}

    # --- Kinesis Data Streams ------------------------------------------------

    def _kinesis_list_streams(self, params: dict, credentials: dict) -> dict:
        client = self._client("kinesis", credentials)
        kwargs = {}
        _set_bounded(kwargs, params, "limit", "Limit", 10000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_streams, **kwargs)
        return {
            "streams": [
                {
                    "stream_name": s.get("StreamName"),
                    "stream_arn": s.get("StreamARN"),
                    "stream_status": s.get("StreamStatus"),
                    "stream_mode": (s.get("StreamModeDetails") or {}).get("StreamMode"),
                    "created_at": _isoformat(s.get("StreamCreationTimestamp")),
                }
                for s in data.get("StreamSummaries", [])
            ],
            "has_more": data.get("HasMoreStreams", False),
            "next_token": data.get("NextToken"),
        }

    def _kinesis_describe_stream_summary(self, params: dict, credentials: dict) -> dict:
        _require(params, "stream_name")
        client = self._client("kinesis", credentials)
        data = self._call(
            client.describe_stream_summary, StreamName=params["stream_name"]
        )
        s = data.get("StreamDescriptionSummary", {})
        return {
            "stream": {
                "stream_name": s.get("StreamName"),
                "stream_arn": s.get("StreamARN"),
                "stream_status": s.get("StreamStatus"),
                "stream_mode": (s.get("StreamModeDetails") or {}).get("StreamMode"),
                "open_shard_count": s.get("OpenShardCount"),
                "consumer_count": s.get("ConsumerCount"),
                "retention_period_hours": s.get("RetentionPeriodHours"),
                "encryption_type": s.get("EncryptionType"),
                "key_id": s.get("KeyId"),
                "created_at": _isoformat(s.get("StreamCreationTimestamp")),
            }
        }

    def _kinesis_list_shards(self, params: dict, credentials: dict) -> dict:
        if not params.get("next_token"):
            _require(params, "stream_name")
        client = self._client("kinesis", credentials)
        kwargs = {}
        if params.get("next_token"):
            kwargs["NextToken"] = params["next_token"]
        else:
            kwargs["StreamName"] = params["stream_name"]
        _set_bounded(kwargs, params, "max_results", "MaxResults", 10000)
        data = self._call(client.list_shards, **kwargs)
        return {
            "shards": [
                {
                    "shard_id": s.get("ShardId"),
                    "parent_shard_id": s.get("ParentShardId"),
                    "hash_key_range": s.get("HashKeyRange"),
                    "sequence_number_range": s.get("SequenceNumberRange"),
                }
                for s in data.get("Shards", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _kinesis_create_stream(self, params: dict, credentials: dict) -> dict:
        _require(params, "stream_name")
        mode = params.get("stream_mode") or "PROVISIONED"
        if mode == "PROVISIONED" and not params.get("shard_count"):
            raise ExecutionError(
                BAD_REQUEST, "shard_count is required for PROVISIONED mode"
            )
        client = self._client("kinesis", credentials)
        kwargs = {
            "StreamName": params["stream_name"],
            "StreamModeDetails": {"StreamMode": mode},
        }
        if mode == "PROVISIONED":
            kwargs["ShardCount"] = int(params["shard_count"])
        self._call(client.create_stream, **kwargs)
        return {"status": "creating", "stream_name": params["stream_name"]}

    def _kinesis_delete_stream(self, params: dict, credentials: dict) -> dict:
        _require(params, "stream_name")
        client = self._client("kinesis", credentials)
        kwargs = {"StreamName": params["stream_name"]}
        if params.get("enforce_consumer_deletion") is not None:
            kwargs["EnforceConsumerDeletion"] = bool(
                params["enforce_consumer_deletion"]
            )
        self._call(client.delete_stream, **kwargs)
        return {"status": "deleting", "stream_name": params["stream_name"]}

    def _kinesis_update_shard_count(self, params: dict, credentials: dict) -> dict:
        _require(params, "stream_name", "target_shard_count")
        client = self._client("kinesis", credentials)
        data = self._call(
            client.update_shard_count,
            StreamName=params["stream_name"],
            TargetShardCount=int(params["target_shard_count"]),
            ScalingType="UNIFORM_SCALING",
        )
        return {
            "stream_name": data.get("StreamName", params["stream_name"]),
            "current_shard_count": data.get("CurrentShardCount"),
            "target_shard_count": data.get("TargetShardCount"),
        }

    def _kinesis_put_record(self, params: dict, credentials: dict) -> dict:
        _require(params, "stream_name", "partition_key")
        has_text = params.get("data") not in (None, "")
        has_b64 = params.get("data_base64") not in (None, "")
        if has_text == has_b64:
            raise ExecutionError(BAD_REQUEST, "send exactly one of data or data_base64")
        if has_b64:
            try:
                payload = base64.b64decode(params["data_base64"], validate=True)
            except ValueError:
                raise ExecutionError(BAD_REQUEST, "data_base64 is not valid base64")
        else:
            payload = str(params["data"]).encode("utf-8")
        client = self._client("kinesis", credentials)
        data = self._call(
            client.put_record,
            StreamName=params["stream_name"],
            Data=payload,
            PartitionKey=params["partition_key"],
        )
        return {
            "shard_id": data.get("ShardId"),
            "sequence_number": data.get("SequenceNumber"),
            "encryption_type": data.get("EncryptionType"),
        }

    def _kinesis_get_shard_iterator(self, params: dict, credentials: dict) -> dict:
        _require(params, "stream_name", "shard_id", "shard_iterator_type")
        kind = params["shard_iterator_type"]
        if kind in ("AT_SEQUENCE_NUMBER", "AFTER_SEQUENCE_NUMBER"):
            _require(params, "starting_sequence_number")
        if kind == "AT_TIMESTAMP":
            _require(params, "timestamp")
        client = self._client("kinesis", credentials)
        kwargs = {
            "StreamName": params["stream_name"],
            "ShardId": params["shard_id"],
            "ShardIteratorType": kind,
        }
        _set_if(kwargs, params, "starting_sequence_number", "StartingSequenceNumber")
        _set_if(kwargs, params, "timestamp", "Timestamp")
        data = self._call(client.get_shard_iterator, **kwargs)
        return {"shard_iterator": data.get("ShardIterator")}

    def _kinesis_get_records(self, params: dict, credentials: dict) -> dict:
        _require(params, "shard_iterator")
        client = self._client("kinesis", credentials)
        kwargs = {"ShardIterator": params["shard_iterator"]}
        _set_bounded(kwargs, params, "limit", "Limit", 10000)
        data = self._call(client.get_records, **kwargs)
        return {
            "records": [
                {
                    "sequence_number": r.get("SequenceNumber"),
                    "partition_key": r.get("PartitionKey"),
                    "arrived_at": _isoformat(r.get("ApproximateArrivalTimestamp")),
                    "data_base64": base64.b64encode(r.get("Data") or b"").decode(
                        "ascii"
                    ),
                }
                for r in data.get("Records", [])
            ],
            "next_shard_iterator": data.get("NextShardIterator"),
            "millis_behind_latest": data.get("MillisBehindLatest"),
        }

    # --- Athena (SQL queries over S3) ----------------------------------------

    def _athena_list_work_groups(self, params: dict, credentials: dict) -> dict:
        client = self._client("athena", credentials)
        kwargs = {}
        _set_bounded(kwargs, params, "max_results", "MaxResults", 50)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_work_groups, **kwargs)
        return {
            "work_groups": [
                {
                    "name": w.get("Name"),
                    "state": w.get("State"),
                    "description": w.get("Description"),
                    "engine_version": (w.get("EngineVersion") or {}).get(
                        "EffectiveEngineVersion"
                    ),
                    "created_at": _isoformat(w.get("CreationTime")),
                }
                for w in data.get("WorkGroups", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _athena_list_data_catalogs(self, params: dict, credentials: dict) -> dict:
        client = self._client("athena", credentials)
        kwargs = {}
        _set_bounded(kwargs, params, "max_results", "MaxResults", 50)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_data_catalogs, **kwargs)
        return {
            "data_catalogs": [
                {"catalog_name": c.get("CatalogName"), "type": c.get("Type")}
                for c in data.get("DataCatalogsSummary", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _athena_list_databases(self, params: dict, credentials: dict) -> dict:
        client = self._client("athena", credentials)
        kwargs = {"CatalogName": params.get("catalog_name") or "AwsDataCatalog"}
        _set_bounded(kwargs, params, "max_results", "MaxResults", 50)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_databases, **kwargs)
        return {
            "databases": [
                {"name": d.get("Name"), "description": d.get("Description")}
                for d in data.get("DatabaseList", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _athena_list_table_metadata(self, params: dict, credentials: dict) -> dict:
        _require(params, "database_name")
        client = self._client("athena", credentials)
        kwargs = {
            "CatalogName": params.get("catalog_name") or "AwsDataCatalog",
            "DatabaseName": params["database_name"],
        }
        _set_if(kwargs, params, "expression", "Expression")
        _set_bounded(kwargs, params, "max_results", "MaxResults", 50)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_table_metadata, **kwargs)
        return {
            "tables": [
                {
                    "name": t.get("Name"),
                    "table_type": t.get("TableType"),
                    "created_at": _isoformat(t.get("CreateTime")),
                    "columns": [
                        {"name": c.get("Name"), "type": c.get("Type")}
                        for c in t.get("Columns", [])
                    ],
                    "partition_keys": [
                        {"name": c.get("Name"), "type": c.get("Type")}
                        for c in t.get("PartitionKeys", [])
                    ],
                }
                for t in data.get("TableMetadataList", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _athena_start_query_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "query_string", "client_request_token")
        token = str(params["client_request_token"])
        if not 32 <= len(token) <= 128:
            raise ExecutionError(
                BAD_REQUEST, "client_request_token must be 32 to 128 characters"
            )
        client = self._client("athena", credentials)
        kwargs = {"QueryString": params["query_string"], "ClientRequestToken": token}
        _set_if(kwargs, params, "work_group", "WorkGroup")
        context = {}
        _set_if(context, params, "database", "Database")
        _set_if(context, params, "catalog", "Catalog")
        if context:
            kwargs["QueryExecutionContext"] = context
        if params.get("output_location"):
            kwargs["ResultConfiguration"] = {
                "OutputLocation": params["output_location"]
            }
        data = self._call(client.start_query_execution, **kwargs)
        return {"query_execution_id": data.get("QueryExecutionId")}

    def _athena_get_query_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "query_execution_id")
        client = self._client("athena", credentials)
        data = self._call(
            client.get_query_execution, QueryExecutionId=params["query_execution_id"]
        )
        q = data.get("QueryExecution", {})
        status = q.get("Status") or {}
        stats = q.get("Statistics") or {}
        return {
            "query_execution": {
                "query_execution_id": q.get("QueryExecutionId"),
                "query": q.get("Query"),
                "statement_type": q.get("StatementType"),
                "work_group": q.get("WorkGroup"),
                "state": status.get("State"),
                "state_change_reason": status.get("StateChangeReason"),
                "submitted_at": _isoformat(status.get("SubmissionDateTime")),
                "completed_at": _isoformat(status.get("CompletionDateTime")),
                "output_location": (q.get("ResultConfiguration") or {}).get(
                    "OutputLocation"
                ),
                "data_scanned_bytes": stats.get("DataScannedInBytes"),
                "engine_execution_time_ms": stats.get("EngineExecutionTimeInMillis"),
                "total_execution_time_ms": stats.get("TotalExecutionTimeInMillis"),
            }
        }

    def _athena_get_query_results(self, params: dict, credentials: dict) -> dict:
        _require(params, "query_execution_id")
        client = self._client("athena", credentials)
        kwargs = {"QueryExecutionId": params["query_execution_id"]}
        _set_bounded(kwargs, params, "max_results", "MaxResults", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.get_query_results, **kwargs)
        rs = data.get("ResultSet", {})
        columns = [
            {"name": c.get("Name"), "type": c.get("Type")}
            for c in (rs.get("ResultSetMetadata") or {}).get("ColumnInfo", [])
        ]
        return {
            "columns": columns,
            "rows": [
                [cell.get("VarCharValue") for cell in row.get("Data", [])]
                for row in rs.get("Rows", [])
            ],
            "update_count": data.get("UpdateCount"),
            "next_token": data.get("NextToken"),
        }

    def _athena_stop_query_execution(self, params: dict, credentials: dict) -> dict:
        _require(params, "query_execution_id")
        client = self._client("athena", credentials)
        self._call(
            client.stop_query_execution, QueryExecutionId=params["query_execution_id"]
        )
        return {
            "status": "cancelled",
            "query_execution_id": params["query_execution_id"],
        }

    def _athena_list_query_executions(self, params: dict, credentials: dict) -> dict:
        client = self._client("athena", credentials)
        kwargs = {}
        _set_if(kwargs, params, "work_group", "WorkGroup")
        _set_bounded(kwargs, params, "max_results", "MaxResults", 50)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_query_executions, **kwargs)
        return {
            "query_execution_ids": data.get("QueryExecutionIds", []),
            "next_token": data.get("NextToken"),
        }

    # --- CodeBuild (projects and builds) -------------------------------------

    def _codebuild_list_projects(self, params: dict, credentials: dict) -> dict:
        client = self._client("codebuild", credentials)
        kwargs = {}
        _set_if(kwargs, params, "sort_by", "sortBy")
        _set_if(kwargs, params, "sort_order", "sortOrder")
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.list_projects, **kwargs)
        return {
            "projects": data.get("projects", []),
            "next_token": data.get("nextToken"),
        }

    def _codebuild_get_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("codebuild", credentials)
        data = self._call(client.batch_get_projects, names=[params["name"]])
        projects = data.get("projects", [])
        if not projects:
            raise ExecutionError(
                NOT_FOUND, f"CodeBuild project {params['name']} not found"
            )
        p = projects[0]
        source = p.get("source") or {}
        return {
            "project": {
                "name": p.get("name"),
                "arn": p.get("arn"),
                "description": p.get("description"),
                "source_type": source.get("type"),
                "source_location": source.get("location"),
                "source_version": p.get("sourceVersion"),
                "environment": _codebuild_environment(p.get("environment")),
                "service_role": p.get("serviceRole"),
                "timeout_in_minutes": p.get("timeoutInMinutes"),
                "badge_url": (p.get("badge") or {}).get("badgeRequestUrl"),
                "tags": _tag_dict(
                    [
                        {"Key": t.get("key"), "Value": t.get("value")}
                        for t in p.get("tags", [])
                    ]
                ),
                "created": _isoformat(p.get("created")),
                "last_modified": _isoformat(p.get("lastModified")),
            }
        }

    def _codebuild_list_builds_for_project(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_name")
        client = self._client("codebuild", credentials)
        kwargs = {"projectName": params["project_name"]}
        _set_if(kwargs, params, "sort_order", "sortOrder")
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.list_builds_for_project, **kwargs)
        return {"ids": data.get("ids", []), "next_token": data.get("nextToken")}

    def _codebuild_get_build(self, params: dict, credentials: dict) -> dict:
        _require(params, "id")
        client = self._client("codebuild", credentials)
        data = self._call(client.batch_get_builds, ids=[params["id"]])
        builds = data.get("builds", [])
        if not builds:
            raise ExecutionError(NOT_FOUND, f"CodeBuild build {params['id']} not found")
        return {"build": _codebuild_build(builds[0])}

    def _codebuild_start_build(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_name", "idempotency_token")
        client = self._client("codebuild", credentials)
        kwargs = {
            "projectName": params["project_name"],
            "idempotencyToken": params["idempotency_token"],
        }
        _set_if(kwargs, params, "source_version", "sourceVersion")
        _set_if(kwargs, params, "buildspec_override", "buildspecOverride")
        _set_if(
            kwargs,
            params,
            "timeout_in_minutes_override",
            "timeoutInMinutesOverride",
            int,
        )
        if params.get("environment_variables_override"):
            kwargs["environmentVariablesOverride"] = [
                {
                    "name": v["name"],
                    "value": v["value"],
                    "type": v.get("type") or "PLAINTEXT",
                }
                for v in params["environment_variables_override"]
            ]
        data = self._call(client.start_build, **kwargs)
        return {"build": _codebuild_build(data.get("build", {}))}

    def _codebuild_stop_build(self, params: dict, credentials: dict) -> dict:
        _require(params, "id")
        client = self._client("codebuild", credentials)
        data = self._call(client.stop_build, id=params["id"])
        return {"build": _codebuild_build(data.get("build", {}))}

    def _codebuild_retry_build(self, params: dict, credentials: dict) -> dict:
        _require(params, "id", "idempotency_token")
        client = self._client("codebuild", credentials)
        data = self._call(
            client.retry_build,
            id=params["id"],
            idempotencyToken=params["idempotency_token"],
        )
        return {"build": _codebuild_build(data.get("build", {}))}

    # --- CodePipeline (pipelines and executions) -----------------------------

    def _codepipeline_list_pipelines(self, params: dict, credentials: dict) -> dict:
        client = self._client("codepipeline", credentials)
        kwargs = {}
        _set_bounded(kwargs, params, "max_results", "maxResults", 1000)
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.list_pipelines, **kwargs)
        return {
            "pipelines": [
                {
                    "name": p.get("name"),
                    "version": p.get("version"),
                    "pipeline_type": p.get("pipelineType"),
                    "execution_mode": p.get("executionMode"),
                    "created": _isoformat(p.get("created")),
                    "updated": _isoformat(p.get("updated")),
                }
                for p in data.get("pipelines", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _codepipeline_get_pipeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("codepipeline", credentials)
        data = self._call(client.get_pipeline, name=params["name"])
        p = data.get("pipeline", {})
        return {
            "pipeline": {
                "name": p.get("name"),
                "version": p.get("version"),
                "role_arn": p.get("roleArn"),
                "pipeline_type": p.get("pipelineType"),
                "execution_mode": p.get("executionMode"),
                "stages": [
                    {
                        "name": s.get("name"),
                        "actions": [
                            {
                                "name": a.get("name"),
                                "category": (a.get("actionTypeId") or {}).get(
                                    "category"
                                ),
                                "provider": (a.get("actionTypeId") or {}).get(
                                    "provider"
                                ),
                                "run_order": a.get("runOrder"),
                                # GitHub v1 source actions carry an OAuthToken; never echo it.
                                "configuration": {
                                    k: v
                                    for k, v in (a.get("configuration") or {}).items()
                                    if k != "OAuthToken"
                                },
                            }
                            for a in s.get("actions", [])
                        ],
                    }
                    for s in p.get("stages", [])
                ],
            },
            "updated": _isoformat((data.get("metadata") or {}).get("updated")),
        }

    def _codepipeline_get_pipeline_state(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        client = self._client("codepipeline", credentials)
        data = self._call(client.get_pipeline_state, name=params["name"])
        return {
            "pipeline_name": data.get("pipelineName"),
            "pipeline_version": data.get("pipelineVersion"),
            "stages": [
                {
                    "stage_name": s.get("stageName"),
                    "status": (s.get("latestExecution") or {}).get("status"),
                    "pipeline_execution_id": (s.get("latestExecution") or {}).get(
                        "pipelineExecutionId"
                    ),
                    "inbound_transition_enabled": (
                        s.get("inboundTransitionState") or {}
                    ).get("enabled"),
                    "actions": [
                        {
                            "action_name": a.get("actionName"),
                            "status": (a.get("latestExecution") or {}).get("status"),
                            "summary": (a.get("latestExecution") or {}).get("summary"),
                            "last_status_change": _isoformat(
                                (a.get("latestExecution") or {}).get("lastStatusChange")
                            ),
                            "external_execution_url": (
                                a.get("latestExecution") or {}
                            ).get("externalExecutionUrl"),
                        }
                        for a in s.get("actionStates", [])
                    ],
                }
                for s in data.get("stageStates", [])
            ],
        }

    def _codepipeline_list_pipeline_executions(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "pipeline_name")
        client = self._client("codepipeline", credentials)
        kwargs = {"pipelineName": params["pipeline_name"]}
        _set_bounded(kwargs, params, "max_results", "maxResults", 100)
        _set_if(kwargs, params, "next_token", "nextToken")
        data = self._call(client.list_pipeline_executions, **kwargs)
        return {
            "executions": [
                {
                    "pipeline_execution_id": e.get("pipelineExecutionId"),
                    "status": e.get("status"),
                    "status_summary": e.get("statusSummary"),
                    "start_time": _isoformat(e.get("startTime")),
                    "last_update_time": _isoformat(e.get("lastUpdateTime")),
                    "trigger_type": (e.get("trigger") or {}).get("triggerType"),
                    "source_revisions": [
                        {
                            "action_name": r.get("actionName"),
                            "revision_id": r.get("revisionId"),
                            "revision_summary": r.get("revisionSummary"),
                        }
                        for r in e.get("sourceRevisions", [])
                    ],
                }
                for e in data.get("pipelineExecutionSummaries", [])
            ],
            "next_token": data.get("nextToken"),
        }

    def _codepipeline_get_pipeline_execution(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "pipeline_name", "pipeline_execution_id")
        client = self._client("codepipeline", credentials)
        data = self._call(
            client.get_pipeline_execution,
            pipelineName=params["pipeline_name"],
            pipelineExecutionId=params["pipeline_execution_id"],
        )
        e = data.get("pipelineExecution", {})
        return {
            "execution": {
                "pipeline_execution_id": e.get("pipelineExecutionId"),
                "pipeline_name": e.get("pipelineName"),
                "pipeline_version": e.get("pipelineVersion"),
                "status": e.get("status"),
                "status_summary": e.get("statusSummary"),
                "execution_mode": e.get("executionMode"),
                "artifact_revisions": [
                    {
                        "name": r.get("name"),
                        "revision_id": r.get("revisionId"),
                        "revision_summary": r.get("revisionSummary"),
                        "revision_url": r.get("revisionUrl"),
                    }
                    for r in e.get("artifactRevisions", [])
                ],
            }
        }

    def _codepipeline_start_pipeline_execution(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "name", "client_request_token")
        token = str(params["client_request_token"])
        if len(token) > 128 or not token.replace("-", "").isalnum():
            raise ExecutionError(
                BAD_REQUEST,
                "client_request_token must be up to 128 letters, digits or dashes",
            )
        client = self._client("codepipeline", credentials)
        data = self._call(
            client.start_pipeline_execution,
            name=params["name"],
            clientRequestToken=token,
        )
        return {"pipeline_execution_id": data.get("pipelineExecutionId")}

    def _codepipeline_stop_pipeline_execution(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "pipeline_name", "pipeline_execution_id")
        client = self._client("codepipeline", credentials)
        kwargs = {
            "pipelineName": params["pipeline_name"],
            "pipelineExecutionId": params["pipeline_execution_id"],
            "abandon": bool(params.get("abandon")),
        }
        _set_if(kwargs, params, "reason", "reason")
        data = self._call(client.stop_pipeline_execution, **kwargs)
        return {
            "status": "stopping",
            "pipeline_execution_id": data.get(
                "pipelineExecutionId", params["pipeline_execution_id"]
            ),
        }

    def _codepipeline_retry_stage_execution(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "pipeline_name", "stage_name", "pipeline_execution_id")
        client = self._client("codepipeline", credentials)
        data = self._call(
            client.retry_stage_execution,
            pipelineName=params["pipeline_name"],
            stageName=params["stage_name"],
            pipelineExecutionId=params["pipeline_execution_id"],
            retryMode=params.get("retry_mode") or "FAILED_ACTIONS",
        )
        return {"pipeline_execution_id": data.get("pipelineExecutionId")}

    def _codepipeline_enable_stage_transition(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "pipeline_name", "stage_name", "transition_type")
        client = self._client("codepipeline", credentials)
        self._call(
            client.enable_stage_transition,
            pipelineName=params["pipeline_name"],
            stageName=params["stage_name"],
            transitionType=params["transition_type"],
        )
        return {"status": "enabled", "stage_name": params["stage_name"]}

    def _codepipeline_disable_stage_transition(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "pipeline_name", "stage_name", "transition_type", "reason")
        client = self._client("codepipeline", credentials)
        self._call(
            client.disable_stage_transition,
            pipelineName=params["pipeline_name"],
            stageName=params["stage_name"],
            transitionType=params["transition_type"],
            reason=params["reason"],
        )
        return {"status": "disabled", "stage_name": params["stage_name"]}

    # --- SES v2 (identities, sending, suppression) ---------------------------

    def _ses_get_account(self, params: dict, credentials: dict) -> dict:
        client = self._client("sesv2", credentials)
        data = self._call(client.get_account)
        quota = data.get("SendQuota") or {}
        return {
            "sending_enabled": data.get("SendingEnabled"),
            "production_access_enabled": data.get("ProductionAccessEnabled"),
            "enforcement_status": data.get("EnforcementStatus"),
            "max_24_hour_send": quota.get("Max24HourSend"),
            "max_send_rate": quota.get("MaxSendRate"),
            "sent_last_24_hours": quota.get("SentLast24Hours"),
            "suppressed_reasons": (data.get("SuppressionAttributes") or {}).get(
                "SuppressedReasons", []
            ),
        }

    def _ses_list_email_identities(self, params: dict, credentials: dict) -> dict:
        client = self._client("sesv2", credentials)
        kwargs = {}
        _set_bounded(kwargs, params, "page_size", "PageSize", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_email_identities, **kwargs)
        return {
            "identities": [
                {
                    "identity_name": i.get("IdentityName"),
                    "identity_type": i.get("IdentityType"),
                    "sending_enabled": i.get("SendingEnabled"),
                    "verification_status": i.get("VerificationStatus"),
                }
                for i in data.get("EmailIdentities", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ses_get_email_identity(self, params: dict, credentials: dict) -> dict:
        _require(params, "email_identity")
        client = self._client("sesv2", credentials)
        data = self._call(
            client.get_email_identity, EmailIdentity=params["email_identity"]
        )
        dkim = data.get("DkimAttributes") or {}
        return {
            "email_identity": params["email_identity"],
            "identity_type": data.get("IdentityType"),
            "verified_for_sending": data.get("VerifiedForSendingStatus"),
            "verification_status": data.get("VerificationStatus"),
            "feedback_forwarding": data.get("FeedbackForwardingStatus"),
            "configuration_set_name": data.get("ConfigurationSetName"),
            "dkim": {
                "signing_enabled": dkim.get("SigningEnabled"),
                "status": dkim.get("Status"),
                "signing_attributes_origin": dkim.get("SigningAttributesOrigin"),
                "tokens": dkim.get("Tokens", []),
            },
            "mail_from_domain": (data.get("MailFromAttributes") or {}).get(
                "MailFromDomain"
            ),
            "tags": _tag_dict(data.get("Tags")),
        }

    def _ses_create_email_identity(self, params: dict, credentials: dict) -> dict:
        _require(params, "email_identity")
        client = self._client("sesv2", credentials)
        kwargs = {"EmailIdentity": params["email_identity"]}
        _set_if(kwargs, params, "configuration_set_name", "ConfigurationSetName")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_email_identity, **kwargs)
        dkim = data.get("DkimAttributes") or {}
        return {
            "email_identity": params["email_identity"],
            "identity_type": data.get("IdentityType"),
            "verified_for_sending": data.get("VerifiedForSendingStatus"),
            "dkim_status": dkim.get("Status"),
            "dkim_tokens": dkim.get("Tokens", []),
        }

    def _ses_delete_email_identity(self, params: dict, credentials: dict) -> dict:
        _require(params, "email_identity")
        client = self._client("sesv2", credentials)
        self._call(client.delete_email_identity, EmailIdentity=params["email_identity"])
        return {"status": "deleted", "email_identity": params["email_identity"]}

    def _ses_send_email(self, params: dict, credentials: dict) -> dict:
        _require(params, "from_address", "subject")
        if not (params.get("to") or params.get("cc") or params.get("bcc")):
            raise ExecutionError(
                BAD_REQUEST, "at least one of to, cc or bcc is required"
            )
        if not (params.get("text_body") or params.get("html_body")):
            raise ExecutionError(BAD_REQUEST, "text_body or html_body is required")
        client = self._client("sesv2", credentials)
        destination = {}
        _set_if(destination, params, "to", "ToAddresses")
        _set_if(destination, params, "cc", "CcAddresses")
        _set_if(destination, params, "bcc", "BccAddresses")
        body = {}
        if params.get("text_body"):
            body["Text"] = {"Data": params["text_body"], "Charset": "UTF-8"}
        if params.get("html_body"):
            body["Html"] = {"Data": params["html_body"], "Charset": "UTF-8"}
        kwargs = {
            "FromEmailAddress": params["from_address"],
            "Destination": destination,
            "Content": {
                "Simple": {
                    "Subject": {"Data": params["subject"], "Charset": "UTF-8"},
                    "Body": body,
                }
            },
        }
        _set_if(kwargs, params, "reply_to", "ReplyToAddresses")
        _set_if(kwargs, params, "configuration_set_name", "ConfigurationSetName")
        data = self._call(client.send_email, **kwargs)
        return {"message_id": data.get("MessageId")}

    def _ses_list_configuration_sets(self, params: dict, credentials: dict) -> dict:
        client = self._client("sesv2", credentials)
        kwargs = {}
        _set_bounded(kwargs, params, "page_size", "PageSize", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_configuration_sets, **kwargs)
        return {
            "configuration_sets": data.get("ConfigurationSets", []),
            "next_token": data.get("NextToken"),
        }

    def _ses_list_suppressed_destinations(
        self, params: dict, credentials: dict
    ) -> dict:
        client = self._client("sesv2", credentials)
        kwargs = {}
        _set_if(kwargs, params, "reasons", "Reasons")
        _set_bounded(kwargs, params, "page_size", "PageSize", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_suppressed_destinations, **kwargs)
        return {
            "destinations": [
                {
                    "email_address": d.get("EmailAddress"),
                    "reason": d.get("Reason"),
                    "last_update_time": _isoformat(d.get("LastUpdateTime")),
                }
                for d in data.get("SuppressedDestinationSummaries", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _ses_put_suppressed_destination(self, params: dict, credentials: dict) -> dict:
        _require(params, "email_address", "reason")
        client = self._client("sesv2", credentials)
        self._call(
            client.put_suppressed_destination,
            EmailAddress=params["email_address"],
            Reason=params["reason"],
        )
        return {"status": "suppressed", "email_address": params["email_address"]}

    def _ses_delete_suppressed_destination(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "email_address")
        client = self._client("sesv2", credentials)
        self._call(
            client.delete_suppressed_destination, EmailAddress=params["email_address"]
        )
        return {"status": "unsuppressed", "email_address": params["email_address"]}

    # --- ElastiCache (clusters, replication groups, backups) -----------------

    def _elasticache_list_cache_clusters(self, params: dict, credentials: dict) -> dict:
        client = self._client("elasticache", credentials)
        kwargs = {}
        _set_if(kwargs, params, "cache_cluster_id", "CacheClusterId")
        if params.get("show_cache_node_info") is not None:
            kwargs["ShowCacheNodeInfo"] = bool(params["show_cache_node_info"])
        _set_bounded(kwargs, params, "max_records", "MaxRecords", 100)
        _set_if(kwargs, params, "marker", "Marker")
        data = self._call(client.describe_cache_clusters, **kwargs)
        return {
            "cache_clusters": [
                {
                    "cache_cluster_id": c.get("CacheClusterId"),
                    "status": c.get("CacheClusterStatus"),
                    "engine": c.get("Engine"),
                    "engine_version": c.get("EngineVersion"),
                    "cache_node_type": c.get("CacheNodeType"),
                    "num_cache_nodes": c.get("NumCacheNodes"),
                    "replication_group_id": c.get("ReplicationGroupId"),
                    "preferred_availability_zone": c.get("PreferredAvailabilityZone"),
                    "auth_token_enabled": c.get("AuthTokenEnabled"),
                    "transit_encryption_enabled": c.get("TransitEncryptionEnabled"),
                    "at_rest_encryption_enabled": c.get("AtRestEncryptionEnabled"),
                    "configuration_endpoint": c.get("ConfigurationEndpoint"),
                    "cache_nodes": [
                        {
                            "cache_node_id": n.get("CacheNodeId"),
                            "status": n.get("CacheNodeStatus"),
                            "endpoint": n.get("Endpoint"),
                        }
                        for n in c.get("CacheNodes", [])
                    ],
                    "created_at": _isoformat(c.get("CacheClusterCreateTime")),
                }
                for c in data.get("CacheClusters", [])
            ],
            "marker": data.get("Marker"),
        }

    def _elasticache_list_replication_groups(
        self, params: dict, credentials: dict
    ) -> dict:
        client = self._client("elasticache", credentials)
        kwargs = {}
        _set_if(kwargs, params, "replication_group_id", "ReplicationGroupId")
        _set_bounded(kwargs, params, "max_records", "MaxRecords", 100)
        _set_if(kwargs, params, "marker", "Marker")
        data = self._call(client.describe_replication_groups, **kwargs)
        return {
            "replication_groups": [
                {
                    "replication_group_id": g.get("ReplicationGroupId"),
                    "description": g.get("Description"),
                    "status": g.get("Status"),
                    "engine": g.get("Engine"),
                    "cache_node_type": g.get("CacheNodeType"),
                    "cluster_enabled": g.get("ClusterEnabled"),
                    "multi_az": g.get("MultiAZ"),
                    "automatic_failover": g.get("AutomaticFailover"),
                    "member_clusters": g.get("MemberClusters", []),
                    "configuration_endpoint": g.get("ConfigurationEndpoint"),
                    "node_groups": [
                        {
                            "node_group_id": n.get("NodeGroupId"),
                            "status": n.get("Status"),
                            "primary_endpoint": n.get("PrimaryEndpoint"),
                            "reader_endpoint": n.get("ReaderEndpoint"),
                        }
                        for n in g.get("NodeGroups", [])
                    ],
                    "auth_token_enabled": g.get("AuthTokenEnabled"),
                    "snapshot_retention_limit": g.get("SnapshotRetentionLimit"),
                }
                for g in data.get("ReplicationGroups", [])
            ],
            "marker": data.get("Marker"),
        }

    def _elasticache_list_snapshots(self, params: dict, credentials: dict) -> dict:
        client = self._client("elasticache", credentials)
        kwargs = {}
        _set_if(kwargs, params, "replication_group_id", "ReplicationGroupId")
        _set_if(kwargs, params, "cache_cluster_id", "CacheClusterId")
        _set_if(kwargs, params, "snapshot_name", "SnapshotName")
        _set_if(kwargs, params, "snapshot_source", "SnapshotSource")
        _set_bounded(kwargs, params, "max_records", "MaxRecords", 50)
        _set_if(kwargs, params, "marker", "Marker")
        data = self._call(client.describe_snapshots, **kwargs)
        return {
            "snapshots": [_elasticache_snapshot(s) for s in data.get("Snapshots", [])],
            "marker": data.get("Marker"),
        }

    def _elasticache_create_snapshot(self, params: dict, credentials: dict) -> dict:
        _require(params, "snapshot_name")
        has_rg = bool(params.get("replication_group_id"))
        if has_rg == bool(params.get("cache_cluster_id")):
            raise ExecutionError(
                BAD_REQUEST,
                "send exactly one of replication_group_id or cache_cluster_id",
            )
        client = self._client("elasticache", credentials)
        kwargs = {"SnapshotName": params["snapshot_name"]}
        _set_if(kwargs, params, "replication_group_id", "ReplicationGroupId")
        _set_if(kwargs, params, "cache_cluster_id", "CacheClusterId")
        _set_if(kwargs, params, "kms_key_id", "KmsKeyId")
        data = self._call(client.create_snapshot, **kwargs)
        return {"snapshot": _elasticache_snapshot(data.get("Snapshot", {}))}

    def _elasticache_delete_snapshot(self, params: dict, credentials: dict) -> dict:
        _require(params, "snapshot_name")
        client = self._client("elasticache", credentials)
        data = self._call(client.delete_snapshot, SnapshotName=params["snapshot_name"])
        return {"snapshot": _elasticache_snapshot(data.get("Snapshot", {}))}

    def _elasticache_reboot_cache_cluster(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "cache_cluster_id", "cache_node_ids")
        client = self._client("elasticache", credentials)
        data = self._call(
            client.reboot_cache_cluster,
            CacheClusterId=params["cache_cluster_id"],
            CacheNodeIdsToReboot=params["cache_node_ids"],
        )
        return {
            "cache_cluster_id": params["cache_cluster_id"],
            "status": (data.get("CacheCluster") or {}).get("CacheClusterStatus"),
        }

    def _elasticache_test_failover(self, params: dict, credentials: dict) -> dict:
        _require(params, "replication_group_id", "node_group_id")
        client = self._client("elasticache", credentials)
        data = self._call(
            client.test_failover,
            ReplicationGroupId=params["replication_group_id"],
            NodeGroupId=params["node_group_id"],
        )
        return {
            "replication_group_id": params["replication_group_id"],
            "status": (data.get("ReplicationGroup") or {}).get("Status"),
        }

    def _elasticache_list_events(self, params: dict, credentials: dict) -> dict:
        client = self._client("elasticache", credentials)
        kwargs = {}
        _set_if(kwargs, params, "source_identifier", "SourceIdentifier")
        _set_if(kwargs, params, "source_type", "SourceType")
        _set_if(kwargs, params, "duration", "Duration", int)
        _set_bounded(kwargs, params, "max_records", "MaxRecords", 100)
        _set_if(kwargs, params, "marker", "Marker")
        data = self._call(client.describe_events, **kwargs)
        return {
            "events": [
                {
                    "source_identifier": e.get("SourceIdentifier"),
                    "source_type": e.get("SourceType"),
                    "message": e.get("Message"),
                    "date": _isoformat(e.get("Date")),
                }
                for e in data.get("Events", [])
            ],
            "marker": data.get("Marker"),
        }

    # --- API Gateway v2 (HTTP and WebSocket APIs) ----------------------------

    def _apigw_page(self, params: dict, credentials: dict, method: str, shape) -> dict:
        client = self._client("apigatewayv2", credentials)
        kwargs = {}
        if method != "get_apis":
            _require(params, "api_id")
            kwargs["ApiId"] = params["api_id"]
        if params.get("max_results"):
            kwargs["MaxResults"] = str(min(int(params["max_results"]), 500))
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(getattr(client, method), **kwargs)
        return {
            "items": [shape(i) for i in data.get("Items", [])],
            "next_token": data.get("NextToken"),
        }

    def _apigw_list_apis(self, params: dict, credentials: dict) -> dict:
        return self._apigw_page(params, credentials, "get_apis", _apigw_api)

    def _apigw_get_api(self, params: dict, credentials: dict) -> dict:
        _require(params, "api_id")
        client = self._client("apigatewayv2", credentials)
        data = self._call(client.get_api, ApiId=params["api_id"])
        return {"api": _apigw_api(data)}

    def _apigw_list_stages(self, params: dict, credentials: dict) -> dict:
        return self._apigw_page(
            params,
            credentials,
            "get_stages",
            lambda s: {
                "stage_name": s.get("StageName"),
                "deployment_id": s.get("DeploymentId"),
                "auto_deploy": s.get("AutoDeploy"),
                "description": s.get("Description"),
                "last_updated_date": _isoformat(s.get("LastUpdatedDate")),
                # Stage variables often hold backend keys; expose names only.
                "stage_variable_names": sorted((s.get("StageVariables") or {}).keys()),
                "default_route_settings": s.get("DefaultRouteSettings"),
                "tags": s.get("Tags", {}),
            },
        )

    def _apigw_list_routes(self, params: dict, credentials: dict) -> dict:
        return self._apigw_page(
            params,
            credentials,
            "get_routes",
            lambda r: {
                "route_id": r.get("RouteId"),
                "route_key": r.get("RouteKey"),
                "target": r.get("Target"),
                "authorization_type": r.get("AuthorizationType"),
                "authorizer_id": r.get("AuthorizerId"),
                "api_key_required": r.get("ApiKeyRequired"),
            },
        )

    def _apigw_list_integrations(self, params: dict, credentials: dict) -> dict:
        return self._apigw_page(
            params,
            credentials,
            "get_integrations",
            lambda i: {
                "integration_id": i.get("IntegrationId"),
                "integration_type": i.get("IntegrationType"),
                "integration_uri": i.get("IntegrationUri"),
                "integration_method": i.get("IntegrationMethod"),
                "connection_type": i.get("ConnectionType"),
                "payload_format_version": i.get("PayloadFormatVersion"),
                "timeout_in_millis": i.get("TimeoutInMillis"),
            },
        )

    def _apigw_list_deployments(self, params: dict, credentials: dict) -> dict:
        return self._apigw_page(
            params, credentials, "get_deployments", _apigw_deployment
        )

    def _apigw_create_deployment(self, params: dict, credentials: dict) -> dict:
        _require(params, "api_id")
        client = self._client("apigatewayv2", credentials)
        kwargs = {"ApiId": params["api_id"]}
        _set_if(kwargs, params, "stage_name", "StageName")
        _set_if(kwargs, params, "description", "Description")
        data = self._call(client.create_deployment, **kwargs)
        return {"deployment": _apigw_deployment(data)}

    def _apigw_delete_api(self, params: dict, credentials: dict) -> dict:
        _require(params, "api_id")
        client = self._client("apigatewayv2", credentials)
        self._call(client.delete_api, ApiId=params["api_id"])
        return {"status": "deleted", "api_id": params["api_id"]}

    # --- AWS Backup (vaults, plans, jobs) ------------------------------------

    def _backup_list_backup_vaults(self, params: dict, credentials: dict) -> dict:
        client = self._client("backup", credentials)
        kwargs = {}
        _set_bounded(kwargs, params, "max_results", "MaxResults", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_backup_vaults, **kwargs)
        return {
            "backup_vaults": [
                {
                    "backup_vault_name": v.get("BackupVaultName"),
                    "backup_vault_arn": v.get("BackupVaultArn"),
                    "vault_type": v.get("VaultType"),
                    "encryption_key_arn": v.get("EncryptionKeyArn"),
                    "number_of_recovery_points": v.get("NumberOfRecoveryPoints"),
                    "locked": v.get("Locked"),
                    "created_at": _isoformat(v.get("CreationDate")),
                }
                for v in data.get("BackupVaultList", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _backup_list_backup_plans(self, params: dict, credentials: dict) -> dict:
        client = self._client("backup", credentials)
        kwargs = {}
        if params.get("include_deleted") is not None:
            kwargs["IncludeDeleted"] = bool(params["include_deleted"])
        _set_bounded(kwargs, params, "max_results", "MaxResults", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_backup_plans, **kwargs)
        return {
            "backup_plans": [
                {
                    "backup_plan_id": p.get("BackupPlanId"),
                    "backup_plan_name": p.get("BackupPlanName"),
                    "backup_plan_arn": p.get("BackupPlanArn"),
                    "version_id": p.get("VersionId"),
                    "last_execution_date": _isoformat(p.get("LastExecutionDate")),
                    "created_at": _isoformat(p.get("CreationDate")),
                    "deleted_at": _isoformat(p.get("DeletionDate")),
                }
                for p in data.get("BackupPlansList", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _backup_list_backup_jobs(self, params: dict, credentials: dict) -> dict:
        client = self._client("backup", credentials)
        kwargs = {}
        _set_if(kwargs, params, "by_state", "ByState")
        _set_if(kwargs, params, "by_resource_arn", "ByResourceArn")
        _set_if(kwargs, params, "by_backup_vault_name", "ByBackupVaultName")
        _set_if(kwargs, params, "by_created_after", "ByCreatedAfter")
        _set_bounded(kwargs, params, "max_results", "MaxResults", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_backup_jobs, **kwargs)
        return {
            "backup_jobs": [_backup_job(j) for j in data.get("BackupJobs", [])],
            "next_token": data.get("NextToken"),
        }

    def _backup_describe_backup_job(self, params: dict, credentials: dict) -> dict:
        _require(params, "backup_job_id")
        client = self._client("backup", credentials)
        data = self._call(
            client.describe_backup_job, BackupJobId=params["backup_job_id"]
        )
        return {"backup_job": _backup_job(data)}

    def _backup_start_backup_job(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "backup_vault_name",
            "resource_arn",
            "iam_role_arn",
            "idempotency_token",
        )
        client = self._client("backup", credentials)
        kwargs = {
            "BackupVaultName": params["backup_vault_name"],
            "ResourceArn": params["resource_arn"],
            "IamRoleArn": params["iam_role_arn"],
            "IdempotencyToken": params["idempotency_token"],
        }
        if params.get("delete_after_days"):
            kwargs["Lifecycle"] = {"DeleteAfterDays": int(params["delete_after_days"])}
        data = self._call(client.start_backup_job, **kwargs)
        return {
            "backup_job_id": data.get("BackupJobId"),
            "recovery_point_arn": data.get("RecoveryPointArn"),
            "created_at": _isoformat(data.get("CreationDate")),
        }

    def _backup_stop_backup_job(self, params: dict, credentials: dict) -> dict:
        _require(params, "backup_job_id")
        client = self._client("backup", credentials)
        self._call(client.stop_backup_job, BackupJobId=params["backup_job_id"])
        return {"status": "aborting", "backup_job_id": params["backup_job_id"]}

    def _backup_list_recovery_points_by_backup_vault(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "backup_vault_name")
        client = self._client("backup", credentials)
        kwargs = {"BackupVaultName": params["backup_vault_name"]}
        _set_if(kwargs, params, "by_resource_arn", "ByResourceArn")
        _set_bounded(kwargs, params, "max_results", "MaxResults", 1000)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.list_recovery_points_by_backup_vault, **kwargs)
        return {
            "recovery_points": [
                {
                    "recovery_point_arn": r.get("RecoveryPointArn"),
                    "resource_arn": r.get("ResourceArn"),
                    "resource_type": r.get("ResourceType"),
                    "status": r.get("Status"),
                    "backup_size_in_bytes": r.get("BackupSizeInBytes"),
                    "created_at": _isoformat(r.get("CreationDate")),
                    "completed_at": _isoformat(r.get("CompletionDate")),
                    "is_encrypted": r.get("IsEncrypted"),
                }
                for r in data.get("RecoveryPoints", [])
            ],
            "next_token": data.get("NextToken"),
        }

    # --- EFS (file systems) --------------------------------------------------

    def _efs_list_file_systems(self, params: dict, credentials: dict) -> dict:
        client = self._client("efs", credentials)
        kwargs = {}
        _set_if(kwargs, params, "file_system_id", "FileSystemId")
        _set_bounded(kwargs, params, "max_items", "MaxItems", 100)
        _set_if(kwargs, params, "marker", "Marker")
        data = self._call(client.describe_file_systems, **kwargs)
        return {
            "file_systems": [_efs_file_system(f) for f in data.get("FileSystems", [])],
            "marker": data.get("NextMarker"),
        }

    def _efs_list_mount_targets(self, params: dict, credentials: dict) -> dict:
        _require(params, "file_system_id")
        client = self._client("efs", credentials)
        kwargs = {"FileSystemId": params["file_system_id"]}
        _set_bounded(kwargs, params, "max_items", "MaxItems", 100)
        _set_if(kwargs, params, "marker", "Marker")
        data = self._call(client.describe_mount_targets, **kwargs)
        return {
            "mount_targets": [
                {
                    "mount_target_id": m.get("MountTargetId"),
                    "subnet_id": m.get("SubnetId"),
                    "vpc_id": m.get("VpcId"),
                    "ip_address": m.get("IpAddress"),
                    "availability_zone_name": m.get("AvailabilityZoneName"),
                    "lifecycle_state": m.get("LifeCycleState"),
                    "network_interface_id": m.get("NetworkInterfaceId"),
                }
                for m in data.get("MountTargets", [])
            ],
            "marker": data.get("NextMarker"),
        }

    def _efs_list_access_points(self, params: dict, credentials: dict) -> dict:
        _require(params, "file_system_id")
        client = self._client("efs", credentials)
        kwargs = {"FileSystemId": params["file_system_id"]}
        _set_bounded(kwargs, params, "max_results", "MaxResults", 100)
        _set_if(kwargs, params, "next_token", "NextToken")
        data = self._call(client.describe_access_points, **kwargs)
        return {
            "access_points": [
                {
                    "access_point_id": a.get("AccessPointId"),
                    "access_point_arn": a.get("AccessPointArn"),
                    "name": a.get("Name"),
                    "posix_user": a.get("PosixUser"),
                    "root_directory": (a.get("RootDirectory") or {}).get("Path"),
                    "lifecycle_state": a.get("LifeCycleState"),
                }
                for a in data.get("AccessPoints", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _efs_create_file_system(self, params: dict, credentials: dict) -> dict:
        _require(params, "creation_token")
        if params.get("throughput_mode") == "provisioned":
            _require(params, "provisioned_throughput_in_mibps")
        client = self._client("efs", credentials)
        kwargs = {"CreationToken": params["creation_token"]}
        _set_if(kwargs, params, "performance_mode", "PerformanceMode")
        _set_if(kwargs, params, "throughput_mode", "ThroughputMode")
        _set_if(
            kwargs,
            params,
            "provisioned_throughput_in_mibps",
            "ProvisionedThroughputInMibps",
            float,
        )
        if params.get("encrypted") is not None:
            kwargs["Encrypted"] = bool(params["encrypted"])
        _set_if(kwargs, params, "kms_key_id", "KmsKeyId")
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        data = self._call(client.create_file_system, **kwargs)
        return {"file_system": _efs_file_system(data)}

    def _efs_delete_file_system(self, params: dict, credentials: dict) -> dict:
        _require(params, "file_system_id")
        client = self._client("efs", credentials)
        self._call(client.delete_file_system, FileSystemId=params["file_system_id"])
        return {"status": "deleting", "file_system_id": params["file_system_id"]}

    # --- SQS, Lambda and IAM additions ---------------------------------------

    def _sqs_set_queue_attributes(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url", "attributes")
        client = self._client("sqs", credentials)
        attributes = {str(k): _json_text(v) for k, v in params["attributes"].items()}
        self._call(
            client.set_queue_attributes,
            QueueUrl=params["queue_url"],
            Attributes=attributes,
        )
        return {
            "status": "updated",
            "queue_url": params["queue_url"],
            "attribute_names": sorted(attributes),
        }

    def _lambda_add_permission(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name", "statement_id", "principal")
        client = self._client("lambda", credentials)
        kwargs = {
            "FunctionName": params["function_name"],
            "StatementId": params["statement_id"],
            "Action": params.get("action") or "lambda:InvokeFunction",
            "Principal": params["principal"],
        }
        _set_if(kwargs, params, "source_arn", "SourceArn")
        _set_if(kwargs, params, "source_account", "SourceAccount")
        _set_if(kwargs, params, "qualifier", "Qualifier")
        _set_if(kwargs, params, "function_url_auth_type", "FunctionUrlAuthType")
        data = self._call(client.add_permission, **kwargs)
        return {"statement": _json_or_raw(data.get("Statement"))}

    def _lambda_remove_permission(self, params: dict, credentials: dict) -> dict:
        _require(params, "function_name", "statement_id")
        client = self._client("lambda", credentials)
        kwargs = {
            "FunctionName": params["function_name"],
            "StatementId": params["statement_id"],
        }
        _set_if(kwargs, params, "qualifier", "Qualifier")
        self._call(client.remove_permission, **kwargs)
        return {"status": "removed", "statement_id": params["statement_id"]}

    def _iam_get_role_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name", "policy_name")
        client = self._client("iam", credentials)
        data = self._call(
            client.get_role_policy,
            RoleName=params["role_name"],
            PolicyName=params["policy_name"],
        )
        return {
            "role_name": data.get("RoleName", params["role_name"]),
            "policy_name": data.get("PolicyName", params["policy_name"]),
            "policy_document": _policy_document(data.get("PolicyDocument")),
        }

    def _iam_put_role_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name", "policy_name", "policy_document")
        client = self._client("iam", credentials)
        self._call(
            client.put_role_policy,
            RoleName=params["role_name"],
            PolicyName=params["policy_name"],
            PolicyDocument=_json_text(params["policy_document"]),
        )
        return {
            "status": "saved",
            "role_name": params["role_name"],
            "policy_name": params["policy_name"],
        }

    def _iam_delete_role_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "role_name", "policy_name")
        client = self._client("iam", credentials)
        self._call(
            client.delete_role_policy,
            RoleName=params["role_name"],
            PolicyName=params["policy_name"],
        )
        return {
            "status": "deleted",
            "role_name": params["role_name"],
            "policy_name": params["policy_name"],
        }

    # --- Deploy and batch data operations ------------------------------------

    def _ecs_register_task_definition(self, params: dict, credentials: dict) -> dict:
        _require(params, "family", "container_definitions")
        kwargs = {
            "family": params["family"],
            "containerDefinitions": params["container_definitions"],
        }
        _set_if(kwargs, params, "cpu", "cpu", str)
        _set_if(kwargs, params, "memory", "memory", str)
        _set_if(kwargs, params, "network_mode", "networkMode")
        _set_if(kwargs, params, "requires_compatibilities", "requiresCompatibilities")
        _set_if(kwargs, params, "task_role_arn", "taskRoleArn")
        _set_if(kwargs, params, "execution_role_arn", "executionRoleArn")
        if params.get("tags"):
            kwargs["tags"] = [
                {"key": str(k), "value": str(v)} for k, v in params["tags"].items()
            ]
        client = self._client("ecs", credentials)
        data = self._call(client.register_task_definition, **kwargs)
        return {
            "status": "registered",
            "task_definition": _ecs_task_definition(data.get("taskDefinition", {})),
        }

    def _cfn_create_change_set(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name", "change_set_name")
        kwargs = {
            "StackName": params["stack_name"],
            "ChangeSetName": params["change_set_name"],
        }
        if params.get("use_previous_template"):
            kwargs["UsePreviousTemplate"] = True
        else:
            self._cfn_template_kwargs(params, kwargs)
            if "TemplateBody" not in kwargs and "TemplateURL" not in kwargs:
                raise ExecutionError(
                    BAD_REQUEST,
                    "template_body, template_url, or use_previous_template is required",
                )
        _set_if(kwargs, params, "change_set_type", "ChangeSetType")
        _set_if(kwargs, params, "description", "Description")
        _set_if(kwargs, params, "client_token", "ClientToken")
        client = self._client("cloudformation", credentials)
        data = self._call(
            client.create_change_set, **self._cfn_change_kwargs(params, kwargs)
        )
        return {
            "status": "accepted",
            "change_set_id": data.get("Id"),
            "stack_id": data.get("StackId"),
        }

    def _cfn_list_change_sets(self, params: dict, credentials: dict) -> dict:
        _require(params, "stack_name")
        kwargs = {"StackName": params["stack_name"]}
        _set_if(kwargs, params, "next_token", "NextToken")
        client = self._client("cloudformation", credentials)
        data = self._call(client.list_change_sets, **kwargs)
        return {
            "change_sets": [
                {
                    "change_set_name": c.get("ChangeSetName"),
                    "change_set_id": c.get("ChangeSetId"),
                    "status": c.get("Status"),
                    "execution_status": c.get("ExecutionStatus"),
                    "status_reason": c.get("StatusReason"),
                    "description": c.get("Description"),
                    "creation_time": _isoformat(c.get("CreationTime")),
                }
                for c in data.get("Summaries", [])
            ],
            "next_token": data.get("NextToken"),
        }

    def _cfn_describe_change_set(self, params: dict, credentials: dict) -> dict:
        _require(params, "change_set_name")
        kwargs = {"ChangeSetName": params["change_set_name"]}
        _set_if(kwargs, params, "stack_name", "StackName")
        _set_if(kwargs, params, "next_token", "NextToken")
        client = self._client("cloudformation", credentials)
        data = self._call(client.describe_change_set, **kwargs)
        changes = []
        for change in data.get("Changes", []):
            rc = change.get("ResourceChange") or {}
            changes.append(
                {
                    "action": rc.get("Action"),
                    "logical_resource_id": rc.get("LogicalResourceId"),
                    "physical_resource_id": rc.get("PhysicalResourceId"),
                    "resource_type": rc.get("ResourceType"),
                    "replacement": rc.get("Replacement"),
                    "scope": rc.get("Scope", []),
                }
            )
        return {
            "change_set_name": data.get("ChangeSetName"),
            "change_set_id": data.get("ChangeSetId"),
            "stack_id": data.get("StackId"),
            "status": data.get("Status"),
            "execution_status": data.get("ExecutionStatus"),
            "status_reason": data.get("StatusReason"),
            "changes": changes,
            "next_token": data.get("NextToken"),
        }

    def _cfn_execute_change_set(self, params: dict, credentials: dict) -> dict:
        _require(params, "change_set_name", "client_request_token")
        kwargs = {
            "ChangeSetName": params["change_set_name"],
            "ClientRequestToken": params["client_request_token"],
        }
        _set_if(kwargs, params, "stack_name", "StackName")
        client = self._client("cloudformation", credentials)
        self._call(client.execute_change_set, **kwargs)
        return {"status": "accepted", "change_set_name": params["change_set_name"]}

    def _cfn_delete_change_set(self, params: dict, credentials: dict) -> dict:
        _require(params, "change_set_name")
        kwargs = {"ChangeSetName": params["change_set_name"]}
        _set_if(kwargs, params, "stack_name", "StackName")
        client = self._client("cloudformation", credentials)
        self._call(client.delete_change_set, **kwargs)
        return {"status": "deleted", "change_set_name": params["change_set_name"]}

    def _rds_create_db_instance(self, params: dict, credentials: dict) -> dict:
        _require(params, "db_instance_identifier", "db_instance_class", "engine")
        kwargs = {
            "DBInstanceIdentifier": params["db_instance_identifier"],
            "DBInstanceClass": params["db_instance_class"],
            "Engine": params["engine"],
        }
        if params.get("master_username"):
            kwargs["MasterUsername"] = params["master_username"]
            kwargs["ManageMasterUserPassword"] = True
        for name, key, cast in (
            ("engine_version", "EngineVersion", None),
            ("allocated_storage", "AllocatedStorage", int),
            ("storage_type", "StorageType", None),
            ("db_name", "DBName", None),
            ("db_cluster_identifier", "DBClusterIdentifier", None),
            ("db_subnet_group_name", "DBSubnetGroupName", None),
            ("vpc_security_group_ids", "VpcSecurityGroupIds", None),
        ):
            _set_if(kwargs, params, name, key, cast)
        if params.get("backup_retention_period") is not None:
            kwargs["BackupRetentionPeriod"] = int(params["backup_retention_period"])
        for name, key in (
            ("multi_az", "MultiAZ"),
            ("publicly_accessible", "PubliclyAccessible"),
            ("storage_encrypted", "StorageEncrypted"),
            ("deletion_protection", "DeletionProtection"),
        ):
            if params.get(name) is not None:
                kwargs[key] = bool(params[name])
        if params.get("tags"):
            kwargs["Tags"] = _tag_list(params["tags"])
        client = self._client("rds", credentials)
        data = self._call(client.create_db_instance, **kwargs)
        instance = data.get("DBInstance", {})
        return {
            "status": "accepted",
            "db_instance": _rds_instance_summary(instance),
            "master_user_secret_arn": (instance.get("MasterUserSecret") or {}).get(
                "SecretArn"
            ),
        }

    def _ddb_batch_get_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "request_items")
        keys = sum(len(v.get("Keys", [])) for v in params["request_items"].values())
        if keys > 100:
            raise ExecutionError(BAD_REQUEST, "request_items accepts at most 100 keys")
        client = self._client("dynamodb", credentials)
        data = self._call(client.batch_get_item, RequestItems=params["request_items"])
        return {
            "responses": data.get("Responses", {}),
            "unprocessed_keys": data.get("UnprocessedKeys", {}),
        }

    def _ddb_batch_write_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "request_items")
        writes = sum(len(v) for v in params["request_items"].values())
        if writes > 25:
            raise ExecutionError(
                BAD_REQUEST, "request_items accepts at most 25 write requests"
            )
        client = self._client("dynamodb", credentials)
        data = self._call(client.batch_write_item, RequestItems=params["request_items"])
        return {
            "status": "written",
            "unprocessed_items": data.get("UnprocessedItems", {}),
        }

    def _ddb_transact_write_items(self, params: dict, credentials: dict) -> dict:
        _require(params, "transact_items")
        if len(params["transact_items"]) > 100:
            raise ExecutionError(
                BAD_REQUEST, "transact_items accepts at most 100 actions"
            )
        kwargs = {"TransactItems": params["transact_items"]}
        _set_if(kwargs, params, "client_request_token", "ClientRequestToken")
        client = self._client("dynamodb", credentials)
        self._call(client.transact_write_items, **kwargs)
        return {"status": "committed", "count": len(params["transact_items"])}

    def _sqs_send_message_batch(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url", "entries")
        if len(params["entries"]) > 10:
            raise ExecutionError(BAD_REQUEST, "entries accepts at most 10 messages")
        entries = []
        for entry in params["entries"]:
            _require(entry, "id", "message_body")
            item = {"Id": entry["id"], "MessageBody": entry["message_body"]}
            _set_if(item, entry, "delay_seconds", "DelaySeconds", int)
            _set_if(item, entry, "message_attributes", "MessageAttributes")
            _set_if(item, entry, "message_group_id", "MessageGroupId")
            _set_if(item, entry, "message_deduplication_id", "MessageDeduplicationId")
            entries.append(item)
        client = self._client("sqs", credentials)
        data = self._call(
            client.send_message_batch, QueueUrl=params["queue_url"], Entries=entries
        )
        return {
            "successful": [
                {
                    "id": s.get("Id"),
                    "message_id": s.get("MessageId"),
                    "sequence_number": s.get("SequenceNumber"),
                }
                for s in data.get("Successful", [])
            ],
            "failed": [_sqs_batch_failure(f) for f in data.get("Failed", [])],
        }

    def _sqs_delete_message_batch(self, params: dict, credentials: dict) -> dict:
        _require(params, "queue_url", "entries")
        if len(params["entries"]) > 10:
            raise ExecutionError(BAD_REQUEST, "entries accepts at most 10 messages")
        entries = []
        for entry in params["entries"]:
            _require(entry, "id", "receipt_handle")
            entries.append(
                {"Id": entry["id"], "ReceiptHandle": entry["receipt_handle"]}
            )
        client = self._client("sqs", credentials)
        data = self._call(
            client.delete_message_batch, QueueUrl=params["queue_url"], Entries=entries
        )
        return {
            "deleted": [s.get("Id") for s in data.get("Successful", [])],
            "failed": [_sqs_batch_failure(f) for f in data.get("Failed", [])],
        }

    def _logs_create_log_stream(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_name", "log_stream_name")
        client = self._client("logs", credentials)
        self._call(
            client.create_log_stream,
            logGroupName=params["log_group_name"],
            logStreamName=params["log_stream_name"],
        )
        return {
            "status": "created",
            "log_group_name": params["log_group_name"],
            "log_stream_name": params["log_stream_name"],
        }

    def _logs_put_log_events(self, params: dict, credentials: dict) -> dict:
        _require(params, "log_group_name", "log_stream_name", "events")
        if len(params["events"]) > 10000:
            raise ExecutionError(BAD_REQUEST, "events accepts at most 10000 entries")
        for event in params["events"]:
            _require(event, "timestamp", "message")
        events = sorted(
            (
                {"timestamp": int(e["timestamp"]), "message": str(e["message"])}
                for e in params["events"]
            ),
            key=lambda e: e["timestamp"],
        )
        client = self._client("logs", credentials)
        data = self._call(
            client.put_log_events,
            logGroupName=params["log_group_name"],
            logStreamName=params["log_stream_name"],
            logEvents=events,
        )
        rejected = data.get("rejectedLogEventsInfo") or {}
        return {
            "status": "written",
            "count": len(events),
            "too_new_start_index": rejected.get("tooNewLogEventStartIndex"),
            "too_old_end_index": rejected.get("tooOldLogEventEndIndex"),
            "expired_end_index": rejected.get("expiredLogEventEndIndex"),
        }


# --- helpers -----------------------------------------------------------------


def _require(params: dict, *names: str) -> None:
    if all(params.get(n) not in (None, "", [], {}) for n in names):
        return
    if len(names) == 1:
        raise ExecutionError(BAD_REQUEST, f"{names[0]} is required")
    if len(names) == 2:
        raise ExecutionError(BAD_REQUEST, f"{names[0]} and {names[1]} are required")
    joined = ", ".join(names[:-1]) + f", and {names[-1]}"
    raise ExecutionError(BAD_REQUEST, f"{joined} are required")


def _set_if(kwargs: dict, params: dict, name: str, key: str, cast=None) -> None:
    value = params.get(name)
    if value is None or value == "":
        return
    kwargs[key] = cast(value) if cast else value


def _set_bounded(kwargs: dict, params: dict, name: str, key: str, maximum: int) -> None:
    if params.get(name):
        kwargs[key] = min(int(params[name]), maximum)


def _tag_list(tags: dict) -> list[dict]:
    return [{"Key": str(k), "Value": str(v)} for k, v in tags.items()]


def _tag_dict(tags: list | None) -> dict:
    return {t["Key"]: t.get("Value") for t in tags or [] if "Key" in t}


def _isoformat(value) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _ec2_instance_summary(inst: dict) -> dict:
    return {
        "instance_id": inst.get("InstanceId"),
        "instance_type": inst.get("InstanceType"),
        "state": inst.get("State", {}).get("Name"),
        "private_ip": inst.get("PrivateIpAddress"),
        "public_ip": inst.get("PublicIpAddress"),
        "availability_zone": inst.get("Placement", {}).get("AvailabilityZone"),
        "launch_time": _isoformat(inst.get("LaunchTime")),
        "image_id": inst.get("ImageId"),
        "vpc_id": inst.get("VpcId"),
        "subnet_id": inst.get("SubnetId"),
        "tags": {t["Key"]: t["Value"] for t in inst.get("Tags", []) if "Key" in t},
    }


def _lambda_summary(cfg: dict) -> dict:
    return {
        "function_name": cfg.get("FunctionName"),
        "function_arn": cfg.get("FunctionArn"),
        "runtime": cfg.get("Runtime"),
        "role": cfg.get("Role"),
        "handler": cfg.get("Handler"),
        "code_size": cfg.get("CodeSize"),
        "memory_size": cfg.get("MemorySize"),
        "timeout": cfg.get("Timeout"),
        "last_modified": cfg.get("LastModified"),
        "version": cfg.get("Version"),
    }


def _json_text(value) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value)


def _json_or_raw(value):
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except ValueError:
        return value


_EC2_KEYS = {
    "describe_images": "Images",
    "describe_vpcs": "Vpcs",
    "describe_subnets": "Subnets",
    "describe_key_pairs": "KeyPairs",
    "describe_snapshots": "Snapshots",
    "describe_addresses": "Addresses",
    "describe_availability_zones": "AvailabilityZones",
    "describe_route_tables": "RouteTables",
    "describe_internet_gateways": "InternetGateways",
    "describe_nat_gateways": "NatGateways",
    "describe_network_interfaces": "NetworkInterfaces",
    "describe_launch_templates": "LaunchTemplates",
    "describe_instance_status": "InstanceStatuses",
    "describe_instance_types": "InstanceTypes",
}


def _ec2_image_summary(img: dict) -> dict:
    return {
        "image_id": img.get("ImageId"),
        "name": img.get("Name"),
        "description": img.get("Description"),
        "state": img.get("State"),
        "owner_id": img.get("OwnerId"),
        "architecture": img.get("Architecture"),
        "platform": img.get("PlatformDetails"),
        "root_device_type": img.get("RootDeviceType"),
        "public": img.get("Public"),
        "creation_date": img.get("CreationDate"),
        "tags": _tag_dict(img.get("Tags")),
    }


def _ec2_attachment(data: dict) -> dict:
    return {
        "volume_id": data.get("VolumeId"),
        "instance_id": data.get("InstanceId"),
        "device": data.get("Device"),
        "state": data.get("State"),
        "attach_time": _isoformat(data.get("AttachTime")),
    }


def _lambda_detail(cfg: dict) -> dict:
    detail = _lambda_summary(cfg)
    detail.update(
        {
            "description": cfg.get("Description"),
            "state": cfg.get("State"),
            "last_update_status": cfg.get("LastUpdateStatus"),
            "package_type": cfg.get("PackageType"),
            "architectures": cfg.get("Architectures", []),
            "layers": [layer.get("Arn") for layer in cfg.get("Layers", [])],
            # Environment variable values often hold secrets; expose names only.
            "environment_variable_names": sorted(
                (cfg.get("Environment") or {}).get("Variables", {}).keys()
            ),
        }
    )
    return detail


def _lambda_alias(alias: dict) -> dict:
    return {
        "name": alias.get("Name"),
        "alias_arn": alias.get("AliasArn"),
        "function_version": alias.get("FunctionVersion"),
        "description": alias.get("Description"),
        "routing_config": alias.get("RoutingConfig"),
    }


def _policy_document(value):
    if isinstance(value, str):
        from urllib.parse import unquote

        return _json_or_raw(unquote(value))
    return value


def _iam_group(g: dict) -> dict:
    return {
        "group_name": g.get("GroupName"),
        "group_id": g.get("GroupId"),
        "arn": g.get("Arn"),
        "path": g.get("Path"),
        "create_date": _isoformat(g.get("CreateDate")),
    }


def _iam_policy(p: dict) -> dict:
    return {
        "policy_name": p.get("PolicyName"),
        "policy_id": p.get("PolicyId"),
        "arn": p.get("Arn"),
        "path": p.get("Path"),
        "default_version_id": p.get("DefaultVersionId"),
        "attachment_count": p.get("AttachmentCount"),
        "is_attachable": p.get("IsAttachable"),
        "description": p.get("Description"),
        "create_date": _isoformat(p.get("CreateDate")),
        "update_date": _isoformat(p.get("UpdateDate")),
    }


def _iam_attached(p: dict) -> dict:
    return {"policy_name": p.get("PolicyName"), "policy_arn": p.get("PolicyArn")}


def _rds_instance_summary(d: dict) -> dict:
    return {
        "db_instance_identifier": d.get("DBInstanceIdentifier"),
        "db_instance_class": d.get("DBInstanceClass"),
        "engine": d.get("Engine"),
        "status": d.get("DBInstanceStatus"),
        "multi_az": d.get("MultiAZ"),
        "allocated_storage": d.get("AllocatedStorage"),
        "pending_modified_values": d.get("PendingModifiedValues", {}),
    }


def _rds_snapshot(s: dict) -> dict:
    return {
        "db_snapshot_identifier": s.get("DBSnapshotIdentifier"),
        "db_instance_identifier": s.get("DBInstanceIdentifier"),
        "snapshot_type": s.get("SnapshotType"),
        "status": s.get("Status"),
        "engine": s.get("Engine"),
        "allocated_storage": s.get("AllocatedStorage"),
        "encrypted": s.get("Encrypted"),
        "snapshot_create_time": _isoformat(s.get("SnapshotCreateTime")),
    }


def _rds_cluster(c: dict) -> dict:
    return {
        "db_cluster_identifier": c.get("DBClusterIdentifier"),
        "engine": c.get("Engine"),
        "engine_version": c.get("EngineVersion"),
        "status": c.get("Status"),
        "endpoint": c.get("Endpoint"),
        "reader_endpoint": c.get("ReaderEndpoint"),
        "port": c.get("Port"),
        "multi_az": c.get("MultiAZ"),
        "members": [
            {
                "db_instance_identifier": m.get("DBInstanceIdentifier"),
                "is_writer": m.get("IsClusterWriter"),
            }
            for m in c.get("DBClusterMembers", [])
        ],
        "cluster_create_time": _isoformat(c.get("ClusterCreateTime")),
    }


def _rds_cluster_snapshot(s: dict) -> dict:
    return {
        "db_cluster_snapshot_identifier": s.get("DBClusterSnapshotIdentifier"),
        "db_cluster_identifier": s.get("DBClusterIdentifier"),
        "snapshot_type": s.get("SnapshotType"),
        "status": s.get("Status"),
        "engine": s.get("Engine"),
        "snapshot_create_time": _isoformat(s.get("SnapshotCreateTime")),
    }


def _ddb_table(t: dict) -> dict:
    return {
        "table_name": t.get("TableName"),
        "table_arn": t.get("TableArn"),
        "status": t.get("TableStatus"),
        "key_schema": t.get("KeySchema", []),
        "attribute_definitions": t.get("AttributeDefinitions", []),
        "billing_mode": (t.get("BillingModeSummary") or {}).get("BillingMode"),
        "provisioned_throughput": t.get("ProvisionedThroughput"),
        "item_count": t.get("ItemCount"),
        "size_bytes": t.get("TableSizeBytes"),
        "global_secondary_indexes": [
            {
                "index_name": i.get("IndexName"),
                "key_schema": i.get("KeySchema", []),
                "status": i.get("IndexStatus"),
            }
            for i in t.get("GlobalSecondaryIndexes", [])
        ],
        "local_secondary_indexes": [
            {"index_name": i.get("IndexName"), "key_schema": i.get("KeySchema", [])}
            for i in t.get("LocalSecondaryIndexes", [])
        ],
        "stream_arn": t.get("LatestStreamArn"),
        "creation_date": _isoformat(t.get("CreationDateTime")),
    }


def _ddb_page(data: dict) -> dict:
    return {
        "items": data.get("Items", []),
        "count": data.get("Count"),
        "scanned_count": data.get("ScannedCount"),
        "last_evaluated_key": data.get("LastEvaluatedKey"),
    }


def _sns_subscription(s: dict) -> dict:
    return {
        "subscription_arn": s.get("SubscriptionArn"),
        "topic_arn": s.get("TopicArn"),
        "protocol": s.get("Protocol"),
        "endpoint": s.get("Endpoint"),
        "owner": s.get("Owner"),
    }


def _sqs_batch_failure(f: dict) -> dict:
    return {
        "id": f.get("Id"),
        "code": f.get("Code"),
        "message": f.get("Message"),
        "sender_fault": f.get("SenderFault"),
    }


def _ecs_task_definition(td: dict) -> dict:
    return {
        "task_definition_arn": td.get("taskDefinitionArn"),
        "family": td.get("family"),
        "revision": td.get("revision"),
        "status": td.get("status"),
        "cpu": td.get("cpu"),
        "memory": td.get("memory"),
        "network_mode": td.get("networkMode"),
        "requires_compatibilities": td.get("requiresCompatibilities", []),
        "task_role_arn": td.get("taskRoleArn"),
        "execution_role_arn": td.get("executionRoleArn"),
        "containers": [
            {
                "name": c.get("name"),
                "image": c.get("image"),
                "cpu": c.get("cpu"),
                "memory": c.get("memory"),
                "essential": c.get("essential"),
                "port_mappings": c.get("portMappings", []),
                "command": c.get("command", []),
                # Plain env values often hold secrets; expose names only.
                "environment_variable_names": sorted(
                    e.get("name") for e in c.get("environment", [])
                ),
                "secret_names": sorted(s.get("name") for s in c.get("secrets", [])),
                "log_configuration": c.get("logConfiguration"),
            }
            for c in td.get("containerDefinitions", [])
        ],
    }


def _ecs_service(s: dict) -> dict:
    return {
        "service_name": s.get("serviceName"),
        "service_arn": s.get("serviceArn"),
        "cluster_arn": s.get("clusterArn"),
        "status": s.get("status"),
        "desired_count": s.get("desiredCount"),
        "running_count": s.get("runningCount"),
        "pending_count": s.get("pendingCount"),
        "launch_type": s.get("launchType"),
        "task_definition": s.get("taskDefinition"),
        "deployments": [
            {
                "id": d.get("id"),
                "status": d.get("status"),
                "rollout_state": d.get("rolloutState"),
                "task_definition": d.get("taskDefinition"),
                "desired_count": d.get("desiredCount"),
                "running_count": d.get("runningCount"),
                "updated_at": _isoformat(d.get("updatedAt")),
            }
            for d in s.get("deployments", [])
        ],
        "events": [
            {"created_at": _isoformat(e.get("createdAt")), "message": e.get("message")}
            for e in s.get("events", [])[:10]
        ],
    }


def _ecs_task(t: dict) -> dict:
    return {
        "task_arn": t.get("taskArn"),
        "task_definition_arn": t.get("taskDefinitionArn"),
        "last_status": t.get("lastStatus"),
        "desired_status": t.get("desiredStatus"),
        "health_status": t.get("healthStatus"),
        "launch_type": t.get("launchType"),
        "started_by": t.get("startedBy"),
        "stopped_reason": t.get("stoppedReason"),
        "created_at": _isoformat(t.get("createdAt")),
        "started_at": _isoformat(t.get("startedAt")),
        "stopped_at": _isoformat(t.get("stoppedAt")),
        "containers": [
            {
                "name": c.get("name"),
                "last_status": c.get("lastStatus"),
                "exit_code": c.get("exitCode"),
                "reason": c.get("reason"),
                "health_status": c.get("healthStatus"),
            }
            for c in t.get("containers", [])
        ],
    }


def _sm_secret(s: dict) -> dict:
    return {
        "name": s.get("Name"),
        "arn": s.get("ARN"),
        "description": s.get("Description"),
        "kms_key_id": s.get("KmsKeyId"),
        "rotation_enabled": s.get("RotationEnabled"),
        "rotation_lambda_arn": s.get("RotationLambdaARN"),
        "last_changed_date": _isoformat(s.get("LastChangedDate")),
        "last_accessed_date": _isoformat(s.get("LastAccessedDate")),
        "last_rotated_date": _isoformat(s.get("LastRotatedDate")),
        "deleted_date": _isoformat(s.get("DeletedDate")),
        "created_date": _isoformat(s.get("CreatedDate")),
        "tags": _tag_dict(s.get("Tags")),
    }


def _sm_ref(data: dict) -> dict:
    return {
        "arn": data.get("ARN"),
        "name": data.get("Name"),
        "version_id": data.get("VersionId"),
    }


def _kms_key(k: dict) -> dict:
    return {
        "key_id": k.get("KeyId"),
        "arn": k.get("Arn"),
        "description": k.get("Description"),
        "key_state": k.get("KeyState"),
        "enabled": k.get("Enabled"),
        "key_usage": k.get("KeyUsage"),
        "key_spec": k.get("KeySpec"),
        "key_manager": k.get("KeyManager"),
        "origin": k.get("Origin"),
        "multi_region": k.get("MultiRegion"),
        "creation_date": _isoformat(k.get("CreationDate")),
        "deletion_date": _isoformat(k.get("DeletionDate")),
    }


def _kms_alias_name(name: str) -> str:
    name = str(name)
    if not name.startswith("alias/"):
        name = "alias/" + name
    if name.startswith("alias/aws/"):
        raise ExecutionError(
            BAD_REQUEST, "aliases under alias/aws/ are reserved for AWS"
        )
    return name


def _ecr_repository(r: dict) -> dict:
    return {
        "repository_name": r.get("repositoryName"),
        "repository_arn": r.get("repositoryArn"),
        "repository_uri": r.get("repositoryUri"),
        "registry_id": r.get("registryId"),
        "image_tag_mutability": r.get("imageTagMutability"),
        "scan_on_push": (r.get("imageScanningConfiguration") or {}).get("scanOnPush"),
        "encryption_type": (r.get("encryptionConfiguration") or {}).get(
            "encryptionType"
        ),
        "created_at": _isoformat(r.get("createdAt")),
    }


def _ecr_image_ids(params: dict) -> list[dict]:
    ids = [{"imageTag": str(t)} for t in params.get("image_tags") or []]
    ids += [{"imageDigest": str(d)} for d in params.get("image_digests") or []]
    return ids


def _ecr_one_image(params: dict) -> dict:
    if params.get("image_digest"):
        return {"imageDigest": params["image_digest"]}
    if params.get("image_tag"):
        return {"imageTag": params["image_tag"]}
    raise ExecutionError(BAD_REQUEST, "image_tag or image_digest is required")


def _ssm_parameter(p: dict) -> dict:
    secure = p.get("Type") == "SecureString"
    return {
        "name": p.get("Name"),
        "type": p.get("Type"),
        # SecureString values are encrypted secrets; never return them.
        "value": None if secure else p.get("Value"),
        "value_withheld": secure,
        "version": p.get("Version"),
        "arn": p.get("ARN"),
        "data_type": p.get("DataType"),
        "last_modified_date": _isoformat(p.get("LastModifiedDate")),
    }


def _ssm_command(c: dict) -> dict:
    return {
        "command_id": c.get("CommandId"),
        "document_name": c.get("DocumentName"),
        "comment": c.get("Comment"),
        "status": c.get("Status"),
        "status_details": c.get("StatusDetails"),
        "instance_ids": c.get("InstanceIds", []),
        "requested_at": _isoformat(c.get("RequestedDateTime")),
        "target_count": c.get("TargetCount"),
        "completed_count": c.get("CompletedCount"),
        "error_count": c.get("ErrorCount"),
    }


def _cf_distribution(d: dict) -> dict:
    origins = (d.get("Origins") or {}).get("Items", [])
    aliases = (d.get("Aliases") or {}).get("Items", [])
    return {
        "distribution_id": d.get("Id"),
        "arn": d.get("ARN"),
        "domain_name": d.get("DomainName"),
        "status": d.get("Status"),
        "enabled": d.get("Enabled"),
        "comment": d.get("Comment"),
        "aliases": aliases,
        "origins": [
            {"id": o.get("Id"), "domain_name": o.get("DomainName")} for o in origins
        ],
        "price_class": d.get("PriceClass"),
        "http_version": d.get("HttpVersion"),
        "last_modified_time": _isoformat(d.get("LastModifiedTime")),
    }


def _cf_invalidation(i: dict) -> dict:
    batch = i.get("InvalidationBatch") or {}
    return {
        "invalidation_id": i.get("Id"),
        "status": i.get("Status"),
        "create_time": _isoformat(i.get("CreateTime")),
        "paths": (batch.get("Paths") or {}).get("Items", []),
        "caller_reference": batch.get("CallerReference"),
    }


def _elb_target_group(t: dict) -> dict:
    return {
        "target_group_arn": t.get("TargetGroupArn"),
        "name": t.get("TargetGroupName"),
        "protocol": t.get("Protocol"),
        "port": t.get("Port"),
        "vpc_id": t.get("VpcId"),
        "target_type": t.get("TargetType"),
        "health_check_path": t.get("HealthCheckPath"),
        "health_check_protocol": t.get("HealthCheckProtocol"),
        "health_check_interval_seconds": t.get("HealthCheckIntervalSeconds"),
        "healthy_threshold_count": t.get("HealthyThresholdCount"),
        "unhealthy_threshold_count": t.get("UnhealthyThresholdCount"),
        "matcher": t.get("Matcher"),
        "load_balancer_arns": t.get("LoadBalancerArns", []),
    }


def _elb_health_kwargs(params: dict) -> dict:
    kwargs = {}
    _set_if(kwargs, params, "health_check_path", "HealthCheckPath")
    _set_if(kwargs, params, "health_check_protocol", "HealthCheckProtocol")
    _set_if(kwargs, params, "health_check_port", "HealthCheckPort", str)
    _set_if(
        kwargs,
        params,
        "health_check_interval_seconds",
        "HealthCheckIntervalSeconds",
        int,
    )
    _set_if(kwargs, params, "healthy_threshold_count", "HealthyThresholdCount", int)
    _set_if(kwargs, params, "unhealthy_threshold_count", "UnhealthyThresholdCount", int)
    if params.get("matcher_http_code"):
        kwargs["Matcher"] = {"HttpCode": str(params["matcher_http_code"])}
    return kwargs


def _asg_group(g: dict) -> dict:
    return {
        "auto_scaling_group_name": g.get("AutoScalingGroupName"),
        "auto_scaling_group_arn": g.get("AutoScalingGroupARN"),
        "min_size": g.get("MinSize"),
        "max_size": g.get("MaxSize"),
        "desired_capacity": g.get("DesiredCapacity"),
        "launch_template": g.get("LaunchTemplate"),
        "mixed_instances_policy": bool(g.get("MixedInstancesPolicy")),
        "availability_zones": g.get("AvailabilityZones", []),
        "vpc_zone_identifier": g.get("VPCZoneIdentifier"),
        "target_group_arns": g.get("TargetGroupARNs", []),
        "health_check_type": g.get("HealthCheckType"),
        "health_check_grace_period": g.get("HealthCheckGracePeriod"),
        "status": g.get("Status"),
        "suspended_processes": [
            p.get("ProcessName") for p in g.get("SuspendedProcesses", [])
        ],
        "instances": [
            {
                "instance_id": i.get("InstanceId"),
                "lifecycle_state": i.get("LifecycleState"),
                "health_status": i.get("HealthStatus"),
                "availability_zone": i.get("AvailabilityZone"),
                "instance_type": i.get("InstanceType"),
                "protected_from_scale_in": i.get("ProtectedFromScaleIn"),
            }
            for i in g.get("Instances", [])
        ],
        "tags": {t["Key"]: t.get("Value") for t in g.get("Tags", []) if "Key" in t},
        "created_time": _isoformat(g.get("CreatedTime")),
    }


def _asg_activity(a: dict) -> dict:
    return {
        "activity_id": a.get("ActivityId"),
        "auto_scaling_group_name": a.get("AutoScalingGroupName"),
        "description": a.get("Description"),
        "cause": a.get("Cause"),
        "status_code": a.get("StatusCode"),
        "status_message": a.get("StatusMessage"),
        "progress": a.get("Progress"),
        "start_time": _isoformat(a.get("StartTime")),
        "end_time": _isoformat(a.get("EndTime")),
    }


def _events_rule(r: dict) -> dict:
    return {
        "name": r.get("Name"),
        "arn": r.get("Arn"),
        "event_bus_name": r.get("EventBusName"),
        "state": r.get("State"),
        "description": r.get("Description"),
        "event_pattern": _json_or_raw(r.get("EventPattern")),
        "schedule_expression": r.get("ScheduleExpression"),
        "role_arn": r.get("RoleArn"),
        "managed_by": r.get("ManagedBy"),
    }


def _eks_update(u: dict) -> dict:
    return {
        "update_id": u.get("id"),
        "status": u.get("status"),
        "type": u.get("type"),
        "params": {
            p.get("type"): p.get("value") for p in u.get("params", []) if p.get("type")
        },
        "errors": u.get("errors", []),
        "created_at": _isoformat(u.get("createdAt")),
    }


def _ct_trail(t: dict) -> dict:
    return {
        "name": t.get("Name"),
        "trail_arn": t.get("TrailARN"),
        "s3_bucket_name": t.get("S3BucketName"),
        "s3_key_prefix": t.get("S3KeyPrefix"),
        "home_region": t.get("HomeRegion"),
        "is_multi_region_trail": t.get("IsMultiRegionTrail"),
        "is_organization_trail": t.get("IsOrganizationTrail"),
        "include_global_service_events": t.get("IncludeGlobalServiceEvents"),
        "log_file_validation_enabled": t.get("LogFileValidationEnabled"),
        "kms_key_id": t.get("KmsKeyId"),
        "cloud_watch_logs_log_group_arn": t.get("CloudWatchLogsLogGroupArn"),
        "has_custom_event_selectors": t.get("HasCustomEventSelectors"),
    }


def _codebuild_environment(env: dict | None) -> dict:
    env = env or {}
    return {
        "type": env.get("type"),
        "image": env.get("image"),
        "compute_type": env.get("computeType"),
        "privileged_mode": env.get("privilegedMode"),
        # PLAINTEXT values often hold secrets; expose names and types only.
        "environment_variables": [
            {"name": v.get("name"), "type": v.get("type")}
            for v in env.get("environmentVariables", [])
        ],
    }


def _codebuild_build(b: dict) -> dict:
    logs = b.get("logs") or {}
    return {
        "id": b.get("id"),
        "arn": b.get("arn"),
        "build_number": b.get("buildNumber"),
        "project_name": b.get("projectName"),
        "build_status": b.get("buildStatus"),
        "current_phase": b.get("currentPhase"),
        "source_version": b.get("sourceVersion"),
        "resolved_source_version": b.get("resolvedSourceVersion"),
        "initiator": b.get("initiator"),
        "start_time": _isoformat(b.get("startTime")),
        "end_time": _isoformat(b.get("endTime")),
        "build_complete": b.get("buildComplete"),
        "phases": [
            {
                "phase_type": p.get("phaseType"),
                "phase_status": p.get("phaseStatus"),
                "duration_in_seconds": p.get("durationInSeconds"),
            }
            for p in b.get("phases", [])
        ],
        "environment": _codebuild_environment(b.get("environment")),
        "log_group_name": logs.get("groupName"),
        "log_stream_name": logs.get("streamName"),
        "deep_link": logs.get("deepLink"),
    }


def _elasticache_snapshot(s: dict) -> dict:
    return {
        "snapshot_name": s.get("SnapshotName"),
        "snapshot_status": s.get("SnapshotStatus"),
        "snapshot_source": s.get("SnapshotSource"),
        "replication_group_id": s.get("ReplicationGroupId"),
        "cache_cluster_id": s.get("CacheClusterId"),
        "engine": s.get("Engine"),
        "cache_node_type": s.get("CacheNodeType"),
        "kms_key_id": s.get("KmsKeyId"),
        "arn": s.get("ARN"),
    }


def _apigw_api(a: dict) -> dict:
    return {
        "api_id": a.get("ApiId"),
        "name": a.get("Name"),
        "protocol_type": a.get("ProtocolType"),
        "api_endpoint": a.get("ApiEndpoint"),
        "description": a.get("Description"),
        "route_selection_expression": a.get("RouteSelectionExpression"),
        "disable_execute_api_endpoint": a.get("DisableExecuteApiEndpoint"),
        "cors_configuration": a.get("CorsConfiguration"),
        "created_date": _isoformat(a.get("CreatedDate")),
        "tags": a.get("Tags", {}),
    }


def _apigw_deployment(d: dict) -> dict:
    return {
        "deployment_id": d.get("DeploymentId"),
        "deployment_status": d.get("DeploymentStatus"),
        "deployment_status_message": d.get("DeploymentStatusMessage"),
        "auto_deployed": d.get("AutoDeployed"),
        "description": d.get("Description"),
        "created_date": _isoformat(d.get("CreatedDate")),
    }


def _backup_job(j: dict) -> dict:
    return {
        "backup_job_id": j.get("BackupJobId"),
        "backup_vault_name": j.get("BackupVaultName"),
        "resource_arn": j.get("ResourceArn"),
        "resource_type": j.get("ResourceType"),
        "state": j.get("State"),
        "status_message": j.get("StatusMessage"),
        "percent_done": j.get("PercentDone"),
        "backup_size_in_bytes": j.get("BackupSizeInBytes"),
        "recovery_point_arn": j.get("RecoveryPointArn"),
        "iam_role_arn": j.get("IamRoleArn"),
        "created_at": _isoformat(j.get("CreationDate")),
        "completed_at": _isoformat(j.get("CompletionDate")),
    }


def _efs_file_system(f: dict) -> dict:
    return {
        "file_system_id": f.get("FileSystemId"),
        "file_system_arn": f.get("FileSystemArn"),
        "name": f.get("Name"),
        "creation_token": f.get("CreationToken"),
        "lifecycle_state": f.get("LifeCycleState"),
        "number_of_mount_targets": f.get("NumberOfMountTargets"),
        "size_in_bytes": (f.get("SizeInBytes") or {}).get("Value"),
        "performance_mode": f.get("PerformanceMode"),
        "throughput_mode": f.get("ThroughputMode"),
        "provisioned_throughput_in_mibps": f.get("ProvisionedThroughputInMibps"),
        "encrypted": f.get("Encrypted"),
        "kms_key_id": f.get("KmsKeyId"),
        "created_at": _isoformat(f.get("CreationTime")),
        "tags": _tag_dict(f.get("Tags")),
    }
