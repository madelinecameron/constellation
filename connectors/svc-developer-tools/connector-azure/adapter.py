"""Azure adapter — pure business logic for Azure Resource Manager REST API.

Covers Resource Manager core (subscriptions, resource groups, tags, providers,
deployments, locks, policy, management groups, RBAC, managed identities,
Resource Graph),
Compute, Network, DNS and private DNS, Storage, App Service, Functions and
Static Web Apps, Key Vault (management, keys, crypto, secrets, certificates),
Monitor, Application Insights and Log Analytics, Cost Management, containers
(AKS, Container Instances, Container Registry, Container Apps), databases (SQL,
Cosmos DB, PostgreSQL, MySQL, Redis), messaging (Event Hubs, Service Bus,
Event Grid), integration (Logic Apps, Data Factory, API Management), Automation,
Backup, CDN and Front Door, analytics workspaces (Synapse, Databricks, Batch,
Machine Learning), reservations and savings plans, PIM role activation,
Advisor, Resource and Service Health, and Defender for Cloud.
Auth: OAuth 2.0 Bearer token via access_token (Azure AD / Entra ID).
"""

import contextvars
import ipaddress
import re
import uuid
from typing import Optional
from urllib.parse import quote, urlparse

import requests
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
    UPSTREAM_ERROR,
    probe_verify,
    scrub,
)

MANAGEMENT_URL = "https://management.azure.com"
KEY_VAULT_HOST_SUFFIXES = (
    ".vault.azure.net",
    ".vault.azure.cn",
    ".vault.usgovcloudapi.net",
    ".vault.microsoftazure.de",
)
MAX_LIST_ITEMS = 5000
MAX_LIST_PAGES = 100
LIMIT_PARAMS = ("$top", "maxresults", "$maxpagesize")
_LIST_TRUNCATED = contextvars.ContextVar("azure_list_truncated", default=False)
API_VERSION_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(-preview)?$")
API_VERSIONS = {
    "tenants": "2020-01-01",
    "subscriptions": "2022-12-01",
    "resource_groups": "2024-03-01",
    "resources": "2024-03-01",
    "providers": "2024-03-01",
    "deployments": "2024-03-01",
    "tags": "2024-03-01",
    "locks": "2020-05-01",
    "policy": "2023-04-01",
    "policy_insights": "2019-10-01",
    "management_groups": "2023-04-01",
    "virtual_machines": "2024-03-01",
    "compute_disks": "2023-10-02",
    "compute_skus": "2021-07-01",
    "network": "2024-01-01",
    "dns": "2018-05-01",
    "private_dns": "2024-06-01",
    "storage_accounts": "2023-05-01",
    "storage_blob": "2023-05-01",
    "function_apps": "2023-12-01",
    "web_apps": "2023-12-01",
    "key_vault_mgmt": "2023-07-01",
    "key_vault_data": "7.4",
    "monitor_alerts": "2024-01-01",
    "monitor_metrics": "2024-02-01",
    "monitor_activity_log": "2015-04-01",
    "action_groups": "2023-01-01",
    "metric_alerts": "2018-03-01",
    "scheduled_query_rules": "2023-12-01",
    "activity_log_alerts": "2020-10-01",
    "diagnostic_settings": "2021-05-01-preview",
    "log_analytics": "2023-09-01",
    "cost_management": "2023-11-01",
    "consumption": "2023-05-01",
    "aks": "2024-05-01",
    "container_instances": "2023-05-01",
    "container_registry": "2023-07-01",
    "container_apps": "2024-03-01",
    "sql": "2021-11-01",
    "cosmos_db": "2024-05-15",
    "postgresql_flexible": "2022-12-01",
    "mysql_flexible": "2023-12-30",
    "redis": "2024-03-01",
    "advisor": "2023-01-01",
    "resource_health": "2022-10-01",
    "security_alerts": "2022-01-01",
    "secure_scores": "2020-01-01",
    "security_assessments": "2021-06-01",
    "rbac": "2022-04-01",
    "policy_exemptions": "2022-07-01-preview",
    "managed_identity": "2023-01-31",
    "galleries": "2023-07-03",
    "autoscale": "2022-10-01",
    "data_collection_rules": "2022-06-01",
    "app_insights": "2020-02-02",
    "static_sites": "2023-12-01",
    "security_pricings": "2024-01-01",
    "event_hubs": "2024-01-01",
    "service_bus": "2021-11-01",
    "event_grid": "2022-06-15",
    "logic": "2019-05-01",
    "data_factory": "2018-06-01",
    "api_management": "2022-08-01",
    "automation": "2023-11-01",
    "recovery_services": "2024-04-01",
    "cdn": "2024-02-01",
    "synapse": "2021-06-01",
    "databricks": "2024-05-01",
    "batch": "2024-02-01",
    "machine_learning": "2024-04-01",
    "pim": "2020-10-01",
    "capacity": "2022-11-01",
    "billing_benefits": "2022-11-01",
    "acr_tasks": "2019-06-01-preview",
    "resource_graph": "2022-10-01",
}


class _AzureHTTPClient(HTTPClient):
    """HTTPClient with Azure-specific 400/409 error parsing."""

    def _classify_response(self, resp, extra_ok=None):
        code = resp.status_code
        if code == 400:
            try:
                msg = resp.json().get("error", {}).get("message", "bad request")
            except ValueError:
                msg = "bad request"
            return ExecutionError(BAD_REQUEST, msg)
        if code == 409:
            try:
                msg = resp.json().get("error", {}).get("message", "conflict")
            except ValueError:
                msg = "conflict"
            return ExecutionError(UPSTREAM_ERROR, msg, retryable=False)
        return super()._classify_response(resp, extra_ok)


def _seg(params: dict, key: str, required: bool = True) -> Optional[str]:
    """Return params[key] quoted as a single URL path segment."""
    value = params.get(key)
    if value is None or value == "":
        if required:
            raise ExecutionError(BAD_REQUEST, f"{key} is required")
        return None
    value = str(value)
    if value in (".", "..") or any(c in value for c in "/\\?#%"):
        raise ExecutionError(BAD_REQUEST, f"{key} contains invalid characters")
    return quote(value, safe="-._~@*()")


def _arm_id(params: dict, key: str) -> str:
    """Return params[key] as a normalized ARM resource ID or scope path."""
    value = params.get(key)
    if not value:
        raise ExecutionError(BAD_REQUEST, f"{key} is required")
    path = "/" + str(value).strip().strip("/")
    parts = path.split("/")[1:]
    if (
        not path.lower().startswith(("/subscriptions/", "/providers/"))
        or any(p in ("", ".", "..") for p in parts)
        or any(c in path for c in "\\?#%")
    ):
        raise ExecutionError(
            BAD_REQUEST, f"{key} must be an ARM ID starting with /subscriptions/"
        )
    return path


def _api_version(params: dict, key: str = "api_version") -> str:
    value = params.get(key)
    if not value or not API_VERSION_RE.match(str(value)):
        raise ExecutionError(BAD_REQUEST, f"{key} must look like 2024-03-01")
    return str(value)


def _origin(url: str) -> tuple:
    parsed = urlparse(url)
    default_port = 443 if parsed.scheme == "https" else 80
    return (parsed.scheme, (parsed.hostname or "").lower(), parsed.port or default_port)


def _kql_str(params: dict, key: str) -> str:
    """Return params[key] as a single-quoted KQL string literal."""
    value = str(params[key])
    if any(ord(c) < 32 for c in value):
        raise ExecutionError(BAD_REQUEST, f"{key} contains control characters")
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _scoped(sub: str, rg: Optional[str], provider_path: str) -> str:
    base = f"/subscriptions/{sub}"
    if rg:
        base += f"/resourceGroups/{rg}"
    return f"{base}/providers/{provider_path}"


def _pick(data, path: str):
    for part in path.split("."):
        if not isinstance(data, dict):
            return None
        data = data.get(part)
    return data


CREDENTIAL_KEYS = frozenset(
    k.lower()
    for k in (
        "storageAccountAccessKey",
        "sharedKey",
        "serviceKey",
        "instrumentationKey",
        "connectionString",
        "primaryConnectionString",
        "secondaryConnectionString",
        "repositoryToken",
        "validationToken",
        "accessToken",
        "refreshToken",
        "sasToken",
        "sasUrl",
        "accessKeys",
        "primaryKey",
        "secondaryKey",
        "primaryMasterKey",
        "secondaryMasterKey",
        "password",
        "adminPassword",
        "administratorLoginPassword",
        "clientSecret",
        "secret",
        "secrets",
        "credentials",
    )
)


def _drop_credentials(value):
    """Recursively remove CREDENTIAL_KEYS from a raw ARM payload."""
    if isinstance(value, dict):
        return {
            k: _drop_credentials(v)
            for k, v in value.items()
            if str(k).lower() not in CREDENTIAL_KEYS
        }
    if isinstance(value, list):
        return [_drop_credentials(v) for v in value]
    return value


def _shape(resource: dict, fields: Optional[dict] = None) -> dict:
    """Common ARM resource summary plus `fields` (output key -> dotted path)."""
    props = resource.get("properties") or {}
    out = {
        "id": resource.get("id"),
        "name": resource.get("name"),
        "type": resource.get("type"),
        "location": resource.get("location"),
        "provisioning_state": props.get("provisioningState"),
        "tags": resource.get("tags") or {},
    }
    for out_key, path in (fields or {}).items():
        out[out_key] = _pick(resource, path)
    return out


class AzureAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or MANAGEMENT_URL
        self.http = _AzureHTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "azure.get_tenant", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Identity / Verify
            "azure.get_tenant": self._get_tenant,
            # Subscriptions
            "azure.subscriptions.list": self._list_subscriptions,
            # Resource Groups
            "azure.resource_groups.list": self._list_resource_groups,
            "azure.resource_groups.get": self._get_resource_group,
            # Virtual Machines
            "azure.virtual_machines.list": self._list_virtual_machines,
            "azure.virtual_machines.get": self._get_virtual_machine,
            "azure.virtual_machines.start": self._start_virtual_machine,
            "azure.virtual_machines.restart": self._restart_virtual_machine,
            "azure.virtual_machines.power_off": self._power_off_virtual_machine,
            "azure.virtual_machines.deallocate": self._deallocate_virtual_machine,
            # Resources (generic)
            "azure.resources.list": self._list_resources,
            # Storage Accounts
            "azure.storage_accounts.list": self._list_storage_accounts,
            "azure.storage_accounts.list_keys": self._list_storage_account_keys,
            "azure.storage.list_containers": self._list_storage_containers,
            # Function Apps
            "azure.function_apps.list": self._list_function_apps,
            "azure.function_apps.restart": self._restart_function_app,
            # Web Apps
            "azure.web_apps.list": self._list_web_apps,
            "azure.web_apps.start": self._start_web_app,
            "azure.web_apps.stop": self._stop_web_app,
            "azure.web_apps.restart": self._restart_web_app,
            # Key Vault
            "azure.key_vault.list_vaults": self._list_key_vaults,
            "azure.key_vault.list_secrets": self._list_key_vault_secrets,
            "azure.key_vault.get_secret": self._get_key_vault_secret,
            # Monitor
            "azure.monitor.list_alerts": self._list_alerts,
            "azure.monitor.list_metrics": self._list_metrics,
            "azure.monitor.list_activity_log": self._list_activity_log,
            # RBAC
            "azure.rbac.list_role_assignments": self._list_role_assignments,
            "azure.rbac.create_role_assignment": self._create_role_assignment,
            "azure.rbac.delete_role_assignment": self._delete_role_assignment,
            # Resource Manager
            "azure.subscriptions.get": self._get_subscription,
            "azure.subscriptions.list_locations": self._list_locations,
            "azure.resource_groups.create": self._create_resource_group,
            "azure.resource_groups.update_tags": self._update_resource_group_tags,
            "azure.resource_groups.delete": self._delete_resource_group,
            "azure.resources.get": self._get_resource,
            "azure.resource_graph.list_resources": self._search_resource_graph,
            "azure.tags.get": self._get_tags,
            "azure.tags.update": self._update_tags,
            "azure.providers.list": self._list_providers,
            "azure.providers.get": self._get_provider,
            "azure.providers.register": self._register_provider,
            "azure.providers.unregister": self._unregister_provider,
            "azure.deployments.list": self._list_deployments,
            "azure.deployments.get": self._get_deployment,
            "azure.deployments.create": self._create_deployment,
            "azure.deployments.validate": self._validate_deployment,
            "azure.deployments.cancel": self._cancel_deployment,
            "azure.deployments.delete": self._delete_deployment,
            "azure.deployments.list_operations": self._list_deployment_operations,
            "azure.locks.list": self._list_locks,
            "azure.locks.create": self._create_lock,
            "azure.locks.delete": self._delete_lock,
            "azure.policy.list_assignments": self._list_policy_assignments,
            "azure.policy.list_definitions": self._list_policy_definitions,
            "azure.policy.list_states": self._list_policy_states,
            "azure.management_groups.list": self._list_management_groups,
            "azure.management_groups.get": self._get_management_group,
            "azure.rbac.list_role_definitions": self._list_role_definitions,
            "azure.rbac.get_role_definition": self._get_role_definition,
            # Compute
            "azure.virtual_machines.delete": self._delete_virtual_machine,
            "azure.virtual_machines.update_tags": self._update_virtual_machine_tags,
            "azure.virtual_machines.resize": self._resize_virtual_machine,
            "azure.virtual_machines.redeploy": self._redeploy_virtual_machine,
            "azure.virtual_machines.get_instance_view": self._get_vm_instance_view,
            "azure.virtual_machines.list_available_sizes": self._list_vm_available_sizes,
            "azure.compute.list_vm_sizes": self._list_location_vm_sizes,
            "azure.compute.list_usage": self._list_compute_usage,
            "azure.compute.list_skus": self._list_compute_skus,
            "azure.vm_scale_sets.list": self._list_vm_scale_sets,
            "azure.vm_scale_sets.get": self._get_vm_scale_set,
            "azure.vm_scale_sets.list_instances": self._list_vm_scale_set_instances,
            "azure.vm_scale_sets.start": self._start_vm_scale_set,
            "azure.vm_scale_sets.power_off": self._power_off_vm_scale_set,
            "azure.vm_scale_sets.restart": self._restart_vm_scale_set,
            "azure.vm_scale_sets.deallocate": self._deallocate_vm_scale_set,
            "azure.vm_scale_sets.scale": self._scale_vm_scale_set,
            "azure.vm_scale_sets.delete": self._delete_vm_scale_set,
            "azure.disks.list": self._list_disks,
            "azure.disks.get": self._get_disk,
            "azure.disks.update": self._update_disk,
            "azure.disks.delete": self._delete_disk,
            "azure.snapshots.list": self._list_snapshots,
            "azure.snapshots.create": self._create_snapshot,
            "azure.snapshots.delete": self._delete_snapshot,
            "azure.images.list": self._list_images,
            "azure.availability_sets.list": self._list_availability_sets,
            # Network
            "azure.virtual_networks.list": self._list_virtual_networks,
            "azure.virtual_networks.get": self._get_virtual_network,
            "azure.subnets.list": self._list_subnets,
            "azure.network_security_groups.list": self._list_nsgs,
            "azure.network_security_groups.get": self._get_nsg,
            "azure.network_security_groups.create_rule": self._create_nsg_rule,
            "azure.network_security_groups.delete_rule": self._delete_nsg_rule,
            "azure.public_ips.list": self._list_public_ips,
            "azure.network_interfaces.list": self._list_network_interfaces,
            "azure.load_balancers.list": self._list_load_balancers,
            "azure.route_tables.list": self._list_route_tables,
            "azure.dns.list_zones": self._list_dns_zones,
            "azure.dns.list_record_sets": self._list_dns_record_sets,
            "azure.dns.upsert_record_set": self._upsert_dns_record_set,
            "azure.dns.delete_record_set": self._delete_dns_record_set,
            "azure.private_dns.list_zones": self._list_private_dns_zones,
            # Storage
            "azure.storage_accounts.get": self._get_storage_account,
            "azure.storage_accounts.create": self._create_storage_account,
            "azure.storage_accounts.delete": self._delete_storage_account,
            "azure.storage_accounts.regenerate_key": self._regenerate_storage_key,
            "azure.storage_accounts.check_name": self._check_storage_name,
            "azure.storage.create_container": self._create_storage_container,
            "azure.storage.delete_container": self._delete_storage_container,
            "azure.storage.list_file_shares": self._list_file_shares,
            "azure.storage.list_queues": self._list_storage_queues,
            "azure.storage.list_tables": self._list_storage_tables,
            # App Service
            "azure.web_apps.get": self._get_site,
            "azure.web_apps.get_config": self._get_site_config,
            "azure.web_apps.list_app_settings": self._list_app_settings,
            "azure.web_apps.update_app_settings": self._update_app_settings,
            "azure.web_apps.list_slots": self._list_slots,
            "azure.web_apps.swap_slot": self._swap_slot,
            "azure.web_apps.list_deployments": self._list_site_deployments,
            "azure.app_service_plans.list": self._list_app_service_plans,
            "azure.function_apps.get": self._get_site,
            "azure.function_apps.start": self._start_function_app,
            "azure.function_apps.stop": self._stop_function_app,
            "azure.function_apps.list_functions": self._list_functions,
            "azure.function_apps.sync_triggers": self._sync_function_triggers,
            # Key Vault
            "azure.key_vault.get_vault": self._get_key_vault,
            "azure.key_vault.list_deleted_vaults": self._list_deleted_key_vaults,
            "azure.key_vault.set_secret": self._set_key_vault_secret,
            "azure.key_vault.update_secret": self._update_key_vault_secret,
            "azure.key_vault.delete_secret": self._delete_key_vault_secret,
            "azure.key_vault.list_secret_versions": self._list_secret_versions,
            "azure.key_vault.list_deleted_secrets": self._list_deleted_secrets,
            "azure.key_vault.recover_deleted_secret": self._recover_deleted_secret,
            "azure.key_vault.purge_deleted_secret": self._purge_deleted_secret,
            "azure.key_vault.list_keys": self._list_key_vault_keys,
            "azure.key_vault.get_key": self._get_key_vault_key,
            "azure.key_vault.list_certificates": self._list_key_vault_certificates,
            "azure.key_vault.get_certificate": self._get_key_vault_certificate,
            # Monitor and Cost
            "azure.monitor.get_alert": self._get_alert,
            "azure.monitor.change_alert_state": self._change_alert_state,
            "azure.monitor.list_metric_definitions": self._list_metric_definitions,
            "azure.monitor.list_action_groups": self._list_action_groups,
            "azure.monitor.list_metric_alert_rules": self._list_metric_alert_rules,
            "azure.monitor.list_log_alert_rules": self._list_log_alert_rules,
            "azure.monitor.list_activity_log_alert_rules": self._list_activity_alerts,
            "azure.monitor.list_diagnostic_settings": self._list_diagnostic_settings,
            "azure.log_analytics.list_workspaces": self._list_log_workspaces,
            "azure.cost.query": self._query_cost,
            "azure.cost.forecast": self._forecast_cost,
            "azure.cost.list_budgets": self._list_budgets,
            "azure.cost.get_budget": self._get_budget,
            "azure.cost.create_budget": self._create_budget,
            "azure.cost.delete_budget": self._delete_budget,
            # Containers
            "azure.aks.list_clusters": self._list_aks_clusters,
            "azure.aks.get_cluster": self._get_aks_cluster,
            "azure.aks.start_cluster": self._start_aks_cluster,
            "azure.aks.stop_cluster": self._stop_aks_cluster,
            "azure.aks.list_agent_pools": self._list_aks_agent_pools,
            "azure.aks.scale_agent_pool": self._scale_aks_agent_pool,
            "azure.aks.get_upgrade_profile": self._get_aks_upgrade_profile,
            "azure.container_instances.list": self._list_container_groups,
            "azure.container_instances.get": self._get_container_group,
            "azure.container_instances.start": self._start_container_group,
            "azure.container_instances.stop": self._stop_container_group,
            "azure.container_instances.restart": self._restart_container_group,
            "azure.container_instances.delete": self._delete_container_group,
            "azure.container_instances.get_logs": self._get_container_logs,
            "azure.container_registry.list": self._list_container_registries,
            "azure.container_apps.list": self._list_container_apps,
            "azure.container_apps.get": self._get_container_app,
            "azure.container_apps.start": self._start_container_app,
            "azure.container_apps.stop": self._stop_container_app,
            "azure.container_apps.list_revisions": self._list_container_app_revisions,
            "azure.container_apps.list_environments": self._list_container_app_envs,
            # Databases
            "azure.sql.list_servers": self._list_sql_servers,
            "azure.sql.list_databases": self._list_sql_databases,
            "azure.sql.get_database": self._get_sql_database,
            "azure.sql.list_firewall_rules": self._list_sql_firewall_rules,
            "azure.sql.create_firewall_rule": self._create_sql_firewall_rule,
            "azure.sql.delete_firewall_rule": self._delete_sql_firewall_rule,
            "azure.cosmos_db.list_accounts": self._list_cosmos_accounts,
            "azure.postgresql.list_servers": self._list_postgres_servers,
            "azure.postgresql.start_server": self._start_postgres_server,
            "azure.postgresql.stop_server": self._stop_postgres_server,
            "azure.postgresql.restart_server": self._restart_postgres_server,
            "azure.mysql.list_servers": self._list_mysql_servers,
            "azure.mysql.start_server": self._start_mysql_server,
            "azure.mysql.stop_server": self._stop_mysql_server,
            "azure.mysql.restart_server": self._restart_mysql_server,
            "azure.redis.list": self._list_redis_caches,
            # Advisor, health and security
            "azure.advisor.list_recommendations": self._list_advisor_recommendations,
            "azure.resource_health.list_statuses": self._list_availability_statuses,
            "azure.resource_health.get_status": self._get_availability_status,
            "azure.service_health.list_events": self._list_service_health_events,
            "azure.security.list_alerts": self._list_security_alerts,
            "azure.security.list_secure_scores": self._list_secure_scores,
            "azure.security.list_assessments": self._list_security_assessments,
            # Resource Manager (moves, templates, policy, identities)
            "azure.resources.move": self._move_resources,
            "azure.resources.validate_move": self._validate_move_resources,
            "azure.resource_groups.export_template": self._export_template,
            "azure.policy.get_assignment": self._get_policy_assignment,
            "azure.policy.create_assignment": self._create_policy_assignment,
            "azure.policy.delete_assignment": self._delete_policy_assignment,
            "azure.policy.get_definition": self._get_policy_definition,
            "azure.policy.list_set_definitions": self._list_policy_set_definitions,
            "azure.policy.list_exemptions": self._list_policy_exemptions,
            "azure.policy.trigger_evaluation": self._trigger_policy_evaluation,
            "azure.policy.summarize_states": self._summarize_policy_states,
            "azure.management_groups.list_subscriptions": self._list_mg_subscriptions,
            "azure.managed_identities.list": self._list_identities,
            "azure.managed_identities.get": self._get_identity,
            "azure.managed_identities.create": self._create_identity,
            "azure.managed_identities.delete": self._delete_identity,
            "azure.managed_identities.list_federated_credentials": (
                self._list_federated_credentials
            ),
            "azure.managed_identities.create_federated_credential": (
                self._create_federated_credential
            ),
            "azure.managed_identities.delete_federated_credential": (
                self._delete_federated_credential
            ),
            # Compute (create, run commands, galleries, placement)
            "azure.virtual_machines.create": self._create_virtual_machine,
            "azure.virtual_machines.generalize": self._generalize_virtual_machine,
            "azure.virtual_machines.reimage": self._reimage_virtual_machine,
            "azure.virtual_machines.reapply": self._reapply_virtual_machine,
            "azure.virtual_machines.list_run_commands": self._list_run_commands,
            "azure.virtual_machines.create_run_command": self._create_run_command,
            "azure.virtual_machines.get_run_command": self._get_run_command,
            "azure.virtual_machines.delete_run_command": self._delete_run_command,
            "azure.vm_scale_sets.reimage": self._reimage_vm_scale_set,
            "azure.vm_scale_sets.delete_instances": self._delete_vmss_instances,
            "azure.vm_scale_sets.upgrade_instances": self._upgrade_vmss_instances,
            "azure.disks.create": self._create_disk,
            "azure.galleries.list": self._list_galleries,
            "azure.galleries.list_images": self._list_gallery_images,
            "azure.galleries.list_image_versions": self._list_gallery_image_versions,
            "azure.dedicated_host_groups.list": self._list_host_groups,
            "azure.proximity_placement_groups.list": self._list_proximity_groups,
            "azure.ssh_public_keys.list": self._list_ssh_public_keys,
            # Network (writes, gateways, private DNS)
            "azure.virtual_networks.create": self._create_virtual_network,
            "azure.virtual_networks.delete": self._delete_virtual_network,
            "azure.subnets.get": self._get_subnet,
            "azure.subnets.create": self._create_subnet,
            "azure.subnets.delete": self._delete_subnet,
            "azure.virtual_networks.list_peerings": self._list_vnet_peerings,
            "azure.virtual_networks.create_peering": self._create_vnet_peering,
            "azure.virtual_networks.delete_peering": self._delete_vnet_peering,
            "azure.public_ips.create": self._create_public_ip,
            "azure.public_ips.delete": self._delete_public_ip,
            "azure.network_interfaces.get": self._get_network_interface,
            "azure.network_interfaces.create": self._create_network_interface,
            "azure.network_interfaces.delete": self._delete_network_interface,
            "azure.network_security_groups.create": self._create_nsg,
            "azure.network_security_groups.delete": self._delete_nsg,
            "azure.route_tables.create": self._create_route_table,
            "azure.route_tables.delete": self._delete_route_table,
            "azure.route_tables.create_route": self._create_route,
            "azure.route_tables.delete_route": self._delete_route,
            "azure.load_balancers.get": self._get_load_balancer,
            "azure.private_endpoints.list": self._list_private_endpoints,
            "azure.application_gateways.list": self._list_app_gateways,
            "azure.application_gateways.start": self._start_app_gateway,
            "azure.application_gateways.stop": self._stop_app_gateway,
            "azure.firewalls.list": self._list_firewalls,
            "azure.nat_gateways.list": self._list_nat_gateways,
            "azure.bastion_hosts.list": self._list_bastion_hosts,
            "azure.network_watchers.list": self._list_network_watchers,
            "azure.dns.get_zone": self._get_dns_zone,
            "azure.dns.create_zone": self._create_dns_zone,
            "azure.dns.delete_zone": self._delete_dns_zone,
            "azure.private_dns.create_zone": self._create_private_dns_zone,
            "azure.private_dns.delete_zone": self._delete_private_dns_zone,
            "azure.private_dns.list_record_sets": self._list_private_record_sets,
            "azure.private_dns.upsert_record_set": self._upsert_private_record_set,
            "azure.private_dns.delete_record_set": self._delete_private_record_set,
            "azure.private_dns.list_virtual_network_links": self._list_vnet_links,
            "azure.private_dns.create_virtual_network_link": self._create_vnet_link,
            "azure.private_dns.delete_virtual_network_link": self._delete_vnet_link,
            # Storage (account update, shares, queues, tables, policies)
            "azure.storage_accounts.update": self._update_storage_account,
            "azure.storage.create_file_share": self._create_file_share,
            "azure.storage.delete_file_share": self._delete_file_share,
            "azure.storage.create_queue": self._create_storage_queue,
            "azure.storage.delete_queue": self._delete_storage_queue,
            "azure.storage.create_table": self._create_storage_table,
            "azure.storage.delete_table": self._delete_storage_table,
            "azure.storage.get_blob_service_properties": self._get_blob_service,
            "azure.storage.update_blob_service_properties": self._update_blob_service,
            "azure.storage.get_lifecycle_policy": self._get_lifecycle_policy,
            "azure.storage.delete_lifecycle_policy": self._delete_lifecycle_policy,
            # Key Vault (vault management, keys, crypto, certificates)
            "azure.key_vault.create_vault": self._create_key_vault,
            "azure.key_vault.update_vault": self._update_key_vault,
            "azure.key_vault.delete_vault": self._delete_key_vault,
            "azure.key_vault.purge_deleted_vault": self._purge_deleted_key_vault,
            "azure.key_vault.update_access_policy": self._update_access_policy,
            "azure.key_vault.create_key": self._create_kv_key,
            "azure.key_vault.rotate_key": self._rotate_kv_key,
            "azure.key_vault.update_key": self._update_kv_key,
            "azure.key_vault.delete_key": self._delete_kv_key,
            "azure.key_vault.list_key_versions": self._list_kv_key_versions,
            "azure.key_vault.list_deleted_keys": self._list_deleted_kv_keys,
            "azure.key_vault.recover_deleted_key": self._recover_deleted_kv_key,
            "azure.key_vault.purge_deleted_key": self._purge_deleted_kv_key,
            "azure.key_vault.encrypt": self._kv_encrypt,
            "azure.key_vault.decrypt": self._kv_decrypt,
            "azure.key_vault.sign": self._kv_sign,
            "azure.key_vault.verify": self._kv_verify,
            "azure.key_vault.wrap_key": self._kv_wrap_key,
            "azure.key_vault.unwrap_key": self._kv_unwrap_key,
            "azure.key_vault.create_certificate": self._create_kv_certificate,
            "azure.key_vault.get_certificate_operation": self._get_kv_cert_operation,
            "azure.key_vault.get_certificate_policy": self._get_kv_cert_policy,
            "azure.key_vault.list_certificate_versions": self._list_kv_cert_versions,
            "azure.key_vault.delete_certificate": self._delete_kv_certificate,
            "azure.key_vault.list_deleted_certificates": self._list_deleted_kv_certs,
            "azure.key_vault.recover_deleted_certificate": self._recover_kv_cert,
            "azure.key_vault.purge_deleted_certificate": self._purge_kv_cert,
            # Monitor (rule, action group and diagnostic writes; inventory)
            "azure.monitor.create_action_group": self._create_action_group,
            "azure.monitor.delete_action_group": self._delete_action_group,
            "azure.monitor.create_metric_alert_rule": self._create_metric_alert,
            "azure.monitor.set_metric_alert_rule_enabled": self._enable_metric_alert,
            "azure.monitor.delete_metric_alert_rule": self._delete_metric_alert,
            "azure.monitor.set_log_alert_rule_enabled": self._enable_log_alert,
            "azure.monitor.delete_log_alert_rule": self._delete_log_alert,
            "azure.monitor.set_activity_log_alert_rule_enabled": (
                self._enable_activity_alert
            ),
            "azure.monitor.delete_activity_log_alert_rule": self._delete_activity_alert,
            "azure.monitor.list_diagnostic_categories": self._list_diag_categories,
            "azure.monitor.create_diagnostic_setting": self._create_diag_setting,
            "azure.monitor.delete_diagnostic_setting": self._delete_diag_setting,
            "azure.monitor.list_autoscale_settings": self._list_autoscale_settings,
            "azure.monitor.list_data_collection_rules": self._list_dcrs,
            "azure.app_insights.list_components": self._list_app_insights,
            "azure.app_insights.get_component": self._get_app_insights,
            "azure.log_analytics.get_workspace": self._get_log_workspace,
            "azure.log_analytics.create_workspace": self._create_log_workspace,
            "azure.log_analytics.delete_workspace": self._delete_log_workspace,
            # App Service (config, slots, host names, certificates, static sites)
            "azure.web_apps.update": self._update_site,
            "azure.web_apps.update_config": self._update_site_config,
            "azure.web_apps.list_connection_strings": self._list_connection_strings,
            "azure.web_apps.get_logs_config": self._get_logs_config,
            "azure.web_apps.start_slot": self._start_slot,
            "azure.web_apps.stop_slot": self._stop_slot,
            "azure.web_apps.restart_slot": self._restart_slot,
            "azure.web_apps.list_hostnames": self._list_hostnames,
            "azure.web_apps.add_hostname": self._add_hostname,
            "azure.web_apps.delete_hostname": self._delete_hostname,
            "azure.app_service.list_certificates": self._list_web_certificates,
            "azure.static_web_apps.list": self._list_static_sites,
            "azure.static_web_apps.get": self._get_static_site,
            "azure.static_web_apps.list_builds": self._list_static_site_builds,
            "azure.static_web_apps.list_custom_domains": self._list_static_domains,
            # Containers (AKS upgrades and pools, registries, revisions, jobs)
            "azure.aks.upgrade_cluster": self._upgrade_aks_cluster,
            "azure.aks.create_agent_pool": self._create_aks_agent_pool,
            "azure.aks.upgrade_agent_pool": self._upgrade_aks_agent_pool,
            "azure.aks.delete_agent_pool": self._delete_aks_agent_pool,
            "azure.container_registry.get": self._get_container_registry,
            "azure.container_registry.list_replications": self._list_acr_replications,
            "azure.container_registry.list_webhooks": self._list_acr_webhooks,
            "azure.container_registry.get_usage": self._get_acr_usage,
            "azure.container_apps.activate_revision": self._activate_revision,
            "azure.container_apps.deactivate_revision": self._deactivate_revision,
            "azure.container_apps.restart_revision": self._restart_revision,
            "azure.container_apps.list_jobs": self._list_container_app_jobs,
            "azure.container_apps.start_job": self._start_container_app_job,
            "azure.container_apps.list_job_executions": self._list_job_executions,
            # Databases (SQL writes, flexible server rules, Cosmos, Redis)
            "azure.sql.create_database": self._create_sql_database,
            "azure.sql.update_database": self._update_sql_database,
            "azure.sql.delete_database": self._delete_sql_database,
            "azure.sql.list_elastic_pools": self._list_sql_elastic_pools,
            "azure.sql.list_managed_instances": self._list_sql_managed_instances,
            "azure.postgresql.list_databases": self._list_postgres_databases,
            "azure.postgresql.list_firewall_rules": self._list_postgres_rules,
            "azure.postgresql.create_firewall_rule": self._create_postgres_rule,
            "azure.postgresql.delete_firewall_rule": self._delete_postgres_rule,
            "azure.mysql.list_databases": self._list_mysql_databases,
            "azure.mysql.list_firewall_rules": self._list_mysql_rules,
            "azure.mysql.create_firewall_rule": self._create_mysql_rule,
            "azure.mysql.delete_firewall_rule": self._delete_mysql_rule,
            "azure.cosmos_db.get_account": self._get_cosmos_account,
            "azure.cosmos_db.list_sql_databases": self._list_cosmos_sql_databases,
            "azure.cosmos_db.list_sql_containers": self._list_cosmos_sql_containers,
            "azure.redis.get": self._get_redis_cache,
            "azure.redis.reboot": self._reboot_redis_cache,
            # Cost exports and usage, Defender actions, Advisor suppressions
            "azure.cost.list_exports": self._list_cost_exports,
            "azure.cost.run_export": self._run_cost_export,
            "azure.cost.list_usage_details": self._list_usage_details,
            "azure.security.update_alert_state": self._update_security_alert,
            "azure.security.list_pricings": self._list_security_pricings,
            "azure.security.update_pricing": self._update_security_pricing,
            "azure.advisor.list_suppressions": self._list_advisor_suppressions,
            "azure.advisor.suppress_recommendation": self._suppress_recommendation,
            "azure.advisor.delete_suppression": self._delete_advisor_suppression,
            # Messaging (Event Hubs, Service Bus, Event Grid)
            "azure.event_hubs.list_namespaces": self._list_eh_namespaces,
            "azure.event_hubs.get_namespace": self._get_eh_namespace,
            "azure.event_hubs.list_hubs": self._list_event_hubs,
            "azure.event_hubs.create_hub": self._create_event_hub,
            "azure.event_hubs.delete_hub": self._delete_event_hub,
            "azure.event_hubs.list_consumer_groups": self._list_consumer_groups,
            "azure.event_hubs.create_consumer_group": self._create_consumer_group,
            "azure.event_hubs.delete_consumer_group": self._delete_consumer_group,
            "azure.service_bus.list_namespaces": self._list_sb_namespaces,
            "azure.service_bus.get_namespace": self._get_sb_namespace,
            "azure.service_bus.list_queues": self._list_sb_queues,
            "azure.service_bus.get_queue": self._get_sb_queue,
            "azure.service_bus.create_queue": self._create_sb_queue,
            "azure.service_bus.delete_queue": self._delete_sb_queue,
            "azure.service_bus.list_topics": self._list_sb_topics,
            "azure.service_bus.create_topic": self._create_sb_topic,
            "azure.service_bus.delete_topic": self._delete_sb_topic,
            "azure.service_bus.list_subscriptions": self._list_sb_subscriptions,
            "azure.service_bus.create_subscription": self._create_sb_subscription,
            "azure.service_bus.delete_subscription": self._delete_sb_subscription,
            "azure.event_grid.list_topics": self._list_eg_topics,
            "azure.event_grid.list_system_topics": self._list_eg_system_topics,
            "azure.event_grid.list_domains": self._list_eg_domains,
            "azure.event_grid.list_event_subscriptions": self._list_eg_subscriptions,
            "azure.event_grid.delete_event_subscription": self._delete_eg_subscription,
            # Integration (Logic Apps, Data Factory, API Management)
            "azure.logic_apps.list_workflows": self._list_logic_workflows,
            "azure.logic_apps.get_workflow": self._get_logic_workflow,
            "azure.logic_apps.enable_workflow": self._enable_logic_workflow,
            "azure.logic_apps.disable_workflow": self._disable_logic_workflow,
            "azure.logic_apps.list_runs": self._list_logic_runs,
            "azure.logic_apps.get_run": self._get_logic_run,
            "azure.logic_apps.cancel_run": self._cancel_logic_run,
            "azure.logic_apps.list_triggers": self._list_logic_triggers,
            "azure.logic_apps.run_trigger": self._run_logic_trigger,
            "azure.data_factory.list_factories": self._list_data_factories,
            "azure.data_factory.list_pipelines": self._list_adf_pipelines,
            "azure.data_factory.create_pipeline_run": self._create_adf_run,
            "azure.data_factory.get_pipeline_run": self._get_adf_run,
            "azure.data_factory.query_pipeline_runs": self._query_adf_runs,
            "azure.data_factory.cancel_pipeline_run": self._cancel_adf_run,
            "azure.data_factory.list_triggers": self._list_adf_triggers,
            "azure.data_factory.start_trigger": self._start_adf_trigger,
            "azure.data_factory.stop_trigger": self._stop_adf_trigger,
            "azure.api_management.list_services": self._list_apim_services,
            "azure.api_management.get_service": self._get_apim_service,
            "azure.api_management.list_apis": self._list_apim_apis,
            "azure.api_management.get_api": self._get_apim_api,
            "azure.api_management.list_operations": self._list_apim_operations,
            "azure.api_management.delete_api": self._delete_apim_api,
            "azure.api_management.list_products": self._list_apim_products,
            "azure.api_management.list_subscriptions": self._list_apim_subscriptions,
            "azure.api_management.list_backends": self._list_apim_backends,
            # Operations (Automation, Backup, CDN and Front Door, analytics)
            "azure.automation.list_accounts": self._list_automation_accounts,
            "azure.automation.list_runbooks": self._list_runbooks,
            "azure.automation.start_runbook": self._start_runbook,
            "azure.automation.list_jobs": self._list_automation_jobs,
            "azure.automation.get_job": self._get_automation_job,
            "azure.automation.stop_job": self._stop_automation_job,
            "azure.automation.list_job_streams": self._list_job_streams,
            "azure.backup.list_vaults": self._list_recovery_vaults,
            "azure.backup.get_vault": self._get_recovery_vault,
            "azure.backup.list_policies": self._list_backup_policies,
            "azure.backup.list_protected_items": self._list_protected_items,
            "azure.backup.list_recovery_points": self._list_recovery_points,
            "azure.backup.trigger_backup": self._trigger_backup,
            "azure.backup.list_jobs": self._list_backup_jobs,
            "azure.cdn.list_profiles": self._list_cdn_profiles,
            "azure.cdn.list_endpoints": self._list_cdn_endpoints,
            "azure.cdn.purge_endpoint": self._purge_cdn_endpoint,
            "azure.cdn.list_afd_endpoints": self._list_afd_endpoints,
            "azure.cdn.purge_afd_endpoint": self._purge_afd_endpoint,
            "azure.cdn.list_custom_domains": self._list_afd_custom_domains,
            "azure.synapse.list_workspaces": self._list_synapse_workspaces,
            "azure.synapse.list_sql_pools": self._list_synapse_sql_pools,
            "azure.synapse.pause_sql_pool": self._pause_sql_pool,
            "azure.synapse.resume_sql_pool": self._resume_sql_pool,
            "azure.databricks.list_workspaces": self._list_databricks_workspaces,
            "azure.batch.list_accounts": self._list_batch_accounts,
            "azure.batch.list_pools": self._list_batch_pools,
            "azure.machine_learning.list_workspaces": self._list_ml_workspaces,
            "azure.machine_learning.list_computes": self._list_ml_computes,
            # RBAC custom roles and PIM, log and activity alert rules, cost exports
            "azure.rbac.create_role_definition": self._create_role_definition,
            "azure.rbac.delete_role_definition": self._delete_role_definition,
            "azure.rbac.list_deny_assignments": self._list_deny_assignments,
            "azure.rbac.list_eligible_roles": self._list_eligible_roles,
            "azure.rbac.list_active_role_schedules": self._list_active_schedules,
            "azure.rbac.activate_eligible_role": self._activate_eligible_role,
            "azure.monitor.create_log_alert_rule": self._create_log_alert,
            "azure.monitor.create_activity_log_alert_rule": self._create_activity_alert,
            "azure.cost.create_export": self._create_cost_export,
            "azure.cost.delete_export": self._delete_cost_export,
            "azure.cost.list_reservation_orders": self._list_reservation_orders,
            "azure.cost.list_savings_plan_orders": self._list_savings_plan_orders,
            # Disk encryption, capacity, galleries, VPN gateways, network policies
            "azure.disk_encryption_sets.list": self._list_disk_encryption_sets,
            "azure.capacity_reservation_groups.list": self._list_capacity_groups,
            "azure.vm_scale_sets.update": self._update_vmss,
            "azure.galleries.create_image_version": self._create_image_version,
            "azure.virtual_network_gateways.list": self._list_vnet_gateways,
            "azure.virtual_network_gateways.reset": self._reset_vnet_gateway,
            "azure.virtual_network_gateways.list_connections": self._list_gw_connections,
            "azure.express_route_circuits.list": self._list_express_route_circuits,
            "azure.firewall_policies.list": self._list_firewall_policies,
            "azure.waf_policies.list": self._list_waf_policies,
            "azure.ddos_protection_plans.list": self._list_ddos_plans,
            "azure.private_link_services.list": self._list_private_link_services,
            # App Service plans and slots, ACR tasks, AKS maintenance, container writes
            "azure.app_service_plans.get": self._get_app_service_plan,
            "azure.app_service_plans.scale": self._scale_app_service_plan,
            "azure.web_apps.delete": self._delete_site,
            "azure.web_apps.create_slot": self._create_slot,
            "azure.web_apps.delete_slot": self._delete_slot,
            "azure.container_registry.list_tasks": self._list_acr_tasks,
            "azure.container_registry.list_runs": self._list_acr_runs,
            "azure.container_registry.run_task": self._run_acr_task,
            "azure.aks.list_maintenance_configurations": self._list_aks_maintenance,
            "azure.container_apps.update": self._update_container_app,
            "azure.container_instances.create": self._create_container_group,
            # SQL HA and security, Cosmos throughput, Redis, flexible server writes
            "azure.sql.list_failover_groups": self._list_failover_groups,
            "azure.sql.failover_group": self._failover_group,
            "azure.sql.get_transparent_data_encryption": self._get_sql_tde,
            "azure.sql.get_auditing_settings": self._get_sql_auditing,
            "azure.cosmos_db.get_throughput": self._get_cosmos_throughput,
            "azure.cosmos_db.update_throughput": self._update_cosmos_throughput,
            "azure.redis.update": self._update_redis_cache,
            "azure.redis.list_firewall_rules": self._list_redis_rules,
            "azure.redis.create_firewall_rule": self._create_redis_rule,
            "azure.redis.delete_firewall_rule": self._delete_redis_rule,
            "azure.postgresql.create_server": self._create_postgres_server,
            "azure.postgresql.update_server": self._update_postgres_server,
            "azure.mysql.create_server": self._create_mysql_server,
            "azure.mysql.update_server": self._update_mysql_server,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        token = _LIST_TRUNCATED.set(False)
        try:
            result = handler(params, credentials)
            if _LIST_TRUNCATED.get() and isinstance(result, dict):
                result["truncated"] = True
            return result
        finally:
            _LIST_TRUNCATED.reset(token)

    def _do_request(self, method: str, path: str, credentials: dict, **kwargs) -> dict:
        """Make an authenticated request to the Azure Management API."""
        headers = {
            "Authorization": f"Bearer {credentials['access_token']}",
            "Content-Type": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, path, headers=headers, **kwargs)

        if resp.status_code in (202, 204) or not resp.content:
            return {}
        data = resp.json()
        if method == "GET":
            url = path if path.startswith("http") else self.base_url + path
            data = self._follow_next_links(data, url, headers, kwargs.get("params"))
        return data

    def _follow_next_links(
        self, data, url: str, headers: dict, query: Optional[dict]
    ) -> dict:
        """Append the pages behind nextLink to data["value"], on the same host."""
        if not isinstance(data, dict) or not isinstance(data.get("value"), list):
            return data
        limit = next(
            (int(query[k]) for k in LIMIT_PARAMS if (query or {}).get(k)), None
        )
        cap = min(limit or MAX_LIST_ITEMS, MAX_LIST_ITEMS)
        origin = _origin(url)
        items = data["value"]
        link = data.get("nextLink") or data.get("@odata.nextLink")
        pages = 1
        while link and len(items) < cap and pages < MAX_LIST_PAGES:
            if _origin(link) != origin:
                raise ExecutionError(
                    UPSTREAM_ERROR, "nextLink points at an unexpected host"
                )
            resp = self.http.request("GET", link, headers=headers)
            page = resp.json() if resp.content else {}
            items.extend(page.get("value") or [])
            link = page.get("nextLink") or page.get("@odata.nextLink")
            pages += 1
        cut = len(items) > cap
        del items[cap:]
        if (link or cut) and (limit is None or limit > MAX_LIST_ITEMS):
            _LIST_TRUNCATED.set(True)
        return data

    def _arm(
        self,
        method: str,
        path: str,
        api: str,
        credentials: dict,
        query: Optional[dict] = None,
        body=None,
    ) -> dict:
        kwargs = {"params": {"api-version": API_VERSIONS[api], **(query or {})}}
        if body is not None:
            kwargs["json"] = body
        return self._do_request(method, path, credentials, **kwargs)

    def _arm_list(
        self,
        path: str,
        api: str,
        credentials: dict,
        fields: Optional[dict] = None,
        query: Optional[dict] = None,
    ) -> list:
        data = self._arm("GET", path, api, credentials, query)
        return [_shape(r, fields) for r in data.get("value", [])]

    # --- Identity / Verify ---

    def _get_tenant(self, params: dict, credentials: dict) -> dict:
        """List Azure AD tenants the token can see. Used as the verify probe."""
        api_version = API_VERSIONS["tenants"]
        data = self._do_request(
            "GET",
            "/tenants",
            credentials,
            params={"api-version": api_version},
        )
        tenants = []
        for t in data.get("value", []):
            tenants.append(
                {
                    "tenant_id": t.get("tenantId"),
                    "display_name": t.get("displayName"),
                    "default_domain": t.get("defaultDomain"),
                    "tenant_category": t.get("tenantCategory"),
                }
            )
        return {"tenants": tenants}

    # --- Subscriptions ---

    def _list_subscriptions(self, params: dict, credentials: dict) -> dict:
        api_version = API_VERSIONS["subscriptions"]
        data = self._do_request(
            "GET",
            "/subscriptions",
            credentials,
            params={"api-version": api_version},
        )

        subscriptions = []
        for s in data.get("value", []):
            subscriptions.append(
                {
                    "subscription_id": s.get("subscriptionId"),
                    "display_name": s.get("displayName"),
                    "state": s.get("state"),
                    "tenant_id": s.get("tenantId"),
                }
            )
        return {"subscriptions": subscriptions}

    # --- Resource Groups ---

    def _list_resource_groups(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")

        api_version = API_VERSIONS["resource_groups"]
        query = {"api-version": api_version}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("top"):
            query["$top"] = min(params["top"], 1000)

        data = self._do_request(
            "GET",
            f"/subscriptions/{subscription_id}/resourcegroups",
            credentials,
            params=query,
        )

        groups = []
        for rg in data.get("value", []):
            groups.append(
                {
                    "id": rg.get("id"),
                    "name": rg.get("name"),
                    "location": rg.get("location"),
                    "provisioning_state": rg.get("properties", {}).get(
                        "provisioningState"
                    ),
                    "tags": rg.get("tags", {}),
                }
            )
        return {"resource_groups": groups}

    def _get_resource_group(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")

        api_version = API_VERSIONS["resource_groups"]
        data = self._do_request(
            "GET",
            f"/subscriptions/{subscription_id}/resourcegroups/{name}",
            credentials,
            params={"api-version": api_version},
        )

        return {
            "resource_group": {
                "id": data.get("id"),
                "name": data.get("name"),
                "location": data.get("location"),
                "provisioning_state": data.get("properties", {}).get(
                    "provisioningState"
                ),
                "tags": data.get("tags", {}),
            }
        }

    # --- Virtual Machines ---

    def _list_virtual_machines(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")

        api_version = API_VERSIONS["virtual_machines"]
        resource_group = params.get("resource_group")

        if resource_group:
            path = (
                f"/subscriptions/{subscription_id}"
                f"/resourceGroups/{resource_group}"
                f"/providers/Microsoft.Compute/virtualMachines"
            )
        else:
            path = (
                f"/subscriptions/{subscription_id}"
                f"/providers/Microsoft.Compute/virtualMachines"
            )

        data = self._do_request(
            "GET",
            path,
            credentials,
            params={"api-version": api_version},
        )

        vms = []
        for vm in data.get("value", []):
            props = vm.get("properties", {})
            hw = props.get("hardwareProfile", {})
            os_profile = props.get("osProfile", {})
            vms.append(
                {
                    "id": vm.get("id"),
                    "name": vm.get("name"),
                    "location": vm.get("location"),
                    "vm_size": hw.get("vmSize"),
                    "os_type": os_profile.get("computerName"),
                    "provisioning_state": props.get("provisioningState"),
                    "tags": vm.get("tags", {}),
                }
            )
        return {"virtual_machines": vms}

    def _get_virtual_machine(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")
        resource_group = params.get("resource_group")
        if not resource_group:
            raise ExecutionError(BAD_REQUEST, "resource_group is required")
        vm_name = params.get("vm_name")
        if not vm_name:
            raise ExecutionError(BAD_REQUEST, "vm_name is required")

        api_version = API_VERSIONS["virtual_machines"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Compute/virtualMachines/{vm_name}"
        )
        query = {"api-version": api_version, "$expand": "instanceView"}

        data = self._do_request("GET", path, credentials, params=query)

        props = data.get("properties", {})
        hw = props.get("hardwareProfile", {})
        os_profile = props.get("osProfile", {})
        storage = props.get("storageProfile", {})
        instance_view = props.get("instanceView", {})

        statuses = []
        for s in instance_view.get("statuses", []):
            statuses.append(
                {
                    "code": s.get("code"),
                    "display_status": s.get("displayStatus"),
                    "level": s.get("level"),
                }
            )

        image_ref = storage.get("imageReference", {})

        return {
            "virtual_machine": {
                "id": data.get("id"),
                "name": data.get("name"),
                "location": data.get("location"),
                "vm_size": hw.get("vmSize"),
                "computer_name": os_profile.get("computerName"),
                "admin_username": os_profile.get("adminUsername"),
                "provisioning_state": props.get("provisioningState"),
                "image": {
                    "publisher": image_ref.get("publisher"),
                    "offer": image_ref.get("offer"),
                    "sku": image_ref.get("sku"),
                    "version": image_ref.get("version"),
                },
                "statuses": statuses,
                "tags": data.get("tags", {}),
            }
        }

    def _start_virtual_machine(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")
        resource_group = params.get("resource_group")
        if not resource_group:
            raise ExecutionError(BAD_REQUEST, "resource_group is required")
        vm_name = params.get("vm_name")
        if not vm_name:
            raise ExecutionError(BAD_REQUEST, "vm_name is required")

        api_version = API_VERSIONS["virtual_machines"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Compute/virtualMachines/{vm_name}/start"
        )

        self._do_request("POST", path, credentials, params={"api-version": api_version})
        return {
            "status": "accepted",
            "message": f"Start command accepted for VM {vm_name}",
        }

    def _vm_lifecycle(self, params: dict, credentials: dict, action: str) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")
        resource_group = params.get("resource_group")
        if not resource_group:
            raise ExecutionError(BAD_REQUEST, "resource_group is required")
        vm_name = params.get("vm_name")
        if not vm_name:
            raise ExecutionError(BAD_REQUEST, "vm_name is required")

        api_version = API_VERSIONS["virtual_machines"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Compute/virtualMachines/{vm_name}/{action}"
        )
        self._do_request("POST", path, credentials, params={"api-version": api_version})
        return {
            "status": "accepted",
            "message": f"{action} command accepted for VM {vm_name}",
        }

    def _restart_virtual_machine(self, params: dict, credentials: dict) -> dict:
        return self._vm_lifecycle(params, credentials, "restart")

    def _power_off_virtual_machine(self, params: dict, credentials: dict) -> dict:
        return self._vm_lifecycle(params, credentials, "powerOff")

    def _deallocate_virtual_machine(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")
        resource_group = params.get("resource_group")
        if not resource_group:
            raise ExecutionError(BAD_REQUEST, "resource_group is required")
        vm_name = params.get("vm_name")
        if not vm_name:
            raise ExecutionError(BAD_REQUEST, "vm_name is required")

        api_version = API_VERSIONS["virtual_machines"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Compute/virtualMachines/{vm_name}/deallocate"
        )

        self._do_request("POST", path, credentials, params={"api-version": api_version})
        return {
            "status": "accepted",
            "message": f"Deallocate command accepted for VM {vm_name}",
        }

    # --- Storage Accounts ---

    def _list_storage_accounts(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")

        api_version = API_VERSIONS["storage_accounts"]
        resource_group = params.get("resource_group")

        if resource_group:
            path = (
                f"/subscriptions/{subscription_id}"
                f"/resourceGroups/{resource_group}"
                f"/providers/Microsoft.Storage/storageAccounts"
            )
        else:
            path = (
                f"/subscriptions/{subscription_id}"
                f"/providers/Microsoft.Storage/storageAccounts"
            )

        data = self._do_request(
            "GET",
            path,
            credentials,
            params={"api-version": api_version},
        )

        accounts = []
        for sa in data.get("value", []):
            props = sa.get("properties", {})
            accounts.append(
                {
                    "id": sa.get("id"),
                    "name": sa.get("name"),
                    "location": sa.get("location"),
                    "kind": sa.get("kind"),
                    "sku": sa.get("sku", {}).get("name"),
                    "provisioning_state": props.get("provisioningState"),
                    "creation_time": props.get("creationTime"),
                    "primary_endpoints": props.get("primaryEndpoints", {}),
                    "tags": sa.get("tags", {}),
                }
            )
        return {"storage_accounts": accounts}

    # --- Function Apps ---

    def _list_function_apps(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")

        api_version = API_VERSIONS["function_apps"]
        resource_group = params.get("resource_group")

        if resource_group:
            path = (
                f"/subscriptions/{subscription_id}"
                f"/resourceGroups/{resource_group}"
                f"/providers/Microsoft.Web/sites"
            )
        else:
            path = f"/subscriptions/{subscription_id}/providers/Microsoft.Web/sites"

        data = self._do_request(
            "GET",
            path,
            credentials,
            params={"api-version": api_version},
        )

        apps = []
        for site in data.get("value", []):
            props = site.get("properties", {})
            if props.get("kind", site.get("kind", "")).startswith("functionapp"):
                apps.append(
                    {
                        "id": site.get("id"),
                        "name": site.get("name"),
                        "location": site.get("location"),
                        "kind": site.get("kind"),
                        "state": props.get("state"),
                        "default_host_name": props.get("defaultHostName"),
                        "runtime_version": props.get("functionAppConfig", {})
                        .get("runtime", {})
                        .get("name"),
                        "tags": site.get("tags", {}),
                    }
                )
        return {"function_apps": apps}

    # --- Key Vault ---

    def _list_key_vaults(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")

        api_version = API_VERSIONS["key_vault_mgmt"]
        resource_group = params.get("resource_group")

        if resource_group:
            path = (
                f"/subscriptions/{subscription_id}"
                f"/resourceGroups/{resource_group}"
                f"/providers/Microsoft.KeyVault/vaults"
            )
        else:
            path = (
                f"/subscriptions/{subscription_id}/providers/Microsoft.KeyVault/vaults"
            )

        query = {"api-version": api_version}
        if params.get("top"):
            query["$top"] = min(params["top"], 1000)

        data = self._do_request("GET", path, credentials, params=query)

        vaults = []
        for v in data.get("value", []):
            props = v.get("properties", {})
            vaults.append(
                {
                    "id": v.get("id"),
                    "name": v.get("name"),
                    "location": v.get("location"),
                    "vault_uri": props.get("vaultUri"),
                    "sku": props.get("sku", {}).get("name"),
                    "tenant_id": props.get("tenantId"),
                    "soft_delete_enabled": props.get("enableSoftDelete"),
                    "purge_protection_enabled": props.get("enablePurgeProtection"),
                    "tags": v.get("tags", {}),
                }
            )
        return {"key_vaults": vaults}

    # --- Monitor Alerts ---

    def _list_alerts(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")

        api_version = API_VERSIONS["monitor_alerts"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/providers/Microsoft.AlertsManagement/alerts"
        )

        query = {"api-version": api_version}
        if params.get("severity"):
            query["severity"] = params["severity"]
        if params.get("alert_state"):
            query["alertState"] = params["alert_state"]
        if params.get("monitor_condition"):
            query["monitorCondition"] = params["monitor_condition"]
        if params.get("time_range"):
            query["timeRange"] = params["time_range"]

        data = self._do_request("GET", path, credentials, params=query)

        alerts = []
        for a in data.get("value", []):
            props = a.get("properties", {})
            essentials = props.get("essentials", {})
            alerts.append(
                {
                    "id": a.get("id"),
                    "name": a.get("name"),
                    "severity": essentials.get("severity"),
                    "alert_state": essentials.get("alertState"),
                    "monitor_condition": essentials.get("monitorCondition"),
                    "target_resource": essentials.get("targetResource"),
                    "target_resource_type": essentials.get("targetResourceType"),
                    "signal_type": essentials.get("signalType"),
                    "start_date_time": essentials.get("startDateTime"),
                    "description": essentials.get("description"),
                }
            )
        return {"alerts": alerts}

    # --- Resources (generic) ---

    def _list_resources(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")
        api_version = API_VERSIONS["resources"]
        rg = params.get("resource_group")
        if rg:
            path = f"/subscriptions/{subscription_id}/resourceGroups/{rg}/resources"
        else:
            path = f"/subscriptions/{subscription_id}/resources"
        query = {"api-version": api_version}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 1000)
        data = self._do_request("GET", path, credentials, params=query)
        resources = []
        for r in data.get("value", []):
            resources.append(
                {
                    "id": r.get("id"),
                    "name": r.get("name"),
                    "type": r.get("type"),
                    "location": r.get("location"),
                    "kind": r.get("kind"),
                    "tags": r.get("tags", {}),
                }
            )
        return {"resources": resources}

    # --- Storage Accounts (extras) ---

    def _list_storage_account_keys(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        resource_group = params.get("resource_group")
        account_name = params.get("account_name")
        if not (subscription_id and resource_group and account_name):
            raise ExecutionError(
                BAD_REQUEST,
                "subscription_id, resource_group, and account_name are required",
            )
        api_version = API_VERSIONS["storage_accounts"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Storage/storageAccounts/{account_name}/listKeys"
        )
        data = self._do_request(
            "POST", path, credentials, params={"api-version": api_version}
        )
        keys = []
        for k in data.get("keys", []):
            keys.append(
                {
                    "key_name": k.get("keyName"),
                    "value": k.get("value"),
                    "permissions": k.get("permissions"),
                    "creation_time": k.get("creationTime"),
                }
            )
        return {"keys": keys}

    def _list_storage_containers(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        resource_group = params.get("resource_group")
        account_name = params.get("account_name")
        if not (subscription_id and resource_group and account_name):
            raise ExecutionError(
                BAD_REQUEST,
                "subscription_id, resource_group, and account_name are required",
            )
        api_version = API_VERSIONS["storage_blob"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Storage/storageAccounts/{account_name}"
            f"/blobServices/default/containers"
        )
        query = {"api-version": api_version}
        if params.get("max_page_size"):
            query["$maxpagesize"] = min(int(params["max_page_size"]), 100)
        data = self._do_request("GET", path, credentials, params=query)
        containers = []
        for c in data.get("value", []):
            props = c.get("properties", {})
            containers.append(
                {
                    "id": c.get("id"),
                    "name": c.get("name"),
                    "public_access": props.get("publicAccess"),
                    "last_modified_time": props.get("lastModifiedTime"),
                    "has_immutability_policy": props.get("hasImmutabilityPolicy"),
                }
            )
        return {"containers": containers}

    # --- Function Apps (extras) ---

    def _restart_function_app(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        resource_group = params.get("resource_group")
        name = params.get("name")
        if not (subscription_id and resource_group and name):
            raise ExecutionError(
                BAD_REQUEST,
                "subscription_id, resource_group, and name are required",
            )
        api_version = API_VERSIONS["function_apps"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Web/sites/{name}/restart"
        )
        self._do_request("POST", path, credentials, params={"api-version": api_version})
        return {"status": "accepted", "message": f"Restart accepted for {name}"}

    # --- Web Apps ---

    def _list_web_apps(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")
        api_version = API_VERSIONS["web_apps"]
        rg = params.get("resource_group")
        if rg:
            path = (
                f"/subscriptions/{subscription_id}"
                f"/resourceGroups/{rg}/providers/Microsoft.Web/sites"
            )
        else:
            path = f"/subscriptions/{subscription_id}/providers/Microsoft.Web/sites"
        data = self._do_request(
            "GET", path, credentials, params={"api-version": api_version}
        )
        apps = []
        for site in data.get("value", []):
            kind = site.get("kind", "")
            # exclude function apps from web app listings
            if "functionapp" in kind:
                continue
            props = site.get("properties", {})
            apps.append(
                {
                    "id": site.get("id"),
                    "name": site.get("name"),
                    "location": site.get("location"),
                    "kind": kind,
                    "state": props.get("state"),
                    "default_host_name": props.get("defaultHostName"),
                    "tags": site.get("tags", {}),
                }
            )
        return {"web_apps": apps}

    def _web_app_lifecycle(self, params: dict, credentials: dict, action: str) -> dict:
        subscription_id = params.get("subscription_id")
        resource_group = params.get("resource_group")
        name = params.get("name")
        if not (subscription_id and resource_group and name):
            raise ExecutionError(
                BAD_REQUEST,
                "subscription_id, resource_group, and name are required",
            )
        api_version = API_VERSIONS["web_apps"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Web/sites/{name}/{action}"
        )
        self._do_request("POST", path, credentials, params={"api-version": api_version})
        return {"status": "accepted", "message": f"{action} accepted for {name}"}

    def _start_web_app(self, params: dict, credentials: dict) -> dict:
        return self._web_app_lifecycle(params, credentials, "start")

    def _stop_web_app(self, params: dict, credentials: dict) -> dict:
        return self._web_app_lifecycle(params, credentials, "stop")

    def _restart_web_app(self, params: dict, credentials: dict) -> dict:
        return self._web_app_lifecycle(params, credentials, "restart")

    # --- Key Vault (data plane) ---

    def _key_vault_request(
        self, method: str, vault_uri: str, path: str, credentials: dict, **kwargs
    ) -> dict:
        """Issue a Key Vault data-plane request against vault_uri host."""
        parsed = urlparse(vault_uri)
        host = (parsed.hostname or "").lower()
        if (
            parsed.scheme != "https"
            or parsed.path not in ("", "/")
            or parsed.query
            or not host.endswith(KEY_VAULT_HOST_SUFFIXES)
        ):
            raise ExecutionError(
                BAD_REQUEST, "vault_uri must look like https://<name>.vault.azure.net"
            )
        url = f"https://{host}{path}"
        headers = {
            "Authorization": f"Bearer {credentials['access_token']}",
            "Content-Type": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, url, headers=headers, **kwargs)
        if resp.status_code == 204 or not resp.content:
            return {}
        data = resp.json()
        if method == "GET":
            data = self._follow_next_links(data, url, headers, kwargs.get("params"))
        return data

    def _list_key_vault_secrets(self, params: dict, credentials: dict) -> dict:
        vault_uri = params.get("vault_uri")
        if not vault_uri:
            raise ExecutionError(BAD_REQUEST, "vault_uri is required")
        query = {"api-version": API_VERSIONS["key_vault_data"]}
        if params.get("maxresults"):
            query["maxresults"] = min(int(params["maxresults"]), 25)
        data = self._key_vault_request(
            "GET", vault_uri, "/secrets", credentials, params=query
        )
        secrets = []
        for s in data.get("value", []):
            attrs = s.get("attributes", {})
            secrets.append(
                {
                    "id": s.get("id"),
                    "enabled": attrs.get("enabled"),
                    "created": attrs.get("created"),
                    "updated": attrs.get("updated"),
                    "content_type": s.get("contentType"),
                    "tags": s.get("tags", {}),
                }
            )
        return {"secrets": secrets}

    def _get_key_vault_secret(self, params: dict, credentials: dict) -> dict:
        vault_uri = params.get("vault_uri")
        secret_name = params.get("secret_name")
        if not vault_uri or not secret_name:
            raise ExecutionError(BAD_REQUEST, "vault_uri and secret_name are required")
        version = params.get("version", "")
        path = f"/secrets/{secret_name}"
        if version:
            path += f"/{version}"
        data = self._key_vault_request(
            "GET",
            vault_uri,
            path,
            credentials,
            params={"api-version": API_VERSIONS["key_vault_data"]},
        )
        attrs = data.get("attributes", {})
        return {
            "secret": {
                "id": data.get("id"),
                "value": data.get("value"),
                "content_type": data.get("contentType"),
                "enabled": attrs.get("enabled"),
                "tags": data.get("tags", {}),
            }
        }

    # --- Monitor (extras) ---

    def _list_metrics(self, params: dict, credentials: dict) -> dict:
        resource_uri = params.get("resource_uri")
        metricnames = params.get("metricnames")
        if not resource_uri or not metricnames:
            raise ExecutionError(
                BAD_REQUEST, "resource_uri and metricnames are required"
            )
        api_version = API_VERSIONS["monitor_metrics"]
        path = f"/{resource_uri.lstrip('/')}/providers/microsoft.insights/metrics"
        query = {"api-version": api_version, "metricnames": metricnames}
        for k in ("timespan", "interval", "aggregation"):
            if params.get(k):
                query[k] = params[k]
        data = self._do_request("GET", path, credentials, params=query)
        return {
            "timespan": data.get("timespan"),
            "interval": data.get("interval"),
            "value": data.get("value", []),
        }

    def _list_activity_log(self, params: dict, credentials: dict) -> dict:
        subscription_id = params.get("subscription_id")
        if not subscription_id:
            raise ExecutionError(BAD_REQUEST, "subscription_id is required")
        api_version = API_VERSIONS["monitor_activity_log"]
        path = (
            f"/subscriptions/{subscription_id}"
            f"/providers/Microsoft.Insights/eventtypes/management/values"
        )
        query = {"api-version": api_version}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        data = self._do_request("GET", path, credentials, params=query)
        events = []
        for e in data.get("value", []):
            events.append(
                {
                    "event_timestamp": e.get("eventTimestamp"),
                    "operation_name": (e.get("operationName") or {}).get(
                        "localizedValue"
                    ),
                    "status": (e.get("status") or {}).get("localizedValue"),
                    "caller": e.get("caller"),
                    "resource_id": e.get("resourceId"),
                    "level": e.get("level"),
                }
            )
        return {"events": events}

    # --- RBAC ---

    def _list_role_assignments(self, params: dict, credentials: dict) -> dict:
        scope = params.get("scope")
        if not scope:
            raise ExecutionError(BAD_REQUEST, "scope is required")
        api_version = API_VERSIONS["rbac"]
        path = f"/{scope.lstrip('/')}/providers/Microsoft.Authorization/roleAssignments"
        query = {"api-version": api_version}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        data = self._do_request("GET", path, credentials, params=query)
        assignments = []
        for a in data.get("value", []):
            props = a.get("properties", {})
            assignments.append(
                {
                    "id": a.get("id"),
                    "name": a.get("name"),
                    "scope": props.get("scope"),
                    "role_definition_id": props.get("roleDefinitionId"),
                    "principal_id": props.get("principalId"),
                    "principal_type": props.get("principalType"),
                }
            )
        return {"role_assignments": assignments}

    def _create_role_assignment(self, params: dict, credentials: dict) -> dict:
        scope = params.get("scope")
        role_definition_id = params.get("role_definition_id")
        principal_id = params.get("principal_id")
        if not (scope and role_definition_id and principal_id):
            raise ExecutionError(
                BAD_REQUEST,
                "scope, role_definition_id, and principal_id are required",
            )
        api_version = API_VERSIONS["rbac"]
        import uuid

        assignment_name = str(uuid.uuid4())
        path = (
            f"/{scope.lstrip('/')}/providers/Microsoft.Authorization"
            f"/roleAssignments/{assignment_name}"
        )
        body = {
            "properties": {
                "roleDefinitionId": role_definition_id,
                "principalId": principal_id,
            }
        }
        data = self._do_request(
            "PUT",
            path,
            credentials,
            params={"api-version": api_version},
            json=body,
        )
        props = data.get("properties", {}) if data else {}
        return {
            "role_assignment": {
                "id": data.get("id") if data else None,
                "name": data.get("name") if data else assignment_name,
                "scope": props.get("scope"),
                "role_definition_id": props.get("roleDefinitionId"),
                "principal_id": props.get("principalId"),
            }
        }

    def _delete_role_assignment(self, params: dict, credentials: dict) -> dict:
        role_assignment_id = params.get("role_assignment_id")
        if not role_assignment_id:
            raise ExecutionError(BAD_REQUEST, "role_assignment_id is required")
        api_version = API_VERSIONS["rbac"]
        path = "/" + role_assignment_id.lstrip("/")
        self._do_request(
            "DELETE", path, credentials, params={"api-version": api_version}
        )
        return {"status": "deleted", "role_assignment_id": role_assignment_id}

    # --- Resource Manager core ---

    def _get_subscription(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        s = self._arm("GET", f"/subscriptions/{sub}", "subscriptions", credentials)
        policies = s.get("subscriptionPolicies") or {}
        return {
            "subscription": {
                "subscription_id": s.get("subscriptionId"),
                "display_name": s.get("displayName"),
                "state": s.get("state"),
                "tenant_id": s.get("tenantId"),
                "authorization_source": s.get("authorizationSource"),
                "spending_limit": policies.get("spendingLimit"),
                "quota_id": policies.get("quotaId"),
                "tags": s.get("tags") or {},
            }
        }

    def _list_locations(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        data = self._arm(
            "GET", f"/subscriptions/{sub}/locations", "subscriptions", credentials
        )
        locations = []
        for loc in data.get("value", []):
            meta = loc.get("metadata") or {}
            locations.append(
                {
                    "name": loc.get("name"),
                    "display_name": loc.get("displayName"),
                    "regional_display_name": loc.get("regionalDisplayName"),
                    "region_type": meta.get("regionType"),
                    "geography": meta.get("geography"),
                    "paired_regions": [
                        p.get("name") for p in meta.get("pairedRegion") or []
                    ],
                }
            )
        return {"locations": locations}

    def _resource_group_path(self, params: dict) -> str:
        sub = _seg(params, "subscription_id")
        name = _seg(params, "name")
        return f"/subscriptions/{sub}/resourcegroups/{name}"

    def _create_resource_group(self, params: dict, credentials: dict) -> dict:
        path = self._resource_group_path(params)
        location = params.get("location")
        if not location:
            raise ExecutionError(BAD_REQUEST, "location is required")
        body = {"location": location}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "resource_groups", credentials, body=body)
        return {"resource_group": _shape(data)}

    def _update_resource_group_tags(self, params: dict, credentials: dict) -> dict:
        path = self._resource_group_path(params)
        if not isinstance(params.get("tags"), dict):
            raise ExecutionError(BAD_REQUEST, "tags must be an object")
        data = self._arm(
            "PATCH", path, "resource_groups", credentials, body={"tags": params["tags"]}
        )
        return {"resource_group": _shape(data)}

    def _delete_resource_group(self, params: dict, credentials: dict) -> dict:
        path = self._resource_group_path(params)
        query = {}
        if params.get("force_deletion_types"):
            query["forceDeletionTypes"] = params["force_deletion_types"]
        self._arm("DELETE", path, "resource_groups", credentials, query)
        return {"status": "accepted", "message": f"Delete accepted for {path}"}

    def _get_resource(self, params: dict, credentials: dict) -> dict:
        path = _arm_id(params, "resource_id")
        data = self._do_request(
            "GET",
            path,
            credentials,
            params={"api-version": _api_version(params)},
        )
        resource = _shape(data, {"kind": "kind", "sku": "sku.name"})
        # Keys, shared keys, connection strings, tokens and passwords that some
        # resource types return on GET (CREDENTIAL_KEYS) are removed at any depth.
        resource["properties"] = _drop_credentials(data.get("properties") or {})
        return {"resource": resource}

    _RESOURCE_TYPE_RE = re.compile(r"^[A-Za-z0-9.]+(/[A-Za-z0-9.]+)+$")

    def _resource_graph_query(self, params: dict) -> str:
        clauses = ["Resources"]
        if params.get("resource_type"):
            if not self._RESOURCE_TYPE_RE.match(str(params["resource_type"])):
                raise ExecutionError(
                    BAD_REQUEST,
                    "resource_type must look like Microsoft.Compute/virtualMachines",
                )
            clauses.append(f"where type =~ {_kql_str(params, 'resource_type')}")
        for key, column in (
            ("resource_group", "resourceGroup"),
            ("location", "location"),
        ):
            if params.get(key):
                clauses.append(f"where {column} =~ {_kql_str(params, key)}")
        if params.get("name_contains"):
            clauses.append(f"where name contains {_kql_str(params, 'name_contains')}")
        if params.get("tag_name"):
            tag = f"tags[{_kql_str(params, 'tag_name')}]"
            if params.get("tag_value"):
                clauses.append(f"where {tag} =~ {_kql_str(params, 'tag_value')}")
            else:
                clauses.append(f"where isnotempty({tag})")
        elif params.get("tag_value"):
            raise ExecutionError(BAD_REQUEST, "tag_value needs tag_name")
        clauses.append(
            "project id, name, type, location, resourceGroup, subscriptionId,"
            " kind, sku, tags"
        )
        clauses.append("order by id asc")
        return " | ".join(clauses)

    def _search_resource_graph(self, params: dict, credentials: dict) -> dict:
        options = {"resultFormat": "objectArray"}
        if params.get("top"):
            options["$top"] = min(int(params["top"]), 1000)
        if params.get("skip_token"):
            options["$skipToken"] = str(params["skip_token"])
        body = {"query": self._resource_graph_query(params), "options": options}
        subscriptions = self._string_list(params, "subscription_ids")
        if subscriptions:
            body["subscriptions"] = [self._guid({"id": s}, "id") for s in subscriptions]
        data = self._arm(
            "POST",
            "/providers/Microsoft.ResourceGraph/resources",
            "resource_graph",
            credentials,
            body=body,
        )
        resources = [
            {
                "id": r.get("id"),
                "name": r.get("name"),
                "type": r.get("type"),
                "location": r.get("location"),
                "resource_group": r.get("resourceGroup"),
                "subscription_id": r.get("subscriptionId"),
                "kind": r.get("kind") or None,
                "sku": _pick(r, "sku.name"),
                "tags": r.get("tags") or {},
            }
            for r in data.get("data") or []
        ]
        return {
            "resources": resources,
            "total_records": data.get("totalRecords"),
            "skip_token": data.get("$skipToken"),
        }

    def _get_tags(self, params: dict, credentials: dict) -> dict:
        scope = _arm_id(params, "scope")
        data = self._arm(
            "GET",
            f"{scope}/providers/Microsoft.Resources/tags/default",
            "tags",
            credentials,
        )
        return {"tags": _pick(data, "properties.tags") or {}}

    def _update_tags(self, params: dict, credentials: dict) -> dict:
        scope = _arm_id(params, "scope")
        operation = params.get("operation", "Merge")
        if operation not in ("Merge", "Replace", "Delete"):
            raise ExecutionError(
                BAD_REQUEST, "operation must be Merge, Replace or Delete"
            )
        if not isinstance(params.get("tags"), dict):
            raise ExecutionError(BAD_REQUEST, "tags must be an object")
        data = self._arm(
            "PATCH",
            f"{scope}/providers/Microsoft.Resources/tags/default",
            "tags",
            credentials,
            body={"operation": operation, "properties": {"tags": params["tags"]}},
        )
        return {"tags": _pick(data, "properties.tags") or {}}

    @staticmethod
    def _shape_provider(p: dict) -> dict:
        return {
            "namespace": p.get("namespace"),
            "registration_state": p.get("registrationState"),
            "registration_policy": p.get("registrationPolicy"),
        }

    def _list_providers(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        data = self._arm(
            "GET", f"/subscriptions/{sub}/providers", "providers", credentials
        )
        return {"providers": [self._shape_provider(p) for p in data.get("value", [])]}

    def _get_provider(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        ns = _seg(params, "namespace")
        data = self._arm(
            "GET", f"/subscriptions/{sub}/providers/{ns}", "providers", credentials
        )
        provider = self._shape_provider(data)
        provider["resource_types"] = [
            {
                "resource_type": rt.get("resourceType"),
                "locations": rt.get("locations") or [],
                "api_versions": rt.get("apiVersions") or [],
            }
            for rt in data.get("resourceTypes") or []
        ]
        return {"provider": provider}

    def _provider_registration(
        self, params: dict, credentials: dict, action: str
    ) -> dict:
        sub = _seg(params, "subscription_id")
        ns = _seg(params, "namespace")
        data = self._arm(
            "POST",
            f"/subscriptions/{sub}/providers/{ns}/{action}",
            "providers",
            credentials,
        )
        return {"provider": self._shape_provider(data)}

    def _register_provider(self, params: dict, credentials: dict) -> dict:
        return self._provider_registration(params, credentials, "register")

    def _unregister_provider(self, params: dict, credentials: dict) -> dict:
        return self._provider_registration(params, credentials, "unregister")

    def _deployment_path(self, params: dict, with_name: bool = True) -> str:
        sub = _seg(params, "subscription_id")
        rg = _seg(params, "resource_group")
        path = _scoped(sub, rg, "Microsoft.Resources/deployments")
        if with_name:
            path += f"/{_seg(params, 'deployment_name')}"
        return path

    @staticmethod
    def _shape_deployment(d: dict, detail: bool = False) -> dict:
        props = d.get("properties") or {}
        out = {
            "id": d.get("id"),
            "name": d.get("name"),
            "provisioning_state": props.get("provisioningState"),
            "timestamp": props.get("timestamp"),
            "duration": props.get("duration"),
            "mode": props.get("mode"),
            "correlation_id": props.get("correlationId"),
            "error": _pick(props, "error.message"),
        }
        if detail:
            out["outputs"] = props.get("outputs") or {}
            out["output_resources"] = [
                r.get("id") for r in props.get("outputResources") or []
            ]
        return out

    def _list_deployments(self, params: dict, credentials: dict) -> dict:
        path = self._deployment_path(params, with_name=False)
        query = {}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 1000)
        data = self._arm("GET", path, "deployments", credentials, query)
        return {
            "deployments": [self._shape_deployment(d) for d in data.get("value", [])]
        }

    def _get_deployment(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._deployment_path(params), "deployments", credentials
        )
        return {"deployment": self._shape_deployment(data, detail=True)}

    @staticmethod
    def _deployment_body(params: dict) -> dict:
        template = params.get("template")
        template_uri = params.get("template_uri")
        if bool(template) == bool(template_uri):
            raise ExecutionError(
                BAD_REQUEST, "provide exactly one of template or template_uri"
            )
        mode = params.get("mode", "Incremental")
        if mode not in ("Incremental", "Complete"):
            raise ExecutionError(BAD_REQUEST, "mode must be Incremental or Complete")
        props = {"mode": mode}
        if template:
            props["template"] = template
        else:
            if not str(template_uri).startswith("https://"):
                raise ExecutionError(BAD_REQUEST, "template_uri must use https")
            props["templateLink"] = {"uri": template_uri}
        if params.get("parameters"):
            props["parameters"] = params["parameters"]
        return {"properties": props}

    def _create_deployment(self, params: dict, credentials: dict) -> dict:
        body = self._deployment_body(params)
        data = self._arm(
            "PUT", self._deployment_path(params), "deployments", credentials, body=body
        )
        return {"deployment": self._shape_deployment(data)}

    def _validate_deployment(self, params: dict, credentials: dict) -> dict:
        body = self._deployment_body(params)
        data = self._arm(
            "POST",
            self._deployment_path(params) + "/validate",
            "deployments",
            credentials,
            body=body,
        )
        if not data:
            return {"status": "accepted", "error": None}
        props = data.get("properties") or {}
        return {
            "status": props.get("provisioningState") or "Succeeded",
            "error": _pick(data, "error.message"),
            "validated_resources": [
                r.get("id") for r in props.get("validatedResources") or []
            ],
        }

    def _cancel_deployment(self, params: dict, credentials: dict) -> dict:
        path = self._deployment_path(params)
        self._arm("POST", path + "/cancel", "deployments", credentials)
        return {"status": "cancelled", "deployment_name": params["deployment_name"]}

    def _delete_deployment(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._deployment_path(params), "deployments", credentials)
        return {"status": "accepted", "deployment_name": params["deployment_name"]}

    def _list_deployment_operations(self, params: dict, credentials: dict) -> dict:
        path = self._deployment_path(params) + "/operations"
        data = self._arm("GET", path, "deployments", credentials)
        operations = []
        for op in data.get("value", []):
            props = op.get("properties") or {}
            operations.append(
                {
                    "operation_id": op.get("operationId"),
                    "provisioning_state": props.get("provisioningState"),
                    "provisioning_operation": props.get("provisioningOperation"),
                    "timestamp": props.get("timestamp"),
                    "status_code": props.get("statusCode"),
                    "status_message": _pick(props, "statusMessage.error.message"),
                    "target_resource_id": _pick(props, "targetResource.id"),
                    "target_resource_type": _pick(props, "targetResource.resourceType"),
                }
            )
        return {"operations": operations}

    _LOCK_FIELDS = {"level": "properties.level", "notes": "properties.notes"}

    def _locks_path(self, params: dict) -> str:
        sub = _seg(params, "subscription_id")
        rg = _seg(params, "resource_group", required=False)
        return _scoped(sub, rg, "Microsoft.Authorization/locks")

    def _list_locks(self, params: dict, credentials: dict) -> dict:
        locks = self._arm_list(
            self._locks_path(params), "locks", credentials, self._LOCK_FIELDS
        )
        return {"locks": locks}

    def _create_lock(self, params: dict, credentials: dict) -> dict:
        path = f"{self._locks_path(params)}/{_seg(params, 'lock_name')}"
        level = params.get("level")
        if level not in ("CanNotDelete", "ReadOnly"):
            raise ExecutionError(BAD_REQUEST, "level must be CanNotDelete or ReadOnly")
        props = {"level": level}
        if params.get("notes"):
            props["notes"] = params["notes"]
        data = self._arm("PUT", path, "locks", credentials, body={"properties": props})
        return {"lock": _shape(data, self._LOCK_FIELDS)}

    def _delete_lock(self, params: dict, credentials: dict) -> dict:
        path = f"{self._locks_path(params)}/{_seg(params, 'lock_name')}"
        self._arm("DELETE", path, "locks", credentials)
        return {"status": "deleted", "lock_name": params["lock_name"]}

    def _list_policy_assignments(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        rg = _seg(params, "resource_group", required=False)
        query = {"$filter": params["filter"]} if params.get("filter") else None
        assignments = self._arm_list(
            _scoped(sub, rg, "Microsoft.Authorization/policyAssignments"),
            "policy",
            credentials,
            {
                "display_name": "properties.displayName",
                "policy_definition_id": "properties.policyDefinitionId",
                "scope": "properties.scope",
                "enforcement_mode": "properties.enforcementMode",
                "not_scopes": "properties.notScopes",
            },
            query,
        )
        return {"policy_assignments": assignments}

    def _list_policy_definitions(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        query = {}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 1000)
        definitions = self._arm_list(
            f"/subscriptions/{sub}/providers/Microsoft.Authorization/policyDefinitions",
            "policy",
            credentials,
            {
                "display_name": "properties.displayName",
                "policy_type": "properties.policyType",
                "mode": "properties.mode",
                "description": "properties.description",
                "category": "properties.metadata.category",
            },
            query,
        )
        return {"policy_definitions": definitions}

    def _list_policy_states(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        rg = _seg(params, "resource_group", required=False)
        path = _scoped(sub, rg, "Microsoft.PolicyInsights/policyStates/latest")
        query = {}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 1000)
        data = self._arm(
            "POST", path + "/queryResults", "policy_insights", credentials, query
        )
        states = []
        for st in data.get("value", []):
            states.append(
                {
                    "resource_id": st.get("resourceId"),
                    "resource_type": st.get("resourceType"),
                    "compliance_state": st.get("complianceState"),
                    "is_compliant": st.get("isCompliant"),
                    "policy_assignment_id": st.get("policyAssignmentId"),
                    "policy_definition_id": st.get("policyDefinitionId"),
                    "timestamp": st.get("timestamp"),
                }
            )
        return {"policy_states": states}

    @staticmethod
    def _shape_management_group(g: dict) -> dict:
        props = g.get("properties") or {}
        return {
            "id": g.get("id"),
            "name": g.get("name"),
            "display_name": props.get("displayName"),
            "tenant_id": props.get("tenantId"),
            "parent_id": _pick(props, "details.parent.id"),
            "children": [
                {"id": c.get("id"), "name": c.get("name"), "type": c.get("type")}
                for c in props.get("children") or []
            ],
        }

    def _list_management_groups(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            "/providers/Microsoft.Management/managementGroups",
            "management_groups",
            credentials,
        )
        return {
            "management_groups": [
                self._shape_management_group(g) for g in data.get("value", [])
            ]
        }

    def _get_management_group(self, params: dict, credentials: dict) -> dict:
        group = _seg(params, "group_id")
        query = {"$expand": "children"} if params.get("expand_children") else None
        data = self._arm(
            "GET",
            f"/providers/Microsoft.Management/managementGroups/{group}",
            "management_groups",
            credentials,
            query,
        )
        return {"management_group": self._shape_management_group(data)}

    @staticmethod
    def _shape_role_definition(r: dict) -> dict:
        props = r.get("properties") or {}
        permissions = []
        for p in props.get("permissions") or []:
            permissions.append(
                {
                    "actions": p.get("actions") or [],
                    "not_actions": p.get("notActions") or [],
                    "data_actions": p.get("dataActions") or [],
                    "not_data_actions": p.get("notDataActions") or [],
                }
            )
        return {
            "id": r.get("id"),
            "name": r.get("name"),
            "role_name": props.get("roleName"),
            "role_type": props.get("type"),
            "description": props.get("description"),
            "assignable_scopes": props.get("assignableScopes") or [],
            "permissions": permissions,
        }

    def _list_role_definitions(self, params: dict, credentials: dict) -> dict:
        scope = _arm_id(params, "scope")
        query = {"$filter": params["filter"]} if params.get("filter") else None
        data = self._arm(
            "GET",
            f"{scope}/providers/Microsoft.Authorization/roleDefinitions",
            "rbac",
            credentials,
            query,
        )
        return {
            "role_definitions": [
                self._shape_role_definition(r) for r in data.get("value", [])
            ]
        }

    def _get_role_definition(self, params: dict, credentials: dict) -> dict:
        path = _arm_id(params, "role_definition_id")
        if "/providers/microsoft.authorization/roledefinitions/" not in path.lower():
            raise ExecutionError(BAD_REQUEST, "role_definition_id must be a role ID")
        data = self._arm("GET", path, "rbac", credentials)
        return {"role_definition": self._shape_role_definition(data)}

    # --- Shared ARM path builders ---

    def _collection(
        self, params: dict, provider_path: str, require_rg: bool = False
    ) -> str:
        sub = _seg(params, "subscription_id")
        rg = _seg(params, "resource_group", required=require_rg)
        return _scoped(sub, rg, provider_path)

    def _named(self, params: dict, provider_path: str, name_key: str) -> str:
        path = self._collection(params, provider_path, require_rg=True)
        return f"{path}/{_seg(params, name_key)}"

    # --- Compute ---

    _VM_PATH = "Microsoft.Compute/virtualMachines"
    _VMSS_PATH = "Microsoft.Compute/virtualMachineScaleSets"
    _VM_FIELDS = {
        "vm_size": "properties.hardwareProfile.vmSize",
        "vm_id": "properties.vmId",
    }
    _VMSS_FIELDS = {
        "sku": "sku.name",
        "capacity": "sku.capacity",
        "upgrade_mode": "properties.upgradePolicy.mode",
        "orchestration_mode": "properties.orchestrationMode",
        "unique_id": "properties.uniqueId",
        "zones": "zones",
    }
    _DISK_FIELDS = {
        "sku": "sku.name",
        "disk_size_gb": "properties.diskSizeGB",
        "disk_state": "properties.diskState",
        "os_type": "properties.osType",
        "managed_by": "managedBy",
        "time_created": "properties.timeCreated",
        "zones": "zones",
    }
    _SNAPSHOT_FIELDS = {
        "sku": "sku.name",
        "disk_size_gb": "properties.diskSizeGB",
        "incremental": "properties.incremental",
        "source_resource_id": "properties.creationData.sourceResourceId",
        "time_created": "properties.timeCreated",
    }

    def _delete_virtual_machine(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VM_PATH, "vm_name")
        query = {"forceDeletion": "true"} if params.get("force_deletion") else None
        self._arm("DELETE", path, "virtual_machines", credentials, query)
        return {
            "status": "accepted",
            "message": f"Delete accepted for VM {params['vm_name']}",
        }

    def _update_virtual_machine_tags(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VM_PATH, "vm_name")
        if not isinstance(params.get("tags"), dict):
            raise ExecutionError(BAD_REQUEST, "tags must be an object")
        data = self._arm(
            "PATCH",
            path,
            "virtual_machines",
            credentials,
            body={"tags": params["tags"]},
        )
        return {"virtual_machine": _shape(data, self._VM_FIELDS)}

    def _resize_virtual_machine(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VM_PATH, "vm_name")
        vm_size = params.get("vm_size")
        if not vm_size:
            raise ExecutionError(BAD_REQUEST, "vm_size is required")
        body = {"properties": {"hardwareProfile": {"vmSize": vm_size}}}
        data = self._arm("PATCH", path, "virtual_machines", credentials, body=body)
        return {"virtual_machine": _shape(data, self._VM_FIELDS)}

    def _redeploy_virtual_machine(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VM_PATH, "vm_name") + "/redeploy"
        self._arm("POST", path, "virtual_machines", credentials)
        return {
            "status": "accepted",
            "message": f"Redeploy accepted for VM {params['vm_name']}",
        }

    def _get_vm_instance_view(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VM_PATH, "vm_name") + "/instanceView"
        data = self._arm("GET", path, "virtual_machines", credentials)
        statuses = [
            {
                "code": s.get("code"),
                "display_status": s.get("displayStatus"),
                "level": s.get("level"),
                "time": s.get("time"),
            }
            for s in data.get("statuses") or []
        ]
        power_state = next(
            (
                s["code"].split("/", 1)[1]
                for s in statuses
                if (s["code"] or "").startswith("PowerState/")
            ),
            None,
        )
        return {
            "instance_view": {
                "computer_name": data.get("computerName"),
                "os_name": data.get("osName"),
                "os_version": data.get("osVersion"),
                "power_state": power_state,
                "statuses": statuses,
                "vm_agent_status": [
                    s.get("displayStatus")
                    for s in _pick(data, "vmAgent.statuses") or []
                ],
                "disks": [d.get("name") for d in data.get("disks") or []],
            }
        }

    @staticmethod
    def _shape_vm_size(s: dict) -> dict:
        return {
            "name": s.get("name"),
            "number_of_cores": s.get("numberOfCores"),
            "memory_in_mb": s.get("memoryInMB"),
            "max_data_disk_count": s.get("maxDataDiskCount"),
            "os_disk_size_in_mb": s.get("osDiskSizeInMB"),
            "resource_disk_size_in_mb": s.get("resourceDiskSizeInMB"),
        }

    def _list_vm_available_sizes(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VM_PATH, "vm_name") + "/vmSizes"
        data = self._arm("GET", path, "virtual_machines", credentials)
        return {"sizes": [self._shape_vm_size(s) for s in data.get("value", [])]}

    def _location_path(self, params: dict, suffix: str) -> str:
        sub = _seg(params, "subscription_id")
        location = _seg(params, "location")
        return (
            f"/subscriptions/{sub}/providers/Microsoft.Compute/locations/{location}"
            f"/{suffix}"
        )

    def _list_location_vm_sizes(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._location_path(params, "vmSizes"),
            "virtual_machines",
            credentials,
        )
        return {"sizes": [self._shape_vm_size(s) for s in data.get("value", [])]}

    def _list_compute_usage(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._location_path(params, "usages"),
            "virtual_machines",
            credentials,
        )
        usage = [
            {
                "name": _pick(u, "name.value"),
                "display_name": _pick(u, "name.localizedValue"),
                "current_value": u.get("currentValue"),
                "limit": u.get("limit"),
                "unit": u.get("unit"),
            }
            for u in data.get("value", [])
        ]
        return {"usage": usage}

    def _list_compute_skus(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        query = {}
        location = params.get("location")
        if location:
            if not re.fullmatch(r"[A-Za-z0-9]+", str(location)):
                raise ExecutionError(BAD_REQUEST, "location must be a region name")
            query["$filter"] = f"location eq '{location}'"
        data = self._arm(
            "GET",
            f"/subscriptions/{sub}/providers/Microsoft.Compute/skus",
            "compute_skus",
            credentials,
            query,
        )
        resource_type = params.get("resource_type")
        skus = []
        for sku in data.get("value", []):
            if resource_type and sku.get("resourceType") != resource_type:
                continue
            skus.append(
                {
                    "resource_type": sku.get("resourceType"),
                    "name": sku.get("name"),
                    "tier": sku.get("tier"),
                    "size": sku.get("size"),
                    "family": sku.get("family"),
                    "locations": sku.get("locations") or [],
                    "restrictions": [
                        r.get("reasonCode") for r in sku.get("restrictions") or []
                    ],
                }
            )
        return {"skus": skus}

    def _list_vm_scale_sets(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._VMSS_PATH)
        items = self._arm_list(path, "virtual_machines", credentials, self._VMSS_FIELDS)
        return {"vm_scale_sets": items}

    def _get_vm_scale_set(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VMSS_PATH, "scale_set_name")
        data = self._arm("GET", path, "virtual_machines", credentials)
        return {"vm_scale_set": _shape(data, self._VMSS_FIELDS)}

    def _list_vm_scale_set_instances(self, params: dict, credentials: dict) -> dict:
        path = (
            self._named(params, self._VMSS_PATH, "scale_set_name") + "/virtualMachines"
        )
        instances = self._arm_list(
            path,
            "virtual_machines",
            credentials,
            {
                "instance_id": "instanceId",
                "sku": "sku.name",
                "computer_name": "properties.osProfile.computerName",
                "latest_model_applied": "properties.latestModelApplied",
                "zones": "zones",
            },
        )
        return {"instances": instances}

    def _vmss_action(self, params: dict, credentials: dict, action: str) -> dict:
        path = self._named(params, self._VMSS_PATH, "scale_set_name") + f"/{action}"
        ids = params.get("instance_ids")
        body = {"instanceIds": [str(i) for i in ids]} if ids else None
        self._arm("POST", path, "virtual_machines", credentials, body=body)
        return {
            "status": "accepted",
            "message": f"{action} accepted for scale set {params['scale_set_name']}",
        }

    def _start_vm_scale_set(self, params: dict, credentials: dict) -> dict:
        return self._vmss_action(params, credentials, "start")

    def _power_off_vm_scale_set(self, params: dict, credentials: dict) -> dict:
        return self._vmss_action(params, credentials, "powerOff")

    def _restart_vm_scale_set(self, params: dict, credentials: dict) -> dict:
        return self._vmss_action(params, credentials, "restart")

    def _deallocate_vm_scale_set(self, params: dict, credentials: dict) -> dict:
        return self._vmss_action(params, credentials, "deallocate")

    def _scale_vm_scale_set(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VMSS_PATH, "scale_set_name")
        capacity = params.get("capacity")
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
            raise ExecutionError(BAD_REQUEST, "capacity must be a non-negative integer")
        data = self._arm(
            "PATCH",
            path,
            "virtual_machines",
            credentials,
            body={"sku": {"capacity": capacity}},
        )
        return {"vm_scale_set": _shape(data, self._VMSS_FIELDS)}

    def _delete_vm_scale_set(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VMSS_PATH, "scale_set_name")
        query = {"forceDeletion": "true"} if params.get("force_deletion") else None
        self._arm("DELETE", path, "virtual_machines", credentials, query)
        return {"status": "accepted", "scale_set_name": params["scale_set_name"]}

    def _list_disks(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Compute/disks")
        return {
            "disks": self._arm_list(
                path, "compute_disks", credentials, self._DISK_FIELDS
            )
        }

    def _get_disk(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Compute/disks", "disk_name")
        data = self._arm("GET", path, "compute_disks", credentials)
        return {"disk": _shape(data, self._DISK_FIELDS)}

    def _update_disk(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Compute/disks", "disk_name")
        body = {}
        if params.get("disk_size_gb") is not None:
            body.setdefault("properties", {})["diskSizeGB"] = int(
                params["disk_size_gb"]
            )
        if params.get("sku"):
            body["sku"] = {"name": params["sku"]}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide disk_size_gb, sku or tags")
        data = self._arm("PATCH", path, "compute_disks", credentials, body=body)
        return {"disk": _shape(data, self._DISK_FIELDS)}

    def _delete_disk(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Compute/disks", "disk_name")
        self._arm("DELETE", path, "compute_disks", credentials)
        return {"status": "accepted", "disk_name": params["disk_name"]}

    def _list_snapshots(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Compute/snapshots")
        snapshots = self._arm_list(
            path, "compute_disks", credentials, self._SNAPSHOT_FIELDS
        )
        return {"snapshots": snapshots}

    def _create_snapshot(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Compute/snapshots", "snapshot_name")
        source = _arm_id(params, "source_disk_id")
        location = params.get("location")
        if not location:
            raise ExecutionError(BAD_REQUEST, "location is required")
        body = {
            "location": location,
            "properties": {
                "creationData": {"createOption": "Copy", "sourceResourceId": source},
                "incremental": bool(params.get("incremental", True)),
            },
        }
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "compute_disks", credentials, body=body)
        return {"snapshot": _shape(data, self._SNAPSHOT_FIELDS)}

    def _delete_snapshot(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Compute/snapshots", "snapshot_name")
        self._arm("DELETE", path, "compute_disks", credentials)
        return {"status": "accepted", "snapshot_name": params["snapshot_name"]}

    def _list_images(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Compute/images")
        images = self._arm_list(
            path,
            "virtual_machines",
            credentials,
            {
                "os_type": "properties.storageProfile.osDisk.osType",
                "hyper_v_generation": "properties.hyperVGeneration",
                "source_vm_id": "properties.sourceVirtualMachine.id",
            },
        )
        return {"images": images}

    def _list_availability_sets(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Compute/availabilitySets")
        data = self._arm("GET", path, "virtual_machines", credentials)
        sets = []
        for a in data.get("value", []):
            item = _shape(
                a,
                {
                    "sku": "sku.name",
                    "fault_domain_count": "properties.platformFaultDomainCount",
                    "update_domain_count": "properties.platformUpdateDomainCount",
                },
            )
            item["virtual_machine_ids"] = [
                v.get("id") for v in _pick(a, "properties.virtualMachines") or []
            ]
            sets.append(item)
        return {"availability_sets": sets}

    # --- Network ---

    _VNET_PATH = "Microsoft.Network/virtualNetworks"
    _NSG_PATH = "Microsoft.Network/networkSecurityGroups"
    _DNS_PATH = "Microsoft.Network/dnsZones"
    _DNS_RECORD_TYPES = ("A", "AAAA", "CNAME", "MX", "TXT", "PTR", "SRV", "CAA", "NS")
    _DNS_WRITABLE_TYPES = ("A", "AAAA", "CNAME", "MX", "TXT", "PTR", "SRV")

    @staticmethod
    def _shape_subnet(s: dict) -> dict:
        props = s.get("properties") or {}
        return {
            "id": s.get("id"),
            "name": s.get("name"),
            "address_prefix": props.get("addressPrefix")
            or (props.get("addressPrefixes") or [None])[0],
            "network_security_group_id": _pick(props, "networkSecurityGroup.id"),
            "route_table_id": _pick(props, "routeTable.id"),
            "provisioning_state": props.get("provisioningState"),
        }

    def _shape_vnet(self, v: dict, detail: bool = False) -> dict:
        out = _shape(
            v,
            {
                "address_prefixes": "properties.addressSpace.addressPrefixes",
                "dns_servers": "properties.dhcpOptions.dnsServers",
            },
        )
        subnets = _pick(v, "properties.subnets") or []
        if detail:
            out["subnets"] = [self._shape_subnet(s) for s in subnets]
        else:
            out["subnet_names"] = [s.get("name") for s in subnets]
        return out

    def _list_virtual_networks(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._VNET_PATH)
        data = self._arm("GET", path, "network", credentials)
        return {
            "virtual_networks": [self._shape_vnet(v) for v in data.get("value", [])]
        }

    def _get_virtual_network(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VNET_PATH, "vnet_name")
        data = self._arm("GET", path, "network", credentials)
        return {"virtual_network": self._shape_vnet(data, detail=True)}

    def _list_subnets(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VNET_PATH, "vnet_name") + "/subnets"
        data = self._arm("GET", path, "network", credentials)
        return {"subnets": [self._shape_subnet(s) for s in data.get("value", [])]}

    @staticmethod
    def _shape_nsg_rule(r: dict) -> dict:
        props = r.get("properties") or {}

        def both(single: str, plural: str) -> list:
            values = list(props.get(plural) or [])
            if props.get(single):
                values.insert(0, props[single])
            return values

        return {
            "id": r.get("id"),
            "name": r.get("name"),
            "priority": props.get("priority"),
            "direction": props.get("direction"),
            "access": props.get("access"),
            "protocol": props.get("protocol"),
            "source_address_prefixes": both(
                "sourceAddressPrefix", "sourceAddressPrefixes"
            ),
            "source_port_ranges": both("sourcePortRange", "sourcePortRanges"),
            "destination_address_prefixes": both(
                "destinationAddressPrefix", "destinationAddressPrefixes"
            ),
            "destination_port_ranges": both(
                "destinationPortRange", "destinationPortRanges"
            ),
            "description": props.get("description"),
            "provisioning_state": props.get("provisioningState"),
        }

    def _list_nsgs(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._NSG_PATH)
        data = self._arm("GET", path, "network", credentials)
        groups = []
        for g in data.get("value", []):
            item = _shape(g)
            item["rule_count"] = len(_pick(g, "properties.securityRules") or [])
            item["subnet_ids"] = [
                s.get("id") for s in _pick(g, "properties.subnets") or []
            ]
            groups.append(item)
        return {"network_security_groups": groups}

    def _get_nsg(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._NSG_PATH, "nsg_name")
        data = self._arm("GET", path, "network", credentials)
        group = _shape(data)
        group["security_rules"] = [
            self._shape_nsg_rule(r)
            for r in _pick(data, "properties.securityRules") or []
        ]
        group["default_security_rules"] = [
            self._shape_nsg_rule(r)
            for r in _pick(data, "properties.defaultSecurityRules") or []
        ]
        group["subnet_ids"] = [
            s.get("id") for s in _pick(data, "properties.subnets") or []
        ]
        return {"network_security_group": group}

    def _create_nsg_rule(self, params: dict, credentials: dict) -> dict:
        path = (
            self._named(params, self._NSG_PATH, "nsg_name")
            + f"/securityRules/{_seg(params, 'rule_name')}"
        )
        priority = params.get("priority")
        if not isinstance(priority, int) or not 100 <= priority <= 4096:
            raise ExecutionError(BAD_REQUEST, "priority must be between 100 and 4096")
        choices = {
            "direction": ("Inbound", "Outbound"),
            "access": ("Allow", "Deny"),
            "protocol": ("Tcp", "Udp", "Icmp", "Esp", "Ah", "*"),
        }
        for key, allowed in choices.items():
            if params.get(key) not in allowed:
                raise ExecutionError(
                    BAD_REQUEST, f"{key} must be one of {', '.join(allowed)}"
                )
        props = {
            "priority": priority,
            "direction": params["direction"],
            "access": params["access"],
            "protocol": params["protocol"],
        }
        for key, single, plural in (
            ("source_address_prefixes", "sourceAddressPrefix", "sourceAddressPrefixes"),
            ("source_port_ranges", "sourcePortRange", "sourcePortRanges"),
            (
                "destination_address_prefixes",
                "destinationAddressPrefix",
                "destinationAddressPrefixes",
            ),
            (
                "destination_port_ranges",
                "destinationPortRange",
                "destinationPortRanges",
            ),
        ):
            values = [str(v) for v in params.get(key) or ["*"]]
            if len(values) == 1:
                props[single] = values[0]
            else:
                props[plural] = values
        if params.get("description"):
            props["description"] = params["description"]
        data = self._arm(
            "PUT", path, "network", credentials, body={"properties": props}
        )
        return {"security_rule": self._shape_nsg_rule(data)}

    def _delete_nsg_rule(self, params: dict, credentials: dict) -> dict:
        path = (
            self._named(params, self._NSG_PATH, "nsg_name")
            + f"/securityRules/{_seg(params, 'rule_name')}"
        )
        self._arm("DELETE", path, "network", credentials)
        return {"status": "accepted", "rule_name": params["rule_name"]}

    def _list_public_ips(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/publicIPAddresses")
        ips = self._arm_list(
            path,
            "network",
            credentials,
            {
                "ip_address": "properties.ipAddress",
                "allocation_method": "properties.publicIPAllocationMethod",
                "ip_version": "properties.publicIPAddressVersion",
                "sku": "sku.name",
                "fqdn": "properties.dnsSettings.fqdn",
                "ip_configuration_id": "properties.ipConfiguration.id",
            },
        )
        return {"public_ips": ips}

    def _list_network_interfaces(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/networkInterfaces")
        data = self._arm("GET", path, "network", credentials)
        return {
            "network_interfaces": [self._shape_nic(n) for n in data.get("value", [])]
        }

    def _list_load_balancers(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/loadBalancers")
        data = self._arm("GET", path, "network", credentials)
        lbs = []
        for lb in data.get("value", []):
            item = _shape(lb, {"sku": "sku.name"})
            for key, prop in (
                ("frontend_ip_configurations", "frontendIPConfigurations"),
                ("backend_pools", "backendAddressPools"),
                ("rules", "loadBalancingRules"),
                ("probes", "probes"),
            ):
                item[key] = [
                    x.get("name") for x in _pick(lb, f"properties.{prop}") or []
                ]
            lbs.append(item)
        return {"load_balancers": lbs}

    def _list_route_tables(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/routeTables")
        data = self._arm("GET", path, "network", credentials)
        tables = []
        for t in data.get("value", []):
            item = _shape(
                t,
                {
                    "disable_bgp_route_propagation": "properties.disableBgpRoutePropagation"
                },
            )
            item["routes"] = [
                {
                    "name": r.get("name"),
                    "address_prefix": _pick(r, "properties.addressPrefix"),
                    "next_hop_type": _pick(r, "properties.nextHopType"),
                    "next_hop_ip_address": _pick(r, "properties.nextHopIpAddress"),
                }
                for r in _pick(t, "properties.routes") or []
            ]
            tables.append(item)
        return {"route_tables": tables}

    def _list_dns_zones(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._DNS_PATH)
        query = {"$top": min(int(params["top"]), 1000)} if params.get("top") else None
        zones = self._arm_list(
            path,
            "dns",
            credentials,
            {
                "zone_type": "properties.zoneType",
                "number_of_record_sets": "properties.numberOfRecordSets",
                "name_servers": "properties.nameServers",
            },
            query,
        )
        return {"dns_zones": zones}

    @staticmethod
    def _dns_record_values(props: dict) -> list:
        values = [r.get("ipv4Address") for r in props.get("ARecords") or []]
        values += [r.get("ipv6Address") for r in props.get("AAAARecords") or []]
        if props.get("CNAMERecord"):
            values.append(props["CNAMERecord"].get("cname"))
        values += [
            f"{r.get('preference')} {r.get('exchange')}"
            for r in props.get("MXRecords") or []
        ]
        values += ["".join(r.get("value") or []) for r in props.get("TXTRecords") or []]
        values += [r.get("ptrdname") for r in props.get("PTRRecords") or []]
        values += [
            f"{r.get('priority')} {r.get('weight')} {r.get('port')} {r.get('target')}"
            for r in props.get("SRVRecords") or []
        ]
        values += [
            f"{r.get('flags')} {r.get('tag')} {r.get('value')}"
            for r in props.get("caaRecords") or []
        ]
        values += [r.get("nsdname") for r in props.get("NSRecords") or []]
        return values

    def _shape_record_set(self, r: dict) -> dict:
        props = r.get("properties") or {}
        return {
            "id": r.get("id"),
            "name": r.get("name"),
            "type": (r.get("type") or "").rsplit("/", 1)[-1],
            "fqdn": props.get("fqdn"),
            "ttl": props.get("TTL"),
            "values": self._dns_record_values(props),
        }

    def _dns_zone_path(self, params: dict) -> str:
        return self._named(params, self._DNS_PATH, "zone_name")

    def _list_dns_record_sets(self, params: dict, credentials: dict) -> dict:
        path = self._dns_zone_path(params)
        record_type = params.get("record_type")
        if record_type:
            if record_type not in self._DNS_RECORD_TYPES:
                raise ExecutionError(BAD_REQUEST, "unsupported record_type")
            path += f"/{record_type}"
        else:
            path += "/recordsets"
        query = {"$top": min(int(params["top"]), 1000)} if params.get("top") else None
        data = self._arm("GET", path, "dns", credentials, query)
        return {
            "record_sets": [self._shape_record_set(r) for r in data.get("value", [])]
        }

    @staticmethod
    def _dns_record_body(record_type: str, values: list) -> dict:
        try:
            if record_type == "A":
                return {"ARecords": [{"ipv4Address": v} for v in values]}
            if record_type == "AAAA":
                return {"AAAARecords": [{"ipv6Address": v} for v in values]}
            if record_type == "CNAME":
                if len(values) != 1:
                    raise ValueError("CNAME takes exactly one value")
                return {"CNAMERecord": {"cname": values[0]}}
            if record_type == "TXT":
                return {
                    "TXTRecords": [
                        {"value": [v[i : i + 255] for i in range(0, len(v), 255)]}
                        for v in values
                    ]
                }
            if record_type == "PTR":
                return {"PTRRecords": [{"ptrdname": v} for v in values]}
            if record_type == "MX":
                records = []
                for v in values:
                    pref, exchange = v.split()
                    records.append({"preference": int(pref), "exchange": exchange})
                return {"MXRecords": records}
            records = []
            for v in values:
                priority, weight, port, target = v.split()
                records.append(
                    {
                        "priority": int(priority),
                        "weight": int(weight),
                        "port": int(port),
                        "target": target,
                    }
                )
            return {"SRVRecords": records}
        except ValueError as e:
            raise ExecutionError(
                BAD_REQUEST, f"invalid {record_type} record value: {e}"
            ) from e

    def _upsert_dns_record_set(self, params: dict, credentials: dict) -> dict:
        record_type = params.get("record_type")
        if record_type not in self._DNS_WRITABLE_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"record_type must be one of {', '.join(self._DNS_WRITABLE_TYPES)}",
            )
        values = params.get("values")
        if not isinstance(values, list) or not values:
            raise ExecutionError(BAD_REQUEST, "values must be a non-empty list")
        path = (
            f"{self._dns_zone_path(params)}/{record_type}/{_seg(params, 'record_name')}"
        )
        props = {"TTL": int(params.get("ttl", 3600))}
        props.update(self._dns_record_body(record_type, [str(v) for v in values]))
        data = self._arm("PUT", path, "dns", credentials, body={"properties": props})
        return {"record_set": self._shape_record_set(data)}

    def _delete_dns_record_set(self, params: dict, credentials: dict) -> dict:
        record_type = params.get("record_type")
        if record_type not in self._DNS_WRITABLE_TYPES:
            raise ExecutionError(BAD_REQUEST, "unsupported record_type")
        path = (
            f"{self._dns_zone_path(params)}/{record_type}/{_seg(params, 'record_name')}"
        )
        self._arm("DELETE", path, "dns", credentials)
        return {"status": "deleted", "record_name": params["record_name"]}

    def _list_private_dns_zones(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/privateDnsZones")
        zones = self._arm_list(
            path,
            "private_dns",
            credentials,
            {
                "number_of_record_sets": "properties.numberOfRecordSets",
                "virtual_network_links": "properties.numberOfVirtualNetworkLinks",
            },
        )
        return {"private_dns_zones": zones}

    # --- Storage ---

    _STORAGE_PATH = "Microsoft.Storage/storageAccounts"
    _STORAGE_FIELDS = {
        "kind": "kind",
        "sku": "sku.name",
        "access_tier": "properties.accessTier",
        "https_only": "properties.supportsHttpsTrafficOnly",
        "minimum_tls_version": "properties.minimumTlsVersion",
        "allow_blob_public_access": "properties.allowBlobPublicAccess",
        "allow_shared_key_access": "properties.allowSharedKeyAccess",
        "public_network_access": "properties.publicNetworkAccess",
        "primary_location": "properties.primaryLocation",
        "status_of_primary": "properties.statusOfPrimary",
        "primary_endpoints": "properties.primaryEndpoints",
        "creation_time": "properties.creationTime",
    }

    def _storage_account_path(self, params: dict) -> str:
        return self._named(params, self._STORAGE_PATH, "account_name")

    def _get_storage_account(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._storage_account_path(params), "storage_accounts", credentials
        )
        return {"storage_account": _shape(data, self._STORAGE_FIELDS)}

    def _create_storage_account(self, params: dict, credentials: dict) -> dict:
        path = self._storage_account_path(params)
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        body = {
            "location": params["location"],
            "sku": {"name": params.get("sku", "Standard_LRS")},
            "kind": params.get("kind", "StorageV2"),
            "properties": {
                "supportsHttpsTrafficOnly": True,
                "minimumTlsVersion": "TLS1_2",
                "allowBlobPublicAccess": bool(
                    params.get("allow_blob_public_access", False)
                ),
            },
        }
        if params.get("access_tier"):
            body["properties"]["accessTier"] = params["access_tier"]
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "storage_accounts", credentials, body=body)
        if not data:
            return {
                "status": "accepted",
                "message": f"Create accepted for {params['account_name']}",
            }
        return {"storage_account": _shape(data, self._STORAGE_FIELDS)}

    def _delete_storage_account(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE",
            self._storage_account_path(params),
            "storage_accounts",
            credentials,
        )
        return {"status": "deleted", "account_name": params["account_name"]}

    def _regenerate_storage_key(self, params: dict, credentials: dict) -> dict:
        key_name = params.get("key_name")
        if key_name not in ("key1", "key2"):
            raise ExecutionError(BAD_REQUEST, "key_name must be key1 or key2")
        data = self._arm(
            "POST",
            self._storage_account_path(params) + "/regenerateKey",
            "storage_accounts",
            credentials,
            body={"keyName": key_name},
        )
        # value: regenerated key material stays out of the response; use list_keys.
        keys = [
            {
                "key_name": k.get("keyName"),
                "permissions": k.get("permissions"),
                "creation_time": k.get("creationTime"),
            }
            for k in data.get("keys", [])
        ]
        return {"status": "regenerated", "key_name": key_name, "keys": keys}

    def _check_storage_name(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        data = self._arm(
            "POST",
            f"/subscriptions/{sub}/providers/Microsoft.Storage/checkNameAvailability",
            "storage_accounts",
            credentials,
            body={"name": name, "type": "Microsoft.Storage/storageAccounts"},
        )
        return {
            "name_available": data.get("nameAvailable"),
            "reason": data.get("reason"),
            "message": data.get("message"),
        }

    def _container_path(self, params: dict) -> str:
        return (
            self._storage_account_path(params)
            + f"/blobServices/default/containers/{_seg(params, 'container_name')}"
        )

    def _create_storage_container(self, params: dict, credentials: dict) -> dict:
        public_access = params.get("public_access", "None")
        if public_access not in ("None", "Blob", "Container"):
            raise ExecutionError(
                BAD_REQUEST, "public_access must be None, Blob or Container"
            )
        body = {"properties": {"publicAccess": public_access}}
        if params.get("metadata"):
            body["properties"]["metadata"] = params["metadata"]
        data = self._arm(
            "PUT", self._container_path(params), "storage_blob", credentials, body=body
        )
        return {
            "container": {
                "id": data.get("id"),
                "name": data.get("name"),
                "public_access": _pick(data, "properties.publicAccess"),
            }
        }

    def _delete_storage_container(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._container_path(params), "storage_blob", credentials)
        return {"status": "deleted", "container_name": params["container_name"]}

    def _list_storage_children(
        self,
        params: dict,
        credentials: dict,
        service: str,
        fields: dict,
        page_size: bool = True,
    ) -> list:
        path = self._storage_account_path(params) + f"/{service}"
        query = {}
        if page_size and params.get("max_page_size"):
            query["$maxpagesize"] = min(int(params["max_page_size"]), 1000)
        data = self._arm("GET", path, "storage_blob", credentials, query)
        return [
            {
                "id": item.get("id"),
                "name": item.get("name"),
                **{k: _pick(item, v) for k, v in fields.items()},
            }
            for item in data.get("value", [])
        ]

    def _list_file_shares(self, params: dict, credentials: dict) -> dict:
        shares = self._list_storage_children(
            params,
            credentials,
            "fileServices/default/shares",
            {
                "quota_gb": "properties.shareQuota",
                "access_tier": "properties.accessTier",
                "enabled_protocols": "properties.enabledProtocols",
                "last_modified_time": "properties.lastModifiedTime",
            },
        )
        return {"file_shares": shares}

    def _list_storage_queues(self, params: dict, credentials: dict) -> dict:
        queues = self._list_storage_children(
            params,
            credentials,
            "queueServices/default/queues",
            {"metadata": "properties.metadata"},
        )
        return {"queues": queues}

    def _list_storage_tables(self, params: dict, credentials: dict) -> dict:
        tables = self._list_storage_children(
            params,
            credentials,
            "tableServices/default/tables",
            {"table_name": "properties.tableName"},
            page_size=False,
        )
        return {"tables": tables}

    # --- App Service ---

    _SITE_FIELDS = {
        "kind": "kind",
        "state": "properties.state",
        "enabled": "properties.enabled",
        "availability_state": "properties.availabilityState",
        "default_host_name": "properties.defaultHostName",
        "host_names": "properties.hostNames",
        "https_only": "properties.httpsOnly",
        "server_farm_id": "properties.serverFarmId",
        "outbound_ip_addresses": "properties.outboundIpAddresses",
        "last_modified_time": "properties.lastModifiedTimeUtc",
    }

    def _site_path(self, params: dict) -> str:
        return self._named(params, "Microsoft.Web/sites", "name")

    def _get_site(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._site_path(params), "web_apps", credentials)
        return {"site": _shape(data, self._SITE_FIELDS)}

    def _get_site_config(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._site_path(params) + "/config/web", "web_apps", credentials
        )
        props = data.get("properties") or {}
        return {
            "config": {
                "linux_fx_version": props.get("linuxFxVersion"),
                "windows_fx_version": props.get("windowsFxVersion"),
                "net_framework_version": props.get("netFrameworkVersion"),
                "always_on": props.get("alwaysOn"),
                "http20_enabled": props.get("http20Enabled"),
                "min_tls_version": props.get("minTlsVersion"),
                "ftps_state": props.get("ftpsState"),
                "number_of_workers": props.get("numberOfWorkers"),
                "health_check_path": props.get("healthCheckPath"),
                "scm_type": props.get("scmType"),
                "use_32_bit_worker_process": props.get("use32BitWorkerProcess"),
            }
        }

    def _fetch_app_settings(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "POST",
            self._site_path(params) + "/config/appsettings/list",
            "web_apps",
            credentials,
        )
        return data.get("properties") or {}

    def _list_app_settings(self, params: dict, credentials: dict) -> dict:
        # properties values: app settings commonly hold connection strings and keys.
        names = sorted(self._fetch_app_settings(params, credentials))
        return {"setting_names": names}

    def _update_app_settings(self, params: dict, credentials: dict) -> dict:
        updates = params.get("set") or {}
        removals = params.get("remove") or []
        if not isinstance(updates, dict) or not isinstance(removals, list):
            raise ExecutionError(BAD_REQUEST, "set must be an object, remove a list")
        if not updates and not removals:
            raise ExecutionError(BAD_REQUEST, "provide set or remove")
        current = self._fetch_app_settings(params, credentials)
        for key in removals:
            current.pop(key, None)
        current.update({k: str(v) for k, v in updates.items()})
        data = self._arm(
            "PUT",
            self._site_path(params) + "/config/appsettings",
            "web_apps",
            credentials,
            body={"properties": current},
        )
        # properties values: echo back names only.
        return {
            "status": "updated",
            "setting_names": sorted(data.get("properties") or current),
        }

    def _list_slots(self, params: dict, credentials: dict) -> dict:
        slots = self._arm_list(
            self._site_path(params) + "/slots",
            "web_apps",
            credentials,
            self._SITE_FIELDS,
        )
        return {"slots": slots}

    def _swap_slot(self, params: dict, credentials: dict) -> dict:
        slot = _seg(params, "slot")
        target = params.get("target_slot", "production")
        body = {
            "targetSlot": target,
            "preserveVnet": bool(params.get("preserve_vnet", True)),
        }
        self._arm(
            "POST",
            self._site_path(params) + f"/slots/{slot}/slotsswap",
            "web_apps",
            credentials,
            body=body,
        )
        return {
            "status": "accepted",
            "message": f"Swap of {params['slot']} into {target} accepted",
        }

    def _list_site_deployments(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._site_path(params) + "/deployments", "web_apps", credentials
        )
        deployments = []
        for d in data.get("value", []):
            props = d.get("properties") or {}
            deployments.append(
                {
                    "id": d.get("id"),
                    "name": d.get("name"),
                    "status": props.get("status"),
                    "active": props.get("active"),
                    "author": props.get("author"),
                    "deployer": props.get("deployer"),
                    "message": props.get("message"),
                    "start_time": props.get("start_time") or props.get("startTime"),
                    "end_time": props.get("end_time") or props.get("endTime"),
                }
            )
        return {"deployments": deployments}

    def _list_app_service_plans(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Web/serverfarms")
        plans = self._arm_list(
            path,
            "web_apps",
            credentials,
            {
                "kind": "kind",
                "sku": "sku.name",
                "tier": "sku.tier",
                "capacity": "sku.capacity",
                "number_of_sites": "properties.numberOfSites",
                "status": "properties.status",
                "reserved": "properties.reserved",
            },
        )
        return {"app_service_plans": plans}

    def _site_action(self, params: dict, credentials: dict, action: str) -> dict:
        self._arm(
            "POST", self._site_path(params) + f"/{action}", "web_apps", credentials
        )
        return {
            "status": "accepted",
            "message": f"{action} accepted for {params['name']}",
        }

    def _start_function_app(self, params: dict, credentials: dict) -> dict:
        return self._site_action(params, credentials, "start")

    def _stop_function_app(self, params: dict, credentials: dict) -> dict:
        return self._site_action(params, credentials, "stop")

    def _sync_function_triggers(self, params: dict, credentials: dict) -> dict:
        return self._site_action(params, credentials, "syncfunctiontriggers")

    def _list_functions(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._site_path(params) + "/functions", "function_apps", credentials
        )
        functions = []
        for f in data.get("value", []):
            props = f.get("properties") or {}
            bindings = _pick(props, "config.bindings") or []
            functions.append(
                {
                    "id": f.get("id"),
                    "name": (f.get("name") or "").split("/")[-1],
                    "language": props.get("language"),
                    "is_disabled": props.get("isDisabled"),
                    "invoke_url_template": props.get("invoke_url_template"),
                    "trigger_types": [
                        b.get("type")
                        for b in bindings
                        if str(b.get("type", "")).lower().endswith("trigger")
                    ],
                }
            )
        return {"functions": functions}

    # --- Key Vault (management extras) ---

    def _get_key_vault(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.KeyVault/vaults", "vault_name")
        data = self._arm("GET", path, "key_vault_mgmt", credentials)
        vault = _shape(
            data,
            {
                "vault_uri": "properties.vaultUri",
                "sku": "properties.sku.name",
                "tenant_id": "properties.tenantId",
                "soft_delete_enabled": "properties.enableSoftDelete",
                "soft_delete_retention_days": "properties.softDeleteRetentionInDays",
                "purge_protection_enabled": "properties.enablePurgeProtection",
                "rbac_authorization_enabled": "properties.enableRbacAuthorization",
                "public_network_access": "properties.publicNetworkAccess",
            },
        )
        vault["access_policy_count"] = len(
            _pick(data, "properties.accessPolicies") or []
        )
        return {"key_vault": vault}

    def _list_deleted_key_vaults(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        data = self._arm(
            "GET",
            f"/subscriptions/{sub}/providers/Microsoft.KeyVault/deletedVaults",
            "key_vault_mgmt",
            credentials,
        )
        vaults = []
        for v in data.get("value", []):
            props = v.get("properties") or {}
            vaults.append(
                {
                    "id": v.get("id"),
                    "name": v.get("name"),
                    "vault_id": props.get("vaultId"),
                    "location": props.get("location"),
                    "deletion_date": props.get("deletionDate"),
                    "scheduled_purge_date": props.get("scheduledPurgeDate"),
                    "purge_protection_enabled": props.get("purgeProtectionEnabled"),
                }
            )
        return {"deleted_vaults": vaults}

    # --- Key Vault (data plane extras) ---

    def _kv(self, method: str, params: dict, path: str, credentials: dict, **kw):
        vault_uri = params.get("vault_uri")
        if not vault_uri:
            raise ExecutionError(BAD_REQUEST, "vault_uri is required")
        query = {"api-version": API_VERSIONS["key_vault_data"], **kw.pop("query", {})}
        return self._key_vault_request(
            method, vault_uri, path, credentials, params=query, **kw
        )

    @staticmethod
    def _shape_secret_item(s: dict) -> dict:
        attrs = s.get("attributes") or {}
        return {
            "id": s.get("id"),
            "content_type": s.get("contentType"),
            "enabled": attrs.get("enabled"),
            "created": attrs.get("created"),
            "updated": attrs.get("updated"),
            "expires": attrs.get("exp"),
            "not_before": attrs.get("nbf"),
            "recovery_level": attrs.get("recoveryLevel"),
            "tags": s.get("tags") or {},
        }

    def _shape_deleted_secret(self, s: dict) -> dict:
        return {
            **self._shape_secret_item(s),
            "recovery_id": s.get("recoveryId"),
            "deleted_date": s.get("deletedDate"),
            "scheduled_purge_date": s.get("scheduledPurgeDate"),
        }

    @staticmethod
    def _secret_attributes(params: dict) -> dict:
        attrs = {}
        if params.get("enabled") is not None:
            attrs["enabled"] = bool(params["enabled"])
        for key, field in (("expires", "exp"), ("not_before", "nbf")):
            if params.get(key) is not None:
                attrs[field] = int(params[key])
        return attrs

    def _set_key_vault_secret(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "secret_name")
        value = params.get("value")
        if not isinstance(value, str):
            raise ExecutionError(BAD_REQUEST, "value is required")
        body = {"value": value}
        if params.get("content_type"):
            body["contentType"] = params["content_type"]
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        attrs = self._secret_attributes(params)
        if attrs:
            body["attributes"] = attrs
        data = self._kv("PUT", params, f"/secrets/{name}", credentials, json=body)
        # value: never echo the secret that was just written.
        return {"secret": self._shape_secret_item(scrub.drop(data, ["value"]))}

    def _update_key_vault_secret(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "secret_name")
        version = _seg(params, "version")
        body = {}
        if params.get("content_type") is not None:
            body["contentType"] = params["content_type"]
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        attrs = self._secret_attributes(params)
        if attrs:
            body["attributes"] = attrs
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "provide enabled, expires, not_before, content_type or tags",
            )
        data = self._kv(
            "PATCH", params, f"/secrets/{name}/{version}", credentials, json=body
        )
        # value: attribute updates must not leak the secret.
        return {"secret": self._shape_secret_item(scrub.drop(data, ["value"]))}

    def _delete_key_vault_secret(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "secret_name")
        data = self._kv("DELETE", params, f"/secrets/{name}", credentials)
        # value: deleted secret bundles can carry the last value.
        return {
            "deleted_secret": self._shape_deleted_secret(scrub.drop(data, ["value"]))
        }

    def _list_secret_versions(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "secret_name")
        query = {}
        if params.get("maxresults"):
            query["maxresults"] = min(int(params["maxresults"]), 25)
        data = self._kv(
            "GET", params, f"/secrets/{name}/versions", credentials, query=query
        )
        return {"versions": [self._shape_secret_item(s) for s in data.get("value", [])]}

    def _list_deleted_secrets(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("maxresults"):
            query["maxresults"] = min(int(params["maxresults"]), 25)
        data = self._kv("GET", params, "/deletedsecrets", credentials, query=query)
        return {
            "deleted_secrets": [
                self._shape_deleted_secret(s) for s in data.get("value", [])
            ]
        }

    def _recover_deleted_secret(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "secret_name")
        data = self._kv("POST", params, f"/deletedsecrets/{name}/recover", credentials)
        # value: recovery responses are secret bundles.
        return {"secret": self._shape_secret_item(scrub.drop(data, ["value"]))}

    def _purge_deleted_secret(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "secret_name")
        self._kv("DELETE", params, f"/deletedsecrets/{name}", credentials)
        return {"status": "purged", "secret_name": params["secret_name"]}

    @staticmethod
    def _shape_key(k: dict) -> dict:
        attrs = k.get("attributes") or {}
        # d, p, q, dp, dq, qi, k: private JWK members never leave the adapter.
        jwk = scrub.drop(k.get("key") or {}, ["d", "p", "q", "dp", "dq", "qi", "k"])
        return {
            "kid": k.get("kid") or jwk.get("kid"),
            "key_type": jwk.get("kty"),
            "key_ops": jwk.get("key_ops") or [],
            "curve": jwk.get("crv"),
            "public_key": {f: jwk[f] for f in ("n", "e", "x", "y") if f in jwk},
            "enabled": attrs.get("enabled"),
            "created": attrs.get("created"),
            "updated": attrs.get("updated"),
            "expires": attrs.get("exp"),
            "exportable": attrs.get("exportable"),
            "managed": k.get("managed"),
            "tags": k.get("tags") or {},
        }

    def _list_key_vault_keys(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("maxresults"):
            query["maxresults"] = min(int(params["maxresults"]), 25)
        data = self._kv("GET", params, "/keys", credentials, query=query)
        return {"keys": [self._shape_key(k) for k in data.get("value", [])]}

    def _get_key_vault_key(self, params: dict, credentials: dict) -> dict:
        path = f"/keys/{_seg(params, 'key_name')}"
        version = _seg(params, "version", required=False)
        if version:
            path += f"/{version}"
        data = self._kv("GET", params, path, credentials)
        return {"key": self._shape_key(data)}

    @staticmethod
    def _shape_certificate(c: dict) -> dict:
        attrs = c.get("attributes") or {}
        return {
            "id": c.get("id"),
            "thumbprint": c.get("x5t"),
            "enabled": attrs.get("enabled"),
            "created": attrs.get("created"),
            "updated": attrs.get("updated"),
            "expires": attrs.get("exp"),
            "not_before": attrs.get("nbf"),
            "subject": _pick(c, "policy.x509_props.subject"),
            "issuer": _pick(c, "policy.issuer.name"),
            "key_id": c.get("kid"),
            "secret_id": c.get("sid"),
            "tags": c.get("tags") or {},
        }

    def _list_key_vault_certificates(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("maxresults"):
            query["maxresults"] = min(int(params["maxresults"]), 25)
        data = self._kv("GET", params, "/certificates", credentials, query=query)
        return {
            "certificates": [self._shape_certificate(c) for c in data.get("value", [])]
        }

    def _get_key_vault_certificate(self, params: dict, credentials: dict) -> dict:
        path = f"/certificates/{_seg(params, 'certificate_name')}"
        version = _seg(params, "version", required=False)
        if version:
            path += f"/{version}"
        data = self._kv("GET", params, path, credentials)
        cert = self._shape_certificate(data)
        cert["cer"] = data.get("cer")
        return {"certificate": cert}

    # --- Monitor (alerts, rules, diagnostics) ---

    @staticmethod
    def _shape_alert(a: dict) -> dict:
        essentials = _pick(a, "properties.essentials") or {}
        return {
            "id": a.get("id"),
            "name": a.get("name"),
            "severity": essentials.get("severity"),
            "alert_state": essentials.get("alertState"),
            "monitor_condition": essentials.get("monitorCondition"),
            "target_resource": essentials.get("targetResource"),
            "target_resource_type": essentials.get("targetResourceType"),
            "signal_type": essentials.get("signalType"),
            "alert_rule": essentials.get("alertRule"),
            "start_date_time": essentials.get("startDateTime"),
            "last_modified_date_time": essentials.get("lastModifiedDateTime"),
            "last_modified_user_name": essentials.get("lastModifiedUserName"),
            "description": essentials.get("description"),
        }

    def _alert_path(self, params: dict) -> str:
        sub = _seg(params, "subscription_id")
        alert_id = _seg(params, "alert_id")
        return f"/subscriptions/{sub}/providers/Microsoft.AlertsManagement/alerts/{alert_id}"

    def _get_alert(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._alert_path(params), "monitor_alerts", credentials)
        return {"alert": self._shape_alert(data)}

    def _change_alert_state(self, params: dict, credentials: dict) -> dict:
        new_state = params.get("new_state")
        if new_state not in ("New", "Acknowledged", "Closed"):
            raise ExecutionError(
                BAD_REQUEST, "new_state must be New, Acknowledged or Closed"
            )
        body = {"comments": params["comment"]} if params.get("comment") else None
        data = self._arm(
            "POST",
            self._alert_path(params) + "/changestate",
            "monitor_alerts",
            credentials,
            {"newState": new_state},
            body,
        )
        return {"alert": self._shape_alert(data)}

    def _list_metric_definitions(self, params: dict, credentials: dict) -> dict:
        resource = _arm_id(params, "resource_uri")
        query = {}
        if params.get("metricnamespace"):
            query["metricnamespace"] = params["metricnamespace"]
        data = self._arm(
            "GET",
            f"{resource}/providers/Microsoft.Insights/metricDefinitions",
            "monitor_metrics",
            credentials,
            query,
        )
        definitions = []
        for d in data.get("value", []):
            definitions.append(
                {
                    "name": _pick(d, "name.value"),
                    "display_name": _pick(d, "name.localizedValue"),
                    "namespace": d.get("namespace"),
                    "unit": d.get("unit"),
                    "primary_aggregation_type": d.get("primaryAggregationType"),
                    "supported_aggregation_types": d.get("supportedAggregationTypes")
                    or [],
                    "dimensions": [x.get("value") for x in d.get("dimensions") or []],
                    "time_grains": [
                        x.get("timeGrain") for x in d.get("metricAvailabilities") or []
                    ],
                }
            )
        return {"metric_definitions": definitions}

    def _list_action_groups(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Insights/actionGroups")
        data = self._arm("GET", path, "action_groups", credentials)
        receiver_types = (
            "emailReceivers",
            "smsReceivers",
            "webhookReceivers",
            "azureAppPushReceivers",
            "voiceReceivers",
            "logicAppReceivers",
            "azureFunctionReceivers",
            "armRoleReceivers",
            "eventHubReceivers",
        )
        groups = []
        for g in data.get("value", []):
            item = _shape(
                g,
                {
                    "short_name": "properties.groupShortName",
                    "enabled": "properties.enabled",
                },
            )
            item["receiver_counts"] = {
                t: len(_pick(g, f"properties.{t}") or [])
                for t in receiver_types
                if _pick(g, f"properties.{t}")
            }
            groups.append(item)
        return {"action_groups": groups}

    _RULE_FIELDS = {
        "description": "properties.description",
        "severity": "properties.severity",
        "enabled": "properties.enabled",
        "scopes": "properties.scopes",
        "evaluation_frequency": "properties.evaluationFrequency",
        "window_size": "properties.windowSize",
    }

    def _list_metric_alert_rules(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Insights/metricAlerts")
        rules = self._arm_list(path, "metric_alerts", credentials, self._RULE_FIELDS)
        return {"metric_alert_rules": rules}

    def _list_log_alert_rules(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Insights/scheduledQueryRules")
        rules = self._arm_list(
            path,
            "scheduled_query_rules",
            credentials,
            {
                **self._RULE_FIELDS,
                "display_name": "properties.displayName",
                "kind": "kind",
            },
        )
        return {"log_alert_rules": rules}

    def _list_activity_alerts(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Insights/activityLogAlerts")
        rules = self._arm_list(
            path,
            "activity_log_alerts",
            credentials,
            {
                "description": "properties.description",
                "enabled": "properties.enabled",
                "scopes": "properties.scopes",
            },
        )
        return {"activity_log_alert_rules": rules}

    def _list_diagnostic_settings(self, params: dict, credentials: dict) -> dict:
        resource = _arm_id(params, "resource_uri")
        data = self._arm(
            "GET",
            f"{resource}/providers/Microsoft.Insights/diagnosticSettings",
            "diagnostic_settings",
            credentials,
        )
        settings = []
        for d in data.get("value", []):
            props = d.get("properties") or {}
            settings.append(
                {
                    "id": d.get("id"),
                    "name": d.get("name"),
                    "workspace_id": props.get("workspaceId"),
                    "storage_account_id": props.get("storageAccountId"),
                    "event_hub_authorization_rule_id": props.get(
                        "eventHubAuthorizationRuleId"
                    ),
                    "log_categories": [
                        lg.get("category") or lg.get("categoryGroup")
                        for lg in props.get("logs") or []
                        if lg.get("enabled")
                    ],
                    "metric_categories": [
                        m.get("category")
                        for m in props.get("metrics") or []
                        if m.get("enabled")
                    ],
                }
            )
        return {"diagnostic_settings": settings}

    def _list_log_workspaces(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.OperationalInsights/workspaces")
        workspaces = self._arm_list(
            path,
            "log_analytics",
            credentials,
            {
                "customer_id": "properties.customerId",
                "sku": "properties.sku.name",
                "retention_in_days": "properties.retentionInDays",
                "daily_quota_gb": "properties.workspaceCapping.dailyQuotaGb",
            },
        )
        return {"workspaces": workspaces}

    # --- Cost Management ---

    _COST_TYPES = ("ActualCost", "AmortizedCost", "Usage")
    _TIMEFRAMES = (
        "MonthToDate",
        "BillingMonthToDate",
        "TheLastMonth",
        "TheLastBillingMonth",
        "WeekToDate",
        "Custom",
    )

    def _cost_scope(self, params: dict) -> str:
        scope = _arm_id(params, "scope")
        if not scope.lower().startswith("/subscriptions/"):
            raise ExecutionError(
                BAD_REQUEST, "scope must be a subscription or resource group"
            )
        return scope

    def _cost_body(self, params: dict, forecast: bool = False) -> dict:
        cost_type = params.get("cost_type", "ActualCost")
        if cost_type not in self._COST_TYPES:
            raise ExecutionError(BAD_REQUEST, "unsupported cost_type")
        timeframe = params.get("timeframe", "Custom" if forecast else "MonthToDate")
        if timeframe not in (("Custom",) if forecast else self._TIMEFRAMES):
            raise ExecutionError(BAD_REQUEST, "unsupported timeframe")
        granularity = params.get("granularity", "Daily" if forecast else "None")
        granularities = (
            ("Daily", "Monthly") if forecast else ("None", "Daily", "Monthly")
        )
        if granularity not in granularities:
            raise ExecutionError(
                BAD_REQUEST, "granularity must be one of " + ", ".join(granularities)
            )
        column = "PreTaxCost" if cost_type == "Usage" else "Cost"
        dataset = {
            "granularity": granularity,
            "aggregation": {"totalCost": {"name": column, "function": "Sum"}},
        }
        if params.get("group_by"):
            dataset["grouping"] = [{"type": "Dimension", "name": params["group_by"]}]
        body = {"type": cost_type, "timeframe": timeframe, "dataset": dataset}
        if timeframe == "Custom":
            if not (params.get("from_date") and params.get("to_date")):
                raise ExecutionError(
                    BAD_REQUEST, "from_date and to_date are required for Custom"
                )
            body["timePeriod"] = {"from": params["from_date"], "to": params["to_date"]}
        if forecast:
            body["includeActualCost"] = bool(params.get("include_actual_cost", False))
            body["includeFreshPartialCost"] = False
        return body

    @staticmethod
    def _cost_rows(data: dict) -> dict:
        props = data.get("properties") or {}
        columns = [c.get("name") for c in props.get("columns") or []]
        return {
            "columns": columns,
            "rows": [dict(zip(columns, row)) for row in props.get("rows") or []],
            "next_link": props.get("nextLink"),
        }

    def _query_cost(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "POST",
            self._cost_scope(params) + "/providers/Microsoft.CostManagement/query",
            "cost_management",
            credentials,
            body=self._cost_body(params),
        )
        return self._cost_rows(data)

    def _forecast_cost(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "POST",
            self._cost_scope(params) + "/providers/Microsoft.CostManagement/forecast",
            "cost_management",
            credentials,
            body=self._cost_body(params, forecast=True),
        )
        return self._cost_rows(data)

    @staticmethod
    def _shape_budget(b: dict) -> dict:
        props = b.get("properties") or {}
        return {
            "id": b.get("id"),
            "name": b.get("name"),
            "amount": props.get("amount"),
            "time_grain": props.get("timeGrain"),
            "start_date": _pick(props, "timePeriod.startDate"),
            "end_date": _pick(props, "timePeriod.endDate"),
            "current_spend": _pick(props, "currentSpend.amount"),
            "forecast_spend": _pick(props, "forecastSpend.amount"),
            "unit": _pick(props, "currentSpend.unit"),
            "notification_thresholds": sorted(
                n.get("threshold")
                for n in (props.get("notifications") or {}).values()
                if n.get("threshold") is not None
            ),
        }

    def _budget_path(self, params: dict) -> str:
        return (
            self._cost_scope(params)
            + f"/providers/Microsoft.Consumption/budgets/{_seg(params, 'budget_name')}"
        )

    def _list_budgets(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._cost_scope(params) + "/providers/Microsoft.Consumption/budgets",
            "consumption",
            credentials,
        )
        return {"budgets": [self._shape_budget(b) for b in data.get("value", [])]}

    def _get_budget(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._budget_path(params), "consumption", credentials)
        return {"budget": self._shape_budget(data)}

    def _create_budget(self, params: dict, credentials: dict) -> dict:
        path = self._budget_path(params)
        amount = params.get("amount")
        if (
            not isinstance(amount, (int, float))
            or isinstance(amount, bool)
            or amount <= 0
        ):
            raise ExecutionError(BAD_REQUEST, "amount must be a positive number")
        time_grain = params.get("time_grain", "Monthly")
        if time_grain not in ("Monthly", "Quarterly", "Annually"):
            raise ExecutionError(
                BAD_REQUEST, "time_grain must be Monthly, Quarterly or Annually"
            )
        if not params.get("start_date"):
            raise ExecutionError(BAD_REQUEST, "start_date is required")
        period = {"startDate": params["start_date"]}
        if params.get("end_date"):
            period["endDate"] = params["end_date"]
        props = {
            "category": "Cost",
            "amount": amount,
            "timeGrain": time_grain,
            "timePeriod": period,
        }
        emails = params.get("contact_emails") or []
        thresholds = params.get("thresholds") or ([80, 100] if emails else [])
        if thresholds and not emails:
            raise ExecutionError(
                BAD_REQUEST, "contact_emails are required for thresholds"
            )
        if thresholds:
            props["notifications"] = {
                f"actual_GreaterThan_{int(t)}_Percent": {
                    "enabled": True,
                    "operator": "GreaterThan",
                    "threshold": t,
                    "contactEmails": emails,
                    "thresholdType": "Actual",
                }
                for t in thresholds
            }
        data = self._arm(
            "PUT", path, "consumption", credentials, body={"properties": props}
        )
        return {"budget": self._shape_budget(data)}

    def _delete_budget(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._budget_path(params), "consumption", credentials)
        return {"status": "deleted", "budget_name": params["budget_name"]}

    # --- Containers ---

    _AKS_PATH = "Microsoft.ContainerService/managedClusters"
    _AKS_FIELDS = {
        "kubernetes_version": "properties.kubernetesVersion",
        "current_kubernetes_version": "properties.currentKubernetesVersion",
        "power_state": "properties.powerState.code",
        "fqdn": "properties.fqdn",
        "node_resource_group": "properties.nodeResourceGroup",
        "sku_tier": "sku.tier",
        "network_plugin": "properties.networkProfile.networkPlugin",
    }

    @staticmethod
    def _shape_agent_pool(p: dict) -> dict:
        props = p.get("properties") or p
        return {
            "name": p.get("name"),
            "count": props.get("count"),
            "vm_size": props.get("vmSize"),
            "mode": props.get("mode"),
            "os_type": props.get("osType"),
            "orchestrator_version": props.get("orchestratorVersion"),
            "enable_auto_scaling": props.get("enableAutoScaling"),
            "min_count": props.get("minCount"),
            "max_count": props.get("maxCount"),
            "power_state": _pick(props, "powerState.code"),
            "provisioning_state": props.get("provisioningState"),
        }

    def _aks_path(self, params: dict) -> str:
        return self._named(params, self._AKS_PATH, "cluster_name")

    def _list_aks_clusters(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._AKS_PATH)
        return {"clusters": self._arm_list(path, "aks", credentials, self._AKS_FIELDS)}

    def _get_aks_cluster(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._aks_path(params), "aks", credentials)
        cluster = _shape(data, self._AKS_FIELDS)
        cluster["agent_pools"] = [
            self._shape_agent_pool(p)
            for p in _pick(data, "properties.agentPoolProfiles") or []
        ]
        return {"cluster": cluster}

    def _aks_action(self, params: dict, credentials: dict, action: str) -> dict:
        self._arm("POST", self._aks_path(params) + f"/{action}", "aks", credentials)
        return {
            "status": "accepted",
            "message": f"{action} accepted for cluster {params['cluster_name']}",
        }

    def _start_aks_cluster(self, params: dict, credentials: dict) -> dict:
        return self._aks_action(params, credentials, "start")

    def _stop_aks_cluster(self, params: dict, credentials: dict) -> dict:
        return self._aks_action(params, credentials, "stop")

    def _list_aks_agent_pools(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._aks_path(params) + "/agentPools", "aks", credentials
        )
        return {
            "agent_pools": [self._shape_agent_pool(p) for p in data.get("value", [])]
        }

    def _scale_aks_agent_pool(self, params: dict, credentials: dict) -> dict:
        path = self._aks_path(params) + f"/agentPools/{_seg(params, 'pool_name')}"
        count = params.get("count")
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ExecutionError(BAD_REQUEST, "count must be a non-negative integer")
        current = self._arm("GET", path, "aks", credentials)
        props = dict(current.get("properties") or {})
        if props.get("enableAutoScaling"):
            raise ExecutionError(
                BAD_REQUEST, "pool uses the cluster autoscaler; change min/max instead"
            )
        props["count"] = count
        for read_only in ("provisioningState", "powerState", "nodeImageVersion"):
            props.pop(read_only, None)
        data = self._arm("PUT", path, "aks", credentials, body={"properties": props})
        return {
            "agent_pool": self._shape_agent_pool(data or {"name": params["pool_name"]})
        }

    def _get_aks_upgrade_profile(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._aks_path(params) + "/upgradeProfiles/default",
            "aks",
            credentials,
        )
        cp = _pick(data, "properties.controlPlaneProfile") or {}
        return {
            "control_plane": {
                "kubernetes_version": cp.get("kubernetesVersion"),
                "upgrades": [
                    {
                        "kubernetes_version": u.get("kubernetesVersion"),
                        "is_preview": u.get("isPreview"),
                    }
                    for u in cp.get("upgrades") or []
                ],
            },
            "agent_pools": [
                {
                    "name": p.get("name"),
                    "kubernetes_version": p.get("kubernetesVersion"),
                    "upgrades": [
                        u.get("kubernetesVersion") for u in p.get("upgrades") or []
                    ],
                }
                for p in _pick(data, "properties.agentPoolProfiles") or []
            ],
        }

    _ACI_PATH = "Microsoft.ContainerInstance/containerGroups"

    @staticmethod
    def _shape_container_group(g: dict, detail: bool = False) -> dict:
        out = _shape(
            g,
            {
                "os_type": "properties.osType",
                "restart_policy": "properties.restartPolicy",
                "ip_address": "properties.ipAddress.ip",
                "fqdn": "properties.ipAddress.fqdn",
                "state": "properties.instanceView.state",
                "sku": "properties.sku",
            },
        )
        containers = []
        for c in _pick(g, "properties.containers") or []:
            props = c.get("properties") or {}
            item = {
                "name": c.get("name"),
                "image": props.get("image"),
                "cpu": _pick(props, "resources.requests.cpu"),
                "memory_gb": _pick(props, "resources.requests.memoryInGB"),
                "ports": [p.get("port") for p in props.get("ports") or []],
            }
            if detail:
                item["state"] = _pick(props, "instanceView.currentState.state")
                item["restart_count"] = _pick(props, "instanceView.restartCount")
            containers.append(item)
        out["containers"] = containers
        return out

    def _aci_path(self, params: dict) -> str:
        return self._named(params, self._ACI_PATH, "group_name")

    def _list_container_groups(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._collection(params, self._ACI_PATH),
            "container_instances",
            credentials,
        )
        return {
            "container_groups": [
                self._shape_container_group(g) for g in data.get("value", [])
            ]
        }

    def _get_container_group(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._aci_path(params), "container_instances", credentials
        )
        return {"container_group": self._shape_container_group(data, detail=True)}

    def _aci_action(self, params: dict, credentials: dict, action: str) -> dict:
        self._arm(
            "POST",
            self._aci_path(params) + f"/{action}",
            "container_instances",
            credentials,
        )
        return {
            "status": "accepted",
            "message": f"{action} accepted for container group {params['group_name']}",
        }

    def _start_container_group(self, params: dict, credentials: dict) -> dict:
        return self._aci_action(params, credentials, "start")

    def _stop_container_group(self, params: dict, credentials: dict) -> dict:
        return self._aci_action(params, credentials, "stop")

    def _restart_container_group(self, params: dict, credentials: dict) -> dict:
        return self._aci_action(params, credentials, "restart")

    def _delete_container_group(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._aci_path(params), "container_instances", credentials)
        return {"status": "deleted", "group_name": params["group_name"]}

    def _get_container_logs(self, params: dict, credentials: dict) -> dict:
        path = (
            self._aci_path(params)
            + f"/containers/{_seg(params, 'container_name')}/logs"
        )
        query = {}
        if params.get("tail"):
            query["tail"] = min(int(params["tail"]), 10000)
        if params.get("timestamps"):
            query["timestamps"] = "true"
        data = self._arm("GET", path, "container_instances", credentials, query)
        return {"content": data.get("content", "")}

    def _list_container_registries(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.ContainerRegistry/registries")
        registries = self._arm_list(
            path,
            "container_registry",
            credentials,
            {
                "login_server": "properties.loginServer",
                "sku": "sku.name",
                "admin_user_enabled": "properties.adminUserEnabled",
                "public_network_access": "properties.publicNetworkAccess",
                "creation_date": "properties.creationDate",
            },
        )
        return {"registries": registries}

    _CONTAINER_APP_FIELDS = {
        "environment_id": "properties.managedEnvironmentId",
        "latest_revision_name": "properties.latestRevisionName",
        "latest_ready_revision_name": "properties.latestReadyRevisionName",
        "fqdn": "properties.configuration.ingress.fqdn",
        "running_status": "properties.runningStatus",
        "active_revisions_mode": "properties.configuration.activeRevisionsMode",
        "min_replicas": "properties.template.scale.minReplicas",
        "max_replicas": "properties.template.scale.maxReplicas",
    }

    def _container_app_path(self, params: dict) -> str:
        return self._named(params, "Microsoft.App/containerApps", "app_name")

    def _list_container_apps(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.App/containerApps")
        apps = self._arm_list(
            path, "container_apps", credentials, self._CONTAINER_APP_FIELDS
        )
        return {"container_apps": apps}

    def _get_container_app(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._container_app_path(params), "container_apps", credentials
        )
        app = _shape(data, self._CONTAINER_APP_FIELDS)
        app["containers"] = [
            {"name": c.get("name"), "image": c.get("image")}
            for c in _pick(data, "properties.template.containers") or []
        ]
        return {"container_app": app}

    def _container_app_action(
        self, params: dict, credentials: dict, action: str
    ) -> dict:
        self._arm(
            "POST",
            self._container_app_path(params) + f"/{action}",
            "container_apps",
            credentials,
        )
        return {
            "status": "accepted",
            "message": f"{action} accepted for container app {params['app_name']}",
        }

    def _start_container_app(self, params: dict, credentials: dict) -> dict:
        return self._container_app_action(params, credentials, "start")

    def _stop_container_app(self, params: dict, credentials: dict) -> dict:
        return self._container_app_action(params, credentials, "stop")

    def _list_container_app_revisions(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._container_app_path(params) + "/revisions",
            "container_apps",
            credentials,
        )
        revisions = []
        for r in data.get("value", []):
            props = r.get("properties") or {}
            revisions.append(
                {
                    "id": r.get("id"),
                    "name": r.get("name"),
                    "active": props.get("active"),
                    "replicas": props.get("replicas"),
                    "traffic_weight": props.get("trafficWeight"),
                    "health_state": props.get("healthState"),
                    "running_state": props.get("runningState"),
                    "created_time": props.get("createdTime"),
                }
            )
        return {"revisions": revisions}

    def _list_container_app_envs(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.App/managedEnvironments")
        envs = self._arm_list(
            path,
            "container_apps",
            credentials,
            {
                "default_domain": "properties.defaultDomain",
                "static_ip": "properties.staticIp",
                "zone_redundant": "properties.zoneRedundant",
            },
        )
        return {"environments": envs}

    # --- Databases ---

    _SQL_PATH = "Microsoft.Sql/servers"
    _SQL_DB_FIELDS = {
        "sku": "sku.name",
        "tier": "sku.tier",
        "status": "properties.status",
        "max_size_bytes": "properties.maxSizeBytes",
        "collation": "properties.collation",
        "service_objective": "properties.currentServiceObjectiveName",
        "zone_redundant": "properties.zoneRedundant",
        "creation_date": "properties.creationDate",
    }

    def _sql_server_path(self, params: dict) -> str:
        return self._named(params, self._SQL_PATH, "server_name")

    def _list_sql_servers(self, params: dict, credentials: dict) -> dict:
        servers = self._arm_list(
            self._collection(params, self._SQL_PATH),
            "sql",
            credentials,
            {
                "fqdn": "properties.fullyQualifiedDomainName",
                "version": "properties.version",
                "state": "properties.state",
                "administrator_login": "properties.administratorLogin",
                "public_network_access": "properties.publicNetworkAccess",
                "minimal_tls_version": "properties.minimalTlsVersion",
            },
        )
        return {"servers": servers}

    def _list_sql_databases(self, params: dict, credentials: dict) -> dict:
        databases = self._arm_list(
            self._sql_server_path(params) + "/databases",
            "sql",
            credentials,
            self._SQL_DB_FIELDS,
        )
        return {"databases": databases}

    def _get_sql_database(self, params: dict, credentials: dict) -> dict:
        path = (
            self._sql_server_path(params)
            + f"/databases/{_seg(params, 'database_name')}"
        )
        data = self._arm("GET", path, "sql", credentials)
        return {"database": _shape(data, self._SQL_DB_FIELDS)}

    _FIREWALL_FIELDS = {
        "start_ip_address": "properties.startIpAddress",
        "end_ip_address": "properties.endIpAddress",
    }

    def _list_sql_firewall_rules(self, params: dict, credentials: dict) -> dict:
        rules = self._arm_list(
            self._sql_server_path(params) + "/firewallRules",
            "sql",
            credentials,
            self._FIREWALL_FIELDS,
        )
        return {"firewall_rules": rules}

    def _create_sql_firewall_rule(self, params: dict, credentials: dict) -> dict:
        path = (
            self._sql_server_path(params)
            + f"/firewallRules/{_seg(params, 'rule_name')}"
        )
        try:
            start = ipaddress.IPv4Address(str(params.get("start_ip_address")))
            end = ipaddress.IPv4Address(str(params.get("end_ip_address")))
        except ValueError as e:
            raise ExecutionError(
                BAD_REQUEST, "start_ip_address and end_ip_address must be IPv4"
            ) from e
        if start > end:
            raise ExecutionError(BAD_REQUEST, "start_ip_address must not exceed end")
        body = {"properties": {"startIpAddress": str(start), "endIpAddress": str(end)}}
        data = self._arm("PUT", path, "sql", credentials, body=body)
        return {"firewall_rule": _shape(data, self._FIREWALL_FIELDS)}

    def _delete_sql_firewall_rule(self, params: dict, credentials: dict) -> dict:
        path = (
            self._sql_server_path(params)
            + f"/firewallRules/{_seg(params, 'rule_name')}"
        )
        self._arm("DELETE", path, "sql", credentials)
        return {"status": "deleted", "rule_name": params["rule_name"]}

    def _list_cosmos_accounts(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.DocumentDB/databaseAccounts")
        data = self._arm("GET", path, "cosmos_db", credentials)
        accounts = []
        for a in data.get("value", []):
            item = _shape(
                a,
                {
                    "kind": "kind",
                    "document_endpoint": "properties.documentEndpoint",
                    "default_consistency_level": (
                        "properties.consistencyPolicy.defaultConsistencyLevel"
                    ),
                    "public_network_access": "properties.publicNetworkAccess",
                    "enable_free_tier": "properties.enableFreeTier",
                    "capabilities": "properties.capabilities",
                },
            )
            item["write_locations"] = [
                loc.get("locationName")
                for loc in _pick(a, "properties.writeLocations") or []
            ]
            item["read_locations"] = [
                loc.get("locationName")
                for loc in _pick(a, "properties.readLocations") or []
            ]
            accounts.append(item)
        return {"accounts": accounts}

    _FLEX_FIELDS = {
        "version": "properties.version",
        "state": "properties.state",
        "fqdn": "properties.fullyQualifiedDomainName",
        "sku": "sku.name",
        "tier": "sku.tier",
        "storage_size_gb": "properties.storage.storageSizeGB",
        "administrator_login": "properties.administratorLogin",
        "high_availability_mode": "properties.highAvailability.mode",
    }

    def _list_flexible_servers(
        self, params: dict, credentials: dict, provider: str, api: str
    ) -> dict:
        path = self._collection(params, f"{provider}/flexibleServers")
        return {"servers": self._arm_list(path, api, credentials, self._FLEX_FIELDS)}

    def _flexible_action(
        self, params: dict, credentials: dict, provider: str, api: str, action: str
    ) -> dict:
        path = self._named(params, f"{provider}/flexibleServers", "server_name")
        self._arm("POST", f"{path}/{action}", api, credentials)
        return {
            "status": "accepted",
            "message": f"{action} accepted for server {params['server_name']}",
        }

    def _list_postgres_servers(self, params: dict, credentials: dict) -> dict:
        return self._list_flexible_servers(
            params, credentials, "Microsoft.DBforPostgreSQL", "postgresql_flexible"
        )

    def _start_postgres_server(self, params: dict, credentials: dict) -> dict:
        return self._flexible_action(
            params,
            credentials,
            "Microsoft.DBforPostgreSQL",
            "postgresql_flexible",
            "start",
        )

    def _stop_postgres_server(self, params: dict, credentials: dict) -> dict:
        return self._flexible_action(
            params,
            credentials,
            "Microsoft.DBforPostgreSQL",
            "postgresql_flexible",
            "stop",
        )

    def _restart_postgres_server(self, params: dict, credentials: dict) -> dict:
        return self._flexible_action(
            params,
            credentials,
            "Microsoft.DBforPostgreSQL",
            "postgresql_flexible",
            "restart",
        )

    def _list_mysql_servers(self, params: dict, credentials: dict) -> dict:
        return self._list_flexible_servers(
            params, credentials, "Microsoft.DBforMySQL", "mysql_flexible"
        )

    def _start_mysql_server(self, params: dict, credentials: dict) -> dict:
        return self._flexible_action(
            params, credentials, "Microsoft.DBforMySQL", "mysql_flexible", "start"
        )

    def _stop_mysql_server(self, params: dict, credentials: dict) -> dict:
        return self._flexible_action(
            params, credentials, "Microsoft.DBforMySQL", "mysql_flexible", "stop"
        )

    def _restart_mysql_server(self, params: dict, credentials: dict) -> dict:
        return self._flexible_action(
            params, credentials, "Microsoft.DBforMySQL", "mysql_flexible", "restart"
        )

    def _list_redis_caches(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Cache/redis")
        caches = self._arm_list(
            path,
            "redis",
            credentials,
            {
                "host_name": "properties.hostName",
                "port": "properties.port",
                "ssl_port": "properties.sslPort",
                "sku": "properties.sku.name",
                "family": "properties.sku.family",
                "capacity": "properties.sku.capacity",
                "redis_version": "properties.redisVersion",
                "non_ssl_port_enabled": "properties.enableNonSslPort",
                "minimum_tls_version": "properties.minimumTlsVersion",
            },
        )
        return {"caches": caches}

    # --- Advisor, Resource Health, Service Health, Defender for Cloud ---

    def _list_advisor_recommendations(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        query = {}
        category = params.get("category")
        if category:
            if category not in (
                "Cost",
                "HighAvailability",
                "OperationalExcellence",
                "Performance",
                "Security",
            ):
                raise ExecutionError(BAD_REQUEST, "unsupported category")
            query["$filter"] = f"Category eq '{category}'"
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 1000)
        data = self._arm(
            "GET",
            f"/subscriptions/{sub}/providers/Microsoft.Advisor/recommendations",
            "advisor",
            credentials,
            query,
        )
        recommendations = []
        for r in data.get("value", []):
            props = r.get("properties") or {}
            recommendations.append(
                {
                    "id": r.get("id"),
                    "name": r.get("name"),
                    "category": props.get("category"),
                    "impact": props.get("impact"),
                    "impacted_type": props.get("impactedField"),
                    "impacted_name": props.get("impactedValue"),
                    "problem": _pick(props, "shortDescription.problem"),
                    "solution": _pick(props, "shortDescription.solution"),
                    "resource_id": _pick(props, "resourceMetadata.resourceId"),
                    "last_updated": props.get("lastUpdated"),
                    "annual_savings": _pick(
                        props, "extendedProperties.annualSavingsAmount"
                    ),
                    "savings_currency": _pick(
                        props, "extendedProperties.savingsCurrency"
                    ),
                }
            )
        return {"recommendations": recommendations}

    @staticmethod
    def _shape_availability(s: dict) -> dict:
        props = s.get("properties") or {}
        return {
            "id": s.get("id"),
            "availability_state": props.get("availabilityState"),
            "summary": props.get("summary"),
            "detailed_status": props.get("detailedStatus"),
            "reason_type": props.get("reasonType"),
            "occurred_time": props.get("occuredTime") or props.get("occurredTime"),
            "reported_time": props.get("reportedTime"),
        }

    def _list_availability_statuses(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        rg = _seg(params, "resource_group", required=False)
        path = _scoped(sub, rg, "Microsoft.ResourceHealth/availabilityStatuses")
        query = {"$filter": params["filter"]} if params.get("filter") else None
        data = self._arm("GET", path, "resource_health", credentials, query)
        return {
            "statuses": [self._shape_availability(s) for s in data.get("value", [])]
        }

    def _get_availability_status(self, params: dict, credentials: dict) -> dict:
        resource = _arm_id(params, "resource_uri")
        data = self._arm(
            "GET",
            f"{resource}/providers/Microsoft.ResourceHealth/availabilityStatuses/current",
            "resource_health",
            credentials,
        )
        return {"status": self._shape_availability(data)}

    def _list_service_health_events(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        query = {}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("query_start_time"):
            query["queryStartTime"] = params["query_start_time"]
        data = self._arm(
            "GET",
            f"/subscriptions/{sub}/providers/Microsoft.ResourceHealth/events",
            "resource_health",
            credentials,
            query,
        )
        events = []
        for e in data.get("value", []):
            props = e.get("properties") or {}
            events.append(
                {
                    "tracking_id": e.get("name"),
                    "event_type": props.get("eventType"),
                    "status": props.get("status"),
                    "title": props.get("title"),
                    "header": props.get("header"),
                    "level": props.get("level"),
                    "event_level": props.get("eventLevel"),
                    "impact_start_time": props.get("impactStartTime"),
                    "impact_mitigation_time": props.get("impactMitigationTime"),
                    "last_update_time": props.get("lastUpdateTime"),
                    "services": [
                        i.get("impactedService") for i in props.get("impact") or []
                    ],
                }
            )
        return {"events": events}

    def _list_security_alerts(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Security/alerts")
        data = self._arm("GET", path, "security_alerts", credentials)
        alerts = []
        for a in data.get("value", []):
            props = a.get("properties") or {}
            alerts.append(
                {
                    "id": a.get("id"),
                    "name": a.get("name"),
                    "display_name": props.get("alertDisplayName"),
                    "severity": props.get("severity"),
                    "status": props.get("status"),
                    "compromised_entity": props.get("compromisedEntity"),
                    "start_time": props.get("startTimeUtc"),
                    "description": props.get("description"),
                    "remediation_steps": props.get("remediationSteps") or [],
                    "resource_ids": [
                        r.get("azureResourceId")
                        for r in props.get("resourceIdentifiers") or []
                        if r.get("azureResourceId")
                    ],
                }
            )
        return {"alerts": alerts}

    def _list_secure_scores(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        data = self._arm(
            "GET",
            f"/subscriptions/{sub}/providers/Microsoft.Security/secureScores",
            "secure_scores",
            credentials,
        )
        scores = []
        for s in data.get("value", []):
            props = s.get("properties") or {}
            scores.append(
                {
                    "name": s.get("name"),
                    "display_name": props.get("displayName"),
                    "current": _pick(props, "score.current"),
                    "max": _pick(props, "score.max"),
                    "percentage": _pick(props, "score.percentage"),
                    "weight": props.get("weight"),
                }
            )
        return {"secure_scores": scores}

    def _list_security_assessments(self, params: dict, credentials: dict) -> dict:
        scope = _arm_id(params, "scope")
        data = self._arm(
            "GET",
            f"{scope}/providers/Microsoft.Security/assessments",
            "security_assessments",
            credentials,
        )
        assessments = []
        for a in data.get("value", []):
            props = a.get("properties") or {}
            assessments.append(
                {
                    "id": a.get("id"),
                    "name": a.get("name"),
                    "display_name": props.get("displayName"),
                    "status": _pick(props, "status.code"),
                    "status_cause": _pick(props, "status.cause"),
                    "severity": _pick(props, "metadata.severity"),
                    "resource_id": _pick(props, "resourceDetails.Id")
                    or _pick(props, "resourceDetails.id"),
                }
            )
        return {"assessments": assessments}

    # --- Resource Manager (moves, templates, policy, identities) ---

    def _move_body(self, params: dict) -> dict:
        ids = params.get("resource_ids")
        if not isinstance(ids, list) or not ids:
            raise ExecutionError(BAD_REQUEST, "resource_ids must be a non-empty list")
        resources = [_arm_id({"resource_id": i}, "resource_id") for i in ids]
        target = _arm_id(params, "target_resource_group_id")
        if not re.fullmatch(r"/subscriptions/[^/]+/resourceGroups/[^/]+", target, re.I):
            raise ExecutionError(
                BAD_REQUEST, "target_resource_group_id must be a resource group ID"
            )
        return {"resources": resources, "targetResourceGroup": target}

    def _move_path(self, params: dict, action: str) -> str:
        sub = _seg(params, "subscription_id")
        rg = _seg(params, "resource_group")
        return f"/subscriptions/{sub}/resourceGroups/{rg}/{action}"

    def _move_resources(self, params: dict, credentials: dict) -> dict:
        body = self._move_body(params)
        path = self._move_path(params, "moveResources")
        self._arm("POST", path, "resources", credentials, body=body)
        return {
            "status": "accepted",
            "message": f"Move of {len(body['resources'])} resources accepted",
        }

    def _validate_move_resources(self, params: dict, credentials: dict) -> dict:
        body = self._move_body(params)
        path = self._move_path(params, "validateMoveResources")
        self._arm("POST", path, "resources", credentials, body=body)
        return {
            "status": "accepted",
            "message": "Validation accepted; a 409 error means the move would fail",
        }

    def _export_template(self, params: dict, credentials: dict) -> dict:
        path = self._resource_group_path(params) + "/exportTemplate"
        ids = params.get("resource_ids")
        if ids is not None and not isinstance(ids, list):
            raise ExecutionError(BAD_REQUEST, "resource_ids must be a list")
        resources = (
            [_arm_id({"resource_id": i}, "resource_id") for i in ids] if ids else ["*"]
        )
        options = []
        if params.get("include_parameter_defaults"):
            options.append("IncludeParameterDefaultValue")
        if params.get("include_comments"):
            options.append("IncludeComments")
        if params.get("skip_resource_name_parameterization"):
            options.append("SkipResourceNameParameterization")
        body = {"resources": resources}
        if options:
            body["options"] = ",".join(options)
        data = self._arm("POST", path, "resource_groups", credentials, body=body)
        if not data:
            return {
                "status": "accepted",
                "message": "Export is running; retry shortly for the template",
            }
        return {
            "template": data.get("template") or {},
            "error": _pick(data, "error.message"),
        }

    _POLICY_ASSIGNMENT_FIELDS = {
        "display_name": "properties.displayName",
        "description": "properties.description",
        "policy_definition_id": "properties.policyDefinitionId",
        "scope": "properties.scope",
        "enforcement_mode": "properties.enforcementMode",
        "not_scopes": "properties.notScopes",
        "parameters": "properties.parameters",
        "identity_type": "identity.type",
        "principal_id": "identity.principalId",
    }

    def _policy_assignment_path(self, params: dict) -> str:
        scope = _arm_id(params, "scope")
        name = _seg(params, "assignment_name")
        return f"{scope}/providers/Microsoft.Authorization/policyAssignments/{name}"

    def _get_policy_assignment(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._policy_assignment_path(params), "policy", credentials
        )
        return {"policy_assignment": _shape(data, self._POLICY_ASSIGNMENT_FIELDS)}

    def _create_policy_assignment(self, params: dict, credentials: dict) -> dict:
        path = self._policy_assignment_path(params)
        definition = _arm_id(params, "policy_definition_id")
        mode = params.get("enforcement_mode", "Default")
        if mode not in ("Default", "DoNotEnforce"):
            raise ExecutionError(
                BAD_REQUEST, "enforcement_mode must be Default or DoNotEnforce"
            )
        props = {"policyDefinitionId": definition, "enforcementMode": mode}
        if params.get("display_name"):
            props["displayName"] = params["display_name"]
        if params.get("description"):
            props["description"] = params["description"]
        values = params.get("parameters")
        if values is not None:
            if not isinstance(values, dict):
                raise ExecutionError(BAD_REQUEST, "parameters must be an object")
            props["parameters"] = {k: {"value": v} for k, v in values.items()}
        not_scopes = params.get("not_scopes")
        if not_scopes:
            props["notScopes"] = [
                _arm_id({"scope": s}, "scope") for s in list(not_scopes)
            ]
        body = {"properties": props}
        if params.get("assign_identity"):
            if not params.get("location"):
                raise ExecutionError(
                    BAD_REQUEST, "location is required with assign_identity"
                )
            body["identity"] = {"type": "SystemAssigned"}
            body["location"] = params["location"]
        data = self._arm("PUT", path, "policy", credentials, body=body)
        return {"policy_assignment": _shape(data, self._POLICY_ASSIGNMENT_FIELDS)}

    def _delete_policy_assignment(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._policy_assignment_path(params), "policy", credentials)
        return {"status": "deleted", "assignment_name": params["assignment_name"]}

    def _get_policy_definition(self, params: dict, credentials: dict) -> dict:
        definition = _arm_id(params, "definition_id")
        if "/providers/microsoft.authorization/policydefinitions/" not in (
            definition.lower()
        ):
            raise ExecutionError(
                BAD_REQUEST, "definition_id must be a policy definition ID"
            )
        data = self._arm("GET", definition, "policy", credentials)
        props = data.get("properties") or {}
        return {
            "policy_definition": {
                "id": data.get("id"),
                "name": data.get("name"),
                "display_name": props.get("displayName"),
                "description": props.get("description"),
                "policy_type": props.get("policyType"),
                "mode": props.get("mode"),
                "category": _pick(props, "metadata.category"),
                "parameters": props.get("parameters") or {},
                "policy_rule": props.get("policyRule") or {},
            }
        }

    def _list_policy_set_definitions(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        query = {"$filter": params["filter"]} if params.get("filter") else None
        data = self._arm(
            "GET",
            f"/subscriptions/{sub}/providers/Microsoft.Authorization"
            "/policySetDefinitions",
            "policy",
            credentials,
            query,
        )
        sets = []
        for s in data.get("value", []):
            props = s.get("properties") or {}
            sets.append(
                {
                    "id": s.get("id"),
                    "name": s.get("name"),
                    "display_name": props.get("displayName"),
                    "description": props.get("description"),
                    "policy_type": props.get("policyType"),
                    "category": _pick(props, "metadata.category"),
                    "policy_count": len(props.get("policyDefinitions") or []),
                }
            )
        return {"policy_set_definitions": sets}

    def _list_policy_exemptions(self, params: dict, credentials: dict) -> dict:
        scope = _arm_id(params, "scope")
        query = {"$filter": params["filter"]} if params.get("filter") else None
        exemptions = self._arm_list(
            f"{scope}/providers/Microsoft.Authorization/policyExemptions",
            "policy_exemptions",
            credentials,
            {
                "display_name": "properties.displayName",
                "policy_assignment_id": "properties.policyAssignmentId",
                "exemption_category": "properties.exemptionCategory",
                "expires_on": "properties.expiresOn",
                "description": "properties.description",
            },
            query,
        )
        return {"policy_exemptions": exemptions}

    def _policy_states_path(self, params: dict) -> str:
        sub = _seg(params, "subscription_id")
        rg = _seg(params, "resource_group", required=False)
        return _scoped(sub, rg, "Microsoft.PolicyInsights/policyStates/latest")

    def _trigger_policy_evaluation(self, params: dict, credentials: dict) -> dict:
        path = self._policy_states_path(params) + "/triggerEvaluation"
        self._arm("POST", path, "policy_insights", credentials)
        return {
            "status": "accepted",
            "message": "Compliance scan started; results update within minutes",
        }

    def _summarize_policy_states(self, params: dict, credentials: dict) -> dict:
        path = self._policy_states_path(params) + "/summarize"
        query = {"$filter": params["filter"]} if params.get("filter") else None
        data = self._arm("POST", path, "policy_insights", credentials, query)
        summary = (data.get("value") or [{}])[0]
        results = summary.get("results") or {}
        return {
            "summary": {
                "non_compliant_resources": results.get("nonCompliantResources"),
                "non_compliant_policies": results.get("nonCompliantPolicies"),
                "assignments": [
                    {
                        "policy_assignment_id": a.get("policyAssignmentId"),
                        "policy_set_definition_id": a.get("policySetDefinitionId"),
                        "non_compliant_resources": _pick(
                            a, "results.nonCompliantResources"
                        ),
                        "non_compliant_policies": _pick(
                            a, "results.nonCompliantPolicies"
                        ),
                    }
                    for a in summary.get("policyAssignments") or []
                ],
            }
        }

    def _list_mg_subscriptions(self, params: dict, credentials: dict) -> dict:
        group = _seg(params, "group_id")
        data = self._arm(
            "GET",
            f"/providers/Microsoft.Management/managementGroups/{group}/subscriptions",
            "management_groups",
            credentials,
        )
        subscriptions = []
        for s in data.get("value", []):
            props = s.get("properties") or {}
            subscriptions.append(
                {
                    "subscription_id": s.get("name"),
                    "display_name": props.get("displayName"),
                    "state": props.get("state"),
                    "tenant_id": props.get("tenant"),
                    "parent_id": _pick(props, "parent.id"),
                }
            )
        return {"subscriptions": subscriptions}

    _IDENTITY_PATH = "Microsoft.ManagedIdentity/userAssignedIdentities"
    _IDENTITY_FIELDS = {
        "principal_id": "properties.principalId",
        "client_id": "properties.clientId",
        "tenant_id": "properties.tenantId",
    }
    _FEDERATED_FIELDS = {
        "issuer": "properties.issuer",
        "subject": "properties.subject",
        "audiences": "properties.audiences",
    }

    def _identity_path(self, params: dict) -> str:
        return self._named(params, self._IDENTITY_PATH, "identity_name")

    def _list_identities(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._IDENTITY_PATH)
        identities = self._arm_list(
            path, "managed_identity", credentials, self._IDENTITY_FIELDS
        )
        return {"identities": identities}

    def _get_identity(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._identity_path(params), "managed_identity", credentials
        )
        return {"identity": _shape(data, self._IDENTITY_FIELDS)}

    def _create_identity(self, params: dict, credentials: dict) -> dict:
        path = self._identity_path(params)
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        body = {"location": params["location"]}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "managed_identity", credentials, body=body)
        return {"identity": _shape(data, self._IDENTITY_FIELDS)}

    def _delete_identity(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE", self._identity_path(params), "managed_identity", credentials
        )
        return {"status": "deleted", "identity_name": params["identity_name"]}

    def _list_federated_credentials(self, params: dict, credentials: dict) -> dict:
        path = self._identity_path(params) + "/federatedIdentityCredentials"
        creds = self._arm_list(
            path, "managed_identity", credentials, self._FEDERATED_FIELDS
        )
        return {"federated_credentials": creds}

    def _federated_path(self, params: dict) -> str:
        return (
            self._identity_path(params)
            + f"/federatedIdentityCredentials/{_seg(params, 'credential_name')}"
        )

    def _create_federated_credential(self, params: dict, credentials: dict) -> dict:
        path = self._federated_path(params)
        issuer = params.get("issuer")
        subject = params.get("subject")
        if not issuer or not str(issuer).startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "issuer must be an https URL")
        if not subject:
            raise ExecutionError(BAD_REQUEST, "subject is required")
        audiences = params.get("audiences") or ["api://AzureADTokenExchange"]
        body = {
            "properties": {
                "issuer": issuer,
                "subject": subject,
                "audiences": [str(a) for a in audiences],
            }
        }
        data = self._arm("PUT", path, "managed_identity", credentials, body=body)
        return {"federated_credential": _shape(data, self._FEDERATED_FIELDS)}

    def _delete_federated_credential(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE", self._federated_path(params), "managed_identity", credentials
        )
        return {"status": "deleted", "credential_name": params["credential_name"]}

    # --- Compute (create, run commands, galleries, placement) ---

    _OS_DISK_TYPES = ("Standard_LRS", "StandardSSD_LRS", "Premium_LRS")

    def _create_virtual_machine(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VM_PATH, "vm_name")
        for key in ("location", "vm_size", "admin_username"):
            if not params.get(key):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
        nic = _arm_id(params, "network_interface_id")
        if params.get("image_id"):
            image = {"id": _arm_id(params, "image_id")}
        else:
            missing = [
                k
                for k in ("image_publisher", "image_offer", "image_sku")
                if not params.get(k)
            ]
            if missing:
                raise ExecutionError(
                    BAD_REQUEST, "provide image_id or image_publisher, offer and sku"
                )
            image = {
                "publisher": params["image_publisher"],
                "offer": params["image_offer"],
                "sku": params["image_sku"],
                "version": params.get("image_version") or "latest",
            }
        disk_type = params.get("os_disk_type", "StandardSSD_LRS")
        if disk_type not in self._OS_DISK_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"os_disk_type must be one of {', '.join(self._OS_DISK_TYPES)}",
            )
        user = params["admin_username"]
        os_profile = {
            "computerName": params.get("computer_name") or params["vm_name"][:15],
            "adminUsername": user,
        }
        if params.get("ssh_public_key"):
            os_profile["linuxConfiguration"] = {
                "disablePasswordAuthentication": True,
                "ssh": {
                    "publicKeys": [
                        {
                            "path": f"/home/{user}/.ssh/authorized_keys",
                            "keyData": params["ssh_public_key"],
                        }
                    ]
                },
            }
        elif params.get("admin_password"):
            os_profile["adminPassword"] = params["admin_password"]
        else:
            raise ExecutionError(
                BAD_REQUEST, "provide ssh_public_key or admin_password"
            )
        body = {
            "location": params["location"],
            "properties": {
                "hardwareProfile": {"vmSize": params["vm_size"]},
                "storageProfile": {
                    "imageReference": image,
                    "osDisk": {
                        "createOption": "FromImage",
                        "deleteOption": "Delete",
                        "managedDisk": {"storageAccountType": disk_type},
                    },
                },
                "osProfile": os_profile,
                "networkProfile": {
                    "networkInterfaces": [{"id": nic, "properties": {"primary": True}}]
                },
            },
        }
        if params.get("os_disk_size_gb") is not None:
            body["properties"]["storageProfile"]["osDisk"]["diskSizeGB"] = int(
                params["os_disk_size_gb"]
            )
        if params.get("zone"):
            body["zones"] = [str(params["zone"])]
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "virtual_machines", credentials, body=body)
        # osProfile.adminPassword: not in _VM_FIELDS, so the shaped output omits it.
        return {"virtual_machine": _shape(data, self._VM_FIELDS)}

    def _vm_post(self, params: dict, credentials: dict, action: str, body=None):
        path = self._named(params, self._VM_PATH, "vm_name") + f"/{action}"
        self._arm("POST", path, "virtual_machines", credentials, body=body)
        return {
            "status": "accepted",
            "message": f"{action} accepted for VM {params['vm_name']}",
        }

    def _generalize_virtual_machine(self, params: dict, credentials: dict) -> dict:
        return self._vm_post(params, credentials, "generalize")

    def _reimage_virtual_machine(self, params: dict, credentials: dict) -> dict:
        body = {"tempDisk": True} if params.get("temp_disk") else None
        return self._vm_post(params, credentials, "reimage", body)

    def _reapply_virtual_machine(self, params: dict, credentials: dict) -> dict:
        return self._vm_post(params, credentials, "reapply")

    _RUN_COMMAND_FIELDS = {
        "command_id": "properties.source.commandId",
        "execution_state": "properties.instanceView.executionState",
        "exit_code": "properties.instanceView.exitCode",
        "output": "properties.instanceView.output",
        "error": "properties.instanceView.error",
        "start_time": "properties.instanceView.startTime",
        "end_time": "properties.instanceView.endTime",
        "timeout_in_seconds": "properties.timeoutInSeconds",
    }

    def _run_command_path(self, params: dict) -> str:
        return (
            self._named(params, self._VM_PATH, "vm_name")
            + f"/runCommands/{_seg(params, 'command_name')}"
        )

    def _list_run_commands(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VM_PATH, "vm_name") + "/runCommands"
        commands = self._arm_list(
            path, "virtual_machines", credentials, self._RUN_COMMAND_FIELDS
        )
        return {"run_commands": commands}

    def _create_run_command(self, params: dict, credentials: dict) -> dict:
        path = self._run_command_path(params)
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        script = params.get("script")
        command_id = params.get("command_id")
        if bool(script) == bool(command_id):
            raise ExecutionError(
                BAD_REQUEST, "provide exactly one of script or command_id"
            )
        source = {"script": script} if script else {"commandId": command_id}
        props = {"source": source, "asyncExecution": True}
        script_params = params.get("parameters")
        if script_params is not None:
            if not isinstance(script_params, dict):
                raise ExecutionError(BAD_REQUEST, "parameters must be an object")
            props["parameters"] = [
                {"name": k, "value": str(v)} for k, v in script_params.items()
            ]
        timeout = params.get("timeout_in_seconds")
        if timeout is not None:
            if not isinstance(timeout, int) or not 1 <= timeout <= 5400:
                raise ExecutionError(
                    BAD_REQUEST, "timeout_in_seconds must be between 1 and 5400"
                )
            props["timeoutInSeconds"] = timeout
        if params.get("run_as_user"):
            props["runAsUser"] = params["run_as_user"]
        body = {"location": params["location"], "properties": props}
        data = self._arm("PUT", path, "virtual_machines", credentials, body=body)
        return {
            "run_command": _shape(
                data or {"name": params["command_name"]}, self._RUN_COMMAND_FIELDS
            )
        }

    def _get_run_command(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._run_command_path(params),
            "virtual_machines",
            credentials,
            {"$expand": "instanceView"},
        )
        return {"run_command": _shape(data, self._RUN_COMMAND_FIELDS)}

    def _delete_run_command(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE", self._run_command_path(params), "virtual_machines", credentials
        )
        return {"status": "accepted", "command_name": params["command_name"]}

    def _reimage_vm_scale_set(self, params: dict, credentials: dict) -> dict:
        return self._vmss_action(params, credentials, "reimage")

    def _vmss_instances_action(
        self, params: dict, credentials: dict, action: str
    ) -> dict:
        ids = params.get("instance_ids")
        if not isinstance(ids, list) or not ids:
            raise ExecutionError(BAD_REQUEST, "instance_ids must be a non-empty list")
        return self._vmss_action(params, credentials, action)

    def _delete_vmss_instances(self, params: dict, credentials: dict) -> dict:
        return self._vmss_instances_action(params, credentials, "delete")

    def _upgrade_vmss_instances(self, params: dict, credentials: dict) -> dict:
        return self._vmss_instances_action(params, credentials, "manualupgrade")

    _DISK_SKUS = (
        "Standard_LRS",
        "StandardSSD_LRS",
        "Premium_LRS",
        "PremiumV2_LRS",
        "UltraSSD_LRS",
        "StandardSSD_ZRS",
        "Premium_ZRS",
    )

    def _create_disk(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Compute/disks", "disk_name")
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        sku = params.get("sku", "StandardSSD_LRS")
        if sku not in self._DISK_SKUS:
            raise ExecutionError(BAD_REQUEST, "unsupported disk sku")
        props = {}
        if params.get("source_resource_id"):
            props["creationData"] = {
                "createOption": "Copy",
                "sourceResourceId": _arm_id(params, "source_resource_id"),
            }
        else:
            size = params.get("disk_size_gb")
            if not isinstance(size, int) or isinstance(size, bool) or size < 1:
                raise ExecutionError(
                    BAD_REQUEST, "disk_size_gb is required for an empty disk"
                )
            props["creationData"] = {"createOption": "Empty"}
        if params.get("disk_size_gb") is not None:
            props["diskSizeGB"] = int(params["disk_size_gb"])
        body = {
            "location": params["location"],
            "sku": {"name": sku},
            "properties": props,
        }
        if params.get("zone"):
            body["zones"] = [str(params["zone"])]
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "compute_disks", credentials, body=body)
        if not data:
            return {"status": "accepted", "disk_name": params["disk_name"]}
        return {"disk": _shape(data, self._DISK_FIELDS)}

    _GALLERY_PATH = "Microsoft.Compute/galleries"

    def _list_galleries(self, params: dict, credentials: dict) -> dict:
        galleries = self._arm_list(
            self._collection(params, self._GALLERY_PATH),
            "galleries",
            credentials,
            {
                "description": "properties.description",
                "unique_name": "properties.identifier.uniqueName",
            },
        )
        return {"galleries": galleries}

    def _list_gallery_images(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._GALLERY_PATH, "gallery_name") + "/images"
        images = self._arm_list(
            path,
            "galleries",
            credentials,
            {
                "os_type": "properties.osType",
                "os_state": "properties.osState",
                "hyper_v_generation": "properties.hyperVGeneration",
                "publisher": "properties.identifier.publisher",
                "offer": "properties.identifier.offer",
                "sku": "properties.identifier.sku",
                "description": "properties.description",
            },
        )
        return {"images": images}

    def _list_gallery_image_versions(self, params: dict, credentials: dict) -> dict:
        path = (
            self._named(params, self._GALLERY_PATH, "gallery_name")
            + f"/images/{_seg(params, 'image_name')}/versions"
        )
        data = self._arm("GET", path, "galleries", credentials)
        versions = []
        for v in data.get("value", []):
            item = _shape(
                v,
                {
                    "published_date": "properties.publishingProfile.publishedDate",
                    "end_of_life_date": "properties.publishingProfile.endOfLifeDate",
                    "exclude_from_latest": (
                        "properties.publishingProfile.excludeFromLatest"
                    ),
                    "os_disk_size_gb": "properties.storageProfile.osDiskImage.sizeInGB",
                },
            )
            item["target_regions"] = [
                r.get("name")
                for r in _pick(v, "properties.publishingProfile.targetRegions") or []
            ]
            versions.append(item)
        return {"versions": versions}

    def _list_host_groups(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Compute/hostGroups")
        data = self._arm("GET", path, "virtual_machines", credentials)
        groups = []
        for g in data.get("value", []):
            item = _shape(
                g,
                {
                    "fault_domain_count": "properties.platformFaultDomainCount",
                    "automatic_placement": ("properties.supportAutomaticPlacement"),
                    "zones": "zones",
                },
            )
            item["host_ids"] = [h.get("id") for h in _pick(g, "properties.hosts") or []]
            groups.append(item)
        return {"host_groups": groups}

    def _list_proximity_groups(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Compute/proximityPlacementGroups")
        data = self._arm("GET", path, "virtual_machines", credentials)
        groups = []
        for g in data.get("value", []):
            item = _shape(g, {"group_type": "properties.proximityPlacementGroupType"})
            for key, prop in (
                ("virtual_machine_ids", "virtualMachines"),
                ("scale_set_ids", "virtualMachineScaleSets"),
                ("availability_set_ids", "availabilitySets"),
            ):
                item[key] = [x.get("id") for x in _pick(g, f"properties.{prop}") or []]
            groups.append(item)
        return {"proximity_placement_groups": groups}

    def _list_ssh_public_keys(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Compute/sshPublicKeys")
        keys = self._arm_list(
            path,
            "virtual_machines",
            credentials,
            {"public_key": "properties.publicKey"},
        )
        return {"ssh_public_keys": keys}

    # --- Network (writes, gateways, private DNS) ---

    def _require_absent(self, path: str, api: str, credentials: dict, what: str):
        try:
            self._arm("GET", path, api, credentials)
        except ExecutionError as e:
            if e.code == NOT_FOUND:
                return
            raise
        raise ExecutionError(BAD_REQUEST, f"{what} already exists")

    @staticmethod
    def _ref(params: dict, key: str) -> Optional[dict]:
        return {"id": _arm_id(params, key)} if params.get(key) else None

    def _create_virtual_network(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VNET_PATH, "vnet_name")
        prefixes = params.get("address_prefixes")
        if not isinstance(prefixes, list) or not prefixes:
            raise ExecutionError(
                BAD_REQUEST, "address_prefixes must be a non-empty list"
            )
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        self._require_absent(path, "network", credentials, "virtual network")
        props = {"addressSpace": {"addressPrefixes": [str(p) for p in prefixes]}}
        if params.get("dns_servers"):
            props["dhcpOptions"] = {
                "dnsServers": [str(s) for s in params["dns_servers"]]
            }
        body = {"location": params["location"], "properties": props}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "network", credentials, body=body)
        return {"virtual_network": self._shape_vnet(data, detail=True)}

    def _delete_virtual_network(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VNET_PATH, "vnet_name")
        self._arm("DELETE", path, "network", credentials)
        return {"status": "accepted", "vnet_name": params["vnet_name"]}

    def _subnet_path(self, params: dict) -> str:
        return (
            self._named(params, self._VNET_PATH, "vnet_name")
            + f"/subnets/{_seg(params, 'subnet_name')}"
        )

    def _get_subnet(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._subnet_path(params), "network", credentials)
        subnet = self._shape_subnet(data)
        props = data.get("properties") or {}
        subnet["service_endpoints"] = [
            s.get("service") for s in props.get("serviceEndpoints") or []
        ]
        subnet["delegations"] = [
            _pick(d, "properties.serviceName") for d in props.get("delegations") or []
        ]
        subnet["ip_configuration_count"] = len(props.get("ipConfigurations") or [])
        subnet["private_endpoint_network_policies"] = props.get(
            "privateEndpointNetworkPolicies"
        )
        return {"subnet": subnet}

    def _create_subnet(self, params: dict, credentials: dict) -> dict:
        path = self._subnet_path(params)
        if not params.get("address_prefix"):
            raise ExecutionError(BAD_REQUEST, "address_prefix is required")
        props = {"addressPrefix": params["address_prefix"]}
        for key, field in (
            ("network_security_group_id", "networkSecurityGroup"),
            ("route_table_id", "routeTable"),
            ("nat_gateway_id", "natGateway"),
        ):
            ref = self._ref(params, key)
            if ref:
                props[field] = ref
        if params.get("service_endpoints"):
            props["serviceEndpoints"] = [
                {"service": str(s)} for s in params["service_endpoints"]
            ]
        if params.get("delegation"):
            props["delegations"] = [
                {
                    "name": "delegation",
                    "properties": {"serviceName": params["delegation"]},
                }
            ]
        if params.get("private_endpoint_network_policies"):
            props["privateEndpointNetworkPolicies"] = params[
                "private_endpoint_network_policies"
            ]
        try:
            current = self._arm("GET", path, "network", credentials)
        except ExecutionError as e:
            if e.code != NOT_FOUND:
                raise
            current = {}
        merged = {**(current.get("properties") or {}), **props}
        merged.pop("addressPrefixes", None)
        data = self._arm(
            "PUT", path, "network", credentials, body={"properties": merged}
        )
        return {"subnet": self._shape_subnet(data)}

    def _delete_subnet(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._subnet_path(params), "network", credentials)
        return {"status": "accepted", "subnet_name": params["subnet_name"]}

    _PEERING_FIELDS = {
        "remote_virtual_network_id": "properties.remoteVirtualNetwork.id",
        "peering_state": "properties.peeringState",
        "peering_sync_level": "properties.peeringSyncLevel",
        "allow_virtual_network_access": "properties.allowVirtualNetworkAccess",
        "allow_forwarded_traffic": "properties.allowForwardedTraffic",
        "allow_gateway_transit": "properties.allowGatewayTransit",
        "use_remote_gateways": "properties.useRemoteGateways",
    }

    def _list_vnet_peerings(self, params: dict, credentials: dict) -> dict:
        path = (
            self._named(params, self._VNET_PATH, "vnet_name")
            + "/virtualNetworkPeerings"
        )
        peerings = self._arm_list(path, "network", credentials, self._PEERING_FIELDS)
        return {"peerings": peerings}

    def _peering_path(self, params: dict) -> str:
        return (
            self._named(params, self._VNET_PATH, "vnet_name")
            + f"/virtualNetworkPeerings/{_seg(params, 'peering_name')}"
        )

    def _create_vnet_peering(self, params: dict, credentials: dict) -> dict:
        path = self._peering_path(params)
        remote = _arm_id(params, "remote_vnet_id")
        props = {
            "remoteVirtualNetwork": {"id": remote},
            "allowVirtualNetworkAccess": bool(
                params.get("allow_virtual_network_access", True)
            ),
            "allowForwardedTraffic": bool(params.get("allow_forwarded_traffic", False)),
            "allowGatewayTransit": bool(params.get("allow_gateway_transit", False)),
            "useRemoteGateways": bool(params.get("use_remote_gateways", False)),
        }
        data = self._arm(
            "PUT", path, "network", credentials, body={"properties": props}
        )
        return {"peering": _shape(data, self._PEERING_FIELDS)}

    def _delete_vnet_peering(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._peering_path(params), "network", credentials)
        return {"status": "accepted", "peering_name": params["peering_name"]}

    _PUBLIC_IP_PATH = "Microsoft.Network/publicIPAddresses"
    _PUBLIC_IP_FIELDS = {
        "ip_address": "properties.ipAddress",
        "allocation_method": "properties.publicIPAllocationMethod",
        "ip_version": "properties.publicIPAddressVersion",
        "sku": "sku.name",
        "fqdn": "properties.dnsSettings.fqdn",
        "zones": "zones",
    }

    def _create_public_ip(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._PUBLIC_IP_PATH, "ip_name")
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        version = params.get("ip_version", "IPv4")
        if version not in ("IPv4", "IPv6"):
            raise ExecutionError(BAD_REQUEST, "ip_version must be IPv4 or IPv6")
        props = {
            "publicIPAllocationMethod": "Static",
            "publicIPAddressVersion": version,
        }
        if params.get("dns_label"):
            props["dnsSettings"] = {"domainNameLabel": params["dns_label"]}
        body = {
            "location": params["location"],
            "sku": {"name": "Standard", "tier": params.get("tier", "Regional")},
            "properties": props,
        }
        if params.get("zones"):
            body["zones"] = [str(z) for z in params["zones"]]
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "network", credentials, body=body)
        return {"public_ip": _shape(data, self._PUBLIC_IP_FIELDS)}

    def _delete_public_ip(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._PUBLIC_IP_PATH, "ip_name")
        self._arm("DELETE", path, "network", credentials)
        return {"status": "accepted", "ip_name": params["ip_name"]}

    _NIC_PATH = "Microsoft.Network/networkInterfaces"

    @staticmethod
    def _shape_nic(n: dict) -> dict:
        item = _shape(
            n,
            {
                "mac_address": "properties.macAddress",
                "virtual_machine_id": "properties.virtualMachine.id",
                "network_security_group_id": "properties.networkSecurityGroup.id",
                "accelerated_networking": "properties.enableAcceleratedNetworking",
            },
        )
        configs = _pick(n, "properties.ipConfigurations") or []
        item["private_ip_addresses"] = [
            _pick(c, "properties.privateIPAddress") for c in configs
        ]
        item["subnet_ids"] = [_pick(c, "properties.subnet.id") for c in configs]
        item["public_ip_ids"] = [
            _pick(c, "properties.publicIPAddress.id")
            for c in configs
            if _pick(c, "properties.publicIPAddress.id")
        ]
        return item

    def _get_network_interface(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._NIC_PATH, "nic_name")
        data = self._arm("GET", path, "network", credentials)
        return {"network_interface": self._shape_nic(data)}

    def _create_network_interface(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._NIC_PATH, "nic_name")
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        ip_props = {"subnet": {"id": _arm_id(params, "subnet_id")}}
        if params.get("private_ip_address"):
            try:
                ip = ipaddress.ip_address(str(params["private_ip_address"]))
            except ValueError as e:
                raise ExecutionError(
                    BAD_REQUEST, "private_ip_address is invalid"
                ) from e
            ip_props["privateIPAllocationMethod"] = "Static"
            ip_props["privateIPAddress"] = str(ip)
        else:
            ip_props["privateIPAllocationMethod"] = "Dynamic"
        public_ip = self._ref(params, "public_ip_id")
        if public_ip:
            ip_props["publicIPAddress"] = public_ip
        props = {
            "ipConfigurations": [{"name": "ipconfig1", "properties": ip_props}],
            "enableAcceleratedNetworking": bool(
                params.get("accelerated_networking", False)
            ),
        }
        nsg = self._ref(params, "network_security_group_id")
        if nsg:
            props["networkSecurityGroup"] = nsg
        body = {"location": params["location"], "properties": props}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "network", credentials, body=body)
        return {"network_interface": self._shape_nic(data)}

    def _delete_network_interface(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._NIC_PATH, "nic_name")
        self._arm("DELETE", path, "network", credentials)
        return {"status": "accepted", "nic_name": params["nic_name"]}

    def _create_nsg(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._NSG_PATH, "nsg_name")
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        self._require_absent(path, "network", credentials, "network security group")
        body = {"location": params["location"]}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "network", credentials, body=body)
        return {"network_security_group": _shape(data)}

    def _delete_nsg(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._NSG_PATH, "nsg_name")
        self._arm("DELETE", path, "network", credentials)
        return {"status": "accepted", "nsg_name": params["nsg_name"]}

    _ROUTE_TABLE_PATH = "Microsoft.Network/routeTables"
    _NEXT_HOP_TYPES = (
        "VirtualNetworkGateway",
        "VnetLocal",
        "Internet",
        "VirtualAppliance",
        "None",
    )

    def _create_route_table(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._ROUTE_TABLE_PATH, "route_table_name")
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        self._require_absent(path, "network", credentials, "route table")
        body = {
            "location": params["location"],
            "properties": {
                "disableBgpRoutePropagation": bool(
                    params.get("disable_bgp_route_propagation", False)
                )
            },
        }
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "network", credentials, body=body)
        return {"route_table": _shape(data)}

    def _delete_route_table(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._ROUTE_TABLE_PATH, "route_table_name")
        self._arm("DELETE", path, "network", credentials)
        return {"status": "accepted", "route_table_name": params["route_table_name"]}

    def _route_path(self, params: dict) -> str:
        return (
            self._named(params, self._ROUTE_TABLE_PATH, "route_table_name")
            + f"/routes/{_seg(params, 'route_name')}"
        )

    def _create_route(self, params: dict, credentials: dict) -> dict:
        path = self._route_path(params)
        hop = params.get("next_hop_type")
        if hop not in self._NEXT_HOP_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"next_hop_type must be one of {', '.join(self._NEXT_HOP_TYPES)}",
            )
        if not params.get("address_prefix"):
            raise ExecutionError(BAD_REQUEST, "address_prefix is required")
        props = {"addressPrefix": params["address_prefix"], "nextHopType": hop}
        if hop == "VirtualAppliance":
            if not params.get("next_hop_ip_address"):
                raise ExecutionError(
                    BAD_REQUEST, "next_hop_ip_address is required for VirtualAppliance"
                )
            props["nextHopIpAddress"] = params["next_hop_ip_address"]
        data = self._arm(
            "PUT", path, "network", credentials, body={"properties": props}
        )
        return {
            "route": {
                "id": data.get("id"),
                "name": data.get("name"),
                "address_prefix": _pick(data, "properties.addressPrefix"),
                "next_hop_type": _pick(data, "properties.nextHopType"),
                "next_hop_ip_address": _pick(data, "properties.nextHopIpAddress"),
                "provisioning_state": _pick(data, "properties.provisioningState"),
            }
        }

    def _delete_route(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._route_path(params), "network", credentials)
        return {"status": "accepted", "route_name": params["route_name"]}

    def _get_load_balancer(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Network/loadBalancers", "lb_name")
        data = self._arm("GET", path, "network", credentials)
        lb = _shape(data, {"sku": "sku.name", "tier": "sku.tier"})
        props = data.get("properties") or {}
        lb["frontend_ip_configurations"] = [
            {
                "name": f.get("name"),
                "private_ip_address": _pick(f, "properties.privateIPAddress"),
                "public_ip_id": _pick(f, "properties.publicIPAddress.id"),
                "subnet_id": _pick(f, "properties.subnet.id"),
            }
            for f in props.get("frontendIPConfigurations") or []
        ]
        lb["backend_pools"] = [
            {
                "name": b.get("name"),
                "member_count": len(
                    _pick(b, "properties.backendIPConfigurations")
                    or _pick(b, "properties.loadBalancerBackendAddresses")
                    or []
                ),
            }
            for b in props.get("backendAddressPools") or []
        ]
        lb["rules"] = [
            {
                "name": r.get("name"),
                "protocol": _pick(r, "properties.protocol"),
                "frontend_port": _pick(r, "properties.frontendPort"),
                "backend_port": _pick(r, "properties.backendPort"),
                "probe_id": _pick(r, "properties.probe.id"),
            }
            for r in props.get("loadBalancingRules") or []
        ]
        lb["probes"] = [
            {
                "name": p.get("name"),
                "protocol": _pick(p, "properties.protocol"),
                "port": _pick(p, "properties.port"),
                "request_path": _pick(p, "properties.requestPath"),
            }
            for p in props.get("probes") or []
        ]
        return {"load_balancer": lb}

    def _list_private_endpoints(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/privateEndpoints")
        data = self._arm("GET", path, "network", credentials)
        endpoints = []
        for e in data.get("value", []):
            item = _shape(e, {"subnet_id": "properties.subnet.id"})
            conns = (_pick(e, "properties.privateLinkServiceConnections") or []) + (
                _pick(e, "properties.manualPrivateLinkServiceConnections") or []
            )
            item["connections"] = [
                {
                    "name": c.get("name"),
                    "target_id": _pick(c, "properties.privateLinkServiceId"),
                    "group_ids": _pick(c, "properties.groupIds") or [],
                    "status": _pick(
                        c, "properties.privateLinkServiceConnectionState.status"
                    ),
                }
                for c in conns
            ]
            item["fqdns"] = [
                d.get("fqdn") for d in _pick(e, "properties.customDnsConfigs") or []
            ]
            endpoints.append(item)
        return {"private_endpoints": endpoints}

    _APP_GATEWAY_PATH = "Microsoft.Network/applicationGateways"

    def _list_app_gateways(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._APP_GATEWAY_PATH)
        data = self._arm("GET", path, "network", credentials)
        gateways = []
        for g in data.get("value", []):
            item = _shape(
                g,
                {
                    "sku": "properties.sku.name",
                    "tier": "properties.sku.tier",
                    "capacity": "properties.sku.capacity",
                    "operational_state": "properties.operationalState",
                    "waf_enabled": (
                        "properties.webApplicationFirewallConfiguration.enabled"
                    ),
                    "firewall_policy_id": "properties.firewallPolicy.id",
                },
            )
            for key, prop in (
                ("listeners", "httpListeners"),
                ("backend_pools", "backendAddressPools"),
                ("rules", "requestRoutingRules"),
            ):
                item[key] = [
                    x.get("name") for x in _pick(g, f"properties.{prop}") or []
                ]
            gateways.append(item)
        return {"application_gateways": gateways}

    def _app_gateway_action(self, params: dict, credentials: dict, action: str) -> dict:
        path = (
            self._named(params, self._APP_GATEWAY_PATH, "gateway_name") + f"/{action}"
        )
        self._arm("POST", path, "network", credentials)
        return {
            "status": "accepted",
            "message": f"{action} accepted for gateway {params['gateway_name']}",
        }

    def _start_app_gateway(self, params: dict, credentials: dict) -> dict:
        return self._app_gateway_action(params, credentials, "start")

    def _stop_app_gateway(self, params: dict, credentials: dict) -> dict:
        return self._app_gateway_action(params, credentials, "stop")

    def _list_firewalls(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/azureFirewalls")
        data = self._arm("GET", path, "network", credentials)
        firewalls = []
        for f in data.get("value", []):
            item = _shape(
                f,
                {
                    "sku": "properties.sku.name",
                    "tier": "properties.sku.tier",
                    "threat_intel_mode": "properties.threatIntelMode",
                    "firewall_policy_id": "properties.firewallPolicy.id",
                    "zones": "zones",
                },
            )
            configs = _pick(f, "properties.ipConfigurations") or []
            item["private_ip_addresses"] = [
                _pick(c, "properties.privateIPAddress") for c in configs
            ]
            item["public_ip_ids"] = [
                _pick(c, "properties.publicIPAddress.id") for c in configs
            ]
            firewalls.append(item)
        return {"firewalls": firewalls}

    def _list_nat_gateways(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/natGateways")
        data = self._arm("GET", path, "network", credentials)
        gateways = []
        for g in data.get("value", []):
            item = _shape(
                g,
                {
                    "sku": "sku.name",
                    "idle_timeout_minutes": "properties.idleTimeoutInMinutes",
                    "zones": "zones",
                },
            )
            item["public_ip_ids"] = [
                p.get("id") for p in _pick(g, "properties.publicIpAddresses") or []
            ]
            item["subnet_ids"] = [
                s.get("id") for s in _pick(g, "properties.subnets") or []
            ]
            gateways.append(item)
        return {"nat_gateways": gateways}

    def _list_bastion_hosts(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/bastionHosts")
        hosts = self._arm_list(
            path,
            "network",
            credentials,
            {"sku": "sku.name", "dns_name": "properties.dnsName"},
        )
        return {"bastion_hosts": hosts}

    def _list_network_watchers(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Network/networkWatchers")
        return {"network_watchers": self._arm_list(path, "network", credentials)}

    _DNS_ZONE_FIELDS = {
        "zone_type": "properties.zoneType",
        "number_of_record_sets": "properties.numberOfRecordSets",
        "max_number_of_record_sets": "properties.maxNumberOfRecordSets",
        "name_servers": "properties.nameServers",
    }

    def _get_dns_zone(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._dns_zone_path(params), "dns", credentials)
        return {"dns_zone": _shape(data, self._DNS_ZONE_FIELDS)}

    def _create_global_zone(
        self, path: str, api: str, params: dict, credentials: dict, props=None
    ) -> dict:
        body = {"location": "global"}
        if props:
            body["properties"] = props
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        return self._do_request(
            "PUT",
            path,
            credentials,
            params={"api-version": API_VERSIONS[api]},
            json=body,
            headers={"If-None-Match": "*"},
        )

    def _create_dns_zone(self, params: dict, credentials: dict) -> dict:
        data = self._create_global_zone(
            self._dns_zone_path(params),
            "dns",
            params,
            credentials,
            {"zoneType": "Public"},
        )
        return {"dns_zone": _shape(data, self._DNS_ZONE_FIELDS)}

    def _delete_dns_zone(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._dns_zone_path(params), "dns", credentials)
        return {"status": "accepted", "zone_name": params["zone_name"]}

    _PRIVATE_DNS_PATH = "Microsoft.Network/privateDnsZones"
    _PRIVATE_DNS_KEYS = {
        "aRecords": "ARecords",
        "aaaaRecords": "AAAARecords",
        "cnameRecord": "CNAMERecord",
        "mxRecords": "MXRecords",
        "txtRecords": "TXTRecords",
        "ptrRecords": "PTRRecords",
        "srvRecords": "SRVRecords",
        "ttl": "TTL",
    }

    def _private_zone_path(self, params: dict) -> str:
        return self._named(params, self._PRIVATE_DNS_PATH, "zone_name")

    def _create_private_dns_zone(self, params: dict, credentials: dict) -> dict:
        data = self._create_global_zone(
            self._private_zone_path(params), "private_dns", params, credentials
        )
        if not data:
            return {"status": "accepted", "zone_name": params["zone_name"]}
        return {
            "private_dns_zone": _shape(
                data, {"number_of_record_sets": "properties.numberOfRecordSets"}
            )
        }

    def _delete_private_dns_zone(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._private_zone_path(params), "private_dns", credentials)
        return {"status": "accepted", "zone_name": params["zone_name"]}

    def _shape_private_record_set(self, r: dict) -> dict:
        props = {
            self._PRIVATE_DNS_KEYS.get(k, k): v
            for k, v in (r.get("properties") or {}).items()
        }
        return self._shape_record_set({**r, "properties": props})

    def _list_private_record_sets(self, params: dict, credentials: dict) -> dict:
        path = self._private_zone_path(params)
        record_type = params.get("record_type")
        if record_type:
            if record_type not in self._DNS_WRITABLE_TYPES + ("SOA",):
                raise ExecutionError(BAD_REQUEST, "unsupported record_type")
            path += f"/{record_type}"
        else:
            path += "/ALL"
        query = {"$top": min(int(params["top"]), 1000)} if params.get("top") else None
        data = self._arm("GET", path, "private_dns", credentials, query)
        return {
            "record_sets": [
                self._shape_private_record_set(r) for r in data.get("value", [])
            ]
        }

    def _private_record_path(self, params: dict) -> str:
        record_type = params.get("record_type")
        if record_type not in self._DNS_WRITABLE_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"record_type must be one of {', '.join(self._DNS_WRITABLE_TYPES)}",
            )
        return (
            f"{self._private_zone_path(params)}/{record_type}"
            f"/{_seg(params, 'record_name')}"
        )

    def _upsert_private_record_set(self, params: dict, credentials: dict) -> dict:
        path = self._private_record_path(params)
        values = params.get("values")
        if not isinstance(values, list) or not values:
            raise ExecutionError(BAD_REQUEST, "values must be a non-empty list")
        public = self._dns_record_body(params["record_type"], [str(v) for v in values])
        to_private = {v: k for k, v in self._PRIVATE_DNS_KEYS.items()}
        props = {to_private[k]: v for k, v in public.items()}
        props["ttl"] = int(params.get("ttl", 3600))
        data = self._arm(
            "PUT", path, "private_dns", credentials, body={"properties": props}
        )
        return {"record_set": self._shape_private_record_set(data)}

    def _delete_private_record_set(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE", self._private_record_path(params), "private_dns", credentials
        )
        return {"status": "deleted", "record_name": params["record_name"]}

    _VNET_LINK_FIELDS = {
        "virtual_network_id": "properties.virtualNetwork.id",
        "registration_enabled": "properties.registrationEnabled",
        "link_state": "properties.virtualNetworkLinkState",
    }

    def _list_vnet_links(self, params: dict, credentials: dict) -> dict:
        path = self._private_zone_path(params) + "/virtualNetworkLinks"
        links = self._arm_list(path, "private_dns", credentials, self._VNET_LINK_FIELDS)
        return {"virtual_network_links": links}

    def _vnet_link_path(self, params: dict) -> str:
        return (
            self._private_zone_path(params)
            + f"/virtualNetworkLinks/{_seg(params, 'link_name')}"
        )

    def _create_vnet_link(self, params: dict, credentials: dict) -> dict:
        path = self._vnet_link_path(params)
        body = {
            "location": "global",
            "properties": {
                "virtualNetwork": {"id": _arm_id(params, "virtual_network_id")},
                "registrationEnabled": bool(params.get("registration_enabled", False)),
            },
        }
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "private_dns", credentials, body=body)
        if not data:
            return {"status": "accepted", "link_name": params["link_name"]}
        return {"virtual_network_link": _shape(data, self._VNET_LINK_FIELDS)}

    def _delete_vnet_link(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._vnet_link_path(params), "private_dns", credentials)
        return {"status": "accepted", "link_name": params["link_name"]}

    # --- Storage (account update, shares, queues, tables, policies) ---

    _STORAGE_UPDATE_FLAGS = (
        ("https_only", "supportsHttpsTrafficOnly"),
        ("allow_blob_public_access", "allowBlobPublicAccess"),
        ("allow_shared_key_access", "allowSharedKeyAccess"),
    )

    def _update_storage_account(self, params: dict, credentials: dict) -> dict:
        path = self._storage_account_path(params)
        props = {}
        for key, field in self._STORAGE_UPDATE_FLAGS:
            if params.get(key) is not None:
                props[field] = bool(params[key])
        choices = {
            "access_tier": ("accessTier", ("Hot", "Cool", "Cold")),
            "minimum_tls_version": (
                "minimumTlsVersion",
                ("TLS1_0", "TLS1_1", "TLS1_2"),
            ),
            "public_network_access": ("publicNetworkAccess", ("Enabled", "Disabled")),
        }
        for key, (field, allowed) in choices.items():
            if params.get(key) is None:
                continue
            if params[key] not in allowed:
                raise ExecutionError(
                    BAD_REQUEST, f"{key} must be one of {', '.join(allowed)}"
                )
            props[field] = params[key]
        body = {"properties": props} if props else {}
        if params.get("sku"):
            body["sku"] = {"name": params["sku"]}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one setting to change")
        data = self._arm("PATCH", path, "storage_accounts", credentials, body=body)
        return {"storage_account": _shape(data, self._STORAGE_FIELDS)}

    def _share_path(self, params: dict) -> str:
        return (
            self._storage_account_path(params)
            + f"/fileServices/default/shares/{_seg(params, 'share_name')}"
        )

    def _create_file_share(self, params: dict, credentials: dict) -> dict:
        props = {}
        quota = params.get("quota_gb")
        if quota is not None:
            if not isinstance(quota, int) or not 1 <= quota <= 102400:
                raise ExecutionError(BAD_REQUEST, "quota_gb must be 1 to 102400")
            props["shareQuota"] = quota
        tier = params.get("access_tier")
        if tier:
            if tier not in ("TransactionOptimized", "Hot", "Cool", "Premium"):
                raise ExecutionError(BAD_REQUEST, "unsupported access_tier")
            props["accessTier"] = tier
        protocol = params.get("protocol")
        if protocol:
            if protocol not in ("SMB", "NFS"):
                raise ExecutionError(BAD_REQUEST, "protocol must be SMB or NFS")
            props["enabledProtocols"] = protocol
        if params.get("metadata"):
            props["metadata"] = params["metadata"]
        data = self._arm(
            "PUT",
            self._share_path(params),
            "storage_blob",
            credentials,
            body={"properties": props},
        )
        return {
            "file_share": {
                "id": data.get("id"),
                "name": data.get("name"),
                "quota_gb": _pick(data, "properties.shareQuota"),
                "access_tier": _pick(data, "properties.accessTier"),
                "enabled_protocols": _pick(data, "properties.enabledProtocols"),
            }
        }

    def _delete_file_share(self, params: dict, credentials: dict) -> dict:
        query = {"$include": "snapshots"} if params.get("include_snapshots") else None
        self._arm(
            "DELETE", self._share_path(params), "storage_blob", credentials, query
        )
        return {"status": "deleted", "share_name": params["share_name"]}

    def _queue_path(self, params: dict) -> str:
        return (
            self._storage_account_path(params)
            + f"/queueServices/default/queues/{_seg(params, 'queue_name')}"
        )

    def _create_storage_queue(self, params: dict, credentials: dict) -> dict:
        props = {"metadata": params["metadata"]} if params.get("metadata") else {}
        data = self._arm(
            "PUT",
            self._queue_path(params),
            "storage_blob",
            credentials,
            body={"properties": props},
        )
        return {"queue": {"id": data.get("id"), "name": data.get("name")}}

    def _delete_storage_queue(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._queue_path(params), "storage_blob", credentials)
        return {"status": "deleted", "queue_name": params["queue_name"]}

    def _table_path(self, params: dict) -> str:
        name = _seg(params, "table_name")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{2,62}", name):
            raise ExecutionError(
                BAD_REQUEST, "table_name must be 3 to 63 letters or digits"
            )
        return (
            self._storage_account_path(params) + f"/tableServices/default/tables/{name}"
        )

    def _create_storage_table(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "PUT", self._table_path(params), "storage_blob", credentials, body={}
        )
        return {
            "table": {
                "id": data.get("id"),
                "name": data.get("name"),
                "table_name": _pick(data, "properties.tableName"),
            }
        }

    def _delete_storage_table(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._table_path(params), "storage_blob", credentials)
        return {"status": "deleted", "table_name": params["table_name"]}

    @staticmethod
    def _shape_blob_service(data: dict) -> dict:
        props = data.get("properties") or {}
        return {
            "id": data.get("id"),
            "versioning_enabled": props.get("isVersioningEnabled"),
            "change_feed_enabled": _pick(props, "changeFeed.enabled"),
            "blob_soft_delete_enabled": _pick(props, "deleteRetentionPolicy.enabled"),
            "blob_soft_delete_days": _pick(props, "deleteRetentionPolicy.days"),
            "container_soft_delete_enabled": _pick(
                props, "containerDeleteRetentionPolicy.enabled"
            ),
            "container_soft_delete_days": _pick(
                props, "containerDeleteRetentionPolicy.days"
            ),
            "point_in_time_restore_enabled": _pick(props, "restorePolicy.enabled"),
            "cors_rules": len(_pick(props, "cors.corsRules") or []),
        }

    def _blob_service_path(self, params: dict) -> str:
        return self._storage_account_path(params) + "/blobServices/default"

    def _get_blob_service(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._blob_service_path(params), "storage_blob", credentials
        )
        return {"blob_service": self._shape_blob_service(data)}

    @staticmethod
    def _retention(days) -> dict:
        if not isinstance(days, int) or isinstance(days, bool) or not 0 <= days <= 365:
            raise ExecutionError(BAD_REQUEST, "retention days must be 0 to 365")
        return {"enabled": False} if days == 0 else {"enabled": True, "days": days}

    def _update_blob_service(self, params: dict, credentials: dict) -> dict:
        props = {}
        if params.get("blob_soft_delete_days") is not None:
            props["deleteRetentionPolicy"] = self._retention(
                params["blob_soft_delete_days"]
            )
        if params.get("container_soft_delete_days") is not None:
            props["containerDeleteRetentionPolicy"] = self._retention(
                params["container_soft_delete_days"]
            )
        if params.get("versioning_enabled") is not None:
            props["isVersioningEnabled"] = bool(params["versioning_enabled"])
        if params.get("change_feed_enabled") is not None:
            props["changeFeed"] = {"enabled": bool(params["change_feed_enabled"])}
        if not props:
            raise ExecutionError(BAD_REQUEST, "provide at least one setting to change")
        path = self._blob_service_path(params)
        current = self._arm("GET", path, "storage_blob", credentials)
        merged = {**(current.get("properties") or {}), **props}
        data = self._arm(
            "PUT", path, "storage_blob", credentials, body={"properties": merged}
        )
        return {"blob_service": self._shape_blob_service(data)}

    def _lifecycle_path(self, params: dict) -> str:
        return self._storage_account_path(params) + "/managementPolicies/default"

    def _get_lifecycle_policy(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._lifecycle_path(params), "storage_accounts", credentials
        )
        rules = _pick(data, "properties.policy.rules") or []
        return {
            "lifecycle_policy": {
                "last_modified_time": _pick(data, "properties.lastModifiedTime"),
                "rules": [
                    {
                        "name": r.get("name"),
                        "enabled": r.get("enabled"),
                        "type": r.get("type"),
                        "filters": _pick(r, "definition.filters") or {},
                        "actions": _pick(r, "definition.actions") or {},
                    }
                    for r in rules
                ],
            }
        }

    def _delete_lifecycle_policy(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE", self._lifecycle_path(params), "storage_accounts", credentials
        )
        return {"status": "deleted", "account_name": params["account_name"]}

    # --- Key Vault (vault management, keys, crypto, certificates) ---

    _KV_PATH = "Microsoft.KeyVault/vaults"
    _KV_FIELDS = {
        "vault_uri": "properties.vaultUri",
        "sku": "properties.sku.name",
        "tenant_id": "properties.tenantId",
        "soft_delete_retention_days": "properties.softDeleteRetentionInDays",
        "purge_protection_enabled": "properties.enablePurgeProtection",
        "rbac_authorization_enabled": "properties.enableRbacAuthorization",
        "public_network_access": "properties.publicNetworkAccess",
    }
    _KV_PERMISSIONS = {
        "keys": (
            "all",
            "backup",
            "create",
            "decrypt",
            "delete",
            "encrypt",
            "get",
            "getrotationpolicy",
            "import",
            "list",
            "purge",
            "recover",
            "release",
            "restore",
            "rotate",
            "setrotationpolicy",
            "sign",
            "unwrapKey",
            "update",
            "verify",
            "wrapKey",
        ),
        "secrets": (
            "all",
            "backup",
            "delete",
            "get",
            "list",
            "purge",
            "recover",
            "restore",
            "set",
        ),
        "certificates": (
            "all",
            "backup",
            "create",
            "delete",
            "deleteissuers",
            "get",
            "getissuers",
            "import",
            "list",
            "listissuers",
            "managecontacts",
            "manageissuers",
            "purge",
            "recover",
            "restore",
            "setissuers",
            "update",
        ),
    }

    def _kv_vault_path(self, params: dict) -> str:
        return self._named(params, self._KV_PATH, "vault_name")

    def _create_key_vault(self, params: dict, credentials: dict) -> dict:
        path = self._kv_vault_path(params)
        for key in ("location", "tenant_id"):
            if not params.get(key):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
        sku = params.get("sku", "standard")
        if sku not in ("standard", "premium"):
            raise ExecutionError(BAD_REQUEST, "sku must be standard or premium")
        retention = params.get("soft_delete_retention_days", 90)
        if not isinstance(retention, int) or not 7 <= retention <= 90:
            raise ExecutionError(
                BAD_REQUEST, "soft_delete_retention_days must be 7 to 90"
            )
        self._require_absent(path, "key_vault_mgmt", credentials, "key vault")
        props = {
            "tenantId": params["tenant_id"],
            "sku": {"family": "A", "name": sku},
            "enableRbacAuthorization": bool(params.get("rbac_authorization", True)),
            "enableSoftDelete": True,
            "softDeleteRetentionInDays": retention,
            "accessPolicies": [],
        }
        if params.get("purge_protection"):
            props["enablePurgeProtection"] = True
        if params.get("public_network_access"):
            props["publicNetworkAccess"] = params["public_network_access"]
        body = {"location": params["location"], "properties": props}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "key_vault_mgmt", credentials, body=body)
        return {"key_vault": _shape(data, self._KV_FIELDS)}

    def _update_key_vault(self, params: dict, credentials: dict) -> dict:
        props = {}
        if params.get("rbac_authorization") is not None:
            props["enableRbacAuthorization"] = bool(params["rbac_authorization"])
        if params.get("purge_protection"):
            props["enablePurgeProtection"] = True
        access = params.get("public_network_access")
        if access is not None:
            if access not in ("Enabled", "Disabled"):
                raise ExecutionError(
                    BAD_REQUEST, "public_network_access must be Enabled or Disabled"
                )
            props["publicNetworkAccess"] = access
        body = {"properties": props} if props else {}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one setting to change")
        data = self._arm(
            "PATCH",
            self._kv_vault_path(params),
            "key_vault_mgmt",
            credentials,
            body=body,
        )
        return {"key_vault": _shape(data, self._KV_FIELDS)}

    def _delete_key_vault(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._kv_vault_path(params), "key_vault_mgmt", credentials)
        return {"status": "deleted", "vault_name": params["vault_name"]}

    def _purge_deleted_key_vault(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        location = _seg(params, "location")
        name = _seg(params, "vault_name")
        self._arm(
            "POST",
            f"/subscriptions/{sub}/providers/Microsoft.KeyVault/locations/{location}"
            f"/deletedVaults/{name}/purge",
            "key_vault_mgmt",
            credentials,
        )
        return {"status": "accepted", "message": f"Purge accepted for vault {name}"}

    def _update_access_policy(self, params: dict, credentials: dict) -> dict:
        operation = params.get("operation")
        if operation not in ("add", "replace", "remove"):
            raise ExecutionError(
                BAD_REQUEST, "operation must be add, replace or remove"
            )
        for key in ("tenant_id", "object_id"):
            if not params.get(key):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
        permissions = {}
        for kind, allowed in self._KV_PERMISSIONS.items():
            values = params.get(f"{kind}_permissions") or []
            if not isinstance(values, list):
                raise ExecutionError(BAD_REQUEST, f"{kind}_permissions must be a list")
            bad = [v for v in values if v not in allowed]
            if bad:
                raise ExecutionError(
                    BAD_REQUEST,
                    f"unknown {kind} permissions: {', '.join(map(str, bad))}",
                )
            permissions[kind] = values
        body = {
            "properties": {
                "accessPolicies": [
                    {
                        "tenantId": params["tenant_id"],
                        "objectId": params["object_id"],
                        "permissions": permissions,
                    }
                ]
            }
        }
        data = self._arm(
            "PUT",
            self._kv_vault_path(params) + f"/accessPolicies/{operation}",
            "key_vault_mgmt",
            credentials,
            body=body,
        )
        return {
            "status": "updated",
            "access_policies": [
                {
                    "object_id": p.get("objectId"),
                    "permissions": p.get("permissions") or {},
                }
                for p in _pick(data, "properties.accessPolicies") or []
            ],
        }

    _KEY_TYPES = ("RSA", "RSA-HSM", "EC", "EC-HSM")
    _KEY_OPS = ("encrypt", "decrypt", "sign", "verify", "wrapKey", "unwrapKey")

    def _key_body(self, params: dict) -> dict:
        body = {}
        ops = params.get("key_ops")
        if ops is not None:
            if not isinstance(ops, list) or any(o not in self._KEY_OPS for o in ops):
                raise ExecutionError(
                    BAD_REQUEST, f"key_ops entries must be {', '.join(self._KEY_OPS)}"
                )
            body["key_ops"] = ops
        attrs = self._secret_attributes(params)
        if attrs:
            body["attributes"] = attrs
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        return body

    def _shape_deleted_key(self, k: dict) -> dict:
        return {
            **self._shape_key(k),
            "recovery_id": k.get("recoveryId"),
            "deleted_date": k.get("deletedDate"),
            "scheduled_purge_date": k.get("scheduledPurgeDate"),
        }

    def _create_kv_key(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "key_name")
        kty = params.get("key_type", "RSA")
        if kty not in self._KEY_TYPES:
            raise ExecutionError(
                BAD_REQUEST, f"key_type must be one of {', '.join(self._KEY_TYPES)}"
            )
        body = {"kty": kty, **self._key_body(params)}
        if kty.startswith("RSA"):
            size = params.get("key_size", 2048)
            if size not in (2048, 3072, 4096):
                raise ExecutionError(BAD_REQUEST, "key_size must be 2048, 3072 or 4096")
            body["key_size"] = size
        else:
            curve = params.get("curve", "P-256")
            if curve not in ("P-256", "P-384", "P-521", "P-256K"):
                raise ExecutionError(BAD_REQUEST, "unsupported curve")
            body["crv"] = curve
        data = self._kv("POST", params, f"/keys/{name}/create", credentials, json=body)
        return {"key": self._shape_key(data)}

    def _rotate_kv_key(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "key_name")
        data = self._kv("POST", params, f"/keys/{name}/rotate", credentials)
        return {"key": self._shape_key(data)}

    def _update_kv_key(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "key_name")
        version = _seg(params, "version")
        body = self._key_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide key_ops, enabled, expires, not_before or tags"
            )
        data = self._kv(
            "PATCH", params, f"/keys/{name}/{version}", credentials, json=body
        )
        return {"key": self._shape_key(data)}

    def _delete_kv_key(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "key_name")
        data = self._kv("DELETE", params, f"/keys/{name}", credentials)
        return {"deleted_key": self._shape_deleted_key(data)}

    def _kv_list_query(self, params: dict) -> dict:
        if params.get("maxresults"):
            return {"maxresults": min(int(params["maxresults"]), 25)}
        return {}

    def _list_kv_key_versions(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "key_name")
        data = self._kv(
            "GET",
            params,
            f"/keys/{name}/versions",
            credentials,
            query=self._kv_list_query(params),
        )
        return {"versions": [self._shape_key(k) for k in data.get("value", [])]}

    def _list_deleted_kv_keys(self, params: dict, credentials: dict) -> dict:
        data = self._kv(
            "GET",
            params,
            "/deletedkeys",
            credentials,
            query=self._kv_list_query(params),
        )
        return {
            "deleted_keys": [self._shape_deleted_key(k) for k in data.get("value", [])]
        }

    def _recover_deleted_kv_key(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "key_name")
        data = self._kv("POST", params, f"/deletedkeys/{name}/recover", credentials)
        return {"key": self._shape_key(data)}

    def _purge_deleted_kv_key(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "key_name")
        self._kv("DELETE", params, f"/deletedkeys/{name}", credentials)
        return {"status": "purged", "key_name": params["key_name"]}

    _ENCRYPT_ALGS = ("RSA-OAEP", "RSA-OAEP-256", "RSA1_5")
    _SIGN_ALGS = (
        "RS256",
        "RS384",
        "RS512",
        "PS256",
        "PS384",
        "PS512",
        "ES256",
        "ES384",
        "ES512",
        "ES256K",
    )
    _B64URL_RE = re.compile(r"^[A-Za-z0-9_-]+={0,2}$")

    def _crypto(
        self,
        params: dict,
        credentials: dict,
        operation: str,
        algorithms: tuple,
        fields: dict,
    ) -> dict:
        name = _seg(params, "key_name")
        version = _seg(params, "version", required=False)
        if not version:
            current = self._kv("GET", params, f"/keys/{name}", credentials)
            version = (_pick(current, "key.kid") or "").rstrip("/").rsplit("/", 1)[-1]
            version = _seg({"version": version}, "version")
        alg = params.get("algorithm")
        if alg not in algorithms:
            raise ExecutionError(
                BAD_REQUEST, f"algorithm must be one of {', '.join(algorithms)}"
            )
        body = {"alg": alg}
        for key, field in fields.items():
            value = params.get(key)
            if not isinstance(value, str) or not self._B64URL_RE.match(value):
                raise ExecutionError(BAD_REQUEST, f"{key} must be base64url text")
            body[field] = value
        return self._kv(
            "POST",
            params,
            f"/keys/{name}/{version}/{operation}",
            credentials,
            json=body,
        )

    def _kv_encrypt(self, params: dict, credentials: dict) -> dict:
        data = self._crypto(
            params, credentials, "encrypt", self._ENCRYPT_ALGS, {"plaintext": "value"}
        )
        return {"kid": data.get("kid"), "ciphertext": data.get("value")}

    def _kv_decrypt(self, params: dict, credentials: dict) -> dict:
        data = self._crypto(
            params, credentials, "decrypt", self._ENCRYPT_ALGS, {"ciphertext": "value"}
        )
        return {"kid": data.get("kid"), "plaintext": data.get("value")}

    def _kv_sign(self, params: dict, credentials: dict) -> dict:
        data = self._crypto(
            params, credentials, "sign", self._SIGN_ALGS, {"digest": "value"}
        )
        return {"kid": data.get("kid"), "signature": data.get("value")}

    def _kv_verify(self, params: dict, credentials: dict) -> dict:
        data = self._crypto(
            params,
            credentials,
            "verify",
            self._SIGN_ALGS,
            {"digest": "digest", "signature": "value"},
        )
        return {"valid": bool(data.get("value"))}

    def _kv_wrap_key(self, params: dict, credentials: dict) -> dict:
        data = self._crypto(
            params, credentials, "wrapkey", self._ENCRYPT_ALGS, {"key": "value"}
        )
        return {"kid": data.get("kid"), "wrapped_key": data.get("value")}

    def _kv_unwrap_key(self, params: dict, credentials: dict) -> dict:
        data = self._crypto(
            params,
            credentials,
            "unwrapkey",
            self._ENCRYPT_ALGS,
            {"wrapped_key": "value"},
        )
        return {"kid": data.get("kid"), "key": data.get("value")}

    @staticmethod
    def _shape_cert_operation(op: dict) -> dict:
        return {
            "id": op.get("id"),
            "status": op.get("status"),
            "status_details": op.get("status_details"),
            "issuer": _pick(op, "issuer.name"),
            "csr": op.get("csr"),
            "target": op.get("target"),
            "error": _pick(op, "error.message"),
            "cancellation_requested": op.get("cancellation_requested"),
        }

    def _create_kv_certificate(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "certificate_name")
        subject = params.get("subject")
        if not subject or not str(subject).upper().startswith("CN="):
            raise ExecutionError(BAD_REQUEST, "subject must look like CN=example.com")
        validity = params.get("validity_months", 12)
        if not isinstance(validity, int) or not 1 <= validity <= 120:
            raise ExecutionError(BAD_REQUEST, "validity_months must be 1 to 120")
        kty = params.get("key_type", "RSA")
        if kty not in self._KEY_TYPES:
            raise ExecutionError(BAD_REQUEST, "unsupported key_type")
        key_props = {
            "kty": kty,
            "exportable": bool(params.get("exportable", True)),
            "reuse_key": False,
        }
        if kty.startswith("RSA"):
            key_props["key_size"] = params.get("key_size", 2048)
        else:
            key_props["crv"] = params.get("curve", "P-256")
        x509 = {"subject": subject, "validity_months": validity}
        if params.get("dns_names"):
            x509["sans"] = {"dns_names": [str(n) for n in params["dns_names"]]}
        content_type = params.get("content_type", "application/x-pkcs12")
        if content_type not in ("application/x-pkcs12", "application/x-pem-file"):
            raise ExecutionError(
                BAD_REQUEST, "content_type must be application/x-pkcs12 or x-pem-file"
            )
        issuer = params.get("issuer", "Self")
        policy = {
            "issuer": {"name": issuer},
            "key_props": key_props,
            "x509_props": x509,
            "secret_props": {"contentType": content_type},
        }
        body = {"policy": policy}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._kv(
            "POST", params, f"/certificates/{name}/create", credentials, json=body
        )
        return {"operation": self._shape_cert_operation(data)}

    def _get_kv_cert_operation(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "certificate_name")
        data = self._kv("GET", params, f"/certificates/{name}/pending", credentials)
        return {"operation": self._shape_cert_operation(data)}

    def _get_kv_cert_policy(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "certificate_name")
        data = self._kv("GET", params, f"/certificates/{name}/policy", credentials)
        return {
            "policy": {
                "issuer": _pick(data, "issuer.name"),
                "subject": _pick(data, "x509_props.subject"),
                "dns_names": _pick(data, "x509_props.sans.dns_names") or [],
                "validity_months": _pick(data, "x509_props.validity_months"),
                "key_type": _pick(data, "key_props.kty"),
                "key_size": _pick(data, "key_props.key_size"),
                "curve": _pick(data, "key_props.crv"),
                "exportable": _pick(data, "key_props.exportable"),
                "reuse_key": _pick(data, "key_props.reuse_key"),
                "content_type": _pick(data, "secret_props.contentType"),
                "lifetime_actions": [
                    {
                        "action": _pick(a, "action.action_type"),
                        "days_before_expiry": _pick(a, "trigger.days_before_expiry"),
                        "lifetime_percentage": _pick(a, "trigger.lifetime_percentage"),
                    }
                    for a in data.get("lifetime_actions") or []
                ],
            }
        }

    def _list_kv_cert_versions(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "certificate_name")
        data = self._kv(
            "GET",
            params,
            f"/certificates/{name}/versions",
            credentials,
            query=self._kv_list_query(params),
        )
        return {"versions": [self._shape_certificate(c) for c in data.get("value", [])]}

    def _shape_deleted_cert(self, c: dict) -> dict:
        return {
            **self._shape_certificate(c),
            "recovery_id": c.get("recoveryId"),
            "deleted_date": c.get("deletedDate"),
            "scheduled_purge_date": c.get("scheduledPurgeDate"),
        }

    def _delete_kv_certificate(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "certificate_name")
        data = self._kv("DELETE", params, f"/certificates/{name}", credentials)
        return {"deleted_certificate": self._shape_deleted_cert(data)}

    def _list_deleted_kv_certs(self, params: dict, credentials: dict) -> dict:
        data = self._kv(
            "GET",
            params,
            "/deletedcertificates",
            credentials,
            query=self._kv_list_query(params),
        )
        return {
            "deleted_certificates": [
                self._shape_deleted_cert(c) for c in data.get("value", [])
            ]
        }

    def _recover_kv_cert(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "certificate_name")
        data = self._kv(
            "POST", params, f"/deletedcertificates/{name}/recover", credentials
        )
        return {"certificate": self._shape_certificate(data)}

    def _purge_kv_cert(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "certificate_name")
        self._kv("DELETE", params, f"/deletedcertificates/{name}", credentials)
        return {"status": "purged", "certificate_name": params["certificate_name"]}

    # --- Monitor (rule, action group and diagnostic writes; inventory) ---

    _EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def _create_action_group(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Insights/actionGroups", "group_name")
        short = params.get("short_name")
        if not short or len(str(short)) > 12:
            raise ExecutionError(BAD_REQUEST, "short_name must be 1 to 12 characters")
        emails = params.get("emails") or []
        webhooks = params.get("webhook_urls") or []
        if not isinstance(emails, list) or not isinstance(webhooks, list):
            raise ExecutionError(BAD_REQUEST, "emails and webhook_urls must be lists")
        if not emails and not webhooks:
            raise ExecutionError(BAD_REQUEST, "provide emails or webhook_urls")
        for e in emails:
            if not self._EMAIL_RE.match(str(e)):
                raise ExecutionError(BAD_REQUEST, f"invalid email: {e}")
        for w in webhooks:
            if not str(w).startswith("https://"):
                raise ExecutionError(BAD_REQUEST, "webhook_urls must be https URLs")
        common = bool(params.get("use_common_alert_schema", True))
        props = {
            "groupShortName": short,
            "enabled": True,
            "emailReceivers": [
                {
                    "name": f"email{i + 1}",
                    "emailAddress": str(e),
                    "useCommonAlertSchema": common,
                }
                for i, e in enumerate(emails)
            ],
            "webhookReceivers": [
                {
                    "name": f"webhook{i + 1}",
                    "serviceUri": str(w),
                    "useCommonAlertSchema": common,
                }
                for i, w in enumerate(webhooks)
            ],
        }
        body = {"location": "Global", "properties": props}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "action_groups", credentials, body=body)
        # webhookReceivers.serviceUri: callback URLs often embed SAS signatures.
        group = _shape(
            data,
            {
                "short_name": "properties.groupShortName",
                "enabled": "properties.enabled",
            },
        )
        group["email_receivers"] = [
            r.get("emailAddress")
            for r in _pick(data, "properties.emailReceivers") or []
        ]
        group["webhook_receiver_count"] = len(
            _pick(data, "properties.webhookReceivers") or []
        )
        return {"action_group": group}

    def _delete_action_group(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Insights/actionGroups", "group_name")
        self._arm("DELETE", path, "action_groups", credentials)
        return {"status": "deleted", "group_name": params["group_name"]}

    _METRIC_OPERATORS = (
        "GreaterThan",
        "GreaterThanOrEqual",
        "LessThan",
        "LessThanOrEqual",
        "Equals",
    )
    _AGGREGATIONS = ("Average", "Minimum", "Maximum", "Total", "Count")
    _DURATION_RE = re.compile(r"^PT\d+[MH]$|^P1D$")

    def _create_metric_alert(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Insights/metricAlerts", "rule_name")
        resource = _arm_id(params, "resource_uri")
        if not params.get("metric_name"):
            raise ExecutionError(BAD_REQUEST, "metric_name is required")
        operator = params.get("operator")
        if operator not in self._METRIC_OPERATORS:
            raise ExecutionError(
                BAD_REQUEST,
                f"operator must be one of {', '.join(self._METRIC_OPERATORS)}",
            )
        aggregation = params.get("aggregation", "Average")
        if aggregation not in self._AGGREGATIONS:
            raise ExecutionError(
                BAD_REQUEST,
                f"aggregation must be one of {', '.join(self._AGGREGATIONS)}",
            )
        threshold = params.get("threshold")
        if not isinstance(threshold, (int, float)) or isinstance(threshold, bool):
            raise ExecutionError(BAD_REQUEST, "threshold must be a number")
        severity = params.get("severity", 2)
        if severity not in (0, 1, 2, 3, 4):
            raise ExecutionError(BAD_REQUEST, "severity must be 0 to 4")
        frequency = params.get("evaluation_frequency", "PT5M")
        window = params.get("window_size", "PT15M")
        for key, value in (
            ("evaluation_frequency", frequency),
            ("window_size", window),
        ):
            if not self._DURATION_RE.match(str(value)):
                raise ExecutionError(BAD_REQUEST, f"{key} must look like PT5M or PT1H")
        criterion = {
            "name": "criterion1",
            "criterionType": "StaticThresholdCriterion",
            "metricName": params["metric_name"],
            "operator": operator,
            "threshold": threshold,
            "timeAggregation": aggregation,
        }
        if params.get("metric_namespace"):
            criterion["metricNamespace"] = params["metric_namespace"]
        props = {
            "description": params.get("description", ""),
            "severity": severity,
            "enabled": True,
            "scopes": [resource],
            "evaluationFrequency": frequency,
            "windowSize": window,
            "autoMitigate": bool(params.get("auto_mitigate", True)),
            "criteria": {
                "odata.type": (
                    "Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria"
                ),
                "allOf": [criterion],
            },
            "actions": [
                {"actionGroupId": _arm_id({"id": a}, "id")}
                for a in params.get("action_group_ids") or []
            ],
        }
        body = {"location": "global", "properties": props}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "metric_alerts", credentials, body=body)
        return {"metric_alert_rule": _shape(data, self._RULE_FIELDS)}

    def _set_rule_enabled(
        self, params: dict, credentials: dict, provider_path: str, api: str
    ) -> dict:
        path = self._named(params, provider_path, "rule_name")
        enabled = params.get("enabled")
        if not isinstance(enabled, bool):
            raise ExecutionError(BAD_REQUEST, "enabled must be true or false")
        data = self._arm(
            "PATCH", path, api, credentials, body={"properties": {"enabled": enabled}}
        )
        return {
            "rule": _shape(data, {"enabled": "properties.enabled"}),
        }

    def _delete_rule(
        self, params: dict, credentials: dict, provider_path: str, api: str
    ) -> dict:
        path = self._named(params, provider_path, "rule_name")
        self._arm("DELETE", path, api, credentials)
        return {"status": "deleted", "rule_name": params["rule_name"]}

    def _enable_metric_alert(self, params: dict, credentials: dict) -> dict:
        return self._set_rule_enabled(
            params, credentials, "Microsoft.Insights/metricAlerts", "metric_alerts"
        )

    def _delete_metric_alert(self, params: dict, credentials: dict) -> dict:
        return self._delete_rule(
            params, credentials, "Microsoft.Insights/metricAlerts", "metric_alerts"
        )

    def _enable_log_alert(self, params: dict, credentials: dict) -> dict:
        return self._set_rule_enabled(
            params,
            credentials,
            "Microsoft.Insights/scheduledQueryRules",
            "scheduled_query_rules",
        )

    def _delete_log_alert(self, params: dict, credentials: dict) -> dict:
        return self._delete_rule(
            params,
            credentials,
            "Microsoft.Insights/scheduledQueryRules",
            "scheduled_query_rules",
        )

    def _enable_activity_alert(self, params: dict, credentials: dict) -> dict:
        return self._set_rule_enabled(
            params,
            credentials,
            "Microsoft.Insights/activityLogAlerts",
            "activity_log_alerts",
        )

    def _delete_activity_alert(self, params: dict, credentials: dict) -> dict:
        return self._delete_rule(
            params,
            credentials,
            "Microsoft.Insights/activityLogAlerts",
            "activity_log_alerts",
        )

    def _list_diag_categories(self, params: dict, credentials: dict) -> dict:
        resource = _arm_id(params, "resource_uri")
        data = self._arm(
            "GET",
            f"{resource}/providers/Microsoft.Insights/diagnosticSettingsCategories",
            "diagnostic_settings",
            credentials,
        )
        return {
            "categories": [
                {
                    "name": c.get("name"),
                    "category_type": _pick(c, "properties.categoryType"),
                    "category_groups": _pick(c, "properties.categoryGroups") or [],
                }
                for c in data.get("value", [])
            ]
        }

    def _diag_setting_path(self, params: dict) -> str:
        resource = _arm_id(params, "resource_uri")
        name = _seg(params, "setting_name")
        return f"{resource}/providers/Microsoft.Insights/diagnosticSettings/{name}"

    def _create_diag_setting(self, params: dict, credentials: dict) -> dict:
        path = self._diag_setting_path(params)
        props = {}
        for key, field in (
            ("workspace_id", "workspaceId"),
            ("storage_account_id", "storageAccountId"),
            ("event_hub_authorization_rule_id", "eventHubAuthorizationRuleId"),
        ):
            if params.get(key):
                props[field] = _arm_id(params, key)
        if not props:
            raise ExecutionError(
                BAD_REQUEST,
                "provide workspace_id, storage_account_id or "
                "event_hub_authorization_rule_id",
            )
        categories = params.get("log_categories")
        if categories:
            props["logs"] = [{"category": str(c), "enabled": True} for c in categories]
        else:
            props["logs"] = [{"categoryGroup": "allLogs", "enabled": True}]
        if params.get("include_metrics", True):
            props["metrics"] = [{"category": "AllMetrics", "enabled": True}]
        data = self._arm(
            "PUT",
            path,
            "diagnostic_settings",
            credentials,
            body={"properties": props},
        )
        return {
            "diagnostic_setting": {
                "id": data.get("id"),
                "name": data.get("name"),
                "workspace_id": _pick(data, "properties.workspaceId"),
                "storage_account_id": _pick(data, "properties.storageAccountId"),
            }
        }

    def _delete_diag_setting(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE",
            self._diag_setting_path(params),
            "diagnostic_settings",
            credentials,
        )
        return {"status": "deleted", "setting_name": params["setting_name"]}

    def _list_autoscale_settings(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Insights/autoscalesettings")
        data = self._arm("GET", path, "autoscale", credentials)
        settings = []
        for s in data.get("value", []):
            item = _shape(
                s,
                {
                    "enabled": "properties.enabled",
                    "target_resource_id": "properties.targetResourceUri",
                },
            )
            item["profiles"] = [
                {
                    "name": p.get("name"),
                    "minimum": _pick(p, "capacity.minimum"),
                    "maximum": _pick(p, "capacity.maximum"),
                    "default": _pick(p, "capacity.default"),
                    "rule_count": len(p.get("rules") or []),
                }
                for p in _pick(s, "properties.profiles") or []
            ]
            settings.append(item)
        return {"autoscale_settings": settings}

    def _list_dcrs(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Insights/dataCollectionRules")
        data = self._arm("GET", path, "data_collection_rules", credentials)
        rules = []
        for r in data.get("value", []):
            item = _shape(
                r,
                {"kind": "kind", "description": "properties.description"},
            )
            item["streams"] = sorted(
                {
                    s
                    for flow in _pick(r, "properties.dataFlows") or []
                    for s in flow.get("streams") or []
                }
            )
            item["workspace_ids"] = [
                d.get("workspaceResourceId")
                for d in _pick(r, "properties.destinations.logAnalytics") or []
            ]
            rules.append(item)
        return {"data_collection_rules": rules}

    _APP_INSIGHTS_PATH = "Microsoft.Insights/components"
    _APP_INSIGHTS_FIELDS = {
        "kind": "kind",
        "application_type": "properties.Application_Type",
        "app_id": "properties.AppId",
        "workspace_id": "properties.WorkspaceResourceId",
        "retention_in_days": "properties.RetentionInDays",
        "ingestion_mode": "properties.IngestionMode",
        "public_network_access_for_ingestion": (
            "properties.publicNetworkAccessForIngestion"
        ),
    }

    def _list_app_insights(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._APP_INSIGHTS_PATH)
        # InstrumentationKey, ConnectionString: telemetry ingestion credentials.
        components = self._arm_list(
            path, "app_insights", credentials, self._APP_INSIGHTS_FIELDS
        )
        return {"components": components}

    def _get_app_insights(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._APP_INSIGHTS_PATH, "component_name")
        data = self._arm("GET", path, "app_insights", credentials)
        # InstrumentationKey, ConnectionString: telemetry ingestion credentials.
        return {"component": _shape(data, self._APP_INSIGHTS_FIELDS)}

    _WORKSPACE_PATH = "Microsoft.OperationalInsights/workspaces"
    _WORKSPACE_FIELDS = {
        "customer_id": "properties.customerId",
        "sku": "properties.sku.name",
        "retention_in_days": "properties.retentionInDays",
        "daily_quota_gb": "properties.workspaceCapping.dailyQuotaGb",
        "public_network_access_for_ingestion": (
            "properties.publicNetworkAccessForIngestion"
        ),
        "public_network_access_for_query": "properties.publicNetworkAccessForQuery",
        "created_date": "properties.createdDate",
    }

    def _get_log_workspace(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._WORKSPACE_PATH, "workspace_name")
        data = self._arm("GET", path, "log_analytics", credentials)
        return {"workspace": _shape(data, self._WORKSPACE_FIELDS)}

    def _create_log_workspace(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._WORKSPACE_PATH, "workspace_name")
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        retention = params.get("retention_in_days", 30)
        if not isinstance(retention, int) or not 30 <= retention <= 730:
            raise ExecutionError(BAD_REQUEST, "retention_in_days must be 30 to 730")
        props = {"sku": {"name": "PerGB2018"}, "retentionInDays": retention}
        quota = params.get("daily_quota_gb")
        if quota is not None:
            if not isinstance(quota, (int, float)) or quota <= 0:
                raise ExecutionError(BAD_REQUEST, "daily_quota_gb must be positive")
            props["workspaceCapping"] = {"dailyQuotaGb": quota}
        body = {"location": params["location"], "properties": props}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "log_analytics", credentials, body=body)
        return {"workspace": _shape(data, self._WORKSPACE_FIELDS)}

    def _delete_log_workspace(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._WORKSPACE_PATH, "workspace_name")
        query = {"force": "true"} if params.get("force") else None
        self._arm("DELETE", path, "log_analytics", credentials, query)
        return {"status": "accepted", "workspace_name": params["workspace_name"]}

    # --- App Service (config, slots, host names, certificates, static sites) ---

    def _update_site(self, params: dict, credentials: dict) -> dict:
        props = {}
        for key, field in (
            ("https_only", "httpsOnly"),
            ("client_affinity_enabled", "clientAffinityEnabled"),
        ):
            if params.get(key) is not None:
                props[field] = bool(params[key])
        body = {"properties": props} if props else {}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide https_only, client affinity or tags"
            )
        data = self._arm(
            "PATCH", self._site_path(params), "web_apps", credentials, body=body
        )
        return {"site": _shape(data, self._SITE_FIELDS)}

    _CONFIG_FLAGS = (
        ("always_on", "alwaysOn"),
        ("http20_enabled", "http20Enabled"),
        ("use_32_bit_worker_process", "use32BitWorkerProcess"),
        ("web_sockets_enabled", "webSocketsEnabled"),
    )

    def _update_site_config(self, params: dict, credentials: dict) -> dict:
        props = {}
        for key, field in self._CONFIG_FLAGS:
            if params.get(key) is not None:
                props[field] = bool(params[key])
        choices = {
            "min_tls_version": ("minTlsVersion", ("1.0", "1.1", "1.2", "1.3")),
            "ftps_state": ("ftpsState", ("AllAllowed", "FtpsOnly", "Disabled")),
        }
        for key, (field, allowed) in choices.items():
            if params.get(key) is None:
                continue
            if params[key] not in allowed:
                raise ExecutionError(
                    BAD_REQUEST, f"{key} must be one of {', '.join(allowed)}"
                )
            props[field] = params[key]
        for key, field in (
            ("linux_fx_version", "linuxFxVersion"),
            ("health_check_path", "healthCheckPath"),
        ):
            if params.get(key) is not None:
                props[field] = str(params[key])
        if params.get("number_of_workers") is not None:
            workers = params["number_of_workers"]
            if not isinstance(workers, int) or workers < 1:
                raise ExecutionError(BAD_REQUEST, "number_of_workers must be positive")
            props["numberOfWorkers"] = workers
        if not props:
            raise ExecutionError(BAD_REQUEST, "provide at least one setting to change")
        self._arm(
            "PATCH",
            self._site_path(params) + "/config/web",
            "web_apps",
            credentials,
            body={"properties": props},
        )
        return self._get_site_config(params, credentials)

    def _list_connection_strings(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "POST",
            self._site_path(params) + "/config/connectionstrings/list",
            "web_apps",
            credentials,
        )
        # properties.*.value: connection strings carry passwords and keys.
        return {
            "connection_strings": [
                {"name": name, "type": (entry or {}).get("type")}
                for name, entry in sorted((data.get("properties") or {}).items())
            ]
        }

    def _get_logs_config(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._site_path(params) + "/config/logs", "web_apps", credentials
        )
        props = data.get("properties") or {}
        # *.azureBlobStorage.sasUrl: SAS URLs grant write access to the log container.
        return {
            "logs_config": {
                "application_file_level": _pick(
                    props, "applicationLogs.fileSystem.level"
                ),
                "application_blob_level": _pick(
                    props, "applicationLogs.azureBlobStorage.level"
                ),
                "http_file_enabled": _pick(props, "httpLogs.fileSystem.enabled"),
                "http_file_retention_days": _pick(
                    props, "httpLogs.fileSystem.retentionInDays"
                ),
                "http_blob_enabled": _pick(props, "httpLogs.azureBlobStorage.enabled"),
                "detailed_error_messages": _pick(
                    props, "detailedErrorMessages.enabled"
                ),
                "failed_requests_tracing": _pick(
                    props, "failedRequestsTracing.enabled"
                ),
            }
        }

    def _slot_action(self, params: dict, credentials: dict, action: str) -> dict:
        slot = _seg(params, "slot")
        self._arm(
            "POST",
            self._site_path(params) + f"/slots/{slot}/{action}",
            "web_apps",
            credentials,
        )
        return {
            "status": "accepted",
            "message": f"{action} accepted for slot {params['slot']}",
        }

    def _start_slot(self, params: dict, credentials: dict) -> dict:
        return self._slot_action(params, credentials, "start")

    def _stop_slot(self, params: dict, credentials: dict) -> dict:
        return self._slot_action(params, credentials, "stop")

    def _restart_slot(self, params: dict, credentials: dict) -> dict:
        return self._slot_action(params, credentials, "restart")

    @staticmethod
    def _shape_hostname(h: dict) -> dict:
        props = h.get("properties") or {}
        return {
            "id": h.get("id"),
            "name": (h.get("name") or "").split("/")[-1],
            "host_name_type": props.get("hostNameType"),
            "ssl_state": props.get("sslState"),
            "thumbprint": props.get("thumbprint"),
            "dns_record_type": props.get("customHostNameDnsRecordType"),
        }

    def _list_hostnames(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._site_path(params) + "/hostNameBindings",
            "web_apps",
            credentials,
        )
        return {"hostnames": [self._shape_hostname(h) for h in data.get("value", [])]}

    def _hostname_path(self, params: dict) -> str:
        host = _seg(params, "hostname")
        if not re.fullmatch(r"[A-Za-z0-9*]([A-Za-z0-9.-]*[A-Za-z0-9])?", host):
            raise ExecutionError(BAD_REQUEST, "hostname must be a DNS name")
        return self._site_path(params) + f"/hostNameBindings/{host}"

    def _add_hostname(self, params: dict, credentials: dict) -> dict:
        path = self._hostname_path(params)
        record = params.get("dns_record_type", "CName")
        if record not in ("CName", "A", "TXT"):
            raise ExecutionError(BAD_REQUEST, "dns_record_type must be CName, A or TXT")
        body = {
            "properties": {
                "siteName": params["name"],
                "hostNameType": "Verified",
                "customHostNameDnsRecordType": record,
            }
        }
        data = self._arm("PUT", path, "web_apps", credentials, body=body)
        return {"hostname": self._shape_hostname(data)}

    def _delete_hostname(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._hostname_path(params), "web_apps", credentials)
        return {"status": "deleted", "hostname": params["hostname"]}

    def _list_web_certificates(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, "Microsoft.Web/certificates")
        # pfxBlob, password: certificate private key material and its password.
        certificates = self._arm_list(
            path,
            "web_apps",
            credentials,
            {
                "subject_name": "properties.subjectName",
                "host_names": "properties.hostNames",
                "issuer": "properties.issuer",
                "thumbprint": "properties.thumbprint",
                "issue_date": "properties.issueDate",
                "expiration_date": "properties.expirationDate",
                "key_vault_id": "properties.keyVaultId",
                "server_farm_id": "properties.serverFarmId",
            },
        )
        return {"certificates": certificates}

    _STATIC_SITE_PATH = "Microsoft.Web/staticSites"
    _STATIC_SITE_FIELDS = {
        "sku": "sku.name",
        "default_hostname": "properties.defaultHostname",
        "repository_url": "properties.repositoryUrl",
        "branch": "properties.branch",
        "custom_domains": "properties.customDomains",
        "provider": "properties.provider",
    }

    def _static_site_path(self, params: dict) -> str:
        return self._named(params, self._STATIC_SITE_PATH, "site_name")

    def _list_static_sites(self, params: dict, credentials: dict) -> dict:
        path = self._collection(params, self._STATIC_SITE_PATH)
        sites = self._arm_list(
            path, "static_sites", credentials, self._STATIC_SITE_FIELDS
        )
        return {"static_sites": sites}

    def _get_static_site(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._static_site_path(params), "static_sites", credentials
        )
        # properties.repositoryToken: GitHub deploy token, not in _STATIC_SITE_FIELDS.
        return {"static_site": _shape(data, self._STATIC_SITE_FIELDS)}

    def _list_static_site_builds(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._static_site_path(params) + "/builds",
            "static_sites",
            credentials,
        )
        builds = [
            {
                "build_id": _pick(b, "properties.buildId"),
                "hostname": _pick(b, "properties.hostname"),
                "source_branch": _pick(b, "properties.sourceBranch"),
                "pull_request_title": _pick(b, "properties.pullRequestTitle"),
                "status": _pick(b, "properties.status"),
                "created_time": _pick(b, "properties.createdTimeUtc"),
                "last_updated_on": _pick(b, "properties.lastUpdatedOn"),
            }
            for b in data.get("value", [])
        ]
        return {"builds": builds}

    def _list_static_domains(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._static_site_path(params) + "/customDomains",
            "static_sites",
            credentials,
        )
        # properties.validationToken: TXT token that proves domain ownership.
        domains = [
            {
                "domain_name": _pick(d, "properties.domainName"),
                "status": _pick(d, "properties.status"),
                "created_on": _pick(d, "properties.createdOn"),
                "error_message": _pick(d, "properties.errorMessage"),
            }
            for d in data.get("value", [])
        ]
        return {"custom_domains": domains}

    # --- Containers (AKS upgrades and pools, registries, revisions, jobs) ---

    _K8S_VERSION_RE = re.compile(r"^\d+\.\d+(\.\d+)?$")

    def _k8s_version(self, params: dict) -> str:
        version = params.get("kubernetes_version")
        if not version or not self._K8S_VERSION_RE.match(str(version)):
            raise ExecutionError(
                BAD_REQUEST, "kubernetes_version must look like 1.30 or 1.30.4"
            )
        return str(version)

    def _upgrade_aks_cluster(self, params: dict, credentials: dict) -> dict:
        path = self._aks_path(params)
        version = self._k8s_version(params)
        current = self._arm("GET", path, "aks", credentials)
        props = dict(current.get("properties") or {})
        props["kubernetesVersion"] = version
        if params.get("control_plane_only"):
            props.pop("agentPoolProfiles", None)
        else:
            props["agentPoolProfiles"] = [
                {**p, "orchestratorVersion": version}
                for p in props.get("agentPoolProfiles") or []
            ]
        for read_only in (
            "provisioningState",
            "powerState",
            "currentKubernetesVersion",
            "fqdn",
            "azurePortalFQDN",
            "maxAgentPools",
        ):
            props.pop(read_only, None)
        body = {"location": current.get("location"), "properties": props}
        for key in ("sku", "identity", "tags"):
            if current.get(key) is not None:
                body[key] = current[key]
        data = self._arm("PUT", path, "aks", credentials, body=body)
        return {"cluster": _shape(data or current, self._AKS_FIELDS)}

    def _agent_pool_path(self, params: dict) -> str:
        return self._aks_path(params) + f"/agentPools/{_seg(params, 'pool_name')}"

    def _create_aks_agent_pool(self, params: dict, credentials: dict) -> dict:
        path = self._agent_pool_path(params)
        if not params.get("vm_size"):
            raise ExecutionError(BAD_REQUEST, "vm_size is required")
        mode = params.get("mode", "User")
        if mode not in ("User", "System"):
            raise ExecutionError(BAD_REQUEST, "mode must be User or System")
        os_type = params.get("os_type", "Linux")
        if os_type not in ("Linux", "Windows"):
            raise ExecutionError(BAD_REQUEST, "os_type must be Linux or Windows")
        props = {"vmSize": params["vm_size"], "mode": mode, "osType": os_type}
        if params.get("enable_auto_scaling"):
            lo, hi = params.get("min_count"), params.get("max_count")
            if not all(isinstance(v, int) and v >= 0 for v in (lo, hi)) or lo > hi:
                raise ExecutionError(
                    BAD_REQUEST, "autoscaling needs min_count <= max_count"
                )
            props.update(
                {"enableAutoScaling": True, "minCount": lo, "maxCount": hi, "count": lo}
            )
        else:
            count = params.get("count", 1)
            if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                raise ExecutionError(
                    BAD_REQUEST, "count must be a non-negative integer"
                )
            props["count"] = count
        if params.get("kubernetes_version"):
            props["orchestratorVersion"] = self._k8s_version(params)
        if params.get("zones"):
            props["availabilityZones"] = [str(z) for z in params["zones"]]
        if params.get("node_labels") is not None:
            props["nodeLabels"] = params["node_labels"]
        if params.get("node_taints"):
            props["nodeTaints"] = [str(t) for t in params["node_taints"]]
        data = self._arm("PUT", path, "aks", credentials, body={"properties": props})
        return {
            "agent_pool": self._shape_agent_pool(data or {"name": params["pool_name"]})
        }

    def _upgrade_aks_agent_pool(self, params: dict, credentials: dict) -> dict:
        path = self._agent_pool_path(params)
        version = self._k8s_version(params)
        current = self._arm("GET", path, "aks", credentials)
        props = dict(current.get("properties") or {})
        props["orchestratorVersion"] = version
        for read_only in (
            "provisioningState",
            "powerState",
            "nodeImageVersion",
            "currentOrchestratorVersion",
        ):
            props.pop(read_only, None)
        data = self._arm("PUT", path, "aks", credentials, body={"properties": props})
        return {
            "agent_pool": self._shape_agent_pool(data or {"name": params["pool_name"]})
        }

    def _delete_aks_agent_pool(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._agent_pool_path(params), "aks", credentials)
        return {"status": "accepted", "pool_name": params["pool_name"]}

    _ACR_PATH = "Microsoft.ContainerRegistry/registries"

    def _acr_path(self, params: dict) -> str:
        return self._named(params, self._ACR_PATH, "registry_name")

    def _get_container_registry(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._acr_path(params), "container_registry", credentials
        )
        registry = _shape(
            data,
            {
                "login_server": "properties.loginServer",
                "sku": "sku.name",
                "admin_user_enabled": "properties.adminUserEnabled",
                "public_network_access": "properties.publicNetworkAccess",
                "anonymous_pull_enabled": "properties.anonymousPullEnabled",
                "zone_redundancy": "properties.zoneRedundancy",
                "data_endpoint_enabled": "properties.dataEndpointEnabled",
                "retention_days": "properties.policies.retentionPolicy.days",
                "retention_status": "properties.policies.retentionPolicy.status",
                "creation_date": "properties.creationDate",
            },
        )
        return {"registry": registry}

    def _list_acr_replications(self, params: dict, credentials: dict) -> dict:
        replications = self._arm_list(
            self._acr_path(params) + "/replications",
            "container_registry",
            credentials,
            {
                "status": "properties.status.displayStatus",
                "zone_redundancy": "properties.zoneRedundancy",
                "region_endpoint_enabled": "properties.regionEndpointEnabled",
            },
        )
        return {"replications": replications}

    def _list_acr_webhooks(self, params: dict, credentials: dict) -> dict:
        # serviceUri lives in getCallbackConfig and may embed credentials; not read.
        webhooks = self._arm_list(
            self._acr_path(params) + "/webhooks",
            "container_registry",
            credentials,
            {
                "status": "properties.status",
                "scope": "properties.scope",
                "actions": "properties.actions",
            },
        )
        return {"webhooks": webhooks}

    def _get_acr_usage(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._acr_path(params) + "/listUsages",
            "container_registry",
            credentials,
        )
        return {
            "usage": [
                {
                    "name": u.get("name"),
                    "current_value": u.get("currentValue"),
                    "limit": u.get("limit"),
                    "unit": u.get("unit"),
                }
                for u in data.get("value", [])
            ]
        }

    def _revision_action(self, params: dict, credentials: dict, action: str) -> dict:
        revision = _seg(params, "revision_name")
        self._arm(
            "POST",
            self._container_app_path(params) + f"/revisions/{revision}/{action}",
            "container_apps",
            credentials,
        )
        return {
            "status": "accepted",
            "message": f"{action} accepted for revision {params['revision_name']}",
        }

    def _activate_revision(self, params: dict, credentials: dict) -> dict:
        return self._revision_action(params, credentials, "activate")

    def _deactivate_revision(self, params: dict, credentials: dict) -> dict:
        return self._revision_action(params, credentials, "deactivate")

    def _restart_revision(self, params: dict, credentials: dict) -> dict:
        return self._revision_action(params, credentials, "restart")

    _JOB_PATH = "Microsoft.App/jobs"

    def _list_container_app_jobs(self, params: dict, credentials: dict) -> dict:
        jobs = self._arm_list(
            self._collection(params, self._JOB_PATH),
            "container_apps",
            credentials,
            {
                "environment_id": "properties.environmentId",
                "trigger_type": "properties.configuration.triggerType",
                "cron_expression": (
                    "properties.configuration.scheduleTriggerConfig.cronExpression"
                ),
                "replica_timeout": "properties.configuration.replicaTimeout",
                "replica_retry_limit": "properties.configuration.replicaRetryLimit",
            },
        )
        return {"jobs": jobs}

    def _job_path(self, params: dict) -> str:
        return self._named(params, self._JOB_PATH, "job_name")

    def _start_container_app_job(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "POST", self._job_path(params) + "/start", "container_apps", credentials
        )
        return {
            "status": "accepted",
            "execution_name": data.get("name"),
            "execution_id": data.get("id"),
        }

    def _list_job_executions(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._job_path(params) + "/executions", "container_apps", credentials
        )
        executions = [
            {
                "id": e.get("id"),
                "name": e.get("name"),
                "status": _pick(e, "properties.status"),
                "start_time": _pick(e, "properties.startTime"),
                "end_time": _pick(e, "properties.endTime"),
            }
            for e in data.get("value", [])
        ]
        return {"executions": executions}

    # --- Databases (SQL writes, flexible server rules, Cosmos, Redis) ---

    def _sql_database_path(self, params: dict) -> str:
        return (
            self._sql_server_path(params)
            + f"/databases/{_seg(params, 'database_name')}"
        )

    def _create_sql_database(self, params: dict, credentials: dict) -> dict:
        path = self._sql_database_path(params)
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        body = {
            "location": params["location"],
            "sku": {"name": params.get("sku", "GP_S_Gen5_1")},
            "properties": {},
        }
        props = body["properties"]
        if params.get("max_size_gb") is not None:
            props["maxSizeBytes"] = int(params["max_size_gb"]) * 1024**3
        if params.get("collation"):
            props["collation"] = params["collation"]
        if params.get("zone_redundant") is not None:
            props["zoneRedundant"] = bool(params["zone_redundant"])
        if params.get("elastic_pool_id"):
            props["elasticPoolId"] = _arm_id(params, "elastic_pool_id")
            body.pop("sku")
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "sql", credentials, body=body)
        if not data:
            return {"status": "accepted", "database_name": params["database_name"]}
        return {"database": _shape(data, self._SQL_DB_FIELDS)}

    def _update_sql_database(self, params: dict, credentials: dict) -> dict:
        body = {}
        if params.get("sku"):
            body["sku"] = {"name": params["sku"]}
        if params.get("max_size_gb") is not None:
            body["properties"] = {"maxSizeBytes": int(params["max_size_gb"]) * 1024**3}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide sku, max_size_gb or tags")
        data = self._arm(
            "PATCH", self._sql_database_path(params), "sql", credentials, body=body
        )
        if not data:
            return {"status": "accepted", "database_name": params["database_name"]}
        return {"database": _shape(data, self._SQL_DB_FIELDS)}

    def _delete_sql_database(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._sql_database_path(params), "sql", credentials)
        return {"status": "accepted", "database_name": params["database_name"]}

    def _list_sql_elastic_pools(self, params: dict, credentials: dict) -> dict:
        pools = self._arm_list(
            self._sql_server_path(params) + "/elasticPools",
            "sql",
            credentials,
            {
                "sku": "sku.name",
                "tier": "sku.tier",
                "capacity": "sku.capacity",
                "state": "properties.state",
                "max_size_bytes": "properties.maxSizeBytes",
                "per_database_min": "properties.perDatabaseSettings.minCapacity",
                "per_database_max": "properties.perDatabaseSettings.maxCapacity",
            },
        )
        return {"elastic_pools": pools}

    def _list_sql_managed_instances(self, params: dict, credentials: dict) -> dict:
        instances = self._arm_list(
            self._collection(params, "Microsoft.Sql/managedInstances"),
            "sql",
            credentials,
            {
                "sku": "sku.name",
                "state": "properties.state",
                "fqdn": "properties.fullyQualifiedDomainName",
                "v_cores": "properties.vCores",
                "storage_size_gb": "properties.storageSizeInGB",
                "subnet_id": "properties.subnetId",
                "administrator_login": "properties.administratorLogin",
            },
        )
        return {"managed_instances": instances}

    def _flexible_server_path(self, params: dict, provider: str) -> str:
        return self._named(params, f"{provider}/flexibleServers", "server_name")

    def _list_flexible_databases(
        self, params: dict, credentials: dict, provider: str, api: str
    ) -> dict:
        databases = self._arm_list(
            self._flexible_server_path(params, provider) + "/databases",
            api,
            credentials,
            {"charset": "properties.charset", "collation": "properties.collation"},
        )
        return {"databases": databases}

    def _list_flexible_rules(
        self, params: dict, credentials: dict, provider: str, api: str
    ) -> dict:
        rules = self._arm_list(
            self._flexible_server_path(params, provider) + "/firewallRules",
            api,
            credentials,
            self._FIREWALL_FIELDS,
        )
        return {"firewall_rules": rules}

    def _flexible_rule_path(self, params: dict, provider: str) -> str:
        return (
            self._flexible_server_path(params, provider)
            + f"/firewallRules/{_seg(params, 'rule_name')}"
        )

    def _create_flexible_rule(
        self, params: dict, credentials: dict, provider: str, api: str
    ) -> dict:
        path = self._flexible_rule_path(params, provider)
        try:
            start = ipaddress.IPv4Address(str(params.get("start_ip_address")))
            end = ipaddress.IPv4Address(str(params.get("end_ip_address")))
        except ValueError as e:
            raise ExecutionError(
                BAD_REQUEST, "start_ip_address and end_ip_address must be IPv4"
            ) from e
        if start > end:
            raise ExecutionError(BAD_REQUEST, "start_ip_address must not exceed end")
        body = {"properties": {"startIpAddress": str(start), "endIpAddress": str(end)}}
        data = self._arm("PUT", path, api, credentials, body=body)
        if not data:
            return {"status": "accepted", "rule_name": params["rule_name"]}
        return {"firewall_rule": _shape(data, self._FIREWALL_FIELDS)}

    def _delete_flexible_rule(
        self, params: dict, credentials: dict, provider: str, api: str
    ) -> dict:
        self._arm(
            "DELETE", self._flexible_rule_path(params, provider), api, credentials
        )
        return {"status": "accepted", "rule_name": params["rule_name"]}

    _PG = ("Microsoft.DBforPostgreSQL", "postgresql_flexible")
    _MYSQL = ("Microsoft.DBforMySQL", "mysql_flexible")

    def _list_postgres_databases(self, params: dict, credentials: dict) -> dict:
        return self._list_flexible_databases(params, credentials, *self._PG)

    def _list_postgres_rules(self, params: dict, credentials: dict) -> dict:
        return self._list_flexible_rules(params, credentials, *self._PG)

    def _create_postgres_rule(self, params: dict, credentials: dict) -> dict:
        return self._create_flexible_rule(params, credentials, *self._PG)

    def _delete_postgres_rule(self, params: dict, credentials: dict) -> dict:
        return self._delete_flexible_rule(params, credentials, *self._PG)

    def _list_mysql_databases(self, params: dict, credentials: dict) -> dict:
        return self._list_flexible_databases(params, credentials, *self._MYSQL)

    def _list_mysql_rules(self, params: dict, credentials: dict) -> dict:
        return self._list_flexible_rules(params, credentials, *self._MYSQL)

    def _create_mysql_rule(self, params: dict, credentials: dict) -> dict:
        return self._create_flexible_rule(params, credentials, *self._MYSQL)

    def _delete_mysql_rule(self, params: dict, credentials: dict) -> dict:
        return self._delete_flexible_rule(params, credentials, *self._MYSQL)

    _COSMOS_PATH = "Microsoft.DocumentDB/databaseAccounts"

    def _cosmos_account_path(self, params: dict) -> str:
        return self._named(params, self._COSMOS_PATH, "account_name")

    def _get_cosmos_account(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._cosmos_account_path(params), "cosmos_db", credentials
        )
        account = _shape(
            data,
            {
                "kind": "kind",
                "document_endpoint": "properties.documentEndpoint",
                "default_consistency_level": (
                    "properties.consistencyPolicy.defaultConsistencyLevel"
                ),
                "public_network_access": "properties.publicNetworkAccess",
                "enable_free_tier": "properties.enableFreeTier",
                "enable_automatic_failover": "properties.enableAutomaticFailover",
                "enable_multiple_write_locations": (
                    "properties.enableMultipleWriteLocations"
                ),
                "disable_local_auth": "properties.disableLocalAuth",
                "backup_type": "properties.backupPolicy.type",
                "capabilities": "properties.capabilities",
            },
        )
        account["locations"] = [
            {
                "name": loc.get("locationName"),
                "failover_priority": loc.get("failoverPriority"),
                "zone_redundant": loc.get("isZoneRedundant"),
            }
            for loc in _pick(data, "properties.locations") or []
        ]
        account["ip_rules"] = [
            r.get("ipAddressOrRange") for r in _pick(data, "properties.ipRules") or []
        ]
        return {"account": account}

    def _list_cosmos_sql_databases(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._cosmos_account_path(params) + "/sqlDatabases",
            "cosmos_db",
            credentials,
        )
        databases = [
            {
                "id": d.get("id"),
                "name": d.get("name"),
                "throughput": _pick(d, "properties.options.throughput"),
                "max_autoscale_throughput": _pick(
                    d, "properties.options.autoscaleSettings.maxThroughput"
                ),
            }
            for d in data.get("value", [])
        ]
        return {"databases": databases}

    def _list_cosmos_sql_containers(self, params: dict, credentials: dict) -> dict:
        path = (
            self._cosmos_account_path(params)
            + f"/sqlDatabases/{_seg(params, 'database_name')}/containers"
        )
        data = self._arm("GET", path, "cosmos_db", credentials)
        containers = [
            {
                "id": c.get("id"),
                "name": c.get("name"),
                "partition_key_paths": _pick(
                    c, "properties.resource.partitionKey.paths"
                )
                or [],
                "default_ttl": _pick(c, "properties.resource.defaultTtl"),
                "indexing_mode": _pick(
                    c, "properties.resource.indexingPolicy.indexingMode"
                ),
                "throughput": _pick(c, "properties.options.throughput"),
            }
            for c in data.get("value", [])
        ]
        return {"containers": containers}

    _REDIS_FIELDS = {
        "host_name": "properties.hostName",
        "port": "properties.port",
        "ssl_port": "properties.sslPort",
        "sku": "properties.sku.name",
        "family": "properties.sku.family",
        "capacity": "properties.sku.capacity",
        "redis_version": "properties.redisVersion",
        "non_ssl_port_enabled": "properties.enableNonSslPort",
        "minimum_tls_version": "properties.minimumTlsVersion",
        "public_network_access": "properties.publicNetworkAccess",
        "shard_count": "properties.shardCount",
        "replicas_per_primary": "properties.replicasPerPrimary",
        "zones": "zones",
    }

    def _redis_path(self, params: dict) -> str:
        return self._named(params, "Microsoft.Cache/redis", "cache_name")

    def _get_redis_cache(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._redis_path(params), "redis", credentials)
        # properties.accessKeys: present on create responses; never returned.
        return {"cache": _shape(data, self._REDIS_FIELDS)}

    def _reboot_redis_cache(self, params: dict, credentials: dict) -> dict:
        reboot_type = params.get("reboot_type", "AllNodes")
        if reboot_type not in ("PrimaryNode", "SecondaryNode", "AllNodes"):
            raise ExecutionError(
                BAD_REQUEST,
                "reboot_type must be PrimaryNode, SecondaryNode or AllNodes",
            )
        body = {"rebootType": reboot_type}
        if params.get("shard_id") is not None:
            body["shardId"] = int(params["shard_id"])
        data = self._arm(
            "POST",
            self._redis_path(params) + "/forceReboot",
            "redis",
            credentials,
            body=body,
        )
        return {"status": "accepted", "message": data.get("message")}

    # --- Cost exports and usage, Defender actions, Advisor suppressions ---

    def _list_cost_exports(self, params: dict, credentials: dict) -> dict:
        scope = self._cost_scope(params)
        exports = self._arm_list(
            f"{scope}/providers/Microsoft.CostManagement/exports",
            "cost_management",
            credentials,
            {
                "schedule_status": "properties.schedule.status",
                "recurrence": "properties.schedule.recurrence",
                "export_type": "properties.definition.type",
                "timeframe": "properties.definition.timeframe",
                "format": "properties.format",
                "destination_id": "properties.deliveryInfo.destination.resourceId",
                "destination_container": "properties.deliveryInfo.destination.container",
                "next_run_estimate": "properties.nextRunTimeEstimate",
            },
        )
        return {"exports": exports}

    def _run_cost_export(self, params: dict, credentials: dict) -> dict:
        scope = self._cost_scope(params)
        name = _seg(params, "export_name")
        self._arm(
            "POST",
            f"{scope}/providers/Microsoft.CostManagement/exports/{name}/run",
            "cost_management",
            credentials,
        )
        return {"status": "accepted", "message": f"Export {name} started"}

    def _list_usage_details(self, params: dict, credentials: dict) -> dict:
        scope = self._cost_scope(params)
        query = {}
        if params.get("filter"):
            query["$filter"] = params["filter"]
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 1000)
        metric = params.get("metric")
        if metric:
            if metric not in ("actualcost", "amortizedcost", "usage"):
                raise ExecutionError(
                    BAD_REQUEST, "metric must be actualcost, amortizedcost or usage"
                )
            query["metric"] = metric
        data = self._arm(
            "GET",
            f"{scope}/providers/Microsoft.Consumption/usageDetails",
            "consumption",
            credentials,
            query,
        )
        rows = []
        for u in data.get("value", []):
            props = u.get("properties") or {}
            rows.append(
                {
                    "date": props.get("date"),
                    "resource_id": props.get("resourceId") or props.get("instanceName"),
                    "resource_group": props.get("resourceGroup"),
                    "meter_category": props.get("meterCategory")
                    or _pick(props, "meterDetails.meterCategory"),
                    "meter_name": props.get("meterName")
                    or _pick(props, "meterDetails.meterName"),
                    "quantity": props.get("quantity"),
                    "cost": props.get("costInBillingCurrency", props.get("cost")),
                    "currency": props.get("billingCurrencyCode")
                    or props.get("billingCurrency"),
                    "charge_type": props.get("chargeType"),
                }
            )
        return {
            "usage_details": rows,
            "kind": (data.get("value") or [{}])[0].get("kind"),
        }

    _ALERT_ACTIONS = {
        "Active": "activate",
        "InProgress": "inProgress",
        "Resolved": "resolve",
        "Dismissed": "dismiss",
    }

    def _update_security_alert(self, params: dict, credentials: dict) -> dict:
        alert = _arm_id(params, "alert_id")
        if "/providers/microsoft.security/locations/" not in alert.lower():
            raise ExecutionError(
                BAD_REQUEST, "alert_id must be a Defender alert ID from list_alerts"
            )
        action = self._ALERT_ACTIONS.get(params.get("state"))
        if not action:
            raise ExecutionError(
                BAD_REQUEST, f"state must be one of {', '.join(self._ALERT_ACTIONS)}"
            )
        self._arm("POST", f"{alert}/{action}", "security_alerts", credentials)
        return {"status": "updated", "state": params["state"]}

    def _list_security_pricings(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        data = self._arm(
            "GET",
            f"/subscriptions/{sub}/providers/Microsoft.Security/pricings",
            "security_pricings",
            credentials,
        )
        pricings = [
            {
                "name": p.get("name"),
                "pricing_tier": _pick(p, "properties.pricingTier"),
                "sub_plan": _pick(p, "properties.subPlan"),
                "free_trial_remaining": _pick(p, "properties.freeTrialRemainingTime"),
                "enablement_time": _pick(p, "properties.enablementTime"),
                "deprecated": _pick(p, "properties.deprecated"),
            }
            for p in data.get("value", [])
        ]
        return {"pricings": pricings}

    def _update_security_pricing(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        name = _seg(params, "pricing_name")
        tier = params.get("pricing_tier")
        if tier not in ("Free", "Standard"):
            raise ExecutionError(BAD_REQUEST, "pricing_tier must be Free or Standard")
        props = {"pricingTier": tier}
        if params.get("sub_plan"):
            props["subPlan"] = params["sub_plan"]
        data = self._arm(
            "PUT",
            f"/subscriptions/{sub}/providers/Microsoft.Security/pricings/{name}",
            "security_pricings",
            credentials,
            body={"properties": props},
        )
        return {
            "pricing": {
                "name": data.get("name"),
                "pricing_tier": _pick(data, "properties.pricingTier"),
                "sub_plan": _pick(data, "properties.subPlan"),
            }
        }

    def _list_advisor_suppressions(self, params: dict, credentials: dict) -> dict:
        sub = _seg(params, "subscription_id")
        data = self._arm(
            "GET",
            f"/subscriptions/{sub}/providers/Microsoft.Advisor/suppressions",
            "advisor",
            credentials,
        )
        suppressions = [
            {
                "id": s.get("id"),
                "name": s.get("name"),
                "ttl": _pick(s, "properties.ttl"),
                "expiration_time": _pick(s, "properties.expirationTimeStamp"),
                "suppression_id": _pick(s, "properties.suppressionId"),
            }
            for s in data.get("value", [])
        ]
        return {"suppressions": suppressions}

    def _suppression_path(self, params: dict) -> str:
        rec = _arm_id(params, "recommendation_id")
        if "/providers/microsoft.advisor/recommendations/" not in rec.lower():
            raise ExecutionError(
                BAD_REQUEST, "recommendation_id must come from list_recommendations"
            )
        return f"{rec}/suppressions/{_seg(params, 'suppression_name')}"

    def _suppress_recommendation(self, params: dict, credentials: dict) -> dict:
        path = self._suppression_path(params)
        props = {}
        days = params.get("days")
        if days is not None:
            if (
                not isinstance(days, int)
                or isinstance(days, bool)
                or not 1 <= days <= 365
            ):
                raise ExecutionError(BAD_REQUEST, "days must be 1 to 365")
            props["ttl"] = f"{days}.00:00:00"
        data = self._arm(
            "PUT", path, "advisor", credentials, body={"properties": props}
        )
        return {
            "suppression": {
                "id": data.get("id"),
                "name": data.get("name"),
                "ttl": _pick(data, "properties.ttl"),
            }
        }

    def _delete_advisor_suppression(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._suppression_path(params), "advisor", credentials)
        return {"status": "deleted", "suppression_name": params["suppression_name"]}

    # --- Messaging (Event Hubs, Service Bus, Event Grid) ---

    def _nested(
        self, params: dict, provider_path: str, name_key: str, *children
    ) -> str:
        path = self._named(params, provider_path, name_key)
        for collection, key in children:
            path += f"/{collection}/{_seg(params, key)}"
        return path

    _EH_PATH = "Microsoft.EventHub/namespaces"
    _SB_PATH = "Microsoft.ServiceBus/namespaces"
    _NAMESPACE_FIELDS = {
        "sku": "sku.name",
        "capacity": "sku.capacity",
        "status": "properties.status",
        "endpoint": "properties.serviceBusEndpoint",
        "zone_redundant": "properties.zoneRedundant",
        "created_at": "properties.createdAt",
    }
    _EVENT_HUB_FIELDS = {
        "partition_count": "properties.partitionCount",
        "retention_days": "properties.messageRetentionInDays",
        "status": "properties.status",
        "created_at": "properties.createdAt",
    }
    _SB_QUEUE_FIELDS = {
        "status": "properties.status",
        "message_count": "properties.messageCount",
        "active_messages": "properties.countDetails.activeMessageCount",
        "dead_letter_messages": "properties.countDetails.deadLetterMessageCount",
        "max_size_mb": "properties.maxSizeInMegabytes",
        "lock_duration": "properties.lockDuration",
        "max_delivery_count": "properties.maxDeliveryCount",
        "requires_session": "properties.requiresSession",
    }
    _SB_TOPIC_FIELDS = {
        "status": "properties.status",
        "subscription_count": "properties.subscriptionCount",
        "max_size_mb": "properties.maxSizeInMegabytes",
        "size_bytes": "properties.sizeInBytes",
    }
    _SB_SUBSCRIPTION_FIELDS = {
        "status": "properties.status",
        "message_count": "properties.messageCount",
        "active_messages": "properties.countDetails.activeMessageCount",
        "dead_letter_messages": "properties.countDetails.deadLetterMessageCount",
        "lock_duration": "properties.lockDuration",
        "max_delivery_count": "properties.maxDeliveryCount",
    }

    def _list_eh_namespaces(self, params: dict, credentials: dict) -> dict:
        namespaces = self._arm_list(
            self._collection(params, self._EH_PATH),
            "event_hubs",
            credentials,
            {**self._NAMESPACE_FIELDS, "kafka_enabled": "properties.kafkaEnabled"},
        )
        return {"namespaces": namespaces}

    def _get_eh_namespace(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._named(params, self._EH_PATH, "namespace_name"),
            "event_hubs",
            credentials,
        )
        fields = {**self._NAMESPACE_FIELDS, "kafka_enabled": "properties.kafkaEnabled"}
        return {"namespace": _shape(data, fields)}

    def _list_event_hubs(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._EH_PATH, "namespace_name") + "/eventhubs"
        hubs = self._arm_list(path, "event_hubs", credentials, self._EVENT_HUB_FIELDS)
        return {"event_hubs": hubs}

    def _create_event_hub(self, params: dict, credentials: dict) -> dict:
        path = self._nested(
            params, self._EH_PATH, "namespace_name", ("eventhubs", "hub_name")
        )
        props = {}
        if params.get("partition_count") is not None:
            props["partitionCount"] = int(params["partition_count"])
        if params.get("retention_days") is not None:
            props["messageRetentionInDays"] = int(params["retention_days"])
        data = self._arm(
            "PUT", path, "event_hubs", credentials, body={"properties": props}
        )
        return {"event_hub": _shape(data, self._EVENT_HUB_FIELDS)}

    def _delete_event_hub(self, params: dict, credentials: dict) -> dict:
        path = self._nested(
            params, self._EH_PATH, "namespace_name", ("eventhubs", "hub_name")
        )
        self._arm("DELETE", path, "event_hubs", credentials)
        return {"status": "deleted", "hub_name": params["hub_name"]}

    def _consumer_group_path(self, params: dict, with_name: bool) -> str:
        path = self._nested(
            params, self._EH_PATH, "namespace_name", ("eventhubs", "hub_name")
        )
        path += "/consumergroups"
        if with_name:
            path += f"/{_seg(params, 'consumer_group_name')}"
        return path

    def _list_consumer_groups(self, params: dict, credentials: dict) -> dict:
        groups = self._arm_list(
            self._consumer_group_path(params, False),
            "event_hubs",
            credentials,
            {
                "user_metadata": "properties.userMetadata",
                "created_at": "properties.createdAt",
            },
        )
        return {"consumer_groups": groups}

    def _create_consumer_group(self, params: dict, credentials: dict) -> dict:
        props = {}
        if params.get("user_metadata"):
            props["userMetadata"] = params["user_metadata"]
        data = self._arm(
            "PUT",
            self._consumer_group_path(params, True),
            "event_hubs",
            credentials,
            body={"properties": props},
        )
        return {
            "consumer_group": _shape(data, {"user_metadata": "properties.userMetadata"})
        }

    def _delete_consumer_group(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE", self._consumer_group_path(params, True), "event_hubs", credentials
        )
        return {
            "status": "deleted",
            "consumer_group_name": params["consumer_group_name"],
        }

    def _list_sb_namespaces(self, params: dict, credentials: dict) -> dict:
        namespaces = self._arm_list(
            self._collection(params, self._SB_PATH),
            "service_bus",
            credentials,
            self._NAMESPACE_FIELDS,
        )
        return {"namespaces": namespaces}

    def _get_sb_namespace(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._named(params, self._SB_PATH, "namespace_name"),
            "service_bus",
            credentials,
        )
        return {"namespace": _shape(data, self._NAMESPACE_FIELDS)}

    @staticmethod
    def _sb_entity_props(params: dict) -> dict:
        props = {}
        if params.get("max_size_mb") is not None:
            props["maxSizeInMegabytes"] = int(params["max_size_mb"])
        if params.get("default_message_ttl"):
            props["defaultMessageTimeToLive"] = params["default_message_ttl"]
        if params.get("enable_partitioning") is not None:
            props["enablePartitioning"] = bool(params["enable_partitioning"])
        return props

    def _sb_queue_path(self, params: dict) -> str:
        return self._nested(
            params, self._SB_PATH, "namespace_name", ("queues", "queue_name")
        )

    def _list_sb_queues(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._SB_PATH, "namespace_name") + "/queues"
        queues = self._arm_list(path, "service_bus", credentials, self._SB_QUEUE_FIELDS)
        return {"queues": queues}

    def _get_sb_queue(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._sb_queue_path(params), "service_bus", credentials)
        return {"queue": _shape(data, self._SB_QUEUE_FIELDS)}

    def _create_sb_queue(self, params: dict, credentials: dict) -> dict:
        props = self._sb_entity_props(params)
        if params.get("lock_duration"):
            props["lockDuration"] = params["lock_duration"]
        if params.get("max_delivery_count") is not None:
            props["maxDeliveryCount"] = int(params["max_delivery_count"])
        if params.get("requires_session") is not None:
            props["requiresSession"] = bool(params["requires_session"])
        if params.get("dead_letter_on_expiration") is not None:
            props["deadLetteringOnMessageExpiration"] = bool(
                params["dead_letter_on_expiration"]
            )
        data = self._arm(
            "PUT",
            self._sb_queue_path(params),
            "service_bus",
            credentials,
            body={"properties": props},
        )
        return {"queue": _shape(data, self._SB_QUEUE_FIELDS)}

    def _delete_sb_queue(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._sb_queue_path(params), "service_bus", credentials)
        return {"status": "deleted", "queue_name": params["queue_name"]}

    def _sb_topic_path(self, params: dict) -> str:
        return self._nested(
            params, self._SB_PATH, "namespace_name", ("topics", "topic_name")
        )

    def _list_sb_topics(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._SB_PATH, "namespace_name") + "/topics"
        topics = self._arm_list(path, "service_bus", credentials, self._SB_TOPIC_FIELDS)
        return {"topics": topics}

    def _create_sb_topic(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "PUT",
            self._sb_topic_path(params),
            "service_bus",
            credentials,
            body={"properties": self._sb_entity_props(params)},
        )
        return {"topic": _shape(data, self._SB_TOPIC_FIELDS)}

    def _delete_sb_topic(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._sb_topic_path(params), "service_bus", credentials)
        return {"status": "deleted", "topic_name": params["topic_name"]}

    def _sb_subscription_path(self, params: dict) -> str:
        return (
            self._sb_topic_path(params)
            + f"/subscriptions/{_seg(params, 'subscription_name')}"
        )

    def _list_sb_subscriptions(self, params: dict, credentials: dict) -> dict:
        subs = self._arm_list(
            self._sb_topic_path(params) + "/subscriptions",
            "service_bus",
            credentials,
            self._SB_SUBSCRIPTION_FIELDS,
        )
        return {"subscriptions": subs}

    def _create_sb_subscription(self, params: dict, credentials: dict) -> dict:
        props = {}
        if params.get("lock_duration"):
            props["lockDuration"] = params["lock_duration"]
        if params.get("max_delivery_count") is not None:
            props["maxDeliveryCount"] = int(params["max_delivery_count"])
        if params.get("requires_session") is not None:
            props["requiresSession"] = bool(params["requires_session"])
        if params.get("default_message_ttl"):
            props["defaultMessageTimeToLive"] = params["default_message_ttl"]
        if params.get("forward_to"):
            props["forwardTo"] = params["forward_to"]
        data = self._arm(
            "PUT",
            self._sb_subscription_path(params),
            "service_bus",
            credentials,
            body={"properties": props},
        )
        return {"subscription": _shape(data, self._SB_SUBSCRIPTION_FIELDS)}

    def _delete_sb_subscription(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "DELETE", self._sb_subscription_path(params), "service_bus", credentials
        )
        return {"status": "deleted", "subscription_name": params["subscription_name"]}

    _EG_TOPIC_FIELDS = {
        "endpoint": "properties.endpoint",
        "input_schema": "properties.inputSchema",
        "public_network_access": "properties.publicNetworkAccess",
    }

    def _list_eg_topics(self, params: dict, credentials: dict) -> dict:
        topics = self._arm_list(
            self._collection(params, "Microsoft.EventGrid/topics"),
            "event_grid",
            credentials,
            self._EG_TOPIC_FIELDS,
        )
        return {"topics": topics}

    def _list_eg_system_topics(self, params: dict, credentials: dict) -> dict:
        topics = self._arm_list(
            self._collection(params, "Microsoft.EventGrid/systemTopics"),
            "event_grid",
            credentials,
            {
                "source": "properties.source",
                "topic_type": "properties.topicType",
                "metric_resource_id": "properties.metricResourceId",
            },
        )
        return {"system_topics": topics}

    def _list_eg_domains(self, params: dict, credentials: dict) -> dict:
        domains = self._arm_list(
            self._collection(params, "Microsoft.EventGrid/domains"),
            "event_grid",
            credentials,
            self._EG_TOPIC_FIELDS,
        )
        return {"domains": domains}

    _EG_SUBSCRIPTION_FIELDS = {
        "topic": "properties.topic",
        "destination_type": "properties.destination.endpointType",
        "endpoint_base_url": "properties.destination.properties.endpointBaseUrl",
        "destination_resource_id": "properties.destination.properties.resourceId",
        "included_event_types": "properties.filter.includedEventTypes",
        "subject_begins_with": "properties.filter.subjectBeginsWith",
        "event_delivery_schema": "properties.eventDeliverySchema",
    }

    def _list_eg_subscriptions(self, params: dict, credentials: dict) -> dict:
        source = _arm_id(params, "source_id")
        subs = self._arm_list(
            f"{source}/providers/Microsoft.EventGrid/eventSubscriptions",
            "event_grid",
            credentials,
            self._EG_SUBSCRIPTION_FIELDS,
        )
        return {"event_subscriptions": subs}

    def _delete_eg_subscription(self, params: dict, credentials: dict) -> dict:
        source = _arm_id(params, "source_id")
        name = _seg(params, "event_subscription_name")
        self._arm(
            "DELETE",
            f"{source}/providers/Microsoft.EventGrid/eventSubscriptions/{name}",
            "event_grid",
            credentials,
        )
        return {"status": "accepted", "event_subscription_name": name}

    # --- Integration (Logic Apps, Data Factory, API Management) ---

    _LOGIC_PATH = "Microsoft.Logic/workflows"
    _LOGIC_FIELDS = {
        "state": "properties.state",
        "version": "properties.version",
        "access_endpoint": "properties.accessEndpoint",
        "created_time": "properties.createdTime",
        "changed_time": "properties.changedTime",
        "integration_account_id": "properties.integrationAccount.id",
    }
    _LOGIC_RUN_FIELDS = {
        "status": "properties.status",
        "start_time": "properties.startTime",
        "end_time": "properties.endTime",
        "trigger_name": "properties.trigger.name",
        "error_code": "properties.code",
        "correlation_id": "properties.correlation.clientTrackingId",
    }

    @staticmethod
    def _workflow_summary(data: dict) -> dict:
        out = _shape(data, AzureAdapter._LOGIC_FIELDS)
        definition = _pick(data, "properties.definition") or {}
        # definition bodies can carry inline auth headers; only names are shaped.
        out["trigger_names"] = sorted((definition.get("triggers") or {}).keys())
        out["action_names"] = sorted((definition.get("actions") or {}).keys())
        return out

    def _list_logic_workflows(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 1000)
        data = self._arm(
            "GET",
            self._collection(params, self._LOGIC_PATH),
            "logic",
            credentials,
            query,
        )
        return {"workflows": [self._workflow_summary(w) for w in data.get("value", [])]}

    def _logic_path(self, params: dict) -> str:
        return self._named(params, self._LOGIC_PATH, "workflow_name")

    def _get_logic_workflow(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._logic_path(params), "logic", credentials)
        return {"workflow": self._workflow_summary(data)}

    def _enable_logic_workflow(self, params: dict, credentials: dict) -> dict:
        self._arm("POST", self._logic_path(params) + "/enable", "logic", credentials)
        return {"status": "enabled", "workflow_name": params["workflow_name"]}

    def _disable_logic_workflow(self, params: dict, credentials: dict) -> dict:
        self._arm("POST", self._logic_path(params) + "/disable", "logic", credentials)
        return {"status": "disabled", "workflow_name": params["workflow_name"]}

    def _list_logic_runs(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 250)
        status = params.get("status")
        if status:
            if status not in ("Running", "Succeeded", "Failed", "Cancelled", "Waiting"):
                raise ExecutionError(
                    BAD_REQUEST,
                    "status must be Running, Succeeded, Failed, Cancelled or Waiting",
                )
            query["$filter"] = f"status eq '{status}'"
        runs = self._arm_list(
            self._logic_path(params) + "/runs",
            "logic",
            credentials,
            self._LOGIC_RUN_FIELDS,
            query,
        )
        return {"runs": runs}

    def _logic_run_path(self, params: dict) -> str:
        return self._logic_path(params) + f"/runs/{_seg(params, 'run_name')}"

    def _get_logic_run(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._logic_run_path(params), "logic", credentials)
        run = _shape(data, self._LOGIC_RUN_FIELDS)
        run["error_message"] = _pick(data, "properties.error.message")
        return {"run": run}

    def _cancel_logic_run(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "POST", self._logic_run_path(params) + "/cancel", "logic", credentials
        )
        return {"status": "cancelled", "run_name": params["run_name"]}

    def _list_logic_triggers(self, params: dict, credentials: dict) -> dict:
        triggers = self._arm_list(
            self._logic_path(params) + "/triggers",
            "logic",
            credentials,
            {
                "state": "properties.state",
                "last_execution_time": "properties.lastExecutionTime",
                "next_execution_time": "properties.nextExecutionTime",
                "recurrence_frequency": "properties.recurrence.frequency",
                "recurrence_interval": "properties.recurrence.interval",
            },
        )
        return {"triggers": triggers}

    def _run_logic_trigger(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "trigger_name")
        self._arm(
            "POST",
            self._logic_path(params) + f"/triggers/{name}/run",
            "logic",
            credentials,
        )
        return {"status": "accepted", "trigger_name": params["trigger_name"]}

    _ADF_PATH = "Microsoft.DataFactory/factories"
    _ADF_RUN_FIELDS = (
        ("run_id", "runId"),
        ("pipeline_name", "pipelineName"),
        ("status", "status"),
        ("run_start", "runStart"),
        ("run_end", "runEnd"),
        ("duration_ms", "durationInMs"),
        ("message", "message"),
        ("invoked_by", "invokedBy.name"),
        ("is_latest", "isLatest"),
    )

    @classmethod
    def _shape_adf_run(cls, run: dict) -> dict:
        return {key: _pick(run, path) for key, path in cls._ADF_RUN_FIELDS}

    def _adf_path(self, params: dict) -> str:
        return self._named(params, self._ADF_PATH, "factory_name")

    def _list_data_factories(self, params: dict, credentials: dict) -> dict:
        factories = self._arm_list(
            self._collection(params, self._ADF_PATH),
            "data_factory",
            credentials,
            {
                "version": "properties.version",
                "create_time": "properties.createTime",
                "repo_type": "properties.repoConfiguration.type",
                "public_network_access": "properties.publicNetworkAccess",
            },
        )
        return {"factories": factories}

    def _list_adf_pipelines(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._adf_path(params) + "/pipelines", "data_factory", credentials
        )
        pipelines = [
            {
                "id": p.get("id"),
                "name": p.get("name"),
                "description": _pick(p, "properties.description"),
                "folder": _pick(p, "properties.folder.name"),
                "parameters": sorted((_pick(p, "properties.parameters") or {}).keys()),
                "activity_count": len(_pick(p, "properties.activities") or []),
            }
            for p in data.get("value", [])
        ]
        return {"pipelines": pipelines}

    def _create_adf_run(self, params: dict, credentials: dict) -> dict:
        path = self._adf_path(params) + f"/pipelines/{_seg(params, 'pipeline_name')}"
        run_params = params.get("parameters") or {}
        if not isinstance(run_params, dict):
            raise ExecutionError(BAD_REQUEST, "parameters must be an object")
        data = self._arm(
            "POST", path + "/createRun", "data_factory", credentials, body=run_params
        )
        return {"run_id": data.get("runId")}

    def _adf_run_path(self, params: dict) -> str:
        return self._adf_path(params) + f"/pipelineruns/{_seg(params, 'run_id')}"

    def _get_adf_run(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._adf_run_path(params), "data_factory", credentials)
        return {"run": self._shape_adf_run(data)}

    def _query_adf_runs(self, params: dict, credentials: dict) -> dict:
        for key in ("last_updated_after", "last_updated_before"):
            if not params.get(key):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
        body = {
            "lastUpdatedAfter": params["last_updated_after"],
            "lastUpdatedBefore": params["last_updated_before"],
            "orderBy": [{"orderBy": "RunStart", "order": "DESC"}],
        }
        filters = []
        if params.get("pipeline_name"):
            filters.append(
                {
                    "operand": "PipelineName",
                    "operator": "Equals",
                    "values": [params["pipeline_name"]],
                }
            )
        if params.get("status"):
            filters.append(
                {
                    "operand": "Status",
                    "operator": "Equals",
                    "values": [params["status"]],
                }
            )
        if filters:
            body["filters"] = filters
        if params.get("continuation_token"):
            body["continuationToken"] = params["continuation_token"]
        data = self._arm(
            "POST",
            self._adf_path(params) + "/queryPipelineRuns",
            "data_factory",
            credentials,
            body=body,
        )
        return {
            "runs": [self._shape_adf_run(r) for r in data.get("value", [])],
            "continuation_token": data.get("continuationToken"),
        }

    def _cancel_adf_run(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("recursive"):
            query["isRecursive"] = "true"
        self._arm(
            "POST",
            self._adf_run_path(params) + "/cancel",
            "data_factory",
            credentials,
            query,
        )
        return {"status": "cancelled", "run_id": params["run_id"]}

    def _list_adf_triggers(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._adf_path(params) + "/triggers", "data_factory", credentials
        )
        triggers = [
            {
                "id": t.get("id"),
                "name": t.get("name"),
                "trigger_type": _pick(t, "properties.type"),
                "runtime_state": _pick(t, "properties.runtimeState"),
                "pipelines": [
                    _pick(p, "pipelineReference.referenceName")
                    for p in _pick(t, "properties.pipelines") or []
                ],
            }
            for t in data.get("value", [])
        ]
        return {"triggers": triggers}

    def _adf_trigger_action(self, params: dict, credentials: dict, action: str):
        path = self._adf_path(params) + f"/triggers/{_seg(params, 'trigger_name')}"
        self._arm("POST", f"{path}/{action}", "data_factory", credentials)
        return {
            "status": "accepted",
            "message": f"{action} trigger {params['trigger_name']}",
        }

    def _start_adf_trigger(self, params: dict, credentials: dict) -> dict:
        return self._adf_trigger_action(params, credentials, "start")

    def _stop_adf_trigger(self, params: dict, credentials: dict) -> dict:
        return self._adf_trigger_action(params, credentials, "stop")

    _APIM_PATH = "Microsoft.ApiManagement/service"
    _APIM_FIELDS = {
        "sku": "sku.name",
        "capacity": "sku.capacity",
        "gateway_url": "properties.gatewayUrl",
        "portal_url": "properties.developerPortalUrl",
        "management_url": "properties.managementApiUrl",
        "publisher_email": "properties.publisherEmail",
        "virtual_network_type": "properties.virtualNetworkType",
    }
    _APIM_API_FIELDS = {
        "display_name": "properties.displayName",
        "path": "properties.path",
        "protocols": "properties.protocols",
        "service_url": "properties.serviceUrl",
        "api_revision": "properties.apiRevision",
        "is_current": "properties.isCurrent",
        "subscription_required": "properties.subscriptionRequired",
    }

    def _apim_path(self, params: dict) -> str:
        return self._named(params, self._APIM_PATH, "service_name")

    def _list_apim_services(self, params: dict, credentials: dict) -> dict:
        services = self._arm_list(
            self._collection(params, self._APIM_PATH),
            "api_management",
            credentials,
            self._APIM_FIELDS,
        )
        return {"services": services}

    def _get_apim_service(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._apim_path(params), "api_management", credentials)
        return {"service": _shape(data, self._APIM_FIELDS)}

    def _apim_list(self, params: dict, credentials: dict, child: str, fields: dict):
        query = {}
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 1000)
        return self._arm_list(
            f"{self._apim_path(params)}/{child}",
            "api_management",
            credentials,
            fields,
            query,
        )

    def _list_apim_apis(self, params: dict, credentials: dict) -> dict:
        return {
            "apis": self._apim_list(params, credentials, "apis", self._APIM_API_FIELDS)
        }

    def _apim_api_path(self, params: dict) -> str:
        return self._apim_path(params) + f"/apis/{_seg(params, 'api_id')}"

    def _get_apim_api(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._apim_api_path(params), "api_management", credentials
        )
        return {"api": _shape(data, self._APIM_API_FIELDS)}

    def _list_apim_operations(self, params: dict, credentials: dict) -> dict:
        operations = self._arm_list(
            self._apim_api_path(params) + "/operations",
            "api_management",
            credentials,
            {
                "display_name": "properties.displayName",
                "method": "properties.method",
                "url_template": "properties.urlTemplate",
            },
        )
        return {"operations": operations}

    def _delete_apim_api(self, params: dict, credentials: dict) -> dict:
        query = {"deleteRevisions": "true"} if params.get("delete_revisions") else None
        self._do_request(
            "DELETE",
            self._apim_api_path(params),
            credentials,
            params={"api-version": API_VERSIONS["api_management"], **(query or {})},
            headers={"If-Match": "*"},
        )
        return {"status": "deleted", "api_id": params["api_id"]}

    def _list_apim_products(self, params: dict, credentials: dict) -> dict:
        products = self._apim_list(
            params,
            credentials,
            "products",
            {
                "display_name": "properties.displayName",
                "state": "properties.state",
                "subscription_required": "properties.subscriptionRequired",
                "approval_required": "properties.approvalRequired",
                "subscriptions_limit": "properties.subscriptionsLimit",
            },
        )
        return {"products": products}

    def _list_apim_subscriptions(self, params: dict, credentials: dict) -> dict:
        # properties.primaryKey/secondaryKey: subscription keys, never shaped.
        subscriptions = self._apim_list(
            params,
            credentials,
            "subscriptions",
            {
                "display_name": "properties.displayName",
                "state": "properties.state",
                "scope": "properties.scope",
                "owner_id": "properties.ownerId",
                "created_date": "properties.createdDate",
                "expiration_date": "properties.expirationDate",
            },
        )
        return {"subscriptions": subscriptions}

    def _list_apim_backends(self, params: dict, credentials: dict) -> dict:
        # properties.credentials: backend auth headers and secrets, never shaped.
        backends = self._apim_list(
            params,
            credentials,
            "backends",
            {
                "url": "properties.url",
                "protocol": "properties.protocol",
                "title": "properties.title",
                "resource_id": "properties.resourceId",
            },
        )
        return {"backends": backends}

    # --- Operations (Automation, Backup, CDN and Front Door, analytics) ---

    _AUTOMATION_PATH = "Microsoft.Automation/automationAccounts"
    _AUTOMATION_JOB_FIELDS = {
        "runbook": "properties.runbook.name",
        "status": "properties.status",
        "status_details": "properties.statusDetails",
        "run_on": "properties.runOn",
        "start_time": "properties.startTime",
        "end_time": "properties.endTime",
        "creation_time": "properties.creationTime",
        "job_id": "properties.jobId",
        "exception": "properties.exception",
    }

    def _automation_path(self, params: dict) -> str:
        return self._named(params, self._AUTOMATION_PATH, "account_name")

    def _list_automation_accounts(self, params: dict, credentials: dict) -> dict:
        accounts = self._arm_list(
            self._collection(params, self._AUTOMATION_PATH),
            "automation",
            credentials,
            {
                "sku": "properties.sku.name",
                "state": "properties.state",
                "public_network_access": "properties.publicNetworkAccess",
            },
        )
        return {"accounts": accounts}

    def _list_runbooks(self, params: dict, credentials: dict) -> dict:
        runbooks = self._arm_list(
            self._automation_path(params) + "/runbooks",
            "automation",
            credentials,
            {
                "runbook_type": "properties.runbookType",
                "state": "properties.state",
                "description": "properties.description",
                "last_modified_time": "properties.lastModifiedTime",
            },
        )
        return {"runbooks": runbooks}

    def _start_runbook(self, params: dict, credentials: dict) -> dict:
        runbook = params.get("runbook_name")
        if not runbook:
            raise ExecutionError(BAD_REQUEST, "runbook_name is required")
        job_name = params.get("job_name") or str(uuid.uuid4())
        path = self._automation_job_path({**params, "job_name": job_name})
        run_params = params.get("parameters") or {}
        if not isinstance(run_params, dict):
            raise ExecutionError(BAD_REQUEST, "parameters must be an object")
        props = {
            "runbook": {"name": runbook},
            "parameters": {k: str(v) for k, v in run_params.items()},
        }
        if params.get("run_on"):
            props["runOn"] = params["run_on"]
        data = self._arm(
            "PUT", path, "automation", credentials, body={"properties": props}
        )
        job = _shape(data, self._AUTOMATION_JOB_FIELDS)
        job["name"] = job["name"] or job_name
        return {"job": job}

    def _list_automation_jobs(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("runbook_name"):
            name = str(params["runbook_name"]).replace("'", "''")
            query["$filter"] = f"properties/runbook/name eq '{name}'"
        jobs = self._arm_list(
            self._automation_path(params) + "/jobs",
            "automation",
            credentials,
            self._AUTOMATION_JOB_FIELDS,
            query,
        )
        return {"jobs": jobs}

    def _automation_job_path(self, params: dict) -> str:
        return self._automation_path(params) + f"/jobs/{_seg(params, 'job_name')}"

    def _get_automation_job(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._automation_job_path(params), "automation", credentials
        )
        return {"job": _shape(data, self._AUTOMATION_JOB_FIELDS)}

    def _stop_automation_job(self, params: dict, credentials: dict) -> dict:
        self._arm(
            "POST",
            self._automation_job_path(params) + "/stop",
            "automation",
            credentials,
        )
        return {"status": "stopping", "job_name": params["job_name"]}

    def _list_job_streams(self, params: dict, credentials: dict) -> dict:
        query = {}
        stream_type = params.get("stream_type")
        if stream_type:
            allowed = ("Output", "Error", "Warning", "Verbose", "Debug", "Progress")
            if stream_type not in allowed:
                raise ExecutionError(
                    BAD_REQUEST, f"stream_type must be one of {', '.join(allowed)}"
                )
            query["$filter"] = f"properties/streamType eq '{stream_type}'"
        data = self._arm(
            "GET",
            self._automation_job_path(params) + "/streams",
            "automation",
            credentials,
            query,
        )
        streams = [
            {
                "stream_id": _pick(s, "properties.jobStreamId"),
                "stream_type": _pick(s, "properties.streamType"),
                "time": _pick(s, "properties.time"),
                "summary": _pick(s, "properties.summary"),
            }
            for s in data.get("value", [])
        ]
        return {"streams": streams}

    _RECOVERY_PATH = "Microsoft.RecoveryServices/vaults"
    _VAULT_FIELDS = {
        "sku": "sku.name",
        "redundancy": "properties.redundancySettings.standardTierStorageRedundancy",
        "public_network_access": "properties.publicNetworkAccess",
        "immutability": "properties.securitySettings.immutabilitySettings.state",
    }

    def _recovery_path(self, params: dict) -> str:
        return self._named(params, self._RECOVERY_PATH, "vault_name")

    def _list_recovery_vaults(self, params: dict, credentials: dict) -> dict:
        vaults = self._arm_list(
            self._collection(params, self._RECOVERY_PATH),
            "recovery_services",
            credentials,
            self._VAULT_FIELDS,
        )
        return {"vaults": vaults}

    def _get_recovery_vault(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._recovery_path(params), "recovery_services", credentials
        )
        return {"vault": _shape(data, self._VAULT_FIELDS)}

    _BACKUP_MANAGEMENT_TYPES = (
        "AzureIaasVM",
        "AzureStorage",
        "AzureWorkload",
        "AzureSql",
        "MAB",
        "DPM",
        "AzureBackupServer",
    )

    def _backup_filter(self, params: dict, extra: Optional[str] = None) -> dict:
        clauses = []
        kind = params.get("backup_management_type")
        if kind:
            if kind not in self._BACKUP_MANAGEMENT_TYPES:
                raise ExecutionError(
                    BAD_REQUEST,
                    "backup_management_type must be one of "
                    + ", ".join(self._BACKUP_MANAGEMENT_TYPES),
                )
            clauses.append(f"backupManagementType eq '{kind}'")
        if extra:
            clauses.append(extra)
        return {"$filter": " and ".join(clauses)} if clauses else {}

    def _list_backup_policies(self, params: dict, credentials: dict) -> dict:
        policies = self._arm_list(
            self._recovery_path(params) + "/backupPolicies",
            "recovery_services",
            credentials,
            {
                "backup_management_type": "properties.backupManagementType",
                "protected_items_count": "properties.protectedItemsCount",
                "schedule_run_frequency": "properties.schedulePolicy.scheduleRunFrequency",
                "schedule_run_times": "properties.schedulePolicy.scheduleRunTimes",
                "time_zone": "properties.timeZone",
            },
            self._backup_filter(params),
        )
        return {"policies": policies}

    def _list_protected_items(self, params: dict, credentials: dict) -> dict:
        items = self._arm_list(
            self._recovery_path(params) + "/backupProtectedItems",
            "recovery_services",
            credentials,
            {
                "friendly_name": "properties.friendlyName",
                "workload_type": "properties.workloadType",
                "protection_state": "properties.protectionState",
                "health_status": "properties.healthStatus",
                "last_backup_status": "properties.lastBackupStatus",
                "last_backup_time": "properties.lastBackupTime",
                "policy_id": "properties.policyId",
                "source_resource_id": "properties.sourceResourceId",
            },
            self._backup_filter(params),
        )
        return {"protected_items": items}

    @staticmethod
    def _protected_item(params: dict) -> str:
        path = _arm_id(params, "protected_item_id")
        if "/protecteditems/" not in path.lower():
            raise ExecutionError(
                BAD_REQUEST, "protected_item_id must come from list_protected_items"
            )
        return path

    def _list_recovery_points(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._protected_item(params) + "/recoveryPoints",
            "recovery_services",
            credentials,
        )
        points = [
            {
                "id": p.get("id"),
                "name": p.get("name"),
                "object_type": _pick(p, "properties.objectType"),
                "recovery_point_time": _pick(p, "properties.recoveryPointTime"),
                "recovery_point_type": _pick(p, "properties.recoveryPointType"),
                "tier_type": (
                    (_pick(p, "properties.recoveryPointTierDetails") or [{}])[0].get(
                        "type"
                    )
                ),
            }
            for p in data.get("value", [])
        ]
        return {"recovery_points": points}

    _BACKUP_REQUEST_TYPES = (
        "IaasVMBackupRequest",
        "AzureFileShareBackupRequest",
        "AzureWorkloadBackupRequest",
    )

    def _trigger_backup(self, params: dict, credentials: dict) -> dict:
        path = self._protected_item(params)
        object_type = params.get("request_type", "IaasVMBackupRequest")
        if object_type not in self._BACKUP_REQUEST_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                "request_type must be one of " + ", ".join(self._BACKUP_REQUEST_TYPES),
            )
        props = {"objectType": object_type}
        if params.get("expiry_time"):
            props["recoveryPointExpiryTimeInUTC"] = params["expiry_time"]
        if object_type == "AzureWorkloadBackupRequest":
            props["backupType"] = params.get("backup_type", "Full")
        self._arm(
            "POST",
            path + "/backup",
            "recovery_services",
            credentials,
            body={"properties": props},
        )
        return {"status": "accepted", "message": "On-demand backup started"}

    def _list_backup_jobs(self, params: dict, credentials: dict) -> dict:
        extra = None
        status = params.get("status")
        if status:
            allowed = (
                "InProgress",
                "Completed",
                "Failed",
                "CompletedWithWarnings",
                "Cancelled",
            )
            if status not in allowed:
                raise ExecutionError(
                    BAD_REQUEST, f"status must be one of {', '.join(allowed)}"
                )
            extra = f"status eq '{status}'"
        jobs = self._arm_list(
            self._recovery_path(params) + "/backupJobs",
            "recovery_services",
            credentials,
            {
                "operation": "properties.operation",
                "status": "properties.status",
                "entity_friendly_name": "properties.entityFriendlyName",
                "backup_management_type": "properties.backupManagementType",
                "start_time": "properties.startTime",
                "end_time": "properties.endTime",
                "duration": "properties.duration",
            },
            self._backup_filter(params, extra),
        )
        return {"jobs": jobs}

    _CDN_PATH = "Microsoft.Cdn/profiles"

    def _cdn_path(self, params: dict) -> str:
        return self._named(params, self._CDN_PATH, "profile_name")

    def _list_cdn_profiles(self, params: dict, credentials: dict) -> dict:
        profiles = self._arm_list(
            self._collection(params, self._CDN_PATH),
            "cdn",
            credentials,
            {
                "sku": "sku.name",
                "kind": "kind",
                "resource_state": "properties.resourceState",
                "front_door_id": "properties.frontDoorId",
            },
        )
        return {"profiles": profiles}

    def _list_cdn_endpoints(self, params: dict, credentials: dict) -> dict:
        endpoints = self._arm_list(
            self._cdn_path(params) + "/endpoints",
            "cdn",
            credentials,
            {
                "host_name": "properties.hostName",
                "resource_state": "properties.resourceState",
                "origin_host_header": "properties.originHostHeader",
                "is_http_allowed": "properties.isHttpAllowed",
                "is_https_allowed": "properties.isHttpsAllowed",
            },
        )
        return {"endpoints": endpoints}

    @staticmethod
    def _content_paths(params: dict) -> list:
        paths = params.get("content_paths")
        if (
            not isinstance(paths, list)
            or not paths
            or not all(isinstance(p, str) and p.startswith("/") for p in paths)
        ):
            raise ExecutionError(
                BAD_REQUEST, "content_paths must be a list of paths starting with /"
            )
        return paths

    def _purge_cdn_endpoint(self, params: dict, credentials: dict) -> dict:
        path = self._cdn_path(params) + f"/endpoints/{_seg(params, 'endpoint_name')}"
        body = {"contentPaths": self._content_paths(params)}
        self._arm("POST", path + "/purge", "cdn", credentials, body=body)
        return {"status": "accepted", "content_paths": body["contentPaths"]}

    def _list_afd_endpoints(self, params: dict, credentials: dict) -> dict:
        endpoints = self._arm_list(
            self._cdn_path(params) + "/afdEndpoints",
            "cdn",
            credentials,
            {
                "host_name": "properties.hostName",
                "enabled_state": "properties.enabledState",
                "deployment_status": "properties.deploymentStatus",
            },
        )
        return {"endpoints": endpoints}

    def _purge_afd_endpoint(self, params: dict, credentials: dict) -> dict:
        path = self._cdn_path(params) + f"/afdEndpoints/{_seg(params, 'endpoint_name')}"
        body = {"contentPaths": self._content_paths(params)}
        domains = params.get("domains")
        if domains:
            if not isinstance(domains, list):
                raise ExecutionError(BAD_REQUEST, "domains must be a list")
            body["domains"] = domains
        self._arm("POST", path + "/purge", "cdn", credentials, body=body)
        return {"status": "accepted", "content_paths": body["contentPaths"]}

    def _list_afd_custom_domains(self, params: dict, credentials: dict) -> dict:
        # properties.validationProperties.validationToken: DNS proof secret, never shaped.
        domains = self._arm_list(
            self._cdn_path(params) + "/customDomains",
            "cdn",
            credentials,
            {
                "host_name": "properties.hostName",
                "domain_validation_state": "properties.domainValidationState",
                "deployment_status": "properties.deploymentStatus",
                "certificate_type": "properties.tlsSettings.certificateType",
                "minimum_tls_version": "properties.tlsSettings.minimumTlsVersion",
            },
        )
        return {"custom_domains": domains}

    _SYNAPSE_PATH = "Microsoft.Synapse/workspaces"

    def _list_synapse_workspaces(self, params: dict, credentials: dict) -> dict:
        workspaces = self._arm_list(
            self._collection(params, self._SYNAPSE_PATH),
            "synapse",
            credentials,
            {
                "sql_admin_login": "properties.sqlAdministratorLogin",
                "dev_endpoint": "properties.connectivityEndpoints.dev",
                "sql_endpoint": "properties.connectivityEndpoints.sql",
                "managed_resource_group": "properties.managedResourceGroupName",
                "public_network_access": "properties.publicNetworkAccess",
            },
        )
        return {"workspaces": workspaces}

    def _list_synapse_sql_pools(self, params: dict, credentials: dict) -> dict:
        pools = self._arm_list(
            self._named(params, self._SYNAPSE_PATH, "workspace_name") + "/sqlPools",
            "synapse",
            credentials,
            {
                "sku": "sku.name",
                "status": "properties.status",
                "max_size_bytes": "properties.maxSizeBytes",
                "collation": "properties.collation",
            },
        )
        return {"sql_pools": pools}

    def _sql_pool_action(self, params: dict, credentials: dict, action: str) -> dict:
        path = self._nested(
            params, self._SYNAPSE_PATH, "workspace_name", ("sqlPools", "sql_pool_name")
        )
        self._arm("POST", f"{path}/{action}", "synapse", credentials)
        return {
            "status": "accepted",
            "message": f"{action} accepted for SQL pool {params['sql_pool_name']}",
        }

    def _pause_sql_pool(self, params: dict, credentials: dict) -> dict:
        return self._sql_pool_action(params, credentials, "pause")

    def _resume_sql_pool(self, params: dict, credentials: dict) -> dict:
        return self._sql_pool_action(params, credentials, "resume")

    def _list_databricks_workspaces(self, params: dict, credentials: dict) -> dict:
        workspaces = self._arm_list(
            self._collection(params, "Microsoft.Databricks/workspaces"),
            "databricks",
            credentials,
            {
                "sku": "sku.name",
                "workspace_url": "properties.workspaceUrl",
                "workspace_id": "properties.workspaceId",
                "managed_resource_group_id": "properties.managedResourceGroupId",
            },
        )
        return {"workspaces": workspaces}

    _BATCH_PATH = "Microsoft.Batch/batchAccounts"

    def _list_batch_accounts(self, params: dict, credentials: dict) -> dict:
        # Account keys are only returned by listKeys, which is not exposed.
        accounts = self._arm_list(
            self._collection(params, self._BATCH_PATH),
            "batch",
            credentials,
            {
                "account_endpoint": "properties.accountEndpoint",
                "pool_allocation_mode": "properties.poolAllocationMode",
                "dedicated_core_quota": "properties.dedicatedCoreQuota",
                "low_priority_core_quota": "properties.lowPriorityCoreQuota",
                "pool_quota": "properties.poolQuota",
            },
        )
        return {"accounts": accounts}

    def _list_batch_pools(self, params: dict, credentials: dict) -> dict:
        pools = self._arm_list(
            self._named(params, self._BATCH_PATH, "account_name") + "/pools",
            "batch",
            credentials,
            {
                "vm_size": "properties.vmSize",
                "allocation_state": "properties.allocationState",
                "current_dedicated_nodes": "properties.currentDedicatedNodes",
                "current_low_priority_nodes": "properties.currentLowPriorityNodes",
            },
        )
        return {"pools": pools}

    _ML_PATH = "Microsoft.MachineLearningServices/workspaces"

    def _list_ml_workspaces(self, params: dict, credentials: dict) -> dict:
        workspaces = self._arm_list(
            self._collection(params, self._ML_PATH),
            "machine_learning",
            credentials,
            {
                "kind": "kind",
                "sku": "sku.name",
                "workspace_id": "properties.workspaceId",
                "discovery_url": "properties.discoveryUrl",
                "storage_account": "properties.storageAccount",
                "key_vault": "properties.keyVault",
            },
        )
        return {"workspaces": workspaces}

    def _list_ml_computes(self, params: dict, credentials: dict) -> dict:
        computes = self._arm_list(
            self._named(params, self._ML_PATH, "workspace_name") + "/computes",
            "machine_learning",
            credentials,
            {
                "compute_type": "properties.computeType",
                "vm_size": "properties.properties.vmSize",
                "state": "properties.properties.state",
                "provisioning_state": "properties.provisioningState",
            },
        )
        return {"computes": computes}

    # --- RBAC custom roles and PIM, log and activity alert rules, cost exports ---

    @staticmethod
    def _guid(params: dict, key: str) -> str:
        value = params.get(key)
        if not value:
            return str(uuid.uuid4())
        try:
            return str(uuid.UUID(str(value)))
        except ValueError as e:
            raise ExecutionError(BAD_REQUEST, f"{key} must be a GUID") from e

    @staticmethod
    def _string_list(params: dict, key: str, required: bool = False) -> list:
        value = params.get(key)
        if value is None and not required:
            return []
        if (
            not isinstance(value, list)
            or (required and not value)
            or not all(isinstance(v, str) and v for v in value)
        ):
            raise ExecutionError(BAD_REQUEST, f"{key} must be a list of strings")
        return value

    def _create_role_definition(self, params: dict, credentials: dict) -> dict:
        if not params.get("role_name"):
            raise ExecutionError(BAD_REQUEST, "role_name is required")
        scopes = [
            _arm_id({"scope": s}, "scope")
            for s in self._string_list(params, "assignable_scopes", required=True)
        ]
        actions = self._string_list(params, "actions")
        data_actions = self._string_list(params, "data_actions")
        if not actions and not data_actions:
            raise ExecutionError(BAD_REQUEST, "actions or data_actions is required")
        name = self._guid(params, "role_definition_name")
        body = {
            "properties": {
                "roleName": params["role_name"],
                "description": params.get("description", ""),
                "type": "CustomRole",
                "assignableScopes": scopes,
                "permissions": [
                    {
                        "actions": actions,
                        "notActions": self._string_list(params, "not_actions"),
                        "dataActions": data_actions,
                        "notDataActions": self._string_list(params, "not_data_actions"),
                    }
                ],
            }
        }
        data = self._arm(
            "PUT",
            f"{scopes[0]}/providers/Microsoft.Authorization/roleDefinitions/{name}",
            "rbac",
            credentials,
            body=body,
        )
        return {"role_definition": self._shape_role_definition(data)}

    def _delete_role_definition(self, params: dict, credentials: dict) -> dict:
        path = _arm_id(params, "role_definition_id")
        if "/providers/microsoft.authorization/roledefinitions/" not in path.lower():
            raise ExecutionError(BAD_REQUEST, "role_definition_id must be a role ID")
        self._arm("DELETE", path, "rbac", credentials)
        return {"status": "deleted", "role_definition_id": path}

    def _list_deny_assignments(self, params: dict, credentials: dict) -> dict:
        scope = _arm_id(params, "scope")
        data = self._arm(
            "GET",
            f"{scope}/providers/Microsoft.Authorization/denyAssignments",
            "rbac",
            credentials,
        )
        assignments = [
            {
                "id": d.get("id"),
                "name": _pick(d, "properties.denyAssignmentName"),
                "description": _pick(d, "properties.description"),
                "scope": _pick(d, "properties.scope"),
                "is_system_protected": _pick(d, "properties.isSystemProtected"),
                "do_not_apply_to_child_scopes": _pick(
                    d, "properties.doNotApplyToChildScopes"
                ),
                "actions": [
                    a
                    for p in _pick(d, "properties.permissions") or []
                    for a in p.get("actions") or []
                ],
                "principals": [
                    p.get("id") for p in _pick(d, "properties.principals") or []
                ],
            }
            for d in data.get("value", [])
        ]
        return {"deny_assignments": assignments}

    _SCHEDULE_FIELDS = (
        ("principal_id", "properties.principalId"),
        ("principal_type", "properties.principalType"),
        ("role_definition_id", "properties.roleDefinitionId"),
        ("scope", "properties.scope"),
        ("status", "properties.status"),
        ("start_date_time", "properties.startDateTime"),
        ("end_date_time", "properties.endDateTime"),
        ("member_type", "properties.memberType"),
        ("eligibility_schedule_id", "properties.roleEligibilityScheduleId"),
        ("assignment_type", "properties.assignmentType"),
    )

    def _list_schedule_instances(
        self, params: dict, credentials: dict, collection: str
    ) -> list:
        scope = _arm_id(params, "scope")
        query = {"$filter": "asTarget()"} if params.get("mine_only") else None
        data = self._arm(
            "GET",
            f"{scope}/providers/Microsoft.Authorization/{collection}",
            "pim",
            credentials,
            query,
        )
        return [
            {
                "id": s.get("id"),
                "name": s.get("name"),
                **{key: _pick(s, path) for key, path in self._SCHEDULE_FIELDS},
            }
            for s in data.get("value", [])
        ]

    def _list_eligible_roles(self, params: dict, credentials: dict) -> dict:
        return {
            "eligible_roles": self._list_schedule_instances(
                params, credentials, "roleEligibilityScheduleInstances"
            )
        }

    def _list_active_schedules(self, params: dict, credentials: dict) -> dict:
        return {
            "active_roles": self._list_schedule_instances(
                params, credentials, "roleAssignmentScheduleInstances"
            )
        }

    _PIM_DURATION_RE = re.compile(r"^PT([1-9]|1\d|2[0-4])H$|^PT\d{1,4}M$")

    def _activate_eligible_role(self, params: dict, credentials: dict) -> dict:
        scope = _arm_id(params, "scope")
        role = _arm_id(params, "role_definition_id")
        principal = params.get("principal_id")
        if not principal:
            raise ExecutionError(BAD_REQUEST, "principal_id is required")
        if not params.get("justification"):
            raise ExecutionError(BAD_REQUEST, "justification is required")
        duration = params.get("duration", "PT8H")
        if not self._PIM_DURATION_RE.match(str(duration)):
            raise ExecutionError(BAD_REQUEST, "duration must look like PT8H or PT30M")
        name = self._guid(params, "request_name")
        body = {
            "properties": {
                "principalId": principal,
                "roleDefinitionId": role,
                "requestType": "SelfActivate",
                "justification": params["justification"],
                "scheduleInfo": {
                    "expiration": {"type": "AfterDuration", "duration": duration}
                },
            }
        }
        if params.get("eligibility_schedule_id"):
            body["properties"]["linkedRoleEligibilityScheduleId"] = _arm_id(
                params, "eligibility_schedule_id"
            )
        data = self._arm(
            "PUT",
            f"{scope}/providers/Microsoft.Authorization/roleAssignmentScheduleRequests/{name}",
            "pim",
            credentials,
            body=body,
        )
        return {
            "request": {
                "id": data.get("id"),
                "name": data.get("name") or name,
                "status": _pick(data, "properties.status"),
                "role_definition_id": role,
                "duration": duration,
            }
        }

    _LOG_ALERT_OPERATORS = (
        "GreaterThan",
        "GreaterThanOrEqual",
        "LessThan",
        "LessThanOrEqual",
        "Equals",
    )

    def _create_log_alert(self, params: dict, credentials: dict) -> dict:
        path = self._named(
            params, "Microsoft.Insights/scheduledQueryRules", "rule_name"
        )
        scope = _arm_id(params, "scope_resource_id")
        if not params.get("query"):
            raise ExecutionError(BAD_REQUEST, "query is required")
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        operator = params.get("operator", "GreaterThan")
        if operator not in self._LOG_ALERT_OPERATORS:
            raise ExecutionError(
                BAD_REQUEST,
                f"operator must be one of {', '.join(self._LOG_ALERT_OPERATORS)}",
            )
        threshold = params.get("threshold", 0)
        if not isinstance(threshold, (int, float)) or isinstance(threshold, bool):
            raise ExecutionError(BAD_REQUEST, "threshold must be a number")
        severity = params.get("severity", 3)
        if severity not in (0, 1, 2, 3, 4):
            raise ExecutionError(BAD_REQUEST, "severity must be 0 to 4")
        frequency = params.get("evaluation_frequency", "PT5M")
        window = params.get("window_size", "PT5M")
        for key, value in (
            ("evaluation_frequency", frequency),
            ("window_size", window),
        ):
            if not self._DURATION_RE.match(str(value)):
                raise ExecutionError(BAD_REQUEST, f"{key} must look like PT5M or PT1H")
        props = {
            "description": params.get("description", ""),
            "severity": severity,
            "enabled": True,
            "scopes": [scope],
            "evaluationFrequency": frequency,
            "windowSize": window,
            "autoMitigate": bool(params.get("auto_mitigate", True)),
            "criteria": {
                "allOf": [
                    {
                        "query": params["query"],
                        "timeAggregation": "Count",
                        "operator": operator,
                        "threshold": threshold,
                        "failingPeriods": {
                            "numberOfEvaluationPeriods": 1,
                            "minFailingPeriodsToAlert": 1,
                        },
                    }
                ]
            },
            "actions": {
                "actionGroups": [
                    _arm_id({"id": a}, "id")
                    for a in self._string_list(params, "action_group_ids")
                ]
            },
        }
        body = {"location": params["location"], "kind": "LogAlert", "properties": props}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "scheduled_query_rules", credentials, body=body)
        return {"log_alert_rule": _shape(data, self._RULE_FIELDS)}

    _ACTIVITY_CATEGORIES = (
        "Administrative",
        "ServiceHealth",
        "ResourceHealth",
        "Alert",
        "Autoscale",
        "Policy",
        "Recommendation",
        "Security",
    )

    def _create_activity_alert(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, "Microsoft.Insights/activityLogAlerts", "rule_name")
        scope = _arm_id(params, "scope")
        category = params.get("category")
        if category not in self._ACTIVITY_CATEGORIES:
            raise ExecutionError(
                BAD_REQUEST,
                f"category must be one of {', '.join(self._ACTIVITY_CATEGORIES)}",
            )
        conditions = [{"field": "category", "equals": category}]
        for key, field in (
            ("operation_name", "operationName"),
            ("level", "level"),
            ("status", "status"),
            ("resource_id", "resourceId"),
        ):
            if params.get(key):
                conditions.append({"field": field, "equals": params[key]})
        action_groups = self._string_list(params, "action_group_ids", required=True)
        body = {
            "location": "Global",
            "properties": {
                "scopes": [scope],
                "enabled": True,
                "description": params.get("description", ""),
                "condition": {"allOf": conditions},
                "actions": {
                    "actionGroups": [
                        {"actionGroupId": _arm_id({"id": a}, "id")}
                        for a in action_groups
                    ]
                },
            },
        }
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "activity_log_alerts", credentials, body=body)
        rule = _shape(
            data, {"enabled": "properties.enabled", "scopes": "properties.scopes"}
        )
        rule["conditions"] = _pick(data, "properties.condition.allOf") or conditions
        return {"activity_log_alert_rule": rule}

    _EXPORT_RECURRENCES = ("Daily", "Weekly", "Monthly", "Annually")

    def _create_cost_export(self, params: dict, credentials: dict) -> dict:
        scope = self._cost_scope(params)
        name = _seg(params, "export_name")
        recurrence = params.get("recurrence", "Daily")
        if recurrence not in self._EXPORT_RECURRENCES:
            raise ExecutionError(
                BAD_REQUEST,
                f"recurrence must be one of {', '.join(self._EXPORT_RECURRENCES)}",
            )
        export_type = params.get("export_type", "ActualCost")
        if export_type not in self._COST_TYPES:
            raise ExecutionError(BAD_REQUEST, "unsupported export_type")
        timeframe = params.get("timeframe", "MonthToDate")
        if timeframe not in (
            "MonthToDate",
            "TheLastMonth",
            "WeekToDate",
            "BillingMonthToDate",
            "TheLastBillingMonth",
        ):
            raise ExecutionError(BAD_REQUEST, "unsupported timeframe")
        for key in ("from_date", "to_date", "container"):
            if not params.get(key):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
        destination = {
            "resourceId": _arm_id(params, "storage_account_id"),
            "container": params["container"],
        }
        if params.get("root_folder_path"):
            destination["rootFolderPath"] = params["root_folder_path"]
        body = {
            "properties": {
                "schedule": {
                    "status": "Active",
                    "recurrence": recurrence,
                    "recurrencePeriod": {
                        "from": params["from_date"],
                        "to": params["to_date"],
                    },
                },
                "format": "Csv",
                "deliveryInfo": {"destination": destination},
                "definition": {"type": export_type, "timeframe": timeframe},
            }
        }
        data = self._arm(
            "PUT",
            f"{scope}/providers/Microsoft.CostManagement/exports/{name}",
            "cost_management",
            credentials,
            body=body,
        )
        return {
            "export": _shape(
                data,
                {
                    "recurrence": "properties.schedule.recurrence",
                    "schedule_status": "properties.schedule.status",
                    "export_type": "properties.definition.type",
                    "timeframe": "properties.definition.timeframe",
                    "destination_container": (
                        "properties.deliveryInfo.destination.container"
                    ),
                },
            )
        }

    def _delete_cost_export(self, params: dict, credentials: dict) -> dict:
        scope = self._cost_scope(params)
        name = _seg(params, "export_name")
        self._arm(
            "DELETE",
            f"{scope}/providers/Microsoft.CostManagement/exports/{name}",
            "cost_management",
            credentials,
        )
        return {"status": "deleted", "export_name": params["export_name"]}

    def _list_reservation_orders(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            "/providers/Microsoft.Capacity/reservationOrders",
            "capacity",
            credentials,
        )
        orders = [
            {
                "id": o.get("id"),
                "name": o.get("name"),
                "display_name": _pick(o, "properties.displayName"),
                "term": _pick(o, "properties.term"),
                "billing_plan": _pick(o, "properties.billingPlan"),
                "provisioning_state": _pick(o, "properties.provisioningState"),
                "expiry_date": _pick(o, "properties.expiryDateTime")
                or _pick(o, "properties.expiryDate"),
                "original_quantity": _pick(o, "properties.originalQuantity"),
                "reservation_ids": [
                    r.get("id") for r in _pick(o, "properties.reservations") or []
                ],
            }
            for o in data.get("value", [])
        ]
        return {"reservation_orders": orders}

    def _list_savings_plan_orders(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            "/providers/Microsoft.BillingBenefits/savingsPlanOrders",
            "billing_benefits",
            credentials,
        )
        orders = [
            {
                "id": o.get("id"),
                "name": o.get("name"),
                "display_name": _pick(o, "properties.displayName"),
                "sku": _pick(o, "sku.name"),
                "term": _pick(o, "properties.term"),
                "billing_plan": _pick(o, "properties.billingPlan"),
                "provisioning_state": _pick(o, "properties.provisioningState"),
                "expiry_date": _pick(o, "properties.expiryDateTime"),
                "benefit_start_time": _pick(o, "properties.benefitStartTime"),
                "savings_plan_ids": _pick(o, "properties.savingsPlans") or [],
            }
            for o in data.get("value", [])
        ]
        return {"savings_plan_orders": orders}

    # --- Disk encryption, capacity, galleries, VPN gateways, network policies ---

    def _list_disk_encryption_sets(self, params: dict, credentials: dict) -> dict:
        sets = self._arm_list(
            self._collection(params, "Microsoft.Compute/diskEncryptionSets"),
            "compute_disks",
            credentials,
            {
                "encryption_type": "properties.encryptionType",
                "key_url": "properties.activeKey.keyUrl",
                "key_vault_id": "properties.activeKey.sourceVault.id",
                "rotation_to_latest_key": "properties.rotationToLatestKeyVersionEnabled",
                "identity_type": "identity.type",
            },
        )
        return {"disk_encryption_sets": sets}

    def _list_capacity_groups(self, params: dict, credentials: dict) -> dict:
        groups = self._arm_list(
            self._collection(params, "Microsoft.Compute/capacityReservationGroups"),
            "virtual_machines",
            credentials,
            {
                "zones": "zones",
                "reservations": "properties.capacityReservations",
                "virtual_machines": "properties.virtualMachinesAssociated",
            },
        )
        return {"capacity_reservation_groups": groups}

    def _update_vmss(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VMSS_PATH, "scale_set_name")
        body = {}
        if params.get("sku_name"):
            body["sku"] = {"name": params["sku_name"]}
        mode = params.get("upgrade_mode")
        if mode:
            if mode not in ("Automatic", "Manual", "Rolling"):
                raise ExecutionError(
                    BAD_REQUEST, "upgrade_mode must be Automatic, Manual or Rolling"
                )
            body["properties"] = {"upgradePolicy": {"mode": mode}}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "set at least one of sku_name, upgrade_mode or tags"
            )
        data = self._arm("PATCH", path, "virtual_machines", credentials, body=body)
        return {"scale_set": _shape(data, self._VMSS_FIELDS)}

    _IMAGE_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")

    def _create_image_version(self, params: dict, credentials: dict) -> dict:
        version = str(params.get("version_name") or "")
        if not self._IMAGE_VERSION_RE.match(version):
            raise ExecutionError(BAD_REQUEST, "version_name must look like 1.0.0")
        if not params.get("location"):
            raise ExecutionError(BAD_REQUEST, "location is required")
        path = self._nested(
            params, self._GALLERY_PATH, "gallery_name", ("images", "image_name")
        )
        path += f"/versions/{version}"
        regions = self._string_list(params, "target_regions") or [params["location"]]
        replicas = int(params.get("replica_count", 1))
        publishing = {
            "targetRegions": [
                {"name": r, "regionalReplicaCount": replicas} for r in regions
            ],
            "replicaCount": replicas,
        }
        if params.get("exclude_from_latest") is not None:
            publishing["excludeFromLatest"] = bool(params["exclude_from_latest"])
        if params.get("end_of_life_date"):
            publishing["endOfLifeDate"] = params["end_of_life_date"]
        body = {
            "location": params["location"],
            "properties": {
                "publishingProfile": publishing,
                "storageProfile": {"source": {"id": _arm_id(params, "source_id")}},
            },
        }
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "galleries", credentials, body=body)
        return {
            "image_version": _shape(
                data,
                {
                    "replication_status": "properties.replicationStatus.aggregatedState",
                    "source_id": "properties.storageProfile.source.id",
                },
            )
        }

    _VNG_PATH = "Microsoft.Network/virtualNetworkGateways"

    def _list_vnet_gateways(self, params: dict, credentials: dict) -> dict:
        gateways = self._arm_list(
            self._collection(params, self._VNG_PATH, require_rg=True),
            "network",
            credentials,
            {
                "gateway_type": "properties.gatewayType",
                "vpn_type": "properties.vpnType",
                "sku": "properties.sku.name",
                "active_active": "properties.activeActive",
                "enable_bgp": "properties.enableBgp",
                "bgp_asn": "properties.bgpSettings.asn",
            },
        )
        return {"gateways": gateways}

    def _reset_vnet_gateway(self, params: dict, credentials: dict) -> dict:
        path = self._named(params, self._VNG_PATH, "gateway_name")
        self._arm("POST", path + "/reset", "network", credentials)
        return {"status": "accepted", "gateway_name": params["gateway_name"]}

    def _list_gw_connections(self, params: dict, credentials: dict) -> dict:
        # properties.sharedKey: IPsec pre-shared key, never shaped.
        connections = self._arm_list(
            self._collection(params, "Microsoft.Network/connections", require_rg=True),
            "network",
            credentials,
            {
                "connection_type": "properties.connectionType",
                "connection_status": "properties.connectionStatus",
                "gateway_id": "properties.virtualNetworkGateway1.id",
                "peer_gateway_id": "properties.virtualNetworkGateway2.id",
                "local_network_gateway_id": "properties.localNetworkGateway2.id",
                "peer_id": "properties.peer.id",
                "ingress_bytes": "properties.ingressBytesTransferred",
                "egress_bytes": "properties.egressBytesTransferred",
                "enable_bgp": "properties.enableBgp",
            },
        )
        return {"connections": connections}

    def _list_express_route_circuits(self, params: dict, credentials: dict) -> dict:
        # properties.serviceKey: provider provisioning key, never shaped.
        circuits = self._arm_list(
            self._collection(params, "Microsoft.Network/expressRouteCircuits"),
            "network",
            credentials,
            {
                "sku": "sku.name",
                "tier": "sku.tier",
                "service_provider": "properties.serviceProviderProperties.serviceProviderName",
                "peering_location": "properties.serviceProviderProperties.peeringLocation",
                "bandwidth_mbps": "properties.serviceProviderProperties.bandwidthInMbps",
                "circuit_state": "properties.circuitProvisioningState",
                "provider_state": "properties.serviceProviderProvisioningState",
            },
        )
        return {"circuits": circuits}

    def _list_firewall_policies(self, params: dict, credentials: dict) -> dict:
        policies = self._arm_list(
            self._collection(params, "Microsoft.Network/firewallPolicies"),
            "network",
            credentials,
            {
                "tier": "properties.sku.tier",
                "threat_intel_mode": "properties.threatIntelMode",
                "base_policy_id": "properties.basePolicy.id",
                "firewalls": "properties.firewalls",
                "rule_collection_groups": "properties.ruleCollectionGroups",
            },
        )
        return {"firewall_policies": policies}

    def _list_waf_policies(self, params: dict, credentials: dict) -> dict:
        policies = self._arm_list(
            self._collection(
                params,
                "Microsoft.Network/ApplicationGatewayWebApplicationFirewallPolicies",
            ),
            "network",
            credentials,
            {
                "mode": "properties.policySettings.mode",
                "state": "properties.policySettings.state",
                "managed_rule_sets": "properties.managedRules.managedRuleSets",
                "custom_rule_count": "properties.customRules",
                "application_gateways": "properties.applicationGateways",
            },
        )
        for p in policies:
            p["custom_rule_count"] = len(p["custom_rule_count"] or [])
        return {"waf_policies": policies}

    def _list_ddos_plans(self, params: dict, credentials: dict) -> dict:
        plans = self._arm_list(
            self._collection(params, "Microsoft.Network/ddosProtectionPlans"),
            "network",
            credentials,
            {
                "virtual_networks": "properties.virtualNetworks",
                "public_ip_addresses": "properties.publicIPAddresses",
            },
        )
        return {"ddos_protection_plans": plans}

    def _list_private_link_services(self, params: dict, credentials: dict) -> dict:
        services = self._arm_list(
            self._collection(params, "Microsoft.Network/privateLinkServices"),
            "network",
            credentials,
            {
                "alias": "properties.alias",
                "fqdns": "properties.fqdns",
                "visibility": "properties.visibility.subscriptions",
                "auto_approval": "properties.autoApproval.subscriptions",
                "connections": "properties.privateEndpointConnections",
            },
        )
        for s in services:
            s["connections"] = [
                {
                    "id": c.get("id"),
                    "status": _pick(
                        c, "properties.privateLinkServiceConnectionState.status"
                    ),
                }
                for c in s["connections"] or []
            ]
        return {"private_link_services": services}

    # --- App Service plans and slots, ACR tasks, AKS maintenance, container writes ---

    _PLAN_PATH = "Microsoft.Web/serverfarms"
    _PLAN_FIELDS = {
        "kind": "kind",
        "sku": "sku.name",
        "tier": "sku.tier",
        "capacity": "sku.capacity",
        "number_of_sites": "properties.numberOfSites",
        "status": "properties.status",
        "reserved": "properties.reserved",
        "zone_redundant": "properties.zoneRedundant",
        "maximum_workers": "properties.maximumNumberOfWorkers",
    }
    _PLAN_WRITABLE = (
        "reserved",
        "perSiteScaling",
        "elasticScaleEnabled",
        "maximumElasticWorkerCount",
        "zoneRedundant",
        "hyperV",
        "isXenon",
    )

    def _plan_path(self, params: dict) -> str:
        return self._named(params, self._PLAN_PATH, "plan_name")

    def _get_app_service_plan(self, params: dict, credentials: dict) -> dict:
        data = self._arm("GET", self._plan_path(params), "web_apps", credentials)
        return {"app_service_plan": _shape(data, self._PLAN_FIELDS)}

    def _scale_app_service_plan(self, params: dict, credentials: dict) -> dict:
        if not params.get("sku_name") and params.get("capacity") is None:
            raise ExecutionError(BAD_REQUEST, "set sku_name or capacity")
        path = self._plan_path(params)
        current = self._arm("GET", path, "web_apps", credentials)
        sku = {
            k: v
            for k, v in (current.get("sku") or {}).items()
            if k in ("name", "tier", "capacity")
        }
        if params.get("sku_name"):
            sku = {"name": params["sku_name"], "capacity": sku.get("capacity", 1)}
        if params.get("capacity") is not None:
            sku["capacity"] = int(params["capacity"])
        props = current.get("properties") or {}
        body = {
            "location": current.get("location"),
            "kind": current.get("kind"),
            "tags": current.get("tags") or {},
            "sku": sku,
            "properties": {k: props[k] for k in self._PLAN_WRITABLE if k in props},
        }
        data = self._arm("PUT", path, "web_apps", credentials, body=body)
        return {"app_service_plan": _shape(data or current, self._PLAN_FIELDS)}

    def _delete_site(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("delete_empty_plan") is not None:
            query["deleteEmptyServerFarm"] = str(
                bool(params["delete_empty_plan"])
            ).lower()
        self._arm("DELETE", self._site_path(params), "web_apps", credentials, query)
        return {"status": "deleted", "name": params["name"]}

    def _create_slot(self, params: dict, credentials: dict) -> dict:
        site_path = self._site_path(params)
        slot = _seg(params, "slot")
        self._require_absent(
            f"{site_path}/slots/{slot}", "web_apps", credentials, "slot"
        )
        site = self._arm("GET", site_path, "web_apps", credentials)
        props = {"serverFarmId": _pick(site, "properties.serverFarmId")}
        if params.get("clone_settings"):
            props["cloneInfo"] = {"sourceWebAppId": site.get("id")}
        body = {"location": site.get("location"), "properties": props}
        data = self._arm(
            "PUT", f"{site_path}/slots/{slot}", "web_apps", credentials, body=body
        )
        return {"slot": _shape(data, self._SITE_FIELDS)}

    def _delete_slot(self, params: dict, credentials: dict) -> dict:
        slot = _seg(params, "slot")
        self._arm(
            "DELETE",
            self._site_path(params) + f"/slots/{slot}",
            "web_apps",
            credentials,
        )
        return {"status": "deleted", "slot": params["slot"]}

    def _list_acr_tasks(self, params: dict, credentials: dict) -> dict:
        tasks = self._arm_list(
            self._acr_path(params) + "/tasks",
            "acr_tasks",
            credentials,
            {
                "status": "properties.status",
                "os": "properties.platform.os",
                "step_type": "properties.step.type",
                "context_path": "properties.step.contextPath",
                "timeout": "properties.timeout",
                "trigger_types": "properties.trigger",
            },
        )
        for t in tasks:
            trigger = t["trigger_types"] or {}
            t["trigger_types"] = sorted(k for k, v in trigger.items() if v)
        return {"tasks": tasks}

    def _list_acr_runs(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("top"):
            query["$top"] = min(int(params["top"]), 100)
        status = params.get("status")
        if status:
            allowed = (
                "Queued",
                "Started",
                "Running",
                "Succeeded",
                "Failed",
                "Canceled",
            )
            if status not in allowed:
                raise ExecutionError(
                    BAD_REQUEST, f"status must be one of {', '.join(allowed)}"
                )
            query["$filter"] = f"Status eq '{status}'"
        data = self._arm(
            "GET", self._acr_path(params) + "/runs", "acr_tasks", credentials, query
        )
        runs = [
            {
                "id": r.get("id"),
                "run_id": _pick(r, "properties.runId"),
                "status": _pick(r, "properties.status"),
                "task": _pick(r, "properties.task"),
                "run_type": _pick(r, "properties.runType"),
                "create_time": _pick(r, "properties.createTime"),
                "finish_time": _pick(r, "properties.finishTime"),
                "output_images": [
                    f"{i.get('repository')}:{i.get('tag')}"
                    for i in _pick(r, "properties.outputImages") or []
                ],
            }
            for r in data.get("value", [])
        ]
        return {"runs": runs}

    def _run_acr_task(self, params: dict, credentials: dict) -> dict:
        registry = self._acr_path(params)
        task = _seg(params, "task_name")
        body = {"type": "TaskRunRequest", "taskId": f"{registry}/tasks/{task}"}
        data = self._arm(
            "POST", registry + "/scheduleRun", "acr_tasks", credentials, body=body
        )
        return {
            "status": "accepted",
            "run_id": _pick(data, "properties.runId"),
            "run_status": _pick(data, "properties.status"),
        }

    def _list_aks_maintenance(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._aks_path(params) + "/maintenanceConfigurations",
            "aks",
            credentials,
        )
        configs = [
            {
                "id": c.get("id"),
                "name": c.get("name"),
                "time_in_week": _pick(c, "properties.timeInWeek"),
                "not_allowed_time": _pick(c, "properties.notAllowedTime"),
                "maintenance_window": _pick(c, "properties.maintenanceWindow"),
            }
            for c in data.get("value", [])
        ]
        return {"maintenance_configurations": configs}

    def _update_container_app(self, params: dict, credentials: dict) -> dict:
        path = self._container_app_path(params)
        if not params.get("image") and all(
            params.get(k) is None for k in ("min_replicas", "max_replicas")
        ):
            raise ExecutionError(BAD_REQUEST, "set image, min_replicas or max_replicas")
        current = self._arm("GET", path, "container_apps", credentials)
        template = _pick(current, "properties.template") or {}
        containers = [dict(c) for c in template.get("containers") or []]
        if params.get("image"):
            if not containers:
                raise ExecutionError(BAD_REQUEST, "container app has no containers")
            target = params.get("container_name") or containers[0].get("name")
            match = [c for c in containers if c.get("name") == target]
            if not match:
                raise ExecutionError(BAD_REQUEST, f"no container named {target}")
            match[0]["image"] = params["image"]
        scale = dict(template.get("scale") or {})
        if params.get("min_replicas") is not None:
            scale["minReplicas"] = int(params["min_replicas"])
        if params.get("max_replicas") is not None:
            scale["maxReplicas"] = int(params["max_replicas"])
        body = {
            "properties": {
                "template": {**template, "containers": containers, "scale": scale}
            }
        }
        self._arm("PATCH", path, "container_apps", credentials, body=body)
        return {
            "status": "accepted",
            "containers": [
                {"name": c.get("name"), "image": c.get("image")} for c in containers
            ],
            "min_replicas": scale.get("minReplicas"),
            "max_replicas": scale.get("maxReplicas"),
        }

    def _create_container_group(self, params: dict, credentials: dict) -> dict:
        path = self._aci_path(params)
        for key in ("location", "image"):
            if not params.get(key):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
        os_type = params.get("os_type", "Linux")
        if os_type not in ("Linux", "Windows"):
            raise ExecutionError(BAD_REQUEST, "os_type must be Linux or Windows")
        restart = params.get("restart_policy", "Always")
        if restart not in ("Always", "OnFailure", "Never"):
            raise ExecutionError(
                BAD_REQUEST, "restart_policy must be Always, OnFailure or Never"
            )
        ports = params.get("ports") or []
        if not all(isinstance(p, int) and 0 < p < 65536 for p in ports):
            raise ExecutionError(BAD_REQUEST, "ports must be TCP port numbers")
        env = params.get("environment") or {}
        if not isinstance(env, dict):
            raise ExecutionError(BAD_REQUEST, "environment must be an object")
        container = {
            "name": params.get("container_name") or params["group_name"],
            "properties": {
                "image": params["image"],
                "resources": {
                    "requests": {
                        "cpu": float(params.get("cpu", 1)),
                        "memoryInGB": float(params.get("memory_gb", 1.5)),
                    }
                },
                "ports": [{"port": p} for p in ports],
                "environmentVariables": [
                    {"name": k, "value": str(v)} for k, v in env.items()
                ],
            },
        }
        if params.get("command"):
            container["properties"]["command"] = self._string_list(params, "command")
        props = {
            "containers": [container],
            "osType": os_type,
            "restartPolicy": restart,
        }
        if params.get("public_ip"):
            ip = {
                "type": "Public",
                "ports": [{"protocol": "TCP", "port": p} for p in ports],
            }
            if params.get("dns_name_label"):
                ip["dnsNameLabel"] = params["dns_name_label"]
            props["ipAddress"] = ip
        body = {"location": params["location"], "properties": props}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, "container_instances", credentials, body=body)
        return {"container_group": self._shape_container_group(data)}

    # --- SQL HA and security, Cosmos throughput, Redis, flexible server writes ---

    def _list_failover_groups(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._sql_server_path(params) + "/failoverGroups", "sql", credentials
        )
        groups = []
        for g in data.get("value", []):
            out = _shape(
                g,
                {
                    "replication_role": "properties.replicationRole",
                    "replication_state": "properties.replicationState",
                    "failover_policy": "properties.readWriteEndpoint.failoverPolicy",
                    "grace_period_minutes": (
                        "properties.readWriteEndpoint.failoverWithDataLossGracePeriodMinutes"
                    ),
                    "databases": "properties.databases",
                },
            )
            out["partner_servers"] = [
                {"id": p.get("id"), "role": p.get("replicationRole")}
                for p in _pick(g, "properties.partnerServers") or []
            ]
            groups.append(out)
        return {"failover_groups": groups}

    def _failover_group(self, params: dict, credentials: dict) -> dict:
        path = (
            self._sql_server_path(params)
            + f"/failoverGroups/{_seg(params, 'failover_group_name')}"
        )
        action = (
            "forceFailoverAllowDataLoss"
            if params.get("allow_data_loss")
            else "failover"
        )
        self._arm("POST", f"{path}/{action}", "sql", credentials)
        return {
            "status": "accepted",
            "message": f"{action} started on server {params['server_name']}",
        }

    def _get_sql_tde(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._sql_database_path(params) + "/transparentDataEncryption/current",
            "sql",
            credentials,
        )
        return {"state": _pick(data, "properties.state")}

    def _get_sql_auditing(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET",
            self._sql_server_path(params) + "/auditingSettings/default",
            "sql",
            credentials,
        )
        # properties.storageAccountAccessKey: storage key, never shaped.
        props = data.get("properties") or {}
        return {
            "auditing": {
                "state": props.get("state"),
                "storage_endpoint": props.get("storageEndpoint"),
                "retention_days": props.get("retentionDays"),
                "is_azure_monitor_target_enabled": props.get(
                    "isAzureMonitorTargetEnabled"
                ),
                "audit_actions_and_groups": props.get("auditActionsAndGroups") or [],
                "is_devops_audit_enabled": props.get("isDevopsAuditEnabled"),
            }
        }

    def _cosmos_throughput_path(self, params: dict) -> str:
        path = (
            self._cosmos_account_path(params)
            + f"/sqlDatabases/{_seg(params, 'database_name')}"
        )
        container = _seg(params, "container_name", required=False)
        if container:
            path += f"/containers/{container}"
        return path + "/throughputSettings/default"

    @staticmethod
    def _shape_throughput(data: dict) -> dict:
        resource = _pick(data, "properties.resource") or {}
        return {
            "throughput": resource.get("throughput"),
            "autoscale_max_throughput": _pick(
                resource, "autoscaleSettings.maxThroughput"
            ),
            "minimum_throughput": resource.get("minimumThroughput"),
            "offer_replace_pending": resource.get("offerReplacePending"),
        }

    def _get_cosmos_throughput(self, params: dict, credentials: dict) -> dict:
        data = self._arm(
            "GET", self._cosmos_throughput_path(params), "cosmos_db", credentials
        )
        return {"throughput": self._shape_throughput(data)}

    def _update_cosmos_throughput(self, params: dict, credentials: dict) -> dict:
        manual = params.get("throughput")
        autoscale = params.get("autoscale_max_throughput")
        if (manual is None) == (autoscale is None):
            raise ExecutionError(
                BAD_REQUEST, "set exactly one of throughput or autoscale_max_throughput"
            )
        resource = (
            {"throughput": int(manual)}
            if manual is not None
            else {"autoscaleSettings": {"maxThroughput": int(autoscale)}}
        )
        data = self._arm(
            "PUT",
            self._cosmos_throughput_path(params),
            "cosmos_db",
            credentials,
            body={"properties": {"resource": resource}},
        )
        if not data:
            return {"status": "accepted"}
        return {"throughput": self._shape_throughput(data)}

    def _update_redis_cache(self, params: dict, credentials: dict) -> dict:
        props = {}
        if params.get("sku_name") or params.get("capacity") is not None:
            for key in ("sku_name", "family", "capacity"):
                if params.get(key) in (None, ""):
                    raise ExecutionError(
                        BAD_REQUEST, "sku_name, family and capacity go together"
                    )
            props["sku"] = {
                "name": params["sku_name"],
                "family": params["family"],
                "capacity": int(params["capacity"]),
            }
        if params.get("non_ssl_port_enabled") is not None:
            props["enableNonSslPort"] = bool(params["non_ssl_port_enabled"])
        if params.get("minimum_tls_version"):
            props["minimumTlsVersion"] = params["minimum_tls_version"]
        if params.get("public_network_access"):
            props["publicNetworkAccess"] = params["public_network_access"]
        body = {"properties": props} if props else {}
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        data = self._arm(
            "PATCH", self._redis_path(params), "redis", credentials, body=body
        )
        # properties.accessKeys: present on some write responses; never shaped.
        return {"cache": _shape(data, self._REDIS_FIELDS)}

    _REDIS_RULE_FIELDS = {
        "start_ip_address": "properties.startIP",
        "end_ip_address": "properties.endIP",
    }

    def _list_redis_rules(self, params: dict, credentials: dict) -> dict:
        rules = self._arm_list(
            self._redis_path(params) + "/firewallRules",
            "redis",
            credentials,
            self._REDIS_RULE_FIELDS,
        )
        return {"firewall_rules": rules}

    def _redis_rule_path(self, params: dict) -> str:
        return self._redis_path(params) + f"/firewallRules/{_seg(params, 'rule_name')}"

    def _create_redis_rule(self, params: dict, credentials: dict) -> dict:
        path = self._redis_rule_path(params)
        try:
            start = ipaddress.IPv4Address(str(params.get("start_ip_address")))
            end = ipaddress.IPv4Address(str(params.get("end_ip_address")))
        except ValueError as e:
            raise ExecutionError(
                BAD_REQUEST, "start_ip_address and end_ip_address must be IPv4"
            ) from e
        if start > end:
            raise ExecutionError(BAD_REQUEST, "start_ip_address must not exceed end")
        body = {"properties": {"startIP": str(start), "endIP": str(end)}}
        data = self._arm("PUT", path, "redis", credentials, body=body)
        return {"firewall_rule": _shape(data, self._REDIS_RULE_FIELDS)}

    def _delete_redis_rule(self, params: dict, credentials: dict) -> dict:
        self._arm("DELETE", self._redis_rule_path(params), "redis", credentials)
        return {"status": "deleted", "rule_name": params["rule_name"]}

    def _create_flexible_server(
        self, params: dict, credentials: dict, provider: str, api: str
    ) -> dict:
        path = self._flexible_server_path(params, provider)
        for key in (
            "location",
            "sku_name",
            "tier",
            "administrator_login",
            "administrator_password",
        ):
            if not params.get(key):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
        self._require_absent(path, api, credentials, "server")
        props = {
            "administratorLogin": params["administrator_login"],
            "administratorLoginPassword": params["administrator_password"],
            "createMode": "Default" if provider == "Microsoft.DBforMySQL" else "Create",
        }
        if params.get("version"):
            props["version"] = str(params["version"])
        if params.get("storage_size_gb") is not None:
            props["storage"] = {"storageSizeGB": int(params["storage_size_gb"])}
        if params.get("backup_retention_days") is not None:
            props["backup"] = {
                "backupRetentionDays": int(params["backup_retention_days"])
            }
        body = {
            "location": params["location"],
            "sku": {"name": params["sku_name"], "tier": params["tier"]},
            "properties": props,
        }
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        data = self._arm("PUT", path, api, credentials, body=body)
        if not data:
            return {"status": "accepted", "server_name": params["server_name"]}
        # properties.administratorLoginPassword: the password just set, never shaped.
        return {"server": _shape(data, self._FLEX_FIELDS)}

    def _update_flexible_server(
        self, params: dict, credentials: dict, provider: str, api: str
    ) -> dict:
        body = {}
        if params.get("sku_name") or params.get("tier"):
            if not (params.get("sku_name") and params.get("tier")):
                raise ExecutionError(BAD_REQUEST, "sku_name and tier go together")
            body["sku"] = {"name": params["sku_name"], "tier": params["tier"]}
        props = {}
        if params.get("storage_size_gb") is not None:
            props["storage"] = {"storageSizeGB": int(params["storage_size_gb"])}
        if params.get("backup_retention_days") is not None:
            props["backup"] = {
                "backupRetentionDays": int(params["backup_retention_days"])
            }
        if props:
            body["properties"] = props
        if params.get("tags") is not None:
            body["tags"] = params["tags"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        data = self._arm(
            "PATCH",
            self._flexible_server_path(params, provider),
            api,
            credentials,
            body=body,
        )
        if not data:
            return {"status": "accepted", "server_name": params["server_name"]}
        return {"server": _shape(data, self._FLEX_FIELDS)}

    def _create_postgres_server(self, params: dict, credentials: dict) -> dict:
        return self._create_flexible_server(params, credentials, *self._PG)

    def _update_postgres_server(self, params: dict, credentials: dict) -> dict:
        return self._update_flexible_server(params, credentials, *self._PG)

    def _create_mysql_server(self, params: dict, credentials: dict) -> dict:
        return self._create_flexible_server(params, credentials, *self._MYSQL)

    def _update_mysql_server(self, params: dict, credentials: dict) -> dict:
        return self._update_flexible_server(params, credentials, *self._MYSQL)
