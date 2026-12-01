"""New Relic adapter: business logic for the NerdGraph (GraphQL) API.

Auth: User API Key via Api-Key header. What a call can do is bounded by the
key owner's New Relic roles.
"""

from typing import Optional

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    UPSTREAM_ERROR,
    probe_verify,
)

NERDGRAPH_URL = "https://api.newrelic.com/graphql"
AI_ISSUES_OPT_IN = {"nerd-graph-unsafe-experimental-opt-in": "AiIssues"}
MAX_ENTITY_GUIDS = 25

SYNTHETICS_FIELDS = {
    "uri": "uri",
    "script": "script",
    "domain": "domain",
    "days_until_expiration": "numberDaysToFailBeforeCertExpires",
    "steps": "steps",
    "runtime": "runtime",
    "browsers": "browsers",
    "devices": "devices",
    "advanced_options": "advancedOptions",
}
# kind: (GraphQL suffix, optional fields, create-required fields, scripted locations)
SYNTHETICS_MONITOR_KINDS = {
    "simple": ("SimpleMonitor", ("uri", "advanced_options"), ("uri",), False),
    "simple_browser": (
        "SimpleBrowserMonitor",
        ("uri", "advanced_options", "browsers", "devices", "runtime"),
        ("uri",),
        False,
    ),
    "script_api": ("ScriptApiMonitor", ("script", "runtime"), ("script",), True),
    "script_browser": (
        "ScriptBrowserMonitor",
        ("script", "runtime", "advanced_options", "browsers", "devices"),
        ("script",),
        True,
    ),
    "cert_check": (
        "CertCheckMonitor",
        ("domain", "days_until_expiration", "runtime"),
        ("domain", "days_until_expiration"),
        False,
    ),
    "broken_links": ("BrokenLinksMonitor", ("uri", "runtime"), ("uri",), False),
    "step": (
        "StepMonitor",
        ("steps", "runtime", "advanced_options", "browsers", "devices"),
        ("steps",),
        True,
    ),
}


def _require(params: dict, *names: str) -> None:
    for name in names:
        value = params.get(name)
        if value is None or value == "" or value == [] or value == {}:
            raise ExecutionError(BAD_REQUEST, f"{name} is required")


def _int_param(params: dict, name: str = "account_id") -> int:
    value = params.get(name)
    if isinstance(value, str) and value.isdigit():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a positive integer")
    return value


def _account_ids(values) -> list:
    return [_int_param({"account_id": a}) for a in values or []]


def _dig(data, *keys):
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def _raise_on_errors(result, fallback: str) -> None:
    if not isinstance(result, dict):
        return
    errors = result.get("errors") or []
    if result.get("error"):
        errors = [result["error"], *errors]
    if not errors:
        return
    first = errors[0]
    if isinstance(first, dict):
        message = first.get("description") or first.get("message") or fallback
        code = _payload_error_code(first.get("type"))
    else:
        message = str(first) or fallback
        code = UPSTREAM_ERROR
    raise ExecutionError(code, message)


def _payload_error_code(error_type) -> str:
    error_type = str(error_type or "").upper()
    if "NOT_FOUND" in error_type:
        return NOT_FOUND
    if any(t in error_type for t in ("FORBIDDEN", "UNAUTHORIZED", "ACCESS_DENIED")):
        return INVALID_TOKEN
    if error_type.startswith(("INVALID", "BAD_REQUEST")):
        return BAD_REQUEST
    return UPSTREAM_ERROR


def _pick(params: dict, mapping: dict) -> dict:
    return {
        field: params[name]
        for name, field in mapping.items()
        if params.get(name) is not None
    }


def _tag_list(tags) -> list:
    if not isinstance(tags, dict):
        raise ExecutionError(BAD_REQUEST, "tags must be an object of key to values")
    out = []
    for key, values in tags.items():
        if isinstance(values, str):
            values = [values]
        out.append({"key": key, "values": list(values or [])})
    return out


def _entity_summary(e: dict) -> dict:
    return {
        "guid": e.get("guid"),
        "name": e.get("name"),
        "account_id": e.get("accountId"),
        "entity_type": e.get("entityType"),
        "domain": e.get("domain"),
        "type": e.get("type"),
        "reporting": e.get("reporting"),
        "alert_severity": e.get("alertSeverity"),
        "tags": {t["key"]: t["values"] for t in (e.get("tags") or [])},
    }


def _paged(items_key: str, items: list, page: dict) -> dict:
    result = {items_key: items}
    if (page or {}).get("totalCount") is not None:
        result["total_count"] = page["totalCount"]
    if (page or {}).get("nextCursor"):
        result["next_cursor"] = page["nextCursor"]
    return result


