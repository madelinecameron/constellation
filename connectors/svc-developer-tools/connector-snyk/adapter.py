"""Snyk adapter — pure business logic for the Snyk REST API (v3) and v1.

Auth: ``Authorization: token <api_token>`` (literal "token", NOT "Bearer").
Credentials shape: ``{"api_token": "<token>"}``.

Provider docs: https://docs.snyk.io/snyk-api

The REST API requires a pinned ``version`` query param on every call
(``2024-10-15`` here, ``2024-10-15~beta`` for Early Access areas). The
v1 surface is still required for dep graphs, ignores, integrations,
project settings, test/monitor, reporting and webhooks; both share the
same token.

Pagination: REST returns ``links.next`` (a relative URL containing
``starting_after``). The adapter extracts the cursor and surfaces it as
``next_cursor``.
"""

from functools import partial
from typing import Optional
from urllib.parse import parse_qs, quote, urlparse

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
    scrub,
)

BASE_URL = "https://api.snyk.io"
REST_VERSION = "2024-10-15"
REST_BETA_VERSION = f"{REST_VERSION}~beta"
CONTAINER_IMPORT_VERSION = "2025-09-17"
OPENSOURCE_ECOSYSTEMS = ("Dotnet", "Golang")
ASSETS_BETA_VERSION = "2025-09-28~beta"
INVENTORY_SCOPES = ("org", "group", "tenant")
PAGE_GRID = (10, 10)
PAGE_MIN_TEN = (10, 1)
PAGE_ANY = (1, 1)
SERVICE_ACCOUNT_SECRET_FIELDS = ("api_key", "client_secret", "access_token")
TEST_ECOSYSTEMS = {
    "npm": ("name", "version"),
    "pip": ("name", "version"),
    "rubygems": ("name", "version"),
    "maven": ("group", "name", "version"),
    "gradle": ("group", "name", "version"),
    "sbt": ("group", "name", "version"),
}
MANIFEST_PACKAGE_MANAGERS = (
    "npm",
    "yarn",
    "maven",
    "gradle",
    "sbt",
    "pip",
    "rubygems",
    "composer",
    "golangdep",
    "govendor",
)


def _page_size(limit, page=PAGE_GRID, maximum: int = 100) -> int:
    floor, step = page
    size = min(max(int(limit), floor), maximum)
    return -(-size // step) * step


def _seg(value, safe: str = ":@") -> str:
    text = "" if value is None else str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, "invalid path segment")
    return quote(text, safe=safe)


class SnykAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = HTTPClient(base_url=self.base_url, session=session)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "snyk.get_self": self._get_self,
            "snyk.list_orgs": self._list_orgs,
            "snyk.get_org": self._get_org,
            "snyk.list_projects": self._list_projects,
            "snyk.get_project": self._get_project,
            "snyk.delete_project": self._delete_project,
            "snyk.list_issues": self._list_issues,
            "snyk.get_issue": self._get_issue,
            "snyk.list_project_issues": self._list_project_issues,
            "snyk.list_dep_graph": self._list_dep_graph,
            "snyk.list_ignores": self._list_ignores,
            "snyk.add_ignore": self._add_ignore,
            "snyk.delete_ignore": self._delete_ignore,
            "snyk.list_targets": self._list_targets,
            "snyk.get_target": self._get_target,
            "snyk.delete_target": self._delete_target,
            "snyk.update_org": self._update_org,
            "snyk.list_groups": self._list_groups,
            "snyk.get_group": self._get_group,
            "snyk.list_group_orgs": self._list_group_orgs,
            "snyk.list_tenants": self._list_tenants,
            "snyk.get_tenant": self._get_tenant,
            "snyk.update_tenant": self._update_tenant,
            "snyk.list_org_memberships": self._list_org_memberships,
            "snyk.create_org_membership": self._create_org_membership,
            "snyk.update_org_membership": self._update_org_membership,
            "snyk.delete_org_membership": self._delete_org_membership,
            "snyk.list_group_memberships": self._list_group_memberships,
            "snyk.create_group_membership": self._create_group_membership,
            "snyk.update_group_membership": self._update_group_membership,
            "snyk.delete_group_membership": self._delete_group_membership,
            "snyk.list_group_user_org_memberships": self._list_group_user_org_memberships,
            "snyk.list_org_invites": self._list_org_invites,
            "snyk.create_org_invite": self._create_org_invite,
            "snyk.delete_org_invite": self._delete_org_invite,
            "snyk.update_project": self._update_project,
            "snyk.bulk_delete_projects": self._bulk_delete_projects,
            "snyk.get_project_sbom": self._get_project_sbom,
            "snyk.list_group_issues": self._list_group_issues,
            "snyk.get_group_issue": self._get_group_issue,
            "snyk.list_package_issues": self._list_package_issues,
            "snyk.list_issues_for_packages": self._list_issues_for_packages,
            "snyk.list_collections": self._list_collections,
            "snyk.get_collection": self._get_collection,
            "snyk.create_collection": self._create_collection,
            "snyk.update_collection": self._update_collection,
            "snyk.delete_collection": self._delete_collection,
            "snyk.list_collection_projects": self._list_collection_projects,
            "snyk.add_collection_projects": self._add_collection_projects,
            "snyk.remove_collection_projects": self._remove_collection_projects,
            "snyk.list_container_images": self._list_container_images,
            "snyk.get_container_image": self._get_container_image,
            "snyk.list_container_image_target_refs": self._list_container_image_target_refs,
            "snyk.list_policies": self._list_policies,
            "snyk.get_policy": self._get_policy,
            "snyk.create_policy": self._create_policy,
            "snyk.update_policy": self._update_policy,
            "snyk.delete_policy": self._delete_policy,
            "snyk.list_org_audit_logs": self._list_org_audit_logs,
            "snyk.list_group_audit_logs": self._list_group_audit_logs,
            "snyk.create_org_export": self._create_org_export,
            "snyk.create_group_export": self._create_group_export,
            "snyk.get_org_export_status": self._get_org_export_status,
            "snyk.get_group_export_status": self._get_group_export_status,
            "snyk.get_org_export": self._get_org_export,
            "snyk.get_group_export": self._get_group_export,
            "snyk.list_org_service_accounts": self._list_org_service_accounts,
            "snyk.get_org_service_account": self._get_org_service_account,
            "snyk.create_org_service_account": self._create_org_service_account,
            "snyk.update_org_service_account": self._update_org_service_account,
            "snyk.delete_org_service_account": self._delete_org_service_account,
            "snyk.list_group_service_accounts": self._list_group_service_accounts,
            "snyk.get_group_service_account": self._get_group_service_account,
            "snyk.create_group_service_account": self._create_group_service_account,
            "snyk.update_group_service_account": self._update_group_service_account,
            "snyk.delete_group_service_account": self._delete_group_service_account,
            "snyk.get_org_iac_settings": self._get_org_iac_settings,
            "snyk.update_org_iac_settings": self._update_org_iac_settings,
            "snyk.get_group_iac_settings": self._get_group_iac_settings,
            "snyk.update_group_iac_settings": self._update_group_iac_settings,
            "snyk.get_org_sast_settings": self._get_org_sast_settings,
            "snyk.update_org_sast_settings": self._update_org_sast_settings,
            "snyk.get_pr_template": self._get_pr_template,
            "snyk.set_pr_template": self._set_pr_template,
            "snyk.delete_pr_template": self._delete_pr_template,
            "snyk.list_custom_base_images": self._list_custom_base_images,
            "snyk.get_custom_base_image": self._get_custom_base_image,
            "snyk.create_custom_base_image": self._create_custom_base_image,
            "snyk.update_custom_base_image": self._update_custom_base_image,
            "snyk.delete_custom_base_image": self._delete_custom_base_image,
            "snyk.list_personal_access_tokens": self._list_personal_access_tokens,
            "snyk.delete_personal_access_token": self._delete_personal_access_token,
            "snyk.list_self_apps": self._list_self_apps,
            "snyk.revoke_self_app": self._revoke_self_app,
            "snyk.list_self_app_sessions": self._list_self_app_sessions,
            "snyk.revoke_self_app_session": self._revoke_self_app_session,
            "snyk.list_self_app_installs": self._list_self_app_installs,
            "snyk.delete_self_app_install": self._delete_self_app_install,
            "snyk.get_slack_settings": self._get_slack_settings,
            "snyk.create_slack_settings": self._create_slack_settings,
            "snyk.delete_slack_settings": self._delete_slack_settings,
            "snyk.list_slack_project_settings": self._list_slack_project_settings,
            "snyk.create_slack_project_settings": self._create_slack_project_settings,
            "snyk.update_slack_project_settings": self._update_slack_project_settings,
            "snyk.delete_slack_project_settings": self._delete_slack_project_settings,
            "snyk.list_slack_channels": self._list_slack_channels,
            "snyk.get_slack_channel": self._get_slack_channel,
            "snyk.get_user": self._get_user,
            "snyk.get_user_notification_settings": self._get_user_notification_settings,
            "snyk.update_user_notification_settings": self._update_user_notification_settings,
            "snyk.get_org_notification_settings": self._get_org_notification_settings,
            "snyk.update_org_notification_settings": self._update_org_notification_settings,
            "snyk.get_group_settings": self._get_group_settings,
            "snyk.update_group_settings": self._update_group_settings,
            "snyk.list_group_members": self._list_group_members,
            "snyk.add_group_org_member": self._add_group_org_member,
            "snyk.list_group_tags": self._list_group_tags,
            "snyk.delete_group_tag": self._delete_group_tag,
            "snyk.list_group_roles": self._list_group_roles,
            "snyk.create_org": self._create_org,
            "snyk.delete_org": self._delete_org,
            "snyk.list_org_members": self._list_org_members,
            "snyk.get_org_settings": self._get_org_settings,
            "snyk.update_org_settings": self._update_org_settings,
            "snyk.update_org_member_role": self._update_org_member_role,
            "snyk.remove_org_member": self._remove_org_member,
            "snyk.provision_org_user": self._provision_org_user,
            "snyk.list_org_provisions": self._list_org_provisions,
            "snyk.delete_org_provision": self._delete_org_provision,
            "snyk.list_entitlements": self._list_entitlements,
            "snyk.get_entitlement": self._get_entitlement,
            "snyk.list_integrations": self._list_integrations,
            "snyk.get_integration_by_type": self._get_integration_by_type,
            "snyk.get_integration_settings": self._get_integration_settings,
            "snyk.update_integration_settings": self._update_integration_settings,
            "snyk.import_targets": self._import_targets,
            "snyk.get_import_job": self._get_import_job,
            "snyk.activate_project": self._activate_project,
            "snyk.deactivate_project": self._deactivate_project,
            "snyk.move_project": self._move_project,
            "snyk.add_project_tag": self._add_project_tag,
            "snyk.remove_project_tag": self._remove_project_tag,
            "snyk.apply_project_attributes": self._apply_project_attributes,
            "snyk.get_project_settings": self._get_project_settings,
            "snyk.update_project_settings": self._update_project_settings,
            "snyk.delete_project_settings": self._delete_project_settings,
            "snyk.list_project_snapshots": self._list_project_snapshots,
            "snyk.list_snapshot_issues": self._list_snapshot_issues,
            "snyk.list_issue_paths": self._list_issue_paths,
            "snyk.get_ignore": self._get_ignore,
            "snyk.replace_ignores": self._replace_ignores,
            "snyk.list_jira_issues": self._list_jira_issues,
            "snyk.create_jira_issue": self._create_jira_issue,
            "snyk.list_dependencies": self._list_dependencies,
            "snyk.list_licenses": self._list_licenses,
            "snyk.test_public_package": self._test_public_package,
            "snyk.test_manifest": self._test_manifest,
            "snyk.test_dep_graph": self._test_dep_graph,
            "snyk.monitor_dep_graph": self._monitor_dep_graph,
            "snyk.list_reporting_latest_issues": self._list_reporting_latest_issues,
            "snyk.list_reporting_issues": self._list_reporting_issues,
            "snyk.get_reporting_latest_issue_counts": self._get_reporting_latest_issue_counts,
            "snyk.get_reporting_issue_counts": self._get_reporting_issue_counts,
            "snyk.get_reporting_latest_project_counts": self._get_reporting_latest_project_counts,
            "snyk.get_reporting_project_counts": self._get_reporting_project_counts,
            "snyk.get_reporting_test_counts": self._get_reporting_test_counts,
            "snyk.list_webhooks": self._list_webhooks,
            "snyk.get_webhook": self._get_webhook,
            "snyk.create_webhook": self._create_webhook,
            "snyk.delete_webhook": self._delete_webhook,
            "snyk.ping_webhook": self._ping_webhook,
            "snyk.list_sast_rule_extensions": self._list_sast_rule_extensions,
            "snyk.get_sast_rule_extension": self._get_sast_rule_extension,
            "snyk.create_sast_rule_extension": self._create_sast_rule_extension,
            "snyk.update_sast_rule_extension": self._update_sast_rule_extension,
            "snyk.delete_sast_rule_extension": self._delete_sast_rule_extension,
            "snyk.create_sast_rule_extension_test": self._create_sast_rule_extension_test,
            "snyk.get_sast_rule_extension_test": self._get_sast_rule_extension_test,
            "snyk.get_sast_rule_extension_test_results": self._get_sast_rule_extension_test_results,
            "snyk.list_secrets_rule_extensions": self._list_secrets_rule_extensions,
            "snyk.get_secrets_rule_extension": self._get_secrets_rule_extension,
            "snyk.create_secrets_rule_extension": self._create_secrets_rule_extension,
            "snyk.update_secrets_rule_extension": self._update_secrets_rule_extension,
            "snyk.delete_secrets_rule_extension": self._delete_secrets_rule_extension,
            "snyk.list_rule_extension_assignments": self._list_rule_extension_assignments,
            "snyk.create_rule_extension_assignments": self._create_rule_extension_assignments,
            "snyk.delete_rule_extension_assignments": self._delete_rule_extension_assignments,
            "snyk.list_org_apps": self._list_org_apps,
            "snyk.get_org_app": self._get_org_app,
            "snyk.create_org_app": self._create_org_app,
            "snyk.update_org_app": self._update_org_app,
            "snyk.delete_org_app": self._delete_org_app,
            "snyk.list_org_app_installs": self._list_org_app_installs,
            "snyk.install_org_app": self._install_org_app,
            "snyk.delete_org_app_install": self._delete_org_app_install,
            "snyk.list_group_app_installs": self._list_group_app_installs,
            "snyk.install_group_app": self._install_group_app,
            "snyk.delete_group_app_install": self._delete_group_app_install,
            "snyk.get_org_opensource_broker": self._get_org_opensource_broker,
            "snyk.enable_org_opensource_broker": self._enable_org_opensource_broker,
            "snyk.delete_org_opensource_broker": self._delete_org_opensource_broker,
            "snyk.get_group_opensource_broker": self._get_group_opensource_broker,
            "snyk.enable_group_opensource_broker": self._enable_group_opensource_broker,
            "snyk.delete_group_opensource_broker": self._delete_group_opensource_broker,
            "snyk.get_org_ecosystem_broker_settings": self._get_org_ecosystem_broker_settings,
            "snyk.update_org_ecosystem_broker_settings": self._update_org_ecosystem_broker_settings,
            "snyk.get_org_private_registry_settings": self._get_org_private_registry_settings,
            "snyk.update_org_private_registry_settings": self._update_org_private_registry_settings,
            "snyk.list_broker_deployments": self._list_broker_deployments,
            "snyk.list_install_broker_deployments": self._list_install_broker_deployments,
            "snyk.create_broker_deployment": self._create_broker_deployment,
            "snyk.update_broker_deployment": self._update_broker_deployment,
            "snyk.delete_broker_deployment": self._delete_broker_deployment,
            "snyk.list_broker_connections": self._list_broker_connections,
            "snyk.get_broker_connection": self._get_broker_connection,
            "snyk.create_broker_connection": self._create_broker_connection,
            "snyk.update_broker_connection": self._update_broker_connection,
            "snyk.delete_broker_connection": self._delete_broker_connection,
            "snyk.delete_broker_connections": self._delete_broker_connections,
            "snyk.list_org_broker_connections": self._list_org_broker_connections,
            "snyk.list_broker_connection_integrations": self._list_broker_connection_integrations,
            "snyk.create_broker_connection_integration": self._create_broker_connection_integration,
            "snyk.delete_broker_connection_integration": self._delete_broker_connection_integration,
            "snyk.list_broker_bulk_migration_orgs": self._list_broker_bulk_migration_orgs,
            "snyk.start_broker_bulk_migration": self._start_broker_bulk_migration,
            "snyk.list_deployment_broker_contexts": self._list_deployment_broker_contexts,
            "snyk.list_connection_broker_contexts": self._list_connection_broker_contexts,
            "snyk.get_broker_context": self._get_broker_context,
            "snyk.create_broker_context": self._create_broker_context,
            "snyk.update_broker_context": self._update_broker_context,
            "snyk.delete_broker_context": self._delete_broker_context,
            "snyk.update_broker_context_integration": self._update_broker_context_integration,
            "snyk.delete_broker_context_integration": self._delete_broker_context_integration,
            "snyk.list_broker_credentials": self._list_broker_credentials,
            "snyk.get_broker_credential": self._get_broker_credential,
            "snyk.create_broker_credentials": self._create_broker_credentials,
            "snyk.update_broker_credential": self._update_broker_credential,
            "snyk.delete_broker_credential": self._delete_broker_credential,
            "snyk.get_container_import_policy": self._get_container_import_policy,
            "snyk.create_container_import_policy": self._create_container_import_policy,
            "snyk.update_container_import_policy": self._update_container_import_policy,
            "snyk.delete_container_import_policy": self._delete_container_import_policy,
            "snyk.create_container_import_dry_run": self._create_container_import_dry_run,
            "snyk.get_container_import_dry_run": self._get_container_import_dry_run,
            "snyk.add_integration": self._add_integration,
            "snyk.update_integration": self._update_integration,
            "snyk.delete_integration_credentials": self._delete_integration_credentials,
            "snyk.switch_integration_broker_token": self._switch_integration_broker_token,
            "snyk.clone_integration": self._clone_integration,
            "snyk.list_self_access_requests": self._list_self_access_requests,
            "snyk.get_org_user": self._get_org_user,
            "snyk.update_group_user_role": self._update_group_user_role,
            "snyk.list_group_sso_connections": self._list_group_sso_connections,
            "snyk.list_group_sso_connection_users": self._list_group_sso_connection_users,
            "snyk.delete_group_sso_connection_user": self._delete_group_sso_connection_user,
            "snyk.list_tenant_roles": self._list_tenant_roles,
            "snyk.get_tenant_role": self._get_tenant_role,
            "snyk.create_tenant_role": self._create_tenant_role,
            "snyk.update_tenant_role": self._update_tenant_role,
            "snyk.delete_tenant_role": self._delete_tenant_role,
            "snyk.list_tenant_memberships": self._list_tenant_memberships,
            "snyk.update_tenant_membership": self._update_tenant_membership,
            "snyk.delete_tenant_membership": self._delete_tenant_membership,
            "snyk.list_group_policies": self._list_group_policies,
            "snyk.create_group_policy": self._create_group_policy,
            "snyk.update_group_policy": self._update_group_policy,
            "snyk.delete_group_policy": self._delete_group_policy,
            "snyk.list_policy_events": self._list_policy_events,
            "snyk.get_package": self._get_package,
            "snyk.get_package_version": self._get_package_version,
            "snyk.list_org_language_settings": self._list_org_language_settings,
            "snyk.update_org_language_settings": self._update_org_language_settings,
            "snyk.get_org_opensource_settings": self._get_org_opensource_settings,
            "snyk.get_org_secrets_settings": self._get_org_secrets_settings,
            "snyk.update_org_secrets_settings": self._update_org_secrets_settings,
            "snyk.list_risk_db_models": self._list_risk_db_models,
            "snyk.get_risk_db_model": self._get_risk_db_model,
            "snyk.create_ai_bom": self._create_ai_bom,
            "snyk.upload_ai_bom": self._upload_ai_bom,
            "snyk.get_ai_bom_job": self._get_ai_bom_job,
            "snyk.get_ai_bom": self._get_ai_bom,
            "snyk.list_cloud_environments": self._list_cloud_environments,
            "snyk.create_cloud_environment": self._create_cloud_environment,
            "snyk.update_cloud_environment": self._update_cloud_environment,
            "snyk.delete_cloud_environment": self._delete_cloud_environment,
            "snyk.generate_cloud_permissions": self._generate_cloud_permissions,
            "snyk.list_cloud_resources": self._list_cloud_resources,
            "snyk.list_cloud_scans": self._list_cloud_scans,
            "snyk.create_cloud_scan": self._create_cloud_scan,
            "snyk.get_cloud_scan": self._get_cloud_scan,
            "snyk.create_test": self._create_test,
            "snyk.get_test_job": self._get_test_job,
            "snyk.get_test": self._get_test,
            "snyk.list_test_findings": self._list_test_findings,
            "snyk.list_test_component_findings": self._list_test_component_findings,
            "snyk.create_findings_document": self._create_findings_document,
            "snyk.get_findings_document_job": self._get_findings_document_job,
            "snyk.create_sbom_test": self._create_sbom_test,
            "snyk.get_sbom_test": self._get_sbom_test,
            "snyk.get_sbom_test_results": self._get_sbom_test_results,
            "snyk.search_group_assets": self._search_group_assets,
            "snyk.get_group_asset": self._get_group_asset,
            "snyk.update_group_asset": self._update_group_asset,
            "snyk.list_group_asset_related_assets": self._list_group_asset_related_assets,
            "snyk.list_group_asset_projects": self._list_group_asset_projects,
            "snyk.list_org_repository_aliases": self._list_org_repository_aliases,
            "snyk.add_org_repository_aliases": self._add_org_repository_aliases,
            "snyk.remove_org_repository_aliases": self._remove_org_repository_aliases,
            "snyk.list_group_repository_aliases": self._list_group_repository_aliases,
            "snyk.add_group_repository_aliases": self._add_group_repository_aliases,
            "snyk.remove_group_repository_aliases": self._remove_group_repository_aliases,
        }
        handlers.update(self._inventory_handlers())
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "snyk.get_self", credentials)

    # -- HTTP plumbing ------------------------------------------------------

    def _token(self, credentials: dict) -> str:
        token = credentials.get("api_token")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "api_token is required")
        return token

    def _headers(self, credentials: dict) -> dict:
        # Snyk uses a literal "token" prefix, NOT "Bearer". Common pitfall.
        return {
            "Authorization": f"token {self._token(credentials)}",
            "Accept": "application/vnd.api+json",
        }

    @staticmethod
    def _clean_query(query: Optional[dict], repeat: tuple = ()) -> dict:
        params: dict = {}
        for k, v in (query or {}).items():
            if v is None or v == "":
                continue
            if isinstance(v, bool):
                params[k] = "true" if v else "false"
            elif isinstance(v, (list, tuple)):
                if v and k in repeat:
                    params[k] = [str(x) for x in v]
                elif v:
                    params[k] = ",".join(str(x) for x in v)
            else:
                params[k] = v
        return params

    def _rest(
        self,
        method: str,
        path: str,
        credentials: dict,
        query: Optional[dict] = None,
        body: Optional[dict] = None,
        version: str = REST_VERSION,
        accept: Optional[str] = None,
        content_type: str = "application/vnd.api+json",
        repeat: tuple = (),
    ) -> dict:
        params = {"version": version, **self._clean_query(query, repeat)}
        headers = self._headers(credentials)
        if accept:
            headers["Accept"] = accept
        kwargs: dict = {"headers": headers, "params": params}
        if body is not None:
            headers["Content-Type"] = content_type
            kwargs["json"] = body
        resp = self.http.request(method, path, **kwargs)
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    def _rest_get(
        self,
        path: str,
        credentials: dict,
        query: Optional[dict] = None,
    ) -> dict:
        return self._rest("GET", path, credentials, query)

    def _rest_delete(self, path: str, credentials: dict) -> None:
        self._rest("DELETE", path, credentials)

    def _v1_request(
        self,
        method: str,
        path: str,
        credentials: dict,
        json_body=None,
        query: Optional[dict] = None,
    ):
        headers = {
            "Authorization": f"token {self._token(credentials)}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        kwargs: dict = {"headers": headers}
        if json_body is not None:
            kwargs["json"] = json_body
        params = self._clean_query(query)
        if params:
            kwargs["params"] = params
        resp = self.http.request(method, path, **kwargs)
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    def _require(self, params: dict, *fields: str) -> None:
        for field in fields:
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")

    @staticmethod
    def _pick(params: dict, *keys: str) -> dict:
        return {k: params[k] for k in keys if params.get(k) not in (None, "")}

    @staticmethod
    def _id_list(params: dict, field: str, max_items: int = 100) -> list:
        ids = params.get(field)
        if not isinstance(ids, list) or not ids:
            raise ExecutionError(BAD_REQUEST, f"{field} must be a non-empty list")
        if len(ids) > max_items:
            raise ExecutionError(
                BAD_REQUEST, f"{field} accepts at most {max_items} items"
            )
        return ids

    @staticmethod
    def _jsonapi(
        type_: str,
        attributes: Optional[dict] = None,
        id_: Optional[str] = None,
        relationships: Optional[dict] = None,
    ) -> dict:
        data: dict = {"type": type_}
        if id_ is not None:
            data["id"] = id_
        if attributes is not None:
            data["attributes"] = attributes
        if relationships is not None:
            data["relationships"] = relationships
        return {"data": data}

    @staticmethod
    def _rel(type_: str, id_: str) -> dict:
        return {"data": {"id": id_, "type": type_}}

    def _rest_list(
        self,
        path: str,
        params: dict,
        credentials: dict,
        *extra: str,
        version: str = REST_VERSION,
        page=PAGE_GRID,
    ) -> dict:
        query = self._list_query(params, *extra, page=page)
        data = self._rest("GET", path, credentials, query, version=version)
        return {
            "data": (data or {}).get("data") or [],
            "next_cursor": self._next_cursor(data),
        }

    def _rest_one(
        self,
        method: str,
        path: str,
        credentials: dict,
        query: Optional[dict] = None,
        body: Optional[dict] = None,
        version: str = REST_VERSION,
    ) -> dict:
        data = self._rest(method, path, credentials, query, body, version)
        return {"data": (data or {}).get("data") or {}}

    @staticmethod
    def _next_cursor(payload: dict, key: str = "starting_after") -> Optional[str]:
        """Extract the cursor named ``key`` from a REST response's links.next."""
        links = (payload or {}).get("links") or {}
        next_url = links.get("next")
        if isinstance(next_url, dict):
            next_url = next_url.get("href")
        if not next_url:
            return None
        qs = parse_qs(urlparse(next_url).query)
        return (qs.get(key) or [None])[0]

    def _list_query(self, params: dict, *extra: str, page=PAGE_GRID) -> dict:
        query: dict = {}
        limit = params.get("limit")
        if limit is not None:
            query["limit"] = _page_size(limit, page)
        if params.get("starting_after"):
            query["starting_after"] = params["starting_after"]
        for key in extra:
            value = params.get(key)
            if value is not None and value != "":
                query[key] = value
        return query

    # -- Identity / verify --------------------------------------------------

    def _get_self(self, params: dict, credentials: dict) -> dict:
        data = self._rest_get("/rest/self", credentials)
        # Snyk's /rest/self does not echo the api_token in any documented
        # field, but the user record may carry secondary identifiers (e.g.
        # username) the caller already trusts. Pass through as-is.
        return {"data": (data or {}).get("data") or {}}

    # -- Orgs ---------------------------------------------------------------

    def _list_orgs(self, params: dict, credentials: dict) -> dict:
        query = self._list_query(params, "group_id", "is_personal", "slug", "name")
        data = self._rest_get("/rest/orgs", credentials, query)
        items = (data or {}).get("data") or []
        return {
            "data": [
                {
                    "id": o.get("id"),
                    "attributes": {
                        "name": (o.get("attributes") or {}).get("name"),
                        "slug": (o.get("attributes") or {}).get("slug"),
                    },
                }
                for o in items
            ],
            "next_cursor": self._next_cursor(data),
        }

    def _get_org(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        data = self._rest_get(f"/rest/orgs/{_seg(params['org_id'])}", credentials)
        return {"data": (data or {}).get("data") or {}}

    # -- Projects -----------------------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        query = self._list_query(
            params,
            "names",
            "origins",
            "types",
            "target_id",
            "target_reference",
            "target_file",
            "target_runtime",
            "ids",
            "names_start_with",
            "tags",
            "business_criticality",
            "environment",
            "lifecycle",
            "cli_monitored_before",
            "cli_monitored_after",
            "importing_user_public_id",
        )
        if isinstance(query.get("target_id"), str):
            query["target_id"] = [
                t.strip() for t in query["target_id"].split(",") if t.strip()
            ]
        data = self._rest(
            "GET",
            f"/rest/orgs/{_seg(params['org_id'])}/projects",
            credentials,
            query,
            repeat=("target_id",),
        )
        items = (data or {}).get("data") or []
        return {
            "data": [
                {
                    "id": p.get("id"),
                    "attributes": {
                        "name": (p.get("attributes") or {}).get("name"),
                        "type": (p.get("attributes") or {}).get("type"),
                        "origin": (p.get("attributes") or {}).get("origin"),
                        "status": (p.get("attributes") or {}).get("status"),
                        "target_reference": (p.get("attributes") or {}).get(
                            "target_reference"
                        ),
                    },
                }
                for p in items
            ],
            "next_cursor": self._next_cursor(data),
        }

    def _get_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id")
        data = self._rest_get(
            f"/rest/orgs/{_seg(params['org_id'])}/projects/{_seg(params['project_id'])}",
            credentials,
            self._pick(
                params,
                "expand",
                "meta.latest_issue_counts",
                "meta.latest_dependency_total",
            ),
        )
        return {"data": (data or {}).get("data") or {}}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id")
        self._rest_delete(
            f"/rest/orgs/{_seg(params['org_id'])}/projects/{_seg(params['project_id'])}",
            credentials,
        )
        return {"deleted": True, "project_id": params["project_id"]}

    # -- Issues -------------------------------------------------------------

    def _list_issues(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        query = self._list_query(
            params,
            "scan_item.id",
            "scan_item.type",
            "type",
            "effective_severity_level",
            "status",
            "updated_before",
            "updated_after",
            "created_before",
            "created_after",
            "include_code_flows",
        )
        if "ignored" in params and params["ignored"] is not None:
            query["ignored"] = "true" if params["ignored"] else "false"
        # Default scan_item.type to "project" when scan_item.id is provided
        # without an explicit type, matching the spec default.
        if query.get("scan_item.id") and not query.get("scan_item.type"):
            query["scan_item.type"] = "project"
        data = self._rest_get(
            f"/rest/orgs/{_seg(params['org_id'])}/issues", credentials, query
        )
        items = (data or {}).get("data") or []
        return {
            "data": [
                {
                    "id": i.get("id"),
                    "attributes": {
                        "title": (i.get("attributes") or {}).get("title"),
                        "key": (i.get("attributes") or {}).get("key"),
                        "effective_severity_level": (i.get("attributes") or {}).get(
                            "effective_severity_level"
                        ),
                        "status": (i.get("attributes") or {}).get("status"),
                        "type": (i.get("attributes") or {}).get("type"),
                        "ignored": (i.get("attributes") or {}).get("ignored"),
                        "problems": (i.get("attributes") or {}).get("problems"),
                        "coordinates": (i.get("attributes") or {}).get("coordinates"),
                    },
                }
                for i in items
            ],
            "next_cursor": self._next_cursor(data),
        }

    def _get_issue(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "issue_id")
        data = self._rest_get(
            f"/rest/orgs/{_seg(params['org_id'])}/issues/{_seg(params['issue_id'])}",
            credentials,
            self._pick(params, "include_code_flows"),
        )
        return {"data": (data or {}).get("data") or {}}

    def _list_project_issues(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id")
        body: dict = {}
        if params.get("filters"):
            body["filters"] = params["filters"]
        if "includeDescription" in params:
            body["includeDescription"] = bool(params["includeDescription"])
        if "includeIntroducedThrough" in params:
            body["includeIntroducedThrough"] = bool(params["includeIntroducedThrough"])
        data = self._v1_request(
            "POST",
            f"/v1/org/{_seg(params['org_id'])}/project/{_seg(params['project_id'])}/aggregated-issues",
            credentials,
            json_body=body,
        )
        return {"issues": (data or {}).get("issues") or []}

    def _list_dep_graph(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id")
        data = self._v1_request(
            "GET",
            f"/v1/org/{_seg(params['org_id'])}/project/{_seg(params['project_id'])}/dep-graph",
            credentials,
        )
        return {"depGraph": (data or {}).get("depGraph") or {}}

    # -- Ignores ------------------------------------------------------------

    def _list_ignores(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id")
        data = self._v1_request(
            "GET",
            f"/v1/org/{_seg(params['org_id'])}/project/{_seg(params['project_id'])}/ignores",
            credentials,
        )
        return {"ignores": data or {}}

    def _add_ignore(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id", "issue_id", "reasonType")
        body = {"reasonType": params["reasonType"]}
        if params.get("reason"):
            body["reason"] = params["reason"]
        if "disregardIfFixable" in params:
            body["disregardIfFixable"] = bool(params["disregardIfFixable"])
        if params.get("expires"):
            body["expires"] = params["expires"]
        data = self._v1_request(
            "POST",
            f"/v1/org/{_seg(params['org_id'])}/project/{_seg(params['project_id'])}/ignore/{_seg(params['issue_id'])}",
            credentials,
            json_body=body,
        )
        return {"ignore": data or {}}

    def _delete_ignore(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id", "issue_id")
        self._v1_request(
            "DELETE",
            f"/v1/org/{_seg(params['org_id'])}/project/{_seg(params['project_id'])}/ignore/{_seg(params['issue_id'])}",
            credentials,
        )
        return {"deleted": True, "issue_id": params["issue_id"]}

    # -- Targets ------------------------------------------------------------

    def _list_targets(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        query = self._list_query(
            params,
            "is_private",
            "exclude_empty",
            "url",
            "source_types",
            "display_name",
            "created_gte",
            page=PAGE_ANY,
        )
        data = self._rest_get(
            f"/rest/orgs/{_seg(params['org_id'])}/targets", credentials, query
        )
        items = (data or {}).get("data") or []
        return {
            "data": [
                {
                    "id": t.get("id"),
                    "attributes": {
                        "displayName": (t.get("attributes") or {}).get("displayName"),
                        "url": (t.get("attributes") or {}).get("url"),
                    },
                }
                for t in items
            ],
            "next_cursor": self._next_cursor(data),
        }

    def _get_target(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "target_id")
        return self._rest_one(
            "GET",
            f"/rest/orgs/{_seg(params['org_id'])}/targets/{_seg(params['target_id'])}",
            credentials,
        )

    def _delete_target(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "target_id")
        self._rest_delete(
            f"/rest/orgs/{_seg(params['org_id'])}/targets/{_seg(params['target_id'])}",
            credentials,
        )
        return {"deleted": True, "target_id": params["target_id"]}

    # -- Orgs, groups, tenants ----------------------------------------------

    def _update_org(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "name")
        return self._rest_one(
            "PATCH",
            f"/rest/orgs/{_seg(params['org_id'])}",
            credentials,
            body=self._jsonapi("org", {"name": params["name"]}, params["org_id"]),
        )

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            "/rest/groups", params, credentials, version=REST_BETA_VERSION
        )

    def _get_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id")
        return self._rest_one(
            "GET",
            f"/rest/groups/{_seg(params['group_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )

    def _list_group_orgs(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id")
        return self._rest_list(
            f"/rest/groups/{_seg(params['group_id'])}/orgs",
            params,
            credentials,
            "name",
            "slug",
        )

    def _list_tenants(self, params: dict, credentials: dict) -> dict:
        return self._rest_list("/rest/tenants", params, credentials, "name")

    def _get_tenant(self, params: dict, credentials: dict) -> dict:
        self._require(params, "tenant_id")
        return self._rest_one(
            "GET", f"/rest/tenants/{_seg(params['tenant_id'])}", credentials
        )

    def _update_tenant(self, params: dict, credentials: dict) -> dict:
        self._require(params, "tenant_id", "name")
        return self._rest_one(
            "PATCH",
            f"/rest/tenants/{_seg(params['tenant_id'])}",
            credentials,
            body=self._jsonapi("tenant", {"name": params["name"]}, params["tenant_id"]),
        )

    # -- Memberships and invites --------------------------------------------

    _MEMBERSHIP_FILTERS = (
        "email",
        "user_id",
        "username",
        "role_name",
        "sort_by",
        "sort_order",
    )

    def _list_org_memberships(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        return self._rest_list(
            f"/rest/orgs/{_seg(params['org_id'])}/memberships",
            params,
            credentials,
            *self._MEMBERSHIP_FILTERS,
        )

    def _create_org_membership(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "user_id", "role_id")
        body = self._jsonapi(
            "org_membership",
            relationships={
                "org": self._rel("org", params["org_id"]),
                "role": self._rel("org_role", params["role_id"]),
                "user": self._rel("user", params["user_id"]),
            },
        )
        return self._rest_one(
            "POST",
            f"/rest/orgs/{_seg(params['org_id'])}/memberships",
            credentials,
            body=body,
        )

    def _update_org_membership(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "membership_id", "role_id")
        body = self._jsonapi(
            "org_membership",
            {},
            params["membership_id"],
            {"role": self._rel("org_role", params["role_id"])},
        )
        return self._rest_one(
            "PATCH",
            f"/rest/orgs/{_seg(params['org_id'])}/memberships/{_seg(params['membership_id'])}",
            credentials,
            body=body,
        )

    def _delete_org_membership(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "membership_id")
        self._rest_delete(
            f"/rest/orgs/{_seg(params['org_id'])}/memberships/{_seg(params['membership_id'])}",
            credentials,
        )
        return {"deleted": True, "membership_id": params["membership_id"]}

    def _list_group_memberships(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id")
        return self._rest_list(
            f"/rest/groups/{_seg(params['group_id'])}/memberships",
            params,
            credentials,
            *self._MEMBERSHIP_FILTERS,
            "include_group_membership_count",
        )

    def _create_group_membership(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id", "user_id", "role_id")
        body = self._jsonapi(
            "group_membership",
            relationships={
                "group": self._rel("group", params["group_id"]),
                "role": self._rel("group_role", params["role_id"]),
                "user": self._rel("user", params["user_id"]),
            },
        )
        return self._rest_one(
            "POST",
            f"/rest/groups/{_seg(params['group_id'])}/memberships",
            credentials,
            body=body,
        )

    def _update_group_membership(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id", "membership_id", "role_id")
        body = self._jsonapi(
            "group_membership",
            {},
            params["membership_id"],
            {"role": self._rel("group_role", params["role_id"])},
        )
        return self._rest_one(
            "PATCH",
            f"/rest/groups/{_seg(params['group_id'])}/memberships/{_seg(params['membership_id'])}",
            credentials,
            body=body,
        )

    def _delete_group_membership(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id", "membership_id")
        self._rest(
            "DELETE",
            f"/rest/groups/{_seg(params['group_id'])}/memberships/{_seg(params['membership_id'])}",
            credentials,
            self._pick(params, "cascade"),
        )
        return {"deleted": True, "membership_id": params["membership_id"]}

    def _list_group_user_org_memberships(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id", "user_id")
        return self._rest_list(
            f"/rest/groups/{_seg(params['group_id'])}/org_memberships",
            params,
            credentials,
            "user_id",
            "org_name",
            "role_name",
        )

    def _list_org_invites(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        return self._rest_list(
            f"/rest/orgs/{_seg(params['org_id'])}/invites", params, credentials
        )

    def _create_org_invite(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "email", "role_id")
        return self._rest_one(
            "POST",
            f"/rest/orgs/{_seg(params['org_id'])}/invites",
            credentials,
            body=self._jsonapi(
                "org_invitation",
                {"email": params["email"], "role": params["role_id"]},
            ),
        )

    def _delete_org_invite(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "invite_id")
        self._rest_delete(
            f"/rest/orgs/{_seg(params['org_id'])}/invites/{_seg(params['invite_id'])}",
            credentials,
        )
        return {"deleted": True, "invite_id": params["invite_id"]}

    # -- Projects (REST) ----------------------------------------------------

    def _update_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id")
        attributes = self._pick(
            params,
            "business_criticality",
            "environment",
            "lifecycle",
            "tags",
            "test_frequency",
        )
        relationships: dict = {}
        if params.get("owner_id"):
            relationships["owner"] = self._rel("user", params["owner_id"])
        if not attributes and not relationships:
            raise ExecutionError(BAD_REQUEST, "no project fields to update")
        return self._rest_one(
            "PATCH",
            f"/rest/orgs/{_seg(params['org_id'])}/projects/{_seg(params['project_id'])}",
            credentials,
            self._pick(params, "expand"),
            self._jsonapi("project", attributes, params["project_id"], relationships),
        )

    def _bulk_delete_projects(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        ids = self._id_list(params, "project_ids")
        body: dict = {"data": [{"id": i, "type": "project"} for i in ids]}
        if params.get("exclude_from_future_scans") is not None:
            body["meta"] = {
                "exclude_from_future_scans": bool(params["exclude_from_future_scans"])
            }
        self._rest(
            "POST",
            f"/rest/orgs/{_seg(params['org_id'])}/projects/bulk-delete",
            credentials,
            body=body,
        )
        return {"deleted": True, "project_ids": ids}

    def _get_project_sbom(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "project_id")
        data = self._rest(
            "GET",
            f"/rest/orgs/{_seg(params['org_id'])}/projects/{_seg(params['project_id'])}/sbom",
            credentials,
            self._pick(params, "format", "exclude", "go_module_level"),
            accept="application/vnd.cyclonedx+json, application/json, application/vnd.api+json",
            repeat=("exclude",),
        )
        return {"sbom": data or {}}

    # -- Issues (group / package) -------------------------------------------

    _ISSUE_FILTERS = (
        "scan_item.id",
        "scan_item.type",
        "type",
        "effective_severity_level",
        "status",
        "ignored",
        "updated_before",
        "updated_after",
        "created_before",
        "created_after",
        "include_code_flows",
    )

    def _list_group_issues(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id")
        if params.get("scan_item.id") and not params.get("scan_item.type"):
            params = {**params, "scan_item.type": "project"}
        return self._rest_list(
            f"/rest/groups/{_seg(params['group_id'])}/issues",
            params,
            credentials,
            *self._ISSUE_FILTERS,
        )

    def _get_group_issue(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id", "issue_id")
        return self._rest_one(
            "GET",
            f"/rest/groups/{_seg(params['group_id'])}/issues/{_seg(params['issue_id'])}",
            credentials,
            self._pick(params, "include_code_flows"),
        )

    def _list_package_issues(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "purl")
        query = self._pick(params, "offset")
        if params.get("limit") is not None:
            query["limit"] = _page_size(params["limit"], PAGE_ANY, 1000)
        data = self._rest(
            "GET",
            f"/rest/orgs/{_seg(params['org_id'])}/packages/{_seg(params['purl'], safe='')}/issues",
            credentials,
            query,
        )
        return {
            "data": (data or {}).get("data") or [],
            "meta": (data or {}).get("meta") or {},
        }

    def _list_issues_for_packages(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        purls = self._id_list(params, "purls", 1000)
        data = self._rest(
            "POST",
            f"/rest/orgs/{_seg(params['org_id'])}/packages/issues",
            credentials,
            body=self._jsonapi("resource", {"purls": purls}),
        )
        return {
            "data": (data or {}).get("data") or [],
            "meta": (data or {}).get("meta") or {},
        }

    # -- Collections --------------------------------------------------------

    def _collection_path(self, params: dict, suffix: str = "") -> str:
        self._require(params, "org_id", "collection_id")
        return (
            f"/rest/orgs/{_seg(params['org_id'])}/collections/"
            f"{_seg(params['collection_id'])}{suffix}"
        )

    def _list_collections(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        return self._rest_list(
            f"/rest/orgs/{_seg(params['org_id'])}/collections",
            params,
            credentials,
            "name",
            "is_generated",
            "sort",
            "direction",
        )

    def _get_collection(self, params: dict, credentials: dict) -> dict:
        return self._rest_one("GET", self._collection_path(params), credentials)

    def _create_collection(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "name")
        return self._rest_one(
            "POST",
            f"/rest/orgs/{_seg(params['org_id'])}/collections",
            credentials,
            body=self._jsonapi("collection", {"name": params["name"]}),
        )

    def _update_collection(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        path = self._collection_path(params)
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                "collection", {"name": params["name"]}, params["collection_id"]
            ),
        )

    def _delete_collection(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._collection_path(params), credentials)
        return {"deleted": True, "collection_id": params["collection_id"]}

    def _list_collection_projects(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            self._collection_path(params, "/relationships/projects"),
            params,
            credentials,
            "target_id",
            "sort",
            "direction",
        )

    def _project_refs(self, params: dict) -> dict:
        ids = self._id_list(params, "project_ids")
        return {"data": [{"id": i, "type": "project"} for i in ids]}

    def _add_collection_projects(self, params: dict, credentials: dict) -> dict:
        path = self._collection_path(params, "/relationships/projects")
        body = self._project_refs(params)
        self._rest("POST", path, credentials, body=body)
        return {"added": True, "project_ids": params["project_ids"]}

    def _remove_collection_projects(self, params: dict, credentials: dict) -> dict:
        path = self._collection_path(params, "/relationships/projects")
        body = self._project_refs(params)
        self._rest("DELETE", path, credentials, body=body)
        return {"removed": True, "project_ids": params["project_ids"]}

    # -- Container images ---------------------------------------------------

    def _list_container_images(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        return self._rest_list(
            f"/rest/orgs/{_seg(params['org_id'])}/container_images",
            params,
            credentials,
            "image_ids",
            "platform",
            "names",
        )

    def _get_container_image(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "image_id")
        return self._rest_one(
            "GET",
            f"/rest/orgs/{_seg(params['org_id'])}/container_images/{_seg(params['image_id'])}",
            credentials,
        )

    def _list_container_image_target_refs(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "org_id", "image_id")
        return self._rest_list(
            f"/rest/orgs/{_seg(params['org_id'])}/container_images/"
            f"{_seg(params['image_id'])}/relationships/image_target_refs",
            params,
            credentials,
        )

    # -- Policies -----------------------------------------------------------

    def _policy_action(self, params: dict) -> Optional[dict]:
        fields = self._pick(params, "ignore_type", "reason", "expires")
        if not fields:
            return None
        if "ignore_type" not in fields:
            raise ExecutionError(BAD_REQUEST, "ignore_type is required")
        return {"data": fields}

    @staticmethod
    def _policy_conditions(finding_key: str) -> dict:
        return {
            "logical_operator": "and",
            "conditions": [
                {
                    "field": "snyk/asset/finding/v1",
                    "operator": "includes",
                    "value": finding_key,
                }
            ],
        }

    def _list_policies(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        return self._rest_list(
            f"/rest/orgs/{_seg(params['org_id'])}/policies",
            params,
            credentials,
            "search",
            "order_by",
            "order_direction",
            "review",
            "expires_before",
            "expires_after",
            "expires_never",
        )

    def _get_policy(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "policy_id")
        return self._rest_one(
            "GET",
            f"/rest/orgs/{_seg(params['org_id'])}/policies/{_seg(params['policy_id'])}",
            credentials,
        )

    def _create_policy(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "name", "finding_key", "ignore_type")
        attributes = {
            "name": params["name"],
            "action_type": "ignore",
            "action": self._policy_action(params),
            "conditions_group": self._policy_conditions(params["finding_key"]),
            "source": "api",
        }
        return self._rest_one(
            "POST",
            f"/rest/orgs/{_seg(params['org_id'])}/policies",
            credentials,
            body=self._jsonapi("policy", attributes),
        )

    def _update_policy(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "policy_id")
        attributes = self._pick(params, "name", "review")
        action = self._policy_action(params)
        if action:
            attributes["action"] = action
        if params.get("finding_key"):
            attributes["conditions_group"] = self._policy_conditions(
                params["finding_key"]
            )
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no policy fields to update")
        return self._rest_one(
            "PATCH",
            f"/rest/orgs/{_seg(params['org_id'])}/policies/{_seg(params['policy_id'])}",
            credentials,
            body=self._jsonapi("policy", attributes, params["policy_id"]),
        )

    def _delete_policy(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "policy_id")
        self._rest_delete(
            f"/rest/orgs/{_seg(params['org_id'])}/policies/{_seg(params['policy_id'])}",
            credentials,
        )
        return {"deleted": True, "policy_id": params["policy_id"]}

    # -- Audit logs ---------------------------------------------------------

    def _audit_logs(self, path: str, params: dict, credentials: dict) -> dict:
        query = self._pick(
            params,
            "cursor",
            "from",
            "to",
            "sort_order",
            "user_id",
            "project_id",
            "events",
            "exclude_events",
        )
        if params.get("size") is not None:
            query["size"] = min(int(params["size"]), 100)
        data = self._rest(
            "GET", path, credentials, query, repeat=("events", "exclude_events")
        )
        items = ((data or {}).get("data") or {}).get("items") or []
        return {"data": items, "next_cursor": self._next_cursor(data, "cursor")}

    def _list_org_audit_logs(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        return self._audit_logs(
            f"/rest/orgs/{_seg(params['org_id'])}/audit_logs/search",
            params,
            credentials,
        )

    def _list_group_audit_logs(self, params: dict, credentials: dict) -> dict:
        self._require(params, "group_id")
        if params.get("project_id"):
            raise ExecutionError(BAD_REQUEST, "project_id filter is org-level only")
        return self._audit_logs(
            f"/rest/groups/{_seg(params['group_id'])}/audit_logs/search",
            params,
            credentials,
        )

    # -- Exports ------------------------------------------------------------

    def _create_export(self, base: str, params: dict, credentials: dict) -> dict:
        self._require(params, "dataset")
        attributes = {
            "dataset": params["dataset"],
            "formats": params.get("formats") or ["csv"],
        }
        attributes.update(self._pick(params, "columns", "filters"))
        if params.get("url_expiration_seconds") is not None:
            attributes["url_expiration_seconds"] = int(params["url_expiration_seconds"])
        return self._rest_one(
            "POST",
            f"{base}/export",
            credentials,
            self._pick(params, "include_deleted", "include_deactivated"),
            self._jsonapi("resource", attributes),
        )

    def _org_base(self, params: dict) -> str:
        self._require(params, "org_id")
        return f"/rest/orgs/{_seg(params['org_id'])}"

    def _group_base(self, params: dict) -> str:
        self._require(params, "group_id")
        return f"/rest/groups/{_seg(params['group_id'])}"

    def _create_org_export(self, params: dict, credentials: dict) -> dict:
        if isinstance(params.get("filters"), dict) and "orgs" in params["filters"]:
            raise ExecutionError(BAD_REQUEST, "filters.orgs is group export only")
        return self._create_export(self._org_base(params), params, credentials)

    def _create_group_export(self, params: dict, credentials: dict) -> dict:
        return self._create_export(self._group_base(params), params, credentials)

    def _get_org_export_status(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "export_id")
        return self._rest_one(
            "GET", f"{base}/jobs/export/{_seg(params['export_id'])}", credentials
        )

    def _get_group_export_status(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        self._require(params, "export_id")
        return self._rest_one(
            "GET", f"{base}/jobs/export/{_seg(params['export_id'])}", credentials
        )

    def _get_org_export(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "export_id")
        return self._rest_one(
            "GET", f"{base}/export/{_seg(params['export_id'])}", credentials
        )

    def _get_group_export(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        self._require(params, "export_id")
        return self._rest_one(
            "GET", f"{base}/export/{_seg(params['export_id'])}", credentials
        )

    # -- Service accounts ---------------------------------------------------

    @staticmethod
    def _scrub_service_account(item):
        if not isinstance(item, dict):
            return item
        # api_key / client_secret / access_token are live service account credentials.
        return {
            **item,
            "attributes": scrub.drop(
                item.get("attributes") or {}, SERVICE_ACCOUNT_SECRET_FIELDS
            ),
        }

    def _list_service_accounts(self, base: str, params, credentials) -> dict:
        result = self._rest_list(f"{base}/service_accounts", params, credentials)
        result["data"] = [self._scrub_service_account(i) for i in result["data"]]
        return result

    def _service_account_one(self, method, base, params, credentials, body=None):
        self._require(params, "service_account_id")
        result = self._rest_one(
            method,
            f"{base}/service_accounts/{_seg(params['service_account_id'])}",
            credentials,
            body=body,
        )
        return {"data": self._scrub_service_account(result["data"])}

    def _create_service_account(self, base: str, params, credentials) -> dict:
        self._require(params, "name", "role_id", "auth_type")
        attributes = self._pick(
            params,
            "name",
            "role_id",
            "auth_type",
            "jwks_url",
            "access_token_ttl_seconds",
            "access_token_expires_at",
        )
        result = self._rest_one(
            "POST",
            f"{base}/service_accounts",
            credentials,
            body=self._jsonapi("service_account", attributes),
        )
        return {"data": self._scrub_service_account(result["data"])}

    def _update_service_account_body(self, params: dict) -> dict:
        self._require(params, "service_account_id", "name")
        return self._jsonapi(
            "service_account", {"name": params["name"]}, params["service_account_id"]
        )

    def _list_org_service_accounts(self, params: dict, credentials: dict) -> dict:
        return self._list_service_accounts(self._org_base(params), params, credentials)

    def _get_org_service_account(self, params: dict, credentials: dict) -> dict:
        return self._service_account_one(
            "GET", self._org_base(params), params, credentials
        )

    def _create_org_service_account(self, params: dict, credentials: dict) -> dict:
        return self._create_service_account(self._org_base(params), params, credentials)

    def _update_org_service_account(self, params: dict, credentials: dict) -> dict:
        return self._service_account_one(
            "PATCH",
            self._org_base(params),
            params,
            credentials,
            self._update_service_account_body(params),
        )

    def _delete_org_service_account(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "service_account_id")
        self._rest_delete(
            f"{base}/service_accounts/{_seg(params['service_account_id'])}",
            credentials,
        )
        return {"deleted": True, "service_account_id": params["service_account_id"]}

    def _list_group_service_accounts(self, params: dict, credentials: dict) -> dict:
        return self._list_service_accounts(
            self._group_base(params), params, credentials
        )

    def _get_group_service_account(self, params: dict, credentials: dict) -> dict:
        return self._service_account_one(
            "GET", self._group_base(params), params, credentials
        )

    def _create_group_service_account(self, params: dict, credentials: dict) -> dict:
        return self._create_service_account(
            self._group_base(params), params, credentials
        )

    def _update_group_service_account(self, params: dict, credentials: dict) -> dict:
        return self._service_account_one(
            "PATCH",
            self._group_base(params),
            params,
            credentials,
            self._update_service_account_body(params),
        )

    def _delete_group_service_account(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        self._require(params, "service_account_id")
        self._rest_delete(
            f"{base}/service_accounts/{_seg(params['service_account_id'])}",
            credentials,
        )
        return {"deleted": True, "service_account_id": params["service_account_id"]}

    # -- Settings -----------------------------------------------------------

    def _iac_body(self, params: dict) -> dict:
        rules = self._pick(
            params,
            "custom_rules_enabled",
            "oci_registry_url",
            "oci_registry_tag",
            "inherit_from_parent",
        )
        if "custom_rules_enabled" in rules:
            rules["is_enabled"] = bool(rules.pop("custom_rules_enabled"))
        if not rules:
            raise ExecutionError(BAD_REQUEST, "no IaC settings to update")
        return self._jsonapi("iac_settings", {"custom_rules": rules})

    def _get_org_iac_settings(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", f"{self._org_base(params)}/settings/iac", credentials
        )

    def _update_org_iac_settings(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        return self._rest_one(
            "PATCH", f"{base}/settings/iac", credentials, body=self._iac_body(params)
        )

    def _get_group_iac_settings(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", f"{self._group_base(params)}/settings/iac", credentials
        )

    def _update_group_iac_settings(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        if params.get("inherit_from_parent"):
            raise ExecutionError(BAD_REQUEST, "inherit_from_parent is org-level only")
        return self._rest_one(
            "PATCH", f"{base}/settings/iac", credentials, body=self._iac_body(params)
        )

    def _get_org_sast_settings(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", f"{self._org_base(params)}/settings/sast", credentials
        )

    def _update_org_sast_settings(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        if params.get("sast_enabled") is None:
            raise ExecutionError(BAD_REQUEST, "sast_enabled is required")
        body = self._jsonapi(
            "sast_settings",
            {"sast_enabled": bool(params["sast_enabled"])},
            params["org_id"],
        )
        return self._rest_one("PATCH", f"{base}/settings/sast", credentials, body=body)

    def _get_pr_template(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET",
            f"{self._group_base(params)}/settings/pull_request_template",
            credentials,
        )

    def _set_pr_template(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        attributes = self._pick(params, "title", "description", "commit_message")
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no template fields provided")
        return self._rest_one(
            "POST",
            f"{base}/settings/pull_request_template",
            credentials,
            body=self._jsonapi("pull_request_template", attributes),
        )

    def _delete_pr_template(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        self._rest_delete(f"{base}/settings/pull_request_template", credentials)
        return {"deleted": True, "group_id": params["group_id"]}

    # -- Custom base images -------------------------------------------------

    def _list_custom_base_images(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            "/rest/custom_base_images",
            params,
            credentials,
            "project_id",
            "org_id",
            "group_id",
            "repository",
            "tag",
            "include_in_recommendations",
            "sort_by",
            "sort_direction",
        )

    def _custom_base_image_path(self, params: dict) -> str:
        self._require(params, "custom_base_image_id")
        return f"/rest/custom_base_images/{_seg(params['custom_base_image_id'])}"

    def _get_custom_base_image(self, params: dict, credentials: dict) -> dict:
        return self._rest_one("GET", self._custom_base_image_path(params), credentials)

    def _create_custom_base_image(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_id")
        if params.get("include_in_recommendations") is None:
            raise ExecutionError(BAD_REQUEST, "include_in_recommendations is required")
        attributes = self._pick(
            params, "project_id", "include_in_recommendations", "versioning_schema"
        )
        return self._rest_one(
            "POST",
            "/rest/custom_base_images",
            credentials,
            body=self._jsonapi("custom_base_image", attributes),
        )

    def _update_custom_base_image(self, params: dict, credentials: dict) -> dict:
        path = self._custom_base_image_path(params)
        attributes = self._pick(
            params, "include_in_recommendations", "versioning_schema"
        )
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no image fields to update")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                "custom_base_image", attributes, params["custom_base_image_id"]
            ),
        )

    def _delete_custom_base_image(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._custom_base_image_path(params), credentials)
        return {"deleted": True, "custom_base_image_id": params["custom_base_image_id"]}

    # -- Self: tokens and app authorizations --------------------------------

    def _list_personal_access_tokens(self, params: dict, credentials: dict) -> dict:
        return self._rest_list("/rest/self/personal_access_tokens", params, credentials)

    def _delete_personal_access_token(self, params: dict, credentials: dict) -> dict:
        self._require(params, "token_id")
        self._rest_delete(
            f"/rest/self/personal_access_tokens/{_seg(params['token_id'])}",
            credentials,
        )
        return {"deleted": True, "token_id": params["token_id"]}

    def _list_self_apps(self, params: dict, credentials: dict) -> dict:
        return self._rest_list("/rest/self/apps", params, credentials)

    def _revoke_self_app(self, params: dict, credentials: dict) -> dict:
        self._require(params, "app_id")
        self._rest_delete(f"/rest/self/apps/{_seg(params['app_id'])}", credentials)
        return {"revoked": True, "app_id": params["app_id"]}

    def _list_self_app_sessions(self, params: dict, credentials: dict) -> dict:
        self._require(params, "app_id")
        return self._rest_list(
            f"/rest/self/apps/{_seg(params['app_id'])}/sessions", params, credentials
        )

    def _revoke_self_app_session(self, params: dict, credentials: dict) -> dict:
        self._require(params, "app_id", "session_id")
        self._rest_delete(
            f"/rest/self/apps/{_seg(params['app_id'])}/sessions/{_seg(params['session_id'])}",
            credentials,
        )
        return {"revoked": True, "session_id": params["session_id"]}

    def _list_self_app_installs(self, params: dict, credentials: dict) -> dict:
        return self._rest_list("/rest/self/apps/installs", params, credentials)

    def _delete_self_app_install(self, params: dict, credentials: dict) -> dict:
        self._require(params, "install_id")
        self._rest_delete(
            f"/rest/self/apps/installs/{_seg(params['install_id'])}", credentials
        )
        return {"deleted": True, "install_id": params["install_id"]}

    # -- Slack notifications ------------------------------------------------

    def _slack_base(self, params: dict) -> str:
        base = self._org_base(params)
        self._require(params, "bot_id")
        return f"{base}/slack_app/{_seg(params['bot_id'])}"

    def _slack_attrs(self, params: dict, *required: str) -> dict:
        self._require(params, *required)
        attributes = self._pick(
            params, "severity_threshold", "target_channel_id", "is_active"
        )
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no notification fields provided")
        return attributes

    def _get_slack_settings(self, params: dict, credentials: dict) -> dict:
        return self._rest_one("GET", self._slack_base(params), credentials)

    def _create_slack_settings(self, params: dict, credentials: dict) -> dict:
        path = self._slack_base(params)
        attributes = self._slack_attrs(
            params, "severity_threshold", "target_channel_id"
        )
        attributes.pop("is_active", None)
        return self._rest_one(
            "POST", path, credentials, body=self._jsonapi("slack", attributes)
        )

    def _delete_slack_settings(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._slack_base(params), credentials)
        return {"deleted": True, "bot_id": params["bot_id"]}

    def _list_slack_project_settings(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._slack_base(params)}/projects", params, credentials
        )

    def _slack_project_path(self, params: dict) -> str:
        base = self._slack_base(params)
        self._require(params, "project_id")
        return f"{base}/projects/{_seg(params['project_id'])}"

    def _create_slack_project_settings(self, params: dict, credentials: dict) -> dict:
        path = self._slack_project_path(params)
        attributes = self._slack_attrs(
            params, "severity_threshold", "target_channel_id"
        )
        attributes.pop("is_active", None)
        return self._rest_one(
            "POST", path, credentials, body=self._jsonapi("slack", attributes)
        )

    def _update_slack_project_settings(self, params: dict, credentials: dict) -> dict:
        path = self._slack_project_path(params)
        attributes = self._slack_attrs(params)
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi("slack", attributes, params["project_id"]),
        )

    def _delete_slack_project_settings(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._slack_project_path(params), credentials)
        return {"deleted": True, "project_id": params["project_id"]}

    def _list_slack_channels(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "slack_tenant_id")
        return self._rest_list(
            f"{base}/slack_app/{_seg(params['slack_tenant_id'])}/channels",
            params,
            credentials,
        )

    def _get_slack_channel(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "slack_tenant_id", "channel_id")
        return self._rest_one(
            "GET",
            f"{base}/slack_app/{_seg(params['slack_tenant_id'])}/channels/"
            f"{_seg(params['channel_id'])}",
            credentials,
        )

    # -- v1: users and notification settings --------------------------------

    def _v1_org(self, params: dict) -> str:
        self._require(params, "org_id")
        return f"/v1/org/{_seg(params['org_id'])}"

    def _v1_project(self, params: dict) -> str:
        base = self._v1_org(params)
        self._require(params, "project_id")
        return f"{base}/project/{_seg(params['project_id'])}"

    def _v1_group(self, params: dict) -> str:
        self._require(params, "group_id")
        return f"/v1/group/{_seg(params['group_id'])}"

    @staticmethod
    def _pages(params: dict) -> dict:
        query: dict = {}
        if params.get("page") is not None:
            query["page"] = int(params["page"])
        if params.get("per_page") is not None:
            query["perPage"] = min(int(params["per_page"]), 1000)
        return query

    def _settings_body(self, params: dict) -> dict:
        settings = params.get("settings")
        if not isinstance(settings, dict) or not settings:
            raise ExecutionError(BAD_REQUEST, "settings must be a non-empty object")
        return settings

    def _get_user(self, params: dict, credentials: dict) -> dict:
        self._require(params, "user_id")
        data = self._v1_request(
            "GET", f"/v1/user/{_seg(params['user_id'])}", credentials
        )
        return {"user": data or {}}

    def _user_notification_path(self, params: dict) -> str:
        self._require(params, "org_id")
        path = f"/v1/user/me/notification-settings/org/{_seg(params['org_id'])}"
        if params.get("project_id"):
            path += f"/project/{_seg(params['project_id'])}"
        return path

    def _get_user_notification_settings(self, params: dict, credentials: dict):
        data = self._v1_request(
            "GET", self._user_notification_path(params), credentials
        )
        return {"settings": data or {}}

    def _update_user_notification_settings(self, params: dict, credentials: dict):
        path = self._user_notification_path(params)
        body = self._settings_body(params)
        if params.get("project_id") and set(body) != {"new-issues-remediations"}:
            raise ExecutionError(
                BAD_REQUEST,
                "project level settings accept only new-issues-remediations",
            )
        data = self._v1_request("PUT", path, credentials, json_body=body)
        return {"settings": data or {}}

    def _get_org_notification_settings(self, params: dict, credentials: dict):
        data = self._v1_request(
            "GET", f"{self._v1_org(params)}/notification-settings", credentials
        )
        return {"settings": data or {}}

    def _update_org_notification_settings(self, params: dict, credentials: dict):
        path = f"{self._v1_org(params)}/notification-settings"
        data = self._v1_request(
            "PUT", path, credentials, json_body=self._settings_body(params)
        )
        return {"settings": data or {}}

    # -- v1: groups ---------------------------------------------------------

    def _get_group_settings(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request(
            "GET", f"{self._v1_group(params)}/settings", credentials
        )
        return {"settings": data or {}}

    def _update_group_settings(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_group(params)}/settings"
        body: dict = {}
        if params.get("request_access_enabled") is not None:
            body["requestAccess"] = {"enabled": bool(params["request_access_enabled"])}
        if params.get("session_length") is not None:
            body["sessionLength"] = int(params["session_length"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "no group settings to update")
        data = self._v1_request("PUT", path, credentials, json_body=body)
        return {"settings": data or {}}

    def _list_group_members(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request("GET", f"{self._v1_group(params)}/members", credentials)
        return {"members": data or []}

    def _add_group_org_member(self, params: dict, credentials: dict) -> dict:
        base = self._v1_group(params)
        self._require(params, "org_id", "user_id", "role")
        data = self._v1_request(
            "POST",
            f"{base}/org/{_seg(params['org_id'])}/members",
            credentials,
            json_body={"userId": params["user_id"], "role": params["role"]},
        )
        return {"added": True, "user_id": params["user_id"], "result": data or {}}

    def _list_group_tags(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request(
            "GET",
            f"{self._v1_group(params)}/tags",
            credentials,
            query=self._pages(params),
        )
        return {"tags": (data or {}).get("tags") or []}

    def _delete_group_tag(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_group(params)}/tags/delete"
        self._require(params, "key", "value")
        body = {"key": params["key"], "value": params["value"]}
        if params.get("force") is not None:
            body["force"] = bool(params["force"])
        self._v1_request("POST", path, credentials, json_body=body)
        return {"deleted": True, "key": params["key"], "value": params["value"]}

    def _list_group_roles(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request("GET", f"{self._v1_group(params)}/roles", credentials)
        return {"roles": data or []}

    # -- v1: orgs -----------------------------------------------------------

    def _create_org(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        body = {"name": params["name"]}
        if params.get("group_id"):
            body["groupId"] = params["group_id"]
        if params.get("source_org_id"):
            body["sourceOrgId"] = params["source_org_id"]
        data = self._v1_request("POST", "/v1/org", credentials, json_body=body)
        return {"org": data or {}}

    def _delete_org(self, params: dict, credentials: dict) -> dict:
        self._v1_request("DELETE", self._v1_org(params), credentials)
        return {"deleted": True, "org_id": params["org_id"]}

    def _list_org_members(self, params: dict, credentials: dict) -> dict:
        query = self._pick(params, "include_group_admins")
        if "include_group_admins" in query:
            query = {"includeGroupAdmins": query["include_group_admins"]}
        data = self._v1_request(
            "GET", f"{self._v1_org(params)}/members", credentials, query=query
        )
        return {"members": data or []}

    def _get_org_settings(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request("GET", f"{self._v1_org(params)}/settings", credentials)
        return {"settings": data or {}}

    def _update_org_settings(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_org(params)}/settings"
        if params.get("request_access_enabled") is None:
            raise ExecutionError(BAD_REQUEST, "request_access_enabled is required")
        body = {"requestAccess": {"enabled": bool(params["request_access_enabled"])}}
        data = self._v1_request("PUT", path, credentials, json_body=body)
        return {"settings": data or {}}

    def _update_org_member_role(self, params: dict, credentials: dict) -> dict:
        base = self._v1_org(params)
        self._require(params, "user_id", "role_id")
        self._v1_request(
            "PUT",
            f"{base}/members/update/{_seg(params['user_id'])}",
            credentials,
            json_body={"rolePublicId": params["role_id"]},
        )
        return {"updated": True, "user_id": params["user_id"]}

    def _remove_org_member(self, params: dict, credentials: dict) -> dict:
        base = self._v1_org(params)
        self._require(params, "user_id")
        self._v1_request(
            "DELETE", f"{base}/members/{_seg(params['user_id'])}", credentials
        )
        return {"removed": True, "user_id": params["user_id"]}

    def _provision_org_user(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_org(params)}/provision"
        self._require(params, "email")
        body = {"email": params["email"]}
        if params.get("role_id"):
            body["rolePublicId"] = params["role_id"]
        if params.get("role"):
            body["role"] = params["role"]
        data = self._v1_request("POST", path, credentials, json_body=body)
        return {"provision": data or {}}

    def _list_org_provisions(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request("GET", f"{self._v1_org(params)}/provision", credentials)
        return {"provisions": data or []}

    def _delete_org_provision(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_org(params)}/provision"
        self._require(params, "email")
        self._v1_request("DELETE", path, credentials, query={"email": params["email"]})
        return {"deleted": True, "email": params["email"]}

    def _list_entitlements(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request(
            "GET", f"{self._v1_org(params)}/entitlements", credentials
        )
        return {"entitlements": data or {}}

    def _get_entitlement(self, params: dict, credentials: dict) -> dict:
        base = self._v1_org(params)
        self._require(params, "entitlement_key")
        data = self._v1_request(
            "GET",
            f"{base}/entitlement/{_seg(params['entitlement_key'])}",
            credentials,
        )
        return {"entitlement_key": params["entitlement_key"], "value": data}

    # -- v1: integrations and imports ---------------------------------------

    def _list_integrations(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request(
            "GET", f"{self._v1_org(params)}/integrations", credentials
        )
        return {"integrations": data or {}}

    def _get_integration_by_type(self, params: dict, credentials: dict) -> dict:
        base = self._v1_org(params)
        self._require(params, "integration_type")
        data = self._v1_request(
            "GET",
            f"{base}/integrations/{_seg(params['integration_type'])}",
            credentials,
        )
        return {"integration": data or {}}

    def _integration_path(self, params: dict) -> str:
        base = self._v1_org(params)
        self._require(params, "integration_id")
        return f"{base}/integrations/{_seg(params['integration_id'])}"

    def _get_integration_settings(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request(
            "GET", f"{self._integration_path(params)}/settings", credentials
        )
        return {"settings": data or {}}

    def _update_integration_settings(self, params: dict, credentials: dict) -> dict:
        path = f"{self._integration_path(params)}/settings"
        data = self._v1_request(
            "PUT", path, credentials, json_body=self._settings_body(params)
        )
        return {"settings": data or {}}

    def _import_targets(self, params: dict, credentials: dict) -> dict:
        path = f"{self._integration_path(params)}/import"
        target = params.get("target")
        if not isinstance(target, dict) or not target:
            raise ExecutionError(BAD_REQUEST, "target must be a non-empty object")
        body: dict = {"target": target}
        if params.get("files"):
            body["files"] = [{"path": f} for f in params["files"]]
        if params.get("exclusion_globs"):
            body["exclusionGlobs"] = params["exclusion_globs"]
        headers = {
            "Authorization": f"token {self._token(credentials)}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        resp = self.http.request("POST", path, headers=headers, json=body)
        location = resp.headers.get("Location") or resp.headers.get("location")
        job_id = location.rstrip("/").rsplit("/", 1)[-1] if location else None
        return {"accepted": True, "job_id": job_id, "location": location}

    def _get_import_job(self, params: dict, credentials: dict) -> dict:
        path = self._integration_path(params)
        self._require(params, "job_id")
        data = self._v1_request(
            "GET", f"{path}/import/{_seg(params['job_id'])}", credentials
        )
        return {"job": data or {}}

    # -- v1: project lifecycle, tags, settings ------------------------------

    def _activate_project(self, params: dict, credentials: dict) -> dict:
        self._v1_request("POST", f"{self._v1_project(params)}/activate", credentials)
        return {"activated": True, "project_id": params["project_id"]}

    def _deactivate_project(self, params: dict, credentials: dict) -> dict:
        self._v1_request("POST", f"{self._v1_project(params)}/deactivate", credentials)
        return {"deactivated": True, "project_id": params["project_id"]}

    def _move_project(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_project(params)}/move"
        self._require(params, "target_org_id")
        data = self._v1_request(
            "PUT", path, credentials, json_body={"targetOrgId": params["target_org_id"]}
        )
        return {"moved": True, "result": data or {}}

    def _add_project_tag(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_project(params)}/tags"
        self._require(params, "key", "value")
        data = self._v1_request(
            "POST",
            path,
            credentials,
            json_body={"key": params["key"], "value": params["value"]},
        )
        return {"tags": (data or {}).get("tags") or []}

    def _remove_project_tag(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_project(params)}/tags/remove"
        self._require(params, "key", "value")
        data = self._v1_request(
            "POST",
            path,
            credentials,
            json_body={"key": params["key"], "value": params["value"]},
        )
        return {"tags": (data or {}).get("tags") or []}

    def _apply_project_attributes(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_project(params)}/attributes"
        body = self._pick(params, "criticality", "environment", "lifecycle")
        if not body:
            raise ExecutionError(BAD_REQUEST, "no attributes provided")
        data = self._v1_request("POST", path, credentials, json_body=body)
        return {"attributes": (data or {}).get("attributes") or data or {}}

    def _get_project_settings(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request(
            "GET", f"{self._v1_project(params)}/settings", credentials
        )
        return {"settings": data or {}}

    def _update_project_settings(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_project(params)}/settings"
        data = self._v1_request(
            "PUT", path, credentials, json_body=self._settings_body(params)
        )
        return {"settings": data or {}}

    def _delete_project_settings(self, params: dict, credentials: dict) -> dict:
        self._v1_request("DELETE", f"{self._v1_project(params)}/settings", credentials)
        return {"deleted": True, "project_id": params["project_id"]}

    # -- v1: project history, paths, ignores, jira --------------------------

    def _list_project_snapshots(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_project(params)}/history"
        body: dict = {}
        if params.get("image_id"):
            body["filters"] = {"imageId": params["image_id"]}
        data = self._v1_request(
            "POST", path, credentials, json_body=body, query=self._pages(params)
        )
        return {
            "snapshots": (data or {}).get("snapshots") or [],
            "total": (data or {}).get("total"),
        }

    def _list_snapshot_issues(self, params: dict, credentials: dict) -> dict:
        base = self._v1_project(params)
        self._require(params, "snapshot_id")
        body: dict = {}
        if params.get("filters"):
            body["filters"] = params["filters"]
        for key in ("includeDescription", "includeIntroducedThrough"):
            if key in params:
                body[key] = bool(params[key])
        data = self._v1_request(
            "POST",
            f"{base}/history/{_seg(params['snapshot_id'])}/aggregated-issues",
            credentials,
            json_body=body,
        )
        return {"issues": (data or {}).get("issues") or []}

    def _list_issue_paths(self, params: dict, credentials: dict) -> dict:
        base = self._v1_project(params)
        self._require(params, "issue_id")
        query = self._pages(params)
        if params.get("snapshot_id"):
            path = (
                f"{base}/history/{_seg(params['snapshot_id'])}"
                f"/issue/{_seg(params['issue_id'])}/paths"
            )
        else:
            path = f"{base}/issue/{_seg(params['issue_id'])}/paths"
        data = self._v1_request("GET", path, credentials, query=query)
        return {
            "paths": (data or {}).get("paths") or [],
            "snapshotId": (data or {}).get("snapshotId"),
            "total": (data or {}).get("total"),
        }

    def _get_ignore(self, params: dict, credentials: dict) -> dict:
        base = self._v1_project(params)
        self._require(params, "issue_id")
        data = self._v1_request(
            "GET", f"{base}/ignore/{_seg(params['issue_id'])}", credentials
        )
        return {"ignores": data or []}

    def _replace_ignores(self, params: dict, credentials: dict) -> dict:
        base = self._v1_project(params)
        self._require(params, "issue_id")
        ignores = params.get("ignores")
        if not isinstance(ignores, list) or not ignores:
            raise ExecutionError(BAD_REQUEST, "ignores must be a non-empty list")
        data = self._v1_request(
            "PUT",
            f"{base}/ignore/{_seg(params['issue_id'])}",
            credentials,
            json_body=ignores,
        )
        return {"ignores": data or []}

    def _list_jira_issues(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request(
            "GET", f"{self._v1_project(params)}/jira-issues", credentials
        )
        return {"jira_issues": data or {}}

    def _create_jira_issue(self, params: dict, credentials: dict) -> dict:
        base = self._v1_project(params)
        self._require(params, "issue_id", "jira_project_id", "issue_type_id", "summary")
        fields = {
            "project": {"id": params["jira_project_id"]},
            "issuetype": {"id": params["issue_type_id"]},
            "summary": params["summary"],
        }
        data = self._v1_request(
            "POST",
            f"{base}/issue/{_seg(params['issue_id'])}/jira-issue",
            credentials,
            json_body={"fields": fields},
        )
        return {"jira_issue": data or {}}

    # -- v1: dependencies and licenses --------------------------------------

    def _list_dependencies(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_org(params)}/dependencies"
        query = {**self._pick(params, "sort_by", "order"), **self._pages(params)}
        if "sort_by" in query:
            query["sortBy"] = query.pop("sort_by")
        body = {"filters": params["filters"]} if params.get("filters") else {}
        data = self._v1_request("POST", path, credentials, json_body=body, query=query)
        return {
            "results": (data or {}).get("results") or [],
            "total": (data or {}).get("total"),
        }

    def _list_licenses(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_org(params)}/licenses"
        query = self._pick(params, "sort_by", "order")
        if "sort_by" in query:
            query["sortBy"] = query.pop("sort_by")
        body = {"filters": params["filters"]} if params.get("filters") else {}
        data = self._v1_request("POST", path, credentials, json_body=body, query=query)
        return {
            "results": (data or {}).get("results") or [],
            "total": (data or {}).get("total"),
        }

    # -- v1: test and monitor -----------------------------------------------

    def _test_public_package(self, params: dict, credentials: dict) -> dict:
        ecosystem = params.get("ecosystem")
        if ecosystem not in TEST_ECOSYSTEMS:
            raise ExecutionError(BAD_REQUEST, "unsupported ecosystem")
        fields = TEST_ECOSYSTEMS[ecosystem]
        self._require(params, *fields)
        segments = "/".join(_seg(params[f], safe="") for f in fields)
        query = self._pick(params, "org_id", "repository")
        if "org_id" in query:
            query["org"] = query.pop("org_id")
        if ecosystem in ("npm", "pip", "rubygems"):
            query.pop("repository", None)
        data = self._v1_request(
            "GET", f"/v1/test/{ecosystem}/{segments}", credentials, query=query
        )
        return {"result": data or {}}

    def _test_manifest(self, params: dict, credentials: dict) -> dict:
        manager = params.get("package_manager")
        if manager not in MANIFEST_PACKAGE_MANAGERS:
            raise ExecutionError(BAD_REQUEST, "unsupported package_manager")
        self._require(params, "target_contents")
        files: dict = {"target": {"contents": params["target_contents"]}}
        if params.get("additional_contents"):
            files["additional"] = [
                {"contents": c} for c in params["additional_contents"]
            ]
        body = {"encoding": params.get("encoding") or "plain", "files": files}
        query = self._pick(params, "org_id", "repository")
        if "org_id" in query:
            query["org"] = query.pop("org_id")
        data = self._v1_request(
            "POST", f"/v1/test/{manager}", credentials, json_body=body, query=query
        )
        return {"result": data or {}}

    def _dep_graph_body(self, params: dict) -> dict:
        dep_graph = params.get("dep_graph")
        if not isinstance(dep_graph, dict) or not dep_graph:
            raise ExecutionError(BAD_REQUEST, "dep_graph must be a non-empty object")
        return {"depGraph": dep_graph}

    def _test_dep_graph(self, params: dict, credentials: dict) -> dict:
        body = self._dep_graph_body(params)
        query = {"org": params["org_id"]} if params.get("org_id") else {}
        data = self._v1_request(
            "POST", "/v1/test/dep-graph", credentials, json_body=body, query=query
        )
        return {"result": data or {}}

    def _monitor_dep_graph(self, params: dict, credentials: dict) -> dict:
        body = self._dep_graph_body(params)
        if params.get("target_framework"):
            body["meta"] = {"targetFramework": params["target_framework"]}
        query: dict = {}
        if params.get("org_id"):
            query["org"] = params["org_id"]
        if params.get("prune_dep_graph") is not None:
            query["prune-dep-graph"] = bool(params["prune_dep_graph"])
        data = self._v1_request(
            "POST", "/v1/monitor/dep-graph", credentials, json_body=body, query=query
        )
        return {"result": data or {}}

    # -- v1: reporting ------------------------------------------------------

    def _reporting(
        self,
        path: str,
        params: dict,
        credentials: dict,
        dated: bool,
        paged: bool = False,
    ) -> dict:
        filters = params.get("filters")
        if not isinstance(filters, dict) or not filters.get("orgs"):
            raise ExecutionError(BAD_REQUEST, "filters.orgs is required")
        query = self._pick(params, "group_by")
        if "group_by" in query:
            query["groupBy"] = query.pop("group_by")
        if dated:
            self._require(params, "from", "to")
            query.update({"from": params["from"], "to": params["to"]})
        if paged:
            query.update(self._pages(params))
            sort = self._pick(params, "sort_by", "order")
            if "sort_by" in sort:
                sort["sortBy"] = sort.pop("sort_by")
            query.update(sort)
        data = self._v1_request(
            "POST", path, credentials, json_body={"filters": filters}, query=query
        )
        return {"report": data or {}}

    def _list_reporting_latest_issues(self, params: dict, credentials: dict):
        return self._reporting(
            "/v1/reporting/issues/latest", params, credentials, False, True
        )

    def _list_reporting_issues(self, params: dict, credentials: dict):
        return self._reporting("/v1/reporting/issues", params, credentials, True, True)

    def _get_reporting_latest_issue_counts(self, params: dict, credentials: dict):
        return self._reporting(
            "/v1/reporting/counts/issues/latest", params, credentials, False
        )

    def _get_reporting_issue_counts(self, params: dict, credentials: dict):
        return self._reporting("/v1/reporting/counts/issues", params, credentials, True)

    def _get_reporting_latest_project_counts(self, params: dict, credentials: dict):
        return self._reporting(
            "/v1/reporting/counts/projects/latest", params, credentials, False
        )

    def _get_reporting_project_counts(self, params: dict, credentials: dict):
        return self._reporting(
            "/v1/reporting/counts/projects", params, credentials, True
        )

    def _get_reporting_test_counts(self, params: dict, credentials: dict):
        return self._reporting("/v1/reporting/counts/tests", params, credentials, True)

    # -- v1: webhooks -------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request("GET", f"{self._v1_org(params)}/webhooks", credentials)
        # Webhook signing secret must never be echoed back to the agent.
        results = [scrub.drop(w, ["secret"]) for w in (data or {}).get("results") or []]
        return {"webhooks": results, "total": (data or {}).get("total")}

    def _webhook_path(self, params: dict) -> str:
        base = self._v1_org(params)
        self._require(params, "webhook_id")
        return f"{base}/webhooks/{_seg(params['webhook_id'])}"

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request("GET", self._webhook_path(params), credentials)
        # Webhook signing secret must never be echoed back to the agent.
        return {"webhook": scrub.drop(data or {}, ["secret"])}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_org(params)}/webhooks"
        self._require(params, "url", "secret")
        if not str(params["url"]).startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "url must use https")
        data = self._v1_request(
            "POST",
            path,
            credentials,
            json_body={"url": params["url"], "secret": params["secret"]},
        )
        # Webhook signing secret must never be echoed back to the agent.
        return {"webhook": scrub.drop(data or {}, ["secret"])}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        self._v1_request("DELETE", self._webhook_path(params), credentials)
        return {"deleted": True, "webhook_id": params["webhook_id"]}

    def _ping_webhook(self, params: dict, credentials: dict) -> dict:
        data = self._v1_request(
            "POST", f"{self._webhook_path(params)}/ping", credentials
        )
        return {"pinged": True, "result": data or {}}

    # -- Rule extensions (SAST and secrets) ---------------------------------

    def _rule_extension_path(self, kind: str, params: dict) -> str:
        base = self._group_base(params)
        self._require(params, "rule_extension_id")
        return f"{base}/{kind}/rule_extensions/{_seg(params['rule_extension_id'])}"

    def _list_sast_rule_extensions(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._group_base(params)}/sast/rule_extensions",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _get_sast_rule_extension(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", self._rule_extension_path("sast", params), credentials
        )

    def _sast_rule_attrs(self, params: dict, create: bool) -> dict:
        attributes = self._pick(params, "description", "status")
        if params.get("fully_qualified_name"):
            attributes["signature"] = {
                "fully_qualified_name": params["fully_qualified_name"]
            }
        configuration = self._pick(params, "rule_keys", "sanitizer_type")
        if "sanitizer_type" in configuration:
            configuration["type"] = configuration.pop("sanitizer_type")
        if configuration:
            attributes["configuration"] = configuration
        if create:
            attributes["kind"] = "sast_sanitizer"
        return attributes

    def _create_sast_rule_extension(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        if params.get("copy_from"):
            attributes = {"copy_from": params["copy_from"]}
        else:
            self._require(
                params, "fully_qualified_name", "rule_keys", "sanitizer_type", "status"
            )
            attributes = self._sast_rule_attrs(params, create=True)
        return self._rest_one(
            "POST",
            f"{base}/sast/rule_extensions",
            credentials,
            body=self._jsonapi("rule_extensions", attributes),
        )

    def _update_sast_rule_extension(self, params: dict, credentials: dict) -> dict:
        path = self._rule_extension_path("sast", params)
        attributes = self._sast_rule_attrs(params, create=False)
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no rule extension fields provided")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                "rule_extensions", attributes, params["rule_extension_id"]
            ),
        )

    def _delete_sast_rule_extension(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._rule_extension_path("sast", params), credentials)
        return {"deleted": True, "rule_extension_id": params["rule_extension_id"]}

    def _create_sast_rule_extension_test(self, params: dict, credentials: dict):
        base = self._group_base(params)
        self._require(
            params,
            "org_id",
            "project_id",
            "fully_qualified_name",
            "rule_keys",
            "sanitizer_type",
        )
        attributes = self._pick(
            params, "org_id", "project_id", "fully_qualified_name", "rule_keys"
        )
        attributes["type"] = f"{params['sanitizer_type']}_sanitizer"
        return self._rest_one(
            "POST",
            f"{base}/sast/rule_extensions/tests",
            credentials,
            body=self._jsonapi("tests", attributes),
        )

    def _sast_test_path(self, params: dict) -> str:
        base = self._group_base(params)
        self._require(params, "test_id")
        return f"{base}/sast/rule_extensions/tests/{_seg(params['test_id'])}"

    def _get_sast_rule_extension_test(self, params: dict, credentials: dict):
        return self._rest_one("GET", self._sast_test_path(params), credentials)

    def _get_sast_rule_extension_test_results(self, params: dict, credentials: dict):
        return self._rest_one(
            "GET", f"{self._sast_test_path(params)}/results", credentials
        )

    def _list_secrets_rule_extensions(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._group_base(params)}/secrets/rule_extensions",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _get_secrets_rule_extension(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", self._rule_extension_path("secrets", params), credentials
        )

    def _secrets_rule_attrs(self, params: dict) -> dict:
        attributes = self._pick(params, "description", "status")
        if params.get("regex_pattern"):
            attributes["signature"] = {"regex_pattern": params["regex_pattern"]}
        return attributes

    def _create_secrets_rule_extension(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        if params.get("copy_from"):
            attributes = {"copy_from": params["copy_from"]}
        else:
            self._require(params, "regex_pattern", "status")
            attributes = {
                **self._secrets_rule_attrs(params),
                "kind": "secrets_regex",
                "configuration": {"type": "addition"},
            }
        return self._rest_one(
            "POST",
            f"{base}/secrets/rule_extensions",
            credentials,
            body=self._jsonapi("rule_extensions", attributes),
        )

    def _update_secrets_rule_extension(self, params: dict, credentials: dict) -> dict:
        path = self._rule_extension_path("secrets", params)
        attributes = self._secrets_rule_attrs(params)
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no rule extension fields provided")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                "rule_extensions", attributes, params["rule_extension_id"]
            ),
        )

    def _delete_secrets_rule_extension(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._rule_extension_path("secrets", params), credentials)
        return {"deleted": True, "rule_extension_id": params["rule_extension_id"]}

    def _list_rule_extension_assignments(self, params: dict, credentials: dict):
        base = self._group_base(params)
        query = self._list_query(params, "org_id", "scope_group_id", page=PAGE_ANY)
        if "scope_group_id" in query:
            query["group_id"] = query.pop("scope_group_id")
        if params.get("rule_extension_ids"):
            query["rule_extension_id"] = params["rule_extension_ids"]
        data = self._rest(
            "GET", f"{base}/rule_extensions/assignments", credentials, query
        )
        return {
            "data": (data or {}).get("data") or [],
            "next_cursor": self._next_cursor(data),
        }

    def _create_rule_extension_assignments(self, params: dict, credentials: dict):
        base = self._group_base(params)
        assignments = params.get("assignments")
        if not isinstance(assignments, list) or not assignments:
            raise ExecutionError(BAD_REQUEST, "assignments must be a non-empty list")
        if len(assignments) > 100:
            raise ExecutionError(BAD_REQUEST, "assignments accepts at most 100 items")
        data = []
        for item in assignments:
            if not isinstance(item, dict):
                raise ExecutionError(BAD_REQUEST, "each assignment must be an object")
            self._require(item, "rule_extension_id", "scope_type", "scope_id")
            data.append(
                {
                    "type": "assignments",
                    "relationships": {
                        "rule_extension": self._rel(
                            "rule_extension", item["rule_extension_id"]
                        ),
                        "scope": self._rel(item["scope_type"], item["scope_id"]),
                    },
                }
            )
        self._rest(
            "POST",
            f"{base}/rule_extensions/assignments",
            credentials,
            body={"data": data},
        )
        return {"created": True, "count": len(data)}

    def _delete_rule_extension_assignments(self, params: dict, credentials: dict):
        base = self._group_base(params)
        query = self._pick(params, "rule_extension_id")
        if params.get("assignment_ids"):
            query["id"] = self._id_list(params, "assignment_ids")
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "assignment_ids or rule_extension_id is required"
            )
        self._rest("DELETE", f"{base}/rule_extensions/assignments", credentials, query)
        return {"deleted": True}

    # -- Snyk Apps: org creations and installs ------------------------------

    @staticmethod
    def _scrub_app(item):
        if not isinstance(item, dict):
            return item
        # client_secret is the app's live OAuth client secret.
        return {
            **item,
            "attributes": scrub.drop(item.get("attributes") or {}, ["client_secret"]),
        }

    def _app_path(self, params: dict) -> str:
        base = self._org_base(params)
        self._require(params, "app_id")
        return f"{base}/apps/creations/{_seg(params['app_id'])}"

    def _list_org_apps(self, params: dict, credentials: dict) -> dict:
        result = self._rest_list(
            f"{self._org_base(params)}/apps/creations", params, credentials
        )
        result["data"] = [self._scrub_app(i) for i in result["data"]]
        return result

    def _get_org_app(self, params: dict, credentials: dict) -> dict:
        result = self._rest_one("GET", self._app_path(params), credentials)
        return {"data": self._scrub_app(result["data"])}

    def _create_org_app(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "name", "context", "redirect_uris", "scopes")
        attributes = self._pick(
            params,
            "name",
            "context",
            "redirect_uris",
            "scopes",
            "access_token_ttl_seconds",
        )
        result = self._rest_one(
            "POST",
            f"{base}/apps/creations",
            credentials,
            body=self._jsonapi("app", attributes),
        )
        return {"data": self._scrub_app(result["data"])}

    def _update_org_app(self, params: dict, credentials: dict) -> dict:
        path = self._app_path(params)
        attributes = self._pick(
            params, "name", "redirect_uris", "access_token_ttl_seconds"
        )
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no app fields provided")
        result = self._rest_one(
            "PATCH", path, credentials, body=self._jsonapi("app", attributes)
        )
        return {"data": self._scrub_app(result["data"])}

    def _delete_org_app(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._app_path(params), credentials)
        return {"deleted": True, "app_id": params["app_id"]}

    def _list_app_installs(self, base: str, params: dict, credentials: dict):
        result = self._rest_list(f"{base}/apps/installs", params, credentials, "expand")
        result["data"] = [self._scrub_app(i) for i in result["data"]]
        return result

    def _install_app(self, base: str, params: dict, credentials: dict) -> dict:
        self._require(params, "app_id")
        body = {
            "data": {"type": "app_install"},
            "relationships": {"app": self._rel("app", params["app_id"])},
        }
        result = self._rest_one("POST", f"{base}/apps/installs", credentials, body=body)
        return {"data": self._scrub_app(result["data"])}

    def _delete_app_install(self, base: str, params: dict, credentials: dict):
        self._require(params, "install_id")
        self._rest_delete(
            f"{base}/apps/installs/{_seg(params['install_id'])}", credentials
        )
        return {"deleted": True, "install_id": params["install_id"]}

    def _list_org_app_installs(self, params: dict, credentials: dict) -> dict:
        return self._list_app_installs(self._org_base(params), params, credentials)

    def _install_org_app(self, params: dict, credentials: dict) -> dict:
        return self._install_app(self._org_base(params), params, credentials)

    def _delete_org_app_install(self, params: dict, credentials: dict) -> dict:
        return self._delete_app_install(self._org_base(params), params, credentials)

    def _list_group_app_installs(self, params: dict, credentials: dict) -> dict:
        return self._list_app_installs(self._group_base(params), params, credentials)

    def _install_group_app(self, params: dict, credentials: dict) -> dict:
        return self._install_app(self._group_base(params), params, credentials)

    def _delete_group_app_install(self, params: dict, credentials: dict) -> dict:
        return self._delete_app_install(self._group_base(params), params, credentials)

    # -- Open source broker and private registry settings -------------------

    def _get_opensource_broker(self, base: str, credentials: dict) -> dict:
        return self._rest_one("GET", f"{base}/settings/opensource/broker", credentials)

    def _enable_opensource_broker(self, base: str, credentials: dict) -> dict:
        return self._rest_one(
            "POST", f"{base}/settings/opensource/broker", credentials, body={"data": {}}
        )

    def _delete_opensource_broker(self, base: str, credentials: dict) -> None:
        self._rest_delete(f"{base}/settings/opensource/broker", credentials)

    def _get_org_opensource_broker(self, params: dict, credentials: dict) -> dict:
        return self._get_opensource_broker(self._org_base(params), credentials)

    def _enable_org_opensource_broker(self, params: dict, credentials: dict) -> dict:
        return self._enable_opensource_broker(self._org_base(params), credentials)

    def _delete_org_opensource_broker(self, params: dict, credentials: dict) -> dict:
        self._delete_opensource_broker(self._org_base(params), credentials)
        return {"deleted": True, "org_id": params["org_id"]}

    def _get_group_opensource_broker(self, params: dict, credentials: dict) -> dict:
        return self._get_opensource_broker(self._group_base(params), credentials)

    def _enable_group_opensource_broker(self, params: dict, credentials: dict):
        return self._enable_opensource_broker(self._group_base(params), credentials)

    def _delete_group_opensource_broker(self, params: dict, credentials: dict):
        self._delete_opensource_broker(self._group_base(params), credentials)
        return {"deleted": True, "group_id": params["group_id"]}

    def _ecosystem_settings_path(self, params: dict, leaf: str) -> str:
        base = self._org_base(params)
        self._require(params, "ecosystem")
        if params["ecosystem"] not in OPENSOURCE_ECOSYSTEMS:
            raise ExecutionError(
                BAD_REQUEST,
                f"ecosystem must be one of {', '.join(OPENSOURCE_ECOSYSTEMS)}",
            )
        return f"{base}/settings/opensource/{_seg(params['ecosystem'])}/{leaf}"

    def _ecosystem_integrations_body(self, params: dict) -> dict:
        integrations = params.get("integrations")
        if not isinstance(integrations, list):
            raise ExecutionError(BAD_REQUEST, "integrations must be a list")
        return {"data": {"integrations": integrations}}

    def _get_org_ecosystem_broker_settings(self, params: dict, credentials: dict):
        return self._rest_one(
            "GET", self._ecosystem_settings_path(params, "broker"), credentials
        )

    def _update_org_ecosystem_broker_settings(self, params: dict, credentials: dict):
        path = self._ecosystem_settings_path(params, "broker")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._ecosystem_integrations_body(params),
        )

    def _get_org_private_registry_settings(self, params: dict, credentials: dict):
        return self._rest_one(
            "GET",
            self._ecosystem_settings_path(params, "private-registries"),
            credentials,
        )

    def _update_org_private_registry_settings(self, params: dict, credentials: dict):
        path = self._ecosystem_settings_path(params, "private-registries")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._ecosystem_integrations_body(params),
        )

    # -- Universal Broker ---------------------------------------------------

    def _tenant_base(self, params: dict) -> str:
        self._require(params, "tenant_id")
        return f"/rest/tenants/{_seg(params['tenant_id'])}"

    def _broker_install_base(self, params: dict) -> str:
        base = self._tenant_base(params)
        self._require(params, "install_id")
        return f"{base}/brokers/installs/{_seg(params['install_id'])}"

    def _broker_deployment_path(self, params: dict) -> str:
        base = self._broker_install_base(params)
        self._require(params, "deployment_id")
        return f"{base}/deployments/{_seg(params['deployment_id'])}"

    def _broker_connection_path(self, params: dict) -> str:
        base = self._broker_deployment_path(params)
        self._require(params, "connection_id")
        return f"{base}/connections/{_seg(params['connection_id'])}"

    @staticmethod
    def _scrub_connection(item):
        if not isinstance(item, dict):
            return item
        # secrets holds the connection's encrypted primary and secondary credentials.
        return {
            **item,
            "attributes": scrub.drop(item.get("attributes") or {}, ["secrets"]),
        }

    def _list_broker_deployments(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._tenant_base(params)}/brokers/deployments",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _list_install_broker_deployments(self, params: dict, credentials: dict):
        return self._rest_list(
            f"{self._broker_install_base(params)}/deployments",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _deployment_attrs(self, params: dict) -> dict:
        self._require(params, "broker_app_installed_in_org_id")
        attributes = {
            "broker_app_installed_in_org_id": params["broker_app_installed_in_org_id"],
            "install_id": params["install_id"],
        }
        metadata = params.get("metadata")
        if metadata is not None:
            if not isinstance(metadata, dict):
                raise ExecutionError(BAD_REQUEST, "metadata must be an object")
            attributes["metadata"] = metadata
        return attributes

    def _create_broker_deployment(self, params: dict, credentials: dict) -> dict:
        base = self._broker_install_base(params)
        attributes = self._deployment_attrs(params)
        attributes.setdefault("metadata", {})
        return self._rest_one(
            "POST",
            f"{base}/deployments",
            credentials,
            body=self._jsonapi("broker_deployment", attributes),
        )

    def _update_broker_deployment(self, params: dict, credentials: dict) -> dict:
        path = self._broker_deployment_path(params)
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                "broker_deployment",
                self._deployment_attrs(params),
                params["deployment_id"],
            ),
        )

    def _delete_broker_deployment(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._broker_deployment_path(params), credentials)
        return {"deleted": True, "deployment_id": params["deployment_id"]}

    def _list_broker_connections(self, params: dict, credentials: dict) -> dict:
        result = self._rest_list(
            f"{self._broker_deployment_path(params)}/connections",
            params,
            credentials,
            page=PAGE_ANY,
        )
        result["data"] = [self._scrub_connection(i) for i in result["data"]]
        return result

    def _get_broker_connection(self, params: dict, credentials: dict) -> dict:
        result = self._rest_one(
            "GET", self._broker_connection_path(params), credentials
        )
        return {"data": self._scrub_connection(result["data"])}

    def _connection_attrs(self, params: dict) -> dict:
        self._require(params, "name", "connection_type")
        values = params.get("configuration") or {}
        if not isinstance(values, dict):
            raise ExecutionError(BAD_REQUEST, "configuration must be an object")
        attributes = {
            "deployment_id": params["deployment_id"],
            "name": params["name"],
            "configuration": {"type": params["connection_type"], "required": values},
        }
        attributes.update(self._pick(params, "identifier"))
        return attributes

    def _create_broker_connection(self, params: dict, credentials: dict) -> dict:
        base = self._broker_deployment_path(params)
        result = self._rest_one(
            "POST",
            f"{base}/connections",
            credentials,
            body=self._jsonapi("broker_connection", self._connection_attrs(params)),
        )
        return {"data": self._scrub_connection(result["data"])}

    def _update_broker_connection(self, params: dict, credentials: dict) -> dict:
        path = self._broker_connection_path(params)
        result = self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                "broker_connection",
                self._connection_attrs(params),
                params["connection_id"],
            ),
        )
        return {"data": self._scrub_connection(result["data"])}

    def _delete_broker_connection(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._broker_connection_path(params), credentials)
        return {"deleted": True, "connection_id": params["connection_id"]}

    def _delete_broker_connections(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(
            f"{self._broker_deployment_path(params)}/connections", credentials
        )
        return {"deleted": True, "deployment_id": params["deployment_id"]}

    def _list_org_broker_connections(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._org_base(params)}/brokers/connections",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _tenant_connection_base(self, params: dict) -> str:
        base = self._tenant_base(params)
        self._require(params, "connection_id")
        return f"{base}/brokers/connections/{_seg(params['connection_id'])}"

    def _list_broker_connection_integrations(self, params: dict, credentials: dict):
        return self._rest_list(
            f"{self._tenant_connection_base(params)}/integrations",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _create_broker_connection_integration(self, params: dict, credentials: dict):
        base = self._tenant_connection_base(params)
        self._require(params, "org_id", "integration_type")
        data = {"type": params["integration_type"]}
        data.update(self._pick(params, "integration_id"))
        return self._rest_one(
            "POST",
            f"{base}/orgs/{_seg(params['org_id'])}/integration",
            credentials,
            body={"data": data},
        )

    def _delete_broker_connection_integration(self, params: dict, credentials: dict):
        base = self._tenant_connection_base(params)
        self._require(params, "org_id", "integration_id")
        self._rest_delete(
            f"{base}/orgs/{_seg(params['org_id'])}/integrations/"
            f"{_seg(params['integration_id'])}",
            credentials,
        )
        return {"deleted": True, "integration_id": params["integration_id"]}

    def _list_broker_bulk_migration_orgs(self, params: dict, credentials: dict):
        return self._rest_list(
            f"{self._broker_connection_path(params)}/bulk_migration",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _start_broker_bulk_migration(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "POST",
            f"{self._broker_connection_path(params)}/bulk_migration",
            credentials,
            body={"data": {"type": "broker_migration"}},
        )

    def _broker_context_path(self, params: dict) -> str:
        base = self._broker_install_base(params)
        self._require(params, "context_id")
        return f"{base}/contexts/{_seg(params['context_id'])}"

    @staticmethod
    def _context_values(params: dict) -> dict:
        context = params.get("context")
        if not isinstance(context, dict):
            raise ExecutionError(BAD_REQUEST, "context must be an object")
        return context

    def _list_deployment_broker_contexts(self, params: dict, credentials: dict):
        return self._rest_list(
            f"{self._broker_deployment_path(params)}/contexts",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _list_connection_broker_contexts(self, params: dict, credentials: dict):
        base = self._broker_install_base(params)
        self._require(params, "connection_id")
        return self._rest_list(
            f"{base}/connections/{_seg(params['connection_id'])}/contexts",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _get_broker_context(self, params: dict, credentials: dict) -> dict:
        return self._rest_one("GET", self._broker_context_path(params), credentials)

    def _create_broker_context(self, params: dict, credentials: dict) -> dict:
        base = self._broker_deployment_path(params)
        self._require(params, "connection_id")
        attributes = {
            "connection_id": params["connection_id"],
            "context": self._context_values(params),
        }
        return self._rest_one(
            "POST",
            f"{base}/contexts",
            credentials,
            body=self._jsonapi("broker_context", attributes),
        )

    def _update_broker_context(self, params: dict, credentials: dict) -> dict:
        path = self._broker_context_path(params)
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                "broker_context",
                {"context": self._context_values(params)},
                params["context_id"],
            ),
        )

    def _delete_broker_context(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._broker_context_path(params), credentials)
        return {"deleted": True, "context_id": params["context_id"]}

    def _update_broker_context_integration(self, params: dict, credentials: dict):
        path = self._broker_context_path(params)
        self._require(params, "integration_id", "org_id")
        return self._rest_one(
            "PATCH",
            f"{path}/integration",
            credentials,
            body=self._jsonapi(
                "broker_integration",
                {"org_id": params["org_id"]},
                params["integration_id"],
            ),
        )

    def _delete_broker_context_integration(self, params: dict, credentials: dict):
        path = self._broker_context_path(params)
        self._require(params, "integration_id")
        self._rest_delete(
            f"{path}/integrations/{_seg(params['integration_id'])}", credentials
        )
        return {"deleted": True, "integration_id": params["integration_id"]}

    def _broker_credential_path(self, params: dict) -> str:
        base = self._broker_deployment_path(params)
        self._require(params, "credential_id")
        return f"{base}/credentials/{_seg(params['credential_id'])}"

    def _credential_attrs(self, params: dict, item: dict) -> dict:
        self._require(item, "environment_variable_name", "type")
        attributes = {
            "deployment_id": params["deployment_id"],
            "environment_variable_name": item["environment_variable_name"],
            "type": item["type"],
        }
        attributes.update(self._pick(item, "comment"))
        return attributes

    def _list_broker_credentials(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._broker_deployment_path(params)}/credentials",
            params,
            credentials,
            page=PAGE_ANY,
        )

    def _get_broker_credential(self, params: dict, credentials: dict) -> dict:
        return self._rest_one("GET", self._broker_credential_path(params), credentials)

    def _create_broker_credentials(self, params: dict, credentials: dict) -> dict:
        base = self._broker_deployment_path(params)
        items = params.get("credentials")
        if not isinstance(items, list) or not items:
            raise ExecutionError(BAD_REQUEST, "credentials must be a non-empty list")
        if len(items) > 100:
            raise ExecutionError(BAD_REQUEST, "credentials accepts at most 100 items")
        attributes = []
        for item in items:
            if not isinstance(item, dict):
                raise ExecutionError(BAD_REQUEST, "each credential must be an object")
            attributes.append(self._credential_attrs(params, item))
        data = self._rest(
            "POST",
            f"{base}/credentials",
            credentials,
            body={"data": {"type": "deployment_credential", "attributes": attributes}},
        )
        return {"data": (data or {}).get("data") or []}

    def _update_broker_credential(self, params: dict, credentials: dict) -> dict:
        path = self._broker_credential_path(params)
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                "deployment_credential",
                self._credential_attrs(params, params),
                params["credential_id"],
            ),
        )

    def _delete_broker_credential(self, params: dict, credentials: dict) -> dict:
        self._rest_delete(self._broker_credential_path(params), credentials)
        return {"deleted": True, "credential_id": params["credential_id"]}

    # -- Container registry import policy -----------------------------------

    def _import_policy_path(self, params: dict) -> str:
        base = self._org_base(params)
        self._require(params, "integration_id")
        return f"{base}/container_import/{_seg(params['integration_id'])}/policy"

    def _import_policy_body(self, params: dict) -> dict:
        policy = params.get("policy")
        if not isinstance(policy, dict) or not policy:
            raise ExecutionError(BAD_REQUEST, "policy must be a non-empty object")
        self._require(policy, "name", "import_policy")
        return self._jsonapi("container_registry_import_policy", {"policy": policy})

    def _get_container_import_policy(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET",
            self._import_policy_path(params),
            credentials,
            version=CONTAINER_IMPORT_VERSION,
        )

    def _create_container_import_policy(self, params: dict, credentials: dict):
        path = self._import_policy_path(params)
        return self._rest_one(
            "POST",
            path,
            credentials,
            body=self._import_policy_body(params),
            version=CONTAINER_IMPORT_VERSION,
        )

    def _update_container_import_policy(self, params: dict, credentials: dict):
        path = self._import_policy_path(params)
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._import_policy_body(params),
            version=CONTAINER_IMPORT_VERSION,
        )

    def _delete_container_import_policy(self, params: dict, credentials: dict):
        path = self._import_policy_path(params)
        self._rest("DELETE", path, credentials, version=CONTAINER_IMPORT_VERSION)
        return {"deleted": True, "integration_id": params["integration_id"]}

    def _create_container_import_dry_run(self, params: dict, credentials: dict):
        path = self._import_policy_path(params)
        return self._rest_one(
            "POST",
            f"{path}/dry_run",
            credentials,
            body=self._import_policy_body(params),
            version=CONTAINER_IMPORT_VERSION,
        )

    def _get_container_import_dry_run(self, params: dict, credentials: dict):
        path = self._import_policy_path(params)
        self._require(params, "job_id")
        return self._rest_one(
            "GET",
            f"{path}/dry_run/{_seg(params['job_id'])}",
            credentials,
            version=CONTAINER_IMPORT_VERSION,
        )

    # -- v1: integration credentials ----------------------------------------

    def _integration_body(self, params: dict, require_credentials: bool) -> dict:
        self._require(params, "integration_type")
        body: dict = {"type": params["integration_type"]}
        creds = params.get("integration_credentials")
        if creds is not None:
            if not isinstance(creds, dict) or not creds:
                raise ExecutionError(
                    BAD_REQUEST, "integration_credentials must be a non-empty object"
                )
            body["credentials"] = creds
        if params.get("broker_enabled") is not None:
            body["broker"] = {"enabled": bool(params["broker_enabled"])}
        if require_credentials and "credentials" not in body and "broker" not in body:
            raise ExecutionError(
                BAD_REQUEST, "integration_credentials or broker_enabled is required"
            )
        return body

    def _add_integration(self, params: dict, credentials: dict) -> dict:
        path = f"{self._v1_org(params)}/integrations"
        data = self._v1_request(
            "POST", path, credentials, json_body=self._integration_body(params, True)
        )
        # brokerToken is the live token a Broker client uses to reach Snyk.
        return {"integration": scrub.drop(data or {}, ["brokerToken"])}

    def _update_integration(self, params: dict, credentials: dict) -> dict:
        path = self._integration_path(params)
        data = self._v1_request(
            "PUT", path, credentials, json_body=self._integration_body(params, True)
        )
        # brokerToken is the live token a Broker client uses to reach Snyk.
        return {"integration": scrub.drop(data or {}, ["brokerToken"])}

    def _delete_integration_credentials(self, params: dict, credentials: dict) -> dict:
        self._v1_request(
            "DELETE", f"{self._integration_path(params)}/authentication", credentials
        )
        return {"deleted": True, "integration_id": params["integration_id"]}

    def _switch_integration_broker_token(self, params: dict, credentials: dict):
        self._v1_request(
            "POST",
            f"{self._integration_path(params)}/authentication/switch-token",
            credentials,
        )
        return {"switched": True, "integration_id": params["integration_id"]}

    def _clone_integration(self, params: dict, credentials: dict) -> dict:
        path = self._integration_path(params)
        self._require(params, "destination_org_id")
        data = self._v1_request(
            "POST",
            f"{path}/clone",
            credentials,
            json_body={"destinationOrgPublicId": params["destination_org_id"]},
        )
        return {"newIntegrationId": (data or {}).get("newIntegrationId")}

    # -- Beta: access requests, users, SSO ----------------------------------

    def _list_self_access_requests(self, params: dict, credentials: dict) -> dict:
        query = self._list_query(params)
        if params.get("org_ids"):
            query["org_id"] = params["org_ids"]
        data = self._rest(
            "GET",
            "/rest/self/access_requests",
            credentials,
            query,
            version=REST_BETA_VERSION,
        )
        return {
            "data": (data or {}).get("data") or [],
            "next_cursor": self._next_cursor(data),
        }

    def _get_org_user(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "user_id")
        return self._rest_one(
            "GET",
            f"{base}/users/{_seg(params['user_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )

    def _update_group_user_role(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        self._require(params, "user_id", "role")
        self._rest(
            "PATCH",
            f"{base}/users/{_seg(params['user_id'])}",
            credentials,
            body=self._jsonapi(
                "user", {"membership": {"role": params["role"]}}, params["user_id"]
            ),
            version=REST_BETA_VERSION,
        )
        return {"updated": True, "user_id": params["user_id"]}

    def _list_group_sso_connections(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._group_base(params)}/sso_connections",
            params,
            credentials,
            version=REST_BETA_VERSION,
        )

    def _sso_users_path(self, params: dict) -> str:
        base = self._group_base(params)
        self._require(params, "sso_id")
        return f"{base}/sso_connections/{_seg(params['sso_id'])}/users"

    def _list_group_sso_connection_users(self, params: dict, credentials: dict):
        return self._rest_list(
            self._sso_users_path(params), params, credentials, version=REST_BETA_VERSION
        )

    def _delete_group_sso_connection_user(self, params: dict, credentials: dict):
        path = self._sso_users_path(params)
        self._require(params, "user_id")
        self._rest(
            "DELETE",
            f"{path}/{_seg(params['user_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )
        return {"deleted": True, "user_id": params["user_id"]}

    # -- Beta: tenant roles and memberships ---------------------------------

    def _tenant_role_path(self, params: dict) -> str:
        base = self._tenant_base(params)
        self._require(params, "role_id")
        return f"{base}/roles/{_seg(params['role_id'])}"

    def _list_tenant_roles(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._tenant_base(params)}/roles",
            params,
            credentials,
            "name",
            "custom",
            "assignable_by_me",
            "expand_permissions",
            version=REST_BETA_VERSION,
        )

    def _get_tenant_role(self, params: dict, credentials: dict) -> dict:
        path = self._tenant_role_path(params)
        return self._rest_one(
            "GET",
            path,
            credentials,
            self._pick(params, "has_users_assigned"),
            version=REST_BETA_VERSION,
        )

    def _create_tenant_role(self, params: dict, credentials: dict) -> dict:
        base = self._tenant_base(params)
        self._require(params, "name", "description", "permissions")
        attributes = self._pick(params, "name", "description", "permissions")
        return self._rest_one(
            "POST",
            f"{base}/roles",
            credentials,
            body=self._jsonapi("tenant_role", attributes),
            version=REST_BETA_VERSION,
        )

    def _update_tenant_role(self, params: dict, credentials: dict) -> dict:
        path = self._tenant_role_path(params)
        attributes = self._pick(params, "name", "description", "permissions")
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no role fields provided")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            self._pick(params, "force"),
            self._jsonapi("tenant_role", attributes, params["role_id"]),
            version=REST_BETA_VERSION,
        )

    def _delete_tenant_role(self, params: dict, credentials: dict) -> dict:
        self._rest(
            "DELETE",
            self._tenant_role_path(params),
            credentials,
            version=REST_BETA_VERSION,
        )
        return {"deleted": True, "role_id": params["role_id"]}

    def _list_tenant_memberships(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._tenant_base(params)}/memberships",
            params,
            credentials,
            "sort_by",
            "sort_order",
            "email",
            "user_id",
            "name",
            "username",
            "connection_type",
            "role_name",
            "account_type",
            version=REST_BETA_VERSION,
        )

    def _tenant_membership_path(self, params: dict) -> str:
        base = self._tenant_base(params)
        self._require(params, "membership_id")
        return f"{base}/memberships/{_seg(params['membership_id'])}"

    def _update_tenant_membership(self, params: dict, credentials: dict) -> dict:
        path = self._tenant_membership_path(params)
        self._require(params, "role_id")
        body = self._jsonapi(
            "tenant_membership",
            {},
            params["membership_id"],
            {"role": self._rel("tenant_role", params["role_id"])},
        )
        self._rest("PATCH", path, credentials, body=body, version=REST_BETA_VERSION)
        return {"updated": True, "membership_id": params["membership_id"]}

    def _delete_tenant_membership(self, params: dict, credentials: dict) -> dict:
        self._rest(
            "DELETE",
            self._tenant_membership_path(params),
            credentials,
            version=REST_BETA_VERSION,
        )
        return {"deleted": True, "membership_id": params["membership_id"]}

    # -- Beta: group policies and policy events -----------------------------

    def _policy_group_path(self, params: dict) -> str:
        base = self._group_base(params)
        self._require(params, "policy_id")
        return f"{base}/policies/{_seg(params['policy_id'])}"

    def _group_policy_attrs(self, params: dict) -> dict:
        attributes = self._pick(params, "name", "action_type")
        action = params.get("action")
        if action is not None:
            if not isinstance(action, dict) or not action:
                raise ExecutionError(BAD_REQUEST, "action must be a non-empty object")
            attributes["action"] = {"data": action}
        conditions = params.get("conditions")
        if conditions is not None:
            if not isinstance(conditions, list) or not conditions:
                raise ExecutionError(BAD_REQUEST, "conditions must be a non-empty list")
            attributes["conditions_group"] = {
                "logical_operator": "and",
                "conditions": conditions,
            }
        return attributes

    def _list_group_policies(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._group_base(params)}/policies",
            params,
            credentials,
            version=REST_BETA_VERSION,
        )

    def _create_group_policy(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        self._require(params, "name", "action_type", "action", "conditions")
        return self._rest_one(
            "POST",
            f"{base}/policies",
            credentials,
            body=self._jsonapi("policy", self._group_policy_attrs(params)),
            version=REST_BETA_VERSION,
        )

    def _update_group_policy(self, params: dict, credentials: dict) -> dict:
        path = self._policy_group_path(params)
        attributes = self._group_policy_attrs(params)
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no policy fields to update")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi("policy", attributes, params["policy_id"]),
            version=REST_BETA_VERSION,
        )

    def _delete_group_policy(self, params: dict, credentials: dict) -> dict:
        self._rest(
            "DELETE",
            self._policy_group_path(params),
            credentials,
            version=REST_BETA_VERSION,
        )
        return {"deleted": True, "policy_id": params["policy_id"]}

    def _list_policy_events(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "policy_id")
        return self._rest_list(
            f"{base}/policies/{_seg(params['policy_id'])}/events",
            params,
            credentials,
            version=REST_BETA_VERSION,
        )

    # -- Beta: packages, language and open source settings ------------------

    def _package_path(self, params: dict) -> str:
        base = self._org_base(params)
        self._require(params, "ecosystem", "package_name")
        return (
            f"{base}/ecosystems/{_seg(params['ecosystem'])}/packages/"
            f"{_seg(params['package_name'], safe='')}"
        )

    def _get_package(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", self._package_path(params), credentials, version=REST_BETA_VERSION
        )

    def _get_package_version(self, params: dict, credentials: dict) -> dict:
        path = self._package_path(params)
        self._require(params, "package_version")
        return self._rest_one(
            "GET",
            f"{path}/versions/{_seg(params['package_version'], safe='')}",
            credentials,
            version=REST_BETA_VERSION,
        )

    def _list_org_language_settings(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._org_base(params)}/settings/open_source/languages",
            params,
            credentials,
            version=REST_BETA_VERSION,
        )

    def _update_org_language_settings(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "language")
        managers = params.get("package_managers")
        if not isinstance(managers, dict) or not managers:
            raise ExecutionError(
                BAD_REQUEST, "package_managers must be a non-empty object"
            )
        return self._rest_one(
            "PATCH",
            f"{base}/settings/open_source/languages/{_seg(params['language'])}",
            credentials,
            body=self._jsonapi(
                "language_settings", {"package_managers": managers}, params["language"]
            ),
            version=REST_BETA_VERSION,
        )

    def _get_org_opensource_settings(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET",
            f"{self._org_base(params)}/settings/opensource",
            credentials,
            version=REST_BETA_VERSION,
        )

    def _get_org_secrets_settings(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET",
            f"{self._org_base(params)}/settings/secrets",
            credentials,
            version=REST_BETA_VERSION,
        )

    def _update_org_secrets_settings(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        if params.get("secrets_enabled") is None:
            raise ExecutionError(BAD_REQUEST, "secrets_enabled is required")
        body = self._jsonapi(
            "secrets_settings",
            {"secrets_enabled": bool(params["secrets_enabled"])},
            params["org_id"],
        )
        return self._rest_one(
            "PATCH",
            f"{base}/settings/secrets",
            credentials,
            body=body,
            version=REST_BETA_VERSION,
        )

    def _list_risk_db_models(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._tenant_base(params)}/risk_db/models",
            params,
            credentials,
            "provider",
            "has_risk_assessment",
            "risk_assessment_complete",
            "last_updated_after",
            "model_name",
            version=REST_BETA_VERSION,
        )

    def _get_risk_db_model(self, params: dict, credentials: dict) -> dict:
        base = self._tenant_base(params)
        self._require(params, "model_id")
        return self._rest_one(
            "GET",
            f"{base}/risk_db/models/{_seg(params['model_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )

    # -- Beta: AI-BOM -------------------------------------------------------

    def _ai_bom_source(self, params: dict, allow_scm: bool) -> dict:
        if params.get("bundle_id"):
            return {
                "type": "ai_bom_file_bundle",
                "attributes": {"bundle_id": params["bundle_id"]},
            }
        if params.get("upload_revision_id"):
            return {
                "type": "ai_bom_file_upload",
                "attributes": {"upload_revision_id": params["upload_revision_id"]},
            }
        if allow_scm and params.get("target_id"):
            attributes = self._pick(params, "target_id", "target_version")
            return {"type": "ai_bom_scm_bundle", "attributes": attributes}
        sources = "bundle_id, upload_revision_id or target_id"
        if not allow_scm:
            sources = "bundle_id or upload_revision_id"
        raise ExecutionError(BAD_REQUEST, f"{sources} is required")

    def _ai_bom_job(self, path: str, data: dict, params: dict, credentials: dict):
        return self._rest_one(
            "POST",
            path,
            credentials,
            self._pick(params, "enriched"),
            {"data": data},
            version=REST_BETA_VERSION,
        )

    def _create_ai_bom(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        data = self._ai_bom_source(params, allow_scm=True)
        return self._ai_bom_job(f"{base}/ai_boms", data, params, credentials)

    def _upload_ai_bom(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "repo_name")
        data = self._ai_bom_source(params, allow_scm=False)
        data["attributes"]["repo_name"] = params["repo_name"]
        return self._ai_bom_job(f"{base}/ai_boms/upload", data, params, credentials)

    def _get_ai_bom_job(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "job_id")
        return self._rest_one(
            "GET",
            f"{base}/ai_bom_jobs/{_seg(params['job_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )

    def _get_ai_bom(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "ai_bom_id")
        return self._rest_one(
            "GET",
            f"{base}/ai_boms/{_seg(params['ai_bom_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )

    # -- Beta: cloud --------------------------------------------------------

    def _cloud_env_path(self, params: dict) -> str:
        base = self._org_base(params)
        self._require(params, "environment_id")
        return f"{base}/cloud/environments/{_seg(params['environment_id'])}"

    def _list_cloud_environments(self, params: dict, credentials: dict) -> dict:
        query = self._list_query(
            params,
            "created_after",
            "created_before",
            "updated_after",
            "updated_before",
            "name",
            "kind",
            "status",
            "project_id",
        )
        if params.get("environment_ids"):
            query["id"] = params["environment_ids"]
        data = self._rest(
            "GET",
            f"{self._org_base(params)}/cloud/environments",
            credentials,
            query,
            version=REST_BETA_VERSION,
        )
        return {
            "data": (data or {}).get("data") or [],
            "next_cursor": self._next_cursor(data),
        }

    @staticmethod
    def _cloud_options(params: dict) -> dict:
        options = params.get("options")
        if not isinstance(options, dict) or not options:
            raise ExecutionError(BAD_REQUEST, "options must be a non-empty object")
        return options

    def _create_cloud_environment(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "kind")
        attributes = {"kind": params["kind"], "options": self._cloud_options(params)}
        attributes.update(self._pick(params, "name"))
        return self._rest_one(
            "POST",
            f"{base}/cloud/environments",
            credentials,
            body=self._jsonapi("environment", attributes),
            version=REST_BETA_VERSION,
        )

    def _update_cloud_environment(self, params: dict, credentials: dict) -> dict:
        path = self._cloud_env_path(params)
        attributes = {"options": self._cloud_options(params)}
        attributes.update(self._pick(params, "name"))
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi("environment", attributes, params["environment_id"]),
            version=REST_BETA_VERSION,
        )

    def _delete_cloud_environment(self, params: dict, credentials: dict) -> dict:
        self._rest(
            "DELETE",
            self._cloud_env_path(params),
            credentials,
            version=REST_BETA_VERSION,
        )
        return {"deleted": True, "environment_id": params["environment_id"]}

    def _generate_cloud_permissions(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "platform", "template_type")
        attributes = {"platform": params["platform"], "type": params["template_type"]}
        if params.get("options"):
            attributes["options"] = self._cloud_options(params)
        return self._rest_one(
            "POST",
            f"{base}/cloud/permissions",
            credentials,
            body=self._jsonapi("permissions", attributes),
            version=REST_BETA_VERSION,
        )

    def _list_cloud_resources(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._org_base(params)}/cloud/resources",
            params,
            credentials,
            "environment_id",
            "resource_type",
            "resource_id",
            "native_id",
            "platform",
            "name",
            "kind",
            "location",
            "removed",
            version=REST_BETA_VERSION,
        )

    def _list_cloud_scans(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._org_base(params)}/cloud/scans",
            params,
            credentials,
            version=REST_BETA_VERSION,
        )

    def _create_cloud_scan(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "environment_id")
        body = self._jsonapi(
            "scan",
            {},
            relationships={
                "environment": self._rel("environment", params["environment_id"])
            },
        )
        return self._rest_one(
            "POST",
            f"{base}/cloud/scans",
            credentials,
            body=body,
            version=REST_BETA_VERSION,
        )

    def _get_cloud_scan(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "scan_id")
        return self._rest_one(
            "GET",
            f"{base}/cloud/scans/{_seg(params['scan_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )

    # -- Beta: tests, findings and SBOM tests -------------------------------

    def _create_test(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        resources = params.get("resources")
        if not isinstance(resources, list) or not resources:
            raise ExecutionError(BAD_REQUEST, "resources must be a non-empty list")
        attributes: dict = {"resources": resources}
        if params.get("config") is not None:
            if not isinstance(params["config"], dict):
                raise ExecutionError(BAD_REQUEST, "config must be an object")
            attributes["config"] = params["config"]
        return self._rest_one(
            "POST",
            f"{base}/tests",
            credentials,
            body=self._jsonapi("tests", attributes),
            version=REST_BETA_VERSION,
        )

    def _get_test_job(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "job_id")
        return self._rest_one(
            "GET",
            f"{base}/test_jobs/{_seg(params['job_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )

    def _test_path(self, params: dict) -> str:
        base = self._org_base(params)
        self._require(params, "test_id")
        return f"{base}/tests/{_seg(params['test_id'])}"

    def _get_test(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", self._test_path(params), credentials, version=REST_BETA_VERSION
        )

    def _list_test_findings(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._test_path(params)}/findings",
            params,
            credentials,
            version=REST_BETA_VERSION,
            page=PAGE_ANY,
        )

    def _list_test_component_findings(self, params: dict, credentials: dict) -> dict:
        path = self._test_path(params)
        self._require(params, "component_id")
        return self._rest_list(
            f"{path}/components/{_seg(params['component_id'], safe='')}/findings",
            params,
            credentials,
            version=REST_BETA_VERSION,
            page=PAGE_ANY,
        )

    def _create_findings_document(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "test_id", "format")
        attributes = self._pick(params, "test_id", "component_id", "format")
        return self._rest_one(
            "POST",
            f"{base}/findings/documents",
            credentials,
            body=self._jsonapi("findings_document_requests", attributes),
            version=REST_BETA_VERSION,
        )

    def _get_findings_document_job(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        self._require(params, "job_id")
        return self._rest_one(
            "GET",
            f"{base}/document_jobs/{_seg(params['job_id'])}",
            credentials,
            version=REST_BETA_VERSION,
        )

    def _create_sbom_test(self, params: dict, credentials: dict) -> dict:
        base = self._org_base(params)
        sbom = params.get("sbom")
        if not isinstance(sbom, dict) or not sbom:
            raise ExecutionError(BAD_REQUEST, "sbom must be a non-empty object")
        attributes = {"sbom": sbom}
        attributes.update(self._pick(params, "format"))
        return self._rest_one(
            "POST",
            f"{base}/sbom_tests",
            credentials,
            body=self._jsonapi("sbom_test", attributes),
            version=REST_BETA_VERSION,
        )

    def _sbom_test_path(self, params: dict) -> str:
        base = self._org_base(params)
        self._require(params, "job_id")
        return f"{base}/sbom_tests/{_seg(params['job_id'])}"

    def _get_sbom_test(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", self._sbom_test_path(params), credentials, version=REST_BETA_VERSION
        )

    def _get_sbom_test_results(self, params: dict, credentials: dict) -> dict:
        data = self._rest(
            "GET",
            f"{self._sbom_test_path(params)}/results",
            credentials,
            self._list_query(params),
            version=REST_BETA_VERSION,
        )
        return {
            "data": (data or {}).get("data") or {},
            "included": (data or {}).get("included") or [],
            "next_cursor": self._next_cursor(data),
        }

    # -- Beta: group assets and repository aliases --------------------------

    def _asset_base(self, params: dict) -> str:
        base = self._group_base(params)
        self._require(params, "asset_id")
        return f"{base}/assets/{_seg(params['asset_id'])}"

    def _search_group_assets(self, params: dict, credentials: dict) -> dict:
        base = self._group_base(params)
        body: dict = {}
        if params.get("query") is not None:
            if not isinstance(params["query"], dict):
                raise ExecutionError(BAD_REQUEST, "query must be an object")
            body["query"] = params["query"]
        data = self._rest(
            "POST",
            f"{base}/assets/search",
            credentials,
            body=body,
            version=ASSETS_BETA_VERSION,
            content_type="application/json",
        )
        return {"data": (data or {}).get("data") or []}

    def _get_group_asset(self, params: dict, credentials: dict) -> dict:
        return self._rest_one(
            "GET", self._asset_base(params), credentials, version=ASSETS_BETA_VERSION
        )

    def _asset_changes(self, params: dict) -> dict:
        attributes = self._pick(params, "class")
        labels = self._pick(params, "add_labels", "remove_labels")
        if labels:
            attributes["labels"] = {k.split("_", 1)[0]: v for k, v in labels.items()}
        tags = {}
        if params.get("add_tags"):
            tags["add"] = params["add_tags"]
        if params.get("remove_tags"):
            tags["remove"] = params["remove_tags"]
        if tags:
            attributes["tags"] = tags
        if not attributes:
            raise ExecutionError(BAD_REQUEST, "no asset fields to update")
        return attributes

    def _update_group_asset(self, params: dict, credentials: dict) -> dict:
        path = self._asset_base(params)
        self._require(params, "asset_type")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(
                params["asset_type"], self._asset_changes(params), params["asset_id"]
            ),
            version=ASSETS_BETA_VERSION,
        )

    def _list_group_asset_related_assets(self, params: dict, credentials: dict):
        return self._rest_list(
            f"{self._asset_base(params)}/relationships/assets",
            params,
            credentials,
            "type",
            version=ASSETS_BETA_VERSION,
            page=PAGE_MIN_TEN,
        )

    def _list_group_asset_projects(self, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{self._asset_base(params)}/relationships/projects",
            params,
            credentials,
            version=ASSETS_BETA_VERSION,
            page=PAGE_MIN_TEN,
        )

    def _list_aliases(self, base: str, params: dict, credentials: dict) -> dict:
        return self._rest_list(
            f"{base}/assets/repository/aliases",
            params,
            credentials,
            "url",
            version=ASSETS_BETA_VERSION,
            page=PAGE_MIN_TEN,
        )

    def _alias_items(self, params: dict, with_id: bool) -> list:
        aliases = params.get("aliases")
        if not isinstance(aliases, list) or not aliases:
            raise ExecutionError(BAD_REQUEST, "aliases must be a non-empty list")
        if len(aliases) > 100:
            raise ExecutionError(BAD_REQUEST, "aliases accepts at most 100 items")
        items = []
        for alias in aliases:
            if not isinstance(alias, dict):
                raise ExecutionError(BAD_REQUEST, "each alias must be an object")
            self._require(alias, "url", "new_url", *(("id",) if with_id else ()))
            item = {
                "type": "asset_aliases",
                "attributes": {"url": alias["url"], "new_url": alias["new_url"]},
            }
            if with_id:
                item["id"] = alias["id"]
            items.append(item)
        return items

    def _change_aliases(self, method, base, params, credentials, with_id) -> dict:
        items = self._alias_items(params, with_id)
        self._rest(
            method,
            f"{base}/assets/repository/aliases",
            credentials,
            body={"data": items},
            version=ASSETS_BETA_VERSION,
        )
        return {"count": len(items)}

    def _list_org_repository_aliases(self, params: dict, credentials: dict) -> dict:
        return self._list_aliases(self._org_base(params), params, credentials)

    def _add_org_repository_aliases(self, params: dict, credentials: dict) -> dict:
        return self._change_aliases(
            "POST", self._org_base(params), params, credentials, False
        )

    def _remove_org_repository_aliases(self, params: dict, credentials: dict) -> dict:
        return self._change_aliases(
            "DELETE", self._org_base(params), params, credentials, True
        )

    def _list_group_repository_aliases(self, params: dict, credentials: dict) -> dict:
        return self._list_aliases(self._group_base(params), params, credentials)

    def _add_group_repository_aliases(self, params: dict, credentials: dict) -> dict:
        return self._change_aliases(
            "POST", self._group_base(params), params, credentials, False
        )

    def _remove_group_repository_aliases(self, params: dict, credentials: dict):
        return self._change_aliases(
            "DELETE", self._group_base(params), params, credentials, True
        )

    # -- Beta: asset inventory (org, group and tenant scope) ----------------

    def _inventory_handlers(self) -> dict:
        ops = {
            "list_{}_inventory_assets": self._inventory_list_assets,
            "update_{}_inventory_assets": self._inventory_bulk_update,
            "list_{}_inventory_filters": self._inventory_filters,
            "list_{}_inventory_filter_values": self._inventory_filter_values,
            "list_{}_inventory_group_fields": self._inventory_group_fields,
            "list_{}_inventory_group_values": self._inventory_group_values,
            "lookup_{}_inventory_asset": self._inventory_lookup,
            "create_{}_inventory_search": self._inventory_create_search,
            "get_{}_inventory_search_results": self._inventory_search_results,
            "get_{}_inventory_asset": self._inventory_get_asset,
            "update_{}_inventory_asset": self._inventory_update_asset,
            "list_{}_inventory_asset_projects": self._inventory_asset_projects,
            "list_{}_inventory_asset_targets": self._inventory_asset_targets,
        }
        return {
            f"snyk.{name.format(scope)}": partial(handler, scope)
            for scope in INVENTORY_SCOPES
            for name, handler in ops.items()
        }

    def _inventory_base(self, scope: str, params: dict) -> str:
        key = f"{scope}_id"
        self._require(params, key)
        return f"/rest/{scope}s/{_seg(params[key])}/inventory/assets"

    @staticmethod
    def _inventory_query(params: dict, *keys: str) -> dict:
        query: dict = {}
        if params.get("limit") is not None:
            query["limit"] = _page_size(params["limit"], PAGE_MIN_TEN)
        for key in ("starting_after", *keys):
            if params.get(key) not in (None, "", []):
                query[key] = params[key]
        for name, prefix in (("fields", "fields"), ("aggregate", "aggregate")):
            value = params.get(name)
            if not value:
                continue
            if not isinstance(value, dict):
                raise ExecutionError(BAD_REQUEST, f"{name} must be an object")
            for k, v in value.items():
                query[f"{prefix}[{k}]"] = v
        return query

    def _inventory_get(self, path: str, query: dict, credentials: dict) -> dict:
        data = self._rest("GET", path, credentials, query, version=REST_BETA_VERSION)
        result = {
            "data": (data or {}).get("data") or [],
            "next_cursor": self._next_cursor(data),
        }
        if (data or {}).get("meta"):
            result["meta"] = data["meta"]
        return result

    def _inventory_asset_path(self, scope: str, params: dict) -> str:
        base = self._inventory_base(scope, params)
        self._require(params, "asset_id")
        return f"{base}/{_seg(params['asset_id'])}"

    def _inventory_list_assets(self, scope, params, credentials) -> dict:
        return self._inventory_get(
            self._inventory_base(scope, params),
            self._inventory_query(params, "filter", "sort", "meta_count"),
            credentials,
        )

    def _inventory_bulk_update(self, scope, params, credentials) -> dict:
        base = self._inventory_base(scope, params)
        assets = params.get("assets")
        if not isinstance(assets, list) or not assets:
            raise ExecutionError(BAD_REQUEST, "assets must be a non-empty list")
        if len(assets) > 100:
            raise ExecutionError(BAD_REQUEST, "assets accepts at most 100 items")
        data = []
        for asset in assets:
            if not isinstance(asset, dict):
                raise ExecutionError(BAD_REQUEST, "each asset must be an object")
            self._require(asset, "asset_id", "asset_type")
            data.append(
                {
                    "type": asset["asset_type"],
                    "id": asset["asset_id"],
                    "attributes": self._asset_changes(asset),
                }
            )
        self._rest(
            "PATCH", base, credentials, body={"data": data}, version=REST_BETA_VERSION
        )
        return {"updated": True, "count": len(data)}

    def _inventory_filters(self, scope, params, credentials) -> dict:
        return self._inventory_get(
            f"{self._inventory_base(scope, params)}/filters",
            self._inventory_query(params, "asset_types"),
            credentials,
        )

    def _inventory_filter_values(self, scope, params, credentials) -> dict:
        base = self._inventory_base(scope, params)
        self._require(params, "filter_id")
        return self._inventory_get(
            f"{base}/filters/{_seg(params['filter_id'])}/values",
            self._inventory_query(params, "q", "keys_only", "key"),
            credentials,
        )

    def _inventory_group_fields(self, scope, params, credentials) -> dict:
        return self._inventory_get(
            f"{self._inventory_base(scope, params)}/groups",
            self._inventory_query(params, "asset_types"),
            credentials,
        )

    def _inventory_group_values(self, scope, params, credentials) -> dict:
        base = self._inventory_base(scope, params)
        self._require(params, "group_field_id")
        query = self._inventory_query(
            params, "asset_types", "filter", "sort", "meta_fields"
        )
        return self._inventory_get(
            f"{base}/groups/{_seg(params['group_field_id'])}/values",
            query,
            credentials,
        )

    def _inventory_lookup(self, scope, params, credentials) -> dict:
        base = self._inventory_base(scope, params)
        self._require(params, "type", "key")
        return self._rest_one(
            "GET",
            f"{base}/lookup",
            credentials,
            self._inventory_query(params, "type", "key"),
            version=REST_BETA_VERSION,
        )

    def _inventory_create_search(self, scope, params, credentials) -> dict:
        base = self._inventory_base(scope, params)
        attributes = self._pick(params, "filter", "sort", "meta_count")
        if params.get("limit") is not None:
            attributes["limit"] = _page_size(params["limit"], PAGE_MIN_TEN)
        return self._rest_one(
            "POST",
            f"{base}/searches",
            credentials,
            body=self._jsonapi("searches", attributes),
            version=REST_BETA_VERSION,
        )

    def _inventory_search_results(self, scope, params, credentials) -> dict:
        base = self._inventory_base(scope, params)
        self._require(params, "search_id")
        return self._inventory_get(
            f"{base}/searches/{_seg(params['search_id'])}/results",
            self._inventory_query(params, "sort"),
            credentials,
        )

    def _inventory_get_asset(self, scope, params, credentials) -> dict:
        return self._rest_one(
            "GET",
            self._inventory_asset_path(scope, params),
            credentials,
            self._inventory_query(params),
            version=REST_BETA_VERSION,
        )

    def _inventory_update_asset(self, scope, params, credentials) -> dict:
        path = self._inventory_asset_path(scope, params)
        self._require(params, "asset_type")
        return self._rest_one(
            "PATCH",
            path,
            credentials,
            body=self._jsonapi(params["asset_type"], self._asset_changes(params)),
            version=REST_BETA_VERSION,
        )

    def _inventory_asset_projects(self, scope, params, credentials) -> dict:
        return self._inventory_get(
            f"{self._inventory_asset_path(scope, params)}/relationships/projects",
            self._inventory_query(params, "canonical", "target_id", "sort"),
            credentials,
        )

    def _inventory_asset_targets(self, scope, params, credentials) -> dict:
        return self._inventory_get(
            f"{self._inventory_asset_path(scope, params)}/relationships/targets",
            self._inventory_query(params),
            credentials,
        )
