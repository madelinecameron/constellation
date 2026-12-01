"""Vercel adapter -- pure business logic for the Vercel REST API.

Covers deployments, projects, domains, DNS, certificates, environment
variables, teams, webhooks, drains, events, edge cache, access groups,
AI Gateway, Remote Cache, auth tokens, billing, redirects, routes, checks,
Connect, daemons, domain registrar, feature flags, Edge Config,
integrations, KMS, microfrontends, networking, observability,
organizations, rolling releases, firewall, Web Analytics, storage,
Vercel CI, sandboxes and container registry.
Auth: Bearer token (Personal Access Token or OAuth access_token).
Base URL: https://api.vercel.com
"""

from typing import Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    scrub,
    probe_verify,
)

BASE_URL = "https://api.vercel.com"


def _seg(value) -> str:
    """Percent-encode a single path segment so params cannot alter the path."""
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _require(params: dict, *names: str) -> None:
    for name in names:
        value = params.get(name)
        if value is None or value == "" or value == []:
            raise ExecutionError(BAD_REQUEST, f"{name} is required")


def _pick(params: dict, mapping: dict) -> dict:
    """Copy present params into a request dict, renaming keys per mapping."""
    return {
        api_key: params[key]
        for key, api_key in mapping.items()
        if params.get(key) is not None
    }


def _flag(value: bool) -> str:
    return "true" if value else "false"


class VercelAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = HTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "vercel.get_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "vercel.get_user": self._get_user,
            "vercel.deployments.list": self._list_deployments,
            "vercel.deployments.get": self._get_deployment,
            "vercel.deployments.cancel": self._cancel_deployment,
            "vercel.projects.list": self._list_projects,
            "vercel.projects.get": self._get_project,
            "vercel.projects.create": self._create_project,
            "vercel.projects.delete": self._delete_project,
            "vercel.domains.list": self._list_domains,
            "vercel.domains.add": self._add_domain,
            "vercel.domains.remove": self._remove_domain,
            "vercel.envvars.list": self._list_envvars,
            "vercel.envvars.create": self._create_envvar,
            "vercel.envvars.delete": self._delete_envvar,
            # Teams
            "vercel.teams.list": self._list_teams,
            "vercel.teams.get": self._get_team,
            # Deployments extras
            "vercel.deployments.delete": self._delete_deployment,
            "vercel.deployments.get_events": self._get_deployment_events,
            # Projects extras
            "vercel.projects.update": self._update_project,
            "vercel.projects.pause": self._pause_project,
            "vercel.projects.unpause": self._unpause_project,
            # Domains extras
            "vercel.domains.verify": self._verify_domain,
            # EnvVars extras
            "vercel.envvars.update": self._update_envvar,
            # Aliases
            "vercel.aliases.list": self._list_aliases,
            "vercel.aliases.assign": self._assign_alias,
            "vercel.aliases.delete": self._delete_alias,
            # Log drains
            "vercel.log_drains.list": self._list_log_drains,
            # Deployments: create, files, aliases
            "vercel.deployments.create": self._create_deployment,
            "vercel.deployments.list_files": self._list_deployment_files,
            "vercel.deployments.get_file": self._get_deployment_file,
            "vercel.deployments.list_aliases": self._list_deployment_aliases,
            "vercel.aliases.get": self._get_alias,
            # Projects: promote, rollback, transfer
            "vercel.projects.promote": self._promote_deployment,
            "vercel.projects.list_promote_aliases": self._list_promote_aliases,
            "vercel.projects.rollback": self._rollback_deployment,
            "vercel.projects.update_rollback_description": (
                self._update_rollback_description
            ),
            "vercel.projects.create_transfer_request": self._create_transfer_request,
            "vercel.projects.accept_transfer_request": self._accept_transfer_request,
            # Project domains extras
            "vercel.domains.get": self._get_project_domain,
            "vercel.domains.update": self._update_project_domain,
            "vercel.domains.move": self._move_project_domain,
            # EnvVars extras
            "vercel.envvars.get": self._get_envvar,
            "vercel.envvars.delete_batch": self._batch_delete_envvars,
            # Project members
            "vercel.project_members.list": self._list_project_members,
            "vercel.project_members.add": self._add_project_member,
            "vercel.project_members.remove": self._remove_project_member,
            # Custom environments
            "vercel.custom_environments.list": self._list_custom_environments,
            "vercel.custom_environments.get": self._get_custom_environment,
            "vercel.custom_environments.create": self._create_custom_environment,
            "vercel.custom_environments.update": self._update_custom_environment,
            "vercel.custom_environments.delete": self._delete_custom_environment,
            # Shared environment variables
            "vercel.shared_envvars.list": self._list_shared_envvars,
            "vercel.shared_envvars.get": self._get_shared_envvar,
            "vercel.shared_envvars.create": self._create_shared_envvar,
            "vercel.shared_envvars.update": self._update_shared_envvar,
            "vercel.shared_envvars.delete": self._delete_shared_envvars,
            "vercel.shared_envvars.unlink": self._unlink_shared_envvar,
            # Apex domains
            "vercel.apex_domains.list": self._list_apex_domains,
            "vercel.apex_domains.get": self._get_apex_domain,
            "vercel.apex_domains.get_config": self._get_domain_config,
            "vercel.apex_domains.add": self._add_apex_domain,
            "vercel.apex_domains.update": self._update_apex_domain,
            "vercel.apex_domains.move_out": self._move_apex_domain,
            "vercel.apex_domains.delete": self._delete_apex_domain,
            "vercel.apex_domains.get_verification": self._get_domain_verification,
            "vercel.apex_domains.list_project_domains": (
                self._list_domain_project_domains
            ),
            # DNS records
            "vercel.dns_records.list": self._list_dns_records,
            "vercel.dns_records.create": self._create_dns_record,
            "vercel.dns_records.update": self._update_dns_record,
            "vercel.dns_records.delete": self._delete_dns_record,
            # Certificates
            "vercel.certs.list": self._list_certs,
            "vercel.certs.get": self._get_cert,
            "vercel.certs.issue": self._issue_cert,
            "vercel.certs.upload": self._upload_cert,
            "vercel.certs.delete": self._delete_cert,
            # Teams extras
            "vercel.teams.create": self._create_team,
            "vercel.teams.update": self._update_team,
            "vercel.teams.delete": self._delete_team,
            "vercel.teams.request_access": self._request_team_access,
            "vercel.teams.get_access_request": self._get_team_access_request,
            "vercel.teams.join": self._join_team,
            "vercel.teams.delete_invite_code": self._delete_team_invite_code,
            "vercel.team_members.list": self._list_team_members,
            "vercel.team_members.invite": self._invite_team_member,
            "vercel.team_members.update": self._update_team_member,
            "vercel.team_members.remove": self._remove_team_member,
            # Webhooks
            "vercel.webhooks.list": self._list_webhooks,
            "vercel.webhooks.get": self._get_webhook,
            "vercel.webhooks.create": self._create_webhook,
            "vercel.webhooks.delete": self._delete_webhook,
            # Drains
            "vercel.drains.list": self._list_drains,
            "vercel.drains.get": self._get_drain,
            "vercel.drains.create": self._create_drain,
            "vercel.drains.update": self._update_drain,
            "vercel.drains.delete": self._delete_drain,
            "vercel.drains.test": self._test_drain,
            # Events
            "vercel.events.list": self._list_events,
            "vercel.events.list_types": self._list_event_types,
            # Edge cache
            "vercel.edge_cache.invalidate_by_tags": self._invalidate_cache_by_tags,
            "vercel.edge_cache.delete_by_tags": self._delete_cache_by_tags,
            "vercel.edge_cache.invalidate_by_src_images": (
                self._invalidate_cache_by_src_images
            ),
            "vercel.edge_cache.delete_by_src_images": self._delete_cache_by_src_images,
            # Access groups
            "vercel.access_groups.list": self._list_access_groups,
            "vercel.access_groups.get": self._get_access_groups,
            "vercel.access_groups.create": self._create_access_groups,
            "vercel.access_groups.update": self._update_access_groups,
            "vercel.access_groups.delete": self._delete_access_groups,
            "vercel.access_groups.list_members": self._access_groups_list_members,
            "vercel.access_groups.list_projects": self._access_groups_list_projects,
            "vercel.access_groups.add_project": self._access_groups_add_project,
            "vercel.access_groups.get_project": self._access_groups_get_project,
            "vercel.access_groups.update_project": self._access_groups_update_project,
            "vercel.access_groups.remove_project": self._access_groups_remove_project,
            # AI Gateway
            "vercel.ai_gateway.list_budgets": self._ai_gateway_list_budgets,
            "vercel.ai_gateway.upsert_budget": self._ai_gateway_upsert_budget,
            "vercel.ai_gateway.archive_budget": self._ai_gateway_archive_budget,
            "vercel.ai_gateway.list_budget_defaults": self._ai_gateway_list_budget_defaults,
            "vercel.ai_gateway.upsert_budget_default": self._ai_gateway_upsert_budget_default,
            "vercel.ai_gateway.archive_budget_default": self._ai_gateway_archive_budget_default,
            "vercel.ai_gateway.list_byok_credentials": self._ai_gateway_list_byok_credentials,
            "vercel.ai_gateway.get_byok_credential": self._ai_gateway_get_byok_credential,
            "vercel.ai_gateway.create_byok_credential": self._ai_gateway_create_byok_credential,
            "vercel.ai_gateway.update_byok_credential": self._ai_gateway_update_byok_credential,
            "vercel.ai_gateway.delete_byok_credential": self._ai_gateway_delete_byok_credential,
            "vercel.ai_gateway.list_virtual_model_configs": self._ai_gateway_list_virtual_model_configs,
            "vercel.ai_gateway.get_virtual_model_config": self._ai_gateway_get_virtual_model_config,
            "vercel.ai_gateway.create_virtual_model_config": self._ai_gateway_create_virtual_model_config,
            "vercel.ai_gateway.update_virtual_model_config": self._ai_gateway_update_virtual_model_config,
            "vercel.ai_gateway.delete_virtual_model_config": self._ai_gateway_delete_virtual_model_config,
            "vercel.ai_gateway.list_routers": self._ai_gateway_list_routers,
            "vercel.ai_gateway.list_rules": self._ai_gateway_list_rules,
            "vercel.ai_gateway.create_rule": self._ai_gateway_create_rule,
            "vercel.ai_gateway.update_rule": self._ai_gateway_update_rule,
            "vercel.ai_gateway.delete_rule": self._ai_gateway_delete_rule,
            "vercel.ai_gateway.update_api_key_quota": self._ai_gateway_update_api_key_quota,
            # Remote Cache
            "vercel.remote_cache.get_status": self._remote_cache_get_status,
            "vercel.remote_cache.query_artifacts": self._remote_cache_query_artifacts,
            "vercel.remote_cache.record_events": self._remote_cache_record_events,
            "vercel.remote_cache.delete_all": self._remote_cache_delete_all,
            # Auth tokens
            "vercel.auth_tokens.list": self._list_auth_tokens,
            "vercel.auth_tokens.get": self._get_auth_tokens,
            "vercel.auth_tokens.delete": self._delete_auth_tokens,
            # Billing
            "vercel.billing.list_charges": self._billing_list_charges,
            "vercel.billing.list_contract_commitments": self._billing_list_contract_commitments,
            "vercel.billing.buy_credits": self._billing_buy_credits,
            # Bulk redirects
            "vercel.bulk_redirects.list": self._list_bulk_redirects,
            "vercel.bulk_redirects.stage": self._stage_bulk_redirects,
            "vercel.bulk_redirects.edit": self._edit_bulk_redirects,
            "vercel.bulk_redirects.delete": self._delete_bulk_redirects,
            "vercel.bulk_redirects.restore": self._restore_bulk_redirects,
            "vercel.bulk_redirects.list_versions": self._bulk_redirects_list_versions,
            "vercel.bulk_redirects.update_version": self._bulk_redirects_update_version,
            # Checks
            "vercel.checks.list": self._list_checks,
            "vercel.checks.get": self._get_checks,
            "vercel.checks.create": self._create_checks,
            "vercel.checks.update": self._update_checks,
            "vercel.checks.delete": self._delete_checks,
            "vercel.checks.list_runs": self._checks_list_runs,
            "vercel.checks.list_deployment_runs": self._checks_list_deployment_runs,
            "vercel.checks.get_deployment_run": self._checks_get_deployment_run,
            "vercel.checks.create_deployment_run": self._checks_create_deployment_run,
            "vercel.checks.update_deployment_run": self._checks_update_deployment_run,
            # Connect connectors
            "vercel.connectors.list": self._list_connectors,
            "vercel.connectors.get": self._get_connectors,
            "vercel.connectors.create": self._create_connectors,
            "vercel.connectors.update": self._update_connectors,
            "vercel.connectors.delete": self._delete_connectors,
            "vercel.connectors.set_trigger_destinations": self._connectors_set_trigger_destinations,
            "vercel.connectors.eject": self._eject_connectors,
            "vercel.connectors.list_projects": self._connectors_list_projects,
            "vercel.connectors.get_project": self._connectors_get_project,
            "vercel.connectors.connect_project": self._connectors_connect_project,
            "vercel.connectors.disconnect_project": self._connectors_disconnect_project,
            "vercel.connectors.list_for_project": self._connectors_list_for_project,
            # Daemons
            "vercel.daemons.list": self._list_daemons,
            "vercel.daemons.set_instances": self._daemons_set_instances,
            "vercel.daemons.restart_instance": self._daemons_restart_instance,
            # DNS records extras
            "vercel.dns_records.get": self._get_dns_records,
            "vercel.dns_records.replace": self._replace_dns_records,
            # Apex domains extras
            "vercel.apex_domains.claim": self._claim_apex_domains,
            # Domain registrar
            "vercel.registrar.search": self._search_registrar,
            "vercel.registrar.list_supported_tlds": self._registrar_list_supported_tlds,
            "vercel.registrar.get_tld": self._registrar_get_tld,
            "vercel.registrar.get_tld_price": self._registrar_get_tld_price,
            "vercel.registrar.get_availability": self._registrar_get_availability,
            "vercel.registrar.get_price": self._registrar_get_price,
            "vercel.registrar.get_bulk_price": self._registrar_get_bulk_price,
            "vercel.registrar.get_bulk_availability": self._registrar_get_bulk_availability,
            "vercel.registrar.get_contact_info_schema": self._registrar_get_contact_info_schema,
            "vercel.registrar.buy": self._buy_registrar,
            "vercel.registrar.buy_many": self._registrar_buy_many,
            "vercel.registrar.transfer_in": self._registrar_transfer_in,
            "vercel.registrar.get_transfer": self._registrar_get_transfer,
            "vercel.registrar.renew": self._renew_registrar,
            "vercel.registrar.update_auto_renew": self._registrar_update_auto_renew,
            "vercel.registrar.update_nameservers": self._registrar_update_nameservers,
            "vercel.registrar.get_contact_verification": self._registrar_get_contact_verification,
            "vercel.registrar.get_order": self._registrar_get_order,
            # Feature flags
            "vercel.feature_flags.list": self._list_feature_flags,
            "vercel.feature_flags.list_team": self._feature_flags_list_team,
            "vercel.feature_flags.get": self._get_feature_flags,
            "vercel.feature_flags.create": self._create_feature_flags,
            "vercel.feature_flags.update": self._update_feature_flags,
            "vercel.feature_flags.delete": self._delete_feature_flags,
            "vercel.feature_flags.list_versions": self._feature_flags_list_versions,
            "vercel.feature_flags.get_settings": self._feature_flags_get_settings,
            "vercel.feature_flags.update_settings": self._feature_flags_update_settings,
            "vercel.feature_flags.list_team_settings": self._feature_flags_list_team_settings,
            "vercel.feature_flags.list_labels": self._feature_flags_list_labels,
            "vercel.feature_flags.list_label_counts": self._feature_flags_list_label_counts,
            "vercel.feature_flags.lookup_labels": self._feature_flags_lookup_labels,
            "vercel.feature_flags.list_segments": self._feature_flags_list_segments,
            "vercel.feature_flags.get_segment": self._feature_flags_get_segment,
            "vercel.feature_flags.create_segment": self._feature_flags_create_segment,
            "vercel.feature_flags.update_segment": self._feature_flags_update_segment,
            "vercel.feature_flags.delete_segment": self._feature_flags_delete_segment,
            "vercel.feature_flags.get_deployment_flags": self._feature_flags_get_deployment_flags,
            "vercel.feature_flags.list_sdk_keys": self._feature_flags_list_sdk_keys,
            "vercel.feature_flags.delete_sdk_key": self._feature_flags_delete_sdk_key,
            # Edge Config
            "vercel.edge_configs.list": self._list_edge_configs,
            "vercel.edge_configs.get": self._get_edge_configs,
            "vercel.edge_configs.create": self._create_edge_configs,
            "vercel.edge_configs.update": self._update_edge_configs,
            "vercel.edge_configs.delete": self._delete_edge_configs,
            "vercel.edge_configs.list_items": self._edge_configs_list_items,
            "vercel.edge_configs.get_item": self._edge_configs_get_item,
            "vercel.edge_configs.update_items": self._edge_configs_update_items,
            "vercel.edge_configs.get_schema": self._edge_configs_get_schema,
            "vercel.edge_configs.update_schema": self._edge_configs_update_schema,
            "vercel.edge_configs.delete_schema": self._edge_configs_delete_schema,
            "vercel.edge_configs.list_tokens": self._edge_configs_list_tokens,
            "vercel.edge_configs.get_token": self._edge_configs_get_token,
            "vercel.edge_configs.delete_tokens": self._edge_configs_delete_tokens,
            "vercel.edge_configs.list_backups": self._edge_configs_list_backups,
            "vercel.edge_configs.get_backup": self._edge_configs_get_backup,
            "vercel.edge_configs.restore_backup": self._edge_configs_restore_backup,
            # Integrations
            "vercel.integrations.list_configurations": self._list_configurations_integrations,
            "vercel.integrations.get_configuration": self._integrations_get_configuration,
            "vercel.integrations.delete_configuration": self._integrations_delete_configuration,
            "vercel.integrations.list_configuration_products": self._integrations_list_configuration_products,
            "vercel.integrations.list_billing_plans": self._integrations_list_billing_plans,
            "vercel.integrations.list_git_namespaces": self._integrations_list_git_namespaces,
            "vercel.integrations.search_repos": self._integrations_search_repos,
            "vercel.integrations.connect_resource": self._integrations_connect_resource,
            "vercel.integrations.create_store": self._integrations_create_store,
            # KMS
            "vercel.kms.list_issuers": self._kms_list_issuers,
            "vercel.kms.get_issuer": self._kms_get_issuer,
            "vercel.kms.create_issuer": self._kms_create_issuer,
            "vercel.kms.update_issuer": self._kms_update_issuer,
            "vercel.kms.delete_issuer": self._kms_delete_issuer,
            "vercel.kms.create_signing_key": self._kms_create_signing_key,
            "vercel.kms.activate_signing_key": self._kms_activate_signing_key,
            "vercel.kms.revoke_signing_key": self._kms_revoke_signing_key,
            "vercel.kms.create_policy": self._kms_create_policy,
            "vercel.kms.update_policy": self._kms_update_policy,
            "vercel.kms.delete_policy": self._kms_delete_policy,
            "vercel.kms.sign_message": self._kms_sign_message,
            # Microfrontends
            "vercel.microfrontends.list_groups": self._microfrontends_list_groups,
            "vercel.microfrontends.list_group_projects": self._microfrontends_list_group_projects,
            "vercel.microfrontends.get_deployment_config": self._microfrontends_get_deployment_config,
            "vercel.microfrontends.get_project_config": self._microfrontends_get_project_config,
            "vercel.microfrontends.create_group": self._microfrontends_create_group,
            "vercel.microfrontends.update_group": self._microfrontends_update_group,
            "vercel.microfrontends.delete_group": self._microfrontends_delete_group,
            "vercel.microfrontends.update_project": self._microfrontends_update_project,
            # Networking
            "vercel.networking.list_networks": self._networking_list_networks,
            "vercel.networking.get_network": self._networking_get_network,
            "vercel.networking.create_network": self._networking_create_network,
            "vercel.networking.update_network": self._networking_update_network,
            "vercel.networking.delete_network": self._networking_delete_network,
            "vercel.networking.list_privatelink_endpoints": self._networking_list_privatelink_endpoints,
            "vercel.networking.get_privatelink_endpoint": self._networking_get_privatelink_endpoint,
            "vercel.networking.create_privatelink_endpoint": self._networking_create_privatelink_endpoint,
            "vercel.networking.update_privatelink_endpoint": self._networking_update_privatelink_endpoint,
            "vercel.networking.delete_privatelink_endpoint": self._networking_delete_privatelink_endpoint,
            "vercel.networking.update_static_ips": self._networking_update_static_ips,
            # Observability
            "vercel.observability.get_schema": self._observability_get_schema,
            "vercel.observability.get_metric_schema": self._observability_get_metric_schema,
            "vercel.observability.query": self._query_observability,
            "vercel.observability.list_disabled_projects": self._observability_list_disabled_projects,
            "vercel.observability.set_project_disabled": self._observability_set_project_disabled,
            # Organizations
            "vercel.organizations.list": self._list_organizations,
            "vercel.organizations.get": self._get_organizations,
            "vercel.organizations.create": self._create_organizations,
            "vercel.organizations.update": self._update_organizations,
            "vercel.organizations.list_teams": self._organizations_list_teams,
            "vercel.organizations.add_team": self._organizations_add_team,
            "vercel.organizations.remove_team": self._organizations_remove_team,
            # Project routes
            "vercel.routes.list": self._list_routes,
            "vercel.routes.stage": self._stage_routes,
            "vercel.routes.add": self._add_routes,
            "vercel.routes.edit": self._edit_routes,
            "vercel.routes.delete": self._delete_routes,
            "vercel.routes.generate": self._generate_routes,
            "vercel.routes.list_versions": self._routes_list_versions,
            "vercel.routes.update_version": self._routes_update_version,
            # Projects extras
            "vercel.projects.delete_avatar": self._projects_delete_avatar,
            "vercel.projects.get_trace": self._projects_get_trace,
            # Teams extras
            "vercel.teams.update_dsync_roles": self._teams_update_dsync_roles,
            # Rolling releases
            "vercel.rolling_release.get": self._get_rolling_release,
            "vercel.rolling_release.get_billing_status": self._rolling_release_get_billing_status,
            "vercel.rolling_release.get_config": self._rolling_release_get_config,
            "vercel.rolling_release.update_config": self._rolling_release_update_config,
            "vercel.rolling_release.delete_config": self._rolling_release_delete_config,
            "vercel.rolling_release.start": self._start_rolling_release,
            "vercel.rolling_release.approve_stage": self._rolling_release_approve_stage,
            "vercel.rolling_release.complete": self._complete_rolling_release,
            # Firewall
            "vercel.firewall.get_active_config": self._firewall_get_active_config,
            "vercel.firewall.get_config": self._firewall_get_config,
            "vercel.firewall.put_config": self._firewall_put_config,
            "vercel.firewall.update_config": self._firewall_update_config,
            "vercel.firewall.delete_config": self._firewall_delete_config,
            "vercel.firewall.activate_config": self._firewall_activate_config,
            "vercel.firewall.generate_rule": self._firewall_generate_rule,
            "vercel.firewall.update_attack_mode": self._firewall_update_attack_mode,
            "vercel.firewall.get_attack_status": self._firewall_get_attack_status,
            "vercel.firewall.list_bypasses": self._firewall_list_bypasses,
            "vercel.firewall.add_bypass": self._firewall_add_bypass,
            "vercel.firewall.remove_bypass": self._firewall_remove_bypass,
            "vercel.firewall.get_conditional_bypass": self._firewall_get_conditional_bypass,
            "vercel.firewall.create_conditional_bypass": self._firewall_create_conditional_bypass,
            "vercel.firewall.delete_conditional_bypass": self._firewall_delete_conditional_bypass,
            "vercel.firewall.list_events": self._firewall_list_events,
            "vercel.firewall.get_events_summary": self._firewall_get_events_summary,
            # Web Analytics and Speed Insights
            "vercel.analytics.aggregate_pageviews": self._analytics_aggregate_pageviews,
            "vercel.analytics.aggregate_events": self._analytics_aggregate_events,
            "vercel.analytics.count_pageviews": self._analytics_count_pageviews,
            "vercel.analytics.count_events": self._analytics_count_events,
            "vercel.analytics.toggle_web_analytics": self._analytics_toggle_web_analytics,
            "vercel.analytics.toggle_speed_insights": self._analytics_toggle_speed_insights,
            # Storage
            "vercel.storage.get_store": self._storage_get_store,
            "vercel.storage.create_blob_store": self._storage_create_blob_store,
            "vercel.storage.delete_blob_store": self._storage_delete_blob_store,
            # Vercel CI
            "vercel.ci.list_invocations": self._ci_list_invocations,
            "vercel.ci.list_branches": self._ci_list_branches,
            "vercel.ci.list_attempts": self._ci_list_attempts,
            "vercel.ci.get_tree": self._ci_get_tree,
            "vercel.ci.get_attempt": self._ci_get_attempt,
            "vercel.ci.retry_attempt": self._ci_retry_attempt,
            "vercel.ci.get_attempt_logs": self._ci_get_attempt_logs,
            "vercel.ci.get_task_logs": self._ci_get_task_logs,
            "vercel.ci.search_logs": self._ci_search_logs,
            "vercel.ci.list_job_definitions": self._ci_list_job_definitions,
            "vercel.ci.get_job_definition": self._ci_get_job_definition,
            "vercel.ci.list_job_runs": self._ci_list_job_runs,
            "vercel.ci.get_job_run": self._ci_get_job_run,
            "vercel.ci.get_job_run_logs": self._ci_get_job_run_logs,
            "vercel.ci.list_task_definitions": self._ci_list_task_definitions,
            "vercel.ci.list_task_runs": self._ci_list_task_runs,
            "vercel.ci.get_task_run_logs": self._ci_get_task_run_logs,
            "vercel.ci.get_repository_settings": self._ci_get_repository_settings,
            "vercel.ci.update_repository_settings": self._ci_update_repository_settings,
            "vercel.ci.create_task_analysis": self._ci_create_task_analysis,
            "vercel.ci.get_task_analysis": self._ci_get_task_analysis,
            "vercel.ci.list_task_analysis_tasks": self._ci_list_task_analysis_tasks,
            "vercel.ci.create_task_pull_request": self._ci_create_task_pull_request,
            # Sandboxes
            "vercel.sandboxes.list": self._list_sandboxes,
            "vercel.sandboxes.get": self._get_sandboxes,
            "vercel.sandboxes.delete": self._delete_sandboxes,
            "vercel.sandboxes.list_sessions": self._sandboxes_list_sessions,
            "vercel.sandboxes.get_session": self._sandboxes_get_session,
            "vercel.sandboxes.stop_session": self._sandboxes_stop_session,
            "vercel.sandboxes.extend_session_timeout": self._sandboxes_extend_session_timeout,
            "vercel.sandboxes.list_commands": self._sandboxes_list_commands,
            "vercel.sandboxes.get_command": self._sandboxes_get_command,
            "vercel.sandboxes.kill_command": self._sandboxes_kill_command,
            "vercel.sandboxes.list_snapshots": self._sandboxes_list_snapshots,
            "vercel.sandboxes.get_snapshot": self._sandboxes_get_snapshot,
            "vercel.sandboxes.delete_snapshot": self._sandboxes_delete_snapshot,
            "vercel.sandboxes.list_drives": self._sandboxes_list_drives,
            "vercel.sandboxes.get_drive": self._sandboxes_get_drive,
            "vercel.sandboxes.delete_drive": self._sandboxes_delete_drive,
            # Container registry
            "vercel.container_registry.list_repositories": self._container_registry_list_repositories,
            "vercel.container_registry.get_repository": self._container_registry_get_repository,
            "vercel.container_registry.create_repository": self._container_registry_create_repository,
            "vercel.container_registry.delete_repository": self._container_registry_delete_repository,
            "vercel.container_registry.list_images": self._container_registry_list_images,
            "vercel.container_registry.get_image": self._container_registry_get_image,
            "vercel.container_registry.delete_image": self._container_registry_delete_image,
            "vercel.container_registry.list_tags": self._container_registry_list_tags,
            "vercel.container_registry.get_tag": self._container_registry_get_tag,
            "vercel.container_registry.list_permissions": self._container_registry_list_permissions,
            "vercel.container_registry.add_permission": self._container_registry_add_permission,
            "vercel.container_registry.remove_permission": self._container_registry_remove_permission,
            "vercel.container_registry.clear_permissions": self._container_registry_clear_permissions,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _request(self, method: str, path: str, credentials: dict, **kwargs) -> dict:
        """Execute an HTTP request against the Vercel API."""
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "access_token is required")

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }

        query_params = kwargs.pop("params", {}) or {}
        team_id = credentials.get("team_id")
        if team_id:
            query_params["teamId"] = team_id

        resp = self.http.request(
            method, path, headers=headers, params=query_params, **kwargs
        )

        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # --- Identity / Verify ---

    def _get_user(self, params: dict, credentials: dict) -> dict:
        """Get the authenticated Vercel user (GET /v2/user)."""
        data = self._request("GET", "/v2/user", credentials)
        u = data.get("user", data)
        return {
            "user": {
                "id": u.get("id"),
                "email": u.get("email"),
                "name": u.get("name"),
                "username": u.get("username"),
                "avatar": u.get("avatar"),
            }
        }

    # --- Deployments ---

    def _list_deployments(self, params: dict, credentials: dict) -> dict:
        query_params = {}
        if params.get("project_id"):
            query_params["projectId"] = params["project_id"]
        if params.get("limit"):
            query_params["limit"] = params["limit"]
        if params.get("target"):
            query_params["target"] = params["target"]
        if params.get("state"):
            query_params["state"] = params["state"]

        data = self._request("GET", "/v6/deployments", credentials, params=query_params)

        deployments = data.get("deployments", [])
        return {
            "deployments": [
                {
                    "uid": d.get("uid"),
                    "name": d.get("name"),
                    "url": d.get("url"),
                    "state": d.get("state"),
                    "target": d.get("target"),
                    "created": d.get("created"),
                    "ready": d.get("ready"),
                    "source": d.get("source"),
                    "meta": d.get("meta", {}),
                }
                for d in deployments
            ],
        }

    def _get_deployment(self, params: dict, credentials: dict) -> dict:
        deployment_id = params.get("deployment_id")
        if not deployment_id:
            raise ExecutionError(BAD_REQUEST, "deployment_id is required")

        data = self._request(
            "GET", f"/v13/deployments/{_seg(deployment_id)}", credentials
        )

        return {
            "deployment": {
                "uid": data.get("id"),
                "name": data.get("name"),
                "url": data.get("url"),
                "state": data.get("readyState"),
                "target": data.get("target"),
                "created": data.get("createdAt"),
                "ready": data.get("ready"),
                "source": data.get("source"),
                "meta": data.get("meta", {}),
                "alias": data.get("alias", []),
                "regions": data.get("regions", []),
                "creator": data.get("creator", {}),
            },
        }

    def _cancel_deployment(self, params: dict, credentials: dict) -> dict:
        deployment_id = params.get("deployment_id")
        if not deployment_id:
            raise ExecutionError(BAD_REQUEST, "deployment_id is required")

        data = self._request(
            "PATCH", f"/v12/deployments/{_seg(deployment_id)}/cancel", credentials
        )

        return {
            "uid": data.get("id"),
            "state": data.get("readyState"),
        }

    # --- Projects ---

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        query_params = {}
        if params.get("limit"):
            query_params["limit"] = params["limit"]
        if params.get("search"):
            query_params["search"] = params["search"]

        data = self._request("GET", "/v9/projects", credentials, params=query_params)

        projects = data.get("projects", [])
        return {
            "projects": [
                {
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "framework": p.get("framework"),
                    "updated_at": p.get("updatedAt"),
                    "created_at": p.get("createdAt"),
                }
                for p in projects
            ],
        }

    def _get_project(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")

        data = self._request("GET", f"/v9/projects/{_seg(project_id)}", credentials)

        return {
            "project": {
                "id": data.get("id"),
                "name": data.get("name"),
                "framework": data.get("framework"),
                "node_version": data.get("nodeVersion"),
                "build_command": data.get("buildCommand"),
                "output_directory": data.get("outputDirectory"),
                "root_directory": data.get("rootDirectory"),
                "updated_at": data.get("updatedAt"),
                "created_at": data.get("createdAt"),
                "link": data.get("link", {}),
            },
        }

    def _create_project(self, params: dict, credentials: dict) -> dict:
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")

        body = {"name": name}
        if params.get("framework"):
            body["framework"] = params["framework"]
        if params.get("build_command"):
            body["buildCommand"] = params["build_command"]
        if params.get("output_directory"):
            body["outputDirectory"] = params["output_directory"]
        if params.get("root_directory"):
            body["rootDirectory"] = params["root_directory"]
        if params.get("git_repository"):
            body["gitRepository"] = params["git_repository"]

        data = self._request("POST", "/v10/projects", credentials, json=body)

        return {
            "project": {
                "id": data.get("id"),
                "name": data.get("name"),
                "framework": data.get("framework"),
            },
        }

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")

        self._request("DELETE", f"/v9/projects/{_seg(project_id)}", credentials)

        return {"deleted": True, "project_id": project_id}

    # --- Domains ---

    def _list_domains(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")

        query = {}
        if params.get("limit"):
            query["limit"] = params["limit"]
        if params.get("since"):
            query["since"] = params["since"]
        if params.get("until"):
            query["until"] = params["until"]

        data = self._request(
            "GET", f"/v9/projects/{_seg(project_id)}/domains", credentials, params=query
        )

        domains = data.get("domains", [])
        return {
            "domains": [
                {
                    "name": d.get("name"),
                    "redirect": d.get("redirect"),
                    "redirect_status_code": d.get("redirectStatusCode"),
                    "git_branch": d.get("gitBranch"),
                    "created_at": d.get("createdAt"),
                    "updated_at": d.get("updatedAt"),
                }
                for d in domains
            ],
            "pagination": data.get("pagination"),
        }

    def _add_domain(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        domain = params.get("domain")
        if not domain:
            raise ExecutionError(BAD_REQUEST, "domain is required")

        body = {"name": domain}
        if params.get("git_branch"):
            body["gitBranch"] = params["git_branch"]
        if params.get("redirect"):
            body["redirect"] = params["redirect"]
        if params.get("redirect_status_code"):
            body["redirectStatusCode"] = params["redirect_status_code"]

        data = self._request(
            "POST", f"/v10/projects/{_seg(project_id)}/domains", credentials, json=body
        )

        return {
            "domain": {
                "name": data.get("name"),
                "created_at": data.get("createdAt"),
                "updated_at": data.get("updatedAt"),
            },
        }

    def _remove_domain(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        domain = params.get("domain")
        if not domain:
            raise ExecutionError(BAD_REQUEST, "domain is required")

        self._request(
            "DELETE",
            f"/v9/projects/{_seg(project_id)}/domains/{_seg(domain)}",
            credentials,
        )

        return {"deleted": True, "domain": domain}

    # --- Environment Variables ---

    def _list_envvars(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")

        data = self._request("GET", f"/v9/projects/{_seg(project_id)}/env", credentials)

        envs = data.get("envs", [])
        return {
            "envvars": [
                {
                    "id": e.get("id"),
                    "key": e.get("key"),
                    "value": e.get("value"),
                    "target": e.get("target", []),
                    "type": e.get("type"),
                    "created_at": e.get("createdAt"),
                    "updated_at": e.get("updatedAt"),
                }
                for e in envs
            ],
        }

    def _create_envvar(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        key = params.get("key")
        if not key:
            raise ExecutionError(BAD_REQUEST, "key is required")
        value = params.get("value")
        if value is None:
            raise ExecutionError(BAD_REQUEST, "value is required")

        body = {
            "key": key,
            "value": value,
            "target": params.get("target", ["production", "preview", "development"]),
            "type": params.get("type", "encrypted"),
        }
        body.update(
            _pick(
                params,
                {
                    "git_branch": "gitBranch",
                    "comment": "comment",
                    "custom_environment_ids": "customEnvironmentIds",
                },
            )
        )
        query = {"upsert": "true"} if params.get("upsert") else {}

        data = self._request(
            "POST",
            f"/v10/projects/{_seg(project_id)}/env",
            credentials,
            params=query,
            json=body,
        )
        created = data.get("created")
        if isinstance(created, list):
            data = created[0] if created else {}
        elif isinstance(created, dict):
            data = created

        return {
            "envvar": {
                "id": data.get("id"),
                "key": data.get("key"),
                "target": data.get("target", []),
                "type": data.get("type"),
            },
        }

    def _delete_envvar(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        envvar_id = params.get("envvar_id")
        if not envvar_id:
            raise ExecutionError(BAD_REQUEST, "envvar_id is required")

        self._request(
            "DELETE",
            f"/v9/projects/{_seg(project_id)}/env/{_seg(envvar_id)}",
            credentials,
        )

        return {"deleted": True, "envvar_id": envvar_id}

    # --- Teams ---

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("limit"):
            query["limit"] = params["limit"]
        if params.get("since"):
            query["since"] = params["since"]
        if params.get("until"):
            query["until"] = params["until"]
        data = self._request("GET", "/v2/teams", credentials, params=query)
        teams = data.get("teams", [])
        return {
            "teams": [
                {
                    "id": t.get("id"),
                    "slug": t.get("slug"),
                    "name": t.get("name"),
                    "created_at": t.get("createdAt"),
                }
                for t in teams
            ],
            "pagination": data.get("pagination"),
        }

    def _get_team(self, params: dict, credentials: dict) -> dict:
        team_id = params.get("team_id")
        if not team_id:
            raise ExecutionError(BAD_REQUEST, "team_id is required")
        data = self._request("GET", f"/v2/teams/{_seg(team_id)}", credentials)
        return {
            "team": {
                "id": data.get("id"),
                "slug": data.get("slug"),
                "name": data.get("name"),
                "created_at": data.get("createdAt"),
            }
        }

    # --- Deployments extras ---

    def _delete_deployment(self, params: dict, credentials: dict) -> dict:
        deployment_id = params.get("deployment_id")
        if not deployment_id:
            raise ExecutionError(BAD_REQUEST, "deployment_id is required")
        self._request("DELETE", f"/v13/deployments/{_seg(deployment_id)}", credentials)
        return {"deleted": True, "deployment_id": deployment_id}

    def _get_deployment_events(self, params: dict, credentials: dict) -> dict:
        deployment_id = params.get("deployment_id")
        if not deployment_id:
            raise ExecutionError(BAD_REQUEST, "deployment_id is required")

        query = {}
        if params.get("follow") is not None:
            query["follow"] = "1" if params["follow"] else "0"
        if params.get("since"):
            query["since"] = params["since"]
        if params.get("until"):
            query["until"] = params["until"]
        if params.get("types"):
            query["types"] = ",".join(params["types"])

        data = self._request(
            "GET",
            f"/v3/deployments/{_seg(deployment_id)}/events",
            credentials,
            params=query,
        )
        # /events returns an array of event objects
        events = data if isinstance(data, list) else data.get("events", [])
        return {
            "events": [
                {
                    "type": e.get("type"),
                    "created": e.get("created"),
                    "payload": e.get("payload"),
                }
                for e in events
            ]
        }

    # --- Projects extras ---

    def _update_project(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        patch = params.get("patch")
        if not isinstance(patch, dict):
            raise ExecutionError(BAD_REQUEST, "patch (object) is required")

        data = self._request(
            "PATCH", f"/v9/projects/{_seg(project_id)}", credentials, json=patch
        )
        return {
            "project": {
                "id": data.get("id"),
                "name": data.get("name"),
                "framework": data.get("framework"),
                "updated_at": data.get("updatedAt"),
            }
        }

    def _pause_project(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        self._request("POST", f"/v1/projects/{_seg(project_id)}/pause", credentials)
        return {"paused": True, "project_id": project_id}

    def _unpause_project(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        self._request("POST", f"/v1/projects/{_seg(project_id)}/unpause", credentials)
        return {"paused": False, "project_id": project_id}

    # --- Domains extras ---

    def _verify_domain(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        domain = params.get("domain")
        if not domain:
            raise ExecutionError(BAD_REQUEST, "domain is required")

        data = self._request(
            "POST",
            f"/v9/projects/{_seg(project_id)}/domains/{_seg(domain)}/verify",
            credentials,
        )
        return {
            "domain": {
                "name": data.get("name"),
                "verified": data.get("verified"),
                "verification": data.get("verification", []),
            }
        }

    # --- EnvVars extras ---

    def _update_envvar(self, params: dict, credentials: dict) -> dict:
        project_id = params.get("project_id")
        envvar_id = params.get("envvar_id")
        if not project_id:
            raise ExecutionError(BAD_REQUEST, "project_id is required")
        if not envvar_id:
            raise ExecutionError(BAD_REQUEST, "envvar_id is required")

        body = {}
        if params.get("value") is not None:
            body["value"] = params["value"]
        if params.get("target"):
            body["target"] = params["target"]
        if params.get("type"):
            body["type"] = params["type"]

        data = self._request(
            "PATCH",
            f"/v9/projects/{_seg(project_id)}/env/{_seg(envvar_id)}",
            credentials,
            json=body,
        )
        return {
            "envvar": {
                "id": data.get("id"),
                "key": data.get("key"),
                "target": data.get("target", []),
                "type": data.get("type"),
                "updated_at": data.get("updatedAt"),
            }
        }

    # --- Aliases ---

    def _list_aliases(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("project_id"):
            query["projectId"] = params["project_id"]
        if params.get("limit"):
            query["limit"] = params["limit"]
        query.update(_pick(params, {"since": "since", "until": "until"}))
        data = self._request("GET", "/v4/aliases", credentials, params=query)
        aliases = data.get("aliases", [])
        return {
            "aliases": [
                {
                    "uid": a.get("uid"),
                    "alias": a.get("alias"),
                    "deployment_id": a.get("deploymentId"),
                    "project_id": a.get("projectId"),
                    "created_at": a.get("created"),
                    "updated_at": a.get("updatedAt"),
                }
                for a in aliases
            ],
            "pagination": data.get("pagination"),
        }

    def _assign_alias(self, params: dict, credentials: dict) -> dict:
        alias = params.get("alias")
        deployment_id = params.get("deployment_id")
        if not alias:
            raise ExecutionError(BAD_REQUEST, "alias is required")
        if not deployment_id:
            raise ExecutionError(BAD_REQUEST, "deployment_id is required")

        body = {"alias": alias}
        data = self._request(
            "POST",
            f"/v2/deployments/{_seg(deployment_id)}/aliases",
            credentials,
            json=body,
        )
        return {
            "alias": {
                "uid": data.get("uid"),
                "alias": data.get("alias"),
                "deployment_id": deployment_id,
            }
        }

    def _delete_alias(self, params: dict, credentials: dict) -> dict:
        alias_id = params.get("alias_id")
        if not alias_id:
            raise ExecutionError(BAD_REQUEST, "alias_id is required")
        self._request("DELETE", f"/v2/aliases/{_seg(alias_id)}", credentials)
        return {"deleted": True, "alias_id": alias_id}

    # --- Log drains ---

    def _list_log_drains(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("project_id"):
            query["projectId"] = params["project_id"]
        data = self._request(
            "GET", "/v1/integrations/log-drains", credentials, params=query
        )
        drains = data if isinstance(data, list) else data.get("drains", [])
        return {
            "log_drains": [
                {
                    "id": d.get("id"),
                    "name": d.get("name"),
                    "type": d.get("type"),
                    "url": d.get("url"),
                    "created_at": d.get("createdAt"),
                }
                for d in drains
            ]
        }

    # --- Deployments: create, files, aliases ---

    def _create_deployment(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        if params.get("git_source") and params.get("files"):
            raise ExecutionError(BAD_REQUEST, "git_source and files cannot be combined")
        body = _pick(
            params,
            {
                "name": "name",
                "project": "project",
                "target": "target",
                "git_source": "gitSource",
                "files": "files",
                "deployment_id": "deploymentId",
                "with_latest_commit": "withLatestCommit",
                "meta": "meta",
                "project_settings": "projectSettings",
                "custom_environment": "customEnvironmentSlugOrId",
            },
        )
        query = {}
        if params.get("force_new"):
            query["forceNew"] = "1"
        if params.get("skip_auto_detection_confirmation"):
            query["skipAutoDetectionConfirmation"] = "1"
        data = self._request(
            "POST", "/v13/deployments", credentials, params=query, json=body
        )
        return {"deployment": _shape_deployment(data)}

    def _list_deployment_files(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id")
        data = self._request(
            "GET",
            f"/v6/deployments/{_seg(params['deployment_id'])}/files",
            credentials,
        )
        files = data if isinstance(data, list) else data.get("files", [])
        return {"files": [_shape_file_node(f) for f in files]}

    def _get_deployment_file(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id", "file_id")
        query = _pick(params, {"path": "path"})
        data = self._request(
            "GET",
            f"/v8/deployments/{_seg(params['deployment_id'])}/files/"
            f"{_seg(params['file_id'])}",
            credentials,
            params=query,
        )
        return {
            "file_id": params["file_id"],
            "data": data.get("data"),
            "encoding": data.get("encoding", "base64"),
        }

    def _list_deployment_aliases(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id")
        data = self._request(
            "GET",
            f"/v2/deployments/{_seg(params['deployment_id'])}/aliases",
            credentials,
        )
        return {"aliases": [_shape_alias(a) for a in data.get("aliases", [])]}

    def _get_alias(self, params: dict, credentials: dict) -> dict:
        _require(params, "alias")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET",
            f"/v4/aliases/{_seg(params['alias'])}",
            credentials,
            params=query,
        )
        return {"alias": _shape_alias(data)}

    # --- Projects: promote, rollback, transfer ---

    def _promote_deployment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "deployment_id")
        self._request(
            "POST",
            f"/v10/projects/{_seg(params['project_id'])}/promote/"
            f"{_seg(params['deployment_id'])}",
            credentials,
        )
        return {
            "promoted": True,
            "project_id": params["project_id"],
            "deployment_id": params["deployment_id"],
        }

    def _list_promote_aliases(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"limit": "limit", "since": "since", "until": "until"})
        if params.get("failed_only") is not None:
            query["failedOnly"] = _flag(params["failed_only"])
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/promote/aliases",
            credentials,
            params=query,
        )
        return {
            "aliases": [
                {
                    "alias": a.get("alias"),
                    "status": a.get("status"),
                    "id": a.get("id"),
                }
                for a in data.get("aliases", [])
            ],
            "pagination": data.get("pagination"),
        }

    def _rollback_deployment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "deployment_id")
        query = _pick(params, {"description": "description"})
        self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/rollback/"
            f"{_seg(params['deployment_id'])}",
            credentials,
            params=query,
        )
        return {
            "rolled_back": True,
            "project_id": params["project_id"],
            "deployment_id": params["deployment_id"],
        }

    def _update_rollback_description(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "deployment_id", "description")
        self._request(
            "PATCH",
            f"/v1/projects/{_seg(params['project_id'])}/rollback/"
            f"{_seg(params['deployment_id'])}/update-description",
            credentials,
            json={"description": params["description"]},
        )
        return {
            "updated": True,
            "project_id": params["project_id"],
            "deployment_id": params["deployment_id"],
        }

    def _create_transfer_request(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        body = _pick(
            params, {"callback_url": "callbackUrl", "callback_secret": "callbackSecret"}
        )
        data = self._request(
            "POST",
            f"/projects/{_seg(params['project_id'])}/transfer-request",
            credentials,
            json=body,
        )
        return {"code": data.get("code"), "project_id": params["project_id"]}

    def _accept_transfer_request(self, params: dict, credentials: dict) -> dict:
        _require(params, "code")
        body = _pick(
            params,
            {
                "new_project_name": "newProjectName",
                "paid_features": "paidFeatures",
                "accepted_policies": "acceptedPolicies",
            },
        )
        data = self._request(
            "PUT",
            f"/projects/transfer-request/{_seg(params['code'])}",
            credentials,
            json=body,
        )
        return {
            "project_name": data.get("projectName"),
            "transferred_store_ids": data.get("transferredStoreIds", []),
            "resource_transfer_errors": data.get("resourceTransferErrors", []),
        }

    # --- Project domains extras ---

    def _get_project_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "domain")
        data = self._request(
            "GET",
            f"/v9/projects/{_seg(params['project_id'])}/domains/"
            f"{_seg(params['domain'])}",
            credentials,
        )
        return {"domain": _shape_project_domain(data)}

    def _update_project_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "domain")
        body = _pick(
            params,
            {
                "git_branch": "gitBranch",
                "redirect": "redirect",
                "redirect_status_code": "redirectStatusCode",
            },
        )
        data = self._request(
            "PATCH",
            f"/v9/projects/{_seg(params['project_id'])}/domains/"
            f"{_seg(params['domain'])}",
            credentials,
            json=body,
        )
        return {"domain": _shape_project_domain(data)}

    def _move_project_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "domain", "target_project_id")
        body = {"projectId": params["target_project_id"]}
        body.update(
            _pick(
                params,
                {
                    "git_branch": "gitBranch",
                    "redirect": "redirect",
                    "redirect_status_code": "redirectStatusCode",
                },
            )
        )
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/domains/"
            f"{_seg(params['domain'])}/move",
            credentials,
            json=body,
        )
        return {"domain": _shape_project_domain(data)}

    # --- Environment variables extras ---

    def _get_envvar(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "envvar_id")
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/env/"
            f"{_seg(params['envvar_id'])}",
            credentials,
        )
        return {"envvar": _shape_envvar(data)}

    def _batch_delete_envvars(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "envvar_ids")
        data = self._request(
            "DELETE",
            f"/v1/projects/{_seg(params['project_id'])}/env",
            credentials,
            json={"ids": params["envvar_ids"]},
        )
        return {"deleted": data.get("deleted", 0), "ids": data.get("ids", [])}

    # --- Project members ---

    def _list_project_members(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {"limit": "limit", "since": "since", "until": "until", "search": "search"},
        )
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/members",
            credentials,
            params=query,
        )
        return {
            "members": [_shape_member(m) for m in data.get("members", [])],
            "pagination": data.get("pagination"),
        }

    def _add_project_member(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "role")
        body = _pick(
            params,
            {"uid": "uid", "username": "username", "email": "email", "role": "role"},
        )
        if len([k for k in ("uid", "username", "email") if k in body]) != 1:
            raise ExecutionError(
                BAD_REQUEST, "exactly one of uid, username or email is required"
            )
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/members",
            credentials,
            json=body,
        )
        return {"project_id": data.get("id", params["project_id"]), "added": True}

    def _remove_project_member(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "uid")
        self._request(
            "DELETE",
            f"/v1/projects/{_seg(params['project_id'])}/members/{_seg(params['uid'])}",
            credentials,
        )
        return {"removed": True, "uid": params["uid"]}

    # --- Custom environments ---

    def _list_custom_environments(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"git_branch": "gitBranch"})
        data = self._request(
            "GET",
            f"/v9/projects/{_seg(params['project_id'])}/custom-environments",
            credentials,
            params=query,
        )
        return {
            "environments": [_shape_custom_env(e) for e in data.get("environments", [])]
        }

    def _get_custom_environment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "environment")
        data = self._request(
            "GET",
            f"/v9/projects/{_seg(params['project_id'])}/custom-environments/"
            f"{_seg(params['environment'])}",
            credentials,
        )
        return {"environment": _shape_custom_env(data)}

    def _create_custom_environment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "slug")
        body = _pick(
            params,
            {
                "slug": "slug",
                "description": "description",
                "branch_matcher": "branchMatcher",
                "copy_env_vars_from": "copyEnvVarsFrom",
            },
        )
        data = self._request(
            "POST",
            f"/v9/projects/{_seg(params['project_id'])}/custom-environments",
            credentials,
            json=body,
        )
        return {"environment": _shape_custom_env(data)}

    def _update_custom_environment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "environment")
        body = _pick(
            params,
            {
                "slug": "slug",
                "description": "description",
                "branch_matcher": "branchMatcher",
            },
        )
        data = self._request(
            "PATCH",
            f"/v9/projects/{_seg(params['project_id'])}/custom-environments/"
            f"{_seg(params['environment'])}",
            credentials,
            json=body,
        )
        return {"environment": _shape_custom_env(data)}

    def _delete_custom_environment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "environment")
        body = {}
        if params.get("delete_unassigned_env_vars") is not None:
            body["deleteUnassignedEnvironmentVariables"] = params[
                "delete_unassigned_env_vars"
            ]
        self._request(
            "DELETE",
            f"/v9/projects/{_seg(params['project_id'])}/custom-environments/"
            f"{_seg(params['environment'])}",
            credentials,
            json=body,
        )
        return {"deleted": True, "environment": params["environment"]}

    # --- Shared environment variables ---

    def _list_shared_envvars(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, {"search": "search", "project_id": "projectId"})
        if params.get("ids"):
            query["ids"] = ",".join(params["ids"])
        data = self._request("GET", "/v1/env", credentials, params=query)
        return {
            "envvars": [_shape_shared_envvar(e) for e in data.get("data", [])],
            "pagination": data.get("pagination"),
        }

    def _get_shared_envvar(self, params: dict, credentials: dict) -> dict:
        _require(params, "envvar_id")
        data = self._request("GET", f"/v1/env/{_seg(params['envvar_id'])}", credentials)
        return {"envvar": _shape_shared_envvar(data)}

    def _create_shared_envvar(self, params: dict, credentials: dict) -> dict:
        _require(params, "key", "value", "target")
        body = {
            "evs": [{"key": params["key"], "value": params["value"]}],
            "target": params["target"],
        }
        if params.get("comment"):
            body["evs"][0]["comment"] = params["comment"]
        body.update(_pick(params, {"type": "type", "project_ids": "projectId"}))
        data = self._request("POST", "/v1/env", credentials, json=body)
        return {
            "created": [_shape_shared_envvar(e) for e in data.get("created", [])],
            "failed": data.get("failed", []),
        }

    def _update_shared_envvar(self, params: dict, credentials: dict) -> dict:
        _require(params, "envvar_id")
        update = _pick(
            params,
            {
                "key": "key",
                "value": "value",
                "type": "type",
                "target": "target",
                "project_ids": "projectId",
                "comment": "comment",
            },
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            "/v1/env",
            credentials,
            json={"updates": {params["envvar_id"]: update}},
        )
        return {
            "updated": [_shape_shared_envvar(e) for e in data.get("updated", [])],
            "failed": data.get("failed", []),
        }

    def _delete_shared_envvars(self, params: dict, credentials: dict) -> dict:
        _require(params, "envvar_ids")
        data = self._request(
            "DELETE", "/v1/env", credentials, json={"ids": params["envvar_ids"]}
        )
        return {"deleted": data.get("deleted", []), "failed": data.get("failed", [])}

    def _unlink_shared_envvar(self, params: dict, credentials: dict) -> dict:
        _require(params, "envvar_id", "project_id")
        self._request(
            "PATCH",
            f"/v1/env/{_seg(params['envvar_id'])}/unlink/{_seg(params['project_id'])}",
            credentials,
        )
        return {
            "unlinked": True,
            "envvar_id": params["envvar_id"],
            "project_id": params["project_id"],
        }

    # --- Apex domains (account level) ---

    def _list_apex_domains(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, {"limit": "limit", "since": "since", "until": "until"})
        data = self._request("GET", "/v5/domains", credentials, params=query)
        return {
            "domains": [_shape_apex_domain(d) for d in data.get("domains", [])],
            "pagination": data.get("pagination"),
        }

    def _get_apex_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        data = self._request(
            "GET", f"/v5/domains/{_seg(params['domain'])}", credentials
        )
        return {"domain": _shape_apex_domain(data.get("domain", data))}

    def _get_domain_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        query = _pick(params, {"project_id": "projectIdOrName"})
        if params.get("strict") is not None:
            query["strict"] = _flag(params["strict"])
        data = self._request(
            "GET",
            f"/v6/domains/{_seg(params['domain'])}/config",
            credentials,
            params=query,
        )
        return {
            "config": {
                "configured_by": data.get("configuredBy"),
                "misconfigured": data.get("misconfigured"),
                "accepted_challenges": data.get("acceptedChallenges", []),
                "recommended_cname": data.get("recommendedCNAME", []),
                "recommended_ipv4": data.get("recommendedIPv4", []),
            }
        }

    def _add_apex_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        body = {"name": params["domain"], "method": "add"}
        body.update(_pick(params, {"cdn_enabled": "cdnEnabled", "zone": "zone"}))
        data = self._request("POST", "/v7/domains", credentials, json=body)
        return {"domain": _shape_apex_domain(data.get("domain", data))}

    def _update_apex_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        body = _pick(params, {"ech_mode": "echMode", "zone": "zone"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        body["op"] = "update"
        data = self._request(
            "PATCH", f"/v3/domains/{_seg(params['domain'])}", credentials, json=body
        )
        return {
            "domain": params["domain"],
            "ech_mode": data.get("echMode"),
            "zone": data.get("zone"),
        }

    def _move_apex_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain", "destination")
        data = self._request(
            "PATCH",
            f"/v3/domains/{_seg(params['domain'])}",
            credentials,
            json={"op": "move-out", "destination": params["destination"]},
        )
        return {"domain": params["domain"], "moved": data.get("moved", False)}

    def _delete_apex_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        data = self._request(
            "DELETE", f"/v6/domains/{_seg(params['domain'])}", credentials
        )
        return {"deleted": True, "domain": params["domain"], "uid": data.get("uid")}

    def _get_domain_verification(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        data = self._request(
            "GET", f"/v9/domains/{_seg(params['domain'])}/verification", credentials
        )
        return {
            "txt_record": data.get("txtRecord"),
            "verification_domain": data.get("verificationDomain"),
        }

    def _list_domain_project_domains(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        query = _pick(params, {"limit": "limit", "since": "since", "until": "until"})
        data = self._request(
            "GET",
            f"/v1/domains/{_seg(params['domain'])}/project-domains",
            credentials,
            params=query,
        )
        return {
            "project_domains": [
                _shape_project_domain(d) for d in data.get("projectDomains", [])
            ],
            "pagination": data.get("pagination"),
        }

    # --- DNS records ---

    def _list_dns_records(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        query = _pick(params, {"limit": "limit", "since": "since", "until": "until"})
        data = self._request(
            "GET",
            f"/v5/domains/{_seg(params['domain'])}/records",
            credentials,
            params=query,
        )
        return {
            "records": [_shape_dns_record(r) for r in data.get("records", [])],
            "pagination": data.get("pagination"),
        }

    def _create_dns_record(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain", "type")
        if params.get("name") is None:
            raise ExecutionError(BAD_REQUEST, "name is required")
        body = _pick(
            params,
            {
                "name": "name",
                "type": "type",
                "value": "value",
                "ttl": "ttl",
                "mx_priority": "mxPriority",
                "srv": "srv",
                "https": "https",
                "comment": "comment",
            },
        )
        data = self._request(
            "POST",
            f"/v2/domains/{_seg(params['domain'])}/records",
            credentials,
            json=body,
        )
        return {"record_id": data.get("uid"), "domain": params["domain"]}

    def _update_dns_record(self, params: dict, credentials: dict) -> dict:
        _require(params, "record_id")
        body = _pick(
            params,
            {
                "name": "name",
                "type": "type",
                "value": "value",
                "ttl": "ttl",
                "mx_priority": "mxPriority",
                "srv": "srv",
                "https": "https",
                "comment": "comment",
            },
        )
        data = self._request(
            "PATCH",
            f"/v1/domains/records/{_seg(params['record_id'])}",
            credentials,
            json=body,
        )
        return {"record": _shape_dns_record(data)}

    def _delete_dns_record(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain", "record_id")
        self._request(
            "DELETE",
            f"/v2/domains/{_seg(params['domain'])}/records/{_seg(params['record_id'])}",
            credentials,
        )
        return {"deleted": True, "record_id": params["record_id"]}

    # --- Certificates ---

    def _list_certs(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v8/certs", credentials)
        return {
            "certs": [_shape_cert(c) for c in data.get("certs", [])],
            "pagination": data.get("pagination"),
        }

    def _get_cert(self, params: dict, credentials: dict) -> dict:
        _require(params, "cert_id")
        data = self._request("GET", f"/v8/certs/{_seg(params['cert_id'])}", credentials)
        return {"cert": _shape_cert(data)}

    def _issue_cert(self, params: dict, credentials: dict) -> dict:
        _require(params, "cns")
        data = self._request(
            "POST", "/v8/certs", credentials, json={"cns": params["cns"]}
        )
        return {"cert": _shape_cert(data)}

    def _upload_cert(self, params: dict, credentials: dict) -> dict:
        _require(params, "cert", "key", "ca")
        body = _pick(
            params,
            {
                "cert": "cert",
                "key": "key",
                "ca": "ca",
                "skip_validation": "skipValidation",
            },
        )
        data = self._request("PUT", "/v8/certs", credentials, json=body)
        return {"cert": _shape_cert(data)}

    def _delete_cert(self, params: dict, credentials: dict) -> dict:
        _require(params, "cert_id")
        self._request("DELETE", f"/v8/certs/{_seg(params['cert_id'])}", credentials)
        return {"deleted": True, "cert_id": params["cert_id"]}

    # --- Teams extras ---

    def _create_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "slug")
        body = _pick(params, {"slug": "slug", "name": "name"})
        data = self._request("POST", "/v1/teams", credentials, json=body)
        return {"team": {"id": data.get("id"), "slug": data.get("slug")}}

    def _update_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        body = _pick(
            params,
            {
                "name": "name",
                "slug": "slug",
                "description": "description",
                "email_domain": "emailDomain",
                "preview_deployment_suffix": "previewDeploymentSuffix",
                "hide_ip_addresses": "hideIpAddresses",
                "hide_ip_addresses_in_log_drains": "hideIpAddressesInLogDrains",
                "sensitive_env_var_policy": "sensitiveEnvironmentVariablePolicy",
                "enable_preview_feedback": "enablePreviewFeedback",
                "enable_production_feedback": "enableProductionFeedback",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH", f"/v2/teams/{_seg(params['team_id'])}", credentials, json=body
        )
        return {
            "team": {
                "id": data.get("id"),
                "slug": data.get("slug"),
                "name": data.get("name"),
                "description": data.get("description"),
                "updated_at": data.get("updatedAt"),
            }
        }

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        query = _pick(params, {"new_default_team_id": "newDefaultTeamId"})
        body = {}
        if params.get("reason"):
            body["reasons"] = [{"slug": "other", "description": params["reason"]}]
        data = self._request(
            "DELETE",
            f"/v1/teams/{_seg(params['team_id'])}",
            credentials,
            params=query,
            json=body,
        )
        return {"deleted": True, "team_id": data.get("id", params["team_id"])}

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        query = _pick(
            params,
            {
                "limit": "limit",
                "since": "since",
                "until": "until",
                "search": "search",
                "role": "role",
                "exclude_project_id": "excludeProject",
                "eligible_for_project_id": "eligibleMembersForProjectId",
            },
        )
        data = self._request(
            "GET",
            f"/v3/teams/{_seg(params['team_id'])}/members",
            credentials,
            params=query,
        )
        return {
            "members": [_shape_member(m) for m in data.get("members", [])],
            "pagination": data.get("pagination"),
        }

    def _invite_team_member(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "email")
        invite = _pick(params, {"email": "email", "role": "role"})
        if params.get("projects"):
            invite["projects"] = [
                {"projectId": p.get("project_id"), "role": p.get("role")}
                for p in params["projects"]
            ]
        data = self._request(
            "POST",
            f"/v2/teams/{_seg(params['team_id'])}/members",
            credentials,
            json=[invite],
        )
        return {
            "member": {
                "uid": data.get("uid"),
                "email": data.get("email"),
                "username": data.get("username"),
                "role": data.get("role"),
            }
        }

    def _update_team_member(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "uid")
        body = _pick(params, {"role": "role", "confirmed": "confirmed"})
        if params.get("projects"):
            body["projects"] = [
                {"projectId": p.get("project_id"), "role": p.get("role")}
                for p in params["projects"]
            ]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        self._request(
            "PATCH",
            f"/v1/teams/{_seg(params['team_id'])}/members/{_seg(params['uid'])}",
            credentials,
            json=body,
        )
        return {"updated": True, "uid": params["uid"]}

    def _remove_team_member(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "uid")
        query = _pick(params, {"new_default_team_id": "newDefaultTeamId"})
        self._request(
            "DELETE",
            f"/v1/teams/{_seg(params['team_id'])}/members/{_seg(params['uid'])}",
            credentials,
            params=query,
        )
        return {"removed": True, "uid": params["uid"]}

    def _request_team_access(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "origin")
        joined_from = {"origin": params["origin"]}
        joined_from.update(
            _pick(
                params,
                {"commit_id": "commitId", "repo_id": "repoId", "repo_path": "repoPath"},
            )
        )
        data = self._request(
            "POST",
            f"/v1/teams/{_seg(params['team_id'])}/request",
            credentials,
            json={"joinedFrom": joined_from},
        )
        return {"access_request": _shape_access_request(data)}

    def _get_team_access_request(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "user_id")
        data = self._request(
            "GET",
            f"/v1/teams/{_seg(params['team_id'])}/request/{_seg(params['user_id'])}",
            credentials,
        )
        return {"access_request": _shape_access_request(data)}

    def _join_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        body = _pick(params, {"invite_code": "inviteCode"})
        data = self._request(
            "POST",
            f"/v1/teams/{_seg(params['team_id'])}/members/teams/join",
            credentials,
            json=body,
        )
        return {
            "team": {
                "id": data.get("teamId"),
                "slug": data.get("slug"),
                "name": data.get("name"),
                "from": data.get("from"),
            }
        }

    def _delete_team_invite_code(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "invite_id")
        self._request(
            "DELETE",
            f"/v1/teams/{_seg(params['team_id'])}/invites/{_seg(params['invite_id'])}",
            credentials,
        )
        return {"deleted": True, "invite_id": params["invite_id"]}

    # --- Webhooks ---

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, {"project_id": "projectId"})
        data = self._request("GET", "/v1/webhooks", credentials, params=query)
        hooks = data if isinstance(data, list) else data.get("webhooks", [])
        return {"webhooks": [_shape_webhook(w) for w in hooks]}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        _require(params, "webhook_id")
        data = self._request(
            "GET", f"/v1/webhooks/{_seg(params['webhook_id'])}", credentials
        )
        return {"webhook": _shape_webhook(data)}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        _require(params, "url", "events")
        body = _pick(
            params, {"url": "url", "events": "events", "project_ids": "projectIds"}
        )
        data = self._request("POST", "/v1/webhooks", credentials, json=body)
        # secret: webhook signing secret is credential material
        return {"webhook": _shape_webhook(scrub.drop(data, ["secret"]))}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        _require(params, "webhook_id")
        self._request(
            "DELETE", f"/v1/webhooks/{_seg(params['webhook_id'])}", credentials
        )
        return {"deleted": True, "webhook_id": params["webhook_id"]}

    # --- Drains ---

    def _list_drains(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, {"project_id": "projectId"})
        if params.get("include_delivery_stats") is not None:
            query["includeDeliveryStats"] = _flag(params["include_delivery_stats"])
        data = self._request("GET", "/v1/drains", credentials, params=query)
        drains = data if isinstance(data, list) else data.get("drains", [])
        return {"drains": [_shape_drain(d) for d in drains]}

    def _get_drain(self, params: dict, credentials: dict) -> dict:
        _require(params, "drain_id")
        query = {}
        if params.get("include_delivery_stats") is not None:
            query["includeDeliveryStats"] = _flag(params["include_delivery_stats"])
        data = self._request(
            "GET",
            f"/v1/drains/{_seg(params['drain_id'])}",
            credentials,
            params=query,
        )
        return {"drain": _shape_drain(data)}

    def _create_drain(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "projects", "schemas", "delivery")
        body = _pick(
            params,
            {
                "name": "name",
                "projects": "projects",
                "project_ids": "projectIds",
                "schemas": "schemas",
                "delivery": "delivery",
                "sampling": "sampling",
                "filter": "filter",
                "source": "source",
            },
        )
        data = self._request("POST", "/v1/drains", credentials, json=body)
        return {"drain": _shape_drain(data)}

    def _update_drain(self, params: dict, credentials: dict) -> dict:
        _require(params, "drain_id")
        body = _pick(
            params,
            {
                "name": "name",
                "projects": "projects",
                "project_ids": "projectIds",
                "schemas": "schemas",
                "delivery": "delivery",
                "sampling": "sampling",
                "filter": "filter",
                "status": "status",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH", f"/v1/drains/{_seg(params['drain_id'])}", credentials, json=body
        )
        return {"drain": _shape_drain(data)}

    def _delete_drain(self, params: dict, credentials: dict) -> dict:
        _require(params, "drain_id")
        self._request("DELETE", f"/v1/drains/{_seg(params['drain_id'])}", credentials)
        return {"deleted": True, "drain_id": params["drain_id"]}

    def _test_drain(self, params: dict, credentials: dict) -> dict:
        _require(params, "schemas", "delivery")
        data = self._request(
            "POST",
            "/v1/drains/test",
            credentials,
            json={"schemas": params["schemas"], "delivery": params["delivery"]},
        )
        return {
            "status": data.get("status", "ok"),
            "endpoint": data.get("endpoint"),
            "error": data.get("error"),
        }

    # --- Events ---

    def _list_events(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "limit": "limit",
                "since": "since",
                "until": "until",
                "principal_id": "principalId",
                "entity_id": "entityId",
            },
        )
        if params.get("types"):
            query["types"] = ",".join(params["types"])
        if params.get("project_ids"):
            query["projectIds"] = ",".join(params["project_ids"])
        if params.get("with_payload") is not None:
            query["withPayload"] = _flag(params["with_payload"])
        data = self._request("GET", "/v3/events", credentials, params=query)
        return {
            "events": [
                {
                    "id": e.get("id"),
                    "type": e.get("type"),
                    "text": e.get("text"),
                    "created_at": e.get("createdAt"),
                    "principal_id": e.get("principalId"),
                    "payload": e.get("payload"),
                }
                for e in data.get("events", [])
            ]
        }

    def _list_event_types(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v1/events/types", credentials)
        return {
            "types": data.get("types", []),
            "categories": data.get("categories", []),
        }

    # --- Edge cache ---

    def _edge_cache_request(
        self, endpoint: str, params: dict, credentials: dict, body: dict
    ) -> dict:
        _require(params, "project_id")
        self._request(
            "POST",
            f"/v1/edge-cache/{endpoint}",
            credentials,
            params={"projectIdOrName": params["project_id"]},
            json=body,
        )
        return {"ok": True, "project_id": params["project_id"]}

    def _invalidate_cache_by_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "tags")
        body = _pick(params, {"tags": "tags", "target": "target"})
        return self._edge_cache_request("invalidate-by-tags", params, credentials, body)

    def _delete_cache_by_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "tags")
        body = _pick(
            params,
            {
                "tags": "tags",
                "target": "target",
                "revalidation_deadline_seconds": "revalidationDeadlineSeconds",
            },
        )
        return self._edge_cache_request(
            "dangerously-delete-by-tags", params, credentials, body
        )

    def _invalidate_cache_by_src_images(self, params: dict, credentials: dict) -> dict:
        _require(params, "src_images")
        body = {"srcImages": params["src_images"]}
        return self._edge_cache_request(
            "invalidate-by-src-images", params, credentials, body
        )

    def _delete_cache_by_src_images(self, params: dict, credentials: dict) -> dict:
        _require(params, "src_images")
        body = _pick(
            params,
            {
                "src_images": "srcImages",
                "revalidation_deadline_seconds": "revalidationDeadlineSeconds",
            },
        )
        return self._edge_cache_request(
            "dangerously-delete-by-src-images", params, credentials, body
        )

    # --- Access groups ---

    def _list_access_groups(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "search": "search",
                "members_limit": "membersLimit",
                "projects_limit": "projectsLimit",
                "limit": "limit",
                "next": "next",
            },
        )
        data = self._request("GET", "/v1/access-groups", credentials, params=query)
        items = data if isinstance(data, list) else data.get("accessGroups", [])
        return {
            "access_groups": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _get_access_groups(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id")
        data = self._request(
            "GET", f"/v1/access-groups/{_seg(params['access_group_id'])}", credentials
        )
        return {"access_group": data}

    def _create_access_groups(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        body = _pick(
            params,
            {"name": "name", "projects": "projects", "members_to_add": "membersToAdd"},
        )
        data = self._request("POST", "/v1/access-groups", credentials, json=body)
        return {"access_group": data}

    def _update_access_groups(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id")
        body = _pick(
            params,
            {
                "name": "name",
                "projects": "projects",
                "members_to_add": "membersToAdd",
                "members_to_remove": "membersToRemove",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "POST",
            f"/v1/access-groups/{_seg(params['access_group_id'])}",
            credentials,
            json=body,
        )
        return {"access_group": data}

    def _delete_access_groups(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id")
        self._request(
            "DELETE",
            f"/v1/access-groups/{_seg(params['access_group_id'])}",
            credentials,
        )
        return {"deleted": True, "access_group_id": params["access_group_id"]}

    def _access_groups_list_members(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id")
        query = _pick(params, {"limit": "limit", "next": "next", "search": "search"})
        data = self._request(
            "GET",
            f"/v1/access-groups/{_seg(params['access_group_id'])}/members",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("members", [])
        return {
            "members": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _access_groups_list_projects(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id")
        query = _pick(params, {"limit": "limit", "next": "next"})
        data = self._request(
            "GET",
            f"/v1/access-groups/{_seg(params['access_group_id'])}/projects",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("projects", [])
        return {
            "projects": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _access_groups_add_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id", "project_id", "role")
        body = _pick(params, {"project_id": "projectId", "role": "role"})
        data = self._request(
            "POST",
            f"/v1/access-groups/{_seg(params['access_group_id'])}/projects",
            credentials,
            json=body,
        )
        return {"access_group_project": data}

    def _access_groups_get_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id", "project_id")
        data = self._request(
            "GET",
            f"/v1/access-groups/{_seg(params['access_group_id'])}/projects/{_seg(params['project_id'])}",
            credentials,
        )
        return {"access_group_project": data}

    def _access_groups_update_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id", "project_id", "role")
        body = _pick(params, {"role": "role"})
        data = self._request(
            "PATCH",
            f"/v1/access-groups/{_seg(params['access_group_id'])}/projects/{_seg(params['project_id'])}",
            credentials,
            json=body,
        )
        return {"access_group_project": data}

    def _access_groups_remove_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "access_group_id", "project_id")
        self._request(
            "DELETE",
            f"/v1/access-groups/{_seg(params['access_group_id'])}/projects/{_seg(params['project_id'])}",
            credentials,
        )
        return {"removed": True, "project_id": params["project_id"]}

    # --- AI Gateway ---

    def _ai_gateway_list_budgets(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params, {"scope_type": "scopeType", "limit": "limit", "cursor": "cursor"}
        )
        if params.get("include_default_covered") is not None:
            query["includeDefaultCovered"] = _flag(params["include_default_covered"])
        data = self._request(
            "GET", "/ai-gateway/budgets/list", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("budgets", [])
        return {
            "budgets": items,
            "next_cursor": data.get("nextCursor") if isinstance(data, dict) else None,
        }

    def _ai_gateway_upsert_budget(self, params: dict, credentials: dict) -> dict:
        _require(params, "scope_type", "limit_amount")
        body = _pick(
            params,
            {
                "scope_type": "scopeType",
                "limit_amount": "limitAmount",
                "project_id": "projectId",
                "user_id": "userId",
                "refresh_period": "refreshPeriod",
                "include_byok_in_quota": "includeByokInQuota",
                "alert_thresholds": "alertThresholds",
            },
        )
        data = self._request("PUT", "/ai-gateway/budgets", credentials, json=body)
        return {"budget": data}

    def _ai_gateway_archive_budget(self, params: dict, credentials: dict) -> dict:
        _require(params, "scope_type")
        query = _pick(
            params,
            {"scope_type": "scopeType", "project_id": "projectId", "user_id": "userId"},
        )
        data = self._request("DELETE", "/ai-gateway/budgets", credentials, params=query)
        return {"budget": data}

    def _ai_gateway_list_budget_defaults(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/ai-gateway/budgets/defaults/list", credentials)
        items = data if isinstance(data, list) else data.get("defaults", [])
        return {"defaults": items}

    def _ai_gateway_upsert_budget_default(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "scope_type", "limit_amount")
        body = _pick(
            params,
            {
                "scope_type": "scopeType",
                "limit_amount": "limitAmount",
                "refresh_period": "refreshPeriod",
                "alert_thresholds": "alertThresholds",
            },
        )
        data = self._request(
            "PUT", "/ai-gateway/budgets/defaults", credentials, json=body
        )
        return {"default": data}

    def _ai_gateway_archive_budget_default(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "scope_type")
        query = _pick(params, {"scope_type": "scopeType"})
        self._request(
            "DELETE", "/ai-gateway/budgets/defaults", credentials, params=query
        )
        return {"archived": True, "scope_type": params["scope_type"]}

    def _ai_gateway_list_byok_credentials(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _pick(params, {"owner_id": "ownerId", "provider_slug": "providerSlug"})
        if params.get("include_deleted") is not None:
            query["includeDeleted"] = _flag(params["include_deleted"])
        if params.get("include_model_mappings") is not None:
            query["includeModelMappings"] = _flag(params["include_model_mappings"])
        data = self._request(
            "GET", "/ai-gateway/byok-credentials/list", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("credentials", [])
        return {"credentials": items}

    def _ai_gateway_get_byok_credential(self, params: dict, credentials: dict) -> dict:
        _require(params, "credential_id")
        query = _pick(params, {"owner_id": "ownerId"})
        data = self._request(
            "GET",
            f"/ai-gateway/byok-credentials/{_seg(params['credential_id'])}",
            credentials,
            params=query,
        )
        return {"credential": data}

    def _ai_gateway_create_byok_credential(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "provider_slug", "name", "credential")
        body = _pick(
            params,
            {
                "provider_slug": "providerSlug",
                "name": "name",
                "credential": "credential",
                "active": "active",
                "zero_data_retention": "zeroDataRetention",
                "mappings": "mappings",
            },
        )
        data = self._request(
            "POST", "/ai-gateway/byok-credentials", credentials, json=body
        )
        return {"credential": data}

    def _ai_gateway_update_byok_credential(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "credential_id")
        query = _pick(params, {"owner_id": "ownerId"})
        body = _pick(
            params,
            {
                "name": "name",
                "active": "active",
                "zero_data_retention": "zeroDataRetention",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/ai-gateway/byok-credentials/{_seg(params['credential_id'])}",
            credentials,
            params=query,
            json=body,
        )
        return {"credential": data}

    def _ai_gateway_delete_byok_credential(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "credential_id")
        query = _pick(params, {"owner_id": "ownerId"})
        self._request(
            "DELETE",
            f"/ai-gateway/byok-credentials/{_seg(params['credential_id'])}",
            credentials,
            params=query,
        )
        return {"deleted": True, "credential_id": params["credential_id"]}

    def _ai_gateway_list_virtual_model_configs(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _pick(
            params, {"owner_id": "ownerId", "limit": "limit", "cursor": "cursor"}
        )
        if params.get("include_archived") is not None:
            query["includeArchived"] = _flag(params["include_archived"])
        data = self._request(
            "GET", "/ai-gateway/virtual-model-configs/list", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("virtualModelConfigs", [])
        return {
            "virtual_model_configs": items,
            "cursor": data.get("cursor") if isinstance(data, dict) else None,
        }

    def _ai_gateway_get_virtual_model_config(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "slug")
        query = _pick(params, {"owner_id": "ownerId"})
        data = self._request(
            "GET",
            f"/ai-gateway/virtual-model-configs/{_seg(params['slug'])}",
            credentials,
            params=query,
        )
        return {"virtual_model_config": data}

    def _ai_gateway_create_virtual_model_config(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "config")
        data = self._request(
            "POST",
            "/ai-gateway/virtual-model-configs",
            credentials,
            json=params["config"],
        )
        return {"virtual_model_config": data}

    def _ai_gateway_update_virtual_model_config(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "slug", "config")
        data = self._request(
            "PATCH",
            f"/ai-gateway/virtual-model-configs/{_seg(params['slug'])}",
            credentials,
            json=params["config"],
        )
        return {"virtual_model_config": data}

    def _ai_gateway_delete_virtual_model_config(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "slug")
        query = _pick(params, {"owner_id": "ownerId"})
        self._request(
            "DELETE",
            f"/ai-gateway/virtual-model-configs/{_seg(params['slug'])}",
            credentials,
            params=query,
        )
        return {"deleted": True, "slug": params["slug"]}

    def _ai_gateway_list_routers(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v1/ai-gateway/routers", credentials)
        items = data if isinstance(data, list) else data.get("routers", [])
        return {"routers": items}

    def _ai_gateway_list_rules(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, {"limit": "limit", "cursor": "cursor"})
        if params.get("include_disabled") is not None:
            query["includeDisabled"] = _flag(params["include_disabled"])
        data = self._request("GET", "/ai-gateway/rules", credentials, params=query)
        items = data if isinstance(data, list) else data.get("rules", [])
        return {
            "rules": items,
            "next_cursor": data.get("nextCursor") if isinstance(data, dict) else None,
        }

    def _ai_gateway_create_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule")
        data = self._request(
            "POST", "/ai-gateway/rules", credentials, json=params["rule"]
        )
        return {"rule": data}

    def _ai_gateway_update_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule")
        data = self._request(
            "PATCH", "/ai-gateway/rules", credentials, json=params["rule"]
        )
        return {"rule": data}

    def _ai_gateway_delete_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule_id")
        query = _pick(params, {"rule_id": "ruleId"})
        self._request("DELETE", "/ai-gateway/rules", credentials, params=query)
        return {"deleted": True, "rule_id": params["rule_id"]}

    def _ai_gateway_update_api_key_quota(self, params: dict, credentials: dict) -> dict:
        _require(params, "api_key_id")
        body = _pick(
            params,
            {
                "limit_amount": "limitAmount",
                "include_byok_in_quota": "includeByokInQuota",
                "refresh_period": "refreshPeriod",
                "active": "active",
                "archived": "archived",
                "alert_thresholds": "alertThresholds",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/api-keys/{_seg(params['api_key_id'])}/quota",
            credentials,
            json=body,
        )
        return {"quota": data}

    # --- Remote Cache ---

    def _remote_cache_get_status(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v8/artifacts/status", credentials)
        return {"status": data}

    def _remote_cache_query_artifacts(self, params: dict, credentials: dict) -> dict:
        _require(params, "hashes")
        body = _pick(params, {"hashes": "hashes"})
        data = self._request("POST", "/v8/artifacts", credentials, json=body)
        return {"artifacts": data}

    def _remote_cache_record_events(self, params: dict, credentials: dict) -> dict:
        _require(params, "events")
        headers = {}
        if params.get("ci") is not None:
            headers["x-artifact-client-ci"] = str(params["ci"])
        if params.get("interactive") is not None:
            headers["x-artifact-client-interactive"] = str(params["interactive"])
        self._request(
            "POST",
            "/v8/artifacts/events",
            credentials,
            json=params["events"],
            headers=headers,
        )
        return {"recorded": True}

    def _remote_cache_delete_all(self, params: dict, credentials: dict) -> dict:
        data = self._request("DELETE", "/v8/artifacts", credentials)
        return {"result": data}

    # --- Auth tokens ---

    def _list_auth_tokens(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v6/user/tokens", credentials)
        items = data if isinstance(data, list) else data.get("tokens", [])
        # token: never echo token material
        return {
            "tokens": [scrub.drop(i, ["token"]) for i in items],
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _get_auth_tokens(self, params: dict, credentials: dict) -> dict:
        _require(params, "token_id")
        data = self._request(
            "GET", f"/v5/user/tokens/{_seg(params['token_id'])}", credentials
        )
        # token: never echo token material
        return {"token": scrub.drop(data.get("token"), ["token"])}

    def _delete_auth_tokens(self, params: dict, credentials: dict) -> dict:
        _require(params, "token_id")
        self._request(
            "DELETE", f"/v3/user/tokens/{_seg(params['token_id'])}", credentials
        )
        return {"deleted": True, "token_id": params["token_id"]}

    # --- Billing ---

    def _billing_list_charges(self, params: dict, credentials: dict) -> dict:
        _require(params, "from", "to")
        query = _pick(params, {"from": "from", "to": "to"})
        data = self._request("GET", "/v1/billing/charges", credentials, params=query)
        return {"charges": data}

    def _billing_list_contract_commitments(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._request("GET", "/v1/billing/contract-commitments", credentials)
        return {"commitments": data}

    def _billing_buy_credits(self, params: dict, credentials: dict) -> dict:
        _require(params, "credit_type", "amount")
        body = {
            "item": {
                "type": "credits",
                "creditType": params["credit_type"],
                "amount": params["amount"],
            }
        }
        data = self._request("POST", "/v1/billing/buy", credentials, json=body)
        return {"purchase": data}

    # --- Bulk redirects ---

    def _list_bulk_redirects(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "version_id": "versionId",
                "q": "q",
                "page": "page",
                "per_page": "per_page",
                "sort_by": "sort_by",
                "sort_order": "sort_order",
            },
        )
        data = self._request("GET", "/v1/bulk-redirects", credentials, params=query)
        items = data if isinstance(data, list) else data.get("redirects", [])
        return {
            "redirects": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _stage_bulk_redirects(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "team_id")
        body = _pick(
            params,
            {
                "project_id": "projectId",
                "team_id": "teamId",
                "redirects": "redirects",
                "overwrite": "overwrite",
                "name": "name",
            },
        )
        data = self._request("PUT", "/v1/bulk-redirects", credentials, json=body)
        return {"result": data}

    def _edit_bulk_redirects(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "redirect")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(
            params, {"redirect": "redirect", "restore": "restore", "name": "name"}
        )
        data = self._request(
            "PATCH", "/v1/bulk-redirects", credentials, params=query, json=body
        )
        return {"result": data}

    def _delete_bulk_redirects(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "redirects")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"redirects": "redirects", "name": "name"})
        data = self._request(
            "DELETE", "/v1/bulk-redirects", credentials, params=query, json=body
        )
        return {"result": data}

    def _restore_bulk_redirects(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "redirects")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"redirects": "redirects", "name": "name"})
        data = self._request(
            "POST", "/v1/bulk-redirects/restore", credentials, params=query, json=body
        )
        return {"result": data}

    def _bulk_redirects_list_versions(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET", "/v1/bulk-redirects/versions", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("versions", [])
        return {"versions": items}

    def _bulk_redirects_update_version(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "version_id", "action")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"version_id": "id", "action": "action", "name": "name"})
        data = self._request(
            "POST", "/v1/bulk-redirects/versions", credentials, params=query, json=body
        )
        return {"version": data.get("version")}

    # --- Checks ---

    def _list_checks(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"blocks": "blocks"})
        data = self._request(
            "GET",
            f"/v2/projects/{_seg(params['project_id'])}/checks",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("checks", [])
        return {"checks": items}

    def _get_checks(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "check_id")
        data = self._request(
            "GET",
            f"/v2/projects/{_seg(params['project_id'])}/checks/{_seg(params['check_id'])}",
            credentials,
        )
        return {"check": data}

    def _create_checks(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "name", "requires")
        body = _pick(
            params,
            {
                "name": "name",
                "requires": "requires",
                "blocks": "blocks",
                "targets": "targets",
                "is_rerequestable": "isRerequestable",
                "timeout": "timeout",
                "source": "source",
            },
        )
        data = self._request(
            "POST",
            f"/v2/projects/{_seg(params['project_id'])}/checks",
            credentials,
            json=body,
        )
        return {"check": data}

    def _update_checks(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "check_id")
        body = _pick(
            params,
            {
                "name": "name",
                "requires": "requires",
                "blocks": "blocks",
                "targets": "targets",
                "is_rerequestable": "isRerequestable",
                "timeout": "timeout",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v2/projects/{_seg(params['project_id'])}/checks/{_seg(params['check_id'])}",
            credentials,
            json=body,
        )
        return {"check": data}

    def _delete_checks(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "check_id")
        self._request(
            "DELETE",
            f"/v2/projects/{_seg(params['project_id'])}/checks/{_seg(params['check_id'])}",
            credentials,
        )
        return {"deleted": True, "check_id": params["check_id"]}

    def _checks_list_runs(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "check_id")
        data = self._request(
            "GET",
            f"/v2/projects/{_seg(params['project_id'])}/checks/{_seg(params['check_id'])}/runs",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("runs", [])
        return {"runs": items}

    def _checks_list_deployment_runs(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id")
        data = self._request(
            "GET",
            f"/v2/deployments/{_seg(params['deployment_id'])}/check-runs",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("runs", [])
        return {"runs": items}

    def _checks_get_deployment_run(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id", "check_run_id")
        data = self._request(
            "GET",
            f"/v2/deployments/{_seg(params['deployment_id'])}/check-runs/{_seg(params['check_run_id'])}",
            credentials,
        )
        return {"run": data}

    def _checks_create_deployment_run(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id", "check_id")
        body = _pick(params, {"check_id": "checkId"})
        data = self._request(
            "POST",
            f"/v2/deployments/{_seg(params['deployment_id'])}/check-runs",
            credentials,
            json=body,
        )
        return {"run": data}

    def _checks_update_deployment_run(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id", "check_run_id")
        body = _pick(
            params,
            {
                "status": "status",
                "conclusion": "conclusion",
                "conclusion_text": "conclusionText",
                "external_id": "externalId",
                "external_url": "externalUrl",
                "output": "output",
                "completed_at": "completedAt",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v2/deployments/{_seg(params['deployment_id'])}/check-runs/{_seg(params['check_run_id'])}",
            credentials,
            json=body,
        )
        return {"run": data}

    # --- Connect connectors ---

    def _list_connectors(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "limit": "limit",
                "cursor": "cursor",
                "project_id": "projectId",
                "search": "search",
                "type": "type",
                "service": "service",
                "sort": "sort",
            },
        )
        data = self._request("GET", "/v2/connect/connectors", credentials, params=query)
        items = data if isinstance(data, list) else data.get("connectors", [])
        return {
            "connectors": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _get_connectors(self, params: dict, credentials: dict) -> dict:
        _require(params, "connector")
        data = self._request(
            "GET", f"/v1/connect/connectors/{_seg(params['connector'])}", credentials
        )
        return {"connector": data}

    def _create_connectors(self, params: dict, credentials: dict) -> dict:
        _require(params, "data")
        body = _pick(
            params,
            {
                "data": "data",
                "type": "type",
                "service": "service",
                "connection_method": "connectionMethod",
                "params": "params",
                "uid": "uid",
                "name": "name",
                "project_id": "projectId",
                "environments": "environments",
                "triggers": "triggers",
                "events": "events",
            },
        )
        data = self._request("POST", "/v1/connect/connectors", credentials, json=body)
        return {"connector": data}

    def _update_connectors(self, params: dict, credentials: dict) -> dict:
        _require(params, "connector")
        body = _pick(
            params,
            {
                "data": "data",
                "name": "name",
                "uid": "uid",
                "triggers": "triggers",
                "events": "events",
                "mcp_events_ui_visibility": "mcpEventsUiVisibility",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v2/connect/connectors/{_seg(params['connector'])}",
            credentials,
            json=body,
        )
        return {
            "connector": data.get("connector"),
            "reconsent_needed": data.get("reconsentNeeded"),
            "reinstall_needed": data.get("reinstallNeeded"),
        }

    def _delete_connectors(self, params: dict, credentials: dict) -> dict:
        _require(params, "connector")
        self._request(
            "DELETE", f"/v1/connect/connectors/{_seg(params['connector'])}", credentials
        )
        return {"deleted": True, "connector": params["connector"]}

    def _connectors_set_trigger_destinations(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "connector", "destinations")
        body = _pick(params, {"destinations": "destinations"})
        data = self._request(
            "PATCH",
            f"/v1/connect/connectors/{_seg(params['connector'])}/trigger-destinations",
            credentials,
            json=body,
        )
        return {"connector": data}

    def _eject_connectors(self, params: dict, credentials: dict) -> dict:
        _require(params, "connector")
        data = self._request(
            "POST",
            f"/v1/connect/connectors/{_seg(params['connector'])}/managed/eject",
            credentials,
            json={},
        )
        return {"connector": data}

    def _connectors_list_projects(self, params: dict, credentials: dict) -> dict:
        _require(params, "connector")
        query = _pick(params, {"limit": "limit", "cursor": "cursor"})
        data = self._request(
            "GET",
            f"/v2/connect/connectors/{_seg(params['connector'])}/projects",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("projects", [])
        return {
            "projects": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _connectors_get_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "connector", "project_id")
        data = self._request(
            "GET",
            f"/v1/connect/connectors/{_seg(params['connector'])}/projects/{_seg(params['project_id'])}",
            credentials,
        )
        return {"connection": data}

    def _connectors_connect_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "connector", "project_id", "environments")
        body = _pick(params, {"environments": "environments"})
        data = self._request(
            "POST",
            f"/v1/connect/connectors/{_seg(params['connector'])}/projects/{_seg(params['project_id'])}",
            credentials,
            json=body,
        )
        return {"connection": data}

    def _connectors_disconnect_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "connector", "project_id")
        self._request(
            "DELETE",
            f"/v1/connect/connectors/{_seg(params['connector'])}/projects/{_seg(params['project_id'])}",
            credentials,
        )
        return {"disconnected": True, "project_id": params["project_id"]}

    def _connectors_list_for_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"limit": "limit", "cursor": "cursor"})
        data = self._request(
            "GET",
            f"/v2/connect/projects/{_seg(params['project_id'])}/connectors",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("connectors", [])
        return {
            "connectors": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    # --- Daemons ---

    def _list_daemons(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {
                "limit": "limit",
                "cursor": "cursor",
                "scope_type": "scopeType",
                "scope_value": "scopeValue",
            },
        )
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/daemons",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("daemons", [])
        return {
            "daemons": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _daemons_set_instances(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "daemon_name", "instances")
        query = _pick(params, {"target": "target"})
        data = self._request(
            "PUT",
            f"/v1/projects/{_seg(params['project_id'])}/daemons/{_seg(params['daemon_name'])}/instances",
            credentials,
            params=query,
            json=params["instances"],
        )
        return {"result": data}

    def _daemons_restart_instance(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "daemon_name", "instance_id")
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/daemons/{_seg(params['daemon_name'])}/instances/{_seg(params['instance_id'])}/restart",
            credentials,
            json={},
        )
        return {"result": data}

    # --- DNS records extras ---

    def _get_dns_records(self, params: dict, credentials: dict) -> dict:
        _require(params, "record_id")
        data = self._request(
            "GET", f"/domains/records/{_seg(params['record_id'])}", credentials
        )
        return {"record": data}

    def _replace_dns_records(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain", "records")
        body = _pick(params, {"records": "records"})
        data = self._request(
            "PUT", f"/domains/{_seg(params['domain'])}/records", credentials, json=body
        )
        return {"result": data}

    # --- Apex domains extras ---

    def _claim_apex_domains(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        data = self._request(
            "POST", f"/v9/domains/{_seg(params['domain'])}/claim", credentials, json={}
        )
        return {"domain": data.get("domain")}

    # --- Domain registrar ---

    def _search_registrar(self, params: dict, credentials: dict) -> dict:
        _require(params, "domains")
        body = _pick(params, {"domains": "domains"})
        data = self._request(
            "POST", "/v1/registrar/domains/search", credentials, json=body
        )
        items = data if isinstance(data, list) else data.get("results", [])
        return {"results": items}

    def _registrar_list_supported_tlds(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v1/registrar/tlds/supported", credentials)
        return {"tlds": data}

    def _registrar_get_tld(self, params: dict, credentials: dict) -> dict:
        _require(params, "tld")
        data = self._request(
            "GET", f"/v1/registrar/tlds/{_seg(params['tld'])}", credentials
        )
        return {"tld": data}

    def _registrar_get_tld_price(self, params: dict, credentials: dict) -> dict:
        _require(params, "tld")
        query = _pick(params, {"years": "years"})
        data = self._request(
            "GET",
            f"/v1/registrar/tlds/{_seg(params['tld'])}/price",
            credentials,
            params=query,
        )
        return {"price": data}

    def _registrar_get_availability(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        data = self._request(
            "GET",
            f"/v1/registrar/domains/{_seg(params['domain'])}/availability",
            credentials,
        )
        return {"availability": data}

    def _registrar_get_price(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        query = _pick(params, {"years": "years"})
        data = self._request(
            "GET",
            f"/v1/registrar/domains/{_seg(params['domain'])}/price",
            credentials,
            params=query,
        )
        return {"price": data}

    def _registrar_get_bulk_price(self, params: dict, credentials: dict) -> dict:
        _require(params, "domains")
        body = _pick(params, {"domains": "domains", "years": "years"})
        data = self._request(
            "POST", "/v1/registrar/domains/price", credentials, json=body
        )
        items = data if isinstance(data, list) else data.get("results", [])
        return {"results": items}

    def _registrar_get_bulk_availability(self, params: dict, credentials: dict) -> dict:
        _require(params, "domains")
        body = _pick(params, {"domains": "domains"})
        data = self._request(
            "POST", "/v1/registrar/domains/availability", credentials, json=body
        )
        items = data if isinstance(data, list) else data.get("results", [])
        return {"results": items}

    def _registrar_get_contact_info_schema(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "domain")
        data = self._request(
            "GET",
            f"/v1/registrar/domains/{_seg(params['domain'])}/contact-info/schema",
            credentials,
        )
        return {"schema": data}

    def _buy_registrar(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "domain",
            "years",
            "expected_price",
            "auto_renew",
            "contact_information",
        )
        body = _pick(
            params,
            {
                "years": "years",
                "expected_price": "expectedPrice",
                "auto_renew": "autoRenew",
                "contact_information": "contactInformation",
                "language_code": "languageCode",
            },
        )
        data = self._request(
            "POST",
            f"/v1/registrar/domains/{_seg(params['domain'])}/buy",
            credentials,
            json=body,
        )
        return {"order": data}

    def _registrar_buy_many(self, params: dict, credentials: dict) -> dict:
        _require(params, "domains", "contact_information")
        domains = []
        for item in params["domains"]:
            _require(item, "domain_name", "years", "expected_price", "auto_renew")
            domains.append(
                _pick(
                    item,
                    {
                        "domain_name": "domainName",
                        "years": "years",
                        "expected_price": "expectedPrice",
                        "auto_renew": "autoRenew",
                        "language_code": "languageCode",
                    },
                )
            )
        body = {
            "domains": domains,
            "contactInformation": params["contact_information"],
        }
        data = self._request(
            "POST", "/v1/registrar/domains/buy", credentials, json=body
        )
        return {"order": data}

    def _registrar_transfer_in(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "domain",
            "auth_code",
            "years",
            "expected_price",
            "auto_renew",
            "contact_information",
        )
        body = _pick(
            params,
            {
                "auth_code": "authCode",
                "years": "years",
                "expected_price": "expectedPrice",
                "auto_renew": "autoRenew",
                "contact_information": "contactInformation",
            },
        )
        data = self._request(
            "POST",
            f"/v1/registrar/domains/{_seg(params['domain'])}/transfer",
            credentials,
            json=body,
        )
        return {"order": data}

    def _registrar_get_transfer(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain")
        data = self._request(
            "GET",
            f"/v1/registrar/domains/{_seg(params['domain'])}/transfer",
            credentials,
        )
        return {"transfer": data}

    def _renew_registrar(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain", "years", "expected_price")
        body = _pick(
            params,
            {
                "years": "years",
                "expected_price": "expectedPrice",
                "contact_information": "contactInformation",
            },
        )
        data = self._request(
            "POST",
            f"/v1/registrar/domains/{_seg(params['domain'])}/renew",
            credentials,
            json=body,
        )
        return {"order": data}

    def _registrar_update_auto_renew(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain", "auto_renew")
        body = _pick(params, {"auto_renew": "autoRenew"})
        self._request(
            "PATCH",
            f"/v1/registrar/domains/{_seg(params['domain'])}/auto-renew",
            credentials,
            json=body,
        )
        return {"updated": True, "domain": params["domain"]}

    def _registrar_update_nameservers(self, params: dict, credentials: dict) -> dict:
        _require(params, "domain", "nameservers")
        body = _pick(params, {"nameservers": "nameservers"})
        self._request(
            "PATCH",
            f"/v1/registrar/domains/{_seg(params['domain'])}/nameservers",
            credentials,
            json=body,
        )
        return {"updated": True, "domain": params["domain"]}

    def _registrar_get_contact_verification(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "domain")
        data = self._request(
            "GET",
            f"/v1/registrar/domains/{_seg(params['domain'])}/contact-verification",
            credentials,
        )
        return {"verification": data}

    def _registrar_get_order(self, params: dict, credentials: dict) -> dict:
        _require(params, "order_id")
        data = self._request(
            "GET", f"/v1/registrar/orders/{_seg(params['order_id'])}", credentials
        )
        return {"order": data}

    # --- Feature flags ---

    def _list_feature_flags(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {
                "state": "state",
                "limit": "limit",
                "cursor": "cursor",
                "search": "search",
                "tags": "tags",
                "created_by": "createdBy",
                "maintainer_ids": "maintainerIds",
            },
        )
        if params.get("include_marketplace_flags") is not None:
            query["includeMarketplaceFlags"] = _flag(
                params["include_marketplace_flags"]
            )
        data = self._request(
            "GET",
            f"/v2/projects/{_seg(params['project_id'])}/feature-flags/flags",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("data", [])
        return {
            "flags": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _feature_flags_list_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        query = _pick(
            params,
            {
                "state": "state",
                "limit": "limit",
                "cursor": "cursor",
                "search": "search",
                "kind": "kind",
                "tags": "tags",
                "created_by": "createdBy",
                "maintainer_ids": "maintainerIds",
            },
        )
        data = self._request(
            "GET",
            f"/v2/teams/{_seg(params['team_id'])}/feature-flags/flags",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("data", [])
        return {
            "flags": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _get_feature_flags(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "flag")
        query = {}
        if params.get("with_metadata") is not None:
            query["withMetadata"] = _flag(params["with_metadata"])
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/flags/{_seg(params['flag'])}",
            credentials,
            params=query,
        )
        return {"flag": data}

    def _create_feature_flags(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "slug", "kind", "environments")
        body = _pick(
            params,
            {
                "slug": "slug",
                "kind": "kind",
                "environments": "environments",
                "variants": "variants",
                "description": "description",
                "seed": "seed",
                "maintainer_ids": "maintainerIds",
                "permanent": "permanent",
                "tags": "tags",
            },
        )
        data = self._request(
            "PUT",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/flags",
            credentials,
            json=body,
        )
        return {"flag": data}

    def _update_feature_flags(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "flag")
        query = _pick(params, {"if_match": "ifMatch"})
        body = _pick(
            params,
            {
                "environments": "environments",
                "variants": "variants",
                "description": "description",
                "state": "state",
                "message": "message",
                "seed": "seed",
                "maintainer_ids": "maintainerIds",
                "permanent": "permanent",
                "tags": "tags",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/flags/{_seg(params['flag'])}",
            credentials,
            params=query,
            json=body,
        )
        return {"flag": data}

    def _delete_feature_flags(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "flag")
        self._request(
            "DELETE",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/flags/{_seg(params['flag'])}",
            credentials,
        )
        return {"deleted": True, "flag": params["flag"]}

    def _feature_flags_list_versions(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "flag")
        query = _pick(
            params, {"limit": "limit", "cursor": "cursor", "environment": "environment"}
        )
        if params.get("with_metadata") is not None:
            query["withMetadata"] = _flag(params["with_metadata"])
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/flags/{_seg(params['flag'])}/versions",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("versions", [])
        return {
            "versions": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _feature_flags_get_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/settings",
            credentials,
        )
        return {"settings": data}

    def _feature_flags_update_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        body = _pick(
            params,
            {
                "enabled": "enabled",
                "entities": "entities",
                "environments": "environments",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/settings",
            credentials,
            json=body,
        )
        return {"settings": data}

    def _feature_flags_list_team_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "team_id")
        query = _pick(params, {"limit": "limit", "cursor": "cursor"})
        data = self._request(
            "GET",
            f"/v1/teams/{_seg(params['team_id'])}/feature-flags/settings",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("data", [])
        return {
            "settings": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _feature_flags_list_labels(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "entity_kind", "attribute_key")
        query = _pick(
            params,
            {
                "entity_kind": "entityKind",
                "attribute_key": "attributeKey",
                "search": "search",
                "limit": "limit",
                "cursor": "cursor",
            },
        )
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/labels",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("data", [])
        return {
            "labels": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _feature_flags_list_label_counts(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params, {"entity_kind": "entityKind", "limit": "limit", "cursor": "cursor"}
        )
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/labels/counts",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("data", [])
        return {
            "counts": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _feature_flags_lookup_labels(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "items")
        body = _pick(params, {"items": "items"})
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/labels/lookup",
            credentials,
            json=body,
        )
        return {"labels": data}

    def _feature_flags_list_segments(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = {}
        if params.get("with_metadata") is not None:
            query["withMetadata"] = _flag(params["with_metadata"])
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/segments",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("data", [])
        return {"segments": items}

    def _feature_flags_get_segment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "segment")
        query = {}
        if params.get("with_metadata") is not None:
            query["withMetadata"] = _flag(params["with_metadata"])
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/segments/{_seg(params['segment'])}",
            credentials,
            params=query,
        )
        return {"segment": data}

    def _feature_flags_create_segment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "slug", "label", "data", "hint")
        body = _pick(
            params,
            {
                "slug": "slug",
                "label": "label",
                "data": "data",
                "hint": "hint",
                "description": "description",
            },
        )
        data = self._request(
            "PUT",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/segments",
            credentials,
            json=body,
        )
        return {"segment": data}

    def _feature_flags_update_segment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "segment")
        body = _pick(
            params,
            {
                "label": "label",
                "data": "data",
                "operations": "operations",
                "hint": "hint",
                "description": "description",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/segments/{_seg(params['segment'])}",
            credentials,
            json=body,
        )
        return {"segment": data}

    def _feature_flags_delete_segment(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "segment")
        self._request(
            "DELETE",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/segments/{_seg(params['segment'])}",
            credentials,
        )
        return {"deleted": True, "segment": params["segment"]}

    def _feature_flags_get_deployment_flags(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "deployment_id")
        data = self._request(
            "GET",
            f"/v1/deployments/{_seg(params['deployment_id'])}/feature-flags",
            credentials,
        )
        return {"result": data}

    def _feature_flags_list_sdk_keys(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/sdk-keys",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("data", [])
        # keyValue, tokenValue: SDK key material
        return {"sdk_keys": [scrub.drop(i, ["keyValue", "tokenValue"]) for i in items]}

    def _feature_flags_delete_sdk_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "hash_key")
        self._request(
            "DELETE",
            f"/v1/projects/{_seg(params['project_id'])}/feature-flags/sdk-keys/{_seg(params['hash_key'])}",
            credentials,
        )
        return {"deleted": True, "hash_key": params["hash_key"]}

    # --- Edge Config ---

    def _list_edge_configs(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v1/global-config", credentials)
        items = data if isinstance(data, list) else []
        return {"edge_configs": items}

    def _get_edge_configs(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id")
        data = self._request(
            "GET", f"/v1/global-config/{_seg(params['edge_config_id'])}", credentials
        )
        return {"edge_config": data}

    def _create_edge_configs(self, params: dict, credentials: dict) -> dict:
        _require(params, "slug")
        body = _pick(params, {"slug": "slug", "items": "items"})
        data = self._request("POST", "/v1/global-config", credentials, json=body)
        return {"edge_config": data}

    def _update_edge_configs(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id", "slug")
        body = _pick(params, {"slug": "slug"})
        data = self._request(
            "PUT",
            f"/v1/global-config/{_seg(params['edge_config_id'])}",
            credentials,
            json=body,
        )
        return {"edge_config": data}

    def _delete_edge_configs(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id")
        self._request(
            "DELETE", f"/v1/global-config/{_seg(params['edge_config_id'])}", credentials
        )
        return {"deleted": True, "edge_config_id": params["edge_config_id"]}

    def _edge_configs_list_items(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id")
        data = self._request(
            "GET",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/items",
            credentials,
        )
        items = data if isinstance(data, list) else []
        return {"items": items}

    def _edge_configs_get_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id", "key")
        data = self._request(
            "GET",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/item/{_seg(params['key'])}",
            credentials,
        )
        return {"item": data}

    def _edge_configs_update_items(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id", "items")
        body = _pick(params, {"items": "items"})
        data = self._request(
            "PATCH",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/items",
            credentials,
            json=body,
        )
        return {"result": data}

    def _edge_configs_get_schema(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id")
        data = self._request(
            "GET",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/schema",
            credentials,
        )
        return {"schema": data}

    def _edge_configs_update_schema(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id", "definition")
        query = _pick(params, {"dry_run": "dryRun"})
        body = _pick(params, {"definition": "definition"})
        data = self._request(
            "POST",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/schema",
            credentials,
            params=query,
            json=body,
        )
        return {"schema": data}

    def _edge_configs_delete_schema(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id")
        self._request(
            "DELETE",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/schema",
            credentials,
        )
        return {"deleted": True, "edge_config_id": params["edge_config_id"]}

    def _edge_configs_list_tokens(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id")
        data = self._request(
            "GET",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/tokens",
            credentials,
        )
        items = data if isinstance(data, list) else []
        # token: Edge Config read token is credential material
        return {"tokens": [scrub.drop(i, ["token"]) for i in items]}

    def _edge_configs_get_token(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id", "token")
        data = self._request(
            "GET",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/token/{_seg(params['token'])}",
            credentials,
        )
        # token: Edge Config read token is credential material
        return {"token": scrub.drop(data, ["token"])}

    def _edge_configs_delete_tokens(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id")
        body = _pick(params, {"ids": "ids"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        self._request(
            "DELETE",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/tokens",
            credentials,
            json=body,
        )
        return {"deleted": True, "edge_config_id": params["edge_config_id"]}

    def _edge_configs_list_backups(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id")
        query = _pick(
            params, {"next": "next", "limit": "limit", "metadata": "metadata"}
        )
        data = self._request(
            "GET",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/backups",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("backups", [])
        return {
            "backups": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _edge_configs_get_backup(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id", "backup_id")
        data = self._request(
            "GET",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/backups/{_seg(params['backup_id'])}",
            credentials,
        )
        return {"backup": data}

    def _edge_configs_restore_backup(self, params: dict, credentials: dict) -> dict:
        _require(params, "edge_config_id", "backup_id")
        data = self._request(
            "POST",
            f"/v1/global-config/{_seg(params['edge_config_id'])}/backups/{_seg(params['backup_id'])}/restore",
            credentials,
            json={},
        )
        return {"result": data}

    # --- Integrations ---

    def _list_configurations_integrations(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "view")
        query = _pick(
            params,
            {
                "view": "view",
                "installation_type": "installationType",
                "integration": "integrationIdOrSlug",
            },
        )
        data = self._request(
            "GET", "/v1/integrations/configurations", credentials, params=query
        )
        items = data if isinstance(data, list) else []
        return {"configurations": items}

    def _integrations_get_configuration(self, params: dict, credentials: dict) -> dict:
        _require(params, "configuration_id")
        data = self._request(
            "GET",
            f"/v1/integrations/configuration/{_seg(params['configuration_id'])}",
            credentials,
        )
        return {"configuration": data}

    def _integrations_delete_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "configuration_id")
        self._request(
            "DELETE",
            f"/v1/integrations/configuration/{_seg(params['configuration_id'])}",
            credentials,
        )
        return {"deleted": True, "configuration_id": params["configuration_id"]}

    def _integrations_list_configuration_products(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "configuration_id")
        data = self._request(
            "GET",
            f"/v1/integrations/configuration/{_seg(params['configuration_id'])}/products",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("products", [])
        return {"products": items}

    def _integrations_list_billing_plans(self, params: dict, credentials: dict) -> dict:
        _require(params, "integration", "product")
        query = _pick(
            params,
            {"configuration_id": "integrationConfigurationId", "metadata": "metadata"},
        )
        data = self._request(
            "GET",
            f"/v1/integrations/integration/{_seg(params['integration'])}/products/{_seg(params['product'])}/plans",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("plans", [])
        return {"plans": items}

    def _integrations_list_git_namespaces(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _pick(params, {"provider": "provider", "host": "host"})
        if params.get("viewer_metadata") is not None:
            query["viewerMetadata"] = _flag(params["viewer_metadata"])
        data = self._request(
            "GET", "/v1/integrations/git-namespaces", credentials, params=query
        )
        items = data if isinstance(data, list) else []
        return {"namespaces": items}

    def _integrations_search_repos(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "query": "query",
                "namespace_id": "namespaceId",
                "provider": "provider",
                "installation_id": "installationId",
                "host": "host",
            },
        )
        data = self._request(
            "GET", "/v1/integrations/search-repo", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("repos", [])
        return {"repos": items}

    def _integrations_connect_resource(self, params: dict, credentials: dict) -> dict:
        _require(params, "configuration_id", "resource_id", "project_id")
        body = _pick(
            params,
            {
                "project_id": "projectId",
                "env_var_environments": "envVarEnvironments",
                "make_env_vars_sensitive": "makeEnvVarsSensitive",
            },
        )
        self._request(
            "POST",
            f"/v1/integrations/installations/{_seg(params['configuration_id'])}/resources/{_seg(params['resource_id'])}/connections",
            credentials,
            json=body,
        )
        return {"connected": True, "resource_id": params["resource_id"]}

    def _integrations_create_store(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "configuration_id", "product")
        body = _pick(
            params,
            {
                "name": "name",
                "configuration_id": "integrationConfigurationId",
                "product": "integrationProductIdOrSlug",
                "billing_plan_id": "billingPlanId",
                "payment_method_id": "paymentMethodId",
                "prepayment_amount_cents": "prepaymentAmountCents",
                "metadata": "metadata",
                "external_id": "externalId",
                "protocol_settings": "protocolSettings",
            },
        )
        data = self._request(
            "POST", "/v1/storage/stores/integration/direct", credentials, json=body
        )
        return {"store": data.get("store")}

    # --- KMS ---

    def _kms_list_issuers(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, {"limit": "limit", "next": "next"})
        data = self._request("GET", "/v1/kms/issuers", credentials, params=query)
        items = data if isinstance(data, list) else data.get("issuers", [])
        return {
            "issuers": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _kms_get_issuer(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id")
        data = self._request(
            "GET", f"/v1/kms/issuers/{_seg(params['issuer_id'])}", credentials
        )
        return {"issuer": data}

    def _kms_create_issuer(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        body = _pick(
            params,
            {
                "name": "name",
                "algorithm": "algorithm",
                "claims_schema": "claimsSchema",
                "policy": "policy",
                "import_key": "importKey",
                "import_key_id": "importKeyId",
            },
        )
        data = self._request("POST", "/v1/kms/issuers", credentials, json=body)
        return {"issuer": data}

    def _kms_update_issuer(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id")
        body = _pick(params, {"name": "name", "claims_schema": "claimsSchema"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/kms/issuers/{_seg(params['issuer_id'])}",
            credentials,
            json=body,
        )
        return {"issuer": data}

    def _kms_delete_issuer(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id")
        self._request(
            "DELETE", f"/v1/kms/issuers/{_seg(params['issuer_id'])}", credentials
        )
        return {"deleted": True, "issuer_id": params["issuer_id"]}

    def _kms_create_signing_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id")
        body = _pick(
            params,
            {
                "activation": "activation",
                "revoke_previous_after_hours": "revokePreviousAfterHours",
                "import_key": "importKey",
                "import_key_id": "importKeyId",
            },
        )
        data = self._request(
            "POST",
            f"/v1/kms/issuers/{_seg(params['issuer_id'])}/keys",
            credentials,
            json=body,
        )
        return {"signing_key": data}

    def _kms_activate_signing_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id", "key_id")
        body = _pick(
            params, {"revoke_previous_after_hours": "revokePreviousAfterHours"}
        )
        data = self._request(
            "POST",
            f"/v1/kms/issuers/{_seg(params['issuer_id'])}/keys/{_seg(params['key_id'])}/activate",
            credentials,
            json=body,
        )
        return {"signing_key": data}

    def _kms_revoke_signing_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id", "key_id")
        data = self._request(
            "POST",
            f"/v1/kms/issuers/{_seg(params['issuer_id'])}/keys/{_seg(params['key_id'])}/revoke",
            credentials,
            json={},
        )
        return {"issuer": data}

    def _kms_create_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id", "kind", "project_id", "environments")
        body = _pick(
            params,
            {
                "kind": "kind",
                "project_id": "projectId",
                "environments": "environments",
                "token_claims": "tokenClaims",
            },
        )
        data = self._request(
            "POST",
            f"/v1/kms/issuers/{_seg(params['issuer_id'])}/policies",
            credentials,
            json=body,
        )
        return {"policy": data}

    def _kms_update_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id", "kind", "policy_key")
        body = _pick(
            params, {"environments": "environments", "token_claims": "tokenClaims"}
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/kms/issuers/{_seg(params['issuer_id'])}/policies/{_seg(params['kind'])}/{_seg(params['policy_key'])}",
            credentials,
            json=body,
        )
        return {"policy": data}

    def _kms_delete_policy(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id", "kind", "policy_key")
        self._request(
            "DELETE",
            f"/v1/kms/issuers/{_seg(params['issuer_id'])}/policies/{_seg(params['kind'])}/{_seg(params['policy_key'])}",
            credentials,
        )
        return {"deleted": True, "policy_key": params["policy_key"]}

    def _kms_sign_message(self, params: dict, credentials: dict) -> dict:
        _require(params, "issuer_id", "message")
        body = _pick(params, {"message": "message"})
        data = self._request(
            "POST",
            f"/v1/kms/issuers/{_seg(params['issuer_id'])}/sign/message",
            credentials,
            json=body,
        )
        return {"signature": data}

    # --- Microfrontends ---

    def _microfrontends_list_groups(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v1/microfrontends/groups", credentials)
        return {"groups": data}

    def _microfrontends_list_group_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "group_id")
        data = self._request(
            "GET",
            f"/v1/microfrontends/groups/{_seg(params['group_id'])}/projects",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("projects", [])
        return {"projects": [_shape_microfrontends_project(p) for p in items]}

    def _microfrontends_get_deployment_config(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "deployment_id")
        data = self._request(
            "GET",
            f"/v1/microfrontends/{_seg(params['deployment_id'])}/config",
            credentials,
        )
        return {"config": data.get("config")}

    def _microfrontends_get_project_config(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id")
        data = self._request(
            "GET",
            f"/v1/microfrontends/projects/{_seg(params['project_id'])}/production-mfe-config",
            credentials,
        )
        return {"config": data.get("config")}

    def _microfrontends_create_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "group_name", "default_app", "other_applications")
        body = _pick(
            params,
            {
                "group_name": "groupName",
                "default_app": "defaultApp",
                "other_applications": "otherApplications",
            },
        )
        data = self._request("POST", "/v1/microfrontends/group", credentials, json=body)
        return {"group": data.get("newMicrofrontendsGroup")}

    def _microfrontends_update_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "group_id")
        body = _pick(
            params,
            {
                "name": "name",
                "fallback_environment": "fallbackEnvironment",
                "enable_polyrepo_branch_routing": "enablePolyrepoBranchRouting",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/teams/{_seg(params['team_id'])}/microfrontends/{_seg(params['group_id'])}",
            credentials,
            json=body,
        )
        return {"group": data.get("updatedMicrofrontendsGroup")}

    def _microfrontends_delete_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "group_id")
        self._request(
            "DELETE",
            f"/v1/teams/{_seg(params['team_id'])}/microfrontends/{_seg(params['group_id'])}",
            credentials,
        )
        return {"deleted": True, "group_id": params["group_id"]}

    def _microfrontends_update_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        body = _pick(
            params,
            {
                "group_id": "microfrontendsGroupId",
                "enabled": "enabled",
                "is_default_app": "isDefaultApp",
                "default_route": "defaultRoute",
                "route_observability_to_this_project": "routeObservabilityToThisProject",
                "do_not_route_with_microfrontends_routing": "doNotRouteWithMicrofrontendsRouting",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        self._request(
            "PATCH",
            f"/v1/projects/{_seg(params['project_id'])}/microfrontends",
            credentials,
            json=body,
        )
        return {"updated": True, "project_id": params["project_id"]}

    # --- Networking ---

    def _networking_list_networks(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, {"search": "search"})
        if params.get("include_hosted_zones") is not None:
            query["includeHostedZones"] = _flag(params["include_hosted_zones"])
        if params.get("include_peering_connections") is not None:
            query["includePeeringConnections"] = _flag(
                params["include_peering_connections"]
            )
        if params.get("include_projects") is not None:
            query["includeProjects"] = _flag(params["include_projects"])
        data = self._request("GET", "/v1/connect/networks", credentials, params=query)
        items = data if isinstance(data, list) else []
        return {"networks": items}

    def _networking_get_network(self, params: dict, credentials: dict) -> dict:
        _require(params, "network_id")
        data = self._request(
            "GET", f"/v1/connect/networks/{_seg(params['network_id'])}", credentials
        )
        return {"network": data}

    def _networking_create_network(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "cidr", "region")
        body = _pick(
            params,
            {
                "name": "name",
                "cidr": "cidr",
                "region": "region",
                "aws_availability_zone_ids": "awsAvailabilityZoneIds",
            },
        )
        data = self._request("POST", "/v1/connect/networks", credentials, json=body)
        return {"network": data}

    def _networking_update_network(self, params: dict, credentials: dict) -> dict:
        _require(params, "network_id", "name")
        body = _pick(params, {"name": "name"})
        data = self._request(
            "PATCH",
            f"/v1/connect/networks/{_seg(params['network_id'])}",
            credentials,
            json=body,
        )
        return {"network": data}

    def _networking_delete_network(self, params: dict, credentials: dict) -> dict:
        _require(params, "network_id")
        self._request(
            "DELETE", f"/v1/connect/networks/{_seg(params['network_id'])}", credentials
        )
        return {"deleted": True, "network_id": params["network_id"]}

    def _networking_list_privatelink_endpoints(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET", "/v1/networking/privatelink/endpoints", credentials, params=query
        )
        items = data if isinstance(data, list) else []
        return {"endpoints": items}

    def _networking_get_privatelink_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "endpoint_id", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET",
            f"/v1/networking/privatelink/endpoints/{_seg(params['endpoint_id'])}",
            credentials,
            params=query,
        )
        return {"endpoint": data}

    def _networking_create_privatelink_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id", "name", "vercel_region", "aws_service_name")
        body = _pick(
            params,
            {
                "project_id": "projectId",
                "name": "name",
                "vercel_region": "vercelRegion",
                "aws_service_name": "awsServiceName",
                "enable_private_dns": "enablePrivateDns",
            },
        )
        data = self._request(
            "POST", "/v1/networking/privatelink/endpoints", credentials, json=body
        )
        return {"endpoint": data}

    def _networking_update_privatelink_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "endpoint_id", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"name": "name", "enable_private_dns": "enablePrivateDns"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/networking/privatelink/endpoints/{_seg(params['endpoint_id'])}",
            credentials,
            params=query,
            json=body,
        )
        return {"endpoint": data}

    def _networking_delete_privatelink_endpoint(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "endpoint_id", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        self._request(
            "DELETE",
            f"/v1/networking/privatelink/endpoints/{_seg(params['endpoint_id'])}",
            credentials,
            params=query,
        )
        return {"deleted": True, "endpoint_id": params["endpoint_id"]}

    def _networking_update_static_ips(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        body = _pick(params, {"builds": "builds", "regions": "regions"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/projects/{_seg(params['project_id'])}/shared-connect-links",
            credentials,
            json=body,
        )
        return {"result": data}

    # --- Observability ---

    def _observability_get_schema(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v2/observability/schema", credentials)
        items = data if isinstance(data, list) else data.get("metrics", [])
        return {"metrics": items}

    def _observability_get_metric_schema(self, params: dict, credentials: dict) -> dict:
        _require(params, "metric_id")
        data = self._request(
            "GET", f"/v2/observability/schema/{_seg(params['metric_id'])}", credentials
        )
        return {"metric": data}

    def _query_observability(self, params: dict, credentials: dict) -> dict:
        _require(params, "metric", "scope")
        body = _pick(
            params,
            {
                "metric": "metric",
                "scope": "scope",
                "aggregation": "aggregation",
                "group_by": "groupBy",
                "filter": "filter",
                "limit": "limit",
                "order_by": "orderBy",
                "order_direction": "orderDirection",
                "granularity": "granularity",
                "start_time": "startTime",
                "end_time": "endTime",
                "bucket_timezone": "bucketTimezone",
            },
        )
        data = self._request("POST", "/v2/observability/query", credentials, json=body)
        return {"result": data}

    def _observability_list_disabled_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._request(
            "GET", "/v1/observability/manage/configuration/projects", credentials
        )
        items = data if isinstance(data, list) else data.get("disabledProjects", [])
        return {"disabled_projects": items}

    def _observability_set_project_disabled(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id", "disabled")
        body = _pick(params, {"disabled": "disabled"})
        data = self._request(
            "PUT",
            f"/v1/observability/manage/configuration/projects/{_seg(params['project_id'])}",
            credentials,
            json=body,
        )
        return {"result": data}

    # --- Organizations ---

    def _list_organizations(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/v1/organizations", credentials)
        items = data if isinstance(data, list) else data.get("organizations", [])
        return {"organizations": items}

    def _get_organizations(self, params: dict, credentials: dict) -> dict:
        _require(params, "organization_id")
        data = self._request(
            "GET", f"/v1/organizations/{_seg(params['organization_id'])}", credentials
        )
        return {"organization": data}

    def _create_organizations(self, params: dict, credentials: dict) -> dict:
        _require(params, "slug")
        body = _pick(params, {"slug": "slug", "name": "name"})
        data = self._request("POST", "/v1/organizations", credentials, json=body)
        return {"organization": data}

    def _update_organizations(self, params: dict, credentials: dict) -> dict:
        _require(params, "organization_id")
        body = _pick(params, {"name": "name", "slug": "slug", "avatar": "avatar"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/organizations/{_seg(params['organization_id'])}",
            credentials,
            json=body,
        )
        return {"organization": data}

    def _organizations_list_teams(self, params: dict, credentials: dict) -> dict:
        _require(params, "organization_id")
        query = _pick(params, {"cursor": "cursor"})
        if params.get("include_member_count") is not None:
            query["includeMemberCount"] = _flag(params["include_member_count"])
        data = self._request(
            "GET",
            f"/v1/organizations/{_seg(params['organization_id'])}/teams",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("teams", [])
        return {
            "teams": items,
            "cursor": data.get("cursor") if isinstance(data, dict) else None,
        }

    def _organizations_add_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "organization_id", "mode")
        body = _pick(
            params,
            {
                "mode": "mode",
                "team_id": "teamId",
                "slug": "slug",
                "name": "name",
                "billing_plan": "billingPlan",
            },
        )
        data = self._request(
            "POST",
            f"/v1/organizations/{_seg(params['organization_id'])}/teams",
            credentials,
            json=body,
        )
        return {"team": data}

    def _organizations_remove_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "organization_id", "team_id")
        self._request(
            "DELETE",
            f"/v1/organizations/{_seg(params['organization_id'])}/teams/{_seg(params['team_id'])}",
            credentials,
        )
        return {"removed": True, "team_id": params["team_id"]}

    # --- Project routes ---

    def _list_routes(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"version_id": "versionId", "q": "q", "filter": "filter"})
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/routes",
            credentials,
            params=query,
        )
        return {"routes": data}

    def _stage_routes(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        body = _pick(params, {"routes": "routes", "overwrite": "overwrite"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"/v1/projects/{_seg(params['project_id'])}/routes",
            credentials,
            json=body,
        )
        return {"result": data}

    def _add_routes(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "route")
        body = _pick(params, {"route": "route", "position": "position"})
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/routes",
            credentials,
            json=body,
        )
        return {"result": data}

    def _edit_routes(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "route_id")
        body = _pick(params, {"route": "route", "restore": "restore"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/v1/projects/{_seg(params['project_id'])}/routes/{_seg(params['route_id'])}",
            credentials,
            json=body,
        )
        return {"result": data}

    def _delete_routes(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "route_ids")
        body = _pick(params, {"route_ids": "routeIds"})
        data = self._request(
            "DELETE",
            f"/v1/projects/{_seg(params['project_id'])}/routes",
            credentials,
            json=body,
        )
        return {"result": data}

    def _generate_routes(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "prompt")
        body = _pick(params, {"prompt": "prompt", "current_route": "currentRoute"})
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/routes/generate",
            credentials,
            json=body,
        )
        return {"result": data}

    def _routes_list_versions(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/routes/versions",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("versions", [])
        return {"versions": items}

    def _routes_update_version(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "version_id", "action")
        body = _pick(params, {"version_id": "id", "action": "action"})
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/routes/versions",
            credentials,
            json=body,
        )
        return {"version": data.get("version")}

    # --- Projects extras ---

    def _projects_delete_avatar(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        self._request(
            "DELETE", f"/v1/projects/{_seg(params['project_id'])}/avatar", credentials
        )
        return {"deleted": True, "project_id": params["project_id"]}

    def _projects_get_trace(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "request_id")
        query = _pick(params, {"project_id": "projectId", "request_id": "requestId"})
        data = self._request("GET", "/v1/projects/traces", credentials, params=query)
        return {"trace": data.get("trace")}

    # --- Teams extras ---

    def _teams_update_dsync_roles(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id", "roles")
        body = _pick(params, {"roles": "roles"})
        data = self._request(
            "POST",
            f"/v1/teams/{_seg(params['team_id'])}/dsync-roles",
            credentials,
            json=body,
        )
        return {"result": data}

    # --- Rolling releases ---

    def _get_rolling_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"state": "state"})
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/rolling-release",
            credentials,
            params=query,
        )
        return {"rolling_release": data.get("rollingRelease")}

    def _rolling_release_get_billing_status(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id")
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/rolling-release/billing",
            credentials,
        )
        return {"billing": data}

    def _rolling_release_get_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        data = self._request(
            "GET",
            f"/v1/projects/{_seg(params['project_id'])}/rolling-release/config",
            credentials,
        )
        return {"rolling_release": data.get("rollingRelease")}

    def _rolling_release_update_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "config")
        data = self._request(
            "PATCH",
            f"/v1/projects/{_seg(params['project_id'])}/rolling-release/config",
            credentials,
            json=params["config"],
        )
        return {"rolling_release": data.get("rollingRelease")}

    def _rolling_release_delete_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        data = self._request(
            "DELETE",
            f"/v1/projects/{_seg(params['project_id'])}/rolling-release/config",
            credentials,
        )
        return {"rolling_release": data.get("rollingRelease")}

    def _start_rolling_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "canary_deployment_id")
        body = _pick(params, {"canary_deployment_id": "canaryDeploymentId"})
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/rolling-release/start",
            credentials,
            json=body,
        )
        return {"rolling_release": data.get("rollingRelease")}

    def _rolling_release_approve_stage(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "next_stage_index", "canary_deployment_id")
        body = _pick(
            params,
            {
                "next_stage_index": "nextStageIndex",
                "canary_deployment_id": "canaryDeploymentId",
            },
        )
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/rolling-release/approve-stage",
            credentials,
            json=body,
        )
        return {"rolling_release": data.get("rollingRelease")}

    def _complete_rolling_release(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "canary_deployment_id")
        body = _pick(params, {"canary_deployment_id": "canaryDeploymentId"})
        data = self._request(
            "POST",
            f"/v1/projects/{_seg(params['project_id'])}/rolling-release/complete",
            credentials,
            json=body,
        )
        return {"rolling_release": data.get("rollingRelease")}

    # --- Firewall ---

    def _firewall_get_active_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET", "/v1/security/firewall/config", credentials, params=query
        )
        return {"config": data}

    def _firewall_get_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "config_version")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET",
            f"/v1/security/firewall/config/{_seg(params['config_version'])}",
            credentials,
            params=query,
        )
        return {"config": data}

    def _firewall_put_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "firewall_enabled")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(
            params,
            {
                "firewall_enabled": "firewallEnabled",
                "rules": "rules",
                "ips": "ips",
                "managed_rules": "managedRules",
                "crs": "crs",
                "bot_id_enabled": "botIdEnabled",
            },
        )
        data = self._request(
            "PUT", "/v1/security/firewall/config", credentials, params=query, json=body
        )
        return {"config": data}

    def _firewall_update_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "action")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"action": "action", "id": "id", "value": "value"})
        data = self._request(
            "PATCH",
            "/v1/security/firewall/config",
            credentials,
            params=query,
            json=body,
        )
        return {"result": data}

    def _firewall_delete_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "config_version")
        query = _pick(params, {"project_id": "projectId"})
        self._request(
            "DELETE",
            f"/v1/security/firewall/config/{_seg(params['config_version'])}",
            credentials,
            params=query,
        )
        return {"deleted": True, "config_version": params["config_version"]}

    def _firewall_activate_config(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "config_version")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "POST",
            f"/v1/security/firewall/config/{_seg(params['config_version'])}/activate",
            credentials,
            params=query,
            json={},
        )
        return {"config": data}

    def _firewall_generate_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "prompt")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"prompt": "prompt"})
        data = self._request(
            "POST",
            "/v1/security/firewall/config/generate-rule",
            credentials,
            params=query,
            json=body,
        )
        return {"result": data}

    def _firewall_update_attack_mode(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "attack_mode_enabled")
        body = _pick(
            params,
            {
                "project_id": "projectId",
                "attack_mode_enabled": "attackModeEnabled",
                "attack_mode_active_until": "attackModeActiveUntil",
            },
        )
        data = self._request("POST", "/v1/security/attack-mode", credentials, json=body)
        return {"result": data}

    def _firewall_get_attack_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"project_id": "projectId", "since": "since"})
        data = self._request(
            "GET", "/v1/security/firewall/attack-status", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("anomalies", [])
        return {"anomalies": items}

    def _firewall_list_bypasses(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "limit": "limit",
                "source_ip": "sourceIp",
                "domain": "domain",
                "offset": "offset",
            },
        )
        if params.get("project_scope") is not None:
            query["projectScope"] = _flag(params["project_scope"])
        data = self._request(
            "GET", "/v1/security/firewall/bypass", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("result", [])
        return {
            "bypasses": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _firewall_add_bypass(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(
            params,
            {
                "source_ip": "sourceIp",
                "domain": "domain",
                "project_scope": "projectScope",
                "all_sources": "allSources",
                "ttl": "ttl",
                "note": "note",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "POST", "/v1/security/firewall/bypass", credentials, params=query, json=body
        )
        return {"result": data}

    def _firewall_remove_bypass(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(
            params,
            {
                "source_ip": "sourceIp",
                "domain": "domain",
                "project_scope": "projectScope",
                "all_sources": "allSources",
                "note": "note",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        self._request(
            "DELETE",
            "/v1/security/firewall/bypass",
            credentials,
            params=query,
            json=body,
        )
        return {"removed": True, "project_id": params["project_id"]}

    def _firewall_get_conditional_bypass(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(params, {"project_id": "projectId", "domain": "domain"})
        data = self._request(
            "GET", "/v1/security/firewall/bypass/rules", credentials, params=query
        )
        return {"bypass": data}

    def _firewall_create_conditional_bypass(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id", "domain", "condition_group")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(
            params,
            {"domain": "domain", "condition_group": "conditionGroup", "note": "note"},
        )
        data = self._request(
            "POST",
            "/v1/security/firewall/bypass/rules",
            credentials,
            params=query,
            json=body,
        )
        return {"bypass": data}

    def _firewall_delete_conditional_bypass(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id", "domain")
        query = _pick(params, {"project_id": "projectId", "domain": "domain"})
        self._request(
            "DELETE", "/v1/security/firewall/bypass/rules", credentials, params=query
        )
        return {"deleted": True, "domain": params["domain"]}

    def _firewall_list_events(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "sort": "sort",
                "limit": "limit",
                "cursor": "cursor",
                "start_timestamp": "startTimestamp",
                "end_timestamp": "endTimestamp",
                "hosts": "hosts",
                "ip": "ip",
                "action": "action",
                "action_type": "actionType",
                "rule_kind": "ruleKind",
                "rule_id": "ruleId",
            },
        )
        if params.get("is_active") is not None:
            query["isActive"] = _flag(params["is_active"])
        data = self._request(
            "GET", "/v1/security/firewall/events", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("actions", [])
        return {
            "actions": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _firewall_get_events_summary(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "start_timestamp": "startTimestamp",
                "end_timestamp": "endTimestamp",
                "hosts": "hosts",
                "ip": "ip",
                "action": "action",
                "action_type": "actionType",
                "rule_kind": "ruleKind",
                "rule_id": "ruleId",
            },
        )
        if params.get("is_active") is not None:
            query["isActive"] = _flag(params["is_active"])
        data = self._request(
            "GET", "/v1/security/firewall/events/summary", credentials, params=query
        )
        return {"summary": data}

    # --- Web Analytics and Speed Insights ---

    def _analytics_aggregate_pageviews(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "by", "since", "until")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "by": "by",
                "since": "since",
                "until": "until",
                "limit": "limit",
                "filter": "filter",
            },
        )
        data = self._request(
            "GET", "/v1/query/web-analytics/visits/aggregate", credentials, params=query
        )
        return {"result": data}

    def _analytics_aggregate_events(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "by", "since", "until")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "by": "by",
                "since": "since",
                "until": "until",
                "limit": "limit",
                "filter": "filter",
            },
        )
        data = self._request(
            "GET", "/v1/query/web-analytics/events/aggregate", credentials, params=query
        )
        return {"result": data}

    def _analytics_count_pageviews(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "since": "since",
                "until": "until",
                "filter": "filter",
            },
        )
        data = self._request(
            "GET", "/v1/query/web-analytics/visits/count", credentials, params=query
        )
        return {"result": data}

    def _analytics_count_events(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "since": "since",
                "until": "until",
                "filter": "filter",
            },
        )
        data = self._request(
            "GET", "/v1/query/web-analytics/events/count", credentials, params=query
        )
        return {"result": data}

    def _analytics_toggle_web_analytics(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "value")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"value": "value"})
        data = self._request(
            "POST", "/web/insights/toggle", credentials, params=query, json=body
        )
        return {"result": data}

    def _analytics_toggle_speed_insights(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_id", "value")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"value": "value"})
        data = self._request(
            "POST", "/speed-insights/toggle", credentials, params=query, json=body
        )
        return {"result": data}

    # --- Storage ---

    def _storage_get_store(self, params: dict, credentials: dict) -> dict:
        _require(params, "store_id")
        query = {}
        if params.get("skip_metadata") is not None:
            query["skip-metadata"] = _flag(params["skip_metadata"])
        if params.get("include_guides") is not None:
            query["include-guides"] = _flag(params["include_guides"])
        data = self._request(
            "GET",
            f"/storage/stores/{_seg(params['store_id'])}",
            credentials,
            params=query,
        )
        return {"store": data.get("store")}

    def _storage_create_blob_store(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        body = _pick(
            params,
            {
                "name": "name",
                "region": "region",
                "access": "access",
                "project_id": "projectId",
            },
        )
        data = self._request("POST", "/storage/stores/blob", credentials, json=body)
        return {"store": data.get("store")}

    def _storage_delete_blob_store(self, params: dict, credentials: dict) -> dict:
        _require(params, "store_id")
        self._request(
            "DELETE", f"/storage/stores/blob/{_seg(params['store_id'])}", credentials
        )
        return {"deleted": True, "store_id": params["store_id"]}

    # --- Vercel CI ---

    def _ci_list_invocations(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "provider": "provider",
                "repository": "repository",
                "branch_name": "branchName",
                "snapshot": "snapshot",
                "status": "status",
                "conclusion": "conclusion",
                "source": "source",
                "author": "author",
                "created_after": "createdAfter",
                "created_before": "createdBefore",
                "limit": "limit",
                "cursor": "cursor",
            },
        )
        data = self._request(
            "GET", "/v2/vercel-ci/invocations", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("invocations", [])
        return {
            "invocations": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _ci_list_branches(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, {"query": "query", "limit": "limit"})
        data = self._request("GET", "/v2/vercel-ci/branches", credentials, params=query)
        items = data if isinstance(data, list) else data.get("branches", [])
        return {"branches": items}

    def _ci_list_attempts(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id")
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("attempts", [])
        return {"attempts": items}

    def _ci_get_tree(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id")
        query = _pick(params, {"attempt": "attempt"})
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/tree",
            credentials,
            params=query,
        )
        return {"tree": data}

    def _ci_get_attempt(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt")
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}",
            credentials,
        )
        return {"invocation": data}

    def _ci_retry_attempt(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt")
        data = self._request(
            "POST",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/retry",
            credentials,
            json={},
        )
        return {"retry": data}

    def _ci_get_attempt_logs(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt")
        query = _pick(params, {"level": "level"})
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/logs",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("lines", [])
        return {"lines": items}

    def _ci_get_task_logs(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt")
        query = _pick(
            params,
            {
                "task": "task",
                "conclusion": "conclusion",
                "level": "level",
                "search": "search",
                "limit": "limit",
            },
        )
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/task-logs",
            credentials,
            params=query,
        )
        return {"result": data}

    def _ci_search_logs(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocations", "search")
        query = _pick(
            params, {"invocations": "invocation", "search": "search", "level": "level"}
        )
        data = self._request(
            "GET", "/v1/vercel-ci/log-search", credentials, params=query
        )
        return {"result": data}

    def _ci_list_job_definitions(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt")
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/job-definitions",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("jobDefinitions", [])
        return {"job_definitions": items}

    def _ci_get_job_definition(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt", "job_definition_id")
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/job-definitions/{_seg(params['job_definition_id'])}",
            credentials,
        )
        return {"job_definition": data.get("jobDefinition")}

    def _ci_list_job_runs(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt", "job_definition_id")
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/job-definitions/{_seg(params['job_definition_id'])}/runs",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("jobRuns", [])
        return {"job_runs": items}

    def _ci_get_job_run(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt", "job_definition_id", "run_attempt")
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/job-definitions/{_seg(params['job_definition_id'])}/runs/{_seg(params['run_attempt'])}",
            credentials,
        )
        return {"job_run": data.get("jobRun")}

    def _ci_get_job_run_logs(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt", "job_definition_id", "run_attempt")
        query = _pick(params, {"since": "since", "level": "level"})
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/job-definitions/{_seg(params['job_definition_id'])}/runs/{_seg(params['run_attempt'])}/logs",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("lines", [])
        return {"lines": items}

    def _ci_list_task_definitions(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt", "job_definition_id", "run_attempt")
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/job-definitions/{_seg(params['job_definition_id'])}/runs/{_seg(params['run_attempt'])}/task-definitions",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("taskDefinitions", [])
        return {"task_definitions": items}

    def _ci_list_task_runs(self, params: dict, credentials: dict) -> dict:
        _require(params, "invocation_id", "attempt", "job_definition_id", "run_attempt")
        query = _pick(params, {"task_run_attempt": "taskRunAttempt"})
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/job-definitions/{_seg(params['job_definition_id'])}/runs/{_seg(params['run_attempt'])}/task-runs",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("taskRuns", [])
        return {"task_runs": items}

    def _ci_get_task_run_logs(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "invocation_id",
            "attempt",
            "job_definition_id",
            "run_attempt",
            "task_definition_id",
            "task_run_attempt",
        )
        query = _pick(params, {"since": "since", "level": "level"})
        data = self._request(
            "GET",
            f"/v1/vercel-ci/invocations/{_seg(params['invocation_id'])}/attempts/{_seg(params['attempt'])}/job-definitions/{_seg(params['job_definition_id'])}/runs/{_seg(params['run_attempt'])}/task-definitions/{_seg(params['task_definition_id'])}/runs/{_seg(params['task_run_attempt'])}/logs",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("lines", [])
        return {"lines": items}

    def _ci_get_repository_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "provider", "organization_id", "repository")
        query = _pick(
            params,
            {
                "provider": "provider",
                "organization_id": "organizationId",
                "repository": "repository",
            },
        )
        data = self._request(
            "GET", "/v1/vercel-ci/repository-settings", credentials, params=query
        )
        return {"settings": data}

    def _ci_update_repository_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "provider", "organization_id", "repository", "ci_enabled")
        query = _pick(
            params,
            {
                "provider": "provider",
                "organization_id": "organizationId",
                "repository": "repository",
            },
        )
        body = _pick(params, {"ci_enabled": "ciEnabled"})
        data = self._request(
            "PATCH",
            "/v1/vercel-ci/repository-settings",
            credentials,
            params=query,
            json=body,
        )
        return {"settings": data}

    def _ci_create_task_analysis(self, params: dict, credentials: dict) -> dict:
        _require(params, "owner", "repo")
        body = _pick(params, {"owner": "owner", "repo": "repo"})
        data = self._request(
            "POST", "/v1/vercel-ci/task-analyses", credentials, json=body
        )
        return {"analysis": data}

    def _ci_get_task_analysis(self, params: dict, credentials: dict) -> dict:
        _require(params, "analysis_id")
        data = self._request(
            "GET",
            f"/v1/vercel-ci/task-analyses/{_seg(params['analysis_id'])}",
            credentials,
        )
        return {"analysis": data}

    def _ci_list_task_analysis_tasks(self, params: dict, credentials: dict) -> dict:
        _require(params, "analysis_id")
        query = _pick(params, {"cursor": "cursor", "limit": "limit"})
        data = self._request(
            "GET",
            f"/v1/vercel-ci/task-analyses/{_seg(params['analysis_id'])}/tasks",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("tasks", [])
        return {
            "tasks": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _ci_create_task_pull_request(self, params: dict, credentials: dict) -> dict:
        _require(params, "analysis_id", "tasks")
        body = _pick(params, {"tasks": "tasks"})
        data = self._request(
            "POST",
            f"/v1/vercel-ci/task-analyses/{_seg(params['analysis_id'])}/pull-request",
            credentials,
            json=body,
        )
        return {"pull_request": data}

    # --- Sandboxes ---

    def _list_sandboxes(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "project_id": "project",
                "status": "status",
                "name_prefix": "namePrefix",
                "tag": "tags",
                "sort_by": "sortBy",
                "sort_order": "sortOrder",
                "limit": "limit",
                "cursor": "cursor",
            },
        )
        data = self._request("GET", "/v2/sandboxes", credentials, params=query)
        items = data if isinstance(data, list) else data.get("sandboxes", [])
        return {
            "sandboxes": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _get_sandboxes(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET", f"/v2/sandboxes/{_seg(params['name'])}", credentials, params=query
        )
        return {"sandbox": data.get("sandbox"), "routes": data.get("routes", [])}

    def _delete_sandboxes(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        query = _pick(params, {"project_id": "projectId"})
        if params.get("delete_orphan_snapshots") is not None:
            query["deleteOrphanSnapshots"] = _flag(params["delete_orphan_snapshots"])
        data = self._request(
            "DELETE", f"/v2/sandboxes/{_seg(params['name'])}", credentials, params=query
        )
        return {"sandbox": data.get("sandbox")}

    def _sandboxes_list_sessions(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "project_id": "project",
                "name": "name",
                "sort_order": "sortOrder",
                "limit": "limit",
                "cursor": "cursor",
            },
        )
        data = self._request("GET", "/v2/sandboxes/sessions", credentials, params=query)
        items = data if isinstance(data, list) else data.get("sessions", [])
        return {
            "sessions": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _sandboxes_get_session(self, params: dict, credentials: dict) -> dict:
        _require(params, "session_id")
        data = self._request(
            "GET", f"/v2/sandboxes/sessions/{_seg(params['session_id'])}", credentials
        )
        return {"session": data.get("session"), "routes": data.get("routes", [])}

    def _sandboxes_stop_session(self, params: dict, credentials: dict) -> dict:
        _require(params, "session_id")
        data = self._request(
            "POST",
            f"/v2/sandboxes/sessions/{_seg(params['session_id'])}/stop",
            credentials,
            json={},
        )
        return {"result": data}

    def _sandboxes_extend_session_timeout(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "session_id", "duration_ms")
        body = _pick(params, {"duration_ms": "duration"})
        data = self._request(
            "POST",
            f"/v2/sandboxes/sessions/{_seg(params['session_id'])}/extend-timeout",
            credentials,
            json=body,
        )
        return {"session": data.get("session")}

    def _sandboxes_list_commands(self, params: dict, credentials: dict) -> dict:
        _require(params, "session_id")
        data = self._request(
            "GET",
            f"/v2/sandboxes/sessions/{_seg(params['session_id'])}/cmd",
            credentials,
        )
        items = data if isinstance(data, list) else data.get("commands", [])
        return {"commands": items}

    def _sandboxes_get_command(self, params: dict, credentials: dict) -> dict:
        _require(params, "session_id", "command_id")
        data = self._request(
            "GET",
            f"/v2/sandboxes/sessions/{_seg(params['session_id'])}/cmd/{_seg(params['command_id'])}",
            credentials,
        )
        return {"command": data.get("command")}

    def _sandboxes_kill_command(self, params: dict, credentials: dict) -> dict:
        _require(params, "session_id", "command_id", "signal")
        body = _pick(params, {"signal": "signal"})
        data = self._request(
            "POST",
            f"/v2/sandboxes/sessions/{_seg(params['session_id'])}/cmd/{_seg(params['command_id'])}/kill",
            credentials,
            json=body,
        )
        return {"command": data.get("command")}

    def _sandboxes_list_snapshots(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "project_id": "project",
                "name": "name",
                "sort_order": "sortOrder",
                "limit": "limit",
                "cursor": "cursor",
            },
        )
        data = self._request(
            "GET", "/v2/sandboxes/snapshots", credentials, params=query
        )
        items = data if isinstance(data, list) else data.get("snapshots", [])
        return {
            "snapshots": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _sandboxes_get_snapshot(self, params: dict, credentials: dict) -> dict:
        _require(params, "snapshot_id")
        data = self._request(
            "GET", f"/v2/sandboxes/snapshots/{_seg(params['snapshot_id'])}", credentials
        )
        return {"snapshot": data.get("snapshot")}

    def _sandboxes_delete_snapshot(self, params: dict, credentials: dict) -> dict:
        _require(params, "snapshot_id")
        data = self._request(
            "DELETE",
            f"/v2/sandboxes/snapshots/{_seg(params['snapshot_id'])}",
            credentials,
        )
        return {"snapshot": data.get("snapshot")}

    def _sandboxes_list_drives(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "name_prefix": "namePrefix",
                "sort_by": "sortBy",
                "sort_order": "sortOrder",
                "limit": "limit",
                "cursor": "cursor",
            },
        )
        data = self._request("GET", "/v2/sandboxes/drives", credentials, params=query)
        items = data if isinstance(data, list) else data.get("drives", [])
        return {
            "drives": items,
            "pagination": data.get("pagination") if isinstance(data, dict) else None,
        }

    def _sandboxes_get_drive(self, params: dict, credentials: dict) -> dict:
        _require(params, "drive")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET",
            f"/v2/sandboxes/drives/{_seg(params['drive'])}",
            credentials,
            params=query,
        )
        return {"drive": data.get("drive")}

    def _sandboxes_delete_drive(self, params: dict, credentials: dict) -> dict:
        _require(params, "drive")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "DELETE",
            f"/v2/sandboxes/drives/{_seg(params['drive'])}",
            credentials,
            params=query,
        )
        return {"drive": data.get("drive")}

    # --- Container registry ---

    def _container_registry_list_repositories(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id")
        query = _pick(
            params, {"project_id": "projectId", "limit": "limit", "cursor": "cursor"}
        )
        data = self._request("GET", "/v1/vcr/repository", credentials, params=query)
        items = data if isinstance(data, list) else data.get("repositories", [])
        return {
            "repositories": items,
            "next_cursor": data.get("nextCursor") if isinstance(data, dict) else None,
        }

    def _container_registry_get_repository(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "repository", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET",
            f"/v1/vcr/repository/{_seg(params['repository'])}",
            credentials,
            params=query,
        )
        return {"repository": data.get("repository")}

    def _container_registry_create_repository(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "project_id", "name")
        body = _pick(params, {"project_id": "projectId", "name": "name"})
        data = self._request("POST", "/v1/vcr/repository", credentials, json=body)
        return {"repository": data.get("repository")}

    def _container_registry_delete_repository(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "repository", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        self._request(
            "DELETE",
            f"/v1/vcr/repository/{_seg(params['repository'])}",
            credentials,
            params=query,
        )
        return {"deleted": True, "repository": params["repository"]}

    def _container_registry_list_images(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository", "project_id")
        query = _pick(
            params, {"project_id": "projectId", "limit": "limit", "cursor": "cursor"}
        )
        if params.get("untagged") is not None:
            query["untagged"] = _flag(params["untagged"])
        data = self._request(
            "GET",
            f"/v1/vcr/repository/{_seg(params['repository'])}/images",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("images", [])
        return {
            "images": items,
            "next_cursor": data.get("nextCursor") if isinstance(data, dict) else None,
        }

    def _container_registry_get_image(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository", "image", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET",
            f"/v1/vcr/repository/{_seg(params['repository'])}/images/{_seg(params['image'])}",
            credentials,
            params=query,
        )
        # layers: Dockerfile history can hold ENV secret values
        return {"image": scrub.drop(data.get("image"), ["layers"])}

    def _container_registry_delete_image(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository", "image", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        self._request(
            "DELETE",
            f"/v1/vcr/repository/{_seg(params['repository'])}/images/{_seg(params['image'])}",
            credentials,
            params=query,
        )
        return {"deleted": True, "image": params["image"]}

    def _container_registry_list_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository", "project_id")
        query = _pick(
            params,
            {
                "project_id": "projectId",
                "sort_by": "sortBy",
                "sort_order": "sortOrder",
                "limit": "limit",
                "cursor": "cursor",
            },
        )
        data = self._request(
            "GET",
            f"/v1/vcr/repository/{_seg(params['repository'])}/tags",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("tags", [])
        return {
            "tags": items,
            "next_cursor": data.get("nextCursor") if isinstance(data, dict) else None,
        }

    def _container_registry_get_tag(self, params: dict, credentials: dict) -> dict:
        _require(params, "repository", "tag", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        data = self._request(
            "GET",
            f"/v1/vcr/repository/{_seg(params['repository'])}/tags/{_seg(params['tag'])}",
            credentials,
            params=query,
        )
        return {"tag": data.get("tag")}

    def _container_registry_list_permissions(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "repository", "project_id")
        query = _pick(
            params, {"project_id": "projectId", "limit": "limit", "cursor": "cursor"}
        )
        data = self._request(
            "GET",
            f"/v1/vcr/repository/{_seg(params['repository'])}/permissions",
            credentials,
            params=query,
        )
        items = data if isinstance(data, list) else data.get("permissions", [])
        return {
            "permissions": items,
            "next_cursor": data.get("nextCursor") if isinstance(data, dict) else None,
        }

    def _container_registry_add_permission(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "repository", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"team_id": "teamId", "team_slug": "teamSlug"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "team_id or team_slug is required")
        data = self._request(
            "POST",
            f"/v1/vcr/repository/{_seg(params['repository'])}/permissions",
            credentials,
            params=query,
            json=body,
        )
        return {"permission": data.get("permission")}

    def _container_registry_remove_permission(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "repository", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        body = _pick(params, {"team_id": "teamId", "team_slug": "teamSlug"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "team_id or team_slug is required")
        self._request(
            "DELETE",
            f"/v1/vcr/repository/{_seg(params['repository'])}/permissions",
            credentials,
            params=query,
            json=body,
        )
        return {"removed": True, "repository": params["repository"]}

    def _container_registry_clear_permissions(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "repository", "project_id")
        query = _pick(params, {"project_id": "projectId"})
        self._request(
            "DELETE",
            f"/v1/vcr/repository/{_seg(params['repository'])}/permissions/all",
            credentials,
            params=query,
        )
        return {"cleared": True, "repository": params["repository"]}


def _shape_deployment(d: dict) -> dict:
    return {
        "uid": d.get("id") or d.get("uid"),
        "name": d.get("name"),
        "url": d.get("url"),
        "state": d.get("readyState") or d.get("state"),
        "target": d.get("target"),
        "created": d.get("createdAt") or d.get("created"),
        "alias": d.get("alias", []),
        "inspector_url": d.get("inspectorUrl"),
        "project_id": d.get("projectId"),
    }


def _shape_file_node(f: dict) -> dict:
    node = {
        "name": f.get("name"),
        "type": f.get("type"),
        "uid": f.get("uid"),
        "mode": f.get("mode"),
        "content_type": f.get("contentType"),
    }
    if f.get("children"):
        node["children"] = [_shape_file_node(c) for c in f["children"]]
    return node


def _shape_microfrontends_project(p: dict) -> dict:
    # protectionBypass, env: raw project holds bypass secrets and env values
    return {
        "id": p.get("id"),
        "name": p.get("name"),
        "framework": p.get("framework"),
        "microfrontends": p.get("microfrontends"),
        "created_at": p.get("createdAt"),
        "updated_at": p.get("updatedAt"),
    }


def _shape_alias(a: dict) -> dict:
    return {
        "uid": a.get("uid"),
        "alias": a.get("alias"),
        "deployment_id": a.get("deploymentId"),
        "project_id": a.get("projectId"),
        "redirect": a.get("redirect"),
        "created_at": a.get("createdAt") or a.get("created"),
        "updated_at": a.get("updatedAt"),
    }


def _shape_project_domain(d: dict) -> dict:
    return {
        "name": d.get("name"),
        "apex_name": d.get("apexName"),
        "project_id": d.get("projectId"),
        "verified": d.get("verified"),
        "verification": d.get("verification", []),
        "redirect": d.get("redirect"),
        "redirect_status_code": d.get("redirectStatusCode"),
        "git_branch": d.get("gitBranch"),
        "custom_environment_id": d.get("customEnvironmentId"),
        "created_at": d.get("createdAt"),
        "updated_at": d.get("updatedAt"),
    }


def _shape_envvar(e: dict) -> dict:
    out = {
        "id": e.get("id"),
        "key": e.get("key"),
        "target": e.get("target", []),
        "type": e.get("type"),
        "git_branch": e.get("gitBranch"),
        "comment": e.get("comment"),
        "decrypted": e.get("decrypted"),
        "custom_environment_ids": e.get("customEnvironmentIds", []),
        "created_at": e.get("createdAt"),
        "updated_at": e.get("updatedAt"),
    }
    # value: only plain variables are returned; encrypted and sensitive values are secrets
    if e.get("type") == "plain":
        out["value"] = e.get("value")
    return out


def _shape_shared_envvar(e: dict) -> dict:
    out = {
        "id": e.get("id"),
        "key": e.get("key"),
        "type": e.get("type"),
        "target": e.get("target", []),
        "project_ids": e.get("projectId", []),
        "comment": e.get("comment"),
        "created_at": e.get("createdAt"),
        "updated_at": e.get("updatedAt"),
    }
    # value: only plain variables are returned; encrypted and sensitive values are secrets
    if e.get("type") == "plain":
        out["value"] = e.get("value")
    return out


def _shape_member(m: dict) -> dict:
    return {
        "uid": m.get("uid"),
        "username": m.get("username"),
        "email": m.get("email"),
        "name": m.get("name"),
        "role": m.get("role"),
        "computed_project_role": m.get("computedProjectRole"),
        "confirmed": m.get("confirmed"),
        "created_at": m.get("createdAt"),
    }


def _shape_custom_env(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "slug": e.get("slug"),
        "type": e.get("type"),
        "description": e.get("description"),
        "branch_matcher": e.get("branchMatcher"),
        "domains": [d.get("name") for d in e.get("domains", []) or []],
        "created_at": e.get("createdAt"),
        "updated_at": e.get("updatedAt"),
    }


def _shape_apex_domain(d: dict) -> dict:
    return {
        "id": d.get("id"),
        "name": d.get("name"),
        "service_type": d.get("serviceType"),
        "verified": d.get("verified"),
        "nameservers": d.get("nameservers", []),
        "intended_nameservers": d.get("intendedNameservers", []),
        "custom_nameservers": d.get("customNameservers"),
        "bought_at": d.get("boughtAt"),
        "expires_at": d.get("expiresAt"),
        "renew": d.get("renew"),
        "created_at": d.get("createdAt"),
    }


def _shape_dns_record(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "name": r.get("name"),
        "type": r.get("type") or r.get("recordType"),
        "value": r.get("value"),
        "ttl": r.get("ttl"),
        "mx_priority": r.get("mxPriority"),
        "priority": r.get("priority"),
        "comment": r.get("comment"),
        "created_at": r.get("createdAt") or r.get("created"),
        "updated_at": r.get("updatedAt") or r.get("updated"),
    }


def _shape_cert(c: dict) -> dict:
    return {
        "id": c.get("id") or c.get("uid"),
        "cns": c.get("cns", []),
        "auto_renew": c.get("autoRenew"),
        "created_at": c.get("createdAt"),
        "expires_at": c.get("expiresAt"),
    }


def _shape_access_request(r: dict) -> dict:
    return {
        "team_slug": r.get("teamSlug"),
        "team_name": r.get("teamName"),
        "confirmed": r.get("confirmed"),
        "access_requested_at": r.get("accessRequestedAt"),
        "joined_from": r.get("joinedFrom"),
    }


def _shape_webhook(w: dict) -> dict:
    return {
        "id": w.get("id"),
        "url": w.get("url"),
        "events": w.get("events", []),
        "project_ids": w.get("projectIds", []),
        "created_at": w.get("createdAt"),
        "updated_at": w.get("updatedAt"),
    }


def _shape_drain(d: dict) -> dict:
    delivery = d.get("delivery") or {}
    return {
        "id": d.get("id"),
        "name": d.get("name"),
        "status": d.get("status"),
        "project_ids": d.get("projectIds", []),
        "schemas": d.get("schemas", {}),
        "source": d.get("source"),
        "sampling": d.get("sampling"),
        # delivery.headers and delivery.secret carry auth material for the endpoint
        "delivery": scrub.drop(delivery, ["headers", "secret"]),
        "disabled_reason": d.get("disabledReason"),
        "created_at": d.get("createdAt"),
        "updated_at": d.get("updatedAt"),
    }
