"""Render REST API (v1) provider adapter -- pure business logic.

Capability map:
    Services:    list_services, get_service, create_service, update_service,
                 delete_service, restart_service, suspend_service,
                 resume_service, scale_service, list_instances,
                 list_service_events, get_event, get_outbound_ips,
                 purge_cache, preview_service, update_autoscaling,
                 delete_autoscaling, run_cron_job, cancel_cron_job_run
    Deploys:     list_deploys, get_deploy, trigger_deploy, cancel_deploy,
                 rollback_deploy
    Env:         list_env_vars, update_env_vars, get_env_var, set_env_var,
                 delete_env_var, list_secret_files, update_secret_files,
                 get_secret_file, set_secret_file, delete_secret_file
    Env groups:  list_env_groups, get_env_group, create_env_group,
                 update_env_group, delete_env_group, link_env_group,
                 unlink_env_group, get/set/delete_env_group_env_var,
                 get/set/delete_env_group_secret_file
    Headers:     list_headers, add_header, replace_headers, delete_header
    Routes:      list_routes, add_route, replace_routes,
                 update_route_priority, delete_route
    Domains:     list_custom_domains, add_custom_domain, get_custom_domain,
                 delete_custom_domain, verify_custom_domain
    Jobs:        run_job, list_jobs, get_job, cancel_job
    Postgres:    list_postgres, get_postgres, create_postgres,
                 update_postgres, delete_postgres, restart_postgres,
                 suspend_postgres, resume_postgres, get_postgres_connection,
                 list/create/delete_postgres_user(s), list_postgres_exports,
                 create_postgres_export, failover_postgres,
                 get_postgres_recovery, recover_postgres,
                 list_postgres_processes, list_postgres_top_queries,
                 list_postgres_sizes, list_postgres_table_scans
    Key-Value:   list_key_value, get_key_value, create_key_value,
                 update_key_value, delete_key_value, suspend_key_value,
                 resume_key_value, get_key_value_connection
    Disks:       list_disks, get_disk, add_disk, update_disk, delete_disk,
                 list_disk_snapshots, restore_disk_snapshot
    Projects:    list/get/create/update/delete_project(s),
                 list/get/create/update/delete_environment(s),
                 add_environment_resources, remove_environment_resources
    Workspaces:  list_owners (also reused for verify), get_owner, get_user,
                 list_owner_members, update_owner_member,
                 remove_owner_member, list_owner_audit_logs,
                 list_organization_audit_logs
    Webhooks:    list/get/create/update/delete_webhook(s),
                 list_webhook_events
    Registry:    list/get/create/update/delete_registry_credential(s)
    Notify:      get/update_notification_settings,
                 list_notification_overrides,
                 get/update_notification_override
    Maintenance: list_maintenance, get_maintenance, update_maintenance,
                 trigger_maintenance
    Logs:        fetch_logs, list_log_values, get/update/delete_owner_log_stream,
                 list_log_stream_overrides,
                 get/update/delete_log_stream_override
    Metrics:     get_metrics, list_metric_filter_values,
                 get/upsert/delete_metrics_stream
    Network:     list/get/create/update/delete_dedicated_ip(s)
    Blueprints:  list_blueprints, get_blueprint, update_blueprint,
                 disconnect_blueprint, list_blueprint_syncs, validate_blueprint
    Builds:      list/get/create/update/delete_build_source(s), list_builds,
                 get_build, trigger_build, list/update_build_source_env_vars,
                 get/set/delete_build_source_env_var,
                 list/update_build_source_secret_files,
                 get/set/delete_build_source_secret_file,
                 link/unlink_build_source_env_group
    Workflows:   list/get/create/update/delete_workflow(s),
                 list_workflow_versions, get_workflow_version,
                 deploy_workflow_version, list_tasks, get_task,
                 list_task_runs, get_task_run, run_task, cancel_task_run

Notes:
    - Auth is a single API key sent as ``Authorization: Bearer <key>``.
      Render has no OAuth scopes, so capability ``required_scopes`` are
      advisory grouping hints only.
    - List endpoints use cursor pagination (``limit`` + ``cursor`` query
      params) and return an array of ``{<resource>: {...}, "cursor": "..."}``
      envelopes. The adapter unwraps the resource objects and surfaces the
      last item's cursor as ``next_cursor``.
    - Several read endpoints echo the user's secrets: env var values, secret
      file contents, and database connection strings (which embed passwords).
      The adapter masks them so an agent with a narrow read capability cannot
      extract a credential and act against Render -- or the database -- outside
      the gateway. The same applies to webhook signing secrets, registry
      auth tokens, log/metrics sink tokens and Postgres export URLs.
"""

import uuid
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.render.com/v1"

_TIME_FILTERS = ("createdBefore", "createdAfter", "updatedBefore", "updatedAfter")

_ENVIRONMENT_FIELDS = ("protectedStatus", "networkIsolationEnabled", "ipAllowList")

_LOG_FILTERS = (
    "startTime",
    "endTime",
    "direction",
    "instance",
    "host",
    "statusCode",
    "method",
    "task",
    "taskRun",
    "sandbox",
    "level",
    "type",
    "text",
    "path",
    "limit",
)

# Connection-string fields returned by */connection-info endpoints. Each embeds
# the database password, so an agent reading them could connect to the user's
# database directly, bypassing the gateway. Masked, not dropped, so the agent
# can still tell which instance it is looking at.
_CONNECTION_SECRET_FIELDS = (
    "externalConnectionString",
    "internalConnectionString",
    "psqlCommand",
    "cliCommand",
    "redisCLICommand",
    "password",
)


class RenderAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # services
            "render.list_services": self._list_services,
            "render.get_service": self._get_service,
            "render.create_service": self._create_service,
            "render.update_service": self._update_service,
            "render.delete_service": self._delete_service,
            "render.restart_service": self._restart_service,
            "render.suspend_service": self._suspend_service,
            "render.resume_service": self._resume_service,
            "render.scale_service": self._scale_service,
            # deploys
            "render.list_deploys": self._list_deploys,
            "render.get_deploy": self._get_deploy,
            "render.trigger_deploy": self._trigger_deploy,
            "render.cancel_deploy": self._cancel_deploy,
            "render.rollback_deploy": self._rollback_deploy,
            # env
            "render.list_env_vars": self._list_env_vars,
            "render.update_env_vars": self._update_env_vars,
            "render.list_secret_files": self._list_secret_files,
            # env groups
            "render.list_env_groups": self._list_env_groups,
            "render.get_env_group": self._get_env_group,
            "render.create_env_group": self._create_env_group,
            "render.update_env_group": self._update_env_group,
            "render.delete_env_group": self._delete_env_group,
            "render.link_env_group": self._link_env_group,
            "render.unlink_env_group": self._unlink_env_group,
            # domains
            "render.list_custom_domains": self._list_custom_domains,
            "render.add_custom_domain": self._add_custom_domain,
            "render.get_custom_domain": self._get_custom_domain,
            "render.delete_custom_domain": self._delete_custom_domain,
            "render.verify_custom_domain": self._verify_custom_domain,
            # jobs
            "render.run_job": self._run_job,
            "render.list_jobs": self._list_jobs,
            "render.get_job": self._get_job,
            "render.cancel_job": self._cancel_job,
            # postgres
            "render.list_postgres": self._list_postgres,
            "render.get_postgres": self._get_postgres,
            "render.create_postgres": self._create_postgres,
            "render.update_postgres": self._update_postgres,
            "render.delete_postgres": self._delete_postgres,
            "render.restart_postgres": self._restart_postgres,
            "render.suspend_postgres": self._suspend_postgres,
            "render.resume_postgres": self._resume_postgres,
            "render.get_postgres_connection": self._get_postgres_connection,
            # key-value
            "render.list_key_value": self._list_key_value,
            "render.get_key_value": self._get_key_value,
            "render.create_key_value": self._create_key_value,
            "render.update_key_value": self._update_key_value,
            "render.delete_key_value": self._delete_key_value,
            "render.suspend_key_value": self._suspend_key_value,
            "render.resume_key_value": self._resume_key_value,
            "render.get_key_value_connection": self._get_key_value_connection,
            # disks
            "render.list_disks": self._list_disks,
            "render.get_disk": self._get_disk,
            "render.add_disk": self._add_disk,
            "render.update_disk": self._update_disk,
            "render.delete_disk": self._delete_disk,
            # logs / metrics / owners
            "render.fetch_logs": self._fetch_logs,
            "render.get_metrics": self._get_metrics,
            "render.list_owners": self._list_owners,
            "render.list_instances": self._list_instances,
            "render.list_service_events": self._list_service_events,
            "render.get_event": self._get_event,
            "render.get_outbound_ips": self._get_outbound_ips,
            "render.purge_cache": self._purge_cache,
            "render.preview_service": self._preview_service,
            "render.update_autoscaling": self._update_autoscaling,
            "render.delete_autoscaling": self._delete_autoscaling,
            "render.run_cron_job": self._run_cron_job,
            "render.cancel_cron_job_run": self._cancel_cron_job_run,
            "render.get_env_var": self._get_env_var,
            "render.set_env_var": self._set_env_var,
            "render.delete_env_var": self._delete_env_var,
            "render.get_secret_file": self._get_secret_file,
            "render.set_secret_file": self._set_secret_file,
            "render.delete_secret_file": self._delete_secret_file,
            "render.update_secret_files": self._update_secret_files,
            "render.get_env_group_env_var": self._get_env_group_env_var,
            "render.set_env_group_env_var": self._set_env_group_env_var,
            "render.delete_env_group_env_var": self._delete_env_group_env_var,
            "render.get_env_group_secret_file": self._get_env_group_secret_file,
            "render.set_env_group_secret_file": self._set_env_group_secret_file,
            "render.delete_env_group_secret_file": self._delete_env_group_secret_file,
            "render.list_headers": self._list_headers,
            "render.add_header": self._add_header,
            "render.replace_headers": self._replace_headers,
            "render.delete_header": self._delete_header,
            "render.list_routes": self._list_routes,
            "render.add_route": self._add_route,
            "render.replace_routes": self._replace_routes,
            "render.update_route_priority": self._update_route_priority,
            "render.delete_route": self._delete_route,
            "render.list_postgres_users": self._list_postgres_users,
            "render.create_postgres_user": self._create_postgres_user,
            "render.delete_postgres_user": self._delete_postgres_user,
            "render.list_postgres_exports": self._list_postgres_exports,
            "render.create_postgres_export": self._create_postgres_export,
            "render.failover_postgres": self._failover_postgres,
            "render.get_postgres_recovery": self._get_postgres_recovery,
            "render.recover_postgres": self._recover_postgres,
            "render.list_postgres_processes": self._list_postgres_processes,
            "render.list_postgres_top_queries": self._list_postgres_top_queries,
            "render.list_postgres_sizes": self._list_postgres_sizes,
            "render.list_postgres_table_scans": self._list_postgres_table_scans,
            "render.list_disk_snapshots": self._list_disk_snapshots,
            "render.restore_disk_snapshot": self._restore_disk_snapshot,
            "render.list_projects": self._list_projects,
            "render.get_project": self._get_project,
            "render.create_project": self._create_project,
            "render.update_project": self._update_project,
            "render.delete_project": self._delete_project,
            "render.list_environments": self._list_environments,
            "render.get_environment": self._get_environment,
            "render.create_environment": self._create_environment,
            "render.update_environment": self._update_environment,
            "render.delete_environment": self._delete_environment,
            "render.add_environment_resources": self._add_environment_resources,
            "render.remove_environment_resources": self._remove_environment_resources,
            "render.get_user": self._get_user,
            "render.get_owner": self._get_owner,
            "render.list_owner_members": self._list_owner_members,
            "render.update_owner_member": self._update_owner_member,
            "render.remove_owner_member": self._remove_owner_member,
            "render.list_owner_audit_logs": self._list_owner_audit_logs,
            "render.list_organization_audit_logs": self._list_organization_audit_logs,
            "render.list_webhooks": self._list_webhooks,
            "render.get_webhook": self._get_webhook,
            "render.create_webhook": self._create_webhook,
            "render.update_webhook": self._update_webhook,
            "render.delete_webhook": self._delete_webhook,
            "render.list_webhook_events": self._list_webhook_events,
            "render.list_registry_credentials": self._list_registry_credentials,
            "render.get_registry_credential": self._get_registry_credential,
            "render.create_registry_credential": self._create_registry_credential,
            "render.update_registry_credential": self._update_registry_credential,
            "render.delete_registry_credential": self._delete_registry_credential,
            "render.get_notification_settings": self._get_notification_settings,
            "render.update_notification_settings": self._update_notification_settings,
            "render.list_notification_overrides": self._list_notification_overrides,
            "render.get_notification_override": self._get_notification_override,
            "render.update_notification_override": self._update_notification_override,
            "render.list_maintenance": self._list_maintenance,
            "render.get_maintenance": self._get_maintenance,
            "render.update_maintenance": self._update_maintenance,
            "render.trigger_maintenance": self._trigger_maintenance,
            "render.list_log_values": self._list_log_values,
            "render.get_owner_log_stream": self._get_owner_log_stream,
            "render.update_owner_log_stream": self._update_owner_log_stream,
            "render.delete_owner_log_stream": self._delete_owner_log_stream,
            "render.list_log_stream_overrides": self._list_log_stream_overrides,
            "render.get_log_stream_override": self._get_log_stream_override,
            "render.update_log_stream_override": self._update_log_stream_override,
            "render.delete_log_stream_override": self._delete_log_stream_override,
            "render.list_metric_filter_values": self._list_metric_filter_values,
            "render.get_metrics_stream": self._get_metrics_stream,
            "render.upsert_metrics_stream": self._upsert_metrics_stream,
            "render.delete_metrics_stream": self._delete_metrics_stream,
            "render.list_dedicated_ips": self._list_dedicated_ips,
            "render.get_dedicated_ip": self._get_dedicated_ip,
            "render.create_dedicated_ip": self._create_dedicated_ip,
            "render.update_dedicated_ip": self._update_dedicated_ip,
            "render.delete_dedicated_ip": self._delete_dedicated_ip,
            "render.list_blueprints": self._list_blueprints,
            "render.get_blueprint": self._get_blueprint,
            "render.update_blueprint": self._update_blueprint,
            "render.disconnect_blueprint": self._disconnect_blueprint,
            "render.list_blueprint_syncs": self._list_blueprint_syncs,
            "render.validate_blueprint": self._validate_blueprint,
            "render.list_build_sources": self._list_build_sources,
            "render.get_build_source": self._get_build_source,
            "render.create_build_source": self._create_build_source,
            "render.update_build_source": self._update_build_source,
            "render.delete_build_source": self._delete_build_source,
            "render.list_builds": self._list_builds,
            "render.get_build": self._get_build,
            "render.trigger_build": self._trigger_build,
            "render.list_build_source_env_vars": self._list_build_source_env_vars,
            "render.update_build_source_env_vars": self._update_build_source_env_vars,
            "render.get_build_source_env_var": self._get_build_source_env_var,
            "render.set_build_source_env_var": self._set_build_source_env_var,
            "render.delete_build_source_env_var": self._delete_build_source_env_var,
            "render.list_build_source_secret_files": (
                self._list_build_source_secret_files
            ),
            "render.update_build_source_secret_files": (
                self._update_build_source_secret_files
            ),
            "render.get_build_source_secret_file": self._get_build_source_secret_file,
            "render.set_build_source_secret_file": self._set_build_source_secret_file,
            "render.delete_build_source_secret_file": (
                self._delete_build_source_secret_file
            ),
            "render.link_build_source_env_group": self._link_build_source_env_group,
            "render.unlink_build_source_env_group": (
                self._unlink_build_source_env_group
            ),
            "render.list_workflows": self._list_workflows,
            "render.get_workflow": self._get_workflow,
            "render.create_workflow": self._create_workflow,
            "render.update_workflow": self._update_workflow,
            "render.delete_workflow": self._delete_workflow,
            "render.list_workflow_versions": self._list_workflow_versions,
            "render.get_workflow_version": self._get_workflow_version,
            "render.deploy_workflow_version": self._deploy_workflow_version,
            "render.list_tasks": self._list_tasks,
            "render.get_task": self._get_task,
            "render.list_task_runs": self._list_task_runs,
            "render.get_task_run": self._get_task_run,
            "render.run_task": self._run_task,
            "render.cancel_task_run": self._cancel_task_run,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "render.list_owners", credentials, params={"limit": 1}
        )

    # ---- request plumbing --------------------------------------------------

    def _auth_headers(self, credentials: dict) -> dict:
        token = credentials.get("api_key") or credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def _request_json(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        json_body: Any = None,
        query: Optional[dict] = None,
        form: Optional[dict] = None,
        files: Optional[dict] = None,
    ) -> Any:
        headers = self._auth_headers(credentials)
        http = self._http_factory()
        kwargs: dict = {"headers": headers}
        if json_body is not None:
            kwargs["json"] = json_body
        if files is not None:
            headers.pop("Content-Type")
            kwargs["data"] = form or {}
            kwargs["files"] = files
        if query:
            kwargs["params"] = {k: v for k, v in query.items() if v is not None}
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else None

    def _paginate(self, params: dict) -> dict:
        """Build the cursor-pagination query from caller params."""
        return _pick(params, ("limit", "cursor"))

    def _list(
        self,
        path: str,
        credentials: dict,
        resource_key: str,
        result_key: str,
        *,
        query: Optional[dict] = None,
    ) -> dict:
        body = self._request_json("GET", path, credentials, query=query)
        items = _unwrap(body, resource_key)
        return {result_key: items, "next_cursor": _last_cursor(body)}

    # ---- services ----------------------------------------------------------

    def _list_services(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(
            _pick(params, ("name", "type", "env", "region", "suspended", "ownerId"))
        )
        return self._list("/services", credentials, "service", "services", query=query)

    def _get_service(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        return {"service": self._request_json("GET", f"/services/{sid}", credentials)}

    def _create_service(self, params: dict, credentials: dict) -> dict:
        spec = _required(params, "spec")
        if not isinstance(spec, dict):
            raise ExecutionError(BAD_REQUEST, "spec must be an object")
        return {
            "service": self._request_json(
                "POST", "/services", credentials, json_body=spec
            )
        }

    def _update_service(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        updates = _required(params, "updates")
        if not isinstance(updates, dict):
            raise ExecutionError(BAD_REQUEST, "updates must be an object")
        return {
            "service": self._request_json(
                "PATCH", f"/services/{sid}", credentials, json_body=updates
            )
        }

    def _delete_service(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        self._request_json("DELETE", f"/services/{sid}", credentials)
        return {"deleted": True, "service_id": sid}

    def _restart_service(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        self._request_json("POST", f"/services/{sid}/restart", credentials)
        return {"restarted": True, "service_id": sid}

    def _suspend_service(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        self._request_json("POST", f"/services/{sid}/suspend", credentials)
        return {"suspended": True, "service_id": sid}

    def _resume_service(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        self._request_json("POST", f"/services/{sid}/resume", credentials)
        return {"resumed": True, "service_id": sid}

    def _scale_service(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        num = _required(params, "num_instances")
        return {
            "service": self._request_json(
                "POST",
                f"/services/{sid}/scale",
                credentials,
                json_body={"numInstances": num},
            )
        }

    # ---- deploys -----------------------------------------------------------

    def _list_deploys(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        return self._list(
            f"/services/{sid}/deploys",
            credentials,
            "deploy",
            "deploys",
            query=self._paginate(params),
        )

    def _get_deploy(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        did = _path_id(params, "deploy_id")
        return {
            "deploy": self._request_json(
                "GET", f"/services/{sid}/deploys/{did}", credentials
            )
        }

    def _trigger_deploy(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        payload = _pick(
            params, ("clearCache", "commitId", "imageUrl", "buildId", "deployMode")
        )
        return {
            "deploy": self._request_json(
                "POST", f"/services/{sid}/deploys", credentials, json_body=payload
            )
        }

    def _cancel_deploy(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        did = _path_id(params, "deploy_id")
        return {
            "deploy": self._request_json(
                "POST", f"/services/{sid}/deploys/{did}/cancel", credentials
            )
        }

    def _rollback_deploy(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        did = _path_id(params, "deploy_id")
        return {
            "deploy": self._request_json(
                "POST",
                f"/services/{sid}/rollback",
                credentials,
                json_body={"deployId": did},
            )
        }

    # ---- env vars / secret files -------------------------------------------

    def _list_env_vars(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        body = self._request_json(
            "GET",
            f"/services/{sid}/env-vars",
            credentials,
            query=self._paginate(params),
        )
        items = _unwrap(body, "envVar")
        # Env var values ARE the user's app secrets (DATABASE_URL, third-party
        # API tokens, etc.). Mask the value so an agent with a narrow read
        # capability sees which keys exist without being able to use them.
        masked = [scrub.mask(v, "value") for v in items]
        return {"env_vars": masked, "next_cursor": _last_cursor(body)}

    def _update_env_vars(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        env_vars = _required(params, "env_vars")
        if not isinstance(env_vars, list):
            raise ExecutionError(BAD_REQUEST, "env_vars must be an array")
        body = self._request_json(
            "PUT", f"/services/{sid}/env-vars", credentials, json_body=env_vars
        )
        items = _unwrap(body, "envVar")
        # Render echoes the full env var set back, values included. Mask them
        # so the secret just written can't be read out of the response.
        return {"env_vars": [scrub.mask(v, "value") for v in items]}

    def _list_secret_files(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        body = self._request_json(
            "GET",
            f"/services/{sid}/secret-files",
            credentials,
            query=self._paginate(params),
        )
        items = _unwrap(body, "secretFile")
        # Secret file contents are arbitrary secret material (keys, certs).
        # Drop the content entirely; the agent only needs to know the file
        # exists, not read it back.
        scrubbed = [scrub.drop(f, ["content"]) for f in items]
        return {"secret_files": scrubbed, "next_cursor": _last_cursor(body)}

    # ---- env groups --------------------------------------------------------

    def _list_env_groups(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("ownerId",)))
        return self._list(
            "/env-groups", credentials, "envGroup", "env_groups", query=query
        )

    def _get_env_group(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        body = self._request_json("GET", f"/env-groups/{gid}", credentials)
        # An env group bundles env vars and secret files. Mask the var values
        # and drop secret file contents, same threat as the per-service lists.
        return {"env_group": _scrub_env_group(body)}

    def _create_env_group(self, params: dict, credentials: dict) -> dict:
        payload = _pick(
            params, ("name", "ownerId", "envVars", "secretFiles", "serviceIds")
        )
        _required(params, "name")
        body = self._request_json("POST", "/env-groups", credentials, json_body=payload)
        return {"env_group": _scrub_env_group(body)}

    def _update_env_group(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        updates = _required(params, "updates")
        if not isinstance(updates, dict):
            raise ExecutionError(BAD_REQUEST, "updates must be an object")
        body = self._request_json(
            "PATCH", f"/env-groups/{gid}", credentials, json_body=updates
        )
        return {"env_group": _scrub_env_group(body)}

    def _delete_env_group(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        self._request_json("DELETE", f"/env-groups/{gid}", credentials)
        return {"deleted": True, "env_group_id": gid}

    def _link_env_group(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        sid = _path_id(params, "service_id")
        body = self._request_json(
            "POST", f"/env-groups/{gid}/services/{sid}", credentials
        )
        # Render echoes the whole env group back, values and file contents
        # included, so it gets the same scrub as get_env_group.
        return {
            "link": _scrub_env_group(body) or {"env_group_id": gid, "service_id": sid}
        }

    def _unlink_env_group(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        sid = _path_id(params, "service_id")
        self._request_json("DELETE", f"/env-groups/{gid}/services/{sid}", credentials)
        return {"unlinked": True, "env_group_id": gid, "service_id": sid}

    # ---- custom domains ----------------------------------------------------

    def _list_custom_domains(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        return self._list(
            f"/services/{sid}/custom-domains",
            credentials,
            "customDomain",
            "custom_domains",
            query=self._paginate(params),
        )

    def _add_custom_domain(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        name = _required(params, "name")
        return {
            "custom_domain": self._request_json(
                "POST",
                f"/services/{sid}/custom-domains",
                credentials,
                json_body={"name": name},
            )
        }

    def _get_custom_domain(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        did = _path_id(params, "domain_id")
        return {
            "custom_domain": self._request_json(
                "GET", f"/services/{sid}/custom-domains/{did}", credentials
            )
        }

    def _delete_custom_domain(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        did = _path_id(params, "domain_id")
        self._request_json(
            "DELETE", f"/services/{sid}/custom-domains/{did}", credentials
        )
        return {"deleted": True, "domain_id": did}

    def _verify_custom_domain(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        did = _path_id(params, "domain_id")
        body = self._request_json(
            "POST", f"/services/{sid}/custom-domains/{did}/verify", credentials
        )
        return {"custom_domain": body or {}}

    # ---- jobs --------------------------------------------------------------

    def _run_job(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        payload = _pick(params, ("startCommand", "planId"))
        _required(params, "startCommand")
        return {
            "job": self._request_json(
                "POST", f"/services/{sid}/jobs", credentials, json_body=payload
            )
        }

    def _list_jobs(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        return self._list(
            f"/services/{sid}/jobs",
            credentials,
            "job",
            "jobs",
            query=self._paginate(params),
        )

    def _get_job(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        jid = _path_id(params, "job_id")
        return {
            "job": self._request_json("GET", f"/services/{sid}/jobs/{jid}", credentials)
        }

    def _cancel_job(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        jid = _path_id(params, "job_id")
        return {
            "job": self._request_json(
                "POST", f"/services/{sid}/jobs/{jid}/cancel", credentials
            )
        }

    # ---- postgres ----------------------------------------------------------

    def _list_postgres(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("name", "ownerId", "suspended")))
        return self._list("/postgres", credentials, "postgres", "postgres", query=query)

    def _get_postgres(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        return {"postgres": self._request_json("GET", f"/postgres/{pid}", credentials)}

    def _create_postgres(self, params: dict, credentials: dict) -> dict:
        spec = _required(params, "spec")
        if not isinstance(spec, dict):
            raise ExecutionError(BAD_REQUEST, "spec must be an object")
        return {
            "postgres": self._request_json(
                "POST", "/postgres", credentials, json_body=spec
            )
        }

    def _update_postgres(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        updates = _required(params, "updates")
        if not isinstance(updates, dict):
            raise ExecutionError(BAD_REQUEST, "updates must be an object")
        return {
            "postgres": self._request_json(
                "PATCH", f"/postgres/{pid}", credentials, json_body=updates
            )
        }

    def _delete_postgres(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        self._request_json("DELETE", f"/postgres/{pid}", credentials)
        return {"deleted": True, "postgres_id": pid}

    def _restart_postgres(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        self._request_json("POST", f"/postgres/{pid}/restart", credentials)
        return {"restarted": True, "postgres_id": pid}

    def _suspend_postgres(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        self._request_json("POST", f"/postgres/{pid}/suspend", credentials)
        return {"suspended": True, "postgres_id": pid}

    def _resume_postgres(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        self._request_json("POST", f"/postgres/{pid}/resume", credentials)
        return {"resumed": True, "postgres_id": pid}

    def _get_postgres_connection(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        body = self._request_json(
            "GET", f"/postgres/{pid}/connection-info", credentials
        )
        # Connection strings embed the database password. Returning them lets an
        # agent connect to the database directly, outside the gateway. Mask each
        # so the agent can confirm an instance is reachable without the secret.
        return {"connection_info": _mask_connection(body)}

    # ---- key-value ---------------------------------------------------------

    def _list_key_value(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("name", "ownerId")))
        return self._list(
            "/key-value", credentials, "keyValue", "key_value", query=query
        )

    def _get_key_value(self, params: dict, credentials: dict) -> dict:
        kid = _path_id(params, "key_value_id")
        return {
            "key_value": self._request_json("GET", f"/key-value/{kid}", credentials)
        }

    def _create_key_value(self, params: dict, credentials: dict) -> dict:
        spec = _required(params, "spec")
        if not isinstance(spec, dict):
            raise ExecutionError(BAD_REQUEST, "spec must be an object")
        return {
            "key_value": self._request_json(
                "POST", "/key-value", credentials, json_body=spec
            )
        }

    def _update_key_value(self, params: dict, credentials: dict) -> dict:
        kid = _path_id(params, "key_value_id")
        updates = _required(params, "updates")
        if not isinstance(updates, dict):
            raise ExecutionError(BAD_REQUEST, "updates must be an object")
        return {
            "key_value": self._request_json(
                "PATCH", f"/key-value/{kid}", credentials, json_body=updates
            )
        }

    def _delete_key_value(self, params: dict, credentials: dict) -> dict:
        kid = _path_id(params, "key_value_id")
        self._request_json("DELETE", f"/key-value/{kid}", credentials)
        return {"deleted": True, "key_value_id": kid}

    def _suspend_key_value(self, params: dict, credentials: dict) -> dict:
        kid = _path_id(params, "key_value_id")
        self._request_json("POST", f"/key-value/{kid}/suspend", credentials)
        return {"suspended": True, "key_value_id": kid}

    def _resume_key_value(self, params: dict, credentials: dict) -> dict:
        kid = _path_id(params, "key_value_id")
        self._request_json("POST", f"/key-value/{kid}/resume", credentials)
        return {"resumed": True, "key_value_id": kid}

    def _get_key_value_connection(self, params: dict, credentials: dict) -> dict:
        kid = _path_id(params, "key_value_id")
        body = self._request_json(
            "GET", f"/key-value/{kid}/connection-info", credentials
        )
        # Same threat as Postgres: the connection string embeds the password.
        return {"connection_info": _mask_connection(body)}

    # ---- disks -------------------------------------------------------------

    def _list_disks(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("serviceId", "ownerId")))
        return self._list("/disks", credentials, "disk", "disks", query=query)

    def _get_disk(self, params: dict, credentials: dict) -> dict:
        did = _path_id(params, "disk_id")
        return {"disk": self._request_json("GET", f"/disks/{did}", credentials)}

    def _add_disk(self, params: dict, credentials: dict) -> dict:
        payload = _pick(params, ("serviceId", "name", "sizeGB", "mountPath"))
        for key in ("serviceId", "name", "mountPath"):
            _required(params, key)
        return {
            "disk": self._request_json("POST", "/disks", credentials, json_body=payload)
        }

    def _update_disk(self, params: dict, credentials: dict) -> dict:
        did = _path_id(params, "disk_id")
        updates = _pick(params, ("name", "sizeGB"))
        if not updates:
            raise ExecutionError(BAD_REQUEST, "provide name or sizeGB to update")
        return {
            "disk": self._request_json(
                "PATCH", f"/disks/{did}", credentials, json_body=updates
            )
        }

    def _delete_disk(self, params: dict, credentials: dict) -> dict:
        did = _path_id(params, "disk_id")
        self._request_json("DELETE", f"/disks/{did}", credentials)
        return {"deleted": True, "disk_id": did}

    # ---- logs --------------------------------------------------------------

    def _fetch_logs(self, params: dict, credentials: dict) -> dict:
        query = {
            "ownerId": _required(params, "owner_id"),
            "resource": _required(params, "resource"),
        }
        query.update(_pick(params, _LOG_FILTERS))
        body = self._request_json("GET", "/logs", credentials, query=query)
        return {"logs": body or {}}

    # ---- metrics -----------------------------------------------------------

    def _get_metrics(self, params: dict, credentials: dict) -> dict:
        metric = _path_id(params, "metric")
        if not params.get("resource") and not params.get("service"):
            raise ExecutionError(BAD_REQUEST, "provide resource or service")
        # The metrics API takes a repeatable ``resource`` query param. Accept a
        # single id or a list and pass it straight through to requests.
        query = _pick(
            params,
            (
                "resource",
                "startTime",
                "endTime",
                "resolutionSeconds",
                "aggregateBy",
                "aggregationMethod",
                "service",
                "instance",
                "host",
                "path",
                "quantile",
                "state",
            ),
        )
        body = self._request_json("GET", f"/metrics/{metric}", credentials, query=query)
        return {"metric": metric, "samples": body or []}

    # ---- owners ------------------------------------------------------------

    def _list_owners(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("name", "email")))
        return self._list("/owners", credentials, "owner", "owners", query=query)

    # ---- service extras ----------------------------------------------------

    def _list_instances(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        return self._list(
            f"/services/{sid}/instances", credentials, "instance", "instances"
        )

    def _list_service_events(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        query = self._paginate(params)
        query.update(_pick(params, ("type", "startTime", "endTime")))
        return self._list(
            f"/services/{sid}/events", credentials, "event", "events", query=query
        )

    def _get_event(self, params: dict, credentials: dict) -> dict:
        eid = _path_id(params, "event_id")
        return {"event": self._request_json("GET", f"/events/{eid}", credentials)}

    def _get_outbound_ips(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        return {
            "outbound_ips": self._request_json(
                "GET", f"/services/{sid}/outbound-ips", credentials
            )
        }

    def _purge_cache(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        self._request_json("POST", f"/services/{sid}/cache/purge", credentials)
        return {"purged": True, "service_id": sid}

    def _preview_service(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        _required(params, "imagePath")
        payload = _pick(params, ("imagePath", "name", "plan"))
        return {
            "preview": self._request_json(
                "POST", f"/services/{sid}/preview", credentials, json_body=payload
            )
        }

    def _update_autoscaling(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        for key in ("enabled", "min", "max", "criteria"):
            _required(params, key)
        payload = _pick(params, ("enabled", "min", "max", "criteria"))
        return {
            "autoscaling": self._request_json(
                "PUT", f"/services/{sid}/autoscaling", credentials, json_body=payload
            )
        }

    def _delete_autoscaling(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        self._request_json("DELETE", f"/services/{sid}/autoscaling", credentials)
        return {"deleted": True, "service_id": sid}

    def _run_cron_job(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        return {
            "cron_job_run": self._request_json(
                "POST", f"/cron-jobs/{sid}/runs", credentials
            )
        }

    def _cancel_cron_job_run(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        self._request_json("DELETE", f"/cron-jobs/{sid}/runs", credentials)
        return {"canceled": True, "service_id": sid}

    # ---- single env vars / secret files ------------------------------------

    def _get_env_var(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        key = _path_id(params, "key")
        body = self._request_json("GET", f"/services/{sid}/env-vars/{key}", credentials)
        # The value is the app secret itself; mask like list_env_vars does.
        return {"env_var": scrub.mask(body, "value")}

    def _set_env_var(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        key = _path_id(params, "key")
        body = self._request_json(
            "PUT",
            f"/services/{sid}/env-vars/{key}",
            credentials,
            json_body=_env_value_body(params),
        )
        # Render echoes the value just written (or generated); mask it.
        return {"env_var": scrub.mask(body, "value")}

    def _delete_env_var(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        key = _path_id(params, "key")
        self._request_json("DELETE", f"/services/{sid}/env-vars/{key}", credentials)
        return {"deleted": True, "service_id": sid, "key": key}

    def _get_secret_file(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        name = _path_id(params, "name")
        body = self._request_json(
            "GET", f"/services/{sid}/secret-files/{name}", credentials
        )
        # Secret file content is raw secret material; drop it.
        return {"secret_file": scrub.drop(body, ["content"])}

    def _set_secret_file(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        name = _path_id(params, "name")
        content = _required(params, "content")
        body = self._request_json(
            "PUT",
            f"/services/{sid}/secret-files/{name}",
            credentials,
            json_body={"content": content},
        )
        # Render echoes the file content back; drop it.
        return {"secret_file": scrub.drop(body, ["content"])}

    def _delete_secret_file(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        name = _path_id(params, "name")
        self._request_json(
            "DELETE", f"/services/{sid}/secret-files/{name}", credentials
        )
        return {"deleted": True, "service_id": sid, "name": name}

    def _update_secret_files(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        files = _required(params, "secret_files")
        if not isinstance(files, list):
            raise ExecutionError(BAD_REQUEST, "secret_files must be an array")
        body = self._request_json(
            "PUT", f"/services/{sid}/secret-files", credentials, json_body=files
        )
        items = _unwrap(body, "secretFile")
        # Render echoes every file's content back; drop it.
        return {"secret_files": [scrub.drop(f, ["content"]) for f in items]}

    def _get_env_group_env_var(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        key = _path_id(params, "key")
        body = self._request_json(
            "GET", f"/env-groups/{gid}/env-vars/{key}", credentials
        )
        # The value is the app secret itself; mask it.
        return {"env_var": scrub.mask(body, "value")}

    def _set_env_group_env_var(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        key = _path_id(params, "key")
        body = self._request_json(
            "PUT",
            f"/env-groups/{gid}/env-vars/{key}",
            credentials,
            json_body=_env_value_body(params),
        )
        # Render may echo the group or the bare var; mask value in both shapes.
        return {"env_group": scrub.mask(_scrub_env_group(body), "value")}

    def _delete_env_group_env_var(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        key = _path_id(params, "key")
        self._request_json("DELETE", f"/env-groups/{gid}/env-vars/{key}", credentials)
        return {"deleted": True, "env_group_id": gid, "key": key}

    def _get_env_group_secret_file(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        name = _path_id(params, "name")
        body = self._request_json(
            "GET", f"/env-groups/{gid}/secret-files/{name}", credentials
        )
        # Secret file content is raw secret material; drop it.
        return {"secret_file": scrub.drop(body, ["content"])}

    def _set_env_group_secret_file(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        name = _path_id(params, "name")
        content = _required(params, "content")
        body = self._request_json(
            "PUT",
            f"/env-groups/{gid}/secret-files/{name}",
            credentials,
            json_body={"content": content},
        )
        # Render may echo the group or the bare file; drop content in both shapes.
        return {"env_group": scrub.drop(_scrub_env_group(body), ["content"])}

    def _delete_env_group_secret_file(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "env_group_id")
        name = _path_id(params, "name")
        self._request_json(
            "DELETE", f"/env-groups/{gid}/secret-files/{name}", credentials
        )
        return {"deleted": True, "env_group_id": gid, "name": name}

    # ---- header and route rules --------------------------------------------

    def _list_headers(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        query = self._paginate(params)
        query.update(_pick(params, ("path", "name", "value")))
        return self._list(
            f"/services/{sid}/headers", credentials, "header", "headers", query=query
        )

    def _add_header(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        for key in ("path", "name", "value"):
            _required(params, key)
        payload = _pick(params, ("path", "name", "value"))
        return {
            "header": self._request_json(
                "POST", f"/services/{sid}/headers", credentials, json_body=payload
            )
        }

    def _replace_headers(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        headers = _required(params, "headers")
        if not isinstance(headers, list):
            raise ExecutionError(BAD_REQUEST, "headers must be an array")
        return {
            "headers": self._request_json(
                "PUT", f"/services/{sid}/headers", credentials, json_body=headers
            )
            or []
        }

    def _delete_header(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        hid = _path_id(params, "header_id")
        self._request_json("DELETE", f"/services/{sid}/headers/{hid}", credentials)
        return {"deleted": True, "header_id": hid}

    def _list_routes(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        query = self._paginate(params)
        query.update(_pick(params, ("type", "source", "destination")))
        return self._list(
            f"/services/{sid}/routes", credentials, "route", "routes", query=query
        )

    def _add_route(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        for key in ("type", "source", "destination"):
            _required(params, key)
        payload = _pick(params, ("type", "source", "destination", "priority"))
        return {
            "route": self._request_json(
                "POST", f"/services/{sid}/routes", credentials, json_body=payload
            )
        }

    def _replace_routes(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        routes = _required(params, "routes")
        if not isinstance(routes, list):
            raise ExecutionError(BAD_REQUEST, "routes must be an array")
        return {
            "routes": self._request_json(
                "PUT", f"/services/{sid}/routes", credentials, json_body=routes
            )
            or []
        }

    def _update_route_priority(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        rid = _path_id(params, "route_id")
        priority = _required(params, "priority")
        return {
            "route": self._request_json(
                "PATCH",
                f"/services/{sid}/routes/{rid}",
                credentials,
                json_body={"priority": priority},
            )
        }

    def _delete_route(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        rid = _path_id(params, "route_id")
        self._request_json("DELETE", f"/services/{sid}/routes/{rid}", credentials)
        return {"deleted": True, "route_id": rid}

    # ---- postgres extras ---------------------------------------------------

    def _list_postgres_users(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        return self._list(
            f"/postgres/{pid}/credentials", credentials, "credential", "users"
        )

    def _create_postgres_user(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        username = _required(params, "username")
        self._request_json(
            "POST",
            f"/postgres/{pid}/credentials",
            credentials,
            json_body={"username": username},
        )
        return {"created": True, "postgres_id": pid, "username": username}

    def _delete_postgres_user(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        username = _path_id(params, "username")
        self._request_json(
            "DELETE", f"/postgres/{pid}/credentials/{username}", credentials
        )
        return {"deleted": True, "postgres_id": pid, "username": username}

    def _list_postgres_exports(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        body = self._request_json("GET", f"/postgres/{pid}/export", credentials)
        # Each export url is a pre-signed download link to a full database
        # dump. Mask it so a read grant can't pull the data out of Render.
        exports = [scrub.mask(e, "url") for e in _unwrap(body, "export")]
        return {"exports": exports}

    def _create_postgres_export(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        self._request_json("POST", f"/postgres/{pid}/export", credentials)
        return {"export_started": True, "postgres_id": pid}

    def _failover_postgres(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        self._request_json("POST", f"/postgres/{pid}/failover", credentials)
        return {"failover_started": True, "postgres_id": pid}

    def _get_postgres_recovery(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        return {
            "recovery": self._request_json(
                "GET", f"/postgres/{pid}/recovery", credentials
            )
        }

    def _recover_postgres(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "postgres_id")
        _required(params, "restoreTime")
        payload = _pick(
            params,
            (
                "restoreTime",
                "restoreName",
                "plan",
                "environmentId",
                "datadogApiKey",
                "datadogSite",
            ),
        )
        return {
            "postgres": self._request_json(
                "POST", f"/postgres/{pid}/recovery", credentials, json_body=payload
            )
        }

    def _postgres_query(self, params: dict, credentials: dict, name: str, key: str):
        pid = _path_id(params, "postgres_id")
        body = self._request_json("GET", f"/postgres/{pid}/query/{name}", credentials)
        return body.get(key, []) if isinstance(body, dict) else []

    def _list_postgres_processes(self, params: dict, credentials: dict) -> dict:
        rows = self._postgres_query(params, credentials, "processes", "processes")
        return {"processes": rows}

    def _list_postgres_top_queries(self, params: dict, credentials: dict) -> dict:
        rows = self._postgres_query(params, credentials, "top-queries", "topQueries")
        return {"top_queries": rows}

    def _list_postgres_sizes(self, params: dict, credentials: dict) -> dict:
        rows = self._postgres_query(params, credentials, "sizes", "sizes")
        return {"sizes": rows}

    def _list_postgres_table_scans(self, params: dict, credentials: dict) -> dict:
        rows = self._postgres_query(params, credentials, "table-scans", "tableScans")
        return {"table_scans": rows}

    # ---- disk snapshots ----------------------------------------------------

    def _list_disk_snapshots(self, params: dict, credentials: dict) -> dict:
        did = _path_id(params, "disk_id")
        body = self._request_json("GET", f"/disks/{did}/snapshots", credentials)
        return {"snapshots": _unwrap(body, "snapshot")}

    def _restore_disk_snapshot(self, params: dict, credentials: dict) -> dict:
        did = _path_id(params, "disk_id")
        _required(params, "snapshotKey")
        payload = _pick(params, ("snapshotKey", "instanceId"))
        return {
            "disk": self._request_json(
                "POST",
                f"/disks/{did}/snapshots/restore",
                credentials,
                json_body=payload,
            )
        }

    # ---- projects / environments -------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("name", "ownerId") + _TIME_FILTERS))
        return self._list("/projects", credentials, "project", "projects", query=query)

    def _get_project(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "project_id")
        return {"project": self._request_json("GET", f"/projects/{pid}", credentials)}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        for key in ("name", "ownerId", "environments"):
            _required(params, key)
        payload = _pick(params, ("name", "ownerId", "environments"))
        return {
            "project": self._request_json(
                "POST", "/projects", credentials, json_body=payload
            )
        }

    def _update_project(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "project_id")
        name = _required(params, "name")
        return {
            "project": self._request_json(
                "PATCH", f"/projects/{pid}", credentials, json_body={"name": name}
            )
        }

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        pid = _path_id(params, "project_id")
        self._request_json("DELETE", f"/projects/{pid}", credentials)
        return {"deleted": True, "project_id": pid}

    def _list_environments(self, params: dict, credentials: dict) -> dict:
        _required(params, "projectId")
        query = self._paginate(params)
        query.update(
            _pick(
                params,
                ("projectId", "name", "ownerId", "environmentId") + _TIME_FILTERS,
            )
        )
        return self._list(
            "/environments", credentials, "environment", "environments", query=query
        )

    def _get_environment(self, params: dict, credentials: dict) -> dict:
        eid = _path_id(params, "environment_id")
        return {
            "environment": self._request_json(
                "GET", f"/environments/{eid}", credentials
            )
        }

    def _create_environment(self, params: dict, credentials: dict) -> dict:
        for key in ("name", "projectId"):
            _required(params, key)
        payload = _pick(params, ("name", "projectId") + _ENVIRONMENT_FIELDS)
        return {
            "environment": self._request_json(
                "POST", "/environments", credentials, json_body=payload
            )
        }

    def _update_environment(self, params: dict, credentials: dict) -> dict:
        eid = _path_id(params, "environment_id")
        payload = _pick(params, ("name",) + _ENVIRONMENT_FIELDS)
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return {
            "environment": self._request_json(
                "PATCH", f"/environments/{eid}", credentials, json_body=payload
            )
        }

    def _delete_environment(self, params: dict, credentials: dict) -> dict:
        eid = _path_id(params, "environment_id")
        self._request_json("DELETE", f"/environments/{eid}", credentials)
        return {"deleted": True, "environment_id": eid}

    def _add_environment_resources(self, params: dict, credentials: dict) -> dict:
        eid = _path_id(params, "environment_id")
        ids = _required(params, "resourceIds")
        return {
            "environment": self._request_json(
                "POST",
                f"/environments/{eid}/resources",
                credentials,
                json_body={"resourceIds": ids},
            )
        }

    def _remove_environment_resources(self, params: dict, credentials: dict) -> dict:
        eid = _path_id(params, "environment_id")
        ids = _required(params, "resourceIds")
        self._request_json(
            "DELETE",
            f"/environments/{eid}/resources",
            credentials,
            query={"resourceIds": ids},
        )
        return {"removed": True, "environment_id": eid, "resourceIds": ids}

    # ---- users / workspaces / audit logs -----------------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        return {"user": self._request_json("GET", "/users", credentials)}

    def _get_owner(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        return {"owner": self._request_json("GET", f"/owners/{oid}", credentials)}

    def _list_owner_members(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        body = self._request_json("GET", f"/owners/{oid}/members", credentials)
        return {"members": _unwrap(body, "member")}

    def _update_owner_member(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        uid = _path_id(params, "user_id")
        role = _required(params, "role")
        return {
            "member": self._request_json(
                "PATCH",
                f"/owners/{oid}/members/{uid}",
                credentials,
                json_body={"role": role},
            )
        }

    def _remove_owner_member(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        uid = _path_id(params, "user_id")
        self._request_json("DELETE", f"/owners/{oid}/members/{uid}", credentials)
        return {"removed": True, "owner_id": oid, "user_id": uid}

    def _audit_log_query(self, params: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("startTime", "endTime", "direction")))
        return query

    def _list_owner_audit_logs(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        return self._list(
            f"/owners/{oid}/audit-logs",
            credentials,
            "auditLog",
            "audit_logs",
            query=self._audit_log_query(params),
        )

    def _list_organization_audit_logs(self, params: dict, credentials: dict) -> dict:
        org = _path_id(params, "org_id")
        return self._list(
            f"/organizations/{org}/audit-logs",
            credentials,
            "auditLog",
            "audit_logs",
            query=self._audit_log_query(params),
        )

    # ---- webhooks ----------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("ownerId",)))
        out = self._list("/webhooks", credentials, "webhook", "webhooks", query=query)
        # secret is the webhook signing key; an agent holding it could forge
        # Render events to the user's receiver.
        out["webhooks"] = [scrub.mask(w, "secret") for w in out["webhooks"]]
        return out

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        wid = _path_id(params, "webhook_id")
        body = self._request_json("GET", f"/webhooks/{wid}", credentials)
        # secret is the webhook signing key.
        return {"webhook": scrub.mask(body, "secret")}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        for key in ("ownerId", "url", "name", "eventFilter"):
            _required(params, key)
        payload = _pick(params, ("ownerId", "url", "name", "enabled", "eventFilter"))
        payload.setdefault("enabled", True)
        body = self._request_json("POST", "/webhooks", credentials, json_body=payload)
        # secret is the webhook signing key.
        return {"webhook": scrub.mask(body, "secret")}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        wid = _path_id(params, "webhook_id")
        payload = _pick(params, ("name", "url", "enabled", "eventFilter"))
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        body = self._request_json(
            "PATCH", f"/webhooks/{wid}", credentials, json_body=payload
        )
        # secret is the webhook signing key.
        return {"webhook": scrub.mask(body, "secret")}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        wid = _path_id(params, "webhook_id")
        self._request_json("DELETE", f"/webhooks/{wid}", credentials)
        return {"deleted": True, "webhook_id": wid}

    def _list_webhook_events(self, params: dict, credentials: dict) -> dict:
        wid = _path_id(params, "webhook_id")
        query = self._paginate(params)
        query.update(_pick(params, ("sentBefore", "sentAfter")))
        return self._list(
            f"/webhooks/{wid}/events",
            credentials,
            "webhookEvent",
            "webhook_events",
            query=query,
        )

    # ---- registry credentials ----------------------------------------------

    def _list_registry_credentials(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(
            _pick(params, ("name", "username", "type", "ownerId") + _TIME_FILTERS)
        )
        out = self._list(
            "/registrycredentials",
            credentials,
            "registryCredential",
            "registry_credentials",
            query=query,
        )
        # authToken is the registry password; never hand it back.
        out["registry_credentials"] = [
            scrub.drop(c, ["authToken"]) for c in out["registry_credentials"]
        ]
        return out

    def _get_registry_credential(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "registry_credential_id")
        body = self._request_json("GET", f"/registrycredentials/{rid}", credentials)
        # authToken is the registry password.
        return {"registry_credential": scrub.drop(body, ["authToken"])}

    def _create_registry_credential(self, params: dict, credentials: dict) -> dict:
        fields = ("registry", "name", "username", "authToken", "ownerId")
        for key in fields:
            _required(params, key)
        body = self._request_json(
            "POST", "/registrycredentials", credentials, json_body=_pick(params, fields)
        )
        # authToken is the registry password.
        return {"registry_credential": scrub.drop(body, ["authToken"])}

    def _update_registry_credential(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "registry_credential_id")
        fields = ("registry", "name", "username", "authToken")
        for key in fields:
            _required(params, key)
        body = self._request_json(
            "PATCH",
            f"/registrycredentials/{rid}",
            credentials,
            json_body=_pick(params, fields),
        )
        # authToken is the registry password.
        return {"registry_credential": scrub.drop(body, ["authToken"])}

    def _delete_registry_credential(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "registry_credential_id")
        self._request_json("DELETE", f"/registrycredentials/{rid}", credentials)
        return {"deleted": True, "registry_credential_id": rid}

    # ---- notification settings ---------------------------------------------

    def _get_notification_settings(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        return {
            "notification_settings": self._request_json(
                "GET", f"/notification-settings/owners/{oid}", credentials
            )
        }

    def _update_notification_settings(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        payload = _pick(
            params,
            ("emailEnabled", "previewNotificationsEnabled", "notificationsToSend"),
        )
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return {
            "notification_settings": self._request_json(
                "PATCH",
                f"/notification-settings/owners/{oid}",
                credentials,
                json_body=payload,
            )
        }

    def _list_notification_overrides(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("ownerId", "serviceId")))
        return self._list(
            "/notification-settings/overrides",
            credentials,
            "override",
            "notification_overrides",
            query=query,
        )

    def _get_notification_override(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        return {
            "notification_override": self._request_json(
                "GET", f"/notification-settings/overrides/services/{sid}", credentials
            )
        }

    def _update_notification_override(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "service_id")
        payload = _pick(params, ("previewNotificationsEnabled", "notificationsToSend"))
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return {
            "notification_override": self._request_json(
                "PATCH",
                f"/notification-settings/overrides/services/{sid}",
                credentials,
                json_body=payload,
            )
        }

    # ---- maintenance -------------------------------------------------------

    def _list_maintenance(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("resourceId", "ownerId", "state"))
        body = self._request_json("GET", "/maintenance", credentials, query=query)
        return {"maintenance_runs": _unwrap(body, "maintenance")}

    def _get_maintenance(self, params: dict, credentials: dict) -> dict:
        mid = _path_id(params, "maintenance_id")
        return {
            "maintenance": self._request_json("GET", f"/maintenance/{mid}", credentials)
        }

    def _update_maintenance(self, params: dict, credentials: dict) -> dict:
        mid = _path_id(params, "maintenance_id")
        scheduled_at = _required(params, "scheduledAt")
        self._request_json(
            "PATCH",
            f"/maintenance/{mid}",
            credentials,
            json_body={"scheduledAt": scheduled_at},
        )
        return {"rescheduled": True, "maintenance_id": mid, "scheduledAt": scheduled_at}

    def _trigger_maintenance(self, params: dict, credentials: dict) -> dict:
        mid = _path_id(params, "maintenance_id")
        self._request_json("POST", f"/maintenance/{mid}/trigger", credentials)
        return {"triggered": True, "maintenance_id": mid}

    # ---- log streams / log values ------------------------------------------

    def _list_log_values(self, params: dict, credentials: dict) -> dict:
        query = {
            "ownerId": _required(params, "owner_id"),
            "label": _required(params, "label"),
            "resource": _required(params, "resource"),
        }
        query.update(_pick(params, _LOG_FILTERS))
        body = self._request_json("GET", "/logs/values", credentials, query=query)
        return {"label": query["label"], "values": body or []}

    def _get_owner_log_stream(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        body = self._request_json("GET", f"/logs/streams/owner/{oid}", credentials)
        # token authenticates to the user's log sink; never return it.
        return {"log_stream": scrub.drop(body, ["token"])}

    def _update_owner_log_stream(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        _required(params, "preview")
        payload = _pick(params, ("endpoint", "token", "preview"))
        body = self._request_json(
            "PUT", f"/logs/streams/owner/{oid}", credentials, json_body=payload
        )
        # token authenticates to the user's log sink.
        return {"log_stream": scrub.drop(body, ["token"])}

    def _delete_owner_log_stream(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        self._request_json("DELETE", f"/logs/streams/owner/{oid}", credentials)
        return {"deleted": True, "owner_id": oid}

    def _list_log_stream_overrides(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("ownerId", "logStreamId", "resourceId", "setting")))
        out = self._list(
            "/logs/streams/resource",
            credentials,
            "logStream",
            "log_stream_overrides",
            query=query,
        )
        # token authenticates to the user's log sink.
        out["log_stream_overrides"] = [
            scrub.drop(o, ["token"]) for o in out["log_stream_overrides"]
        ]
        return out

    def _get_log_stream_override(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "resource_id")
        body = self._request_json("GET", f"/logs/streams/resource/{rid}", credentials)
        # token authenticates to the user's log sink.
        return {"log_stream_override": scrub.drop(body, ["token"])}

    def _update_log_stream_override(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "resource_id")
        _required(params, "setting")
        payload = _pick(params, ("endpoint", "token", "setting"))
        body = self._request_json(
            "PUT", f"/logs/streams/resource/{rid}", credentials, json_body=payload
        )
        # token authenticates to the user's log sink.
        return {"log_stream_override": scrub.drop(body, ["token"])}

    def _delete_log_stream_override(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "resource_id")
        self._request_json("DELETE", f"/logs/streams/resource/{rid}", credentials)
        return {"deleted": True, "resource_id": rid}

    # ---- metrics filters / metrics stream ----------------------------------

    def _list_metric_filter_values(self, params: dict, credentials: dict) -> dict:
        kind = _path_id(params, "filter")
        query = _pick(
            params,
            (
                "resource",
                "service",
                "startTime",
                "endTime",
                "resolutionSeconds",
                "host",
                "statusCode",
                "path",
            ),
        )
        body = self._request_json(
            "GET", f"/metrics/filters/{kind}", credentials, query=query
        )
        return {"filter": kind, "values": body or []}

    def _get_metrics_stream(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        body = self._request_json("GET", f"/metrics-stream/{oid}", credentials)
        # token authenticates to the user's metrics sink.
        return {"metrics_stream": scrub.drop(body, ["token"])}

    def _upsert_metrics_stream(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        payload = _pick(params, ("provider", "url", "token"))
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide provider, url or token")
        body = self._request_json(
            "PUT", f"/metrics-stream/{oid}", credentials, json_body=payload
        )
        # token authenticates to the user's metrics sink.
        return {"metrics_stream": scrub.drop(body, ["token"])}

    def _delete_metrics_stream(self, params: dict, credentials: dict) -> dict:
        oid = _path_id(params, "owner_id")
        self._request_json("DELETE", f"/metrics-stream/{oid}", credentials)
        return {"deleted": True, "owner_id": oid}

    # ---- dedicated IPs -----------------------------------------------------

    def _list_dedicated_ips(self, params: dict, credentials: dict) -> dict:
        query = {"ownerId": _required(params, "ownerId")}
        query.update(_pick(params, ("environmentId",)))
        body = self._request_json("GET", "/dedicated-ips", credentials, query=query)
        return {"dedicated_ips": _unwrap(body, "dedicatedIp")}

    def _get_dedicated_ip(self, params: dict, credentials: dict) -> dict:
        did = _path_id(params, "dedicated_ip_id")
        return {
            "dedicated_ip": self._request_json(
                "GET", f"/dedicated-ips/{did}", credentials
            )
        }

    def _create_dedicated_ip(self, params: dict, credentials: dict) -> dict:
        for key in ("name", "ownerId", "region"):
            _required(params, key)
        payload = _pick(
            params, ("name", "description", "ownerId", "region", "environmentIds")
        )
        return {
            "dedicated_ip": self._request_json(
                "POST", "/dedicated-ips", credentials, json_body=payload
            )
        }

    def _update_dedicated_ip(self, params: dict, credentials: dict) -> dict:
        did = _path_id(params, "dedicated_ip_id")
        payload = _pick(params, ("name", "description", "environmentIds"))
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return {
            "dedicated_ip": self._request_json(
                "PATCH", f"/dedicated-ips/{did}", credentials, json_body=payload
            )
        }

    def _delete_dedicated_ip(self, params: dict, credentials: dict) -> dict:
        did = _path_id(params, "dedicated_ip_id")
        self._request_json("DELETE", f"/dedicated-ips/{did}", credentials)
        return {"deleted": True, "dedicated_ip_id": did}

    # ---- blueprints --------------------------------------------------------

    def _list_blueprints(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("ownerId",)))
        return self._list(
            "/blueprints", credentials, "blueprint", "blueprints", query=query
        )

    def _get_blueprint(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "blueprint_id")
        return {
            "blueprint": self._request_json("GET", f"/blueprints/{bid}", credentials)
        }

    def _update_blueprint(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "blueprint_id")
        payload = _pick(params, ("name", "autoSync", "path", "branch"))
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return {
            "blueprint": self._request_json(
                "PATCH", f"/blueprints/{bid}", credentials, json_body=payload
            )
        }

    def _disconnect_blueprint(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "blueprint_id")
        self._request_json("DELETE", f"/blueprints/{bid}", credentials)
        return {"disconnected": True, "blueprint_id": bid}

    def _list_blueprint_syncs(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "blueprint_id")
        return self._list(
            f"/blueprints/{bid}/syncs",
            credentials,
            "sync",
            "syncs",
            query=self._paginate(params),
        )

    def _validate_blueprint(self, params: dict, credentials: dict) -> dict:
        owner = _required(params, "ownerId")
        content = _required(params, "content")
        if not isinstance(content, str):
            raise ExecutionError(BAD_REQUEST, "content must be a string")
        body = self._request_json(
            "POST",
            "/blueprints/validate",
            credentials,
            form={"ownerId": owner},
            files={"file": ("render.yaml", content.encode(), "application/x-yaml")},
        )
        return {"validation": body}

    # ---- build sources -----------------------------------------------------

    def _list_build_sources(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(
            _pick(
                params,
                ("name", "ownerId", "projectId", "includePreviews") + _TIME_FILTERS,
            )
        )
        return self._list(
            "/build-sources",
            credentials,
            "buildSource",
            "build_sources",
            query=query,
        )

    def _get_build_source(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        return {
            "build_source": self._request_json(
                "GET", f"/build-sources/{bid}", credentials
            )
        }

    def _create_build_source(self, params: dict, credentials: dict) -> dict:
        for key in ("ownerId", "name"):
            _required(params, key)
        if not params.get("git") and not params.get("image"):
            raise ExecutionError(BAD_REQUEST, "provide git or image")
        payload = _pick(
            params,
            (
                "ownerId",
                "name",
                "projectId",
                "git",
                "image",
                "serviceIds",
                "envVars",
                "secretFiles",
                "envGroupIds",
            ),
        )
        return {
            "build_source": self._request_json(
                "POST", "/build-sources", credentials, json_body=payload
            )
        }

    def _update_build_source(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        payload = _pick(params, ("name", "git", "image"))
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return {
            "build_source": self._request_json(
                "PATCH", f"/build-sources/{bid}", credentials, json_body=payload
            )
        }

    def _delete_build_source(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        self._request_json("DELETE", f"/build-sources/{bid}", credentials)
        return {"deleted": True, "build_source_id": bid}

    def _list_builds(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        return self._list(
            f"/build-sources/{bid}/builds",
            credentials,
            "build",
            "builds",
            query=self._paginate(params),
        )

    def _get_build(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        build_id = _path_id(params, "build_id")
        return {
            "build": self._request_json(
                "GET", f"/build-sources/{bid}/builds/{build_id}", credentials
            )
        }

    def _trigger_build(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        return {
            "build": self._request_json(
                "POST", f"/build-sources/{bid}/builds", credentials
            )
        }

    def _list_build_source_env_vars(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        body = self._request_json(
            "GET",
            f"/build-sources/{bid}/env-vars",
            credentials,
            query=self._paginate(params),
        )
        # Build-time env var values are secrets (registry tokens, API keys).
        masked = [scrub.mask(v, "value") for v in _unwrap(body, "envVar")]
        return {"env_vars": masked, "next_cursor": _last_cursor(body)}

    def _update_build_source_env_vars(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        env_vars = _required(params, "env_vars")
        if not isinstance(env_vars, list):
            raise ExecutionError(BAD_REQUEST, "env_vars must be an array")
        body = self._request_json(
            "PUT", f"/build-sources/{bid}/env-vars", credentials, json_body=env_vars
        )
        # Render echoes every value back; mask them.
        return {"env_vars": [scrub.mask(v, "value") for v in _unwrap(body, "envVar")]}

    def _get_build_source_env_var(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        key = _path_id(params, "key")
        body = self._request_json(
            "GET", f"/build-sources/{bid}/env-vars/{key}", credentials
        )
        # value is the secret itself.
        return {"env_var": scrub.mask(body, "value")}

    def _set_build_source_env_var(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        key = _path_id(params, "key")
        body = self._request_json(
            "PUT",
            f"/build-sources/{bid}/env-vars/{key}",
            credentials,
            json_body=_env_value_body(params),
        )
        # value is echoed back (or generated); mask it.
        return {"env_var": scrub.mask(body, "value")}

    def _delete_build_source_env_var(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        key = _path_id(params, "key")
        self._request_json(
            "DELETE", f"/build-sources/{bid}/env-vars/{key}", credentials
        )
        return {"deleted": True, "build_source_id": bid, "key": key}

    def _list_build_source_secret_files(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        body = self._request_json(
            "GET",
            f"/build-sources/{bid}/secret-files",
            credentials,
            query=self._paginate(params),
        )
        # content is raw secret material; drop it.
        files = [scrub.drop(f, ["content"]) for f in _unwrap(body, "secretFile")]
        return {"secret_files": files, "next_cursor": _last_cursor(body)}

    def _update_build_source_secret_files(
        self, params: dict, credentials: dict
    ) -> dict:
        bid = _path_id(params, "build_source_id")
        files = _required(params, "secret_files")
        if not isinstance(files, list):
            raise ExecutionError(BAD_REQUEST, "secret_files must be an array")
        body = self._request_json(
            "PUT", f"/build-sources/{bid}/secret-files", credentials, json_body=files
        )
        # Render echoes every file's content back; drop it.
        items = _unwrap(body, "secretFile")
        return {"secret_files": [scrub.drop(f, ["content"]) for f in items]}

    def _get_build_source_secret_file(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        name = _path_id(params, "name")
        body = self._request_json(
            "GET", f"/build-sources/{bid}/secret-files/{name}", credentials
        )
        # content is raw secret material; drop it.
        return {"secret_file": scrub.drop(body, ["content"])}

    def _set_build_source_secret_file(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        name = _path_id(params, "name")
        content = _required(params, "content")
        body = self._request_json(
            "PUT",
            f"/build-sources/{bid}/secret-files/{name}",
            credentials,
            json_body={"content": content},
        )
        # Render echoes the file content back; drop it.
        return {"secret_file": scrub.drop(body, ["content"])}

    def _delete_build_source_secret_file(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        name = _path_id(params, "name")
        self._request_json(
            "DELETE", f"/build-sources/{bid}/secret-files/{name}", credentials
        )
        return {"deleted": True, "build_source_id": bid, "name": name}

    def _link_build_source_env_group(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        gid = _path_id(params, "env_group_id")
        body = self._request_json(
            "POST", f"/build-sources/{bid}/env-groups/{gid}", credentials
        )
        # The linked group comes back with its var values and file contents.
        return {"env_group": _scrub_env_group(body)}

    def _unlink_build_source_env_group(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "build_source_id")
        gid = _path_id(params, "env_group_id")
        self._request_json(
            "DELETE", f"/build-sources/{bid}/env-groups/{gid}", credentials
        )
        return {"unlinked": True, "build_source_id": bid, "env_group_id": gid}

    # ---- workflows ---------------------------------------------------------

    def _list_workflows(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("name", "ownerId", "environmentId")))
        query.update({"workflowID": params.get("workflowId")})
        return self._list(
            "/workflows", credentials, "workflow", "workflows", query=query
        )

    def _get_workflow(self, params: dict, credentials: dict) -> dict:
        wid = _path_id(params, "workflow_id")
        return {"workflow": self._request_json("GET", f"/workflows/{wid}", credentials)}

    def _create_workflow(self, params: dict, credentials: dict) -> dict:
        fields = ("name", "ownerId", "region", "runCommand", "buildConfig")
        for key in fields:
            _required(params, key)
        payload = _pick(params, fields + ("autoDeployTrigger", "envVars"))
        return {
            "workflow": self._request_json(
                "POST", "/workflows", credentials, json_body=payload
            )
        }

    def _update_workflow(self, params: dict, credentials: dict) -> dict:
        wid = _path_id(params, "workflow_id")
        payload = _pick(
            params, ("name", "buildConfig", "runCommand", "autoDeployTrigger")
        )
        if not payload:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return {
            "workflow": self._request_json(
                "PATCH", f"/workflows/{wid}", credentials, json_body=payload
            )
        }

    def _delete_workflow(self, params: dict, credentials: dict) -> dict:
        wid = _path_id(params, "workflow_id")
        self._request_json("DELETE", f"/workflows/{wid}", credentials)
        return {"deleted": True, "workflow_id": wid}

    def _list_workflow_versions(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(_pick(params, ("ownerId", "workflowVersionId")))
        query.update({"workflowID": params.get("workflowId")})
        return self._list(
            "/workflowversions",
            credentials,
            "workflowVersion",
            "workflow_versions",
            query=query,
        )

    def _get_workflow_version(self, params: dict, credentials: dict) -> dict:
        vid = _path_id(params, "workflow_version_id")
        return {
            "workflow_version": self._request_json(
                "GET", f"/workflowversions/{vid}", credentials
            )
        }

    def _deploy_workflow_version(self, params: dict, credentials: dict) -> dict:
        wid = _required(params, "workflowId")
        payload = {"workflowId": wid}
        payload.update(_pick(params, ("commit",)))
        self._request_json("POST", "/workflowversions", credentials, json_body=payload)
        return {"accepted": True, "workflow_id": wid}

    def _list_tasks(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(
            _pick(params, ("ownerId", "taskSlug", "workflowVersionId", "workflowId"))
        )
        return self._list("/tasks", credentials, "task", "tasks", query=query)

    def _get_task(self, params: dict, credentials: dict) -> dict:
        tid = _path_id(params, "task_id")
        return {"task": self._request_json("GET", f"/tasks/{tid}", credentials)}

    def _list_task_runs(self, params: dict, credentials: dict) -> dict:
        query = self._paginate(params)
        query.update(
            _pick(
                params,
                (
                    "ownerId",
                    "taskSlug",
                    "rootTaskRunId",
                    "workflowVersionId",
                    "workflowId",
                ),
            )
        )
        return self._list(
            "/task-runs", credentials, "taskRun", "task_runs", query=query
        )

    def _get_task_run(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "task_run_id")
        return {"task_run": self._request_json("GET", f"/task-runs/{rid}", credentials)}

    def _run_task(self, params: dict, credentials: dict) -> dict:
        task = _required(params, "task")
        if "input" not in params or not isinstance(params["input"], (list, dict)):
            raise ExecutionError(BAD_REQUEST, "input must be an array or object")
        key = params.get("idempotencyKey") or str(uuid.uuid4())
        payload = {"task": task, "input": params["input"], "idempotencyKey": key}
        body = self._request_json("POST", "/task-runs", credentials, json_body=payload)
        return {"task_run": body, "idempotency_key": key}

    def _cancel_task_run(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "task_run_id")
        self._request_json("DELETE", f"/task-runs/{rid}", credentials)
        return {"canceled": True, "task_run_id": rid}


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any) -> str:
    """Percent-encode one URL path segment so a param can't add path or query."""
    text = str(value)
    if not text.strip() or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _path_id(params: dict, name: str) -> str:
    return _seg(_required(params, name))


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


def _unwrap(body: Any, resource_key: str) -> list:
    """Unwrap a Render list response into bare resource objects.

    Render list endpoints return ``[{"<resource>": {...}, "cursor": "..."}]``.
    Some endpoints return a bare array of objects instead. Handle both, and
    tolerate a ``None`` body.
    """
    if not isinstance(body, list):
        return []
    out = []
    for item in body:
        if isinstance(item, dict) and resource_key in item:
            out.append(item[resource_key])
        else:
            out.append(item)
    return out


def _last_cursor(body: Any) -> Optional[str]:
    if not isinstance(body, list) or not body:
        return None
    last = body[-1]
    if isinstance(last, dict):
        return last.get("cursor")
    return None


def _env_value_body(params: dict) -> dict:
    """Body for a single env var write: an explicit value or a generated one."""
    if params.get("generateValue"):
        return {"generateValue": True}
    if "value" not in params or params["value"] is None:
        raise ExecutionError(BAD_REQUEST, "provide value or set generateValue")
    return {"value": params["value"]}


def _mask_connection(body: Any) -> Any:
    """Mask every credential-bearing field in a connection-info response."""
    if not isinstance(body, dict):
        return body
    masked = body
    for field in _CONNECTION_SECRET_FIELDS:
        masked = scrub.mask(masked, field)
    return masked


def _scrub_env_group(body: Any) -> Any:
    """Mask env var values and drop secret file contents on an env group."""
    if not isinstance(body, dict):
        return body
    result = dict(body)
    env_vars = result.get("envVars")
    if isinstance(env_vars, list):
        result["envVars"] = [scrub.mask(v, "value") for v in env_vars]
    secret_files = result.get("secretFiles")
    if isinstance(secret_files, list):
        result["secretFiles"] = [scrub.drop(f, ["content"]) for f in secret_files]
    return result