class NewRelicAdapter:
    def __init__(
        self,
        nerdgraph_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.nerdgraph_url = nerdgraph_url or NERDGRAPH_URL
        self.http = HTTPClient(session=session)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "newrelic.get_user": self._get_user,
            "newrelic.nrql.query": self._nrql_query,
            "newrelic.entities.search": self._search_entities,
            "newrelic.entities.get": self._get_entity,
            "newrelic.entities.get_golden_metrics": self._get_golden_metrics,
            "newrelic.dashboards.list": self._list_dashboards,
            "newrelic.dashboards.get": self._get_dashboard,
            "newrelic.dashboards.create": self._create_dashboard,
            "newrelic.dashboards.delete": self._delete_dashboard,
            "newrelic.alerts.list_policies": self._list_alert_policies,
            "newrelic.alerts.list_conditions": self._list_alert_conditions,
            "newrelic.alerts.create_condition": self._create_alert_condition,
            "newrelic.alerts.create_policy": self._create_alert_policy,
            "newrelic.alerts.delete_policy": self._delete_alert_policy,
            "newrelic.alerts.delete_condition": self._delete_alert_condition,
            "newrelic.synthetics.list_monitors": self._list_synthetics_monitors,
            "newrelic.synthetics.get_monitor": self._get_synthetics_monitor,
            "newrelic.workloads.list": self._list_workloads,
            "newrelic.deployments.create_marker": self._create_deployment_marker,
            "newrelic.accounts.list": self._list_accounts,
            "newrelic.accounts.get_organization": self._get_organization,
            "newrelic.nrql.query_accounts": self._nrql_query_accounts,
            "newrelic.entities.get_many": self._get_entities,
            "newrelic.entities.add_tags": self._add_entity_tags,
            "newrelic.entities.replace_tags": self._replace_entity_tags,
            "newrelic.entities.delete_tags": self._delete_entity_tags,
            "newrelic.entities.delete_tag_values": self._delete_entity_tag_values,
            "newrelic.entities.list_relationships": self._list_entity_relationships,
            "newrelic.entities.create_relationship": self._create_entity_relationship,
            "newrelic.entities.delete_relationship": self._delete_entity_relationship,
            "newrelic.dashboards.update": self._update_dashboard,
            "newrelic.dashboards.undelete": self._undelete_dashboard,
            "newrelic.dashboards.update_page": self._update_dashboard_page,
            "newrelic.dashboards.update_widgets": self._update_dashboard_widgets,
            "newrelic.dashboards.create_snapshot_url": self._create_dashboard_snapshot_url,
            "newrelic.alerts.get_policy": self._get_alert_policy,
            "newrelic.alerts.update_policy": self._update_alert_policy,
            "newrelic.alerts.search_conditions": self._search_alert_conditions,
            "newrelic.alerts.get_condition": self._get_alert_condition,
            "newrelic.alerts.update_condition": self._update_alert_condition,
            "newrelic.alerts.create_baseline_condition": self._create_baseline_condition,
            "newrelic.alerts.update_baseline_condition": self._update_baseline_condition,
            "newrelic.alerts.list_muting_rules": self._list_muting_rules,
            "newrelic.alerts.get_muting_rule": self._get_muting_rule,
            "newrelic.alerts.create_muting_rule": self._create_muting_rule,
            "newrelic.alerts.update_muting_rule": self._update_muting_rule,
            "newrelic.alerts.delete_muting_rule": self._delete_muting_rule,
            "newrelic.alerts.list_issues": self._list_issues,
            "newrelic.alerts.list_incidents": self._list_incidents,
            "newrelic.alerts.acknowledge_issue": self._acknowledge_issue,
            "newrelic.alerts.unacknowledge_issue": self._unacknowledge_issue,
            "newrelic.alerts.resolve_issue": self._resolve_issue,
            "newrelic.notifications.list_destinations": self._list_destinations,
            "newrelic.notifications.list_channels": self._list_channels,
            "newrelic.notifications.create_destination": self._create_destination,
            "newrelic.notifications.update_destination": self._update_destination,
            "newrelic.notifications.delete_destination": self._delete_destination,
            "newrelic.notifications.create_channel": self._create_channel,
            "newrelic.notifications.update_channel": self._update_channel,
            "newrelic.notifications.delete_channel": self._delete_channel,
            "newrelic.workflows.list": self._list_workflows,
            "newrelic.workflows.create": self._create_workflow,
            "newrelic.workflows.update": self._update_workflow,
            "newrelic.workflows.delete": self._delete_workflow,
            "newrelic.synthetics.create_simple_monitor": self._create_synthetics_simple_monitor,
            "newrelic.synthetics.update_simple_monitor": self._update_synthetics_simple_monitor,
            "newrelic.synthetics.create_browser_monitor": self._create_synthetics_browser_monitor,
            "newrelic.synthetics.update_browser_monitor": self._update_synthetics_browser_monitor,
            "newrelic.synthetics.create_script_api_monitor": self._create_synthetics_script_api_monitor,
            "newrelic.synthetics.update_script_api_monitor": self._update_synthetics_script_api_monitor,
            "newrelic.synthetics.create_script_browser_monitor": self._create_synthetics_script_browser_monitor,
            "newrelic.synthetics.update_script_browser_monitor": self._update_synthetics_script_browser_monitor,
            "newrelic.synthetics.create_cert_check_monitor": self._create_synthetics_cert_check_monitor,
            "newrelic.synthetics.update_cert_check_monitor": self._update_synthetics_cert_check_monitor,
            "newrelic.synthetics.create_broken_links_monitor": self._create_synthetics_broken_links_monitor,
            "newrelic.synthetics.update_broken_links_monitor": self._update_synthetics_broken_links_monitor,
            "newrelic.synthetics.create_step_monitor": self._create_synthetics_step_monitor,
            "newrelic.synthetics.update_step_monitor": self._update_synthetics_step_monitor,
            "newrelic.synthetics.delete_monitor": self._delete_synthetics_monitor,
            "newrelic.synthetics.get_script": self._get_synthetics_script,
            "newrelic.synthetics.list_private_locations": self._list_private_locations,
            "newrelic.synthetics.create_private_location": self._create_private_location,
            "newrelic.synthetics.update_private_location": self._update_private_location,
            "newrelic.synthetics.delete_private_location": self._delete_private_location,
            "newrelic.synthetics.purge_private_location_queue": self._purge_private_location_queue,
            "newrelic.synthetics.list_secure_credentials": self._list_secure_credentials,
            "newrelic.synthetics.create_secure_credential": self._create_secure_credential,
            "newrelic.synthetics.update_secure_credential": self._update_secure_credential,
            "newrelic.synthetics.delete_secure_credential": self._delete_secure_credential,
            "newrelic.service_levels.list": self._list_service_levels,
            "newrelic.service_levels.create": self._create_service_level,
            "newrelic.service_levels.update": self._update_service_level,
            "newrelic.service_levels.delete": self._delete_service_level,
            "newrelic.workloads.get": self._get_workload,
            "newrelic.workloads.create": self._create_workload,
            "newrelic.workloads.update": self._update_workload,
            "newrelic.workloads.delete": self._delete_workload,
            "newrelic.workloads.duplicate": self._duplicate_workload,
            "newrelic.change_tracking.create_event": self._create_change_event,
            "newrelic.api_keys.list": self._list_api_keys,
            "newrelic.api_keys.get": self._get_api_key,
            "newrelic.api_keys.create": self._create_api_key,
            "newrelic.api_keys.update": self._update_api_key,
            "newrelic.api_keys.delete": self._delete_api_key,
            "newrelic.users.list_authentication_domains": self._list_authentication_domains,
            "newrelic.users.list": self._list_users,
            "newrelic.users.list_groups": self._list_groups,
            "newrelic.users.create": self._create_user,
            "newrelic.users.update": self._update_user,
            "newrelic.users.delete": self._delete_user,
            "newrelic.users.create_group": self._create_group,
            "newrelic.users.update_group": self._update_group,
            "newrelic.users.delete_group": self._delete_group,
            "newrelic.users.add_to_groups": self._add_users_to_groups,
            "newrelic.users.remove_from_groups": self._remove_users_from_groups,
            "newrelic.logs.list_parsing_rules": self._list_parsing_rules,
            "newrelic.logs.create_parsing_rule": self._create_parsing_rule,
            "newrelic.logs.update_parsing_rule": self._update_parsing_rule,
            "newrelic.logs.delete_parsing_rule": self._delete_parsing_rule,
            "newrelic.logs.test_grok": self._test_grok,
            "newrelic.logs.list_data_partition_rules": self._list_data_partition_rules,
            "newrelic.logs.create_data_partition_rule": self._create_data_partition_rule,
            "newrelic.logs.update_data_partition_rule": self._update_data_partition_rule,
            "newrelic.logs.delete_data_partition_rule": self._delete_data_partition_rule,
            "newrelic.logs.list_obfuscation_expressions": self._list_obfuscation_expressions,
            "newrelic.logs.create_obfuscation_expression": self._create_obfuscation_expression,
            "newrelic.logs.update_obfuscation_expression": self._update_obfuscation_expression,
            "newrelic.logs.delete_obfuscation_expression": self._delete_obfuscation_expression,
            "newrelic.logs.list_obfuscation_rules": self._list_obfuscation_rules,
            "newrelic.logs.create_obfuscation_rule": self._create_obfuscation_rule,
            "newrelic.logs.update_obfuscation_rule": self._update_obfuscation_rule,
            "newrelic.logs.delete_obfuscation_rule": self._delete_obfuscation_rule,
            "newrelic.alerts.create_outlier_condition": self._create_outlier_condition,
            "newrelic.alerts.update_outlier_condition": self._update_outlier_condition,
            "newrelic.alerts.list_compound_conditions": self._list_compound_conditions,
            "newrelic.alerts.create_compound_condition": self._create_compound_condition,
            "newrelic.alerts.update_compound_condition": self._update_compound_condition,
            "newrelic.alerts.delete_compound_condition": self._delete_compound_condition,
            "newrelic.synthetics.get_steps": self._get_synthetics_steps,
            "newrelic.synthetics.list_monitor_downtimes": self._list_monitor_downtimes,
            "newrelic.synthetics.create_once_downtime": self._create_once_downtime,
            "newrelic.synthetics.create_daily_downtime": self._create_daily_downtime,
            "newrelic.synthetics.create_weekly_downtime": self._create_weekly_downtime,
            "newrelic.synthetics.create_monthly_downtime": self._create_monthly_downtime,
            "newrelic.synthetics.update_downtime": self._update_downtime,
            "newrelic.synthetics.delete_downtime": self._delete_downtime,
            "newrelic.synthetics.start_automated_test": self._start_automated_test,
            "newrelic.synthetics.get_automated_test_result": self._get_automated_test_result,
            "newrelic.data_management.list_pipeline_cloud_rules": self._list_pipeline_cloud_rules,
            "newrelic.data_management.get_pipeline_cloud_rule": self._get_pipeline_cloud_rule,
            "newrelic.data_management.create_pipeline_cloud_rule": self._create_pipeline_cloud_rule,
            "newrelic.data_management.update_pipeline_cloud_rule": self._update_pipeline_cloud_rule,
            "newrelic.data_management.delete_pipeline_cloud_rule": self._delete_pipeline_cloud_rule,
            "newrelic.data_management.list_limits": self._list_data_limits,
            "newrelic.data_management.create_account_limit": self._create_account_limit,
            "newrelic.data_management.list_events_to_metrics_rules": self._list_e2m_rules,
            "newrelic.data_management.create_events_to_metrics_rule": self._create_e2m_rule,
            "newrelic.data_management.update_events_to_metrics_rule": self._update_e2m_rule,
            "newrelic.data_management.delete_events_to_metrics_rule": self._delete_e2m_rule,
            "newrelic.teams.list": self._list_teams,
            "newrelic.teams.get": self._get_team,
            "newrelic.teams.create": self._create_team,
            "newrelic.teams.update": self._update_team,
            "newrelic.teams.delete": self._delete_team,
            "newrelic.scorecards.list": self._list_scorecards,
            "newrelic.scorecards.get": self._get_scorecard,
            "newrelic.scorecards.create": self._create_scorecard,
            "newrelic.scorecards.update": self._update_scorecard,
            "newrelic.scorecards.delete": self._delete_scorecard,
            "newrelic.scorecards.list_rules": self._list_scorecard_rules,
            "newrelic.scorecards.create_rule": self._create_scorecard_rule,
            "newrelic.scorecards.update_rule": self._update_scorecard_rule,
            "newrelic.scorecards.delete_rule": self._delete_scorecard_rule,
            "newrelic.collections.list": self._list_collections,
            "newrelic.collections.create": self._create_collection,
            "newrelic.collections.update": self._update_collection,
            "newrelic.collections.delete": self._delete_collection,
            "newrelic.collections.list_members": self._list_collection_members,
            "newrelic.collections.add_members": self._add_collection_members,
            "newrelic.collections.remove_members": self._remove_collection_members,
            "newrelic.apm.list_key_transactions": self._list_key_transactions,
            "newrelic.apm.create_key_transaction": self._create_key_transaction,
            "newrelic.apm.update_key_transaction": self._update_key_transaction,
            "newrelic.apm.delete_key_transaction": self._delete_key_transaction,
            "newrelic.apm.create_browser_application": self._create_browser_application,
            "newrelic.apm.enable_browser_monitoring": self._enable_apm_browser,
            "newrelic.apm.update_application_settings": self._update_application_settings,
            "newrelic.apm.delete_application": self._delete_agent_application,
            "newrelic.nrql.list_history": self._list_nrql_history,
            "newrelic.users.list_roles": self._list_roles,
            "newrelic.users.grant_access": self._grant_access,
            "newrelic.users.revoke_access": self._revoke_access,
            "newrelic.cloud.list_linked_accounts": self._list_linked_accounts,
            "newrelic.cloud.get_linked_account": self._get_linked_account,
            "newrelic.cloud.link_aws_account": self._link_aws_account,
            "newrelic.cloud.link_gcp_account": self._link_gcp_account,
            "newrelic.cloud.link_azure_account": self._link_azure_account,
            "newrelic.cloud.rename_account": self._rename_linked_account,
            "newrelic.cloud.unlink_account": self._unlink_cloud_account,
            "newrelic.cloud.configure_integrations": self._configure_cloud_integrations,
            "newrelic.cloud.disable_integrations": self._disable_cloud_integrations,
            "newrelic.tracing.list_trace_observers": self._list_trace_observers,
            "newrelic.tracing.create_trace_observer": self._create_trace_observer,
            "newrelic.tracing.delete_trace_observer": self._delete_trace_observer,
            "newrelic.notebooks.list": self._list_notebooks,
            "newrelic.notebooks.get": self._get_notebook,
            "newrelic.notebooks.delete": self._delete_notebook,
            "newrelic.workflow_automation.get": self._get_workflow_definition,
            "newrelic.workflow_automation.create": self._create_workflow_definition,
            "newrelic.workflow_automation.update": self._update_workflow_definition,
            "newrelic.workflow_automation.delete": self._delete_workflow_definition,
            "newrelic.organization.list_accounts": self._list_org_accounts,
            "newrelic.organization.list_account_shares": self._list_account_shares,
            "newrelic.organization.list_grants": self._list_org_grants,
            "newrelic.accounts.list_managed": self._list_managed_accounts,
            "newrelic.accounts.create": self._create_managed_account,
            "newrelic.accounts.rename": self._rename_managed_account,
            "newrelic.accounts.cancel": self._cancel_managed_account,
            "newrelic.pathpoint.get_flow": self._get_pathpoint_flow,
            "newrelic.pathpoint.create_flow": self._create_pathpoint_flow,
            "newrelic.pathpoint.update_flow": self._update_pathpoint_flow,
            "newrelic.pathpoint.delete_flow": self._delete_pathpoint_flow,
            "newrelic.fleets.list": self._list_fleets,
            "newrelic.fleets.create": self._create_fleet,
            "newrelic.fleets.update": self._update_fleet,
            "newrelic.fleets.delete": self._delete_fleet,
            "newrelic.fleets.list_members": self._list_fleet_members,
            "newrelic.fleets.add_members": self._add_fleet_members,
            "newrelic.fleets.remove_members": self._remove_fleet_members,
            "newrelic.fleets.list_deployments": self._list_fleet_deployments,
            "newrelic.fleets.create_deployment": self._create_fleet_deployment,
            "newrelic.fleets.update_deployment": self._update_fleet_deployment,
            "newrelic.fleets.delete_deployment": self._delete_fleet_deployment,
            "newrelic.fleets.deploy": self._deploy_fleet,
            "newrelic.organization.rename": self._rename_organization,
            "newrelic.organization.update_account_share": self._update_account_share,
            "newrelic.organization.revoke_account_share": self._revoke_account_share,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "newrelic.get_user", credentials)

    def _graphql(
        self,
        query: str,
        variables: dict,
        credentials: dict,
        extra_headers: Optional[dict] = None,
    ) -> dict:
        """Execute a NerdGraph GraphQL query."""
        headers = {
            "Api-Key": credentials["access_token"],
            "Content-Type": "application/json",
            **(extra_headers or {}),
        }
        payload = {"query": query, "variables": variables}
        resp = self.http.post(self.nerdgraph_url, headers=headers, json=payload)

        data = resp.json()
        if "errors" in data and data["errors"]:
            msg = data["errors"][0].get("message", "unknown GraphQL error")
            if "UNAUTHORIZED" in msg.upper() or "FORBIDDEN" in msg.upper():
                raise ExecutionError(INVALID_TOKEN, msg)
            raise ExecutionError(UPSTREAM_ERROR, msg)

        return data.get("data", {})

    # --- Identity / Verify ---

    def _get_user(self, params: dict, credentials: dict) -> dict:
        """Get the authenticated user via NerdGraph ``actor { user { ... } }``."""
        query = """
        query {
          actor {
            user {
              id
              email
              name
            }
          }
        }
        """
        data = self._graphql(query, {}, credentials)
        user = data.get("actor", {}).get("user") or {}
        return {
            "user": {
                "id": user.get("id"),
                "email": user.get("email"),
                "name": user.get("name"),
            }
        }

    # --- NRQL ---

    def _nrql_query(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")
        nrql = params.get("query")
        if not nrql:
            raise ExecutionError(BAD_REQUEST, "query is required")

        query = """
        query($accountId: Int!, $nrql: Nrql!) {
          actor {
            account(id: $accountId) {
              nrql(query: $nrql) {
                results
              }
            }
          }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "nrql": nrql}, credentials
        )

        results = (
            data.get("actor", {}).get("account", {}).get("nrql", {}).get("results", [])
        )
        return {"results": results}

    # --- Entities ---

    def _search_entities(self, params: dict, credentials: dict) -> dict:
        search_query = params.get("query")
        if not search_query:
            raise ExecutionError(BAD_REQUEST, "query is required")

        query = """
        query($query: String!, $cursor: String) {
          actor {
            entitySearch(query: $query) {
              results(cursor: $cursor) {
                entities {
                  guid
                  name
                  entityType
                  domain
                  type
                  reporting
                  alertSeverity
                  tags { key values }
                }
                nextCursor
              }
            }
          }
        }
        """
        variables = {"query": search_query}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]

        data = self._graphql(query, variables, credentials)

        search_results = (
            data.get("actor", {}).get("entitySearch", {}).get("results", {})
        )
        entities = search_results.get("entities", [])
        result = {
            "entities": [
                {
                    "guid": e.get("guid"),
                    "name": e.get("name"),
                    "entity_type": e.get("entityType"),
                    "domain": e.get("domain"),
                    "type": e.get("type"),
                    "reporting": e.get("reporting"),
                    "alert_severity": e.get("alertSeverity"),
                    "tags": {t["key"]: t["values"] for t in (e.get("tags") or [])},
                }
                for e in entities
            ],
        }
        if search_results.get("nextCursor"):
            result["next_cursor"] = search_results["nextCursor"]
        return result

    def _get_entity(self, params: dict, credentials: dict) -> dict:
        guid = params.get("guid")
        if not guid:
            raise ExecutionError(BAD_REQUEST, "guid is required")

        query = """
        query($guid: EntityGuid!) {
          actor {
            entity(guid: $guid) {
              guid
              name
              entityType
              domain
              type
              reporting
              alertSeverity
              tags { key values }
              ... on ApmApplicationEntity {
                applicationId
                language
                runningAgentVersions { minVersion maxVersion }
                settings { apdexTarget }
              }
            }
          }
        }
        """
        data = self._graphql(query, {"guid": guid}, credentials)
        entity = data.get("actor", {}).get("entity")
        if not entity:
            raise ExecutionError(NOT_FOUND, f"entity not found: {guid}")

        result = {
            "guid": entity.get("guid"),
            "name": entity.get("name"),
            "entity_type": entity.get("entityType"),
            "domain": entity.get("domain"),
            "type": entity.get("type"),
            "reporting": entity.get("reporting"),
            "alert_severity": entity.get("alertSeverity"),
            "tags": {t["key"]: t["values"] for t in (entity.get("tags") or [])},
        }
        if entity.get("applicationId"):
            result["application_id"] = entity["applicationId"]
            result["language"] = entity.get("language")
        if entity.get("runningAgentVersions"):
            result["agent_versions"] = entity["runningAgentVersions"]
        if entity.get("settings"):
            result["apdex_target"] = entity["settings"].get("apdexTarget")

        return {"entity": result}

    def _get_golden_metrics(self, params: dict, credentials: dict) -> dict:
        guid = params.get("guid")
        if not guid:
            raise ExecutionError(BAD_REQUEST, "guid is required")

        query = """
        query($guid: EntityGuid!) {
          actor {
            entity(guid: $guid) {
              goldenMetrics {
                metrics {
                  name
                  title
                  unit
                  query
                }
              }
            }
          }
        }
        """
        data = self._graphql(query, {"guid": guid}, credentials)
        entity = data.get("actor", {}).get("entity")
        if not entity:
            raise ExecutionError(NOT_FOUND, f"entity not found: {guid}")

        golden = entity.get("goldenMetrics", {}).get("metrics", [])
        return {
            "metrics": [
                {
                    "name": m.get("name"),
                    "title": m.get("title"),
                    "unit": m.get("unit"),
                    "query": m.get("query"),
                }
                for m in golden
            ],
        }

    # --- Dashboards ---

    def _list_dashboards(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")

        filter_str = params.get("filter", "")
        search_query = f"type = 'DASHBOARD' AND accountId = {account_id}"
        if filter_str:
            search_query += f" AND name LIKE '{filter_str}'"

        query = """
        query($query: String!, $cursor: String) {
          actor {
            entitySearch(query: $query) {
              results(cursor: $cursor) {
                entities {
                  guid
                  name
                  ... on DashboardEntityOutline {
                    dashboardParentGuid
                    permissions
                    owner { email }
                    createdAt
                    updatedAt
                  }
                }
                nextCursor
              }
            }
          }
        }
        """
        variables = {"query": search_query}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]

        data = self._graphql(query, variables, credentials)

        search_results = (
            data.get("actor", {}).get("entitySearch", {}).get("results", {})
        )
        entities = search_results.get("entities", [])
        result = {
            "dashboards": [
                {
                    "guid": e.get("guid"),
                    "name": e.get("name"),
                    "permissions": e.get("permissions"),
                    "owner_email": (e.get("owner") or {}).get("email"),
                    "created_at": e.get("createdAt"),
                    "updated_at": e.get("updatedAt"),
                }
                for e in entities
            ],
        }
        if search_results.get("nextCursor"):
            result["next_cursor"] = search_results["nextCursor"]
        return result

    def _get_dashboard(self, params: dict, credentials: dict) -> dict:
        guid = params.get("guid")
        if not guid:
            raise ExecutionError(BAD_REQUEST, "guid is required")

        query = """
        query($guid: EntityGuid!) {
          actor {
            entity(guid: $guid) {
              ... on DashboardEntity {
                guid
                name
                description
                permissions
                owner { email }
                createdAt
                updatedAt
                pages {
                  guid
                  name
                  widgets {
                    id
                    title
                    visualization { id }
                    layout { column row width height }
                    rawConfiguration
                  }
                }
              }
            }
          }
        }
        """
        data = self._graphql(query, {"guid": guid}, credentials)
        entity = data.get("actor", {}).get("entity")
        if not entity or not entity.get("guid"):
            raise ExecutionError(NOT_FOUND, f"dashboard not found: {guid}")

        pages = []
        for page in entity.get("pages") or []:
            widgets = []
            for w in page.get("widgets") or []:
                widgets.append(
                    {
                        "id": w.get("id"),
                        "title": w.get("title"),
                        "visualization": (w.get("visualization") or {}).get("id"),
                        "layout": w.get("layout"),
                        "configuration": w.get("rawConfiguration"),
                    }
                )
            pages.append(
                {
                    "guid": page.get("guid"),
                    "name": page.get("name"),
                    "widgets": widgets,
                }
            )

        return {
            "dashboard": {
                "guid": entity.get("guid"),
                "name": entity.get("name"),
                "description": entity.get("description"),
                "permissions": entity.get("permissions"),
                "owner_email": (entity.get("owner") or {}).get("email"),
                "created_at": entity.get("createdAt"),
                "updated_at": entity.get("updatedAt"),
                "pages": pages,
            },
        }

    def _create_dashboard(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        pages = params.get("pages")
        if not pages:
            raise ExecutionError(BAD_REQUEST, "pages is required")

        permissions = params.get("permissions", "PUBLIC_READ_WRITE")

        query = """
        mutation($accountId: Int!, $dashboard: DashboardInput!) {
          dashboardCreate(accountId: $accountId, dashboard: $dashboard) {
            entityResult {
              guid
              name
            }
            errors {
              description
              type
            }
          }
        }
        """
        dashboard_input = {
            "name": name,
            "permissions": permissions,
            "pages": pages,
        }
        if params.get("description"):
            dashboard_input["description"] = params["description"]

        data = self._graphql(
            query, {"accountId": account_id, "dashboard": dashboard_input}, credentials
        )

        result = data.get("dashboardCreate", {})
        errors = result.get("errors")
        if errors:
            raise ExecutionError(
                UPSTREAM_ERROR,
                errors[0].get("description", "dashboard creation failed"),
            )

        entity = result.get("entityResult", {})
        return {
            "dashboard": {
                "guid": entity.get("guid"),
                "name": entity.get("name"),
            },
        }

    def _delete_dashboard(self, params: dict, credentials: dict) -> dict:
        guid = params.get("guid")
        if not guid:
            raise ExecutionError(BAD_REQUEST, "guid is required")

        query = """
        mutation($guid: EntityGuid!) {
          dashboardDelete(guid: $guid) {
            status
            errors {
              description
              type
            }
          }
        }
        """
        data = self._graphql(query, {"guid": guid}, credentials)

        result = data.get("dashboardDelete", {})
        errors = result.get("errors")
        if errors:
            raise ExecutionError(
                UPSTREAM_ERROR,
                errors[0].get("description", "dashboard deletion failed"),
            )

        return {"deleted": True, "guid": guid}

    # --- Alerts ---

    def _list_alert_policies(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")

        query = """
        query($accountId: Int!, $cursor: String) {
          actor {
            account(id: $accountId) {
              alerts {
                policiesSearch(cursor: $cursor) {
                  policies {
                    id
                    name
                    incidentPreference
                  }
                  nextCursor
                  totalCount
                }
              }
            }
          }
        }
        """
        variables = {"accountId": account_id}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]

        data = self._graphql(query, variables, credentials)

        search = (
            data.get("actor", {})
            .get("account", {})
            .get("alerts", {})
            .get("policiesSearch", {})
        )
        policies = search.get("policies", [])
        result = {
            "policies": [
                {
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "incident_preference": p.get("incidentPreference"),
                }
                for p in policies
            ],
            "total_count": search.get("totalCount"),
        }
        if search.get("nextCursor"):
            result["next_cursor"] = search["nextCursor"]
        return result

    def _list_alert_conditions(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")
        policy_id = params.get("policy_id")
        if not policy_id:
            raise ExecutionError(BAD_REQUEST, "policy_id is required")

        query = """
        query($accountId: Int!, $searchCriteria: AlertsNrqlConditionsSearchCriteriaInput, $cursor: String) {
          actor {
            account(id: $accountId) {
              alerts {
                nrqlConditionsSearch(searchCriteria: $searchCriteria, cursor: $cursor) {
                  nrqlConditions {
                    id
                    name
                    enabled
                    nrql { query }
                    terms { threshold thresholdDuration thresholdOccurrences operator priority }
                  }
                  nextCursor
                  totalCount
                }
              }
            }
          }
        }
        """
        variables = {
            "accountId": account_id,
            "searchCriteria": {"policyId": policy_id},
        }
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]

        data = self._graphql(query, variables, credentials)

        search = (
            data.get("actor", {})
            .get("account", {})
            .get("alerts", {})
            .get("nrqlConditionsSearch", {})
        )
        conditions = search.get("nrqlConditions", [])
        result = {
            "conditions": [
                {
                    "id": c.get("id"),
                    "name": c.get("name"),
                    "enabled": c.get("enabled"),
                    "nrql_query": (c.get("nrql") or {}).get("query"),
                    "terms": c.get("terms", []),
                }
                for c in conditions
            ],
            "total_count": search.get("totalCount"),
        }
        if search.get("nextCursor"):
            result["next_cursor"] = search["nextCursor"]
        return result

    def _create_alert_condition(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")
        policy_id = params.get("policy_id")
        if not policy_id:
            raise ExecutionError(BAD_REQUEST, "policy_id is required")
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        nrql_query = params.get("nrql_query")
        if not nrql_query:
            raise ExecutionError(BAD_REQUEST, "nrql_query is required")
        terms = params.get("terms")
        if not terms:
            raise ExecutionError(BAD_REQUEST, "terms is required")

        query = """
        mutation($accountId: Int!, $policyId: ID!, $condition: AlertsNrqlConditionStaticInput!) {
          alertsNrqlConditionStaticCreate(
            accountId: $accountId
            policyId: $policyId
            condition: $condition
          ) {
            id
            name
            enabled
            nrql { query }
          }
        }
        """
        condition_input = {
            "name": name,
            "enabled": params.get("enabled", True),
            "nrql": {"query": nrql_query},
            "terms": terms,
        }
        if params.get("description"):
            condition_input["description"] = params["description"]

        data = self._graphql(
            query,
            {
                "accountId": account_id,
                "policyId": policy_id,
                "condition": condition_input,
            },
            credentials,
        )

        condition = data.get("alertsNrqlConditionStaticCreate", {})
        return {
            "condition": {
                "id": condition.get("id"),
                "name": condition.get("name"),
                "enabled": condition.get("enabled"),
                "nrql_query": (condition.get("nrql") or {}).get("query"),
            },
        }

    # --- Alerts (extended) ---

    def _create_alert_policy(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")

        query = """
        mutation($accountId: Int!, $policy: AlertsPolicyInput!) {
          alertsPolicyCreate(accountId: $accountId, policy: $policy) {
            id
            name
            incidentPreference
          }
        }
        """
        policy_input = {
            "name": name,
            "incidentPreference": params.get("incident_preference", "PER_POLICY"),
        }
        data = self._graphql(
            query, {"accountId": account_id, "policy": policy_input}, credentials
        )
        result = data.get("alertsPolicyCreate", {}) or {}
        return {
            "policy": {
                "id": result.get("id"),
                "name": result.get("name"),
                "incident_preference": result.get("incidentPreference"),
            }
        }

    def _delete_alert_policy(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")
        policy_id = params.get("policy_id")
        if not policy_id:
            raise ExecutionError(BAD_REQUEST, "policy_id is required")

        query = """
        mutation($accountId: Int!, $id: ID!) {
          alertsPolicyDelete(accountId: $accountId, id: $id) {
            id
          }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": policy_id}, credentials
        )
        result = data.get("alertsPolicyDelete", {}) or {}
        return {"deleted": True, "policy_id": result.get("id") or policy_id}

    def _delete_alert_condition(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")
        condition_id = params.get("condition_id")
        if not condition_id:
            raise ExecutionError(BAD_REQUEST, "condition_id is required")

        query = """
        mutation($accountId: Int!, $id: ID!) {
          alertsConditionDelete(accountId: $accountId, id: $id) {
            id
          }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": condition_id}, credentials
        )
        result = data.get("alertsConditionDelete", {}) or {}
        return {"deleted": True, "condition_id": result.get("id") or condition_id}

    # --- Synthetics ---

    def _list_synthetics_monitors(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")

        search_query = (
            f"domain = 'SYNTH' AND type = 'MONITOR' AND accountId = {account_id}"
        )

        query = """
        query($query: String!, $cursor: String) {
          actor {
            entitySearch(query: $query) {
              results(cursor: $cursor) {
                entities {
                  guid
                  name
                  entityType
                  ... on SyntheticMonitorEntityOutline {
                    monitorType
                    period
                    monitorSummary { status locationsRunning locationsFailing }
                  }
                }
                nextCursor
              }
            }
          }
        }
        """
        variables = {"query": search_query}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]

        data = self._graphql(query, variables, credentials)
        results = data.get("actor", {}).get("entitySearch", {}).get("results", {}) or {}
        entities = results.get("entities", [])

        result = {
            "monitors": [
                {
                    "guid": e.get("guid"),
                    "name": e.get("name"),
                    "type": e.get("monitorType"),
                    "period": e.get("period"),
                    "status": (e.get("monitorSummary") or {}).get("status"),
                    "locations_running": (e.get("monitorSummary") or {}).get(
                        "locationsRunning"
                    ),
                    "locations_failing": (e.get("monitorSummary") or {}).get(
                        "locationsFailing"
                    ),
                }
                for e in entities
            ]
        }
        if results.get("nextCursor"):
            result["next_cursor"] = results["nextCursor"]
        return result

    def _get_synthetics_monitor(self, params: dict, credentials: dict) -> dict:
        guid = params.get("guid")
        if not guid:
            raise ExecutionError(BAD_REQUEST, "guid is required")

        query = """
        query($guid: EntityGuid!) {
          actor {
            entity(guid: $guid) {
              guid
              name
              entityType
              ... on SyntheticMonitorEntity {
                monitorType
                period
                monitoredUrl
                monitorSummary { status locationsRunning locationsFailing }
              }
            }
          }
        }
        """
        data = self._graphql(query, {"guid": guid}, credentials)
        entity = data.get("actor", {}).get("entity")
        if not entity:
            raise ExecutionError(NOT_FOUND, f"monitor not found: {guid}")

        return {
            "monitor": {
                "guid": entity.get("guid"),
                "name": entity.get("name"),
                "type": entity.get("monitorType"),
                "period": entity.get("period"),
                "monitored_url": entity.get("monitoredUrl"),
                "status": (entity.get("monitorSummary") or {}).get("status"),
                "locations_running": (entity.get("monitorSummary") or {}).get(
                    "locationsRunning"
                ),
                "locations_failing": (entity.get("monitorSummary") or {}).get(
                    "locationsFailing"
                ),
            }
        }

    # --- Workloads ---

    def _list_workloads(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        if not account_id:
            raise ExecutionError(BAD_REQUEST, "account_id is required")

        query = """
        query($accountId: Int!) {
          actor {
            account(id: $accountId) {
              workload {
                collections {
                  guid
                  name
                  description
                  permalink
                  createdAt
                  updatedAt
                }
              }
            }
          }
        }
        """
        data = self._graphql(query, {"accountId": account_id}, credentials)
        collections = (
            data.get("actor", {})
            .get("account", {})
            .get("workload", {})
            .get("collections", [])
        )
        return {
            "workloads": [
                {
                    "guid": w.get("guid"),
                    "name": w.get("name"),
                    "description": w.get("description"),
                    "permalink": w.get("permalink"),
                    "created_at": w.get("createdAt"),
                    "updated_at": w.get("updatedAt"),
                }
                for w in collections
            ]
        }

    # --- Deployments ---

    def _create_deployment_marker(self, params: dict, credentials: dict) -> dict:
        entity_guid = params.get("entity_guid")
        if not entity_guid:
            raise ExecutionError(BAD_REQUEST, "entity_guid is required")
        version = params.get("version")
        if not version:
            raise ExecutionError(BAD_REQUEST, "version is required")

        query = """
        mutation($deployment: ChangeTrackingDeploymentInput!) {
          changeTrackingCreateDeployment(deployment: $deployment) {
            deployment {
              deploymentId
              entityGuid
              version
              description
              timestamp
            }
          }
        }
        """
        deployment_input = {
            "entityGuid": entity_guid,
            "version": version,
        }
        if params.get("description"):
            deployment_input["description"] = params["description"]
        if params.get("user"):
            deployment_input["user"] = params["user"]
        if params.get("commit"):
            deployment_input["commit"] = params["commit"]

        data = self._graphql(query, {"deployment": deployment_input}, credentials)

        deployment = data.get("changeTrackingCreateDeployment", {}).get(
            "deployment", {}
        )
        return {
            "deployment": {
                "deployment_id": deployment.get("deploymentId"),
                "entity_guid": deployment.get("entityGuid"),
                "version": deployment.get("version"),
                "description": deployment.get("description"),
                "timestamp": deployment.get("timestamp"),
            },
        }

    # --- Accounts ---

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        query = """
        query {
          actor {
            accounts {
              id
              name
            }
          }
        }
        """
        data = self._graphql(query, {}, credentials)
        accounts = _dig(data, "actor", "accounts") or []
        return {
            "accounts": [{"id": a.get("id"), "name": a.get("name")} for a in accounts]
        }

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        query = """
        query {
          actor {
            organization {
              id
              name
            }
          }
        }
        """
        data = self._graphql(query, {}, credentials)
        org = _dig(data, "actor", "organization") or {}
        return {"organization": {"id": org.get("id"), "name": org.get("name")}}

    def _nrql_query_accounts(self, params: dict, credentials: dict) -> dict:
        _require(params, "account_ids", "query")
        account_ids = params["account_ids"]
        if not isinstance(account_ids, list):
            raise ExecutionError(BAD_REQUEST, "account_ids must be a list")
        ids = [_int_param({"account_id": a}) for a in account_ids]

        query = """
        query($accountIds: [Int!]!, $nrql: Nrql!, $timeout: Seconds) {
          actor {
            nrql(accounts: $accountIds, query: $nrql, timeout: $timeout) {
              results
              metadata { eventTypes facets messages }
            }
          }
        }
        """
        variables = {"accountIds": ids, "nrql": params["query"]}
        if params.get("timeout"):
            variables["timeout"] = _int_param(params, "timeout")
        data = self._graphql(query, variables, credentials)
        nrql = _dig(data, "actor", "nrql") or {}
        return {
            "results": nrql.get("results") or [],
            "metadata": nrql.get("metadata"),
        }

    # --- Entities (extended) ---

    def _get_entities(self, params: dict, credentials: dict) -> dict:
        _require(params, "guids")
        guids = params["guids"]
        if not isinstance(guids, list) or len(guids) > MAX_ENTITY_GUIDS:
            raise ExecutionError(
                BAD_REQUEST, f"guids must be a list of at most {MAX_ENTITY_GUIDS}"
            )

        query = """
        query($guids: [EntityGuid]!) {
          actor {
            entities(guids: $guids) {
              guid
              name
              accountId
              entityType
              domain
              type
              reporting
              alertSeverity
              tags { key values }
            }
          }
        }
        """
        data = self._graphql(query, {"guids": guids}, credentials)
        entities = _dig(data, "actor", "entities") or []
        return {"entities": [_entity_summary(e) for e in entities if e]}

    def _tagging(
        self,
        mutation: str,
        arg: str,
        arg_type: str,
        value,
        guid: str,
        credentials: dict,
    ) -> None:
        query = f"""
        mutation($guid: EntityGuid!, ${arg}: {arg_type}) {{
          {mutation}(guid: $guid, {arg}: ${arg}) {{
            errors {{ message type }}
          }}
        }}
        """
        data = self._graphql(query, {"guid": guid, arg: value}, credentials)
        _raise_on_errors(data.get(mutation), f"{mutation} failed")

    def _add_entity_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid", "tags")
        self._tagging(
            "taggingAddTagsToEntity",
            "tags",
            "[TaggingTagInput!]!",
            _tag_list(params["tags"]),
            params["guid"],
            credentials,
        )
        return {"updated": True, "guid": params["guid"]}

    def _replace_entity_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid", "tags")
        self._tagging(
            "taggingReplaceTagsOnEntity",
            "tags",
            "[TaggingTagInput!]!",
            _tag_list(params["tags"]),
            params["guid"],
            credentials,
        )
        return {"updated": True, "guid": params["guid"]}

    def _delete_entity_tags(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid", "keys")
        self._tagging(
            "taggingDeleteTagFromEntity",
            "tagKeys",
            "[String!]!",
            list(params["keys"]),
            params["guid"],
            credentials,
        )
        return {"deleted": True, "guid": params["guid"], "keys": list(params["keys"])}

    def _delete_entity_tag_values(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid", "tags")
        tag_values = [
            {"key": t["key"], "value": v}
            for t in _tag_list(params["tags"])
            for v in t["values"]
        ]
        self._tagging(
            "taggingDeleteTagValuesFromEntity",
            "tagValues",
            "[TaggingTagValueInput!]!",
            tag_values,
            params["guid"],
            credentials,
        )
        return {"deleted": True, "guid": params["guid"]}

    def _list_entity_relationships(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        query($guid: EntityGuid!, $cursor: String) {
          actor {
            entity(guid: $guid) {
              relatedEntities(cursor: $cursor) {
                results {
                  type
                  createdAt
                  source { guid accountId entity { name type domain } }
                  target { guid accountId entity { name type domain } }
                }
                nextCursor
              }
            }
          }
        }
        """
        variables = {"guid": params["guid"]}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        entity = _dig(data, "actor", "entity")
        if not entity:
            raise ExecutionError(NOT_FOUND, f"entity not found: {params['guid']}")
        related = entity.get("relatedEntities") or {}

        def vertex(v):
            v = v or {}
            inner = v.get("entity") or {}
            return {
                "guid": v.get("guid"),
                "account_id": v.get("accountId"),
                "name": inner.get("name"),
                "type": inner.get("type"),
                "domain": inner.get("domain"),
            }

        relationships = [
            {
                "type": r.get("type"),
                "created_at": r.get("createdAt"),
                "source": vertex(r.get("source")),
                "target": vertex(r.get("target")),
            }
            for r in related.get("results") or []
        ]
        return _paged("relationships", relationships, related)

    def _entity_relationship(
        self, mutation: str, type_decl: str, params: dict, credentials: dict
    ) -> dict:
        query = f"""
        mutation($sourceEntityGuid: EntityGuid!, $targetEntityGuid: EntityGuid!, $type: {type_decl}) {{
          {mutation}(sourceEntityGuid: $sourceEntityGuid, targetEntityGuid: $targetEntityGuid, type: $type) {{
            errors {{ message type }}
          }}
        }}
        """
        variables = {
            "sourceEntityGuid": params["source_guid"],
            "targetEntityGuid": params["target_guid"],
        }
        if params.get("type"):
            variables["type"] = params["type"]
        data = self._graphql(query, variables, credentials)
        _raise_on_errors(data.get(mutation), f"{mutation} failed")
        return {
            "source_guid": params["source_guid"],
            "target_guid": params["target_guid"],
            "type": params.get("type"),
        }

    def _create_entity_relationship(self, params: dict, credentials: dict) -> dict:
        _require(params, "source_guid", "target_guid", "type")
        result = self._entity_relationship(
            "entityRelationshipUserDefinedCreateOrReplace",
            "EntityRelationshipEdgeType!",
            params,
            credentials,
        )
        return {"relationship": result}

    def _delete_entity_relationship(self, params: dict, credentials: dict) -> dict:
        _require(params, "source_guid", "target_guid")
        result = self._entity_relationship(
            "entityRelationshipUserDefinedDelete",
            "EntityRelationshipEdgeType",
            params,
            credentials,
        )
        return {"deleted": True, **result}

    # --- Dashboards (extended) ---

    @staticmethod
    def _widget_input(widget) -> dict:
        if not isinstance(widget, dict):
            raise ExecutionError(BAD_REQUEST, "each widget must be an object")
        widget = {k: v for k, v in widget.items() if v is not None}
        if isinstance(widget.get("visualization"), str):
            widget["visualization"] = {"id": widget["visualization"]}
            if "configuration" in widget and "rawConfiguration" not in widget:
                widget["rawConfiguration"] = widget.pop("configuration")
        return widget

    def _widget_inputs(self, widgets) -> list:
        if not isinstance(widgets, list):
            raise ExecutionError(BAD_REQUEST, "widgets must be a list")
        return [self._widget_input(w) for w in widgets]

    def _page_inputs(self, pages) -> list:
        if not isinstance(pages, list):
            raise ExecutionError(BAD_REQUEST, "pages must be a list")
        out = []
        for page in pages:
            if not isinstance(page, dict):
                raise ExecutionError(BAD_REQUEST, "each page must be an object")
            page = {k: v for k, v in page.items() if v is not None}
            page["widgets"] = self._widget_inputs(page.get("widgets") or [])
            out.append(page)
        return out

    def _dashboard_permissions(self, guid: str, credentials: dict) -> str:
        query = """
        query($guid: EntityGuid!) {
          actor { entity(guid: $guid) { ... on DashboardEntity { permissions } } }
        }
        """
        data = self._graphql(query, {"guid": guid}, credentials)
        permissions = _dig(data, "actor", "entity", "permissions")
        if not permissions:
            raise ExecutionError(NOT_FOUND, f"dashboard not found: {guid}")
        return permissions

    def _update_dashboard(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid", "name", "pages")
        pages = self._page_inputs(params["pages"])
        permissions = params.get("permissions") or self._dashboard_permissions(
            params["guid"], credentials
        )
        query = """
        mutation($guid: EntityGuid!, $dashboard: DashboardInput!) {
          dashboardUpdate(guid: $guid, dashboard: $dashboard) {
            entityResult { guid name updatedAt }
            errors { description type }
          }
        }
        """
        dashboard = {
            "name": params["name"],
            "permissions": permissions,
            "pages": pages,
            **_pick(params, {"description": "description", "variables": "variables"}),
        }
        data = self._graphql(
            query, {"guid": params["guid"], "dashboard": dashboard}, credentials
        )
        result = data.get("dashboardUpdate") or {}
        _raise_on_errors(result, "dashboard update failed")
        entity = result.get("entityResult") or {}
        return {
            "dashboard": {
                "guid": entity.get("guid"),
                "name": entity.get("name"),
                "updated_at": entity.get("updatedAt"),
            }
        }

    def _undelete_dashboard(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          dashboardUndelete(guid: $guid) {
            errors { description type }
          }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        _raise_on_errors(data.get("dashboardUndelete"), "dashboard undelete failed")
        return {"restored": True, "guid": params["guid"]}

    def _update_dashboard_page(self, params: dict, credentials: dict) -> dict:
        _require(params, "page_guid", "name")
        if not isinstance(params.get("widgets"), list):
            raise ExecutionError(BAD_REQUEST, "widgets is required")
        query = """
        mutation($guid: EntityGuid!, $page: DashboardUpdatePageInput!) {
          dashboardUpdatePage(guid: $guid, page: $page) {
            errors { description type }
          }
        }
        """
        page = {
            "name": params["name"],
            "widgets": self._widget_inputs(params["widgets"]),
            **_pick(params, {"description": "description"}),
        }
        data = self._graphql(
            query, {"guid": params["page_guid"], "page": page}, credentials
        )
        _raise_on_errors(data.get("dashboardUpdatePage"), "page update failed")
        return {"updated": True, "page_guid": params["page_guid"]}

    def _update_dashboard_widgets(self, params: dict, credentials: dict) -> dict:
        _require(params, "page_guid", "widgets")
        query = """
        mutation($guid: EntityGuid!, $widgets: [DashboardUpdateWidgetInput!]!) {
          dashboardUpdateWidgetsInPage(guid: $guid, widgets: $widgets) {
            errors { description type }
          }
        }
        """
        data = self._graphql(
            query,
            {
                "guid": params["page_guid"],
                "widgets": self._widget_inputs(params["widgets"]),
            },
            credentials,
        )
        _raise_on_errors(
            data.get("dashboardUpdateWidgetsInPage"), "widget update failed"
        )
        return {"updated": True, "page_guid": params["page_guid"]}

    def _create_dashboard_snapshot_url(self, params: dict, credentials: dict) -> dict:
        _require(params, "page_guid")
        query = """
        mutation($guid: EntityGuid!) {
          dashboardCreateSnapshotUrl(guid: $guid)
        }
        """
        data = self._graphql(query, {"guid": params["page_guid"]}, credentials)
        url = data.get("dashboardCreateSnapshotUrl")
        if not url:
            raise ExecutionError(UPSTREAM_ERROR, "no snapshot URL returned")
        return {"url": url, "page_guid": params["page_guid"]}

    # --- Alerts: policies and NRQL conditions ---

    _POLICY_FIELDS = "id name incidentPreference accountId entityGuid"

    _CONDITION_FIELDS = """
        id
        name
        enabled
        description
        policyId
        runbookUrl
        type
        entityGuid
        violationTimeLimitSeconds
        nrql { query dataAccountId }
        terms { threshold thresholdDuration thresholdOccurrences operator priority }
        signal { aggregationWindow aggregationMethod aggregationDelay fillOption fillValue slideBy }
        expiration { expirationDuration closeViolationsOnExpiration openViolationOnExpiration }
        ... on AlertsNrqlBaselineCondition { baselineDirection }
        ... on AlertsNrqlOutlierCondition {
          outlierConfiguration {
            ... on AlertsOutlierDbScanConfiguration {
              algorithm epsilon minimumPoints evaluationGroupFacet
            }
          }
        }
    """

    @staticmethod
    def _policy(p: dict) -> dict:
        return {
            "id": p.get("id"),
            "name": p.get("name"),
            "incident_preference": p.get("incidentPreference"),
            "account_id": p.get("accountId"),
            "entity_guid": p.get("entityGuid"),
        }

    @staticmethod
    def _condition(c: dict) -> dict:
        result = {
            "id": c.get("id"),
            "name": c.get("name"),
            "enabled": c.get("enabled"),
            "description": c.get("description"),
            "policy_id": c.get("policyId"),
            "type": c.get("type"),
            "runbook_url": c.get("runbookUrl"),
            "entity_guid": c.get("entityGuid"),
            "nrql_query": (c.get("nrql") or {}).get("query"),
            "terms": c.get("terms") or [],
            "signal": c.get("signal"),
            "expiration": c.get("expiration"),
            "violation_time_limit_seconds": c.get("violationTimeLimitSeconds"),
        }
        if c.get("baselineDirection"):
            result["baseline_direction"] = c["baselineDirection"]
        if c.get("outlierConfiguration"):
            result["outlier_configuration"] = c["outlierConfiguration"]
        return result

    @staticmethod
    def _condition_input(params: dict) -> dict:
        condition = _pick(
            params,
            {
                "name": "name",
                "enabled": "enabled",
                "description": "description",
                "terms": "terms",
                "runbook_url": "runbookUrl",
                "violation_time_limit_seconds": "violationTimeLimitSeconds",
                "signal": "signal",
                "expiration": "expiration",
                "baseline_direction": "baselineDirection",
                "title_template": "titleTemplate",
            },
        )
        if params.get("nrql_query"):
            condition["nrql"] = {"query": params["nrql_query"]}
        if params.get("outlier_configuration"):
            condition["outlierConfiguration"] = {
                "dbscan": params["outlier_configuration"]
            }
        return condition

    def _get_alert_policy(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "policy_id")
        query = f"""
        query($accountId: Int!, $id: ID!) {{
          actor {{
            account(id: $accountId) {{
              alerts {{
                policy(id: $id) {{ {self._POLICY_FIELDS} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": params["policy_id"]}, credentials
        )
        policy = _dig(data, "actor", "account", "alerts", "policy")
        if not policy:
            raise ExecutionError(NOT_FOUND, f"policy not found: {params['policy_id']}")
        return {"policy": self._policy(policy)}

    def _update_alert_policy(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "policy_id")
        policy = _pick(
            params, {"name": "name", "incident_preference": "incidentPreference"}
        )
        if not policy:
            raise ExecutionError(BAD_REQUEST, "name or incident_preference is required")
        query = f"""
        mutation($accountId: Int!, $id: ID!, $policy: AlertsPolicyUpdateInput!) {{
          alertsPolicyUpdate(accountId: $accountId, id: $id, policy: $policy) {{
            {self._POLICY_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "id": params["policy_id"], "policy": policy},
            credentials,
        )
        return {"policy": self._policy(data.get("alertsPolicyUpdate") or {})}

    def _search_alert_conditions(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        criteria = _pick(
            params,
            {
                "policy_id": "policyId",
                "name": "name",
                "name_like": "nameLike",
                "query": "query",
                "query_like": "queryLike",
            },
        )
        query = f"""
        query($accountId: Int!, $searchCriteria: AlertsNrqlConditionsSearchCriteriaInput, $cursor: String) {{
          actor {{
            account(id: $accountId) {{
              alerts {{
                nrqlConditionsSearch(searchCriteria: $searchCriteria, cursor: $cursor) {{
                  nrqlConditions {{ {self._CONDITION_FIELDS} }}
                  nextCursor
                  totalCount
                }}
              }}
            }}
          }}
        }}
        """
        variables = {"accountId": account_id, "searchCriteria": criteria}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        search = _dig(data, "actor", "account", "alerts", "nrqlConditionsSearch") or {}
        conditions = [self._condition(c) for c in search.get("nrqlConditions") or []]
        return _paged("conditions", conditions, search)

    def _get_alert_condition(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "condition_id")
        query = f"""
        query($accountId: Int!, $id: ID!) {{
          actor {{
            account(id: $accountId) {{
              alerts {{
                nrqlCondition(id: $id) {{ {self._CONDITION_FIELDS} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": params["condition_id"]}, credentials
        )
        condition = _dig(data, "actor", "account", "alerts", "nrqlCondition")
        if not condition:
            raise ExecutionError(
                NOT_FOUND, f"condition not found: {params['condition_id']}"
            )
        return {"condition": self._condition(condition)}

    def _condition_mutation(
        self,
        mutation: str,
        input_type: str,
        target: str,
        params: dict,
        credentials: dict,
    ) -> dict:
        account_id = _int_param(params)
        target_var = "policyId" if target == "policy_id" else "id"
        query = f"""
        mutation($accountId: Int!, ${target_var}: ID!, $condition: {input_type}!) {{
          {mutation}(accountId: $accountId, {target_var}: ${target_var}, condition: $condition) {{
            {self._CONDITION_FIELDS}
          }}
        }}
        """
        variables = {
            "accountId": account_id,
            target_var: params[target],
            "condition": self._condition_input(params),
        }
        data = self._graphql(query, variables, credentials)
        return {"condition": self._condition(data.get(mutation) or {})}

    def _update_alert_condition(self, params: dict, credentials: dict) -> dict:
        _require(params, "condition_id")
        return self._condition_mutation(
            "alertsNrqlConditionStaticUpdate",
            "AlertsNrqlConditionUpdateStaticInput",
            "condition_id",
            params,
            credentials,
        )

    def _create_baseline_condition(self, params: dict, credentials: dict) -> dict:
        _require(
            params, "policy_id", "name", "nrql_query", "terms", "baseline_direction"
        )
        params = {"enabled": True, **params}
        return self._condition_mutation(
            "alertsNrqlConditionBaselineCreate",
            "AlertsNrqlConditionBaselineInput",
            "policy_id",
            params,
            credentials,
        )

    def _update_baseline_condition(self, params: dict, credentials: dict) -> dict:
        _require(params, "condition_id")
        return self._condition_mutation(
            "alertsNrqlConditionBaselineUpdate",
            "AlertsNrqlConditionUpdateBaselineInput",
            "condition_id",
            params,
            credentials,
        )

    # --- Alerts: muting rules ---

    _MUTING_RULE_FIELDS = """
        id
        accountId
        name
        description
        enabled
        actionOnMutingRuleWindowEnded
        createdAt
        updatedAt
        condition { operator conditions { attribute operator values } }
        schedule {
          startTime endTime timeZone repeat endRepeat repeatCount weeklyRepeatDays
        }
    """

    @staticmethod
    def _muting_rule_input(params: dict) -> dict:
        return _pick(
            params,
            {
                "name": "name",
                "description": "description",
                "enabled": "enabled",
                "condition": "condition",
                "schedule": "schedule",
                "action_on_window_ended": "actionOnMutingRuleWindowEnded",
            },
        )

    def _list_muting_rules(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = f"""
        query($accountId: Int!) {{
          actor {{
            account(id: $accountId) {{
              alerts {{
                mutingRules {{ {self._MUTING_RULE_FIELDS} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(query, {"accountId": account_id}, credentials)
        rules = _dig(data, "actor", "account", "alerts", "mutingRules") or []
        return {"muting_rules": rules}

    def _get_muting_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        query = f"""
        query($accountId: Int!, $id: ID!) {{
          actor {{
            account(id: $accountId) {{
              alerts {{
                mutingRule(id: $id) {{ {self._MUTING_RULE_FIELDS} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": params["rule_id"]}, credentials
        )
        rule = _dig(data, "actor", "account", "alerts", "mutingRule")
        if not rule:
            raise ExecutionError(
                NOT_FOUND, f"muting rule not found: {params['rule_id']}"
            )
        return {"muting_rule": rule}

    def _create_muting_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name", "condition")
        rule = {"enabled": True, **self._muting_rule_input(params)}
        query = f"""
        mutation($accountId: Int!, $rule: AlertsMutingRuleInput!) {{
          alertsMutingRuleCreate(accountId: $accountId, rule: $rule) {{
            {self._MUTING_RULE_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "rule": rule}, credentials
        )
        return {"muting_rule": data.get("alertsMutingRuleCreate") or {}}

    def _update_muting_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        rule = self._muting_rule_input(params)
        if not rule:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = f"""
        mutation($accountId: Int!, $id: ID!, $rule: AlertsMutingRuleUpdateInput!) {{
          alertsMutingRuleUpdate(accountId: $accountId, id: $id, rule: $rule) {{
            {self._MUTING_RULE_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "id": params["rule_id"], "rule": rule},
            credentials,
        )
        return {"muting_rule": data.get("alertsMutingRuleUpdate") or {}}

    def _delete_muting_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        query = """
        mutation($accountId: Int!, $id: ID!) {
          alertsMutingRuleDelete(accountId: $accountId, id: $id) { id }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": params["rule_id"]}, credentials
        )
        deleted = data.get("alertsMutingRuleDelete") or {}
        return {"deleted": True, "rule_id": deleted.get("id") or params["rule_id"]}

    # --- Alerts: issues and incidents ---

    @staticmethod
    def _issue_filter(params: dict) -> dict:
        return _pick(
            params,
            {
                "ids": "ids",
                "states": "states",
                "priority": "priority",
                "entity_guids": "entityGuids",
                "entity_types": "entityTypes",
            },
        )

    @staticmethod
    def _time_window(params: dict) -> Optional[dict]:
        if params.get("start_time") is None and params.get("end_time") is None:
            return None
        _require(params, "start_time", "end_time")
        return {
            "startTime": _int_param(params, "start_time"),
            "endTime": _int_param(params, "end_time"),
        }

    def _list_issues(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = """
        query($accountId: Int!, $filter: AiIssuesFilterIssues, $timeWindow: TimeWindowInput, $cursor: String) {
          actor {
            account(id: $accountId) {
              aiIssues {
                issues(filter: $filter, timeWindow: $timeWindow, cursor: $cursor) {
                  issues {
                    issueId
                    title
                    description
                    priority
                    state
                    createdAt
                    updatedAt
                    activatedAt
                    closedAt
                    acknowledgedAt
                    totalIncidents
                    accountIds
                    entityGuids
                    entityNames
                    entityTypes
                  }
                  nextCursor
                }
              }
            }
          }
        }
        """
        variables = {"accountId": account_id, "filter": self._issue_filter(params)}
        window = self._time_window(params)
        if window:
            variables["timeWindow"] = window
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials, AI_ISSUES_OPT_IN)
        page = _dig(data, "actor", "account", "aiIssues", "issues") or {}
        return _paged("issues", page.get("issues") or [], page)

    def _list_incidents(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = """
        query($accountId: Int!, $filter: AiIssuesFilterIncidents, $timeWindow: TimeWindowInput, $cursor: String) {
          actor {
            account(id: $accountId) {
              aiIssues {
                incidents(filter: $filter, timeWindow: $timeWindow, cursor: $cursor) {
                  incidents {
                    incidentId
                    title
                    description
                    priority
                    state
                    createdAt
                    updatedAt
                    closedAt
                    ... on AiIssuesNewRelicIncident {
                      accountIds
                      policyIds
                      conditionFamilyId
                    }
                  }
                  nextCursor
                }
              }
            }
          }
        }
        """
        variables = {"accountId": account_id, "filter": self._issue_filter(params)}
        window = self._time_window(params)
        if window:
            variables["timeWindow"] = window
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials, AI_ISSUES_OPT_IN)
        page = _dig(data, "actor", "account", "aiIssues", "incidents") or {}
        return _paged("incidents", page.get("incidents") or [], page)

    def _issue_action(self, mutation: str, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "issue_id")
        query = f"""
        mutation($accountId: Int!, $issueId: ID!) {{
          {mutation}(accountId: $accountId, issueId: $issueId) {{
            error
            result {{ accountId action issueId }}
          }}
        }}
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "issueId": params["issue_id"]},
            credentials,
            AI_ISSUES_OPT_IN,
        )
        result = data.get(mutation) or {}
        _raise_on_errors(result, f"{mutation} failed")
        outcome = result.get("result") or {}
        return {
            "issue_id": outcome.get("issueId") or params["issue_id"],
            "action": outcome.get("action"),
        }

    def _acknowledge_issue(self, params: dict, credentials: dict) -> dict:
        return self._issue_action("aiIssuesAckIssue", params, credentials)

    def _unacknowledge_issue(self, params: dict, credentials: dict) -> dict:
        return self._issue_action("aiIssuesUnackIssue", params, credentials)

    def _resolve_issue(self, params: dict, credentials: dict) -> dict:
        return self._issue_action("aiIssuesResolveIssue", params, credentials)

    # --- Notifications: destinations and channels ---

    _DESTINATION_FIELDS = """
        id
        name
        type
        active
        status
        accountId
        createdAt
        updatedAt
        isUserAuthenticated
        properties { key value label displayValue }
    """

    _CHANNEL_FIELDS = """
        id
        name
        type
        product
        active
        status
        accountId
        destinationId
        createdAt
        updatedAt
        properties { key value label displayValue }
    """

    @staticmethod
    def _properties(params: dict) -> Optional[list]:
        props = params.get("properties")
        if props is None:
            return None
        if not isinstance(props, list):
            raise ExecutionError(BAD_REQUEST, "properties must be a list")
        out = []
        for p in props:
            if not isinstance(p, dict) or not p.get("key"):
                raise ExecutionError(BAD_REQUEST, "each property needs a key and value")
            out.append(
                {
                    "key": p["key"],
                    "value": str(p.get("value", "")),
                    **_pick(p, {"label": "label", "display_value": "displayValue"}),
                }
            )
        return out

    def _notifications_list(
        self,
        field: str,
        filter_type: str,
        selection: str,
        filters: dict,
        params: dict,
        credentials: dict,
    ) -> dict:
        account_id = _int_param(params)
        query = f"""
        query($accountId: Int!, $cursor: String, $filters: {filter_type}) {{
          actor {{
            account(id: $accountId) {{
              aiNotifications {{
                {field}(cursor: $cursor, filters: $filters) {{
                  entities {{ {selection} }}
                  nextCursor
                  totalCount
                  error {{ description details type }}
                }}
              }}
            }}
          }}
        }}
        """
        variables = {"accountId": account_id, "filters": filters}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        page = _dig(data, "actor", "account", "aiNotifications", field) or {}
        _raise_on_errors(page, f"listing {field} failed")
        return _paged(field, page.get("entities") or [], page)

    def _list_destinations(self, params: dict, credentials: dict) -> dict:
        filters = _pick(
            params,
            {
                "destination_id": "id",
                "name": "name",
                "exact_name": "exactName",
                "type": "type",
                "active": "active",
            },
        )
        return self._notifications_list(
            "destinations",
            "AiNotificationsDestinationFilter",
            self._DESTINATION_FIELDS,
            filters,
            params,
            credentials,
        )

    def _list_channels(self, params: dict, credentials: dict) -> dict:
        filters = _pick(
            params,
            {
                "channel_id": "id",
                "name": "name",
                "destination_id": "destinationId",
                "type": "type",
                "product": "product",
                "active": "active",
            },
        )
        return self._notifications_list(
            "channels",
            "AiNotificationsChannelFilter",
            self._CHANNEL_FIELDS,
            filters,
            params,
            credentials,
        )

    @classmethod
    def _destination_input(cls, params: dict) -> dict:
        destination = _pick(
            params,
            {
                "name": "name",
                "type": "type",
                "active": "active",
                "auth": "auth",
                "secure_url": "secureUrl",
                "disable_auth": "disableAuth",
            },
        )
        properties = cls._properties(params)
        if properties is not None:
            destination["properties"] = properties
        return destination

    def _destination_mutation(
        self, mutation: str, args: str, variables: dict, credentials: dict
    ) -> dict:
        query = f"""
        mutation({args}) {{
          {mutation}({", ".join(f"{v}: ${v}" for v in variables)}) {{
            destination {{ {self._DESTINATION_FIELDS} }}
            error {{ description details type }}
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        result = data.get(mutation) or {}
        _raise_on_errors(result, f"{mutation} failed")
        return {"destination": result.get("destination") or {}}

    def _create_destination(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name", "type", "properties")
        return self._destination_mutation(
            "aiNotificationsCreateDestination",
            "$accountId: Int, $destination: AiNotificationsDestinationInput!",
            {"accountId": account_id, "destination": self._destination_input(params)},
            credentials,
        )

    def _update_destination(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "destination_id")
        destination = self._destination_input(params)
        destination.pop("type", None)
        if not destination:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        return self._destination_mutation(
            "aiNotificationsUpdateDestination",
            "$accountId: Int, $destinationId: ID!, $destination: AiNotificationsDestinationUpdate!",
            {
                "accountId": account_id,
                "destinationId": params["destination_id"],
                "destination": destination,
            },
            credentials,
        )

    def _delete_destination(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "destination_id")
        query = """
        mutation($accountId: Int, $destinationId: ID!) {
          aiNotificationsDeleteDestination(accountId: $accountId, destinationId: $destinationId) {
            ids
            error { description details type }
          }
        }
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "destinationId": params["destination_id"]},
            credentials,
        )
        result = data.get("aiNotificationsDeleteDestination") or {}
        _raise_on_errors(result, "destination deletion failed")
        return {"deleted": True, "ids": result.get("ids") or [params["destination_id"]]}

    def _channel_mutation(
        self, mutation: str, args: str, variables: dict, credentials: dict
    ) -> dict:
        query = f"""
        mutation({args}) {{
          {mutation}({", ".join(f"{v}: ${v}" for v in variables)}) {{
            channel {{ {self._CHANNEL_FIELDS} }}
            error {{ description details type }}
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        result = data.get(mutation) or {}
        _raise_on_errors(result, f"{mutation} failed")
        return {"channel": result.get("channel") or {}}

    def _create_channel(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "destination_id", "name", "type", "product")
        channel = {
            "destinationId": params["destination_id"],
            "name": params["name"],
            "type": params["type"],
            "product": params["product"],
            "properties": self._properties(params) or [],
        }
        return self._channel_mutation(
            "aiNotificationsCreateChannel",
            "$accountId: Int!, $channel: AiNotificationsChannelInput!",
            {"accountId": account_id, "channel": channel},
            credentials,
        )

    def _update_channel(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "channel_id")
        channel = _pick(params, {"name": "name", "active": "active"})
        properties = self._properties(params)
        if properties is not None:
            channel["properties"] = properties
        if not channel:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        return self._channel_mutation(
            "aiNotificationsUpdateChannel",
            "$accountId: Int!, $channelId: ID!, $channel: AiNotificationsChannelUpdate!",
            {
                "accountId": account_id,
                "channelId": params["channel_id"],
                "channel": channel,
            },
            credentials,
        )

    def _delete_channel(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "channel_id")
        query = """
        mutation($accountId: Int!, $channelId: ID!) {
          aiNotificationsDeleteChannel(accountId: $accountId, channelId: $channelId) {
            ids
            error { description details type }
          }
        }
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "channelId": params["channel_id"]},
            credentials,
        )
        result = data.get("aiNotificationsDeleteChannel") or {}
        _raise_on_errors(result, "channel deletion failed")
        return {"deleted": True, "ids": result.get("ids") or [params["channel_id"]]}

    # --- Workflows ---

    _WORKFLOW_FIELDS = """
        id
        guid
        name
        accountId
        workflowEnabled
        destinationsEnabled
        enrichmentsEnabled
        mutingRulesHandling
        lastRun
        createdAt
        updatedAt
        issuesFilter { id name type predicates { attribute operator values } }
        destinationConfigurations { channelId name type notificationTriggers updateOriginalMessage }
        enrichments {
          id
          name
          type
          configurations { ... on AiWorkflowsNrqlConfiguration { query } }
        }
    """

    @staticmethod
    def _workflow_input(params: dict) -> dict:
        return _pick(
            params,
            {
                "name": "name",
                "enabled": "workflowEnabled",
                "destinations_enabled": "destinationsEnabled",
                "enrichments_enabled": "enrichmentsEnabled",
                "muting_rules_handling": "mutingRulesHandling",
                "destination_configurations": "destinationConfigurations",
                "enrichments": "enrichments",
            },
        )

    def _list_workflows(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = f"""
        query($accountId: Int!, $filters: AiWorkflowsFilters, $cursor: String) {{
          actor {{
            account(id: $accountId) {{
              aiWorkflows {{
                workflows(filters: $filters, cursor: $cursor) {{
                  entities {{ {self._WORKFLOW_FIELDS} }}
                  nextCursor
                  totalCount
                }}
              }}
            }}
          }}
        }}
        """
        filters = _pick(
            params,
            {
                "workflow_id": "id",
                "name": "name",
                "name_like": "nameLike",
                "channel_id": "channelId",
                "enabled": "workflowEnabled",
            },
        )
        variables = {"accountId": account_id, "filters": filters}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        page = _dig(data, "actor", "account", "aiWorkflows", "workflows") or {}
        return _paged("workflows", page.get("entities") or [], page)

    def _create_workflow(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name", "issues_filter", "destination_configurations")
        workflow = {
            "workflowEnabled": True,
            "destinationsEnabled": True,
            "enrichmentsEnabled": True,
            "mutingRulesHandling": "NOTIFY_ALL_ISSUES",
            **self._workflow_input(params),
            "issuesFilter": params["issues_filter"],
        }
        query = f"""
        mutation($accountId: Int!, $createWorkflowData: AiWorkflowsCreateWorkflowInput!) {{
          aiWorkflowsCreateWorkflow(accountId: $accountId, createWorkflowData: $createWorkflowData) {{
            workflow {{ {self._WORKFLOW_FIELDS} }}
            errors {{ description type }}
          }}
        }}
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "createWorkflowData": workflow},
            credentials,
        )
        result = data.get("aiWorkflowsCreateWorkflow") or {}
        _raise_on_errors(result, "workflow creation failed")
        return {"workflow": result.get("workflow") or {}}

    def _update_workflow(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "workflow_id")
        workflow = {"id": params["workflow_id"], **self._workflow_input(params)}
        if params.get("issues_filter"):
            issues_filter = dict(params["issues_filter"])
            filter_id = issues_filter.pop("id", None)
            workflow["issuesFilter"] = {"filterInput": issues_filter}
            if filter_id:
                workflow["issuesFilter"]["id"] = filter_id
        query = f"""
        mutation($accountId: Int!, $deleteUnusedChannels: Boolean!, $updateWorkflowData: AiWorkflowsUpdateWorkflowInput!) {{
          aiWorkflowsUpdateWorkflow(accountId: $accountId, deleteUnusedChannels: $deleteUnusedChannels, updateWorkflowData: $updateWorkflowData) {{
            workflow {{ {self._WORKFLOW_FIELDS} }}
            errors {{ description type }}
          }}
        }}
        """
        data = self._graphql(
            query,
            {
                "accountId": account_id,
                "deleteUnusedChannels": bool(
                    params.get("delete_unused_channels", False)
                ),
                "updateWorkflowData": workflow,
            },
            credentials,
        )
        result = data.get("aiWorkflowsUpdateWorkflow") or {}
        _raise_on_errors(result, "workflow update failed")
        return {"workflow": result.get("workflow") or {}}

    def _delete_workflow(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "workflow_id")
        query = """
        mutation($accountId: Int!, $id: ID!, $deleteChannels: Boolean!) {
          aiWorkflowsDeleteWorkflow(accountId: $accountId, id: $id, deleteChannels: $deleteChannels) {
            id
            errors { description type }
          }
        }
        """
        data = self._graphql(
            query,
            {
                "accountId": account_id,
                "id": params["workflow_id"],
                "deleteChannels": bool(params.get("delete_channels", False)),
            },
            credentials,
        )
        result = data.get("aiWorkflowsDeleteWorkflow") or {}
        _raise_on_errors(result, "workflow deletion failed")
        return {
            "deleted": True,
            "workflow_id": result.get("id") or params["workflow_id"],
        }

    # --- Synthetics: monitors, private locations, secure credentials ---

    def _synthetics_monitor_mutation(
        self, kind: str, create: bool, params: dict, credentials: dict
    ) -> dict:
        suffix, extras, required, scripted = SYNTHETICS_MONITOR_KINDS[kind]
        monitor = _pick(
            params,
            {
                "name": "name",
                "period": "period",
                "status": "status",
                "apdex_target": "apdexTarget",
                **{name: SYNTHETICS_FIELDS[name] for name in extras},
            },
        )
        if params.get("tags") is not None:
            monitor["tags"] = _tag_list(params["tags"])
        locations = {}
        if params.get("public_locations") is not None:
            locations["public"] = list(params["public_locations"])
        if params.get("private_locations") is not None:
            private = list(params["private_locations"])
            locations["private"] = (
                [{"guid": g} for g in private] if scripted else private
            )
        if locations:
            monitor["locations"] = locations

        if create:
            account_id = _int_param(params)
            _require(params, "name", "period", *required)
            monitor.setdefault("status", "ENABLED")
            mutation = f"syntheticsCreate{suffix}"
            head = f"$accountId: Int!, $monitor: SyntheticsCreate{suffix}Input!"
            args = "accountId: $accountId, monitor: $monitor"
            variables = {"accountId": account_id, "monitor": monitor}
        else:
            _require(params, "guid")
            if not monitor:
                raise ExecutionError(
                    BAD_REQUEST, "at least one field to update is required"
                )
            mutation = f"syntheticsUpdate{suffix}"
            head = f"$guid: EntityGuid!, $monitor: SyntheticsUpdate{suffix}Input!"
            args = "guid: $guid, monitor: $monitor"
            variables = {"guid": params["guid"], "monitor": monitor}

        query = f"""
        mutation({head}) {{
          {mutation}({args}) {{
            monitor {{
              guid
              id
              name
              period
              status
              createdAt
              modifiedAt
              locations {{ public private }}
            }}
            errors {{ description type }}
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        result = data.get(mutation) or {}
        _raise_on_errors(result, f"{mutation} failed")
        return {"monitor": result.get("monitor") or {}}

    def _create_synthetics_simple_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation("simple", True, params, credentials)

    def _update_synthetics_simple_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation("simple", False, params, credentials)

    def _create_synthetics_browser_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "simple_browser", True, params, credentials
        )

    def _update_synthetics_browser_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "simple_browser", False, params, credentials
        )

    def _create_synthetics_script_api_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "script_api", True, params, credentials
        )

    def _update_synthetics_script_api_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "script_api", False, params, credentials
        )

    def _create_synthetics_script_browser_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "script_browser", True, params, credentials
        )

    def _update_synthetics_script_browser_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "script_browser", False, params, credentials
        )

    def _create_synthetics_cert_check_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "cert_check", True, params, credentials
        )

    def _update_synthetics_cert_check_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "cert_check", False, params, credentials
        )

    def _create_synthetics_broken_links_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "broken_links", True, params, credentials
        )

    def _update_synthetics_broken_links_monitor(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._synthetics_monitor_mutation(
            "broken_links", False, params, credentials
        )

    def _create_synthetics_step_monitor(self, params: dict, credentials: dict) -> dict:
        return self._synthetics_monitor_mutation("step", True, params, credentials)

    def _update_synthetics_step_monitor(self, params: dict, credentials: dict) -> dict:
        return self._synthetics_monitor_mutation("step", False, params, credentials)

    def _delete_synthetics_monitor(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          syntheticsDeleteMonitor(guid: $guid) { deletedGuid }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        result = data.get("syntheticsDeleteMonitor") or {}
        return {"deleted": True, "guid": result.get("deletedGuid") or params["guid"]}

    def _get_synthetics_script(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "guid")
        query = """
        query($accountId: Int!, $monitorGuid: EntityGuid!) {
          actor {
            account(id: $accountId) {
              synthetics {
                script(monitorGuid: $monitorGuid) { text }
              }
            }
          }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "monitorGuid": params["guid"]}, credentials
        )
        script = _dig(data, "actor", "account", "synthetics", "script")
        if script is None:
            raise ExecutionError(NOT_FOUND, f"script not found: {params['guid']}")
        return {"guid": params["guid"], "script": script.get("text")}

    def _synthetics_entity_search(
        self, entity_type: str, fragment: str, params: dict, credentials: dict
    ) -> tuple:
        account_id = _int_param(params)
        search_query = (
            f"domain = 'SYNTH' AND type = '{entity_type}' AND accountId = {account_id}"
        )
        query = f"""
        query($query: String!, $cursor: String) {{
          actor {{
            entitySearch(query: $query) {{
              results(cursor: $cursor) {{
                entities {{
                  guid
                  name
                  accountId
                  tags {{ key values }}
                  {fragment}
                }}
                nextCursor
              }}
            }}
          }}
        }}
        """
        variables = {"query": search_query}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        results = _dig(data, "actor", "entitySearch", "results") or {}
        return results.get("entities") or [], results

    def _list_private_locations(self, params: dict, credentials: dict) -> dict:
        entities, page = self._synthetics_entity_search(
            "PRIVATE_LOCATION", "", params, credentials
        )
        locations = [
            {
                "guid": e.get("guid"),
                "name": e.get("name"),
                "account_id": e.get("accountId"),
                "tags": {t["key"]: t["values"] for t in (e.get("tags") or [])},
            }
            for e in entities
        ]
        return _paged("private_locations", locations, page)

    _PRIVATE_LOCATION_FIELDS = """
        guid
        name
        description
        accountId
        locationId
        domainId
        shared
        verifiedScriptExecution
        errors { description type }
    """

    @staticmethod
    def _private_location(result: dict) -> dict:
        # The minion authentication "key" is never selected or returned.
        return {
            "guid": result.get("guid"),
            "name": result.get("name"),
            "description": result.get("description"),
            "account_id": result.get("accountId"),
            "location_id": result.get("locationId"),
            "domain_id": result.get("domainId"),
            "shared": result.get("shared"),
            "verified_script_execution": result.get("verifiedScriptExecution"),
        }

    def _create_private_location(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name")
        query = f"""
        mutation($accountId: Int!, $name: String!, $description: String, $shared: Boolean, $verifiedScriptExecution: Boolean!) {{
          syntheticsCreatePrivateLocation(accountId: $accountId, name: $name, description: $description, shared: $shared, verifiedScriptExecution: $verifiedScriptExecution) {{
            {self._PRIVATE_LOCATION_FIELDS}
          }}
        }}
        """
        variables = {
            "accountId": account_id,
            "name": params["name"],
            "verifiedScriptExecution": bool(
                params.get("verified_script_execution", False)
            ),
            **_pick(params, {"description": "description", "shared": "shared"}),
        }
        data = self._graphql(query, variables, credentials)
        result = data.get("syntheticsCreatePrivateLocation") or {}
        _raise_on_errors(result, "private location creation failed")
        return {"private_location": self._private_location(result)}

    def _update_private_location(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        fields = _pick(
            params,
            {
                "description": "description",
                "shared": "shared",
                "verified_script_execution": "verifiedScriptExecution",
            },
        )
        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = f"""
        mutation($guid: EntityGuid!, $description: String, $shared: Boolean, $verifiedScriptExecution: Boolean) {{
          syntheticsUpdatePrivateLocation(guid: $guid, description: $description, shared: $shared, verifiedScriptExecution: $verifiedScriptExecution) {{
            {self._PRIVATE_LOCATION_FIELDS}
          }}
        }}
        """
        data = self._graphql(query, {"guid": params["guid"], **fields}, credentials)
        result = data.get("syntheticsUpdatePrivateLocation") or {}
        _raise_on_errors(result, "private location update failed")
        return {"private_location": self._private_location(result)}

    def _delete_private_location(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          syntheticsDeletePrivateLocation(guid: $guid) { errors { description type } }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        _raise_on_errors(
            data.get("syntheticsDeletePrivateLocation"),
            "private location deletion failed",
        )
        return {"deleted": True, "guid": params["guid"]}

    def _purge_private_location_queue(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          syntheticsPurgePrivateLocationQueue(guid: $guid) { errors { description type } }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        _raise_on_errors(
            data.get("syntheticsPurgePrivateLocationQueue"), "queue purge failed"
        )
        return {"purged": True, "guid": params["guid"]}

    def _list_secure_credentials(self, params: dict, credentials: dict) -> dict:
        entities, page = self._synthetics_entity_search(
            "SECURE_CRED",
            "... on SecureCredentialEntityOutline { description updatedAt }",
            params,
            credentials,
        )
        items = [
            {
                "key": e.get("name"),
                "guid": e.get("guid"),
                "description": e.get("description"),
                "updated_at": e.get("updatedAt"),
            }
            for e in entities
        ]
        return _paged("secure_credentials", items, page)

    def _secure_credential_mutation(
        self, mutation: str, head: str, variables: dict, credentials: dict
    ) -> dict:
        args = ", ".join(f"{v}: ${v}" for v in variables)
        query = f"""
        mutation({head}) {{
          {mutation}({args}) {{
            key
            description
            createdAt
            lastUpdate
            errors {{ description }}
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        result = data.get(mutation) or {}
        _raise_on_errors(result, f"{mutation} failed")
        return {
            "key": result.get("key") or variables["key"],
            "description": result.get("description"),
            "created_at": result.get("createdAt"),
            "updated_at": result.get("lastUpdate"),
        }

    def _create_secure_credential(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "key", "value")
        variables = {
            "accountId": account_id,
            "key": params["key"],
            "value": params["value"],
            **_pick(params, {"description": "description"}),
        }
        head = "$accountId: Int!, $key: String!, $value: SecureValue!"
        if "description" in variables:
            head += ", $description: String"
        result = self._secure_credential_mutation(
            "syntheticsCreateSecureCredential", head, variables, credentials
        )
        return {"secure_credential": result}

    def _update_secure_credential(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "key")
        fields = _pick(params, {"value": "value", "description": "description"})
        if not fields:
            raise ExecutionError(BAD_REQUEST, "value or description is required")
        head = "$accountId: Int!, $key: String!"
        if "value" in fields:
            head += ", $value: SecureValue"
        if "description" in fields:
            head += ", $description: String"
        result = self._secure_credential_mutation(
            "syntheticsUpdateSecureCredential",
            head,
            {"accountId": account_id, "key": params["key"], **fields},
            credentials,
        )
        return {"secure_credential": result}

    def _delete_secure_credential(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "key")
        self._secure_credential_mutation(
            "syntheticsDeleteSecureCredential",
            "$accountId: Int!, $key: String!",
            {"accountId": account_id, "key": params["key"]},
            credentials,
        )
        return {"deleted": True, "key": params["key"]}

    # --- Service levels ---

    _SLI_FIELDS = """
        id
        guid
        name
        description
        entityGuid
        createdAt
        updatedAt
        objectives {
          name
          description
          target
          timeWindow { rolling { count unit } }
        }
        events {
          account { id }
          validEvents { from where }
          goodEvents { from where }
          badEvents { from where }
        }
    """

    @staticmethod
    def _sli_input(params: dict, account_id: Optional[int]) -> dict:
        indicator = _pick(
            params,
            {"name": "name", "description": "description", "objectives": "objectives"},
        )
        events = _pick(
            params,
            {
                "valid_events": "validEvents",
                "good_events": "goodEvents",
                "bad_events": "badEvents",
            },
        )
        if events:
            if account_id is not None:
                events["accountId"] = account_id
            indicator["events"] = events
        return indicator

    def _list_service_levels(self, params: dict, credentials: dict) -> dict:
        _require(params, "entity_guid")
        query = f"""
        query($guid: EntityGuid!) {{
          actor {{
            entity(guid: $guid) {{
              serviceLevel {{
                indicators {{ {self._SLI_FIELDS} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(query, {"guid": params["entity_guid"]}, credentials)
        entity = _dig(data, "actor", "entity")
        if not entity:
            raise ExecutionError(
                NOT_FOUND, f"entity not found: {params['entity_guid']}"
            )
        indicators = _dig(entity, "serviceLevel", "indicators") or []
        return {"service_levels": indicators}

    def _create_service_level(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "entity_guid", "name", "valid_events", "objectives")
        if not params.get("good_events") and not params.get("bad_events"):
            raise ExecutionError(BAD_REQUEST, "good_events or bad_events is required")
        query = f"""
        mutation($entityGuid: EntityGuid!, $indicator: ServiceLevelIndicatorCreateInput!) {{
          serviceLevelCreate(entityGuid: $entityGuid, indicator: $indicator) {{
            {self._SLI_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query,
            {
                "entityGuid": params["entity_guid"],
                "indicator": self._sli_input(params, account_id),
            },
            credentials,
        )
        return {"service_level": data.get("serviceLevelCreate") or {}}

    def _update_service_level(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        indicator = self._sli_input(params, None)
        if not indicator:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = f"""
        mutation($guid: EntityGuid, $indicator: ServiceLevelIndicatorUpdateInput!) {{
          serviceLevelUpdate(guid: $guid, indicator: $indicator) {{
            {self._SLI_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query, {"guid": params["guid"], "indicator": indicator}, credentials
        )
        return {"service_level": data.get("serviceLevelUpdate") or {}}

    def _delete_service_level(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid) {
          serviceLevelDelete(guid: $guid) { guid id }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        deleted = data.get("serviceLevelDelete") or {}
        return {"deleted": True, "guid": deleted.get("guid") or params["guid"]}

    # --- Workloads (extended) ---

    _WORKLOAD_FIELDS = """
        guid
        id
        name
        description
        permalink
        createdAt
        updatedAt
        account { id name }
        entities { guid }
        entitySearchQueries { id query }
        scopeAccounts { accountIds }
    """

    @staticmethod
    def _workload(w: dict) -> dict:
        return {
            "guid": w.get("guid"),
            "id": w.get("id"),
            "name": w.get("name"),
            "description": w.get("description"),
            "permalink": w.get("permalink"),
            "created_at": w.get("createdAt"),
            "updated_at": w.get("updatedAt"),
            "account_id": (w.get("account") or {}).get("id"),
            "entity_guids": [e.get("guid") for e in w.get("entities") or []],
            "entity_search_queries": w.get("entitySearchQueries") or [],
            "scope_account_ids": (w.get("scopeAccounts") or {}).get("accountIds"),
        }

    @staticmethod
    def _workload_input(params: dict, update: bool) -> dict:
        workload = _pick(
            params,
            {
                "name": "name",
                "description": "description",
                "entity_guids": "entityGuids",
                "status_config": "statusConfig",
            },
        )
        queries = params.get("entity_search_queries")
        if queries is not None:
            workload["entitySearchQueries"] = [
                q if update and isinstance(q, dict) else {"query": q} for q in queries
            ]
        if params.get("scope_account_ids") is not None:
            workload["scopeAccounts"] = {
                "accountIds": [
                    _int_param({"account_id": a}) for a in params["scope_account_ids"]
                ]
            }
        return workload

    def _get_workload(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "guid")
        query = f"""
        query($accountId: Int!, $guid: EntityGuid!) {{
          actor {{
            account(id: $accountId) {{
              workload {{
                collection(guid: $guid) {{ {self._WORKLOAD_FIELDS} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "guid": params["guid"]}, credentials
        )
        workload = _dig(data, "actor", "account", "workload", "collection")
        if not workload:
            raise ExecutionError(NOT_FOUND, f"workload not found: {params['guid']}")
        return {"workload": self._workload(workload)}

    def _create_workload(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name")
        workload = {"entityGuids": [], **self._workload_input(params, False)}
        query = f"""
        mutation($accountId: Int!, $workload: WorkloadCreateInput!) {{
          workloadCreate(accountId: $accountId, workload: $workload) {{
            {self._WORKLOAD_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "workload": workload}, credentials
        )
        return {"workload": self._workload(data.get("workloadCreate") or {})}

    def _update_workload(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        workload = self._workload_input(params, True)
        if not workload:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = f"""
        mutation($guid: EntityGuid!, $workload: WorkloadUpdateInput!) {{
          workloadUpdate(guid: $guid, workload: $workload) {{
            {self._WORKLOAD_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query, {"guid": params["guid"], "workload": workload}, credentials
        )
        return {"workload": self._workload(data.get("workloadUpdate") or {})}

    def _delete_workload(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          workloadDelete(guid: $guid) { guid }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        deleted = data.get("workloadDelete") or {}
        return {"deleted": True, "guid": deleted.get("guid") or params["guid"]}

    def _duplicate_workload(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "source_guid")
        query = f"""
        mutation($accountId: Int!, $sourceGuid: EntityGuid!, $workload: WorkloadDuplicateInput) {{
          workloadDuplicate(accountId: $accountId, sourceGuid: $sourceGuid, workload: $workload) {{
            {self._WORKLOAD_FIELDS}
          }}
        }}
        """
        variables = {"accountId": account_id, "sourceGuid": params["source_guid"]}
        if params.get("name"):
            variables["workload"] = {"name": params["name"]}
        data = self._graphql(query, variables, credentials)
        return {"workload": self._workload(data.get("workloadDuplicate") or {})}

    # --- Change tracking ---

    def _create_change_event(self, params: dict, credentials: dict) -> dict:
        _require(params, "entity_search_query", "category", "type")
        kind = {"category": params["category"], "type": params["type"]}
        category_fields = {}
        if params.get("deployment"):
            category_fields["deployment"] = params["deployment"]
        if params.get("feature_flag_id"):
            category_fields["featureFlag"] = {
                "featureFlagId": params["feature_flag_id"]
            }
        category_data = {"kind": kind}
        if category_fields:
            category_data["categoryFields"] = category_fields
        event = {
            "categoryAndTypeData": category_data,
            "entitySearch": {"query": params["entity_search_query"]},
            **_pick(
                params,
                {
                    "description": "description",
                    "short_description": "shortDescription",
                    "user": "user",
                    "group_id": "groupId",
                    "timestamp": "timestamp",
                    "custom_attributes": "customAttributes",
                },
            ),
        }
        query = """
        mutation($changeTrackingEvent: ChangeTrackingCreateEventInput!) {
          changeTrackingCreateEvent(changeTrackingEvent: $changeTrackingEvent) {
            changeTrackingEvent {
              changeTrackingId
              category
              categoryAndType
              description
              timestamp
            }
          }
        }
        """
        data = self._graphql(query, {"changeTrackingEvent": event}, credentials)
        created = _dig(data, "changeTrackingCreateEvent", "changeTrackingEvent") or {}
        return {
            "event": {
                "change_tracking_id": created.get("changeTrackingId"),
                "category": created.get("category"),
                "category_and_type": created.get("categoryAndType"),
                "description": created.get("description"),
                "timestamp": created.get("timestamp"),
            }
        }

    # --- API keys ---

    # "key" holds the secret key value and is never selected.
    _API_KEY_FIELDS = """
        id
        name
        notes
        type
        createdAt
        ... on ApiAccessIngestKey { accountId ingestType }
        ... on ApiAccessUserKey { accountId userId }
    """

    @staticmethod
    def _api_key(k: dict) -> dict:
        k = k or {}
        return {
            "id": k.get("id"),
            "name": k.get("name"),
            "notes": k.get("notes"),
            "type": k.get("type"),
            "created_at": k.get("createdAt"),
            "account_id": k.get("accountId"),
            "user_id": k.get("userId"),
            "ingest_type": k.get("ingestType"),
        }

    def _list_api_keys(self, params: dict, credentials: dict) -> dict:
        scope = _pick(
            params,
            {
                "account_ids": "accountIds",
                "user_ids": "userIds",
                "ingest_types": "ingestTypes",
            },
        )
        search = {"types": params.get("types") or ["USER", "INGEST"]}
        if scope:
            search["scope"] = scope
        query = f"""
        query($query: ApiAccessKeySearchQuery!, $cursor: String) {{
          actor {{
            apiAccess {{
              keySearch(query: $query, cursor: $cursor) {{
                keys {{ {self._API_KEY_FIELDS} }}
                nextCursor
              }}
            }}
          }}
        }}
        """
        variables = {"query": search}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        page = _dig(data, "actor", "apiAccess", "keySearch") or {}
        keys = [self._api_key(k) for k in page.get("keys") or []]
        return _paged("keys", keys, page)

    def _get_api_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id", "key_type")
        query = f"""
        query($id: ID!, $keyType: ApiAccessKeyType!) {{
          actor {{
            apiAccess {{
              key(id: $id, keyType: $keyType) {{ {self._API_KEY_FIELDS} }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"id": params["key_id"], "keyType": params["key_type"]}, credentials
        )
        key = _dig(data, "actor", "apiAccess", "key")
        if not key:
            raise ExecutionError(NOT_FOUND, f"key not found: {params['key_id']}")
        return {"key": self._api_key(key)}

    @staticmethod
    def _key_group(key_type: str) -> str:
        if key_type not in ("USER", "INGEST"):
            raise ExecutionError(BAD_REQUEST, "key_type must be USER or INGEST")
        return key_type.lower()

    def _create_api_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_type")
        group = self._key_group(params["key_type"])
        key = {
            "accountId": _int_param(params),
            **_pick(params, {"name": "name", "notes": "notes"}),
        }
        if group == "user":
            key["userId"] = _int_param(params, "user_id")
        else:
            if params.get("ingest_type") not in ("BROWSER", "LICENSE"):
                raise ExecutionError(
                    BAD_REQUEST, "ingest_type must be BROWSER or LICENSE"
                )
            key["ingestType"] = params["ingest_type"]
        query = f"""
        mutation($keys: ApiAccessCreateInput!) {{
          apiAccessCreateKeys(keys: $keys) {{
            createdKeys {{ {self._API_KEY_FIELDS} }}
            errors {{ message type }}
          }}
        }}
        """
        data = self._graphql(query, {"keys": {group: [key]}}, credentials)
        result = data.get("apiAccessCreateKeys") or {}
        _raise_on_errors(result, "key creation failed")
        created = result.get("createdKeys") or []
        if not created:
            raise ExecutionError(UPSTREAM_ERROR, "no key was created")
        return {"key": self._api_key(created[0])}

    def _update_api_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id", "key_type")
        group = self._key_group(params["key_type"])
        fields = _pick(params, {"name": "name", "notes": "notes"})
        if not fields:
            raise ExecutionError(BAD_REQUEST, "name or notes is required")
        query = f"""
        mutation($keys: ApiAccessUpdateInput!) {{
          apiAccessUpdateKeys(keys: $keys) {{
            updatedKeys {{ {self._API_KEY_FIELDS} }}
            errors {{ message type }}
          }}
        }}
        """
        keys = {group: [{"keyId": params["key_id"], **fields}]}
        data = self._graphql(query, {"keys": keys}, credentials)
        result = data.get("apiAccessUpdateKeys") or {}
        _raise_on_errors(result, "key update failed")
        updated = result.get("updatedKeys") or [{}]
        return {"key": self._api_key(updated[0])}

    def _delete_api_key(self, params: dict, credentials: dict) -> dict:
        _require(params, "key_id", "key_type")
        group = self._key_group(params["key_type"])
        query = """
        mutation($keys: ApiAccessDeleteInput!) {
          apiAccessDeleteKeys(keys: $keys) {
            deletedKeys { id }
            errors { message type }
          }
        }
        """
        keys = {f"{group}KeyIds": [params["key_id"]]}
        data = self._graphql(query, {"keys": keys}, credentials)
        result = data.get("apiAccessDeleteKeys") or {}
        _raise_on_errors(result, "key deletion failed")
        return {"deleted": True, "key_id": params["key_id"]}

    # --- User management ---

    def _list_authentication_domains(self, params: dict, credentials: dict) -> dict:
        query = """
        query($cursor: String) {
          actor {
            organization {
              userManagement {
                authenticationDomains(cursor: $cursor) {
                  authenticationDomains { id name provisioningType }
                  nextCursor
                  totalCount
                }
              }
            }
          }
        }
        """
        variables = {}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        page = (
            _dig(
                data, "actor", "organization", "userManagement", "authenticationDomains"
            )
            or {}
        )
        domains = [
            {
                "id": d.get("id"),
                "name": d.get("name"),
                "provisioning_type": d.get("provisioningType"),
            }
            for d in page.get("authenticationDomains") or []
        ]
        return _paged("authentication_domains", domains, page)

    def _domain_members(
        self,
        field: str,
        selection: str,
        filters: dict,
        params: dict,
        credentials: dict,
    ) -> dict:
        _require(params, "authentication_domain_id")
        heads = ["$domainId: [ID!]", "$cursor: String"]
        clauses = []
        variables = {"domainId": [params["authentication_domain_id"]]}
        for name, (attr, op) in filters.items():
            if params.get(name):
                heads.append(f"${name}: String")
                clauses.append(f"{attr}: {{ {op}: ${name} }}")
                variables[name] = params[name]
        filter_arg = f", filter: {{ {', '.join(clauses)} }}" if clauses else ""
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        query = f"""
        query({", ".join(heads)}) {{
          actor {{
            organization {{
              userManagement {{
                authenticationDomains(id: $domainId) {{
                  authenticationDomains {{
                    id
                    {field}(cursor: $cursor{filter_arg}) {{
                      {field} {{ {selection} }}
                      nextCursor
                      totalCount
                    }}
                  }}
                }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        domains = (
            _dig(
                data,
                "actor",
                "organization",
                "userManagement",
                "authenticationDomains",
                "authenticationDomains",
            )
            or []
        )
        if not domains:
            raise ExecutionError(
                NOT_FOUND,
                f"authentication domain not found: {params['authentication_domain_id']}",
            )
        page = domains[0].get(field) or {}
        return _paged(field, page.get(field) or [], page)

    def _list_users(self, params: dict, credentials: dict) -> dict:
        result = self._domain_members(
            "users",
            "id name email lastActive timeZone emailVerificationState type { id displayName }",
            {"email": ("email", "eq"), "name": ("name", "eq")},
            params,
            credentials,
        )
        result["users"] = [
            {
                "id": u.get("id"),
                "name": u.get("name"),
                "email": u.get("email"),
                "last_active": u.get("lastActive"),
                "time_zone": u.get("timeZone"),
                "email_verification_state": u.get("emailVerificationState"),
                "user_type": (u.get("type") or {}).get("displayName"),
            }
            for u in result["users"]
        ]
        return result

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        result = self._domain_members(
            "groups",
            "id displayName users { totalCount }",
            {"name": ("displayName", "eq")},
            params,
            credentials,
        )
        result["groups"] = [
            {
                "id": g.get("id"),
                "name": g.get("displayName"),
                "user_count": (g.get("users") or {}).get("totalCount"),
            }
            for g in result["groups"]
        ]
        return result

    @staticmethod
    def _user(u: dict) -> dict:
        return {
            "id": u.get("id"),
            "name": u.get("name"),
            "email": u.get("email"),
            "authentication_domain_id": u.get("authenticationDomainId"),
            "time_zone": u.get("timeZone"),
            "user_type": (u.get("type") or {}).get("displayName"),
        }

    def _create_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "authentication_domain_id", "email", "name")
        options = {
            "authenticationDomainId": params["authentication_domain_id"],
            "email": params["email"],
            "name": params["name"],
            **_pick(params, {"user_type": "userType"}),
        }
        query = """
        mutation($options: UserManagementCreateUser!) {
          userManagementCreateUser(createUserOptions: $options) {
            createdUser { id name email authenticationDomainId type { id displayName } }
          }
        }
        """
        data = self._graphql(query, {"options": options}, credentials)
        user = _dig(data, "userManagementCreateUser", "createdUser") or {}
        return {"user": self._user(user)}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id")
        fields = _pick(
            params,
            {
                "name": "name",
                "email": "email",
                "time_zone": "timeZone",
                "user_type": "userType",
            },
        )
        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = """
        mutation($options: UserManagementUpdateUser!) {
          userManagementUpdateUser(updateUserOptions: $options) {
            user { id name email timeZone type { id displayName } }
          }
        }
        """
        data = self._graphql(
            query, {"options": {"id": params["user_id"], **fields}}, credentials
        )
        user = _dig(data, "userManagementUpdateUser", "user") or {}
        return {"user": self._user(user)}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id")
        query = """
        mutation($options: UserManagementDeleteUser!) {
          userManagementDeleteUser(deleteUserOptions: $options) {
            deletedUser { id }
          }
        }
        """
        data = self._graphql(query, {"options": {"id": params["user_id"]}}, credentials)
        deleted = _dig(data, "userManagementDeleteUser", "deletedUser") or {}
        return {"deleted": True, "user_id": deleted.get("id") or params["user_id"]}

    def _group_mutation(
        self, mutation: str, arg: str, input_type: str, options: dict, credentials: dict
    ) -> dict:
        query = f"""
        mutation($options: {input_type}) {{
          {mutation}({arg}: $options) {{
            group {{ id displayName }}
          }}
        }}
        """
        data = self._graphql(query, {"options": options}, credentials)
        group = _dig(data, mutation, "group") or {}
        return {"group": {"id": group.get("id"), "name": group.get("displayName")}}

    def _create_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "authentication_domain_id", "name")
        return self._group_mutation(
            "userManagementCreateGroup",
            "createGroupOptions",
            "UserManagementCreateGroup!",
            {
                "authenticationDomainId": params["authentication_domain_id"],
                "displayName": params["name"],
            },
            credentials,
        )

    def _update_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "group_id", "name")
        return self._group_mutation(
            "userManagementUpdateGroup",
            "updateGroupOptions",
            "UserManagementUpdateGroup!",
            {"id": params["group_id"], "displayName": params["name"]},
            credentials,
        )

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "group_id")
        result = self._group_mutation(
            "userManagementDeleteGroup",
            "groupOptions",
            "UserManagementDeleteGroup!",
            {"id": params["group_id"]},
            credentials,
        )
        return {
            "deleted": True,
            "group_id": result["group"]["id"] or params["group_id"],
        }

    def _group_membership(
        self, mutation: str, arg: str, params: dict, credentials: dict
    ) -> dict:
        _require(params, "user_ids", "group_ids")
        query = f"""
        mutation($options: UserManagementUsersGroupsInput!) {{
          {mutation}({arg}: $options) {{
            groups {{ id displayName }}
          }}
        }}
        """
        options = {
            "userIds": list(params["user_ids"]),
            "groupIds": list(params["group_ids"]),
        }
        data = self._graphql(query, {"options": options}, credentials)
        groups = _dig(data, mutation, "groups") or []
        return {
            "groups": [
                {"id": g.get("id"), "name": g.get("displayName")} for g in groups
            ],
            "user_ids": options["userIds"],
        }

    def _add_users_to_groups(self, params: dict, credentials: dict) -> dict:
        return self._group_membership(
            "userManagementAddUsersToGroups",
            "addUsersToGroupsOptions",
            params,
            credentials,
        )

    def _remove_users_from_groups(self, params: dict, credentials: dict) -> dict:
        return self._group_membership(
            "userManagementRemoveUsersFromGroups",
            "removeUsersFromGroupsOptions",
            params,
            credentials,
        )

    # --- Log configurations ---

    _PARSING_RULE_FIELDS = (
        "id accountId description enabled grok lucene nrql attribute deleted updatedAt"
    )
    _PARTITION_RULE_FIELDS = """
        id description enabled deleted nrql retentionPolicy targetDataPartition
        createdAt updatedAt
        matchingCriteria { attributeName matchingExpression matchingOperator }
    """
    _OBFUSCATION_EXPRESSION_FIELDS = "id name description regex createdAt updatedAt"
    _OBFUSCATION_RULE_FIELDS = """
        id name description enabled filter createdAt updatedAt
        actions { id attributes method expression { id name } }
    """

    def _log_config_list(
        self, field: str, selection: str, params: dict, credentials: dict
    ) -> list:
        account_id = _int_param(params)
        query = f"""
        query($accountId: Int!) {{
          actor {{
            account(id: $accountId) {{
              logConfigurations {{
                {field} {{ {selection} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(query, {"accountId": account_id}, credentials)
        return _dig(data, "actor", "account", "logConfigurations", field) or []

    def _log_config_mutation(
        self,
        mutation: str,
        head: str,
        variables: dict,
        selection: str,
        credentials: dict,
        wrapped: bool,
    ) -> dict:
        args = ", ".join(f"{v}: ${v}" for v in variables)
        body = (
            f"errors {{ message type }} rule {{ {selection} }}"
            if wrapped
            else selection
        )
        query = f"""
        mutation({head}) {{
          {mutation}({args}) {{ {body} }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        result = data.get(mutation) or {}
        if wrapped:
            _raise_on_errors(result, f"{mutation} failed")
            return result.get("rule") or {}
        return result

    @staticmethod
    def _parsing_rule_input(params: dict) -> dict:
        _require(params, "description", "grok", "lucene", "nrql")
        return {
            "description": params["description"],
            "enabled": params.get("enabled", True),
            "grok": params["grok"],
            "lucene": params["lucene"],
            "nrql": params["nrql"],
            **_pick(params, {"attribute": "attribute"}),
        }

    def _list_parsing_rules(self, params: dict, credentials: dict) -> dict:
        rules = self._log_config_list(
            "parsingRules", self._PARSING_RULE_FIELDS, params, credentials
        )
        return {"parsing_rules": [r for r in rules if not r.get("deleted")]}

    def _create_parsing_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        rule = self._log_config_mutation(
            "logConfigurationsCreateParsingRule",
            "$accountId: Int!, $rule: LogConfigurationsParsingRuleConfiguration!",
            {"accountId": account_id, "rule": self._parsing_rule_input(params)},
            self._PARSING_RULE_FIELDS,
            credentials,
            True,
        )
        return {"parsing_rule": rule}

    def _update_parsing_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        rule = self._log_config_mutation(
            "logConfigurationsUpdateParsingRule",
            "$accountId: Int!, $id: ID!, $rule: LogConfigurationsParsingRuleConfiguration!",
            {
                "accountId": account_id,
                "id": params["rule_id"],
                "rule": self._parsing_rule_input(params),
            },
            self._PARSING_RULE_FIELDS,
            credentials,
            True,
        )
        return {"parsing_rule": rule}

    def _delete_parsing_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        query = """
        mutation($accountId: Int!, $id: ID!) {
          logConfigurationsDeleteParsingRule(accountId: $accountId, id: $id) {
            errors { message type }
          }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": params["rule_id"]}, credentials
        )
        _raise_on_errors(
            data.get("logConfigurationsDeleteParsingRule"),
            "parsing rule deletion failed",
        )
        return {"deleted": True, "rule_id": params["rule_id"]}

    def _test_grok(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "grok", "log_lines")
        query = """
        query($accountId: Int!, $grok: String!, $logLines: [String!]!) {
          actor {
            account(id: $accountId) {
              logConfigurations {
                testGrok(grok: $grok, logLines: $logLines) {
                  logLine
                  matched
                  attributes { name value }
                }
              }
            }
          }
        }
        """
        data = self._graphql(
            query,
            {
                "accountId": account_id,
                "grok": params["grok"],
                "logLines": list(params["log_lines"]),
            },
            credentials,
        )
        results = _dig(data, "actor", "account", "logConfigurations", "testGrok") or []
        return {
            "results": [
                {
                    "log_line": r.get("logLine"),
                    "matched": r.get("matched"),
                    "attributes": {
                        a.get("name"): a.get("value") for a in r.get("attributes") or []
                    },
                }
                for r in results
            ]
        }

    @staticmethod
    def _partition_rule_input(params: dict) -> dict:
        rule = _pick(
            params,
            {
                "description": "description",
                "enabled": "enabled",
                "nrql": "nrql",
                "matching_criteria": "matchingCriteria",
                "retention_policy": "retentionPolicy",
                "target_data_partition": "targetDataPartition",
            },
        )
        return rule

    def _list_data_partition_rules(self, params: dict, credentials: dict) -> dict:
        rules = self._log_config_list(
            "dataPartitionRules", self._PARTITION_RULE_FIELDS, params, credentials
        )
        return {"data_partition_rules": [r for r in rules if not r.get("deleted")]}

    def _create_data_partition_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "target_data_partition", "retention_policy")
        if not params.get("nrql") and not params.get("matching_criteria"):
            raise ExecutionError(BAD_REQUEST, "nrql or matching_criteria is required")
        rule = {"enabled": True, **self._partition_rule_input(params)}
        result = self._log_config_mutation(
            "logConfigurationsCreateDataPartitionRule",
            "$accountId: Int!, $rule: LogConfigurationsCreateDataPartitionRuleInput!",
            {"accountId": account_id, "rule": rule},
            self._PARTITION_RULE_FIELDS,
            credentials,
            True,
        )
        return {"data_partition_rule": result}

    def _update_data_partition_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        rule = self._partition_rule_input(params)
        rule.pop("retentionPolicy", None)
        rule.pop("targetDataPartition", None)
        if not rule:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        rule["id"] = params["rule_id"]
        result = self._log_config_mutation(
            "logConfigurationsUpdateDataPartitionRule",
            "$accountId: Int!, $rule: LogConfigurationsUpdateDataPartitionRuleInput",
            {"accountId": account_id, "rule": rule},
            self._PARTITION_RULE_FIELDS,
            credentials,
            True,
        )
        return {"data_partition_rule": result}

    def _delete_data_partition_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        query = """
        mutation($accountId: Int!, $id: ID!) {
          logConfigurationsDeleteDataPartitionRule(accountId: $accountId, id: $id) {
            errors { message type }
          }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": params["rule_id"]}, credentials
        )
        _raise_on_errors(
            data.get("logConfigurationsDeleteDataPartitionRule"),
            "data partition rule deletion failed",
        )
        return {"deleted": True, "rule_id": params["rule_id"]}

    def _list_obfuscation_expressions(self, params: dict, credentials: dict) -> dict:
        expressions = self._log_config_list(
            "obfuscationExpressions",
            self._OBFUSCATION_EXPRESSION_FIELDS,
            params,
            credentials,
        )
        return {"obfuscation_expressions": expressions}

    def _create_obfuscation_expression(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name", "regex")
        expression = _pick(
            params, {"name": "name", "regex": "regex", "description": "description"}
        )
        result = self._log_config_mutation(
            "logConfigurationsCreateObfuscationExpression",
            "$accountId: Int!, $expression: LogConfigurationsCreateObfuscationExpressionInput!",
            {"accountId": account_id, "expression": expression},
            self._OBFUSCATION_EXPRESSION_FIELDS,
            credentials,
            False,
        )
        return {"obfuscation_expression": result}

    def _update_obfuscation_expression(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "expression_id")
        expression = _pick(
            params, {"name": "name", "regex": "regex", "description": "description"}
        )
        if not expression:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        result = self._log_config_mutation(
            "logConfigurationsUpdateObfuscationExpression",
            "$accountId: Int!, $expression: LogConfigurationsUpdateObfuscationExpressionInput!",
            {
                "accountId": account_id,
                "expression": {"id": params["expression_id"], **expression},
            },
            self._OBFUSCATION_EXPRESSION_FIELDS,
            credentials,
            False,
        )
        return {"obfuscation_expression": result}

    def _delete_obfuscation_expression(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "expression_id")
        self._log_config_mutation(
            "logConfigurationsDeleteObfuscationExpression",
            "$accountId: Int!, $id: ID!",
            {"accountId": account_id, "id": params["expression_id"]},
            "id",
            credentials,
            False,
        )
        return {"deleted": True, "expression_id": params["expression_id"]}

    @staticmethod
    def _obfuscation_rule_input(params: dict) -> dict:
        return _pick(
            params,
            {
                "name": "name",
                "description": "description",
                "enabled": "enabled",
                "filter": "filter",
                "actions": "actions",
            },
        )

    def _list_obfuscation_rules(self, params: dict, credentials: dict) -> dict:
        rules = self._log_config_list(
            "obfuscationRules", self._OBFUSCATION_RULE_FIELDS, params, credentials
        )
        return {"obfuscation_rules": rules}

    def _create_obfuscation_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name", "filter", "actions")
        rule = {"enabled": True, **self._obfuscation_rule_input(params)}
        result = self._log_config_mutation(
            "logConfigurationsCreateObfuscationRule",
            "$accountId: Int!, $rule: LogConfigurationsCreateObfuscationRuleInput!",
            {"accountId": account_id, "rule": rule},
            self._OBFUSCATION_RULE_FIELDS,
            credentials,
            False,
        )
        return {"obfuscation_rule": result}

    def _update_obfuscation_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        rule = self._obfuscation_rule_input(params)
        if not rule:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        result = self._log_config_mutation(
            "logConfigurationsUpdateObfuscationRule",
            "$accountId: Int!, $rule: LogConfigurationsUpdateObfuscationRuleInput!",
            {"accountId": account_id, "rule": {"id": params["rule_id"], **rule}},
            self._OBFUSCATION_RULE_FIELDS,
            credentials,
            False,
        )
        return {"obfuscation_rule": result}

    def _delete_obfuscation_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        self._log_config_mutation(
            "logConfigurationsDeleteObfuscationRule",
            "$accountId: Int!, $id: ID!",
            {"accountId": account_id, "id": params["rule_id"]},
            "id",
            credentials,
            False,
        )
        return {"deleted": True, "rule_id": params["rule_id"]}

    # --- Alerts: outlier and compound conditions ---

    def _create_outlier_condition(self, params: dict, credentials: dict) -> dict:
        _require(
            params, "policy_id", "name", "nrql_query", "terms", "outlier_configuration"
        )
        params = {"enabled": True, **params}
        return self._condition_mutation(
            "alertsNrqlConditionOutlierCreate",
            "AlertsNrqlConditionOutlierInput",
            "policy_id",
            params,
            credentials,
        )

    def _update_outlier_condition(self, params: dict, credentials: dict) -> dict:
        _require(params, "condition_id")
        return self._condition_mutation(
            "alertsNrqlConditionOutlierUpdate",
            "AlertsNrqlConditionUpdateOutlierInput",
            "condition_id",
            params,
            credentials,
        )

    _COMPOUND_CONDITION_FIELDS = """
        id
        name
        description
        enabled
        entityGuid
        policyId
        runbookUrl
        thresholdDuration
        titleTemplate
        triggerExpression
        facetMatchingBehavior
        componentConditions { id alias }
    """

    @staticmethod
    def _compound_condition_input(params: dict) -> dict:
        return _pick(
            params,
            {
                "name": "name",
                "description": "description",
                "enabled": "enabled",
                "component_conditions": "componentConditions",
                "trigger_expression": "triggerExpression",
                "threshold_duration": "thresholdDuration",
                "facet_matching_behavior": "facetMatchingBehavior",
                "runbook_url": "runbookUrl",
                "title_template": "titleTemplate",
                "policy_id": "policyId",
            },
        )

    def _list_compound_conditions(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = f"""
        query($accountId: Int!, $filter: AlertsCompoundConditionFilterInput, $cursor: String) {{
          actor {{
            account(id: $accountId) {{
              alerts {{
                compoundConditions(filter: $filter, cursor: $cursor) {{
                  totalCount
                  nextCursor
                  items {{ {self._COMPOUND_CONDITION_FIELDS} }}
                }}
              }}
            }}
          }}
        }}
        """
        variables = {"accountId": account_id}
        if params.get("condition_ids"):
            variables["filter"] = {"id": {"in": list(params["condition_ids"])}}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        page = _dig(data, "actor", "account", "alerts", "compoundConditions") or {}
        return _paged("compound_conditions", page.get("items") or [], page)

    def _create_compound_condition(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(
            params, "policy_id", "name", "component_conditions", "trigger_expression"
        )
        condition = {"enabled": True, **self._compound_condition_input(params)}
        condition.pop("policyId", None)
        query = f"""
        mutation($accountId: Int!, $policyId: ID!, $condition: AlertsCompoundConditionInput!) {{
          alertsCompoundConditionCreate(
            accountId: $accountId, policyId: $policyId, compoundAlertCondition: $condition
          ) {{ {self._COMPOUND_CONDITION_FIELDS} }}
        }}
        """
        data = self._graphql(
            query,
            {
                "accountId": account_id,
                "policyId": params["policy_id"],
                "condition": condition,
            },
            credentials,
        )
        return {"compound_condition": data.get("alertsCompoundConditionCreate") or {}}

    def _update_compound_condition(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "condition_id")
        condition = self._compound_condition_input(params)
        if not condition:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = f"""
        mutation($accountId: Int!, $id: ID!, $condition: AlertsCompoundConditionUpdateInput!) {{
          alertsCompoundConditionUpdate(
            accountId: $accountId, id: $id, compoundAlertCondition: $condition
          ) {{ {self._COMPOUND_CONDITION_FIELDS} }}
        }}
        """
        data = self._graphql(
            query,
            {
                "accountId": account_id,
                "id": params["condition_id"],
                "condition": condition,
            },
            credentials,
        )
        return {"compound_condition": data.get("alertsCompoundConditionUpdate") or {}}

    def _delete_compound_condition(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "condition_id")
        query = """
        mutation($accountId: Int!, $id: ID!) {
          alertsCompoundConditionDelete(accountId: $accountId, id: $id) { id }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": params["condition_id"]}, credentials
        )
        deleted = data.get("alertsCompoundConditionDelete") or {}
        return {
            "deleted": True,
            "condition_id": deleted.get("id") or params["condition_id"],
        }

    # --- Synthetics: steps, downtimes, automated tests ---

    def _get_synthetics_steps(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "monitor_guid")
        query = """
        query($accountId: Int!, $monitorGuid: EntityGuid!) {
          actor {
            account(id: $accountId) {
              synthetics {
                steps(monitorGuid: $monitorGuid) { ordinal type values }
              }
            }
          }
        }
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "monitorGuid": params["monitor_guid"]},
            credentials,
        )
        steps = _dig(data, "actor", "account", "synthetics", "steps") or []
        return {"steps": steps}

    _DOWNTIME_FIELDS = """
        guid
        accountId
        name
        monitorGuids
        startTime
        endTime
        timezone
    """
    _DOWNTIME_END_REPEAT = "endRepeat { onDate onRepeat }"
    _DOWNTIME_FREQUENCY = (
        "frequency { daysOfMonth daysOfWeek { ordinalDayOfMonth weekDay } }"
    )
    # kind: (mutation, extra (variable, GraphQL type, param), extra selected fields)
    _DOWNTIME_KINDS = {
        "once": ("syntheticsCreateOnceMonitorDowntime", (), ""),
        "daily": (
            "syntheticsCreateDailyMonitorDowntime",
            (("endRepeat", "SyntheticsDateWindowEndConfig", "end_repeat"),),
            _DOWNTIME_END_REPEAT,
        ),
        "weekly": (
            "syntheticsCreateWeeklyMonitorDowntime",
            (
                ("endRepeat", "SyntheticsDateWindowEndConfig", "end_repeat"),
                (
                    "maintenanceDays",
                    "[SyntheticsMonitorDowntimeWeekDays]!",
                    "maintenance_days",
                ),
            ),
            f"{_DOWNTIME_END_REPEAT} maintenanceDays",
        ),
        "monthly": (
            "syntheticsCreateMonthlyMonitorDowntime",
            (
                ("endRepeat", "SyntheticsDateWindowEndConfig", "end_repeat"),
                (
                    "frequency",
                    "SyntheticsMonitorDowntimeMonthlyFrequency!",
                    "frequency",
                ),
            ),
            f"{_DOWNTIME_END_REPEAT} {_DOWNTIME_FREQUENCY}",
        ),
    }

    def _create_downtime(self, kind: str, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        mutation, extras, extra_fields = self._DOWNTIME_KINDS[kind]
        required = ["name", "start_time", "end_time", "timezone"]
        required += [p for _, gql_type, p in extras if gql_type.endswith("!")]
        _require(params, *required)
        declared = [
            "$accountId: Int!",
            "$name: String!",
            "$startTime: NaiveDateTime!",
            "$endTime: NaiveDateTime!",
            "$timezone: String!",
            "$monitorGuids: [EntityGuid]",
        ]
        variables = {
            "accountId": account_id,
            "name": params["name"],
            "startTime": params["start_time"],
            "endTime": params["end_time"],
            "timezone": params["timezone"],
            "monitorGuids": list(params.get("monitor_guids") or []),
        }
        for var, gql_type, param in extras:
            declared.append(f"${var}: {gql_type}")
            if params.get(param) is not None:
                variables[var] = params[param]
        args = ", ".join(f"{d.split(':')[0][1:]}: {d.split(':')[0]}" for d in declared)
        query = f"""
        mutation({", ".join(declared)}) {{
          {mutation}({args}) {{
            {self._DOWNTIME_FIELDS}
            {extra_fields}
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        return {"downtime": data.get(mutation) or {}}

    def _list_monitor_downtimes(self, params: dict, credentials: dict) -> dict:
        entities, page = self._synthetics_entity_search(
            "MONITOR_DOWNTIME", "", params, credentials
        )
        downtimes = [
            {
                "guid": e.get("guid"),
                "name": e.get("name"),
                "account_id": e.get("accountId"),
                "tags": {t["key"]: t["values"] for t in (e.get("tags") or [])},
            }
            for e in entities
        ]
        return _paged("downtimes", downtimes, page)

    def _create_once_downtime(self, params: dict, credentials: dict) -> dict:
        return self._create_downtime("once", params, credentials)

    def _create_daily_downtime(self, params: dict, credentials: dict) -> dict:
        return self._create_downtime("daily", params, credentials)

    def _create_weekly_downtime(self, params: dict, credentials: dict) -> dict:
        return self._create_downtime("weekly", params, credentials)

    def _create_monthly_downtime(self, params: dict, credentials: dict) -> dict:
        return self._create_downtime("monthly", params, credentials)

    def _update_downtime(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        variables = {"guid": params["guid"]}
        if params.get("name") is not None:
            variables["name"] = params["name"]
        if params.get("monitor_guids") is not None:
            variables["monitorGuids"] = list(params["monitor_guids"])
        schedule = _pick(
            params,
            {
                "start_time": "startTime",
                "end_time": "endTime",
                "timezone": "timezone",
                "end_repeat": "endRepeat",
                "maintenance_days": "maintenanceDays",
                "frequency": "frequency",
            },
        )
        if schedule:
            kind = params.get("schedule")
            if kind not in self._DOWNTIME_KINDS:
                raise ExecutionError(
                    BAD_REQUEST,
                    "schedule must be once, daily, weekly or monthly "
                    "when changing times",
                )
            variables[kind] = schedule
        if len(variables) == 1:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = f"""
        mutation(
          $guid: EntityGuid!, $name: String, $monitorGuids: [EntityGuid],
          $once: SyntheticsMonitorDowntimeOnceConfig,
          $daily: SyntheticsMonitorDowntimeDailyConfig,
          $weekly: SyntheticsMonitorDowntimeWeeklyConfig,
          $monthly: SyntheticsMonitorDowntimeMonthlyConfig
        ) {{
          syntheticsEditMonitorDowntime(
            guid: $guid, name: $name, monitorGuids: $monitorGuids,
            once: $once, daily: $daily, weekly: $weekly, monthly: $monthly
          ) {{
            {self._DOWNTIME_FIELDS}
            {self._DOWNTIME_END_REPEAT}
            {self._DOWNTIME_FREQUENCY}
            maintenanceDays
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        return {"downtime": data.get("syntheticsEditMonitorDowntime") or {}}

    def _delete_downtime(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          syntheticsDeleteMonitorDowntime(guid: $guid) { guid }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        deleted = data.get("syntheticsDeleteMonitorDowntime") or {}
        return {"deleted": True, "guid": deleted.get("guid") or params["guid"]}

    def _start_automated_test(self, params: dict, credentials: dict) -> dict:
        _require(params, "tests")
        tests = []
        for test in params["tests"]:
            if not isinstance(test, dict) or not test.get("monitor_guid"):
                raise ExecutionError(BAD_REQUEST, "each test needs a monitor_guid")
            entry = {"monitorGuid": test["monitor_guid"]}
            config = _pick(
                test, {"is_blocking": "isBlocking", "overrides": "overrides"}
            )
            if config:
                entry["config"] = config
            tests.append(entry)
        variables = {"tests": tests}
        config = _pick(
            params,
            {
                "batch_name": "batchName",
                "branch": "branch",
                "commit": "commit",
                "deep_link": "deepLink",
                "platform": "platform",
                "repository": "repository",
            },
        )
        if config:
            variables["config"] = config
        query = """
        mutation(
          $config: SyntheticsAutomatedTestConfigInput,
          $tests: [SyntheticsAutomatedTestMonitorInput]
        ) {
          syntheticsStartAutomatedTest(config: $config, tests: $tests) { batchId }
        }
        """
        data = self._graphql(query, variables, credentials)
        return {
            "batch_id": _dig(data, "syntheticsStartAutomatedTest", "batchId"),
        }

    def _get_automated_test_result(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "batch_id")
        query = """
        query($accountId: Int!, $batchId: String!) {
          actor {
            account(id: $accountId) {
              synthetics {
                automatedTestResult(batchId: $batchId) {
                  status
                  startTimestamp
                  finishTimestamp
                  config { batchName branch commit deepLink platform repository }
                  tests {
                    id
                    batchId
                    monitorGuid
                    monitorId
                    monitorName
                    location
                    locationLabel
                    result
                    resultsUrl
                    duration
                    error
                    type
                    typeLabel
                    automatedTestMonitorConfig { isBlocking }
                  }
                }
              }
            }
          }
        }
        """
        data = self._graphql(
            query, {"accountId": account_id, "batchId": params["batch_id"]}, credentials
        )
        result = _dig(data, "actor", "account", "synthetics", "automatedTestResult")
        if not result:
            raise ExecutionError(NOT_FOUND, f"batch not found: {params['batch_id']}")
        return {"result": result}

    # --- Entity management helpers (pipeline rules, teams, scorecards, collections) ---

    _EM_BASE_FIELDS = """
        id
        name
        type
        scope { id type }
        tags { key values }
        metadata { createdAt updatedAt version }
    """

    def _em_search(
        self, entity_type: str, fragment: str, params: dict, credentials: dict
    ) -> dict:
        query = f"""
        query($query: String!, $cursor: String) {{
          actor {{
            entityManagement {{
              entitySearch(query: $query, cursor: $cursor) {{
                entities {{
                  {self._EM_BASE_FIELDS}
                  {fragment}
                }}
                nextCursor
              }}
            }}
          }}
        }}
        """
        variables = {"query": f"type = '{entity_type}'"}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        return _dig(data, "actor", "entityManagement", "entitySearch") or {}

    def _em_get(
        self, entity_id: str, fragment: str, label: str, credentials: dict
    ) -> dict:
        query = f"""
        query($id: ID!) {{
          actor {{
            entityManagement {{
              entity(id: $id) {{
                {self._EM_BASE_FIELDS}
                {fragment}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(query, {"id": entity_id}, credentials)
        entity = _dig(data, "actor", "entityManagement", "entity")
        if not entity:
            raise ExecutionError(NOT_FOUND, f"{label} not found: {entity_id}")
        return entity

    def _em_delete(self, params: dict, credentials: dict) -> dict:
        _require(params, "id")
        query = """
        mutation($id: ID!, $version: Int) {
          entityManagementDelete(id: $id, version: $version) { id }
        }
        """
        variables = {"id": params["id"]}
        if params.get("version") is not None:
            variables["version"] = params["version"]
        data = self._graphql(query, variables, credentials)
        deleted = data.get("entityManagementDelete") or {}
        return {"deleted": True, "id": deleted.get("id") or params["id"]}

    def _em_mutation(
        self,
        mutation: str,
        input_name: str,
        input_type: str,
        entity: dict,
        fragment: str,
        credentials: dict,
        entity_id: Optional[str] = None,
        version: Optional[int] = None,
    ) -> dict:
        declared = [f"${input_name}: {input_type}!"]
        args = [f"{input_name}: ${input_name}"]
        variables = {input_name: entity}
        if entity_id is not None:
            declared.append("$id: ID!")
            args.append("id: $id")
            variables["id"] = entity_id
        if version is not None:
            declared.append("$version: Int")
            args.append("version: $version")
            variables["version"] = version
        query = f"""
        mutation({", ".join(declared)}) {{
          {mutation}({", ".join(args)}) {{
            entity {{
              {self._EM_BASE_FIELDS}
              {fragment}
            }}
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        return _dig(data, mutation, "entity") or {}

    def _em_description(
        self, entity_id: str, entity_type: str, label: str, credentials: dict
    ) -> str:
        entity = self._em_get(
            entity_id, f"... on {entity_type} {{ description }}", label, credentials
        )
        return entity.get("description") or ""

    @staticmethod
    def _em_tags(params: dict, entity: dict) -> dict:
        if params.get("tags") is not None:
            entity["tags"] = _tag_list(params["tags"])
        return entity

    # --- Data management: pipeline cloud rules ---

    _PIPELINE_RULE_FRAGMENT = (
        "... on EntityManagementPipelineCloudRuleEntity { description nrql }"
    )

    def _list_pipeline_cloud_rules(self, params: dict, credentials: dict) -> dict:
        page = self._em_search(
            "PIPELINE_CLOUD_RULE", self._PIPELINE_RULE_FRAGMENT, params, credentials
        )
        return _paged("rules", page.get("entities") or [], page)

    def _get_pipeline_cloud_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule_id")
        rule = self._em_get(
            params["rule_id"],
            self._PIPELINE_RULE_FRAGMENT,
            "pipeline cloud rule",
            credentials,
        )
        return {"rule": rule}

    def _create_pipeline_cloud_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name", "nrql")
        entity = _pick(
            params, {"name": "name", "nrql": "nrql", "description": "description"}
        )
        entity["scope"] = {"id": str(account_id), "type": "ACCOUNT"}
        rule = self._em_mutation(
            "entityManagementCreatePipelineCloudRule",
            "pipelineCloudRuleEntity",
            "EntityManagementPipelineCloudRuleEntityCreateInput",
            self._em_tags(params, entity),
            self._PIPELINE_RULE_FRAGMENT,
            credentials,
        )
        return {"rule": rule}

    def _update_pipeline_cloud_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule_id")
        entity = self._em_tags(
            params,
            _pick(
                params, {"name": "name", "nrql": "nrql", "description": "description"}
            ),
        )
        if not entity:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        rule = self._em_mutation(
            "entityManagementUpdatePipelineCloudRule",
            "pipelineCloudRuleEntity",
            "EntityManagementPipelineCloudRuleEntityUpdateInput",
            entity,
            self._PIPELINE_RULE_FRAGMENT,
            credentials,
            entity_id=params["rule_id"],
            version=params.get("version"),
        )
        return {"rule": rule}

    def _delete_pipeline_cloud_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule_id")
        return self._em_delete(
            {"id": params["rule_id"], "version": params.get("version")}, credentials
        )

    # --- Data management: limits ---

    _LIMIT_FIELDS = """
        name
        category
        description
        documentationLink
        limitReachedBehaviorDescription
        timeInterval
        type
        unit
        value
    """

    def _list_data_limits(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = f"""
        query($accountId: Int!) {{
          actor {{
            account(id: $accountId) {{
              dataManagement {{ limits {{ {self._LIMIT_FIELDS} }} }}
            }}
          }}
        }}
        """
        data = self._graphql(query, {"accountId": account_id}, credentials)
        limits = _dig(data, "actor", "account", "dataManagement", "limits") or []
        return {"limits": limits}

    def _create_account_limit(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "limit_name", "override_value", "override_reason")
        limit = {
            "limit": {"name": params["limit_name"]},
            "overrideValue": params["override_value"],
            "overrideReason": params["override_reason"],
        }
        if params.get("qualifier"):
            limit["qualifier"] = params["qualifier"]
        query = f"""
        mutation($accountId: Int!, $accountLimit: DataManagementAccountLimitInput) {{
          dataManagementCreateAccountLimit(
            accountId: $accountId, accountLimit: $accountLimit
          ) {{ {self._LIMIT_FIELDS} }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "accountLimit": limit}, credentials
        )
        return {"limit": data.get("dataManagementCreateAccountLimit") or {}}

    # --- Data management: events to metrics ---

    _E2M_FIELDS = "id name enabled description nrql accountId createdAt updatedAt"

    def _e2m_mutation(
        self, mutation: str, arg: str, input_type: str, rules: list, credentials: dict
    ) -> list:
        query = f"""
        mutation($rules: [{input_type}]!) {{
          {mutation}({arg}: $rules) {{
            successes {{ {self._E2M_FIELDS} }}
            failures {{ errors {{ description reason }} }}
          }}
        }}
        """
        data = self._graphql(query, {"rules": rules}, credentials)
        result = data.get(mutation) or {}
        for failure in result.get("failures") or []:
            _raise_on_errors(failure, f"{mutation} failed")
        return result.get("successes") or []

    def _list_e2m_rules(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        if params.get("rule_ids"):
            selection = "rulesById(ruleIds: $ruleIds)"
            declared = ", $ruleIds: [ID]!"
        else:
            selection = "allRules"
            declared = ""
        query = f"""
        query($accountId: Int!{declared}) {{
          actor {{
            account(id: $accountId) {{
              eventsToMetrics {{ {selection} {{ rules {{ {self._E2M_FIELDS} }} }} }}
            }}
          }}
        }}
        """
        variables = {"accountId": account_id}
        if params.get("rule_ids"):
            variables["ruleIds"] = [str(r) for r in params["rule_ids"]]
        data = self._graphql(query, variables, credentials)
        e2m = _dig(data, "actor", "account", "eventsToMetrics") or {}
        container = e2m.get("rulesById") or e2m.get("allRules") or {}
        return {"rules": container.get("rules") or []}

    def _create_e2m_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name", "nrql")
        rule = {"accountId": account_id, "name": params["name"], "nrql": params["nrql"]}
        if params.get("description"):
            rule["description"] = params["description"]
        rules = self._e2m_mutation(
            "eventsToMetricsCreateRule",
            "rules",
            "EventsToMetricsCreateRuleInput",
            [rule],
            credentials,
        )
        return {"rule": rules[0] if rules else {}}

    def _update_e2m_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        if not isinstance(params.get("enabled"), bool):
            raise ExecutionError(BAD_REQUEST, "enabled must be true or false")
        rules = self._e2m_mutation(
            "eventsToMetricsUpdateRule",
            "updates",
            "EventsToMetricsUpdateRuleInput",
            [
                {
                    "accountId": account_id,
                    "ruleId": str(params["rule_id"]),
                    "enabled": params["enabled"],
                }
            ],
            credentials,
        )
        return {"rule": rules[0] if rules else {}}

    def _delete_e2m_rule(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "rule_id")
        self._e2m_mutation(
            "eventsToMetricsDeleteRule",
            "deletes",
            "EventsToMetricsDeleteRuleInput",
            [{"accountId": account_id, "ruleId": str(params["rule_id"])}],
            credentials,
        )
        return {"deleted": True, "rule_id": str(params["rule_id"])}

    # --- Teams, scorecards and collections (entity management) ---

    _TEAM_FRAGMENT = """
        ... on EntityManagementTeamEntity {
          description
          aliases
          managers
          parentId
          hierarchyLevelId
          externalIntegration { externalId type }
          resources { content title type }
          membership { id }
          ownership { id }
        }
    """
    _SCORECARD_FRAGMENT = """
        ... on EntityManagementScorecardEntity {
          description
          progressLevels { id name description hexColorCode }
          rules { id }
        }
    """
    _SCORECARD_RULE_FRAGMENT = """
        ... on EntityManagementScorecardRuleEntity {
          description
          enabled
          impactWeight
          progressLevel
          runInterval
          nrqlEngine { accounts joinAccounts query }
          schedule { enabled firstRunAt period rrule scheduleAt timezone }
          lastExecutionStatus { checkedEntities executedAt executionStatus }
        }
    """

    @staticmethod
    def _em_scope(params: dict, entity: dict) -> dict:
        if params.get("scope_type") or params.get("scope_id"):
            _require(params, "scope_type", "scope_id")
            entity["scope"] = {
                "type": params["scope_type"],
                "id": str(params["scope_id"]),
            }
        return entity

    def _em_list(
        self, entity_type: str, fragment: str, key: str, params, credentials
    ) -> dict:
        page = self._em_search(entity_type, fragment, params, credentials)
        return _paged(key, page.get("entities") or [], page)

    _TEAM_MAP = {
        "name": "name",
        "description": "description",
        "aliases": "aliases",
        "managers": "managers",
        "parent_id": "parentId",
        "resources": "resources",
        "external_integration": "externalIntegration",
    }

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        return self._em_list("TEAM", self._TEAM_FRAGMENT, "teams", params, credentials)

    def _get_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        team = self._em_get(params["team_id"], self._TEAM_FRAGMENT, "team", credentials)
        return {"team": team}

    def _create_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        entity = self._em_scope(
            params, self._em_tags(params, _pick(params, self._TEAM_MAP))
        )
        team = self._em_mutation(
            "entityManagementCreateTeam",
            "teamEntity",
            "EntityManagementTeamEntityCreateInput",
            entity,
            self._TEAM_FRAGMENT,
            credentials,
        )
        return {"team": team}

    def _update_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        entity = self._em_tags(params, _pick(params, self._TEAM_MAP))
        if not entity:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        team = self._em_mutation(
            "entityManagementUpdateTeam",
            "teamEntity",
            "EntityManagementTeamEntityUpdateInput",
            entity,
            self._TEAM_FRAGMENT,
            credentials,
            entity_id=params["team_id"],
        )
        return {"team": team}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        return self._em_delete(
            {"id": params["team_id"], "version": params.get("version")}, credentials
        )

    _SCORECARD_MAP = {
        "name": "name",
        "description": "description",
        "progress_levels": "progressLevels",
    }

    def _list_scorecards(self, params: dict, credentials: dict) -> dict:
        return self._em_list(
            "SCORECARD", self._SCORECARD_FRAGMENT, "scorecards", params, credentials
        )

    def _get_scorecard(self, params: dict, credentials: dict) -> dict:
        _require(params, "scorecard_id")
        scorecard = self._em_get(
            params["scorecard_id"], self._SCORECARD_FRAGMENT, "scorecard", credentials
        )
        return {"scorecard": scorecard}

    def _create_scorecard(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        entity = self._em_scope(
            params, self._em_tags(params, _pick(params, self._SCORECARD_MAP))
        )
        scorecard = self._em_mutation(
            "entityManagementCreateScorecard",
            "scorecardEntity",
            "EntityManagementScorecardEntityCreateInput",
            entity,
            self._SCORECARD_FRAGMENT,
            credentials,
        )
        return {"scorecard": scorecard}

    def _update_scorecard(self, params: dict, credentials: dict) -> dict:
        _require(params, "scorecard_id")
        entity = self._em_tags(params, _pick(params, self._SCORECARD_MAP))
        if not entity:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        if "description" not in entity:
            entity["description"] = self._em_description(
                params["scorecard_id"],
                "EntityManagementScorecardEntity",
                "scorecard",
                credentials,
            )
        scorecard = self._em_mutation(
            "entityManagementUpdateScorecard",
            "scorecardEntity",
            "EntityManagementScorecardEntityUpdateInput",
            entity,
            self._SCORECARD_FRAGMENT,
            credentials,
            entity_id=params["scorecard_id"],
        )
        return {"scorecard": scorecard}

    def _delete_scorecard(self, params: dict, credentials: dict) -> dict:
        _require(params, "scorecard_id")
        return self._em_delete(
            {"id": params["scorecard_id"], "version": params.get("version")},
            credentials,
        )

    @staticmethod
    def _scorecard_rule_input(params: dict) -> dict:
        entity = _pick(
            params,
            {
                "name": "name",
                "description": "description",
                "enabled": "enabled",
                "impact_weight": "impactWeight",
                "progress_level": "progressLevel",
                "run_interval": "runInterval",
                "schedule": "schedule",
            },
        )
        if params.get("nrql_query"):
            entity["nrqlEngine"] = {
                "query": params["nrql_query"],
                "accounts": _account_ids(params.get("account_ids")),
                "joinAccounts": _account_ids(params.get("join_account_ids")),
            }
        return entity

    def _list_scorecard_rules(self, params: dict, credentials: dict) -> dict:
        return self._em_list(
            "SCORECARD_RULE",
            self._SCORECARD_RULE_FRAGMENT,
            "rules",
            params,
            credentials,
        )

    def _create_scorecard_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "nrql_query", "account_ids")
        entity = {"enabled": True, **self._scorecard_rule_input(params)}
        entity = self._em_scope(params, self._em_tags(params, entity))
        rules_collection = None
        if params.get("scorecard_id"):
            scorecard = self._em_get(
                params["scorecard_id"],
                "... on EntityManagementScorecardEntity { rules { id } }",
                "scorecard",
                credentials,
            )
            rules_collection = _dig(scorecard, "rules", "id")
            if not rules_collection:
                raise ExecutionError(
                    NOT_FOUND,
                    f"scorecard has no rules collection: {params['scorecard_id']}",
                )
        rule = self._em_mutation(
            "entityManagementCreateScorecardRule",
            "scorecardRuleEntity",
            "EntityManagementScorecardRuleEntityCreateInput",
            entity,
            self._SCORECARD_RULE_FRAGMENT,
            credentials,
        )
        result = {"rule": rule}
        if rules_collection:
            if not rule.get("id"):
                raise ExecutionError(UPSTREAM_ERROR, "rule creation returned no id")
            self._em_members(
                "entityManagementAddCollectionMembers",
                rules_collection,
                [rule["id"]],
                credentials,
            )
            result["scorecard_id"] = params["scorecard_id"]
        return result

    def _update_scorecard_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule_id", "enabled")
        entity = self._em_tags(params, self._scorecard_rule_input(params))
        if "description" not in entity:
            entity["description"] = self._em_description(
                params["rule_id"],
                "EntityManagementScorecardRuleEntity",
                "scorecard rule",
                credentials,
            )
        rule = self._em_mutation(
            "entityManagementUpdateScorecardRule",
            "scorecardRuleEntity",
            "EntityManagementScorecardRuleEntityUpdateInput",
            entity,
            self._SCORECARD_RULE_FRAGMENT,
            credentials,
            entity_id=params["rule_id"],
        )
        return {"rule": rule}

    def _delete_scorecard_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "rule_id")
        return self._em_delete(
            {"id": params["rule_id"], "version": params.get("version")}, credentials
        )

    def _em_members(
        self, mutation: str, collection_id: str, ids: list, credentials: dict
    ) -> None:
        query = f"""
        mutation($collectionId: ID!, $ids: [ID!]!) {{
          {mutation}(collectionId: $collectionId, ids: $ids)
        }}
        """
        self._graphql(
            query, {"collectionId": collection_id, "ids": list(ids)}, credentials
        )

    def _list_collections(self, params: dict, credentials: dict) -> dict:
        return self._em_list("COLLECTION", "", "collections", params, credentials)

    def _create_collection(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        entity = self._em_scope(params, self._em_tags(params, {"name": params["name"]}))
        collection = self._em_mutation(
            "entityManagementCreateCollection",
            "collectionEntity",
            "EntityManagementCollectionEntityCreateInput",
            entity,
            "",
            credentials,
        )
        return {"collection": collection}

    def _update_collection(self, params: dict, credentials: dict) -> dict:
        _require(params, "collection_id")
        entity = self._em_tags(params, _pick(params, {"name": "name"}))
        if not entity:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        collection = self._em_mutation(
            "entityManagementUpdateCollection",
            "collectionEntity",
            "EntityManagementCollectionEntityUpdateInput",
            entity,
            "",
            credentials,
            entity_id=params["collection_id"],
        )
        return {"collection": collection}

    def _delete_collection(self, params: dict, credentials: dict) -> dict:
        _require(params, "collection_id")
        return self._em_delete(
            {"id": params["collection_id"], "version": params.get("version")},
            credentials,
        )

    def _list_collection_members(self, params: dict, credentials: dict) -> dict:
        _require(params, "collection_id")
        query = """
        query($id: ID!, $cursor: String) {
          actor {
            entityManagement {
              collectionElements(id: $id, cursor: $cursor) {
                entities { id name type tags { key values } }
                nextCursor
              }
            }
          }
        }
        """
        variables = {"id": params["collection_id"]}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        page = _dig(data, "actor", "entityManagement", "collectionElements") or {}
        return _paged("members", page.get("entities") or [], page)

    def _add_collection_members(self, params: dict, credentials: dict) -> dict:
        _require(params, "collection_id", "member_ids")
        self._em_members(
            "entityManagementAddCollectionMembers",
            params["collection_id"],
            params["member_ids"],
            credentials,
        )
        return {
            "collection_id": params["collection_id"],
            "added": list(params["member_ids"]),
        }

    def _remove_collection_members(self, params: dict, credentials: dict) -> dict:
        _require(params, "collection_id", "member_ids")
        self._em_members(
            "entityManagementRemoveCollectionMembers",
            params["collection_id"],
            params["member_ids"],
            credentials,
        )
        return {
            "collection_id": params["collection_id"],
            "removed": list(params["member_ids"]),
        }

    # --- APM: key transactions and agent applications ---

    def _list_key_transactions(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = """
        query($query: String!, $cursor: String) {
          actor {
            entitySearch(query: $query) {
              results(cursor: $cursor) {
                entities { guid name accountId reporting tags { key values } }
                nextCursor
              }
            }
          }
        }
        """
        variables = {"query": f"type = 'KEY_TRANSACTION' AND accountId = {account_id}"}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        results = _dig(data, "actor", "entitySearch", "results") or {}
        transactions = [
            {
                "guid": e.get("guid"),
                "name": e.get("name"),
                "account_id": e.get("accountId"),
                "reporting": e.get("reporting"),
                "tags": {t["key"]: t["values"] for t in (e.get("tags") or [])},
            }
            for e in results.get("entities") or []
        ]
        return _paged("key_transactions", transactions, results)

    def _create_key_transaction(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "application_guid",
            "name",
            "metric_name",
            "apdex_target",
            "browser_apdex_target",
        )
        query = """
        mutation(
          $applicationGuid: EntityGuid!, $name: String!, $metricName: String!,
          $apdexTarget: Float!, $browserApdexTarget: Float!
        ) {
          keyTransactionCreate(
            applicationGuid: $applicationGuid, name: $name, metricName: $metricName,
            apdexTarget: $apdexTarget, browserApdexTarget: $browserApdexTarget
          ) {
            guid
            name
            metricName
            apdexTarget
            browserApdexTarget
            application { guid }
          }
        }
        """
        variables = {
            "applicationGuid": params["application_guid"],
            "name": params["name"],
            "metricName": params["metric_name"],
            "apdexTarget": params["apdex_target"],
            "browserApdexTarget": params["browser_apdex_target"],
        }
        data = self._graphql(query, variables, credentials)
        return {"key_transaction": data.get("keyTransactionCreate") or {}}

    def _update_key_transaction(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        fields = _pick(
            params,
            {
                "name": "name",
                "apdex_target": "apdexTarget",
                "browser_apdex_target": "browserApdexTarget",
            },
        )
        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = """
        mutation(
          $guid: EntityGuid!, $name: String, $apdexTarget: Float, $browserApdexTarget: Float
        ) {
          keyTransactionUpdate(
            guid: $guid, name: $name, apdexTarget: $apdexTarget,
            browserApdexTarget: $browserApdexTarget
          ) {
            name
            apdexTarget
            browserApdexTarget
            application { guid }
          }
        }
        """
        data = self._graphql(query, {"guid": params["guid"], **fields}, credentials)
        return {
            "key_transaction": {
                "guid": params["guid"],
                **(data.get("keyTransactionUpdate") or {}),
            }
        }

    def _delete_key_transaction(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          keyTransactionDelete(guid: $guid) { success }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        if _dig(data, "keyTransactionDelete", "success") is not True:
            raise ExecutionError(UPSTREAM_ERROR, "key transaction deletion failed")
        return {"deleted": True, "guid": params["guid"]}

    @staticmethod
    def _browser_settings(params: dict) -> dict:
        return _pick(
            params,
            {
                "cookies_enabled": "cookiesEnabled",
                "distributed_tracing_enabled": "distributedTracingEnabled",
                "loader_type": "loaderType",
            },
        )

    # loaderScript / jsLoaderScript embed the browser license key, so they are never selected.
    _BROWSER_APP_FIELDS = """
        guid
        name
        settings { cookiesEnabled distributedTracingEnabled loaderType }
    """

    def _create_browser_application(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name")
        query = f"""
        mutation($accountId: Int!, $name: String!, $settings: AgentApplicationBrowserSettingsInput) {{
          agentApplicationCreateBrowser(accountId: $accountId, name: $name, settings: $settings) {{
            {self._BROWSER_APP_FIELDS}
          }}
        }}
        """
        variables = {"accountId": account_id, "name": params["name"]}
        settings = self._browser_settings(params)
        if settings:
            variables["settings"] = settings
        data = self._graphql(query, variables, credentials)
        return {"application": data.get("agentApplicationCreateBrowser") or {}}

    def _enable_apm_browser(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!, $settings: AgentApplicationBrowserSettingsInput) {
          agentApplicationEnableApmBrowser(guid: $guid, settings: $settings) {
            name
            settings { cookiesEnabled distributedTracingEnabled loaderType }
          }
        }
        """
        variables = {"guid": params["guid"]}
        settings = self._browser_settings(params)
        if settings:
            variables["settings"] = settings
        data = self._graphql(query, variables, credentials)
        return {
            "application": {
                "guid": params["guid"],
                **(data.get("agentApplicationEnableApmBrowser") or {}),
            }
        }

    def _update_application_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        settings = _pick(
            params,
            {
                "alias": "alias",
                "apm_config": "apmConfig",
                "browser_config": "browserConfig",
                "browser_monitoring": "browserMonitoring",
                "error_collector": "errorCollector",
                "jfr": "jfr",
                "mobile_settings": "mobileSettings",
                "slow_sql": "slowSql",
                "thread_profiler": "threadProfiler",
                "tracer_type": "tracerType",
                "transaction_tracer": "transactionTracer",
            },
        )
        if not settings:
            raise ExecutionError(
                BAD_REQUEST, "at least one setting to update is required"
            )
        query = """
        mutation($guid: EntityGuid!, $settings: AgentApplicationSettingsUpdateInput!) {
          agentApplicationSettingsUpdate(guid: $guid, settings: $settings) {
            guid
            name
            alias
            apmSettings {
              apmConfig { apdexTarget useServerSideConfig }
              errorCollector {
                enabled expectedErrorClasses expectedErrorCodes
                ignoredErrorClasses ignoredErrorCodes
              }
              jfr { enabled }
              originalName
              slowSql { enabled }
              threadProfiler { enabled }
              tracerType
              transactionTracer {
                enabled captureMemcacheKeys explainEnabled explainThresholdType
                explainThresholdValue logSql recordSql stackTraceThreshold
                transactionThresholdType transactionThresholdValue
              }
            }
            browserSettings {
              browserConfig { apdexTarget }
              browserMonitoring {
                ajax { denyList }
                distributedTracing {
                  enabled allowedOrigins corsEnabled corsUseNewrelicHeader
                  corsUseTracecontextHeaders excludeNewrelicHeader
                }
                loader
                privacy { cookiesEnabled }
              }
            }
            errors { description errorClass field }
          }
        }
        """
        data = self._graphql(
            query, {"guid": params["guid"], "settings": settings}, credentials
        )
        result = data.get("agentApplicationSettingsUpdate") or {}
        _raise_on_errors(result, "settings update failed")
        return {"application": result}

    def _delete_agent_application(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          agentApplicationDelete(guid: $guid) { success }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        if _dig(data, "agentApplicationDelete", "success") is not True:
            raise ExecutionError(UPSTREAM_ERROR, "application deletion failed")
        return {"deleted": True, "guid": params["guid"]}

    def _list_nrql_history(self, params: dict, credentials: dict) -> dict:
        query = """
        query {
          actor {
            queryHistory { nrql { accountIds query createdAt } }
          }
        }
        """
        data = self._graphql(query, {}, credentials)
        history = _dig(data, "actor", "queryHistory", "nrql") or []
        return {
            "queries": [
                {
                    "query": q.get("query"),
                    "account_ids": q.get("accountIds") or [],
                    "created_at": q.get("createdAt"),
                }
                for q in history
            ]
        }

    # --- Authorization management (roles, access grants) ---

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        query = """
        query($cursor: String, $id: [ID!]) {
          actor {
            organization {
              authorizationManagement {
                roles(cursor: $cursor, id: $id) {
                  roles { id name displayName scope type }
                  totalCount
                  nextCursor
                }
              }
            }
          }
        }
        """
        variables = {}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        if params.get("role_ids"):
            variables["id"] = [str(r) for r in params["role_ids"]]
        data = self._graphql(query, variables, credentials)
        page = (
            _dig(data, "actor", "organization", "authorizationManagement", "roles")
            or {}
        )
        return _paged("roles", page.get("roles") or [], page)

    @staticmethod
    def _access_options(params: dict) -> dict:
        _require(params, "group_id")
        options = {"groupId": str(params["group_id"])}
        options.update(
            _pick(
                params,
                {
                    "account_access_grants": "accountAccessGrants",
                    "group_access_grants": "groupAccessGrants",
                    "entity_access_grants": "entityAccessGrants",
                },
            )
        )
        if params.get("organization_role_ids"):
            options["organizationAccessGrants"] = [
                {"roleId": str(r)} for r in params["organization_role_ids"]
            ]
        if len(options) == 1:
            raise ExecutionError(BAD_REQUEST, "at least one access grant is required")
        return options

    def _access_mutation(
        self, mutation: str, arg: str, input_type: str, params: dict, credentials
    ) -> dict:
        query = f"""
        mutation($options: {input_type}) {{
          {mutation}({arg}: $options) {{
            accessGrants {{ id }}
            roles {{
              id roleId name displayName type accountId organizationId groupId
              dataAccessPolicyId
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"options": self._access_options(params)}, credentials
        )
        result = data.get(mutation) or {}
        return {
            "group_id": str(params["group_id"]),
            "access_grant_ids": [g.get("id") for g in result.get("accessGrants") or []],
            "roles": result.get("roles") or [],
        }

    def _grant_access(self, params: dict, credentials: dict) -> dict:
        return self._access_mutation(
            "authorizationManagementGrantAccess",
            "grantAccessOptions",
            "AuthorizationManagementGrantAccess",
            params,
            credentials,
        )

    def _revoke_access(self, params: dict, credentials: dict) -> dict:
        return self._access_mutation(
            "authorizationManagementRevokeAccess",
            "revokeAccessOptions",
            "AuthorizationManagementRevokeAccess",
            params,
            credentials,
        )

    # --- Cloud integrations ---

    _LINKED_ACCOUNT_FIELDS = """
        id
        name
        authLabel
        externalId
        nrAccountId
        disabled
        metricCollectionMode
        createdAt
        updatedAt
        provider { id name slug }
    """
    _LINKED_ACCOUNT_DETAIL = (
        _LINKED_ACCOUNT_FIELDS
        + "integrations { id name createdAt updatedAt service { id name slug } }"
    )
    _CLOUD_ERROR_FIELDS = "errors { type message linkedAccountId nrAccountId }"

    def _list_linked_accounts(self, params: dict, credentials: dict) -> dict:
        query = f"""
        query($provider: String) {{
          actor {{
            cloud {{
              linkedAccounts(provider: $provider) {{ {self._LINKED_ACCOUNT_DETAIL} }}
            }}
          }}
        }}
        """
        variables = {}
        if params.get("provider"):
            variables["provider"] = params["provider"]
        data = self._graphql(query, variables, credentials)
        return {"linked_accounts": _dig(data, "actor", "cloud", "linkedAccounts") or []}

    def _get_linked_account(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        linked_id = _int_param(params, "linked_account_id")
        query = f"""
        query($accountId: Int!, $id: Int!) {{
          actor {{
            account(id: $accountId) {{
              cloud {{
                linkedAccount(id: $id) {{ {self._LINKED_ACCOUNT_DETAIL} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "id": linked_id}, credentials
        )
        linked = _dig(data, "actor", "account", "cloud", "linkedAccount")
        if not linked:
            raise ExecutionError(NOT_FOUND, f"linked account not found: {linked_id}")
        return {"linked_account": linked}

    def _link_cloud_account(
        self, provider: str, entry: dict, params: dict, credentials: dict
    ) -> dict:
        account_id = _int_param(params)
        query = f"""
        mutation($accountId: Int!, $accounts: CloudLinkCloudAccountsInput!) {{
          cloudLinkAccount(accountId: $accountId, accounts: $accounts) {{
            linkedAccounts {{ {self._LINKED_ACCOUNT_FIELDS} }}
            {self._CLOUD_ERROR_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "accounts": {provider: [entry]}},
            credentials,
        )
        result = data.get("cloudLinkAccount") or {}
        _raise_on_errors(result, "cloud account link failed")
        linked = result.get("linkedAccounts") or []
        return {"linked_account": linked[0] if linked else {}}

    def _link_aws_account(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "arn")
        entry = _pick(
            params,
            {
                "name": "name",
                "arn": "arn",
                "metric_collection_mode": "metricCollectionMode",
            },
        )
        return self._link_cloud_account("aws", entry, params, credentials)

    def _link_gcp_account(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "project_id")
        entry = {"name": params["name"], "projectId": params["project_id"]}
        return self._link_cloud_account("gcp", entry, params, credentials)

    def _link_azure_account(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "name",
            "application_id",
            "client_secret",
            "subscription_id",
            "tenant_id",
        )
        # client_secret is sent only; the response never selects it.
        entry = {
            "name": params["name"],
            "applicationId": params["application_id"],
            "clientSecret": params["client_secret"],
            "subscriptionId": params["subscription_id"],
            "tenantId": params["tenant_id"],
        }
        return self._link_cloud_account("azure", entry, params, credentials)

    def _rename_linked_account(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        linked_id = _int_param(params, "linked_account_id")
        _require(params, "name")
        query = f"""
        mutation($accountId: Int!, $accounts: [CloudRenameAccountsInput!]!) {{
          cloudRenameAccount(accountId: $accountId, accounts: $accounts) {{
            linkedAccounts {{ {self._LINKED_ACCOUNT_FIELDS} }}
            {self._CLOUD_ERROR_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query,
            {
                "accountId": account_id,
                "accounts": [{"linkedAccountId": linked_id, "name": params["name"]}],
            },
            credentials,
        )
        result = data.get("cloudRenameAccount") or {}
        _raise_on_errors(result, "cloud account rename failed")
        linked = result.get("linkedAccounts") or []
        return {"linked_account": linked[0] if linked else {}}

    def _unlink_cloud_account(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        linked_id = _int_param(params, "linked_account_id")
        query = f"""
        mutation($accountId: Int!, $accounts: [CloudUnlinkAccountsInput!]!) {{
          cloudUnlinkAccount(accountId: $accountId, accounts: $accounts) {{
            unlinkedAccounts {{ id name }}
            {self._CLOUD_ERROR_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "accounts": [{"linkedAccountId": linked_id}]},
            credentials,
        )
        _raise_on_errors(data.get("cloudUnlinkAccount"), "cloud account unlink failed")
        return {"unlinked": True, "linked_account_id": linked_id}

    def _cloud_integrations(
        self, mutation: str, input_type: str, key: str, params: dict, credentials
    ) -> dict:
        account_id = _int_param(params)
        _require(params, "integrations")
        if not isinstance(params["integrations"], dict):
            raise ExecutionError(
                BAD_REQUEST, "integrations must be an object keyed by provider"
            )
        query = f"""
        mutation($accountId: Int!, $integrations: {input_type}!) {{
          {mutation}(accountId: $accountId, integrations: $integrations) {{
            {key} {{
              id
              name
              nrAccountId
              createdAt
              updatedAt
              linkedAccount {{ id name }}
              service {{ slug }}
            }}
            errors {{ type message linkedAccountId integrationSlug nrAccountId }}
          }}
        }}
        """
        data = self._graphql(
            query,
            {"accountId": account_id, "integrations": params["integrations"]},
            credentials,
        )
        result = data.get(mutation) or {}
        _raise_on_errors(result, f"{mutation} failed")
        return {"integrations": result.get(key) or []}

    def _configure_cloud_integrations(self, params: dict, credentials: dict) -> dict:
        return self._cloud_integrations(
            "cloudConfigureIntegration",
            "CloudIntegrationsInput",
            "integrations",
            params,
            credentials,
        )

    def _disable_cloud_integrations(self, params: dict, credentials: dict) -> dict:
        return self._cloud_integrations(
            "cloudDisableIntegration",
            "CloudDisableIntegrationsInput",
            "disabledIntegrations",
            params,
            credentials,
        )

    # --- Infinite Tracing trace observers ---

    _TRACE_OBSERVER_FIELDS = """
        id
        name
        status
        providerRegion
        endpoints {
          endpointType
          status
          agent { host port }
          https { host port url }
        }
    """

    def _list_trace_observers(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = f"""
        query($accountId: Int!) {{
          actor {{
            account(id: $accountId) {{
              edge {{ tracing {{ traceObservers {{ {self._TRACE_OBSERVER_FIELDS} }} }} }}
            }}
          }}
        }}
        """
        data = self._graphql(query, {"accountId": account_id}, credentials)
        observers = (
            _dig(data, "actor", "account", "edge", "tracing", "traceObservers") or []
        )
        return {"trace_observers": observers}

    def _trace_observer_mutation(
        self, mutation: str, input_type: str, config: dict, account_id: int, credentials
    ) -> dict:
        query = f"""
        mutation($accountId: Int!, $configs: [{input_type}!]!) {{
          {mutation}(accountId: $accountId, traceObserverConfigs: $configs) {{
            responses {{
              traceObserver {{ {self._TRACE_OBSERVER_FIELDS} }}
              errors {{ type message }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "configs": [config]}, credentials
        )
        responses = _dig(data, mutation, "responses") or [{}]
        _raise_on_errors(responses[0], f"{mutation} failed")
        return responses[0].get("traceObserver") or {}

    def _create_trace_observer(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name", "provider_region")
        config = {"name": params["name"], "providerRegion": params["provider_region"]}
        if params.get("monitoring") is not None:
            config["monitoring"] = params["monitoring"]
        observer = self._trace_observer_mutation(
            "edgeCreateTraceObserver",
            "EdgeCreateTraceObserverInput",
            config,
            account_id,
            credentials,
        )
        return {"trace_observer": observer}

    def _delete_trace_observer(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        observer_id = _int_param(params, "observer_id")
        self._trace_observer_mutation(
            "edgeDeleteTraceObservers",
            "EdgeDeleteTraceObserverInput",
            {"id": observer_id},
            account_id,
            credentials,
        )
        return {"deleted": True, "observer_id": observer_id}

    # --- Notebooks ---

    _NOTEBOOK_FRAGMENT = (
        "... on EntityManagementNotebookEntity { content { id contentType } }"
    )

    def _list_notebooks(self, params: dict, credentials: dict) -> dict:
        return self._em_list("NOTEBOOK", "", "notebooks", params, credentials)

    def _get_notebook(self, params: dict, credentials: dict) -> dict:
        _require(params, "notebook_id")
        notebook = self._em_get(
            params["notebook_id"], self._NOTEBOOK_FRAGMENT, "notebook", credentials
        )
        return {"notebook": notebook}

    def _delete_notebook(self, params: dict, credentials: dict) -> dict:
        _require(params, "notebook_id")
        return self._em_delete(
            {"id": params["notebook_id"], "version": params.get("version")},
            credentials,
        )

    # --- Workflow automation ---

    _WFA_FIELDS = "definitionId name description version yaml"

    def _get_workflow_definition(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name")
        query = f"""
        query($accountId: Int!, $name: String!) {{
          actor {{
            account(id: $accountId) {{
              workflowAutomation {{
                workflow(name: $name) {{ definition {{ {self._WFA_FIELDS} }} }}
              }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "name": params["name"]}, credentials
        )
        definition = _dig(
            data, "actor", "account", "workflowAutomation", "workflow", "definition"
        )
        if not definition:
            raise ExecutionError(NOT_FOUND, f"workflow not found: {params['name']}")
        return {"definition": definition}

    def _save_workflow_definition(
        self, mutation: str, input_type: str, params: dict, credentials: dict
    ) -> dict:
        account_id = _int_param(params)
        _require(params, "yaml")
        query = f"""
        mutation(
          $definition: {input_type}!,
          $scope: WorkflowAutomationScopeInput!,
          $tags: [WorkflowAutomationTag!]
        ) {{
          {mutation}(definition: $definition, scope: $scope, tags: $tags) {{
            definition {{ {self._WFA_FIELDS} }}
          }}
        }}
        """
        variables = {
            "definition": {"yaml": params["yaml"]},
            "scope": {"id": str(account_id), "type": "ACCOUNT"},
        }
        if params.get("tags") is not None:
            variables["tags"] = _tag_list(params["tags"])
        data = self._graphql(query, variables, credentials)
        return {"definition": _dig(data, mutation, "definition") or {}}

    def _create_workflow_definition(self, params: dict, credentials: dict) -> dict:
        return self._save_workflow_definition(
            "workflowAutomationCreateWorkflowDefinition",
            "WorkflowAutomationCreateWorkflowDefinitionInput",
            params,
            credentials,
        )

    def _update_workflow_definition(self, params: dict, credentials: dict) -> dict:
        return self._save_workflow_definition(
            "workflowAutomationUpdateWorkflowDefinition",
            "WorkflowAutomationUpdateWorkflowDefinitionInput",
            params,
            credentials,
        )

    def _delete_workflow_definition(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name")
        query = """
        mutation(
          $definition: WorkflowAutomationDeleteWorkflowDefinitionInput!,
          $scope: WorkflowAutomationScopeInput!
        ) {
          workflowAutomationDeleteWorkflowDefinition(definition: $definition, scope: $scope) {
            definition { name version }
          }
        }
        """
        self._graphql(
            query,
            {
                "definition": {"name": params["name"]},
                "scope": {"id": str(account_id), "type": "ACCOUNT"},
            },
            credentials,
        )
        return {"deleted": True, "name": params["name"]}

    # --- Customer administration (organization accounts, shares, grants) ---

    def _customer_admin(
        self,
        field: str,
        filter_type: str,
        selection: str,
        filters: dict,
        params: dict,
        credentials: dict,
    ) -> dict:
        query = f"""
        query($filter: {filter_type}!, $cursor: String) {{
          customerAdministration {{
            {field}(filter: $filter, cursor: $cursor) {{
              items {{ {selection} }}
              nextCursor
            }}
          }}
        }}
        """
        variables = {"filter": filters}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        return _dig(data, "customerAdministration", field) or {}

    def _list_org_accounts(self, params: dict, credentials: dict) -> dict:
        _require(params, "organization_id")
        filters = {"organizationId": {"eq": params["organization_id"]}}
        if params.get("name_contains"):
            filters["name"] = {"contains": params["name_contains"]}
        if params.get("status"):
            filters["status"] = {"eq": params["status"]}
        page = self._customer_admin(
            "accounts",
            "OrganizationAccountFilterInput",
            "id name status regionCode parentId createdAt payMethod "
            "partnershipId partnershipName",
            filters,
            params,
            credentials,
        )
        return _paged("accounts", page.get("items") or [], page)

    def _list_account_shares(self, params: dict, credentials: dict) -> dict:
        filters = {}
        if params.get("account_id") is not None:
            filters["accountId"] = {"eq": _int_param(params)}
        if params.get("target_organization_id"):
            filters["targetId"] = {"eq": params["target_organization_id"]}
        page = self._customer_admin(
            "accountShares",
            "OrganizationAccountShareFilterInput",
            "id name accountId source { id name } target { id name } "
            "limitingRole { id } limitingDataAccessPolicy { id }",
            filters,
            params,
            credentials,
        )
        return _paged("account_shares", page.get("items") or [], page)

    def _list_org_grants(self, params: dict, credentials: dict) -> dict:
        filters = {}
        for name, field in (
            ("organization_id", "organizationId"),
            ("group_id", "groupId"),
            ("scope_id", "scopeId"),
            ("authentication_domain_id", "authenticationDomainId"),
        ):
            if params.get(name):
                filters[field] = {"eq": str(params[name])}
        if params.get("role_id") is not None:
            filters["roleId"] = {"eq": _int_param(params, "role_id")}
        if not filters:
            raise ExecutionError(BAD_REQUEST, "at least one filter is required")
        page = self._customer_admin(
            "grants",
            "MultiTenantAuthorizationGrantFilterInputExpression",
            "id grantee { id type } group { id } role { id name } "
            "scope { id type } dataAccessPolicy { id name }",
            filters,
            params,
            credentials,
        )
        return _paged("grants", page.get("items") or [], page)

    # --- Account management (managed accounts) ---

    def _list_managed_accounts(self, params: dict, credentials: dict) -> dict:
        query = """
        query($isCanceled: Boolean) {
          actor {
            organization {
              accountManagement {
                managedAccounts(isCanceled: $isCanceled) { id name regionCode isCanceled }
              }
            }
          }
        }
        """
        variables = {}
        if params.get("is_canceled") is not None:
            variables["isCanceled"] = params["is_canceled"]
        data = self._graphql(query, variables, credentials)
        accounts = (
            _dig(data, "actor", "organization", "accountManagement", "managedAccounts")
            or []
        )
        return {"accounts": accounts}

    def _create_managed_account(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        account = _pick(params, {"name": "name", "region_code": "regionCode"})
        query = """
        mutation($managedAccount: AccountManagementCreateInput!) {
          accountManagementCreateAccount(managedAccount: $managedAccount) {
            managedAccount { id name regionCode isCanceled }
          }
        }
        """
        data = self._graphql(query, {"managedAccount": account}, credentials)
        return {
            "account": _dig(data, "accountManagementCreateAccount", "managedAccount")
            or {}
        }

    def _rename_managed_account(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "name")
        query = """
        mutation($managedAccount: AccountManagementUpdateInput!) {
          accountManagementUpdateAccount(managedAccount: $managedAccount) {
            managedAccount { id name regionCode }
          }
        }
        """
        data = self._graphql(
            query,
            {"managedAccount": {"id": account_id, "name": params["name"]}},
            credentials,
        )
        return {
            "account": _dig(data, "accountManagementUpdateAccount", "managedAccount")
            or {}
        }

    def _cancel_managed_account(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        query = """
        mutation($id: Int!) {
          accountManagementCancelAccount(id: $id) { id name regionCode isCanceled }
        }
        """
        data = self._graphql(query, {"id": account_id}, credentials)
        return {"account": data.get("accountManagementCancelAccount") or {}}

    # --- Pathpoint flows ---

    _PATHPOINT_KPI = """
        id name category description accountId metricQuery
        query {
          from where
          select { aggregationType alias attribute threshold }
          timeWindow { customRange relativeRange { compareAgainst since } }
        }
    """
    _PATHPOINT_FIELDS = f"""
        guid
        id
        name
        category
        description
        excludedKpis
        healthRollup
        healthStatus
        message
        refreshInterval
        version
        metadata {{ createdAt updatedAt }}
        kpis {{ {_PATHPOINT_KPI} }}
        stages {{
          totalCount
          items {{
            id name link healthRollup healthStatus isExcluded
            related {{ source target }}
            stageKpis {{ {_PATHPOINT_KPI} }}
            levels {{
              totalCount
              items {{
                id healthStatus
                steps {{
                  totalCount
                  items {{
                    id name link healthStatus isExcluded scopedAccounts
                    config {{ healthRollup thresholdType thresholdValue }}
                    entitySearchQuery {{ isExcluded query }}
                    signals {{ guid name type isExcluded }}
                  }}
                }}
              }}
            }}
          }}
        }}
    """

    def _get_pathpoint_flow(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "guid")
        query = f"""
        query($accountId: Int!, $guid: EntityGuid!) {{
          actor {{
            account(id: $accountId) {{
              pathPoint {{ flow(guid: $guid) {{ {self._PATHPOINT_FIELDS} }} }}
            }}
          }}
        }}
        """
        data = self._graphql(
            query, {"accountId": account_id, "guid": params["guid"]}, credentials
        )
        flow = _dig(data, "actor", "account", "pathPoint", "flow")
        if not flow:
            raise ExecutionError(NOT_FOUND, f"flow not found: {params['guid']}")
        return {"flow": flow}

    def _create_pathpoint_flow(self, params: dict, credentials: dict) -> dict:
        account_id = _int_param(params)
        _require(params, "flow")
        flow = params["flow"]
        if not isinstance(flow, dict) or not flow.get("name"):
            raise ExecutionError(BAD_REQUEST, "flow must be an object with a name")
        query = f"""
        mutation($pathpoint: PathPointFlowInput!, $scope: PathPointScopeInput!) {{
          pathPointCreate(pathpoint: $pathpoint, scope: $scope) {{
            {self._PATHPOINT_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query,
            {"pathpoint": flow, "scope": {"id": account_id, "type": "ACCOUNT"}},
            credentials,
        )
        return {"flow": data.get("pathPointCreate") or {}}

    def _update_pathpoint_flow(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid", "flow")
        flow = params["flow"]
        if not isinstance(flow, dict) or not flow.get("name") or "version" not in flow:
            raise ExecutionError(
                BAD_REQUEST, "flow must be an object with name and version"
            )
        query = f"""
        mutation($guid: EntityGuid!, $pathpoint: PathPointFlowUpdateInput!) {{
          pathPointUpdate(guid: $guid, pathpoint: $pathpoint) {{
            {self._PATHPOINT_FIELDS}
          }}
        }}
        """
        data = self._graphql(
            query, {"guid": params["guid"], "pathpoint": flow}, credentials
        )
        return {"flow": data.get("pathPointUpdate") or {}}

    def _delete_pathpoint_flow(self, params: dict, credentials: dict) -> dict:
        _require(params, "guid")
        query = """
        mutation($guid: EntityGuid!) {
          pathPointDelete(guid: $guid) { guid name }
        }
        """
        data = self._graphql(query, {"guid": params["guid"]}, credentials)
        deleted = data.get("pathPointDelete") or {}
        return {"deleted": True, "guid": deleted.get("guid") or params["guid"]}

    # --- Fleet control ---

    _FLEET_FRAGMENT = """
        ... on EntityManagementFleetEntity {
          description managedEntityType product operatingSystem { type }
        }
    """
    _DEPLOYMENT_FRAGMENT = """
        ... on EntityManagementFleetDeploymentEntity {
          description fleetId phase configurationVersionList { id }
        }
    """

    def _fleet_mutation(
        self,
        mutation: str,
        declared: str,
        args: str,
        variables: dict,
        fragment,
        credentials,
    ) -> dict:
        query = f"""
        mutation({declared}) {{
          {mutation}({args}) {{
            entity {{
              id name type
              scope {{ id type }}
              tags {{ key values }}
              metadata {{ createdAt updatedAt }}
              {fragment}
            }}
          }}
        }}
        """
        data = self._graphql(query, variables, credentials)
        return _dig(data, mutation, "entity") or {}

    def _list_fleets(self, params: dict, credentials: dict) -> dict:
        return self._em_list(
            "FLEET", self._FLEET_FRAGMENT, "fleets", params, credentials
        )

    def _create_fleet(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "managed_entity_type")
        entity = _pick(
            params,
            {
                "name": "name",
                "description": "description",
                "managed_entity_type": "managedEntityType",
                "product": "product",
            },
        )
        if params.get("operating_system"):
            entity["operatingSystem"] = {"type": params["operating_system"]}
        entity = self._em_scope(params, self._em_tags(params, entity))
        fleet = self._fleet_mutation(
            "fleetControlCreateFleet",
            "$fleetEntity: FleetControlFleetEntityCreateInput!",
            "fleetEntity: $fleetEntity",
            {"fleetEntity": entity},
            "",
            credentials,
        )
        return {"fleet": fleet}

    def _update_fleet(self, params: dict, credentials: dict) -> dict:
        _require(params, "fleet_id")
        update = self._em_tags(
            params, _pick(params, {"name": "name", "description": "description"})
        )
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        fleet = self._fleet_mutation(
            "fleetControlUpdateFleet",
            "$id: ID!, $fleetUpdate: FleetControlUpdateFleetEntityInput!",
            "id: $id, fleetUpdate: $fleetUpdate",
            {"id": params["fleet_id"], "fleetUpdate": update},
            "",
            credentials,
        )
        return {"fleet": fleet}

    def _delete_fleet(self, params: dict, credentials: dict) -> dict:
        _require(params, "fleet_id")
        query = """
        mutation($id: ID!) { fleetControlDeleteFleet(id: $id) { id } }
        """
        data = self._graphql(query, {"id": params["fleet_id"]}, credentials)
        deleted = data.get("fleetControlDeleteFleet") or {}
        return {"deleted": True, "fleet_id": deleted.get("id") or params["fleet_id"]}

    def _list_fleet_members(self, params: dict, credentials: dict) -> dict:
        _require(params, "fleet_id")
        query = """
        query($filter: FleetControlFleetMembersFilterInput!, $cursor: String) {
          actor {
            fleetControl {
              fleetMembers(filter: $filter, cursor: $cursor) {
                items { id name type tags { key values } metadata { createdAt updatedAt } }
                nextCursor
              }
            }
          }
        }
        """
        fleet_filter = {"fleetId": params["fleet_id"]}
        if params.get("ring"):
            fleet_filter["ring"] = params["ring"]
        variables = {"filter": fleet_filter}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, variables, credentials)
        page = _dig(data, "actor", "fleetControl", "fleetMembers") or {}
        return _paged("members", page.get("items") or [], page)

    def _fleet_members(self, mutation: str, params: dict, credentials: dict) -> dict:
        _require(params, "fleet_id", "ring", "entity_ids")
        query = f"""
        mutation($fleetId: ID!, $members: [FleetControlFleetMemberRingInput!]) {{
          {mutation}(fleetId: $fleetId, members: $members) {{
            fleetId
            members {{ ring entityIds }}
          }}
        }}
        """
        variables = {
            "fleetId": params["fleet_id"],
            "members": [
                {"ring": params["ring"], "entityIds": list(params["entity_ids"])}
            ],
        }
        data = self._graphql(query, variables, credentials)
        result = data.get(mutation) or {}
        return {
            "fleet_id": result.get("fleetId") or params["fleet_id"],
            "members": result.get("members") or [],
        }

    def _add_fleet_members(self, params: dict, credentials: dict) -> dict:
        return self._fleet_members("fleetControlAddFleetMembers", params, credentials)

    def _remove_fleet_members(self, params: dict, credentials: dict) -> dict:
        return self._fleet_members(
            "fleetControlRemoveFleetMembers", params, credentials
        )

    def _list_fleet_deployments(self, params: dict, credentials: dict) -> dict:
        return self._em_list(
            "FLEET_DEPLOYMENT",
            self._DEPLOYMENT_FRAGMENT,
            "deployments",
            params,
            credentials,
        )

    @staticmethod
    def _deployment_input(params: dict) -> dict:
        deployment = _pick(
            params,
            {"name": "name", "description": "description", "agents": "agents"},
        )
        if params.get("configuration_version_ids") is not None:
            deployment["configurationVersionList"] = [
                {"id": v} for v in params["configuration_version_ids"]
            ]
        if params.get("tags") is not None:
            deployment["tags"] = _tag_list(params["tags"])
        return deployment

    def _create_fleet_deployment(self, params: dict, credentials: dict) -> dict:
        _require(params, "fleet_id", "name")
        deployment = {"fleetId": params["fleet_id"], **self._deployment_input(params)}
        deployment = self._em_scope(params, deployment)
        result = self._fleet_mutation(
            "fleetControlCreateFleetDeployment",
            "$fleetDeployment: FleetControlFleetDeploymentCreateInput!",
            "fleetDeployment: $fleetDeployment",
            {"fleetDeployment": deployment},
            self._DEPLOYMENT_FRAGMENT,
            credentials,
        )
        return {"deployment": result}

    def _update_fleet_deployment(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id")
        update = self._deployment_input(params)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        result = self._fleet_mutation(
            "fleetControlUpdateFleetDeployment",
            "$id: ID!, $fleetDeploymentUpdate: FleetControlFleetDeploymentUpdateInput!",
            "id: $id, fleetDeploymentUpdate: $fleetDeploymentUpdate",
            {"id": params["deployment_id"], "fleetDeploymentUpdate": update},
            self._DEPLOYMENT_FRAGMENT,
            credentials,
        )
        return {"deployment": result}

    def _delete_fleet_deployment(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id")
        query = """
        mutation($id: ID!) { fleetControlDeleteFleetDeployment(id: $id) { id } }
        """
        data = self._graphql(query, {"id": params["deployment_id"]}, credentials)
        deleted = data.get("fleetControlDeleteFleetDeployment") or {}
        return {
            "deleted": True,
            "deployment_id": deleted.get("id") or params["deployment_id"],
        }

    def _deploy_fleet(self, params: dict, credentials: dict) -> dict:
        _require(params, "deployment_id", "rings")
        query = """
        mutation($id: ID!, $policy: FleetControlFleetDeploymentPolicyInput!) {
          fleetControlDeploy(id: $id, policy: $policy) { id }
        }
        """
        data = self._graphql(
            query,
            {
                "id": params["deployment_id"],
                "policy": {
                    "ringDeploymentPolicy": {"ringsToDeploy": list(params["rings"])}
                },
            },
            credentials,
        )
        result = data.get("fleetControlDeploy") or {}
        return {
            "deployment_id": result.get("id") or params["deployment_id"],
            "started": True,
        }

    # --- Organization settings and shared accounts ---

    _SHARED_ACCOUNT_FIELDS = """
        id
        accountId
        name
        limitingRoleId
        limitingDataAccessPolicyId
        sourceOrganizationId
        sourceOrganizationName
        targetOrganizationId
        targetOrganizationName
    """

    def _rename_organization(self, params: dict, credentials: dict) -> dict:
        _require(params, "organization_id", "name")
        query = """
        mutation($organizationId: ID, $organization: OrganizationUpdateInput!) {
          organizationUpdate(organizationId: $organizationId, organization: $organization) {
            organizationInformation { id name }
            errors { message type }
          }
        }
        """
        data = self._graphql(
            query,
            {
                "organizationId": params["organization_id"],
                "organization": {"name": params["name"]},
            },
            credentials,
        )
        result = data.get("organizationUpdate") or {}
        _raise_on_errors(result, "organization update failed")
        return {"organization": result.get("organizationInformation") or {}}

    def _shared_account_mutation(
        self, mutation: str, input_type: str, shared: dict, credentials: dict
    ) -> dict:
        query = f"""
        mutation($sharedAccount: {input_type}!) {{
          {mutation}(sharedAccount: $sharedAccount) {{
            sharedAccount {{ {self._SHARED_ACCOUNT_FIELDS} }}
          }}
        }}
        """
        data = self._graphql(query, {"sharedAccount": shared}, credentials)
        return _dig(data, mutation, "sharedAccount") or {}

    def _update_account_share(self, params: dict, credentials: dict) -> dict:
        _require(params, "share_id")
        shared = {
            "id": params["share_id"],
            "limitingRoleId": _int_param(params, "limiting_role_id"),
        }
        if params.get("limiting_data_access_policy_id"):
            shared["limitingDataAccessPolicyId"] = params[
                "limiting_data_access_policy_id"
            ]
        return {
            "account_share": self._shared_account_mutation(
                "organizationUpdateSharedAccount",
                "OrganizationUpdateSharedAccountInput",
                shared,
                credentials,
            )
        }

    def _revoke_account_share(self, params: dict, credentials: dict) -> dict:
        _require(params, "share_id")
        share = self._shared_account_mutation(
            "organizationRevokeSharedAccount",
            "OrganizationRevokeSharedAccountInput",
            {"id": params["share_id"]},
            credentials,
        )
        return {"revoked": True, "account_share": share}
