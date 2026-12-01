"""Postman adapter — pure business logic for the Postman API.

Covers workspaces, collections and their items, comments, environments,
API Builder, Spec Hub, monitors, mocks, users, groups, teams, billing, pull
requests, webhooks, tags, the secret scanner, API Catalog, API governance,
components, packages, SDK generation, the Private API Network, Context Graph,
search, and analytics.
Auth: API key (PMAK-...) sent as ``X-Api-Key`` header.

Spec: constellation/specs/connectors/postman.md
"""

from typing import Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    scrub,
    probe_verify,
)

BASE_URL = "https://api.getpostman.com"
_V10 = {"Accept": "application/vnd.api.v10+json"}
_MERGE_PATCH = {"Content-Type": "application/merge-patch+json"}


class PostmanAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = HTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "postman.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "postman.get_me": self._get_me,
            # Workspaces
            "postman.list_workspaces": self._list_workspaces,
            "postman.get_workspace": self._get_workspace,
            "postman.create_workspace": self._create_workspace,
            "postman.delete_workspace": self._delete_workspace,
            # Collections
            "postman.list_collections": self._list_collections,
            "postman.get_collection": self._get_collection,
            "postman.create_collection": self._create_collection,
            "postman.update_collection": self._update_collection,
            "postman.delete_collection": self._delete_collection,
            "postman.fork_collection": self._fork_collection,
            # Environments
            "postman.list_environments": self._list_environments,
            "postman.get_environment": self._get_environment,
            "postman.update_environment": self._update_environment,
            # APIs
            "postman.list_apis": self._list_apis,
            "postman.get_api": self._get_api,
            # Monitors
            "postman.list_monitors": self._list_monitors,
            "postman.run_monitor": self._run_monitor,
            # Mocks
            "postman.list_mocks": self._list_mocks,
            # Workspace extras
            "postman.update_workspace": self._update_workspace,
            "postman.list_workspace_role_types": self._list_workspace_role_types,
            "postman.get_workspace_roles": self._get_workspace_roles,
            "postman.update_workspace_roles": self._update_workspace_roles,
            "postman.list_workspace_activities": self._list_workspace_activities,
            "postman.get_workspace_global_variables": (
                self._get_workspace_global_variables
            ),
            "postman.update_workspace_global_variables": (
                self._update_workspace_global_variables
            ),
            "postman.list_workspace_updates": self._list_workspace_updates,
            "postman.get_workspace_update": self._get_workspace_update,
            "postman.create_workspace_update": self._create_workspace_update,
            "postman.update_workspace_update": self._update_workspace_update,
            "postman.delete_workspace_update": self._delete_workspace_update,
            "postman.transfer_workspace_element": self._transfer_workspace_element,
            "postman.transfer_workspace_to_team": self._transfer_workspace_to_team,
            "postman.get_workspace_tags": self._get_workspace_tags,
            "postman.update_workspace_tags": self._update_workspace_tags,
            # Collection extras
            "postman.patch_collection": self._patch_collection,
            "postman.duplicate_collection": self._duplicate_collection,
            "postman.get_collection_duplicate_task": (
                self._get_collection_duplicate_task
            ),
            "postman.list_collection_forks": self._list_collection_forks,
            "postman.list_forked_collections": self._list_forked_collections,
            "postman.merge_collection_fork": self._merge_collection_fork,
            "postman.get_collection_merge_task": self._get_collection_merge_task,
            "postman.pull_collection_changes": self._pull_collection_changes,
            "postman.get_collection_source_status": (
                self._get_collection_source_status
            ),
            "postman.get_collection_update_task": self._get_collection_update_task,
            "postman.get_collection_roles": self._get_collection_roles,
            "postman.update_collection_roles": self._update_collection_roles,
            "postman.get_collection_tags": self._get_collection_tags,
            "postman.update_collection_tags": self._update_collection_tags,
            "postman.list_collection_pull_requests": (
                self._list_collection_pull_requests
            ),
            "postman.create_collection_pull_request": (
                self._create_collection_pull_request
            ),
            "postman.transfer_collection_folders": self._transfer_collection_folders,
            "postman.transfer_collection_requests": (
                self._transfer_collection_requests
            ),
            "postman.transfer_collection_responses": (
                self._transfer_collection_responses
            ),
            # Collection items
            "postman.create_collection_folder": self._create_collection_folder,
            "postman.get_collection_folder": self._get_collection_folder,
            "postman.update_collection_folder": self._update_collection_folder,
            "postman.delete_collection_folder": self._delete_collection_folder,
            "postman.create_collection_request": self._create_collection_request,
            "postman.get_collection_request": self._get_collection_request,
            "postman.update_collection_request": self._update_collection_request,
            "postman.delete_collection_request": self._delete_collection_request,
            "postman.create_collection_response": self._create_collection_response,
            "postman.get_collection_response": self._get_collection_response,
            "postman.update_collection_response": self._update_collection_response,
            "postman.delete_collection_response": self._delete_collection_response,
            # Comments
            "postman.list_collection_comments": self._list_collection_comments,
            "postman.create_collection_comment": self._create_collection_comment,
            "postman.update_collection_comment": self._update_collection_comment,
            "postman.delete_collection_comment": self._delete_collection_comment,
            "postman.list_folder_comments": self._list_folder_comments,
            "postman.create_folder_comment": self._create_folder_comment,
            "postman.update_folder_comment": self._update_folder_comment,
            "postman.delete_folder_comment": self._delete_folder_comment,
            "postman.list_request_comments": self._list_request_comments,
            "postman.create_request_comment": self._create_request_comment,
            "postman.update_request_comment": self._update_request_comment,
            "postman.delete_request_comment": self._delete_request_comment,
            "postman.list_response_comments": self._list_response_comments,
            "postman.create_response_comment": self._create_response_comment,
            "postman.update_response_comment": self._update_response_comment,
            "postman.delete_response_comment": self._delete_response_comment,
            "postman.resolve_comment_thread": self._resolve_comment_thread,
            # Environment extras
            "postman.create_environment": self._create_environment,
            "postman.patch_environment": self._patch_environment,
            "postman.delete_environment": self._delete_environment,
            "postman.list_environment_forks": self._list_environment_forks,
            "postman.fork_environment": self._fork_environment,
            "postman.merge_environment_fork": self._merge_environment_fork,
            "postman.pull_environment": self._pull_environment,
            # Mock extras
            "postman.create_mock": self._create_mock,
            "postman.get_mock": self._get_mock,
            "postman.update_mock": self._update_mock,
            "postman.delete_mock": self._delete_mock,
            "postman.list_mock_call_logs": self._list_mock_call_logs,
            "postman.publish_mock": self._publish_mock,
            "postman.unpublish_mock": self._unpublish_mock,
            "postman.list_mock_server_responses": self._list_mock_server_responses,
            "postman.get_mock_server_response": self._get_mock_server_response,
            "postman.create_mock_server_response": self._create_mock_server_response,
            "postman.update_mock_server_response": self._update_mock_server_response,
            "postman.delete_mock_server_response": self._delete_mock_server_response,
            # Monitor extras
            "postman.create_monitor": self._create_monitor,
            "postman.get_monitor": self._get_monitor,
            "postman.update_monitor": self._update_monitor,
            "postman.delete_monitor": self._delete_monitor,
            "postman.list_runner_instances": self._list_runner_instances,
            "postman.get_runner_metrics": self._get_runner_metrics,
            # Users and groups
            "postman.list_users": self._list_users,
            "postman.get_user": self._get_user,
            "postman.list_groups": self._list_groups,
            "postman.get_group": self._get_group,
            # Pull requests
            "postman.get_pull_request": self._get_pull_request,
            "postman.update_pull_request": self._update_pull_request,
            "postman.review_pull_request": self._review_pull_request,
            # Webhooks
            "postman.create_webhook": self._create_webhook,
            # Collection access keys
            "postman.list_collection_access_keys": self._list_collection_access_keys,
            "postman.delete_collection_access_key": (
                self._delete_collection_access_key
            ),
            # Tags
            "postman.list_tagged_entities": self._list_tagged_entities,
            # API Builder
            "postman.create_api": self._create_api,
            "postman.update_api": self._update_api,
            "postman.delete_api": self._delete_api,
            "postman.list_api_versions": self._list_api_versions,
            "postman.get_api_version": self._get_api_version,
            "postman.create_api_version": self._create_api_version,
            "postman.update_api_version": self._update_api_version,
            "postman.delete_api_version": self._delete_api_version,
            "postman.create_api_schema": self._create_api_schema,
            "postman.get_api_schema": self._get_api_schema,
            "postman.list_api_schema_files": self._list_api_schema_files,
            "postman.get_api_schema_file": self._get_api_schema_file,
            "postman.put_api_schema_file": self._put_api_schema_file,
            "postman.delete_api_schema_file": self._delete_api_schema_file,
            "postman.add_api_collection": self._add_api_collection,
            "postman.get_api_collection": self._get_api_collection,
            "postman.sync_api_collection_with_schema": (
                self._sync_api_collection_with_schema
            ),
            "postman.get_api_task": self._get_api_task,
            "postman.list_api_comments": self._list_api_comments,
            "postman.create_api_comment": self._create_api_comment,
            "postman.update_api_comment": self._update_api_comment,
            "postman.delete_api_comment": self._delete_api_comment,
            "postman.list_api_collection_comments": self._list_api_collection_comments,
            "postman.create_api_collection_comment": (
                self._create_api_collection_comment
            ),
            "postman.update_api_collection_comment": (
                self._update_api_collection_comment
            ),
            "postman.delete_api_collection_comment": (
                self._delete_api_collection_comment
            ),
            "postman.get_api_tags": self._get_api_tags,
            "postman.update_api_tags": self._update_api_tags,
            "postman.migrate_api_to_spec_hub": self._migrate_api_to_spec_hub,
            "postman.get_api_spec_migration": self._get_api_spec_migration,
            # Spec Hub
            "postman.list_specs": self._list_specs,
            "postman.create_spec": self._create_spec,
            "postman.get_spec": self._get_spec,
            "postman.update_spec": self._update_spec,
            "postman.delete_spec": self._delete_spec,
            "postman.get_spec_definition": self._get_spec_definition,
            "postman.list_spec_files": self._list_spec_files,
            "postman.get_spec_file": self._get_spec_file,
            "postman.create_spec_file": self._create_spec_file,
            "postman.update_spec_file": self._update_spec_file,
            "postman.delete_spec_file": self._delete_spec_file,
            "postman.list_spec_version_tags": self._list_spec_version_tags,
            "postman.create_spec_version_tag": self._create_spec_version_tag,
            "postman.get_spec_version_tag": self._get_spec_version_tag,
            "postman.list_spec_generated_collections": (
                self._list_spec_generated_collections
            ),
            "postman.update_spec_sync_options": self._update_spec_sync_options,
            "postman.sync_spec_with_collection": self._sync_spec_with_collection,
            "postman.sync_collection_with_spec": self._sync_collection_with_spec,
            "postman.generate_spec_from_collection": (
                self._generate_spec_from_collection
            ),
            "postman.generate_collection_from_spec": (
                self._generate_collection_from_spec
            ),
            "postman.list_collection_generated_specs": (
                self._list_collection_generated_specs
            ),
            "postman.get_spec_task": self._get_spec_task,
            # Collection documentation
            "postman.publish_collection_documentation": (
                self._publish_collection_documentation
            ),
            "postman.unpublish_collection_documentation": (
                self._unpublish_collection_documentation
            ),
            # Teams
            "postman.list_teams": self._list_teams,
            "postman.create_team": self._create_team,
            "postman.get_team": self._get_team,
            "postman.update_team": self._update_team,
            "postman.get_team_settings": self._get_team_settings,
            "postman.update_team_settings": self._update_team_settings,
            "postman.list_team_access_requests": self._list_team_access_requests,
            "postman.create_team_access_request": self._create_team_access_request,
            "postman.respond_team_access_request": self._respond_team_access_request,
            "postman.update_team_member_roles": self._update_team_member_roles,
            "postman.remove_team_members": self._remove_team_members,
            # Billing
            "postman.list_billing_accounts": self._list_billing_accounts,
            "postman.list_account_invoices": self._list_account_invoices,
            # Secret scanner
            "postman.search_detected_secrets": self._search_detected_secrets,
            "postman.list_detected_secret_locations": (
                self._list_detected_secret_locations
            ),
            "postman.list_secret_types": self._list_secret_types,
            "postman.update_detected_secret_resolution": (
                self._update_detected_secret_resolution
            ),
            # API Catalog
            "postman.list_catalog_services": self._list_catalog_services,
            "postman.get_catalog_service": self._get_catalog_service,
            "postman.list_catalog_service_ci_runs": self._list_catalog_service_ci_runs,
            "postman.list_catalog_service_endpoints": (
                self._list_catalog_service_endpoints
            ),
            "postman.list_catalog_service_monitor_runs": (
                self._list_catalog_service_monitor_runs
            ),
            "postman.list_catalog_service_spec_lints": (
                self._list_catalog_service_spec_lints
            ),
            "postman.list_discovered_services": self._list_discovered_services,
            "postman.get_discovered_service": self._get_discovered_service,
            "postman.add_discovered_services": self._add_discovered_services,
            "postman.list_system_environments": self._list_system_environments,
            "postman.get_system_environment": self._get_system_environment,
            "postman.create_system_environment": self._create_system_environment,
            "postman.update_system_environment": self._update_system_environment,
            "postman.list_system_environment_associations": (
                self._list_system_environment_associations
            ),
            "postman.add_system_environment_associations": (
                self._add_system_environment_associations
            ),
            "postman.remove_system_environment_associations": (
                self._remove_system_environment_associations
            ),
            # API governance
            "postman.list_custom_functions": self._list_custom_functions,
            "postman.get_custom_function": self._get_custom_function,
            "postman.create_custom_function": self._create_custom_function,
            "postman.update_custom_function": self._update_custom_function,
            "postman.delete_custom_function": self._delete_custom_function,
            "postman.list_governance_groups": self._list_governance_groups,
            "postman.create_governance_group": self._create_governance_group,
            "postman.update_governance_group": self._update_governance_group,
            "postman.delete_governance_group": self._delete_governance_group,
            "postman.list_governance_group_workspaces": (
                self._list_governance_group_workspaces
            ),
            "postman.update_governance_group_workspaces": (
                self._update_governance_group_workspaces
            ),
            "postman.list_governance_group_assignments": (
                self._list_governance_group_assignments
            ),
            "postman.list_rulesets": self._list_rulesets,
            "postman.get_ruleset": self._get_ruleset,
            "postman.create_ruleset": self._create_ruleset,
            "postman.update_ruleset": self._update_ruleset,
            "postman.delete_ruleset": self._delete_ruleset,
            "postman.list_ruleset_assignments": self._list_ruleset_assignments,
            "postman.assign_ruleset": self._assign_ruleset,
            "postman.unassign_ruleset": self._unassign_ruleset,
            # Components
            "postman.list_components": self._list_components,
            "postman.get_component": self._get_component,
            "postman.create_component": self._create_component,
            "postman.update_component": self._update_component,
            "postman.get_component_draft": self._get_component_draft,
            "postman.update_component_draft": self._update_component_draft,
            "postman.list_component_versions": self._list_component_versions,
            "postman.get_component_version": self._get_component_version,
            "postman.create_component_version": self._create_component_version,
            # Packages
            "postman.list_packages": self._list_packages,
            "postman.get_package": self._get_package,
            "postman.create_package": self._create_package,
            "postman.update_package": self._update_package,
            "postman.delete_package": self._delete_package,
            # SDKs
            "postman.list_sdks": self._list_sdks,
            "postman.get_sdk": self._get_sdk,
            "postman.create_sdk": self._create_sdk,
            "postman.delete_sdk": self._delete_sdk,
            "postman.get_sdk_download_url": self._get_sdk_download_url,
            "postman.list_sdk_git_connections": self._list_sdk_git_connections,
            "postman.get_sdk_git_connection": self._get_sdk_git_connection,
            "postman.create_sdk_git_connection": self._create_sdk_git_connection,
            "postman.update_sdk_git_connection": self._update_sdk_git_connection,
            "postman.list_sdk_git_connection_pull_requests": (
                self._list_sdk_git_connection_pull_requests
            ),
            # Private API Network
            "postman.list_private_network_workspaces": (
                self._list_private_network_workspaces
            ),
            "postman.add_private_network_workspace": (
                self._add_private_network_workspace
            ),
            "postman.list_private_network_requests": (
                self._list_private_network_requests
            ),
            "postman.respond_private_network_request": (
                self._respond_private_network_request
            ),
            "postman.remove_private_network_workspace": (
                self._remove_private_network_workspace
            ),
            # Context Graph, audit, search, analytics
            "postman.ask_context_graph": self._ask_context_graph,
            "postman.get_context_graph_ask": self._get_context_graph_ask,
            "postman.list_audit_actions": self._list_audit_actions,
            "postman.list_audit_logs": self._list_audit_logs,
            "postman.search_resources": self._search_resources,
            "postman.get_analytics": self._get_analytics,
            "postman.get_analytics_metadata": self._get_analytics_metadata,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # --- HTTP helper ---

    def _do_request(self, method: str, path: str, credentials: dict, **kwargs) -> dict:
        api_key = credentials.get("api_key")
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "api_key credential is required")

        headers = {
            "X-Api-Key": api_key,
            "Accept": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, path, headers=headers, **kwargs)

        if resp.status_code == 204 or not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError:
            return {}

    # --- /me ---

    def _get_me(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/me", credentials)
        user = (data or {}).get("user", {}) or {}
        # Postman /me does not echo the API key, but it does expose account
        # operations / flags we don't want to surface. Reduce to identifying
        # fields only.
        return {
            "user": {
                "id": user.get("id"),
                "username": user.get("username"),
                "email": user.get("email"),
                "fullName": user.get("fullName"),
            }
        }

    # --- Workspaces ---

    def _list_workspaces(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            {
                "type": "type",
                "created_by": "createdBy",
                "include": "include",
                "element_type": "elementType",
                "element_id": "elementId",
                "cursor": "cursor",
                "limit": "limit",
            },
        )
        data = self._do_request("GET", "/workspaces", credentials, params=query)
        workspaces = []
        for w in (data or {}).get("workspaces", []) or []:
            workspaces.append(
                {
                    "id": w.get("id"),
                    "name": w.get("name"),
                    "type": w.get("type"),
                    "visibility": w.get("visibility"),
                }
            )
        return _with_meta({"workspaces": workspaces}, data)

    def _get_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        query = {}
        if params.get("include"):
            query["include"] = params["include"]
        data = self._do_request(
            "GET", f"/workspaces/{workspace_id}", credentials, params=query
        )
        return {"workspace": (data or {}).get("workspace", {})}

    def _create_workspace(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        ws_type = _required(params, "type")
        body = {"workspace": {"name": name, "type": ws_type}}
        if params.get("description"):
            body["workspace"]["description"] = params["description"]
        data = self._do_request("POST", "/workspaces", credentials, json=body)
        ws = (data or {}).get("workspace", {}) or {}
        return {"workspace": {"id": ws.get("id"), "name": ws.get("name")}}

    def _delete_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._do_request("DELETE", f"/workspaces/{workspace_id}", credentials)
        ws = (data or {}).get("workspace", {}) or {}
        return {"workspace": {"id": ws.get("id", workspace_id)}}

    # --- Collections ---

    def _list_collections(self, params: dict, credentials: dict) -> dict:
        query = {}
        # Spec exposes the resolver parameter as `workspace_id`, but the
        # Postman API expects `workspace`. Accept either; normalize on the way
        # out.
        workspace = params.get("workspace") or params.get("workspace_id")
        if workspace:
            query["workspace"] = workspace
        query.update(
            _query(params, {"name": "name", "limit": "limit", "offset": "offset"})
        )
        data = self._do_request("GET", "/collections", credentials, params=query)
        collections = []
        for c in (data or {}).get("collections", []) or []:
            collections.append(
                {
                    "id": c.get("id"),
                    "uid": c.get("uid"),
                    "name": c.get("name"),
                    "owner": c.get("owner"),
                    "createdAt": c.get("createdAt"),
                    "updatedAt": c.get("updatedAt"),
                    "fork": c.get("fork"),
                }
            )
        return _with_meta({"collections": collections}, data)

    def _get_collection(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        query = {}
        if params.get("model"):
            query["model"] = params["model"]
        data = self._do_request(
            "GET", f"/collections/{collection_uid}", credentials, params=query
        )
        return {"collection": (data or {}).get("collection", {})}

    def _create_collection(self, params: dict, credentials: dict) -> dict:
        workspace_id = _required(params, "workspace_id")
        collection = _required(params, "collection")
        if not isinstance(collection, dict):
            raise ExecutionError(BAD_REQUEST, "collection must be an object")
        body = {"collection": collection}
        data = self._do_request(
            "POST",
            "/collections",
            credentials,
            params={"workspace": workspace_id},
            json=body,
        )
        c = (data or {}).get("collection", {}) or {}
        return {
            "collection": {
                "id": c.get("id"),
                "uid": c.get("uid"),
                "name": c.get("name"),
            }
        }

    def _update_collection(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        collection = _required(params, "collection")
        if not isinstance(collection, dict):
            raise ExecutionError(BAD_REQUEST, "collection must be an object")
        body = {"collection": collection}
        data = self._do_request(
            "PUT", f"/collections/{collection_uid}", credentials, json=body
        )
        c = (data or {}).get("collection", {}) or {}
        return {
            "collection": {
                "id": c.get("id"),
                "uid": c.get("uid"),
                "name": c.get("name"),
            }
        }

    def _delete_collection(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request("DELETE", f"/collections/{collection_uid}", credentials)
        c = (data or {}).get("collection", {}) or {}
        return {
            "collection": {
                "id": c.get("id"),
                "uid": c.get("uid", collection_uid),
            }
        }

    def _fork_collection(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        workspace_id = _required(params, "workspace_id")
        label = _required(params, "label")
        data = self._do_request(
            "POST",
            f"/collections/fork/{collection_uid}",
            credentials,
            params={"workspace": workspace_id},
            json={"label": label},
        )
        c = (data or {}).get("collection", {}) or {}
        return {
            "collection": {
                "id": c.get("id"),
                "uid": c.get("uid"),
                "name": c.get("name"),
                "fork": c.get("fork"),
            }
        }

    # --- Environments ---

    def _list_environments(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("workspace"):
            query["workspace"] = params["workspace"]
        data = self._do_request("GET", "/environments", credentials, params=query)
        environments = []
        for e in (data or {}).get("environments", []) or []:
            environments.append(
                {
                    "id": e.get("id"),
                    "uid": e.get("uid"),
                    "name": e.get("name"),
                    "owner": e.get("owner"),
                    "createdAt": e.get("createdAt"),
                }
            )
        return {"environments": environments}

    def _get_environment(self, params: dict, credentials: dict) -> dict:
        environment_uid = _seg(params, "environment_uid")
        data = self._do_request("GET", f"/environments/{environment_uid}", credentials)
        env = (data or {}).get("environment", {}) or {}
        # Secret-typed variables carry credential values; drop `value` on those.
        return {
            "environment": {
                "name": env.get("name"),
                "values": _strip_secret_values(env.get("values")),
            }
        }

    def _update_environment(self, params: dict, credentials: dict) -> dict:
        environment_uid = _seg(params, "environment_uid")
        environment = _required(params, "environment")
        if not isinstance(environment, dict):
            raise ExecutionError(BAD_REQUEST, "environment must be an object")
        if "name" not in environment or "values" not in environment:
            raise ExecutionError(
                BAD_REQUEST,
                "environment must include both 'name' and 'values'",
            )
        body = {"environment": environment}
        data = self._do_request(
            "PUT", f"/environments/{environment_uid}", credentials, json=body
        )
        env = (data or {}).get("environment", {}) or {}
        return {
            "environment": {
                "id": env.get("id"),
                "uid": env.get("uid"),
                "name": env.get("name"),
            }
        }

    # --- APIs ---

    def _list_apis(self, params: dict, credentials: dict) -> dict:
        query = {"workspaceId": _required(params, "workspaceId")}
        query.update(
            _query(
                params,
                {
                    "created_by": "createdBy",
                    "description": "description",
                    "cursor": "cursor",
                    "limit": "limit",
                },
            )
        )
        data = self._do_request("GET", "/apis", credentials, headers=_V10, params=query)
        apis = []
        for a in (data or {}).get("apis", []) or []:
            apis.append(
                {
                    "id": a.get("id"),
                    "name": a.get("name"),
                    "summary": a.get("summary"),
                    "description": a.get("description"),
                    "createdAt": a.get("createdAt"),
                    "updatedAt": a.get("updatedAt"),
                }
            )
        return _with_meta({"apis": apis}, data)

    def _get_api(self, params: dict, credentials: dict) -> dict:
        api_id = _seg(params, "api_id")
        query = {}
        include = params.get("include")
        if include:
            # Postman expects `include` repeated as comma-separated values.
            if isinstance(include, list):
                query["include"] = ",".join(str(x) for x in include)
            else:
                query["include"] = str(include)
        data = self._do_request(
            "GET", f"/apis/{api_id}", credentials, headers=_V10, params=query
        )
        return {"api": (data or {}).get("api", data or {})}

    # --- Monitors ---

    def _list_monitors(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            {
                "workspace": "workspace",
                "owner": "owner",
                "active": "active",
                "collection_uid": "collectionUid",
                "environment_uid": "environmentUid",
                "cursor": "cursor",
                "limit": "limit",
            },
        )
        data = self._do_request("GET", "/monitors", credentials, params=query)
        monitors = []
        for m in (data or {}).get("monitors", []) or []:
            monitors.append(
                {
                    "id": m.get("id"),
                    "uid": m.get("uid"),
                    "name": m.get("name"),
                    "owner": m.get("owner"),
                    "collectionUid": m.get("collectionUid"),
                    "environmentUid": m.get("environmentUid"),
                }
            )
        return _with_meta({"monitors": monitors}, data)

    def _run_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_uid = _seg(params, "monitor_uid")
        data = self._do_request(
            "POST",
            f"/monitors/{monitor_uid}/run",
            credentials,
            params=_query(params, {"async": "async"}),
        )
        run = (data or {}).get("run", {}) or {}
        return {
            "run": {
                "id": run.get("id"),
                "status": run.get("status"),
                "info": run.get("info"),
            }
        }

    # --- Mocks ---

    def _list_mocks(self, params: dict, credentials: dict) -> dict:
        query = _query(params, {"workspace": "workspace", "team_id": "teamId"})
        data = self._do_request("GET", "/mocks", credentials, params=query)
        mocks = []
        for m in (data or {}).get("mocks", []) or []:
            mocks.append(
                {
                    "id": m.get("id"),
                    "uid": m.get("uid"),
                    "name": m.get("name"),
                    "collection": m.get("collection"),
                    "environment": m.get("environment"),
                    "mockUrl": m.get("mockUrl"),
                }
            )
        return {"mocks": mocks}

    # --- Workspace extras ---

    def _update_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        fields = _body(
            params,
            {
                "name": "name",
                "type": "type",
                "description": "description",
                "about": "about",
            },
        )
        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PUT",
            f"/workspaces/{workspace_id}",
            credentials,
            json={"workspace": fields},
        )
        return {"workspace": (data or {}).get("workspace", {})}

    def _list_workspace_role_types(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/workspaces-roles", credentials)
        return {"roles": (data or {}).get("roles", {})}

    def _get_workspace_roles(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._do_request(
            "GET",
            f"/workspaces/{workspace_id}/roles",
            credentials,
            params=_query(params, {"include": "include"}),
        )
        return {"roles": (data or {}).get("roles", [])}

    def _update_workspace_roles(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        roles = _list(params, "roles")
        headers = {
            "Content-Type": "application/json-patch+json",
            **_scim_header(params),
        }
        data = self._do_request(
            "PATCH",
            f"/workspaces/{workspace_id}/roles",
            credentials,
            headers=headers,
            json={"roles": roles},
        )
        return {"roles": (data or {}).get("roles", [])}

    def _list_workspace_activities(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._do_request(
            "GET",
            f"/workspaces/{workspace_id}/activities",
            credentials,
            params=_query(
                params,
                {
                    "user_id": "userId",
                    "element_type": "elementType",
                    "limit": "limit",
                    "cursor": "cursor",
                },
            ),
        )
        return _with_meta({"activities": (data or {}).get("data", [])}, data)

    def _get_workspace_global_variables(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._do_request(
            "GET", f"/workspaces/{workspace_id}/global-variables", credentials
        )
        # Secret-typed globals carry credential values; drop `value` on those.
        return {"values": _strip_secret_values((data or {}).get("values"))}

    def _update_workspace_global_variables(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_id = _seg(params, "workspace_id")
        values = _list(params, "values")
        data = self._do_request(
            "PUT",
            f"/workspaces/{workspace_id}/global-variables",
            credentials,
            json={"values": values},
        )
        # The echo includes secret-typed values; drop `value` on those.
        return {"values": _strip_secret_values((data or {}).get("values"))}

    def _list_workspace_updates(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._do_request(
            "GET",
            f"/workspaces/{workspace_id}/updates",
            credentials,
            params=_query(params, {"cursor": "cursor", "category": "category"}),
        )
        return _with_meta({"updates": (data or {}).get("data", [])}, data)

    def _get_workspace_update(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        update_id = _seg(params, "update_id")
        data = self._do_request(
            "GET", f"/workspaces/{workspace_id}/updates/{update_id}", credentials
        )
        return {"update": data or {}}

    def _create_workspace_update(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        body = {
            "topic": _required(params, "topic"),
            "description": _required(params, "description"),
            "category": _required(params, "category"),
        }
        body.update(_body(params, {"related_resources": "relatedResources"}))
        data = self._do_request(
            "POST", f"/workspaces/{workspace_id}/updates", credentials, json=body
        )
        return {"update": data or {}}

    def _update_workspace_update(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        update_id = _seg(params, "update_id")
        body = {
            "topic": _required(params, "topic"),
            "description": _required(params, "description"),
            "category": _required(params, "category"),
        }
        body.update(
            _body(
                params,
                {"is_pinned": "isPinned", "related_resources": "relatedResources"},
            )
        )
        data = self._do_request(
            "PATCH",
            f"/workspaces/{workspace_id}/updates/{update_id}",
            credentials,
            json=body,
        )
        return {"update": data or {}}

    def _delete_workspace_update(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        update_id = _seg(params, "update_id")
        self._do_request(
            "DELETE", f"/workspaces/{workspace_id}/updates/{update_id}", credentials
        )
        return {"deleted": True, "update_id": params["update_id"]}

    def _transfer_workspace_element(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        body = {
            "id": _required(params, "element_id"),
            "type": _required(params, "element_type"),
            "to": _required(params, "target_workspace_id"),
        }
        data = self._do_request(
            "POST",
            f"/workspaces/{workspace_id}/element-transfers",
            credentials,
            json=body,
        )
        return {"workspace": (data or {}).get("workspace", {})}

    def _transfer_workspace_to_team(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        body = {
            "source": str(_required(params, "source_team_id")),
            "destination": str(_required(params, "destination_team_id")),
        }
        data = self._do_request(
            "PATCH", f"/workspaces/{workspace_id}/transfers", credentials, json=body
        )
        return {"workspace": (data or {}).get("workspace", {})}

    def _get_workspace_tags(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._do_request("GET", f"/workspaces/{workspace_id}/tags", credentials)
        return {"tags": (data or {}).get("tags", [])}

    def _update_workspace_tags(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._do_request(
            "PUT",
            f"/workspaces/{workspace_id}/tags",
            credentials,
            json={"tags": _tag_slugs(params)},
        )
        return {"tags": (data or {}).get("tags", [])}

    # --- Collection extras ---

    def _patch_collection(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        collection = _object(params, "collection")
        data = self._do_request(
            "PATCH",
            f"/collections/{collection_uid}",
            credentials,
            json={"collection": collection},
        )
        return {"collection": (data or {}).get("collection", {})}

    def _duplicate_collection(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        body = {"workspace": _required(params, "workspace_id")}
        body.update(_body(params, {"suffix": "suffix"}))
        data = self._do_request(
            "POST",
            f"/collections/{collection_uid}/duplicates",
            credentials,
            json=body,
        )
        return {"task": (data or {}).get("task", {})}

    def _get_collection_duplicate_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        data = self._do_request(
            "GET", f"/collection-duplicate-tasks/{task_id}", credentials
        )
        return {"task": (data or {}).get("task", {})}

    def _list_collection_forks(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "GET",
            f"/collections/{collection_uid}/forks",
            credentials,
            params=_query(
                params, {"cursor": "cursor", "limit": "limit", "direction": "direction"}
            ),
        )
        return _with_meta({"forks": (data or {}).get("data", [])}, data)

    def _list_forked_collections(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/collections/collection-forks",
            credentials,
            params=_query(
                params, {"cursor": "cursor", "limit": "limit", "direction": "direction"}
            ),
        )
        return _with_meta({"forks": (data or {}).get("data", [])}, data)

    def _merge_collection_fork(self, params: dict, credentials: dict) -> dict:
        body = {
            "source": _required(params, "source_collection_uid"),
            "destination": _required(params, "destination_collection_uid"),
            "strategy": params.get("strategy") or "default",
        }
        data = self._do_request("PUT", "/collection-merges", credentials, json=body)
        return {"task": (data or {}).get("task", {})}

    def _get_collection_merge_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        data = self._do_request(
            "GET", f"/collection-merges-tasks/{task_id}", credentials
        )
        return {"task": data or {}}

    def _pull_collection_changes(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "PUT", f"/collections/{collection_uid}/pulls", credentials
        )
        return {"collection": (data or {}).get("collection", {})}

    def _get_collection_source_status(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "GET", f"/collections/{collection_uid}/source-status", credentials
        )
        return {"collection": (data or {}).get("collection", {})}

    def _get_collection_update_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        data = self._do_request(
            "GET", f"/collection-updates-tasks/{task_id}", credentials
        )
        return {"task": data or {}}

    def _get_collection_roles(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "GET", f"/collections/{collection_uid}/roles", credentials
        )
        data = data or {}
        return {
            "roles": {
                "user": data.get("user", []),
                "group": data.get("group", []),
                "team": data.get("team", []),
            }
        }

    def _update_collection_roles(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        roles = _list(params, "roles")
        self._do_request(
            "PATCH",
            f"/collections/{collection_uid}/roles",
            credentials,
            json={"roles": roles},
        )
        return {"updated": True, "collection_uid": params["collection_uid"]}

    def _get_collection_tags(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "GET", f"/collections/{collection_uid}/tags", credentials
        )
        return {"tags": (data or {}).get("tags", [])}

    def _update_collection_tags(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "PUT",
            f"/collections/{collection_uid}/tags",
            credentials,
            json={"tags": _tag_slugs(params)},
        )
        return {"tags": (data or {}).get("tags", [])}

    def _list_collection_pull_requests(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "GET", f"/collections/{collection_uid}/pull-requests", credentials
        )
        return {"pull_requests": (data or {}).get("data", [])}

    def _create_collection_pull_request(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        body = {
            "title": _required(params, "title"),
            "destinationId": _required(params, "destination_collection_uid"),
            "reviewers": [str(r) for r in _list(params, "reviewers")],
        }
        body.update(_body(params, {"description": "description"}))
        data = self._do_request(
            "POST",
            f"/collections/{collection_uid}/pull-requests",
            credentials,
            json=body,
        )
        return {"pull_request": data or {}}

    def _transfer_collection_items(
        self, path: str, params: dict, credentials: dict
    ) -> dict:
        mode = _required(params, "mode")
        target = {
            "id": _required(params, "target_id"),
            "model": _required(params, "target_model"),
        }
        location = {"position": params.get("position") or "end"}
        if location["position"] in ("before", "after"):
            location["id"] = _required(params, "position_id")
            location["model"] = _required(params, "position_model")
        body = {
            "ids": _list(params, "ids"),
            "mode": mode,
            "target": target,
            "location": location,
        }
        data = self._do_request("POST", path, credentials, json=body)
        return {"ids": (data or {}).get("ids", [])}

    def _transfer_collection_folders(self, params: dict, credentials: dict) -> dict:
        return self._transfer_collection_items(
            "/collection-folders-transfers", params, credentials
        )

    def _transfer_collection_requests(self, params: dict, credentials: dict) -> dict:
        return self._transfer_collection_items(
            "/collection-requests-transfers", params, credentials
        )

    def _transfer_collection_responses(self, params: dict, credentials: dict) -> dict:
        return self._transfer_collection_items(
            "/collection-responses-transfers", params, credentials
        )

    # --- Collection items ---

    def _item_query(self, params: dict) -> dict:
        return _query(params, {"ids": "ids", "uid": "uid", "populate": "populate"})

    def _create_collection_folder(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        body = {"name": _required(params, "name")}
        body.update(
            _body(params, {"description": "description", "parent_folder_id": "folder"})
        )
        data = self._do_request(
            "POST", f"/collections/{collection_uid}/folders", credentials, json=body
        )
        return {"folder": (data or {}).get("data", {})}

    def _get_collection_folder(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        folder_id = _seg(params, "folder_id")
        data = self._do_request(
            "GET",
            f"/collections/{collection_uid}/folders/{folder_id}",
            credentials,
            params=self._item_query(params),
        )
        return {"folder": (data or {}).get("data", {})}

    def _update_collection_folder(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        folder_id = _seg(params, "folder_id")
        body = _body(params, {"name": "name", "description": "description"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "name or description is required")
        data = self._do_request(
            "PUT",
            f"/collections/{collection_uid}/folders/{folder_id}",
            credentials,
            json=body,
        )
        return {"folder": (data or {}).get("data", {})}

    def _delete_collection_folder(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        folder_id = _seg(params, "folder_id")
        data = self._do_request(
            "DELETE", f"/collections/{collection_uid}/folders/{folder_id}", credentials
        )
        return {"folder": (data or {}).get("data", {"id": params["folder_id"]})}

    def _create_collection_request(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        request = _object(params, "request")
        data = self._do_request(
            "POST",
            f"/collections/{collection_uid}/requests",
            credentials,
            params=_query(params, {"folder_id": "folder"}),
            json=request,
        )
        return {"request": (data or {}).get("data", {})}

    def _get_collection_request(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        request_id = _seg(params, "request_id")
        data = self._do_request(
            "GET",
            f"/collections/{collection_uid}/requests/{request_id}",
            credentials,
            params=self._item_query(params),
        )
        return {"request": (data or {}).get("data", {})}

    def _update_collection_request(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        request_id = _seg(params, "request_id")
        request = _object(params, "request")
        data = self._do_request(
            "PUT",
            f"/collections/{collection_uid}/requests/{request_id}",
            credentials,
            json=request,
        )
        return {"request": (data or {}).get("data", {})}

    def _delete_collection_request(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        request_id = _seg(params, "request_id")
        data = self._do_request(
            "DELETE",
            f"/collections/{collection_uid}/requests/{request_id}",
            credentials,
        )
        return {"request": (data or {}).get("data", {"id": params["request_id"]})}

    def _create_collection_response(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        request_id = _required(params, "request_id")
        response = _object(params, "response")
        data = self._do_request(
            "POST",
            f"/collections/{collection_uid}/responses",
            credentials,
            params={"request": request_id},
            json=response,
        )
        return {"response": (data or {}).get("data", {})}

    def _get_collection_response(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        response_id = _seg(params, "response_id")
        data = self._do_request(
            "GET",
            f"/collections/{collection_uid}/responses/{response_id}",
            credentials,
            params=self._item_query(params),
        )
        return {"response": (data or {}).get("data", {})}

    def _update_collection_response(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        response_id = _seg(params, "response_id")
        response = _object(params, "response")
        data = self._do_request(
            "PUT",
            f"/collections/{collection_uid}/responses/{response_id}",
            credentials,
            json=response,
        )
        return {"response": (data or {}).get("data", {})}

    def _delete_collection_response(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        response_id = _seg(params, "response_id")
        data = self._do_request(
            "DELETE",
            f"/collections/{collection_uid}/responses/{response_id}",
            credentials,
        )
        return {"response": (data or {}).get("data", {"id": params["response_id"]})}

    # --- Comments ---

    def _comment_base(self, kind: str, params: dict) -> str:
        base = f"/collections/{_seg(params, 'collection_uid')}"
        if kind == "folder":
            return f"{base}/folders/{_seg(params, 'folder_id')}/comments"
        if kind == "request":
            return f"{base}/requests/{_seg(params, 'request_id')}/comments"
        if kind == "response":
            return f"{base}/responses/{_seg(params, 'response_id')}/comments"
        return f"{base}/comments"

    def _list_comments(self, kind: str, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", self._comment_base(kind, params), credentials)
        return {"comments": (data or {}).get("data", [])}

    def _create_comment(self, kind: str, params: dict, credentials: dict) -> dict:
        path = self._comment_base(kind, params)
        body = {"body": _required(params, "body")}
        body.update(_body(params, {"thread_id": "threadId", "tags": "tags"}))
        data = self._do_request("POST", path, credentials, json=body)
        return {"comment": (data or {}).get("data", {})}

    def _update_comment(self, kind: str, params: dict, credentials: dict) -> dict:
        path = f"{self._comment_base(kind, params)}/{_seg(params, 'comment_id')}"
        body = {"body": _required(params, "body")}
        body.update(_body(params, {"tags": "tags"}))
        data = self._do_request("PUT", path, credentials, json=body)
        return {"comment": (data or {}).get("data", {})}

    def _delete_comment(self, kind: str, params: dict, credentials: dict) -> dict:
        path = f"{self._comment_base(kind, params)}/{_seg(params, 'comment_id')}"
        self._do_request("DELETE", path, credentials)
        return {"deleted": True, "comment_id": params["comment_id"]}

    def _list_collection_comments(self, params: dict, credentials: dict) -> dict:
        return self._list_comments("collection", params, credentials)

    def _create_collection_comment(self, params: dict, credentials: dict) -> dict:
        return self._create_comment("collection", params, credentials)

    def _update_collection_comment(self, params: dict, credentials: dict) -> dict:
        return self._update_comment("collection", params, credentials)

    def _delete_collection_comment(self, params: dict, credentials: dict) -> dict:
        return self._delete_comment("collection", params, credentials)

    def _list_folder_comments(self, params: dict, credentials: dict) -> dict:
        return self._list_comments("folder", params, credentials)

    def _create_folder_comment(self, params: dict, credentials: dict) -> dict:
        return self._create_comment("folder", params, credentials)

    def _update_folder_comment(self, params: dict, credentials: dict) -> dict:
        return self._update_comment("folder", params, credentials)

    def _delete_folder_comment(self, params: dict, credentials: dict) -> dict:
        return self._delete_comment("folder", params, credentials)

    def _list_request_comments(self, params: dict, credentials: dict) -> dict:
        return self._list_comments("request", params, credentials)

    def _create_request_comment(self, params: dict, credentials: dict) -> dict:
        return self._create_comment("request", params, credentials)

    def _update_request_comment(self, params: dict, credentials: dict) -> dict:
        return self._update_comment("request", params, credentials)

    def _delete_request_comment(self, params: dict, credentials: dict) -> dict:
        return self._delete_comment("request", params, credentials)

    def _list_response_comments(self, params: dict, credentials: dict) -> dict:
        return self._list_comments("response", params, credentials)

    def _create_response_comment(self, params: dict, credentials: dict) -> dict:
        return self._create_comment("response", params, credentials)

    def _update_response_comment(self, params: dict, credentials: dict) -> dict:
        return self._update_comment("response", params, credentials)

    def _delete_response_comment(self, params: dict, credentials: dict) -> dict:
        return self._delete_comment("response", params, credentials)

    def _resolve_comment_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = _seg(params, "thread_id")
        self._do_request("POST", f"/comments-resolutions/{thread_id}", credentials)
        return {"resolved": True, "thread_id": params["thread_id"]}

    # --- Environment extras ---

    def _create_environment(self, params: dict, credentials: dict) -> dict:
        workspace_id = _required(params, "workspace_id")
        environment = {"name": _required(params, "name")}
        environment.update(_body(params, {"values": "values"}))
        data = self._do_request(
            "POST",
            "/environments",
            credentials,
            params={"workspace": workspace_id},
            json={"environment": environment},
        )
        env = (data or {}).get("environment", {}) or {}
        return {
            "environment": {
                "id": env.get("id"),
                "uid": env.get("uid"),
                "name": env.get("name"),
            }
        }

    def _patch_environment(self, params: dict, credentials: dict) -> dict:
        environment_uid = _seg(params, "environment_uid")
        operations = _list(params, "operations")
        data = self._do_request(
            "PATCH",
            f"/environments/{environment_uid}",
            credentials,
            json=operations,
        )
        env = (data or {}).get("environment", {}) or {}
        # The echo includes secret-typed values; drop `value` on those.
        return {
            "environment": {
                "id": env.get("id"),
                "uid": env.get("uid"),
                "name": env.get("name"),
                "values": _strip_secret_values(env.get("values")),
            }
        }

    def _delete_environment(self, params: dict, credentials: dict) -> dict:
        environment_uid = _seg(params, "environment_uid")
        data = self._do_request(
            "DELETE", f"/environments/{environment_uid}", credentials
        )
        env = (data or {}).get("environment", {}) or {}
        return {
            "environment": {
                "id": env.get("id"),
                "uid": env.get("uid", params["environment_uid"]),
            }
        }

    def _list_environment_forks(self, params: dict, credentials: dict) -> dict:
        environment_uid = _seg(params, "environment_uid")
        data = self._do_request(
            "GET",
            f"/environments/{environment_uid}/forks",
            credentials,
            params=_query(
                params,
                {
                    "cursor": "cursor",
                    "limit": "limit",
                    "direction": "direction",
                    "sort": "sort",
                },
            ),
        )
        return _with_meta({"forks": (data or {}).get("data", [])}, data)

    def _fork_environment(self, params: dict, credentials: dict) -> dict:
        environment_uid = _seg(params, "environment_uid")
        data = self._do_request(
            "POST",
            f"/environments/{environment_uid}/forks",
            credentials,
            params={"workspaceId": _required(params, "workspace_id")},
            json={"forkName": _required(params, "fork_name")},
        )
        return {"environment": (data or {}).get("environment", {})}

    def _merge_environment_fork(self, params: dict, credentials: dict) -> dict:
        environment_uid = _seg(params, "environment_uid")
        body = {"source": _required(params, "source_environment_uid")}
        body.update(_body(params, {"delete_source": "deleteSource"}))
        data = self._do_request(
            "POST",
            f"/environments/{environment_uid}/merges",
            credentials,
            json=body,
        )
        return {"environment": (data or {}).get("environment", {})}

    def _pull_environment(self, params: dict, credentials: dict) -> dict:
        environment_uid = _seg(params, "environment_uid")
        data = self._do_request(
            "POST",
            f"/environments/{environment_uid}/pulls",
            credentials,
            json={"source": _required(params, "source_environment_uid")},
        )
        return {"environment": (data or {}).get("environment", {})}

    # --- Mock extras ---

    def _create_mock(self, params: dict, credentials: dict) -> dict:
        workspace_id = _required(params, "workspace_id")
        mock = {"collection": _required(params, "collection_uid")}
        mock.update(
            _body(
                params,
                {
                    "environment_uid": "environment",
                    "name": "name",
                    "private": "private",
                },
            )
        )
        data = self._do_request(
            "POST",
            "/mocks",
            credentials,
            params={"workspace": workspace_id},
            json={"mock": mock},
        )
        return {"mock": (data or {}).get("mock", {})}

    def _get_mock(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        data = self._do_request("GET", f"/mocks/{mock_uid}", credentials)
        return {"mock": (data or {}).get("mock", {})}

    def _update_mock(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        mock = _body(
            params,
            {
                "name": "name",
                "environment_uid": "environment",
                "description": "description",
                "private": "private",
                "version_tag": "versionTag",
                "collection_uid": "collection",
                "config": "config",
            },
        )
        if not mock:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PUT", f"/mocks/{mock_uid}", credentials, json={"mock": mock}
        )
        return {"mock": (data or {}).get("mock", {})}

    def _delete_mock(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        data = self._do_request("DELETE", f"/mocks/{mock_uid}", credentials)
        mock = (data or {}).get("mock", {}) or {}
        return {
            "mock": {"id": mock.get("id"), "uid": mock.get("uid", params["mock_uid"])}
        }

    def _list_mock_call_logs(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        data = self._do_request(
            "GET",
            f"/mocks/{mock_uid}/call-logs",
            credentials,
            params=_query(
                params,
                {
                    "limit": "limit",
                    "cursor": "cursor",
                    "until": "until",
                    "since": "since",
                    "response_status_code": "responseStatusCode",
                    "response_type": "responseType",
                    "request_method": "requestMethod",
                    "request_path": "requestPath",
                    "sort": "sort",
                    "direction": "direction",
                    "include": "include",
                },
            ),
        )
        logs = [_scrub_call_log(log) for log in (data or {}).get("call-logs", []) or []]
        return _with_meta({"call_logs": logs}, data)

    def _publish_mock(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        data = self._do_request("POST", f"/mocks/{mock_uid}/publish", credentials)
        return {"mock": (data or {}).get("mock", {})}

    def _unpublish_mock(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        data = self._do_request("DELETE", f"/mocks/{mock_uid}/unpublish", credentials)
        return {"mock": (data or {}).get("mock", {})}

    def _list_mock_server_responses(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        data = self._do_request(
            "GET", f"/mocks/{mock_uid}/server-responses", credentials
        )
        return {"server_responses": data if isinstance(data, list) else []}

    def _get_mock_server_response(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        response_id = _seg(params, "server_response_id")
        data = self._do_request(
            "GET", f"/mocks/{mock_uid}/server-responses/{response_id}", credentials
        )
        return {"server_response": data or {}}

    def _server_response_fields(self, params: dict) -> dict:
        return _body(
            params,
            {
                "name": "name",
                "status_code": "statusCode",
                "headers": "headers",
                "language": "language",
                "body": "body",
            },
        )

    def _create_mock_server_response(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        _required(params, "name")
        _required(params, "status_code")
        data = self._do_request(
            "POST",
            f"/mocks/{mock_uid}/server-responses",
            credentials,
            json={"serverResponse": self._server_response_fields(params)},
        )
        return {"server_response": data or {}}

    def _update_mock_server_response(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        response_id = _seg(params, "server_response_id")
        fields = self._server_response_fields(params)
        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PUT",
            f"/mocks/{mock_uid}/server-responses/{response_id}",
            credentials,
            json={"serverResponse": fields},
        )
        return {"server_response": data or {}}

    def _delete_mock_server_response(self, params: dict, credentials: dict) -> dict:
        mock_uid = _seg(params, "mock_uid")
        response_id = _seg(params, "server_response_id")
        data = self._do_request(
            "DELETE", f"/mocks/{mock_uid}/server-responses/{response_id}", credentials
        )
        return {"server_response": data or {"id": params["server_response_id"]}}

    # --- Monitor extras ---

    def _monitor_fields(self, params: dict) -> dict:
        return _body(
            params,
            {
                "name": "name",
                "active": "active",
                "notification_limit": "notificationLimit",
                "retry": "retry",
                "options": "options",
                "schedule": "schedule",
                "distribution": "distribution",
                "notifications": "notifications",
            },
        )

    def _create_monitor(self, params: dict, credentials: dict) -> dict:
        workspace_id = _required(params, "workspace_id")
        _required(params, "name")
        _object(params, "schedule")
        monitor = {"collection": _required(params, "collection_uid")}
        monitor.update(self._monitor_fields(params))
        monitor.update(_body(params, {"environment_uid": "environment"}))
        data = self._do_request(
            "POST",
            "/monitors",
            credentials,
            params={"workspace": workspace_id},
            json={"monitor": monitor},
        )
        return {"monitor": (data or {}).get("monitor", {})}

    def _get_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_uid = _seg(params, "monitor_uid")
        data = self._do_request("GET", f"/monitors/{monitor_uid}", credentials)
        return {"monitor": (data or {}).get("monitor", {})}

    def _update_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_uid = _seg(params, "monitor_uid")
        monitor = self._monitor_fields(params)
        if not monitor:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PUT", f"/monitors/{monitor_uid}", credentials, json={"monitor": monitor}
        )
        return {"monitor": (data or {}).get("monitor", {})}

    def _delete_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_uid = _seg(params, "monitor_uid")
        data = self._do_request("DELETE", f"/monitors/{monitor_uid}", credentials)
        m = (data or {}).get("monitor", {}) or {}
        return {
            "monitor": {"id": m.get("id"), "uid": m.get("uid", params["monitor_uid"])}
        }

    def _list_runner_instances(self, params: dict, credentials: dict) -> dict:
        runner_id = _seg(params, "runner_id")
        data = self._do_request(
            "GET",
            f"/runners/{runner_id}/instances",
            credentials,
            params=_query(params, {"limit": "limit", "cursor": "cursor"}),
        )
        return _with_meta({"instances": (data or {}).get("data", [])}, data)

    def _get_runner_metrics(self, params: dict, credentials: dict) -> dict:
        runner_id = _seg(params, "runner_id")
        data = self._do_request("GET", f"/runners/{runner_id}/metrics", credentials)
        return {"metrics": data or {}}

    # --- Users and groups ---

    def _list_users(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", "/users", credentials, params=_query(params, {"group_id": "groupId"})
        )
        return {"users": (data or {}).get("data", [])}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        data = self._do_request("GET", f"/users/{user_id}", credentials)
        return {"user": data or {}}

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/groups", credentials)
        return {"groups": (data or {}).get("data", [])}

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        data = self._do_request("GET", f"/groups/{group_id}", credentials)
        return {"group": data or {}}

    # --- Pull requests ---

    def _get_pull_request(self, params: dict, credentials: dict) -> dict:
        pull_request_id = _seg(params, "pull_request_id")
        data = self._do_request("GET", f"/pull-requests/{pull_request_id}", credentials)
        return {"pull_request": data or {}}

    def _update_pull_request(self, params: dict, credentials: dict) -> dict:
        pull_request_id = _seg(params, "pull_request_id")
        body = {
            "title": _required(params, "title"),
            "reviewers": [str(r) for r in _list(params, "reviewers")],
        }
        body.update(_body(params, {"description": "description"}))
        data = self._do_request(
            "PUT", f"/pull-requests/{pull_request_id}", credentials, json=body
        )
        return {"pull_request": data or {}}

    def _review_pull_request(self, params: dict, credentials: dict) -> dict:
        pull_request_id = _seg(params, "pull_request_id")
        body = {"action": _required(params, "action")}
        body.update(_body(params, {"comment": "comment"}))
        data = self._do_request(
            "POST", f"/pull-requests/{pull_request_id}/tasks", credentials, json=body
        )
        return {"pull_request": data or {}}

    # --- Webhooks ---

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        workspace_id = _required(params, "workspace_id")
        webhook = {
            "name": _required(params, "name"),
            "collection": _required(params, "collection_uid"),
        }
        webhook.update(_body(params, {"environment_uid": "environment"}))
        data = self._do_request(
            "POST",
            "/webhooks",
            credentials,
            params={"workspace": workspace_id},
            json={"webhook": webhook},
        )
        return {"webhook": (data or {}).get("webhook", {})}

    # --- Collection access keys ---

    def _list_collection_access_keys(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/collection-access-keys",
            credentials,
            params=_query(
                params, {"collection_uid": "collectionId", "cursor": "cursor"}
            ),
        )
        # `token` is a read credential for the collection; keep only a masked tail.
        keys = [
            scrub.mask(k, "token", show_last=4)
            for k in (data or {}).get("data", []) or []
        ]
        return _with_meta({"access_keys": keys}, data)

    def _delete_collection_access_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "key_id")
        self._do_request("DELETE", f"/collection-access-keys/{key_id}", credentials)
        return {"deleted": True, "key_id": params["key_id"]}

    # --- Tags ---

    def _list_tagged_entities(self, params: dict, credentials: dict) -> dict:
        slug = _seg(params, "slug")
        data = self._do_request(
            "GET",
            f"/tags/{slug}/entities",
            credentials,
            params=_query(
                params,
                {
                    "limit": "limit",
                    "direction": "direction",
                    "cursor": "cursor",
                    "entity_type": "entityType",
                },
            ),
        )
        entities = ((data or {}).get("data") or {}).get("entities", [])
        return _with_meta({"entities": entities}, data)

    # --- API Builder ---

    def _api_path(self, params: dict, suffix: str = "") -> str:
        return f"/apis/{_seg(params, 'api_id')}{suffix}"

    def _create_api(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_body(params, {"summary": "summary", "description": "description"}))
        data = self._do_request(
            "POST",
            "/apis",
            credentials,
            headers=_V10,
            params={"workspaceId": _required(params, "workspace_id")},
            json=body,
        )
        return {"api": data or {}}

    def _update_api(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_body(params, {"summary": "summary", "description": "description"}))
        data = self._do_request(
            "PUT", self._api_path(params), credentials, headers=_V10, json=body
        )
        return {"api": data or {}}

    def _delete_api(self, params: dict, credentials: dict) -> dict:
        self._do_request("DELETE", self._api_path(params), credentials, headers=_V10)
        return {"deleted": True, "api_id": params["api_id"]}

    def _list_api_versions(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            self._api_path(params, "/versions"),
            credentials,
            headers=_V10,
            params=_query(params, {"cursor": "cursor", "limit": "limit"}),
        )
        return _with_meta({"versions": (data or {}).get("versions", [])}, data)

    def _get_api_version(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(params, "version_id")
        data = self._do_request(
            "GET",
            self._api_path(params, f"/versions/{version_id}"),
            credentials,
            headers=_V10,
        )
        return {"version": (data or {}).get("version", data or {})}

    def _create_api_version(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "schemas": _list(params, "schemas"),
            "collections": _list(params, "collections"),
        }
        body.update(
            _body(params, {"release_notes": "releaseNotes", "branch": "branch"})
        )
        data = self._do_request(
            "POST",
            self._api_path(params, "/versions"),
            credentials,
            headers=_V10,
            json=body,
        )
        return {"version": data or {}}

    def _update_api_version(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(params, "version_id")
        body = {"name": _required(params, "name")}
        body.update(_body(params, {"release_notes": "releaseNotes"}))
        data = self._do_request(
            "PUT",
            self._api_path(params, f"/versions/{version_id}"),
            credentials,
            headers=_V10,
            json=body,
        )
        return {"version": data or {}}

    def _delete_api_version(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(params, "version_id")
        self._do_request(
            "DELETE",
            self._api_path(params, f"/versions/{version_id}"),
            credentials,
            headers=_V10,
        )
        return {"deleted": True, "version_id": params["version_id"]}

    def _create_api_schema(self, params: dict, credentials: dict) -> dict:
        body = {"type": _required(params, "type"), "files": _list(params, "files")}
        data = self._do_request(
            "POST",
            self._api_path(params, "/schemas"),
            credentials,
            headers=_V10,
            json=body,
        )
        return {"schema": data or {}}

    def _get_api_schema(self, params: dict, credentials: dict) -> dict:
        schema_id = _seg(params, "schema_id")
        data = self._do_request(
            "GET",
            self._api_path(params, f"/schemas/{schema_id}"),
            credentials,
            headers=_V10,
            params=_query(params, {"version_id": "versionId", "bundled": "bundled"}),
        )
        return {"schema": data or {}}

    def _list_api_schema_files(self, params: dict, credentials: dict) -> dict:
        schema_id = _seg(params, "schema_id")
        data = self._do_request(
            "GET",
            self._api_path(params, f"/schemas/{schema_id}/files"),
            credentials,
            headers=_V10,
            params=_query(
                params,
                {"version_id": "versionId", "limit": "limit", "cursor": "cursor"},
            ),
        )
        return _with_meta({"files": (data or {}).get("files", [])}, data)

    def _api_schema_file_path(self, params: dict) -> str:
        schema_id = _seg(params, "schema_id")
        file_path = _seg(params, "file_path")
        return self._api_path(params, f"/schemas/{schema_id}/files/{file_path}")

    def _get_api_schema_file(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            self._api_schema_file_path(params),
            credentials,
            headers=_V10,
            params=_query(params, {"version_id": "versionId"}),
        )
        return {"file": data or {}}

    def _put_api_schema_file(self, params: dict, credentials: dict) -> dict:
        path = self._api_schema_file_path(params)
        body = _body(params, {"name": "name", "content": "content"})
        if params.get("root") is not None:
            body["root"] = {"enabled": bool(params["root"])}
        if not body:
            raise ExecutionError(BAD_REQUEST, "content, name, or root is required")
        data = self._do_request("PUT", path, credentials, headers=_V10, json=body)
        return {"file": data or {}}

    def _delete_api_schema_file(self, params: dict, credentials: dict) -> dict:
        self._do_request(
            "DELETE", self._api_schema_file_path(params), credentials, headers=_V10
        )
        return {"deleted": True, "file_path": params["file_path"]}

    def _add_api_collection(self, params: dict, credentials: dict) -> dict:
        operation = _required(params, "operation_type")
        if operation == "COPY_COLLECTION":
            body = {"data": {"collectionId": _required(params, "collection_uid")}}
        elif operation == "CREATE_NEW":
            body = {"data": _object(params, "collection")}
        elif operation == "GENERATE_FROM_SCHEMA":
            body = {"name": _required(params, "name")}
            body.update(_body(params, {"options": "options"}))
        else:
            raise ExecutionError(BAD_REQUEST, "invalid value for operation_type")
        body["operationType"] = operation
        data = self._do_request(
            "POST",
            self._api_path(params, "/collections"),
            credentials,
            headers=_V10,
            json=body,
        )
        return {"collection": data or {}}

    def _get_api_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _seg(params, "collection_id")
        data = self._do_request(
            "GET",
            self._api_path(params, f"/collections/{collection_id}"),
            credentials,
            headers=_V10,
            params=_query(params, {"version_id": "versionId"}),
        )
        return {"collection": data or {}}

    def _sync_api_collection_with_schema(self, params: dict, credentials: dict) -> dict:
        collection_id = _seg(params, "collection_id")
        data = self._do_request(
            "PUT",
            self._api_path(
                params, f"/collections/{collection_id}/sync-with-schema-tasks"
            ),
            credentials,
            headers=_V10,
        )
        return {"task": data or {}}

    def _get_api_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        data = self._do_request(
            "GET",
            self._api_path(params, f"/tasks/{task_id}"),
            credentials,
            headers=_V10,
        )
        return {"task": data or {}}

    def _api_comment_base(self, params: dict, on_collection: bool) -> str:
        if on_collection:
            collection_id = _seg(params, "collection_id")
            return self._api_path(params, f"/collections/{collection_id}/comments")
        return self._api_path(params, "/comments")

    def _list_api_comments_at(
        self, on_collection: bool, params: dict, credentials: dict
    ) -> dict:
        path = self._api_comment_base(params, on_collection)
        data = self._do_request("GET", path, credentials, headers=_V10)
        return {"comments": (data or {}).get("data", [])}

    def _create_api_comment_at(
        self, on_collection: bool, params: dict, credentials: dict
    ) -> dict:
        path = self._api_comment_base(params, on_collection)
        body = {"body": _required(params, "body")}
        body.update(_body(params, {"thread_id": "threadId", "tags": "tags"}))
        data = self._do_request("POST", path, credentials, headers=_V10, json=body)
        return {"comment": (data or {}).get("data", {})}

    def _update_api_comment_at(
        self, on_collection: bool, params: dict, credentials: dict
    ) -> dict:
        base = self._api_comment_base(params, on_collection)
        path = f"{base}/{_seg(params, 'comment_id')}"
        body = {"body": _required(params, "body")}
        body.update(_body(params, {"tags": "tags"}))
        data = self._do_request("PUT", path, credentials, headers=_V10, json=body)
        return {"comment": (data or {}).get("data", {})}

    def _delete_api_comment_at(
        self, on_collection: bool, params: dict, credentials: dict
    ) -> dict:
        base = self._api_comment_base(params, on_collection)
        self._do_request(
            "DELETE",
            f"{base}/{_seg(params, 'comment_id')}",
            credentials,
            headers=_V10,
        )
        return {"deleted": True, "comment_id": params["comment_id"]}

    def _list_api_comments(self, params: dict, credentials: dict) -> dict:
        return self._list_api_comments_at(False, params, credentials)

    def _create_api_comment(self, params: dict, credentials: dict) -> dict:
        return self._create_api_comment_at(False, params, credentials)

    def _update_api_comment(self, params: dict, credentials: dict) -> dict:
        return self._update_api_comment_at(False, params, credentials)

    def _delete_api_comment(self, params: dict, credentials: dict) -> dict:
        return self._delete_api_comment_at(False, params, credentials)

    def _list_api_collection_comments(self, params: dict, credentials: dict) -> dict:
        return self._list_api_comments_at(True, params, credentials)

    def _create_api_collection_comment(self, params: dict, credentials: dict) -> dict:
        return self._create_api_comment_at(True, params, credentials)

    def _update_api_collection_comment(self, params: dict, credentials: dict) -> dict:
        return self._update_api_comment_at(True, params, credentials)

    def _delete_api_collection_comment(self, params: dict, credentials: dict) -> dict:
        return self._delete_api_comment_at(True, params, credentials)

    def _get_api_tags(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", self._api_path(params, "/tags"), credentials, headers=_V10
        )
        return {"tags": (data or {}).get("tags", [])}

    def _update_api_tags(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "PUT",
            self._api_path(params, "/tags"),
            credentials,
            headers=_V10,
            json={"tags": _tag_slugs(params)},
        )
        return {"tags": (data or {}).get("tags", [])}

    def _migrate_api_to_spec_hub(self, params: dict, credentials: dict) -> dict:
        workspace_id = params.get("workspace_id")
        new_name = params.get("new_workspace_name")
        if bool(workspace_id) == bool(new_name):
            raise ExecutionError(
                BAD_REQUEST, "pass exactly one of workspace_id or new_workspace_name"
            )
        if workspace_id:
            body = {"workspaceId": workspace_id}
        else:
            body = {"workspaceInfo": {"name": new_name}}
            if params.get("git_path"):
                body["gitInfo"] = {"path": params["git_path"]}
        data = self._do_request(
            "POST",
            self._api_path(params, "/spec-migrations"),
            credentials,
            headers=_V10,
            json=body,
        )
        return {"migration": data or {}}

    def _get_api_spec_migration(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", self._api_path(params, "/spec-migrations"), credentials, headers=_V10
        )
        return {"migration": data or {}}

    # --- Spec Hub ---

    def _spec_path(self, params: dict, suffix: str = "") -> str:
        return f"/specs/{_seg(params, 'spec_id')}{suffix}"

    def _list_specs(self, params: dict, credentials: dict) -> dict:
        query = {"workspaceId": _required(params, "workspace_id")}
        query.update(_query(params, {"cursor": "cursor", "limit": "limit"}))
        data = self._do_request("GET", "/specs", credentials, params=query)
        return _with_meta({"specs": (data or {}).get("specs", [])}, data)

    def _create_spec(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "type": _required(params, "type"),
            "files": _list(params, "files"),
        }
        data = self._do_request(
            "POST",
            "/specs",
            credentials,
            params={"workspaceId": _required(params, "workspace_id")},
            json=body,
        )
        return {"spec": data or {}}

    def _get_spec(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", self._spec_path(params), credentials)
        return {"spec": data or {}}

    def _update_spec(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "PATCH",
            self._spec_path(params),
            credentials,
            json={"name": _required(params, "name")},
        )
        return {"spec": data or {}}

    def _delete_spec(self, params: dict, credentials: dict) -> dict:
        self._do_request("DELETE", self._spec_path(params), credentials)
        return {"deleted": True, "spec_id": params["spec_id"]}

    def _get_spec_definition(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", self._spec_path(params, "/definitions"), credentials
        )
        return {"definition": data or {}}

    def _list_spec_files(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", self._spec_path(params, "/files"), credentials)
        return _with_meta({"files": (data or {}).get("files", [])}, data)

    def _spec_file_path(self, params: dict) -> str:
        return self._spec_path(params, f"/files/{_seg(params, 'file_path')}")

    def _get_spec_file(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", self._spec_file_path(params), credentials)
        return {"file": data or {}}

    def _create_spec_file(self, params: dict, credentials: dict) -> dict:
        body = {
            "path": _required(params, "file_path"),
            "content": _required(params, "content"),
        }
        data = self._do_request(
            "POST", self._spec_path(params, "/files"), credentials, json=body
        )
        return {"file": data or {}}

    def _update_spec_file(self, params: dict, credentials: dict) -> dict:
        body = _body(params, {"name": "name", "type": "type", "content": "content"})
        if len(body) != 1:
            raise ExecutionError(
                BAD_REQUEST, "pass exactly one of name, type, or content"
            )
        data = self._do_request(
            "PATCH", self._spec_file_path(params), credentials, json=body
        )
        return {"file": data or {}}

    def _delete_spec_file(self, params: dict, credentials: dict) -> dict:
        self._do_request("DELETE", self._spec_file_path(params), credentials)
        return {"deleted": True, "file_path": params["file_path"]}

    def _list_spec_version_tags(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            self._spec_path(params, "/version-tags"),
            credentials,
            params=_query(params, {"cursor": "cursor", "limit": "limit"}),
        )
        return _with_meta({"version_tags": (data or {}).get("data", [])}, data)

    def _create_spec_version_tag(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "POST",
            self._spec_path(params, "/version-tags"),
            credentials,
            json={"name": _required(params, "name")},
        )
        return {"version_tag": (data or {}).get("data", {})}

    def _get_spec_version_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _seg(params, "tag_id")
        data = self._do_request(
            "GET", self._spec_path(params, f"/version-tags/{tag_id}/files"), credentials
        )
        return {"files": (data or {}).get("data", [])}

    def _list_spec_generated_collections(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            self._spec_path(params, "/generations/collection"),
            credentials,
            params=_query(params, {"cursor": "cursor", "limit": "limit"}),
        )
        return _with_meta({"collections": (data or {}).get("collections", [])}, data)

    def _update_spec_sync_options(self, params: dict, credentials: dict) -> dict:
        collection_id = _seg(params, "collection_id")
        options = _body(
            params,
            {
                "sync_examples": "syncExamples",
                "delete_orphaned_requests": "deleteOrphanedRequests",
            },
        )
        if not options:
            raise ExecutionError(BAD_REQUEST, "at least one sync option is required")
        data = self._do_request(
            "PATCH",
            self._spec_path(params, f"/collections/{collection_id}/sync-options"),
            credentials,
            json={"syncOptions": options},
        )
        return {"sync_options": (data or {}).get("syncOptions", {})}

    def _sync_spec_with_collection(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "PUT",
            self._spec_path(params, "/synchronizations"),
            credentials,
            params={"collectionUid": _required(params, "collection_uid")},
        )
        return {"task": data or {}}

    def _sync_collection_with_spec(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "PUT",
            f"/collections/{collection_uid}/synchronizations",
            credentials,
            params={"specId": _required(params, "spec_id")},
        )
        return {"task": data or {}}

    def _generate_spec_from_collection(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        body = {"name": _required(params, "name")}
        body.update(_body(params, {"type": "type", "format": "format"}))
        data = self._do_request(
            "POST",
            f"/collections/{collection_uid}/generations/spec",
            credentials,
            json=body,
        )
        return {"task": data or {}}

    def _generate_collection_from_spec(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "options": params.get("options") or {},
        }
        data = self._do_request(
            "POST",
            self._spec_path(params, "/generations/collection"),
            credentials,
            json=body,
        )
        return {"task": data or {}}

    def _list_collection_generated_specs(self, params: dict, credentials: dict) -> dict:
        collection_uid = _seg(params, "collection_uid")
        data = self._do_request(
            "GET", f"/collections/{collection_uid}/generations/spec", credentials
        )
        return _with_meta({"specs": (data or {}).get("specs", [])}, data)

    def _get_spec_task(self, params: dict, credentials: dict) -> dict:
        element_type = _required(params, "element_type")
        if element_type not in ("collections", "specs"):
            raise ExecutionError(BAD_REQUEST, "invalid value for element_type")
        element_id = _seg(params, "element_id")
        task_id = _seg(params, "task_id")
        data = self._do_request(
            "GET", f"/{element_type}/{element_id}/tasks/{task_id}", credentials
        )
        return {"task": data or {}}

    # --- Collection documentation ---

    def _publish_collection_documentation(
        self, params: dict, credentials: dict
    ) -> dict:
        collection_uid = _seg(params, "collection_uid")
        body = {
            "customColor": _object(params, "custom_color"),
            "customization": _object(params, "customization"),
        }
        body.update(
            _body(
                params,
                {
                    "environment_uid": "environmentUid",
                    "documentation_layout": "documentationLayout",
                },
            )
        )
        data = self._do_request(
            "PUT",
            f"/collections/{collection_uid}/public-documentations",
            credentials,
            json=body,
        )
        return {"documentation": data or {}}

    def _unpublish_collection_documentation(
        self, params: dict, credentials: dict
    ) -> dict:
        collection_uid = _seg(params, "collection_uid")
        self._do_request(
            "DELETE",
            f"/collections/{collection_uid}/public-documentations",
            credentials,
        )
        return {"unpublished": True, "collection_uid": params["collection_uid"]}

    # --- Teams ---

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/teams",
            credentials,
            headers=_scim_header(params),
            params=_query(
                params,
                {
                    "cursor": "cursor",
                    "limit": "limit",
                    "settings": "settings",
                    "user_roles": "userRoles",
                },
            ),
        )
        return _with_next_cursor({"teams": (data or {}).get("data", [])}, data)

    def _create_team(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_body(params, {"description": "description"}))
        data = self._do_request(
            "POST", "/teams", credentials, headers=_scim_header(params), json=body
        )
        return {"team": (data or {}).get("team", {})}

    def _get_team(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        data = self._do_request(
            "GET",
            f"/teams/{team_id}",
            credentials,
            headers=_scim_header(params),
            params=_query(params, {"include": "include"}),
        )
        return {"team": (data or {}).get("team", {})}

    def _update_team(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        data = self._do_request(
            "PATCH",
            f"/teams/{team_id}",
            credentials,
            headers={**_MERGE_PATCH, **_scim_header(params)},
            json={"name": _required(params, "name")},
        )
        return {"team": (data or {}).get("team", {})}

    def _get_team_settings(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        data = self._do_request("GET", f"/teams/{team_id}/settings", credentials)
        return {"settings": (data or {}).get("settings", {})}

    def _update_team_settings(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        settings = _body(
            params,
            {
                "approve_new_members": "rfa_for_add_member",
                "approve_new_collaborators": "rfa_for_add_collaborator",
            },
        )
        if not settings:
            raise ExecutionError(BAD_REQUEST, "at least one setting is required")
        data = self._do_request(
            "PUT",
            f"/teams/{team_id}/settings",
            credentials,
            json={"settings": settings},
        )
        return {"settings": (data or {}).get("settings", {})}

    def _list_team_access_requests(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        data = self._do_request(
            "GET",
            f"/teams/{team_id}/access-requests",
            credentials,
            headers=_scim_header(params),
            params=_query(params, {"cursor": "cursor", "limit": "limit"}),
        )
        return _with_next_cursor(
            {"access_requests": (data or {}).get("data", [])}, data
        )

    def _create_team_access_request(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        body = {
            "entityList": _list(params, "entities"),
            "role": _required(params, "role"),
            "reason": _required(params, "reason"),
            "requestType": _required(params, "request_type"),
        }
        data = self._do_request(
            "POST",
            f"/teams/{team_id}/access-requests",
            credentials,
            headers=_scim_header(params),
            json=body,
        )
        return {"access_requests": (data or {}).get("result", [])}

    def _respond_team_access_request(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        request_id = _seg(params, "request_id")
        data = self._do_request(
            "POST",
            f"/teams/{team_id}/access-requests/{request_id}",
            credentials,
            headers=_scim_header(params),
            json={"action": _required(params, "action")},
        )
        return {"access_request": (data or {}).get("result", {})}

    def _update_team_member_roles(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        body = {}
        for name in ("add", "remove"):
            if params.get(name) is not None:
                body[name] = _object(params, name)
        if not body:
            raise ExecutionError(BAD_REQUEST, "add or remove is required")
        data = self._do_request(
            "POST",
            f"/teams/{team_id}/bulk-members",
            credentials,
            headers=_scim_header(params),
            json=body,
        )
        return {"changes": (data or {}).get("result", [])}

    def _remove_team_members(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(params, "team_id")
        entities = _list(params, "entities")
        self._do_request(
            "DELETE",
            f"/teams/{team_id}/bulk-members",
            credentials,
            headers=_scim_header(params),
            json={"entities": entities},
        )
        return {"removed": True, "count": len(entities)}

    # --- Billing ---

    def _list_billing_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/accounts", credentials)
        return {"account": data or {}}

    def _list_account_invoices(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        data = self._do_request(
            "GET",
            f"/accounts/{account_id}/invoices",
            credentials,
            params={"status": params.get("status") or "PAID"},
        )
        return {"invoices": (data or {}).get("data", [])}

    # --- Secret scanner ---

    def _search_detected_secrets(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            {
                "resolved": "resolved",
                "secret_types": "secretTypes",
                "statuses": "statuses",
                "resources": "resources",
                "workspace_ids": "workspaceIds",
                "workspace_visibilities": "workspaceVisibilities",
            },
        )
        if body.get("resources") and body.get("workspaceIds"):
            raise ExecutionError(
                BAD_REQUEST, "pass resources or workspace_ids, not both"
            )
        data = self._do_request(
            "POST",
            "/detected-secrets-queries",
            credentials,
            params=_query(
                params,
                {
                    "limit": "limit",
                    "cursor": "cursor",
                    "include": "include",
                    "since": "since",
                    "until": "until",
                },
            ),
            json=body,
        )
        # `obfuscatedSecret` is a partial secret value; keep only its last 4 chars.
        secrets = [
            scrub.mask(s, "obfuscatedSecret", show_last=4)
            for s in (data or {}).get("data", []) or []
        ]
        return _with_meta({"secrets": secrets}, data)

    def _list_detected_secret_locations(self, params: dict, credentials: dict) -> dict:
        secret_id = _seg(params, "secret_id")
        query = {"workspaceId": _required(params, "workspace_id")}
        query.update(
            _query(
                params,
                {
                    "limit": "limit",
                    "cursor": "cursor",
                    "since": "since",
                    "until": "until",
                    "resource_type": "resourceType",
                },
            )
        )
        data = self._do_request(
            "GET", f"/detected-secrets/{secret_id}/locations", credentials, params=query
        )
        return _with_meta({"locations": (data or {}).get("data", [])}, data)

    def _list_secret_types(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/secret-types", credentials)
        return _with_meta({"secret_types": (data or {}).get("data", [])}, data)

    def _update_detected_secret_resolution(
        self, params: dict, credentials: dict
    ) -> dict:
        secret_id = _seg(params, "secret_id")
        body = {
            "resolution": _required(params, "resolution"),
            "workspaceId": _required(params, "workspace_id"),
        }
        data = self._do_request(
            "PUT", f"/detected-secrets/{secret_id}", credentials, json=body
        )
        return {"secret": data or {}}

    # --- API Catalog ---

    def _catalog_service_list(
        self, suffix: str, key: str, fields: dict, params: dict, credentials: dict
    ) -> dict:
        service_id = _seg(params, "service_id")
        query = {"systemEnvironmentId": _required(params, "system_environment_id")}
        query.update(_query(params, {**fields, "limit": "limit", "cursor": "cursor"}))
        data = self._do_request(
            "GET",
            f"/api-catalog/services/{service_id}/{suffix}",
            credentials,
            params=query,
        )
        return _with_meta({key: (data or {}).get("data", [])}, data)

    def _list_catalog_services(self, params: dict, credentials: dict) -> dict:
        query = {"systemEnvironmentId": _required(params, "system_environment_id")}
        query.update(
            _query(
                params,
                {
                    "name": "name",
                    "tags": "tags",
                    "governance_group_id": "governanceGroupId",
                    "limit": "limit",
                    "cursor": "cursor",
                },
            )
        )
        data = self._do_request(
            "GET", "/api-catalog/services", credentials, params=query
        )
        return _with_meta({"services": (data or {}).get("data", [])}, data)

    def _get_catalog_service(self, params: dict, credentials: dict) -> dict:
        service_id = _seg(params, "service_id")
        data = self._do_request(
            "GET",
            f"/api-catalog/services/{service_id}",
            credentials,
            params={"systemEnvironmentId": _required(params, "system_environment_id")},
        )
        return _with_meta({"service": (data or {}).get("data", {})}, data)

    def _list_catalog_service_ci_runs(self, params: dict, credentials: dict) -> dict:
        return self._catalog_service_list(
            "ci-runs",
            "runs",
            {
                "collection_id": "collectionId",
                "environment_id": "environmentId",
                "status": "status",
                "branch": "branch",
                "workflow_name": "workflowName",
                "actor": "actor",
                "repo_name": "repoName",
                "repo_owner": "repoOwner",
                "sort": "sort",
            },
            params,
            credentials,
        )

    def _list_catalog_service_endpoints(self, params: dict, credentials: dict) -> dict:
        return self._catalog_service_list(
            "endpoints",
            "endpoints",
            {
                "http_methods": "httpMethods",
                "hosts": "hosts",
                "response_codes": "responseCodes",
                "search": "search",
                "sort": "sort",
            },
            params,
            credentials,
        )

    def _list_catalog_service_monitor_runs(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._catalog_service_list(
            "monitor-runs",
            "runs",
            {
                "collection_id": "collectionId",
                "environment_id": "environmentId",
                "status": "status",
                "sort": "sort",
            },
            params,
            credentials,
        )

    def _list_catalog_service_spec_lints(self, params: dict, credentials: dict) -> dict:
        service_id = _seg(params, "service_id")
        data = self._do_request(
            "GET",
            f"/api-catalog/services/{service_id}/spec-lints",
            credentials,
            params=_query(
                params,
                {
                    "spec_id": "specId",
                    "severity": "severity",
                    "status": "status",
                    "sort": "sort",
                    "limit": "limit",
                    "cursor": "cursor",
                },
            ),
        )
        return _with_meta({"lints": (data or {}).get("data", [])}, data)

    def _list_discovered_services(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/api-catalog/discovery-services",
            credentials,
            params=_query(
                params,
                {
                    "discovery_source": "discoverySource",
                    "status": "status",
                    "search": "search",
                    "limit": "limit",
                    "cursor": "cursor",
                },
            ),
        )
        return _with_meta({"services": (data or {}).get("data", [])}, data)

    def _get_discovered_service(self, params: dict, credentials: dict) -> dict:
        service_id = _seg(params, "service_id")
        data = self._do_request(
            "GET", f"/api-catalog/discovery-services/{service_id}", credentials
        )
        return {"service": data or {}}

    def _add_discovered_services(self, params: dict, credentials: dict) -> dict:
        services = _list(params, "services")
        if len(services) > 20:
            raise ExecutionError(BAD_REQUEST, "services accepts at most 20 entries")
        data = self._do_request(
            "POST",
            "/api-catalog/discovery-services",
            credentials,
            json={"discoveredServices": services},
        )
        return _with_meta({"services": (data or {}).get("data", [])}, data)

    def _list_system_environments(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/api-catalog/system-environments",
            credentials,
            params=_query(
                params,
                {"is_production": "isProduction", "limit": "limit", "cursor": "cursor"},
            ),
        )
        return _with_meta({"system_environments": (data or {}).get("data", [])}, data)

    def _get_system_environment(self, params: dict, credentials: dict) -> dict:
        env_id = _seg(params, "system_environment_id")
        data = self._do_request(
            "GET", f"/api-catalog/system-environments/{env_id}", credentials
        )
        return {"system_environment": (data or {}).get("data", {})}

    def _create_system_environment(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name"), "color": _required(params, "color")}
        body.update(
            _body(
                params,
                {
                    "label": "label",
                    "description": "description",
                    "is_production": "isProduction",
                },
            )
        )
        data = self._do_request(
            "POST", "/api-catalog/system-environments", credentials, json=body
        )
        return {"system_environment": (data or {}).get("data", {})}

    def _update_system_environment(self, params: dict, credentials: dict) -> dict:
        env_id = _seg(params, "system_environment_id")
        body = _body(
            params,
            {"name": "name", "color": "color", "is_production": "isProduction"},
        )
        if params.get("description") is not None:
            body["description"] = params["description"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PATCH",
            f"/api-catalog/system-environments/{env_id}",
            credentials,
            json=body,
        )
        return {"system_environment": (data or {}).get("data", {})}

    def _list_system_environment_associations(
        self, params: dict, credentials: dict
    ) -> dict:
        env_id = _seg(params, "system_environment_id")
        data = self._do_request(
            "GET",
            f"/api-catalog/system-environments/{env_id}/associations",
            credentials,
            params=_query(
                params,
                {"workspace_id": "workspaceId", "limit": "limit", "cursor": "cursor"},
            ),
        )
        return _with_meta({"associations": (data or {}).get("data", [])}, data)

    def _add_system_environment_associations(
        self, params: dict, credentials: dict
    ) -> dict:
        env_id = _seg(params, "system_environment_id")
        data = self._do_request(
            "POST",
            f"/api-catalog/system-environments/{env_id}/associations",
            credentials,
            params=_query(params, {"allow_partial": "allowPartial"}),
            json={"workspaceEnvironmentIds": _list(params, "environment_uids")},
        )
        return _with_meta({"associations": (data or {}).get("data", [])}, data)

    def _remove_system_environment_associations(
        self, params: dict, credentials: dict
    ) -> dict:
        env_id = _seg(params, "system_environment_id")
        data = self._do_request(
            "DELETE",
            f"/api-catalog/system-environments/{env_id}/associations",
            credentials,
            json={"workspaceEnvironmentIds": _list(params, "environment_uids")},
        )
        return _with_meta({"associations": (data or {}).get("data", [])}, data)

    # --- API governance ---

    def _list_custom_functions(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/custom-functions",
            credentials,
            params=_query(params, {"cursor": "cursor", "limit": "limit"}),
        )
        return _with_meta({"custom_functions": (data or {}).get("data", [])}, data)

    def _get_custom_function(self, params: dict, credentials: dict) -> dict:
        function_id = _seg(params, "custom_function_id")
        data = self._do_request(
            "GET",
            f"/custom-functions/{function_id}",
            credentials,
            params={"include": "content"} if params.get("include_content") else {},
        )
        return {"custom_function": data or {}}

    def _create_custom_function(self, params: dict, credentials: dict) -> dict:
        body = {
            "path": _required(params, "path"),
            "content": _required(params, "content"),
        }
        body.update(_body(params, {"description": "description"}))
        data = self._do_request("POST", "/custom-functions", credentials, json=body)
        return {"custom_function": data or {}}

    def _update_custom_function(self, params: dict, credentials: dict) -> dict:
        function_id = _seg(params, "custom_function_id")
        body = _body(
            params, {"path": "path", "description": "description", "content": "content"}
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PATCH",
            f"/custom-functions/{function_id}",
            credentials,
            headers=_MERGE_PATCH,
            json=body,
        )
        return {"custom_function": data or {}}

    def _delete_custom_function(self, params: dict, credentials: dict) -> dict:
        function_id = _seg(params, "custom_function_id")
        self._do_request("DELETE", f"/custom-functions/{function_id}", credentials)
        return {"deleted": True, "custom_function_id": params["custom_function_id"]}

    def _list_governance_groups(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/governance-groups",
            credentials,
            params=_query(params, {"cursor": "cursor", "limit": "limit"}),
        )
        return _with_meta({"governance_groups": (data or {}).get("data", [])}, data)

    def _create_governance_group(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_body(params, {"description": "description"}))
        data = self._do_request("POST", "/governance-groups", credentials, json=body)
        return {"governance_group": data or {}}

    def _update_governance_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "governance_group_id")
        body = _body(params, {"name": "name", "description": "description"})
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PATCH",
            f"/governance-groups/{group_id}",
            credentials,
            headers=_MERGE_PATCH,
            json=body,
        )
        return {"governance_group": data or {}}

    def _delete_governance_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "governance_group_id")
        self._do_request("DELETE", f"/governance-groups/{group_id}", credentials)
        return {"deleted": True, "governance_group_id": params["governance_group_id"]}

    def _list_governance_group_workspaces(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _seg(params, "governance_group_id")
        data = self._do_request(
            "GET",
            f"/governance-groups/{group_id}/workspaces",
            credentials,
            params=_query(params, {"cursor": "cursor", "limit": "limit"}),
        )
        return _with_meta({"workspaces": (data or {}).get("data", [])}, data)

    def _update_governance_group_workspaces(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _seg(params, "governance_group_id")
        body = _body(
            params, {"add_workspace_ids": "create", "remove_workspace_ids": "delete"}
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "add_workspace_ids or remove_workspace_ids is required"
            )
        self._do_request(
            "POST",
            f"/governance-groups/{group_id}/bulk-workspaces",
            credentials,
            json=body,
        )
        return {"updated": True, "governance_group_id": params["governance_group_id"]}

    def _list_governance_group_assignments(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _seg(params, "governance_group_id")
        data = self._do_request(
            "GET", f"/governance-groups/{group_id}/assignments", credentials
        )
        return {"assignments": (data or {}).get("data", [])}

    def _list_rulesets(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/rulesets",
            credentials,
            params=_query(params, {"cursor": "cursor", "limit": "limit"}),
        )
        return _with_meta({"rulesets": (data or {}).get("data", [])}, data)

    def _get_ruleset(self, params: dict, credentials: dict) -> dict:
        ruleset_id = _seg(params, "ruleset_id")
        data = self._do_request(
            "GET",
            f"/rulesets/{ruleset_id}",
            credentials,
            params={"include": "content"} if params.get("include_content") else {},
        )
        return {"ruleset": data or {}}

    def _create_ruleset(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "description": _required(params, "description"),
            "engine": params.get("engine") or "spectral",
            "format": _required(params, "format"),
            "content": _required(params, "content"),
        }
        data = self._do_request("POST", "/rulesets", credentials, json=body)
        return {"ruleset": data or {}}

    def _update_ruleset(self, params: dict, credentials: dict) -> dict:
        ruleset_id = _seg(params, "ruleset_id")
        body = _body(
            params, {"name": "name", "description": "description", "content": "content"}
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PATCH",
            f"/rulesets/{ruleset_id}",
            credentials,
            headers=_MERGE_PATCH,
            json=body,
        )
        return {"ruleset": data or {}}

    def _delete_ruleset(self, params: dict, credentials: dict) -> dict:
        ruleset_id = _seg(params, "ruleset_id")
        self._do_request("DELETE", f"/rulesets/{ruleset_id}", credentials)
        return {"deleted": True, "ruleset_id": params["ruleset_id"]}

    def _list_ruleset_assignments(self, params: dict, credentials: dict) -> dict:
        ruleset_id = _seg(params, "ruleset_id")
        data = self._do_request(
            "GET", f"/rulesets/{ruleset_id}/assignments", credentials
        )
        return {"assignments": (data or {}).get("data", [])}

    def _assign_ruleset(self, params: dict, credentials: dict) -> dict:
        ruleset_id = _seg(params, "ruleset_id")
        body = {
            "targetType": "governance_group",
            "targetId": _required(params, "governance_group_id"),
        }
        data = self._do_request(
            "POST", f"/rulesets/{ruleset_id}/assignments", credentials, json=body
        )
        return {"assignment": data or {}}

    def _unassign_ruleset(self, params: dict, credentials: dict) -> dict:
        ruleset_id = _seg(params, "ruleset_id")
        self._do_request(
            "DELETE",
            f"/rulesets/{ruleset_id}/assignments",
            credentials,
            params={
                "targetType": "governance_group",
                "targetId": _required(params, "governance_group_id"),
            },
        )
        return {"unassigned": True, "ruleset_id": params["ruleset_id"]}

    # --- Components ---

    def _component_path(self, params: dict, suffix: str = "") -> str:
        return f"/components/{_seg(params, 'component_id')}{suffix}"

    def _list_components(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/components",
            credentials,
            params=_query(
                params,
                {
                    "type": "type",
                    "status": "status",
                    "has_versions": "hasVersions",
                    "include": "include",
                    "expand": "expand",
                },
            ),
        )
        return _with_meta({"components": (data or {}).get("data", [])}, data)

    def _get_component(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            self._component_path(params),
            credentials,
            params=_query(params, {"include": "include", "expand": "expand"}),
        )
        return {"component": (data or {}).get("data", {})}

    def _create_component(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "type": _required(params, "type"),
            "content": _required(params, "content"),
        }
        body.update(_body(params, {"format": "format"}))
        data = self._do_request("POST", "/components", credentials, json=body)
        return {"component": data or {}}

    def _update_component(self, params: dict, credentials: dict) -> dict:
        body = _body(params, {"name": "name", "status": "status"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "name or status is required")
        data = self._do_request(
            "PATCH", self._component_path(params), credentials, json=body
        )
        return {"component": data or {}}

    def _get_component_draft(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", self._component_path(params, "/drafts"), credentials
        )
        return {"draft": data or {}}

    def _update_component_draft(self, params: dict, credentials: dict) -> dict:
        body = _body(params, {"content": "content", "format": "format"})
        if not body:
            raise ExecutionError(BAD_REQUEST, "content or format is required")
        data = self._do_request(
            "PATCH", self._component_path(params, "/drafts"), credentials, json=body
        )
        return {"draft": data or {}}

    def _list_component_versions(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            self._component_path(params, "/versions"),
            credentials,
            params={"include": "content"} if params.get("include_content") else {},
        )
        return _with_meta({"versions": (data or {}).get("data", [])}, data)

    def _get_component_version(self, params: dict, credentials: dict) -> dict:
        version_id = _seg(params, "version_id")
        data = self._do_request(
            "GET",
            self._component_path(params, f"/versions/{version_id}"),
            credentials,
            params={"include": "content"} if params.get("include_content") else {},
        )
        return {"version": data or {}}

    def _create_component_version(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "POST",
            self._component_path(params, "/versions"),
            credentials,
            json={"label": _required(params, "label"), "source": {"type": "draft"}},
        )
        return {"version": data or {}}

    # --- Packages ---

    def _list_packages(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/packages",
            credentials,
            params=_query(params, {"limit": "limit", "cursor": "cursor"}),
        )
        return _with_meta({"packages": (data or {}).get("data", [])}, data)

    def _get_package(self, params: dict, credentials: dict) -> dict:
        package_id = _seg(params, "package_id")
        data = self._do_request("GET", f"/packages/{package_id}", credentials)
        return {"package": (data or {}).get("data", {})}

    def _create_package(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_body(params, {"description": "description", "script": "script"}))
        data = self._do_request(
            "POST",
            "/packages",
            credentials,
            params={"workspace": _required(params, "workspace_id")},
            json=body,
        )
        return {"package": data or {}}

    def _update_package(self, params: dict, credentials: dict) -> dict:
        package_id = _seg(params, "package_id")
        body = {
            wire: params[name]
            for name, wire in (("description", "description"), ("script", "script"))
            if params.get(name) is not None
        }
        if not body:
            raise ExecutionError(BAD_REQUEST, "description or script is required")
        data = self._do_request(
            "PATCH",
            f"/packages/{package_id}",
            credentials,
            headers=_MERGE_PATCH,
            json=body,
        )
        return {"package": data or {}}

    def _delete_package(self, params: dict, credentials: dict) -> dict:
        package_id = _seg(params, "package_id")
        self._do_request("DELETE", f"/packages/{package_id}", credentials)
        return {"deleted": True, "package_id": params["package_id"]}

    # --- SDKs ---

    def _sdk_source(self, params: dict) -> dict:
        return {
            "type": _required(params, "source_type"),
            "id": _required(params, "source_id"),
        }

    def _list_sdks(self, params: dict, credentials: dict) -> dict:
        query = {"workspaceId": _required(params, "workspace_id")}
        query.update(
            _query(
                params,
                {
                    "sdk_ids": "sdkIds",
                    "build_status": "buildStatus",
                    "language": "language",
                    "source_id": "sourceId",
                    "cursor": "cursor",
                    "limit": "limit",
                },
            )
        )
        data = self._do_request("GET", "/sdks", credentials, params=query)
        return _with_meta({"sdks": (data or {}).get("data", [])}, data)

    def _get_sdk(self, params: dict, credentials: dict) -> dict:
        sdk_id = _seg(params, "sdk_id")
        data = self._do_request("GET", f"/sdks/{sdk_id}", credentials)
        return {"sdk": data or {}}

    def _create_sdk(self, params: dict, credentials: dict) -> dict:
        language = _required(params, "language")
        body = {"source": self._sdk_source(params), "language": language}
        body.update(
            _body(
                params,
                {"sdk_version": "sdkVersion", "authors": "authors", "retry": "retry"},
            )
        )
        if params.get("language_options") is not None:
            body[f"{language}Options"] = _object(params, "language_options")
        data = self._do_request("POST", "/sdks", credentials, json=body)
        return {"sdk": data or {}}

    def _delete_sdk(self, params: dict, credentials: dict) -> dict:
        sdk_id = _seg(params, "sdk_id")
        self._do_request("DELETE", f"/sdks/{sdk_id}", credentials)
        return {"deleted": True, "sdk_id": params["sdk_id"]}

    def _get_sdk_download_url(self, params: dict, credentials: dict) -> dict:
        sdk_id = _seg(params, "sdk_id")
        data = self._do_request("GET", f"/sdks/{sdk_id}/downloads", credentials)
        return {"download": data or {}}

    def _list_sdk_git_connections(self, params: dict, credentials: dict) -> dict:
        query = {"workspaceId": _required(params, "workspace_id")}
        query.update(
            _query(
                params,
                {
                    "source_id": "sourceId",
                    "language": "language",
                    "status": "status",
                    "repository_url": "repositoryUrl",
                    "cursor": "cursor",
                    "limit": "limit",
                },
            )
        )
        data = self._do_request(
            "GET", "/sdk-git-connections", credentials, params=query
        )
        return _with_meta({"git_connections": (data or {}).get("data", [])}, data)

    def _get_sdk_git_connection(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "git_connection_id")
        data = self._do_request(
            "GET", f"/sdk-git-connections/{connection_id}", credentials
        )
        return {"git_connection": data or {}}

    def _create_sdk_git_connection(self, params: dict, credentials: dict) -> dict:
        body = {
            "source": self._sdk_source(params),
            "language": _required(params, "language"),
            "repositoryUrl": _required(params, "repository_url"),
        }
        body.update(
            _body(
                params,
                {
                    "target_branch": "targetBranch",
                    "auto_update_pull_requests": "autoUpdatePullRequestsEnabled",
                },
            )
        )
        data = self._do_request("POST", "/sdk-git-connections", credentials, json=body)
        return {"git_connection": data or {}}

    def _update_sdk_git_connection(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "git_connection_id")
        body = {"status": _required(params, "status")}
        body.update(
            _body(
                params, {"auto_update_pull_requests": "autoUpdatePullRequestsEnabled"}
            )
        )
        data = self._do_request(
            "PUT", f"/sdk-git-connections/{connection_id}", credentials, json=body
        )
        return {"git_connection": data or {}}

    def _list_sdk_git_connection_pull_requests(
        self, params: dict, credentials: dict
    ) -> dict:
        connection_id = _seg(params, "git_connection_id")
        data = self._do_request(
            "GET",
            f"/sdk-git-connections/{connection_id}/pull-requests",
            credentials,
            params=_query(
                params, {"status": "status", "cursor": "cursor", "limit": "limit"}
            ),
        )
        return _with_meta({"pull_requests": (data or {}).get("data", [])}, data)

    # --- Private API Network ---

    def _list_private_network_workspaces(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/network/private",
            credentials,
            params=_query(
                params,
                {
                    "type": "type",
                    "name": "name",
                    "summary": "summary",
                    "description": "description",
                    "since": "since",
                    "until": "until",
                    "added_by": "addedBy",
                    "created_by": "createdBy",
                    "sort": "sort",
                    "direction": "direction",
                    "offset": "offset",
                    "limit": "limit",
                },
            ),
        )
        return _with_meta({"workspaces": (data or {}).get("elements", [])}, data)

    def _add_private_network_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _required(params, "workspace_id")
        data = self._do_request(
            "POST",
            "/network/private",
            credentials,
            json={"workspace": {"id": workspace_id}},
        )
        return {"workspace": data or {}}

    def _list_private_network_requests(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/network/private/network-entity/request/all",
            credentials,
            params=_query(
                params,
                {
                    "type": "type",
                    "since": "since",
                    "until": "until",
                    "requested_by": "requestedBy",
                    "status": "status",
                    "name": "name",
                    "sort": "sort",
                    "direction": "direction",
                    "offset": "offset",
                    "limit": "limit",
                },
            ),
        )
        return _with_meta({"requests": (data or {}).get("requests", [])}, data)

    def _respond_private_network_request(self, params: dict, credentials: dict) -> dict:
        request_id = _seg(params, "request_id")
        body = {"status": _required(params, "status")}
        if params.get("message"):
            body["response"] = {"message": params["message"]}
        data = self._do_request(
            "PUT",
            f"/network/private/network-entity/request/{request_id}",
            credentials,
            json=body,
        )
        return {"request": data or {}}

    def _remove_private_network_workspace(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._do_request(
            "DELETE", f"/network/private/workspace/{workspace_id}", credentials
        )
        return {"workspace": (data or {}).get("workspace", {})}

    # --- Context Graph, audit, search, analytics ---

    def _ask_context_graph(self, params: dict, credentials: dict) -> dict:
        body = {"query": _required(params, "query")}
        body.update(_body(params, {"include_answer": "includeAnswer"}))
        data = self._do_request("POST", "/context-graph/asks", credentials, json=body)
        return {"ask": data or {}}

    def _get_context_graph_ask(self, params: dict, credentials: dict) -> dict:
        ask_id = _seg(params, "ask_id")
        data = self._do_request("GET", f"/context-graph/asks/{ask_id}", credentials)
        return {"ask": data or {}}

    def _list_audit_actions(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/audit-actions", credentials)
        return {"actions": (data or {}).get("data", [])}

    def _list_audit_logs(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/audit/logs",
            credentials,
            params=_query(
                params,
                {
                    "user_id": "userId",
                    "action": "action",
                    "since": "since",
                    "until": "until",
                    "limit": "limit",
                    "cursor": "cursor",
                    "order_by": "orderBy",
                },
            ),
        )
        result = {"trails": (data or {}).get("trails", [])}
        next_cursor = (data or {}).get("nextCursor")
        if next_cursor is not None:
            result["meta"] = {"nextCursor": next_cursor}
        return result

    def _search_resources(self, params: dict, credentials: dict) -> dict:
        body = {"elementType": _required(params, "element_type")}
        body.update(_body(params, {"q": "q", "ownership": "ownership"}))
        if params.get("filters") is not None:
            body["filters"] = {"$and": _list(params, "filters")}
        data = self._do_request(
            "POST",
            "/search",
            credentials,
            params=_query(params, {"limit": "limit", "cursor": "cursor"}),
            json=body,
        )
        return _with_meta({"results": (data or {}).get("data", [])}, data)

    def _get_analytics(self, params: dict, credentials: dict) -> dict:
        query = {
            "resource": _required(params, "resource"),
            "metrics": _required(params, "metrics"),
        }
        query.update(
            _query(
                params,
                {
                    "view": "view",
                    "workspace_type": "workspaceType",
                    "user_id": "userId",
                    "duration": "duration",
                    "request_id": "requestId",
                    "response_status": "responseStatus",
                    "attention_type": "attentionType",
                    "period": "period",
                    "user_type": "userType",
                    "entity_type": "entityType",
                    "limit": "limit",
                    "offset": "offset",
                },
            )
        )
        data = self._do_request("GET", "/analytics", credentials, params=query)
        return _with_meta({"analytics": (data or {}).get("data", {})}, data)

    def _get_analytics_metadata(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET",
            "/analytics-metadata",
            credentials,
            params=_query(
                params,
                {"include": "include", "resources": "resources", "metrics": "metrics"},
            ),
        )
        return {"metadata": (data or {}).get("data", {})}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str):
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid value for {name}")
    return quote(value, safe="")


def _query(params: dict, fields: dict) -> dict:
    query = {}
    for name, wire in fields.items():
        value = params.get(name)
        if value is None or value == "":
            continue
        if isinstance(value, bool):
            value = "true" if value else "false"
        elif isinstance(value, list):
            value = ",".join(str(v) for v in value)
        query[wire] = value
    return query


def _body(params: dict, fields: dict) -> dict:
    return {
        wire: params[name]
        for name, wire in fields.items()
        if params.get(name) is not None and params.get(name) != ""
    }


def _object(params: dict, name: str) -> dict:
    value = _required(params, name)
    if not isinstance(value, dict):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an object")
    return value


def _list(params: dict, name: str) -> list:
    value = _required(params, name)
    if not isinstance(value, list) or not value:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    return value


def _tag_slugs(params: dict) -> list:
    tags = params.get("tags")
    if not isinstance(tags, list):
        raise ExecutionError(BAD_REQUEST, "tags must be an array of slugs")
    return [{"slug": str(t)} for t in tags]


def _with_meta(result: dict, data) -> dict:
    meta = data.get("meta") if isinstance(data, dict) else None
    if meta:
        result["meta"] = meta
    return result


def _strip_secret_values(values) -> list:
    return [
        scrub.drop(v, ["value"])
        if isinstance(v, dict) and v.get("type") == "secret"
        else v
        for v in values or []
    ]


_CREDENTIAL_HEADERS = {
    "authorization",
    "proxy-authorization",
    "x-api-key",
    "cookie",
    "set-cookie",
}


def _scrub_headers(headers):
    if not isinstance(headers, list):
        return headers
    return [
        scrub.mask(h, "value", show_last=4)
        if isinstance(h, dict) and str(h.get("key", "")).lower() in _CREDENTIAL_HEADERS
        else h
        for h in headers
    ]


def _scrub_call_log(log):
    if not isinstance(log, dict):
        return log
    cleaned = dict(log)
    for side in ("request", "response"):
        part = cleaned.get(side)
        if isinstance(part, dict) and "headers" in part:
            # Logged headers can carry callers' Authorization, API keys and cookies.
            cleaned[side] = {**part, "headers": _scrub_headers(part["headers"])}
    return cleaned


def _with_next_cursor(result: dict, data) -> dict:
    meta = data.get("metadata") if isinstance(data, dict) else None
    if meta:
        result["meta"] = meta
    return result


def _scim_header(params: dict) -> dict:
    return {"identifierType": "scim"} if params.get("use_scim_ids") is True else {}
