"""n8n connector adapter — pure business logic, no gRPC/proto.

Talks to a user's n8n instance (cloud or self-hosted) via the n8n public API.
Auth: ``X-N8N-API-KEY`` header. Base URL is per-user (``credentials['instance_url']``)
so all calls are scoped to the operator's own instance.

SSRF: the instance URL is supplied by the user. The platform-wide SSRF wrapper
(spec: ``_platform-changes.md`` §4) is not yet in the shared HTTPClient, so
``_validate_instance_url`` enforces the documented rules locally — https only
(http reserved for explicit-opt-in LAN tunneling, which this adapter does not
expose), and a deny-list of cloud metadata / loopback / link-local hosts.

n8n docs: https://docs.n8n.io/api/
"""

from __future__ import annotations

import ipaddress
import json
import socket
from functools import partial
from typing import Any
from urllib.parse import quote, urlparse

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_PATH = "/api/v1"
NODE_TYPE_POLICIES = "/node-type-policies"
CREDENTIAL_TYPE_POLICIES = "/credential-type-policies"

# Hostnames that resolve to cloud-metadata or loopback services. Resolved
# names are checked against IP deny-list too; this catches direct hits.
DENY_HOSTS = frozenset(
    {
        "metadata.google.internal",
        "metadata.goog",
        "localhost",
    }
)


