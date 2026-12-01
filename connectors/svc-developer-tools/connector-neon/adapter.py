"""Neon (Console API v2) provider adapter -- pure business logic.

Capability map:
    Projects:    list_projects, get_project, create_project, delete_project,
                 count_projects, list_shared_projects, update_project,
                 recover_project, get_project_advisors, list_preload_libraries
    Access:      list_project_permissions, grant_project_permission,
                 revoke_project_permission, list_project_members,
                 set_project_member_role, remove_project_member_role
    JWKS:        list_jwks, add_jwks, delete_jwks
    Transfer:    create_project_transfer_request,
                 accept_project_transfer_request
    VPC:         list_project_vpc_endpoints, set_project_vpc_endpoint,
                 delete_project_vpc_endpoint
    Branches:    list_branches, get_branch, create_branch, update_branch,
                 delete_branch, set_default_branch, set_branch_protected,
                 restore_branch, count_branches, get_branch_schema, compare_branch_schema,
                 list_branch_endpoints, finalize_branch_restore,
                 get_branch_storage
    Anonymize:   create_anonymized_branch, start_anonymization,
                 get_anonymization_status, get_masking_rules,
                 update_masking_rules
    Databases:   list_databases, create_database, delete_database,
                 get_database, update_database
    Roles:       list_roles, create_role, reveal_role_password,
                 reset_role_password, delete_role, get_role
    Endpoints:   list_endpoints, start_endpoint, suspend_endpoint,
                 get_endpoint, create_endpoint, update_endpoint,
                 delete_endpoint, restart_endpoint
    Snapshots:   list_snapshots, create_snapshot, update_snapshot,
                 delete_snapshot, restore_snapshot, get_backup_schedule,
                 set_backup_schedule
    Data API:    get_data_api, create_data_api, update_data_api,
                 delete_data_api
    Realtime:    get_realtime, enable_realtime, disable_realtime,
                 reveal_realtime_secret, rotate_realtime_secret
    Logs:        list_log_fields, list_log_field_values, query_logs
    AI Gateway:  get_ai_gateway
    Credentials: list_credentials, create_credential, revoke_credential,
                 reveal_credential, rotate_credential
    Buckets:     list_buckets, create_bucket, delete_bucket,
                 list_bucket_objects, delete_bucket_object,
                 delete_bucket_objects_by_prefix, presign_bucket_object
    Functions:   list_functions, get_function, update_function,
                 delete_function, deploy_function, list_triggers, get_trigger,
                 create_trigger, update_trigger, delete_trigger,
                 list_custom_domains, register_custom_domain,
                 delete_custom_domain
    Neon Auth:   get/enable/disable_neon_auth; trusted domains; users and
                 roles; social sign-in providers; email and password, email
                 provider and localhost settings; organization, magic link,
                 phone number and OAuth server plugins; OAuth clients;
                 webhooks (all named *_neon_auth_*)
    Connection:  get_connection_uri
    Operations:  list_operations, get_operation
    Identity:    get_current_user (also used for verify), get_auth_details,
                 list_user_organizations
    Orgs:        get_organization, list_org_members, get_org_member,
                 update_org_member, remove_org_member, list_org_invitations,
                 create_org_invitations, list_org_api_keys, revoke_org_api_key,
                 get_spending_limit, set_spending_limit, delete_spending_limit,
                 transfer_projects, list_org_vpc_endpoints,
                 get_org_vpc_endpoint, set_org_vpc_endpoint,
                 delete_org_vpc_endpoint
    Consumption: get_project_consumption, get_branch_consumption,
                 get_legacy_project_consumption
    Regions:     list_regions
    API keys:    list_api_keys, revoke_api_key

Notes:
    - All endpoints live under https://console.neon.tech/api/v2 with bearer
      token auth and JSON request bodies.
    - Most mutating endpoints return ``operations: [...]`` describing the
      async work Neon will perform. The adapter forwards that array so the
      agent can poll ``get_operation``/``list_operations``.
    - Console API rate-limits at ~100 req/min/token. The shared HTTPClient
      already retries 429 / 5xx with Retry-After + exponential backoff.
    - Role passwords and connection URIs contain credentials. The adapter
      scrubs them per the response-scrubbing rule (see scrub. call sites).
    - Object bytes never pass through the adapter: presign_bucket_object
      hands back a signed URL for the upload or download instead.
    - deploy_function sends multipart form fields for a config-only
      redeploy; uploading a new code ZIP is not supported.
    - API key creation (POST /api_keys, POST /organizations/{org_id}/api_keys)
      is left out on purpose: the new key is an unrestricted Neon credential
      that would let an agent act outside its grants.
    - query_logs exposes only the structured filters, not the raw ``logql``
      expression.
"""

import json
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://console.neon.tech/api/v2"


class NeonAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "neon.list_projects": self._list_projects,
            "neon.get_project": self._get_project,
            "neon.create_project": self._create_project,
            "neon.delete_project": self._delete_project,
            "neon.list_branches": self._list_branches,
            "neon.get_branch": self._get_branch,
            "neon.create_branch": self._create_branch,
            "neon.update_branch": self._update_branch,
            "neon.delete_branch": self._delete_branch,
            "neon.set_default_branch": self._set_default_branch,
            "neon.set_branch_protected": self._set_branch_protected,
            "neon.restore_branch": self._restore_branch,
            "neon.list_databases": self._list_databases,
            "neon.create_database": self._create_database,
            "neon.delete_database": self._delete_database,
            "neon.list_roles": self._list_roles,
            "neon.create_role": self._create_role,
            "neon.reveal_role_password": self._reveal_role_password,
            "neon.reset_role_password": self._reset_role_password,
            "neon.delete_role": self._delete_role,
            "neon.list_endpoints": self._list_endpoints,
            "neon.start_endpoint": self._start_endpoint,
            "neon.suspend_endpoint": self._suspend_endpoint,
            "neon.get_connection_uri": self._get_connection_uri,
            "neon.list_operations": self._list_operations,
            "neon.get_operation": self._get_operation,
            "neon.get_current_user": self._get_current_user,
            "neon.get_auth_details": self._get_auth_details,
            "neon.list_user_organizations": self._list_user_organizations,
            "neon.list_regions": self._list_regions,
            "neon.list_api_keys": self._list_api_keys,
            "neon.revoke_api_key": self._revoke_api_key,
            "neon.count_projects": self._count_projects,
            "neon.list_shared_projects": self._list_shared_projects,
            "neon.update_project": self._update_project,
            "neon.recover_project": self._recover_project,
            "neon.list_project_permissions": self._list_project_permissions,
            "neon.grant_project_permission": self._grant_project_permission,
            "neon.revoke_project_permission": self._revoke_project_permission,
            "neon.list_project_members": self._list_project_members,
            "neon.set_project_member_role": self._set_project_member_role,
            "neon.remove_project_member_role": self._remove_project_member_role,
            "neon.get_project_advisors": self._get_project_advisors,
            "neon.list_preload_libraries": self._list_preload_libraries,
            "neon.list_jwks": self._list_jwks,
            "neon.add_jwks": self._add_jwks,
            "neon.delete_jwks": self._delete_jwks,
            "neon.create_project_transfer_request": (
                self._create_project_transfer_request
            ),
            "neon.accept_project_transfer_request": (
                self._accept_project_transfer_request
            ),
            "neon.list_project_vpc_endpoints": self._list_project_vpc_endpoints,
            "neon.set_project_vpc_endpoint": self._set_project_vpc_endpoint,
            "neon.delete_project_vpc_endpoint": self._delete_project_vpc_endpoint,
            "neon.count_branches": self._count_branches,
            "neon.get_branch_schema": self._get_branch_schema,
            "neon.compare_branch_schema": self._compare_branch_schema,
            "neon.list_branch_endpoints": self._list_branch_endpoints,
            "neon.finalize_branch_restore": self._finalize_branch_restore,
            "neon.get_branch_storage": self._get_branch_storage,
            "neon.get_database": self._get_database,
            "neon.update_database": self._update_database,
            "neon.get_role": self._get_role,
            "neon.create_anonymized_branch": self._create_anonymized_branch,
            "neon.start_anonymization": self._start_anonymization,
            "neon.get_anonymization_status": self._get_anonymization_status,
            "neon.get_masking_rules": self._get_masking_rules,
            "neon.update_masking_rules": self._update_masking_rules,
            "neon.get_endpoint": self._get_endpoint,
            "neon.create_endpoint": self._create_endpoint,
            "neon.update_endpoint": self._update_endpoint,
            "neon.delete_endpoint": self._delete_endpoint,
            "neon.restart_endpoint": self._restart_endpoint,
            "neon.list_snapshots": self._list_snapshots,
            "neon.create_snapshot": self._create_snapshot,
            "neon.update_snapshot": self._update_snapshot,
            "neon.delete_snapshot": self._delete_snapshot,
            "neon.restore_snapshot": self._restore_snapshot,
            "neon.get_backup_schedule": self._get_backup_schedule,
            "neon.set_backup_schedule": self._set_backup_schedule,
            "neon.get_organization": self._get_organization,
            "neon.list_org_members": self._list_org_members,
            "neon.get_org_member": self._get_org_member,
            "neon.update_org_member": self._update_org_member,
            "neon.remove_org_member": self._remove_org_member,
            "neon.list_org_invitations": self._list_org_invitations,
            "neon.create_org_invitations": self._create_org_invitations,
            "neon.list_org_api_keys": self._list_org_api_keys,
            "neon.revoke_org_api_key": self._revoke_org_api_key,
            "neon.get_spending_limit": self._get_spending_limit,
            "neon.set_spending_limit": self._set_spending_limit,
            "neon.delete_spending_limit": self._delete_spending_limit,
            "neon.transfer_projects": self._transfer_projects,
            "neon.list_org_vpc_endpoints": self._list_org_vpc_endpoints,
            "neon.get_org_vpc_endpoint": self._get_org_vpc_endpoint,
            "neon.set_org_vpc_endpoint": self._set_org_vpc_endpoint,
            "neon.delete_org_vpc_endpoint": self._delete_org_vpc_endpoint,
            "neon.get_project_consumption": self._get_project_consumption,
            "neon.get_branch_consumption": self._get_branch_consumption,
            "neon.get_legacy_project_consumption": (
                self._get_legacy_project_consumption
            ),
            "neon.get_data_api": self._get_data_api,
            "neon.create_data_api": self._create_data_api,
            "neon.update_data_api": self._update_data_api,
            "neon.delete_data_api": self._delete_data_api,
            "neon.get_realtime": self._get_realtime,
            "neon.enable_realtime": self._enable_realtime,
            "neon.disable_realtime": self._disable_realtime,
            "neon.reveal_realtime_secret": self._reveal_realtime_secret,
            "neon.rotate_realtime_secret": self._rotate_realtime_secret,
            "neon.list_log_fields": self._list_log_fields,
            "neon.list_log_field_values": self._list_log_field_values,
            "neon.query_logs": self._query_logs,
            "neon.get_ai_gateway": self._get_ai_gateway,
            "neon.list_credentials": self._list_credentials,
            "neon.create_credential": self._create_credential,
            "neon.revoke_credential": self._revoke_credential,
            "neon.reveal_credential": self._reveal_credential,
            "neon.rotate_credential": self._rotate_credential,
            "neon.list_buckets": self._list_buckets,
            "neon.create_bucket": self._create_bucket,
            "neon.delete_bucket": self._delete_bucket,
            "neon.list_bucket_objects": self._list_bucket_objects,
            "neon.delete_bucket_object": self._delete_bucket_object,
            "neon.delete_bucket_objects_by_prefix": self._delete_bucket_objects_by_prefix,
            "neon.presign_bucket_object": self._presign_bucket_object,
            "neon.list_functions": self._list_functions,
            "neon.get_function": self._get_function,
            "neon.update_function": self._update_function,
            "neon.delete_function": self._delete_function,
            "neon.deploy_function": self._deploy_function,
            "neon.list_triggers": self._list_triggers,
            "neon.get_trigger": self._get_trigger,
            "neon.create_trigger": self._create_trigger,
            "neon.update_trigger": self._update_trigger,
            "neon.delete_trigger": self._delete_trigger,
            "neon.list_custom_domains": self._list_custom_domains,
            "neon.register_custom_domain": self._register_custom_domain,
            "neon.delete_custom_domain": self._delete_custom_domain,
            "neon.get_neon_auth": self._get_neon_auth,
            "neon.enable_neon_auth": self._enable_neon_auth,
            "neon.disable_neon_auth": self._disable_neon_auth,
            "neon.list_neon_auth_domains": self._list_neon_auth_domains,
            "neon.add_neon_auth_domain": self._add_neon_auth_domain,
            "neon.delete_neon_auth_domains": self._delete_neon_auth_domains,
            "neon.create_neon_auth_user": self._create_neon_auth_user,
            "neon.delete_neon_auth_user": self._delete_neon_auth_user,
            "neon.set_neon_auth_user_roles": self._set_neon_auth_user_roles,
            "neon.list_neon_auth_oauth_providers": self._list_neon_auth_oauth_providers,
            "neon.add_neon_auth_oauth_provider": self._add_neon_auth_oauth_provider,
            "neon.update_neon_auth_oauth_provider": self._update_neon_auth_oauth_provider,
            "neon.delete_neon_auth_oauth_provider": self._delete_neon_auth_oauth_provider,
            "neon.get_neon_auth_email_password": self._get_neon_auth_email_password,
            "neon.update_neon_auth_email_password": self._update_neon_auth_email_password,
            "neon.get_neon_auth_email_provider": self._get_neon_auth_email_provider,
            "neon.update_neon_auth_email_provider": self._update_neon_auth_email_provider,
            "neon.test_neon_auth_email_provider": self._test_neon_auth_email_provider,
            "neon.get_neon_auth_allow_localhost": self._get_neon_auth_allow_localhost,
            "neon.set_neon_auth_allow_localhost": self._set_neon_auth_allow_localhost,
            "neon.get_neon_auth_plugins": self._get_neon_auth_plugins,
            "neon.update_neon_auth_organization_plugin": self._update_neon_auth_organization_plugin,
            "neon.update_neon_auth_magic_link_plugin": self._update_neon_auth_magic_link_plugin,
            "neon.get_neon_auth_phone_number_plugin": self._get_neon_auth_phone_number_plugin,
            "neon.update_neon_auth_phone_number_plugin": self._update_neon_auth_phone_number_plugin,
            "neon.get_neon_auth_oauth_provider_plugin": self._get_neon_auth_oauth_provider_plugin,
            "neon.update_neon_auth_oauth_provider_plugin": self._update_neon_auth_oauth_provider_plugin,
            "neon.list_neon_auth_oauth_clients": self._list_neon_auth_oauth_clients,
            "neon.create_neon_auth_oauth_client": self._create_neon_auth_oauth_client,
            "neon.get_neon_auth_oauth_client": self._get_neon_auth_oauth_client,
            "neon.update_neon_auth_oauth_client": self._update_neon_auth_oauth_client,
            "neon.delete_neon_auth_oauth_client": self._delete_neon_auth_oauth_client,
            "neon.rotate_neon_auth_oauth_client_secret": self._rotate_neon_auth_oauth_client_secret,
            "neon.get_neon_auth_webhooks": self._get_neon_auth_webhooks,
            "neon.set_neon_auth_webhooks": self._set_neon_auth_webhooks,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "neon.get_current_user", credentials)

    # ---- request plumbing --------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        json_body: dict | None = None,
        query: dict | None = None,
        files: dict | None = None,
    ) -> Any:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
        }
        kwargs: dict[str, Any] = {"headers": headers}
        if json_body is not None:
            kwargs["json"] = json_body
            headers["Content-Type"] = "application/json"
        if files is not None:
            kwargs["files"] = files
        if query is not None:
            kwargs["params"] = {k: v for k, v in query.items() if v is not None}

        http = self._http_factory()
        resp = http.request(method, path, **kwargs)
        if not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON response: {resp.text[:200]}"
            ) from e

    # ---- projects ----------------------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params, ("cursor", "limit", "search", "org_id", "recoverable", "timeout")
        )
        payload = self._request("GET", "/projects", credentials, query=query)
        return {
            "projects": payload.get("projects", []),
            "pagination": payload.get("pagination", {}),
        }

    def _get_project(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request("GET", f"/projects/{_seg(project_id)}", credentials)
        return {"project": payload.get("project") or {}}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        body = {"project": params.get("project") or {}}
        payload = self._request("POST", "/projects", credentials, json_body=body)
        # Neon's create_project echoes connection_uris (postgres://role:pwd@...),
        # role passwords, and the API role's secret. Drop them so an agent
        # with this capability can't extract credentials it shouldn't keep.
        scrubbed_roles = [
            scrub.drop(r, ["password"]) for r in payload.get("roles") or []
        ]
        return {
            "project": payload.get("project") or {},
            "branch": payload.get("branch") or {},
            "endpoints": payload.get("endpoints") or [],
            "databases": payload.get("databases") or [],
            "roles": scrubbed_roles,
            # connection_uris carry role:password in the URI string itself.
            "connection_uris": scrub.drop(payload, ["connection_uris"]).get(
                "connection_uris", []
            )
            if False
            else [],
            "operations": payload.get("operations") or [],
        }

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request("DELETE", f"/projects/{_seg(project_id)}", credentials)
        return {"project": payload.get("project") or {}}

    # ---- branches ----------------------------------------------------------

    def _list_branches(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        query = _pick(
            params,
            ("cursor", "limit", "search", "sort_by", "sort_order", "include_deleted"),
        )
        payload = self._request(
            "GET", f"/projects/{_seg(project_id)}/branches", credentials, query=query
        )
        return {
            "branches": payload.get("branches", []),
            "pagination": payload.get("pagination", {}),
        }

    def _get_branch(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}",
            credentials,
        )
        return {
            "branch": payload.get("branch") or {},
            "annotation": payload.get("annotation") or {},
        }

    def _create_branch(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        body: dict = {}
        if "branch" in params and params["branch"] is not None:
            body["branch"] = params["branch"]
        if "endpoints" in params and params["endpoints"] is not None:
            body["endpoints"] = params["endpoints"]
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches",
            credentials,
            json_body=body,
        )
        # create_branch returns connection_uris with role:password embedded.
        # Drop them so the capability can't be used to harvest credentials.
        scrubbed = scrub.drop(payload, ["connection_uris"])
        return {
            "branch": scrubbed.get("branch") or {},
            "endpoints": scrubbed.get("endpoints") or [],
            "operations": scrubbed.get("operations") or [],
        }

    def _update_branch(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        body = {"branch": params.get("branch") or {}}
        payload = self._request(
            "PATCH",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}",
            credentials,
            json_body=body,
        )
        return {"branch": payload.get("branch") or {}}

    def _delete_branch(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}",
            credentials,
        )
        return {
            "branch": payload.get("branch") or {},
            "operations": payload.get("operations") or [],
        }

    def _set_default_branch(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/set_as_default",
            credentials,
        )
        return {
            "branch": payload.get("branch") or {},
            "operations": payload.get("operations") or [],
        }

    def _set_branch_protected(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        if "protected" not in params or not isinstance(params["protected"], bool):
            raise ExecutionError(BAD_REQUEST, "missing required parameter: protected")
        body = {"branch": {"protected": params["protected"]}}
        payload = self._request(
            "PATCH",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}",
            credentials,
            json_body=body,
        )
        return {"branch": payload.get("branch") or {}}

    def _restore_branch(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        source_branch_id = _required(params, "source_branch_id")
        body: dict = {"source_branch_id": source_branch_id}
        for key in ("source_lsn", "source_timestamp", "preserve_under_name"):
            if params.get(key) is not None:
                body[key] = params[key]
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/restore",
            credentials,
            json_body=body,
        )
        return {
            "branch": payload.get("branch") or {},
            "operations": payload.get("operations") or [],
        }

    # ---- databases ---------------------------------------------------------

    def _list_databases(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/databases",
            credentials,
        )
        return {"databases": payload.get("databases", [])}

    def _create_database(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        database = _required(params, "database")
        if (
            not isinstance(database, dict)
            or not database.get("name")
            or not database.get("owner_name")
        ):
            raise ExecutionError(
                BAD_REQUEST,
                "database.name and database.owner_name are required",
            )
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/databases",
            credentials,
            json_body={"database": database},
        )
        return {
            "database": payload.get("database") or {},
            "operations": payload.get("operations") or [],
        }

    def _delete_database(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        database_name = _required(params, "database_name")
        payload = self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/databases/{_seg(database_name)}",
            credentials,
        )
        return {
            "database": payload.get("database") or {},
            "operations": payload.get("operations") or [],
        }

    # ---- roles -------------------------------------------------------------

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/roles",
            credentials,
        )
        # Neon's list_roles can include a ``password`` field per role when
        # the project was created with store_passwords=true. Drop it so this
        # listing capability can't be used to harvest role credentials.
        roles = [scrub.drop(r, ["password"]) for r in payload.get("roles") or []]
        return {"roles": roles}

    def _create_role(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        role = _required(params, "role")
        if not isinstance(role, dict) or not role.get("name"):
            raise ExecutionError(BAD_REQUEST, "role.name is required")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/roles",
            credentials,
            json_body={"role": role},
        )
        # create_role returns the freshly minted role with its password.
        # Drop it -- agents that need the password must call
        # reveal_role_password explicitly.
        return {
            "role": scrub.drop(payload.get("role") or {}, ["password"]),
            "operations": payload.get("operations") or [],
        }

    def _reveal_role_password(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        role_name = _required(params, "role_name")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/roles/{_seg(role_name)}/reveal_password",
            credentials,
        )
        # The password is the whole point of this capability; pass through
        # unchanged. Agents needing it have been granted it deliberately.
        return {"password": payload.get("password", "")}

    def _reset_role_password(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        role_name = _required(params, "role_name")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/roles/{_seg(role_name)}/reset_password",
            credentials,
        )
        # reset_role_password echoes the new password in role.password.
        # Drop it -- callers should fetch via reveal_role_password if needed,
        # which is the gate-keeping capability for password exposure.
        return {
            "role": scrub.drop(payload.get("role") or {}, ["password"]),
            "operations": payload.get("operations") or [],
        }

    def _delete_role(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        role_name = _required(params, "role_name")
        payload = self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/roles/{_seg(role_name)}",
            credentials,
        )
        return {
            "role": scrub.drop(payload.get("role") or {}, ["password"]),
            "operations": payload.get("operations") or [],
        }

    # ---- endpoints ---------------------------------------------------------

    def _list_endpoints(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "GET", f"/projects/{_seg(project_id)}/endpoints", credentials
        )
        return {"endpoints": payload.get("endpoints", [])}

    def _start_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/endpoints/{_seg(endpoint_id)}/start",
            credentials,
        )
        return {
            "endpoint": payload.get("endpoint") or {},
            "operations": payload.get("operations") or [],
        }

    def _suspend_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/endpoints/{_seg(endpoint_id)}/suspend",
            credentials,
        )
        return {
            "endpoint": payload.get("endpoint") or {},
            "operations": payload.get("operations") or [],
        }

    # ---- connection URI ----------------------------------------------------

    def _get_connection_uri(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        database_name = _required(params, "database_name")
        role_name = _required(params, "role_name")
        endpoint_id = params.get("endpoint_id")
        if endpoint_id:
            endpoint = (
                self._request(
                    "GET",
                    f"/projects/{_seg(project_id)}/endpoints/{_seg(endpoint_id)}",
                    credentials,
                ).get("endpoint")
                or {}
            )
            if endpoint.get("branch_id") != branch_id:
                raise ExecutionError(
                    BAD_REQUEST, f"endpoint {endpoint_id} is not on branch {branch_id}"
                )
        query = {
            "database_name": database_name,
            "role_name": role_name,
        }
        for key in ("branch_id", "endpoint_id", "pooled"):
            if params.get(key) is not None:
                query[key] = params[key]
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/connection_uri",
            credentials,
            query=query,
        )
        # The URI is the entire point of this capability -- agents granted
        # it have been deliberately given access to the role password
        # embedded inside it. Pass through.
        return {"uri": payload.get("uri", "")}

    # ---- operations --------------------------------------------------------

    def _list_operations(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        query = _pick(params, ("cursor", "limit"))
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/operations",
            credentials,
            query=query,
        )
        return {
            "operations": payload.get("operations", []),
            "pagination": payload.get("pagination", {}),
        }

    def _get_operation(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        operation_id = _required(params, "operation_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/operations/{_seg(operation_id)}",
            credentials,
        )
        return {"operation": payload.get("operation") or {}}

    # ---- identity ----------------------------------------------------------

    def _get_current_user(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/users/me", credentials)
        # Neon's /users/me echoes auth_accounts entries that may contain
        # OAuth provider tokens (github, google) tied to the Neon account.
        # Drop them so this read capability can't be used to extract
        # third-party credentials.
        return {"user": scrub.drop(payload, ["auth_accounts"])}

    def _get_auth_details(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/auth", credentials)
        # auth_data is an opaque blob describing the presented credential.
        return {"auth": scrub.drop(payload, ["auth_data"])}

    def _list_user_organizations(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/users/me/organizations", credentials)
        return {"organizations": payload.get("organizations", [])}

    # ---- regions -----------------------------------------------------------

    def _list_regions(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("org_id",))
        payload = self._request("GET", "/regions", credentials, query=query)
        return {"regions": payload.get("regions", [])}

    # ---- api keys ----------------------------------------------------------

    def _list_api_keys(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/api_keys", credentials)
        return {"api_keys": payload if isinstance(payload, list) else []}

    def _revoke_api_key(self, params: dict, credentials: dict) -> dict:
        key_id = _required(params, "key_id")
        payload = self._request("DELETE", f"/api_keys/{_seg(key_id)}", credentials)
        return {"api_key": payload}

    # ---- project settings and access ---------------------------------------

    def _count_projects(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("org_id",))
        payload = self._request("GET", "/projects/count", credentials, query=query)
        return {"count": payload.get("count", 0)}

    def _list_shared_projects(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("cursor", "limit", "search", "timeout"))
        payload = self._request("GET", "/projects/shared", credentials, query=query)
        return {
            "projects": payload.get("projects", []),
            "pagination": payload.get("pagination", {}),
        }

    def _update_project(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        project = _required(params, "project")
        if not isinstance(project, dict):
            raise ExecutionError(BAD_REQUEST, "project must be an object")
        payload = self._request(
            "PATCH",
            f"/projects/{_seg(project_id)}",
            credentials,
            json_body={"project": project},
        )
        return {
            "project": payload.get("project") or {},
            "operations": payload.get("operations") or [],
        }

    def _recover_project(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "POST", f"/projects/{_seg(project_id)}/recover", credentials
        )
        return {
            "project": payload.get("project") or {},
            "branches": payload.get("branches") or [],
        }

    def _list_project_permissions(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "GET", f"/projects/{_seg(project_id)}/permissions", credentials
        )
        return {"project_permissions": payload.get("project_permissions", [])}

    def _grant_project_permission(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        email = _required(params, "email")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/permissions",
            credentials,
            json_body={"email": email},
        )
        return {"permission": payload}

    def _revoke_project_permission(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        permission_id = _required(params, "permission_id")
        payload = self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/permissions/{_seg(permission_id)}",
            credentials,
        )
        return {"permission": payload}

    def _list_project_members(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        query = _pick(params, ("cursor", "limit"))
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/members",
            credentials,
            query=query,
        )
        return {
            "project_members": payload.get("project_members", []),
            "pagination": payload.get("pagination", {}),
        }

    def _set_project_member_role(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        member_id = _required(params, "member_id")
        role = _required(params, "role")
        payload = self._request(
            "PUT",
            f"/projects/{_seg(project_id)}/members/{_seg(member_id)}/role",
            credentials,
            json_body={"role": role},
            query=_pick(params, ("confirm_self_demotion",)),
        )
        return {"project_member": payload}

    def _remove_project_member_role(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        member_id = _required(params, "member_id")
        payload = self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/members/{_seg(member_id)}/role",
            credentials,
            query=_pick(params, ("confirm_self_lockout",)),
        )
        return {"project_member": payload}

    def _get_project_advisors(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        query = _pick(
            params, ("branch_id", "database_name", "category", "min_severity")
        )
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/advisors",
            credentials,
            query=query,
        )
        return {"issues": payload.get("issues", [])}

    def _list_preload_libraries(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/available_preload_libraries",
            credentials,
        )
        return {"libraries": payload.get("libraries", [])}

    # ---- jwks --------------------------------------------------------------

    def _list_jwks(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "GET", f"/projects/{_seg(project_id)}/jwks", credentials
        )
        return {"jwks": payload.get("jwks", [])}

    def _add_jwks(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        body = {
            "jwks_url": _required(params, "jwks_url"),
            "provider_name": _required(params, "provider_name"),
        }
        body.update(
            _pick(
                params,
                ("branch_id", "jwt_audience", "role_names", "skip_role_creation"),
            )
        )
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/jwks",
            credentials,
            json_body=body,
        )
        return {
            "jwks": payload.get("jwks") or {},
            "operations": payload.get("operations") or [],
        }

    def _delete_jwks(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        jwks_id = _required(params, "jwks_id")
        payload = self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/jwks/{_seg(jwks_id)}",
            credentials,
        )
        return {"jwks": payload}

    # ---- project transfer --------------------------------------------------

    def _create_project_transfer_request(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/transfer_requests",
            credentials,
            json_body=_pick(params, ("ttl_seconds",)),
        )
        return {"transfer_request": payload}

    def _accept_project_transfer_request(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        request_id = _required(params, "request_id")
        self._request(
            "PUT",
            f"/projects/{_seg(project_id)}/transfer_requests/{_seg(request_id)}",
            credentials,
            json_body=_pick(params, ("org_id",)),
        )
        return {"accepted": True}

    # ---- project vpc endpoints ---------------------------------------------

    def _list_project_vpc_endpoints(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "GET", f"/projects/{_seg(project_id)}/vpc_endpoints", credentials
        )
        return {"vpc_endpoints": payload.get("endpoints", [])}

    def _set_project_vpc_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        vpc_endpoint_id = _required(params, "vpc_endpoint_id")
        label = _required(params, "label")
        self._request(
            "POST",
            f"/projects/{_seg(project_id)}/vpc_endpoints/{_seg(vpc_endpoint_id)}",
            credentials,
            json_body={"label": label},
        )
        return {"vpc_endpoint_id": vpc_endpoint_id, "label": label}

    def _delete_project_vpc_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        vpc_endpoint_id = _required(params, "vpc_endpoint_id")
        self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/vpc_endpoints/{_seg(vpc_endpoint_id)}",
            credentials,
        )
        return {"vpc_endpoint_id": vpc_endpoint_id, "deleted": True}

    # ---- branch inspection -------------------------------------------------

    def _count_branches(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/count",
            credentials,
            query=_pick(params, ("search",)),
        )
        return {"count": payload.get("count", 0)}

    def _get_branch_schema(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        query = {"db_name": _required(params, "db_name")}
        query.update(_pick(params, ("lsn", "timestamp", "format")))
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/schema",
            credentials,
            query=query,
        )
        return _pick(payload, ("sql", "json"))

    def _compare_branch_schema(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        query = {"db_name": _required(params, "db_name")}
        query.update(
            _pick(
                params,
                ("base_branch_id", "lsn", "timestamp", "base_lsn", "base_timestamp"),
            )
        )
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/compare_schema",
            credentials,
            query=query,
        )
        return {"diff": payload.get("diff", "")}

    def _list_branch_endpoints(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/endpoints",
            credentials,
        )
        return {"endpoints": payload.get("endpoints", [])}

    def _finalize_branch_restore(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/finalize_restore",
            credentials,
            json_body=_pick(params, ("name",)),
        )
        return {"operations": payload.get("operations") or []}

    def _get_branch_storage(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/storage",
            credentials,
        )
        return {"storage": payload}

    def _get_database(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        database_name = _required(params, "database_name")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}"
            f"/databases/{_seg(database_name)}",
            credentials,
        )
        return {"database": payload.get("database") or {}}

    def _update_database(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        database_name = _required(params, "database_name")
        database = _required(params, "database")
        if not isinstance(database, dict):
            raise ExecutionError(BAD_REQUEST, "database must be an object")
        payload = self._request(
            "PATCH",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}"
            f"/databases/{_seg(database_name)}",
            credentials,
            json_body={"database": database},
        )
        return {
            "database": payload.get("database") or {},
            "operations": payload.get("operations") or [],
        }

    def _get_role(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        role_name = _required(params, "role_name")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}"
            f"/roles/{_seg(role_name)}",
            credentials,
        )
        # role.password is set when the project stores passwords.
        return {"role": scrub.drop(payload.get("role") or {}, ["password"])}

    # ---- anonymization -----------------------------------------------------

    def _create_anonymized_branch(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        body = _pick(
            params,
            (
                "branch_create",
                "masking_rules",
                "start_anonymization",
                "annotation_value",
            ),
        )
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branch_anonymized",
            credentials,
            json_body=body,
        )
        # connection_uris embed role passwords; roles[].password is the raw value.
        return {
            "branch": payload.get("branch") or {},
            "endpoints": payload.get("endpoints") or [],
            "databases": payload.get("databases") or [],
            "roles": [scrub.drop(r, ["password"]) for r in payload.get("roles") or []],
            "operations": payload.get("operations") or [],
        }

    def _start_anonymization(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/anonymize",
            credentials,
        )
        return {"status": payload}

    def _get_anonymization_status(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}"
            "/anonymized_status",
            credentials,
        )
        return {"status": payload}

    def _get_masking_rules(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/masking_rules",
            credentials,
        )
        return {"masking_rules": payload.get("masking_rules", [])}

    def _update_masking_rules(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        rules = params.get("masking_rules")
        if not isinstance(rules, list):
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: masking_rules"
            )
        payload = self._request(
            "PATCH",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/masking_rules",
            credentials,
            json_body={"masking_rules": rules},
        )
        return {"masking_rules": payload.get("masking_rules", [])}

    # ---- endpoint lifecycle ------------------------------------------------

    def _get_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/endpoints/{_seg(endpoint_id)}",
            credentials,
        )
        return {"endpoint": payload.get("endpoint") or {}}

    def _create_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        endpoint = _required(params, "endpoint")
        if (
            not isinstance(endpoint, dict)
            or not endpoint.get("branch_id")
            or not endpoint.get("type")
        ):
            raise ExecutionError(
                BAD_REQUEST, "endpoint.branch_id and endpoint.type are required"
            )
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/endpoints",
            credentials,
            json_body={"endpoint": endpoint},
        )
        return {
            "endpoint": payload.get("endpoint") or {},
            "operations": payload.get("operations") or [],
        }

    def _update_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        endpoint_id = _required(params, "endpoint_id")
        endpoint = _required(params, "endpoint")
        if not isinstance(endpoint, dict):
            raise ExecutionError(BAD_REQUEST, "endpoint must be an object")
        payload = self._request(
            "PATCH",
            f"/projects/{_seg(project_id)}/endpoints/{_seg(endpoint_id)}",
            credentials,
            json_body={"endpoint": endpoint},
        )
        return {
            "endpoint": payload.get("endpoint") or {},
            "operations": payload.get("operations") or [],
        }

    def _delete_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/endpoints/{_seg(endpoint_id)}",
            credentials,
        )
        return {
            "endpoint": payload.get("endpoint") or {},
            "operations": payload.get("operations") or [],
        }

    def _restart_endpoint(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        endpoint_id = _required(params, "endpoint_id")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/endpoints/{_seg(endpoint_id)}/restart",
            credentials,
        )
        return {
            "endpoint": payload.get("endpoint") or {},
            "operations": payload.get("operations") or [],
        }

    # ---- snapshots ---------------------------------------------------------

    def _list_snapshots(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        payload = self._request(
            "GET", f"/projects/{_seg(project_id)}/snapshots", credentials
        )
        return {"snapshots": payload.get("snapshots", [])}

    def _create_snapshot(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        if params.get("lsn") and params.get("timestamp"):
            raise ExecutionError(
                BAD_REQUEST, "lsn and timestamp are mutually exclusive"
            )
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/snapshot",
            credentials,
            query=_pick(params, ("lsn", "timestamp", "name", "expires_at")),
        )
        return {
            "snapshot": payload.get("snapshot") or {},
            "operations": payload.get("operations") or [],
        }

    def _update_snapshot(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        snapshot_id = _required(params, "snapshot_id")
        snapshot = _pick(params, ("name", "expires_at"))
        if not snapshot:
            raise ExecutionError(BAD_REQUEST, "provide name or expires_at to update")
        payload = self._request(
            "PATCH",
            f"/projects/{_seg(project_id)}/snapshots/{_seg(snapshot_id)}",
            credentials,
            json_body={"snapshot": snapshot},
        )
        return {"snapshot": payload.get("snapshot") or {}}

    def _delete_snapshot(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        snapshot_id = _required(params, "snapshot_id")
        payload = self._request(
            "DELETE",
            f"/projects/{_seg(project_id)}/snapshots/{_seg(snapshot_id)}",
            credentials,
        )
        return {"operations": payload.get("operations") or []}

    def _restore_snapshot(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        snapshot_id = _required(params, "snapshot_id")
        payload = self._request(
            "POST",
            f"/projects/{_seg(project_id)}/snapshots/{_seg(snapshot_id)}/restore",
            credentials,
            json_body=_pick(params, ("name", "target_branch_id", "finalize_restore")),
        )
        return {
            "branch": payload.get("branch") or {},
            "endpoints": payload.get("endpoints") or [],
            "operations": payload.get("operations") or [],
        }

    def _get_backup_schedule(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/backup_schedule",
            credentials,
        )
        return {"schedule": payload.get("schedule", [])}

    def _set_backup_schedule(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        schedule = params.get("schedule")
        if not isinstance(schedule, list):
            raise ExecutionError(BAD_REQUEST, "missing required parameter: schedule")
        self._request(
            "PUT",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/backup_schedule",
            credentials,
            json_body={"schedule": schedule},
        )
        return {"schedule": schedule}

    # ---- organizations -----------------------------------------------------

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request("GET", f"/organizations/{_seg(org_id)}", credentials)
        return {"organization": payload}

    def _list_org_members(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        query = _pick(params, ("cursor", "limit", "sort_by", "sort_order"))
        payload = self._request(
            "GET",
            f"/organizations/{_seg(org_id)}/members",
            credentials,
            query=query,
        )
        return {
            "members": payload.get("members", []),
            "pagination": payload.get("pagination", {}),
        }

    def _get_org_member(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        member_id = _required(params, "member_id")
        payload = self._request(
            "GET",
            f"/organizations/{_seg(org_id)}/members/{_seg(member_id)}",
            credentials,
        )
        return {"member": payload}

    def _update_org_member(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        member_id = _required(params, "member_id")
        role = _required(params, "role")
        payload = self._request(
            "PATCH",
            f"/organizations/{_seg(org_id)}/members/{_seg(member_id)}",
            credentials,
            json_body={"role": role},
        )
        return {"member": payload}

    def _remove_org_member(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        member_id = _required(params, "member_id")
        self._request(
            "DELETE",
            f"/organizations/{_seg(org_id)}/members/{_seg(member_id)}",
            credentials,
        )
        return {"member_id": member_id, "removed": True}

    def _list_org_invitations(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET", f"/organizations/{_seg(org_id)}/invitations", credentials
        )
        return {"invitations": payload.get("invitations", [])}

    def _create_org_invitations(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        invitations = params.get("invitations")
        if not isinstance(invitations, list) or not invitations:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: invitations")
        payload = self._request(
            "POST",
            f"/organizations/{_seg(org_id)}/invitations",
            credentials,
            json_body={"invitations": invitations},
        )
        return {"invitations": payload.get("invitations", [])}

    def _list_org_api_keys(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET", f"/organizations/{_seg(org_id)}/api_keys", credentials
        )
        return {"api_keys": payload if isinstance(payload, list) else []}

    def _revoke_org_api_key(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        key_id = _required(params, "key_id")
        payload = self._request(
            "DELETE",
            f"/organizations/{_seg(org_id)}/api_keys/{_seg(key_id)}",
            credentials,
        )
        return {"api_key": payload}

    def _get_spending_limit(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        payload = self._request(
            "GET",
            f"/organizations/{_seg(org_id)}/billing/spending_limit",
            credentials,
        )
        return {"spending_limit_cents": payload.get("spending_limit_cents")}

    def _set_spending_limit(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        cents = params.get("spending_limit_cents")
        if not isinstance(cents, int) or isinstance(cents, bool) or cents < 1:
            raise ExecutionError(
                BAD_REQUEST,
                "spending_limit_cents must be a positive integer; "
                "use neon.delete_spending_limit to remove the limit",
            )
        payload = self._request(
            "PUT",
            f"/organizations/{_seg(org_id)}/billing/spending_limit",
            credentials,
            json_body={"spending_limit_cents": cents},
        )
        return {"spending_limit_cents": payload.get("spending_limit_cents", cents)}

    def _delete_spending_limit(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        self._request(
            "DELETE",
            f"/organizations/{_seg(org_id)}/billing/spending_limit",
            credentials,
        )
        return {"removed": True}

    def _transfer_projects(self, params: dict, credentials: dict) -> dict:
        source_org_id = _required(params, "source_org_id")
        destination_org_id = _required(params, "destination_org_id")
        project_ids = params.get("project_ids")
        if not isinstance(project_ids, list) or not project_ids:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: project_ids")
        self._request(
            "POST",
            f"/organizations/{_seg(source_org_id)}/projects/transfer",
            credentials,
            json_body={
                "destination_org_id": destination_org_id,
                "project_ids": project_ids,
            },
        )
        return {
            "destination_org_id": destination_org_id,
            "project_ids": project_ids,
            "transferred": True,
        }

    def _list_org_vpc_endpoints(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "org_id")
        region_id = params.get("region_id")
        if region_id:
            path = (
                f"/organizations/{_seg(org_id)}/vpc/region/{_seg(region_id)}"
                "/vpc_endpoints"
            )
        else:
            path = f"/organizations/{_seg(org_id)}/vpc/vpc_endpoints"
        payload = self._request("GET", path, credentials)
        return {"vpc_endpoints": payload.get("endpoints", [])}

    def _org_vpc_endpoint_path(self, params: dict) -> str:
        org_id = _required(params, "org_id")
        region_id = _required(params, "region_id")
        vpc_endpoint_id = _required(params, "vpc_endpoint_id")
        return (
            f"/organizations/{_seg(org_id)}/vpc/region/{_seg(region_id)}"
            f"/vpc_endpoints/{_seg(vpc_endpoint_id)}"
        )

    def _get_org_vpc_endpoint(self, params: dict, credentials: dict) -> dict:
        path = self._org_vpc_endpoint_path(params)
        payload = self._request("GET", path, credentials)
        return {"vpc_endpoint": payload}

    def _set_org_vpc_endpoint(self, params: dict, credentials: dict) -> dict:
        path = self._org_vpc_endpoint_path(params)
        label = _required(params, "label")
        self._request("POST", path, credentials, json_body={"label": label})
        return {"vpc_endpoint_id": params["vpc_endpoint_id"], "label": label}

    def _delete_org_vpc_endpoint(self, params: dict, credentials: dict) -> dict:
        path = self._org_vpc_endpoint_path(params)
        self._request("DELETE", path, credentials)
        return {"vpc_endpoint_id": params["vpc_endpoint_id"], "deleted": True}

    # ---- consumption -------------------------------------------------------

    def _consumption_query(
        self, params: dict, required: tuple[str, ...], optional: tuple[str, ...]
    ) -> dict:
        query: dict[str, Any] = {}
        for key in ("from", "to", "granularity", *required):
            query[key] = _required(params, key)
        query.update(_pick(params, ("cursor", "limit", *optional)))
        for key, value in list(query.items()):
            if isinstance(value, list):
                if not value:
                    raise ExecutionError(BAD_REQUEST, f"{key} must not be empty")
                query[key] = ",".join(str(v) for v in value)
        return query

    def _get_project_consumption(self, params: dict, credentials: dict) -> dict:
        query = self._consumption_query(params, ("org_id", "metrics"), ("project_ids",))
        payload = self._request(
            "GET", "/consumption_history/v2/projects", credentials, query=query
        )
        return {
            "projects": payload.get("projects", []),
            "pagination": payload.get("pagination", {}),
        }

    def _get_branch_consumption(self, params: dict, credentials: dict) -> dict:
        query = self._consumption_query(
            params, ("org_id", "metrics", "project_ids"), ("branch_ids",)
        )
        payload = self._request(
            "GET", "/consumption_history/v2/branches", credentials, query=query
        )
        return {
            "branches": payload.get("branches", []),
            "pagination": payload.get("pagination", {}),
        }

    def _get_legacy_project_consumption(self, params: dict, credentials: dict) -> dict:
        query = self._consumption_query(
            params, (), ("org_id", "project_ids", "metrics")
        )
        payload = self._request(
            "GET", "/consumption_history/projects", credentials, query=query
        )
        return {
            "projects": payload.get("projects", []),
            "pagination": payload.get("pagination", {}),
        }

    # ---- data api ----------------------------------------------------------

    def _data_api_path(self, params: dict) -> str:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        database_name = _required(params, "database_name")
        return (
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}"
            f"/data-api/{_seg(database_name)}"
        )

    def _get_data_api(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", self._data_api_path(params), credentials)
        return {"data_api": payload}

    def _create_data_api(self, params: dict, credentials: dict) -> dict:
        path = self._data_api_path(params)
        body = _pick(
            params,
            (
                "auth_provider",
                "jwks_url",
                "provider_name",
                "jwt_audience",
                "add_default_grants",
                "skip_auth_schema",
                "settings",
            ),
        )
        payload = self._request("POST", path, credentials, json_body=body)
        return {"url": payload.get("url", "")}

    def _update_data_api(self, params: dict, credentials: dict) -> dict:
        path = self._data_api_path(params)
        settings = _required(params, "settings")
        if not isinstance(settings, dict):
            raise ExecutionError(BAD_REQUEST, "settings must be an object")
        self._request("PATCH", path, credentials, json_body={"settings": settings})
        return {"updated": True}

    def _delete_data_api(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._data_api_path(params), credentials)
        return {"deleted": True}

    # ---- realtime ----------------------------------------------------------

    def _realtime_path(self, params: dict) -> str:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        return f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/realtime"

    def _get_realtime(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", self._realtime_path(params), credentials)
        return {"realtime": payload}

    def _enable_realtime(self, params: dict, credentials: dict) -> dict:
        path = self._realtime_path(params)
        body = _pick(params, ("allowed_origins",))
        self._request("POST", path, credentials, json_body=body)
        return {"accepted": True}

    def _disable_realtime(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._realtime_path(params), credentials)
        return {"accepted": True}

    def _reveal_realtime_secret(self, params: dict, credentials: dict) -> dict:
        path = self._realtime_path(params) + "/secret"
        payload = self._request("GET", path, credentials)
        # The secret is the whole point of this capability; agents granted it
        # have been deliberately given it, same as reveal_role_password.
        return {
            "secret": payload.get("secret", ""),
            "pending": payload.get("pending", False),
        }

    def _rotate_realtime_secret(self, params: dict, credentials: dict) -> dict:
        path = self._realtime_path(params) + "/rotate_secret"
        self._request("POST", path, credentials)
        return {"accepted": True}

    # ---- logs --------------------------------------------------------------

    def _logs_path(self, params: dict) -> str:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        return f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/logs"

    def _list_log_fields(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", self._logs_path(params) + "/fields", credentials)
        return {"fields": payload.get("fields", [])}

    def _list_log_field_values(self, params: dict, credentials: dict) -> dict:
        path = self._logs_path(params)
        field_name = _required(params, "field_name")
        if params.get("since") and params.get("start_time"):
            raise ExecutionError(
                BAD_REQUEST, "since and start_time are mutually exclusive"
            )
        payload = self._request(
            "GET",
            f"{path}/fields/{_seg(field_name)}/values",
            credentials,
            query=_pick(params, ("since", "start_time", "end_time", "source", "limit")),
        )
        return {
            "values": payload.get("values", []),
            "is_truncated": payload.get("is_truncated", False),
        }

    def _query_logs(self, params: dict, credentials: dict) -> dict:
        path = self._logs_path(params)
        if params.get("since") and params.get("start_time"):
            raise ExecutionError(
                BAD_REQUEST, "since and start_time are mutually exclusive"
            )
        body = _pick(
            params,
            (
                "since",
                "start_time",
                "end_time",
                "limit",
                "cursor",
                "sort_order",
                "source",
                "service_name",
                "scope_name",
                "minimum_severity",
                "severity_text",
                "body_contains",
                "trace_id",
            ),
        )
        payload = self._request("POST", f"{path}/query", credentials, json_body=body)
        return {
            "logs": payload.get("logs", []),
            "next_cursor": payload.get("next_cursor", ""),
            "is_truncated": payload.get("is_truncated", False),
        }

    # ---- ai gateway --------------------------------------------------------

    def _get_ai_gateway(self, params: dict, credentials: dict) -> dict:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        payload = self._request(
            "GET",
            f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}/ai_gateway",
            credentials,
        )
        return {"ai_gateway": payload}

    # ---- branch credentials ------------------------------------------------

    def _branch_path(self, params: dict) -> str:
        project_id = _required(params, "project_id")
        branch_id = _required(params, "branch_id")
        return f"/projects/{_seg(project_id)}/branches/{_seg(branch_id)}"

    def _credential_path(self, params: dict) -> str:
        token_id = _required(params, "token_id")
        return f"{self._branch_path(params)}/credentials/{_seg(token_id)}"

    def _list_credentials(self, params: dict, credentials: dict) -> dict:
        path = self._branch_path(params) + "/credentials"
        payload = self._request("GET", path, credentials)
        return {"credentials": payload.get("credentials", [])}

    def _create_credential(self, params: dict, credentials: dict) -> dict:
        scopes = _required(params, "scopes")
        if not isinstance(scopes, list) or not scopes:
            raise ExecutionError(BAD_REQUEST, "scopes must be a non-empty list")
        body = {"scopes": scopes, "principal_type": "user"}
        body.update(_pick(params, ("name",)))
        path = self._branch_path(params) + "/credentials"
        payload = self._request("POST", path, credentials, json_body=body)
        # api_token and s3_secret_access_key: fetch them with reveal_credential.
        return {"credential": scrub.drop(payload, _CREDENTIAL_SECRETS)}

    def _revoke_credential(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._credential_path(params), credentials)
        return {"revoked": True}

    def _reveal_credential(self, params: dict, credentials: dict) -> dict:
        path = self._credential_path(params) + "/reveal"
        payload = self._request("POST", path, credentials)
        # The secrets are the whole point of this capability, same as
        # reveal_role_password.
        return {
            "token_id": payload.get("token_id", ""),
            "api_token": payload.get("api_token", ""),
            "s3_secret_access_key": payload.get("s3_secret_access_key", ""),
        }

    def _rotate_credential(self, params: dict, credentials: dict) -> dict:
        path = self._credential_path(params) + "/rotate"
        payload = self._request("POST", path, credentials)
        # New api_token and s3_secret_access_key: fetch them with reveal_credential.
        return {"credential": scrub.drop(payload, _CREDENTIAL_SECRETS)}

    # ---- buckets -----------------------------------------------------------

    def _bucket_path(self, params: dict) -> str:
        bucket_name = _required(params, "bucket_name")
        return f"{self._branch_path(params)}/buckets/{_seg(bucket_name)}"

    def _object_path(self, params: dict) -> str:
        object_key = _required(params, "object_key")
        return f"{self._bucket_path(params)}/objects/{_seg(object_key)}"

    def _list_buckets(self, params: dict, credentials: dict) -> dict:
        path = self._branch_path(params) + "/buckets"
        payload = self._request("GET", path, credentials)
        return {"buckets": payload.get("buckets", [])}

    def _create_bucket(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        body.update(_pick(params, ("access_level",)))
        path = self._branch_path(params) + "/buckets"
        payload = self._request("POST", path, credentials, json_body=body)
        return {"bucket": payload.get("bucket") or {}}

    def _delete_bucket(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._bucket_path(params), credentials)
        return {"deleted": True}

    def _list_bucket_objects(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("prefix", "delimiter", "cursor", "limit"))
        payload = self._request(
            "GET", self._bucket_path(params) + "/objects", credentials, query=query
        )
        return {
            "objects": payload.get("objects", []),
            "folders": payload.get("folders", []),
            "prefix": payload.get("prefix", ""),
            "next_cursor": payload.get("next_cursor", ""),
            "is_truncated": payload.get("is_truncated", False),
        }

    def _delete_bucket_object(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._object_path(params), credentials)
        return {"deleted": True}

    def _delete_bucket_objects_by_prefix(self, params: dict, credentials: dict) -> dict:
        prefix = _required(params, "prefix")
        if not str(prefix).endswith("/"):
            raise ExecutionError(BAD_REQUEST, "prefix must end with /")
        payload = self._request(
            "DELETE",
            self._bucket_path(params) + "/objects-by-prefix",
            credentials,
            query={"prefix": prefix},
        )
        return {"deleted": payload.get("deleted", 0)}

    def _presign_bucket_object(self, params: dict, credentials: dict) -> dict:
        body = {"operation": _required(params, "operation")}
        body.update(_pick(params, ("content_type", "expires_in_seconds")))
        path = self._object_path(params) + "/presign"
        payload = self._request("POST", path, credentials, json_body=body)
        return {
            "url": payload.get("url", ""),
            "method": payload.get("method", ""),
            "headers": payload.get("headers") or {},
            "expires_at": payload.get("expires_at", ""),
        }

    # ---- functions ---------------------------------------------------------

    def _function_path(self, params: dict) -> str:
        slug = _required(params, "slug")
        return f"{self._branch_path(params)}/functions/{_seg(slug)}"

    def _list_functions(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("cursor", "limit"))
        payload = self._request(
            "GET", self._branch_path(params) + "/functions", credentials, query=query
        )
        return {
            "functions": payload.get("functions", []),
            "pagination": payload.get("pagination", {}),
        }

    def _get_function(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", self._function_path(params), credentials)
        return {"function": payload.get("function") or {}}

    def _update_function(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        payload = self._request(
            "PATCH", self._function_path(params), credentials, json_body=body
        )
        return {"function": payload.get("function") or {}}

    def _delete_function(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._function_path(params), credentials)
        return {"deleted": True}

    def _deploy_function(self, params: dict, credentials: dict) -> dict:
        form: dict[str, tuple[None, str]] = {}
        environment = params.get("environment")
        if environment is not None:
            if not isinstance(environment, dict) or not all(
                isinstance(v, str) for v in environment.values()
            ):
                raise ExecutionError(
                    BAD_REQUEST, "environment must map names to string values"
                )
            form["environment"] = (None, json.dumps(environment))
        if params.get("runtime"):
            form["runtime"] = (None, str(params["runtime"]))
        if not form:
            raise ExecutionError(BAD_REQUEST, "provide environment or runtime")
        path = self._function_path(params) + "/deployments"
        payload = self._request("POST", path, credentials, files=form)
        return {"deployment": payload.get("deployment") or {}}

    # ---- triggers ----------------------------------------------------------

    def _trigger_path(self, params: dict) -> str:
        trigger_id = _required(params, "trigger_id")
        return f"{self._branch_path(params)}/triggers/{_seg(trigger_id)}"

    def _trigger_body(self, params: dict) -> dict:
        trigger_type = _required(params, "type")
        body = {"type": trigger_type}
        body.update(
            _pick(params, ("function_slug", "name", "function_path", "enabled"))
        )
        if params.get("cron"):
            if trigger_type != "schedule":
                raise ExecutionError(BAD_REQUEST, "cron needs type schedule")
            body["schedule"] = {"cron": params["cron"]}
        if params.get("bucket_name"):
            if trigger_type != "storage_object_created":
                raise ExecutionError(
                    BAD_REQUEST, "bucket_name needs type storage_object_created"
                )
            match = {"bucket_name": params["bucket_name"]}
            match.update(_pick(params, ("prefix",)))
            body["storage_object_created"] = match
        elif params.get("prefix"):
            raise ExecutionError(BAD_REQUEST, "prefix needs bucket_name")
        return body

    def _list_triggers(self, params: dict, credentials: dict) -> dict:
        path = self._branch_path(params) + "/triggers"
        payload = self._request("GET", path, credentials)
        return {"triggers": payload.get("triggers", [])}

    def _get_trigger(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", self._trigger_path(params), credentials)
        return {"trigger": payload.get("trigger") or {}}

    def _create_trigger(self, params: dict, credentials: dict) -> dict:
        body = self._trigger_body(params)
        _required(body, "function_slug")
        _required(body, "name")
        if body["type"] == "schedule" and "schedule" not in body:
            raise ExecutionError(BAD_REQUEST, "schedule triggers need cron")
        if (
            body["type"] == "storage_object_created"
            and "storage_object_created" not in body
        ):
            raise ExecutionError(BAD_REQUEST, "storage triggers need bucket_name")
        path = self._branch_path(params) + "/triggers"
        payload = self._request("POST", path, credentials, json_body=body)
        return {"trigger": payload.get("trigger") or {}}

    def _update_trigger(self, params: dict, credentials: dict) -> dict:
        body = self._trigger_body(params)
        if len(body) < 2:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        payload = self._request(
            "PATCH", self._trigger_path(params), credentials, json_body=body
        )
        return {"trigger": payload.get("trigger") or {}}

    def _delete_trigger(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._trigger_path(params), credentials)
        return {"deleted": True}

    # ---- custom domains ----------------------------------------------------

    def _list_custom_domains(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("cursor", "limit"))
        payload = self._request(
            "GET",
            self._branch_path(params) + "/custom-domains",
            credentials,
            query=query,
        )
        return {
            "custom_domains": payload.get("custom_domains", []),
            "pagination": payload.get("pagination", {}),
        }

    def _register_custom_domain(self, params: dict, credentials: dict) -> dict:
        body = {
            "domain": _required(params, "domain"),
            "entity_type": "function",
            "entity_id": _required(params, "function_slug"),
        }
        path = self._branch_path(params) + "/custom-domains"
        payload = self._request("POST", path, credentials, json_body=body)
        return {"custom_domain": payload}

    def _delete_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain = _required(params, "domain")
        path = f"{self._branch_path(params)}/custom-domains/{_seg(domain)}"
        self._request("DELETE", path, credentials)
        return {"deleted": True}

    # ---- neon auth ---------------------------------------------------------

    def _neon_auth_path(self, params: dict) -> str:
        return self._branch_path(params) + "/auth"

    def _neon_auth_get(self, params: dict, credentials: dict, suffix: str) -> Any:
        return self._request("GET", self._neon_auth_path(params) + suffix, credentials)

    def _neon_auth_patch(
        self, params: dict, credentials: dict, suffix: str, keys: tuple[str, ...]
    ) -> Any:
        body = _pick(params, keys)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        path = self._neon_auth_path(params) + suffix
        return self._request("PATCH", path, credentials, json_body=body)

    def _get_neon_auth(self, params: dict, credentials: dict) -> dict:
        return {"neon_auth": self._neon_auth_get(params, credentials, "")}

    def _enable_neon_auth(self, params: dict, credentials: dict) -> dict:
        body = {"auth_provider": _required(params, "auth_provider")}
        body.update(_pick(params, ("database_name",)))
        path = self._neon_auth_path(params)
        payload = self._request("POST", path, credentials, json_body=body)
        # secret_server_key is the auth provider's server SDK secret.
        return {"neon_auth": scrub.drop(payload, ["secret_server_key"])}

    def _disable_neon_auth(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("delete_data",))
        path = self._neon_auth_path(params)
        self._request("DELETE", path, credentials, json_body=body)
        return {"disabled": True}

    def _list_neon_auth_domains(self, params: dict, credentials: dict) -> dict:
        payload = self._neon_auth_get(params, credentials, "/domains")
        return {"domains": payload.get("domains", [])}

    def _add_neon_auth_domain(self, params: dict, credentials: dict) -> dict:
        body = {
            "domain": _required(params, "domain"),
            "auth_provider": _required(params, "auth_provider"),
        }
        path = self._neon_auth_path(params) + "/domains"
        self._request("POST", path, credentials, json_body=body)
        return {"added": True}

    def _delete_neon_auth_domains(self, params: dict, credentials: dict) -> dict:
        domains = _required(params, "domains")
        if not isinstance(domains, list) or not domains:
            raise ExecutionError(BAD_REQUEST, "domains must be a non-empty list")
        body = {
            "auth_provider": _required(params, "auth_provider"),
            "domains": [{"domain": d} for d in domains],
        }
        path = self._neon_auth_path(params) + "/domains"
        self._request("DELETE", path, credentials, json_body=body)
        return {"deleted": True}

    def _create_neon_auth_user(self, params: dict, credentials: dict) -> dict:
        body = {"email": _required(params, "email")}
        body.update(_pick(params, ("name",)))
        path = self._neon_auth_path(params) + "/users"
        payload = self._request("POST", path, credentials, json_body=body)
        return {"id": payload.get("id", "")}

    def _neon_auth_user_path(self, params: dict) -> str:
        user_id = _required(params, "auth_user_id")
        return f"{self._neon_auth_path(params)}/users/{_seg(user_id)}"

    def _delete_neon_auth_user(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._neon_auth_user_path(params), credentials)
        return {"deleted": True}

    def _set_neon_auth_user_roles(self, params: dict, credentials: dict) -> dict:
        roles = _required(params, "roles")
        if not isinstance(roles, list) or not roles:
            raise ExecutionError(BAD_REQUEST, "roles must be a non-empty list")
        path = self._neon_auth_user_path(params) + "/role"
        payload = self._request("PUT", path, credentials, json_body={"roles": roles})
        return {"id": payload.get("id", "")}

    def _list_neon_auth_oauth_providers(self, params: dict, credentials: dict) -> dict:
        payload = self._neon_auth_get(params, credentials, "/oauth_providers")
        # client_secret is the OAuth app secret the user configured.
        return {
            "providers": [
                scrub.drop(p, ["client_secret"]) for p in payload.get("providers") or []
            ]
        }

    def _add_neon_auth_oauth_provider(self, params: dict, credentials: dict) -> dict:
        body = {"id": _required(params, "provider_id")}
        body.update(_pick(params, _OAUTH_PROVIDER_FIELDS))
        path = self._neon_auth_path(params) + "/oauth_providers"
        payload = self._request("POST", path, credentials, json_body=body)
        # client_secret echoes the OAuth app secret back.
        return {"provider": scrub.drop(payload, ["client_secret"])}

    def _neon_auth_provider_path(self, params: dict) -> str:
        provider_id = _required(params, "provider_id")
        return f"{self._neon_auth_path(params)}/oauth_providers/{_seg(provider_id)}"

    def _update_neon_auth_oauth_provider(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, _OAUTH_PROVIDER_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        path = self._neon_auth_provider_path(params)
        payload = self._request("PATCH", path, credentials, json_body=body)
        # client_secret echoes the OAuth app secret back.
        return {"provider": scrub.drop(payload, ["client_secret"])}

    def _delete_neon_auth_oauth_provider(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._neon_auth_provider_path(params), credentials)
        return {"deleted": True}

    def _get_neon_auth_email_password(self, params: dict, credentials: dict) -> dict:
        payload = self._neon_auth_get(params, credentials, "/email_and_password")
        return {"email_and_password": payload}

    def _update_neon_auth_email_password(self, params: dict, credentials: dict) -> dict:
        payload = self._neon_auth_patch(
            params, credentials, "/email_and_password", _EMAIL_PASSWORD_FIELDS
        )
        return {"email_and_password": payload}

    def _get_neon_auth_email_provider(self, params: dict, credentials: dict) -> dict:
        payload = self._neon_auth_get(params, credentials, "/email_provider")
        # password is the SMTP login password.
        return {"email_provider": scrub.drop(payload, ["password"])}

    def _update_neon_auth_email_provider(self, params: dict, credentials: dict) -> dict:
        body = {"type": _required(params, "type")}
        body.update(
            _pick(
                params,
                (
                    "host",
                    "port",
                    "username",
                    "password",
                    "sender_email",
                    "sender_name",
                ),
            )
        )
        path = self._neon_auth_path(params) + "/email_provider"
        payload = self._request("PATCH", path, credentials, json_body=body)
        # password is the SMTP login password.
        return {"email_provider": scrub.drop(payload, ["password"])}

    def _test_neon_auth_email_provider(self, params: dict, credentials: dict) -> dict:
        body = {"recipient_email": _required(params, "recipient_email")}
        path = self._neon_auth_path(params) + "/email_provider/test"
        payload = self._request("POST", path, credentials, json_body=body)
        return {
            "success": payload.get("success", False),
            "error_message": payload.get("error_message", ""),
        }

    def _get_neon_auth_allow_localhost(self, params: dict, credentials: dict) -> dict:
        payload = self._neon_auth_get(params, credentials, "/allow_localhost")
        return {"allow_localhost": payload.get("allow_localhost", False)}

    def _set_neon_auth_allow_localhost(self, params: dict, credentials: dict) -> dict:
        allow = _required(params, "allow_localhost")
        path = self._neon_auth_path(params) + "/allow_localhost"
        payload = self._request(
            "PATCH", path, credentials, json_body={"allow_localhost": allow}
        )
        return {"allow_localhost": payload.get("allow_localhost", allow)}

    def _get_neon_auth_plugins(self, params: dict, credentials: dict) -> dict:
        payload = self._neon_auth_get(params, credentials, "/plugins")
        # oauth_providers[].client_secret and email_provider.password are secrets.
        plugins = dict(payload)
        if "oauth_providers" in plugins:
            plugins["oauth_providers"] = [
                scrub.drop(p, ["client_secret"])
                for p in plugins.get("oauth_providers") or []
            ]
        if "email_provider" in plugins:
            plugins["email_provider"] = scrub.drop(
                plugins["email_provider"], ["password"]
            )
        return {"plugins": plugins}

    def _update_neon_auth_organization_plugin(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._neon_auth_patch(
            params,
            credentials,
            "/plugins/organization",
            (
                "enabled",
                "organization_limit",
                "membership_limit",
                "creator_role",
                "send_invitation_email",
            ),
        )
        return {"organization": payload}

    def _update_neon_auth_magic_link_plugin(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._neon_auth_patch(
            params,
            credentials,
            "/plugins/magic-link",
            ("enabled", "expires_in", "disable_sign_up"),
        )
        return {"magic_link": payload}

    def _get_neon_auth_phone_number_plugin(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._neon_auth_get(params, credentials, "/plugins/phone-number")
        return {"phone_number": payload}

    def _update_neon_auth_phone_number_plugin(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._neon_auth_patch(
            params,
            credentials,
            "/plugins/phone-number",
            ("enabled", "otp_expires_in"),
        )
        return {"phone_number": payload}

    def _get_neon_auth_oauth_provider_plugin(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._neon_auth_get(params, credentials, "/plugins/oauth-provider")
        return {"oauth_provider": payload}

    def _update_neon_auth_oauth_provider_plugin(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _pick(params, ("enabled", "login_page", "consent_page", "mcp"))
        if params.get("resources") is not None:
            body["resources"] = [{"identifier": r} for r in params["resources"]]
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        path = self._neon_auth_path(params) + "/plugins/oauth-provider"
        payload = self._request("PATCH", path, credentials, json_body=body)
        return {"oauth_provider": payload}

    def _neon_auth_client_path(self, params: dict) -> str:
        client_id = _required(params, "client_id")
        return (
            f"{self._neon_auth_path(params)}/oauth-provider/clients/{_seg(client_id)}"
        )

    def _list_neon_auth_oauth_clients(self, params: dict, credentials: dict) -> dict:
        payload = self._neon_auth_get(params, credentials, "/oauth-provider/clients")
        return {"clients": payload.get("clients", [])}

    def _create_neon_auth_oauth_client(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "type": _required(params, "type"),
            "redirect_uris": _required(params, "redirect_uris"),
            "resources": _required(params, "resources"),
        }
        body.update(_pick(params, ("skip_consent",)))
        path = self._neon_auth_path(params) + "/oauth-provider/clients"
        payload = self._request("POST", path, credentials, json_body=body)
        # client_secret: get one with rotate_neon_auth_oauth_client_secret.
        return {"client": scrub.drop(payload, ["client_secret"])}

    def _get_neon_auth_oauth_client(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", self._neon_auth_client_path(params), credentials)
        return {"client": scrub.drop(payload, ["client_secret"])}

    def _update_neon_auth_oauth_client(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params, ("name", "redirect_uris", "skip_consent", "disabled", "resources")
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        payload = self._request(
            "PATCH", self._neon_auth_client_path(params), credentials, json_body=body
        )
        return {"client": scrub.drop(payload, ["client_secret"])}

    def _delete_neon_auth_oauth_client(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._neon_auth_client_path(params), credentials)
        return {"deleted": True}

    def _rotate_neon_auth_oauth_client_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._neon_auth_client_path(params) + "/rotate_secret"
        payload = self._request("POST", path, credentials)
        # The new secret is the whole point of this capability, same as
        # reveal_role_password.
        return {
            "client_id": payload.get("client_id", ""),
            "client_secret": payload.get("client_secret", ""),
        }

    def _get_neon_auth_webhooks(self, params: dict, credentials: dict) -> dict:
        return {"webhooks": self._neon_auth_get(params, credentials, "/webhooks")}

    def _set_neon_auth_webhooks(self, params: dict, credentials: dict) -> dict:
        body = {"enabled": _required(params, "enabled")}
        body.update(_pick(params, ("webhook_url", "enabled_events", "timeout_seconds")))
        path = self._neon_auth_path(params) + "/webhooks"
        payload = self._request("PUT", path, credentials, json_body=body)
        return {"webhooks": payload}


# ---- module helpers --------------------------------------------------------


_CREDENTIAL_SECRETS = ["api_token", "s3_secret_access_key"]

_OAUTH_PROVIDER_FIELDS = (
    "client_id",
    "client_secret",
    "microsoft_tenant_id",
    "apple_team_id",
    "apple_key_id",
)

_EMAIL_PASSWORD_FIELDS = (
    "enabled",
    "email_verification_method",
    "require_email_verification",
    "auto_sign_in_after_verification",
    "send_verification_email_on_sign_up",
    "send_verification_email_on_sign_in",
    "disable_sign_up",
)


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


# INVALID_TOKEN is re-exported for tests/static analysis even though the
# HTTPClient does the mapping for us.
_ = INVALID_TOKEN
