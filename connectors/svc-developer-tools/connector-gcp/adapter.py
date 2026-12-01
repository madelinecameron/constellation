"""GCP adapter — pure business logic for Google Cloud REST APIs.

Covers Cloud Storage, Compute Engine, Cloud Functions v2, Cloud Run v2, Cloud
Logging, Resource Manager, BigQuery, Pub/Sub, Secret Manager (metadata only),
IAM (including workload identity federation and deny policies), Service
Usage, Cloud Monitoring, GKE, Cloud SQL, Cloud Build, Cloud Scheduler,
Artifact Registry, Cloud DNS, Cloud Billing, BigQuery Data Transfer, Cloud
KMS, Cloud Tasks, and Workflows.

Auth: Bearer access token. Credentials shape:
``{"access_token": "...", "project_id": "..."}``. The access token is expected
to be minted by the caller (typically via a service-account JSON exchange in
the backend, or by the user pasting an ``gcloud auth print-access-token`` token).
"""

import base64
import contextvars
import json
import re
import urllib.parse
import uuid
from datetime import datetime, timezone
from typing import Optional

import requests

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    probe_verify,
    scrub,
)

ENDPOINTS = {
    "storage": "https://storage.googleapis.com/storage/v1",
    "storage_upload": "https://storage.googleapis.com/upload/storage/v1",
    "compute": "https://compute.googleapis.com/compute/v1",
    "cloudfunctions": "https://cloudfunctions.googleapis.com/v2",
    "cloudfunctions_v1": "https://cloudfunctions.googleapis.com/v1",
    "logging": "https://logging.googleapis.com/v2",
    "crm": "https://cloudresourcemanager.googleapis.com/v3",
    "run": "https://run.googleapis.com/v2",
    "bigquery": "https://bigquery.googleapis.com/bigquery/v2",
    "pubsub": "https://pubsub.googleapis.com/v1",
    "secretmanager": "https://secretmanager.googleapis.com/v1",
    "iam": "https://iam.googleapis.com/v1",
    "serviceusage": "https://serviceusage.googleapis.com/v1",
    "monitoring": "https://monitoring.googleapis.com/v3",
    "container": "https://container.googleapis.com/v1",
    "sqladmin": "https://sqladmin.googleapis.com/v1",
    "cloudbuild": "https://cloudbuild.googleapis.com/v1",
    "scheduler": "https://cloudscheduler.googleapis.com/v1",
    "artifactregistry": "https://artifactregistry.googleapis.com/v1",
    "dns": "https://dns.googleapis.com/dns/v1",
    "cloudbilling": "https://cloudbilling.googleapis.com/v1",
    "bigquerydatatransfer": "https://bigquerydatatransfer.googleapis.com/v1",
    "iam_v2": "https://iam.googleapis.com/v2",
    "monitoring_v1": "https://monitoring.googleapis.com/v1",
    "cloudbuild_v2": "https://cloudbuild.googleapis.com/v2",
    "cloudkms": "https://cloudkms.googleapis.com/v1",
    "cloudtasks": "https://cloudtasks.googleapis.com/v2",
    "workflows": "https://workflows.googleapis.com/v1",
    "workflowexecutions": "https://workflowexecutions.googleapis.com/v1",
}

TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"


class _GCPHTTPClient(HTTPClient):
    """HTTPClient with GCP-specific error.message parsing."""

    def _classify_response(self, resp, extra_ok=None):
        code = resp.status_code
        if code in (401, 403):
            return ExecutionError(
                INVALID_TOKEN,
                _err_msg(resp, "token invalid or insufficient permissions"),
            )
        if code == 404:
            return ExecutionError(NOT_FOUND, _err_msg(resp, "resource not found"))
        if code == 429:
            return ExecutionError(
                RATE_LIMITED, _err_msg(resp, "rate limit exceeded"), retryable=True
            )
        if code == 400:
            return ExecutionError(BAD_REQUEST, _err_msg(resp, "bad request"))
        return super()._classify_response(resp, extra_ok)


class GCPAdapter:
    def __init__(
        self,
        endpoints: dict | None = None,
        session: Optional[requests.Session] = None,
    ):
        self.endpoints = endpoints or ENDPOINTS
        self.http = _GCPHTTPClient(session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "gcp.tokeninfo", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Cloud Storage
            "gcp.storage.list_buckets": self._storage_list_buckets,
            "gcp.storage.list_objects": self._storage_list_objects,
            "gcp.storage.get_object_metadata": self._storage_get_object,
            "gcp.storage.delete_object": self._storage_delete_object,
            # Compute Engine
            "gcp.compute.list_instances": self._compute_list_instances,
            "gcp.compute.get_instance": self._compute_get_instance,
            "gcp.compute.start_instance": self._compute_start_instance,
            "gcp.compute.stop_instance": self._compute_stop_instance,
            # Cloud Functions (Gen 2)
            "gcp.functions.list": self._functions_list,
            "gcp.functions.get": self._functions_get,
            # Cloud Logging
            "gcp.logging.list_log_entries": self._logging_list_entries,
            # Resource Manager
            "gcp.projects.list": self._projects_list,
            "gcp.projects.get": self._projects_get,
            # Storage extras
            "gcp.storage.get_object": self._storage_get_object_body,
            "gcp.storage.put_object": self._storage_put_object,
            "gcp.storage.create_bucket": self._storage_create_bucket,
            "gcp.storage.delete_bucket": self._storage_delete_bucket,
            # Compute extras
            "gcp.compute.reset_instance": self._compute_reset_instance,
            "gcp.compute.list_zones": self._compute_list_zones,
            "gcp.compute.list_regions": self._compute_list_regions,
            "gcp.compute.list_disks": self._compute_list_disks,
            "gcp.compute.create_snapshot": self._compute_create_snapshot,
            # Functions call
            "gcp.functions.call": self._functions_call,
            # Cloud Run
            "gcp.run.list_services": self._run_list_services,
            "gcp.run.get_service": self._run_get_service,
            # BigQuery
            "gcp.bigquery.list_datasets": self._bq_list_datasets,
            "gcp.bigquery.list_tables": self._bq_list_tables,
            "gcp.bigquery.query": self._bq_query,
            # Pub/Sub
            "gcp.pubsub.list_topics": self._pubsub_list_topics,
            "gcp.pubsub.publish": self._pubsub_publish,
            "gcp.pubsub.list_subscriptions": self._pubsub_list_subs,
            "gcp.storage.get_bucket": self._storage_get_bucket,
            "gcp.storage.update_bucket": self._storage_update_bucket,
            "gcp.storage.get_bucket_iam_policy": self._storage_get_bucket_iam,
            "gcp.storage.copy_object": self._storage_copy_object,
            "gcp.storage.compose_object": self._storage_compose_object,
            "gcp.storage.update_object_metadata": self._storage_patch_object,
            "gcp.storage.list_notifications": self._storage_list_notifications,
            "gcp.compute.aggregated_list_instances": self._compute_aggregated_instances,
            "gcp.compute.delete_instance": self._compute_delete_instance,
            "gcp.compute.suspend_instance": self._compute_suspend_instance,
            "gcp.compute.resume_instance": self._compute_resume_instance,
            "gcp.compute.set_instance_labels": self._compute_set_labels,
            "gcp.compute.set_machine_type": self._compute_set_machine_type,
            "gcp.compute.get_serial_port_output": self._compute_serial_output,
            "gcp.compute.get_disk": self._compute_get_disk,
            "gcp.compute.resize_disk": self._compute_resize_disk,
            "gcp.compute.delete_disk": self._compute_delete_disk,
            "gcp.compute.list_snapshots": self._compute_list_snapshots,
            "gcp.compute.get_snapshot": self._compute_get_snapshot,
            "gcp.compute.delete_snapshot": self._compute_delete_snapshot,
            "gcp.compute.list_images": self._compute_list_images,
            "gcp.compute.list_machine_types": self._compute_list_machine_types,
            "gcp.compute.list_networks": self._compute_list_networks,
            "gcp.compute.list_subnetworks": self._compute_list_subnetworks,
            "gcp.compute.list_firewalls": self._compute_list_firewalls,
            "gcp.compute.create_firewall": self._compute_create_firewall,
            "gcp.compute.delete_firewall": self._compute_delete_firewall,
            "gcp.compute.list_addresses": self._compute_list_addresses,
            "gcp.compute.get_firewall": self._compute_get_firewall,
            "gcp.compute.get_network": self._compute_get_network,
            "gcp.compute.get_subnetwork": self._compute_get_subnetwork,
            "gcp.compute.get_address": self._compute_get_address,
            "gcp.compute.get_operation": self._compute_get_operation,
            "gcp.functions.delete": self._functions_delete,
            "gcp.functions.list_runtimes": self._functions_list_runtimes,
            "gcp.run.delete_service": self._run_delete_service,
            "gcp.run.list_revisions": self._run_list_revisions,
            "gcp.run.get_revision": self._run_get_revision,
            "gcp.run.delete_revision": self._run_delete_revision,
            "gcp.run.list_jobs": self._run_list_jobs,
            "gcp.run.get_job": self._run_get_job,
            "gcp.run.run_job": self._run_run_job,
            "gcp.run.delete_job": self._run_delete_job,
            "gcp.run.list_executions": self._run_list_executions,
            "gcp.run.get_execution": self._run_get_execution,
            "gcp.run.cancel_execution": self._run_cancel_execution,
            "gcp.logging.write_entry": self._logging_write_entry,
            "gcp.logging.list_logs": self._logging_list_logs,
            "gcp.logging.delete_log": self._logging_delete_log,
            "gcp.logging.list_sinks": self._logging_list_sinks,
            "gcp.logging.get_sink": self._logging_get_sink,
            "gcp.logging.delete_sink": self._logging_delete_sink,
            "gcp.logging.list_metrics": self._logging_list_metrics,
            "gcp.projects.search": self._projects_search,
            "gcp.projects.get_iam_policy": self._projects_get_iam_policy,
            "gcp.projects.test_iam_permissions": self._projects_test_iam,
            "gcp.projects.update": self._projects_update,
            "gcp.projects.delete": self._projects_delete,
            "gcp.projects.undelete": self._projects_undelete,
            "gcp.folders.list": self._folders_list,
            "gcp.folders.get": self._folders_get,
            "gcp.organizations.search": self._organizations_search,
            "gcp.organizations.get": self._organizations_get,
            "gcp.bigquery.get_dataset": self._bq_get_dataset,
            "gcp.bigquery.create_dataset": self._bq_create_dataset,
            "gcp.bigquery.delete_dataset": self._bq_delete_dataset,
            "gcp.bigquery.get_table": self._bq_get_table,
            "gcp.bigquery.create_table": self._bq_create_table,
            "gcp.bigquery.delete_table": self._bq_delete_table,
            "gcp.bigquery.list_table_data": self._bq_list_table_data,
            "gcp.bigquery.insert_rows": self._bq_insert_rows,
            "gcp.bigquery.list_jobs": self._bq_list_jobs,
            "gcp.bigquery.get_job": self._bq_get_job,
            "gcp.bigquery.cancel_job": self._bq_cancel_job,
            "gcp.bigquery.get_query_results": self._bq_get_query_results,
            "gcp.pubsub.get_topic": self._pubsub_get_topic,
            "gcp.pubsub.create_topic": self._pubsub_create_topic,
            "gcp.pubsub.delete_topic": self._pubsub_delete_topic,
            "gcp.pubsub.get_subscription": self._pubsub_get_subscription,
            "gcp.pubsub.create_subscription": self._pubsub_create_subscription,
            "gcp.pubsub.delete_subscription": self._pubsub_delete_subscription,
            "gcp.pubsub.pull": self._pubsub_pull,
            "gcp.pubsub.acknowledge": self._pubsub_acknowledge,
            "gcp.secrets.list": self._secrets_list,
            "gcp.secrets.get": self._secrets_get,
            "gcp.secrets.create": self._secrets_create,
            "gcp.secrets.delete": self._secrets_delete,
            "gcp.secrets.list_versions": self._secrets_list_versions,
            "gcp.secrets.add_version": self._secrets_add_version,
            "gcp.secrets.disable_version": self._secrets_disable_version,
            "gcp.secrets.enable_version": self._secrets_enable_version,
            "gcp.secrets.destroy_version": self._secrets_destroy_version,
            "gcp.iam.list_service_accounts": self._iam_list_service_accounts,
            "gcp.iam.get_service_account": self._iam_get_service_account,
            "gcp.iam.create_service_account": self._iam_create_service_account,
            "gcp.iam.delete_service_account": self._iam_delete_service_account,
            "gcp.iam.disable_service_account": self._iam_disable_service_account,
            "gcp.iam.enable_service_account": self._iam_enable_service_account,
            "gcp.iam.list_service_account_keys": self._iam_list_keys,
            "gcp.iam.list_roles": self._iam_list_roles,
            "gcp.iam.get_role": self._iam_get_role,
            "gcp.serviceusage.list_services": self._su_list_services,
            "gcp.serviceusage.get_service": self._su_get_service,
            "gcp.serviceusage.enable_service": self._su_enable_service,
            "gcp.serviceusage.disable_service": self._su_disable_service,
            "gcp.monitoring.list_time_series": self._mon_list_time_series,
            "gcp.monitoring.list_metric_descriptors": self._mon_list_descriptors,
            "gcp.monitoring.list_alert_policies": self._mon_list_alert_policies,
            "gcp.container.list_clusters": self._gke_list_clusters,
            "gcp.container.get_cluster": self._gke_get_cluster,
            "gcp.container.list_node_pools": self._gke_list_node_pools,
            "gcp.sql.list_instances": self._sql_list_instances,
            "gcp.sql.get_instance": self._sql_get_instance,
            "gcp.sql.list_databases": self._sql_list_databases,
            "gcp.sql.restart_instance": self._sql_restart_instance,
            "gcp.sql.list_backup_runs": self._sql_list_backup_runs,
            "gcp.cloudbuild.list_builds": self._cb_list_builds,
            "gcp.cloudbuild.get_build": self._cb_get_build,
            "gcp.cloudbuild.cancel_build": self._cb_cancel_build,
            "gcp.cloudbuild.list_triggers": self._cb_list_triggers,
            "gcp.cloudbuild.run_trigger": self._cb_run_trigger,
            "gcp.scheduler.list_jobs": self._sched_list_jobs,
            "gcp.scheduler.get_job": self._sched_get_job,
            "gcp.scheduler.pause_job": self._sched_pause_job,
            "gcp.scheduler.resume_job": self._sched_resume_job,
            "gcp.scheduler.run_job": self._sched_run_job,
            "gcp.scheduler.delete_job": self._sched_delete_job,
            "gcp.artifactregistry.list_repositories": self._ar_list_repositories,
            "gcp.artifactregistry.list_packages": self._ar_list_packages,
            "gcp.artifactregistry.list_docker_images": self._ar_list_docker_images,
            "gcp.dns.list_managed_zones": self._dns_list_zones,
            "gcp.dns.get_managed_zone": self._dns_get_zone,
            "gcp.dns.list_record_sets": self._dns_list_record_sets,
            "gcp.dns.create_record_set": self._dns_create_record_set,
            "gcp.dns.delete_record_set": self._dns_delete_record_set,
            "gcp.billing.list_accounts": self._billing_list_accounts,
            "gcp.billing.get_project_billing_info": self._billing_project_info,
            "gcp.storage.set_bucket_iam_policy": self._storage_set_bucket_iam,
            "gcp.storage.test_bucket_iam_permissions": self._storage_test_bucket_iam,
            "gcp.storage.lock_retention_policy": self._storage_lock_retention,
            "gcp.storage.get_notification": self._storage_get_notification,
            "gcp.storage.create_notification": self._storage_create_notification,
            "gcp.storage.delete_notification": self._storage_delete_notification,
            "gcp.storage.list_bucket_acl": self._storage_list_bucket_acl,
            "gcp.storage.grant_bucket_acl": self._storage_grant_bucket_acl,
            "gcp.storage.revoke_bucket_acl": self._storage_revoke_bucket_acl,
            "gcp.storage.list_default_object_acl": self._storage_list_default_acl,
            "gcp.storage.grant_default_object_acl": self._storage_grant_default_acl,
            "gcp.storage.revoke_default_object_acl": self._storage_revoke_default_acl,
            "gcp.storage.list_object_acl": self._storage_list_object_acl,
            "gcp.storage.grant_object_acl": self._storage_grant_object_acl,
            "gcp.storage.revoke_object_acl": self._storage_revoke_object_acl,
            "gcp.storage.list_hmac_keys": self._storage_list_hmac_keys,
            "gcp.storage.get_hmac_key": self._storage_get_hmac_key,
            "gcp.storage.update_hmac_key": self._storage_update_hmac_key,
            "gcp.storage.delete_hmac_key": self._storage_delete_hmac_key,
            "gcp.compute.create_instance": self._compute_create_instance,
            "gcp.compute.set_instance_metadata": self._compute_set_metadata,
            "gcp.compute.set_instance_tags": self._compute_set_tags,
            "gcp.compute.attach_disk": self._compute_attach_disk,
            "gcp.compute.detach_disk": self._compute_detach_disk,
            "gcp.compute.create_disk": self._compute_create_disk,
            "gcp.compute.list_instance_templates": self._compute_list_templates,
            "gcp.compute.get_instance_template": self._compute_get_template,
            "gcp.compute.delete_instance_template": self._compute_delete_template,
            "gcp.compute.list_instance_group_managers": self._compute_list_migs,
            "gcp.compute.get_instance_group_manager": self._compute_get_mig,
            "gcp.compute.resize_instance_group_manager": self._compute_resize_mig,
            "gcp.compute.list_managed_instances": self._compute_list_managed,
            "gcp.compute.list_backend_services": self._compute_list_backends,
            "gcp.compute.get_backend_service": self._compute_get_backend,
            "gcp.compute.list_forwarding_rules": self._compute_list_fwd_rules,
            "gcp.compute.list_routers": self._compute_list_routers,
            "gcp.compute.get_router_status": self._compute_router_status,
            "gcp.compute.list_routes": self._compute_list_routes,
            "gcp.compute.delete_route": self._compute_delete_route,
            "gcp.compute.list_ssl_certificates": self._compute_list_ssl_certs,
            "gcp.compute.list_health_checks": self._compute_list_health_checks,
            "gcp.compute.create_network": self._compute_create_network,
            "gcp.compute.delete_network": self._compute_delete_network,
            "gcp.compute.reserve_address": self._compute_reserve_address,
            "gcp.compute.release_address": self._compute_release_address,
            "gcp.functions.create": self._functions_create,
            "gcp.functions.update": self._functions_update,
            "gcp.run.create_service": self._run_create_service,
            "gcp.run.update_service": self._run_update_service,
            "gcp.run.get_service_iam_policy": self._run_get_service_iam,
            "gcp.run.set_service_iam_policy": self._run_set_service_iam,
            "gcp.run.create_job": self._run_create_job,
            "gcp.run.update_job": self._run_update_job,
            "gcp.logging.create_sink": self._logging_create_sink,
            "gcp.logging.update_sink": self._logging_update_sink,
            "gcp.logging.list_exclusions": self._logging_list_exclusions,
            "gcp.logging.get_exclusion": self._logging_get_exclusion,
            "gcp.logging.create_exclusion": self._logging_create_exclusion,
            "gcp.logging.update_exclusion": self._logging_update_exclusion,
            "gcp.logging.delete_exclusion": self._logging_delete_exclusion,
            "gcp.logging.get_metric": self._logging_get_metric,
            "gcp.logging.create_metric": self._logging_create_metric,
            "gcp.logging.update_metric": self._logging_update_metric,
            "gcp.logging.delete_metric": self._logging_delete_metric,
            "gcp.logging.list_log_buckets": self._logging_list_buckets,
            "gcp.logging.get_log_bucket": self._logging_get_bucket,
            "gcp.logging.create_log_bucket": self._logging_create_bucket,
            "gcp.logging.update_log_bucket": self._logging_update_bucket,
            "gcp.logging.delete_log_bucket": self._logging_delete_bucket,
            "gcp.logging.list_log_views": self._logging_list_views,
            "gcp.projects.create": self._projects_create,
            "gcp.projects.move": self._projects_move,
            "gcp.projects.set_iam_policy": self._projects_set_iam_policy,
            "gcp.projects.add_iam_binding": self._projects_add_iam_binding,
            "gcp.projects.remove_iam_binding": self._projects_remove_iam_binding,
            "gcp.projects.list_liens": self._liens_list,
            "gcp.projects.create_lien": self._liens_create,
            "gcp.projects.delete_lien": self._liens_delete,
            "gcp.folders.create": self._folders_create,
            "gcp.folders.update": self._folders_update,
            "gcp.folders.move": self._folders_move,
            "gcp.folders.delete": self._folders_delete,
            "gcp.folders.undelete": self._folders_undelete,
            "gcp.tags.list_keys": self._tags_list_keys,
            "gcp.tags.get_key": self._tags_get_key,
            "gcp.tags.create_key": self._tags_create_key,
            "gcp.tags.delete_key": self._tags_delete_key,
            "gcp.tags.list_values": self._tags_list_values,
            "gcp.tags.create_value": self._tags_create_value,
            "gcp.tags.delete_value": self._tags_delete_value,
            "gcp.tags.list_bindings": self._tags_list_bindings,
            "gcp.tags.create_binding": self._tags_create_binding,
            "gcp.tags.delete_binding": self._tags_delete_binding,
            "gcp.bigquery.update_dataset": self._bq_update_dataset,
            "gcp.bigquery.update_table": self._bq_update_table,
            "gcp.bigquery.copy_table": self._bq_copy_table,
            "gcp.bigquery.export_table": self._bq_export_table,
            "gcp.bigquery.load_table": self._bq_load_table,
            "gcp.bigquery.delete_job": self._bq_delete_job,
            "gcp.bigquery.list_routines": self._bq_list_routines,
            "gcp.bigquery.get_routine": self._bq_get_routine,
            "gcp.bigquery.delete_routine": self._bq_delete_routine,
            "gcp.bigquery.list_models": self._bq_list_models,
            "gcp.bigquery.get_model": self._bq_get_model,
            "gcp.bigquery.delete_model": self._bq_delete_model,
            "gcp.pubsub.update_topic": self._pubsub_update_topic,
            "gcp.pubsub.list_topic_subscriptions": self._pubsub_topic_subs,
            "gcp.pubsub.update_subscription": self._pubsub_update_subscription,
            "gcp.pubsub.detach_subscription": self._pubsub_detach_subscription,
            "gcp.pubsub.modify_ack_deadline": self._pubsub_modify_ack_deadline,
            "gcp.pubsub.seek": self._pubsub_seek,
            "gcp.pubsub.list_snapshots": self._pubsub_list_snapshots,
            "gcp.pubsub.get_snapshot": self._pubsub_get_snapshot,
            "gcp.pubsub.create_snapshot": self._pubsub_create_snapshot,
            "gcp.pubsub.delete_snapshot": self._pubsub_delete_snapshot,
            "gcp.pubsub.list_schemas": self._pubsub_list_schemas,
            "gcp.pubsub.get_schema": self._pubsub_get_schema,
            "gcp.pubsub.create_schema": self._pubsub_create_schema,
            "gcp.pubsub.delete_schema": self._pubsub_delete_schema,
            "gcp.pubsub.validate_message": self._pubsub_validate_message,
            "gcp.iam.update_service_account": self._iam_update_service_account,
            "gcp.iam.undelete_service_account": self._iam_undelete_service_account,
            "gcp.iam.get_service_account_iam_policy": self._iam_get_sa_policy,
            "gcp.iam.set_service_account_iam_policy": self._iam_set_sa_policy,
            "gcp.iam.delete_service_account_key": self._iam_delete_key,
            "gcp.iam.disable_service_account_key": self._iam_disable_key,
            "gcp.iam.enable_service_account_key": self._iam_enable_key,
            "gcp.iam.create_role": self._iam_create_role,
            "gcp.iam.update_role": self._iam_update_role,
            "gcp.iam.delete_role": self._iam_delete_role,
            "gcp.iam.undelete_role": self._iam_undelete_role,
            "gcp.iam.query_grantable_roles": self._iam_grantable_roles,
            "gcp.monitoring.get_alert_policy": self._mon_get_alert_policy,
            "gcp.monitoring.create_alert_policy": self._mon_create_alert_policy,
            "gcp.monitoring.update_alert_policy": self._mon_update_alert_policy,
            "gcp.monitoring.delete_alert_policy": self._mon_delete_alert_policy,
            "gcp.monitoring.list_notification_channels": self._mon_list_channels,
            "gcp.monitoring.get_notification_channel": self._mon_get_channel,
            "gcp.monitoring.create_notification_channel": self._mon_create_channel,
            "gcp.monitoring.delete_notification_channel": self._mon_delete_channel,
            "gcp.monitoring.list_uptime_checks": self._mon_list_uptime,
            "gcp.monitoring.get_uptime_check": self._mon_get_uptime,
            "gcp.monitoring.create_uptime_check": self._mon_create_uptime,
            "gcp.monitoring.delete_uptime_check": self._mon_delete_uptime,
            "gcp.monitoring.list_groups": self._mon_list_groups,
            "gcp.monitoring.get_group": self._mon_get_group,
            "gcp.container.create_cluster": self._gke_create_cluster,
            "gcp.container.update_cluster": self._gke_update_cluster,
            "gcp.container.delete_cluster": self._gke_delete_cluster,
            "gcp.container.get_node_pool": self._gke_get_node_pool,
            "gcp.container.create_node_pool": self._gke_create_node_pool,
            "gcp.container.delete_node_pool": self._gke_delete_node_pool,
            "gcp.container.set_node_pool_size": self._gke_set_pool_size,
            "gcp.container.set_node_pool_autoscaling": self._gke_set_pool_autoscaling,
            "gcp.container.list_operations": self._gke_list_operations,
            "gcp.container.get_operation": self._gke_get_operation,
            "gcp.container.get_server_config": self._gke_server_config,
            "gcp.sql.create_instance": self._sql_create_instance,
            "gcp.sql.update_instance": self._sql_update_instance,
            "gcp.sql.delete_instance": self._sql_delete_instance,
            "gcp.sql.create_database": self._sql_create_database,
            "gcp.sql.delete_database": self._sql_delete_database,
            "gcp.sql.list_users": self._sql_list_users,
            "gcp.sql.create_user": self._sql_create_user,
            "gcp.sql.delete_user": self._sql_delete_user,
            "gcp.sql.create_backup": self._sql_create_backup,
            "gcp.sql.delete_backup": self._sql_delete_backup,
            "gcp.sql.export_instance": self._sql_export,
            "gcp.sql.import_instance": self._sql_import,
            "gcp.sql.list_operations": self._sql_list_operations,
            "gcp.sql.get_operation": self._sql_get_operation,
            "gcp.sql.list_tiers": self._sql_list_tiers,
            "gcp.scheduler.create_job": self._sched_create_job,
            "gcp.scheduler.update_job": self._sched_update_job,
            "gcp.billing.update_project_billing_info": self._billing_update_project,
            "gcp.cloudbuild.create_build": self._cb_create_build,
            "gcp.cloudbuild.retry_build": self._cb_retry_build,
            "gcp.cloudbuild.approve_build": self._cb_approve_build,
            "gcp.cloudbuild.get_trigger": self._cb_get_trigger,
            "gcp.cloudbuild.create_trigger": self._cb_create_trigger,
            "gcp.cloudbuild.update_trigger": self._cb_update_trigger,
            "gcp.cloudbuild.delete_trigger": self._cb_delete_trigger,
            "gcp.artifactregistry.get_repository": self._ar_get_repository,
            "gcp.artifactregistry.create_repository": self._ar_create_repository,
            "gcp.artifactregistry.update_repository": self._ar_update_repository,
            "gcp.artifactregistry.delete_repository": self._ar_delete_repository,
            "gcp.artifactregistry.delete_package": self._ar_delete_package,
            "gcp.artifactregistry.list_versions": self._ar_list_versions,
            "gcp.artifactregistry.delete_version": self._ar_delete_version,
            "gcp.artifactregistry.get_package": self._ar_get_package,
            "gcp.artifactregistry.get_version": self._ar_get_version,
            "gcp.artifactregistry.list_tags": self._ar_list_tags,
            "gcp.artifactregistry.delete_tag": self._ar_delete_tag,
            "gcp.dns.create_managed_zone": self._dns_create_zone,
            "gcp.dns.delete_managed_zone": self._dns_delete_zone,
            "gcp.dns.update_record_set": self._dns_update_record_set,
            "gcp.dns.list_changes": self._dns_list_changes,
            "gcp.secrets.update": self._secrets_update,
            "gcp.secrets.get_version": self._secrets_get_version,
            "gcp.secrets.get_iam_policy": self._secrets_get_iam_policy,
            "gcp.secrets.set_iam_policy": self._secrets_set_iam_policy,
            "gcp.pubsub.get_topic_iam_policy": self._pubsub_get_topic_iam,
            "gcp.pubsub.set_topic_iam_policy": self._pubsub_set_topic_iam,
            "gcp.pubsub.get_subscription_iam_policy": self._pubsub_get_sub_iam,
            "gcp.pubsub.set_subscription_iam_policy": self._pubsub_set_sub_iam,
            "gcp.pubsub.list_schema_revisions": self._pubsub_list_schema_revisions,
            "gcp.pubsub.commit_schema": self._pubsub_commit_schema,
            "gcp.pubsub.rollback_schema": self._pubsub_rollback_schema,
            "gcp.pubsub.delete_schema_revision": self._pubsub_delete_schema_revision,
            "gcp.run.get_job_iam_policy": self._run_get_job_iam,
            "gcp.run.set_job_iam_policy": self._run_set_job_iam,
            "gcp.run.list_worker_pools": self._run_list_worker_pools,
            "gcp.run.get_worker_pool": self._run_get_worker_pool,
            "gcp.run.delete_worker_pool": self._run_delete_worker_pool,
            "gcp.run.create_worker_pool": self._run_create_worker_pool,
            "gcp.run.update_worker_pool": self._run_update_worker_pool,
            "gcp.folders.get_iam_policy": self._folders_get_iam,
            "gcp.folders.set_iam_policy": self._folders_set_iam,
            "gcp.organizations.get_iam_policy": self._orgs_get_iam,
            "gcp.organizations.set_iam_policy": self._orgs_set_iam,
            "gcp.tags.update_key": self._tags_update_key,
            "gcp.tags.update_value": self._tags_update_value,
            "gcp.tags.list_effective": self._tags_list_effective,
            "gcp.artifactregistry.list_files": self._ar_list_files,
            "gcp.artifactregistry.get_file": self._ar_get_file,
            "gcp.artifactregistry.create_tag": self._ar_create_tag,
            "gcp.artifactregistry.update_tag": self._ar_update_tag,
            "gcp.artifactregistry.get_repository_iam_policy": self._ar_get_repo_iam,
            "gcp.artifactregistry.set_repository_iam_policy": self._ar_set_repo_iam,
            "gcp.bigquery.create_routine": self._bq_create_routine,
            "gcp.bigquery.update_routine": self._bq_update_routine,
            "gcp.bigquery.update_model": self._bq_update_model,
            "gcp.bigquery.get_table_iam_policy": self._bq_get_table_iam,
            "gcp.bigquery.set_table_iam_policy": self._bq_set_table_iam,
            "gcp.bigquery.list_row_access_policies": self._bq_list_row_policies,
            "gcp.bigquery.get_row_access_policy": self._bq_get_row_policy,
            "gcp.bigquery.create_row_access_policy": self._bq_create_row_policy,
            "gcp.bigquery.update_row_access_policy": self._bq_update_row_policy,
            "gcp.bigquery.delete_row_access_policy": self._bq_delete_row_policy,
            "gcp.bigquery.list_transfer_data_sources": self._bqdts_list_sources,
            "gcp.bigquery.list_transfer_configs": self._bqdts_list_configs,
            "gcp.bigquery.get_transfer_config": self._bqdts_get_config,
            "gcp.bigquery.create_transfer_config": self._bqdts_create_config,
            "gcp.bigquery.update_transfer_config": self._bqdts_update_config,
            "gcp.bigquery.delete_transfer_config": self._bqdts_delete_config,
            "gcp.bigquery.start_transfer_runs": self._bqdts_start_runs,
            "gcp.bigquery.list_transfer_runs": self._bqdts_list_runs,
            "gcp.compute.get_image": self._compute_get_image,
            "gcp.compute.create_image": self._compute_create_image,
            "gcp.compute.delete_image": self._compute_delete_image,
            "gcp.compute.deprecate_image": self._compute_deprecate_image,
            "gcp.compute.create_subnetwork": self._compute_create_subnetwork,
            "gcp.compute.update_subnetwork": self._compute_update_subnetwork,
            "gcp.compute.expand_subnetwork": self._compute_expand_subnetwork,
            "gcp.compute.delete_subnetwork": self._compute_delete_subnetwork,
            "gcp.compute.update_firewall": self._compute_update_firewall,
            "gcp.compute.create_instance_template": self._compute_create_template,
            "gcp.compute.set_instance_group_template": self._compute_set_mig_template,
            "gcp.compute.list_instance_groups": self._compute_list_groups,
            "gcp.compute.list_instance_group_instances": self._compute_list_group_instances,
            "gcp.compute.list_disk_types": self._compute_list_disk_types,
            "gcp.compute.list_target_http_proxies": self._compute_list_target_http_proxies,
            "gcp.compute.list_target_https_proxies": self._compute_list_target_https_proxies,
            "gcp.compute.list_url_maps": self._compute_list_url_maps,
            "gcp.compute.list_security_policies": self._compute_list_security_policies,
            "gcp.compute.list_interconnects": self._compute_list_interconnects,
            "gcp.compute.list_target_pools": self._compute_list_target_pools,
            "gcp.compute.list_vpn_gateways": self._compute_list_vpn_gateways,
            "gcp.compute.list_vpn_tunnels": self._compute_list_vpn_tunnels,
            "gcp.compute.list_resource_policies": self._compute_list_resource_policies,
            "gcp.compute.get_url_map": self._compute_get_url_map,
            "gcp.compute.get_security_policy": self._compute_get_security_policy,
            "gcp.container.set_resource_labels": self._gke_set_labels,
            "gcp.container.set_maintenance_policy": self._gke_set_maintenance,
            "gcp.container.update_node_pool": self._gke_update_node_pool,
            "gcp.container.cancel_operation": self._gke_cancel_operation,
            "gcp.sql.clone_instance": self._sql_clone_instance,
            "gcp.sql.failover_instance": self._sql_failover_instance,
            "gcp.sql.promote_replica": self._sql_promote_replica,
            "gcp.sql.restore_backup": self._sql_restore_backup,
            "gcp.sql.update_user": self._sql_update_user,
            "gcp.sql.list_ssl_certs": self._sql_list_ssl_certs,
            "gcp.sql.delete_ssl_cert": self._sql_delete_ssl_cert,
            "gcp.logging.create_log_view": self._logging_create_view,
            "gcp.logging.update_log_view": self._logging_update_view,
            "gcp.logging.delete_log_view": self._logging_delete_view,
            "gcp.logging.list_links": self._logging_list_links,
            "gcp.logging.create_link": self._logging_create_link,
            "gcp.logging.delete_link": self._logging_delete_link,
            "gcp.logging.get_log_view": self._logging_get_view,
            "gcp.logging.get_link": self._logging_get_link,
            "gcp.logging.get_settings": self._logging_get_settings,
            "gcp.logging.update_settings": self._logging_update_settings,
            "gcp.logging.get_cmek_settings": self._logging_get_cmek,
            "gcp.serviceusage.batch_enable_services": self._su_batch_enable,
            "gcp.serviceusage.batch_get_services": self._su_batch_get,
            "gcp.serviceusage.get_operation": self._su_get_operation,
            "gcp.billing.get_account": self._billing_get_account,
            "gcp.billing.list_services": self._billing_list_services,
            "gcp.billing.list_skus": self._billing_list_skus,
            "gcp.iam.list_workload_identity_pools": self._iam_list_pools,
            "gcp.iam.get_workload_identity_pool": self._iam_get_pool,
            "gcp.iam.create_workload_identity_pool": self._iam_create_pool,
            "gcp.iam.update_workload_identity_pool": self._iam_update_pool,
            "gcp.iam.delete_workload_identity_pool": self._iam_delete_pool,
            "gcp.iam.undelete_workload_identity_pool": self._iam_undelete_pool,
            "gcp.iam.list_workload_identity_providers": self._iam_list_providers,
            "gcp.iam.get_workload_identity_provider": self._iam_get_provider,
            "gcp.iam.create_workload_identity_provider": self._iam_create_provider,
            "gcp.iam.delete_workload_identity_provider": self._iam_delete_provider,
            "gcp.iam.list_deny_policies": self._iam_list_deny,
            "gcp.iam.get_deny_policy": self._iam_get_deny,
            "gcp.iam.create_deny_policy": self._iam_create_deny,
            "gcp.iam.delete_deny_policy": self._iam_delete_deny,
            "gcp.monitoring.list_services": self._mon_list_services,
            "gcp.monitoring.get_service": self._mon_get_service,
            "gcp.monitoring.create_service": self._mon_create_service,
            "gcp.monitoring.delete_service": self._mon_delete_service,
            "gcp.monitoring.list_slos": self._mon_list_slos,
            "gcp.monitoring.get_slo": self._mon_get_slo,
            "gcp.monitoring.create_slo": self._mon_create_slo,
            "gcp.monitoring.delete_slo": self._mon_delete_slo,
            "gcp.monitoring.list_snoozes": self._mon_list_snoozes,
            "gcp.monitoring.create_snooze": self._mon_create_snooze,
            "gcp.monitoring.update_snooze": self._mon_update_snooze,
            "gcp.monitoring.list_dashboards": self._mon_list_dashboards,
            "gcp.monitoring.get_dashboard": self._mon_get_dashboard,
            "gcp.monitoring.create_dashboard": self._mon_create_dashboard,
            "gcp.monitoring.delete_dashboard": self._mon_delete_dashboard,
            "gcp.monitoring.update_dashboard": self._mon_update_dashboard,
            "gcp.monitoring.get_metric_descriptor": self._mon_get_metric,
            "gcp.monitoring.update_notification_channel": self._mon_update_channel,
            "gcp.monitoring.update_uptime_check": self._mon_update_uptime,
            "gcp.monitoring.create_metric_descriptor": self._mon_create_metric,
            "gcp.monitoring.delete_metric_descriptor": self._mon_delete_metric,
            "gcp.cloudbuild.list_worker_pools": self._cb_list_worker_pools,
            "gcp.cloudbuild.get_worker_pool": self._cb_get_worker_pool,
            "gcp.cloudbuild.create_worker_pool": self._cb_create_worker_pool,
            "gcp.cloudbuild.delete_worker_pool": self._cb_delete_worker_pool,
            "gcp.cloudbuild.update_worker_pool": self._cb_update_worker_pool,
            "gcp.cloudbuild.list_connections": self._cb_list_connections,
            "gcp.cloudbuild.get_connection": self._cb_get_connection,
            "gcp.cloudbuild.delete_connection": self._cb_delete_connection,
            "gcp.cloudbuild.list_repositories": self._cb_list_repositories,
            "gcp.dns.update_managed_zone": self._dns_update_zone,
            "gcp.dns.list_policies": self._dns_list_policies,
            "gcp.dns.get_policy": self._dns_get_policy,
            "gcp.dns.create_policy": self._dns_create_policy,
            "gcp.dns.delete_policy": self._dns_delete_policy,
            "gcp.dns.list_response_policies": self._dns_list_response_policies,
            "gcp.dns.create_response_policy": self._dns_create_response_policy,
            "gcp.dns.delete_response_policy": self._dns_delete_response_policy,
            "gcp.dns.get_response_policy": self._dns_get_response_policy,
            "gcp.dns.list_response_policy_rules": self._dns_list_rp_rules,
            "gcp.dns.create_response_policy_rule": self._dns_create_rp_rule,
            "gcp.dns.delete_response_policy_rule": self._dns_delete_rp_rule,
            "gcp.kms.list_key_rings": self._kms_list_rings,
            "gcp.kms.get_key_ring": self._kms_get_ring,
            "gcp.kms.create_key_ring": self._kms_create_ring,
            "gcp.kms.list_crypto_keys": self._kms_list_keys,
            "gcp.kms.get_crypto_key": self._kms_get_key,
            "gcp.kms.create_crypto_key": self._kms_create_key,
            "gcp.kms.update_crypto_key": self._kms_update_key,
            "gcp.kms.list_crypto_key_versions": self._kms_list_versions,
            "gcp.kms.create_crypto_key_version": self._kms_create_version,
            "gcp.kms.set_primary_version": self._kms_set_primary,
            "gcp.kms.enable_crypto_key_version": self._kms_enable_crypto_key_version,
            "gcp.kms.disable_crypto_key_version": self._kms_disable_crypto_key_version,
            "gcp.kms.destroy_crypto_key_version": self._kms_destroy_crypto_key_version,
            "gcp.kms.restore_crypto_key_version": self._kms_restore_crypto_key_version,
            "gcp.kms.get_public_key": self._kms_get_public_key,
            "gcp.kms.encrypt": self._kms_encrypt,
            "gcp.kms.get_crypto_key_iam_policy": self._kms_get_key_iam,
            "gcp.kms.set_crypto_key_iam_policy": self._kms_set_key_iam,
            "gcp.tasks.list_queues": self._tasks_list_queues,
            "gcp.tasks.get_queue": self._tasks_get_queue,
            "gcp.tasks.create_queue": self._tasks_create_queue,
            "gcp.tasks.update_queue": self._tasks_update_queue,
            "gcp.tasks.delete_queue": self._tasks_delete_queue,
            "gcp.tasks.pause_queue": self._tasks_pause_queue,
            "gcp.tasks.resume_queue": self._tasks_resume_queue,
            "gcp.tasks.purge_queue": self._tasks_purge_queue,
            "gcp.tasks.list_tasks": self._tasks_list_tasks,
            "gcp.tasks.get_task": self._tasks_get_task,
            "gcp.tasks.create_task": self._tasks_create_task,
            "gcp.tasks.delete_task": self._tasks_delete_task,
            "gcp.tasks.run_task": self._tasks_run_task,
            "gcp.workflows.list": self._wf_list,
            "gcp.workflows.get": self._wf_get,
            "gcp.workflows.create": self._wf_create,
            "gcp.workflows.update": self._wf_update,
            "gcp.workflows.delete": self._wf_delete,
            "gcp.workflows.list_executions": self._wf_list_executions,
            "gcp.workflows.get_execution": self._wf_get_execution,
            "gcp.workflows.run": self._wf_run,
            "gcp.workflows.cancel_execution": self._wf_cancel_execution,
            "gcp.functions.get_iam_policy": self._functions_get_iam,
            "gcp.functions.set_iam_policy": self._functions_set_iam,
            # Tokeninfo (verify probe)
            "gcp.tokeninfo": self._tokeninfo,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        token = _CALL_PROJECT.set(
            params.get("project_id") or credentials.get("project_id")
        )
        try:
            return handler(params, credentials)
        finally:
            _CALL_PROJECT.reset(token)

    # --- HTTP ---------------------------------------------------------------

    def _request(
        self, method: str, service: str, path: str, credentials: dict, **kwargs
    ) -> dict:
        if not credentials.get("access_token"):
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        url = self.endpoints[service] + path
        headers = {
            "Authorization": f"Bearer {credentials['access_token']}",
            "Content-Type": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, url, headers=headers, **kwargs)

        if not resp.content or resp.status_code == 204:
            return {}
        return resp.json()

    # --- Cloud Storage ------------------------------------------------------

    def _require_project(self, credentials: dict, params: dict) -> str:
        project = params.get("project_id") or credentials.get("project_id")
        if not project:
            raise ExecutionError(
                BAD_REQUEST, "project_id is required (in params or credentials)"
            )
        return project

    def _storage_list_buckets(self, params: dict, credentials: dict) -> dict:
        project = self._require_project(credentials, params)
        query = {"project": project}
        if params.get("prefix"):
            query["prefix"] = params["prefix"]
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request("GET", "storage", "/b", credentials, params=query)
        return {
            "buckets": [
                {
                    "name": b.get("name"),
                    "location": b.get("location"),
                    "storage_class": b.get("storageClass"),
                    "created": b.get("timeCreated"),
                    "updated": b.get("updated"),
                }
                for b in data.get("items", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _storage_list_objects(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        if not bucket:
            raise ExecutionError(BAD_REQUEST, "bucket is required")
        query = {}
        if params.get("prefix"):
            query["prefix"] = params["prefix"]
        if params.get("max_results"):
            query["maxResults"] = min(int(params["max_results"]), 1000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request(
            "GET",
            "storage",
            f"/b/{_seg(bucket, 'bucket')}/o",
            credentials,
            params=query,
        )
        return {
            "objects": [
                {
                    "name": o.get("name"),
                    "bucket": o.get("bucket"),
                    "size": int(o["size"]) if o.get("size") else None,
                    "content_type": o.get("contentType"),
                    "etag": o.get("etag"),
                    "md5_hash": o.get("md5Hash"),
                    "updated": o.get("updated"),
                    "storage_class": o.get("storageClass"),
                }
                for o in data.get("items", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _storage_get_object(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        obj = params.get("object")
        if not bucket or not obj:
            raise ExecutionError(BAD_REQUEST, "bucket and object are required")
        data = self._request(
            "GET",
            "storage",
            f"/b/{_seg(bucket, 'bucket')}/o/{_qs(obj)}",
            credentials,
        )
        return {
            "object": {
                "name": data.get("name"),
                "bucket": data.get("bucket"),
                "size": int(data["size"]) if data.get("size") else None,
                "content_type": data.get("contentType"),
                "etag": data.get("etag"),
                "md5_hash": data.get("md5Hash"),
                "updated": data.get("updated"),
                "storage_class": data.get("storageClass"),
                "metadata": data.get("metadata", {}),
            }
        }

    def _storage_delete_object(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        obj = params.get("object")
        if not bucket or not obj:
            raise ExecutionError(BAD_REQUEST, "bucket and object are required")
        self._request(
            "DELETE",
            "storage",
            f"/b/{_seg(bucket, 'bucket')}/o/{_qs(obj)}",
            credentials,
        )
        return {"status": "deleted", "bucket": bucket, "object": obj}

    # --- Compute Engine -----------------------------------------------------

    def _compute_list_instances(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = params.get("zone")
        if not zone:
            raise ExecutionError(BAD_REQUEST, "zone is required")
        query = {}
        if params.get("filter"):
            query["filter"] = params["filter"]
        if params.get("max_results"):
            query["maxResults"] = min(int(params["max_results"]), 500)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/zones/{_seg(zone, 'zone')}/instances",
            credentials,
            params=query,
        )
        return {
            "instances": [_compute_instance(i) for i in data.get("items", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _compute_get_instance(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = params.get("zone")
        name = params.get("name")
        if not zone or not name:
            raise ExecutionError(BAD_REQUEST, "zone and name are required")
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/zones/{_seg(zone, 'zone')}/instances/{_seg(name, 'name')}",
            credentials,
        )
        return {"instance": _compute_instance(data)}

    def _compute_start_instance(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = params.get("zone")
        name = params.get("name")
        if not zone or not name:
            raise ExecutionError(BAD_REQUEST, "zone and name are required")
        data = self._request(
            "POST",
            "compute",
            f"/projects/{project}/zones/{_seg(zone, 'zone')}/instances/{_seg(name, 'name')}/start",
            credentials,
        )
        return {
            "status": "accepted",
            "operation": data.get("name"),
            "operation_status": data.get("status"),
        }

    def _compute_stop_instance(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = params.get("zone")
        name = params.get("name")
        if not zone or not name:
            raise ExecutionError(BAD_REQUEST, "zone and name are required")
        data = self._request(
            "POST",
            "compute",
            f"/projects/{project}/zones/{_seg(zone, 'zone')}/instances/{_seg(name, 'name')}/stop",
            credentials,
        )
        return {
            "status": "accepted",
            "operation": data.get("name"),
            "operation_status": data.get("status"),
        }

    # --- Cloud Functions (Gen 2) -------------------------------------------

    def _functions_list(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        location = params.get("location", "-")
        query = {}
        if params.get("page_size"):
            query["pageSize"] = min(int(params["page_size"]), 1000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request(
            "GET",
            "cloudfunctions",
            f"/projects/{project}/locations/{_seg(location, 'location')}/functions",
            credentials,
            params=query,
        )
        return {
            "functions": [
                {
                    "name": f.get("name"),
                    "state": f.get("state"),
                    "url": f.get("url"),
                    "environment": f.get("environment"),
                    "update_time": f.get("updateTime"),
                    "build_config": {
                        "runtime": f.get("buildConfig", {}).get("runtime"),
                        "entry_point": f.get("buildConfig", {}).get("entryPoint"),
                    },
                }
                for f in data.get("functions", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _functions_get(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        location = params.get("location")
        name = params.get("name")
        if not location or not name:
            raise ExecutionError(BAD_REQUEST, "location and name are required")
        data = self._request(
            "GET",
            "cloudfunctions",
            f"/projects/{project}/locations/{_seg(location, 'location')}/functions/{_seg(name, 'name')}",
            credentials,
        )
        return {
            "function": {
                "name": data.get("name"),
                "state": data.get("state"),
                "url": data.get("url"),
                "environment": data.get("environment"),
                "update_time": data.get("updateTime"),
                "build_config": data.get("buildConfig", {}),
                "service_config": data.get("serviceConfig", {}),
            }
        }

    # --- Cloud Logging ------------------------------------------------------

    def _logging_list_entries(self, params: dict, credentials: dict) -> dict:
        project = self._require_project(credentials, params)
        body = {"resourceNames": [f"projects/{project}"]}
        if params.get("filter"):
            body["filter"] = params["filter"]
        if params.get("order_by"):
            body["orderBy"] = params["order_by"]
        if params.get("page_size"):
            body["pageSize"] = min(int(params["page_size"]), 1000)
        if params.get("page_token"):
            body["pageToken"] = params["page_token"]
        data = self._request(
            "POST",
            "logging",
            "/entries:list",
            credentials,
            json=body,
        )
        return {
            "entries": [
                {
                    "log_name": e.get("logName"),
                    "severity": e.get("severity"),
                    "timestamp": e.get("timestamp"),
                    "resource_type": e.get("resource", {}).get("type"),
                    "text_payload": e.get("textPayload"),
                    "json_payload": e.get("jsonPayload"),
                    "insert_id": e.get("insertId"),
                }
                for e in data.get("entries", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Resource Manager ---------------------------------------------------

    def _projects_list(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("parent"):
            query["parent"] = params["parent"]
        if params.get("page_size"):
            query["pageSize"] = min(int(params["page_size"]), 1000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request("GET", "crm", "/projects", credentials, params=query)
        return {
            "projects": [
                {
                    "name": p.get("name"),
                    "project_id": p.get("projectId"),
                    "display_name": p.get("displayName"),
                    "state": p.get("state"),
                    "create_time": p.get("createTime"),
                    "parent": p.get("parent"),
                }
                for p in data.get("projects", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _projects_get(self, params: dict, credentials: dict) -> dict:
        project = params.get("project_id") or credentials.get("project_id")
        if not project:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        data = self._request(
            "GET", "crm", f"/projects/{_seg(project, 'project_id')}", credentials
        )
        return {
            "project": {
                "name": data.get("name"),
                "project_id": data.get("projectId"),
                "display_name": data.get("displayName"),
                "state": data.get("state"),
                "create_time": data.get("createTime"),
                "parent": data.get("parent"),
            }
        }

    # --- Storage extras -----------------------------------------------------

    def _storage_get_object_body(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        obj = params.get("object")
        if not bucket or not obj:
            raise ExecutionError(BAD_REQUEST, "bucket and object are required")

        headers = {}
        if params.get("range"):
            headers["Range"] = params["range"]
        # Make a raw call so we can read bytes; alt=media returns the object body.
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        url = (
            self.endpoints["storage"]
            + f"/b/{_seg(bucket, 'bucket')}/o/{_qs(obj)}?alt=media"
        )
        req_headers = {"Authorization": f"Bearer {token}", **headers}
        resp = self.http.request("GET", url, headers=req_headers)
        body = resp.content or b""

        as_mode = params.get("as")
        if as_mode == "text":
            return {
                "object": obj,
                "bucket": bucket,
                "encoding": "utf8",
                "content": body.decode("utf-8", errors="replace"),
            }
        if as_mode == "base64":
            return {
                "object": obj,
                "bucket": bucket,
                "encoding": "base64",
                "content": base64.b64encode(body).decode("ascii"),
            }
        # Auto-detect — try utf-8, fall back to base64.
        try:
            text = body.decode("utf-8")
            return {
                "object": obj,
                "bucket": bucket,
                "encoding": "utf8",
                "content": text,
            }
        except UnicodeDecodeError:
            return {
                "object": obj,
                "bucket": bucket,
                "encoding": "base64",
                "content": base64.b64encode(body).decode("ascii"),
            }

    def _storage_put_object(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        obj = params.get("object")
        content = params.get("content")
        if not bucket or not obj:
            raise ExecutionError(BAD_REQUEST, "bucket and object are required")
        if content is None:
            raise ExecutionError(BAD_REQUEST, "content is required")

        encoding = params.get("content_encoding", "utf8")
        if encoding == "base64":
            body = base64.b64decode(content)
        else:
            body = content.encode("utf-8")

        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        url = (
            self.endpoints["storage_upload"]
            + f"/b/{_seg(bucket, 'bucket')}/o?uploadType=media&name={_qs(obj)}"
        )
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": params.get("content_type", "application/octet-stream"),
        }
        resp = self.http.request("POST", url, headers=headers, data=body)
        if not resp.content:
            return {"status": "uploaded", "bucket": bucket, "object": obj}
        data = resp.json()
        result = {
            "status": "uploaded",
            "bucket": data.get("bucket", bucket),
            "object": data.get("name", obj),
            "size": int(data["size"]) if data.get("size") else None,
            "etag": data.get("etag"),
            "md5_hash": data.get("md5Hash"),
            "generation": data.get("generation"),
        }
        # metadata patch via separate call would be nicer; on insert with media
        # upload, only the basic metadata fields can be set inline. Pass-through
        # the upstream object metadata for visibility.
        if params.get("metadata"):
            result["metadata_requested"] = params["metadata"]
        return result

    def _storage_create_bucket(self, params: dict, credentials: dict) -> dict:
        project = self._require_project(credentials, params)
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")

        body = {"name": name}
        if params.get("location"):
            body["location"] = params["location"]
        if params.get("storage_class"):
            body["storageClass"] = params["storage_class"]
        data = self._request(
            "POST",
            "storage",
            "/b",
            credentials,
            params={"project": project},
            json=body,
        )
        return {
            "bucket": {
                "name": data.get("name"),
                "location": data.get("location"),
                "storage_class": data.get("storageClass"),
                "created": data.get("timeCreated"),
            }
        }

    def _storage_delete_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = params.get("bucket")
        if not bucket:
            raise ExecutionError(BAD_REQUEST, "bucket is required")
        self._request("DELETE", "storage", f"/b/{_seg(bucket, 'bucket')}", credentials)
        return {"status": "deleted", "bucket": bucket}

    # --- Compute extras ----------------------------------------------------

    def _compute_reset_instance(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = params.get("zone")
        name = params.get("name")
        if not zone or not name:
            raise ExecutionError(BAD_REQUEST, "zone and name are required")
        data = self._request(
            "POST",
            "compute",
            f"/projects/{project}/zones/{_seg(zone, 'zone')}/instances/{_seg(name, 'name')}/reset",
            credentials,
        )
        return {
            "status": "accepted",
            "operation": data.get("name"),
            "operation_status": data.get("status"),
        }

    def _compute_list_zones(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = {}
        if params.get("filter"):
            query["filter"] = params["filter"]
        data = self._request(
            "GET", "compute", f"/projects/{project}/zones", credentials, params=query
        )
        return {
            "zones": [
                {
                    "name": z.get("name"),
                    "region": z.get("region"),
                    "status": z.get("status"),
                    "description": z.get("description"),
                }
                for z in data.get("items", [])
            ]
        }

    def _compute_list_regions(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET", "compute", f"/projects/{project}/regions", credentials
        )
        return {
            "regions": [
                {
                    "name": r.get("name"),
                    "status": r.get("status"),
                    "zones": r.get("zones", []),
                }
                for r in data.get("items", [])
            ]
        }

    def _compute_list_disks(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = params.get("zone")
        if not zone:
            raise ExecutionError(BAD_REQUEST, "zone is required")
        query = {}
        if params.get("filter"):
            query["filter"] = params["filter"]
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/zones/{_seg(zone, 'zone')}/disks",
            credentials,
            params=query,
        )
        return {
            "disks": [
                {
                    "name": d.get("name"),
                    "size_gb": int(d["sizeGb"]) if d.get("sizeGb") else None,
                    "type": d.get("type"),
                    "status": d.get("status"),
                    "source_image": d.get("sourceImage"),
                    "users": d.get("users", []),
                    "creation_timestamp": d.get("creationTimestamp"),
                }
                for d in data.get("items", [])
            ]
        }

    def _compute_create_snapshot(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = params.get("zone")
        disk = params.get("disk")
        snapshot_name = params.get("snapshot_name")
        if not zone or not disk or not snapshot_name:
            raise ExecutionError(
                BAD_REQUEST, "zone, disk, and snapshot_name are required"
            )

        body = {"name": snapshot_name}
        data = self._request(
            "POST",
            "compute",
            f"/projects/{project}/zones/{_seg(zone, 'zone')}/disks/{_seg(disk, 'disk')}/createSnapshot",
            credentials,
            json=body,
        )
        return {
            "status": "accepted",
            "operation": data.get("name"),
            "operation_status": data.get("status"),
        }

    # --- Cloud Functions call ---------------------------------------------

    def _functions_call(self, params: dict, credentials: dict) -> dict:
        project = self._require_project(credentials, params)
        location = params.get("location")
        name = params.get("name")
        if not location or not name:
            raise ExecutionError(BAD_REQUEST, "location and name are required")

        payload = params.get("data") if params.get("data") is not None else {}
        data = self._request(
            "POST",
            "cloudfunctions_v1",
            f"/projects/{_seg(project, 'project_id')}/locations/"
            f"{_seg(location, 'location')}/functions/{_seg(name, 'name')}:call",
            credentials,
            json={"data": json.dumps(payload)},
        )
        return {
            "result": data.get("result"),
            "error": data.get("error"),
            "execution_id": data.get("executionId"),
        }

    # --- Cloud Run ---------------------------------------------------------

    def _run_list_services(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        location = params.get("location")
        if not location:
            raise ExecutionError(BAD_REQUEST, "location is required")
        query = {}
        if params.get("page_size"):
            query["pageSize"] = min(int(params["page_size"]), 1000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request(
            "GET",
            "run",
            f"/projects/{project}/locations/{_seg(location, 'location')}/services",
            credentials,
            params=query,
        )
        return {
            "services": [
                {
                    "name": s.get("name"),
                    "uid": s.get("uid"),
                    "uri": s.get("uri"),
                    "latest_ready_revision": s.get("latestReadyRevision"),
                    "creator": s.get("creator"),
                    "creation_time": s.get("createTime"),
                    "update_time": s.get("updateTime"),
                }
                for s in data.get("services", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _run_get_service(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        location = params.get("location")
        name = params.get("name")
        if not location or not name:
            raise ExecutionError(BAD_REQUEST, "location and name are required")
        data = self._request(
            "GET",
            "run",
            f"/projects/{project}/locations/{_seg(location, 'location')}/services/{_seg(name, 'name')}",
            credentials,
        )
        return {
            "service": {
                "name": data.get("name"),
                "uid": data.get("uid"),
                "uri": data.get("uri"),
                "latest_ready_revision": data.get("latestReadyRevision"),
                "creation_time": data.get("createTime"),
                "update_time": data.get("updateTime"),
                "template": data.get("template", {}),
                "traffic": data.get("traffic", []),
            }
        }

    # --- BigQuery ----------------------------------------------------------

    def _bq_list_datasets(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = {}
        if params.get("max_results"):
            query["maxResults"] = min(int(params["max_results"]), 1000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request(
            "GET",
            "bigquery",
            f"/projects/{project}/datasets",
            credentials,
            params=query,
        )
        return {
            "datasets": [
                {
                    "id": d.get("id"),
                    "dataset_id": (d.get("datasetReference", {}) or {}).get(
                        "datasetId"
                    ),
                    "project_id": (d.get("datasetReference", {}) or {}).get(
                        "projectId"
                    ),
                    "location": d.get("location"),
                }
                for d in data.get("datasets", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _bq_list_tables(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        dataset_id = params.get("dataset_id")
        if not dataset_id:
            raise ExecutionError(BAD_REQUEST, "dataset_id is required")
        query = {}
        if params.get("max_results"):
            query["maxResults"] = min(int(params["max_results"]), 1000)
        data = self._request(
            "GET",
            "bigquery",
            f"/projects/{project}/datasets/{_seg(dataset_id, 'dataset_id')}/tables",
            credentials,
            params=query,
        )
        return {
            "tables": [
                {
                    "id": t.get("id"),
                    "table_id": (t.get("tableReference", {}) or {}).get("tableId"),
                    "type": t.get("type"),
                    "creation_time": t.get("creationTime"),
                }
                for t in data.get("tables", [])
            ]
        }

    def _bq_query(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query_text = params.get("query")
        if not query_text:
            raise ExecutionError(BAD_REQUEST, "query is required")
        body = {
            "query": query_text,
            "useLegacySql": bool(params.get("use_legacy_sql", False)),
        }
        if params.get("max_results"):
            body["maxResults"] = int(params["max_results"])
        if params.get("timeout_ms") is not None:
            body["timeoutMs"] = int(params["timeout_ms"])

        data = self._request(
            "POST",
            "bigquery",
            f"/projects/{project}/queries",
            credentials,
            json=body,
        )
        return {
            "job_complete": data.get("jobComplete"),
            "total_rows": int(data["totalRows"]) if data.get("totalRows") else None,
            "schema": data.get("schema", {}),
            "rows": data.get("rows", []),
            "page_token": data.get("pageToken"),
        }

    # --- Pub/Sub -----------------------------------------------------------

    def _pubsub_list_topics(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = {}
        if params.get("page_size"):
            query["pageSize"] = min(int(params["page_size"]), 1000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request(
            "GET", "pubsub", f"/projects/{project}/topics", credentials, params=query
        )
        return {
            "topics": [
                {"name": t.get("name"), "labels": t.get("labels", {})}
                for t in data.get("topics", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _pubsub_publish(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        topic = params.get("topic")
        data_payload = params.get("data")
        if not topic:
            raise ExecutionError(BAD_REQUEST, "topic is required")
        if data_payload is None:
            raise ExecutionError(BAD_REQUEST, "data is required")

        # Pub/Sub publish requires base64-encoded data.
        encoded = base64.b64encode(data_payload.encode("utf-8")).decode("ascii")
        message = {"data": encoded}
        if params.get("attributes"):
            message["attributes"] = params["attributes"]

        body = {"messages": [message]}
        data = self._request(
            "POST",
            "pubsub",
            f"/projects/{project}/topics/{_seg(topic, 'topic')}:publish",
            credentials,
            json=body,
        )
        return {"message_ids": data.get("messageIds", [])}

    def _pubsub_list_subs(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        topic = params.get("topic")
        query = {}
        if params.get("page_size"):
            query["pageSize"] = min(int(params["page_size"]), 1000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]

        if topic:
            path = f"/projects/{project}/topics/{_seg(topic, 'topic')}/subscriptions"
        else:
            path = f"/projects/{project}/subscriptions"
        data = self._request("GET", "pubsub", path, credentials, params=query)
        if topic:
            # Returns a list of subscription name strings.
            return {
                "subscriptions": [{"name": s} for s in data.get("subscriptions", [])],
                "next_page_token": data.get("nextPageToken"),
            }
        return {
            "subscriptions": [
                {"name": s.get("name"), "topic": s.get("topic")}
                for s in data.get("subscriptions", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Cloud Storage: buckets and object management ----------------------

    def _storage_get_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        data = self._request("GET", "storage", f"/b/{bucket}", credentials)
        return {"bucket": _bucket_detail(data)}

    def _storage_update_bucket(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        body = {}
        if params.get("labels") is not None:
            body["labels"] = params["labels"]
        if params.get("versioning_enabled") is not None:
            body["versioning"] = {"enabled": bool(params["versioning_enabled"])}
        if params.get("storage_class"):
            body["storageClass"] = params["storage_class"]
        if params.get("uniform_access") is not None:
            body["iamConfiguration"] = {
                "uniformBucketLevelAccess": {"enabled": bool(params["uniform_access"])}
            }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", "storage", f"/b/{bucket}", credentials, json=body)
        return {"bucket": _bucket_detail(data)}

    def _storage_get_bucket_iam(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        data = self._request(
            "GET",
            "storage",
            f"/b/{bucket}/iam",
            credentials,
            params={"optionsRequestedPolicyVersion": 3},
        )
        return {
            "bindings": data.get("bindings", []),
            "etag": data.get("etag"),
            "version": data.get("version"),
        }

    def _storage_copy_object(self, params: dict, credentials: dict) -> dict:
        src_bucket = _seg(params.get("source_bucket"), "source_bucket")
        dst_bucket = _seg(params.get("destination_bucket"), "destination_bucket")
        src_obj = params.get("source_object")
        dst_obj = params.get("destination_object")
        if not src_obj or not dst_obj:
            raise ExecutionError(
                BAD_REQUEST, "source_object and destination_object are required"
            )
        query = {}
        if params.get("rewrite_token"):
            query["rewriteToken"] = params["rewrite_token"]
        data = self._request(
            "POST",
            "storage",
            f"/b/{src_bucket}/o/{_qs(src_obj)}/rewriteTo/b/{dst_bucket}/o/{_qs(dst_obj)}",
            credentials,
            params=query,
            json={},
        )
        resource = data.get("resource") or {}
        return {
            "done": bool(data.get("done")),
            "rewrite_token": data.get("rewriteToken"),
            "total_bytes_rewritten": _int(data.get("totalBytesRewritten")),
            "object_size": _int(data.get("objectSize")),
            "object": _object_summary(resource) if resource else None,
        }

    def _storage_compose_object(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        dst_obj = params.get("destination_object")
        sources = params.get("source_objects") or []
        if not dst_obj:
            raise ExecutionError(BAD_REQUEST, "destination_object is required")
        if not sources or len(sources) > 32:
            raise ExecutionError(BAD_REQUEST, "source_objects needs 1 to 32 names")
        body = {"sourceObjects": [{"name": name} for name in sources]}
        if params.get("content_type"):
            body["destination"] = {"contentType": params["content_type"]}
        data = self._request(
            "POST",
            "storage",
            f"/b/{bucket}/o/{_qs(dst_obj)}/compose",
            credentials,
            json=body,
        )
        return {"object": _object_summary(data)}

    def _storage_patch_object(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        obj = params.get("object")
        if not obj:
            raise ExecutionError(BAD_REQUEST, "object is required")
        body = {}
        if params.get("metadata") is not None:
            body["metadata"] = params["metadata"]
        if params.get("content_type"):
            body["contentType"] = params["content_type"]
        if params.get("cache_control"):
            body["cacheControl"] = params["cache_control"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH", "storage", f"/b/{bucket}/o/{_qs(obj)}", credentials, json=body
        )
        return {
            "object": {**_object_summary(data), "metadata": data.get("metadata", {})}
        }

    def _storage_list_notifications(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        data = self._request(
            "GET", "storage", f"/b/{bucket}/notificationConfigs", credentials
        )
        return {
            "notifications": [
                {
                    "id": n.get("id"),
                    "topic": n.get("topic"),
                    "event_types": n.get("event_types", []),
                    "payload_format": n.get("payload_format"),
                    "object_name_prefix": n.get("object_name_prefix"),
                }
                for n in data.get("items", [])
            ]
        }

    # --- Compute Engine: lifecycle, disks, snapshots, network --------------

    def _project(self, credentials: dict, params: dict) -> str:
        return _seg(self._require_project(credentials, params), "project_id")

    def _compute_instance_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        name = _seg(params.get("name"), "name")
        return f"/projects/{project}/zones/{zone}/instances/{name}"

    def _compute_list(self, path: str, params: dict, credentials: dict, shape) -> dict:
        data = self._request(
            "GET",
            "compute",
            path,
            credentials,
            params=_page(params, 500, "maxResults"),
        )
        return {
            "items": [shape(i) for i in data.get("items", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _compute_aggregated_instances(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/aggregated/instances",
            credentials,
            params={**_page(params, 500, "maxResults"), "returnPartialSuccess": True},
        )
        instances = []
        for scoped in (data.get("items") or {}).values():
            instances.extend(_compute_instance(i) for i in scoped.get("instances", []))
        return {
            "instances": instances,
            "next_page_token": data.get("nextPageToken"),
            "unreachable": data.get("unreachables", []),
        }

    def _compute_delete_instance(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        return _compute_op(self._request("DELETE", "compute", path, credentials))

    def _compute_suspend_instance(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        data = self._request("POST", "compute", f"{path}/suspend", credentials)
        return _compute_op(data)

    def _compute_resume_instance(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        data = self._request("POST", "compute", f"{path}/resume", credentials)
        return _compute_op(data)

    def _compute_set_labels(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        labels = params.get("labels")
        if labels is None:
            raise ExecutionError(BAD_REQUEST, "labels is required")
        current = self._request("GET", "compute", path, credentials)
        body = {"labels": labels, "labelFingerprint": current.get("labelFingerprint")}
        data = self._request(
            "POST", "compute", f"{path}/setLabels", credentials, json=body
        )
        return _compute_op(data)

    def _compute_set_machine_type(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        zone = _seg(params.get("zone"), "zone")
        machine_type = _seg(params.get("machine_type"), "machine_type")
        body = {"machineType": f"zones/{zone}/machineTypes/{machine_type}"}
        data = self._request(
            "POST", "compute", f"{path}/setMachineType", credentials, json=body
        )
        return _compute_op(data)

    def _compute_serial_output(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        query = {"port": int(params.get("port", 1))}
        if params.get("start") is not None:
            query["start"] = int(params["start"])
        data = self._request(
            "GET", "compute", f"{path}/serialPort", credentials, params=query
        )
        return {
            "contents": data.get("contents", ""),
            "start": _int(data.get("start")),
            "next": _int(data.get("next")),
        }

    def _compute_disk_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        disk = _seg(params.get("disk"), "disk")
        return f"/projects/{project}/zones/{zone}/disks/{disk}"

    def _compute_get_disk(self, params: dict, credentials: dict) -> dict:
        path = self._compute_disk_path(params, credentials)
        return {
            "disk": _compute_disk(self._request("GET", "compute", path, credentials))
        }

    def _compute_resize_disk(self, params: dict, credentials: dict) -> dict:
        path = self._compute_disk_path(params, credentials)
        if not params.get("size_gb"):
            raise ExecutionError(BAD_REQUEST, "size_gb is required")
        body = {"sizeGb": str(int(params["size_gb"]))}
        data = self._request(
            "POST", "compute", f"{path}/resize", credentials, json=body
        )
        return _compute_op(data)

    def _compute_delete_disk(self, params: dict, credentials: dict) -> dict:
        path = self._compute_disk_path(params, credentials)
        return _compute_op(self._request("DELETE", "compute", path, credentials))

    def _compute_list_snapshots(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._compute_list(
            f"/projects/{project}/global/snapshots", params, credentials, _snapshot
        )
        return {"snapshots": data["items"], "next_page_token": data["next_page_token"]}

    def _compute_get_snapshot(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("snapshot"), "snapshot")
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/global/snapshots/{name}",
            credentials,
        )
        return {"snapshot": _snapshot(data)}

    def _compute_delete_snapshot(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("snapshot"), "snapshot")
        data = self._request(
            "DELETE",
            "compute",
            f"/projects/{project}/global/snapshots/{name}",
            credentials,
        )
        return _compute_op(data)

    def _compute_list_images(self, params: dict, credentials: dict) -> dict:
        project = _seg(
            params.get("image_project") or self._require_project(credentials, params),
            "image_project",
        )
        data = self._compute_list(
            f"/projects/{project}/global/images",
            params,
            credentials,
            lambda i: {
                "name": i.get("name"),
                "family": i.get("family"),
                "status": i.get("status"),
                "disk_size_gb": _int(i.get("diskSizeGb")),
                "architecture": i.get("architecture"),
                "deprecated": (i.get("deprecated") or {}).get("state"),
                "self_link": i.get("selfLink"),
                "creation_timestamp": i.get("creationTimestamp"),
            },
        )
        return {"images": data["items"], "next_page_token": data["next_page_token"]}

    def _compute_list_machine_types(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        data = self._compute_list(
            f"/projects/{project}/zones/{zone}/machineTypes",
            params,
            credentials,
            lambda m: {
                "name": m.get("name"),
                "description": m.get("description"),
                "guest_cpus": m.get("guestCpus"),
                "memory_mb": m.get("memoryMb"),
                "is_shared_cpu": m.get("isSharedCpu", False),
            },
        )
        return {
            "machine_types": data["items"],
            "next_page_token": data["next_page_token"],
        }

    def _compute_list_networks(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._compute_list(
            f"/projects/{project}/global/networks",
            params,
            credentials,
            _network,
        )
        return {"networks": data["items"], "next_page_token": data["next_page_token"]}

    def _compute_list_subnetworks(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        data = self._compute_list(
            f"/projects/{project}/regions/{region}/subnetworks",
            params,
            credentials,
            _subnetwork,
        )
        return {
            "subnetworks": data["items"],
            "next_page_token": data["next_page_token"],
        }

    def _compute_list_firewalls(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._compute_list(
            f"/projects/{project}/global/firewalls", params, credentials, _firewall
        )
        return {"firewalls": data["items"], "next_page_token": data["next_page_token"]}

    def _compute_create_firewall(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = params.get("name")
        allowed = params.get("allowed") or []
        denied = params.get("denied") or []
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        if not allowed and not denied:
            raise ExecutionError(BAD_REQUEST, "allowed or denied rules are required")
        network = _seg(params.get("network") or "default", "network")
        body = {
            "name": name,
            "network": f"projects/{project}/global/networks/{network}",
            "direction": params.get("direction", "INGRESS"),
        }
        if allowed:
            body["allowed"] = [_fw_rule(r) for r in allowed]
        if denied:
            body["denied"] = [_fw_rule(r) for r in denied]
        for src, dst in (
            ("source_ranges", "sourceRanges"),
            ("destination_ranges", "destinationRanges"),
            ("target_tags", "targetTags"),
            ("source_tags", "sourceTags"),
        ):
            if params.get(src):
                body[dst] = params[src]
        if params.get("priority") is not None:
            body["priority"] = int(params["priority"])
        if params.get("description"):
            body["description"] = params["description"]
        data = self._request(
            "POST",
            "compute",
            f"/projects/{project}/global/firewalls",
            credentials,
            json=body,
        )
        return _compute_op(data)

    def _compute_get_firewall(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("firewall"), "firewall")
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/global/firewalls/{name}",
            credentials,
        )
        return {"firewall": _firewall(data)}

    def _compute_get_network(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("network"), "network")
        data = self._request(
            "GET", "compute", f"/projects/{project}/global/networks/{name}", credentials
        )
        return {"network": _network(data)}

    def _compute_get_subnetwork(self, params: dict, credentials: dict) -> dict:
        path = self._compute_subnet_path(params, credentials)
        data = self._request("GET", "compute", path, credentials)
        return {"subnetwork": _subnetwork(data)}

    def _compute_get_address(self, params: dict, credentials: dict) -> dict:
        base = self._compute_address_base(params, credentials)
        address = _seg(params.get("address_name"), "address_name")
        data = self._request(
            "GET", "compute", f"{base}/addresses/{address}", credentials
        )
        return {"address": _address(data)}

    def _compute_delete_firewall(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("firewall"), "firewall")
        data = self._request(
            "DELETE",
            "compute",
            f"/projects/{project}/global/firewalls/{name}",
            credentials,
        )
        return _compute_op(data)

    def _compute_list_addresses(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if params.get("region"):
            region = _seg(params["region"], "region")
            path = f"/projects/{project}/regions/{region}/addresses"
        else:
            path = f"/projects/{project}/global/addresses"
        data = self._compute_list(
            path,
            params,
            credentials,
            _address,
        )
        return {"addresses": data["items"], "next_page_token": data["next_page_token"]}

    def _compute_get_operation(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        op = _seg(params.get("operation"), "operation")
        if params.get("zone"):
            scope = f"zones/{_seg(params['zone'], 'zone')}"
        elif params.get("region"):
            scope = f"regions/{_seg(params['region'], 'region')}"
        else:
            scope = "global"
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/{scope}/operations/{op}",
            credentials,
        )
        return {
            "operation": {
                "name": data.get("name"),
                "operation_type": data.get("operationType"),
                "status": data.get("status"),
                "progress": data.get("progress"),
                "target_link": data.get("targetLink"),
                "start_time": data.get("startTime"),
                "end_time": data.get("endTime"),
                "error": data.get("error"),
            }
        }

    # --- Cloud Functions: management ----------------------------------------

    def _location_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        location = _seg(params.get("location"), "location")
        return f"/projects/{project}/locations/{location}"

    def _functions_delete(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = _seg(params.get("name"), "name")
        data = self._request(
            "DELETE", "cloudfunctions", f"{base}/functions/{name}", credentials
        )
        return _lro(data)

    def _functions_list_runtimes(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        query = {"filter": params["filter"]} if params.get("filter") else {}
        data = self._request(
            "GET", "cloudfunctions", f"{base}/runtimes", credentials, params=query
        )
        return {
            "runtimes": [
                {
                    "name": r.get("name"),
                    "display_name": r.get("displayName"),
                    "stage": r.get("stage"),
                    "environment": r.get("environment"),
                    "deprecation_date": r.get("deprecationDate"),
                    "decommission_date": r.get("decommissionDate"),
                    "warnings": r.get("warnings", []),
                }
                for r in data.get("runtimes", [])
            ]
        }

    # --- Cloud Run: revisions, jobs, executions -----------------------------

    def _run_service_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/services/{_seg(params.get('service'), 'service')}"

    def _run_job_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/jobs/{_seg(params.get('job'), 'job')}"

    def _run_list(self, path: str, key: str, params: dict, credentials: dict, shape):
        query = _page(params)
        query.pop("filter", None)
        data = self._request("GET", "run", path, credentials, params=query)
        return {
            key: [shape(item) for item in data.get(key, [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _run_delete_service(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = _seg(params.get("name"), "name")
        data = self._request("DELETE", "run", f"{base}/services/{name}", credentials)
        return _lro(data)

    def _run_list_revisions(self, params: dict, credentials: dict) -> dict:
        path = self._run_service_path(params, credentials) + "/revisions"
        return self._run_list(path, "revisions", params, credentials, _run_revision)

    def _run_get_revision(self, params: dict, credentials: dict) -> dict:
        path = self._run_service_path(params, credentials)
        revision = _seg(params.get("revision"), "revision")
        data = self._request("GET", "run", f"{path}/revisions/{revision}", credentials)
        return {"revision": _run_revision(data)}

    def _run_delete_revision(self, params: dict, credentials: dict) -> dict:
        path = self._run_service_path(params, credentials)
        revision = _seg(params.get("revision"), "revision")
        data = self._request(
            "DELETE", "run", f"{path}/revisions/{revision}", credentials
        )
        return _lro(data)

    def _run_list_jobs(self, params: dict, credentials: dict) -> dict:
        path = self._location_path(params, credentials) + "/jobs"
        return self._run_list(path, "jobs", params, credentials, _run_job)

    def _run_get_job(self, params: dict, credentials: dict) -> dict:
        path = self._run_job_path(params, credentials)
        return {"job": _run_job(self._request("GET", "run", path, credentials))}

    def _run_run_job(self, params: dict, credentials: dict) -> dict:
        path = self._run_job_path(params, credentials)
        overrides = {}
        if params.get("args") is not None:
            overrides["containerOverrides"] = [{"args": list(params["args"])}]
        if params.get("task_count") is not None:
            overrides["taskCount"] = int(params["task_count"])
        if params.get("timeout_seconds") is not None:
            overrides["timeout"] = f"{int(params['timeout_seconds'])}s"
        body = {"overrides": overrides} if overrides else {}
        data = self._request("POST", "run", f"{path}:run", credentials, json=body)
        return _lro(data)

    def _run_delete_job(self, params: dict, credentials: dict) -> dict:
        path = self._run_job_path(params, credentials)
        return _lro(self._request("DELETE", "run", path, credentials))

    def _run_list_executions(self, params: dict, credentials: dict) -> dict:
        path = self._run_job_path(params, credentials) + "/executions"
        return self._run_list(path, "executions", params, credentials, _run_execution)

    def _run_get_execution(self, params: dict, credentials: dict) -> dict:
        path = self._run_job_path(params, credentials)
        execution = _seg(params.get("execution"), "execution")
        data = self._request(
            "GET", "run", f"{path}/executions/{execution}", credentials
        )
        return {"execution": _run_execution(data)}

    def _run_cancel_execution(self, params: dict, credentials: dict) -> dict:
        path = self._run_job_path(params, credentials)
        execution = _seg(params.get("execution"), "execution")
        data = self._request(
            "POST", "run", f"{path}/executions/{execution}:cancel", credentials, json={}
        )
        return _lro(data)

    # --- Cloud Logging: logs, sinks, metrics --------------------------------

    def _logging_write_entry(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        log_id = _log_id(params.get("log_id"))
        text = params.get("text")
        payload = params.get("json_payload")
        if text is None and payload is None:
            raise ExecutionError(BAD_REQUEST, "text or json_payload is required")
        entry = {"severity": params.get("severity", "DEFAULT")}
        if payload is not None:
            entry["jsonPayload"] = payload
        else:
            entry["textPayload"] = text
        if params.get("labels"):
            entry["labels"] = params["labels"]
        body = {
            "logName": f"projects/{project}/logs/{log_id}",
            "resource": {
                "type": params.get("resource_type", "global"),
                "labels": params.get("resource_labels") or {},
            },
            "entries": [entry],
        }
        self._request("POST", "logging", "/entries:write", credentials, json=body)
        return {"status": "written", "log_name": body["logName"]}

    def _logging_list_logs(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET", "logging", f"/projects/{project}/logs", credentials, params=query
        )
        return {
            "log_names": data.get("logNames", []),
            "next_page_token": data.get("nextPageToken"),
        }

    def _logging_delete_log(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        log_id = _log_id(params.get("log_id"))
        self._request(
            "DELETE", "logging", f"/projects/{project}/logs/{log_id}", credentials
        )
        return {"status": "deleted", "log_id": urllib.parse.unquote(log_id)}

    def _logging_list_sinks(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET", "logging", f"/projects/{project}/sinks", credentials, params=query
        )
        return {
            "sinks": [_log_sink(s) for s in data.get("sinks", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _logging_get_sink(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        sink = _seg(params.get("sink"), "sink")
        data = self._request(
            "GET", "logging", f"/projects/{project}/sinks/{sink}", credentials
        )
        return {"sink": _log_sink(data)}

    def _logging_delete_sink(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        sink = _seg(params.get("sink"), "sink")
        self._request(
            "DELETE", "logging", f"/projects/{project}/sinks/{sink}", credentials
        )
        return {"status": "deleted", "sink": urllib.parse.unquote(sink)}

    def _logging_list_metrics(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET", "logging", f"/projects/{project}/metrics", credentials, params=query
        )
        return {
            "metrics": [
                {
                    "name": m.get("name"),
                    "description": m.get("description"),
                    "filter": m.get("filter"),
                    "metric_kind": (m.get("metricDescriptor") or {}).get("metricKind"),
                    "value_type": (m.get("metricDescriptor") or {}).get("valueType"),
                    "disabled": m.get("disabled", False),
                    "create_time": m.get("createTime"),
                }
                for m in data.get("metrics", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Resource Manager: projects, folders, organizations -----------------

    def _projects_search(self, params: dict, credentials: dict) -> dict:
        query = _page(params)
        query.pop("filter", None)
        if params.get("query"):
            query["query"] = params["query"]
        data = self._request(
            "GET", "crm", "/projects:search", credentials, params=query
        )
        return {
            "projects": [_crm_project(p) for p in data.get("projects", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _projects_get_iam_policy(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "POST",
            "crm",
            f"/projects/{project}:getIamPolicy",
            credentials,
            json={"options": {"requestedPolicyVersion": 3}},
        )
        return {
            "bindings": data.get("bindings", []),
            "etag": data.get("etag"),
            "version": data.get("version"),
            "audit_configs": data.get("auditConfigs", []),
        }

    def _projects_test_iam(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        permissions = params.get("permissions") or []
        if not permissions:
            raise ExecutionError(BAD_REQUEST, "permissions is required")
        data = self._request(
            "POST",
            "crm",
            f"/projects/{project}:testIamPermissions",
            credentials,
            json={"permissions": list(permissions)},
        )
        granted = data.get("permissions", [])
        return {
            "granted": granted,
            "missing": [p for p in permissions if p not in granted],
        }

    def _projects_update(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        body, mask = {}, []
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
            mask.append("displayName")
        if params.get("labels") is not None:
            body["labels"] = params["labels"]
            mask.append("labels")
        if not mask:
            raise ExecutionError(BAD_REQUEST, "display_name or labels is required")
        data = self._request(
            "PATCH",
            "crm",
            f"/projects/{project}",
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return _lro(data)

    def _projects_delete(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return _lro(self._request("DELETE", "crm", f"/projects/{project}", credentials))

    def _projects_undelete(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "POST", "crm", f"/projects/{project}:undelete", credentials, json={}
        )
        return _lro(data)

    def _folders_list(self, params: dict, credentials: dict) -> dict:
        parent = params.get("parent") or ""
        kind, _, ident = parent.partition("/")
        if kind not in ("organizations", "folders") or not ident.isdigit():
            raise ExecutionError(
                BAD_REQUEST, "parent must be organizations/{id} or folders/{id}"
            )
        query = _page(params)
        query.pop("filter", None)
        query["parent"] = f"{kind}/{ident}"
        if params.get("show_deleted"):
            query["showDeleted"] = True
        data = self._request("GET", "crm", "/folders", credentials, params=query)
        return {
            "folders": [_crm_folder(f) for f in data.get("folders", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _folders_get(self, params: dict, credentials: dict) -> dict:
        folder = _seg(params.get("folder_id"), "folder_id")
        data = self._request("GET", "crm", f"/folders/{folder}", credentials)
        return {"folder": _crm_folder(data)}

    def _organizations_search(self, params: dict, credentials: dict) -> dict:
        query = _page(params)
        query.pop("filter", None)
        if params.get("query"):
            query["query"] = params["query"]
        data = self._request(
            "GET", "crm", "/organizations:search", credentials, params=query
        )
        return {
            "organizations": [_crm_org(o) for o in data.get("organizations", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _organizations_get(self, params: dict, credentials: dict) -> dict:
        org = _seg(params.get("organization_id"), "organization_id")
        data = self._request("GET", "crm", f"/organizations/{org}", credentials)
        return {"organization": _crm_org(data)}

    # --- BigQuery: datasets, tables, rows, jobs -----------------------------

    def _bq_dataset_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        dataset = _seg(params.get("dataset_id"), "dataset_id")
        return f"/projects/{project}/datasets/{dataset}"

    def _bq_table_path(self, params: dict, credentials: dict) -> str:
        base = self._bq_dataset_path(params, credentials)
        return f"{base}/tables/{_seg(params.get('table_id'), 'table_id')}"

    def _bq_get_dataset(self, params: dict, credentials: dict) -> dict:
        path = self._bq_dataset_path(params, credentials)
        return {
            "dataset": _bq_dataset(self._request("GET", "bigquery", path, credentials))
        }

    def _bq_create_dataset(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        dataset_id = params.get("dataset_id")
        if not dataset_id:
            raise ExecutionError(BAD_REQUEST, "dataset_id is required")
        body = {
            "datasetReference": {
                "projectId": urllib.parse.unquote(project),
                "datasetId": dataset_id,
            }
        }
        for src, dst in (
            ("location", "location"),
            ("description", "description"),
            ("labels", "labels"),
            ("friendly_name", "friendlyName"),
        ):
            if params.get(src):
                body[dst] = params[src]
        if params.get("default_table_expiration_ms"):
            body["defaultTableExpirationMs"] = str(
                int(params["default_table_expiration_ms"])
            )
        data = self._request(
            "POST", "bigquery", f"/projects/{project}/datasets", credentials, json=body
        )
        return {"dataset": _bq_dataset(data)}

    def _bq_delete_dataset(self, params: dict, credentials: dict) -> dict:
        path = self._bq_dataset_path(params, credentials)
        query = {"deleteContents": bool(params.get("delete_contents", False))}
        self._request("DELETE", "bigquery", path, credentials, params=query)
        return {"status": "deleted", "dataset_id": params["dataset_id"]}

    def _bq_get_table(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials)
        return {"table": _bq_table(self._request("GET", "bigquery", path, credentials))}

    def _bq_create_table(self, params: dict, credentials: dict) -> dict:
        base = self._bq_dataset_path(params, credentials)
        table_id = params.get("table_id")
        if not table_id:
            raise ExecutionError(BAD_REQUEST, "table_id is required")
        project = self._project(credentials, params)
        body = {
            "tableReference": {
                "projectId": urllib.parse.unquote(project),
                "datasetId": params["dataset_id"],
                "tableId": table_id,
            }
        }
        if params.get("fields"):
            body["schema"] = {"fields": [_bq_field(f) for f in params["fields"]]}
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("labels"):
            body["labels"] = params["labels"]
        if params.get("partition_field"):
            body["timePartitioning"] = {
                "type": params.get("partition_type", "DAY"),
                "field": params["partition_field"],
            }
        if params.get("expiration_ms"):
            body["expirationTime"] = str(int(params["expiration_ms"]))
        data = self._request(
            "POST", "bigquery", f"{base}/tables", credentials, json=body
        )
        return {"table": _bq_table(data)}

    def _bq_delete_table(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials)
        self._request("DELETE", "bigquery", path, credentials)
        return {
            "status": "deleted",
            "dataset_id": params["dataset_id"],
            "table_id": params["table_id"],
        }

    def _bq_list_table_data(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials)
        query = {}
        if params.get("max_results"):
            query["maxResults"] = min(int(params["max_results"]), 10000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("start_index") is not None:
            query["startIndex"] = int(params["start_index"])
        if params.get("selected_fields"):
            query["selectedFields"] = ",".join(params["selected_fields"])
        data = self._request(
            "GET", "bigquery", f"{path}/data", credentials, params=query
        )
        return {
            "total_rows": _int(data.get("totalRows")),
            "rows": data.get("rows", []),
            "next_page_token": data.get("pageToken"),
        }

    def _bq_insert_rows(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials)
        rows = params.get("rows") or []
        if not rows:
            raise ExecutionError(BAD_REQUEST, "rows is required")
        body_rows = []
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("json"), dict):
                raise ExecutionError(BAD_REQUEST, "each row needs a json object")
            item = {"json": row["json"]}
            if row.get("insert_id"):
                item["insertId"] = row["insert_id"]
            body_rows.append(item)
        body = {
            "rows": body_rows,
            "skipInvalidRows": bool(params.get("skip_invalid_rows", False)),
            "ignoreUnknownValues": bool(params.get("ignore_unknown_values", False)),
        }
        data = self._request(
            "POST", "bigquery", f"{path}/insertAll", credentials, json=body
        )
        errors = data.get("insertErrors", [])
        return {
            "inserted": len(body_rows) - len(errors),
            "errors": [
                {"index": e.get("index"), "errors": e.get("errors", [])} for e in errors
            ],
        }

    def _bq_list_jobs(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = {"projection": "minimal"}
        if params.get("all_users"):
            query["allUsers"] = True
        if params.get("state_filter"):
            query["stateFilter"] = params["state_filter"]
        if params.get("max_results"):
            query["maxResults"] = min(int(params["max_results"]), 1000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        data = self._request(
            "GET", "bigquery", f"/projects/{project}/jobs", credentials, params=query
        )
        return {
            "jobs": [_bq_job(j) for j in data.get("jobs", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _bq_job_query(self, params: dict) -> dict:
        return {"location": params["location"]} if params.get("location") else {}

    def _bq_get_job(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        job = _seg(params.get("job_id"), "job_id")
        data = self._request(
            "GET",
            "bigquery",
            f"/projects/{project}/jobs/{job}",
            credentials,
            params=self._bq_job_query(params),
        )
        return {"job": _bq_job(data)}

    def _bq_cancel_job(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        job = _seg(params.get("job_id"), "job_id")
        data = self._request(
            "POST",
            "bigquery",
            f"/projects/{project}/jobs/{job}/cancel",
            credentials,
            params=self._bq_job_query(params),
        )
        return {"status": "cancel_requested", "job": _bq_job(data.get("job") or {})}

    def _bq_get_query_results(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        job = _seg(params.get("job_id"), "job_id")
        query = self._bq_job_query(params)
        if params.get("max_results"):
            query["maxResults"] = min(int(params["max_results"]), 10000)
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("timeout_ms") is not None:
            query["timeoutMs"] = int(params["timeout_ms"])
        data = self._request(
            "GET",
            "bigquery",
            f"/projects/{project}/queries/{job}",
            credentials,
            params=query,
        )
        return {
            "job_complete": data.get("jobComplete"),
            "total_rows": _int(data.get("totalRows")),
            "schema": data.get("schema", {}),
            "rows": data.get("rows", []),
            "next_page_token": data.get("pageToken"),
        }

    # --- Pub/Sub: topic and subscription management -------------------------

    def _pubsub_topic_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        return f"/projects/{project}/topics/{_seg(params.get('topic'), 'topic')}"

    def _pubsub_sub_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        sub = _seg(params.get("subscription"), "subscription")
        return f"/projects/{project}/subscriptions/{sub}"

    def _pubsub_get_topic(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_topic_path(params, credentials)
        return {
            "topic": _pubsub_topic(self._request("GET", "pubsub", path, credentials))
        }

    def _pubsub_create_topic(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_topic_path(params, credentials)
        body = {}
        if params.get("labels"):
            body["labels"] = params["labels"]
        if params.get("message_retention_seconds"):
            body["messageRetentionDuration"] = (
                f"{int(params['message_retention_seconds'])}s"
            )
        data = self._request("PUT", "pubsub", path, credentials, json=body)
        return {"topic": _pubsub_topic(data)}

    def _pubsub_delete_topic(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_topic_path(params, credentials)
        self._request("DELETE", "pubsub", path, credentials)
        return {"status": "deleted", "topic": path.lstrip("/")}

    def _pubsub_get_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        data = self._request("GET", "pubsub", path, credentials)
        return {"subscription": _pubsub_subscription(data)}

    def _pubsub_create_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        topic = params.get("topic")
        if not topic:
            raise ExecutionError(BAD_REQUEST, "topic is required")
        if not _TOPIC_NAME.match(str(topic)):
            topic_path = self._pubsub_topic_path(params, credentials)
            topic = topic_path.lstrip("/")
        body = {"topic": topic}
        if params.get("ack_deadline_seconds"):
            body["ackDeadlineSeconds"] = int(params["ack_deadline_seconds"])
        if params.get("push_endpoint"):
            body["pushConfig"] = {"pushEndpoint": params["push_endpoint"]}
        if params.get("filter"):
            body["filter"] = params["filter"]
        if params.get("retain_acked_messages") is not None:
            body["retainAckedMessages"] = bool(params["retain_acked_messages"])
        if params.get("message_retention_seconds"):
            body["messageRetentionDuration"] = (
                f"{int(params['message_retention_seconds'])}s"
            )
        if params.get("enable_message_ordering") is not None:
            body["enableMessageOrdering"] = bool(params["enable_message_ordering"])
        if params.get("labels"):
            body["labels"] = params["labels"]
        data = self._request("PUT", "pubsub", path, credentials, json=body)
        return {"subscription": _pubsub_subscription(data)}

    def _pubsub_delete_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        self._request("DELETE", "pubsub", path, credentials)
        return {"status": "deleted", "subscription": path.lstrip("/")}

    def _pubsub_pull(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        body = {"maxMessages": min(int(params.get("max_messages", 10)), 1000)}
        data = self._request("POST", "pubsub", f"{path}:pull", credentials, json=body)
        messages = []
        for received in data.get("receivedMessages", []):
            msg = received.get("message") or {}
            raw = base64.b64decode(msg.get("data", "") or "")
            try:
                payload, encoding = raw.decode("utf-8"), "utf8"
            except UnicodeDecodeError:
                payload, encoding = msg.get("data", ""), "base64"
            messages.append(
                {
                    "ack_id": received.get("ackId"),
                    "message_id": msg.get("messageId"),
                    "publish_time": msg.get("publishTime"),
                    "attributes": msg.get("attributes", {}),
                    "ordering_key": msg.get("orderingKey"),
                    "delivery_attempt": received.get("deliveryAttempt"),
                    "encoding": encoding,
                    "data": payload,
                }
            )
        return {"messages": messages}

    def _pubsub_acknowledge(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        ack_ids = params.get("ack_ids") or []
        if not ack_ids:
            raise ExecutionError(BAD_REQUEST, "ack_ids is required")
        self._request(
            "POST",
            "pubsub",
            f"{path}:acknowledge",
            credentials,
            json={"ackIds": list(ack_ids)},
        )
        return {"status": "acknowledged", "count": len(ack_ids)}

    # --- Secret Manager: secret and version metadata ------------------------

    def _secret_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        return f"/projects/{project}/secrets/{_seg(params.get('secret'), 'secret')}"

    def _secrets_list(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET",
            "secretmanager",
            f"/projects/{project}/secrets",
            credentials,
            params=_page(params, 25000),
        )
        return {
            "secrets": [_secret(s) for s in data.get("secrets", [])],
            "next_page_token": data.get("nextPageToken"),
            "total_size": data.get("totalSize"),
        }

    def _secrets_get(self, params: dict, credentials: dict) -> dict:
        path = self._secret_path(params, credentials)
        return {
            "secret": _secret(self._request("GET", "secretmanager", path, credentials))
        }

    def _secrets_create(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        secret_id = params.get("secret_id")
        if not secret_id:
            raise ExecutionError(BAD_REQUEST, "secret_id is required")
        locations = params.get("replica_locations") or []
        if locations:
            replication = {
                "userManaged": {"replicas": [{"location": loc} for loc in locations]}
            }
        else:
            replication = {"automatic": {}}
        body = {"replication": replication}
        if params.get("labels"):
            body["labels"] = params["labels"]
        if params.get("ttl_seconds"):
            body["ttl"] = f"{int(params['ttl_seconds'])}s"
        data = self._request(
            "POST",
            "secretmanager",
            f"/projects/{project}/secrets",
            credentials,
            params={"secretId": secret_id},
            json=body,
        )
        return {"secret": _secret(data)}

    def _secrets_delete(self, params: dict, credentials: dict) -> dict:
        path = self._secret_path(params, credentials)
        self._request("DELETE", "secretmanager", path, credentials)
        return {"status": "deleted", "secret": path.lstrip("/")}

    def _secrets_list_versions(self, params: dict, credentials: dict) -> dict:
        path = self._secret_path(params, credentials)
        data = self._request(
            "GET",
            "secretmanager",
            f"{path}/versions",
            credentials,
            params=_page(params, 25000),
        )
        return {
            "versions": [_secret_version(v) for v in data.get("versions", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _secrets_add_version(self, params: dict, credentials: dict) -> dict:
        path = self._secret_path(params, credentials)
        value = params.get("value")
        if value is None:
            raise ExecutionError(BAD_REQUEST, "value is required")
        if params.get("value_encoding") == "base64":
            encoded = value
        else:
            encoded = base64.b64encode(value.encode("utf-8")).decode("ascii")
        data = self._request(
            "POST",
            "secretmanager",
            f"{path}:addVersion",
            credentials,
            json={"payload": {"data": encoded}},
        )
        # payload.data is never echoed back; only version metadata is returned.
        return {"version": _secret_version(scrub.drop(data, ["payload"]))}

    def _secret_version_action(self, params: dict, credentials: dict, action: str):
        path = self._secret_path(params, credentials)
        version = _seg(params.get("version"), "version")
        data = self._request(
            "POST",
            "secretmanager",
            f"{path}/versions/{version}:{action}",
            credentials,
            json={},
        )
        return {"version": _secret_version(data)}

    def _secrets_disable_version(self, params: dict, credentials: dict) -> dict:
        return self._secret_version_action(params, credentials, "disable")

    def _secrets_enable_version(self, params: dict, credentials: dict) -> dict:
        return self._secret_version_action(params, credentials, "enable")

    def _secrets_destroy_version(self, params: dict, credentials: dict) -> dict:
        return self._secret_version_action(params, credentials, "destroy")

    # --- IAM: service accounts and roles ------------------------------------

    def _sa_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        email = _seg(params.get("email"), "email")
        return f"/projects/{project}/serviceAccounts/{email}"

    def _iam_list_service_accounts(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params, 100)
        query.pop("filter", None)
        data = self._request(
            "GET",
            "iam",
            f"/projects/{project}/serviceAccounts",
            credentials,
            params=query,
        )
        return {
            "service_accounts": [_service_account(a) for a in data.get("accounts", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _iam_get_service_account(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params, credentials)
        data = self._request("GET", "iam", path, credentials)
        return {"service_account": _service_account(data)}

    def _iam_create_service_account(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")
        account = {}
        if params.get("display_name"):
            account["displayName"] = params["display_name"]
        if params.get("description"):
            account["description"] = params["description"]
        data = self._request(
            "POST",
            "iam",
            f"/projects/{project}/serviceAccounts",
            credentials,
            json={"accountId": account_id, "serviceAccount": account},
        )
        return {"service_account": _service_account(data)}

    def _iam_delete_service_account(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params, credentials)
        self._request("DELETE", "iam", path, credentials)
        return {"status": "deleted", "email": params["email"]}

    def _iam_disable_service_account(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params, credentials)
        self._request("POST", "iam", f"{path}:disable", credentials, json={})
        return {"status": "disabled", "email": params["email"]}

    def _iam_enable_service_account(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params, credentials)
        self._request("POST", "iam", f"{path}:enable", credentials, json={})
        return {"status": "enabled", "email": params["email"]}

    def _iam_list_keys(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params, credentials)
        query = {"keyTypes": params["key_type"]} if params.get("key_type") else {}
        data = self._request("GET", "iam", f"{path}/keys", credentials, params=query)
        return {"keys": [_sa_key(k) for k in data.get("keys", [])]}

    def _iam_list_roles(self, params: dict, credentials: dict) -> dict:
        query = _page(params, 1000)
        query.pop("filter", None)
        query["view"] = "FULL" if params.get("include_permissions") else "BASIC"
        if params.get("custom"):
            project = self._project(credentials, params)
            path = f"/projects/{project}/roles"
        else:
            path = "/roles"
        data = self._request("GET", "iam", path, credentials, params=query)
        return {
            "roles": [_iam_role(r) for r in data.get("roles", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _iam_get_role(self, params: dict, credentials: dict) -> dict:
        role = params.get("role") or ""
        if not _ROLE_NAME.fullmatch(role) or role.rsplit("/", 1)[-1] in (".", ".."):
            raise ExecutionError(
                BAD_REQUEST,
                "role must look like roles/viewer or projects/{id}/roles/{role}",
            )
        data = self._request("GET", "iam", f"/{role}", credentials)
        return {"role": _iam_role(data)}

    # --- Service Usage: enable and disable APIs -----------------------------

    def _su_service_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        service = _seg(params.get("service"), "service")
        return f"/projects/{project}/services/{service}"

    def _su_list_services(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params, 200)
        if params.get("state"):
            query["filter"] = f"state:{params['state']}"
        data = self._request(
            "GET",
            "serviceusage",
            f"/projects/{project}/services",
            credentials,
            params=query,
        )
        return {
            "services": [_su_service(s) for s in data.get("services", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _su_get_service(self, params: dict, credentials: dict) -> dict:
        path = self._su_service_path(params, credentials)
        data = self._request("GET", "serviceusage", path, credentials)
        return {"service": _su_service(data)}

    def _su_enable_service(self, params: dict, credentials: dict) -> dict:
        path = self._su_service_path(params, credentials)
        data = self._request(
            "POST", "serviceusage", f"{path}:enable", credentials, json={}
        )
        return _lro(data)

    def _su_disable_service(self, params: dict, credentials: dict) -> dict:
        path = self._su_service_path(params, credentials)
        body = {
            "disableDependentServices": bool(
                params.get("disable_dependent_services", False)
            ),
            "checkIfServiceHasUsage": "CHECK"
            if params.get("check_usage", True)
            else "SKIP",
        }
        data = self._request(
            "POST", "serviceusage", f"{path}:disable", credentials, json=body
        )
        return _lro(data)

    # --- Cloud Monitoring: metrics and alerting -----------------------------

    def _mon_list_time_series(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("filter"):
            raise ExecutionError(BAD_REQUEST, "filter is required")
        if not params.get("start_time"):
            raise ExecutionError(BAD_REQUEST, "start_time is required")
        query = _page(params, 100000)
        query["interval.startTime"] = params["start_time"]
        query["interval.endTime"] = params.get("end_time") or _utc_now()
        if params.get("alignment_period_seconds"):
            query["aggregation.alignmentPeriod"] = (
                f"{int(params['alignment_period_seconds'])}s"
            )
        if params.get("per_series_aligner"):
            query["aggregation.perSeriesAligner"] = params["per_series_aligner"]
        if params.get("cross_series_reducer"):
            query["aggregation.crossSeriesReducer"] = params["cross_series_reducer"]
        if params.get("group_by_fields"):
            query["aggregation.groupByFields"] = list(params["group_by_fields"])
        if params.get("headers_only"):
            query["view"] = "HEADERS"
        data = self._request(
            "GET",
            "monitoring",
            f"/projects/{project}/timeSeries",
            credentials,
            params=query,
        )
        return {
            "time_series": [_time_series(t) for t in data.get("timeSeries", [])],
            "next_page_token": data.get("nextPageToken"),
            "execution_errors": data.get("executionErrors", []),
        }

    def _mon_list_descriptors(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET",
            "monitoring",
            f"/projects/{project}/metricDescriptors",
            credentials,
            params=_page(params),
        )
        return {
            "metric_descriptors": [
                _metric_descriptor(m) for m in data.get("metricDescriptors", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _mon_list_alert_policies(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET",
            "monitoring",
            f"/projects/{project}/alertPolicies",
            credentials,
            params=_page(params),
        )
        return {
            "alert_policies": [
                {
                    "name": a.get("name"),
                    "display_name": a.get("displayName"),
                    "enabled": a.get("enabled"),
                    "combiner": a.get("combiner"),
                    "conditions": [
                        {
                            "name": c.get("name"),
                            "display_name": c.get("displayName"),
                        }
                        for c in a.get("conditions", [])
                    ],
                    "notification_channels": a.get("notificationChannels", []),
                    "severity": a.get("severity"),
                    "user_labels": a.get("userLabels", {}),
                }
                for a in data.get("alertPolicies", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- GKE: clusters and node pools ---------------------------------------

    def _gke_cluster_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/clusters/{_seg(params.get('cluster'), 'cluster')}"

    def _gke_list_clusters(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        location = _seg(params.get("location") or "-", "location")
        data = self._request(
            "GET",
            "container",
            f"/projects/{project}/locations/{location}/clusters",
            credentials,
        )
        return {
            "clusters": [_gke_cluster(c) for c in data.get("clusters", [])],
            "missing_zones": data.get("missingZones", []),
        }

    def _gke_get_cluster(self, params: dict, credentials: dict) -> dict:
        path = self._gke_cluster_path(params, credentials)
        data = self._request("GET", "container", path, credentials)
        return {"cluster": _gke_cluster(data)}

    def _gke_list_node_pools(self, params: dict, credentials: dict) -> dict:
        path = self._gke_cluster_path(params, credentials)
        data = self._request("GET", "container", f"{path}/nodePools", credentials)
        return {"node_pools": [_gke_node_pool(n) for n in data.get("nodePools", [])]}

    # --- Cloud SQL: instances, databases, backups ---------------------------

    def _sql_instance_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        instance = _seg(params.get("instance"), "instance")
        return f"/projects/{project}/instances/{instance}"

    def _sql_list_instances(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET",
            "sqladmin",
            f"/projects/{project}/instances",
            credentials,
            params=_page(params, 1000, "maxResults"),
        )
        return {
            "instances": [_sql_instance(i) for i in data.get("items", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _sql_get_instance(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        data = self._request("GET", "sqladmin", path, credentials)
        return {"instance": _sql_instance(data)}

    def _sql_list_databases(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        data = self._request("GET", "sqladmin", f"{path}/databases", credentials)
        return {
            "databases": [
                {
                    "name": d.get("name"),
                    "charset": d.get("charset"),
                    "collation": d.get("collation"),
                }
                for d in data.get("items", [])
            ]
        }

    def _sql_restart_instance(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        data = self._request(
            "POST", "sqladmin", f"{path}/restart", credentials, json={}
        )
        return _compute_op(data)

    def _sql_list_backup_runs(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        query = _page(params, 1000, "maxResults")
        query.pop("filter", None)
        data = self._request(
            "GET", "sqladmin", f"{path}/backupRuns", credentials, params=query
        )
        return {
            "backup_runs": [
                {
                    "id": b.get("id"),
                    "status": b.get("status"),
                    "type": b.get("type"),
                    "backup_kind": b.get("backupKind"),
                    "start_time": b.get("startTime"),
                    "end_time": b.get("endTime"),
                    "window_start_time": b.get("windowStartTime"),
                    "error": b.get("error"),
                }
                for b in data.get("items", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Cloud Build: builds and triggers -----------------------------------

    def _cb_base(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        if params.get("location"):
            return (
                f"/projects/{project}/locations/{_seg(params['location'], 'location')}"
            )
        return f"/projects/{project}"

    def _cb_list_builds(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        data = self._request(
            "GET", "cloudbuild", f"{base}/builds", credentials, params=_page(params)
        )
        return {
            "builds": [_cloud_build(b) for b in data.get("builds", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _cb_get_build(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        build = _seg(params.get("build_id"), "build_id")
        data = self._request("GET", "cloudbuild", f"{base}/builds/{build}", credentials)
        return {"build": _cloud_build(data)}

    def _cb_cancel_build(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        build = _seg(params.get("build_id"), "build_id")
        data = self._request(
            "POST", "cloudbuild", f"{base}/builds/{build}:cancel", credentials, json={}
        )
        return {"build": _cloud_build(data)}

    def _cb_list_triggers(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET", "cloudbuild", f"{base}/triggers", credentials, params=query
        )
        return {
            "triggers": [
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "description": t.get("description"),
                    "disabled": t.get("disabled", False),
                    "filename": t.get("filename"),
                    "github": t.get("github"),
                    "trigger_template": t.get("triggerTemplate"),
                    "tags": t.get("tags", []),
                    "create_time": t.get("createTime"),
                }
                for t in data.get("triggers", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _cb_run_trigger(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        trigger = _seg(params.get("trigger_id"), "trigger_id")
        source = {}
        for src, dst in (
            ("branch", "branchName"),
            ("tag", "tagName"),
            ("commit_sha", "commitSha"),
        ):
            if params.get(src):
                source[dst] = params[src]
        if len(source) > 1:
            raise ExecutionError(BAD_REQUEST, "set only one of branch, tag, commit_sha")
        if params.get("location"):
            body = {
                "projectId": urllib.parse.unquote(self._project(credentials, params)),
                "triggerId": urllib.parse.unquote(trigger),
            }
            if source:
                body["source"] = source
        else:
            body = source
        data = self._request(
            "POST",
            "cloudbuild",
            f"{base}/triggers/{trigger}:run",
            credentials,
            json=body,
        )
        build = (data.get("metadata") or {}).get("build") or {}
        return {**_lro(data), "build": _cloud_build(build) if build else None}

    # --- Cloud Scheduler: cron jobs -----------------------------------------

    def _sched_job_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/jobs/{_seg(params.get('job'), 'job')}"

    def _sched_list_jobs(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        query = _page(params, 500)
        query.pop("filter", None)
        data = self._request(
            "GET", "scheduler", f"{base}/jobs", credentials, params=query
        )
        return {
            "jobs": [_scheduler_job(j) for j in data.get("jobs", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _sched_get_job(self, params: dict, credentials: dict) -> dict:
        path = self._sched_job_path(params, credentials)
        return {
            "job": _scheduler_job(self._request("GET", "scheduler", path, credentials))
        }

    def _sched_action(self, params: dict, credentials: dict, action: str) -> dict:
        path = self._sched_job_path(params, credentials)
        data = self._request(
            "POST", "scheduler", f"{path}:{action}", credentials, json={}
        )
        return {"job": _scheduler_job(data)}

    def _sched_pause_job(self, params: dict, credentials: dict) -> dict:
        return self._sched_action(params, credentials, "pause")

    def _sched_resume_job(self, params: dict, credentials: dict) -> dict:
        return self._sched_action(params, credentials, "resume")

    def _sched_run_job(self, params: dict, credentials: dict) -> dict:
        return self._sched_action(params, credentials, "run")

    def _sched_delete_job(self, params: dict, credentials: dict) -> dict:
        path = self._sched_job_path(params, credentials)
        self._request("DELETE", "scheduler", path, credentials)
        return {"status": "deleted", "job": path.lstrip("/")}

    # --- Artifact Registry: repositories, packages, images ------------------

    def _ar_repo_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/repositories/{_seg(params.get('repository'), 'repository')}"

    def _ar_list(self, path: str, key: str, params: dict, credentials: dict, shape):
        data = self._request(
            "GET", "artifactregistry", path, credentials, params=_page(params)
        )
        return {
            key: [shape(item) for item in data.get(key, [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _ar_list_repositories(self, params: dict, credentials: dict) -> dict:
        path = self._location_path(params, credentials) + "/repositories"
        return self._ar_list(
            path,
            "repositories",
            params,
            credentials,
            lambda r: {
                "name": r.get("name"),
                "format": r.get("format"),
                "mode": r.get("mode"),
                "description": r.get("description"),
                "size_bytes": _int(r.get("sizeBytes")),
                "labels": r.get("labels", {}),
                "create_time": r.get("createTime"),
                "update_time": r.get("updateTime"),
            },
        )

    def _ar_list_packages(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials) + "/packages"
        return self._ar_list(
            path,
            "packages",
            params,
            credentials,
            _ar_package,
        )

    def _ar_list_docker_images(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials) + "/dockerImages"
        query = _page(params)
        query.pop("filter", None)
        if params.get("order_by"):
            query["orderBy"] = params["order_by"]
        data = self._request("GET", "artifactregistry", path, credentials, params=query)
        return {
            "docker_images": [
                {
                    "name": i.get("name"),
                    "uri": i.get("uri"),
                    "tags": i.get("tags", []),
                    "image_size_bytes": _int(i.get("imageSizeBytes")),
                    "media_type": i.get("mediaType"),
                    "upload_time": i.get("uploadTime"),
                    "build_time": i.get("buildTime"),
                    "update_time": i.get("updateTime"),
                }
                for i in data.get("dockerImages", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Cloud DNS: zones and record sets -----------------------------------

    def _dns_zone_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        return f"/projects/{project}/managedZones/{zone}"

    def _dns_list_zones(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params, 1000, "maxResults")
        query.pop("filter", None)
        if params.get("dns_name"):
            query["dnsName"] = params["dns_name"]
        data = self._request(
            "GET", "dns", f"/projects/{project}/managedZones", credentials, params=query
        )
        return {
            "managed_zones": [_dns_zone(z) for z in data.get("managedZones", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _dns_get_zone(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params, credentials)
        return {
            "managed_zone": _dns_zone(self._request("GET", "dns", path, credentials))
        }

    def _dns_list_record_sets(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params, credentials)
        query = _page(params, 1000, "maxResults")
        query.pop("filter", None)
        if params.get("name"):
            query["name"] = params["name"]
        if params.get("type"):
            query["type"] = params["type"]
        data = self._request("GET", "dns", f"{path}/rrsets", credentials, params=query)
        return {
            "record_sets": [_dns_rrset(r) for r in data.get("rrsets", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _dns_create_record_set(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params, credentials)
        name, rtype = params.get("name"), params.get("type")
        rrdatas = params.get("rrdatas") or []
        if not name or not rtype or not rrdatas:
            raise ExecutionError(BAD_REQUEST, "name, type and rrdatas are required")
        body = {
            "name": name if name.endswith(".") else f"{name}.",
            "type": rtype,
            "ttl": int(params.get("ttl", 300)),
            "rrdatas": list(rrdatas),
        }
        data = self._request("POST", "dns", f"{path}/rrsets", credentials, json=body)
        return {"record_set": _dns_rrset(data)}

    def _dns_delete_record_set(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params, credentials)
        name = params.get("name") or ""
        name = name if name.endswith(".") else f"{name}."
        record_name = _seg(name, "name")
        record_type = _seg(params.get("type"), "type")
        self._request(
            "DELETE", "dns", f"{path}/rrsets/{record_name}/{record_type}", credentials
        )
        return {"status": "deleted", "name": name, "type": params["type"]}

    # --- Cloud Billing: accounts and project linkage ------------------------

    def _billing_list_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "cloudbilling",
            "/billingAccounts",
            credentials,
            params=_page(params, 100),
        )
        return {
            "billing_accounts": [
                {
                    "name": a.get("name"),
                    "account_id": (a.get("name") or "").rsplit("/", 1)[-1] or None,
                    "display_name": a.get("displayName"),
                    "open": a.get("open"),
                    "master_billing_account": a.get("masterBillingAccount"),
                    "currency_code": a.get("currencyCode"),
                }
                for a in data.get("billingAccounts", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _billing_project_info(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET", "cloudbilling", f"/projects/{project}/billingInfo", credentials
        )
        return {
            "project_id": data.get("projectId"),
            "billing_account": data.get("billingAccountName"),
            "billing_enabled": bool(data.get("billingEnabled")),
        }

    # --- Cloud Storage: IAM, retention, notifications, ACLs, HMAC keys ------

    def _storage_set_bucket_iam(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        bindings = params.get("bindings")
        if not isinstance(bindings, list):
            raise ExecutionError(BAD_REQUEST, "bindings is required")
        body = {"bindings": bindings, "version": 3}
        if params.get("etag"):
            body["etag"] = params["etag"]
        data = self._request(
            "PUT", "storage", f"/b/{bucket}/iam", credentials, json=body
        )
        return {
            "bindings": data.get("bindings", []),
            "etag": data.get("etag"),
            "version": data.get("version"),
        }

    def _storage_test_bucket_iam(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        permissions = params.get("permissions") or []
        if not permissions:
            raise ExecutionError(BAD_REQUEST, "permissions is required")
        data = self._request(
            "GET",
            "storage",
            f"/b/{bucket}/iam/testPermissions",
            credentials,
            params={"permissions": list(permissions)},
        )
        granted = data.get("permissions", [])
        return {
            "granted": granted,
            "missing": [p for p in permissions if p not in granted],
        }

    def _storage_lock_retention(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        if not params.get("metageneration"):
            raise ExecutionError(BAD_REQUEST, "metageneration is required")
        data = self._request(
            "POST",
            "storage",
            f"/b/{bucket}/lockRetentionPolicy",
            credentials,
            params={"ifMetagenerationMatch": str(params["metageneration"])},
        )
        return {"bucket": _bucket_detail(data)}

    def _storage_notification_path(self, params: dict) -> str:
        bucket = _seg(params.get("bucket"), "bucket")
        notification = _seg(params.get("notification_id"), "notification_id")
        return f"/b/{bucket}/notificationConfigs/{notification}"

    def _storage_get_notification(self, params: dict, credentials: dict) -> dict:
        path = self._storage_notification_path(params)
        data = self._request("GET", "storage", path, credentials)
        return {"notification": _gcs_notification(data)}

    def _storage_create_notification(self, params: dict, credentials: dict) -> dict:
        bucket = _seg(params.get("bucket"), "bucket")
        topic = params.get("topic")
        if not topic:
            raise ExecutionError(BAD_REQUEST, "topic is required")
        if not _TOPIC_NAME.match(str(topic)):
            project = self._project(credentials, params)
            topic = f"projects/{project}/topics/{_seg(topic, 'topic')}"
        body = {
            "topic": f"//pubsub.googleapis.com/{topic}",
            "payload_format": params.get("payload_format", "JSON_API_V1"),
        }
        if params.get("event_types"):
            body["event_types"] = list(params["event_types"])
        if params.get("object_name_prefix"):
            body["object_name_prefix"] = params["object_name_prefix"]
        if params.get("custom_attributes"):
            body["custom_attributes"] = params["custom_attributes"]
        data = self._request(
            "POST",
            "storage",
            f"/b/{bucket}/notificationConfigs",
            credentials,
            json=body,
        )
        return {"notification": _gcs_notification(data)}

    def _storage_delete_notification(self, params: dict, credentials: dict) -> dict:
        path = self._storage_notification_path(params)
        self._request("DELETE", "storage", path, credentials)
        return {"status": "deleted", "notification_id": str(params["notification_id"])}

    def _storage_acl_base(self, params: dict, kind: str) -> str:
        bucket = _seg(params.get("bucket"), "bucket")
        if kind == "bucket":
            return f"/b/{bucket}/acl"
        if kind == "default":
            return f"/b/{bucket}/defaultObjectAcl"
        obj = params.get("object")
        if not obj:
            raise ExecutionError(BAD_REQUEST, "object is required")
        return f"/b/{bucket}/o/{_qs(obj)}/acl"

    def _storage_acl_list(self, params: dict, credentials: dict, kind: str) -> dict:
        path = self._storage_acl_base(params, kind)
        data = self._request("GET", "storage", path, credentials)
        return {"acl": [_gcs_acl(a) for a in data.get("items", [])]}

    def _storage_acl_grant(self, params: dict, credentials: dict, kind: str) -> dict:
        path = self._storage_acl_base(params, kind)
        entity, role = params.get("entity"), params.get("role")
        if not entity or not role:
            raise ExecutionError(BAD_REQUEST, "entity and role are required")
        body = {"entity": entity, "role": role}
        data = self._request("POST", "storage", path, credentials, json=body)
        return {"acl": _gcs_acl(data)}

    def _storage_acl_revoke(self, params: dict, credentials: dict, kind: str) -> dict:
        path = self._storage_acl_base(params, kind)
        entity = _seg(params.get("entity"), "entity")
        self._request("DELETE", "storage", f"{path}/{entity}", credentials)
        return {"status": "deleted", "entity": params["entity"]}

    def _storage_list_bucket_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_list(params, credentials, "bucket")

    def _storage_grant_bucket_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_grant(params, credentials, "bucket")

    def _storage_revoke_bucket_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_revoke(params, credentials, "bucket")

    def _storage_list_default_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_list(params, credentials, "default")

    def _storage_grant_default_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_grant(params, credentials, "default")

    def _storage_revoke_default_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_revoke(params, credentials, "default")

    def _storage_list_object_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_list(params, credentials, "object")

    def _storage_grant_object_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_grant(params, credentials, "object")

    def _storage_revoke_object_acl(self, params: dict, credentials: dict) -> dict:
        return self._storage_acl_revoke(params, credentials, "object")

    def _storage_hmac_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        access_id = _seg(params.get("access_id"), "access_id")
        return f"/projects/{project}/hmacKeys/{access_id}"

    def _storage_list_hmac_keys(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params, 1000, "maxResults")
        query.pop("filter", None)
        if params.get("service_account_email"):
            query["serviceAccountEmail"] = params["service_account_email"]
        if params.get("show_deleted"):
            query["showDeletedKeys"] = True
        data = self._request(
            "GET", "storage", f"/projects/{project}/hmacKeys", credentials, params=query
        )
        return {
            "hmac_keys": [_hmac_key(k) for k in data.get("items", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _storage_get_hmac_key(self, params: dict, credentials: dict) -> dict:
        path = self._storage_hmac_path(params, credentials)
        return {
            "hmac_key": _hmac_key(self._request("GET", "storage", path, credentials))
        }

    def _storage_update_hmac_key(self, params: dict, credentials: dict) -> dict:
        path = self._storage_hmac_path(params, credentials)
        state = params.get("state")
        if state not in ("ACTIVE", "INACTIVE"):
            raise ExecutionError(BAD_REQUEST, "state must be ACTIVE or INACTIVE")
        body = {"state": state}
        if params.get("etag"):
            body["etag"] = params["etag"]
        data = self._request("PUT", "storage", path, credentials, json=body)
        return {"hmac_key": _hmac_key(data)}

    def _storage_delete_hmac_key(self, params: dict, credentials: dict) -> dict:
        path = self._storage_hmac_path(params, credentials)
        self._request("DELETE", "storage", path, credentials)
        return {"status": "deleted", "access_id": params["access_id"]}

    # --- Compute Engine: provisioning, templates, groups, load balancing ----

    def _compute_create_instance(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        name = params.get("name")
        image = params.get("source_image")
        if not name or not image:
            raise ExecutionError(BAD_REQUEST, "name and source_image are required")
        machine_type = _seg(params.get("machine_type"), "machine_type")
        init = {"sourceImage": image}
        if params.get("disk_size_gb"):
            init["diskSizeGb"] = str(int(params["disk_size_gb"]))
        if params.get("disk_type"):
            init["diskType"] = (
                f"zones/{zone}/diskTypes/{_seg(params['disk_type'], 'disk_type')}"
            )
        nic = {
            "network": _vpc_ref(
                params.get("network") or "default",
                "network",
                _NETWORK_NAME,
                f"projects/{project}/global/networks",
            )
        }
        if params.get("subnetwork"):
            region = zone.rsplit("-", 1)[0]
            nic["subnetwork"] = _vpc_ref(
                params["subnetwork"],
                "subnetwork",
                _SUBNETWORK_NAME,
                f"projects/{project}/regions/{region}/subnetworks",
            )
        if params.get("external_ip", True):
            nic["accessConfigs"] = [{"type": "ONE_TO_ONE_NAT", "name": "External NAT"}]
        body = {
            "name": name,
            "machineType": f"zones/{zone}/machineTypes/{machine_type}",
            "disks": [{"boot": True, "autoDelete": True, "initializeParams": init}],
            "networkInterfaces": [nic],
        }
        if params.get("labels"):
            body["labels"] = params["labels"]
        if params.get("tags"):
            body["tags"] = {"items": list(params["tags"])}
        if params.get("metadata"):
            body["metadata"] = {"items": _metadata_items(params["metadata"])}
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("service_account_email"):
            body["serviceAccounts"] = [
                {
                    "email": params["service_account_email"],
                    "scopes": ["https://www.googleapis.com/auth/cloud-platform"],
                }
            ]
        if params.get("spot"):
            body["scheduling"] = {
                "provisioningModel": "SPOT",
                "instanceTerminationAction": "STOP",
            }
        path = f"/projects/{project}/zones/{zone}/instances"
        return self._compute_write("POST", path, params, credentials, body)

    def _compute_set_metadata(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        metadata = params.get("metadata")
        if not isinstance(metadata, dict):
            raise ExecutionError(BAD_REQUEST, "metadata is required")
        current = (
            self._request("GET", "compute", path, credentials).get("metadata") or {}
        )
        merged = (
            {}
            if params.get("replace")
            else {i.get("key"): i.get("value") for i in current.get("items", [])}
        )
        merged.update(metadata)
        merged = {k: v for k, v in merged.items() if v is not None}
        body = {
            "fingerprint": current.get("fingerprint"),
            "items": _metadata_items(merged),
        }
        data = self._request(
            "POST", "compute", f"{path}/setMetadata", credentials, json=body
        )
        return _compute_op(data)

    def _compute_set_tags(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        tags = params.get("tags")
        if tags is None:
            raise ExecutionError(BAD_REQUEST, "tags is required")
        current = self._request("GET", "compute", path, credentials).get("tags") or {}
        body = {"items": list(tags), "fingerprint": current.get("fingerprint")}
        data = self._request(
            "POST", "compute", f"{path}/setTags", credentials, json=body
        )
        return _compute_op(data)

    def _compute_attach_disk(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        disk = _seg(params.get("disk"), "disk")
        body = {
            "source": f"projects/{project}/zones/{zone}/disks/{disk}",
            "mode": params.get("mode", "READ_WRITE"),
            "autoDelete": bool(params.get("auto_delete", False)),
        }
        if params.get("device_name"):
            body["deviceName"] = params["device_name"]
        data = self._request(
            "POST", "compute", f"{path}/attachDisk", credentials, json=body
        )
        return _compute_op(data)

    def _compute_detach_disk(self, params: dict, credentials: dict) -> dict:
        path = self._compute_instance_path(params, credentials)
        if not params.get("device_name"):
            raise ExecutionError(BAD_REQUEST, "device_name is required")
        data = self._request(
            "POST",
            "compute",
            f"{path}/detachDisk",
            credentials,
            params={"deviceName": params["device_name"]},
        )
        return _compute_op(data)

    def _compute_create_disk(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        name = params.get("disk")
        if not name:
            raise ExecutionError(BAD_REQUEST, "disk is required")
        body = {"name": name}
        if params.get("size_gb"):
            body["sizeGb"] = str(int(params["size_gb"]))
        if params.get("type"):
            body["type"] = f"zones/{zone}/diskTypes/{_seg(params['type'], 'type')}"
        if params.get("source_image"):
            body["sourceImage"] = params["source_image"]
        if params.get("source_snapshot"):
            snapshot = _seg(params["source_snapshot"], "source_snapshot")
            body["sourceSnapshot"] = f"projects/{project}/global/snapshots/{snapshot}"
        if params.get("labels"):
            body["labels"] = params["labels"]
        if params.get("description"):
            body["description"] = params["description"]
        path = f"/projects/{project}/zones/{zone}/disks"
        return self._compute_write("POST", path, params, credentials, body)

    def _compute_list_templates(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._compute_list(
            f"/projects/{project}/global/instanceTemplates",
            params,
            credentials,
            _instance_template,
        )
        return {
            "instance_templates": data["items"],
            "next_page_token": data["next_page_token"],
        }

    def _compute_template_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        template = _seg(params.get("template"), "template")
        return f"/projects/{project}/global/instanceTemplates/{template}"

    def _compute_get_template(self, params: dict, credentials: dict) -> dict:
        path = self._compute_template_path(params, credentials)
        data = self._request("GET", "compute", path, credentials)
        return {"instance_template": _instance_template(data)}

    def _compute_delete_template(self, params: dict, credentials: dict) -> dict:
        path = self._compute_template_path(params, credentials)
        return _compute_op(self._request("DELETE", "compute", path, credentials))

    def _compute_mig_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        group = _seg(params.get("group"), "group")
        return f"/projects/{project}/zones/{zone}/instanceGroupManagers/{group}"

    def _compute_list_migs(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        data = self._compute_list(
            f"/projects/{project}/zones/{zone}/instanceGroupManagers",
            params,
            credentials,
            _mig,
        )
        return {
            "instance_group_managers": data["items"],
            "next_page_token": data["next_page_token"],
        }

    def _compute_get_mig(self, params: dict, credentials: dict) -> dict:
        path = self._compute_mig_path(params, credentials)
        return {
            "instance_group_manager": _mig(
                self._request("GET", "compute", path, credentials)
            )
        }

    def _compute_resize_mig(self, params: dict, credentials: dict) -> dict:
        path = self._compute_mig_path(params, credentials)
        if params.get("size") is None:
            raise ExecutionError(BAD_REQUEST, "size is required")
        data = self._request(
            "POST",
            "compute",
            f"{path}/resize",
            credentials,
            params={"size": int(params["size"])},
        )
        return _compute_op(data)

    def _compute_list_managed(self, params: dict, credentials: dict) -> dict:
        path = self._compute_mig_path(params, credentials)
        data = self._request(
            "POST",
            "compute",
            f"{path}/listManagedInstances",
            credentials,
            params=_page(params, 500, "maxResults"),
        )
        return {
            "managed_instances": [
                {
                    "instance": m.get("instance"),
                    "id": m.get("id"),
                    "instance_status": m.get("instanceStatus"),
                    "current_action": m.get("currentAction"),
                    "health": m.get("instanceHealth", []),
                    "version": m.get("version"),
                }
                for m in data.get("managedInstances", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _compute_list_backends(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._compute_list(
            f"/projects/{project}/global/backendServices",
            params,
            credentials,
            _backend_service,
        )
        return {
            "backend_services": data["items"],
            "next_page_token": data["next_page_token"],
        }

    def _compute_get_backend(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("backend_service"), "backend_service")
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/global/backendServices/{name}",
            credentials,
        )
        return {"backend_service": _backend_service(data)}

    def _compute_list_fwd_rules(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if params.get("region"):
            region = _seg(params["region"], "region")
            path = f"/projects/{project}/regions/{region}/forwardingRules"
        else:
            path = f"/projects/{project}/global/forwardingRules"
        data = self._compute_list(
            path,
            params,
            credentials,
            lambda r: {
                "name": r.get("name"),
                "ip_address": r.get("IPAddress"),
                "ip_protocol": r.get("IPProtocol"),
                "port_range": r.get("portRange"),
                "ports": r.get("ports", []),
                "target": r.get("target"),
                "backend_service": r.get("backendService"),
                "load_balancing_scheme": r.get("loadBalancingScheme"),
                "network_tier": r.get("networkTier"),
                "region": r.get("region"),
                "labels": r.get("labels", {}),
            },
        )
        return {
            "forwarding_rules": data["items"],
            "next_page_token": data["next_page_token"],
        }

    def _compute_list_routers(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        data = self._compute_list(
            f"/projects/{project}/regions/{region}/routers",
            params,
            credentials,
            lambda r: {
                "name": r.get("name"),
                "network": r.get("network"),
                "region": r.get("region"),
                "bgp_asn": (r.get("bgp") or {}).get("asn"),
                # BGP peer md5 auth keys are left out.
                "bgp_peers": [p.get("name") for p in r.get("bgpPeers", [])],
                "nats": [
                    {
                        "name": n.get("name"),
                        "source_subnetwork_ip_ranges_to_nat": n.get(
                            "sourceSubnetworkIpRangesToNat"
                        ),
                        "nat_ip_allocate_option": n.get("natIpAllocateOption"),
                    }
                    for n in r.get("nats", [])
                ],
            },
        )
        return {"routers": data["items"], "next_page_token": data["next_page_token"]}

    def _compute_router_status(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        router = _seg(params.get("router"), "router")
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/regions/{region}/routers/{router}/getRouterStatus",
            credentials,
        )
        result = data.get("result") or {}
        return {
            "network": result.get("network"),
            "best_routes": result.get("bestRoutes", []),
            "bgp_peer_status": [
                {
                    "name": p.get("name"),
                    "status": p.get("status"),
                    "state": p.get("state"),
                    "peer_ip_address": p.get("peerIpAddress"),
                    "uptime": p.get("uptime"),
                    "num_learned_routes": p.get("numLearnedRoutes"),
                }
                for p in result.get("bgpPeerStatus", [])
            ],
            "nat_status": result.get("natStatus", []),
        }

    def _compute_list_routes(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._compute_list(
            f"/projects/{project}/global/routes",
            params,
            credentials,
            lambda r: {
                "name": r.get("name"),
                "network": r.get("network"),
                "dest_range": r.get("destRange"),
                "priority": r.get("priority"),
                "next_hop_gateway": r.get("nextHopGateway"),
                "next_hop_ip": r.get("nextHopIp"),
                "next_hop_instance": r.get("nextHopInstance"),
                "next_hop_ilb": r.get("nextHopIlb"),
                "tags": r.get("tags", []),
                "route_type": r.get("routeType"),
            },
        )
        return {"routes": data["items"], "next_page_token": data["next_page_token"]}

    def _compute_delete_route(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        route = _seg(params.get("route"), "route")
        data = self._request(
            "DELETE",
            "compute",
            f"/projects/{project}/global/routes/{route}",
            credentials,
        )
        return _compute_op(data)

    def _compute_list_ssl_certs(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._compute_list(
            f"/projects/{project}/global/sslCertificates",
            params,
            credentials,
            # privateKey is write-only upstream; the certificate PEM is dropped too.
            lambda c: {
                "name": c.get("name"),
                "type": c.get("type"),
                "subject_alternative_names": c.get("subjectAlternativeNames", []),
                "managed_domains": (c.get("managed") or {}).get("domains", []),
                "managed_status": (c.get("managed") or {}).get("status"),
                "expire_time": c.get("expireTime"),
                "creation_timestamp": c.get("creationTimestamp"),
            },
        )
        return {
            "ssl_certificates": data["items"],
            "next_page_token": data["next_page_token"],
        }

    def _compute_list_health_checks(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._compute_list(
            f"/projects/{project}/global/healthChecks",
            params,
            credentials,
            lambda h: {
                "name": h.get("name"),
                "type": h.get("type"),
                "check_interval_sec": h.get("checkIntervalSec"),
                "timeout_sec": h.get("timeoutSec"),
                "healthy_threshold": h.get("healthyThreshold"),
                "unhealthy_threshold": h.get("unhealthyThreshold"),
                "http_health_check": h.get("httpHealthCheck"),
                "https_health_check": h.get("httpsHealthCheck"),
                "tcp_health_check": h.get("tcpHealthCheck"),
            },
        )
        return {
            "health_checks": data["items"],
            "next_page_token": data["next_page_token"],
        }

    def _compute_create_network(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        body = {
            "name": name,
            "autoCreateSubnetworks": bool(params.get("auto_create_subnetworks", False)),
            "routingConfig": {"routingMode": params.get("routing_mode", "REGIONAL")},
        }
        if params.get("mtu"):
            body["mtu"] = int(params["mtu"])
        if params.get("description"):
            body["description"] = params["description"]
        data = self._request(
            "POST",
            "compute",
            f"/projects/{project}/global/networks",
            credentials,
            json=body,
        )
        return _compute_op(data)

    def _compute_delete_network(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        network = _seg(params.get("network"), "network")
        data = self._request(
            "DELETE",
            "compute",
            f"/projects/{project}/global/networks/{network}",
            credentials,
        )
        return _compute_op(data)

    def _compute_address_base(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        if params.get("region"):
            return f"/projects/{project}/regions/{_seg(params['region'], 'region')}"
        return f"/projects/{project}/global"

    def _compute_reserve_address(self, params: dict, credentials: dict) -> dict:
        base = self._compute_address_base(params, credentials)
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        body = {"name": name, "addressType": params.get("address_type", "EXTERNAL")}
        for src, dst in (
            ("address", "address"),
            ("network_tier", "networkTier"),
            ("description", "description"),
            ("ip_version", "ipVersion"),
        ):
            if params.get(src):
                body[dst] = params[src]
        if params.get("subnetwork"):
            if not params.get("region"):
                raise ExecutionError(BAD_REQUEST, "region is required with subnetwork")
            body["subnetwork"] = (
                f"{base.lstrip('/')}/subnetworks/"
                f"{_seg(params['subnetwork'], 'subnetwork')}"
            )
        data = self._request(
            "POST", "compute", f"{base}/addresses", credentials, json=body
        )
        return _compute_op(data)

    def _compute_release_address(self, params: dict, credentials: dict) -> dict:
        base = self._compute_address_base(params, credentials)
        address = _seg(params.get("address_name"), "address_name")
        data = self._request(
            "DELETE", "compute", f"{base}/addresses/{address}", credentials
        )
        return _compute_op(data)

    # --- Cloud Functions and Cloud Run: create and update -------------------

    def _functions_create(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        for field in ("runtime", "entry_point", "source_bucket", "source_object"):
            if not params.get(field):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        body, _ = _function_body(params)
        body["environment"] = "GEN_2"
        if params.get("trigger_topic"):
            project = self._project(credentials, params)
            topic = _seg(params["trigger_topic"], "trigger_topic")
            body["eventTrigger"] = {
                "eventType": "google.cloud.pubsub.topic.v1.messagePublished",
                "pubsubTopic": f"projects/{project}/topics/{topic}",
                "retryPolicy": "RETRY_POLICY_RETRY"
                if params.get("retry_on_failure")
                else "RETRY_POLICY_DO_NOT_RETRY",
            }
        data = self._request(
            "POST",
            "cloudfunctions",
            f"{base}/functions",
            credentials,
            params={"functionId": name},
            json=body,
        )
        return _lro(data)

    def _functions_update(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = _seg(params.get("name"), "name")
        body, mask = _function_body(params)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "cloudfunctions",
            f"{base}/functions/{name}",
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return _lro(data)

    def _run_create_service(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = params.get("name")
        if not name or not params.get("image"):
            raise ExecutionError(BAD_REQUEST, "name and image are required")
        template = {"containers": [{}]}
        _apply_run_template(template, params)
        body = {"template": template}
        if params.get("ingress"):
            body["ingress"] = params["ingress"]
        if params.get("labels"):
            body["labels"] = params["labels"]
        data = self._request(
            "POST",
            "run",
            f"{base}/services",
            credentials,
            params={"serviceId": name},
            json=body,
        )
        return _lro(data)

    def _run_update_service(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        path = f"{base}/services/{_seg(params.get('name'), 'name')}"
        current = self._request("GET", "run", path, credentials)
        template = current.get("template") or {}
        template.setdefault("containers", [{}])
        changed = _apply_run_template(template, params)
        if params.get("ingress"):
            current["ingress"] = params["ingress"]
            changed = True
        if params.get("labels") is not None:
            current["labels"] = params["labels"]
            changed = True
        if params.get("send_all_traffic_to_latest"):
            current["traffic"] = [
                {"type": "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST", "percent": 100}
            ]
            changed = True
        if not changed:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        current["template"] = template
        data = self._request("PATCH", "run", path, credentials, json=current)
        return _lro(data)

    def _run_get_service_iam(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        path = f"{base}/services/{_seg(params.get('name'), 'name')}"
        return self._get_iam("run", path, credentials)

    def _run_set_service_iam(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        path = f"{base}/services/{_seg(params.get('name'), 'name')}"
        return self._set_iam("run", path, params, credentials)

    def _run_create_job(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = params.get("job")
        if not name or not params.get("image"):
            raise ExecutionError(BAD_REQUEST, "job and image are required")
        task = {"containers": [{}]}
        execution = {"template": task}
        _apply_run_job_template(execution, params)
        body = {"template": execution}
        if params.get("labels"):
            body["labels"] = params["labels"]
        data = self._request(
            "POST",
            "run",
            f"{base}/jobs",
            credentials,
            params={"jobId": name},
            json=body,
        )
        return _lro(data)

    def _run_update_job(self, params: dict, credentials: dict) -> dict:
        path = self._run_job_path(params, credentials)
        current = self._request("GET", "run", path, credentials)
        execution = current.get("template") or {}
        execution.setdefault("template", {}).setdefault("containers", [{}])
        changed = _apply_run_job_template(execution, params)
        if params.get("labels") is not None:
            current["labels"] = params["labels"]
            changed = True
        if not changed:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        current["template"] = execution
        data = self._request("PATCH", "run", path, credentials, json=current)
        return _lro(data)

    # --- Cloud Logging: sink writes, exclusions, metrics, log buckets -------

    def _logging_create_sink(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name, destination = params.get("sink"), params.get("destination")
        if not name or not destination:
            raise ExecutionError(BAD_REQUEST, "sink and destination are required")
        body, _ = _sink_body(params)
        body["name"] = name
        data = self._request(
            "POST",
            "logging",
            f"/projects/{project}/sinks",
            credentials,
            params={"uniqueWriterIdentity": True},
            json=body,
        )
        return {"sink": _log_sink(data)}

    def _logging_update_sink(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        sink = _seg(params.get("sink"), "sink")
        body, mask = _sink_body(params)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "logging",
            f"/projects/{project}/sinks/{sink}",
            credentials,
            params={"updateMask": ",".join(mask), "uniqueWriterIdentity": True},
            json=body,
        )
        return {"sink": _log_sink(data)}

    def _logging_exclusion_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        exclusion = _seg(params.get("exclusion"), "exclusion")
        return f"/projects/{project}/exclusions/{exclusion}"

    def _logging_list_exclusions(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET",
            "logging",
            f"/projects/{project}/exclusions",
            credentials,
            params=query,
        )
        return {
            "exclusions": [_log_exclusion(e) for e in data.get("exclusions", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _logging_get_exclusion(self, params: dict, credentials: dict) -> dict:
        path = self._logging_exclusion_path(params, credentials)
        data = self._request("GET", "logging", path, credentials)
        return {"exclusion": _log_exclusion(data)}

    def _logging_create_exclusion(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("exclusion") or not params.get("filter"):
            raise ExecutionError(BAD_REQUEST, "exclusion and filter are required")
        body, _ = _exclusion_body(params)
        body["name"] = params["exclusion"]
        data = self._request(
            "POST", "logging", f"/projects/{project}/exclusions", credentials, json=body
        )
        return {"exclusion": _log_exclusion(data)}

    def _logging_update_exclusion(self, params: dict, credentials: dict) -> dict:
        path = self._logging_exclusion_path(params, credentials)
        body, mask = _exclusion_body(params)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "logging",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"exclusion": _log_exclusion(data)}

    def _logging_delete_exclusion(self, params: dict, credentials: dict) -> dict:
        path = self._logging_exclusion_path(params, credentials)
        self._request("DELETE", "logging", path, credentials)
        return {"status": "deleted", "exclusion": params["exclusion"]}

    def _logging_metric_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        metric = _seg(params.get("metric"), "metric")
        return f"/projects/{project}/metrics/{metric}"

    def _logging_get_metric(self, params: dict, credentials: dict) -> dict:
        path = self._logging_metric_path(params, credentials)
        return {
            "metric": _log_metric(self._request("GET", "logging", path, credentials))
        }

    def _logging_create_metric(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("metric") or not params.get("filter"):
            raise ExecutionError(BAD_REQUEST, "metric and filter are required")
        body = {"name": params["metric"], "filter": params["filter"]}
        if params.get("description"):
            body["description"] = params["description"]
        data = self._request(
            "POST", "logging", f"/projects/{project}/metrics", credentials, json=body
        )
        return {"metric": _log_metric(data)}

    def _logging_update_metric(self, params: dict, credentials: dict) -> dict:
        path = self._logging_metric_path(params, credentials)
        current = self._request("GET", "logging", path, credentials)
        changed = False
        for field in ("filter", "description", "disabled"):
            if params.get(field) is not None:
                current[field] = params[field]
                changed = True
        if not changed:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", "logging", path, credentials, json=current)
        return {"metric": _log_metric(data)}

    def _logging_delete_metric(self, params: dict, credentials: dict) -> dict:
        path = self._logging_metric_path(params, credentials)
        self._request("DELETE", "logging", path, credentials)
        return {"status": "deleted", "metric": params["metric"]}

    def _logging_bucket_base(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        location = _seg(params.get("location") or "global", "location")
        return f"/projects/{project}/locations/{location}/buckets"

    def _logging_bucket_path(self, params: dict, credentials: dict) -> str:
        base = self._logging_bucket_base(params, credentials)
        return f"{base}/{_seg(params.get('log_bucket'), 'log_bucket')}"

    def _logging_list_buckets(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        location = _seg(params.get("location") or "-", "location")
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET",
            "logging",
            f"/projects/{project}/locations/{location}/buckets",
            credentials,
            params=query,
        )
        return {
            "log_buckets": [_log_bucket(b) for b in data.get("buckets", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _logging_get_bucket(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials)
        data = self._request("GET", "logging", path, credentials)
        return {"log_bucket": _log_bucket(data)}

    def _logging_create_bucket(self, params: dict, credentials: dict) -> dict:
        base = self._logging_bucket_base(params, credentials)
        if not params.get("log_bucket"):
            raise ExecutionError(BAD_REQUEST, "log_bucket is required")
        body, _ = _log_bucket_body(params)
        data = self._request(
            "POST",
            "logging",
            base,
            credentials,
            params={"bucketId": params["log_bucket"]},
            json=body,
        )
        return {"log_bucket": _log_bucket(data)}

    def _logging_update_bucket(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials)
        body, mask = _log_bucket_body(params)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "logging",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"log_bucket": _log_bucket(data)}

    def _logging_delete_bucket(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials)
        self._request("DELETE", "logging", path, credentials)
        return {"status": "deleted", "log_bucket": params["log_bucket"]}

    def _logging_list_views(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET", "logging", f"{path}/views", credentials, params=query
        )
        return {
            "views": [_log_view(v) for v in data.get("views", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Resource Manager: project writes, IAM, folders, tags, liens --------

    def _projects_create(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("new_project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "new_project_id is required")
        body = {"projectId": project_id}
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
        if params.get("parent"):
            body["parent"] = _crm_parent(params["parent"])
        if params.get("labels"):
            body["labels"] = params["labels"]
        return _lro(self._request("POST", "crm", "/projects", credentials, json=body))

    def _projects_move(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        parent = _crm_parent(params.get("destination_parent"))
        data = self._request(
            "POST",
            "crm",
            f"/projects/{project}:move",
            credentials,
            json={"destinationParent": parent},
        )
        return _lro(data)

    def _project_policy(self, project: str, credentials: dict) -> dict:
        return self._request(
            "POST",
            "crm",
            f"/projects/{project}:getIamPolicy",
            credentials,
            json={"options": {"requestedPolicyVersion": 3}},
        )

    def _project_write_policy(self, project: str, policy: dict, credentials: dict):
        data = self._request(
            "POST",
            "crm",
            f"/projects/{project}:setIamPolicy",
            credentials,
            json={"policy": {**policy, "version": 3}},
        )
        return {
            "bindings": data.get("bindings", []),
            "etag": data.get("etag"),
            "version": data.get("version"),
        }

    def _projects_set_iam_policy(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        bindings = params.get("bindings")
        if not isinstance(bindings, list):
            raise ExecutionError(BAD_REQUEST, "bindings is required")
        if not params.get("etag"):
            raise ExecutionError(BAD_REQUEST, "etag is required")
        policy = {"bindings": bindings, "etag": params["etag"]}
        return self._project_write_policy(project, policy, credentials)

    def _iam_role_member(self, params: dict) -> tuple:
        role, member = params.get("role"), params.get("member")
        if not role or not member:
            raise ExecutionError(BAD_REQUEST, "role and member are required")
        if not _ROLE_NAME.match(role):
            raise ExecutionError(BAD_REQUEST, "role must look like roles/viewer")
        return role, member

    def _projects_add_iam_binding(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        role, member = self._iam_role_member(params)
        policy = self._project_policy(project, credentials)
        bindings = policy.get("bindings", [])
        target = next(
            (b for b in bindings if b.get("role") == role and not b.get("condition")),
            None,
        )
        if target is None:
            bindings.append({"role": role, "members": [member]})
        elif member in target.get("members", []):
            return {"status": "unchanged", "etag": policy.get("etag")}
        else:
            target.setdefault("members", []).append(member)
        policy["bindings"] = bindings
        return {
            "status": "added",
            **self._project_write_policy(project, policy, credentials),
        }

    def _projects_remove_iam_binding(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        role, member = self._iam_role_member(params)
        policy = self._project_policy(project, credentials)
        removed = False
        bindings = []
        for b in policy.get("bindings", []):
            if b.get("role") == role and not b.get("condition"):
                members = [m for m in b.get("members", []) if m != member]
                removed = removed or len(members) != len(b.get("members", []))
                if not members:
                    continue
                b = {**b, "members": members}
            bindings.append(b)
        if not removed:
            return {"status": "unchanged", "etag": policy.get("etag")}
        policy["bindings"] = bindings
        return {
            "status": "removed",
            **self._project_write_policy(project, policy, credentials),
        }

    def _liens_list(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params)
        query.pop("filter", None)
        query["parent"] = f"projects/{project}"
        data = self._request("GET", "crm", "/liens", credentials, params=query)
        return {
            "liens": [_crm_lien(lien) for lien in data.get("liens", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _liens_create(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("reason"):
            raise ExecutionError(BAD_REQUEST, "reason is required")
        body = {
            "parent": f"projects/{project}",
            "restrictions": list(
                params.get("restrictions") or ["resourcemanager.projects.delete"]
            ),
            "reason": params["reason"],
            "origin": params.get("origin") or "constellation",
        }
        data = self._request("POST", "crm", "/liens", credentials, json=body)
        return {"lien": _crm_lien(data)}

    def _liens_delete(self, params: dict, credentials: dict) -> dict:
        lien = _seg(params.get("lien"), "lien")
        self._request("DELETE", "crm", f"/liens/{lien}", credentials)
        return {"status": "deleted", "lien": f"liens/{urllib.parse.unquote(lien)}"}

    def _folders_create(self, params: dict, credentials: dict) -> dict:
        if not params.get("display_name"):
            raise ExecutionError(BAD_REQUEST, "display_name is required")
        body = {
            "displayName": params["display_name"],
            "parent": _crm_parent(params.get("parent")),
        }
        return _lro(self._request("POST", "crm", "/folders", credentials, json=body))

    def _folders_update(self, params: dict, credentials: dict) -> dict:
        folder = _seg(params.get("folder_id"), "folder_id")
        if not params.get("display_name"):
            raise ExecutionError(BAD_REQUEST, "display_name is required")
        data = self._request(
            "PATCH",
            "crm",
            f"/folders/{folder}",
            credentials,
            params={"updateMask": "displayName"},
            json={"displayName": params["display_name"]},
        )
        return _lro(data)

    def _folders_move(self, params: dict, credentials: dict) -> dict:
        folder = _seg(params.get("folder_id"), "folder_id")
        parent = _crm_parent(params.get("destination_parent"))
        data = self._request(
            "POST",
            "crm",
            f"/folders/{folder}:move",
            credentials,
            json={"destinationParent": parent},
        )
        return _lro(data)

    def _folders_delete(self, params: dict, credentials: dict) -> dict:
        folder = _seg(params.get("folder_id"), "folder_id")
        return _lro(self._request("DELETE", "crm", f"/folders/{folder}", credentials))

    def _folders_undelete(self, params: dict, credentials: dict) -> dict:
        folder = _seg(params.get("folder_id"), "folder_id")
        data = self._request(
            "POST", "crm", f"/folders/{folder}:undelete", credentials, json={}
        )
        return _lro(data)

    def _tags_list_keys(self, params: dict, credentials: dict) -> dict:
        query = _page(params, 300)
        query.pop("filter", None)
        if params.get("parent"):
            query["parent"] = _crm_parent(params["parent"], _TAG_PARENTS)
        else:
            query["parent"] = f"projects/{self._project(credentials, params)}"
        data = self._request("GET", "crm", "/tagKeys", credentials, params=query)
        return {
            "tag_keys": [_crm_tag(k) for k in data.get("tagKeys", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _tags_get_key(self, params: dict, credentials: dict) -> dict:
        key = _seg(params.get("tag_key"), "tag_key")
        data = self._request("GET", "crm", f"/tagKeys/{key}", credentials)
        return {"tag_key": _crm_tag(data)}

    def _tags_create_key(self, params: dict, credentials: dict) -> dict:
        if not params.get("short_name"):
            raise ExecutionError(BAD_REQUEST, "short_name is required")
        if params.get("parent"):
            parent = _crm_parent(params["parent"], _TAG_PARENTS)
        else:
            parent = f"projects/{self._project(credentials, params)}"
        body = {"parent": parent, "shortName": params["short_name"]}
        if params.get("description"):
            body["description"] = params["description"]
        return _lro(self._request("POST", "crm", "/tagKeys", credentials, json=body))

    def _tags_delete_key(self, params: dict, credentials: dict) -> dict:
        key = _seg(params.get("tag_key"), "tag_key")
        return _lro(self._request("DELETE", "crm", f"/tagKeys/{key}", credentials))

    def _tags_list_values(self, params: dict, credentials: dict) -> dict:
        key = _seg(params.get("tag_key"), "tag_key")
        query = _page(params, 300)
        query.pop("filter", None)
        query["parent"] = f"tagKeys/{key}"
        data = self._request("GET", "crm", "/tagValues", credentials, params=query)
        return {
            "tag_values": [_crm_tag(v) for v in data.get("tagValues", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _tags_create_value(self, params: dict, credentials: dict) -> dict:
        key = _seg(params.get("tag_key"), "tag_key")
        if not params.get("short_name"):
            raise ExecutionError(BAD_REQUEST, "short_name is required")
        body = {"parent": f"tagKeys/{key}", "shortName": params["short_name"]}
        if params.get("description"):
            body["description"] = params["description"]
        return _lro(self._request("POST", "crm", "/tagValues", credentials, json=body))

    def _tags_delete_value(self, params: dict, credentials: dict) -> dict:
        value = _seg(params.get("tag_value"), "tag_value")
        return _lro(self._request("DELETE", "crm", f"/tagValues/{value}", credentials))

    def _tags_resource(self, params: dict, credentials: dict) -> str:
        if params.get("resource"):
            resource = str(params["resource"])
            if not resource.startswith("//") or ".googleapis.com/" not in resource:
                raise ExecutionError(
                    BAD_REQUEST,
                    "resource must be a full name like "
                    "//cloudresourcemanager.googleapis.com/projects/123",
                )
            return resource
        project = urllib.parse.unquote(self._project(credentials, params))
        return f"//cloudresourcemanager.googleapis.com/projects/{project}"

    def _tags_list_bindings(self, params: dict, credentials: dict) -> dict:
        query = _page(params, 300)
        query.pop("filter", None)
        query["parent"] = self._tags_resource(params, credentials)
        data = self._request("GET", "crm", "/tagBindings", credentials, params=query)
        return {
            "tag_bindings": [
                {
                    "name": b.get("name"),
                    "parent": b.get("parent"),
                    "tag_value": b.get("tagValue"),
                    "tag_value_namespaced_name": b.get("tagValueNamespacedName"),
                }
                for b in data.get("tagBindings", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _tags_create_binding(self, params: dict, credentials: dict) -> dict:
        value = _seg(params.get("tag_value"), "tag_value")
        body = {
            "parent": self._tags_resource(params, credentials),
            "tagValue": f"tagValues/{value}",
        }
        return _lro(
            self._request("POST", "crm", "/tagBindings", credentials, json=body)
        )

    def _tags_delete_binding(self, params: dict, credentials: dict) -> dict:
        match = _TAG_BINDING.match(str(params.get("binding") or ""))
        if not match:
            raise ExecutionError(
                BAD_REQUEST, "binding must be a name from gcp.tags.list_bindings"
            )
        resource = urllib.parse.quote(urllib.parse.unquote(match.group(1)), safe="")
        data = self._request(
            "DELETE",
            "crm",
            f"/tagBindings/{resource}/tagValues/{match.group(2)}",
            credentials,
        )
        return _lro(data)

    # --- BigQuery: updates, copy/load/export jobs, routines, models ---------

    def _bq_update_dataset(self, params: dict, credentials: dict) -> dict:
        path = self._bq_dataset_path(params, credentials)
        body = {}
        for src, dst in (
            ("description", "description"),
            ("friendly_name", "friendlyName"),
            ("labels", "labels"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        if params.get("default_table_expiration_ms") is not None:
            body["defaultTableExpirationMs"] = str(
                int(params["default_table_expiration_ms"])
            )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", "bigquery", path, credentials, json=body)
        return {"dataset": _bq_dataset(data)}

    def _bq_update_table(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials)
        body = {}
        for src, dst in (
            ("description", "description"),
            ("friendly_name", "friendlyName"),
            ("labels", "labels"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        if params.get("expiration_ms") is not None:
            body["expirationTime"] = str(int(params["expiration_ms"]))
        if params.get("fields"):
            body["schema"] = {"fields": [_bq_field(f) for f in params["fields"]]}
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", "bigquery", path, credentials, json=body)
        return {"table": _bq_table(data)}

    def _bq_table_ref(self, params: dict, credentials: dict, prefix: str = "") -> dict:
        dataset = params.get(f"{prefix}dataset_id")
        table = params.get(f"{prefix}table_id")
        if not dataset or not table:
            raise ExecutionError(
                BAD_REQUEST, f"{prefix}dataset_id and {prefix}table_id are required"
            )
        project = params.get(f"{prefix}project_id") or self._require_project(
            credentials, params
        )
        return {"projectId": project, "datasetId": dataset, "tableId": table}

    def _bq_insert_job(self, params: dict, credentials: dict, config: dict) -> dict:
        project = self._project(credentials, params)
        job_ref = {"projectId": urllib.parse.unquote(project)}
        job_ref["jobId"] = params.get("job_id") or f"constellation_{uuid.uuid4().hex}"
        if params.get("location"):
            job_ref["location"] = params["location"]
        data = self._request(
            "POST",
            "bigquery",
            f"/projects/{project}/jobs",
            credentials,
            json={"jobReference": job_ref, "configuration": config},
        )
        return {"job": _bq_job(data)}

    def _bq_copy_table(self, params: dict, credentials: dict) -> dict:
        config = {
            "copy": {
                "sourceTable": self._bq_table_ref(params, credentials, "source_"),
                "destinationTable": self._bq_table_ref(
                    params, credentials, "destination_"
                ),
                "writeDisposition": params.get("write_disposition", "WRITE_EMPTY"),
                "createDisposition": "CREATE_IF_NEEDED",
            }
        }
        return self._bq_insert_job(params, credentials, config)

    def _bq_export_table(self, params: dict, credentials: dict) -> dict:
        uris = params.get("destination_uris") or []
        if not uris or not all(str(u).startswith("gs://") for u in uris):
            raise ExecutionError(BAD_REQUEST, "destination_uris must be gs:// URIs")
        extract = {
            "sourceTable": self._bq_table_ref(params, credentials),
            "destinationUris": list(uris),
            "destinationFormat": params.get("format", "CSV"),
        }
        if params.get("compression"):
            extract["compression"] = params["compression"]
        return self._bq_insert_job(params, credentials, {"extract": extract})

    def _bq_load_table(self, params: dict, credentials: dict) -> dict:
        uris = params.get("source_uris") or []
        if not uris or not all(str(u).startswith("gs://") for u in uris):
            raise ExecutionError(BAD_REQUEST, "source_uris must be gs:// URIs")
        load = {
            "destinationTable": self._bq_table_ref(params, credentials),
            "sourceUris": list(uris),
            "sourceFormat": params.get("format", "CSV"),
            "writeDisposition": params.get("write_disposition", "WRITE_APPEND"),
            "createDisposition": "CREATE_IF_NEEDED",
        }
        if params.get("fields"):
            load["schema"] = {"fields": [_bq_field(f) for f in params["fields"]]}
        else:
            load["autodetect"] = True
        if params.get("skip_leading_rows") is not None:
            load["skipLeadingRows"] = int(params["skip_leading_rows"])
        return self._bq_insert_job(params, credentials, {"load": load})

    def _bq_delete_job(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        job = _seg(params.get("job_id"), "job_id")
        self._request(
            "DELETE",
            "bigquery",
            f"/projects/{project}/jobs/{job}/delete",
            credentials,
            params=self._bq_job_query(params),
        )
        return {"status": "deleted", "job_id": params["job_id"]}

    def _bq_routine_path(self, params: dict, credentials: dict) -> str:
        base = self._bq_dataset_path(params, credentials)
        return f"{base}/routines/{_seg(params.get('routine_id'), 'routine_id')}"

    def _bq_list_routines(self, params: dict, credentials: dict) -> dict:
        base = self._bq_dataset_path(params, credentials)
        query = _page(params, 1000, "maxResults")
        data = self._request(
            "GET", "bigquery", f"{base}/routines", credentials, params=query
        )
        return {
            "routines": [_bq_routine(r) for r in data.get("routines", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _bq_get_routine(self, params: dict, credentials: dict) -> dict:
        path = self._bq_routine_path(params, credentials)
        data = self._request("GET", "bigquery", path, credentials)
        return {
            "routine": {
                **_bq_routine(data),
                "definition_body": data.get("definitionBody"),
            }
        }

    def _bq_delete_routine(self, params: dict, credentials: dict) -> dict:
        path = self._bq_routine_path(params, credentials)
        self._request("DELETE", "bigquery", path, credentials)
        return {"status": "deleted", "routine_id": params["routine_id"]}

    def _bq_model_path(self, params: dict, credentials: dict) -> str:
        base = self._bq_dataset_path(params, credentials)
        return f"{base}/models/{_seg(params.get('model_id'), 'model_id')}"

    def _bq_list_models(self, params: dict, credentials: dict) -> dict:
        base = self._bq_dataset_path(params, credentials)
        query = _page(params, 1000, "maxResults")
        query.pop("filter", None)
        data = self._request(
            "GET", "bigquery", f"{base}/models", credentials, params=query
        )
        return {
            "models": [_bq_model(m) for m in data.get("models", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _bq_get_model(self, params: dict, credentials: dict) -> dict:
        path = self._bq_model_path(params, credentials)
        data = self._request("GET", "bigquery", path, credentials)
        return {"model": _bq_model(data)}

    def _bq_delete_model(self, params: dict, credentials: dict) -> dict:
        path = self._bq_model_path(params, credentials)
        self._request("DELETE", "bigquery", path, credentials)
        return {"status": "deleted", "model_id": params["model_id"]}

    # --- Pub/Sub: updates, ack deadlines, seek, snapshots, schemas ----------

    def _pubsub_update_topic(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_topic_path(params, credentials)
        topic, mask = {}, []
        if params.get("labels") is not None:
            topic["labels"] = params["labels"]
            mask.append("labels")
        if params.get("message_retention_seconds"):
            topic["messageRetentionDuration"] = (
                f"{int(params['message_retention_seconds'])}s"
            )
            mask.append("messageRetentionDuration")
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "pubsub",
            path,
            credentials,
            json={"topic": topic, "updateMask": ",".join(mask)},
        )
        return {"topic": _pubsub_topic(data)}

    def _pubsub_topic_subs(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_topic_path(params, credentials)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET", "pubsub", f"{path}/subscriptions", credentials, params=query
        )
        return {
            "subscriptions": data.get("subscriptions", []),
            "next_page_token": data.get("nextPageToken"),
        }

    def _pubsub_update_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        sub, mask = {}, []
        if params.get("ack_deadline_seconds"):
            sub["ackDeadlineSeconds"] = int(params["ack_deadline_seconds"])
            mask.append("ackDeadlineSeconds")
        if params.get("push_endpoint") is not None:
            sub["pushConfig"] = (
                {"pushEndpoint": params["push_endpoint"]}
                if params["push_endpoint"]
                else {}
            )
            mask.append("pushConfig")
        if params.get("retain_acked_messages") is not None:
            sub["retainAckedMessages"] = bool(params["retain_acked_messages"])
            mask.append("retainAckedMessages")
        if params.get("message_retention_seconds"):
            sub["messageRetentionDuration"] = (
                f"{int(params['message_retention_seconds'])}s"
            )
            mask.append("messageRetentionDuration")
        if params.get("labels") is not None:
            sub["labels"] = params["labels"]
            mask.append("labels")
        if params.get("dead_letter_topic"):
            project = self._project(credentials, params)
            topic = _seg(params["dead_letter_topic"], "dead_letter_topic")
            sub["deadLetterPolicy"] = {
                "deadLetterTopic": f"projects/{project}/topics/{topic}",
                "maxDeliveryAttempts": int(params.get("max_delivery_attempts", 5)),
            }
            mask.append("deadLetterPolicy")
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "pubsub",
            path,
            credentials,
            json={"subscription": sub, "updateMask": ",".join(mask)},
        )
        return {"subscription": _pubsub_subscription(data)}

    def _pubsub_detach_subscription(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        self._request("POST", "pubsub", f"{path}:detach", credentials, json={})
        return {"status": "detached", "subscription": path.lstrip("/")}

    def _pubsub_modify_ack_deadline(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        ack_ids = params.get("ack_ids") or []
        if not ack_ids:
            raise ExecutionError(BAD_REQUEST, "ack_ids is required")
        if params.get("ack_deadline_seconds") is None:
            raise ExecutionError(BAD_REQUEST, "ack_deadline_seconds is required")
        seconds = int(params["ack_deadline_seconds"])
        self._request(
            "POST",
            "pubsub",
            f"{path}:modifyAckDeadline",
            credentials,
            json={"ackIds": list(ack_ids), "ackDeadlineSeconds": seconds},
        )
        return {
            "status": "modified",
            "count": len(ack_ids),
            "ack_deadline_seconds": seconds,
        }

    def _pubsub_seek(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        if bool(params.get("time")) == bool(params.get("snapshot")):
            raise ExecutionError(BAD_REQUEST, "give exactly one of time or snapshot")
        if params.get("time"):
            body = {"time": params["time"]}
        else:
            project = self._project(credentials, params)
            snapshot = _seg(params["snapshot"], "snapshot")
            body = {"snapshot": f"projects/{project}/snapshots/{snapshot}"}
        self._request("POST", "pubsub", f"{path}:seek", credentials, json=body)
        return {"status": "seeked", "subscription": path.lstrip("/"), **body}

    def _pubsub_snapshot_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        return (
            f"/projects/{project}/snapshots/{_seg(params.get('snapshot'), 'snapshot')}"
        )

    def _pubsub_list_snapshots(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET", "pubsub", f"/projects/{project}/snapshots", credentials, params=query
        )
        return {
            "snapshots": [_pubsub_snapshot(s) for s in data.get("snapshots", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _pubsub_get_snapshot(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_snapshot_path(params, credentials)
        data = self._request("GET", "pubsub", path, credentials)
        return {"snapshot": _pubsub_snapshot(data)}

    def _pubsub_create_snapshot(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_snapshot_path(params, credentials)
        sub = self._pubsub_sub_path(params, credentials).lstrip("/")
        body = {"subscription": sub}
        if params.get("labels"):
            body["labels"] = params["labels"]
        data = self._request("PUT", "pubsub", path, credentials, json=body)
        return {"snapshot": _pubsub_snapshot(data)}

    def _pubsub_delete_snapshot(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_snapshot_path(params, credentials)
        self._request("DELETE", "pubsub", path, credentials)
        return {"status": "deleted", "snapshot": path.lstrip("/")}

    def _pubsub_schema_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        return f"/projects/{project}/schemas/{_seg(params.get('schema'), 'schema')}"

    def _pubsub_list_schemas(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params)
        query.pop("filter", None)
        query["view"] = "FULL" if params.get("include_definition") else "BASIC"
        data = self._request(
            "GET", "pubsub", f"/projects/{project}/schemas", credentials, params=query
        )
        return {
            "schemas": [_pubsub_schema(s) for s in data.get("schemas", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _pubsub_get_schema(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_schema_path(params, credentials)
        data = self._request(
            "GET", "pubsub", path, credentials, params={"view": "FULL"}
        )
        return {"schema": _pubsub_schema(data)}

    def _pubsub_create_schema(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        schema_id = params.get("schema")
        if not schema_id or not params.get("definition"):
            raise ExecutionError(BAD_REQUEST, "schema and definition are required")
        body = {"type": params.get("type", "AVRO"), "definition": params["definition"]}
        data = self._request(
            "POST",
            "pubsub",
            f"/projects/{project}/schemas",
            credentials,
            params={"schemaId": schema_id},
            json=body,
        )
        return {"schema": _pubsub_schema(data)}

    def _pubsub_delete_schema(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_schema_path(params, credentials)
        self._request("DELETE", "pubsub", path, credentials)
        return {"status": "deleted", "schema": path.lstrip("/")}

    def _pubsub_validate_message(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if params.get("message") is None:
            raise ExecutionError(BAD_REQUEST, "message is required")
        schema = self._pubsub_schema_path(params, credentials).lstrip("/")
        body = {
            "name": schema,
            "message": base64.b64encode(str(params["message"]).encode()).decode(),
            "encoding": params.get("encoding", "JSON"),
        }
        try:
            self._request(
                "POST",
                "pubsub",
                f"/projects/{project}/schemas:validateMessage",
                credentials,
                json=body,
            )
        except ExecutionError as e:
            if e.code != BAD_REQUEST:
                raise
            return {"valid": False, "error": e.message}
        return {"valid": True, "error": None}

    # --- IAM: account updates, keys, policies, custom roles -----------------

    def _iam_update_service_account(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params, credentials)
        account, mask = {}, []
        if params.get("display_name") is not None:
            account["displayName"] = params["display_name"]
            mask.append("displayName")
        if params.get("description") is not None:
            account["description"] = params["description"]
            mask.append("description")
        if not mask:
            raise ExecutionError(BAD_REQUEST, "display_name or description is required")
        data = self._request(
            "PATCH",
            "iam",
            path,
            credentials,
            json={"serviceAccount": account, "updateMask": ",".join(mask)},
        )
        return {"service_account": _service_account(data)}

    def _iam_undelete_service_account(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        unique_id = params.get("unique_id")
        if not unique_id or not str(unique_id).isdigit():
            raise ExecutionError(
                BAD_REQUEST, "unique_id must be the numeric account ID"
            )
        data = self._request(
            "POST",
            "iam",
            f"/projects/{project}/serviceAccounts/{unique_id}:undelete",
            credentials,
            json={},
        )
        return {"service_account": _service_account(data.get("restoredAccount") or {})}

    def _iam_get_sa_policy(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params, credentials)
        data = self._request(
            "POST",
            "iam",
            f"{path}:getIamPolicy",
            credentials,
            params={"options.requestedPolicyVersion": 3},
        )
        return {
            "bindings": data.get("bindings", []),
            "etag": data.get("etag"),
            "version": data.get("version"),
        }

    def _iam_set_sa_policy(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params, credentials)
        bindings = params.get("bindings")
        if not isinstance(bindings, list):
            raise ExecutionError(BAD_REQUEST, "bindings is required")
        policy = {"bindings": bindings, "version": 3}
        if params.get("etag"):
            policy["etag"] = params["etag"]
        data = self._request(
            "POST", "iam", f"{path}:setIamPolicy", credentials, json={"policy": policy}
        )
        return {
            "bindings": data.get("bindings", []),
            "etag": data.get("etag"),
            "version": data.get("version"),
        }

    def _iam_key_path(self, params: dict, credentials: dict) -> str:
        path = self._sa_path(params, credentials)
        return f"{path}/keys/{_seg(params.get('key_id'), 'key_id')}"

    def _iam_delete_key(self, params: dict, credentials: dict) -> dict:
        path = self._iam_key_path(params, credentials)
        self._request("DELETE", "iam", path, credentials)
        return {"status": "deleted", "key_id": path.rsplit("/", 1)[-1]}

    def _iam_disable_key(self, params: dict, credentials: dict) -> dict:
        path = self._iam_key_path(params, credentials)
        self._request("POST", "iam", f"{path}:disable", credentials, json={})
        return {"status": "disabled", "key_id": path.rsplit("/", 1)[-1]}

    def _iam_enable_key(self, params: dict, credentials: dict) -> dict:
        path = self._iam_key_path(params, credentials)
        self._request("POST", "iam", f"{path}:enable", credentials, json={})
        return {"status": "enabled", "key_id": path.rsplit("/", 1)[-1]}

    def _iam_custom_role_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        return f"/projects/{project}/roles/{_seg(params.get('role_id'), 'role_id')}"

    def _iam_create_role(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        role_id = params.get("role_id")
        permissions = params.get("permissions") or []
        if not role_id or not re.fullmatch(r"[A-Za-z0-9_.]{3,64}", str(role_id)):
            raise ExecutionError(
                BAD_REQUEST, "role_id must be 3-64 letters, digits, _ or ."
            )
        if not permissions:
            raise ExecutionError(BAD_REQUEST, "permissions is required")
        role = {
            "title": params.get("title") or role_id,
            "includedPermissions": list(permissions),
            "stage": params.get("stage", "GA"),
        }
        if params.get("description"):
            role["description"] = params["description"]
        data = self._request(
            "POST",
            "iam",
            f"/projects/{project}/roles",
            credentials,
            json={"roleId": role_id, "role": role},
        )
        return {"role": _iam_role(data)}

    def _iam_update_role(self, params: dict, credentials: dict) -> dict:
        path = self._iam_custom_role_path(params, credentials)
        role, mask = {}, []
        for src, dst in (
            ("title", "title"),
            ("description", "description"),
            ("stage", "stage"),
            ("permissions", "includedPermissions"),
        ):
            if params.get(src) is not None:
                role[dst] = params[src]
                mask.append(dst)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        if params.get("etag"):
            role["etag"] = params["etag"]
        data = self._request(
            "PATCH",
            "iam",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=role,
        )
        return {"role": _iam_role(data)}

    def _iam_delete_role(self, params: dict, credentials: dict) -> dict:
        path = self._iam_custom_role_path(params, credentials)
        return {"role": _iam_role(self._request("DELETE", "iam", path, credentials))}

    def _iam_undelete_role(self, params: dict, credentials: dict) -> dict:
        path = self._iam_custom_role_path(params, credentials)
        data = self._request("POST", "iam", f"{path}:undelete", credentials, json={})
        return {"role": _iam_role(data)}

    def _iam_grantable_roles(self, params: dict, credentials: dict) -> dict:
        resource = params.get("resource")
        if not resource:
            project = urllib.parse.unquote(self._project(credentials, params))
            resource = f"//cloudresourcemanager.googleapis.com/projects/{project}"
        elif not str(resource).startswith("//"):
            raise ExecutionError(BAD_REQUEST, "resource must be a full resource name")
        body = {"fullResourceName": resource, "view": "BASIC"}
        if params.get("page_size"):
            body["pageSize"] = min(int(params["page_size"]), 1000)
        if params.get("page_token"):
            body["pageToken"] = params["page_token"]
        data = self._request(
            "POST", "iam", "/roles:queryGrantableRoles", credentials, json=body
        )
        return {
            "roles": [_iam_role(r) for r in data.get("roles", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Cloud Monitoring: alert writes, channels, uptime checks, groups ----

    def _mon_path(self, params: dict, credentials: dict, kind: str, key: str) -> str:
        project = self._project(credentials, params)
        return f"/projects/{project}/{kind}/{_seg(params.get(key), key)}"

    def _mon_get_alert_policy(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "alertPolicies", "policy")
        data = self._request("GET", "monitoring", path, credentials)
        return {"alert_policy": _alert_policy(data)}

    def _mon_create_alert_policy(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        conditions = params.get("conditions") or []
        if not params.get("display_name") or not conditions:
            raise ExecutionError(
                BAD_REQUEST, "display_name and conditions are required"
            )
        body = {
            "displayName": params["display_name"],
            "conditions": list(conditions),
            "combiner": params.get("combiner", "OR"),
            "enabled": bool(params.get("enabled", True)),
        }
        _alert_policy_extras(body, params, [])
        data = self._request(
            "POST",
            "monitoring",
            f"/projects/{project}/alertPolicies",
            credentials,
            json=body,
        )
        return {"alert_policy": _alert_policy(data)}

    def _mon_update_alert_policy(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "alertPolicies", "policy")
        body, mask = {}, []
        for src, dst in (
            ("display_name", "displayName"),
            ("enabled", "enabled"),
            ("combiner", "combiner"),
            ("conditions", "conditions"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
                mask.append(dst)
        _alert_policy_extras(body, params, mask)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "monitoring",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"alert_policy": _alert_policy(data)}

    def _mon_delete_alert_policy(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "alertPolicies", "policy")
        self._request("DELETE", "monitoring", path, credentials)
        return {"status": "deleted", "policy": path.lstrip("/")}

    def _mon_list_channels(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET",
            "monitoring",
            f"/projects/{project}/notificationChannels",
            credentials,
            params=_page(params),
        )
        return {
            "notification_channels": [
                _notification_channel(c) for c in data.get("notificationChannels", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _mon_get_channel(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "notificationChannels", "channel")
        data = self._request("GET", "monitoring", path, credentials)
        return {"notification_channel": _notification_channel(data)}

    def _mon_create_channel(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        channel_type = params.get("type")
        labels = params.get("labels") or {}
        if channel_type not in ("email", "sms", "webhook_tokenauth", "pubsub"):
            raise ExecutionError(
                BAD_REQUEST, "type must be email, sms, webhook_tokenauth or pubsub"
            )
        if not labels:
            raise ExecutionError(BAD_REQUEST, "labels is required")
        body = {
            "type": channel_type,
            "displayName": params.get("display_name") or channel_type,
            "labels": labels,
            "enabled": True,
        }
        if params.get("description"):
            body["description"] = params["description"]
        data = self._request(
            "POST",
            "monitoring",
            f"/projects/{project}/notificationChannels",
            credentials,
            json=body,
        )
        return {"notification_channel": _notification_channel(data)}

    def _mon_delete_channel(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "notificationChannels", "channel")
        self._request(
            "DELETE",
            "monitoring",
            path,
            credentials,
            params={"force": bool(params.get("force", False))},
        )
        return {"status": "deleted", "channel": path.lstrip("/")}

    def _mon_list_uptime(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET",
            "monitoring",
            f"/projects/{project}/uptimeCheckConfigs",
            credentials,
            params=_page(params),
        )
        return {
            "uptime_checks": [
                _uptime_check(u) for u in data.get("uptimeCheckConfigs", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _mon_get_uptime(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "uptimeCheckConfigs", "check")
        data = self._request("GET", "monitoring", path, credentials)
        return {"uptime_check": _uptime_check(data)}

    def _mon_create_uptime(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        host = params.get("host")
        if not params.get("display_name") or not host:
            raise ExecutionError(BAD_REQUEST, "display_name and host are required")
        use_ssl = params.get("use_ssl", True)
        http_check = {
            "path": params.get("path") or "/",
            "port": int(params.get("port") or (443 if use_ssl else 80)),
            "useSsl": bool(use_ssl),
            "validateSsl": bool(use_ssl),
            "requestMethod": params.get("request_method", "GET"),
        }
        body = {
            "displayName": params["display_name"],
            "monitoredResource": {
                "type": "uptime_url",
                "labels": {"project_id": urllib.parse.unquote(project), "host": host},
            },
            "httpCheck": http_check,
            "period": f"{int(params.get('period_seconds', 60))}s",
            "timeout": f"{int(params.get('timeout_seconds', 10))}s",
        }
        if params.get("content_match"):
            body["contentMatchers"] = [{"content": params["content_match"]}]
        if params.get("regions"):
            body["selectedRegions"] = list(params["regions"])
        data = self._request(
            "POST",
            "monitoring",
            f"/projects/{project}/uptimeCheckConfigs",
            credentials,
            json=body,
        )
        return {"uptime_check": _uptime_check(data)}

    def _mon_delete_uptime(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "uptimeCheckConfigs", "check")
        self._request("DELETE", "monitoring", path, credentials)
        return {"status": "deleted", "check": path.lstrip("/")}

    def _mon_list_groups(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params)
        query.pop("filter", None)
        data = self._request(
            "GET",
            "monitoring",
            f"/projects/{project}/groups",
            credentials,
            params=query,
        )
        return {
            "groups": [_mon_group(g) for g in data.get("group", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _mon_get_group(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "groups", "group")
        return {
            "group": _mon_group(self._request("GET", "monitoring", path, credentials))
        }

    # --- GKE: cluster and node pool lifecycle -------------------------------

    def _gke_pool_path(self, params: dict, credentials: dict) -> str:
        path = self._gke_cluster_path(params, credentials)
        return f"{path}/nodePools/{_seg(params.get('node_pool'), 'node_pool')}"

    def _gke_create_cluster(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        cluster = {"name": name}
        if params.get("autopilot"):
            cluster["autopilot"] = {"enabled": True}
        else:
            pool = {
                "name": "default-pool",
                "initialNodeCount": int(params.get("node_count", 3)),
                "config": _gke_node_config(params),
            }
            cluster["nodePools"] = [pool]
        if params.get("release_channel"):
            cluster["releaseChannel"] = {"channel": params["release_channel"]}
        if params.get("network"):
            cluster["network"] = _seg(params["network"], "network")
        if params.get("subnetwork"):
            cluster["subnetwork"] = _seg(params["subnetwork"], "subnetwork")
        if params.get("labels"):
            cluster["resourceLabels"] = params["labels"]
        data = self._request(
            "POST",
            "container",
            f"{base}/clusters",
            credentials,
            json={"cluster": cluster},
        )
        return _compute_op(data)

    def _gke_update_cluster(self, params: dict, credentials: dict) -> dict:
        path = self._gke_cluster_path(params, credentials)
        update = {}
        if params.get("master_version"):
            update["desiredMasterVersion"] = params["master_version"]
        if params.get("release_channel"):
            update["desiredReleaseChannel"] = {"channel": params["release_channel"]}
        if len(update) != 1:
            raise ExecutionError(
                BAD_REQUEST, "give exactly one of master_version or release_channel"
            )
        data = self._request(
            "PUT", "container", path, credentials, json={"update": update}
        )
        return _compute_op(data)

    def _gke_delete_cluster(self, params: dict, credentials: dict) -> dict:
        path = self._gke_cluster_path(params, credentials)
        return _compute_op(self._request("DELETE", "container", path, credentials))

    def _gke_get_node_pool(self, params: dict, credentials: dict) -> dict:
        path = self._gke_pool_path(params, credentials)
        data = self._request("GET", "container", path, credentials)
        return {"node_pool": _gke_node_pool(data)}

    def _gke_create_node_pool(self, params: dict, credentials: dict) -> dict:
        path = self._gke_cluster_path(params, credentials)
        name = params.get("node_pool")
        if not name:
            raise ExecutionError(BAD_REQUEST, "node_pool is required")
        pool = {
            "name": name,
            "initialNodeCount": int(params.get("node_count", 1)),
            "config": _gke_node_config(params),
        }
        if params.get("max_nodes"):
            pool["autoscaling"] = {
                "enabled": True,
                "minNodeCount": int(params.get("min_nodes", 0)),
                "maxNodeCount": int(params["max_nodes"]),
            }
        data = self._request(
            "POST",
            "container",
            f"{path}/nodePools",
            credentials,
            json={"nodePool": pool},
        )
        return _compute_op(data)

    def _gke_delete_node_pool(self, params: dict, credentials: dict) -> dict:
        path = self._gke_pool_path(params, credentials)
        return _compute_op(self._request("DELETE", "container", path, credentials))

    def _gke_set_pool_size(self, params: dict, credentials: dict) -> dict:
        path = self._gke_pool_path(params, credentials)
        if params.get("node_count") is None:
            raise ExecutionError(BAD_REQUEST, "node_count is required")
        data = self._request(
            "POST",
            "container",
            f"{path}:setSize",
            credentials,
            json={"nodeCount": int(params["node_count"])},
        )
        return _compute_op(data)

    def _gke_set_pool_autoscaling(self, params: dict, credentials: dict) -> dict:
        path = self._gke_pool_path(params, credentials)
        enabled = bool(params.get("enabled", True))
        autoscaling = {"enabled": enabled}
        if enabled:
            if params.get("max_nodes") is None:
                raise ExecutionError(BAD_REQUEST, "max_nodes is required to enable")
            autoscaling["minNodeCount"] = int(params.get("min_nodes", 0))
            autoscaling["maxNodeCount"] = int(params["max_nodes"])
        data = self._request(
            "POST",
            "container",
            f"{path}:setAutoscaling",
            credentials,
            json={"autoscaling": autoscaling},
        )
        return _compute_op(data)

    def _gke_list_operations(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        location = _seg(params.get("location") or "-", "location")
        data = self._request(
            "GET",
            "container",
            f"/projects/{project}/locations/{location}/operations",
            credentials,
        )
        return {"operations": [_gke_operation(o) for o in data.get("operations", [])]}

    def _gke_get_operation(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        op = _seg(params.get("operation"), "operation")
        data = self._request("GET", "container", f"{base}/operations/{op}", credentials)
        return {"operation": _gke_operation(data)}

    def _gke_server_config(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        data = self._request("GET", "container", f"{base}/serverConfig", credentials)
        return {
            "default_cluster_version": data.get("defaultClusterVersion"),
            "valid_master_versions": data.get("validMasterVersions", []),
            "valid_node_versions": data.get("validNodeVersions", []),
            "default_image_type": data.get("defaultImageType"),
            "channels": [
                {
                    "channel": c.get("channel"),
                    "default_version": c.get("defaultVersion"),
                    "valid_versions": c.get("validVersions", []),
                }
                for c in data.get("channels", [])
            ],
        }

    # --- Cloud SQL: instance lifecycle, users, backups, import/export -------

    def _sql_create_instance(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        for field in ("name", "database_version", "tier", "region"):
            if not params.get(field):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        settings = {"tier": params["tier"]}
        settings.update(_sql_settings(params))
        body = {
            "name": params["name"],
            "databaseVersion": params["database_version"],
            "region": params["region"],
            "settings": settings,
        }
        if params.get("root_password"):
            body["rootPassword"] = params["root_password"]
        data = self._request(
            "POST", "sqladmin", f"/projects/{project}/instances", credentials, json=body
        )
        return _compute_op(data)

    def _sql_update_instance(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        settings = _sql_settings(params)
        if params.get("tier"):
            settings["tier"] = params["tier"]
        if not settings:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH", "sqladmin", path, credentials, json={"settings": settings}
        )
        return _compute_op(data)

    def _sql_delete_instance(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        return _compute_op(self._request("DELETE", "sqladmin", path, credentials))

    def _sql_create_database(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        if not params.get("database"):
            raise ExecutionError(BAD_REQUEST, "database is required")
        body = {"name": params["database"]}
        if params.get("charset"):
            body["charset"] = params["charset"]
        if params.get("collation"):
            body["collation"] = params["collation"]
        data = self._request(
            "POST", "sqladmin", f"{path}/databases", credentials, json=body
        )
        return _compute_op(data)

    def _sql_delete_database(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        database = _seg(params.get("database"), "database")
        data = self._request(
            "DELETE", "sqladmin", f"{path}/databases/{database}", credentials
        )
        return _compute_op(data)

    def _sql_list_users(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        data = self._request("GET", "sqladmin", f"{path}/users", credentials)
        return {
            "users": [
                {
                    "name": u.get("name"),
                    "host": u.get("host"),
                    "type": u.get("type"),
                    "password_policy": u.get("passwordPolicy"),
                }
                # password is write-only upstream and never copied here.
                for u in data.get("items", [])
            ]
        }

    def _sql_create_user(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        if not params.get("user"):
            raise ExecutionError(BAD_REQUEST, "user is required")
        body = {"name": params["user"], "type": params.get("type", "BUILT_IN")}
        if body["type"] == "BUILT_IN":
            if not params.get("password"):
                raise ExecutionError(BAD_REQUEST, "password is required for BUILT_IN")
            body["password"] = params["password"]
        if params.get("host"):
            body["host"] = params["host"]
        data = self._request(
            "POST", "sqladmin", f"{path}/users", credentials, json=body
        )
        return _compute_op(data)

    def _sql_delete_user(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        if not params.get("user"):
            raise ExecutionError(BAD_REQUEST, "user is required")
        query = {"name": params["user"]}
        if params.get("host"):
            query["host"] = params["host"]
        data = self._request(
            "DELETE", "sqladmin", f"{path}/users", credentials, params=query
        )
        return _compute_op(data)

    def _sql_create_backup(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        body = (
            {"description": params["description"]} if params.get("description") else {}
        )
        data = self._request(
            "POST", "sqladmin", f"{path}/backupRuns", credentials, json=body
        )
        return _compute_op(data)

    def _sql_delete_backup(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        backup = str(params.get("backup_id") or "")
        if not backup.isdigit():
            raise ExecutionError(BAD_REQUEST, "backup_id must be the numeric backup ID")
        data = self._request(
            "DELETE", "sqladmin", f"{path}/backupRuns/{backup}", credentials
        )
        return _compute_op(data)

    def _sql_transfer(self, params: dict, kind: str) -> dict:
        uri = str(params.get("uri") or "")
        if not uri.startswith("gs://"):
            raise ExecutionError(BAD_REQUEST, "uri must be a gs:// URI")
        file_type = params.get("file_type", "SQL")
        context = {"uri": uri, "fileType": file_type}
        databases = params.get("databases") or []
        if kind == "export":
            context["databases"] = list(databases)
            if file_type == "CSV":
                if not params.get("select_query"):
                    raise ExecutionError(
                        BAD_REQUEST, "select_query is required for CSV"
                    )
                context["csvExportOptions"] = {"selectQuery": params["select_query"]}
        else:
            if params.get("database"):
                context["database"] = params["database"]
            if file_type == "CSV":
                if not params.get("table"):
                    raise ExecutionError(BAD_REQUEST, "table is required for CSV")
                context["csvImportOptions"] = {"table": params["table"]}
        return context

    def _sql_export(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        body = {"exportContext": self._sql_transfer(params, "export")}
        data = self._request(
            "POST", "sqladmin", f"{path}/export", credentials, json=body
        )
        return _compute_op(data)

    def _sql_import(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        body = {"importContext": self._sql_transfer(params, "import")}
        data = self._request(
            "POST", "sqladmin", f"{path}/import", credentials, json=body
        )
        return _compute_op(data)

    def _sql_list_operations(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = _page(params, 1000, "maxResults")
        query.pop("filter", None)
        if params.get("instance"):
            query["instance"] = params["instance"]
        data = self._request(
            "GET",
            "sqladmin",
            f"/projects/{project}/operations",
            credentials,
            params=query,
        )
        return {
            "operations": [_sql_operation(o) for o in data.get("items", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def _sql_get_operation(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        op = _seg(params.get("operation"), "operation")
        data = self._request(
            "GET", "sqladmin", f"/projects/{project}/operations/{op}", credentials
        )
        return {"operation": _sql_operation(data)}

    def _sql_list_tiers(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET", "sqladmin", f"/projects/{project}/tiers", credentials
        )
        return {
            "tiers": [
                {
                    "tier": t.get("tier"),
                    "ram_bytes": _int(t.get("RAM")),
                    "disk_quota_bytes": _int(t.get("DiskQuota")),
                    "regions": t.get("region", []),
                }
                for t in data.get("items", [])
            ]
        }

    # --- Cloud Scheduler: create and update ---------------------------------

    def _sched_create_job(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = params.get("job")
        if not name or not params.get("schedule"):
            raise ExecutionError(BAD_REQUEST, "job and schedule are required")
        body, _ = self._sched_body(params, credentials)
        if not any(k in body for k in ("httpTarget", "pubsubTarget")):
            raise ExecutionError(BAD_REQUEST, "http_uri or pubsub_topic is required")
        body["name"] = f"{base.lstrip('/')}/jobs/{_seg(name, 'job')}"
        data = self._request(
            "POST", "scheduler", f"{base}/jobs", credentials, json=body
        )
        return {"job": _scheduler_job(data)}

    def _sched_update_job(self, params: dict, credentials: dict) -> dict:
        path = self._sched_job_path(params, credentials)
        body, mask = self._sched_body(params, credentials)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "scheduler",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"job": _scheduler_job(data)}

    def _sched_body(self, params: dict, credentials: dict) -> tuple:
        body, mask = {}, []
        for src, dst in (
            ("schedule", "schedule"),
            ("time_zone", "timeZone"),
            ("description", "description"),
        ):
            if params.get(src):
                body[dst] = params[src]
                mask.append(dst)
        if params.get("attempt_deadline_seconds"):
            body["attemptDeadline"] = f"{int(params['attempt_deadline_seconds'])}s"
            mask.append("attemptDeadline")
        if params.get("retry_count") is not None:
            body["retryConfig"] = {"retryCount": int(params["retry_count"])}
            mask.append("retryConfig.retryCount")
        if params.get("http_uri") and params.get("pubsub_topic"):
            raise ExecutionError(BAD_REQUEST, "give http_uri or pubsub_topic, not both")
        if params.get("http_uri"):
            uri = str(params["http_uri"])
            if not uri.startswith(("https://", "http://")):
                raise ExecutionError(BAD_REQUEST, "http_uri must be an http(s) URL")
            target = {"uri": uri, "httpMethod": params.get("http_method", "POST")}
            if params.get("body") is not None:
                target["body"] = base64.b64encode(str(params["body"]).encode()).decode()
            if params.get("headers"):
                target["headers"] = params["headers"]
            if params.get("oidc_service_account_email"):
                target["oidcToken"] = {
                    "serviceAccountEmail": params["oidc_service_account_email"]
                }
            body["httpTarget"] = target
            mask.append("httpTarget")
        if params.get("pubsub_topic"):
            project = self._project(credentials, params)
            topic = _seg(params["pubsub_topic"], "pubsub_topic")
            target = {"topicName": f"projects/{project}/topics/{topic}"}
            if params.get("body") is not None:
                target["data"] = base64.b64encode(str(params["body"]).encode()).decode()
            if params.get("attributes"):
                target["attributes"] = params["attributes"]
            body["pubsubTarget"] = target
            mask.append("pubsubTarget")
        return body, mask

    # --- Cloud Billing: project billing account -----------------------------

    def _billing_update_project(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        account = params.get("billing_account")
        if account is None:
            raise ExecutionError(BAD_REQUEST, "billing_account is required")
        if account:
            ident = str(account).rsplit("/", 1)[-1]
            if not re.fullmatch(r"[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}", ident):
                raise ExecutionError(
                    BAD_REQUEST, "billing_account must look like 012345-6789AB-CDEF01"
                )
            account = f"billingAccounts/{ident}"
        data = self._request(
            "PUT",
            "cloudbilling",
            f"/projects/{project}/billingInfo",
            credentials,
            json={"billingAccountName": account},
        )
        return {
            "project_id": data.get("projectId"),
            "billing_account": data.get("billingAccountName"),
            "billing_enabled": bool(data.get("billingEnabled")),
        }

    # --- Cloud Build: submit, retry, approve, trigger management ------------

    def _cb_create_build(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        steps = params.get("steps") or []
        if not steps:
            raise ExecutionError(BAD_REQUEST, "steps is required")
        build = {"steps": [_cb_step(s) for s in steps]}
        if params.get("source_bucket") or params.get("source_object"):
            if not params.get("source_bucket") or not params.get("source_object"):
                raise ExecutionError(
                    BAD_REQUEST, "source_bucket and source_object go together"
                )
            build["source"] = {
                "storageSource": {
                    "bucket": params["source_bucket"],
                    "object": params["source_object"],
                }
            }
        if params.get("images"):
            build["images"] = list(params["images"])
        if params.get("timeout_seconds"):
            build["timeout"] = f"{int(params['timeout_seconds'])}s"
        if params.get("substitutions"):
            build["substitutions"] = params["substitutions"]
        if params.get("tags"):
            build["tags"] = list(params["tags"])
        if params.get("service_account_email"):
            project = urllib.parse.unquote(self._project(credentials, params))
            build["serviceAccount"] = (
                f"projects/{project}/serviceAccounts/{params['service_account_email']}"
            )
            build["options"] = {"logging": "CLOUD_LOGGING_ONLY"}
        data = self._request(
            "POST", "cloudbuild", f"{base}/builds", credentials, json=build
        )
        meta = (data.get("metadata") or {}).get("build") or {}
        return {**_lro(data), "build": _cloud_build(meta) if meta else None}

    def _cb_retry_build(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        build = _seg(params.get("build_id"), "build_id")
        data = self._request(
            "POST", "cloudbuild", f"{base}/builds/{build}:retry", credentials, json={}
        )
        meta = (data.get("metadata") or {}).get("build") or {}
        return {**_lro(data), "build": _cloud_build(meta) if meta else None}

    def _cb_approve_build(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        build = _seg(params.get("build_id"), "build_id")
        decision = params.get("decision")
        if decision not in ("APPROVED", "REJECTED"):
            raise ExecutionError(BAD_REQUEST, "decision must be APPROVED or REJECTED")
        result = {"decision": decision}
        if params.get("comment"):
            result["comment"] = params["comment"]
        data = self._request(
            "POST",
            "cloudbuild",
            f"{base}/builds/{build}:approve",
            credentials,
            json={"approvalResult": result},
        )
        return _lro(data)

    def _cb_trigger_path(self, params: dict, credentials: dict) -> str:
        base = self._cb_base(params, credentials)
        return f"{base}/triggers/{_seg(params.get('trigger_id'), 'trigger_id')}"

    def _cb_get_trigger(self, params: dict, credentials: dict) -> dict:
        path = self._cb_trigger_path(params, credentials)
        data = self._request("GET", "cloudbuild", path, credentials)
        return {"trigger": _cb_trigger(data)}

    def _cb_create_trigger(self, params: dict, credentials: dict) -> dict:
        base = self._cb_base(params, credentials)
        if not params.get("name"):
            raise ExecutionError(BAD_REQUEST, "name is required")
        trigger = _cb_trigger_body(params, require_source=True)
        trigger["name"] = params["name"]
        data = self._request(
            "POST", "cloudbuild", f"{base}/triggers", credentials, json=trigger
        )
        return {"trigger": _cb_trigger(data)}

    def _cb_update_trigger(self, params: dict, credentials: dict) -> dict:
        path = self._cb_trigger_path(params, credentials)
        current = self._request("GET", "cloudbuild", path, credentials)
        changes = _cb_trigger_body(params, require_source=False)
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        if "github" in changes:
            current["github"] = {
                **(current.get("github") or {}),
                **changes.pop("github"),
            }
        current.update(changes)
        data = self._request("PATCH", "cloudbuild", path, credentials, json=current)
        return {"trigger": _cb_trigger(data)}

    def _cb_delete_trigger(self, params: dict, credentials: dict) -> dict:
        path = self._cb_trigger_path(params, credentials)
        self._request("DELETE", "cloudbuild", path, credentials)
        return {"status": "deleted", "trigger_id": params["trigger_id"]}

    # --- Artifact Registry: repository writes, versions, tags --------------

    def _ar_package_path(self, params: dict, credentials: dict) -> str:
        repo = self._ar_repo_path(params, credentials)
        return f"{repo}/packages/{_ar_id(params.get('package'), 'package')}"

    def _ar_get_repository(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials)
        data = self._request("GET", "artifactregistry", path, credentials)
        return {"repository": _ar_repository(data)}

    def _ar_create_repository(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        repo_id = params.get("repository")
        if not repo_id or not params.get("format"):
            raise ExecutionError(BAD_REQUEST, "repository and format are required")
        body = {"format": params["format"]}
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("labels"):
            body["labels"] = params["labels"]
        if params.get("immutable_tags") is not None:
            body["dockerConfig"] = {"immutableTags": bool(params["immutable_tags"])}
        data = self._request(
            "POST",
            "artifactregistry",
            f"{base}/repositories",
            credentials,
            params={"repositoryId": repo_id},
            json=body,
        )
        return _lro(data)

    def _ar_update_repository(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials)
        body, mask = {}, []
        if params.get("description") is not None:
            body["description"] = params["description"]
            mask.append("description")
        if params.get("labels") is not None:
            body["labels"] = params["labels"]
            mask.append("labels")
        if not mask:
            raise ExecutionError(BAD_REQUEST, "description or labels is required")
        data = self._request(
            "PATCH",
            "artifactregistry",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"repository": _ar_repository(data)}

    def _ar_delete_repository(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials)
        return _lro(self._request("DELETE", "artifactregistry", path, credentials))

    def _ar_get_package(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials)
        data = self._request("GET", "artifactregistry", path, credentials)
        return {"package": _ar_package(data)}

    def _ar_get_version(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials)
        version = _ar_id(params.get("version"), "version")
        data = self._request(
            "GET",
            "artifactregistry",
            f"{path}/versions/{version}",
            credentials,
            params={"view": "FULL"},
        )
        return {"version": _ar_version(data)}

    def _ar_delete_package(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials)
        return _lro(self._request("DELETE", "artifactregistry", path, credentials))

    def _ar_list_versions(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials) + "/versions"
        return self._ar_list(
            path,
            "versions",
            params,
            credentials,
            _ar_version,
        )

    def _ar_delete_version(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials)
        version = _ar_id(params.get("version"), "version")
        data = self._request(
            "DELETE",
            "artifactregistry",
            f"{path}/versions/{version}",
            credentials,
            params={"force": bool(params.get("force", False))},
        )
        return _lro(data)

    def _ar_list_tags(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials) + "/tags"
        return self._ar_list(
            path,
            "tags",
            params,
            credentials,
            lambda t: {"name": t.get("name"), "version": t.get("version")},
        )

    def _ar_delete_tag(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials)
        tag = _ar_id(params.get("tag"), "tag")
        self._request("DELETE", "artifactregistry", f"{path}/tags/{tag}", credentials)
        return {"status": "deleted", "tag": urllib.parse.unquote(tag)}

    # --- Cloud DNS: zone writes, record updates, change history ------------

    def _dns_create_zone(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name, dns_name = params.get("zone"), params.get("dns_name")
        if not name or not dns_name:
            raise ExecutionError(BAD_REQUEST, "zone and dns_name are required")
        body = {
            "name": name,
            "dnsName": dns_name if dns_name.endswith(".") else f"{dns_name}.",
            "description": params.get("description") or "",
            "visibility": params.get("visibility", "public"),
        }
        if params.get("labels"):
            body["labels"] = params["labels"]
        if body["visibility"] == "private":
            networks = params.get("networks") or []
            if not networks:
                raise ExecutionError(
                    BAD_REQUEST, "networks is required for private zones"
                )
            body["privateVisibilityConfig"] = {
                "networks": [
                    {
                        "networkUrl": "https://www.googleapis.com/compute/v1/projects/"
                        f"{project}/global/networks/{_seg(n, 'networks')}"
                    }
                    for n in networks
                ]
            }
        if params.get("dnssec"):
            body["dnssecConfig"] = {"state": "on"}
        data = self._request(
            "POST", "dns", f"/projects/{project}/managedZones", credentials, json=body
        )
        return {"managed_zone": _dns_zone(data)}

    def _dns_delete_zone(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params, credentials)
        self._request("DELETE", "dns", path, credentials)
        return {"status": "deleted", "zone": params["zone"]}

    def _dns_update_record_set(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params, credentials)
        name = params.get("name") or ""
        name = name if name.endswith(".") else f"{name}."
        rtype = params.get("type")
        rrdatas = params.get("rrdatas") or []
        if not rtype or not rrdatas:
            raise ExecutionError(BAD_REQUEST, "type and rrdatas are required")
        body = {"name": name, "type": rtype, "rrdatas": list(rrdatas)}
        if params.get("ttl"):
            body["ttl"] = int(params["ttl"])
        data = self._request(
            "PATCH",
            "dns",
            f"{path}/rrsets/{_seg(name, 'name')}/{_seg(rtype, 'type')}",
            credentials,
            json=body,
        )
        return {"record_set": _dns_rrset(data)}

    def _dns_list_changes(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params, credentials)
        query = _page(params, 1000, "maxResults")
        query.pop("filter", None)
        query["sortBy"] = "changeSequence"
        data = self._request("GET", "dns", f"{path}/changes", credentials, params=query)
        return {
            "changes": [
                {
                    "id": c.get("id"),
                    "status": c.get("status"),
                    "start_time": c.get("startTime"),
                    "additions": [_dns_rrset(r) for r in c.get("additions", [])],
                    "deletions": [_dns_rrset(r) for r in c.get("deletions", [])],
                }
                for c in data.get("changes", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Secret Manager: metadata updates and access policy -----------------

    def _secrets_update(self, params: dict, credentials: dict) -> dict:
        path = self._secret_path(params, credentials)
        body, mask = {}, []
        if params.get("labels") is not None:
            body["labels"] = params["labels"]
            mask.append("labels")
        if params.get("expire_time"):
            body["expireTime"] = params["expire_time"]
            mask.append("expireTime")
        if params.get("version_aliases") is not None:
            body["versionAliases"] = params["version_aliases"]
            mask.append("versionAliases")
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "secretmanager",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"secret": _secret(data)}

    def _secrets_get_version(self, params: dict, credentials: dict) -> dict:
        path = self._secret_path(params, credentials)
        version = _seg(params.get("version"), "version")
        data = self._request(
            "GET", "secretmanager", f"{path}/versions/{version}", credentials
        )
        return {"version": _secret_version(data)}

    def _secrets_get_iam_policy(self, params: dict, credentials: dict) -> dict:
        path = self._secret_path(params, credentials)
        data = self._request(
            "GET",
            "secretmanager",
            f"{path}:getIamPolicy",
            credentials,
            params={"options.requestedPolicyVersion": 3},
        )
        return {
            "bindings": data.get("bindings", []),
            "etag": data.get("etag"),
            "version": data.get("version"),
        }

    def _secrets_set_iam_policy(self, params: dict, credentials: dict) -> dict:
        path = self._secret_path(params, credentials)
        bindings = params.get("bindings")
        if not isinstance(bindings, list):
            raise ExecutionError(BAD_REQUEST, "bindings is required")
        policy = {"bindings": bindings, "version": 3}
        if params.get("etag"):
            policy["etag"] = params["etag"]
        data = self._request(
            "POST",
            "secretmanager",
            f"{path}:setIamPolicy",
            credentials,
            json={"policy": policy},
        )
        return {
            "bindings": data.get("bindings", []),
            "etag": data.get("etag"),
            "version": data.get("version"),
        }

    # --- Shared: resource IAM policies and list paging --------------------

    def _get_iam(
        self, service: str, path: str, credentials: dict, post: bool = False
    ) -> dict:
        if post:
            data = self._request(
                "POST",
                service,
                f"{path}:getIamPolicy",
                credentials,
                json={"options": {"requestedPolicyVersion": 3}},
            )
        else:
            data = self._request(
                "GET",
                service,
                f"{path}:getIamPolicy",
                credentials,
                params={"options.requestedPolicyVersion": 3},
            )
        return _iam_policy(data)

    def _set_iam(
        self, service: str, path: str, params: dict, credentials: dict
    ) -> dict:
        bindings = params.get("bindings")
        if not isinstance(bindings, list):
            raise ExecutionError(BAD_REQUEST, "bindings is required")
        policy = {"bindings": bindings, "version": 3}
        if params.get("etag"):
            policy["etag"] = params["etag"]
        data = self._request(
            "POST",
            service,
            f"{path}:setIamPolicy",
            credentials,
            json={"policy": policy},
        )
        return _iam_policy(data)

    def _list_resources(
        self,
        service: str,
        path: str,
        api_key: str,
        params: dict,
        credentials: dict,
        shape,
        limit: int = 1000,
        query: dict | None = None,
    ) -> dict:
        page = _page(params, limit)
        page.update(query or {})
        data = self._request("GET", service, path, credentials, params=page)
        return {
            _snake(api_key): [shape(item) for item in data.get(api_key, [])],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Pub/Sub: access policies and schema revisions -------------------

    def _pubsub_get_topic_iam(self, params: dict, credentials: dict) -> dict:
        return self._get_iam(
            "pubsub", self._pubsub_topic_path(params, credentials), credentials
        )

    def _pubsub_set_topic_iam(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_topic_path(params, credentials)
        return self._set_iam("pubsub", path, params, credentials)

    def _pubsub_get_sub_iam(self, params: dict, credentials: dict) -> dict:
        return self._get_iam(
            "pubsub", self._pubsub_sub_path(params, credentials), credentials
        )

    def _pubsub_set_sub_iam(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_sub_path(params, credentials)
        return self._set_iam("pubsub", path, params, credentials)

    def _pubsub_list_schema_revisions(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_schema_path(params, credentials)
        view = "FULL" if params.get("include_definition") else "BASIC"
        return self._list_resources(
            "pubsub",
            f"{path}:listRevisions",
            "schemas",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _pubsub_schema,
            query={"view": view},
        )

    def _pubsub_commit_schema(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_schema_path(params, credentials)
        if not params.get("type") or not params.get("definition"):
            raise ExecutionError(BAD_REQUEST, "type and definition are required")
        body = {
            "schema": {
                "name": path.lstrip("/"),
                "type": params["type"],
                "definition": params["definition"],
            }
        }
        data = self._request("POST", "pubsub", f"{path}:commit", credentials, json=body)
        return {"schema": _pubsub_schema(data)}

    def _pubsub_rollback_schema(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_schema_path(params, credentials)
        if not params.get("revision_id"):
            raise ExecutionError(BAD_REQUEST, "revision_id is required")
        data = self._request(
            "POST",
            "pubsub",
            f"{path}:rollback",
            credentials,
            json={"revisionId": params["revision_id"]},
        )
        return {"schema": _pubsub_schema(data)}

    def _pubsub_delete_schema_revision(self, params: dict, credentials: dict) -> dict:
        path = self._pubsub_schema_path(params, credentials)
        if not params.get("revision_id"):
            raise ExecutionError(BAD_REQUEST, "revision_id is required")
        data = self._request(
            "DELETE",
            "pubsub",
            f"{path}:deleteRevision",
            credentials,
            params={"revisionId": params["revision_id"]},
        )
        return {"schema": _pubsub_schema(data)}

    # --- Cloud Run: job access policies and worker pools ---------------

    def _run_get_job_iam(self, params: dict, credentials: dict) -> dict:
        return self._get_iam(
            "run", self._run_job_path(params, credentials), credentials
        )

    def _run_set_job_iam(self, params: dict, credentials: dict) -> dict:
        path = self._run_job_path(params, credentials)
        return self._set_iam("run", path, params, credentials)

    def _run_list_worker_pools(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        query = {"showDeleted": True} if params.get("show_deleted") else {}
        return self._list_resources(
            "run",
            f"{base}/workerPools",
            "workerPools",
            params,
            credentials,
            _run_worker_pool,
            query=query,
        )

    def _run_get_worker_pool(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        pool = _seg(params.get("worker_pool"), "worker_pool")
        data = self._request("GET", "run", f"{base}/workerPools/{pool}", credentials)
        return {"worker_pool": _run_worker_pool(data)}

    def _run_delete_worker_pool(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        pool = _seg(params.get("worker_pool"), "worker_pool")
        data = self._request("DELETE", "run", f"{base}/workerPools/{pool}", credentials)
        return _lro(data)

    def _run_create_worker_pool(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        name = params.get("worker_pool")
        if not name or not params.get("image"):
            raise ExecutionError(BAD_REQUEST, "worker_pool and image are required")
        body = {"template": {"containers": [{}]}}
        _apply_run_worker_pool(body, params)
        data = self._request(
            "POST",
            "run",
            f"{base}/workerPools",
            credentials,
            params={"workerPoolId": _seg(name, "worker_pool")},
            json=body,
        )
        return _lro(data)

    def _run_update_worker_pool(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        path = f"{base}/workerPools/{_seg(params.get('worker_pool'), 'worker_pool')}"
        current = self._request("GET", "run", path, credentials)
        current.setdefault("template", {}).setdefault("containers", [{}])
        if not _apply_run_worker_pool(current, params):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        return _lro(self._request("PATCH", "run", path, credentials, json=current))

    # --- Resource Manager: folder and org policies, tag edits ----------

    def _folders_get_iam(self, params: dict, credentials: dict) -> dict:
        folder = _seg(params.get("folder_id"), "folder_id")
        return self._get_iam("crm", f"/folders/{folder}", credentials, post=True)

    def _folders_set_iam(self, params: dict, credentials: dict) -> dict:
        folder = _seg(params.get("folder_id"), "folder_id")
        if not params.get("etag"):
            raise ExecutionError(BAD_REQUEST, "etag is required")
        return self._set_iam("crm", f"/folders/{folder}", params, credentials)

    def _orgs_get_iam(self, params: dict, credentials: dict) -> dict:
        org = _seg(params.get("organization_id"), "organization_id")
        return self._get_iam("crm", f"/organizations/{org}", credentials, post=True)

    def _orgs_set_iam(self, params: dict, credentials: dict) -> dict:
        org = _seg(params.get("organization_id"), "organization_id")
        if not params.get("etag"):
            raise ExecutionError(BAD_REQUEST, "etag is required")
        return self._set_iam("crm", f"/organizations/{org}", params, credentials)

    def _tags_update_key(self, params: dict, credentials: dict) -> dict:
        key = _seg(params.get("tag_key"), "tag_key")
        return self._tags_patch(f"/tagKeys/{key}", params, credentials)

    def _tags_update_value(self, params: dict, credentials: dict) -> dict:
        value = _seg(params.get("tag_value"), "tag_value")
        return self._tags_patch(f"/tagValues/{value}", params, credentials)

    def _tags_patch(self, path: str, params: dict, credentials: dict) -> dict:
        if params.get("description") is None:
            raise ExecutionError(BAD_REQUEST, "description is required")
        body = {"description": params["description"]}
        if params.get("etag"):
            body["etag"] = params["etag"]
        data = self._request(
            "PATCH",
            "crm",
            path,
            credentials,
            params={"updateMask": "description"},
            json=body,
        )
        return _lro(data)

    def _tags_list_effective(self, params: dict, credentials: dict) -> dict:
        return self._list_resources(
            "crm",
            "/effectiveTags",
            "effectiveTags",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            lambda e: _fields(
                e,
                "tagValue",
                "namespacedTagValue",
                "tagKey",
                "namespacedTagKey",
                "tagKeyParentName",
                "inherited",
            ),
            limit=300,
            query={"parent": self._tags_resource(params, credentials)},
        )

    # --- Artifact Registry: files, tag writes, repository policy -------

    def _ar_list_files(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials) + "/files"
        return self._list_resources(
            "artifactregistry", path, "files", params, credentials, _ar_file
        )

    def _ar_get_file(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials)
        name = _ar_id(params.get("file"), "file")
        data = self._request(
            "GET", "artifactregistry", f"{path}/files/{name}", credentials
        )
        return {"file": _ar_file(data)}

    def _ar_create_tag(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials)
        if not params.get("tag"):
            raise ExecutionError(BAD_REQUEST, "tag is required")
        body = {
            "version": f"{path.lstrip('/')}/versions/{_ar_id(params.get('version'), 'version')}"
        }
        data = self._request(
            "POST",
            "artifactregistry",
            f"{path}/tags",
            credentials,
            params={"tagId": params["tag"]},
            json=body,
        )
        return {"tag": {"name": data.get("name"), "version": data.get("version")}}

    def _ar_update_tag(self, params: dict, credentials: dict) -> dict:
        path = self._ar_package_path(params, credentials)
        tag = _ar_id(params.get("tag"), "tag")
        body = {
            "version": f"{path.lstrip('/')}/versions/{_ar_id(params.get('version'), 'version')}"
        }
        data = self._request(
            "PATCH",
            "artifactregistry",
            f"{path}/tags/{tag}",
            credentials,
            params={"updateMask": "version"},
            json=body,
        )
        return {"tag": {"name": data.get("name"), "version": data.get("version")}}

    def _ar_get_repo_iam(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials)
        return self._get_iam("artifactregistry", path, credentials)

    def _ar_set_repo_iam(self, params: dict, credentials: dict) -> dict:
        path = self._ar_repo_path(params, credentials)
        return self._set_iam("artifactregistry", path, params, credentials)

    # --- BigQuery: routine and model writes, table access, row policies ---

    def _bq_create_routine(self, params: dict, credentials: dict) -> dict:
        base = self._bq_dataset_path(params, credentials)
        if not params.get("routine_id") or not params.get("definition_body"):
            raise ExecutionError(
                BAD_REQUEST, "routine_id and definition_body are required"
            )
        body = {
            "routineReference": {
                "projectId": urllib.parse.unquote(self._project(credentials, params)),
                "datasetId": params["dataset_id"],
                "routineId": params["routine_id"],
            },
            "routineType": params.get("routine_type", "SCALAR_FUNCTION"),
            "language": params.get("language", "SQL"),
        }
        body.update(_bq_routine_body(params))
        data = self._request(
            "POST", "bigquery", f"{base}/routines", credentials, json=body
        )
        return {"routine": _bq_routine(data)}

    def _bq_update_routine(self, params: dict, credentials: dict) -> dict:
        path = self._bq_routine_path(params, credentials)
        changes = _bq_routine_body(params)
        for src, dst in (("routine_type", "routineType"), ("language", "language")):
            if params.get(src):
                changes[dst] = params[src]
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        current = self._request("GET", "bigquery", path, credentials)
        body = {
            k: current[k]
            for k in (
                "routineReference",
                "routineType",
                "language",
                "definitionBody",
                "arguments",
                "returnType",
                "description",
            )
            if k in current
        }
        body.update(changes)
        data = self._request("PUT", "bigquery", path, credentials, json=body)
        return {"routine": _bq_routine(data)}

    def _bq_update_model(self, params: dict, credentials: dict) -> dict:
        path = self._bq_model_path(params, credentials)
        body = {}
        for src, dst in (
            ("description", "description"),
            ("friendly_name", "friendlyName"),
            ("labels", "labels"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        if params.get("expiration_ms") is not None:
            body["expirationTime"] = str(int(params["expiration_ms"]))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", "bigquery", path, credentials, json=body)
        return {"model": _bq_model(data)}

    def _bq_get_table_iam(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials)
        return self._get_iam("bigquery", path, credentials, post=True)

    def _bq_set_table_iam(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials)
        return self._set_iam("bigquery", path, params, credentials)

    def _bq_list_row_policies(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials) + "/rowAccessPolicies"
        return self._list_resources(
            "bigquery",
            path,
            "rowAccessPolicies",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _bq_row_policy,
        )

    def _bq_get_row_policy(self, params: dict, credentials: dict) -> dict:
        path = self._bq_row_policy_path(params, credentials)
        return {
            "row_access_policy": _bq_row_policy(
                self._request("GET", "bigquery", path, credentials)
            )
        }

    def _bq_create_row_policy(self, params: dict, credentials: dict) -> dict:
        path = self._bq_table_path(params, credentials)
        body = self._bq_row_policy_body(params, credentials)
        data = self._request(
            "POST", "bigquery", f"{path}/rowAccessPolicies", credentials, json=body
        )
        return {"row_access_policy": _bq_row_policy(data)}

    def _bq_update_row_policy(self, params: dict, credentials: dict) -> dict:
        path = self._bq_row_policy_path(params, credentials)
        body = self._bq_row_policy_body(params, credentials)
        data = self._request("PUT", "bigquery", path, credentials, json=body)
        return {"row_access_policy": _bq_row_policy(data)}

    def _bq_delete_row_policy(self, params: dict, credentials: dict) -> dict:
        path = self._bq_row_policy_path(params, credentials)
        self._request("DELETE", "bigquery", path, credentials)
        return {"status": "deleted", "policy_id": params["policy_id"]}

    def _bq_row_policy_path(self, params: dict, credentials: dict) -> str:
        base = self._bq_table_path(params, credentials)
        return f"{base}/rowAccessPolicies/{_seg(params.get('policy_id'), 'policy_id')}"

    def _bq_row_policy_body(self, params: dict, credentials: dict) -> dict:
        grantees = params.get("grantees") or []
        if (
            not params.get("policy_id")
            or not params.get("filter_predicate")
            or not grantees
        ):
            raise ExecutionError(
                BAD_REQUEST, "policy_id, filter_predicate and grantees are required"
            )
        return {
            "rowAccessPolicyReference": {
                "projectId": urllib.parse.unquote(self._project(credentials, params)),
                "datasetId": params["dataset_id"],
                "tableId": params["table_id"],
                "policyId": params["policy_id"],
            },
            "filterPredicate": params["filter_predicate"],
            "grantees": list(grantees),
        }

    # --- BigQuery Data Transfer: scheduled queries and transfers -------

    def _bqdts_list_sources(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        return self._list_resources(
            "bigquerydatatransfer",
            f"{base}/dataSources",
            "dataSources",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            lambda d: _fields(
                d,
                "dataSourceId",
                "displayName",
                "description",
                "transferType",
                "defaultSchedule",
                "authorizationType",
                "dataRefreshType",
            ),
        )

    def _bqdts_list_configs(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        query = {}
        if params.get("data_source_ids"):
            query["dataSourceIds"] = list(params["data_source_ids"])
        return self._list_resources(
            "bigquerydatatransfer",
            f"{base}/transferConfigs",
            "transferConfigs",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _bq_transfer_config,
            query=query,
        )

    def _bqdts_get_config(self, params: dict, credentials: dict) -> dict:
        path = self._bqdts_config_path(params, credentials)
        data = self._request("GET", "bigquerydatatransfer", path, credentials)
        return {"transfer_config": _bq_transfer_config(data)}

    def _bqdts_create_config(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        if not params.get("data_source_id") or not params.get("display_name"):
            raise ExecutionError(
                BAD_REQUEST, "data_source_id and display_name are required"
            )
        body, _ = _bq_transfer_body(params)
        body["dataSourceId"] = params["data_source_id"]
        query = {}
        if params.get("service_account_email"):
            query["serviceAccountName"] = params["service_account_email"]
        data = self._request(
            "POST",
            "bigquerydatatransfer",
            f"{base}/transferConfigs",
            credentials,
            params=query,
            json=body,
        )
        return {"transfer_config": _bq_transfer_config(data)}

    def _bqdts_update_config(self, params: dict, credentials: dict) -> dict:
        path = self._bqdts_config_path(params, credentials)
        body, mask = _bq_transfer_body(params)
        query = {}
        if params.get("service_account_email"):
            query["serviceAccountName"] = params["service_account_email"]
            mask.append("service_account_name")
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query["updateMask"] = ",".join(mask)
        data = self._request(
            "PATCH", "bigquerydatatransfer", path, credentials, params=query, json=body
        )
        return {"transfer_config": _bq_transfer_config(data)}

    def _bqdts_delete_config(self, params: dict, credentials: dict) -> dict:
        path = self._bqdts_config_path(params, credentials)
        self._request("DELETE", "bigquerydatatransfer", path, credentials)
        return {"status": "deleted", "transfer_config": path.lstrip("/")}

    def _bqdts_start_runs(self, params: dict, credentials: dict) -> dict:
        path = self._bqdts_config_path(params, credentials)
        if params.get("start_time") or params.get("end_time"):
            if not params.get("start_time") or not params.get("end_time"):
                raise ExecutionError(BAD_REQUEST, "start_time and end_time go together")
            body = {
                "requestedTimeRange": {
                    "startTime": params["start_time"],
                    "endTime": params["end_time"],
                }
            }
        else:
            body = {"requestedRunTime": params.get("run_time") or _utc_now()}
        data = self._request(
            "POST",
            "bigquerydatatransfer",
            f"{path}:startManualRuns",
            credentials,
            json=body,
        )
        return {"runs": [_bq_transfer_run(r) for r in data.get("runs", [])]}

    def _bqdts_list_runs(self, params: dict, credentials: dict) -> dict:
        path = self._bqdts_config_path(params, credentials) + "/runs"
        query = {"states": list(params["states"])} if params.get("states") else {}
        return self._list_resources(
            "bigquerydatatransfer",
            path,
            "transferRuns",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _bq_transfer_run,
            query=query,
        )

    def _bqdts_config_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/transferConfigs/{_seg(params.get('transfer_config'), 'transfer_config')}"

    # --- Compute Engine: images, subnets, templates, load balancing ----

    def _compute_items(
        self, path: str, key: str, params: dict, credentials: dict, shape
    ) -> dict:
        data = self._compute_list(path, params, credentials, shape)
        return {key: data["items"], "next_page_token": data["next_page_token"]}

    def _compute_write(
        self,
        method: str,
        path: str,
        params: dict,
        credentials: dict,
        body=None,
        query: dict | None = None,
    ) -> dict:
        request_id = params.get("request_id") or str(uuid.uuid4())
        kwargs = {"params": {"requestId": request_id, **(query or {})}}
        if body is not None:
            kwargs["json"] = body
        return _compute_op(
            self._request(method, "compute", path, credentials, **kwargs)
        )

    def _compute_get_image(self, params: dict, credentials: dict) -> dict:
        project = _seg(
            params.get("image_project") or self._require_project(credentials, params),
            "image_project",
        )
        image = _seg(params.get("image"), "image")
        data = self._request(
            "GET", "compute", f"/projects/{project}/global/images/{image}", credentials
        )
        return {"image": _compute_image(data)}

    def _compute_create_image(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("name"):
            raise ExecutionError(BAD_REQUEST, "name is required")
        body = {"name": params["name"]}
        if params.get("source_disk"):
            zone = _seg(params.get("zone"), "zone")
            disk = _seg(params["source_disk"], "source_disk")
            body["sourceDisk"] = f"projects/{project}/zones/{zone}/disks/{disk}"
        elif params.get("source_snapshot"):
            snap = _seg(params["source_snapshot"], "source_snapshot")
            body["sourceSnapshot"] = f"projects/{project}/global/snapshots/{snap}"
        elif params.get("source_image"):
            body["sourceImage"] = params["source_image"]
        else:
            raise ExecutionError(
                BAD_REQUEST, "source_disk, source_snapshot or source_image is required"
            )
        for src in ("family", "description", "labels"):
            if params.get(src):
                body[src] = params[src]
        query = {"forceCreate": True} if params.get("force") else None
        return self._compute_write(
            "POST",
            f"/projects/{project}/global/images",
            params,
            credentials,
            body,
            query,
        )

    def _compute_delete_image(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        image = _seg(params.get("image"), "image")
        path = f"/projects/{project}/global/images/{image}"
        return self._compute_write("DELETE", path, params, credentials)

    def _compute_deprecate_image(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        image = _seg(params.get("image"), "image")
        if not params.get("state"):
            raise ExecutionError(BAD_REQUEST, "state is required")
        body = {"state": params["state"]}
        if params.get("replacement"):
            body["replacement"] = params["replacement"]
        path = f"/projects/{project}/global/images/{image}/deprecate"
        return self._compute_write("POST", path, params, credentials, body)

    def _compute_create_subnetwork(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        if not params.get("name") or not params.get("ip_cidr_range"):
            raise ExecutionError(BAD_REQUEST, "name and ip_cidr_range are required")
        network = _seg(params.get("network") or "default", "network")
        body = {
            "name": params["name"],
            "network": f"projects/{project}/global/networks/{network}",
            "ipCidrRange": params["ip_cidr_range"],
            "privateIpGoogleAccess": bool(
                params.get("private_ip_google_access", False)
            ),
        }
        if params.get("flow_logs") is not None:
            body["logConfig"] = {"enable": bool(params["flow_logs"])}
        if params.get("description"):
            body["description"] = params["description"]
        path = f"/projects/{project}/regions/{region}/subnetworks"
        return self._compute_write("POST", path, params, credentials, body)

    def _compute_update_subnetwork(self, params: dict, credentials: dict) -> dict:
        path = self._compute_subnet_path(params, credentials)
        body = {}
        if params.get("private_ip_google_access") is not None:
            body["privateIpGoogleAccess"] = bool(params["private_ip_google_access"])
        if params.get("flow_logs") is not None:
            body["logConfig"] = {"enable": bool(params["flow_logs"])}
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        current = self._request("GET", "compute", path, credentials)
        body["fingerprint"] = current.get("fingerprint")
        return self._compute_write("PATCH", path, params, credentials, body)

    def _compute_expand_subnetwork(self, params: dict, credentials: dict) -> dict:
        path = self._compute_subnet_path(params, credentials)
        if not params.get("ip_cidr_range"):
            raise ExecutionError(BAD_REQUEST, "ip_cidr_range is required")
        body = {"ipCidrRange": params["ip_cidr_range"]}
        return self._compute_write(
            "POST", f"{path}/expandIpCidrRange", params, credentials, body
        )

    def _compute_delete_subnetwork(self, params: dict, credentials: dict) -> dict:
        path = self._compute_subnet_path(params, credentials)
        return self._compute_write("DELETE", path, params, credentials)

    def _compute_subnet_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        subnet = _seg(params.get("subnetwork"), "subnetwork")
        return f"/projects/{project}/regions/{region}/subnetworks/{subnet}"

    def _compute_update_firewall(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("firewall"), "firewall")
        body = {}
        for src, dst in (
            ("source_ranges", "sourceRanges"),
            ("destination_ranges", "destinationRanges"),
            ("target_tags", "targetTags"),
            ("description", "description"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        for src in ("allowed", "denied"):
            if params.get(src) is not None:
                body[src] = [_fw_rule(r) for r in params[src]]
        if params.get("priority") is not None:
            body["priority"] = int(params["priority"])
        if params.get("disabled") is not None:
            body["disabled"] = bool(params["disabled"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        path = f"/projects/{project}/global/firewalls/{name}"
        return self._compute_write("PATCH", path, params, credentials, body)

    def _compute_create_template(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("name") or not params.get("source_image"):
            raise ExecutionError(BAD_REQUEST, "name and source_image are required")
        init = {"sourceImage": params["source_image"]}
        if params.get("disk_size_gb"):
            init["diskSizeGb"] = str(int(params["disk_size_gb"]))
        nic = {
            "network": _vpc_ref(
                params.get("network") or "default",
                "network",
                _NETWORK_NAME,
                f"projects/{project}/global/networks",
            )
        }
        if params.get("external_ip", True):
            nic["accessConfigs"] = [{"type": "ONE_TO_ONE_NAT", "name": "External NAT"}]
        props = {
            "machineType": _seg(params.get("machine_type"), "machine_type"),
            "disks": [{"boot": True, "autoDelete": True, "initializeParams": init}],
            "networkInterfaces": [nic],
        }
        if params.get("labels"):
            props["labels"] = params["labels"]
        if params.get("tags"):
            props["tags"] = {"items": list(params["tags"])}
        if params.get("metadata"):
            props["metadata"] = {"items": _metadata_items(params["metadata"])}
        if params.get("service_account_email"):
            props["serviceAccounts"] = [
                {
                    "email": params["service_account_email"],
                    "scopes": ["https://www.googleapis.com/auth/cloud-platform"],
                }
            ]
        body = {"name": params["name"], "properties": props}
        if params.get("description"):
            body["description"] = params["description"]
        path = f"/projects/{project}/global/instanceTemplates"
        return self._compute_write("POST", path, params, credentials, body)

    def _compute_set_mig_template(self, params: dict, credentials: dict) -> dict:
        path = self._compute_mig_path(params, credentials)
        template = self._compute_template_path(params, credentials).lstrip("/")
        return self._compute_write(
            "POST",
            f"{path}/setInstanceTemplate",
            params,
            credentials,
            {"instanceTemplate": template},
        )

    def _compute_list_groups(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        return self._compute_items(
            f"/projects/{project}/zones/{zone}/instanceGroups",
            "instance_groups",
            params,
            credentials,
            lambda g: {
                **_fields(g, "name", "description", "network", "subnetwork", "size"),
                "named_ports": g.get("namedPorts", []),
                "creation_timestamp": g.get("creationTimestamp"),
            },
        )

    def _compute_list_group_instances(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        group = _seg(params.get("group"), "group")
        state = "RUNNING" if params.get("running_only") else "ALL"
        data = self._request(
            "POST",
            "compute",
            f"/projects/{project}/zones/{zone}/instanceGroups/{group}/listInstances",
            credentials,
            params=_page(params, 500, "maxResults"),
            json={"instanceState": state},
        )
        return {
            "instances": [
                {
                    "instance": i.get("instance"),
                    "status": i.get("status"),
                    "named_ports": i.get("namedPorts", []),
                }
                for i in data.get("items", [])
            ],
            "next_page_token": data.get("nextPageToken"),
        }

    def _compute_list_disk_types(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        zone = _seg(params.get("zone"), "zone")
        return self._compute_items(
            f"/projects/{project}/zones/{zone}/diskTypes",
            "disk_types",
            params,
            credentials,
            lambda d: _fields(
                d, "name", "description", "validDiskSize", "defaultDiskSizeGb"
            ),
        )

    def _compute_list_target_http_proxies(
        self, params: dict, credentials: dict
    ) -> dict:
        project = self._project(credentials, params)
        return self._compute_items(
            f"/projects/{project}/global/targetHttpProxies",
            "target_http_proxies",
            params,
            credentials,
            lambda p: _fields(
                p, "name", "description", "urlMap", "selfLink", "creationTimestamp"
            ),
        )

    def _compute_list_target_https_proxies(
        self, params: dict, credentials: dict
    ) -> dict:
        project = self._project(credentials, params)
        return self._compute_items(
            f"/projects/{project}/global/targetHttpsProxies",
            "target_https_proxies",
            params,
            credentials,
            lambda p: {
                **_fields(
                    p,
                    "name",
                    "description",
                    "urlMap",
                    "certificateMap",
                    "selfLink",
                    "creationTimestamp",
                ),
                "ssl_certificates": p.get("sslCertificates", []),
            },
        )

    def _compute_list_url_maps(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return self._compute_items(
            f"/projects/{project}/global/urlMaps",
            "url_maps",
            params,
            credentials,
            lambda p: _url_map(p),
        )

    def _compute_list_security_policies(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return self._compute_items(
            f"/projects/{project}/global/securityPolicies",
            "security_policies",
            params,
            credentials,
            lambda p: {
                **_fields(
                    p, "name", "description", "type", "selfLink", "creationTimestamp"
                ),
                "rule_count": len(p.get("rules", [])),
            },
        )

    def _compute_list_interconnects(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return self._compute_items(
            f"/projects/{project}/global/interconnects",
            "interconnects",
            params,
            credentials,
            lambda p: _fields(
                p,
                "name",
                "description",
                "interconnectType",
                "linkType",
                "location",
                "operationalStatus",
                "state",
                "provisionedLinkCount",
                "creationTimestamp",
            ),
        )

    def _compute_list_target_pools(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        return self._compute_items(
            f"/projects/{project}/regions/{region}/targetPools",
            "target_pools",
            params,
            credentials,
            lambda p: {
                **_fields(
                    p,
                    "name",
                    "description",
                    "region",
                    "sessionAffinity",
                    "creationTimestamp",
                ),
                "instances": p.get("instances", []),
                "health_checks": p.get("healthChecks", []),
            },
        )

    def _compute_list_vpn_gateways(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        return self._compute_items(
            f"/projects/{project}/regions/{region}/vpnGateways",
            "vpn_gateways",
            params,
            credentials,
            lambda p: {
                **_fields(
                    p,
                    "name",
                    "description",
                    "network",
                    "stackType",
                    "creationTimestamp",
                ),
                "interfaces": [v.get("ipAddress") for v in p.get("vpnInterfaces", [])],
            },
        )

    def _compute_list_vpn_tunnels(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        return self._compute_items(
            f"/projects/{project}/regions/{region}/vpnTunnels",
            "vpn_tunnels",
            params,
            credentials,
            lambda p: _fields(
                p,
                "name",
                "description",
                "status",
                "detailedStatus",
                "peerIp",
                "vpnGateway",
                "router",
                "ikeVersion",
                "creationTimestamp",
            ),
        )

    def _compute_list_resource_policies(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        region = _seg(params.get("region"), "region")
        return self._compute_items(
            f"/projects/{project}/regions/{region}/resourcePolicies",
            "resource_policies",
            params,
            credentials,
            lambda p: {
                **_fields(
                    p, "name", "description", "status", "region", "creationTimestamp"
                ),
                "snapshot_schedule": (p.get("snapshotSchedulePolicy") or {}).get(
                    "schedule"
                ),
            },
        )

    def _compute_get_url_map(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("url_map"), "url_map")
        data = self._request(
            "GET", "compute", f"/projects/{project}/global/urlMaps/{name}", credentials
        )
        return {
            "url_map": {
                **_url_map(data),
                "path_matchers": data.get("pathMatchers", []),
                "fingerprint": data.get("fingerprint"),
            }
        }

    def _compute_get_security_policy(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("security_policy"), "security_policy")
        data = self._request(
            "GET",
            "compute",
            f"/projects/{project}/global/securityPolicies/{name}",
            credentials,
        )
        return {
            "security_policy": {
                **_fields(data, "name", "description", "type", "fingerprint"),
                "rules": [
                    {
                        "priority": r.get("priority"),
                        "action": r.get("action"),
                        "description": r.get("description"),
                        "preview": r.get("preview", False),
                        "match": r.get("match"),
                    }
                    for r in data.get("rules", [])
                ],
            }
        }

    # --- GKE: labels, maintenance, node pool upgrades, cancel ----------

    def _gke_set_labels(self, params: dict, credentials: dict) -> dict:
        path = self._gke_cluster_path(params, credentials)
        if not isinstance(params.get("labels"), dict):
            raise ExecutionError(BAD_REQUEST, "labels is required")
        current = self._request("GET", "container", path, credentials)
        body = {
            "resourceLabels": params["labels"],
            "labelFingerprint": current.get("labelFingerprint"),
        }
        data = self._request(
            "POST", "container", f"{path}:setResourceLabels", credentials, json=body
        )
        return {"operation": _gke_operation(data)}

    def _gke_set_maintenance(self, params: dict, credentials: dict) -> dict:
        path = self._gke_cluster_path(params, credentials)
        if params.get("daily_start_time"):
            window = {
                "dailyMaintenanceWindow": {"startTime": params["daily_start_time"]}
            }
        elif (
            params.get("start_time")
            and params.get("end_time")
            and params.get("recurrence")
        ):
            window = {
                "recurringWindow": {
                    "window": {
                        "startTime": params["start_time"],
                        "endTime": params["end_time"],
                    },
                    "recurrence": params["recurrence"],
                }
            }
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "daily_start_time, or start_time with end_time and recurrence, is required",
            )
        current = self._request("GET", "container", path, credentials)
        policy = {"window": window}
        version = (current.get("maintenancePolicy") or {}).get("resourceVersion")
        if version:
            policy["resourceVersion"] = version
        data = self._request(
            "POST",
            "container",
            f"{path}:setMaintenancePolicy",
            credentials,
            json={"maintenancePolicy": policy},
        )
        return {"operation": _gke_operation(data)}

    def _gke_update_node_pool(self, params: dict, credentials: dict) -> dict:
        path = self._gke_pool_path(params, credentials)
        body = {"nodeVersion": params.get("node_version") or "-"}
        for src, dst in (("image_type", "imageType"), ("machine_type", "machineType")):
            if params.get(src):
                body[dst] = params[src]
        if params.get("disk_size_gb"):
            body["diskSizeGb"] = str(int(params["disk_size_gb"]))
        if params.get("labels") is not None:
            body["labels"] = {"labels": params["labels"]}
        if params.get("tags") is not None:
            body["tags"] = {"tags": list(params["tags"])}
        if len(body) == 1 and not params.get("node_version"):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", "container", path, credentials, json=body)
        return {"operation": _gke_operation(data)}

    def _gke_cancel_operation(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        op = _seg(params.get("operation"), "operation")
        self._request(
            "POST", "container", f"{base}/operations/{op}:cancel", credentials, json={}
        )
        return {"status": "cancelled", "operation": params["operation"]}

    # --- Cloud SQL: clone, failover, replicas, restore, users, certs ---

    def _sql_clone_instance(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        if not params.get("destination_instance"):
            raise ExecutionError(BAD_REQUEST, "destination_instance is required")
        context = {"destinationInstanceName": params["destination_instance"]}
        if params.get("point_in_time"):
            context["pointInTime"] = params["point_in_time"]
        data = self._request(
            "POST",
            "sqladmin",
            f"{path}/clone",
            credentials,
            json={"cloneContext": context},
        )
        return {"operation": _sql_operation(data)}

    def _sql_failover_instance(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        current = self._request("GET", "sqladmin", path, credentials)
        version = (current.get("settings") or {}).get("settingsVersion")
        body = {"failoverContext": {"settingsVersion": version}}
        data = self._request(
            "POST", "sqladmin", f"{path}/failover", credentials, json=body
        )
        return {"operation": _sql_operation(data)}

    def _sql_promote_replica(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        data = self._request("POST", "sqladmin", f"{path}/promoteReplica", credentials)
        return {"operation": _sql_operation(data)}

    def _sql_restore_backup(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        if not params.get("backup_id"):
            raise ExecutionError(BAD_REQUEST, "backup_id is required")
        context = {
            "backupRunId": str(params["backup_id"]),
            "instanceId": params.get("source_instance") or params["instance"],
            "project": urllib.parse.unquote(self._project(credentials, params)),
        }
        data = self._request(
            "POST",
            "sqladmin",
            f"{path}/restoreBackup",
            credentials,
            json={"restoreBackupContext": context},
        )
        return {"operation": _sql_operation(data)}

    def _sql_update_user(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        if not params.get("user") or not params.get("password"):
            raise ExecutionError(BAD_REQUEST, "user and password are required")
        query = {"name": params["user"]}
        if params.get("host"):
            query["host"] = params["host"]
        body = {"name": params["user"], "password": params["password"]}
        data = self._request(
            "PUT", "sqladmin", f"{path}/users", credentials, params=query, json=body
        )
        return {"operation": _sql_operation(data)}

    def _sql_list_ssl_certs(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        data = self._request("GET", "sqladmin", f"{path}/sslCerts", credentials)
        return {
            "ssl_certs": [
                _fields(
                    c,
                    "commonName",
                    "sha1Fingerprint",
                    "certSerialNumber",
                    "createTime",
                    "expirationTime",
                )
                for c in data.get("items", [])
            ]
        }

    def _sql_delete_ssl_cert(self, params: dict, credentials: dict) -> dict:
        path = self._sql_instance_path(params, credentials)
        fingerprint = _seg(params.get("sha1_fingerprint"), "sha1_fingerprint")
        data = self._request(
            "DELETE", "sqladmin", f"{path}/sslCerts/{fingerprint}", credentials
        )
        return {"operation": _sql_operation(data)}

    # --- Cloud Logging: log views, linked datasets, settings -----------

    def _logging_create_view(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials)
        if not params.get("view"):
            raise ExecutionError(BAD_REQUEST, "view is required")
        body = {}
        for src in ("filter", "description"):
            if params.get(src):
                body[src] = params[src]
        data = self._request(
            "POST",
            "logging",
            f"{path}/views",
            credentials,
            params={"viewId": params["view"]},
            json=body,
        )
        return {"view": _log_view(data)}

    def _logging_update_view(self, params: dict, credentials: dict) -> dict:
        path = self._logging_view_path(params, credentials)
        body = {
            k: params[k] for k in ("filter", "description") if params.get(k) is not None
        }
        if not body:
            raise ExecutionError(BAD_REQUEST, "filter or description is required")
        data = self._request(
            "PATCH",
            "logging",
            path,
            credentials,
            params={"updateMask": ",".join(body)},
            json=body,
        )
        return {"view": _log_view(data)}

    def _logging_get_view(self, params: dict, credentials: dict) -> dict:
        path = self._logging_view_path(params, credentials)
        return {"view": _log_view(self._request("GET", "logging", path, credentials))}

    def _logging_delete_view(self, params: dict, credentials: dict) -> dict:
        path = self._logging_view_path(params, credentials)
        self._request("DELETE", "logging", path, credentials)
        return {"status": "deleted", "view": path.lstrip("/")}

    def _logging_list_links(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials) + "/links"
        return self._list_resources(
            "logging",
            path,
            "links",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _log_link,
        )

    def _logging_create_link(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials)
        if not params.get("link"):
            raise ExecutionError(BAD_REQUEST, "link is required")
        body = (
            {"description": params["description"]} if params.get("description") else {}
        )
        data = self._request(
            "POST",
            "logging",
            f"{path}/links",
            credentials,
            params={"linkId": params["link"]},
            json=body,
        )
        return _lro(data)

    def _logging_get_link(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials)
        link = _seg(params.get("link"), "link")
        data = self._request("GET", "logging", f"{path}/links/{link}", credentials)
        return {"link": _log_link(data)}

    def _logging_delete_link(self, params: dict, credentials: dict) -> dict:
        path = self._logging_bucket_path(params, credentials)
        link = _seg(params.get("link"), "link")
        return _lro(
            self._request("DELETE", "logging", f"{path}/links/{link}", credentials)
        )

    def _logging_get_settings(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET", "logging", f"/projects/{project}/settings", credentials
        )
        return {"settings": _log_settings(data)}

    def _logging_update_settings(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        body, mask = {}, []
        for src, dst in (
            ("storage_location", "storageLocation"),
            ("disable_default_sink", "disableDefaultSink"),
            ("kms_key_name", "kmsKeyName"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
                mask.append(dst)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "logging",
            f"/projects/{project}/settings",
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"settings": _log_settings(data)}

    def _logging_get_cmek(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        data = self._request(
            "GET", "logging", f"/projects/{project}/cmekSettings", credentials
        )
        return {
            "cmek_settings": _fields(
                data, "name", "kmsKeyName", "kmsKeyVersionName", "serviceAccountId"
            )
        }

    def _logging_view_path(self, params: dict, credentials: dict) -> str:
        path = self._logging_bucket_path(params, credentials)
        return f"{path}/views/{_seg(params.get('view'), 'view')}"

    # --- Service Usage batches; Cloud Billing accounts and catalog -----

    def _su_batch_enable(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        services = [_seg(x, "services") for x in params.get("services") or []]
        if not services or len(services) > 20:
            raise ExecutionError(BAD_REQUEST, "services needs between 1 and 20 names")
        data = self._request(
            "POST",
            "serviceusage",
            f"/projects/{project}/services:batchEnable",
            credentials,
            json={"serviceIds": [urllib.parse.unquote(x) for x in services]},
        )
        return _lro(data)

    def _su_batch_get(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        services = [_seg(x, "services") for x in params.get("services") or []]
        if not services or len(services) > 30:
            raise ExecutionError(BAD_REQUEST, "services needs between 1 and 30 names")
        data = self._request(
            "GET",
            "serviceusage",
            f"/projects/{project}/services:batchGet",
            credentials,
            params={"names": [f"projects/{project}/services/{x}" for x in services]},
        )
        return {"services": [_su_service(x) for x in data.get("services", [])]}

    def _su_get_operation(self, params: dict, credentials: dict) -> dict:
        op = _seg(params.get("operation"), "operation")
        data = self._request("GET", "serviceusage", f"/operations/{op}", credentials)
        return {**_lro(data), "metadata": data.get("metadata")}

    def _billing_get_account(self, params: dict, credentials: dict) -> dict:
        account = _seg(params.get("billing_account"), "billing_account")
        data = self._request(
            "GET", "cloudbilling", f"/billingAccounts/{account}", credentials
        )
        return {
            "billing_account": {
                **_fields(
                    data,
                    "name",
                    "displayName",
                    "open",
                    "masterBillingAccount",
                    "currencyCode",
                    "parent",
                ),
                "account_id": account,
            }
        }

    def _billing_list_services(self, params: dict, credentials: dict) -> dict:
        return self._list_resources(
            "cloudbilling",
            "/services",
            "services",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            lambda x: _fields(
                x, "name", "serviceId", "displayName", "businessEntityName"
            ),
            limit=5000,
        )

    def _billing_list_skus(self, params: dict, credentials: dict) -> dict:
        service = _seg(params.get("service"), "service")
        query = (
            {"currencyCode": params["currency_code"]}
            if params.get("currency_code")
            else {}
        )
        return self._list_resources(
            "cloudbilling",
            f"/services/{service}/skus",
            "skus",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            lambda x: {
                **_fields(x, "skuId", "description", "serviceRegions"),
                "category": x.get("category"),
                "pricing": x.get("pricingInfo", []),
            },
            limit=5000,
            query=query,
        )

    # --- IAM: workload identity federation and deny policies -----------

    def _iam_list_pools(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        query = {"showDeleted": True} if params.get("show_deleted") else {}
        return self._list_resources(
            "iam",
            f"/projects/{project}/locations/global/workloadIdentityPools",
            "workloadIdentityPools",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _wif_pool,
            query=query,
        )

    def _iam_get_pool(self, params: dict, credentials: dict) -> dict:
        return {
            "pool": _wif_pool(
                self._request(
                    "GET", "iam", self._wif_pool_path(params, credentials), credentials
                )
            )
        }

    def _iam_create_pool(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        pool = params.get("pool")
        if not pool or not re.fullmatch(r"[a-z0-9-]{4,32}", str(pool)):
            raise ExecutionError(
                BAD_REQUEST, "pool must be 4-32 lowercase letters, digits or -"
            )
        body, _ = _wif_body(params)
        data = self._request(
            "POST",
            "iam",
            f"/projects/{project}/locations/global/workloadIdentityPools",
            credentials,
            params={"workloadIdentityPoolId": pool},
            json=body,
        )
        return _lro(data)

    def _iam_update_pool(self, params: dict, credentials: dict) -> dict:
        path = self._wif_pool_path(params, credentials)
        body, mask = _wif_body(params)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "iam",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return _lro(data)

    def _iam_delete_pool(self, params: dict, credentials: dict) -> dict:
        return _lro(
            self._request(
                "DELETE", "iam", self._wif_pool_path(params, credentials), credentials
            )
        )

    def _iam_undelete_pool(self, params: dict, credentials: dict) -> dict:
        path = self._wif_pool_path(params, credentials)
        return _lro(
            self._request("POST", "iam", f"{path}:undelete", credentials, json={})
        )

    def _iam_list_providers(self, params: dict, credentials: dict) -> dict:
        path = self._wif_pool_path(params, credentials) + "/providers"
        query = {"showDeleted": True} if params.get("show_deleted") else {}
        return self._list_resources(
            "iam",
            path,
            "workloadIdentityPoolProviders",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _wif_provider,
            query=query,
        )

    def _iam_get_provider(self, params: dict, credentials: dict) -> dict:
        path = self._wif_provider_path(params, credentials)
        return {
            "provider": _wif_provider(self._request("GET", "iam", path, credentials))
        }

    def _iam_create_provider(self, params: dict, credentials: dict) -> dict:
        path = self._wif_pool_path(params, credentials)
        provider = params.get("provider")
        if not provider or not re.fullmatch(r"[a-z0-9-]{4,32}", str(provider)):
            raise ExecutionError(
                BAD_REQUEST, "provider must be 4-32 lowercase letters, digits or -"
            )
        if bool(params.get("issuer_uri")) == bool(params.get("aws_account_id")):
            raise ExecutionError(BAD_REQUEST, "give issuer_uri or aws_account_id")
        body, _ = _wif_body(params)
        body["attributeMapping"] = params.get("attribute_mapping") or {}
        if params.get("attribute_condition"):
            body["attributeCondition"] = params["attribute_condition"]
        if params.get("issuer_uri"):
            body["oidc"] = {"issuerUri": params["issuer_uri"]}
            if params.get("allowed_audiences"):
                body["oidc"]["allowedAudiences"] = list(params["allowed_audiences"])
        else:
            body["aws"] = {"accountId": str(params["aws_account_id"])}
        data = self._request(
            "POST",
            "iam",
            f"{path}/providers",
            credentials,
            params={"workloadIdentityPoolProviderId": provider},
            json=body,
        )
        return _lro(data)

    def _iam_delete_provider(self, params: dict, credentials: dict) -> dict:
        path = self._wif_provider_path(params, credentials)
        return _lro(self._request("DELETE", "iam", path, credentials))

    def _wif_pool_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        pool = _seg(params.get("pool"), "pool")
        return f"/projects/{project}/locations/global/workloadIdentityPools/{pool}"

    def _wif_provider_path(self, params: dict, credentials: dict) -> str:
        path = self._wif_pool_path(params, credentials)
        return f"{path}/providers/{_seg(params.get('provider'), 'provider')}"

    def _iam_list_deny(self, params: dict, credentials: dict) -> dict:
        base = self._deny_base(params, credentials)
        return self._list_resources(
            "iam_v2",
            base,
            "policies",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _deny_policy,
        )

    def _iam_get_deny(self, params: dict, credentials: dict) -> dict:
        base = self._deny_base(params, credentials)
        path = f"{base}/{_seg(params.get('policy'), 'policy')}"
        return {
            "policy": _deny_policy(self._request("GET", "iam_v2", path, credentials))
        }

    def _iam_create_deny(self, params: dict, credentials: dict) -> dict:
        base = self._deny_base(params, credentials)
        policy = params.get("policy")
        rules = params.get("rules") or []
        if not policy or not rules:
            raise ExecutionError(BAD_REQUEST, "policy and rules are required")
        body = {"rules": [_deny_rule(r) for r in rules]}
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
        data = self._request(
            "POST", "iam_v2", base, credentials, params={"policyId": policy}, json=body
        )
        return _lro(data)

    def _iam_delete_deny(self, params: dict, credentials: dict) -> dict:
        base = self._deny_base(params, credentials)
        path = f"{base}/{_seg(params.get('policy'), 'policy')}"
        query = {"etag": params["etag"]} if params.get("etag") else {}
        return _lro(self._request("DELETE", "iam_v2", path, credentials, params=query))

    def _deny_base(self, params: dict, credentials: dict) -> str:
        resource = self._tags_resource(params, credentials).lstrip("/")
        return f"/policies/{urllib.parse.quote(resource, safe='')}/denypolicies"

    # --- Cloud Monitoring: services, SLOs, snoozes, dashboards, metrics ---

    def _mon_list_services(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return self._list_resources(
            "monitoring",
            f"/projects/{project}/services",
            "services",
            params,
            credentials,
            _mon_service,
        )

    def _mon_get_service(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "services", "service")
        return {
            "service": _mon_service(
                self._request("GET", "monitoring", path, credentials)
            )
        }

    def _mon_create_service(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("service") or not params.get("display_name"):
            raise ExecutionError(BAD_REQUEST, "service and display_name are required")
        data = self._request(
            "POST",
            "monitoring",
            f"/projects/{project}/services",
            credentials,
            params={"serviceId": params["service"]},
            json={"displayName": params["display_name"], "custom": {}},
        )
        return {"service": _mon_service(data)}

    def _mon_delete_service(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "services", "service")
        self._request("DELETE", "monitoring", path, credentials)
        return {"status": "deleted", "service": path.lstrip("/")}

    def _mon_list_slos(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "services", "service")
        return self._list_resources(
            "monitoring",
            f"{path}/serviceLevelObjectives",
            "serviceLevelObjectives",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _mon_slo,
        )

    def _mon_get_slo(self, params: dict, credentials: dict) -> dict:
        path = self._mon_slo_path(params, credentials)
        return {"slo": _mon_slo(self._request("GET", "monitoring", path, credentials))}

    def _mon_create_slo(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "services", "service")
        if (
            not params.get("goal")
            or not params.get("good_filter")
            or not params.get("total_filter")
        ):
            raise ExecutionError(
                BAD_REQUEST, "goal, good_filter and total_filter are required"
            )
        body = {
            "goal": float(params["goal"]),
            "serviceLevelIndicator": {
                "requestBased": {
                    "goodTotalRatio": {
                        "goodServiceFilter": params["good_filter"],
                        "totalServiceFilter": params["total_filter"],
                    }
                }
            },
        }
        if params.get("calendar_period"):
            body["calendarPeriod"] = params["calendar_period"]
        else:
            body["rollingPeriod"] = (
                f"{int(params.get('rolling_period_days') or 28) * 86400}s"
            )
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
        query = {"serviceLevelObjectiveId": params["slo"]} if params.get("slo") else {}
        data = self._request(
            "POST",
            "monitoring",
            f"{path}/serviceLevelObjectives",
            credentials,
            params=query,
            json=body,
        )
        return {"slo": _mon_slo(data)}

    def _mon_delete_slo(self, params: dict, credentials: dict) -> dict:
        path = self._mon_slo_path(params, credentials)
        self._request("DELETE", "monitoring", path, credentials)
        return {"status": "deleted", "slo": path.lstrip("/")}

    def _mon_slo_path(self, params: dict, credentials: dict) -> str:
        path = self._mon_path(params, credentials, "services", "service")
        return f"{path}/serviceLevelObjectives/{_seg(params.get('slo'), 'slo')}"

    def _mon_list_snoozes(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return self._list_resources(
            "monitoring",
            f"/projects/{project}/snoozes",
            "snoozes",
            params,
            credentials,
            _mon_snooze,
        )

    def _mon_create_snooze(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        policies = params.get("alert_policies") or []
        if not params.get("display_name") or not policies or not params.get("end_time"):
            raise ExecutionError(
                BAD_REQUEST, "display_name, alert_policies and end_time are required"
            )
        body = {
            "displayName": params["display_name"],
            "criteria": {
                "policies": [
                    f"projects/{project}/alertPolicies/{_seg(p, 'alert_policies')}"
                    for p in policies
                ]
            },
            "interval": {
                "startTime": params.get("start_time") or _utc_now(),
                "endTime": params["end_time"],
            },
        }
        data = self._request(
            "POST", "monitoring", f"/projects/{project}/snoozes", credentials, json=body
        )
        return {"snooze": _mon_snooze(data)}

    def _mon_update_snooze(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "snoozes", "snooze")
        body, mask = {}, []
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
            mask.append("display_name")
        if params.get("end_time"):
            current = self._request("GET", "monitoring", path, credentials)
            interval = dict(current.get("interval") or {})
            interval["endTime"] = params["end_time"]
            body["interval"] = interval
            mask.append("interval")
        if not mask:
            raise ExecutionError(BAD_REQUEST, "display_name or end_time is required")
        data = self._request(
            "PATCH",
            "monitoring",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"snooze": _mon_snooze(data)}

    def _mon_list_dashboards(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return self._list_resources(
            "monitoring_v1",
            f"/projects/{project}/dashboards",
            "dashboards",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            lambda d: _fields(d, "name", "displayName", "etag"),
        )

    def _mon_get_dashboard(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "dashboards", "dashboard")
        data = self._request("GET", "monitoring_v1", path, credentials)
        return {"dashboard": data}

    def _mon_create_dashboard(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        kind = params.get("layout_type")
        if kind not in _DASHBOARD_LAYOUTS:
            raise ExecutionError(BAD_REQUEST, "layout_type is invalid")
        if not params.get("display_name") or not isinstance(params.get("layout"), dict):
            raise ExecutionError(BAD_REQUEST, "display_name and layout are required")
        body = {"displayName": params["display_name"], kind: params["layout"]}
        if params.get("labels"):
            body["labels"] = params["labels"]
        data = self._request(
            "POST",
            "monitoring_v1",
            f"/projects/{project}/dashboards",
            credentials,
            json=body,
        )
        return {"dashboard": _fields(data, "name", "displayName", "etag")}

    def _mon_delete_dashboard(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "dashboards", "dashboard")
        self._request("DELETE", "monitoring_v1", path, credentials)
        return {"status": "deleted", "dashboard": path.lstrip("/")}

    def _mon_update_dashboard(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "dashboards", "dashboard")
        kind = params.get("layout_type")
        if kind is not None and kind not in _DASHBOARD_LAYOUTS:
            raise ExecutionError(BAD_REQUEST, "layout_type is invalid")
        if (kind is None) != (params.get("layout") is None):
            raise ExecutionError(BAD_REQUEST, "layout_type and layout go together")
        if (
            kind is None
            and not params.get("display_name")
            and params.get("labels") is None
        ):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        current = self._request("GET", "monitoring_v1", path, credentials)
        if params.get("display_name"):
            current["displayName"] = params["display_name"]
        if kind is not None:
            for layout in _DASHBOARD_LAYOUTS:
                current.pop(layout, None)
            current[kind] = params["layout"]
        if params.get("labels") is not None:
            current["labels"] = params["labels"]
        if params.get("etag"):
            current["etag"] = params["etag"]
        data = self._request("PATCH", "monitoring_v1", path, credentials, json=current)
        return {"dashboard": _fields(data, "name", "displayName", "etag")}

    def _mon_get_metric(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        mtype = str(params.get("type") or "")
        if not mtype or "/../" in f"/{mtype}/" or "/./" in f"/{mtype}/":
            raise ExecutionError(BAD_REQUEST, "type is required")
        encoded = urllib.parse.quote(mtype, safe="/")
        data = self._request(
            "GET",
            "monitoring",
            f"/projects/{project}/metricDescriptors/{encoded}",
            credentials,
        )
        return {"metric_descriptor": _metric_descriptor(data)}

    def _mon_update_channel(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "notificationChannels", "channel")
        body, mask = {}, []
        for src, dst in (
            ("display_name", "displayName"),
            ("description", "description"),
            ("enabled", "enabled"),
            ("labels", "labels"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
                mask.append(dst)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "monitoring",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"notification_channel": _notification_channel(data)}

    def _mon_update_uptime(self, params: dict, credentials: dict) -> dict:
        path = self._mon_path(params, credentials, "uptimeCheckConfigs", "check")
        body, mask = {}, []
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
            mask.append("displayName")
        if params.get("timeout_seconds"):
            body["timeout"] = f"{int(params['timeout_seconds'])}s"
            mask.append("timeout")
        if params.get("content_match") is not None:
            text = params["content_match"]
            body["contentMatchers"] = [{"content": text}] if text else []
            mask.append("contentMatchers")
        if params.get("regions") is not None:
            body["selectedRegions"] = list(params["regions"])
            mask.append("selectedRegions")
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "monitoring",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"uptime_check": _uptime_check(data)}

    def _mon_create_metric(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        mtype = str(params.get("type") or "")
        if not mtype.startswith(("custom.googleapis.com/", "external.googleapis.com/")):
            raise ExecutionError(
                BAD_REQUEST, "type must start with custom.googleapis.com/"
            )
        if not params.get("metric_kind") or not params.get("value_type"):
            raise ExecutionError(BAD_REQUEST, "metric_kind and value_type are required")
        body = {
            "type": mtype,
            "metricKind": params["metric_kind"],
            "valueType": params["value_type"],
        }
        for src, dst in (
            ("unit", "unit"),
            ("display_name", "displayName"),
            ("description", "description"),
        ):
            if params.get(src):
                body[dst] = params[src]
        if params.get("labels"):
            body["labels"] = [
                {"key": k, "valueType": "STRING"} for k in params["labels"]
            ]
        data = self._request(
            "POST",
            "monitoring",
            f"/projects/{project}/metricDescriptors",
            credentials,
            json=body,
        )
        return {
            "metric_descriptor": _fields(
                data, "name", "type", "metricKind", "valueType", "unit", "displayName"
            )
        }

    def _mon_delete_metric(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        mtype = str(params.get("type") or "")
        if not mtype.startswith(("custom.googleapis.com/", "external.googleapis.com/")):
            raise ExecutionError(BAD_REQUEST, "only custom metric types can be deleted")
        if "/../" in f"/{mtype}/" or "/./" in f"/{mtype}/":
            raise ExecutionError(BAD_REQUEST, "type is invalid")
        encoded = urllib.parse.quote(mtype, safe="/")
        self._request(
            "DELETE",
            "monitoring",
            f"/projects/{project}/metricDescriptors/{encoded}",
            credentials,
        )
        return {"status": "deleted", "type": mtype}

    # --- Cloud Build: private worker pools and repository connections ---

    def _cb_list_worker_pools(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        return self._list_resources(
            "cloudbuild",
            f"{base}/workerPools",
            "workerPools",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _cb_worker_pool,
        )

    def _cb_get_worker_pool(self, params: dict, credentials: dict) -> dict:
        path = self._cb_pool_path(params, credentials)
        return {
            "worker_pool": _cb_worker_pool(
                self._request("GET", "cloudbuild", path, credentials)
            )
        }

    def _cb_create_worker_pool(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        if not params.get("worker_pool"):
            raise ExecutionError(BAD_REQUEST, "worker_pool is required")
        worker = {}
        if params.get("machine_type"):
            worker["machineType"] = params["machine_type"]
        if params.get("disk_size_gb"):
            worker["diskSizeGb"] = str(int(params["disk_size_gb"]))
        network = {}
        if params.get("peered_network"):
            network["peeredNetwork"] = params["peered_network"]
        if params.get("no_external_ip"):
            network["egressOption"] = "NO_PUBLIC_EGRESS"
        body = {
            "privatePoolV1Config": {"workerConfig": worker, "networkConfig": network}
        }
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
        data = self._request(
            "POST",
            "cloudbuild",
            f"{base}/workerPools",
            credentials,
            params={"workerPoolId": params["worker_pool"]},
            json=body,
        )
        return _lro(data)

    def _cb_delete_worker_pool(self, params: dict, credentials: dict) -> dict:
        path = self._cb_pool_path(params, credentials)
        return _lro(self._request("DELETE", "cloudbuild", path, credentials))

    def _cb_update_worker_pool(self, params: dict, credentials: dict) -> dict:
        path = self._cb_pool_path(params, credentials)
        body, mask, worker, network = {}, [], {}, {}
        if params.get("display_name"):
            body["displayName"] = params["display_name"]
            mask.append("displayName")
        if params.get("machine_type"):
            worker["machineType"] = params["machine_type"]
            mask.append("privatePoolV1Config.workerConfig.machineType")
        if params.get("disk_size_gb"):
            worker["diskSizeGb"] = str(int(params["disk_size_gb"]))
            mask.append("privatePoolV1Config.workerConfig.diskSizeGb")
        if params.get("no_external_ip") is not None:
            network["egressOption"] = (
                "NO_PUBLIC_EGRESS" if params["no_external_ip"] else "PUBLIC_EGRESS"
            )
            mask.append("privatePoolV1Config.networkConfig.egressOption")
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        config = {}
        if worker:
            config["workerConfig"] = worker
        if network:
            config["networkConfig"] = network
        if config:
            body["privatePoolV1Config"] = config
        data = self._request(
            "PATCH",
            "cloudbuild",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return _lro(data)

    def _cb_pool_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/workerPools/{_seg(params.get('worker_pool'), 'worker_pool')}"

    def _cb_list_connections(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        return self._list_resources(
            "cloudbuild_v2",
            f"{base}/connections",
            "connections",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _cb_connection,
        )

    def _cb_get_connection(self, params: dict, credentials: dict) -> dict:
        path = self._cb_connection_path(params, credentials)
        return {
            "connection": _cb_connection(
                self._request("GET", "cloudbuild_v2", path, credentials)
            )
        }

    def _cb_delete_connection(self, params: dict, credentials: dict) -> dict:
        path = self._cb_connection_path(params, credentials)
        return _lro(self._request("DELETE", "cloudbuild_v2", path, credentials))

    def _cb_list_repositories(self, params: dict, credentials: dict) -> dict:
        path = self._cb_connection_path(params, credentials) + "/repositories"
        return self._list_resources(
            "cloudbuild_v2",
            path,
            "repositories",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            lambda r: _fields(r, "name", "remoteUri", "createTime", "updateTime"),
        )

    def _cb_connection_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/connections/{_seg(params.get('connection'), 'connection')}"

    # --- Cloud DNS: zone edits, server policies, response policies -----

    def _dns_update_zone(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params, credentials)
        body = {
            k: params[k] for k in ("description", "labels") if params.get(k) is not None
        }
        if not body:
            raise ExecutionError(BAD_REQUEST, "description or labels is required")
        data = self._request("PATCH", "dns", path, credentials, json=body)
        return {"operation": _dns_operation(data)}

    def _dns_list_policies(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return self._dns_list(
            f"/projects/{project}/policies",
            "policies",
            params,
            credentials,
            _dns_policy,
        )

    def _dns_get_policy(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("policy"), "policy")
        data = self._request(
            "GET", "dns", f"/projects/{project}/policies/{name}", credentials
        )
        return {"policy": _dns_policy(data)}

    def _dns_create_policy(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("policy") or not params.get("networks"):
            raise ExecutionError(BAD_REQUEST, "policy and networks are required")
        body = {
            "name": params["policy"],
            "networks": _dns_networks(project, params["networks"]),
            "enableInboundForwarding": bool(
                params.get("enable_inbound_forwarding", False)
            ),
            "enableLogging": bool(params.get("enable_logging", False)),
            "description": params.get("description") or "",
        }
        if params.get("alternative_name_servers"):
            body["alternativeNameServerConfig"] = {
                "targetNameServers": [
                    {"ipv4Address": ip} for ip in params["alternative_name_servers"]
                ]
            }
        data = self._request(
            "POST", "dns", f"/projects/{project}/policies", credentials, json=body
        )
        return {"policy": _dns_policy(data)}

    def _dns_delete_policy(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        name = _seg(params.get("policy"), "policy")
        self._request(
            "DELETE", "dns", f"/projects/{project}/policies/{name}", credentials
        )
        return {"status": "deleted", "policy": params["policy"]}

    def _dns_list_response_policies(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        return self._dns_list(
            f"/projects/{project}/responsePolicies",
            "responsePolicies",
            params,
            credentials,
            _dns_response_policy,
        )

    def _dns_create_response_policy(self, params: dict, credentials: dict) -> dict:
        project = self._project(credentials, params)
        if not params.get("response_policy") or not params.get("networks"):
            raise ExecutionError(
                BAD_REQUEST, "response_policy and networks are required"
            )
        body = {
            "responsePolicyName": params["response_policy"],
            "networks": _dns_networks(project, params["networks"]),
            "description": params.get("description") or "",
        }
        data = self._request(
            "POST",
            "dns",
            f"/projects/{project}/responsePolicies",
            credentials,
            json=body,
        )
        return {"response_policy": _dns_response_policy(data)}

    def _dns_get_response_policy(self, params: dict, credentials: dict) -> dict:
        path = self._dns_rp_path(params, credentials)
        data = self._request("GET", "dns", path, credentials)
        return {"response_policy": _dns_response_policy(data)}

    def _dns_delete_response_policy(self, params: dict, credentials: dict) -> dict:
        path = self._dns_rp_path(params, credentials)
        self._request("DELETE", "dns", path, credentials)
        return {"status": "deleted", "response_policy": params["response_policy"]}

    def _dns_list_rp_rules(self, params: dict, credentials: dict) -> dict:
        path = self._dns_rp_path(params, credentials)
        return self._dns_list(
            f"{path}/rules", "responsePolicyRules", params, credentials, _dns_rp_rule
        )

    def _dns_create_rp_rule(self, params: dict, credentials: dict) -> dict:
        path = self._dns_rp_path(params, credentials)
        dns_name = params.get("dns_name") or ""
        if not params.get("rule") or not dns_name:
            raise ExecutionError(BAD_REQUEST, "rule and dns_name are required")
        body = {
            "ruleName": params["rule"],
            "dnsName": dns_name if dns_name.endswith(".") else f"{dns_name}.",
        }
        if params.get("bypass"):
            body["behavior"] = "bypassResponsePolicy"
        else:
            if not params.get("type") or not params.get("rrdatas"):
                raise ExecutionError(BAD_REQUEST, "type and rrdatas are required")
            body["localData"] = {
                "localDatas": [
                    {
                        "name": body["dnsName"],
                        "type": params["type"],
                        "ttl": int(params.get("ttl") or 300),
                        "rrdatas": list(params["rrdatas"]),
                    }
                ]
            }
        data = self._request("POST", "dns", f"{path}/rules", credentials, json=body)
        return {"rule": _dns_rp_rule(data)}

    def _dns_delete_rp_rule(self, params: dict, credentials: dict) -> dict:
        path = self._dns_rp_path(params, credentials)
        rule = _seg(params.get("rule"), "rule")
        self._request("DELETE", "dns", f"{path}/rules/{rule}", credentials)
        return {"status": "deleted", "rule": params["rule"]}

    def _dns_rp_path(self, params: dict, credentials: dict) -> str:
        project = self._project(credentials, params)
        name = _seg(params.get("response_policy"), "response_policy")
        return f"/projects/{project}/responsePolicies/{name}"

    def _dns_list(
        self, path: str, api_key: str, params: dict, credentials: dict, shape
    ):
        query = _page(params, 1000, "maxResults")
        query.pop("filter", None)
        data = self._request("GET", "dns", path, credentials, params=query)
        return {
            _snake(api_key): [shape(x) for x in data.get(api_key, [])],
            "next_page_token": data.get("nextPageToken"),
        }

    # --- Cloud KMS: key rings, keys, versions, encrypt, access ---------

    def _kms_list_rings(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        return self._list_resources(
            "cloudkms",
            f"{base}/keyRings",
            "keyRings",
            params,
            credentials,
            lambda r: _fields(r, "name", "createTime"),
        )

    def _kms_get_ring(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "cloudkms", self._kms_ring_path(params, credentials), credentials
        )
        return {"key_ring": _fields(data, "name", "createTime")}

    def _kms_create_ring(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        if not params.get("key_ring"):
            raise ExecutionError(BAD_REQUEST, "key_ring is required")
        data = self._request(
            "POST",
            "cloudkms",
            f"{base}/keyRings",
            credentials,
            params={"keyRingId": params["key_ring"]},
            json={},
        )
        return {"key_ring": _fields(data, "name", "createTime")}

    def _kms_list_keys(self, params: dict, credentials: dict) -> dict:
        path = self._kms_ring_path(params, credentials) + "/cryptoKeys"
        return self._list_resources(
            "cloudkms", path, "cryptoKeys", params, credentials, _kms_key
        )

    def _kms_get_key(self, params: dict, credentials: dict) -> dict:
        path = self._kms_key_path(params, credentials)
        return {
            "crypto_key": _kms_key(self._request("GET", "cloudkms", path, credentials))
        }

    def _kms_create_key(self, params: dict, credentials: dict) -> dict:
        path = self._kms_ring_path(params, credentials)
        if not params.get("crypto_key"):
            raise ExecutionError(BAD_REQUEST, "crypto_key is required")
        purpose = params.get("purpose", "ENCRYPT_DECRYPT")
        template = {"protectionLevel": params.get("protection_level", "SOFTWARE")}
        if params.get("algorithm"):
            template["algorithm"] = params["algorithm"]
        elif purpose == "ENCRYPT_DECRYPT":
            template["algorithm"] = "GOOGLE_SYMMETRIC_ENCRYPTION"
        else:
            raise ExecutionError(BAD_REQUEST, "algorithm is required for this purpose")
        body = {"purpose": purpose, "versionTemplate": template}
        body.update(_kms_rotation(params))
        if params.get("labels"):
            body["labels"] = params["labels"]
        data = self._request(
            "POST",
            "cloudkms",
            f"{path}/cryptoKeys",
            credentials,
            params={"cryptoKeyId": params["crypto_key"]},
            json=body,
        )
        return {"crypto_key": _kms_key(data)}

    def _kms_update_key(self, params: dict, credentials: dict) -> dict:
        path = self._kms_key_path(params, credentials)
        body = _kms_rotation(params)
        mask = ["rotationPeriod", "nextRotationTime"] if body else []
        if params.get("labels") is not None:
            body["labels"] = params["labels"]
            mask.append("labels")
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "rotation_period_days or labels is required"
            )
        data = self._request(
            "PATCH",
            "cloudkms",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"crypto_key": _kms_key(data)}

    def _kms_list_versions(self, params: dict, credentials: dict) -> dict:
        path = self._kms_key_path(params, credentials) + "/cryptoKeyVersions"
        return self._list_resources(
            "cloudkms", path, "cryptoKeyVersions", params, credentials, _kms_version
        )

    def _kms_create_version(self, params: dict, credentials: dict) -> dict:
        path = self._kms_key_path(params, credentials)
        data = self._request(
            "POST", "cloudkms", f"{path}/cryptoKeyVersions", credentials, json={}
        )
        return {"version": _kms_version(data)}

    def _kms_set_primary(self, params: dict, credentials: dict) -> dict:
        path = self._kms_key_path(params, credentials)
        version = _seg(params.get("version"), "version")
        data = self._request(
            "POST",
            "cloudkms",
            f"{path}:updatePrimaryVersion",
            credentials,
            json={"cryptoKeyVersionId": urllib.parse.unquote(version)},
        )
        return {"crypto_key": _kms_key(data)}

    def _kms_enable_crypto_key_version(self, params: dict, credentials: dict) -> dict:
        path = self._kms_version_path(params, credentials)
        data = self._request(
            "PATCH",
            "cloudkms",
            path,
            credentials,
            params={"updateMask": "state"},
            json={"state": "ENABLED"},
        )
        return {"version": _kms_version(data)}

    def _kms_disable_crypto_key_version(self, params: dict, credentials: dict) -> dict:
        path = self._kms_version_path(params, credentials)
        data = self._request(
            "PATCH",
            "cloudkms",
            path,
            credentials,
            params={"updateMask": "state"},
            json={"state": "DISABLED"},
        )
        return {"version": _kms_version(data)}

    def _kms_destroy_crypto_key_version(self, params: dict, credentials: dict) -> dict:
        path = self._kms_version_path(params, credentials)
        data = self._request(
            "POST", "cloudkms", f"{path}:destroy", credentials, json={}
        )
        return {"version": _kms_version(data)}

    def _kms_restore_crypto_key_version(self, params: dict, credentials: dict) -> dict:
        path = self._kms_version_path(params, credentials)
        data = self._request(
            "POST", "cloudkms", f"{path}:restore", credentials, json={}
        )
        return {"version": _kms_version(data)}

    def _kms_get_public_key(self, params: dict, credentials: dict) -> dict:
        path = self._kms_version_path(params, credentials)
        data = self._request("GET", "cloudkms", f"{path}/publicKey", credentials)
        return {
            "public_key": _fields(data, "name", "pem", "algorithm", "protectionLevel")
        }

    def _kms_encrypt(self, params: dict, credentials: dict) -> dict:
        path = self._kms_key_path(params, credentials)
        if params.get("plaintext") is None:
            raise ExecutionError(BAD_REQUEST, "plaintext is required")
        body = {
            "plaintext": base64.b64encode(str(params["plaintext"]).encode()).decode()
        }
        if params.get("additional_authenticated_data"):
            body["additionalAuthenticatedData"] = base64.b64encode(
                str(params["additional_authenticated_data"]).encode()
            ).decode()
        data = self._request(
            "POST", "cloudkms", f"{path}:encrypt", credentials, json=body
        )
        return {"ciphertext": data.get("ciphertext"), "version": data.get("name")}

    def _kms_get_key_iam(self, params: dict, credentials: dict) -> dict:
        return self._get_iam(
            "cloudkms", self._kms_key_path(params, credentials), credentials
        )

    def _kms_set_key_iam(self, params: dict, credentials: dict) -> dict:
        path = self._kms_key_path(params, credentials)
        return self._set_iam("cloudkms", path, params, credentials)

    def _kms_ring_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/keyRings/{_seg(params.get('key_ring'), 'key_ring')}"

    def _kms_key_path(self, params: dict, credentials: dict) -> str:
        path = self._kms_ring_path(params, credentials)
        return f"{path}/cryptoKeys/{_seg(params.get('crypto_key'), 'crypto_key')}"

    def _kms_version_path(self, params: dict, credentials: dict) -> str:
        path = self._kms_key_path(params, credentials)
        return f"{path}/cryptoKeyVersions/{_seg(params.get('version'), 'version')}"

    # --- Cloud Tasks: queues and HTTP tasks ----------------------------

    def _tasks_list_queues(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        return self._list_resources(
            "cloudtasks", f"{base}/queues", "queues", params, credentials, _tasks_queue
        )

    def _tasks_get_queue(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_queue_path(params, credentials)
        return {
            "queue": _tasks_queue(self._request("GET", "cloudtasks", path, credentials))
        }

    def _tasks_create_queue(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        if not params.get("queue"):
            raise ExecutionError(BAD_REQUEST, "queue is required")
        body, _ = _tasks_queue_body(params)
        body["name"] = f"{base.lstrip('/')}/queues/{_seg(params['queue'], 'queue')}"
        data = self._request(
            "POST", "cloudtasks", f"{base}/queues", credentials, json=body
        )
        return {"queue": _tasks_queue(data)}

    def _tasks_update_queue(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_queue_path(params, credentials)
        body, mask = _tasks_queue_body(params)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "cloudtasks",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return {"queue": _tasks_queue(data)}

    def _tasks_delete_queue(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_queue_path(params, credentials)
        self._request("DELETE", "cloudtasks", path, credentials)
        return {"status": "deleted", "queue": path.lstrip("/")}

    def _tasks_pause_queue(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_queue_path(params, credentials)
        data = self._request(
            "POST", "cloudtasks", f"{path}:pause", credentials, json={}
        )
        return {"queue": _tasks_queue(data)}

    def _tasks_resume_queue(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_queue_path(params, credentials)
        data = self._request(
            "POST", "cloudtasks", f"{path}:resume", credentials, json={}
        )
        return {"queue": _tasks_queue(data)}

    def _tasks_purge_queue(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_queue_path(params, credentials)
        data = self._request(
            "POST", "cloudtasks", f"{path}:purge", credentials, json={}
        )
        return {"queue": _tasks_queue(data)}

    def _tasks_list_tasks(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_queue_path(params, credentials) + "/tasks"
        return self._list_resources(
            "cloudtasks",
            path,
            "tasks",
            {k: v for k, v in params.items() if k != "filter"},
            credentials,
            _tasks_task,
        )

    def _tasks_get_task(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_task_path(params, credentials)
        return {
            "task": _tasks_task(self._request("GET", "cloudtasks", path, credentials))
        }

    def _tasks_create_task(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_queue_path(params, credentials)
        url = str(params.get("url") or "")
        if not url.startswith(("https://", "http://")):
            raise ExecutionError(BAD_REQUEST, "url must be an http(s) URL")
        request = {"url": url, "httpMethod": params.get("http_method", "POST")}
        if params.get("body") is not None:
            request["body"] = base64.b64encode(str(params["body"]).encode()).decode()
        if params.get("headers"):
            request["headers"] = params["headers"]
        if params.get("oidc_service_account_email"):
            request["oidcToken"] = {
                "serviceAccountEmail": params["oidc_service_account_email"]
            }
        task = {"httpRequest": request}
        if params.get("schedule_time"):
            task["scheduleTime"] = params["schedule_time"]
        if params.get("task"):
            task["name"] = f"{path.lstrip('/')}/tasks/{_seg(params['task'], 'task')}"
        data = self._request(
            "POST", "cloudtasks", f"{path}/tasks", credentials, json={"task": task}
        )
        return {"task": _tasks_task(data)}

    def _tasks_delete_task(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_task_path(params, credentials)
        self._request("DELETE", "cloudtasks", path, credentials)
        return {"status": "deleted", "task": path.lstrip("/")}

    def _tasks_run_task(self, params: dict, credentials: dict) -> dict:
        path = self._tasks_task_path(params, credentials)
        data = self._request("POST", "cloudtasks", f"{path}:run", credentials, json={})
        return {"task": _tasks_task(data)}

    def _tasks_queue_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/queues/{_seg(params.get('queue'), 'queue')}"

    def _tasks_task_path(self, params: dict, credentials: dict) -> str:
        path = self._tasks_queue_path(params, credentials)
        return f"{path}/tasks/{_seg(params.get('task'), 'task')}"

    # --- Workflows: definitions and executions -------------------------

    def _wf_list(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        return self._list_resources(
            "workflows",
            f"{base}/workflows",
            "workflows",
            params,
            credentials,
            _wf_workflow,
        )

    def _wf_get(self, params: dict, credentials: dict) -> dict:
        path = self._wf_path(params, credentials)
        data = self._request("GET", "workflows", path, credentials)
        return {
            "workflow": {
                **_wf_workflow(data),
                "source_contents": data.get("sourceContents"),
            }
        }

    def _wf_create(self, params: dict, credentials: dict) -> dict:
        base = self._location_path(params, credentials)
        if not params.get("workflow") or not params.get("source_contents"):
            raise ExecutionError(
                BAD_REQUEST, "workflow and source_contents are required"
            )
        body, _ = _wf_body(params)
        data = self._request(
            "POST",
            "workflows",
            f"{base}/workflows",
            credentials,
            params={"workflowId": params["workflow"]},
            json=body,
        )
        return _lro(data)

    def _wf_update(self, params: dict, credentials: dict) -> dict:
        path = self._wf_path(params, credentials)
        body, mask = _wf_body(params)
        if not mask:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "workflows",
            path,
            credentials,
            params={"updateMask": ",".join(mask)},
            json=body,
        )
        return _lro(data)

    def _wf_delete(self, params: dict, credentials: dict) -> dict:
        return _lro(
            self._request(
                "DELETE", "workflows", self._wf_path(params, credentials), credentials
            )
        )

    def _wf_list_executions(self, params: dict, credentials: dict) -> dict:
        path = self._wf_path(params, credentials) + "/executions"
        return self._list_resources(
            "workflowexecutions",
            path,
            "executions",
            params,
            credentials,
            _wf_execution,
            limit=100,
        )

    def _wf_get_execution(self, params: dict, credentials: dict) -> dict:
        path = self._wf_execution_path(params, credentials)
        data = self._request("GET", "workflowexecutions", path, credentials)
        return {"execution": _wf_execution(data)}

    def _wf_run(self, params: dict, credentials: dict) -> dict:
        path = self._wf_path(params, credentials)
        body = {}
        if params.get("argument") is not None:
            body["argument"] = str(params["argument"])
        data = self._request(
            "POST", "workflowexecutions", f"{path}/executions", credentials, json=body
        )
        return {"execution": _wf_execution(data)}

    def _wf_cancel_execution(self, params: dict, credentials: dict) -> dict:
        path = self._wf_execution_path(params, credentials)
        data = self._request(
            "POST", "workflowexecutions", f"{path}:cancel", credentials, json={}
        )
        return {"execution": _wf_execution(data)}

    def _wf_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/workflows/{_seg(params.get('workflow'), 'workflow')}"

    def _wf_execution_path(self, params: dict, credentials: dict) -> str:
        path = self._wf_path(params, credentials)
        return f"{path}/executions/{_seg(params.get('execution'), 'execution')}"

    # --- Cloud Functions: access policies ------------------------------

    def _functions_get_iam(self, params: dict, credentials: dict) -> dict:
        return self._get_iam(
            "cloudfunctions", self._functions_path(params, credentials), credentials
        )

    def _functions_set_iam(self, params: dict, credentials: dict) -> dict:
        path = self._functions_path(params, credentials)
        return self._set_iam("cloudfunctions", path, params, credentials)

    def _functions_path(self, params: dict, credentials: dict) -> str:
        base = self._location_path(params, credentials)
        return f"{base}/functions/{_seg(params.get('name'), 'name')}"

    # --- Tokeninfo (as a capability) ---------------------------------------

    def _tokeninfo(self, params: dict, credentials: dict) -> dict:
        access_token = credentials.get("access_token")
        if not access_token:
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        try:
            resp = requests.get(
                TOKENINFO_URL, params={"access_token": access_token}, timeout=10
            )
        except (requests.ConnectionError, requests.Timeout) as e:
            raise ExecutionError(BAD_REQUEST, f"network error: {e}")
        if not (200 <= resp.status_code < 300):
            raise ExecutionError(INVALID_TOKEN, resp.text[:500] or "invalid token")
        info = resp.json() if resp.content else {}
        # Drop the access_token if Google echoes it back.
        return scrub.drop(info, ["access_token"])


# --- helpers -----------------------------------------------------------------


def _compute_instance(inst: dict) -> dict:
    network_ifs = inst.get("networkInterfaces", []) or []
    primary = network_ifs[0] if network_ifs else {}
    access_configs = primary.get("accessConfigs", []) or []
    return {
        "id": inst.get("id"),
        "name": inst.get("name"),
        "status": inst.get("status"),
        "zone": inst.get("zone"),
        "machine_type": inst.get("machineType"),
        "private_ip": primary.get("networkIP"),
        "public_ip": access_configs[0].get("natIP") if access_configs else None,
        "creation_timestamp": inst.get("creationTimestamp"),
        "labels": inst.get("labels", {}),
    }


def _int(value) -> Optional[int]:
    return int(value) if value not in (None, "") else None


def _bucket_detail(b: dict) -> dict:
    iam = (b.get("iamConfiguration") or {}).get("uniformBucketLevelAccess") or {}
    return {
        "name": b.get("name"),
        "location": b.get("location"),
        "location_type": b.get("locationType"),
        "storage_class": b.get("storageClass"),
        "metageneration": b.get("metageneration"),
        "created": b.get("timeCreated"),
        "updated": b.get("updated"),
        "labels": b.get("labels", {}),
        "versioning_enabled": bool((b.get("versioning") or {}).get("enabled")),
        "uniform_access": bool(iam.get("enabled")),
        "public_access_prevention": (b.get("iamConfiguration") or {}).get(
            "publicAccessPrevention"
        ),
        "retention_policy": b.get("retentionPolicy"),
        "lifecycle": b.get("lifecycle"),
    }


def _object_summary(o: dict) -> dict:
    return {
        "name": o.get("name"),
        "bucket": o.get("bucket"),
        "size": _int(o.get("size")),
        "content_type": o.get("contentType"),
        "etag": o.get("etag"),
        "md5_hash": o.get("md5Hash"),
        "generation": o.get("generation"),
        "updated": o.get("updated"),
        "storage_class": o.get("storageClass"),
    }


def _compute_disk(d: dict) -> dict:
    return {
        "name": d.get("name"),
        "size_gb": _int(d.get("sizeGb")),
        "type": d.get("type"),
        "status": d.get("status"),
        "source_image": d.get("sourceImage"),
        "source_snapshot": d.get("sourceSnapshot"),
        "users": d.get("users", []),
        "labels": d.get("labels", {}),
        "creation_timestamp": d.get("creationTimestamp"),
        "last_attach_timestamp": d.get("lastAttachTimestamp"),
    }


def _snapshot(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "status": s.get("status"),
        "source_disk": s.get("sourceDisk"),
        "disk_size_gb": _int(s.get("diskSizeGb")),
        "storage_bytes": _int(s.get("storageBytes")),
        "storage_locations": s.get("storageLocations", []),
        "labels": s.get("labels", {}),
        "creation_timestamp": s.get("creationTimestamp"),
    }


def _network(n: dict) -> dict:
    return {
        "name": n.get("name"),
        "auto_create_subnetworks": n.get("autoCreateSubnetworks"),
        "routing_mode": (n.get("routingConfig") or {}).get("routingMode"),
        "subnetworks": n.get("subnetworks", []),
        "mtu": n.get("mtu"),
        "self_link": n.get("selfLink"),
    }


def _subnetwork(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "network": s.get("network"),
        "ip_cidr_range": s.get("ipCidrRange"),
        "gateway_address": s.get("gatewayAddress"),
        "private_ip_google_access": s.get("privateIpGoogleAccess"),
        "purpose": s.get("purpose"),
    }


def _address(a: dict) -> dict:
    return {
        "name": a.get("name"),
        "address": a.get("address"),
        "address_type": a.get("addressType"),
        "status": a.get("status"),
        "region": a.get("region"),
        "users": a.get("users", []),
        "network_tier": a.get("networkTier"),
    }


def _firewall(f: dict) -> dict:
    return {
        "name": f.get("name"),
        "network": f.get("network"),
        "direction": f.get("direction"),
        "priority": f.get("priority"),
        "allowed": f.get("allowed", []),
        "denied": f.get("denied", []),
        "source_ranges": f.get("sourceRanges", []),
        "destination_ranges": f.get("destinationRanges", []),
        "target_tags": f.get("targetTags", []),
        "disabled": f.get("disabled", False),
    }


def _fw_rule(rule: dict) -> dict:
    out = {"IPProtocol": rule.get("protocol", "tcp")}
    if rule.get("ports"):
        out["ports"] = [str(p) for p in rule["ports"]]
    return out


def _run_images(template: dict) -> list:
    return [c.get("image") for c in (template or {}).get("containers", [])]


def _run_revision(r: dict) -> dict:
    return {
        "name": r.get("name"),
        "uid": r.get("uid"),
        "service": r.get("service"),
        "generation": r.get("generation"),
        "images": _run_images(r),
        "service_account": r.get("serviceAccount"),
        "max_instance_request_concurrency": r.get("maxInstanceRequestConcurrency"),
        "scaling": r.get("scaling"),
        "conditions": r.get("conditions", []),
        "create_time": r.get("createTime"),
    }


def _run_job(j: dict) -> dict:
    task_template = ((j.get("template") or {}).get("template")) or {}
    return {
        "name": j.get("name"),
        "uid": j.get("uid"),
        "creator": j.get("creator"),
        "images": _run_images(task_template),
        "task_count": (j.get("template") or {}).get("taskCount"),
        "execution_count": j.get("executionCount"),
        "latest_created_execution": j.get("latestCreatedExecution"),
        "terminal_condition": j.get("terminalCondition"),
        "create_time": j.get("createTime"),
        "update_time": j.get("updateTime"),
    }


def _run_execution(e: dict) -> dict:
    return {
        "name": e.get("name"),
        "job": e.get("job"),
        "task_count": e.get("taskCount"),
        "running_count": e.get("runningCount", 0),
        "succeeded_count": e.get("succeededCount", 0),
        "failed_count": e.get("failedCount", 0),
        "cancelled_count": e.get("cancelledCount", 0),
        "log_uri": e.get("logUri"),
        "create_time": e.get("createTime"),
        "start_time": e.get("startTime"),
        "completion_time": e.get("completionTime"),
        "conditions": e.get("conditions", []),
    }


def _log_id(value) -> str:
    if not value:
        raise ExecutionError(BAD_REQUEST, "log_id is required")
    text = str(value)
    if "/logs/" in text:
        text = text.split("/logs/", 1)[1]
    text = urllib.parse.unquote(text)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, "log_id is invalid")
    return urllib.parse.quote(text, safe="")


def _log_sink(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "destination": s.get("destination"),
        "filter": s.get("filter"),
        "description": s.get("description"),
        "disabled": s.get("disabled", False),
        "writer_identity": s.get("writerIdentity"),
        "include_children": s.get("includeChildren", False),
        "exclusions": s.get("exclusions", []),
        "create_time": s.get("createTime"),
        "update_time": s.get("updateTime"),
    }


def _crm_project(p: dict) -> dict:
    return {
        "name": p.get("name"),
        "project_id": p.get("projectId"),
        "display_name": p.get("displayName"),
        "state": p.get("state"),
        "parent": p.get("parent"),
        "labels": p.get("labels", {}),
        "create_time": p.get("createTime"),
    }


def _crm_folder(f: dict) -> dict:
    return {
        "name": f.get("name"),
        "folder_id": (f.get("name") or "").rsplit("/", 1)[-1] or None,
        "display_name": f.get("displayName"),
        "parent": f.get("parent"),
        "state": f.get("state"),
        "create_time": f.get("createTime"),
        "update_time": f.get("updateTime"),
    }


def _crm_org(o: dict) -> dict:
    return {
        "name": o.get("name"),
        "organization_id": (o.get("name") or "").rsplit("/", 1)[-1] or None,
        "display_name": o.get("displayName"),
        "directory_customer_id": o.get("directoryCustomerId"),
        "state": o.get("state"),
        "create_time": o.get("createTime"),
    }


def _bq_dataset(d: dict) -> dict:
    ref = d.get("datasetReference") or {}
    return {
        "id": d.get("id"),
        "dataset_id": ref.get("datasetId"),
        "project_id": ref.get("projectId"),
        "location": d.get("location"),
        "friendly_name": d.get("friendlyName"),
        "description": d.get("description"),
        "labels": d.get("labels", {}),
        "default_table_expiration_ms": _int(d.get("defaultTableExpirationMs")),
        "creation_time": d.get("creationTime"),
        "last_modified_time": d.get("lastModifiedTime"),
    }


def _bq_table(t: dict) -> dict:
    ref = t.get("tableReference") or {}
    return {
        "id": t.get("id"),
        "table_id": ref.get("tableId"),
        "dataset_id": ref.get("datasetId"),
        "type": t.get("type"),
        "description": t.get("description"),
        "schema": (t.get("schema") or {}).get("fields", []),
        "num_rows": _int(t.get("numRows")),
        "num_bytes": _int(t.get("numBytes")),
        "time_partitioning": t.get("timePartitioning"),
        "labels": t.get("labels", {}),
        "location": t.get("location"),
        "creation_time": t.get("creationTime"),
        "last_modified_time": t.get("lastModifiedTime"),
        "expiration_time": t.get("expirationTime"),
    }


def _bq_field(f: dict) -> dict:
    out = {"name": f.get("name"), "type": f.get("type", "STRING")}
    if f.get("mode"):
        out["mode"] = f["mode"]
    if f.get("description"):
        out["description"] = f["description"]
    if f.get("fields"):
        out["fields"] = [_bq_field(sub) for sub in f["fields"]]
    return out


def _bq_job(j: dict) -> dict:
    ref = j.get("jobReference") or {}
    status = j.get("status") or {}
    stats = j.get("statistics") or {}
    config = j.get("configuration") or {}
    return {
        "job_id": ref.get("jobId"),
        "location": ref.get("location"),
        "job_type": config.get("jobType"),
        "state": status.get("state") or j.get("state"),
        "error": status.get("errorResult") or j.get("errorResult"),
        "user_email": j.get("user_email"),
        "creation_time": stats.get("creationTime"),
        "start_time": stats.get("startTime"),
        "end_time": stats.get("endTime"),
        "total_bytes_processed": _int(stats.get("totalBytesProcessed")),
    }


_CALL_PROJECT = contextvars.ContextVar("gcp_call_project", default=None)
_NAME_PROJECT = re.compile(r"(?:^|/)projects/([^/]+)/")
_COMPUTE_PREFIX = r"^(?:https://(?:www|compute)\.googleapis\.com/compute/v1/)?"
_NETWORK_NAME = re.compile(
    _COMPUTE_PREFIX + r"(projects/[a-z0-9][\w.:-]*/global/networks/[a-z0-9][\w-]*)$"
)
_SUBNETWORK_NAME = re.compile(
    _COMPUTE_PREFIX
    + r"(projects/[a-z0-9][\w.:-]*/regions/[a-z0-9-]+/subnetworks/[a-z0-9][\w-]*)$"
)
_TOPIC_NAME = re.compile(
    r"^projects/[a-z][a-z0-9-]{4,28}[a-z0-9]/topics/[A-Za-z][\w.~+%-]{2,254}$"
)


def _pubsub_topic(t: dict) -> dict:
    return {
        "name": t.get("name"),
        "labels": t.get("labels", {}),
        "message_retention_duration": t.get("messageRetentionDuration"),
        "kms_key_name": t.get("kmsKeyName"),
        "state": t.get("state"),
    }


def _pubsub_subscription(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "topic": s.get("topic"),
        "ack_deadline_seconds": s.get("ackDeadlineSeconds"),
        "push_endpoint": (s.get("pushConfig") or {}).get("pushEndpoint"),
        "filter": s.get("filter"),
        "retain_acked_messages": s.get("retainAckedMessages", False),
        "message_retention_duration": s.get("messageRetentionDuration"),
        "enable_message_ordering": s.get("enableMessageOrdering", False),
        "dead_letter_policy": s.get("deadLetterPolicy"),
        "labels": s.get("labels", {}),
        "state": s.get("state"),
    }


def _secret(s: dict) -> dict:
    replication = s.get("replication") or {}
    return {
        "name": s.get("name"),
        "secret_id": (s.get("name") or "").rsplit("/", 1)[-1] or None,
        "replication": "user_managed" if "userManaged" in replication else "automatic",
        "labels": s.get("labels", {}),
        "create_time": s.get("createTime"),
        "expire_time": s.get("expireTime"),
        "version_aliases": s.get("versionAliases", {}),
        "etag": s.get("etag"),
    }


def _secret_version(v: dict) -> dict:
    return {
        "name": v.get("name"),
        "version": (v.get("name") or "").rsplit("/", 1)[-1] or None,
        "state": v.get("state"),
        "create_time": v.get("createTime"),
        "destroy_time": v.get("destroyTime"),
        "etag": v.get("etag"),
    }


_ROLE_NAME = re.compile(
    r"^(roles/[A-Za-z0-9_.]+"
    r"|projects/[a-z][a-z0-9-]{4,28}[a-z0-9]/roles/[A-Za-z0-9_.]+"
    r"|organizations/[0-9]+/roles/[A-Za-z0-9_.]+)$"
)


def _service_account(a: dict) -> dict:
    return {
        "name": a.get("name"),
        "email": a.get("email"),
        "unique_id": a.get("uniqueId"),
        "display_name": a.get("displayName"),
        "description": a.get("description"),
        "disabled": a.get("disabled", False),
        "project_id": a.get("projectId"),
    }


def _sa_key(k: dict) -> dict:
    return {
        "name": k.get("name"),
        "key_id": (k.get("name") or "").rsplit("/", 1)[-1] or None,
        "key_type": k.get("keyType"),
        "key_origin": k.get("keyOrigin"),
        "key_algorithm": k.get("keyAlgorithm"),
        "valid_after": k.get("validAfterTime"),
        "valid_before": k.get("validBeforeTime"),
        "disabled": k.get("disabled", False),
    }


def _iam_role(r: dict) -> dict:
    return {
        "name": r.get("name"),
        "title": r.get("title"),
        "description": r.get("description"),
        "stage": r.get("stage"),
        "deleted": r.get("deleted", False),
        "included_permissions": r.get("includedPermissions", []),
    }


def _su_service(s: dict) -> dict:
    config = s.get("config") or {}
    return {
        "name": s.get("name"),
        "service": config.get("name") or (s.get("name") or "").rsplit("/", 1)[-1],
        "title": config.get("title"),
        "state": s.get("state"),
    }


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _typed_value(value: dict):
    if not value:
        return None
    if "distributionValue" in value:
        dist = value["distributionValue"]
        return {"count": _int(dist.get("count")), "mean": dist.get("mean")}
    raw = next(iter(value.values()))
    return _int(raw) if "int64Value" in value else raw


def _time_series(t: dict) -> dict:
    return {
        "metric_type": (t.get("metric") or {}).get("type"),
        "metric_labels": (t.get("metric") or {}).get("labels", {}),
        "resource_type": (t.get("resource") or {}).get("type"),
        "resource_labels": (t.get("resource") or {}).get("labels", {}),
        "metric_kind": t.get("metricKind"),
        "value_type": t.get("valueType"),
        "unit": t.get("unit"),
        "points": [
            {
                "start_time": (p.get("interval") or {}).get("startTime"),
                "end_time": (p.get("interval") or {}).get("endTime"),
                "value": _typed_value(p.get("value") or {}),
            }
            for p in t.get("points", [])
        ],
    }


def _gke_cluster(c: dict) -> dict:
    # masterAuth carries client keys, client certs and basic-auth passwords.
    c = scrub.drop(c, ["masterAuth"])
    return {
        "name": c.get("name"),
        "location": c.get("location"),
        "status": c.get("status"),
        "status_message": c.get("statusMessage"),
        "endpoint": c.get("endpoint"),
        "current_master_version": c.get("currentMasterVersion"),
        "current_node_version": c.get("currentNodeVersion"),
        "current_node_count": c.get("currentNodeCount"),
        "network": c.get("network"),
        "subnetwork": c.get("subnetwork"),
        "autopilot": bool((c.get("autopilot") or {}).get("enabled")),
        "release_channel": (c.get("releaseChannel") or {}).get("channel"),
        "node_pools": [n.get("name") for n in c.get("nodePools", [])],
        "resource_labels": c.get("resourceLabels", {}),
        "create_time": c.get("createTime"),
    }


def _gke_node_pool(n: dict) -> dict:
    config = n.get("config") or {}
    autoscaling = n.get("autoscaling") or {}
    return {
        "name": n.get("name"),
        "status": n.get("status"),
        "version": n.get("version"),
        "initial_node_count": n.get("initialNodeCount"),
        "machine_type": config.get("machineType"),
        "disk_size_gb": config.get("diskSizeGb"),
        "image_type": config.get("imageType"),
        "spot": config.get("spot", False),
        "autoscaling_enabled": bool(autoscaling.get("enabled")),
        "min_node_count": autoscaling.get("minNodeCount"),
        "max_node_count": autoscaling.get("maxNodeCount"),
        "locations": n.get("locations", []),
    }


def _sql_instance(i: dict) -> dict:
    settings = i.get("settings") or {}
    return {
        "name": i.get("name"),
        "database_version": i.get("databaseVersion"),
        "state": i.get("state"),
        "region": i.get("region"),
        "gce_zone": i.get("gceZone"),
        "tier": settings.get("tier"),
        "availability_type": settings.get("availabilityType"),
        "activation_policy": settings.get("activationPolicy"),
        "data_disk_size_gb": _int(settings.get("dataDiskSizeGb")),
        "connection_name": i.get("connectionName"),
        "ip_addresses": [
            {"type": a.get("type"), "ip_address": a.get("ipAddress")}
            for a in i.get("ipAddresses", [])
        ],
        "create_time": i.get("createTime"),
    }


def _cloud_build(b: dict) -> dict:
    return {
        "id": b.get("id"),
        "status": b.get("status"),
        "status_detail": b.get("statusDetail"),
        "trigger_id": b.get("buildTriggerId"),
        "source": b.get("source"),
        "images": b.get("images", []),
        "steps": [
            {"name": s.get("name"), "id": s.get("id"), "status": s.get("status")}
            for s in b.get("steps", [])
        ],
        "log_url": b.get("logUrl"),
        "tags": b.get("tags", []),
        "create_time": b.get("createTime"),
        "start_time": b.get("startTime"),
        "finish_time": b.get("finishTime"),
    }


def _scheduler_job(j: dict) -> dict:
    # Target headers, bodies and OAuth/OIDC token settings are left out.
    if j.get("httpTarget"):
        target = {
            "type": "http",
            "uri": j["httpTarget"].get("uri"),
            "http_method": j["httpTarget"].get("httpMethod"),
        }
    elif j.get("pubsubTarget"):
        target = {"type": "pubsub", "topic": j["pubsubTarget"].get("topicName")}
    elif j.get("appEngineHttpTarget"):
        target = {
            "type": "app_engine",
            "relative_uri": j["appEngineHttpTarget"].get("relativeUri"),
        }
    else:
        target = None
    return {
        "name": j.get("name"),
        "description": j.get("description"),
        "schedule": j.get("schedule"),
        "time_zone": j.get("timeZone"),
        "state": j.get("state"),
        "target": target,
        "schedule_time": j.get("scheduleTime"),
        "last_attempt_time": j.get("lastAttemptTime"),
        "last_status": j.get("status"),
        "attempt_deadline": j.get("attemptDeadline"),
    }


def _dns_zone(z: dict) -> dict:
    return {
        "name": z.get("name"),
        "id": z.get("id"),
        "dns_name": z.get("dnsName"),
        "description": z.get("description"),
        "visibility": z.get("visibility"),
        "name_servers": z.get("nameServers", []),
        "dnssec_state": (z.get("dnssecConfig") or {}).get("state"),
        "labels": z.get("labels", {}),
        "creation_time": z.get("creationTime"),
    }


def _dns_rrset(r: dict) -> dict:
    return {
        "name": r.get("name"),
        "type": r.get("type"),
        "ttl": r.get("ttl"),
        "rrdatas": r.get("rrdatas", []),
    }


def _gcs_notification(n: dict) -> dict:
    return {
        "id": n.get("id"),
        "topic": n.get("topic"),
        "event_types": n.get("event_types", []),
        "payload_format": n.get("payload_format"),
        "object_name_prefix": n.get("object_name_prefix"),
        "custom_attributes": n.get("custom_attributes", {}),
    }


def _gcs_acl(a: dict) -> dict:
    return {
        "entity": a.get("entity"),
        "role": a.get("role"),
        "email": a.get("email"),
        "domain": a.get("domain"),
        "entity_id": a.get("entityId"),
        "project_team": a.get("projectTeam"),
    }


def _hmac_key(k: dict) -> dict:
    # Only HmacKeyMetadata is returned here; the secret exists only on create.
    k = scrub.drop(k, ["secret"])
    return {
        "access_id": k.get("accessId"),
        "id": k.get("id"),
        "service_account_email": k.get("serviceAccountEmail"),
        "state": k.get("state"),
        "etag": k.get("etag"),
        "time_created": k.get("timeCreated"),
        "updated": k.get("updated"),
    }


def _metadata_items(metadata: dict) -> list:
    return [{"key": k, "value": str(v)} for k, v in metadata.items()]


def _instance_template(t: dict) -> dict:
    props = t.get("properties") or {}
    return {
        "name": t.get("name"),
        "description": t.get("description"),
        "machine_type": props.get("machineType"),
        "source_images": [
            (d.get("initializeParams") or {}).get("sourceImage")
            for d in props.get("disks", [])
        ],
        "networks": [n.get("network") for n in props.get("networkInterfaces", [])],
        "tags": (props.get("tags") or {}).get("items", []),
        "labels": props.get("labels", {}),
        "creation_timestamp": t.get("creationTimestamp"),
    }


def _mig(m: dict) -> dict:
    status = m.get("status") or {}
    return {
        "name": m.get("name"),
        "zone": m.get("zone"),
        "base_instance_name": m.get("baseInstanceName"),
        "instance_template": m.get("instanceTemplate"),
        "target_size": m.get("targetSize"),
        "current_actions": m.get("currentActions", {}),
        "is_stable": status.get("isStable"),
        "auto_healing_policies": m.get("autoHealingPolicies", []),
        "named_ports": m.get("namedPorts", []),
        "creation_timestamp": m.get("creationTimestamp"),
    }


def _backend_service(b: dict) -> dict:
    # iap.oauth2ClientSecret and its SHA-256 are left out.
    return {
        "name": b.get("name"),
        "protocol": b.get("protocol"),
        "port_name": b.get("portName"),
        "load_balancing_scheme": b.get("loadBalancingScheme"),
        "timeout_sec": b.get("timeoutSec"),
        "health_checks": b.get("healthChecks", []),
        "backends": [
            {
                "group": be.get("group"),
                "balancing_mode": be.get("balancingMode"),
                "capacity_scaler": be.get("capacityScaler"),
            }
            for be in b.get("backends", [])
        ],
        "enable_cdn": b.get("enableCDN", False),
        "security_policy": b.get("securityPolicy"),
        "iap_enabled": bool((b.get("iap") or {}).get("enabled")),
    }


def _function_body(params: dict) -> tuple:
    build, service, mask = {}, {}, []
    if params.get("runtime"):
        build["runtime"] = params["runtime"]
        mask.append("buildConfig.runtime")
    if params.get("entry_point"):
        build["entryPoint"] = params["entry_point"]
        mask.append("buildConfig.entryPoint")
    if params.get("source_bucket") or params.get("source_object"):
        if not params.get("source_bucket") or not params.get("source_object"):
            raise ExecutionError(
                BAD_REQUEST, "source_bucket and source_object go together"
            )
        build["source"] = {
            "storageSource": {
                "bucket": params["source_bucket"],
                "object": params["source_object"],
            }
        }
        mask.append("buildConfig.source")
    for src, dst, cast in (
        ("memory", "availableMemory", str),
        ("timeout_seconds", "timeoutSeconds", int),
        ("max_instances", "maxInstanceCount", int),
        ("min_instances", "minInstanceCount", int),
        ("service_account_email", "serviceAccountEmail", str),
        ("ingress", "ingressSettings", str),
        ("environment_variables", "environmentVariables", dict),
    ):
        if params.get(src) is not None:
            service[dst] = cast(params[src])
            mask.append(f"serviceConfig.{dst}")
    body = {}
    if build:
        body["buildConfig"] = build
    if service:
        body["serviceConfig"] = service
    if params.get("labels") is not None:
        body["labels"] = params["labels"]
        mask.append("labels")
    return body, mask


def _apply_run_container(container: dict, params: dict) -> bool:
    changed = False
    if params.get("image"):
        container["image"] = params["image"]
        changed = True
    if params.get("env") is not None:
        env = {e.get("name"): e for e in container.get("env", [])}
        for key, value in params["env"].items():
            if value is None:
                env.pop(key, None)
            else:
                env[key] = {"name": key, "value": str(value)}
        container["env"] = list(env.values())
        changed = True
    if params.get("args") is not None:
        container["args"] = list(params["args"])
        changed = True
    if params.get("command") is not None:
        container["command"] = list(params["command"])
        changed = True
    if params.get("port"):
        container["ports"] = [{"containerPort": int(params["port"])}]
        changed = True
    limits = {}
    if params.get("cpu"):
        limits["cpu"] = str(params["cpu"])
    if params.get("memory"):
        limits["memory"] = str(params["memory"])
    if limits:
        resources = container.setdefault("resources", {})
        resources["limits"] = {**(resources.get("limits") or {}), **limits}
        changed = True
    return changed


def _apply_run_template(template: dict, params: dict) -> bool:
    changed = _apply_run_container(template["containers"][0], params)
    scaling = {}
    if params.get("min_instances") is not None:
        scaling["minInstanceCount"] = int(params["min_instances"])
    if params.get("max_instances") is not None:
        scaling["maxInstanceCount"] = int(params["max_instances"])
    if scaling:
        template["scaling"] = {**(template.get("scaling") or {}), **scaling}
        changed = True
    if params.get("concurrency"):
        template["maxInstanceRequestConcurrency"] = int(params["concurrency"])
        changed = True
    if params.get("timeout_seconds"):
        template["timeout"] = f"{int(params['timeout_seconds'])}s"
        changed = True
    if params.get("service_account_email"):
        template["serviceAccount"] = params["service_account_email"]
        changed = True
    return changed


def _apply_run_worker_pool(pool: dict, params: dict) -> bool:
    template = pool["template"]
    changed = _apply_run_container(template["containers"][0], params)
    if params.get("service_account_email"):
        template["serviceAccount"] = params["service_account_email"]
        changed = True
    if params.get("instance_count") is not None:
        pool["scaling"] = {
            **(pool.get("scaling") or {}),
            "manualInstanceCount": int(params["instance_count"]),
        }
        changed = True
    if params.get("labels") is not None:
        pool["labels"] = params["labels"]
        changed = True
    return changed


def _apply_run_job_template(execution: dict, params: dict) -> bool:
    task = execution["template"]
    changed = _apply_run_container(task["containers"][0], params)
    if params.get("task_count"):
        execution["taskCount"] = int(params["task_count"])
        changed = True
    if params.get("parallelism") is not None:
        execution["parallelism"] = int(params["parallelism"])
        changed = True
    if params.get("max_retries") is not None:
        task["maxRetries"] = int(params["max_retries"])
        changed = True
    if params.get("timeout_seconds"):
        task["timeout"] = f"{int(params['timeout_seconds'])}s"
        changed = True
    if params.get("service_account_email"):
        task["serviceAccount"] = params["service_account_email"]
        changed = True
    return changed


def _sink_body(params: dict) -> tuple:
    body, mask = {}, []
    for field in ("destination", "filter", "description", "disabled"):
        if params.get(field) is not None:
            body[field] = params[field]
            mask.append(field)
    return body, mask


def _exclusion_body(params: dict) -> tuple:
    body, mask = {}, []
    for field in ("filter", "description", "disabled"):
        if params.get(field) is not None:
            body[field] = params[field]
            mask.append(field)
    return body, mask


def _log_exclusion(e: dict) -> dict:
    return {
        "name": e.get("name"),
        "description": e.get("description"),
        "filter": e.get("filter"),
        "disabled": e.get("disabled", False),
        "create_time": e.get("createTime"),
        "update_time": e.get("updateTime"),
    }


def _log_metric(m: dict) -> dict:
    descriptor = m.get("metricDescriptor") or {}
    return {
        "name": m.get("name"),
        "description": m.get("description"),
        "filter": m.get("filter"),
        "metric_kind": descriptor.get("metricKind"),
        "value_type": descriptor.get("valueType"),
        "value_extractor": m.get("valueExtractor"),
        "label_extractors": m.get("labelExtractors", {}),
        "disabled": m.get("disabled", False),
        "create_time": m.get("createTime"),
        "update_time": m.get("updateTime"),
    }


def _log_bucket_body(params: dict) -> tuple:
    body, mask = {}, []
    if params.get("retention_days") is not None:
        body["retentionDays"] = int(params["retention_days"])
        mask.append("retentionDays")
    if params.get("description") is not None:
        body["description"] = params["description"]
        mask.append("description")
    if params.get("analytics_enabled") is not None:
        body["analyticsEnabled"] = bool(params["analytics_enabled"])
        mask.append("analyticsEnabled")
    return body, mask


def _log_bucket(b: dict) -> dict:
    return {
        "name": b.get("name"),
        "description": b.get("description"),
        "retention_days": b.get("retentionDays"),
        "locked": b.get("locked", False),
        "lifecycle_state": b.get("lifecycleState"),
        "analytics_enabled": b.get("analyticsEnabled", False),
        "create_time": b.get("createTime"),
        "update_time": b.get("updateTime"),
    }


_TAG_PARENTS = ("organizations", "projects")
_TAG_BINDING = re.compile(r"^tagBindings/(.+)/tagValues/([0-9]+)$")


def _crm_parent(value, kinds: tuple = ("organizations", "folders")) -> str:
    kind, _, ident = str(value or "").partition("/")
    if kind in kinds and (
        ident.isdigit()
        or (kind == "projects" and re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", ident))
    ):
        return f"{kind}/{ident}"
    raise ExecutionError(
        BAD_REQUEST, "parent must be " + " or ".join(k + "/{id}" for k in kinds)
    )


def _crm_lien(lien: dict) -> dict:
    return {
        "name": lien.get("name"),
        "parent": lien.get("parent"),
        "restrictions": lien.get("restrictions", []),
        "reason": lien.get("reason"),
        "origin": lien.get("origin"),
        "create_time": lien.get("createTime"),
    }


def _crm_tag(t: dict) -> dict:
    return {
        "name": t.get("name"),
        "parent": t.get("parent"),
        "short_name": t.get("shortName"),
        "namespaced_name": t.get("namespacedName"),
        "description": t.get("description"),
        "purpose": t.get("purpose"),
        "etag": t.get("etag"),
        "create_time": t.get("createTime"),
        "update_time": t.get("updateTime"),
    }


def _bq_routine(r: dict) -> dict:
    ref = r.get("routineReference") or {}
    return {
        "routine_id": ref.get("routineId"),
        "dataset_id": ref.get("datasetId"),
        "routine_type": r.get("routineType"),
        "language": r.get("language"),
        "arguments": [
            {"name": a.get("name"), "data_type": a.get("dataType")}
            for a in r.get("arguments", [])
        ],
        "return_type": r.get("returnType"),
        "description": r.get("description"),
        "creation_time": r.get("creationTime"),
        "last_modified_time": r.get("lastModifiedTime"),
    }


def _bq_model(m: dict) -> dict:
    ref = m.get("modelReference") or {}
    return {
        "model_id": ref.get("modelId"),
        "dataset_id": ref.get("datasetId"),
        "model_type": m.get("modelType"),
        "description": m.get("description"),
        "labels": m.get("labels", {}),
        "location": m.get("location"),
        "feature_columns": [f.get("name") for f in m.get("featureColumns", [])],
        "label_columns": [f.get("name") for f in m.get("labelColumns", [])],
        "creation_time": m.get("creationTime"),
        "last_modified_time": m.get("lastModifiedTime"),
        "expiration_time": m.get("expirationTime"),
    }


def _pubsub_snapshot(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "topic": s.get("topic"),
        "expire_time": s.get("expireTime"),
        "labels": s.get("labels", {}),
    }


def _pubsub_schema(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "type": s.get("type"),
        "definition": s.get("definition"),
        "revision_id": s.get("revisionId"),
        "revision_create_time": s.get("revisionCreateTime"),
    }


_SENSITIVE_CHANNEL_LABELS = {"auth_token", "password", "service_key", "token"}
_DASHBOARD_LAYOUTS = ("mosaicLayout", "gridLayout", "rowLayout", "columnLayout")


def _metric_descriptor(m: dict) -> dict:
    return {
        "type": m.get("type"),
        "display_name": m.get("displayName"),
        "description": m.get("description"),
        "metric_kind": m.get("metricKind"),
        "value_type": m.get("valueType"),
        "unit": m.get("unit"),
        "labels": [lbl.get("key") for lbl in m.get("labels", [])],
        "launch_stage": m.get("launchStage"),
    }


def _alert_policy_extras(body: dict, params: dict, mask: list) -> None:
    if params.get("notification_channels") is not None:
        body["notificationChannels"] = list(params["notification_channels"])
        mask.append("notificationChannels")
    if params.get("documentation") is not None:
        body["documentation"] = {
            "content": params["documentation"],
            "mimeType": "text/markdown",
        }
        mask.append("documentation")
    if params.get("severity") is not None:
        body["severity"] = params["severity"]
        mask.append("severity")
    if params.get("user_labels") is not None:
        body["userLabels"] = params["user_labels"]
        mask.append("userLabels")


def _alert_policy(a: dict) -> dict:
    return {
        "name": a.get("name"),
        "display_name": a.get("displayName"),
        "enabled": a.get("enabled"),
        "combiner": a.get("combiner"),
        "conditions": a.get("conditions", []),
        "notification_channels": a.get("notificationChannels", []),
        "documentation": (a.get("documentation") or {}).get("content"),
        "severity": a.get("severity"),
        "user_labels": a.get("userLabels", {}),
        "creation_time": (a.get("creationRecord") or {}).get("mutateTime"),
    }


def _notification_channel(c: dict) -> dict:
    # Webhook tokens, passwords and service keys in labels are dropped.
    labels = {
        k: v
        for k, v in (c.get("labels") or {}).items()
        if k not in _SENSITIVE_CHANNEL_LABELS
    }
    return {
        "name": c.get("name"),
        "type": c.get("type"),
        "display_name": c.get("displayName"),
        "description": c.get("description"),
        "labels": labels,
        "enabled": c.get("enabled"),
        "verification_status": c.get("verificationStatus"),
        "user_labels": c.get("userLabels", {}),
    }


def _uptime_check(u: dict) -> dict:
    http = u.get("httpCheck") or {}
    # Basic auth passwords and custom auth headers are left out.
    return {
        "name": u.get("name"),
        "display_name": u.get("displayName"),
        "monitored_resource": u.get("monitoredResource"),
        "host": ((u.get("monitoredResource") or {}).get("labels") or {}).get("host"),
        "path": http.get("path"),
        "port": http.get("port"),
        "use_ssl": http.get("useSsl", False),
        "request_method": http.get("requestMethod"),
        "tcp_port": (u.get("tcpCheck") or {}).get("port"),
        "period": u.get("period"),
        "timeout": u.get("timeout"),
        "content_matchers": u.get("contentMatchers", []),
        "selected_regions": u.get("selectedRegions", []),
        "is_internal": u.get("isInternal", False),
    }


def _mon_group(g: dict) -> dict:
    return {
        "name": g.get("name"),
        "display_name": g.get("displayName"),
        "parent_name": g.get("parentName"),
        "filter": g.get("filter"),
        "is_cluster": g.get("isCluster", False),
    }


def _gke_node_config(params: dict) -> dict:
    config = {}
    if params.get("machine_type"):
        config["machineType"] = params["machine_type"]
    if params.get("disk_size_gb"):
        config["diskSizeGb"] = int(params["disk_size_gb"])
    if params.get("spot"):
        config["spot"] = True
    if params.get("service_account_email"):
        config["serviceAccount"] = params["service_account_email"]
    return config


def _gke_operation(o: dict) -> dict:
    return {
        "name": o.get("name"),
        "operation_type": o.get("operationType"),
        "status": o.get("status"),
        "target_link": o.get("targetLink"),
        "location": o.get("location"),
        "start_time": o.get("startTime"),
        "end_time": o.get("endTime"),
        "error": o.get("error"),
    }


def _sql_settings(params: dict) -> dict:
    settings = {}
    for src, dst in (
        ("availability_type", "availabilityType"),
        ("activation_policy", "activationPolicy"),
        ("edition", "edition"),
    ):
        if params.get(src):
            settings[dst] = params[src]
    if params.get("disk_size_gb"):
        settings["dataDiskSizeGb"] = str(int(params["disk_size_gb"]))
    if params.get("deletion_protection") is not None:
        settings["deletionProtectionEnabled"] = bool(params["deletion_protection"])
    if params.get("backups_enabled") is not None:
        settings["backupConfiguration"] = {"enabled": bool(params["backups_enabled"])}
    if params.get("labels") is not None:
        settings["userLabels"] = params["labels"]
    return settings


def _sql_operation(o: dict) -> dict:
    return {
        "name": o.get("name"),
        "operation_type": o.get("operationType"),
        "status": o.get("status"),
        "target_id": o.get("targetId"),
        "insert_time": o.get("insertTime"),
        "start_time": o.get("startTime"),
        "end_time": o.get("endTime"),
        "error": o.get("error"),
    }


def _cb_step(step: dict) -> dict:
    if not isinstance(step, dict) or not step.get("name"):
        raise ExecutionError(BAD_REQUEST, "each step needs a builder image name")
    out = {"name": step["name"]}
    for key in ("args", "env", "dir", "entrypoint", "id", "waitFor", "script"):
        if step.get(key) is not None:
            out[key] = step[key]
    return out


def _cb_trigger_body(params: dict, require_source: bool) -> dict:
    body = {}
    for src, dst in (
        ("description", "description"),
        ("filename", "filename"),
        ("disabled", "disabled"),
        ("substitutions", "substitutions"),
        ("service_account_email", "serviceAccount"),
    ):
        if params.get(src) is not None:
            body[dst] = params[src]
    if params.get("branch_pattern") and params.get("tag_pattern"):
        raise ExecutionError(BAD_REQUEST, "set branch_pattern or tag_pattern, not both")
    github = {}
    if params.get("github_owner"):
        github["owner"] = params["github_owner"]
    if params.get("github_repo"):
        github["name"] = params["github_repo"]
    if params.get("branch_pattern"):
        github["push"] = {"branch": params["branch_pattern"]}
    if params.get("tag_pattern"):
        github["push"] = {"tag": params["tag_pattern"]}
    if require_source:
        if not github.get("owner") or not github.get("name") or "push" not in github:
            raise ExecutionError(
                BAD_REQUEST,
                "github_owner, github_repo and branch_pattern or tag_pattern are required",
            )
        body.setdefault("filename", "cloudbuild.yaml")
    if github:
        body["github"] = github
    return body


def _cb_trigger(t: dict) -> dict:
    # Trigger substitutions and webhook secrets are left out.
    return {
        "id": t.get("id"),
        "name": t.get("name"),
        "description": t.get("description"),
        "disabled": t.get("disabled", False),
        "filename": t.get("filename"),
        "github": t.get("github"),
        "trigger_template": t.get("triggerTemplate"),
        "service_account": t.get("serviceAccount"),
        "included_files": t.get("includedFiles", []),
        "ignored_files": t.get("ignoredFiles", []),
        "tags": t.get("tags", []),
        "create_time": t.get("createTime"),
    }


def _ar_id(value, field: str) -> str:
    """Encode an Artifact Registry ID whose own slashes travel as %2F."""
    if not value:
        raise ExecutionError(BAD_REQUEST, f"{field} is required")
    text = str(value)
    _same_project(text, field)
    marker = {
        "package": "/packages/",
        "version": "/versions/",
        "tag": "/tags/",
        "file": "/files/",
    }[field]
    if marker in text:
        text = text.rsplit(marker, 1)[1]
    text = urllib.parse.unquote(text)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{field} is invalid")
    return urllib.parse.quote(text, safe="@:")


def _ar_package(p: dict) -> dict:
    return {
        "name": p.get("name"),
        "display_name": p.get("displayName"),
        "create_time": p.get("createTime"),
        "update_time": p.get("updateTime"),
    }


def _ar_version(v: dict) -> dict:
    return {
        "name": v.get("name"),
        "description": v.get("description"),
        "related_tags": [t.get("name") for t in v.get("relatedTags", [])],
        "create_time": v.get("createTime"),
        "update_time": v.get("updateTime"),
    }


def _ar_repository(r: dict) -> dict:
    return {
        "name": r.get("name"),
        "format": r.get("format"),
        "mode": r.get("mode"),
        "description": r.get("description"),
        "size_bytes": _int(r.get("sizeBytes")),
        "labels": r.get("labels", {}),
        "immutable_tags": bool((r.get("dockerConfig") or {}).get("immutableTags")),
        "cleanup_policies": r.get("cleanupPolicies", {}),
        "create_time": r.get("createTime"),
        "update_time": r.get("updateTime"),
    }


def _iam_policy(data: dict) -> dict:
    return {
        "bindings": data.get("bindings", []),
        "etag": data.get("etag"),
        "version": data.get("version"),
    }


def _snake(key: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def _fields(data: dict, *keys: str) -> dict:
    return {_snake(k): data.get(k) for k in keys}


def _run_worker_pool(w: dict) -> dict:
    return {
        **_fields(
            w,
            "name",
            "uid",
            "creator",
            "launchStage",
            "latestReadyRevision",
            "latestCreatedRevision",
            "reconciling",
            "createTime",
            "updateTime",
            "deleteTime",
        ),
        "labels": w.get("labels", {}),
        "manual_instance_count": (w.get("scaling") or {}).get("manualInstanceCount"),
        "images": _run_images(w.get("template") or {}),
        "terminal_condition": w.get("terminalCondition"),
    }


def _ar_file(f: dict) -> dict:
    return {
        **_fields(f, "name", "owner", "createTime", "updateTime", "fetchTime"),
        "size_bytes": _int(f.get("sizeBytes")),
        "hashes": [
            {"type": h.get("type"), "value": h.get("value")}
            for h in f.get("hashes", [])
        ],
    }


def _bq_routine_body(params: dict) -> dict:
    body = {}
    if params.get("definition_body"):
        body["definitionBody"] = params["definition_body"]
    if params.get("description") is not None:
        body["description"] = params["description"]
    if params.get("arguments") is not None:
        body["arguments"] = [
            {"name": a["name"], "dataType": {"typeKind": a["type"]}}
            for a in params["arguments"]
        ]
    if params.get("return_type"):
        body["returnType"] = {"typeKind": params["return_type"]}
    return body


def _bq_row_policy(p: dict) -> dict:
    ref = p.get("rowAccessPolicyReference") or {}
    return {
        "policy_id": ref.get("policyId"),
        "table_id": ref.get("tableId"),
        "filter_predicate": p.get("filterPredicate"),
        "grantees": p.get("grantees", []),
        "creation_time": p.get("creationTime"),
        "last_modified_time": p.get("lastModifiedTime"),
    }


def _bq_transfer_body(params: dict) -> tuple:
    body, mask = {}, []
    for src, dst, field in (
        ("display_name", "displayName", "display_name"),
        ("destination_dataset_id", "destinationDatasetId", "destination_dataset_id"),
        ("params", "params", "params"),
        ("schedule", "schedule", "schedule"),
        ("disabled", "disabled", "disabled"),
    ):
        if params.get(src) is not None:
            body[dst] = params[src]
            mask.append(field)
    return body, mask


_TRANSFER_SECRET_HINTS = ("secret", "password", "token")


def _bq_transfer_config(c: dict) -> dict:
    # params can hold source credentials such as secret_access_key
    source_params = {
        k: v
        for k, v in (c.get("params") or {}).items()
        if not any(hint in k.lower() for hint in _TRANSFER_SECRET_HINTS)
    }
    return {
        **_fields(
            c,
            "name",
            "displayName",
            "dataSourceId",
            "destinationDatasetId",
            "schedule",
            "state",
            "disabled",
            "updateTime",
            "nextRunTime",
        ),
        "owner_email": (c.get("ownerInfo") or {}).get("email"),
        "params": source_params,
    }


def _bq_transfer_run(r: dict) -> dict:
    return {
        **_fields(
            r,
            "name",
            "state",
            "runTime",
            "scheduleTime",
            "startTime",
            "endTime",
            "dataSourceId",
        ),
        "error": (r.get("errorStatus") or {}).get("message"),
    }


def _compute_image(i: dict) -> dict:
    return {
        **_fields(
            i, "name", "family", "status", "architecture", "description", "selfLink"
        ),
        "disk_size_gb": _int(i.get("diskSizeGb")),
        "archive_size_bytes": _int(i.get("archiveSizeBytes")),
        "source_disk": i.get("sourceDisk"),
        "labels": i.get("labels", {}),
        "deprecated": i.get("deprecated"),
        "creation_timestamp": i.get("creationTimestamp"),
    }


def _url_map(u: dict) -> dict:
    return {
        **_fields(u, "name", "description", "defaultService", "selfLink"),
        "host_rules": u.get("hostRules", []),
        "creation_timestamp": u.get("creationTimestamp"),
    }


def _log_view(v: dict) -> dict:
    return _fields(v, "name", "description", "filter", "createTime", "updateTime")


def _log_view(v: dict) -> dict:
    return _fields(v, "name", "description", "filter", "createTime", "updateTime")


def _log_link(link: dict) -> dict:
    return {
        **_fields(link, "name", "description", "lifecycleState", "createTime"),
        "dataset": (link.get("bigqueryDataset") or {}).get("datasetId"),
    }


def _log_settings(s: dict) -> dict:
    return _fields(
        s,
        "name",
        "storageLocation",
        "disableDefaultSink",
        "kmsKeyName",
        "kmsServiceAccountId",
        "loggingServiceAccountId",
    )


def _wif_body(params: dict) -> tuple:
    body, mask = {}, []
    for src, dst, field in (
        ("display_name", "displayName", "display_name"),
        ("description", "description", "description"),
        ("disabled", "disabled", "disabled"),
    ):
        if params.get(src) is not None:
            body[dst] = params[src]
            mask.append(field)
    return body, mask


def _wif_pool(p: dict) -> dict:
    return _fields(
        p, "name", "displayName", "description", "state", "disabled", "expireTime"
    )


def _wif_provider(p: dict) -> dict:
    oidc = p.get("oidc") or {}
    return {
        **_fields(p, "name", "displayName", "description", "state", "disabled"),
        "attribute_mapping": p.get("attributeMapping", {}),
        "attribute_condition": p.get("attributeCondition"),
        "issuer_uri": oidc.get("issuerUri"),
        "allowed_audiences": oidc.get("allowedAudiences", []),
        "aws_account_id": (p.get("aws") or {}).get("accountId"),
    }


def _deny_rule(rule: dict) -> dict:
    out = {
        "deniedPrincipals": list(rule.get("denied_principals") or []),
        "deniedPermissions": list(rule.get("denied_permissions") or []),
    }
    if not out["deniedPrincipals"] or not out["deniedPermissions"]:
        raise ExecutionError(
            BAD_REQUEST, "each rule needs denied_principals and denied_permissions"
        )
    if rule.get("exception_principals"):
        out["exceptionPrincipals"] = list(rule["exception_principals"])
    return {"denyRule": out}


def _deny_policy(p: dict) -> dict:
    return {
        **_fields(p, "name", "uid", "displayName", "etag", "createTime", "updateTime"),
        "rules": [r.get("denyRule", {}) for r in p.get("rules", [])],
    }


_MON_SERVICE_KINDS = (
    "custom",
    "appEngine",
    "cloudEndpoints",
    "clusterIstio",
    "meshIstio",
    "istioCanonicalService",
    "cloudRun",
    "gkeNamespace",
    "gkeWorkload",
    "gkeService",
    "basicService",
)


def _mon_service(svc: dict) -> dict:
    kind = next((k for k in _MON_SERVICE_KINDS if k in svc), None)
    return {
        **_fields(svc, "name", "displayName"),
        "kind": kind,
        "user_labels": svc.get("userLabels", {}),
    }


def _mon_slo(slo: dict) -> dict:
    return {
        **_fields(
            slo, "name", "displayName", "goal", "rollingPeriod", "calendarPeriod"
        ),
        "indicator": slo.get("serviceLevelIndicator"),
    }


def _mon_snooze(snooze: dict) -> dict:
    interval = snooze.get("interval") or {}
    return {
        **_fields(snooze, "name", "displayName"),
        "alert_policies": (snooze.get("criteria") or {}).get("policies", []),
        "start_time": interval.get("startTime"),
        "end_time": interval.get("endTime"),
    }


def _cb_worker_pool(p: dict) -> dict:
    config = p.get("privatePoolV1Config") or {}
    worker = config.get("workerConfig") or {}
    network = config.get("networkConfig") or {}
    return {
        **_fields(p, "name", "displayName", "state", "createTime", "updateTime"),
        "machine_type": worker.get("machineType"),
        "disk_size_gb": _int(worker.get("diskSizeGb")),
        "peered_network": network.get("peeredNetwork"),
        "egress": network.get("egressOption"),
    }


_CB_HOSTS = (
    "githubConfig",
    "githubEnterpriseConfig",
    "gitlabConfig",
    "bitbucketDataCenterConfig",
    "bitbucketCloudConfig",
)


def _cb_connection(c: dict) -> dict:
    # host configs point at token and webhook secret versions; keep only the host
    host = next((k for k in _CB_HOSTS if k in c), None)
    state = c.get("installationState") or {}
    return {
        **_fields(c, "name", "disabled", "reconciling", "createTime", "updateTime"),
        "host": host[: -len("Config")] if host else None,
        "installation_stage": state.get("stage"),
        "installation_message": state.get("message"),
        "action_uri": state.get("actionUri"),
    }


def _dns_networks(project: str, networks: list) -> list:
    return [
        {
            "networkUrl": "https://www.googleapis.com/compute/v1/projects/"
            f"{project}/global/networks/{_seg(n, 'networks')}"
        }
        for n in networks
    ]


def _dns_operation(o: dict) -> dict:
    return _fields(o, "id", "status", "type", "startTime")


def _dns_policy(p: dict) -> dict:
    alt = (p.get("alternativeNameServerConfig") or {}).get("targetNameServers", [])
    return {
        **_fields(
            p, "id", "name", "description", "enableInboundForwarding", "enableLogging"
        ),
        "networks": [n.get("networkUrl") for n in p.get("networks", [])],
        "alternative_name_servers": [n.get("ipv4Address") for n in alt],
    }


def _dns_response_policy(p: dict) -> dict:
    return {
        **_fields(p, "id", "responsePolicyName", "description"),
        "networks": [n.get("networkUrl") for n in p.get("networks", [])],
        "labels": p.get("labels", {}),
    }


def _dns_rp_rule(r: dict) -> dict:
    return {
        **_fields(r, "ruleName", "dnsName", "behavior"),
        "records": [
            _dns_rrset(x) for x in (r.get("localData") or {}).get("localDatas", [])
        ],
    }


def _kms_rotation(params: dict) -> dict:
    if not params.get("rotation_period_days"):
        return {}
    seconds = int(params["rotation_period_days"]) * 86400
    start = datetime.now(timezone.utc).timestamp() + seconds
    return {
        "rotationPeriod": f"{seconds}s",
        "nextRotationTime": datetime.fromtimestamp(start, timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
    }


def _kms_version(v: dict) -> dict:
    return _fields(
        v,
        "name",
        "state",
        "algorithm",
        "protectionLevel",
        "createTime",
        "destroyTime",
        "destroyEventTime",
    )


def _kms_key(key: dict) -> dict:
    template = key.get("versionTemplate") or {}
    return {
        **_fields(
            key, "name", "purpose", "createTime", "rotationPeriod", "nextRotationTime"
        ),
        "algorithm": template.get("algorithm"),
        "protection_level": template.get("protectionLevel"),
        "primary": _kms_version(key["primary"]) if key.get("primary") else None,
        "labels": key.get("labels", {}),
    }


def _tasks_queue_body(params: dict) -> tuple:
    body, mask = {}, []
    limits = {}
    if params.get("max_dispatches_per_second"):
        limits["maxDispatchesPerSecond"] = float(params["max_dispatches_per_second"])
        mask.append("rateLimits.maxDispatchesPerSecond")
    if params.get("max_concurrent_dispatches"):
        limits["maxConcurrentDispatches"] = int(params["max_concurrent_dispatches"])
        mask.append("rateLimits.maxConcurrentDispatches")
    if limits:
        body["rateLimits"] = limits
    if params.get("max_attempts") is not None:
        body["retryConfig"] = {"maxAttempts": int(params["max_attempts"])}
        mask.append("retryConfig.maxAttempts")
    return body, mask


def _tasks_queue(q: dict) -> dict:
    return {
        **_fields(q, "name", "state", "purgeTime"),
        "rate_limits": q.get("rateLimits", {}),
        "retry_config": q.get("retryConfig", {}),
    }


def _tasks_task(task: dict) -> dict:
    # headers can carry Authorization values, so only the target is returned
    request = task.get("httpRequest") or {}
    return {
        **_fields(
            task,
            "name",
            "scheduleTime",
            "createTime",
            "dispatchCount",
            "responseCount",
            "view",
        ),
        "url": request.get("url"),
        "http_method": request.get("httpMethod"),
        "last_attempt": task.get("lastAttempt"),
    }


def _wf_body(params: dict) -> tuple:
    body, mask = {}, []
    for src, dst in (
        ("source_contents", "sourceContents"),
        ("description", "description"),
        ("service_account_email", "serviceAccount"),
        ("labels", "labels"),
    ):
        if params.get(src) is not None:
            body[dst] = params[src]
            mask.append(dst)
    return body, mask


def _wf_workflow(w: dict) -> dict:
    # userEnvVars can hold configuration secrets, so they are left out
    return {
        **_fields(
            w,
            "name",
            "description",
            "state",
            "revisionId",
            "serviceAccount",
            "createTime",
            "updateTime",
            "revisionCreateTime",
        ),
        "labels": w.get("labels", {}),
    }


def _wf_execution(e: dict) -> dict:
    return {
        **_fields(
            e,
            "name",
            "state",
            "argument",
            "result",
            "startTime",
            "endTime",
            "duration",
            "workflowRevisionId",
        ),
        "error": (e.get("error") or {}).get("payload"),
    }


def _err_msg(resp, fallback: str) -> str:
    try:
        body = resp.json()
        err = body.get("error", {})
        return err.get("message") or fallback
    except Exception:
        return fallback


def _qs(value: str) -> str:
    """URL-encode an object name for inclusion in a path segment."""
    if value in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid object name: {value!r}")
    return urllib.parse.quote(value, safe="")


def _same_project(value, field: str) -> None:
    """Reject a full resource name that belongs to another project ID.

    Callers keep only the name's last segment and rebuild the path with the
    call's own project, so a foreign name would hit a different resource.
    Project numbers are let through: several APIs return them in names and
    they can't be compared with a project ID offline.
    """
    owner = _NAME_PROJECT.search(str(value))
    project = _CALL_PROJECT.get()
    if owner and project and not owner.group(1).isdigit() and owner.group(1) != project:
        raise ExecutionError(
            BAD_REQUEST,
            f"{field} is in project {owner.group(1)}, not {project}; "
            "set project_id to that project or pass the short ID",
        )


def _seg(value, field: str) -> str:
    """Return a single safe path segment from an ID or a full resource name."""
    if value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"{field} is required")
    _same_project(value, field)
    leaf = str(value).rsplit("/", 1)[-1]
    if leaf in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{field} is invalid")
    return urllib.parse.quote(leaf, safe="@")


def _vpc_ref(value, field: str, pattern: re.Pattern, local_base: str) -> str:
    """Keep a full network name as given so a Shared VPC host project works."""
    full = pattern.match(str(value))
    if full:
        return full.group(1)
    if "/" in str(value):
        raise ExecutionError(BAD_REQUEST, f"{field} is not a valid {field} name")
    return f"{local_base}/{_seg(value, field)}"


def _page(params: dict, limit: int = 1000, size_key: str = "pageSize") -> dict:
    query = {}
    if params.get("page_size"):
        query[size_key] = min(int(params["page_size"]), limit)
    if params.get("page_token"):
        query["pageToken"] = params["page_token"]
    if params.get("filter"):
        query["filter"] = params["filter"]
    return query


def _lro(data: dict) -> dict:
    return {
        "status": "accepted",
        "operation": data.get("name"),
        "done": bool(data.get("done", False)),
        "error": data.get("error"),
    }


def _compute_op(data: dict) -> dict:
    return {
        "status": "accepted",
        "operation": data.get("name"),
        "operation_status": data.get("status"),
    }
