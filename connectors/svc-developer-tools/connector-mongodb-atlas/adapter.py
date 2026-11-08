"""MongoDB Atlas (Admin API v2) provider adapter -- pure business logic.

Capability map:
    Orgs:          list_organizations, get_organization, create_organization,
                   update_organization, delete_organization,
                   list_organization_projects, get/update_organization_settings
    Projects:      list_projects, get_project, get_project_by_name,
                   create_project, update_project, delete_project,
                   list/get/set/delete_project_limit(s), get_project_ip_addresses,
                   list_mongodb_versions
    Cloud users:   list/get/create/update/remove_org_user, add/remove_org_user_role,
                   list/get/add/remove_project_user, add/remove_project_user_role,
                   list/add/remove_team_user(s)
    Teams:         list/get/create/rename/delete_team, get_team_by_name,
                   list/get_project_team(s), add_project_teams,
                   update_project_team_roles, remove_project_team
    Clusters:      list_clusters, list_all_clusters, get_cluster, create_cluster,
                   update_cluster, delete_cluster, pause_cluster, resume_cluster,
                   get_cluster_status, get/update_cluster_advanced_config,
                   restart_cluster_primaries, upgrade_shared_cluster,
                   pin/unpin_feature_compatibility_version,
                   grant/revoke_mongodb_employee_access, create_rolling_index,
                   load_sample_dataset, get_sample_dataset_load,
                   start/get/end_outage_simulation, list_cloud_provider_regions,
                   get/set_aws_custom_dns
    Flex:          list/get/create/update/delete/upgrade_flex_cluster(s)
    DB access:     list/get/create/update/delete_database_user(s),
                   list/get/create/update/delete_custom_db_role(s)
    IP access:     list_ip_access_list, add_ip_access_entry, get_ip_access_entry,
                   get_ip_access_entry_status, remove_ip_access_entry
    Backups:       list_backups, take_snapshot, restore_snapshot
    Alerts:        list_alerts, get_alert, acknowledge_alert, list_alerts_for_config,
                   list/get/create/update/toggle/delete_alert_config(s),
                   list_alert_configs_for_alert, list_alert_matcher_field_names
    Events:        list/get_project_event(s), list/get_org_event(s), list_event_types
    Search:        list_search_indexes, list_cluster_search_indexes,
                   create/get/update/delete_search_index, *_search_index_by_name,
                   get/create/update/delete_search_deployment
    Billing:       get_org_invoices, get_invoice, list_pending_invoices,
                   search_invoice_line_items, create_cost_explorer_query,
                   get_cost_explorer_usage, list_skus, get_sku
    Platform:      get_system_status, list_control_plane_ip_addresses
    Cloud backup:  snapshots (get/update/delete, sharded, contents), restore and
                   collection restore jobs, export buckets and jobs, schedule,
                   compliance policy, object storage private endpoints
    Flex backup:   list/get/download_flex_snapshot(s), flex restore jobs
    Monitoring:    processes, process/database/disk measurements, Atlas Search
                   metrics, access history, activity feed links,
                   download_cluster_log
    Performance:   collection level metrics and pinning, Performance Advisor,
                   managed slow ms, query shapes and insights
    Cluster ops:   adaptive settings, overload simulations, global writes,
                   online archives
    Federation:    federated databases, query limits, private endpoints
    Network:       peering containers and connections, private endpoint
                   services and endpoints, regionalized mode
    Security:      auditing, cloud provider access roles, encryption at rest
                   and its private endpoints, LDAP and X.509 settings
    Integrations:  third-party, push based log export (project and org),
                   metric export
    Settings:      maintenance window, org maintenance and delegation
                   settings, project settings, migrate_project
    Migration:     live migration validate/create/get/cutover,
                   delete_migration_link_token
    Billing extra: invoice reports, associated invoices, get_invoice_csv
    Policies:      resource policies and non compliant resources
    Rate limits:   list/get_rate_limit(s)
    Access keys:   org and project API keys and access lists, org and
                   project service accounts, secrets and access lists
    Streams:       stream workspaces, connections, failover connections,
                   processors and start/stop, Private Link, VPC peering,
                   workspace private endpoints, account details
    Fed. auth:     org federation settings, connected org configs, role
                   mappings, identity providers and SAML metadata
    MCP:           project and org remote MCP configurations and secrets
    AI models:     project and org AI model API keys and rate limits
    Identity:      get_authenticated_user (verify)

Notes:
    - Auth is HTTP Digest (RFC 7616) with public/private key pair via
      ``requests.auth.HTTPDigestAuth``. Atlas signs a WWW-Authenticate /
      Authorization challenge on every request.
    - Every call pins Accept to ``application/vnd.atlas.<version>+json`` via
      ``version=``, using a resource version the endpoint publishes. Atlas
      returns 406 for a version the endpoint does not publish and 410 once a
      version passes its sunset date. Cluster writes use 2024-10-23 because
      2024-08-05 sunsets on 2027-03-01 for those endpoints.
    - Snapshot download links (restore job deliveryUrl and Flex snapshotUrl)
      are bearer URLs to a full data dump, so every restore and download
      response drops them. download_flex_snapshot only starts the download
      job; the link is fetched from the Atlas UI.
    - download_cluster_log and get_invoice_csv return text, gunzipped when
      needed, keeping only the last 1 MB and starting on a whole line.
    - Not covered on purpose: creating a live migration link token and an
      X.509 user certificate (the response is only the secret or private
      key); endpoints that publish only the preview media type (SQL
      interface, private endpoint connection strings, default project
      limits, standby links, auto embedding, sandbox configs); online
      archive, data federation and stream log archives; deprecated
      operations; the unauthenticated ephemeral cluster endpoints.
    - Pagination is ``?pageNum=&itemsPerPage=`` (max 500).
    - Group == project in Atlas legacy terminology; endpoints use ``/groups``.
    - The shared HTTPClient already handles 401/403→INVALID_TOKEN, 404→
      NOT_FOUND, 429→RATE_LIMITED+retry, 5xx→UPSTREAM_ERROR+retry,
      Retry-After honoring.
"""

import zlib
from typing import Any, Callable, Optional
from urllib.parse import quote

from requests.auth import HTTPDigestAuth

from clawband_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://cloud.mongodb.com/api/atlas/v2"
ATLAS_ACCEPT = "application/vnd.atlas.2024-08-05+json"

V_2023 = "2023-01-01"
V_2023_02 = "2023-02-01"
V_2023_10 = "2023-10-01"
V_2023_11 = "2023-11-15"
V_2024_05 = "2024-05-30"
V_2024_08 = "2024-08-05"
V_2024_10 = "2024-10-23"
V_FLEX = "2024-11-13"
V_USERS = "2025-02-19"
V_2025_03 = "2025-03-12"

DOWNLOAD_MAX_BYTES = 1_000_000


class MongoDBAtlasAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE,
            session=session,
            default_headers={
                "Accept": ATLAS_ACCEPT,
                "Content-Type": "application/json",
            },
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "mongodb_atlas.list_organizations": self._list_organizations,
            "mongodb_atlas.list_projects": self._list_projects,
            "mongodb_atlas.get_project": self._get_project,
            "mongodb_atlas.create_project": self._create_project,
            "mongodb_atlas.list_clusters": self._list_clusters,
            "mongodb_atlas.get_cluster": self._get_cluster,
            "mongodb_atlas.create_cluster": self._create_cluster,
            "mongodb_atlas.update_cluster": self._update_cluster,
            "mongodb_atlas.delete_cluster": self._delete_cluster,
            "mongodb_atlas.pause_cluster": self._pause_cluster,
            "mongodb_atlas.resume_cluster": self._resume_cluster,
            "mongodb_atlas.list_database_users": self._list_database_users,
            "mongodb_atlas.create_database_user": self._create_database_user,
            "mongodb_atlas.update_database_user": self._update_database_user,
            "mongodb_atlas.delete_database_user": self._delete_database_user,
            "mongodb_atlas.list_ip_access_list": self._list_ip_access_list,
            "mongodb_atlas.add_ip_access_entry": self._add_ip_access_entry,
            "mongodb_atlas.remove_ip_access_entry": self._remove_ip_access_entry,
            "mongodb_atlas.list_backups": self._list_backups,
            "mongodb_atlas.take_snapshot": self._take_snapshot,
            "mongodb_atlas.restore_snapshot": self._restore_snapshot,
            "mongodb_atlas.list_alerts": self._list_alerts,
            "mongodb_atlas.acknowledge_alert": self._acknowledge_alert,
            "mongodb_atlas.list_search_indexes": self._list_search_indexes,
            "mongodb_atlas.create_search_index": self._create_search_index,
            "mongodb_atlas.delete_search_index": self._delete_search_index,
            "mongodb_atlas.get_org_invoices": self._get_org_invoices,
            "mongodb_atlas.get_authenticated_user": self._get_authenticated_user,
            "mongodb_atlas.get_organization": self._get_organization,
            "mongodb_atlas.create_organization": self._create_organization,
            "mongodb_atlas.update_organization": self._update_organization,
            "mongodb_atlas.delete_organization": self._delete_organization,
            "mongodb_atlas.list_organization_projects": self._list_organization_projects,
            "mongodb_atlas.get_organization_settings": self._get_organization_settings,
            "mongodb_atlas.update_organization_settings": self._update_organization_settings,
            "mongodb_atlas.update_project": self._update_project,
            "mongodb_atlas.delete_project": self._delete_project,
            "mongodb_atlas.get_project_by_name": self._get_project_by_name,
            "mongodb_atlas.list_project_limits": self._list_project_limits,
            "mongodb_atlas.get_project_limit": self._get_project_limit,
            "mongodb_atlas.set_project_limit": self._set_project_limit,
            "mongodb_atlas.delete_project_limit": self._delete_project_limit,
            "mongodb_atlas.get_project_ip_addresses": self._get_project_ip_addresses,
            "mongodb_atlas.list_mongodb_versions": self._list_mongodb_versions,
            "mongodb_atlas.list_org_users": self._list_org_users,
            "mongodb_atlas.get_org_user": self._get_org_user,
            "mongodb_atlas.create_org_user": self._create_org_user,
            "mongodb_atlas.update_org_user": self._update_org_user,
            "mongodb_atlas.remove_org_user": self._remove_org_user,
            "mongodb_atlas.add_org_user_role": self._add_org_user_role,
            "mongodb_atlas.remove_org_user_role": self._remove_org_user_role,
            "mongodb_atlas.list_project_users": self._list_project_users,
            "mongodb_atlas.get_project_user": self._get_project_user,
            "mongodb_atlas.add_project_user": self._add_project_user,
            "mongodb_atlas.remove_project_user": self._remove_project_user,
            "mongodb_atlas.add_project_user_role": self._add_project_user_role,
            "mongodb_atlas.remove_project_user_role": self._remove_project_user_role,
            "mongodb_atlas.list_team_users": self._list_team_users,
            "mongodb_atlas.add_team_user": self._add_team_user,
            "mongodb_atlas.remove_team_user": self._remove_team_user,
            "mongodb_atlas.list_teams": self._list_teams,
            "mongodb_atlas.get_team": self._get_team,
            "mongodb_atlas.get_team_by_name": self._get_team_by_name,
            "mongodb_atlas.create_team": self._create_team,
            "mongodb_atlas.rename_team": self._rename_team,
            "mongodb_atlas.delete_team": self._delete_team,
            "mongodb_atlas.list_project_teams": self._list_project_teams,
            "mongodb_atlas.get_project_team": self._get_project_team,
            "mongodb_atlas.add_project_teams": self._add_project_teams,
            "mongodb_atlas.update_project_team_roles": self._update_project_team_roles,
            "mongodb_atlas.remove_project_team": self._remove_project_team,
            "mongodb_atlas.get_database_user": self._get_database_user,
            "mongodb_atlas.list_custom_db_roles": self._list_custom_db_roles,
            "mongodb_atlas.get_custom_db_role": self._get_custom_db_role,
            "mongodb_atlas.create_custom_db_role": self._create_custom_db_role,
            "mongodb_atlas.update_custom_db_role": self._update_custom_db_role,
            "mongodb_atlas.delete_custom_db_role": self._delete_custom_db_role,
            "mongodb_atlas.get_ip_access_entry": self._get_ip_access_entry,
            "mongodb_atlas.get_ip_access_entry_status": self._get_ip_access_entry_status,
            "mongodb_atlas.get_alert": self._get_alert,
            "mongodb_atlas.list_alerts_for_config": self._list_alerts_for_config,
            "mongodb_atlas.list_alert_configs": self._list_alert_configs,
            "mongodb_atlas.get_alert_config": self._get_alert_config,
            "mongodb_atlas.create_alert_config": self._create_alert_config,
            "mongodb_atlas.update_alert_config": self._update_alert_config,
            "mongodb_atlas.toggle_alert_config": self._toggle_alert_config,
            "mongodb_atlas.delete_alert_config": self._delete_alert_config,
            "mongodb_atlas.list_alert_configs_for_alert": self._list_alert_configs_for_alert,
            "mongodb_atlas.list_alert_matcher_field_names": self._list_alert_matcher_field_names,
            "mongodb_atlas.list_project_events": self._list_project_events,
            "mongodb_atlas.get_project_event": self._get_project_event,
            "mongodb_atlas.list_org_events": self._list_org_events,
            "mongodb_atlas.get_org_event": self._get_org_event,
            "mongodb_atlas.list_event_types": self._list_event_types,
            "mongodb_atlas.list_all_clusters": self._list_all_clusters,
            "mongodb_atlas.list_cloud_provider_regions": self._list_cloud_provider_regions,
            "mongodb_atlas.get_cluster_status": self._get_cluster_status,
            "mongodb_atlas.get_cluster_advanced_config": self._get_cluster_advanced_config,
            "mongodb_atlas.update_cluster_advanced_config": self._update_cluster_advanced_config,
            "mongodb_atlas.restart_cluster_primaries": self._restart_cluster_primaries,
            "mongodb_atlas.upgrade_shared_cluster": self._upgrade_shared_cluster,
            "mongodb_atlas.pin_feature_compatibility_version": self._pin_feature_compatibility_version,
            "mongodb_atlas.unpin_feature_compatibility_version": self._unpin_feature_compatibility_version,
            "mongodb_atlas.grant_mongodb_employee_access": self._grant_mongodb_employee_access,
            "mongodb_atlas.revoke_mongodb_employee_access": self._revoke_mongodb_employee_access,
            "mongodb_atlas.load_sample_dataset": self._load_sample_dataset,
            "mongodb_atlas.get_sample_dataset_load": self._get_sample_dataset_load,
            "mongodb_atlas.create_rolling_index": self._create_rolling_index,
            "mongodb_atlas.start_outage_simulation": self._start_outage_simulation,
            "mongodb_atlas.get_outage_simulation": self._get_outage_simulation,
            "mongodb_atlas.end_outage_simulation": self._end_outage_simulation,
            "mongodb_atlas.get_aws_custom_dns": self._get_aws_custom_dns,
            "mongodb_atlas.set_aws_custom_dns": self._set_aws_custom_dns,
            "mongodb_atlas.list_flex_clusters": self._list_flex_clusters,
            "mongodb_atlas.get_flex_cluster": self._get_flex_cluster,
            "mongodb_atlas.create_flex_cluster": self._create_flex_cluster,
            "mongodb_atlas.update_flex_cluster": self._update_flex_cluster,
            "mongodb_atlas.delete_flex_cluster": self._delete_flex_cluster,
            "mongodb_atlas.upgrade_flex_cluster": self._upgrade_flex_cluster,
            "mongodb_atlas.list_cluster_search_indexes": self._list_cluster_search_indexes,
            "mongodb_atlas.get_search_index": self._get_search_index,
            "mongodb_atlas.update_search_index": self._update_search_index,
            "mongodb_atlas.get_search_index_by_name": self._get_search_index_by_name,
            "mongodb_atlas.update_search_index_by_name": self._update_search_index_by_name,
            "mongodb_atlas.delete_search_index_by_name": self._delete_search_index_by_name,
            "mongodb_atlas.get_search_deployment": self._get_search_deployment,
            "mongodb_atlas.create_search_deployment": self._create_search_deployment,
            "mongodb_atlas.update_search_deployment": self._update_search_deployment,
            "mongodb_atlas.delete_search_deployment": self._delete_search_deployment,
            "mongodb_atlas.get_invoice": self._get_invoice,
            "mongodb_atlas.get_invoice_csv": self._get_invoice_csv,
            "mongodb_atlas.list_pending_invoices": self._list_pending_invoices,
            "mongodb_atlas.search_invoice_line_items": self._search_invoice_line_items,
            "mongodb_atlas.create_cost_explorer_query": self._create_cost_explorer_query,
            "mongodb_atlas.get_cost_explorer_usage": self._get_cost_explorer_usage,
            "mongodb_atlas.list_skus": self._list_skus,
            "mongodb_atlas.get_sku": self._get_sku,
            "mongodb_atlas.get_system_status": self._get_system_status,
            "mongodb_atlas.list_control_plane_ip_addresses": self._list_control_plane_ip_addresses,
            "mongodb_atlas.list_backup_private_endpoints": self._list_backup_private_endpoints,
            "mongodb_atlas.create_backup_private_endpoint": self._create_backup_private_endpoint,
            "mongodb_atlas.get_backup_private_endpoint": self._get_backup_private_endpoint,
            "mongodb_atlas.delete_backup_private_endpoint": self._delete_backup_private_endpoint,
            "mongodb_atlas.list_backup_export_buckets": self._list_backup_export_buckets,
            "mongodb_atlas.create_backup_export_bucket": self._create_backup_export_bucket,
            "mongodb_atlas.get_backup_export_bucket": self._get_backup_export_bucket,
            "mongodb_atlas.update_backup_export_bucket": self._update_backup_export_bucket,
            "mongodb_atlas.delete_backup_export_bucket": self._delete_backup_export_bucket,
            "mongodb_atlas.get_backup_compliance_policy": self._get_backup_compliance_policy,
            "mongodb_atlas.update_backup_compliance_policy": self._update_backup_compliance_policy,
            "mongodb_atlas.disable_backup_compliance_policy": self._disable_backup_compliance_policy,
            "mongodb_atlas.list_backup_exports": self._list_backup_exports,
            "mongodb_atlas.create_backup_export": self._create_backup_export,
            "mongodb_atlas.get_backup_export": self._get_backup_export,
            "mongodb_atlas.list_restore_jobs": self._list_restore_jobs,
            "mongodb_atlas.get_restore_job": self._get_restore_job,
            "mongodb_atlas.cancel_restore_job": self._cancel_restore_job,
            "mongodb_atlas.get_backup_schedule": self._get_backup_schedule,
            "mongodb_atlas.update_backup_schedule": self._update_backup_schedule,
            "mongodb_atlas.delete_backup_schedule": self._delete_backup_schedule,
            "mongodb_atlas.get_snapshot": self._get_snapshot,
            "mongodb_atlas.update_snapshot_retention": self._update_snapshot_retention,
            "mongodb_atlas.delete_snapshot": self._delete_snapshot,
            "mongodb_atlas.list_snapshot_databases": self._list_snapshot_databases,
            "mongodb_atlas.get_snapshot_database": self._get_snapshot_database,
            "mongodb_atlas.list_snapshot_collections": self._list_snapshot_collections,
            "mongodb_atlas.get_snapshot_collection": self._get_snapshot_collection,
            "mongodb_atlas.list_sharded_cluster_snapshots": self._list_sharded_cluster_snapshots,
            "mongodb_atlas.get_sharded_cluster_snapshot": self._get_sharded_cluster_snapshot,
            "mongodb_atlas.delete_sharded_cluster_snapshot": self._delete_sharded_cluster_snapshot,
            "mongodb_atlas.list_collection_restore_jobs": self._list_collection_restore_jobs,
            "mongodb_atlas.create_collection_restore_job": self._create_collection_restore_job,
            "mongodb_atlas.get_collection_restore_job": self._get_collection_restore_job,
            "mongodb_atlas.list_collection_restore_job_collections": self._list_collection_restore_job_collections,
            "mongodb_atlas.get_collection_restore_job_collection": self._get_collection_restore_job_collection,
            "mongodb_atlas.list_flex_snapshots": self._list_flex_snapshots,
            "mongodb_atlas.get_flex_snapshot": self._get_flex_snapshot,
            "mongodb_atlas.download_flex_snapshot": self._download_flex_snapshot,
            "mongodb_atlas.list_flex_restore_jobs": self._list_flex_restore_jobs,
            "mongodb_atlas.create_flex_restore_job": self._create_flex_restore_job,
            "mongodb_atlas.get_flex_restore_job": self._get_flex_restore_job,
            "mongodb_atlas.list_processes": self._list_processes,
            "mongodb_atlas.get_process": self._get_process,
            "mongodb_atlas.download_cluster_log": self._download_cluster_log,
            "mongodb_atlas.get_process_measurements": self._get_process_measurements,
            "mongodb_atlas.list_process_databases": self._list_process_databases,
            "mongodb_atlas.get_process_database": self._get_process_database,
            "mongodb_atlas.get_process_database_measurements": self._get_process_database_measurements,
            "mongodb_atlas.list_process_disks": self._list_process_disks,
            "mongodb_atlas.get_process_disk": self._get_process_disk,
            "mongodb_atlas.get_process_disk_measurements": self._get_process_disk_measurements,
            "mongodb_atlas.list_search_metric_types": self._list_search_metric_types,
            "mongodb_atlas.get_search_metrics": self._get_search_metrics,
            "mongodb_atlas.list_search_namespace_index_metrics": self._list_search_namespace_index_metrics,
            "mongodb_atlas.get_search_index_metrics": self._get_search_index_metrics,
            "mongodb_atlas.get_cluster_access_history": self._get_cluster_access_history,
            "mongodb_atlas.get_process_access_history": self._get_process_access_history,
            "mongodb_atlas.get_project_activity_feed": self._get_project_activity_feed,
            "mongodb_atlas.get_org_activity_feed": self._get_org_activity_feed,
            "mongodb_atlas.list_collection_metric_names": self._list_collection_metric_names,
            "mongodb_atlas.get_cluster_ranked_namespaces": self._get_cluster_ranked_namespaces,
            "mongodb_atlas.get_cluster_collection_latency": self._get_cluster_collection_latency,
            "mongodb_atlas.get_process_ranked_namespaces": self._get_process_ranked_namespaces,
            "mongodb_atlas.get_process_collection_latency": self._get_process_collection_latency,
            "mongodb_atlas.list_pinned_namespaces": self._list_pinned_namespaces,
            "mongodb_atlas.pin_namespaces": self._pin_namespaces,
            "mongodb_atlas.add_pinned_namespaces": self._add_pinned_namespaces,
            "mongodb_atlas.unpin_namespaces": self._unpin_namespaces,
            "mongodb_atlas.list_drop_index_suggestions": self._list_drop_index_suggestions,
            "mongodb_atlas.get_schema_advice": self._get_schema_advice,
            "mongodb_atlas.list_cluster_suggested_indexes": self._list_cluster_suggested_indexes,
            "mongodb_atlas.list_slow_query_namespaces": self._list_slow_query_namespaces,
            "mongodb_atlas.list_slow_queries": self._list_slow_queries,
            "mongodb_atlas.list_process_suggested_indexes": self._list_process_suggested_indexes,
            "mongodb_atlas.get_managed_slow_ms": self._get_managed_slow_ms,
            "mongodb_atlas.enable_managed_slow_ms": self._enable_managed_slow_ms,
            "mongodb_atlas.disable_managed_slow_ms": self._disable_managed_slow_ms,
            "mongodb_atlas.list_query_shape_summaries": self._list_query_shape_summaries,
            "mongodb_atlas.get_query_shape_details": self._get_query_shape_details,
            "mongodb_atlas.list_query_shapes": self._list_query_shapes,
            "mongodb_atlas.get_query_shape": self._get_query_shape,
            "mongodb_atlas.set_query_shape_status": self._set_query_shape_status,
            "mongodb_atlas.get_cluster_adaptive_settings": self._get_cluster_adaptive_settings,
            "mongodb_atlas.update_cluster_adaptive_settings": self._update_cluster_adaptive_settings,
            "mongodb_atlas.list_overload_simulations": self._list_overload_simulations,
            "mongodb_atlas.create_overload_simulation": self._create_overload_simulation,
            "mongodb_atlas.get_overload_simulation": self._get_overload_simulation,
            "mongodb_atlas.delete_overload_simulation": self._delete_overload_simulation,
            "mongodb_atlas.get_global_writes": self._get_global_writes,
            "mongodb_atlas.add_custom_zone_mappings": self._add_custom_zone_mappings,
            "mongodb_atlas.delete_custom_zone_mappings": self._delete_custom_zone_mappings,
            "mongodb_atlas.create_managed_namespace": self._create_managed_namespace,
            "mongodb_atlas.delete_managed_namespace": self._delete_managed_namespace,
            "mongodb_atlas.list_online_archives": self._list_online_archives,
            "mongodb_atlas.create_online_archive": self._create_online_archive,
            "mongodb_atlas.get_online_archive": self._get_online_archive,
            "mongodb_atlas.update_online_archive": self._update_online_archive,
            "mongodb_atlas.delete_online_archive": self._delete_online_archive,
            "mongodb_atlas.list_federated_databases": self._list_federated_databases,
            "mongodb_atlas.create_federated_database": self._create_federated_database,
            "mongodb_atlas.get_federated_database": self._get_federated_database,
            "mongodb_atlas.update_federated_database": self._update_federated_database,
            "mongodb_atlas.delete_federated_database": self._delete_federated_database,
            "mongodb_atlas.list_federated_database_limits": self._list_federated_database_limits,
            "mongodb_atlas.get_federated_database_limit": self._get_federated_database_limit,
            "mongodb_atlas.set_federated_database_limit": self._set_federated_database_limit,
            "mongodb_atlas.delete_federated_database_limit": self._delete_federated_database_limit,
            "mongodb_atlas.list_federated_private_endpoints": self._list_federated_private_endpoints,
            "mongodb_atlas.create_federated_private_endpoint": self._create_federated_private_endpoint,
            "mongodb_atlas.get_federated_private_endpoint": self._get_federated_private_endpoint,
            "mongodb_atlas.delete_federated_private_endpoint": self._delete_federated_private_endpoint,
            "mongodb_atlas.list_network_containers": self._list_network_containers,
            "mongodb_atlas.list_all_network_containers": self._list_all_network_containers,
            "mongodb_atlas.create_network_container": self._create_network_container,
            "mongodb_atlas.get_network_container": self._get_network_container,
            "mongodb_atlas.update_network_container": self._update_network_container,
            "mongodb_atlas.delete_network_container": self._delete_network_container,
            "mongodb_atlas.list_network_peers": self._list_network_peers,
            "mongodb_atlas.create_network_peer": self._create_network_peer,
            "mongodb_atlas.get_network_peer": self._get_network_peer,
            "mongodb_atlas.update_network_peer": self._update_network_peer,
            "mongodb_atlas.delete_network_peer": self._delete_network_peer,
            "mongodb_atlas.list_private_endpoint_services": self._list_private_endpoint_services,
            "mongodb_atlas.create_private_endpoint_service": self._create_private_endpoint_service,
            "mongodb_atlas.get_private_endpoint_service": self._get_private_endpoint_service,
            "mongodb_atlas.update_private_endpoint_service": self._update_private_endpoint_service,
            "mongodb_atlas.delete_private_endpoint_service": self._delete_private_endpoint_service,
            "mongodb_atlas.create_private_endpoint": self._create_private_endpoint,
            "mongodb_atlas.get_private_endpoint": self._get_private_endpoint,
            "mongodb_atlas.delete_private_endpoint": self._delete_private_endpoint,
            "mongodb_atlas.get_private_endpoint_regional_mode": self._get_private_endpoint_regional_mode,
            "mongodb_atlas.set_private_endpoint_regional_mode": self._set_private_endpoint_regional_mode,
            "mongodb_atlas.get_audit_config": self._get_audit_config,
            "mongodb_atlas.update_audit_config": self._update_audit_config,
            "mongodb_atlas.list_cloud_provider_access_roles": self._list_cloud_provider_access_roles,
            "mongodb_atlas.create_cloud_provider_access_role": self._create_cloud_provider_access_role,
            "mongodb_atlas.get_cloud_provider_access_role": self._get_cloud_provider_access_role,
            "mongodb_atlas.authorize_cloud_provider_access_role": self._authorize_cloud_provider_access_role,
            "mongodb_atlas.deauthorize_cloud_provider_access_role": self._deauthorize_cloud_provider_access_role,
            "mongodb_atlas.get_encryption_at_rest": self._get_encryption_at_rest,
            "mongodb_atlas.update_encryption_at_rest": self._update_encryption_at_rest,
            "mongodb_atlas.list_encryption_private_endpoints": self._list_encryption_private_endpoints,
            "mongodb_atlas.create_encryption_private_endpoint": self._create_encryption_private_endpoint,
            "mongodb_atlas.get_encryption_private_endpoint": self._get_encryption_private_endpoint,
            "mongodb_atlas.delete_encryption_private_endpoint": self._delete_encryption_private_endpoint,
            "mongodb_atlas.get_user_security": self._get_user_security,
            "mongodb_atlas.update_user_security": self._update_user_security,
            "mongodb_atlas.verify_ldap_configuration": self._verify_ldap_configuration,
            "mongodb_atlas.get_ldap_verification": self._get_ldap_verification,
            "mongodb_atlas.delete_ldap_user_dn_mapping": self._delete_ldap_user_dn_mapping,
            "mongodb_atlas.disable_customer_x509": self._disable_customer_x509,
            "mongodb_atlas.list_database_user_certs": self._list_database_user_certs,
            "mongodb_atlas.list_integrations": self._list_integrations,
            "mongodb_atlas.get_integration": self._get_integration,
            "mongodb_atlas.create_integration": self._create_integration,
            "mongodb_atlas.update_integration": self._update_integration,
            "mongodb_atlas.delete_integration": self._delete_integration,
            "mongodb_atlas.list_log_integrations": self._list_log_integrations,
            "mongodb_atlas.create_log_integration": self._create_log_integration,
            "mongodb_atlas.get_log_integration": self._get_log_integration,
            "mongodb_atlas.update_log_integration": self._update_log_integration,
            "mongodb_atlas.delete_log_integration": self._delete_log_integration,
            "mongodb_atlas.list_org_log_integrations": self._list_org_log_integrations,
            "mongodb_atlas.create_org_log_integration": self._create_org_log_integration,
            "mongodb_atlas.get_org_log_integration": self._get_org_log_integration,
            "mongodb_atlas.update_org_log_integration": self._update_org_log_integration,
            "mongodb_atlas.delete_org_log_integration": self._delete_org_log_integration,
            "mongodb_atlas.list_metric_integrations": self._list_metric_integrations,
            "mongodb_atlas.create_metric_integration": self._create_metric_integration,
            "mongodb_atlas.get_metric_integration": self._get_metric_integration,
            "mongodb_atlas.update_metric_integration": self._update_metric_integration,
            "mongodb_atlas.delete_metric_integration": self._delete_metric_integration,
            "mongodb_atlas.get_maintenance_window": self._get_maintenance_window,
            "mongodb_atlas.update_maintenance_window": self._update_maintenance_window,
            "mongodb_atlas.reset_maintenance_window": self._reset_maintenance_window,
            "mongodb_atlas.toggle_maintenance_auto_defer": self._toggle_maintenance_auto_defer,
            "mongodb_atlas.defer_maintenance": self._defer_maintenance,
            "mongodb_atlas.get_org_maintenance_settings": self._get_org_maintenance_settings,
            "mongodb_atlas.update_org_maintenance_settings": self._update_org_maintenance_settings,
            "mongodb_atlas.reset_org_maintenance_settings": self._reset_org_maintenance_settings,
            "mongodb_atlas.get_org_delegation_settings": self._get_org_delegation_settings,
            "mongodb_atlas.update_org_delegation_settings": self._update_org_delegation_settings,
            "mongodb_atlas.get_project_settings": self._get_project_settings,
            "mongodb_atlas.update_project_settings": self._update_project_settings,
            "mongodb_atlas.migrate_project": self._migrate_project,
            "mongodb_atlas.list_migration_available_projects": self._list_migration_available_projects,
            "mongodb_atlas.delete_migration_link_token": self._delete_migration_link_token,
            "mongodb_atlas.validate_live_migration": self._validate_live_migration,
            "mongodb_atlas.get_live_migration_validation": self._get_live_migration_validation,
            "mongodb_atlas.create_live_migration": self._create_live_migration,
            "mongodb_atlas.get_live_migration": self._get_live_migration,
            "mongodb_atlas.cutover_live_migration": self._cutover_live_migration,
            "mongodb_atlas.list_org_api_keys": self._list_org_api_keys,
            "mongodb_atlas.create_org_api_key": self._create_org_api_key,
            "mongodb_atlas.get_org_api_key": self._get_org_api_key,
            "mongodb_atlas.update_org_api_key": self._update_org_api_key,
            "mongodb_atlas.delete_org_api_key": self._delete_org_api_key,
            "mongodb_atlas.list_api_key_access_list": self._list_api_key_access_list,
            "mongodb_atlas.add_api_key_access_entries": self._add_api_key_access_entries,
            "mongodb_atlas.get_api_key_access_entry": self._get_api_key_access_entry,
            "mongodb_atlas.delete_api_key_access_entry": self._delete_api_key_access_entry,
            "mongodb_atlas.list_project_api_keys": self._list_project_api_keys,
            "mongodb_atlas.create_project_api_key": self._create_project_api_key,
            "mongodb_atlas.assign_project_api_key": self._assign_project_api_key,
            "mongodb_atlas.update_project_api_key_roles": self._update_project_api_key_roles,
            "mongodb_atlas.remove_project_api_key": self._remove_project_api_key,
            "mongodb_atlas.list_org_service_accounts": self._list_org_service_accounts,
            "mongodb_atlas.create_org_service_account": self._create_org_service_account,
            "mongodb_atlas.get_org_service_account": self._get_org_service_account,
            "mongodb_atlas.update_org_service_account": self._update_org_service_account,
            "mongodb_atlas.delete_org_service_account": self._delete_org_service_account,
            "mongodb_atlas.list_org_service_account_access_list": self._list_org_service_account_access_list,
            "mongodb_atlas.add_org_service_account_access_entries": self._add_org_service_account_access_entries,
            "mongodb_atlas.delete_org_service_account_access_entry": self._delete_org_service_account_access_entry,
            "mongodb_atlas.create_org_service_account_secret": self._create_org_service_account_secret,
            "mongodb_atlas.delete_org_service_account_secret": self._delete_org_service_account_secret,
            "mongodb_atlas.list_org_service_account_projects": self._list_org_service_account_projects,
            "mongodb_atlas.list_project_service_accounts": self._list_project_service_accounts,
            "mongodb_atlas.create_project_service_account": self._create_project_service_account,
            "mongodb_atlas.get_project_service_account": self._get_project_service_account,
            "mongodb_atlas.update_project_service_account": self._update_project_service_account,
            "mongodb_atlas.delete_project_service_account": self._delete_project_service_account,
            "mongodb_atlas.list_project_service_account_access_list": self._list_project_service_account_access_list,
            "mongodb_atlas.add_project_service_account_access_entries": self._add_project_service_account_access_entries,
            "mongodb_atlas.delete_project_service_account_access_entry": self._delete_project_service_account_access_entry,
            "mongodb_atlas.create_project_service_account_secret": self._create_project_service_account_secret,
            "mongodb_atlas.delete_project_service_account_secret": self._delete_project_service_account_secret,
            "mongodb_atlas.assign_project_service_account": self._assign_project_service_account,
            "mongodb_atlas.list_invoice_reports": self._list_invoice_reports,
            "mongodb_atlas.create_invoice_report": self._create_invoice_report,
            "mongodb_atlas.get_invoice_report": self._get_invoice_report,
            "mongodb_atlas.get_associated_invoices": self._get_associated_invoices,
            "mongodb_atlas.list_resource_policies": self._list_resource_policies,
            "mongodb_atlas.create_resource_policy": self._create_resource_policy,
            "mongodb_atlas.validate_resource_policy": self._validate_resource_policy,
            "mongodb_atlas.get_resource_policy": self._get_resource_policy,
            "mongodb_atlas.update_resource_policy": self._update_resource_policy,
            "mongodb_atlas.delete_resource_policy": self._delete_resource_policy,
            "mongodb_atlas.list_non_compliant_resources": self._list_non_compliant_resources,
            "mongodb_atlas.list_rate_limits": self._list_rate_limits,
            "mongodb_atlas.get_rate_limit": self._get_rate_limit,
            "mongodb_atlas.list_stream_workspaces": self._list_stream_workspaces,
            "mongodb_atlas.get_stream_workspace": self._get_stream_workspace,
            "mongodb_atlas.create_stream_workspace": self._create_stream_workspace,
            "mongodb_atlas.create_sample_stream_workspace": self._create_sample_stream_workspace,
            "mongodb_atlas.update_stream_workspace": self._update_stream_workspace,
            "mongodb_atlas.delete_stream_workspace": self._delete_stream_workspace,
            "mongodb_atlas.list_stream_connections": self._list_stream_connections,
            "mongodb_atlas.get_stream_connection": self._get_stream_connection,
            "mongodb_atlas.create_stream_connection": self._create_stream_connection,
            "mongodb_atlas.update_stream_connection": self._update_stream_connection,
            "mongodb_atlas.delete_stream_connection": self._delete_stream_connection,
            "mongodb_atlas.list_stream_failover_connections": self._list_stream_failover_connections,
            "mongodb_atlas.get_stream_failover_connection": self._get_stream_failover_connection,
            "mongodb_atlas.create_stream_failover_connection": self._create_stream_failover_connection,
            "mongodb_atlas.update_stream_failover_connection": self._update_stream_failover_connection,
            "mongodb_atlas.delete_stream_failover_connection": self._delete_stream_failover_connection,
            "mongodb_atlas.list_stream_processors": self._list_stream_processors,
            "mongodb_atlas.get_stream_processor": self._get_stream_processor,
            "mongodb_atlas.create_stream_processor": self._create_stream_processor,
            "mongodb_atlas.update_stream_processor": self._update_stream_processor,
            "mongodb_atlas.delete_stream_processor": self._delete_stream_processor,
            "mongodb_atlas.start_stream_processor": self._start_stream_processor,
            "mongodb_atlas.start_stream_processor_with_options": self._start_stream_processor_with_options,
            "mongodb_atlas.stop_stream_processor": self._stop_stream_processor,
            "mongodb_atlas.get_stream_account_details": self._get_stream_account_details,
            "mongodb_atlas.list_stream_private_link_connections": self._list_stream_private_link_connections,
            "mongodb_atlas.get_stream_private_link_connection": self._get_stream_private_link_connection,
            "mongodb_atlas.create_stream_private_link_connection": self._create_stream_private_link_connection,
            "mongodb_atlas.update_stream_private_link_connection": self._update_stream_private_link_connection,
            "mongodb_atlas.delete_stream_private_link_connection": self._delete_stream_private_link_connection,
            "mongodb_atlas.list_stream_vpc_peering_connections": self._list_stream_vpc_peering_connections,
            "mongodb_atlas.list_active_stream_vpc_peering_connections": self._list_active_stream_vpc_peering_connections,
            "mongodb_atlas.accept_stream_vpc_peering_connection": self._accept_stream_vpc_peering_connection,
            "mongodb_atlas.reject_stream_vpc_peering_connection": self._reject_stream_vpc_peering_connection,
            "mongodb_atlas.delete_stream_vpc_peering_connection": self._delete_stream_vpc_peering_connection,
            "mongodb_atlas.list_stream_workspace_private_endpoints": self._list_stream_workspace_private_endpoints,
            "mongodb_atlas.get_stream_workspace_private_endpoint": self._get_stream_workspace_private_endpoint,
            "mongodb_atlas.create_stream_workspace_private_endpoint": self._create_stream_workspace_private_endpoint,
            "mongodb_atlas.delete_stream_workspace_private_endpoint": self._delete_stream_workspace_private_endpoint,
            "mongodb_atlas.get_org_federation_settings": self._get_org_federation_settings,
            "mongodb_atlas.delete_federation_settings": self._delete_federation_settings,
            "mongodb_atlas.list_federation_org_configs": self._list_federation_org_configs,
            "mongodb_atlas.get_federation_org_config": self._get_federation_org_config,
            "mongodb_atlas.update_federation_org_config": self._update_federation_org_config,
            "mongodb_atlas.remove_federation_org_config": self._remove_federation_org_config,
            "mongodb_atlas.list_federation_role_mappings": self._list_federation_role_mappings,
            "mongodb_atlas.get_federation_role_mapping": self._get_federation_role_mapping,
            "mongodb_atlas.create_federation_role_mapping": self._create_federation_role_mapping,
            "mongodb_atlas.update_federation_role_mapping": self._update_federation_role_mapping,
            "mongodb_atlas.delete_federation_role_mapping": self._delete_federation_role_mapping,
            "mongodb_atlas.list_identity_providers": self._list_identity_providers,
            "mongodb_atlas.get_identity_provider": self._get_identity_provider,
            "mongodb_atlas.get_identity_provider_metadata": self._get_identity_provider_metadata,
            "mongodb_atlas.create_identity_provider": self._create_identity_provider,
            "mongodb_atlas.update_identity_provider": self._update_identity_provider,
            "mongodb_atlas.delete_identity_provider": self._delete_identity_provider,
            "mongodb_atlas.revoke_identity_provider_jwks": self._revoke_identity_provider_jwks,
            "mongodb_atlas.list_project_mcp_configs": self._list_project_mcp_configs,
            "mongodb_atlas.get_project_mcp_config": self._get_project_mcp_config,
            "mongodb_atlas.create_project_mcp_config": self._create_project_mcp_config,
            "mongodb_atlas.update_project_mcp_config": self._update_project_mcp_config,
            "mongodb_atlas.delete_project_mcp_config": self._delete_project_mcp_config,
            "mongodb_atlas.list_project_mcp_config_secrets": self._list_project_mcp_config_secrets,
            "mongodb_atlas.get_project_mcp_config_secret": self._get_project_mcp_config_secret,
            "mongodb_atlas.create_project_mcp_config_secret": self._create_project_mcp_config_secret,
            "mongodb_atlas.delete_project_mcp_config_secret": self._delete_project_mcp_config_secret,
            "mongodb_atlas.list_org_mcp_configs": self._list_org_mcp_configs,
            "mongodb_atlas.get_org_mcp_config": self._get_org_mcp_config,
            "mongodb_atlas.create_org_mcp_config": self._create_org_mcp_config,
            "mongodb_atlas.update_org_mcp_config": self._update_org_mcp_config,
            "mongodb_atlas.delete_org_mcp_config": self._delete_org_mcp_config,
            "mongodb_atlas.list_org_mcp_config_secrets": self._list_org_mcp_config_secrets,
            "mongodb_atlas.get_org_mcp_config_secret": self._get_org_mcp_config_secret,
            "mongodb_atlas.create_org_mcp_config_secret": self._create_org_mcp_config_secret,
            "mongodb_atlas.delete_org_mcp_config_secret": self._delete_org_mcp_config_secret,
            "mongodb_atlas.list_project_ai_model_api_keys": self._list_project_ai_model_api_keys,
            "mongodb_atlas.get_project_ai_model_api_key": self._get_project_ai_model_api_key,
            "mongodb_atlas.create_project_ai_model_api_key": self._create_project_ai_model_api_key,
            "mongodb_atlas.update_project_ai_model_api_key": self._update_project_ai_model_api_key,
            "mongodb_atlas.delete_project_ai_model_api_key": self._delete_project_ai_model_api_key,
            "mongodb_atlas.list_org_ai_model_api_keys": self._list_org_ai_model_api_keys,
            "mongodb_atlas.get_org_ai_model_api_key": self._get_org_ai_model_api_key,
            "mongodb_atlas.list_project_ai_model_rate_limits": self._list_project_ai_model_rate_limits,
            "mongodb_atlas.reset_project_ai_model_rate_limits": self._reset_project_ai_model_rate_limits,
            "mongodb_atlas.get_project_ai_model_rate_limit": self._get_project_ai_model_rate_limit,
            "mongodb_atlas.update_project_ai_model_rate_limit": self._update_project_ai_model_rate_limit,
            "mongodb_atlas.reset_project_ai_model_rate_limit": self._reset_project_ai_model_rate_limit,
            "mongodb_atlas.list_org_ai_model_rate_limits": self._list_org_ai_model_rate_limits,
            "mongodb_atlas.get_org_ai_model_rate_limit": self._get_org_ai_model_rate_limit,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self,
            "mongodb_atlas.list_organizations",
            credentials,
            params={"items_per_page": 1, "page_num": 1},
        )

    # ---- auth + request plumbing ------------------------------------------

    def _digest(self, credentials: dict) -> HTTPDigestAuth:
        public = credentials.get("public_key")
        private = credentials.get("private_key")
        if not public or not private:
            raise ExecutionError(
                BAD_REQUEST,
                "missing credentials: public_key and private_key are required",
            )
        return HTTPDigestAuth(public, private)

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        json_body: Any = None,
        query: Optional[dict] = None,
        version: Optional[str] = None,
    ) -> Any:
        http = self._http_factory()
        kwargs: dict = {"auth": self._digest(credentials)}
        if version:
            kwargs["headers"] = {"Accept": f"application/vnd.atlas.{version}+json"}
        if json_body is not None:
            kwargs["json"] = json_body
        if query:
            kwargs["params"] = {k: v for k, v in query.items() if v is not None}
        resp = http.request(method, path, **kwargs)
        if resp.status_code == 204 or not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError:
            return {"raw": resp.text}

    def _download(
        self,
        path: str,
        credentials: dict,
        *,
        version: str,
        media: str,
        query: Optional[dict] = None,
    ) -> bytes:
        http = self._http_factory()
        kwargs: dict = {
            "auth": self._digest(credentials),
            "headers": {"Accept": f"application/vnd.atlas.{version}+{media}"},
        }
        if query:
            kwargs["params"] = {k: v for k, v in query.items() if v is not None}
        return http.request("GET", path, **kwargs).content or b""

    # ---- pagination helpers ----------------------------------------------

    def _page_params(self, params: dict) -> dict:
        out: dict = {}
        if "page_num" in params and params["page_num"] is not None:
            out["pageNum"] = params["page_num"]
        if "items_per_page" in params and params["items_per_page"] is not None:
            out["itemsPerPage"] = params["items_per_page"]
        return out

    # ---- organizations / projects ----------------------------------------

    def _list_organizations(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        if params.get("name"):
            query["name"] = params["name"]
        payload = self._request(
            "GET", "/orgs", credentials, query=query, version=V_2023
        )
        return {
            "results": payload.get("results", []),
            "totalCount": payload.get("totalCount"),
        }

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            "/groups",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        return {
            "results": payload.get("results", []),
            "totalCount": payload.get("totalCount"),
        }

    def _get_project(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{quote(str(group_id), safe='')}",
            credentials,
            version=V_2023,
        )
        return {"project": payload}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        _required(params, "org_id")
        body = {
            "name": params["name"],
            "orgId": params["org_id"],
        }
        if "with_default_alerts_settings" in params:
            body["withDefaultAlertsSettings"] = params["with_default_alerts_settings"]
        payload = self._request(
            "POST", "/groups", credentials, json_body=body, version=V_2023
        )
        return {"project": payload}

    # ---- clusters --------------------------------------------------------

    def _list_clusters(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{quote(str(group_id), safe='')}/clusters",
            credentials,
            query=self._page_params(params),
            version=V_2024_08,
        )
        results = payload.get("results", [])
        # connectionStrings on each cluster contain MongoDB URIs that can embed
        # credentials. Drop them from list views so a narrow agent cannot dump
        # connection URIs in bulk; get_cluster is the explicit-intent path.
        return {
            "results": [scrub.drop(c, ["connectionStrings"]) for c in results],
            "totalCount": payload.get("totalCount"),
        }

    def _get_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        payload = self._request(
            "GET",
            f"/groups/{quote(str(group_id), safe='')}/clusters/{quote(str(cluster_name), safe='')}",
            credentials,
            version=V_2024_08,
        )
        # connectionStrings include standardSrv / standard URIs that downstream
        # MongoDB drivers can embed credentials into. Mask the URIs while
        # keeping shape so callers know they exist; full string requires a
        # separate, audited path.
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _create_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "name")
        _required(params, "cluster_type")
        _required(params, "replication_specs")
        body: dict = {
            "name": params["name"],
            "clusterType": params["cluster_type"],
            "replicationSpecs": _to_camel_replication_specs(
                params["replication_specs"]
            ),
        }
        if "mongo_db_major_version" in params:
            body["mongoDBMajorVersion"] = params["mongo_db_major_version"]
        if "backup_enabled" in params:
            body["backupEnabled"] = params["backup_enabled"]
        if "termination_protection_enabled" in params:
            body["terminationProtectionEnabled"] = params[
                "termination_protection_enabled"
            ]
        payload = self._request(
            "POST",
            f"/groups/{quote(str(group_id), safe='')}/clusters",
            credentials,
            json_body=body,
            version=V_2024_10,
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _update_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        patch = params.get("patch") or {}
        if not isinstance(patch, dict):
            raise ExecutionError(BAD_REQUEST, "patch must be an object")
        payload = self._request(
            "PATCH",
            f"/groups/{quote(str(group_id), safe='')}/clusters/{quote(str(cluster_name), safe='')}",
            credentials,
            json_body=patch,
            version=V_2024_10,
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _delete_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        self._request(
            "DELETE",
            f"/groups/{quote(str(group_id), safe='')}/clusters/{quote(str(cluster_name), safe='')}",
            credentials,
            version=V_2023_02,
        )
        return {"deleted": True, "cluster_name": cluster_name}

    def _pause_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        payload = self._request(
            "PATCH",
            f"/groups/{quote(str(group_id), safe='')}/clusters/{quote(str(cluster_name), safe='')}",
            credentials,
            json_body={"paused": True},
            version=V_2024_10,
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _resume_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        payload = self._request(
            "PATCH",
            f"/groups/{quote(str(group_id), safe='')}/clusters/{quote(str(cluster_name), safe='')}",
            credentials,
            json_body={"paused": False},
            version=V_2024_10,
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    # ---- database users --------------------------------------------------

    def _list_database_users(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{quote(str(group_id), safe='')}/databaseUsers",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        results = payload.get("results", [])
        # Atlas does not normally echo the password back in list/get, but the
        # request body shape includes it, so be defensive and drop it on every
        # database-user response.
        return {
            "results": [scrub.drop(u, ["password"]) for u in results],
            "totalCount": payload.get("totalCount"),
        }

    def _create_database_user(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "username")
        _required(params, "database_name")
        _required(params, "roles")
        body: dict = {
            "username": params["username"],
            "databaseName": params["database_name"],
            "roles": _to_camel_roles(params["roles"]),
        }
        if "password" in params:
            body["password"] = params["password"]
        for src, dst in (
            ("aws_iam_type", "awsIAMType"),
            ("x509_type", "x509Type"),
            ("scopes", "scopes"),
            ("delete_after_date", "deleteAfterDate"),
        ):
            if src in params and params[src] is not None:
                body[dst] = params[src]
        payload = self._request(
            "POST",
            f"/groups/{quote(str(group_id), safe='')}/databaseUsers",
            credentials,
            json_body=body,
            version=V_2023,
        )
        # Atlas may echo the password back in the create response. Drop it so a
        # narrow agent cannot read out a freshly-created credential.
        return {"user": scrub.drop(payload, ["password"])}

    def _update_database_user(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        database_name = _required(params, "database_name")
        username = _required(params, "username")
        patch = params.get("patch") or {}
        if not isinstance(patch, dict):
            raise ExecutionError(BAD_REQUEST, "patch must be an object")
        payload = self._request(
            "PATCH",
            f"/groups/{quote(str(group_id), safe='')}/databaseUsers/"
            f"{quote(str(database_name), safe='')}/{quote(str(username), safe='')}",
            credentials,
            json_body=patch,
            version=V_2023,
        )
        # PATCH may echo a rotated password. Drop it so it cannot be read back.
        return {"user": scrub.drop(payload, ["password"])}

    def _delete_database_user(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        database_name = _required(params, "database_name")
        username = _required(params, "username")
        self._request(
            "DELETE",
            f"/groups/{quote(str(group_id), safe='')}/databaseUsers/"
            f"{quote(str(database_name), safe='')}/{quote(str(username), safe='')}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "username": username, "database_name": database_name}

    # ---- IP access list --------------------------------------------------

    def _list_ip_access_list(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{quote(str(group_id), safe='')}/accessList",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        results = payload.get("results", [])
        # awsSecurityGroup entries in the access list reference IAM role
        # configuration. Atlas does not echo IAM secrets here, but other access
        # list responses sometimes include role secrets in linked objects;
        # drop awsIAMRoleSecretArn defensively if it ever surfaces.
        return {
            "results": [scrub.drop(e, ["awsIAMRoleSecretArn"]) for e in results],
            "totalCount": payload.get("totalCount"),
        }

    def _add_ip_access_entry(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        entries = _required(params, "entries")
        body = _to_camel_access_entries(entries)
        payload = self._request(
            "POST",
            f"/groups/{quote(str(group_id), safe='')}/accessList",
            credentials,
            json_body=body,
            version=V_2023,
        )
        results = payload.get("results", [])
        return {
            "results": [scrub.drop(e, ["awsIAMRoleSecretArn"]) for e in results],
            "totalCount": payload.get("totalCount"),
        }

    def _remove_ip_access_entry(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        entry_value = _required(params, "entry_value")
        self._request(
            "DELETE",
            f"/groups/{quote(str(group_id), safe='')}/accessList/"
            f"{quote(str(entry_value), safe='')}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "entry_value": entry_value}

    # ---- backups ---------------------------------------------------------

    def _list_backups(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        payload = self._request(
            "GET",
            f"/groups/{quote(str(group_id), safe='')}/clusters/"
            f"{quote(str(cluster_name), safe='')}/backup/snapshots",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        return {
            "results": payload.get("results", []),
            "totalCount": payload.get("totalCount"),
        }

    def _take_snapshot(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        _required(params, "description")
        _required(params, "retention_in_days")
        body = {
            "description": params["description"],
            "retentionInDays": params["retention_in_days"],
        }
        payload = self._request(
            "POST",
            f"/groups/{quote(str(group_id), safe='')}/clusters/"
            f"{quote(str(cluster_name), safe='')}/backup/snapshots",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"snapshot": payload}

    def _restore_snapshot(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        _required(params, "delivery_type")
        _required(params, "snapshot_id")
        body: dict = {
            "deliveryType": params["delivery_type"],
            "snapshotId": params["snapshot_id"],
        }
        if (
            "target_cluster_name" in params
            and params["target_cluster_name"] is not None
        ):
            body["targetClusterName"] = params["target_cluster_name"]
        if "target_group_id" in params and params["target_group_id"] is not None:
            body["targetGroupId"] = params["target_group_id"]
        payload = self._request(
            "POST",
            f"/groups/{quote(str(group_id), safe='')}/clusters/"
            f"{quote(str(cluster_name), safe='')}/backup/restoreJobs",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"restore_job": _scrub_restore_job(payload)}

    # ---- alerts ----------------------------------------------------------

    def _list_alerts(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query: dict = self._page_params(params)
        if "status" in params and params["status"] is not None:
            query["status"] = params["status"]
        payload = self._request(
            "GET",
            f"/groups/{quote(str(group_id), safe='')}/alerts",
            credentials,
            query=query,
            version=V_2023,
        )
        return {
            "results": payload.get("results", []),
            "totalCount": payload.get("totalCount"),
        }

    def _acknowledge_alert(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        alert_id = _required(params, "alert_id")
        body: dict = {}
        if "acknowledged_until" in params and params["acknowledged_until"] is not None:
            body["acknowledgedUntil"] = params["acknowledged_until"]
        if (
            "acknowledgement_comment" in params
            and params["acknowledgement_comment"] is not None
        ):
            body["acknowledgementComment"] = params["acknowledgement_comment"]
        payload = self._request(
            "PATCH",
            f"/groups/{quote(str(group_id), safe='')}/alerts/"
            f"{quote(str(alert_id), safe='')}",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"alert": payload}

    # ---- atlas search ----------------------------------------------------

    def _list_search_indexes(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        database_name = _required(params, "database_name")
        collection_name = _required(params, "collection_name")
        payload = self._request(
            "GET",
            f"/groups/{quote(str(group_id), safe='')}/clusters/"
            f"{quote(str(cluster_name), safe='')}/search/indexes/"
            f"{quote(str(database_name), safe='')}/"
            f"{quote(str(collection_name), safe='')}",
            credentials,
            version=V_2024_05,
        )
        if isinstance(payload, list):
            return {"results": payload}
        return {
            "results": payload.get("results", []) if isinstance(payload, dict) else []
        }

    def _create_search_index(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        _required(params, "name")
        _required(params, "database")
        _required(params, "collection_name")
        definition = _required(params, "definition")
        body: dict = {
            "name": params["name"],
            "database": params["database"],
            "collectionName": params["collection_name"],
            "definition": definition,
        }
        if "type" in params and params["type"] is not None:
            body["type"] = params["type"]
        payload = self._request(
            "POST",
            f"/groups/{quote(str(group_id), safe='')}/clusters/"
            f"{quote(str(cluster_name), safe='')}/search/indexes",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"index": payload}

    def _delete_search_index(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        index_id = _required(params, "index_id")
        self._request(
            "DELETE",
            f"/groups/{quote(str(group_id), safe='')}/clusters/"
            f"{quote(str(cluster_name), safe='')}/search/indexes/"
            f"{quote(str(index_id), safe='')}",
            credentials,
            version=V_2024_05,
        )
        return {"deleted": True, "index_id": index_id}

    # ---- invoices / identity --------------------------------------------

    def _get_org_invoices(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query: dict = self._page_params(params)
        if "status_names" in params and params["status_names"] is not None:
            query["statusNames"] = params["status_names"]
        payload = self._request(
            "GET",
            f"/orgs/{quote(str(org_id), safe='')}/invoices",
            credentials,
            query=query,
            version=V_2023,
        )
        return {
            "results": payload.get("results", []),
            "totalCount": payload.get("totalCount"),
        }

    def _get_authenticated_user(self, params: dict, credentials: dict) -> dict:
        # Atlas exposes no canonical /me. Hit /orgs?itemsPerPage=1 as the
        # standard preflight; the digest challenge dance proves the key works.
        payload = self._request(
            "GET",
            "/orgs",
            credentials,
            query={"itemsPerPage": 1, "pageNum": 1},
            version=V_2023,
        )
        return {"results": payload.get("results", [])}

    # ---- organization management -----------------------------------------

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET", f"/orgs/{_seg(org_id)}", credentials, version=V_2023
        )
        return {"organization": payload}

    def _create_organization(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        body = _pick(
            params,
            {
                "name": "name",
                "org_owner_id": "orgOwnerId",
                "federation_settings_id": "federationSettingsId",
                "skip_default_alerts_settings": "skipDefaultAlertsSettings",
            },
        )
        payload = self._request(
            "POST", "/orgs", credentials, json_body=body, version=V_2023
        )
        return {"organization": _scrub_created_org(payload)}

    def _update_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        _required(params, "name")
        body = _pick(
            params,
            {
                "name": "name",
                "skip_default_alerts_settings": "skipDefaultAlertsSettings",
            },
        )
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"organization": payload}

    def _delete_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        self._request("DELETE", f"/orgs/{_seg(org_id)}", credentials, version=V_2023)
        return {"deleted": True, "org_id": org_id}

    def _list_organization_projects(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        if params.get("name"):
            query["name"] = params["name"]
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/groups",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_organization_settings(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET", f"/orgs/{_seg(org_id)}/settings", credentials, version=V_2023
        )
        return {"settings": payload}

    def _update_organization_settings(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        body = _pick(
            params,
            {
                "api_access_list_required": "apiAccessListRequired",
                "multi_factor_auth_required": "multiFactorAuthRequired",
                "restrict_employee_access": "restrictEmployeeAccess",
                "gen_ai_features_enabled": "genAIFeaturesEnabled",
                "security_contact": "securityContact",
                "operations_contact": "operationsContact",
                "streams_cross_group_enabled": "streamsCrossGroupEnabled",
                "max_service_account_secret_validity_in_hours": (
                    "maxServiceAccountSecretValidityInHours"
                ),
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one setting must be provided")
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/settings",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"settings": payload}

    # ---- project management ----------------------------------------------

    def _update_project(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        body = _pick(
            params,
            {
                "name": "name",
                "with_default_alerts_settings": "withDefaultAlertsSettings",
            },
        )
        if params.get("tags") is not None:
            body["tags"] = _tags(params["tags"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"project": payload}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        self._request(
            "DELETE", f"/groups/{_seg(group_id)}", credentials, version=V_2023
        )
        return {"deleted": True, "group_id": group_id}

    def _get_project_by_name(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        payload = self._request(
            "GET", f"/groups/byName/{_seg(name)}", credentials, version=V_2023
        )
        return {"project": payload}

    def _list_project_limits(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET", f"/groups/{_seg(group_id)}/limits", credentials, version=V_2023
        )
        return _results(payload)

    def _get_project_limit(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        limit_name = _required(params, "limit_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/limits/{_seg(limit_name)}",
            credentials,
            version=V_2023,
        )
        return {"limit": payload}

    def _set_project_limit(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        limit_name = _required(params, "limit_name")
        value = _required(params, "value")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/limits/{_seg(limit_name)}",
            credentials,
            json_body={"value": value},
            version=V_2023,
        )
        return {"limit": payload}

    def _delete_project_limit(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        limit_name = _required(params, "limit_name")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/limits/{_seg(limit_name)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "limit_name": limit_name}

    def _get_project_ip_addresses(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET", f"/groups/{_seg(group_id)}/ipAddresses", credentials, version=V_2023
        )
        return {"ip_addresses": payload}

    def _list_mongodb_versions(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "cloud_provider": "cloudProvider",
                    "instance_size": "instanceSize",
                    "default_status": "defaultStatus",
                },
            )
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/mongoDBVersions",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    # ---- MongoDB Cloud users ---------------------------------------------

    def _list_org_users(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "username": "username",
                    "org_membership_status": "orgMembershipStatus",
                },
            )
        )
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/users",
            credentials,
            query=query,
            version=V_USERS,
        )
        return _results(payload)

    def _get_org_user(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        user_id = _required(params, "user_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/users/{_seg(user_id)}",
            credentials,
            version=V_USERS,
        )
        return {"user": payload}

    def _create_org_user(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        username = _required(params, "username")
        org_roles = _required(params, "org_roles")
        body: dict = {
            "username": username,
            "roles": _org_user_roles(org_roles, params.get("group_role_assignments")),
        }
        if params.get("team_ids") is not None:
            body["teamIds"] = params["team_ids"]
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/users",
            credentials,
            json_body=body,
            version=V_USERS,
        )
        return {"user": payload}

    def _update_org_user(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        user_id = _required(params, "user_id")
        body: dict = {}
        if params.get("org_roles") is not None:
            body["roles"] = _org_user_roles(
                params["org_roles"], params.get("group_role_assignments")
            )
        if params.get("team_ids") is not None:
            body["teamIds"] = params["team_ids"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "org_roles or team_ids must be provided")
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/users/{_seg(user_id)}",
            credentials,
            json_body=body,
            version=V_USERS,
        )
        return {"user": payload}

    def _remove_org_user(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        user_id = _required(params, "user_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/users/{_seg(user_id)}",
            credentials,
            version=V_USERS,
        )
        return {"deleted": True, "user_id": user_id}

    def _add_org_user_role(self, params: dict, credentials: dict) -> dict:
        return self._org_user_role_action(params, credentials, "addRole")

    def _remove_org_user_role(self, params: dict, credentials: dict) -> dict:
        return self._org_user_role_action(params, credentials, "removeRole")

    def _org_user_role_action(
        self, params: dict, credentials: dict, action: str
    ) -> dict:
        org_id = _required(params, "org_id")
        user_id = _required(params, "user_id")
        org_role = _required(params, "org_role")
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/users/{_seg(user_id)}:{action}",
            credentials,
            json_body={"orgRole": org_role},
            version=V_USERS,
        )
        return {"user": payload}

    def _list_project_users(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "username": "username",
                    "flatten_teams": "flattenTeams",
                    "include_org_users": "includeOrgUsers",
                    "org_membership_status": "orgMembershipStatus",
                },
            )
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/users",
            credentials,
            query=query,
            version=V_USERS,
        )
        return _results(payload)

    def _get_project_user(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        user_id = _required(params, "user_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/users/{_seg(user_id)}",
            credentials,
            version=V_USERS,
        )
        return {"user": payload}

    def _add_project_user(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        username = _required(params, "username")
        roles = _required(params, "roles")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/users",
            credentials,
            json_body={"username": username, "roles": roles},
            version=V_USERS,
        )
        return {"user": payload}

    def _remove_project_user(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        user_id = _required(params, "user_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/users/{_seg(user_id)}",
            credentials,
            version=V_USERS,
        )
        return {"deleted": True, "user_id": user_id}

    def _add_project_user_role(self, params: dict, credentials: dict) -> dict:
        return self._project_user_role_action(params, credentials, "addRole")

    def _remove_project_user_role(self, params: dict, credentials: dict) -> dict:
        return self._project_user_role_action(params, credentials, "removeRole")

    def _project_user_role_action(
        self, params: dict, credentials: dict, action: str
    ) -> dict:
        group_id = _required(params, "group_id")
        user_id = _required(params, "user_id")
        group_role = _required(params, "group_role")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/users/{_seg(user_id)}:{action}",
            credentials,
            json_body={"groupRole": group_role},
            version=V_USERS,
        )
        return {"user": payload}

    def _list_team_users(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        team_id = _required(params, "team_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "username": "username",
                    "org_membership_status": "orgMembershipStatus",
                },
            )
        )
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/teams/{_seg(team_id)}/users",
            credentials,
            query=query,
            version=V_USERS,
        )
        return _results(payload)

    def _add_team_user(self, params: dict, credentials: dict) -> dict:
        return self._team_user_action(params, credentials, "addUser")

    def _remove_team_user(self, params: dict, credentials: dict) -> dict:
        return self._team_user_action(params, credentials, "removeUser")

    def _team_user_action(self, params: dict, credentials: dict, action: str) -> dict:
        org_id = _required(params, "org_id")
        team_id = _required(params, "team_id")
        user_id = _required(params, "user_id")
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/teams/{_seg(team_id)}:{action}",
            credentials,
            json_body={"id": user_id},
            version=V_USERS,
        )
        return {"user": payload}

    # ---- teams -------------------------------------------------------------

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/teams",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        return _results(payload)

    def _get_team(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        team_id = _required(params, "team_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/teams/{_seg(team_id)}",
            credentials,
            version=V_2023,
        )
        return {"team": payload}

    def _get_team_by_name(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        team_name = _required(params, "team_name")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/teams/byName/{_seg(team_name)}",
            credentials,
            version=V_2023,
        )
        return {"team": payload}

    def _create_team(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        name = _required(params, "name")
        usernames = _required(params, "usernames")
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/teams",
            credentials,
            json_body={"name": name, "usernames": usernames},
            version=V_2023,
        )
        return {"team": payload}

    def _rename_team(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        team_id = _required(params, "team_id")
        name = _required(params, "name")
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/teams/{_seg(team_id)}",
            credentials,
            json_body={"name": name},
            version=V_2023,
        )
        return {"team": payload}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        team_id = _required(params, "team_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/teams/{_seg(team_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "team_id": team_id}

    def _list_project_teams(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/teams",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        return _results(payload)

    def _get_project_team(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        team_id = _required(params, "team_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/teams/{_seg(team_id)}",
            credentials,
            version=V_2023,
        )
        return {"team": payload}

    def _add_project_teams(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        teams = _required(params, "teams")
        if not isinstance(teams, list):
            raise ExecutionError(BAD_REQUEST, "teams must be an array")
        body = []
        for team in teams:
            if not isinstance(team, dict):
                raise ExecutionError(BAD_REQUEST, "teams items must be objects")
            body.append(
                {
                    "teamId": _required(team, "team_id"),
                    "roleNames": _required(team, "role_names"),
                }
            )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/teams",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return _results(payload)

    def _update_project_team_roles(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        team_id = _required(params, "team_id")
        role_names = _required(params, "role_names")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/teams/{_seg(team_id)}",
            credentials,
            json_body={"teamId": team_id, "roleNames": role_names},
            version=V_2023,
        )
        return _results(payload)

    def _remove_project_team(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        team_id = _required(params, "team_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/teams/{_seg(team_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "team_id": team_id}

    # ---- database access extras ------------------------------------------

    def _get_database_user(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        database_name = _required(params, "database_name")
        username = _required(params, "username")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/databaseUsers/"
            f"{_seg(database_name)}/{_seg(username)}",
            credentials,
            version=V_2023,
        )
        # Same defensive drop as the list view: never surface a password.
        return {"user": scrub.drop(payload, ["password"])}

    def _list_custom_db_roles(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/customDBRoles/roles",
            credentials,
            version=V_2023,
        )
        return _results(payload)

    def _get_custom_db_role(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        role_name = _required(params, "role_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/customDBRoles/roles/{_seg(role_name)}",
            credentials,
            version=V_2023,
        )
        return {"role": payload}

    def _create_custom_db_role(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        role_name = _required(params, "role_name")
        body: dict = {"roleName": role_name}
        body.update(_custom_role_body(params))
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/customDBRoles/roles",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"role": payload}

    def _update_custom_db_role(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        role_name = _required(params, "role_name")
        body = _custom_role_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "actions or inherited_roles must be provided"
            )
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/customDBRoles/roles/{_seg(role_name)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"role": payload}

    def _delete_custom_db_role(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        role_name = _required(params, "role_name")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/customDBRoles/roles/{_seg(role_name)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "role_name": role_name}

    def _get_ip_access_entry(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        entry_value = _required(params, "entry_value")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/accessList/{_seg(entry_value)}",
            credentials,
            version=V_2023,
        )
        return {"entry": scrub.drop(payload, ["awsIAMRoleSecretArn"])}

    def _get_ip_access_entry_status(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        entry_value = _required(params, "entry_value")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/accessList/{_seg(entry_value)}/status",
            credentials,
            version=V_2023,
        )
        return {"status": payload}

    # ---- alerts and alert configurations ---------------------------------

    def _get_alert(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        alert_id = _required(params, "alert_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/alerts/{_seg(alert_id)}",
            credentials,
            version=V_2023,
        )
        return {"alert": payload}

    def _list_alerts_for_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        alert_config_id = _required(params, "alert_config_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/alertConfigs/{_seg(alert_config_id)}/alerts",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        return _results(payload)

    def _list_alert_configs(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/alertConfigs",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        out = _results(payload)
        out["results"] = [_scrub_alert_config(c) for c in out["results"]]
        return out

    def _get_alert_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        alert_config_id = _required(params, "alert_config_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/alertConfigs/{_seg(alert_config_id)}",
            credentials,
            version=V_2023,
        )
        return {"alert_config": _scrub_alert_config(payload)}

    def _create_alert_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        config = _object(params, "alert_config")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/alertConfigs",
            credentials,
            json_body=config,
            version=V_2023,
        )
        return {"alert_config": _scrub_alert_config(payload)}

    def _update_alert_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        alert_config_id = _required(params, "alert_config_id")
        config = _object(params, "alert_config")
        payload = self._request(
            "PUT",
            f"/groups/{_seg(group_id)}/alertConfigs/{_seg(alert_config_id)}",
            credentials,
            json_body=config,
            version=V_2023,
        )
        return {"alert_config": _scrub_alert_config(payload)}

    def _toggle_alert_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        alert_config_id = _required(params, "alert_config_id")
        if not isinstance(params.get("enabled"), bool):
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabled")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/alertConfigs/{_seg(alert_config_id)}",
            credentials,
            json_body={"enabled": params["enabled"]},
            version=V_2023,
        )
        return {"alert_config": _scrub_alert_config(payload)}

    def _delete_alert_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        alert_config_id = _required(params, "alert_config_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/alertConfigs/{_seg(alert_config_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "alert_config_id": alert_config_id}

    def _list_alert_configs_for_alert(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        alert_id = _required(params, "alert_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/alerts/{_seg(alert_id)}/alertConfigs",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        out = _results(payload)
        out["results"] = [_scrub_alert_config(c) for c in out["results"]]
        return out

    def _list_alert_matcher_field_names(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET", "/alertConfigs/matchers/fieldNames", credentials, version=V_2023
        )
        return _results(payload)

    # ---- events ------------------------------------------------------------

    def _list_project_events(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "cluster_names": "clusterNames",
                    "event_type": "eventType",
                    "excluded_event_type": "excludedEventType",
                    "include_raw": "includeRaw",
                    "min_date": "minDate",
                    "max_date": "maxDate",
                },
            )
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/events",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_project_event(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        event_id = _required(params, "event_id")
        query = _pick(params, {"include_raw": "includeRaw"})
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/events/{_seg(event_id)}",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"event": payload}

    def _list_org_events(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "event_type": "eventType",
                    "include_raw": "includeRaw",
                    "min_date": "minDate",
                    "max_date": "maxDate",
                },
            )
        )
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/events",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_org_event(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        event_id = _required(params, "event_id")
        query = _pick(params, {"include_raw": "includeRaw"})
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/events/{_seg(event_id)}",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"event": payload}

    def _list_event_types(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            "/eventTypes",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        return _results(payload)

    # ---- cluster operations ----------------------------------------------

    def _list_all_clusters(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            "/clusters",
            credentials,
            query=self._page_params(params),
            version=V_2023,
        )
        return _results(payload)

    def _list_cloud_provider_regions(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        query.update(_pick(params, {"providers": "providers", "tier": "tier"}))
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/clusters/provider/regions",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_cluster_status(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET", self._cluster_path(params, "/status"), credentials, version=V_2023
        )
        return {"status": payload}

    def _get_cluster_advanced_config(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/processArgs"),
            credentials,
            version=V_2024_08,
        )
        return {"advanced_config": payload}

    def _update_cluster_advanced_config(self, params: dict, credentials: dict) -> dict:
        path = self._cluster_path(params, "/processArgs")
        patch = _object(params, "patch")
        payload = self._request(
            "PATCH", path, credentials, json_body=patch, version=V_2024_08
        )
        return {"advanced_config": payload}

    def _restart_cluster_primaries(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "POST",
            self._cluster_path(params, "/restartPrimaries"),
            credentials,
            version=V_2023_02,
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _upgrade_shared_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster = _object(params, "cluster")
        _required(cluster, "name")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/clusters/tenantUpgrade",
            credentials,
            json_body=cluster,
            version=V_2023,
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _pin_feature_compatibility_version(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._cluster_path(params, ":pinFeatureCompatibilityVersion")
        body = _pick(params, {"expiration_date": "expirationDate"})
        self._request("POST", path, credentials, json_body=body, version=V_2024_05)
        return {"pinned": True, "cluster_name": params["cluster_name"]}

    def _unpin_feature_compatibility_version(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._cluster_path(params, ":unpinFeatureCompatibilityVersion")
        self._request("POST", path, credentials, version=V_2024_05)
        return {"pinned": False, "cluster_name": params["cluster_name"]}

    def _grant_mongodb_employee_access(self, params: dict, credentials: dict) -> dict:
        path = self._cluster_path(params, ":grantMongoDBEmployeeAccess")
        body = {
            "grantType": _required(params, "grant_type"),
            "expirationTime": _required(params, "expiration_time"),
        }
        self._request("POST", path, credentials, json_body=body, version=V_2024_08)
        return {"granted": True, "cluster_name": params["cluster_name"]}

    def _revoke_mongodb_employee_access(self, params: dict, credentials: dict) -> dict:
        path = self._cluster_path(params, ":revokeMongoDBEmployeeAccess")
        self._request("POST", path, credentials, version=V_2024_08)
        return {"granted": False, "cluster_name": params["cluster_name"]}

    def _load_sample_dataset(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/sampleDatasetLoad/{_seg(cluster_name)}",
            credentials,
            version=V_2023,
        )
        return {"sample_dataset_load": payload}

    def _get_sample_dataset_load(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        sample_dataset_id = _required(params, "sample_dataset_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/sampleDatasetLoad/{_seg(sample_dataset_id)}",
            credentials,
            version=V_2023,
        )
        return {"sample_dataset_load": payload}

    def _create_rolling_index(self, params: dict, credentials: dict) -> dict:
        path = self._cluster_path(params, "/index")
        keys = _required(params, "keys")
        if not isinstance(keys, list):
            raise ExecutionError(BAD_REQUEST, "keys must be an array")
        body: dict = {
            "db": _required(params, "db"),
            "collection": _required(params, "collection"),
            "keys": keys,
        }
        for name in ("options", "collation"):
            if params.get(name) is not None:
                body[name] = _object(params, name)
        self._request("POST", path, credentials, json_body=body, version=V_2023)
        return {"accepted": True, "db": body["db"], "collection": body["collection"]}

    def _start_outage_simulation(self, params: dict, credentials: dict) -> dict:
        path = self._cluster_path(params, "/outageSimulation")
        filters = _required(params, "outage_filters")
        if not isinstance(filters, list):
            raise ExecutionError(BAD_REQUEST, "outage_filters must be an array")
        body = {
            "outageFilters": [
                _pick(
                    f if isinstance(f, dict) else {},
                    {
                        "cloud_provider": "cloudProvider",
                        "region_name": "regionName",
                        "type": "type",
                    },
                )
                for f in filters
            ]
        }
        payload = self._request(
            "POST", path, credentials, json_body=body, version=V_2023
        )
        return {"outage_simulation": payload}

    def _get_outage_simulation(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/outageSimulation"),
            credentials,
            version=V_2023,
        )
        return {"outage_simulation": payload}

    def _end_outage_simulation(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "DELETE",
            self._cluster_path(params, "/outageSimulation"),
            credentials,
            version=V_2023,
        )
        return {"outage_simulation": payload}

    def _get_aws_custom_dns(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET", f"/groups/{_seg(group_id)}/awsCustomDNS", credentials, version=V_2023
        )
        return {"aws_custom_dns": payload}

    def _set_aws_custom_dns(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        if not isinstance(params.get("enabled"), bool):
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabled")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/awsCustomDNS",
            credentials,
            json_body={"enabled": params["enabled"]},
            version=V_2023,
        )
        return {"aws_custom_dns": payload}

    def _cluster_path(self, params: dict, suffix: str = "") -> str:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        return f"/groups/{_seg(group_id)}/clusters/{_seg(cluster_name)}{suffix}"

    # ---- flex clusters -----------------------------------------------------

    def _list_flex_clusters(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/flexClusters",
            credentials,
            query=self._page_params(params),
            version=V_FLEX,
        )
        out = _results(payload)
        # Same rule as dedicated clusters: no connection URIs in bulk views.
        out["results"] = [scrub.drop(c, ["connectionStrings"]) for c in out["results"]]
        return out

    def _get_flex_cluster(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET", self._flex_path(params), credentials, version=V_FLEX
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _create_flex_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        body: dict = {
            "name": _required(params, "name"),
            "providerSettings": {
                "backingProviderName": _required(params, "backing_provider_name"),
                "regionName": _required(params, "region_name"),
            },
        }
        if params.get("termination_protection_enabled") is not None:
            body["terminationProtectionEnabled"] = params[
                "termination_protection_enabled"
            ]
        if params.get("tags") is not None:
            body["tags"] = _tags(params["tags"])
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/flexClusters",
            credentials,
            json_body=body,
            version=V_FLEX,
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _update_flex_cluster(self, params: dict, credentials: dict) -> dict:
        path = self._flex_path(params)
        body = _pick(
            params, {"termination_protection_enabled": "terminationProtectionEnabled"}
        )
        if params.get("tags") is not None:
            body["tags"] = _tags(params["tags"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH", path, credentials, json_body=body, version=V_FLEX
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _delete_flex_cluster(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._flex_path(params), credentials, version=V_FLEX)
        return {"deleted": True, "name": params["name"]}

    def _upgrade_flex_cluster(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster = _object(params, "cluster")
        _required(cluster, "name")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/flexClusters:tenantUpgrade",
            credentials,
            json_body=cluster,
            version=V_FLEX,
        )
        return {"cluster": scrub.drop(payload, ["connectionStrings"])}

    def _flex_path(self, params: dict, suffix: str = "") -> str:
        group_id = _required(params, "group_id")
        name = _required(params, "name")
        return f"/groups/{_seg(group_id)}/flexClusters/{_seg(name)}{suffix}"

    # ---- atlas search extras ---------------------------------------------

    def _list_cluster_search_indexes(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/search/indexes"),
            credentials,
            version=V_2024_05,
        )
        return _results(payload)

    def _get_search_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/search/indexes/{_seg(index_id)}"),
            credentials,
            version=V_2024_05,
        )
        return {"index": payload}

    def _update_search_index(self, params: dict, credentials: dict) -> dict:
        index_id = _required(params, "index_id")
        path = self._cluster_path(params, f"/search/indexes/{_seg(index_id)}")
        definition = _object(params, "definition")
        payload = self._request(
            "PATCH",
            path,
            credentials,
            json_body={"definition": definition},
            version=V_2024_05,
        )
        return {"index": payload}

    def _get_search_index_by_name(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET", self._search_name_path(params), credentials, version=V_2024_05
        )
        return {"index": payload}

    def _update_search_index_by_name(self, params: dict, credentials: dict) -> dict:
        path = self._search_name_path(params)
        definition = _object(params, "definition")
        payload = self._request(
            "PATCH",
            path,
            credentials,
            json_body={"definition": definition},
            version=V_2024_05,
        )
        return {"index": payload}

    def _delete_search_index_by_name(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._search_name_path(params), credentials, version=V_2024_05
        )
        return {"deleted": True, "index_name": params["index_name"]}

    def _search_name_path(self, params: dict) -> str:
        database_name = _required(params, "database_name")
        collection_name = _required(params, "collection_name")
        index_name = _required(params, "index_name")
        return self._cluster_path(
            params,
            f"/search/indexes/{_seg(database_name)}/{_seg(collection_name)}/"
            f"{_seg(index_name)}",
        )

    def _get_search_deployment(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/search/deployment"),
            credentials,
            version=V_2025_03,
        )
        return {"search_deployment": payload}

    def _create_search_deployment(self, params: dict, credentials: dict) -> dict:
        return self._write_search_deployment("POST", params, credentials)

    def _update_search_deployment(self, params: dict, credentials: dict) -> dict:
        return self._write_search_deployment("PATCH", params, credentials)

    def _write_search_deployment(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        path = self._cluster_path(params, "/search/deployment")
        specs = _required(params, "specs")
        if not isinstance(specs, list):
            raise ExecutionError(BAD_REQUEST, "specs must be an array")
        body = {
            "specs": [
                _pick(
                    s if isinstance(s, dict) else {},
                    {"instance_size": "instanceSize", "node_count": "nodeCount"},
                )
                for s in specs
            ]
        }
        payload = self._request(
            method, path, credentials, json_body=body, version=V_2024_05
        )
        return {"search_deployment": payload}

    def _delete_search_deployment(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE",
            self._cluster_path(params, "/search/deployment"),
            credentials,
            version=V_2024_05,
        )
        return {"deleted": True, "cluster_name": params["cluster_name"]}

    # ---- billing -----------------------------------------------------------

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        invoice_id = _required(params, "invoice_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/invoices/{_seg(invoice_id)}",
            credentials,
            version=V_2023,
        )
        return {"invoice": payload}

    def _get_invoice_csv(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        invoice_id = _required(params, "invoice_id")
        data = self._download(
            f"/orgs/{_seg(org_id)}/invoices/{_seg(invoice_id)}/csv",
            credentials,
            version=V_2023,
            media="csv",
        )
        text, truncated, size = _text_tail(data)
        return {"csv": text, "truncated": truncated, "size_bytes": size}

    def _list_pending_invoices(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET", f"/orgs/{_seg(org_id)}/invoices/pending", credentials, version=V_2023
        )
        return _results(payload)

    def _search_invoice_line_items(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        invoice_id = _required(params, "invoice_id")
        body = _pick(params, {"sort_field": "sortField", "sort_order": "sortOrder"})
        if params.get("filters") is not None:
            body["filters"] = _object(params, "filters")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/invoices/{_seg(invoice_id)}/lineItems:search",
            credentials,
            json_body=body,
            query=self._page_params(params),
            version=V_2024_08,
        )
        return _results(payload)

    def _create_cost_explorer_query(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        _required(params, "start_date")
        _required(params, "end_date")
        body = _pick(
            params,
            {
                "start_date": "startDate",
                "end_date": "endDate",
                "group_by": "groupBy",
                "organizations": "organizations",
                "projects": "projects",
                "clusters": "clusters",
                "services": "services",
                "include_partial_matches": "includePartialMatches",
            },
        )
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/billing/costExplorer/usage",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"token": payload.get("token")}

    def _get_cost_explorer_usage(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        token = _required(params, "token")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/billing/costExplorer/usage/{_seg(token)}",
            credentials,
            version=V_2023,
        )
        return {"usage": payload}

    def _list_skus(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            "/skus",
            credentials,
            query=self._page_params(params),
            version=V_2025_03,
        )
        return _results(payload)

    def _get_sku(self, params: dict, credentials: dict) -> dict:
        sku_id = _required(params, "sku_id")
        payload = self._request(
            "GET", f"/skus/{_seg(sku_id)}", credentials, version=V_2025_03
        )
        return {"sku": payload}

    # ---- platform ----------------------------------------------------------

    def _get_system_status(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "", credentials, version=V_2023)
        return {"status": payload}

    def _list_control_plane_ip_addresses(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET", "/unauth/controlPlaneIPAddresses", credentials, version=V_2023_11
        )
        return {"ip_addresses": payload}

    # ---- cloud backups ----------------------------------------------------

    def _list_backup_private_endpoints(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/backup/{_seg(cloud_provider)}/privateEndpoints",
            credentials,
            query=query,
            version=V_FLEX,
        )
        return _results(payload)

    def _create_backup_private_endpoint(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        _required(params, "region_name")
        body = _pick(
            params, {"cloud_provider": "cloudProvider", "region_name": "regionName"}
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/backup/{_seg(cloud_provider)}/privateEndpoints",
            credentials,
            json_body=body,
            version=V_FLEX,
        )
        return {"private_endpoint": payload}

    def _get_backup_private_endpoint(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/backup/{_seg(cloud_provider)}/privateEndpoints/{_seg(endpoint_id)}",
            credentials,
            version=V_FLEX,
        )
        return {"private_endpoint": payload}

    def _delete_backup_private_endpoint(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_id = _required(params, "endpoint_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/backup/{_seg(cloud_provider)}/privateEndpoints/{_seg(endpoint_id)}",
            credentials,
            version=V_FLEX,
        )
        return {"deleted": True, "endpoint_id": params["endpoint_id"]}

    def _list_backup_export_buckets(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/backup/exportBuckets",
            credentials,
            query=query,
            version=V_2024_05,
        )
        return _results(payload)

    def _create_backup_export_bucket(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "cloud_provider")
        body = _pick(
            params,
            {
                "cloud_provider": "cloudProvider",
                "bucket_name": "bucketName",
                "iam_role_id": "iamRoleId",
                "role_id": "roleId",
                "service_url": "serviceUrl",
                "require_private_networking": "requirePrivateNetworking",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/backup/exportBuckets",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"export_bucket": payload}

    def _get_backup_export_bucket(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        export_bucket_id = _required(params, "export_bucket_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/backup/exportBuckets/{_seg(export_bucket_id)}",
            credentials,
            version=V_2024_05,
        )
        return {"export_bucket": payload}

    def _update_backup_export_bucket(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        export_bucket_id = _required(params, "export_bucket_id")
        _required(params, "require_private_networking")
        body = _pick(params, {"require_private_networking": "requirePrivateNetworking"})
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/backup/exportBuckets/{_seg(export_bucket_id)}",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"export_bucket": payload}

    def _delete_backup_export_bucket(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        export_bucket_id = _required(params, "export_bucket_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/backup/exportBuckets/{_seg(export_bucket_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "export_bucket_id": params["export_bucket_id"]}

    def _get_backup_compliance_policy(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/backupCompliancePolicy",
            credentials,
            version=V_2023_10,
        )
        return {"policy": payload}

    def _update_backup_compliance_policy(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "authorized_email")
        _required(params, "authorized_user_first_name")
        _required(params, "authorized_user_last_name")
        _typed(
            params,
            objects=("on_demand_policy_item",),
            arrays=("scheduled_policy_items",),
        )
        query = _pick(params, {"overwrite_backup_policies": "overwriteBackupPolicies"})
        body = _pick(
            params,
            {
                "authorized_email": "authorizedEmail",
                "authorized_user_first_name": "authorizedUserFirstName",
                "authorized_user_last_name": "authorizedUserLastName",
                "copy_protection_enabled": "copyProtectionEnabled",
                "encryption_at_rest_enabled": "encryptionAtRestEnabled",
                "pit_enabled": "pitEnabled",
                "restore_window_days": "restoreWindowDays",
                "on_demand_policy_item": "onDemandPolicyItem",
                "scheduled_policy_items": "scheduledPolicyItems",
            },
        )
        payload = self._request(
            "PUT",
            f"/groups/{_seg(group_id)}/backupCompliancePolicy",
            credentials,
            query=query,
            json_body=body,
            version=V_2023_10,
        )
        return {"policy": payload}

    def _disable_backup_compliance_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/backupCompliancePolicy",
            credentials,
            version=V_FLEX,
        )
        return {"disabled": True, "group_id": params["group_id"]}

    def _list_backup_exports(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._cluster_path(params, "/backup/exports"),
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _create_backup_export(self, params: dict, credentials: dict) -> dict:
        _required(params, "snapshot_id")
        _required(params, "export_bucket_id")
        _typed(params, arrays=("custom_data",))
        body = _pick(
            params,
            {
                "snapshot_id": "snapshotId",
                "export_bucket_id": "exportBucketId",
                "custom_data": "customData",
            },
        )
        payload = self._request(
            "POST",
            self._cluster_path(params, "/backup/exports"),
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"export": payload}

    def _get_backup_export(self, params: dict, credentials: dict) -> dict:
        export_id = _required(params, "export_id")
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/backup/exports/{_seg(export_id)}"),
            credentials,
            version=V_2023,
        )
        return {"export": payload}

    def _list_restore_jobs(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._cluster_path(params, "/backup/restoreJobs"),
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload, _scrub_restore_job)

    def _get_restore_job(self, params: dict, credentials: dict) -> dict:
        restore_job_id = _required(params, "restore_job_id")
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/backup/restoreJobs/{_seg(restore_job_id)}"),
            credentials,
            version=V_2023,
        )
        return {"restore_job": _scrub_restore_job(payload)}

    def _cancel_restore_job(self, params: dict, credentials: dict) -> dict:
        restore_job_id = _required(params, "restore_job_id")
        self._request(
            "DELETE",
            self._cluster_path(params, f"/backup/restoreJobs/{_seg(restore_job_id)}"),
            credentials,
            version=V_2023,
        )
        return {"cancelled": True, "restore_job_id": params["restore_job_id"]}

    def _get_backup_schedule(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/backup/schedule"),
            credentials,
            version=V_2024_08,
        )
        return {"schedule": payload}

    def _update_backup_schedule(self, params: dict, credentials: dict) -> dict:
        body = _object(params, "schedule")
        payload = self._request(
            "PATCH",
            self._cluster_path(params, "/backup/schedule"),
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"schedule": payload}

    def _delete_backup_schedule(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "DELETE",
            self._cluster_path(params, "/backup/schedule"),
            credentials,
            version=V_2024_08,
        )
        return {"schedule": payload}

    def _get_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/backup/snapshots/{_seg(snapshot_id)}"),
            credentials,
            version=V_2023,
        )
        return {"snapshot": payload}

    def _update_snapshot_retention(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        _required(params, "retention_unit")
        _required(params, "retention_value")
        body = _pick(
            params,
            {"retention_unit": "retentionUnit", "retention_value": "retentionValue"},
        )
        payload = self._request(
            "PATCH",
            self._cluster_path(params, f"/backup/snapshots/{_seg(snapshot_id)}"),
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"snapshot": payload}

    def _delete_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        self._request(
            "DELETE",
            self._cluster_path(params, f"/backup/snapshots/{_seg(snapshot_id)}"),
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "snapshot_id": params["snapshot_id"]}

    def _list_snapshot_databases(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._cluster_path(
                params, f"/backup/snapshots/{_seg(snapshot_id)}/databases"
            ),
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_snapshot_database(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        database_name = _required(params, "database_name")
        payload = self._request(
            "GET",
            self._cluster_path(
                params,
                f"/backup/snapshots/{_seg(snapshot_id)}/databases/{_seg(database_name)}",
            ),
            credentials,
            version=V_2025_03,
        )
        return {"database": payload}

    def _list_snapshot_collections(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        database_name = _required(params, "database_name")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._cluster_path(
                params,
                f"/backup/snapshots/{_seg(snapshot_id)}/databases/{_seg(database_name)}/collections",
            ),
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_snapshot_collection(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        database_name = _required(params, "database_name")
        collection_name = _required(params, "collection_name")
        payload = self._request(
            "GET",
            self._cluster_path(
                params,
                f"/backup/snapshots/{_seg(snapshot_id)}/databases/{_seg(database_name)}/collections/{_seg(collection_name)}",
            ),
            credentials,
            version=V_2025_03,
        )
        return {"collection": payload}

    def _list_sharded_cluster_snapshots(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/backup/snapshots/shardedClusters"),
            credentials,
            version=V_2023,
        )
        return _results(payload)

    def _get_sharded_cluster_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        payload = self._request(
            "GET",
            self._cluster_path(
                params, f"/backup/snapshots/shardedCluster/{_seg(snapshot_id)}"
            ),
            credentials,
            version=V_2023,
        )
        return {"snapshot": payload}

    def _delete_sharded_cluster_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        self._request(
            "DELETE",
            self._cluster_path(
                params, f"/backup/snapshots/shardedCluster/{_seg(snapshot_id)}"
            ),
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "snapshot_id": params["snapshot_id"]}

    def _list_collection_restore_jobs(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._cluster_path(params, "/collectionRestoreJobs"),
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _create_collection_restore_job(self, params: dict, credentials: dict) -> dict:
        _required(params, "target_group_id")
        _required(params, "target_cluster_name")
        _required(params, "index_strategy")
        _required(params, "write_strategy")
        _typed(params, arrays=("collections", "databases"))
        body = _pick(
            params,
            {
                "target_group_id": "targetGroupId",
                "target_cluster_name": "targetClusterName",
                "index_strategy": "indexStrategy",
                "write_strategy": "writeStrategy",
                "snapshot_id": "snapshotId",
                "point_in_time_utc_seconds": "pointInTimeUtcSeconds",
                "oplog_ts": "oplogTs",
                "oplog_inc": "oplogInc",
                "collections": "collections",
                "databases": "databases",
                "collection_suffix": "collectionSuffix",
                "database_suffix": "databaseSuffix",
            },
        )
        payload = self._request(
            "POST",
            self._cluster_path(params, "/collectionRestoreJobs"),
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"restore_job": payload}

    def _get_collection_restore_job(self, params: dict, credentials: dict) -> dict:
        job_id = _required(params, "job_id")
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/collectionRestoreJobs/{_seg(job_id)}"),
            credentials,
            version=V_2025_03,
        )
        return {"restore_job": payload}

    def _list_collection_restore_job_collections(
        self, params: dict, credentials: dict
    ) -> dict:
        job_id = _required(params, "job_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "state": "state",
                    "source_namespace": "sourceNamespace",
                    "target_namespace": "targetNamespace",
                },
            )
        )
        payload = self._request(
            "GET",
            self._cluster_path(
                params, f"/collectionRestoreJobs/{_seg(job_id)}/collections"
            ),
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_collection_restore_job_collection(
        self, params: dict, credentials: dict
    ) -> dict:
        job_id = _required(params, "job_id")
        source_namespace = _required(params, "source_namespace")
        payload = self._request(
            "GET",
            self._cluster_path(
                params,
                f"/collectionRestoreJobs/{_seg(job_id)}/collections/{_seg(source_namespace)}",
            ),
            credentials,
            version=V_2025_03,
        )
        return {"collection": payload}

    # ---- flex backups -----------------------------------------------------

    def _list_flex_snapshots(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._flex_path(params, "/backup/snapshots"),
            credentials,
            query=query,
            version=V_FLEX,
        )
        return _results(payload)

    def _get_flex_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        payload = self._request(
            "GET",
            self._flex_path(params, f"/backup/snapshots/{_seg(snapshot_id)}"),
            credentials,
            version=V_FLEX,
        )
        return {"snapshot": payload}

    def _download_flex_snapshot(self, params: dict, credentials: dict) -> dict:
        _required(params, "snapshot_id")
        body = _pick(params, {"snapshot_id": "snapshotId"})
        payload = self._request(
            "POST",
            self._flex_path(params, "/backup/download"),
            credentials,
            json_body=body,
            version=V_FLEX,
        )
        return {"download": _scrub_flex_restore_job(payload)}

    def _list_flex_restore_jobs(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._flex_path(params, "/backup/restoreJobs"),
            credentials,
            query=query,
            version=V_FLEX,
        )
        return _results(payload, _scrub_flex_restore_job)

    def _create_flex_restore_job(self, params: dict, credentials: dict) -> dict:
        _required(params, "snapshot_id")
        _required(params, "target_deployment_item_name")
        body = _pick(
            params,
            {
                "snapshot_id": "snapshotId",
                "target_deployment_item_name": "targetDeploymentItemName",
                "target_project_id": "targetProjectId",
            },
        )
        payload = self._request(
            "POST",
            self._flex_path(params, "/backup/restoreJobs"),
            credentials,
            json_body=body,
            version=V_FLEX,
        )
        return {"restore_job": _scrub_flex_restore_job(payload)}

    def _get_flex_restore_job(self, params: dict, credentials: dict) -> dict:
        restore_job_id = _required(params, "restore_job_id")
        payload = self._request(
            "GET",
            self._flex_path(params, f"/backup/restoreJobs/{_seg(restore_job_id)}"),
            credentials,
            version=V_FLEX,
        )
        return {"restore_job": _scrub_flex_restore_job(payload)}

    # ---- monitoring -------------------------------------------------------

    def _download_cluster_log(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        host_name = _required(params, "host_name")
        log_name = _required(params, "log_name")
        if log_name not in _LOG_NAMES:
            raise ExecutionError(
                BAD_REQUEST, f"log_name must be one of {', '.join(_LOG_NAMES)}"
            )
        data = self._download(
            f"/groups/{_seg(group_id)}/clusters/{_seg(host_name)}/logs/{log_name}.gz",
            credentials,
            version=V_2023_02,
            media="gzip",
            query=_pick(params, {"start_date": "startDate", "end_date": "endDate"}),
        )
        text, truncated, size = _text_tail(data)
        return {"log": text, "truncated": truncated, "size_bytes": size}

    def _list_processes(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_process(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}",
            credentials,
            version=V_2023,
        )
        return {"process": payload}

    def _get_process_measurements(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        _required(params, "granularity")
        query = _pick(
            params,
            {
                "granularity": "granularity",
                "period": "period",
                "start": "start",
                "end": "end",
                "metrics": "m",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/measurements",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"measurements": payload}

    def _list_process_databases(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/databases",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_process_database(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        database_name = _required(params, "database_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/databases/{_seg(database_name)}",
            credentials,
            version=V_2023,
        )
        return {"database": payload}

    def _get_process_database_measurements(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        database_name = _required(params, "database_name")
        _required(params, "granularity")
        query = _pick(
            params,
            {
                "granularity": "granularity",
                "period": "period",
                "start": "start",
                "end": "end",
                "metrics": "m",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/databases/{_seg(database_name)}/measurements",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"measurements": payload}

    def _list_process_disks(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/disks",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_process_disk(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        partition_name = _required(params, "partition_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/disks/{_seg(partition_name)}",
            credentials,
            version=V_2023,
        )
        return {"disk": payload}

    def _get_process_disk_measurements(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        partition_name = _required(params, "partition_name")
        _required(params, "granularity")
        query = _pick(
            params,
            {
                "granularity": "granularity",
                "period": "period",
                "start": "start",
                "end": "end",
                "metrics": "m",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/disks/{_seg(partition_name)}/measurements",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"measurements": payload}

    def _list_search_metric_types(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/hosts/{_seg(process_id)}/fts/metrics",
            credentials,
            version=V_2023,
        )
        return {"metrics": payload}

    def _get_search_metrics(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        _required(params, "granularity")
        _required(params, "metrics")
        query = _pick(
            params,
            {
                "granularity": "granularity",
                "period": "period",
                "start": "start",
                "end": "end",
                "metrics": "metrics",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/hosts/{_seg(process_id)}/fts/metrics/measurements",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"measurements": payload}

    def _list_search_namespace_index_metrics(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        database_name = _required(params, "database_name")
        collection_name = _required(params, "collection_name")
        _required(params, "granularity")
        _required(params, "metrics")
        query = _pick(
            params,
            {
                "granularity": "granularity",
                "period": "period",
                "start": "start",
                "end": "end",
                "metrics": "metrics",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/hosts/{_seg(process_id)}/fts/metrics/indexes/{_seg(database_name)}/{_seg(collection_name)}/measurements",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"measurements": payload}

    def _get_search_index_metrics(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        database_name = _required(params, "database_name")
        collection_name = _required(params, "collection_name")
        index_name = _required(params, "index_name")
        _required(params, "granularity")
        _required(params, "metrics")
        query = _pick(
            params,
            {
                "granularity": "granularity",
                "period": "period",
                "start": "start",
                "end": "end",
                "metrics": "metrics",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/hosts/{_seg(process_id)}/fts/metrics/indexes/{_seg(database_name)}/{_seg(collection_name)}/{_seg(index_name)}/measurements",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"measurements": payload}

    def _get_cluster_access_history(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cluster_name = _required(params, "cluster_name")
        query = _pick(
            params,
            {
                "auth_result": "authResult",
                "start": "start",
                "end": "end",
                "ip_address": "ipAddress",
                "n_logs": "nLogs",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/dbAccessHistory/clusters/{_seg(cluster_name)}",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"access_logs": payload}

    def _get_process_access_history(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        hostname = _required(params, "hostname")
        query = _pick(
            params,
            {
                "auth_result": "authResult",
                "start": "start",
                "end": "end",
                "ip_address": "ipAddress",
                "n_logs": "nLogs",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/dbAccessHistory/processes/{_seg(hostname)}",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"access_logs": payload}

    def _get_project_activity_feed(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = _pick(
            params,
            {
                "event_types": "eventType",
                "min_date": "minDate",
                "max_date": "maxDate",
                "cluster_names": "clusterName",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/activityFeed",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return {"activity_feed": payload}

    def _get_org_activity_feed(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = _pick(
            params,
            {"event_types": "eventType", "min_date": "minDate", "max_date": "maxDate"},
        )
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/activityFeed",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return {"activity_feed": payload}

    # ---- collection metrics -----------------------------------------------

    def _list_collection_metric_names(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/collStats/metrics",
            credentials,
            version=V_2023_11,
        )
        return {"metrics": payload}

    def _get_cluster_ranked_namespaces(self, params: dict, credentials: dict) -> dict:
        cluster_view = _required(params, "cluster_view")
        query = _pick(params, {"start": "start", "end": "end", "period": "period"})
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/{_seg(cluster_view)}/collStats/namespaces"),
            credentials,
            query=query,
            version=V_2023_11,
        )
        return {"namespaces": payload}

    def _get_cluster_collection_latency(self, params: dict, credentials: dict) -> dict:
        cluster_view = _required(params, "cluster_view")
        database_name = _required(params, "database_name")
        collection_name = _required(params, "collection_name")
        query = _pick(
            params,
            {"metrics": "metrics", "start": "start", "end": "end", "period": "period"},
        )
        payload = self._request(
            "GET",
            self._cluster_path(
                params,
                f"/{_seg(cluster_view)}/{_seg(database_name)}/{_seg(collection_name)}/collStats/measurements",
            ),
            credentials,
            query=query,
            version=V_2023_11,
        )
        return {"measurements": payload}

    def _get_process_ranked_namespaces(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        query = _pick(params, {"start": "start", "end": "end", "period": "period"})
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/collStats/namespaces",
            credentials,
            query=query,
            version=V_2023_11,
        )
        return {"namespaces": payload}

    def _get_process_collection_latency(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        database_name = _required(params, "database_name")
        collection_name = _required(params, "collection_name")
        query = _pick(
            params,
            {"metrics": "metrics", "start": "start", "end": "end", "period": "period"},
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/{_seg(database_name)}/{_seg(collection_name)}/collStats/measurements",
            credentials,
            query=query,
            version=V_2023_11,
        )
        return {"measurements": payload}

    def _list_pinned_namespaces(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/collStats/pinned"),
            credentials,
            version=V_2023_11,
        )
        return {"pinned": payload}

    def _pin_namespaces(self, params: dict, credentials: dict) -> dict:
        _required(params, "namespaces")
        _typed(params, arrays=("namespaces",))
        body = _pick(params, {"namespaces": "namespaces"})
        payload = self._request(
            "PUT",
            self._cluster_path(params, "/collStats/pinned"),
            credentials,
            json_body=body,
            version=V_2023_11,
        )
        return {"pinned": payload}

    def _add_pinned_namespaces(self, params: dict, credentials: dict) -> dict:
        _required(params, "namespaces")
        _typed(params, arrays=("namespaces",))
        body = _pick(params, {"namespaces": "namespaces"})
        payload = self._request(
            "PATCH",
            self._cluster_path(params, "/collStats/pinned"),
            credentials,
            json_body=body,
            version=V_2023_11,
        )
        return {"pinned": payload}

    def _unpin_namespaces(self, params: dict, credentials: dict) -> dict:
        _required(params, "namespaces")
        _typed(params, arrays=("namespaces",))
        body = _pick(params, {"namespaces": "namespaces"})
        payload = self._request(
            "PATCH",
            self._cluster_path(params, "/collStats/unpin"),
            credentials,
            json_body=body,
            version=V_2023_11,
        )
        return {"pinned": payload}

    # ---- performance advisor ----------------------------------------------

    def _list_drop_index_suggestions(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/performanceAdvisor/dropIndexSuggestions"),
            credentials,
            version=V_2024_08,
        )
        return {"suggestions": payload}

    def _get_schema_advice(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/performanceAdvisor/schemaAdvice"),
            credentials,
            version=V_2024_08,
        )
        return {"advice": payload}

    def _list_cluster_suggested_indexes(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "process_ids": "processIds",
                "namespaces": "namespaces",
                "since": "since",
                "until": "until",
            },
        )
        payload = self._request(
            "GET",
            self._cluster_path(params, "/performanceAdvisor/suggestedIndexes"),
            credentials,
            query=query,
            version=V_2024_08,
        )
        return {"suggested_indexes": payload}

    def _list_slow_query_namespaces(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        query = _pick(params, {"duration": "duration", "since": "since"})
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/performanceAdvisor/namespaces",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"namespaces": payload}

    def _list_slow_queries(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        query = _pick(
            params,
            {
                "duration": "duration",
                "namespaces": "namespaces",
                "n_logs": "nLogs",
                "since": "since",
                "include_metrics": "includeMetrics",
                "include_replica_state": "includeReplicaState",
                "include_op_type": "includeOpType",
            },
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/performanceAdvisor/slowQueryLogs",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"slow_queries": payload}

    def _list_process_suggested_indexes(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        process_id = _required(params, "process_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "duration": "duration",
                    "namespaces": "namespaces",
                    "n_examples": "nExamples",
                    "n_indexes": "nIndexes",
                    "since": "since",
                },
            )
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/processes/{_seg(process_id)}/performanceAdvisor/suggestedIndexes",
            credentials,
            query=query,
            version=V_2023,
        )
        return {"suggested_indexes": payload}

    def _get_managed_slow_ms(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/managedSlowMs",
            credentials,
            version=V_2023,
        )
        return {"managed_slow_ms": payload}

    def _enable_managed_slow_ms(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        self._request(
            "POST",
            f"/groups/{_seg(group_id)}/managedSlowMs/enable",
            credentials,
            version=V_2023,
        )
        return {"enabled": True, "group_id": params["group_id"]}

    def _disable_managed_slow_ms(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/managedSlowMs/disable",
            credentials,
            version=V_2023,
        )
        return {"enabled": False, "group_id": params["group_id"]}

    # ---- query shapes -----------------------------------------------------

    def _list_query_shape_summaries(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "since": "since",
                "until": "until",
                "process_ids": "processIds",
                "namespaces": "namespaces",
                "commands": "commands",
                "n_summaries": "nSummaries",
                "series": "series",
                "query_shape_hashes": "queryShapeHashes",
            },
        )
        payload = self._request(
            "GET",
            self._cluster_path(params, "/queryShapeInsights/summaries"),
            credentials,
            query=query,
            version=V_2025_03,
        )
        return {"summaries": payload}

    def _get_query_shape_details(self, params: dict, credentials: dict) -> dict:
        query_shape_hash = _required(params, "query_shape_hash")
        query = _pick(
            params, {"since": "since", "until": "until", "process_ids": "processIds"}
        )
        payload = self._request(
            "GET",
            self._cluster_path(
                params, f"/queryShapeInsights/{_seg(query_shape_hash)}/details"
            ),
            credentials,
            query=query,
            version=V_2025_03,
        )
        return {"details": payload}

    def _list_query_shapes(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        query.update(_pick(params, {"status": "status"}))
        payload = self._request(
            "GET",
            self._cluster_path(params, "/queryShapes"),
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_query_shape(self, params: dict, credentials: dict) -> dict:
        query_shape_hash = _required(params, "query_shape_hash")
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/queryShapes/{_seg(query_shape_hash)}"),
            credentials,
            version=V_2025_03,
        )
        return {"query_shape": payload}

    def _set_query_shape_status(self, params: dict, credentials: dict) -> dict:
        query_shape_hash = _required(params, "query_shape_hash")
        _required(params, "status")
        body = _pick(params, {"status": "status"})
        payload = self._request(
            "PATCH",
            self._cluster_path(params, f"/queryShapes/{_seg(query_shape_hash)}"),
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"query_shape": payload}

    # ---- cluster settings -------------------------------------------------

    def _get_cluster_adaptive_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/adaptiveSettings"),
            credentials,
            version=V_2025_03,
        )
        return {"adaptive_settings": payload}

    def _update_cluster_adaptive_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        _required(params, "adaptive_settings_overrides")
        _typed(params, objects=("adaptive_settings_overrides",))
        body = _pick(
            params, {"adaptive_settings_overrides": "adaptiveSettingsOverrides"}
        )
        payload = self._request(
            "PATCH",
            self._cluster_path(params, "/adaptiveSettings"),
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"adaptive_settings": payload}

    def _list_overload_simulations(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._cluster_path(params, "/overloadSimulations"),
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _create_overload_simulation(self, params: dict, credentials: dict) -> dict:
        _required(params, "duration_seconds")
        body = _pick(params, {"duration_seconds": "durationSeconds"})
        payload = self._request(
            "POST",
            self._cluster_path(params, "/overloadSimulations"),
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"simulation": payload}

    def _get_overload_simulation(self, params: dict, credentials: dict) -> dict:
        simulation_id = _required(params, "simulation_id")
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/overloadSimulations/{_seg(simulation_id)}"),
            credentials,
            version=V_2025_03,
        )
        return {"simulation": payload}

    def _delete_overload_simulation(self, params: dict, credentials: dict) -> dict:
        simulation_id = _required(params, "simulation_id")
        self._request(
            "DELETE",
            self._cluster_path(params, f"/overloadSimulations/{_seg(simulation_id)}"),
            credentials,
            version=V_2025_03,
        )
        return {"deleted": True, "simulation_id": params["simulation_id"]}

    def _get_global_writes(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "GET",
            self._cluster_path(params, "/globalWrites"),
            credentials,
            version=V_2024_08,
        )
        return {"global_writes": payload}

    def _add_custom_zone_mappings(self, params: dict, credentials: dict) -> dict:
        _required(params, "custom_zone_mappings")
        _typed(params, arrays=("custom_zone_mappings",))
        body = _pick(params, {"custom_zone_mappings": "customZoneMappings"})
        payload = self._request(
            "POST",
            self._cluster_path(params, "/globalWrites/customZoneMapping"),
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"global_writes": payload}

    def _delete_custom_zone_mappings(self, params: dict, credentials: dict) -> dict:
        payload = self._request(
            "DELETE",
            self._cluster_path(params, "/globalWrites/customZoneMapping"),
            credentials,
            version=V_2024_08,
        )
        return {"global_writes": payload}

    def _create_managed_namespace(self, params: dict, credentials: dict) -> dict:
        _required(params, "db")
        _required(params, "collection")
        _required(params, "custom_shard_key")
        body = _pick(
            params,
            {
                "db": "db",
                "collection": "collection",
                "custom_shard_key": "customShardKey",
                "is_custom_shard_key_hashed": "isCustomShardKeyHashed",
                "is_shard_key_unique": "isShardKeyUnique",
                "num_initial_chunks": "numInitialChunks",
                "presplit_hashed_zones": "presplitHashedZones",
            },
        )
        payload = self._request(
            "POST",
            self._cluster_path(params, "/globalWrites/managedNamespaces"),
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"global_writes": payload}

    def _delete_managed_namespace(self, params: dict, credentials: dict) -> dict:
        _required(params, "db")
        _required(params, "collection")
        query = _pick(params, {"db": "db", "collection": "collection"})
        payload = self._request(
            "DELETE",
            self._cluster_path(params, "/globalWrites/managedNamespaces"),
            credentials,
            query=query,
            version=V_2024_08,
        )
        return {"global_writes": payload}

    def _list_online_archives(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        payload = self._request(
            "GET",
            self._cluster_path(params, "/onlineArchives"),
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _create_online_archive(self, params: dict, credentials: dict) -> dict:
        _required(params, "db_name")
        _required(params, "coll_name")
        _required(params, "criteria")
        _typed(
            params,
            objects=(
                "data_process_region",
                "criteria",
                "data_expiration_rule",
                "schedule",
            ),
            arrays=("partition_fields",),
        )
        body = _pick(
            params,
            {
                "db_name": "dbName",
                "coll_name": "collName",
                "collection_type": "collectionType",
                "partition_fields": "partitionFields",
                "data_process_region": "dataProcessRegion",
                "criteria": "criteria",
                "data_expiration_rule": "dataExpirationRule",
                "schedule": "schedule",
                "paused": "paused",
            },
        )
        payload = self._request(
            "POST",
            self._cluster_path(params, "/onlineArchives"),
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"archive": payload}

    def _get_online_archive(self, params: dict, credentials: dict) -> dict:
        archive_id = _required(params, "archive_id")
        payload = self._request(
            "GET",
            self._cluster_path(params, f"/onlineArchives/{_seg(archive_id)}"),
            credentials,
            version=V_2023,
        )
        return {"archive": payload}

    def _update_online_archive(self, params: dict, credentials: dict) -> dict:
        archive_id = _required(params, "archive_id")
        _typed(params, objects=("criteria", "data_expiration_rule", "schedule"))
        body = _pick(
            params,
            {
                "criteria": "criteria",
                "data_expiration_rule": "dataExpirationRule",
                "schedule": "schedule",
                "paused": "paused",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            self._cluster_path(params, f"/onlineArchives/{_seg(archive_id)}"),
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"archive": payload}

    def _delete_online_archive(self, params: dict, credentials: dict) -> dict:
        archive_id = _required(params, "archive_id")
        self._request(
            "DELETE",
            self._cluster_path(params, f"/onlineArchives/{_seg(archive_id)}"),
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "archive_id": params["archive_id"]}

    # ---- data federation --------------------------------------------------

    def _list_federated_databases(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = _pick(params, {"type": "type"})
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/dataFederation",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _create_federated_database(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "name")
        _typed(
            params, objects=("storage", "data_process_region", "cloud_provider_config")
        )
        query = _pick(params, {"skip_role_validation": "skipRoleValidation"})
        body = _pick(
            params,
            {
                "name": "name",
                "storage": "storage",
                "data_process_region": "dataProcessRegion",
                "cloud_provider_config": "cloudProviderConfig",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/dataFederation",
            credentials,
            query=query,
            json_body=body,
            version=V_2023,
        )
        return {"federated_database": payload}

    def _get_federated_database(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        tenant_name = _required(params, "tenant_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/dataFederation/{_seg(tenant_name)}",
            credentials,
            version=V_2023,
        )
        return {"federated_database": payload}

    def _update_federated_database(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        tenant_name = _required(params, "tenant_name")
        _required(params, "skip_role_validation")
        _typed(
            params, objects=("storage", "data_process_region", "cloud_provider_config")
        )
        query = _pick(params, {"skip_role_validation": "skipRoleValidation"})
        body = _pick(
            params,
            {
                "name": "name",
                "storage": "storage",
                "data_process_region": "dataProcessRegion",
                "cloud_provider_config": "cloudProviderConfig",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/dataFederation/{_seg(tenant_name)}",
            credentials,
            query=query,
            json_body=body,
            version=V_2023,
        )
        return {"federated_database": payload}

    def _delete_federated_database(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        tenant_name = _required(params, "tenant_name")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/dataFederation/{_seg(tenant_name)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "tenant_name": params["tenant_name"]}

    def _list_federated_database_limits(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        tenant_name = _required(params, "tenant_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/dataFederation/{_seg(tenant_name)}/limits",
            credentials,
            version=V_2023,
        )
        return _results(payload)

    def _get_federated_database_limit(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        tenant_name = _required(params, "tenant_name")
        limit_name = _required(params, "limit_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/dataFederation/{_seg(tenant_name)}/limits/{_seg(limit_name)}",
            credentials,
            version=V_2023,
        )
        return {"limit": payload}

    def _set_federated_database_limit(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        tenant_name = _required(params, "tenant_name")
        limit_name = _required(params, "limit_name")
        _required(params, "value")
        body = _pick(params, {"value": "value", "overrun_policy": "overrunPolicy"})
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/dataFederation/{_seg(tenant_name)}/limits/{_seg(limit_name)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"limit": payload}

    def _delete_federated_database_limit(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        tenant_name = _required(params, "tenant_name")
        limit_name = _required(params, "limit_name")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/dataFederation/{_seg(tenant_name)}/limits/{_seg(limit_name)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "limit_name": params["limit_name"]}

    def _list_federated_private_endpoints(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/privateNetworkSettings/endpointIds",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _create_federated_private_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "endpoint_id")
        body = _pick(
            params,
            {
                "endpoint_id": "endpointId",
                "provider": "provider",
                "region": "region",
                "comment": "comment",
                "customer_endpoint_dns_name": "customerEndpointDNSName",
                "customer_endpoint_ip_address": "customerEndpointIPAddress",
                "azure_link_id": "azureLinkId",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/privateNetworkSettings/endpointIds",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return _results(payload)

    def _get_federated_private_endpoint(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/privateNetworkSettings/endpointIds/{_seg(endpoint_id)}",
            credentials,
            version=V_2023,
        )
        return {"private_endpoint": payload}

    def _delete_federated_private_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        endpoint_id = _required(params, "endpoint_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/privateNetworkSettings/endpointIds/{_seg(endpoint_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "endpoint_id": params["endpoint_id"]}

    # ---- network ----------------------------------------------------------

    def _list_network_containers(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "provider_name")
        query = self._page_params(params)
        query.update(_pick(params, {"provider_name": "providerName"}))
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/containers",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _list_all_network_containers(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/containers/all",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _create_network_container(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        body = _object(params, "container")
        _required(body, "providerName")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/containers",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"container": payload}

    def _get_network_container(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        container_id = _required(params, "container_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/containers/{_seg(container_id)}",
            credentials,
            version=V_2023,
        )
        return {"container": payload}

    def _update_network_container(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        container_id = _required(params, "container_id")
        body = _object(params, "container")
        _required(body, "providerName")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/containers/{_seg(container_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"container": payload}

    def _delete_network_container(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        container_id = _required(params, "container_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/containers/{_seg(container_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "container_id": params["container_id"]}

    def _list_network_peers(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        query.update(_pick(params, {"provider_name": "providerName"}))
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/peers",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _create_network_peer(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        body = _object(params, "peer")
        _required(body, "providerName")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/peers",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"peer": payload}

    def _get_network_peer(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        peer_id = _required(params, "peer_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/peers/{_seg(peer_id)}",
            credentials,
            version=V_2023,
        )
        return {"peer": payload}

    def _update_network_peer(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        peer_id = _required(params, "peer_id")
        body = _object(params, "peer")
        _required(body, "providerName")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/peers/{_seg(peer_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"peer": payload}

    def _delete_network_peer(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        peer_id = _required(params, "peer_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/peers/{_seg(peer_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "peer_id": params["peer_id"]}

    def _list_private_endpoint_services(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/privateEndpoint/{_seg(cloud_provider)}/endpointService",
            credentials,
            version=V_2023,
        )
        return _results(payload)

    def _create_private_endpoint_service(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "provider_name")
        _required(params, "region")
        _typed(params, arrays=("supported_remote_regions",))
        body = _pick(
            params,
            {
                "provider_name": "providerName",
                "region": "region",
                "port_mapping_enabled": "portMappingEnabled",
                "supported_remote_regions": "supportedRemoteRegions",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/privateEndpoint/endpointService",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"endpoint_service": payload}

    def _get_private_endpoint_service(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_service_id = _required(params, "endpoint_service_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/privateEndpoint/{_seg(cloud_provider)}/endpointService/{_seg(endpoint_service_id)}",
            credentials,
            version=V_2023,
        )
        return {"endpoint_service": payload}

    def _update_private_endpoint_service(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        endpoint_service_id = _required(params, "endpoint_service_id")
        _required(params, "cloud_provider")
        _typed(params, arrays=("supported_remote_regions",))
        body = _pick(
            params,
            {
                "cloud_provider": "cloudProvider",
                "supported_remote_regions": "supportedRemoteRegions",
            },
        )
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/privateEndpoint/endpointService/{_seg(endpoint_service_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"endpoint_service": payload}

    def _delete_private_endpoint_service(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_service_id = _required(params, "endpoint_service_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/privateEndpoint/{_seg(cloud_provider)}/endpointService/{_seg(endpoint_service_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "endpoint_service_id": params["endpoint_service_id"]}

    def _create_private_endpoint(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_service_id = _required(params, "endpoint_service_id")
        body = _object(params, "endpoint")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/privateEndpoint/{_seg(cloud_provider)}/endpointService/{_seg(endpoint_service_id)}/endpoint",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"endpoint": payload}

    def _get_private_endpoint(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_service_id = _required(params, "endpoint_service_id")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/privateEndpoint/{_seg(cloud_provider)}/endpointService/{_seg(endpoint_service_id)}/endpoint/{_seg(endpoint_id)}",
            credentials,
            version=V_2023,
        )
        return {"endpoint": payload}

    def _delete_private_endpoint(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_service_id = _required(params, "endpoint_service_id")
        endpoint_id = _required(params, "endpoint_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/privateEndpoint/{_seg(cloud_provider)}/endpointService/{_seg(endpoint_service_id)}/endpoint/{_seg(endpoint_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "endpoint_id": params["endpoint_id"]}

    def _get_private_endpoint_regional_mode(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/privateEndpoint/regionalMode",
            credentials,
            version=V_2023,
        )
        return {"regional_mode": payload}

    def _set_private_endpoint_regional_mode(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "enabled")
        body = _pick(params, {"enabled": "enabled"})
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/privateEndpoint/regionalMode",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"regional_mode": payload}

    # ---- security ---------------------------------------------------------

    def _get_audit_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET", f"/groups/{_seg(group_id)}/auditLog", credentials, version=V_2023
        )
        return {"audit_config": payload}

    def _update_audit_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        body = _pick(
            params,
            {
                "enabled": "enabled",
                "audit_authorization_success": "auditAuthorizationSuccess",
                "audit_filter": "auditFilter",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/auditLog",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"audit_config": payload}

    def _list_cloud_provider_access_roles(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/cloudProviderAccess",
            credentials,
            version=V_2023,
        )
        return {"roles": payload}

    def _create_cloud_provider_access_role(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "provider_name")
        body = _pick(
            params,
            {
                "provider_name": "providerName",
                "atlas_azure_app_id": "atlasAzureAppId",
                "service_principal_id": "servicePrincipalId",
                "tenant_id": "tenantId",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/cloudProviderAccess",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"role": payload}

    def _get_cloud_provider_access_role(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        role_id = _required(params, "role_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/cloudProviderAccess/{_seg(role_id)}",
            credentials,
            version=V_2023,
        )
        return {"role": payload}

    def _authorize_cloud_provider_access_role(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        role_id = _required(params, "role_id")
        _required(params, "provider_name")
        body = _pick(
            params,
            {
                "provider_name": "providerName",
                "iam_assumed_role_arn": "iamAssumedRoleArn",
                "atlas_azure_app_id": "atlasAzureAppId",
                "service_principal_id": "servicePrincipalId",
                "tenant_id": "tenantId",
            },
        )
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/cloudProviderAccess/{_seg(role_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"role": payload}

    def _deauthorize_cloud_provider_access_role(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        role_id = _required(params, "role_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/cloudProviderAccess/{_seg(cloud_provider)}/{_seg(role_id)}",
            credentials,
            version=V_2023,
        )
        return {"deauthorized": True, "role_id": params["role_id"]}

    def _get_encryption_at_rest(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/encryptionAtRest",
            credentials,
            version=V_2023,
        )
        return {"encryption_at_rest": _scrub_encryption_at_rest(payload)}

    def _update_encryption_at_rest(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _typed(params, objects=("aws_kms", "azure_key_vault", "google_cloud_kms"))
        body = _pick(
            params,
            {
                "aws_kms": "awsKms",
                "azure_key_vault": "azureKeyVault",
                "google_cloud_kms": "googleCloudKms",
                "enabled_for_search_nodes": "enabledForSearchNodes",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/encryptionAtRest",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"encryption_at_rest": _scrub_encryption_at_rest(payload)}

    def _list_encryption_private_endpoints(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/encryptionAtRest/{_seg(cloud_provider)}/privateEndpoints",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _create_encryption_private_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        _required(params, "region_name")
        body = _pick(params, {"region_name": "regionName"})
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/encryptionAtRest/{_seg(cloud_provider)}/privateEndpoints",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"private_endpoint": payload}

    def _get_encryption_private_endpoint(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/encryptionAtRest/{_seg(cloud_provider)}/privateEndpoints/{_seg(endpoint_id)}",
            credentials,
            version=V_2023,
        )
        return {"private_endpoint": payload}

    def _delete_encryption_private_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        cloud_provider = _required(params, "cloud_provider")
        endpoint_id = _required(params, "endpoint_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/encryptionAtRest/{_seg(cloud_provider)}/privateEndpoints/{_seg(endpoint_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "endpoint_id": params["endpoint_id"]}

    def _get_user_security(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET", f"/groups/{_seg(group_id)}/userSecurity", credentials, version=V_2023
        )
        return {"user_security": _scrub_user_security(payload)}

    def _update_user_security(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _typed(params, objects=("ldap", "customer_x509"))
        body = _pick(params, {"ldap": "ldap", "customer_x509": "customerX509"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/userSecurity",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"user_security": _scrub_user_security(payload)}

    def _verify_ldap_configuration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "hostname")
        _required(params, "port")
        _required(params, "bind_username")
        _required(params, "bind_password")
        body = _pick(
            params,
            {
                "hostname": "hostname",
                "port": "port",
                "bind_username": "bindUsername",
                "bind_password": "bindPassword",
                "ca_certificate": "caCertificate",
                "authz_query_template": "authzQueryTemplate",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/userSecurity/ldap/verify",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"verification": _scrub_ldap_verification(payload)}

    def _get_ldap_verification(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        request_id = _required(params, "request_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/userSecurity/ldap/verify/{_seg(request_id)}",
            credentials,
            version=V_2023,
        )
        return {"verification": _scrub_ldap_verification(payload)}

    def _delete_ldap_user_dn_mapping(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/userSecurity/ldap/userToDNMapping",
            credentials,
            version=V_2023,
        )
        return {"user_security": _scrub_user_security(payload)}

    def _disable_customer_x509(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/userSecurity/customerX509",
            credentials,
            version=V_2023,
        )
        return {"user_security": _scrub_user_security(payload)}

    def _list_database_user_certs(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        username = _required(params, "username")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/databaseUsers/{_seg(username)}/certs",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    # ---- integrations -----------------------------------------------------

    def _list_integrations(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/integrations",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload, _scrub_integration)

    def _get_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_type = _required(params, "integration_type")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/integrations/{_seg(integration_type)}",
            credentials,
            version=V_2023,
        )
        return {"integration": _scrub_integration(payload)}

    def _create_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_type = _required(params, "integration_type")
        body = _object(params, "integration")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/integrations/{_seg(integration_type)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return _results(payload, _scrub_integration)

    def _update_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_type = _required(params, "integration_type")
        body = _object(params, "integration")
        payload = self._request(
            "PUT",
            f"/groups/{_seg(group_id)}/integrations/{_seg(integration_type)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return _results(payload, _scrub_integration)

    def _delete_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_type = _required(params, "integration_type")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/integrations/{_seg(integration_type)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "integration_type": params["integration_type"]}

    def _list_log_integrations(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        query.update(_pick(params, {"integration_type": "integrationType"}))
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/logIntegrations",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload, _scrub_log_integration)

    def _create_log_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        body = _object(params, "integration")
        _required(body, "type")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/logIntegrations",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"integration": _scrub_log_integration(payload)}

    def _get_log_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_id = _required(params, "integration_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/logIntegrations/{_seg(integration_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"integration": _scrub_log_integration(payload)}

    def _update_log_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_id = _required(params, "integration_id")
        body = _object(params, "integration")
        _required(body, "type")
        payload = self._request(
            "PUT",
            f"/groups/{_seg(group_id)}/logIntegrations/{_seg(integration_id)}",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"integration": _scrub_log_integration(payload)}

    def _delete_log_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_id = _required(params, "integration_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/logIntegrations/{_seg(integration_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"deleted": True, "integration_id": params["integration_id"]}

    def _list_org_log_integrations(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/logIntegrations",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload, _scrub_log_integration)

    def _create_org_log_integration(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        body = _object(params, "integration")
        _required(body, "type")
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/logIntegrations",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"integration": _scrub_log_integration(payload)}

    def _get_org_log_integration(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        integration_id = _required(params, "integration_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/logIntegrations/{_seg(integration_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"integration": _scrub_log_integration(payload)}

    def _update_org_log_integration(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        integration_id = _required(params, "integration_id")
        body = _object(params, "integration")
        _required(body, "type")
        payload = self._request(
            "PUT",
            f"/orgs/{_seg(org_id)}/logIntegrations/{_seg(integration_id)}",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"integration": _scrub_log_integration(payload)}

    def _delete_org_log_integration(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        integration_id = _required(params, "integration_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/logIntegrations/{_seg(integration_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"deleted": True, "integration_id": params["integration_id"]}

    def _list_metric_integrations(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "integration_type": "integrationType",
                    "provider_type": "providerType",
                },
            )
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/metricIntegrations",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload, _scrub_metric_integration)

    def _create_metric_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        body = _object(params, "integration")
        _required(body, "integrationType")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/metricIntegrations",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"integration": _scrub_metric_integration(payload)}

    def _get_metric_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_id = _required(params, "integration_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/metricIntegrations/{_seg(integration_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"integration": _scrub_metric_integration(payload)}

    def _update_metric_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_id = _required(params, "integration_id")
        body = _object(params, "integration")
        _required(body, "integrationType")
        payload = self._request(
            "PUT",
            f"/groups/{_seg(group_id)}/metricIntegrations/{_seg(integration_id)}",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"integration": _scrub_metric_integration(payload)}

    def _delete_metric_integration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        integration_id = _required(params, "integration_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/metricIntegrations/{_seg(integration_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"deleted": True, "integration_id": params["integration_id"]}

    # ---- maintenance ------------------------------------------------------

    def _get_maintenance_window(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/maintenanceWindow",
            credentials,
            version=V_2023,
        )
        return {"maintenance_window": payload}

    def _update_maintenance_window(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _typed(params, objects=("protected_hours",))
        body = _pick(
            params,
            {
                "day_of_week": "dayOfWeek",
                "hour_of_day": "hourOfDay",
                "start_asap": "startASAP",
                "auto_defer_once_enabled": "autoDeferOnceEnabled",
                "protected_hours": "protectedHours",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/maintenanceWindow",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"maintenance_window": payload}

    def _reset_maintenance_window(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/maintenanceWindow",
            credentials,
            version=V_2023,
        )
        return {"reset": True, "group_id": params["group_id"]}

    def _toggle_maintenance_auto_defer(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/maintenanceWindow/autoDefer",
            credentials,
            version=V_2023,
        )
        return {"maintenance_window": payload}

    def _defer_maintenance(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/maintenanceWindow/defer",
            credentials,
            version=V_2023,
        )
        return {"maintenance_window": payload}

    def _get_org_maintenance_settings(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/maintenanceSettings",
            credentials,
            version=V_2025_03,
        )
        return {"maintenance_settings": payload}

    def _update_org_maintenance_settings(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        _required(params, "wave_assignment_mode")
        body = _pick(params, {"wave_assignment_mode": "waveAssignmentMode"})
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/maintenanceSettings",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"maintenance_settings": payload}

    def _reset_org_maintenance_settings(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/maintenanceSettings:reset",
            credentials,
            version=V_2025_03,
        )
        return {"maintenance_settings": payload}

    def _get_org_delegation_settings(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/delegationSettings",
            credentials,
            version=V_2025_03,
        )
        return {"delegation_settings": payload}

    def _update_org_delegation_settings(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        body = _pick(
            params,
            {
                "delegated_mcp_access": "delegatedMcpAccess",
                "delegated_partner_access": "delegatedPartnerAccess",
                "idle_refresh_token_lifetime": "idleRefreshTokenLifetime",
                "maximum_refresh_token_lifetime": "maximumRefreshTokenLifetime",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/delegationSettings",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"delegation_settings": payload}

    def _get_project_settings(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "GET", f"/groups/{_seg(group_id)}/settings", credentials, version=V_2023
        )
        return {"settings": payload}

    def _update_project_settings(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        body = _pick(
            params,
            {
                "is_collect_database_specifics_statistics_enabled": "isCollectDatabaseSpecificsStatisticsEnabled",
                "is_data_explorer_enabled": "isDataExplorerEnabled",
                "is_data_explorer_gen_ai_features_enabled": "isDataExplorerGenAIFeaturesEnabled",
                "is_data_explorer_gen_ai_sample_document_passing_enabled": "isDataExplorerGenAISampleDocumentPassingEnabled",
                "is_data_validation_enabled": "isDataValidationEnabled",
                "is_extended_storage_sizes_enabled": "isExtendedStorageSizesEnabled",
                "is_performance_advisor_enabled": "isPerformanceAdvisorEnabled",
                "is_realtime_performance_panel_enabled": "isRealtimePerformancePanelEnabled",
                "is_schema_advisor_enabled": "isSchemaAdvisorEnabled",
                "is_cluster_ai_assistant_enabled": "isClusterAiAssistantEnabled",
                "is_atlas_home_page_ai_assistant_enabled": "isAtlasHomePageAiAssistantEnabled",
                "is_native_reranking_enabled": "isNativeRerankingEnabled",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/settings",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"settings": payload}

    def _migrate_project(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "destination_org_id")
        body = _pick(params, {"destination_org_id": "destinationOrgId"})
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}:migrate",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"project": payload}

    # ---- live migration ---------------------------------------------------

    def _list_migration_available_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/liveMigrations/availableProjects",
            credentials,
            version=V_2023,
        )
        return _results(payload)

    def _delete_migration_link_token(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/liveMigrations/linkTokens",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "org_id": params["org_id"]}

    def _validate_live_migration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "source")
        _required(params, "destination")
        _required(params, "migration_hosts")
        _required(params, "drop_enabled")
        _typed(
            params,
            objects=("source", "destination", "sharding"),
            arrays=("migration_hosts",),
        )
        body = _pick(
            params,
            {
                "source": "source",
                "destination": "destination",
                "migration_hosts": "migrationHosts",
                "drop_enabled": "dropEnabled",
                "sharding": "sharding",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/liveMigrations/validate",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"validation": payload}

    def _get_live_migration_validation(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        validation_id = _required(params, "validation_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/liveMigrations/validate/{_seg(validation_id)}",
            credentials,
            version=V_2023,
        )
        return {"validation": payload}

    def _create_live_migration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "source")
        _required(params, "destination")
        _required(params, "migration_hosts")
        _required(params, "drop_enabled")
        _typed(
            params,
            objects=("source", "destination", "sharding"),
            arrays=("migration_hosts",),
        )
        body = _pick(
            params,
            {
                "source": "source",
                "destination": "destination",
                "migration_hosts": "migrationHosts",
                "drop_enabled": "dropEnabled",
                "sharding": "sharding",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/liveMigrations",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"live_migration": payload}

    def _get_live_migration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        live_migration_id = _required(params, "live_migration_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/liveMigrations/{_seg(live_migration_id)}",
            credentials,
            version=V_2023,
        )
        return {"live_migration": payload}

    def _cutover_live_migration(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        live_migration_id = _required(params, "live_migration_id")
        self._request(
            "PUT",
            f"/groups/{_seg(group_id)}/liveMigrations/{_seg(live_migration_id)}/cutover",
            credentials,
            version=V_2023,
        )
        return {
            "cutover_started": True,
            "live_migration_id": params["live_migration_id"],
        }

    # ---- api keys ---------------------------------------------------------

    def _list_org_api_keys(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/apiKeys",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload, _scrub_api_key)

    def _create_org_api_key(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        _required(params, "description")
        _required(params, "roles")
        _typed(params, arrays=("roles",))
        body = _pick(params, {"description": "desc", "roles": "roles"})
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/apiKeys",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"api_key": _scrub_api_key(payload)}

    def _get_org_api_key(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        api_user_id = _required(params, "api_user_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/apiKeys/{_seg(api_user_id)}",
            credentials,
            version=V_2023,
        )
        return {"api_key": _scrub_api_key(payload)}

    def _update_org_api_key(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        api_user_id = _required(params, "api_user_id")
        _typed(params, arrays=("roles",))
        body = _pick(params, {"description": "desc", "roles": "roles"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/apiKeys/{_seg(api_user_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"api_key": _scrub_api_key(payload)}

    def _delete_org_api_key(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        api_user_id = _required(params, "api_user_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/apiKeys/{_seg(api_user_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "api_user_id": params["api_user_id"]}

    def _list_api_key_access_list(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        api_user_id = _required(params, "api_user_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/apiKeys/{_seg(api_user_id)}/accessList",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _add_api_key_access_entries(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        api_user_id = _required(params, "api_user_id")
        body = _to_camel_access_entries(_required(params, "entries"))
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/apiKeys/{_seg(api_user_id)}/accessList",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return _results(payload)

    def _get_api_key_access_entry(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        api_user_id = _required(params, "api_user_id")
        ip_address = _required(params, "ip_address")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/apiKeys/{_seg(api_user_id)}/accessList/{_seg(ip_address)}",
            credentials,
            version=V_2023,
        )
        return {"entry": payload}

    def _delete_api_key_access_entry(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        api_user_id = _required(params, "api_user_id")
        ip_address = _required(params, "ip_address")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/apiKeys/{_seg(api_user_id)}/accessList/{_seg(ip_address)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "ip_address": params["ip_address"]}

    def _list_project_api_keys(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/apiKeys",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload, _scrub_api_key)

    def _create_project_api_key(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "description")
        _required(params, "roles")
        _typed(params, arrays=("roles",))
        body = _pick(params, {"description": "desc", "roles": "roles"})
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/apiKeys",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"api_key": _scrub_api_key(payload)}

    def _assign_project_api_key(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        api_user_id = _required(params, "api_user_id")
        _required(params, "roles")
        body = [_pick(params, {"roles": "roles"})]
        self._request(
            "POST",
            f"/groups/{_seg(group_id)}/apiKeys/{_seg(api_user_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"assigned": True, "api_user_id": params["api_user_id"]}

    def _update_project_api_key_roles(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        api_user_id = _required(params, "api_user_id")
        _typed(params, arrays=("roles",))
        body = _pick(params, {"description": "desc", "roles": "roles"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/apiKeys/{_seg(api_user_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"api_key": _scrub_api_key(payload)}

    def _remove_project_api_key(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        api_user_id = _required(params, "api_user_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/apiKeys/{_seg(api_user_id)}",
            credentials,
            version=V_2023,
        )
        return {"removed": True, "api_user_id": params["api_user_id"]}

    # ---- service accounts -------------------------------------------------

    def _list_org_service_accounts(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        query.update(_pick(params, {"include_system_managed": "includeSystemManaged"}))
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/serviceAccounts",
            credentials,
            query=query,
            version=V_2024_08,
        )
        return _results(payload, _scrub_service_account)

    def _create_org_service_account(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        _required(params, "name")
        _required(params, "description")
        _required(params, "roles")
        _typed(params, arrays=("roles",))
        body = _pick(
            params,
            {
                "name": "name",
                "description": "description",
                "roles": "roles",
                "secret_expires_after_hours": "secretExpiresAfterHours",
                "without_initial_secret": "withoutInitialSecret",
            },
        )
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/serviceAccounts",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"service_account": _scrub_service_account(payload)}

    def _get_org_service_account(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}",
            credentials,
            version=V_2024_08,
        )
        return {"service_account": _scrub_service_account(payload)}

    def _update_org_service_account(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        _typed(params, arrays=("roles",))
        body = _pick(
            params, {"name": "name", "description": "description", "roles": "roles"}
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"service_account": _scrub_service_account(payload)}

    def _delete_org_service_account(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}",
            credentials,
            version=V_2024_08,
        )
        return {"deleted": True, "client_id": params["client_id"]}

    def _list_org_service_account_access_list(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}/accessList",
            credentials,
            query=query,
            version=V_2024_08,
        )
        return _results(payload)

    def _add_org_service_account_access_entries(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        body = _to_camel_access_entries(_required(params, "entries"))
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}/accessList",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return _results(payload)

    def _delete_org_service_account_access_entry(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        ip_address = _required(params, "ip_address")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}/accessList/{_seg(ip_address)}",
            credentials,
            version=V_2024_08,
        )
        return {"deleted": True, "ip_address": params["ip_address"]}

    def _create_org_service_account_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        _required(params, "secret_expires_after_hours")
        body = _pick(params, {"secret_expires_after_hours": "secretExpiresAfterHours"})
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}/secrets",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"secret": _scrub_secret(payload)}

    def _delete_org_service_account_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        secret_id = _required(params, "secret_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}/secrets/{_seg(secret_id)}",
            credentials,
            version=V_2024_08,
        )
        return {"deleted": True, "secret_id": params["secret_id"]}

    def _list_org_service_account_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _required(params, "org_id")
        client_id = _required(params, "client_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/serviceAccounts/{_seg(client_id)}/groups",
            credentials,
            query=query,
            version=V_2024_08,
        )
        return _results(payload)

    def _list_project_service_accounts(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        query.update(_pick(params, {"include_system_managed": "includeSystemManaged"}))
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/serviceAccounts",
            credentials,
            query=query,
            version=V_2024_08,
        )
        return _results(payload, _scrub_service_account)

    def _create_project_service_account(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "name")
        _required(params, "description")
        _required(params, "roles")
        _typed(params, arrays=("roles",))
        body = _pick(
            params,
            {
                "name": "name",
                "description": "description",
                "roles": "roles",
                "secret_expires_after_hours": "secretExpiresAfterHours",
                "without_initial_secret": "withoutInitialSecret",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/serviceAccounts",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"service_account": _scrub_service_account(payload)}

    def _get_project_service_account(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}",
            credentials,
            version=V_2024_08,
        )
        return {"service_account": _scrub_service_account(payload)}

    def _update_project_service_account(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        _typed(params, arrays=("roles",))
        body = _pick(
            params, {"name": "name", "description": "description", "roles": "roles"}
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"service_account": _scrub_service_account(payload)}

    def _delete_project_service_account(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}",
            credentials,
            version=V_2024_08,
        )
        return {"deleted": True, "client_id": params["client_id"]}

    def _list_project_service_account_access_list(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}/accessList",
            credentials,
            query=query,
            version=V_2024_08,
        )
        return _results(payload)

    def _add_project_service_account_access_entries(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        body = _to_camel_access_entries(_required(params, "entries"))
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}/accessList",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return _results(payload)

    def _delete_project_service_account_access_entry(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        ip_address = _required(params, "ip_address")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}/accessList/{_seg(ip_address)}",
            credentials,
            version=V_2024_08,
        )
        return {"deleted": True, "ip_address": params["ip_address"]}

    def _create_project_service_account_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        _required(params, "secret_expires_after_hours")
        body = _pick(params, {"secret_expires_after_hours": "secretExpiresAfterHours"})
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}/secrets",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"secret": _scrub_secret(payload)}

    def _delete_project_service_account_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        secret_id = _required(params, "secret_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}/secrets/{_seg(secret_id)}",
            credentials,
            version=V_2024_08,
        )
        return {"deleted": True, "secret_id": params["secret_id"]}

    def _assign_project_service_account(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        client_id = _required(params, "client_id")
        _required(params, "roles")
        _typed(params, arrays=("roles",))
        body = _pick(params, {"roles": "roles"})
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/serviceAccounts/{_seg(client_id)}:invite",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"service_account": _scrub_service_account(payload)}

    # ---- billing extras ---------------------------------------------------

    def _list_invoice_reports(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        invoice_id = _required(params, "invoice_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/invoices/{_seg(invoice_id)}/reports",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _create_invoice_report(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        invoice_id = _required(params, "invoice_id")
        _required(params, "report_type")
        _required(params, "report_format")
        body = _pick(
            params,
            {
                "report_type": "reportType",
                "report_format": "reportFormat",
                "format_spec_version": "formatSpecVersion",
            },
        )
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/invoices/{_seg(invoice_id)}/reports",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"report": payload}

    def _get_invoice_report(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        invoice_id = _required(params, "invoice_id")
        report_id = _required(params, "report_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/invoices/{_seg(invoice_id)}/reports/{_seg(report_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"report": payload}

    def _get_associated_invoices(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = _pick(
            params,
            {
                "month": "month",
                "year": "year",
                "include_linked_orgs": "includeLinkedOrgs",
            },
        )
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/associatedInvoices",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return {"invoices": payload}

    # ---- resource policies ------------------------------------------------

    def _list_resource_policies(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/resourcePolicies",
            credentials,
            version=V_2024_08,
        )
        return _results(payload)

    def _create_resource_policy(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        _required(params, "name")
        _required(params, "policies")
        _typed(params, arrays=("policies",))
        body = _pick(
            params,
            {"name": "name", "description": "description", "policies": "policies"},
        )
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/resourcePolicies",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"resource_policy": payload}

    def _validate_resource_policy(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        _required(params, "name")
        _required(params, "policies")
        _typed(params, arrays=("policies",))
        body = _pick(
            params,
            {"name": "name", "description": "description", "policies": "policies"},
        )
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/resourcePolicies:validate",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"resource_policy": payload}

    def _get_resource_policy(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        resource_policy_id = _required(params, "resource_policy_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/resourcePolicies/{_seg(resource_policy_id)}",
            credentials,
            version=V_2024_08,
        )
        return {"resource_policy": payload}

    def _update_resource_policy(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        resource_policy_id = _required(params, "resource_policy_id")
        _typed(params, arrays=("policies",))
        body = _pick(
            params,
            {"name": "name", "description": "description", "policies": "policies"},
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/resourcePolicies/{_seg(resource_policy_id)}",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"resource_policy": payload}

    def _delete_resource_policy(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        resource_policy_id = _required(params, "resource_policy_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/resourcePolicies/{_seg(resource_policy_id)}",
            credentials,
            version=V_2024_08,
        )
        return {"deleted": True, "resource_policy_id": params["resource_policy_id"]}

    def _list_non_compliant_resources(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/nonCompliantResources",
            credentials,
            version=V_2024_08,
        )
        return _results(payload)

    # ---- rate limits ------------------------------------------------------

    def _list_rate_limits(self, params: dict, credentials: dict) -> dict:
        query = self._page_params(params)
        query.update(
            _pick(
                params,
                {
                    "group_id": "groupId",
                    "org_id": "orgId",
                    "user_id": "userId",
                    "ip_address": "ipAddress",
                    "name": "name",
                    "endpoint_path": "endpointPath",
                },
            )
        )
        payload = self._request(
            "GET", "/rateLimits", credentials, query=query, version=V_2025_03
        )
        return _results(payload)

    def _get_rate_limit(self, params: dict, credentials: dict) -> dict:
        endpoint_set_id = _required(params, "endpoint_set_id")
        query = _pick(
            params,
            {
                "group_id": "groupId",
                "org_id": "orgId",
                "user_id": "userId",
                "ip_address": "ipAddress",
            },
        )
        payload = self._request(
            "GET",
            f"/rateLimits/{_seg(endpoint_set_id)}",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return {"rate_limit": payload}

    # ---- streams ----------------------------------------------------------

    def _list_stream_workspaces(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams",
            credentials,
            query=query,
            version=V_2023_02,
        )
        return _results(payload, _scrub_stream_workspace)

    def _get_stream_workspace(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        query = _pick(params, {"include_connections": "includeConnections"})
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}",
            credentials,
            query=query,
            version=V_2023_02,
        )
        return {"workspace": _scrub_stream_workspace(payload)}

    def _create_stream_workspace(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "name")
        _required(params, "data_process_region")
        _typed(
            params,
            objects=("data_process_region", "stream_config", "sample_connections"),
            arrays=("failover_regions",),
        )
        body = _pick(
            params,
            {
                "name": "name",
                "data_process_region": "dataProcessRegion",
                "stream_config": "streamConfig",
                "failover_regions": "failoverRegions",
                "sample_connections": "sampleConnections",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams",
            credentials,
            json_body=body,
            version=V_2023_02,
        )
        return {"workspace": _scrub_stream_workspace(payload)}

    def _create_sample_stream_workspace(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "name")
        _required(params, "data_process_region")
        _typed(params, objects=("data_process_region", "stream_config"))
        body = _pick(
            params,
            {
                "name": "name",
                "data_process_region": "dataProcessRegion",
                "stream_config": "streamConfig",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams:withSampleConnections",
            credentials,
            json_body=body,
            version=V_2024_08,
        )
        return {"workspace": _scrub_stream_workspace(payload)}

    def _update_stream_workspace(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        _typed(
            params,
            objects=("stream_config", "processor_status"),
            arrays=("failover_regions",),
        )
        body = _pick(
            params,
            {
                "cloud_provider": "cloudProvider",
                "region": "region",
                "stream_config": "streamConfig",
                "failover_regions": "failoverRegions",
                "processor_status": "processorStatus",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}",
            credentials,
            json_body=body,
            version=V_2023_02,
        )
        return {"workspace": _scrub_stream_workspace(payload)}

    def _delete_stream_workspace(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}",
            credentials,
            version=V_2023_02,
        )
        return {"deleted": True, "workspace_name": params["workspace_name"]}

    def _list_stream_connections(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections",
            credentials,
            query=query,
            version=V_2023_02,
        )
        return _results(payload, _scrub_stream_connection)

    def _get_stream_connection(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        connection_name = _required(params, "connection_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections/{_seg(connection_name)}",
            credentials,
            version=V_2023_02,
        )
        return {"connection": _scrub_stream_connection(payload)}

    def _create_stream_connection(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        body = _object(params, "connection")
        _required(body, "type")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections",
            credentials,
            json_body=body,
            version=V_2023_02,
        )
        return {"connection": _scrub_stream_connection(payload)}

    def _update_stream_connection(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        connection_name = _required(params, "connection_name")
        body = _object(params, "connection")
        _required(body, "type")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections/{_seg(connection_name)}",
            credentials,
            json_body=body,
            version=V_2023_02,
        )
        return {"connection": _scrub_stream_connection(payload)}

    def _delete_stream_connection(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        connection_name = _required(params, "connection_name")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections/{_seg(connection_name)}",
            credentials,
            version=V_2023_02,
        )
        return {"deleted": True, "connection_name": params["connection_name"]}

    def _list_stream_failover_connections(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        connection_name = _required(params, "connection_name")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections/{_seg(connection_name)}/failoverConnections",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload, _scrub_stream_connection)

    def _get_stream_failover_connection(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        connection_name = _required(params, "connection_name")
        failover_connection_id = _required(params, "failover_connection_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections/{_seg(connection_name)}/failoverConnections/{_seg(failover_connection_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"connection": _scrub_stream_connection(payload)}

    def _create_stream_failover_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        connection_name = _required(params, "connection_name")
        body = _object(params, "connection")
        _required(body, "type")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections/{_seg(connection_name)}/failoverConnections",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"connection": _scrub_stream_connection(payload)}

    def _update_stream_failover_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        connection_name = _required(params, "connection_name")
        failover_connection_id = _required(params, "failover_connection_id")
        body = _object(params, "connection")
        _required(body, "type")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections/{_seg(connection_name)}/failoverConnections/{_seg(failover_connection_id)}",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"connection": _scrub_stream_connection(payload)}

    def _delete_stream_failover_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        connection_name = _required(params, "connection_name")
        failover_connection_id = _required(params, "failover_connection_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/connections/{_seg(connection_name)}/failoverConnections/{_seg(failover_connection_id)}",
            credentials,
            version=V_2025_03,
        )
        return {
            "deleted": True,
            "failover_connection_id": params["failover_connection_id"],
        }

    def _list_stream_processors(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/processors",
            credentials,
            query=query,
            version=V_2024_05,
        )
        return _results(payload)

    def _get_stream_processor(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        processor_name = _required(params, "processor_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/processor/{_seg(processor_name)}",
            credentials,
            version=V_2024_05,
        )
        return {"processor": payload}

    def _create_stream_processor(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        _required(params, "name")
        _required(params, "pipeline")
        _typed(params, objects=("options",), arrays=("pipeline",))
        body = _pick(
            params,
            {
                "name": "name",
                "pipeline": "pipeline",
                "options": "options",
                "tier": "tier",
                "failover_enabled": "failoverEnabled",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/processor",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"processor": payload}

    def _update_stream_processor(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        processor_name = _required(params, "processor_name")
        _typed(params, objects=("options",), arrays=("pipeline",))
        body = _pick(
            params,
            {
                "name": "name",
                "pipeline": "pipeline",
                "options": "options",
                "tier": "tier",
                "failover_enabled": "failoverEnabled",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/processor/{_seg(processor_name)}",
            credentials,
            json_body=body,
            version=V_2024_05,
        )
        return {"processor": payload}

    def _delete_stream_processor(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        processor_name = _required(params, "processor_name")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/processor/{_seg(processor_name)}",
            credentials,
            version=V_2024_05,
        )
        return {"deleted": True, "processor_name": params["processor_name"]}

    def _start_stream_processor(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        processor_name = _required(params, "processor_name")
        self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/processor/{_seg(processor_name)}:start",
            credentials,
            version=V_2024_05,
        )
        return {"started": True, "processor_name": params["processor_name"]}

    def _start_stream_processor_with_options(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        processor_name = _required(params, "processor_name")
        _typed(params, objects=("autoscaling", "failover"))
        body = _pick(
            params,
            {
                "tier": "tier",
                "start_at_operation_time": "startAtOperationTime",
                "resume_from_checkpoint": "resumeFromCheckpoint",
                "autoscaling": "autoscaling",
                "failover": "failover",
            },
        )
        self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/processor/{_seg(processor_name)}:startWith",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"started": True, "processor_name": params["processor_name"]}

    def _stop_stream_processor(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        workspace_name = _required(params, "workspace_name")
        processor_name = _required(params, "processor_name")
        self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/{_seg(workspace_name)}/processor/{_seg(processor_name)}:stop",
            credentials,
            version=V_2024_05,
        )
        return {"stopped": True, "processor_name": params["processor_name"]}

    def _get_stream_account_details(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "cloud_provider")
        _required(params, "region_name")
        query = _pick(
            params, {"cloud_provider": "cloudProvider", "region_name": "regionName"}
        )
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/accountDetails",
            credentials,
            query=query,
            version=V_FLEX,
        )
        return {"account_details": payload}

    def _list_stream_private_link_connections(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/privateLinkConnections",
            credentials,
            query=query,
            version=V_2023_02,
        )
        return _results(payload)

    def _get_stream_private_link_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        connection_id = _required(params, "connection_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/privateLinkConnections/{_seg(connection_id)}",
            credentials,
            version=V_2023_02,
        )
        return {"connection": payload}

    def _create_stream_private_link_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "provider")
        _typed(
            params,
            arrays=(
                "dns_sub_domain",
                "azure_resource_ids",
                "gcp_service_attachment_uris",
                "gcp_connection_ids",
            ),
        )
        body = _pick(
            params,
            {
                "provider": "provider",
                "region": "region",
                "vendor": "vendor",
                "service_endpoint_id": "serviceEndpointId",
                "arn": "arn",
                "dns_domain": "dnsDomain",
                "dns_sub_domain": "dnsSubDomain",
                "authentication_scheme": "authenticationScheme",
                "azure_resource_ids": "azureResourceIds",
                "gcp_service_attachment_uris": "gcpServiceAttachmentUris",
                "gcp_connection_ids": "gcpConnectionIds",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/privateLinkConnections",
            credentials,
            json_body=body,
            version=V_2023_02,
        )
        return {"connection": payload}

    def _update_stream_private_link_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        connection_id = _required(params, "connection_id")
        _required(params, "dns_domain")
        body = _pick(params, {"dns_domain": "dnsDomain"})
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/streams/privateLinkConnections/{_seg(connection_id)}",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"connection": payload}

    def _delete_stream_private_link_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        connection_id = _required(params, "connection_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/streams/privateLinkConnections/{_seg(connection_id)}",
            credentials,
            version=V_2023_02,
        )
        return {"deleted": True, "connection_id": params["connection_id"]}

    def _list_stream_vpc_peering_connections(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "requester_account_id")
        query = self._page_params(params)
        query.update(_pick(params, {"requester_account_id": "requesterAccountId"}))
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/vpcPeeringConnections",
            credentials,
            query=query,
            version=V_2023_02,
        )
        return _results(payload)

    def _list_active_stream_vpc_peering_connections(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streams/activeVpcPeeringConnections",
            credentials,
            query=query,
            version=V_FLEX,
        )
        return _results(payload)

    def _accept_stream_vpc_peering_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        peering_id = _required(params, "peering_id")
        _required(params, "requester_account_id")
        _required(params, "requester_vpc_id")
        body = _pick(
            params,
            {
                "requester_account_id": "requesterAccountId",
                "requester_vpc_id": "requesterVpcId",
            },
        )
        self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/vpcPeeringConnections/{_seg(peering_id)}:accept",
            credentials,
            json_body=body,
            version=V_2023_02,
        )
        return {"accepted": True, "peering_id": params["peering_id"]}

    def _reject_stream_vpc_peering_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        peering_id = _required(params, "peering_id")
        self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streams/vpcPeeringConnections/{_seg(peering_id)}:reject",
            credentials,
            version=V_2023_02,
        )
        return {"rejected": True, "peering_id": params["peering_id"]}

    def _delete_stream_vpc_peering_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        peering_id = _required(params, "peering_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/streams/vpcPeeringConnections/{_seg(peering_id)}",
            credentials,
            version=V_2023_02,
        )
        return {"deleted": True, "peering_id": params["peering_id"]}

    def _list_stream_workspace_private_endpoints(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streamsWorkspacePrivateEndpoints",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_stream_workspace_private_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/streamsWorkspacePrivateEndpoints/{_seg(endpoint_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"endpoint": payload}

    def _create_stream_workspace_private_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "endpoint_id")
        _required(params, "region")
        _required(params, "customer_dns_name")
        body = _pick(
            params,
            {
                "endpoint_id": "id",
                "region": "region",
                "customer_dns_name": "customerDnsName",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/streamsWorkspacePrivateEndpoints",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"endpoint": payload}

    def _delete_stream_workspace_private_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        endpoint_id = _required(params, "endpoint_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/streamsWorkspacePrivateEndpoints/{_seg(endpoint_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"deleted": True, "endpoint_id": params["endpoint_id"]}

    # ---- federated auth ---------------------------------------------------

    def _get_org_federation_settings(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/federationSettings",
            credentials,
            version=V_2023,
        )
        return {"federation_settings": payload}

    def _delete_federation_settings(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        self._request(
            "DELETE",
            f"/federationSettings/{_seg(federation_settings_id)}",
            credentials,
            version=V_2023,
        )
        return {
            "deleted": True,
            "federation_settings_id": params["federation_settings_id"],
        }

    def _list_federation_org_configs(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_federation_org_config(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs/{_seg(org_id)}",
            credentials,
            version=V_2023,
        )
        return {"org_config": payload}

    def _update_federation_org_config(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        org_id = _required(params, "org_id")
        _required(params, "domain_restriction_enabled")
        _typed(
            params,
            arrays=(
                "data_access_identity_provider_ids",
                "domain_allow_list",
                "post_auth_role_grants",
                "role_mappings",
            ),
        )
        body = _pick(
            params,
            {
                "domain_restriction_enabled": "domainRestrictionEnabled",
                "identity_provider_id": "identityProviderId",
                "data_access_identity_provider_ids": "dataAccessIdentityProviderIds",
                "domain_allow_list": "domainAllowList",
                "post_auth_role_grants": "postAuthRoleGrants",
                "instant_user_provisioning_disabled": "instantUserProvisioningDisabled",
                "role_mappings": "roleMappings",
            },
        )
        payload = self._request(
            "PATCH",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs/{_seg(org_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"org_config": payload}

    def _remove_federation_org_config(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        org_id = _required(params, "org_id")
        self._request(
            "DELETE",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs/{_seg(org_id)}",
            credentials,
            version=V_2023,
        )
        return {"removed": True, "org_id": params["org_id"]}

    def _list_federation_role_mappings(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs/{_seg(org_id)}/roleMappings",
            credentials,
            version=V_2023,
        )
        return _results(payload)

    def _get_federation_role_mapping(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        org_id = _required(params, "org_id")
        role_mapping_id = _required(params, "role_mapping_id")
        payload = self._request(
            "GET",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs/{_seg(org_id)}/roleMappings/{_seg(role_mapping_id)}",
            credentials,
            version=V_2023,
        )
        return {"role_mapping": payload}

    def _create_federation_role_mapping(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        org_id = _required(params, "org_id")
        _required(params, "external_group_name")
        _required(params, "role_assignments")
        _typed(params, arrays=("role_assignments",))
        body = _pick(
            params,
            {
                "external_group_name": "externalGroupName",
                "role_assignments": "roleAssignments",
            },
        )
        payload = self._request(
            "POST",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs/{_seg(org_id)}/roleMappings",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"role_mapping": payload}

    def _update_federation_role_mapping(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        org_id = _required(params, "org_id")
        role_mapping_id = _required(params, "role_mapping_id")
        _required(params, "external_group_name")
        _required(params, "role_assignments")
        _typed(params, arrays=("role_assignments",))
        body = _pick(
            params,
            {
                "external_group_name": "externalGroupName",
                "role_assignments": "roleAssignments",
            },
        )
        payload = self._request(
            "PUT",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs/{_seg(org_id)}/roleMappings/{_seg(role_mapping_id)}",
            credentials,
            json_body=body,
            version=V_2023,
        )
        return {"role_mapping": payload}

    def _delete_federation_role_mapping(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        org_id = _required(params, "org_id")
        role_mapping_id = _required(params, "role_mapping_id")
        self._request(
            "DELETE",
            f"/federationSettings/{_seg(federation_settings_id)}/connectedOrgConfigs/{_seg(org_id)}/roleMappings/{_seg(role_mapping_id)}",
            credentials,
            version=V_2023,
        )
        return {"deleted": True, "role_mapping_id": params["role_mapping_id"]}

    def _list_identity_providers(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        query = self._page_params(params)
        query.update(_pick(params, {"protocol": "protocol", "idp_type": "idpType"}))
        payload = self._request(
            "GET",
            f"/federationSettings/{_seg(federation_settings_id)}/identityProviders",
            credentials,
            query=query,
            version=V_2023,
        )
        return _results(payload)

    def _get_identity_provider(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        identity_provider_id = _required(params, "identity_provider_id")
        payload = self._request(
            "GET",
            f"/federationSettings/{_seg(federation_settings_id)}/identityProviders/{_seg(identity_provider_id)}",
            credentials,
            version=V_2023_11,
        )
        return {"identity_provider": payload}

    def _get_identity_provider_metadata(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        identity_provider_id = _required(params, "identity_provider_id")
        payload = self._request(
            "GET",
            f"/federationSettings/{_seg(federation_settings_id)}/identityProviders/{_seg(identity_provider_id)}/metadata.xml",
            credentials,
            version=V_2023,
        )
        return {"metadata": payload}

    def _create_identity_provider(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        body = _object(params, "identity_provider")
        _required(body, "protocol")
        _required(body, "idpType")
        payload = self._request(
            "POST",
            f"/federationSettings/{_seg(federation_settings_id)}/identityProviders",
            credentials,
            json_body=body,
            version=V_2023_11,
        )
        return {"identity_provider": payload}

    def _update_identity_provider(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        identity_provider_id = _required(params, "identity_provider_id")
        body = _object(params, "identity_provider")
        payload = self._request(
            "PATCH",
            f"/federationSettings/{_seg(federation_settings_id)}/identityProviders/{_seg(identity_provider_id)}",
            credentials,
            json_body=body,
            version=V_2023_11,
        )
        return {"identity_provider": payload}

    def _delete_identity_provider(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        identity_provider_id = _required(params, "identity_provider_id")
        self._request(
            "DELETE",
            f"/federationSettings/{_seg(federation_settings_id)}/identityProviders/{_seg(identity_provider_id)}",
            credentials,
            version=V_2023_11,
        )
        return {"deleted": True, "identity_provider_id": params["identity_provider_id"]}

    def _revoke_identity_provider_jwks(self, params: dict, credentials: dict) -> dict:
        federation_settings_id = _required(params, "federation_settings_id")
        identity_provider_id = _required(params, "identity_provider_id")
        self._request(
            "DELETE",
            f"/federationSettings/{_seg(federation_settings_id)}/identityProviders/{_seg(identity_provider_id)}/jwks",
            credentials,
            version=V_2023_11,
        )
        return {"revoked": True, "identity_provider_id": params["identity_provider_id"]}

    # ---- mcp configs ------------------------------------------------------

    def _list_project_mcp_configs(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/mcpConfigs",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_project_mcp_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        mcp_config_id = _required(params, "mcp_config_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/mcpConfigs/{_seg(mcp_config_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"mcp_config": payload}

    def _create_project_mcp_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "mcp_config_name")
        _required(params, "roles")
        _typed(params, arrays=("roles", "ip_access_list"))
        body = _pick(
            params,
            {
                "mcp_config_name": "mcpConfigName",
                "roles": "roles",
                "ip_access_list": "ipAccessList",
            },
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/mcpConfigs",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"mcp_config": payload}

    def _update_project_mcp_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        mcp_config_id = _required(params, "mcp_config_id")
        _typed(params, arrays=("roles", "ip_access_list"))
        body = _pick(
            params,
            {
                "mcp_config_name": "mcpConfigName",
                "roles": "roles",
                "ip_access_list": "ipAccessList",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/mcpConfigs/{_seg(mcp_config_id)}",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"mcp_config": payload}

    def _delete_project_mcp_config(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        mcp_config_id = _required(params, "mcp_config_id")
        query = _pick(params, {"cascading": "cascading"})
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/mcpConfigs/{_seg(mcp_config_id)}",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return {"deleted": True, "mcp_config_id": params["mcp_config_id"]}

    def _list_project_mcp_config_secrets(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        mcp_config_id = _required(params, "mcp_config_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/mcpConfigs/{_seg(mcp_config_id)}/secrets",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload, _scrub_secret)

    def _get_project_mcp_config_secret(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        mcp_config_id = _required(params, "mcp_config_id")
        secret_id = _required(params, "secret_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/mcpConfigs/{_seg(mcp_config_id)}/secrets/{_seg(secret_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"secret": _scrub_secret(payload)}

    def _create_project_mcp_config_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        mcp_config_id = _required(params, "mcp_config_id")
        _required(params, "secret_expires_after_hours")
        body = _pick(params, {"secret_expires_after_hours": "secretExpiresAfterHours"})
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/mcpConfigs/{_seg(mcp_config_id)}/secrets",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"secret": _scrub_secret(payload)}

    def _delete_project_mcp_config_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        mcp_config_id = _required(params, "mcp_config_id")
        secret_id = _required(params, "secret_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/mcpConfigs/{_seg(mcp_config_id)}/secrets/{_seg(secret_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"deleted": True, "secret_id": params["secret_id"]}

    def _list_org_mcp_configs(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/mcpConfigs",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_org_mcp_config(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        mcp_config_id = _required(params, "mcp_config_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/mcpConfigs/{_seg(mcp_config_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"mcp_config": payload}

    def _create_org_mcp_config(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        _required(params, "mcp_config_name")
        _required(params, "roles")
        _typed(params, arrays=("roles", "ip_access_list"))
        body = _pick(
            params,
            {
                "mcp_config_name": "mcpConfigName",
                "roles": "roles",
                "ip_access_list": "ipAccessList",
            },
        )
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/mcpConfigs",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"mcp_config": payload}

    def _update_org_mcp_config(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        mcp_config_id = _required(params, "mcp_config_id")
        _typed(params, arrays=("roles", "ip_access_list"))
        body = _pick(
            params,
            {
                "mcp_config_name": "mcpConfigName",
                "roles": "roles",
                "ip_access_list": "ipAccessList",
            },
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field must be provided")
        payload = self._request(
            "PATCH",
            f"/orgs/{_seg(org_id)}/mcpConfigs/{_seg(mcp_config_id)}",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"mcp_config": payload}

    def _delete_org_mcp_config(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        mcp_config_id = _required(params, "mcp_config_id")
        query = _pick(params, {"cascading": "cascading"})
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/mcpConfigs/{_seg(mcp_config_id)}",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return {"deleted": True, "mcp_config_id": params["mcp_config_id"]}

    def _list_org_mcp_config_secrets(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        mcp_config_id = _required(params, "mcp_config_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/mcpConfigs/{_seg(mcp_config_id)}/secrets",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload, _scrub_secret)

    def _get_org_mcp_config_secret(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        mcp_config_id = _required(params, "mcp_config_id")
        secret_id = _required(params, "secret_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/mcpConfigs/{_seg(mcp_config_id)}/secrets/{_seg(secret_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"secret": _scrub_secret(payload)}

    def _create_org_mcp_config_secret(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        mcp_config_id = _required(params, "mcp_config_id")
        _required(params, "secret_expires_after_hours")
        body = _pick(params, {"secret_expires_after_hours": "secretExpiresAfterHours"})
        payload = self._request(
            "POST",
            f"/orgs/{_seg(org_id)}/mcpConfigs/{_seg(mcp_config_id)}/secrets",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"secret": _scrub_secret(payload)}

    def _delete_org_mcp_config_secret(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        mcp_config_id = _required(params, "mcp_config_id")
        secret_id = _required(params, "secret_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(org_id)}/mcpConfigs/{_seg(mcp_config_id)}/secrets/{_seg(secret_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"deleted": True, "secret_id": params["secret_id"]}

    # ---- ai models --------------------------------------------------------

    def _list_project_ai_model_api_keys(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/aiModelApiKeys",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload, _scrub_secret)

    def _get_project_ai_model_api_key(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        api_key_id = _required(params, "api_key_id")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/aiModelApiKeys/{_seg(api_key_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"api_key": _scrub_secret(payload)}

    def _create_project_ai_model_api_key(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        _required(params, "name")
        _required(params, "cloud")
        _required(params, "geography")
        body = _pick(
            params, {"name": "name", "cloud": "cloud", "geography": "geography"}
        )
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/aiModelApiKeys",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"api_key": _scrub_secret(payload)}

    def _update_project_ai_model_api_key(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        api_key_id = _required(params, "api_key_id")
        _required(params, "name")
        body = _pick(params, {"name": "name"})
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/aiModelApiKeys/{_seg(api_key_id)}",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"api_key": _scrub_secret(payload)}

    def _delete_project_ai_model_api_key(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        api_key_id = _required(params, "api_key_id")
        self._request(
            "DELETE",
            f"/groups/{_seg(group_id)}/aiModelApiKeys/{_seg(api_key_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"deleted": True, "api_key_id": params["api_key_id"]}

    def _list_org_ai_model_api_keys(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/aiModelApiKeys",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload, _scrub_secret)

    def _get_org_ai_model_api_key(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        api_key_id = _required(params, "api_key_id")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/aiModelApiKeys/{_seg(api_key_id)}",
            credentials,
            version=V_2025_03,
        )
        return {"api_key": _scrub_secret(payload)}

    def _list_project_ai_model_rate_limits(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/aiModelApiRateLimits",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _reset_project_ai_model_rate_limits(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/aiModelApiRateLimits:reset",
            credentials,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_project_ai_model_rate_limit(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        cloud = _required(params, "cloud")
        geography = _required(params, "geography")
        model_group_name = _required(params, "model_group_name")
        payload = self._request(
            "GET",
            f"/groups/{_seg(group_id)}/aiModelApiClouds/{_seg(cloud)}/geographies/{_seg(geography)}/modelGroupNames/{_seg(model_group_name)}/rateLimits",
            credentials,
            version=V_2025_03,
        )
        return {"rate_limit": payload}

    def _update_project_ai_model_rate_limit(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        cloud = _required(params, "cloud")
        geography = _required(params, "geography")
        model_group_name = _required(params, "model_group_name")
        _required(params, "requests_per_minute_limit")
        _required(params, "tokens_per_minute_limit")
        body = _pick(
            params,
            {
                "requests_per_minute_limit": "requestsPerMinuteLimit",
                "tokens_per_minute_limit": "tokensPerMinuteLimit",
            },
        )
        payload = self._request(
            "PATCH",
            f"/groups/{_seg(group_id)}/aiModelApiClouds/{_seg(cloud)}/geographies/{_seg(geography)}/modelGroupNames/{_seg(model_group_name)}/rateLimits",
            credentials,
            json_body=body,
            version=V_2025_03,
        )
        return {"rate_limit": payload}

    def _reset_project_ai_model_rate_limit(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _required(params, "group_id")
        cloud = _required(params, "cloud")
        geography = _required(params, "geography")
        model_group_name = _required(params, "model_group_name")
        payload = self._request(
            "POST",
            f"/groups/{_seg(group_id)}/aiModelApiClouds/{_seg(cloud)}/geographies/{_seg(geography)}/modelGroupNames/{_seg(model_group_name)}/rateLimits:reset",
            credentials,
            version=V_2025_03,
        )
        return {"rate_limit": payload}

    def _list_org_ai_model_rate_limits(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = self._page_params(params)
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/aiModelApiRateLimits",
            credentials,
            query=query,
            version=V_2025_03,
        )
        return _results(payload)

    def _get_org_ai_model_rate_limit(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        cloud = _required(params, "cloud")
        geography = _required(params, "geography")
        model_group_name = _required(params, "model_group_name")
        payload = self._request(
            "GET",
            f"/orgs/{_seg(org_id)}/aiModelApiClouds/{_seg(cloud)}/geographies/{_seg(geography)}/modelGroupNames/{_seg(model_group_name)}/rateLimits",
            credentials,
            version=V_2025_03,
        )
        return {"rate_limit": payload}


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _to_camel_replication_specs(specs: Any) -> list:
    if not isinstance(specs, list):
        raise ExecutionError(BAD_REQUEST, "replication_specs must be an array")
    out = []
    for spec in specs:
        if not isinstance(spec, dict):
            raise ExecutionError(BAD_REQUEST, "replication_specs items must be objects")
        item: dict = {}
        if "zone_name" in spec:
            item["zoneName"] = spec["zone_name"]
        region_configs = spec.get("region_configs") or []
        item["regionConfigs"] = [_to_camel_region_config(rc) for rc in region_configs]
        out.append(item)
    return out


def _to_camel_region_config(rc: dict) -> dict:
    if not isinstance(rc, dict):
        raise ExecutionError(BAD_REQUEST, "region_configs items must be objects")
    out: dict = {}
    field_map = {
        "provider_name": "providerName",
        "region_name": "regionName",
        "priority": "priority",
        "electable_specs": "electableSpecs",
        "read_only_specs": "readOnlySpecs",
        "analytics_specs": "analyticsSpecs",
    }
    for src, dst in field_map.items():
        if src in rc and rc[src] is not None:
            value = rc[src]
            if src.endswith("_specs") and isinstance(value, dict):
                value = _to_camel_node_spec(value)
            out[dst] = value
    return out


def _to_camel_node_spec(spec: dict) -> dict:
    field_map = {
        "instance_size": "instanceSize",
        "node_count": "nodeCount",
        "disk_size_gb": "diskSizeGB",
    }
    return {field_map.get(k, k): v for k, v in spec.items() if v is not None}


def _to_camel_roles(roles: Any) -> list:
    if not isinstance(roles, list):
        raise ExecutionError(BAD_REQUEST, "roles must be an array")
    out = []
    for role in roles:
        if not isinstance(role, dict):
            raise ExecutionError(BAD_REQUEST, "roles items must be objects")
        item: dict = {}
        if "database_name" in role:
            item["databaseName"] = role["database_name"]
        if "collection_name" in role and role["collection_name"] is not None:
            item["collectionName"] = role["collection_name"]
        if "role_name" in role:
            item["roleName"] = role["role_name"]
        out.append(item)
    return out


def _to_camel_access_entries(entries: Any) -> list:
    if not isinstance(entries, list):
        raise ExecutionError(BAD_REQUEST, "entries must be an array")
    out = []
    field_map = {
        "ip_address": "ipAddress",
        "cidr_block": "cidrBlock",
        "aws_security_group": "awsSecurityGroup",
        "comment": "comment",
        "delete_after_date": "deleteAfterDate",
    }
    for entry in entries:
        if not isinstance(entry, dict):
            raise ExecutionError(BAD_REQUEST, "entries items must be objects")
        out.append({field_map.get(k, k): v for k, v in entry.items() if v is not None})
    return out


_LOG_NAMES = ("mongodb", "mongos", "mongodb-audit-log", "mongos-audit-log")


def _gunzip_tail(data: bytes, limit: int) -> tuple:
    tail = b""
    total = 0
    chunk_size = 65536
    while data:
        inflater = zlib.decompressobj(16 + zlib.MAX_WBITS)
        consumed = len(data)
        for start in range(0, len(data), chunk_size):
            chunk = data[start : start + chunk_size]
            try:
                out = inflater.decompress(chunk)
            except zlib.error as e:
                raise ExecutionError(
                    UPSTREAM_ERROR, f"download is not valid gzip: {e}"
                ) from e
            total += len(out)
            tail = (tail + out)[-limit:]
            if inflater.eof:
                consumed = start + len(chunk) - len(inflater.unused_data)
                break
        else:
            out = inflater.flush()
            total += len(out)
            tail = (tail + out)[-limit:]
        data = data[consumed:]
    return tail, total


def _text_tail(data: bytes, limit: int = DOWNLOAD_MAX_BYTES) -> tuple:
    if data[:2] == b"\x1f\x8b":
        tail, total = _gunzip_tail(data, limit)
    else:
        tail, total = data[-limit:], len(data)
    truncated = total > limit
    if truncated and b"\n" in tail:
        tail = tail[tail.index(b"\n") + 1 :]
    return tail.decode("utf-8", errors="replace"), truncated, total


def _seg(value: Any) -> str:
    return quote(str(value), safe="")


def _results(payload: Any, item: Optional[Callable[[Any], Any]] = None) -> dict:
    if isinstance(payload, list):
        out: dict = {"results": payload}
    elif not isinstance(payload, dict):
        out = {"results": []}
    else:
        out = {
            "results": payload.get("results", []),
            "totalCount": payload.get("totalCount"),
        }
    if item is not None:
        out["results"] = [item(r) for r in out["results"]]
    return out


def _pick(params: dict, field_map: dict) -> dict:
    return {
        dst: params[src]
        for src, dst in field_map.items()
        if src in params and params[src] is not None
    }


def _object(params: dict, name: str) -> dict:
    value = _required(params, name)
    if not isinstance(value, dict):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an object")
    return value


def _tags(tags: Any) -> list:
    if not isinstance(tags, list):
        raise ExecutionError(BAD_REQUEST, "tags must be an array")
    out = []
    for tag in tags:
        if not isinstance(tag, dict):
            raise ExecutionError(BAD_REQUEST, "tags items must be objects")
        out.append({"key": _required(tag, "key"), "value": _required(tag, "value")})
    return out


def _objects(items: Any, name: str) -> list:
    if not isinstance(items, list):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an array")
    for item in items:
        if not isinstance(item, dict):
            raise ExecutionError(BAD_REQUEST, f"{name} items must be objects")
    return items


def _org_user_roles(org_roles: Any, group_role_assignments: Any) -> dict:
    if not isinstance(org_roles, list):
        raise ExecutionError(BAD_REQUEST, "org_roles must be an array")
    roles: dict = {"orgRoles": org_roles}
    if group_role_assignments is not None:
        roles["groupRoleAssignments"] = [
            {
                "groupId": _required(a, "group_id"),
                "groupRoles": _required(a, "group_roles"),
            }
            for a in _objects(group_role_assignments, "group_role_assignments")
        ]
    return roles


def _custom_role_body(params: dict) -> dict:
    body: dict = {}
    actions = params.get("actions")
    if actions is not None:
        body["actions"] = [
            {
                "action": _required(a, "action"),
                "resources": [
                    _pick(
                        r,
                        {"cluster": "cluster", "db": "db", "collection": "collection"},
                    )
                    for r in _objects(a.get("resources") or [], "resources")
                ],
            }
            for a in _objects(actions, "actions")
        ]
    inherited = params.get("inherited_roles")
    if inherited is not None:
        body["inheritedRoles"] = [
            {"db": _required(r, "db"), "role": _required(r, "role")}
            for r in _objects(inherited, "inherited_roles")
        ]
    return body


_NOTIFICATION_SECRETS = [
    "apiToken",
    "datadogApiKey",
    "microsoftTeamsWebhookUrl",
    "notificationToken",
    "opsGenieApiKey",
    "serviceKey",
    "victorOpsApiKey",
    "victorOpsRoutingKey",
    "webhookHeadersTemplate",
    "webhookSecret",
    "webhookUrl",
]


def _scrub_alert_config(config: Any) -> Any:
    # Notifications carry third-party integration keys and webhook secrets.
    if not isinstance(config, dict) or not isinstance(
        config.get("notifications"), list
    ):
        return config
    return {
        **config,
        "notifications": [
            scrub.drop(n, _NOTIFICATION_SECRETS) for n in config["notifications"]
        ],
    }


_RESTORE_URLS = ["deliveryUrl", "downloadUrl", "privateDownloadDeliveryUrls"]


def _scrub_restore_job(job: Any) -> Any:
    # deliveryUrl, privateDownloadDeliveryUrls and components[].downloadUrl
    # are bearer links to a full database dump.
    job = scrub.drop(job, _RESTORE_URLS)
    if isinstance(job, dict) and isinstance(job.get("components"), list):
        job = {
            **job,
            "components": [scrub.drop(c, _RESTORE_URLS) for c in job["components"]],
        }
    return job


def _scrub_flex_restore_job(job: Any) -> Any:
    # snapshotUrl is a bearer link to the Flex cluster's snapshot files.
    return scrub.drop(job, ["snapshotUrl"])


def _scrub_created_org(org: Any) -> Any:
    if not isinstance(org, dict):
        return org
    out = dict(org)
    # apiKey.privateKey is the new org's owner API key secret.
    if isinstance(out.get("apiKey"), dict):
        out["apiKey"] = scrub.drop(out["apiKey"], ["privateKey"])
    # serviceAccount.secrets[].secret is the new service account client secret.
    account = out.get("serviceAccount")
    if isinstance(account, dict) and isinstance(account.get("secrets"), list):
        out["serviceAccount"] = {
            **account,
            "secrets": [scrub.drop(s, ["secret"]) for s in account["secrets"]],
        }
    return out


def _typed(params: dict, objects: tuple = (), arrays: tuple = ()) -> None:
    for name in objects:
        if params.get(name) is not None and not isinstance(params[name], dict):
            raise ExecutionError(BAD_REQUEST, f"{name} must be an object")
    for name in arrays:
        if params.get(name) is not None and not isinstance(params[name], list):
            raise ExecutionError(BAD_REQUEST, f"{name} must be an array")


def _drop_in(payload: Any, key: str, fields: list) -> Any:
    if not isinstance(payload, dict) or not isinstance(payload.get(key), dict):
        return payload
    return {**payload, key: scrub.drop(payload[key], fields)}


_INTEGRATION_SECRETS = [
    "apiKey",
    "apiToken",
    "licenseKey",
    "microsoftTeamsWebhookUrl",
    "password",
    "readToken",
    "routingKey",
    "secret",
    "serviceKey",
    "url",
    "writeToken",
]


def _scrub_integration(integration: Any) -> Any:
    # Third-party integrations carry the remote service's keys and webhook URLs.
    return scrub.drop(integration, _INTEGRATION_SECRETS)


def _scrub_log_integration(integration: Any) -> Any:
    # apiKey (Datadog), hecToken (Splunk) and headers (OTel auth) are secrets.
    return scrub.drop(integration, ["apiKey", "hecToken", "headers"])


def _scrub_metric_integration(integration: Any) -> Any:
    # headers carry exporter auth values; oauth.clientSecret is the OAuth secret.
    return _drop_in(scrub.drop(integration, ["headers"]), "oauth", ["clientSecret"])


def _scrub_encryption_at_rest(config: Any) -> Any:
    # Cloud KMS credentials: AWS secretAccessKey, Azure secret, GCP serviceAccountKey.
    config = _drop_in(config, "awsKms", ["secretAccessKey"])
    config = _drop_in(config, "azureKeyVault", ["secret"])
    return _drop_in(config, "googleCloudKms", ["serviceAccountKey"])


def _scrub_user_security(settings: Any) -> Any:
    # ldap.bindPassword is the LDAP bind credential.
    return _drop_in(settings, "ldap", ["bindPassword"])


def _scrub_ldap_verification(verification: Any) -> Any:
    # request.bindPassword echoes the LDAP bind credential that was tested.
    return _drop_in(verification, "request", ["bindPassword"])


def _scrub_api_key(key: Any) -> Any:
    # privateKey is the API key secret; Atlas returns it in full on create.
    return scrub.drop(key, ["privateKey"])


def _scrub_secret(secret: Any) -> Any:
    # secret is the service account client secret; Atlas returns it once.
    return scrub.drop(secret, ["secret"])


def _scrub_service_account(account: Any) -> Any:
    if not isinstance(account, dict) or not isinstance(account.get("secrets"), list):
        return account
    return {**account, "secrets": [_scrub_secret(s) for s in account["secrets"]]}


def _scrub_stream_connection(connection: Any) -> Any:
    # Kafka SASL/OAuth/SSL secrets, schema registry password, Https auth headers.
    connection = _drop_in(
        connection,
        "authentication",
        ["password", "clientSecret", "sslKey", "sslKeyPassword"],
    )
    connection = _drop_in(connection, "schemaRegistryAuthentication", ["password"])
    return scrub.drop(connection, ["headers"])


def _scrub_stream_workspace(workspace: Any) -> Any:
    if not isinstance(workspace, dict) or not isinstance(
        workspace.get("connections"), list
    ):
        return workspace
    return {
        **workspace,
        "connections": [_scrub_stream_connection(c) for c in workspace["connections"]],
    }