class N8nAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )
        # Hook for tests to stub DNS resolution.
        self._resolve_host = socket.getaddrinfo

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "n8n.list_workflows": self._list_workflows,
            "n8n.get_workflow": self._get_workflow,
            "n8n.create_workflow": self._create_workflow,
            "n8n.update_workflow": self._update_workflow,
            "n8n.delete_workflow": self._delete_workflow,
            "n8n.activate_workflow": self._activate_workflow,
            "n8n.deactivate_workflow": self._deactivate_workflow,
            "n8n.archive_workflow": self._archive_workflow,
            "n8n.unarchive_workflow": self._unarchive_workflow,
            "n8n.publish_workflow": self._publish_workflow,
            "n8n.unpublish_workflow": self._unpublish_workflow,
            "n8n.transfer_workflow": self._transfer_workflow,
            "n8n.list_workflow_versions": self._list_workflow_versions,
            "n8n.get_workflow_version": self._get_workflow_version,
            "n8n.get_workflow_tags": self._get_workflow_tags,
            "n8n.list_test_runs": self._list_test_runs,
            "n8n.start_test_run": self._start_test_run,
            "n8n.get_test_run": self._get_test_run,
            "n8n.list_test_cases": self._list_test_cases,
            "n8n.cancel_test_run": self._cancel_test_run,
            "n8n.list_executions": self._list_executions,
            "n8n.get_execution": self._get_execution,
            "n8n.delete_execution": self._delete_execution,
            "n8n.retry_execution": self._retry_execution,
            "n8n.stop_execution": self._stop_execution,
            "n8n.stop_executions": self._stop_executions,
            "n8n.get_execution_tags": self._get_execution_tags,
            "n8n.update_execution_tags": self._update_execution_tags,
            "n8n.list_tags": self._list_tags,
            "n8n.create_tag": self._create_tag,
            "n8n.get_tag": self._get_tag,
            "n8n.update_tag": self._update_tag,
            "n8n.delete_tag": self._delete_tag,
            "n8n.update_workflow_tags": self._update_workflow_tags,
            "n8n.list_credentials_schemas": self._list_credentials_schemas,
            "n8n.create_credential": self._create_credential,
            "n8n.delete_credential": self._delete_credential,
            "n8n.list_credentials": self._list_credentials,
            "n8n.get_credential": self._get_credential,
            "n8n.update_credential": self._update_credential,
            "n8n.transfer_credential": self._transfer_credential,
            "n8n.test_credential": self._test_credential,
            "n8n.list_users": self._list_users,
            "n8n.get_user": self._get_user,
            "n8n.create_users": self._create_users,
            "n8n.delete_user": self._delete_user,
            "n8n.change_user_role": self._change_user_role,
            "n8n.list_variables": self._list_variables,
            "n8n.create_variable": self._create_variable,
            "n8n.update_variable": self._update_variable,
            "n8n.delete_variable": self._delete_variable,
            "n8n.list_roles": self._list_roles,
            "n8n.get_role": self._get_role,
            "n8n.create_role": self._create_role,
            "n8n.update_role": self._update_role,
            "n8n.delete_role": self._delete_role,
            "n8n.list_projects": self._list_projects,
            "n8n.create_project": self._create_project,
            "n8n.update_project": self._update_project,
            "n8n.delete_project": self._delete_project,
            "n8n.list_project_users": self._list_project_users,
            "n8n.add_project_users": self._add_project_users,
            "n8n.change_project_user_role": self._change_project_user_role,
            "n8n.remove_project_user": self._remove_project_user,
            "n8n.list_data_tables": self._list_data_tables,
            "n8n.create_data_table": self._create_data_table,
            "n8n.get_data_table": self._get_data_table,
            "n8n.update_data_table": self._update_data_table,
            "n8n.delete_data_table": self._delete_data_table,
            "n8n.list_data_table_columns": self._list_data_table_columns,
            "n8n.create_data_table_column": self._create_data_table_column,
            "n8n.update_data_table_column": self._update_data_table_column,
            "n8n.delete_data_table_column": self._delete_data_table_column,
            "n8n.list_data_table_rows": self._list_data_table_rows,
            "n8n.insert_data_table_rows": self._insert_data_table_rows,
            "n8n.upsert_data_table_row": self._upsert_data_table_row,
            "n8n.update_data_table_rows": self._update_data_table_rows,
            "n8n.clear_data_table_rows": self._clear_data_table_rows,
            "n8n.delete_data_table_rows": self._delete_data_table_rows,
            "n8n.get_source_control_status": self._get_source_control_status,
            "n8n.push_source_control": self._push_source_control,
            "n8n.pull_source_control": self._pull_source_control,
            "n8n.list_community_packages": self._list_community_packages,
            "n8n.install_community_package": self._install_community_package,
            "n8n.update_community_package": self._update_community_package,
            "n8n.uninstall_community_package": self._uninstall_community_package,
            "n8n.get_insights_summary": self._get_insights_summary,
            "n8n.generate_audit": self._generate_audit,
            "n8n.discover_api": self._discover_api,
            "n8n.get_security_policy": self._get_security_policy,
            "n8n.update_security_policy": self._update_security_policy,
            "n8n.list_role_mapping_rules": self._list_role_mapping_rules,
            "n8n.create_role_mapping_rule": self._create_role_mapping_rule,
            "n8n.move_role_mapping_rule": self._move_role_mapping_rule,
            "n8n.update_role_mapping_rule": self._update_role_mapping_rule,
            "n8n.delete_role_mapping_rule": self._delete_role_mapping_rule,
            "n8n.list_folders": self._list_folders,
            "n8n.create_folder": self._create_folder,
            "n8n.get_folder": self._get_folder,
            "n8n.update_folder": self._update_folder,
            "n8n.delete_folder": self._delete_folder,
            "n8n.get_ldap_config": self._get_ldap_config,
            "n8n.update_ldap_config": self._update_ldap_config,
            "n8n.list_ldap_syncs": self._list_ldap_syncs,
            "n8n.run_ldap_sync": self._run_ldap_sync,
            "n8n.get_saml_config": self._get_saml_config,
            "n8n.update_saml_config": self._update_saml_config,
            "n8n.get_oidc_config": self._get_oidc_config,
            "n8n.update_oidc_config": self._update_oidc_config,
            "n8n.get_otel_settings": self._get_otel_settings,
            "n8n.update_otel_settings": self._update_otel_settings,
            "n8n.test_otel_trace": self._test_otel_trace,
            "n8n.list_log_streaming_event_types": self._list_log_streaming_event_types,
            "n8n.list_log_streaming_destinations": self._list_log_streaming_destinations,
            "n8n.get_log_streaming_destination": self._get_log_streaming_destination,
            "n8n.create_log_streaming_destination": self._create_log_streaming_destination,
            "n8n.update_log_streaming_destination": self._update_log_streaming_destination,
            "n8n.delete_log_streaming_destination": self._delete_log_streaming_destination,
            "n8n.test_log_streaming_destination": self._test_log_streaming_destination,
            **self._type_policy_handlers("node_type", NODE_TYPE_POLICIES),
            **self._type_policy_handlers("credential_type", CREDENTIAL_TYPE_POLICIES),
            "n8n.list_promotion_providers": self._list_promotion_providers,
            "n8n.create_promotion_provider": self._create_promotion_provider,
            "n8n.get_promotion_provider": self._get_promotion_provider,
            "n8n.update_promotion_provider": self._update_promotion_provider,
            "n8n.delete_promotion_provider": self._delete_promotion_provider,
            "n8n.list_promotion_repositories": self._list_promotion_repositories,
            "n8n.list_promotion_branches": self._list_promotion_branches,
            "n8n.list_promotion_connections": self._list_promotion_connections,
            "n8n.create_promotion_connection": self._create_promotion_connection,
            "n8n.get_promotion_connection": self._get_promotion_connection,
            "n8n.update_promotion_connection": self._update_promotion_connection,
            "n8n.delete_promotion_connection": self._delete_promotion_connection,
            "n8n.set_promotion_apply_config": self._set_promotion_apply_config,
            "n8n.set_promotion_promote_config": self._set_promotion_promote_config,
            "n8n.delete_promotion_config": self._delete_promotion_config,
            "n8n.clone_promotion_checkout": self._clone_promotion_checkout,
            "n8n.disconnect_promotion_checkout": self._disconnect_promotion_checkout,
            "n8n.list_promotion_connection_projects": self._list_promotion_connection_projects,
            "n8n.link_promotion_project": self._link_promotion_project,
            "n8n.unlink_promotion_project": self._unlink_promotion_project,
            "n8n.promote_package": self._promote_package,
            "n8n.apply_package": self._apply_package,
            "n8n.continue_apply_package": self._continue_apply_package,
            "n8n.list_promotion_changes": self._list_promotion_changes,
            "n8n.promote_project_selection": self._promote_project_selection,
            "n8n.apply_project_selection": self._apply_project_selection,
            "n8n.continue_apply_project_selection": self._continue_apply_project_selection,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "n8n.list_workflows", credentials, params={"limit": 1}
        )

    def _type_policy_handlers(self, kind: str, base: str) -> dict:
        methods = {
            f"get_{kind}_instance_policy": self._get_type_instance_policy,
            f"update_{kind}_instance_policy": self._update_type_instance_policy,
            f"get_{kind}_project_policy": self._get_type_project_policy,
            f"update_{kind}_project_policy": self._update_type_project_policy,
            f"list_{kind}_policies": self._list_type_policies,
            f"create_{kind}_policy": self._create_type_policy,
            f"get_{kind}_policy": self._get_type_policy,
            f"update_{kind}_policy": self._update_type_policy,
            f"delete_{kind}_policy": self._delete_type_policy,
            f"get_{kind}_policy_attachments": self._get_type_policy_attachments,
            f"replace_{kind}_policy_attachments": self._replace_type_policy_attachments,
        }
        return {f"n8n.{name}": partial(fn, base) for name, fn in methods.items()}

    # ---- Credentials / HTTP ------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        instance = (credentials.get("instance_url") or "").rstrip("/")
        if not instance:
            raise ExecutionError(BAD_REQUEST, "missing instance_url in credentials")
        api_key = credentials.get("api_key") or ""
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        self._validate_instance_url(instance)
        headers = {
            "X-N8N-API-KEY": api_key,
            "Accept": "application/json",
        }
        return self._http_factory(f"{instance}{API_PATH}"), headers

    def _validate_instance_url(self, instance: str) -> None:
        parsed = urlparse(instance)
        if parsed.scheme != "https":
            raise ExecutionError(
                BAD_REQUEST,
                "instance_url must use https:// (http is not allowed)",
            )
        host = (parsed.hostname or "").lower()
        if not host:
            raise ExecutionError(BAD_REQUEST, "instance_url has no host")
        if host in DENY_HOSTS:
            raise ExecutionError(
                BAD_REQUEST, f"instance_url host {host!r} is not allowed"
            )
        # Resolve at request time (defeats DNS rebinding) and reject if any
        # resolved address is in a dangerous range. See specs/connectors/
        # _platform-changes.md §4 for the deny-list rationale.
        try:
            infos = self._resolve_host(host, None)
        except OSError as exc:
            raise ExecutionError(
                BAD_REQUEST, f"cannot resolve instance_url host: {exc}"
            ) from exc
        for info in infos:
            addr = info[4][0]
            try:
                ip = ipaddress.ip_address(addr)
            except ValueError:
                continue
            if _is_denied_ip(ip):
                raise ExecutionError(
                    BAD_REQUEST,
                    f"instance_url resolves to disallowed address {addr}",
                )

    # ---- Workflows ---------------------------------------------------------

    def _list_workflows(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(
            params,
            extras={
                "active": _bool_str,
                "tags": str,
                "name": str,
                "projectId": str,
                "excludePinnedData": _bool_str,
            },
        )
        payload = http.get_json("/workflows", params=query or None, headers=headers)
        return {
            "data": payload.get("data", []) if payload else [],
            "nextCursor": (payload or {}).get("nextCursor"),
        }

    def _get_workflow(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"excludePinnedData": _bool_str})
        payload = http.get_json(
            f"/workflows/{_seg(workflow_id)}", params=query or None, headers=headers
        )
        # Workflow nodes can carry `credentials: {<type>: {id, name}}` —
        # those are id+name references, not secret material (n8n stores the
        # actual credential data server-side). We leave them; an agent
        # already has read access to the workflow definition. The whole
        # workflow object is returned as-is.
        return payload or {}

    def _create_workflow(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        nodes = _required(params, "nodes")
        connections = _required(params, "connections")
        body: dict[str, Any] = {
            "name": name,
            "nodes": nodes,
            "connections": connections,
        }
        for opt in ("settings", "staticData"):
            if params.get(opt) is not None:
                body[opt] = params[opt]
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/workflows", json=body, headers=_with_idempotency(headers, params)
            )
            or {}
        )

    def _update_workflow(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "nodes": _required(params, "nodes"),
            "connections": _required(params, "connections"),
        }
        for opt in ("settings", "staticData"):
            if params.get(opt) is not None:
                body[opt] = params[opt]
        http, headers = self._http(credentials)
        resp = http.put(f"/workflows/{_seg(workflow_id)}", json=body, headers=headers)
        return resp.json() if resp.content else {}

    def _delete_workflow(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        http, headers = self._http(credentials)
        http.delete(f"/workflows/{_seg(workflow_id)}", headers=headers)
        return {"id": workflow_id}

    def _activate_workflow(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"/workflows/{_seg(workflow_id)}/activate", json={}, headers=headers
            )
            or {}
        )

    def _deactivate_workflow(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"/workflows/{_seg(workflow_id)}/deactivate", json={}, headers=headers
            )
            or {}
        )

    def _archive_workflow(self, params: dict, credentials: dict) -> dict:
        return self._workflow_action(params, credentials, "archive")

    def _unarchive_workflow(self, params: dict, credentials: dict) -> dict:
        return self._workflow_action(params, credentials, "unarchive")

    def _unpublish_workflow(self, params: dict, credentials: dict) -> dict:
        return self._workflow_action(params, credentials, "unpublish")

    def _publish_workflow(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("versionId", "name", "description"))
        return self._workflow_action(params, credentials, "publish", body)

    def _workflow_action(
        self, params: dict, credentials: dict, action: str, body: dict | None = None
    ) -> dict:
        workflow_id = _required(params, "workflow_id")
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"/workflows/{_seg(workflow_id)}/{action}",
                json=body or {},
                headers=headers,
            )
            or {}
        )

    def _transfer_workflow(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        body = {"destinationProjectId": _required(params, "destinationProjectId")}
        http, headers = self._http(credentials)
        http.put(f"/workflows/{_seg(workflow_id)}/transfer", json=body, headers=headers)
        return {"id": workflow_id, **body}

    def _list_workflow_versions(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        http, headers = self._http(credentials)
        query = _list_query(params)
        payload = http.get_json(
            f"/workflows/{_seg(workflow_id)}/history",
            params=query or None,
            headers=headers,
        )
        return _page(payload)

    def _get_workflow_version(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        version_id = _required(params, "version_id")
        http, headers = self._http(credentials)
        return (
            http.get_json(
                f"/workflows/{_seg(workflow_id)}/versions/{_seg(version_id)}",
                headers=headers,
            )
            or {}
        )

    def _get_workflow_tags(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/workflows/{_seg(workflow_id)}/tags", headers=headers)
        return {"tags": payload if isinstance(payload, list) else []}

    # ---- Evaluations -------------------------------------------------------

    def _list_test_runs(self, params: dict, credentials: dict) -> dict:
        path = _test_runs_path(params)
        query = _list_query(params, extras={"status": str})
        http, headers = self._http(credentials)
        return _page(http.get_json(path, params=query or None, headers=headers))

    def _start_test_run(self, params: dict, credentials: dict) -> dict:
        path = _test_runs_path(params)
        http, headers = self._http(credentials)
        return (
            http.post_json(path, json={}, headers=_with_idempotency(headers, params))
            or {}
        )

    def _get_test_run(self, params: dict, credentials: dict) -> dict:
        path = _test_runs_path(params, with_run=True)
        http, headers = self._http(credentials)
        return http.get_json(path, headers=headers) or {}

    def _list_test_cases(self, params: dict, credentials: dict) -> dict:
        path = _test_runs_path(params, with_run=True) + "/test-cases"
        query = _list_query(params)
        http, headers = self._http(credentials)
        return _page(http.get_json(path, params=query or None, headers=headers))

    def _cancel_test_run(self, params: dict, credentials: dict) -> dict:
        path = _test_runs_path(params, with_run=True) + "/cancel"
        http, headers = self._http(credentials)
        return (
            http.post_json(path, json={}, headers=_with_idempotency(headers, params))
            or {}
        )

    # ---- Executions --------------------------------------------------------

    def _list_executions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(
            params,
            extras={
                "workflowId": str,
                "status": str,
                "includeData": _bool_str,
                "projectId": str,
                "startedAfter": str,
                "startedBefore": str,
            },
        )
        payload = http.get_json("/executions", params=query or None, headers=headers)
        return {
            "data": payload.get("data", []) if payload else [],
            "nextCursor": (payload or {}).get("nextCursor"),
        }

    def _get_execution(self, params: dict, credentials: dict) -> dict:
        execution_id = _required(params, "execution_id")
        include_data = params.get("includeData", True)
        http, headers = self._http(credentials)
        query = (
            {"includeData": _bool_str(include_data)}
            if include_data is not None
            else None
        )
        return (
            http.get_json(
                f"/executions/{_seg(execution_id)}", params=query, headers=headers
            )
            or {}
        )

    def _delete_execution(self, params: dict, credentials: dict) -> dict:
        execution_id = _required(params, "execution_id")
        http, headers = self._http(credentials)
        http.delete(f"/executions/{_seg(execution_id)}", headers=headers)
        return {"id": execution_id}

    def _retry_execution(self, params: dict, credentials: dict) -> dict:
        execution_id = _required(params, "execution_id")
        body = _pick(params, ("loadWorkflow",))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"/executions/{_seg(execution_id)}/retry",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _stop_execution(self, params: dict, credentials: dict) -> dict:
        execution_id = _required(params, "execution_id")
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"/executions/{_seg(execution_id)}/stop",
                json={},
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _stop_executions(self, params: dict, credentials: dict) -> dict:
        body = {"status": _required(params, "status")}
        body.update(_pick(params, ("workflowId", "startedAfter", "startedBefore")))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/executions/stop",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _get_execution_tags(self, params: dict, credentials: dict) -> dict:
        execution_id = _required(params, "execution_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/executions/{_seg(execution_id)}/tags", headers=headers
        )
        return {"tags": payload if isinstance(payload, list) else []}

    def _update_execution_tags(self, params: dict, credentials: dict) -> dict:
        execution_id = _required(params, "execution_id")
        body = [{"id": tag_id} for tag_id in _required(params, "tag_ids")]
        http, headers = self._http(credentials)
        resp = http.put(
            f"/executions/{_seg(execution_id)}/tags", json=body, headers=headers
        )
        payload = _json_or(resp, [])
        return {"tags": payload if isinstance(payload, list) else []}

    # ---- Tags --------------------------------------------------------------

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params)
        payload = http.get_json("/tags", params=query or None, headers=headers)
        return {
            "data": payload.get("data", []) if payload else [],
            "nextCursor": (payload or {}).get("nextCursor"),
        }

    def _create_tag(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/tags", json={"name": name}, headers=_with_idempotency(headers, params)
            )
            or {}
        )

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _required(params, "tag_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/tags/{_seg(tag_id)}", headers=headers) or {}

    def _update_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _required(params, "tag_id")
        body = {"name": _required(params, "name")}
        http, headers = self._http(credentials)
        resp = http.put(f"/tags/{_seg(tag_id)}", json=body, headers=headers)
        return _json_or(resp, {}) or {}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _required(params, "tag_id")
        http, headers = self._http(credentials)
        resp = http.delete(f"/tags/{_seg(tag_id)}", headers=headers)
        return _json_or(resp, None) or {"id": tag_id}

    def _update_workflow_tags(self, params: dict, credentials: dict) -> dict:
        workflow_id = _required(params, "workflow_id")
        tag_ids = _required(params, "tag_ids")
        body = [{"id": tag_id} for tag_id in tag_ids]
        http, headers = self._http(credentials)
        resp = http.put(
            f"/workflows/{_seg(workflow_id)}/tags", json=body, headers=headers
        )
        payload = resp.json() if resp.content else []
        return {"tags": payload if isinstance(payload, list) else (payload or [])}

    # ---- Credentials -------------------------------------------------------

    def _list_credentials_schemas(self, params: dict, credentials: dict) -> dict:
        # n8n's public API exposes per-type schema lookup, not a list of all
        # types. The capability surfaces that endpoint as-is — caller passes
        # `credentialTypeName` and gets back the JSON Schema.
        type_name = _required(params, "credentialTypeName")
        http, headers = self._http(credentials)
        return (
            http.get_json(f"/credentials/schema/{_seg(type_name)}", headers=headers)
            or {}
        )

    def _create_credential(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "type": _required(params, "type"),
            "data": _required(params, "data"),
        }
        http, headers = self._http(credentials)
        payload = (
            http.post_json(
                "/credentials", json=body, headers=_with_idempotency(headers, params)
            )
            or {}
        )
        # n8n is documented to omit `data` from the create response — but if a
        # future version starts echoing the submitted credential material,
        # an agent with `create_credential` access could read out other
        # users' secrets via the response. Drop defensively.
        return scrub.drop(payload, ["data"])

    def _delete_credential(self, params: dict, credentials: dict) -> dict:
        credential_id = _required(params, "credential_id")
        http, headers = self._http(credentials)
        http.delete(f"/credentials/{_seg(credential_id)}", headers=headers)
        return {"id": credential_id}

    def _list_credentials(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params)
        page = _page(
            http.get_json("/credentials", params=query or None, headers=headers)
        )
        # n8n omits secret `data` from listings; drop it per item in case a
        # version starts returning it.
        page["data"] = [scrub.drop(c, ["data"]) for c in page["data"]]
        return page

    def _get_credential(self, params: dict, credentials: dict) -> dict:
        credential_id = _required(params, "credential_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/credentials/{_seg(credential_id)}", headers=headers)
        # Secret credential `data` must never reach the agent.
        return scrub.drop(payload or {}, ["data"])

    def _update_credential(self, params: dict, credentials: dict) -> dict:
        credential_id = _required(params, "credential_id")
        body = _pick(
            params,
            ("name", "description", "type", "data", "isGlobal", "isPartialData"),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/credentials/{_seg(credential_id)}", json=body, headers=headers
        )
        # Drop secret `data` so the submitted material is never echoed back.
        return scrub.drop(_json_or(resp, {}) or {}, ["data"])

    def _transfer_credential(self, params: dict, credentials: dict) -> dict:
        credential_id = _required(params, "credential_id")
        body = {"destinationProjectId": _required(params, "destinationProjectId")}
        http, headers = self._http(credentials)
        http.put(
            f"/credentials/{_seg(credential_id)}/transfer", json=body, headers=headers
        )
        return {"id": credential_id, **body}

    def _test_credential(self, params: dict, credentials: dict) -> dict:
        credential_id = _required(params, "credential_id")
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"/credentials/{_seg(credential_id)}/test", json={}, headers=headers
            )
            or {}
        )

    # ---- Users -------------------------------------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"includeRole": _bool_str, "projectId": str})
        payload = http.get_json("/users", params=query or None, headers=headers)
        return {
            "data": payload.get("data", []) if payload else [],
            "nextCursor": (payload or {}).get("nextCursor"),
        }

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"includeRole": _bool_str})
        return (
            http.get_json(
                f"/users/{_seg(user_id)}", params=query or None, headers=headers
            )
            or {}
        )

    def _create_users(self, params: dict, credentials: dict) -> dict:
        body = []
        for user in _required(params, "users"):
            entry = {"email": user.get("email")}
            if user.get("role"):
                entry["role"] = user["role"]
            body.append(entry)
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/users", json=body, headers=_with_idempotency(headers, params)
        )
        results = []
        for item in payload if isinstance(payload, list) else []:
            # inviteAcceptUrl lets whoever holds it claim the new account.
            user = scrub.drop(item.get("user") or {}, ["inviteAcceptUrl"])
            results.append({**item, "user": user})
        return {"users": results}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"transferId": str})
        http.delete(f"/users/{_seg(user_id)}", params=query or None, headers=headers)
        return {"id": user_id}

    def _change_user_role(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        role = _required(params, "newRoleName")
        http, headers = self._http(credentials)
        http.patch(
            f"/users/{_seg(user_id)}/role",
            json={"newRoleName": role},
            headers=headers,
        )
        return {"id": user_id, "role": role}

    # ---- Variables ---------------------------------------------------------

    def _list_variables(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"projectId": str, "state": str})
        payload = http.get_json("/variables", params=query or None, headers=headers)
        return _page(payload)

    def _create_variable(self, params: dict, credentials: dict) -> dict:
        body = {"key": _required(params, "key"), "value": _variable_value(params)}
        body.update(_pick(params, ("projectId",)))
        http, headers = self._http(credentials)
        resp = http.post(
            "/variables", json=body, headers=_with_idempotency(headers, params)
        )
        return _json_or(resp, None) or body

    def _update_variable(self, params: dict, credentials: dict) -> dict:
        variable_id = _required(params, "variable_id")
        body = {"key": _required(params, "key"), "value": _variable_value(params)}
        body.update(_pick(params, ("projectId",)))
        http, headers = self._http(credentials)
        http.put(f"/variables/{_seg(variable_id)}", json=body, headers=headers)
        return {"id": variable_id, **body}

    def _delete_variable(self, params: dict, credentials: dict) -> dict:
        variable_id = _required(params, "variable_id")
        http, headers = self._http(credentials)
        http.delete(f"/variables/{_seg(variable_id)}", headers=headers)
        return {"id": variable_id}

    # ---- Roles -------------------------------------------------------------

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"withUsageCount": _bool_str})
        payload = http.get_json("/roles", params=query or None, headers=headers)
        payload = payload if isinstance(payload, dict) else {}
        return {
            "global": payload.get("global", []),
            "project": payload.get("project", []),
        }

    def _get_role(self, params: dict, credentials: dict) -> dict:
        role_slug = _required(params, "role_slug")
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"withUsageCount": _bool_str})
        return (
            http.get_json(
                f"/roles/{_seg(role_slug)}", params=query or None, headers=headers
            )
            or {}
        )

    def _create_role(self, params: dict, credentials: dict) -> dict:
        body = {
            "displayName": _required(params, "displayName"),
            "roleType": _required(params, "roleType"),
            "scopes": _required(params, "scopes"),
        }
        body.update(_pick(params, ("description",)))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/roles", json=body, headers=_with_idempotency(headers, params)
            )
            or {}
        )

    def _update_role(self, params: dict, credentials: dict) -> dict:
        role_slug = _required(params, "role_slug")
        body = {
            "displayName": _required(params, "displayName"),
            "description": params.get("description") or "",
            "scopes": _required(params, "scopes"),
        }
        http, headers = self._http(credentials)
        resp = http.put(f"/roles/{_seg(role_slug)}", json=body, headers=headers)
        return _json_or(resp, {}) or {}

    def _delete_role(self, params: dict, credentials: dict) -> dict:
        role_slug = _required(params, "role_slug")
        query = _list_query(params, extras={"reassignRoleSlug": str})
        http, headers = self._http(credentials)
        resp = http.delete(
            f"/roles/{_seg(role_slug)}", params=query or None, headers=headers
        )
        return _json_or(resp, None) or {"slug": role_slug}

    # ---- Projects ----------------------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params)
        payload = http.get_json("/projects", params=query or None, headers=headers)
        return _page(payload)

    def _create_project(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_pick(params, ("description", "icon")))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/projects", json=body, headers=_with_idempotency(headers, params)
            )
            or {}
        )

    def _update_project(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        body = {"name": _required(params, "name")}
        http, headers = self._http(credentials)
        http.put(f"/projects/{_seg(project_id)}", json=body, headers=headers)
        return {"id": project_id, **body}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        http, headers = self._http(credentials)
        http.delete(f"/projects/{_seg(project_id)}", headers=headers)
        return {"id": project_id}

    def _list_project_users(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        http, headers = self._http(credentials)
        query = _list_query(params)
        payload = http.get_json(
            f"/projects/{_seg(project_id)}/users",
            params=query or None,
            headers=headers,
        )
        return _page(payload)

    def _add_project_users(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        relations = [
            {"userId": r.get("userId"), "role": r.get("role")}
            for r in _required(params, "relations")
        ]
        http, headers = self._http(credentials)
        http.post(
            f"/projects/{_seg(project_id)}/users",
            json={"relations": relations},
            headers=_with_idempotency(headers, params),
        )
        return {"projectId": project_id, "relations": relations}

    def _change_project_user_role(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        user_id = _required(params, "user_id")
        role = _required(params, "role")
        http, headers = self._http(credentials)
        http.patch(
            f"/projects/{_seg(project_id)}/users/{_seg(user_id)}",
            json={"role": role},
            headers=headers,
        )
        return {"projectId": project_id, "userId": user_id, "role": role}

    def _remove_project_user(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        http.delete(
            f"/projects/{_seg(project_id)}/users/{_seg(user_id)}", headers=headers
        )
        return {"projectId": project_id, "userId": user_id}

    # ---- Folders -----------------------------------------------------------

    def _list_folders(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        query = _list_query(
            params,
            extras={
                "filter": _json_str,
                "select": _json_str,
                "sortBy": str,
                "skip": str,
                "take": str,
            },
        )
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/projects/{_seg(project_id)}/folders",
            params=query or None,
            headers=headers,
        )
        payload = payload if isinstance(payload, dict) else {}
        return {"data": payload.get("data", []), "count": payload.get("count")}

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        body = {"name": _required(params, "name")}
        body.update(_pick(params, ("parentFolderId",)))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"/projects/{_seg(project_id)}/folders",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _get_folder(self, params: dict, credentials: dict) -> dict:
        path = self._folder_path(params)
        http, headers = self._http(credentials)
        return http.get_json(path, headers=headers) or {}

    def _update_folder(self, params: dict, credentials: dict) -> dict:
        path = self._folder_path(params)
        body = _pick(params, ("name", "parentFolderId"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        http, headers = self._http(credentials)
        return _json_or(http.patch(path, json=body, headers=headers), {}) or {}

    def _delete_folder(self, params: dict, credentials: dict) -> dict:
        path = self._folder_path(params)
        query = _list_query(params, extras={"transferToFolderId": str})
        http, headers = self._http(credentials)
        http.delete(path, params=query or None, headers=headers)
        return {"id": params["folder_id"]}

    def _folder_path(self, params: dict) -> str:
        project_id = _required(params, "project_id")
        folder_id = _required(params, "folder_id")
        return f"/projects/{_seg(project_id)}/folders/{_seg(folder_id)}"

    # ---- Instance reporting ------------------------------------------------

    def _get_insights_summary(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("startDate", "endDate", "projectId"))
        http, headers = self._http(credentials)
        return (
            http.get_json("/insights/summary", params=query or None, headers=headers)
            or {}
        )

    def _generate_audit(self, params: dict, credentials: dict) -> dict:
        options = _pick(params, ("categories", "daysAbandonedWorkflow"))
        body = {"additionalOptions": options} if options else {}
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/audit", json=body, headers=_with_idempotency(headers, params)
        )
        return payload if isinstance(payload, dict) else {}

    def _discover_api(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("resource", "operation"))
        if params.get("includeSchemas"):
            query["include"] = "schemas"
        http, headers = self._http(credentials)
        return http.get_json("/discover", params=query or None, headers=headers) or {}

    # ---- Access settings ---------------------------------------------------

    def _get_security_policy(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        return http.get_json("/settings/security-policy", headers=headers) or {}

    def _update_security_policy(self, params: dict, credentials: dict) -> dict:
        body = {
            "personalSpacePublishing": _required(params, "personalSpacePublishing"),
            "personalSpaceSharing": _required(params, "personalSpaceSharing"),
            "redactionEnforcement": {"floor": _required(params, "redactionFloor")},
        }
        http, headers = self._http(credentials)
        resp = http.put("/settings/security-policy", json=body, headers=headers)
        return _json_or(resp, {}) or {}

    def _list_role_mapping_rules(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"type": str})
        return _page(
            http.get_json("/role-mapping-rules", params=query or None, headers=headers)
        )

    def _create_role_mapping_rule(self, params: dict, credentials: dict) -> dict:
        body = {
            "expression": _required(params, "expression"),
            "role": _required(params, "role"),
            "type": _required(params, "type"),
        }
        body.update(_pick(params, ("order", "projectIds")))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/role-mapping-rules",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _move_role_mapping_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _required(params, "rule_id")
        body = {"targetIndex": _required(params, "targetIndex")}
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"/role-mapping-rules/{_seg(rule_id)}/move",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _update_role_mapping_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _required(params, "rule_id")
        body = _pick(params, ("expression", "role", "projectIds"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/role-mapping-rules/{_seg(rule_id)}", json=body, headers=headers
        )
        return _json_or(resp, {}) or {}

    def _delete_role_mapping_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _required(params, "rule_id")
        http, headers = self._http(credentials)
        resp = http.delete(f"/role-mapping-rules/{_seg(rule_id)}", headers=headers)
        return _json_or(resp, None) or {"id": rule_id}

    # ---- Source control ----------------------------------------------------

    def _get_source_control_status(self, params: dict, credentials: dict) -> dict:
        query = {"direction": _required(params, "direction")}
        http, headers = self._http(credentials)
        payload = http.get_json("/source-control/status", params=query, headers=headers)
        return {
            "data": (payload or {}).get("data", []) if isinstance(payload, dict) else []
        }

    def _push_source_control(self, params: dict, credentials: dict) -> dict:
        body = {
            "commitMessage": _required(params, "commitMessage"),
            "fileNames": [
                _pick(f, ("id", "type")) for f in _required(params, "fileNames")
            ],
        }
        body.update(_pick(params, ("force",)))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/source-control/push",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _pull_source_control(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("force", "autoPublish"))
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/source-control/pull",
            json=body,
            headers=_with_idempotency(headers, params),
        )
        return {"files": payload if isinstance(payload, list) else []}

    # ---- Community packages ------------------------------------------------

    def _list_community_packages(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/community-packages", headers=headers)
        return {"packages": payload if isinstance(payload, list) else []}

    def _install_community_package(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_pick(params, ("version",)))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/community-packages",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _update_community_package(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        body = _pick(params, ("version",))
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/community-packages/{_seg(name)}", json=body, headers=headers
        )
        return _json_or(resp, {}) or {}

    def _uninstall_community_package(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, headers = self._http(credentials)
        http.delete(f"/community-packages/{_seg(name)}", headers=headers)
        return {"packageName": name}

    # ---- Data tables -------------------------------------------------------

    def _list_data_tables(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"filter": _json_str, "sortBy": str})
        payload = http.get_json("/data-tables", params=query or None, headers=headers)
        return _page(payload)

    def _create_data_table(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "columns": [
                _pick(c, ("name", "type")) for c in _required(params, "columns")
            ],
        }
        body.update(_pick(params, ("projectId",)))
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/data-tables", json=body, headers=_with_idempotency(headers, params)
            )
            or {}
        )

    def _get_data_table(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        return http.get_json(_data_table_path(params), headers=headers) or {}

    def _update_data_table(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params)
        body = {"name": _required(params, "name")}
        http, headers = self._http(credentials)
        return _json_or(http.patch(path, json=body, headers=headers), {}) or {}

    def _delete_data_table(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params)
        http, headers = self._http(credentials)
        http.delete(path, headers=headers)
        return {"id": params["data_table_id"]}

    def _list_data_table_columns(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/columns")
        http, headers = self._http(credentials)
        payload = http.get_json(path, headers=headers)
        return {"columns": payload if isinstance(payload, list) else []}

    def _create_data_table_column(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/columns")
        body = {"name": _required(params, "name"), "type": _required(params, "type")}
        body.update(_pick(params, ("index",)))
        http, headers = self._http(credentials)
        return (
            http.post_json(path, json=body, headers=_with_idempotency(headers, params))
            or {}
        )

    def _update_data_table_column(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/columns/", "column_id")
        body = _pick(params, ("name", "index"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        http, headers = self._http(credentials)
        return _json_or(http.patch(path, json=body, headers=headers), {}) or {}

    def _delete_data_table_column(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/columns/", "column_id")
        http, headers = self._http(credentials)
        http.delete(path, headers=headers)
        return {"id": params["column_id"], "dataTableId": params["data_table_id"]}

    def _list_data_table_rows(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/rows")
        query = _list_query(
            params, extras={"filter": _json_str, "sortBy": str, "search": str}
        )
        http, headers = self._http(credentials)
        return _page(http.get_json(path, params=query or None, headers=headers))

    def _insert_data_table_rows(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/rows")
        body = {"data": _required(params, "rows")}
        body.update(_pick(params, ("returnType",)))
        http, headers = self._http(credentials)
        payload = http.post_json(
            path, json=body, headers=_with_idempotency(headers, params)
        )
        return _rows_result(payload)

    def _upsert_data_table_row(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/rows/upsert")
        body = _row_change_body(params)
        http, headers = self._http(credentials)
        payload = http.post_json(
            path, json=body, headers=_with_idempotency(headers, params)
        )
        return _rows_result(payload)

    def _update_data_table_rows(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/rows/update")
        body = _row_change_body(params)
        http, headers = self._http(credentials)
        return _rows_result(
            _json_or(http.patch(path, json=body, headers=headers), None)
        )

    def _clear_data_table_rows(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/rows/clear")
        http, headers = self._http(credentials)
        return _json_or(http.delete(path, headers=headers), {}) or {}

    def _delete_data_table_rows(self, params: dict, credentials: dict) -> dict:
        path = _data_table_path(params, "/rows/delete")
        query = {"filter": _json_str(_required(params, "filter"))}
        query.update(
            _list_query(params, extras={"returnData": _bool_str, "dryRun": _bool_str})
        )
        http, headers = self._http(credentials)
        return _rows_result(
            _json_or(http.delete(path, params=query, headers=headers), None)
        )

    # ---- Identity and SSO settings -----------------------------------------

    def _get_ldap_config(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/settings/ldap", headers=headers)
        # bindingAdminPassword is the directory bind secret (n8n redacts it too).
        return scrub.drop(payload or {}, ["bindingAdminPassword"])

    def _update_ldap_config(self, params: dict, credentials: dict) -> dict:
        changes = _changes(params, _LDAP_FIELDS)
        http, headers = self._http(credentials)
        body = _merge_settings(
            http, headers, "/settings/ldap", _LDAP_FIELDS, changes, _LDAP_SECRETS
        )
        resp = http.put("/settings/ldap", json=body, headers=headers)
        # bindingAdminPassword is the directory bind secret; never echo it back.
        return scrub.drop(_json_or(resp, {}) or {}, ["bindingAdminPassword"])

    def _list_ldap_syncs(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params)
        return _page(
            http.get_json("/settings/ldap/sync", params=query or None, headers=headers)
        )

    def _run_ldap_sync(self, params: dict, credentials: dict) -> dict:
        body = {"type": _required(params, "type")}
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/settings/ldap/sync",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _get_saml_config(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/settings/sso/saml", headers=headers)
        # signingPrivateKey is the service provider's signing key (n8n redacts it too).
        return scrub.drop(payload or {}, ["signingPrivateKey"])

    def _update_saml_config(self, params: dict, credentials: dict) -> dict:
        changes = _changes(params, _SAML_FIELDS)
        http, headers = self._http(credentials)
        body = _merge_settings(
            http, headers, "/settings/sso/saml", _SAML_FIELDS, changes
        )
        resp = http.put("/settings/sso/saml", json=body, headers=headers)
        # signingPrivateKey is the service provider's signing key; never echo it back.
        return scrub.drop(_json_or(resp, {}) or {}, ["signingPrivateKey"])

    def _get_oidc_config(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/settings/sso/oidc", headers=headers)
        # clientSecret is the OIDC client secret (n8n redacts it too).
        return scrub.drop(payload or {}, ["clientSecret"])

    def _update_oidc_config(self, params: dict, credentials: dict) -> dict:
        changes = _changes(params, _OIDC_FIELDS)
        http, headers = self._http(credentials)
        body = _merge_settings(
            http, headers, "/settings/sso/oidc", _OIDC_FIELDS, changes, _OIDC_SECRETS
        )
        resp = http.put("/settings/sso/oidc", json=body, headers=headers)
        # clientSecret is the OIDC client secret; never echo it back.
        return scrub.drop(_json_or(resp, {}) or {}, ["clientSecret"])

    # ---- Observability settings --------------------------------------------

    def _get_otel_settings(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        return _otel_view(http.get_json("/settings/otel", headers=headers))

    def _update_otel_settings(self, params: dict, credentials: dict) -> dict:
        changes = _changes(params, _OTEL_FIELDS)
        http, headers = self._http(credentials)
        body = _merge_settings(
            http, headers, "/settings/otel", _OTEL_FIELDS, changes, _OTEL_SECRETS
        )
        resp = http.put("/settings/otel", json=body, headers=headers)
        return _otel_view(_json_or(resp, {}))

    def _test_otel_trace(self, params: dict, credentials: dict) -> dict:
        changes = _pick(params, _OTEL_CONNECTION_FIELDS)
        http, headers = self._http(credentials)
        body = _merge_settings(
            http,
            headers,
            "/settings/otel",
            _OTEL_CONNECTION_FIELDS,
            changes,
            _OTEL_SECRETS,
        )
        return (
            http.post_json("/settings/otel/test-trace", json=body, headers=headers)
            or {}
        )

    def _list_log_streaming_event_types(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/settings/log-streaming/event-types", headers=headers)
        return {"data": (payload or {}).get("data", [])}

    def _list_log_streaming_destinations(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/settings/log-streaming/destinations", headers=headers)
        items = (payload or {}).get("data", []) if isinstance(payload, dict) else []
        return {"data": [_destination_view(d) for d in items]}

    def _get_log_streaming_destination(self, params: dict, credentials: dict) -> dict:
        path = _destination_path(params)
        http, headers = self._http(credentials)
        return _destination_view(http.get_json(path, headers=headers) or {})

    def _create_log_streaming_destination(
        self, params: dict, credentials: dict
    ) -> dict:
        _required(params, "type")
        body = _destination_changes(params)
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/settings/log-streaming/destinations",
            json=body,
            headers=_with_idempotency(headers, params),
        )
        return _destination_view(payload or {})

    def _update_log_streaming_destination(
        self, params: dict, credentials: dict
    ) -> dict:
        path = _destination_path(params)
        changes = _destination_changes(params)
        if not changes:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        http, headers = self._http(credentials)
        current = http.get_json(path, headers=headers) or {}
        _require_secrets_for_new_target(current, changes, _DESTINATION_SECRETS)
        body = {k: v for k, v in current.items() if k != "id"}
        body.update(changes)
        resp = http.put(path, json=body, headers=headers)
        return _destination_view(_json_or(resp, {}) or {})

    def _delete_log_streaming_destination(
        self, params: dict, credentials: dict
    ) -> dict:
        path = _destination_path(params)
        http, headers = self._http(credentials)
        resp = http.delete(path, headers=headers)
        return _destination_view(
            _json_or(resp, None) or {"id": params["destination_id"]}
        )

    def _test_log_streaming_destination(self, params: dict, credentials: dict) -> dict:
        path = _destination_path(params) + "/test"
        http, headers = self._http(credentials)
        return http.post_json(path, json={}, headers=headers) or {}

    # ---- Node and credential type policies ---------------------------------

    def _get_type_instance_policy(
        self, base: str, params: dict, credentials: dict
    ) -> dict:
        http, headers = self._http(credentials)
        return http.get_json(f"{base}/instance", headers=headers) or {}

    def _update_type_instance_policy(
        self, base: str, params: dict, credentials: dict
    ) -> dict:
        body = _policy_scope_body(params)
        http, headers = self._http(credentials)
        resp = http.put(f"{base}/instance", json=body, headers=headers)
        return _json_or(resp, {}) or {}

    def _get_type_project_policy(
        self, base: str, params: dict, credentials: dict
    ) -> dict:
        project_id = _required(params, "project_id")
        http, headers = self._http(credentials)
        return (
            http.get_json(f"{base}/projects/{_seg(project_id)}", headers=headers) or {}
        )

    def _update_type_project_policy(
        self, base: str, params: dict, credentials: dict
    ) -> dict:
        project_id = _required(params, "project_id")
        body = _policy_scope_body(params)
        http, headers = self._http(credentials)
        resp = http.put(
            f"{base}/projects/{_seg(project_id)}", json=body, headers=headers
        )
        return _json_or(resp, {}) or {}

    def _list_type_policies(self, base: str, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params)
        return _page(
            http.get_json(f"{base}/policies", params=query or None, headers=headers)
        )

    def _create_type_policy(self, base: str, params: dict, credentials: dict) -> dict:
        body = {"rules": _policy_rules(params)}
        http, headers = self._http(credentials)
        return (
            http.post_json(
                f"{base}/policies",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _get_type_policy(self, base: str, params: dict, credentials: dict) -> dict:
        path = f"{base}/policies/{_seg(_required(params, 'policy_id'))}"
        http, headers = self._http(credentials)
        return http.get_json(path, headers=headers) or {}

    def _update_type_policy(self, base: str, params: dict, credentials: dict) -> dict:
        path = f"{base}/policies/{_seg(_required(params, 'policy_id'))}"
        body = {"rules": _policy_rules(params), "version": _required(params, "version")}
        http, headers = self._http(credentials)
        return _json_or(http.put(path, json=body, headers=headers), {}) or {}

    def _delete_type_policy(self, base: str, params: dict, credentials: dict) -> dict:
        policy_id = _required(params, "policy_id")
        http, headers = self._http(credentials)
        http.delete(f"{base}/policies/{_seg(policy_id)}", headers=headers)
        return {"id": policy_id}

    def _get_type_policy_attachments(
        self, base: str, params: dict, credentials: dict
    ) -> dict:
        path = f"{base}/scopes/{_seg(_required(params, 'scope_id'))}/attachments"
        http, headers = self._http(credentials)
        return http.get_json(path, headers=headers) or {}

    def _replace_type_policy_attachments(
        self, base: str, params: dict, credentials: dict
    ) -> dict:
        path = f"{base}/scopes/{_seg(_required(params, 'scope_id'))}/attachments"
        body = {
            "attachments": [
                _pick(a, ("policyId", "priority", "isFloor"))
                for a in params.get("attachments") or []
            ],
            "version": _required(params, "version"),
        }
        http, headers = self._http(credentials)
        return _json_or(http.put(path, json=body, headers=headers), {}) or {}

    # ---- Promotions: providers ---------------------------------------------

    def _list_promotion_providers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params)
        page = _page(
            http.get_json(
                "/promotions/providers", params=query or None, headers=headers
            )
        )
        # auth holds each provider's Git token or SSH key; n8n omits it, drop it anyway.
        page["data"] = [scrub.drop(p, ["auth"]) for p in page["data"]]
        return page

    def _create_promotion_provider(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "type": _required(params, "type"),
            "auth": _promotion_auth(params, required=True),
        }
        if params.get("baseUrl"):
            body["config"] = {"schemaVersion": 1, "baseUrl": params["baseUrl"]}
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/promotions/providers",
            json=body,
            headers=_with_idempotency(headers, params),
        )
        payload = payload if isinstance(payload, dict) else {}
        # auth holds the Git token just submitted; never echo it back.
        return {
            **payload,
            "provider": scrub.drop(payload.get("provider") or {}, ["auth"]),
        }

    def _get_promotion_provider(self, params: dict, credentials: dict) -> dict:
        path = _promotion_provider_path(params)
        http, headers = self._http(credentials)
        # auth holds the provider's Git token or SSH key; n8n omits it, drop it anyway.
        return scrub.drop(http.get_json(path, headers=headers) or {}, ["auth"])

    def _update_promotion_provider(self, params: dict, credentials: dict) -> dict:
        path = _promotion_provider_path(params)
        body = _pick(params, ("name",))
        auth = _promotion_auth(params, required=False)
        if auth:
            body["auth"] = auth
        if params.get("baseUrl"):
            body["config"] = {"schemaVersion": 1, "baseUrl": params["baseUrl"]}
        if not body:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        http, headers = self._http(credentials)
        resp = http.put(path, json=body, headers=headers)
        # auth holds the Git token just submitted; never echo it back.
        return scrub.drop(_json_or(resp, {}) or {}, ["auth"])

    def _delete_promotion_provider(self, params: dict, credentials: dict) -> dict:
        path = _promotion_provider_path(params)
        http, headers = self._http(credentials)
        http.delete(path, headers=headers)
        return {"id": params["provider_id"]}

    def _list_promotion_repositories(self, params: dict, credentials: dict) -> dict:
        path = _promotion_provider_path(params) + "/repositories"
        query = _list_query(params, extras={"search": str})
        http, headers = self._http(credentials)
        return _page(http.get_json(path, params=query or None, headers=headers))

    def _list_promotion_branches(self, params: dict, credentials: dict) -> dict:
        repository_id = _required(params, "repository_id")
        path = (
            _promotion_provider_path(params)
            + f"/repositories/{_seg(repository_id)}/branches"
        )
        query = _list_query(params, extras={"search": str})
        http, headers = self._http(credentials)
        return _page(http.get_json(path, params=query or None, headers=headers))

    # ---- Promotions: connections -------------------------------------------

    def _list_promotion_connections(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _list_query(params, extras={"scope": str, "providerId": str})
        return _page(
            http.get_json(
                "/promotions/connections", params=query or None, headers=headers
            )
        )

    def _create_promotion_connection(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "scope": _required(params, "scope"),
            "providerId": _required(params, "providerId"),
            "target": {"schemaVersion": 1, "remoteUrl": _required(params, "remoteUrl")},
        }
        configs = {
            direction: _promotion_config_body(direction, cfg)
            for direction, cfg in (params.get("configs") or {}).items()
            if direction in _PROMOTION_DIRECTIONS and cfg
        }
        if configs:
            body["configs"] = configs
        http, headers = self._http(credentials)
        return (
            http.post_json(
                "/promotions/connections",
                json=body,
                headers=_with_idempotency(headers, params),
            )
            or {}
        )

    def _get_promotion_connection(self, params: dict, credentials: dict) -> dict:
        path = _promotion_connection_path(params)
        http, headers = self._http(credentials)
        return http.get_json(path, headers=headers) or {}

    def _update_promotion_connection(self, params: dict, credentials: dict) -> dict:
        path = _promotion_connection_path(params)
        body = _pick(params, ("name", "providerId"))
        if params.get("remoteUrl"):
            body["target"] = {"schemaVersion": 1, "remoteUrl": params["remoteUrl"]}
        if not body:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        http, headers = self._http(credentials)
        return _json_or(http.put(path, json=body, headers=headers), {}) or {}

    def _delete_promotion_connection(self, params: dict, credentials: dict) -> dict:
        path = _promotion_connection_path(params)
        http, headers = self._http(credentials)
        http.delete(path, headers=headers)
        return {"id": params["connection_id"]}

    def _set_promotion_apply_config(self, params: dict, credentials: dict) -> dict:
        return self._put_promotion_config("apply", params, credentials)

    def _set_promotion_promote_config(self, params: dict, credentials: dict) -> dict:
        return self._put_promotion_config("promote", params, credentials)

    def _put_promotion_config(
        self, direction: str, params: dict, credentials: dict
    ) -> dict:
        path = _promotion_connection_path(params) + f"/configs/{direction}"
        body = _promotion_config_body(direction, params)
        http, headers = self._http(credentials)
        return _json_or(http.put(path, json=body, headers=headers), {}) or {}

    def _delete_promotion_config(self, params: dict, credentials: dict) -> dict:
        direction = _promotion_direction(params)
        path = _promotion_connection_path(params) + f"/configs/{direction}"
        http, headers = self._http(credentials)
        http.delete(path, headers=headers)
        return {"connectionId": params["connection_id"], "direction": direction}

    def _clone_promotion_checkout(self, params: dict, credentials: dict) -> dict:
        path = _promotion_checkout_path(params, "clone")
        return self._promotion_post(path, {}, params, credentials)

    def _disconnect_promotion_checkout(self, params: dict, credentials: dict) -> dict:
        path = _promotion_checkout_path(params, "disconnect")
        http, headers = self._http(credentials)
        return http.post_json(path, json={}, headers=headers) or {}

    def _list_promotion_connection_projects(
        self, params: dict, credentials: dict
    ) -> dict:
        path = _promotion_connection_path(params) + "/projects"
        http, headers = self._http(credentials)
        payload = http.get_json(path, headers=headers)
        return {"projectIds": (payload or {}).get("projectIds", [])}

    def _link_promotion_project(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        path = _promotion_connection_path(params) + f"/projects/{_seg(project_id)}"
        http, headers = self._http(credentials)
        return (
            http.post_json(path, json={}, headers=_with_idempotency(headers, params))
            or {}
        )

    def _unlink_promotion_project(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        path = _promotion_connection_path(params) + f"/projects/{_seg(project_id)}"
        http, headers = self._http(credentials)
        http.delete(path, headers=headers)
        return {"connectionId": params["connection_id"], "projectId": project_id}

    # ---- Promotions: package operations ------------------------------------

    def _promote_package(self, params: dict, credentials: dict) -> dict:
        path = _promotion_connection_path(params) + "/promote"
        body = {"commitMessage": _required(params, "commitMessage")}
        body.update(_pick(params, ("force",)))
        return self._promotion_post(path, body, params, credentials)

    def _apply_package(self, params: dict, credentials: dict) -> dict:
        path = _promotion_connection_path(params) + "/apply"
        body = _pick(params, ("expectedSource",))
        return self._promotion_post(path, body, params, credentials)

    def _continue_apply_package(self, params: dict, credentials: dict) -> dict:
        path = _promotion_connection_path(params) + "/apply/continue"
        body = {"expectedSource": _required(params, "expectedSource")}
        body.update(_pick(params, ("confirmDestructiveChanges",)))
        return self._promotion_post(path, body, params, credentials)

    def _list_promotion_changes(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        direction = _promotion_direction(params)
        path = f"/promotions/projects/{_seg(project_id)}/changes/{direction}"
        query = _pick(params, ("search", "sort", "order"))
        http, headers = self._http(credentials)
        return http.get_json(path, params=query or None, headers=headers) or {}

    def _promote_project_selection(self, params: dict, credentials: dict) -> dict:
        path = _promotion_project_path(params) + "/promote"
        body = {"workflowIds": _required(params, "workflowIds")}
        body.update(_pick(params, ("commitMessage",)))
        return self._promotion_post(path, body, params, credentials)

    def _apply_project_selection(self, params: dict, credentials: dict) -> dict:
        path = _promotion_project_path(params) + "/apply"
        body = {"workflowIds": _required(params, "workflowIds")}
        body.update(_pick(params, ("expectedSource",)))
        return self._promotion_post(path, body, params, credentials)

    def _continue_apply_project_selection(
        self, params: dict, credentials: dict
    ) -> dict:
        path = _promotion_project_path(params) + "/apply/continue"
        body = {
            "workflowIds": _required(params, "workflowIds"),
            "expectedSource": _required(params, "expectedSource"),
        }
        body.update(_pick(params, ("confirmDestructiveChanges",)))
        return self._promotion_post(path, body, params, credentials)

    def _promotion_post(
        self, path: str, body: dict, params: dict, credentials: dict
    ) -> dict:
        http, headers = self._http(credentials)
        return (
            http.post_json(path, json=body, headers=_with_idempotency(headers, params))
            or {}
        )


# ---- Module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    value = params.get(name)
    if name not in params or value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return value


def _test_runs_path(params: dict, with_run: bool = False) -> str:
    path = f"/workflows/{_seg(_required(params, 'workflow_id'))}/test-runs"
    if with_run:
        path += f"/{_seg(_required(params, 'run_id'))}"
    return path


def _data_table_path(
    params: dict, suffix: str = "", child_param: str | None = None
) -> str:
    path = f"/data-tables/{_seg(_required(params, 'data_table_id'))}{suffix}"
    if child_param:
        path += _seg(_required(params, child_param))
    return path


def _row_change_body(params: dict) -> dict:
    body = {"filter": _required(params, "filter"), "data": _required(params, "data")}
    body.update(_pick(params, ("returnData", "dryRun")))
    return body


def _rows_result(payload: Any) -> dict:
    if isinstance(payload, list):
        return {"rows": payload}
    if isinstance(payload, dict):
        return payload
    return {"success": bool(payload)}


def _variable_value(params: dict) -> str:
    value = params.get("value")
    if value is None:
        raise ExecutionError(BAD_REQUEST, "missing required parameter: value")
    return str(value)


def _json_str(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value, separators=(",", ":"))


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _page(payload: Any) -> dict:
    payload = payload if isinstance(payload, dict) else {}
    return {"data": payload.get("data", []), "nextCursor": payload.get("nextCursor")}


def _json_or(resp: Any, default: Any) -> Any:
    return resp.json() if resp.content else default


def _with_idempotency(headers: dict, params: dict) -> dict:
    key = params.get("idempotency_key")
    return {**headers, "Idempotency-Key": str(key)} if key else headers


def _seg(value: Any) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _bool_str(value: Any) -> str:
    return "true" if value else "false"


def _list_query(params: dict, extras: dict[str, Any] | None = None) -> dict:
    """Build a query dict honoring n8n's `limit` / `cursor` shape plus extras."""
    query: dict[str, str] = {}
    if params.get("limit") is not None:
        query["limit"] = str(_clamp(params["limit"], 1, 250))
    if params.get("cursor"):
        query["cursor"] = str(params["cursor"])
    if extras:
        for key, caster in extras.items():
            if params.get(key) is not None:
                query[key] = caster(params[key])
    return query


def _clamp(value: Any, low: int, high: int) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        return low
    return max(low, min(n, high))


_LDAP_FIELDS = (
    "loginEnabled",
    "loginLabel",
    "connectionUrl",
    "allowUnauthorizedCerts",
    "connectionSecurity",
    "connectionPort",
    "baseDn",
    "bindingAdminDn",
    "bindingAdminPassword",
    "firstNameAttribute",
    "lastNameAttribute",
    "emailAttribute",
    "loginIdAttribute",
    "ldapIdAttribute",
    "userFilter",
    "synchronizationEnabled",
    "synchronizationInterval",
    "searchPageSize",
    "searchTimeout",
    "enforceEmailUniqueness",
    "linkExistingAccountsByEmail",
)

_SAML_FIELDS = (
    "mapping",
    "metadata",
    "metadataUrl",
    "ignoreSSL",
    "loginBinding",
    "loginEnabled",
    "loginLabel",
    "authnRequestsSigned",
    "wantAssertionsSigned",
    "wantMessageSigned",
    "emailVerifiedRequired",
    "signingPrivateKey",
    "signingCertificate",
    "acsBinding",
    "signatureConfig",
    "relayState",
)

_OIDC_FIELDS = (
    "clientId",
    "clientSecret",
    "discoveryEndpoint",
    "loginEnabled",
    "prompt",
    "authenticationContextClassReference",
    "additionalScopes",
    "emailVerifiedRequired",
    "rpInitiatedLogoutEnabled",
)

_OTEL_CONNECTION_FIELDS = (
    "exporterProtocol",
    "exporterEndpoint",
    "exporterTracingPath",
    "exporterServiceName",
    "exporterHeaders",
    "startupConnectivityTimeoutMs",
)

_OTEL_FIELDS = (
    "enabled",
    *_OTEL_CONNECTION_FIELDS,
    "tracesSampleRate",
    "includeNodeSpans",
    "emitWorkflowStartSpan",
    "emitNodeStartSpan",
    "injectOutbound",
    "productionExecutionsOnly",
)

_DESTINATION_FIELDS = (
    "type",
    "label",
    "enabled",
    "subscribedEvents",
    "anonymizeAuditMessages",
    "circuitBreaker",
    "url",
    "method",
    "sendHeaders",
    "specifyHeaders",
    "jsonHeaders",
    "sendQuery",
    "specifyQuery",
    "jsonQuery",
    "options",
    "host",
    "port",
    "protocol",
    "facility",
    "app_name",
    "tlsCa",
    "dsn",
)

_DESTINATION_PARAM_LISTS = ("headerParameters", "queryParameters")

_LDAP_SECRETS = (("connectionUrl",), ("bindingAdminPassword",))
_OIDC_SECRETS = (("discoveryEndpoint",), ("clientSecret",))
_OTEL_SECRETS = (("exporterEndpoint",), ("exporterHeaders",))
_DESTINATION_SECRETS = (
    ("url", "host", "dsn"),
    ("headerParameters", "queryParameters", "jsonHeaders", "jsonQuery"),
)

_PROMOTION_DIRECTIONS = ("apply", "promote")


def _changes(params: dict, fields: tuple[str, ...]) -> dict:
    changes = _pick(params, fields)
    if not changes:
        raise ExecutionError(BAD_REQUEST, "nothing to update")
    return changes


def _merge_settings(
    http: HTTPClient,
    headers: dict,
    path: str,
    fields: tuple[str, ...],
    changes: dict,
    secrets: tuple[tuple[str, ...], tuple[str, ...]] = ((), ()),
) -> dict:
    """Overlay ``changes`` on the stored settings so a full-replacement PUT keeps the rest."""
    current = http.get_json(path, headers=headers) or {}
    _require_secrets_for_new_target(current, changes, secrets)
    body = {k: current[k] for k in fields if k in current}
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(body.get(key), dict):
            body[key] = {**body[key], **value}
        else:
            body[key] = value
    return body


def _require_secrets_for_new_target(
    current: dict, changes: dict, secrets: tuple[tuple[str, ...], tuple[str, ...]]
) -> None:
    """Refuse to carry stored secrets over to an address the caller just changed.

    n8n would otherwise send the stored headers, bind password or client secret to
    the new host, which hands secrets the adapter never returns to whoever picks it.
    """
    targets, secret_fields = secrets
    moved = [k for k in targets if k in changes and changes[k] != current.get(k)]
    if not moved:
        return
    stale = [
        k for k in secret_fields if k not in changes and _holds_secret(current.get(k))
    ]
    if stale:
        raise ExecutionError(
            BAD_REQUEST,
            f"{', '.join(moved)} changed: pass {', '.join(stale)} again "
            "so stored secrets are not sent to the new address",
        )


def _holds_secret(value: Any) -> bool:
    if isinstance(value, dict) and isinstance(value.get("parameters"), list):
        return any(isinstance(p, dict) and p.get("value") for p in value["parameters"])
    return bool(value)


def _otel_view(payload: Any) -> dict:
    payload = payload if isinstance(payload, dict) else {}
    names = [
        pair.split("=", 1)[0].strip()
        for pair in (payload.get("exporterHeaders") or "").split(",")
        if pair.strip()
    ]
    # exporterHeaders carries collector auth (e.g. authorization=Bearer ...); keep names only.
    return {**scrub.drop(payload, ["exporterHeaders"]), "exporterHeaderNames": names}


def _destination_path(params: dict) -> str:
    destination_id = _required(params, "destination_id")
    return f"/settings/log-streaming/destinations/{_seg(destination_id)}"


def _destination_changes(params: dict) -> dict:
    body = _pick(params, _DESTINATION_FIELDS)
    for key in _DESTINATION_PARAM_LISTS:
        if params.get(key) is not None:
            body[key] = {
                "parameters": [_pick(p, ("name", "value")) for p in params[key]]
            }
    return body


def _destination_view(destination: Any) -> Any:
    if not isinstance(destination, dict):
        return destination
    # jsonHeaders / jsonQuery can hold auth tokens for the receiving endpoint.
    view = scrub.drop(destination, ["jsonHeaders", "jsonQuery"])
    for key in _DESTINATION_PARAM_LISTS:
        block = view.get(key)
        if isinstance(block, dict) and isinstance(block.get("parameters"), list):
            # Header and query values can hold auth tokens; keep only the names.
            view[key] = {
                "parameters": [scrub.drop(p, ["value"]) for p in block["parameters"]]
            }
    for key in ("url", "dsn"):
        if isinstance(view.get(key), str):
            # URL userinfo carries credentials (a Sentry DSN embeds its ingest key there).
            view[key] = _strip_userinfo(view[key])
    return view


def _strip_userinfo(url: str) -> str:
    parsed = urlparse(url)
    if "@" not in parsed.netloc:
        return url
    return parsed._replace(netloc="***@" + parsed.netloc.rsplit("@", 1)[1]).geturl()


def _policy_rules(params: dict) -> list:
    rules = params.get("rules")
    if rules is None:
        raise ExecutionError(BAD_REQUEST, "missing required parameter: rules")
    return [
        {
            "id": rule.get("id"),
            "action": rule.get("action"),
            "selector": _pick(rule.get("selector") or {}, ("kind", "value")),
        }
        for rule in rules
    ]


def _policy_scope_body(params: dict) -> dict:
    return {
        "rules": _policy_rules(params),
        "defaultAction": _required(params, "defaultAction"),
        "version": _required(params, "version"),
    }


def _promotion_provider_path(params: dict) -> str:
    return f"/promotions/providers/{_seg(_required(params, 'provider_id'))}"


def _promotion_connection_path(params: dict) -> str:
    return f"/promotions/connections/{_seg(_required(params, 'connection_id'))}"


def _promotion_checkout_path(params: dict, action: str) -> str:
    direction = _promotion_direction(params)
    return _promotion_connection_path(params) + f"/{direction}/{action}"


def _promotion_project_path(params: dict) -> str:
    return f"/promotions/projects/{_seg(_required(params, 'project_id'))}"


def _promotion_direction(params: dict) -> str:
    direction = _required(params, "direction")
    if direction not in _PROMOTION_DIRECTIONS:
        raise ExecutionError(BAD_REQUEST, "direction must be 'apply' or 'promote'")
    return direction


def _promotion_auth(params: dict, required: bool) -> dict | None:
    auth_type = params.get("authType")
    if not auth_type:
        if required:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: authType")
        return None
    auth = {"authType": auth_type}
    if auth_type == "token":
        auth["password"] = _required(params, "token")
        auth.update(_pick(params, ("username",)))
    else:
        auth.update(_pick(params, ("keyType",)))
    return auth


def _promotion_config_body(direction: str, cfg: dict) -> dict:
    if direction == "apply":
        settings = {"schemaVersion": 1, "branchName": _required(cfg, "branchName")}
    else:
        settings = {
            "schemaVersion": 1,
            "baseBranchName": _required(cfg, "baseBranchName"),
            "createBranchOnPromotion": _required(cfg, "createBranchOnPromotion"),
        }
    body = {"settings": settings}
    body.update(_pick(cfg, ("name",)))
    return body


_DENY_NETS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("::/128"),
]


def _is_denied_ip(ip: ipaddress._BaseAddress) -> bool:
    for net in _DENY_NETS:
        if ip.version == net.version and ip in net:
            return True
    return False
