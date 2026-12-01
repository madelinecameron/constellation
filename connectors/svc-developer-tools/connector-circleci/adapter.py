"""CircleCI adapter — pure business logic for the CircleCI v2 REST API.

A few capabilities with no v2 equivalent (followed projects, job history,
step logs, SSH keys) call API v1.1 with the same token.

Auth: ``Circle-Token: <personal_api_token>`` header (CircleCI's convention,
not ``Authorization``). Credentials shape:
``{"personal_api_token": "<token>"}``.

Provider docs: https://circleci.com/docs/api/v2/

Pagination: CircleCI uses ``page-token`` (with a hyphen) in query strings
on most list endpoints and returns ``next_page_token`` in the body. The
adapter accepts ``page_token`` (underscore, Python-friendly) on the
parameter side and translates.
"""

from typing import Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    UPSTREAM_ERROR,
    probe_verify,
    scrub,
)

BASE_URL = "https://circleci.com/api/v2"
DEFAULT_STEP_OUTPUT_CHARS = 50_000
_VCS_PREFIXES = {"github.com": "gh", "bitbucket.org": "bb"}
DEFAULT_DEPLOY_PAGE_SIZE = 50


class CircleCIAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = (base_url or BASE_URL).rstrip("/")
        self.v1_base_url = self.base_url.removesuffix("/api/v2") + "/api/v1.1"
        self.http = HTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "circleci.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "circleci.get_me": self._get_me,
            "circleci.list_followed_projects": self._list_followed_projects,
            "circleci.get_project": self._get_project,
            "circleci.list_pipelines": self._list_pipelines,
            "circleci.get_pipeline": self._get_pipeline,
            "circleci.list_pipeline_workflows": self._list_pipeline_workflows,
            "circleci.get_workflow": self._get_workflow,
            "circleci.list_workflow_jobs": self._list_workflow_jobs,
            "circleci.get_job": self._get_job,
            "circleci.list_job_artifacts": self._list_job_artifacts,
            "circleci.get_job_tests": self._get_job_tests,
            "circleci.trigger_pipeline": self._trigger_pipeline,
            "circleci.cancel_workflow": self._cancel_workflow,
            "circleci.rerun_workflow": self._rerun_workflow,
            "circleci.approve_job": self._approve_job,
            "circleci.cancel_job": self._cancel_job,
            "circleci.list_project_env_vars": self._list_project_env_vars,
            "circleci.set_project_env_var": self._set_project_env_var,
            "circleci.delete_project_env_var": self._delete_project_env_var,
            "circleci.list_schedules": self._list_schedules,
            "circleci.get_schedule": self._get_schedule,
            "circleci.create_schedule": self._create_schedule,
            "circleci.delete_schedule": self._delete_schedule,
            "circleci.list_webhooks": self._list_webhooks,
            "circleci.create_webhook": self._create_webhook,
            "circleci.delete_webhook": self._delete_webhook,
            "circleci.get_user": self._get_user,
            "circleci.get_organization": self._get_organization,
            "circleci.create_organization": self._create_organization,
            "circleci.delete_organization": self._delete_organization,
            "circleci.list_url_orb_allow_list": self._list_url_orb_allow_list,
            "circleci.create_url_orb_allow_list_entry": (
                self._create_url_orb_allow_list_entry
            ),
            "circleci.delete_url_orb_allow_list_entry": (
                self._delete_url_orb_allow_list_entry
            ),
            "circleci.create_project": self._create_project,
            "circleci.delete_project": self._delete_project,
            "circleci.get_project_settings": self._get_project_settings,
            "circleci.update_project_settings": self._update_project_settings,
            "circleci.get_project_env_var": self._get_project_env_var,
            "circleci.list_checkout_keys": self._list_checkout_keys,
            "circleci.get_checkout_key": self._get_checkout_key,
            "circleci.create_checkout_key": self._create_checkout_key,
            "circleci.delete_checkout_key": self._delete_checkout_key,
            "circleci.list_org_pipelines": self._list_org_pipelines,
            "circleci.list_my_pipelines": self._list_my_pipelines,
            "circleci.get_pipeline_config": self._get_pipeline_config,
            "circleci.get_pipeline_values": self._get_pipeline_values,
            "circleci.run_pipeline": self._run_pipeline,
            "circleci.get_job_by_id": self._get_job_by_id,
            "circleci.cancel_job_by_id": self._cancel_job_by_id,
            "circleci.update_schedule": self._update_schedule,
            "circleci.get_webhook": self._get_webhook,
            "circleci.update_webhook": self._update_webhook,
            "circleci.list_contexts": self._list_contexts,
            "circleci.get_context": self._get_context,
            "circleci.create_context": self._create_context,
            "circleci.delete_context": self._delete_context,
            "circleci.list_context_env_vars": self._list_context_env_vars,
            "circleci.set_context_env_var": self._set_context_env_var,
            "circleci.delete_context_env_var": self._delete_context_env_var,
            "circleci.list_context_restrictions": self._list_context_restrictions,
            "circleci.create_context_restriction": self._create_context_restriction,
            "circleci.delete_context_restriction": self._delete_context_restriction,
            "circleci.get_project_insights_summary": self._get_project_insights_summary,
            "circleci.get_job_timeseries": self._get_job_timeseries,
            "circleci.get_org_insights_summary": self._get_org_insights_summary,
            "circleci.list_insights_branches": self._list_insights_branches,
            "circleci.list_flaky_tests": self._list_flaky_tests,
            "circleci.list_workflow_metrics": self._list_workflow_metrics,
            "circleci.list_workflow_runs": self._list_workflow_runs,
            "circleci.list_workflow_job_metrics": self._list_workflow_job_metrics,
            "circleci.get_workflow_summary": self._get_workflow_summary,
            "circleci.get_workflow_test_metrics": self._get_workflow_test_metrics,
            "circleci.get_org_oidc_claims": self._get_org_oidc_claims,
            "circleci.update_org_oidc_claims": self._update_org_oidc_claims,
            "circleci.delete_org_oidc_claims": self._delete_org_oidc_claims,
            "circleci.get_project_oidc_claims": self._get_project_oidc_claims,
            "circleci.update_project_oidc_claims": self._update_project_oidc_claims,
            "circleci.delete_project_oidc_claims": self._delete_project_oidc_claims,
            "circleci.list_policy_decisions": self._list_policy_decisions,
            "circleci.get_policy_decision": self._get_policy_decision,
            "circleci.get_policy_decision_bundle": self._get_policy_decision_bundle,
            "circleci.make_policy_decision": self._make_policy_decision,
            "circleci.get_policy_decision_settings": self._get_policy_decision_settings,
            "circleci.update_policy_decision_settings": (
                self._update_policy_decision_settings
            ),
            "circleci.get_policy_bundle": self._get_policy_bundle,
            "circleci.create_policy_bundle": self._create_policy_bundle,
            "circleci.get_policy_document": self._get_policy_document,
            "circleci.list_groups": self._list_groups,
            "circleci.get_group": self._get_group,
            "circleci.create_group": self._create_group,
            "circleci.delete_group": self._delete_group,
            "circleci.create_usage_export": self._create_usage_export,
            "circleci.get_usage_export": self._get_usage_export,
            "circleci.list_otel_exporters": self._list_otel_exporters,
            "circleci.create_otel_exporter": self._create_otel_exporter,
            "circleci.delete_otel_exporter": self._delete_otel_exporter,
            "circleci.list_pipeline_definitions": self._list_pipeline_definitions,
            "circleci.get_pipeline_definition": self._get_pipeline_definition,
            "circleci.create_pipeline_definition": self._create_pipeline_definition,
            "circleci.update_pipeline_definition": self._update_pipeline_definition,
            "circleci.delete_pipeline_definition": self._delete_pipeline_definition,
            "circleci.list_triggers": self._list_triggers,
            "circleci.get_trigger": self._get_trigger,
            "circleci.create_trigger": self._create_trigger,
            "circleci.update_trigger": self._update_trigger,
            "circleci.delete_trigger": self._delete_trigger,
            "circleci.list_deploy_environments": self._list_deploy_environments,
            "circleci.get_deploy_environment": self._get_deploy_environment,
            "circleci.list_deploy_components": self._list_deploy_components,
            "circleci.get_deploy_component": self._get_deploy_component,
            "circleci.list_deploy_component_versions": (
                self._list_deploy_component_versions
            ),
            "circleci.rollback_project": self._rollback_project,
            "circleci.list_projects": self._list_projects,
            "circleci.follow_project": self._follow_project,
            "circleci.list_recent_jobs": self._list_recent_jobs,
            "circleci.list_project_jobs": self._list_project_jobs,
            "circleci.get_job_steps": self._get_job_steps,
            "circleci.get_job_step_output": self._get_job_step_output,
            "circleci.list_latest_artifacts": self._list_latest_artifacts,
            "circleci.create_ssh_key": self._create_ssh_key,
            "circleci.delete_ssh_key": self._delete_ssh_key,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing ------------------------------------------------------

    def _token(self, credentials: dict) -> str:
        token = credentials.get("personal_api_token")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "personal_api_token is required")
        return token

    def _request(self, method: str, path: str, credentials: dict, **kwargs):
        token = self._token(credentials)
        headers = {
            "Circle-Token": token,
            "Accept": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        if method.upper() in {"POST", "PUT", "PATCH"} and "json" in kwargs:
            headers.setdefault("Content-Type", "application/json")
        resp = self.http.request(method, path, headers=headers, **kwargs)
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    def _require(self, params: dict, *fields: str):
        for field in fields:
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")

    def _id(self, params: dict, field: str) -> str:
        self._require(params, field)
        return _seg(params[field])

    def _project(self, params: dict, field: str = "project_slug") -> str:
        self._require(params, field)
        return _slug_path(params[field], field, (3,))

    def _org(self, params: dict, field: str = "org_slug") -> str:
        self._require(params, field)
        return _slug_path(params[field], field, (1, 2))

    def _list(
        self, path: str, params: dict, credentials: dict, mapping: Optional[dict] = None
    ) -> dict:
        query = _query(params, {"page_token": "page-token", **(mapping or {})})
        data = self._request("GET", path, credentials, params=query or None) or {}
        return {
            "items": data.get("items") or [],
            "next_page_token": data.get("next_page_token"),
        }

    # -- Identity / discovery -----------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/me", credentials)
        return {
            "user": {
                "id": data.get("id"),
                "login": data.get("login"),
                "name": data.get("name"),
            }
        }

    def _list_followed_projects(self, params: dict, credentials: dict) -> dict:
        # /me/collaborations returns the user's organizations (CircleCI v2
        # does not expose a per-user "followed projects" list). The slug
        # field is the canonical <vcs>/<org> prefix; downstream calls
        # require the operator (or a later list_org_projects sugar) to
        # append the repo name. Documented in SCHEMA.md as a known gap.
        data = self._request("GET", "/me/collaborations", credentials)
        items = data if isinstance(data, list) else []
        return {
            "projects": [
                {
                    "id": p.get("id"),
                    "vcs_type": p.get("vcs-type"),
                    "name": p.get("name"),
                    "slug": p.get("slug"),
                    "avatar_url": p.get("avatar_url"),
                }
                for p in items
            ]
        }

    def _get_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        data = self._request("GET", f"/project/{self._project(params)}", credentials)
        return {"project": data or {}}

    # -- Pipelines ----------------------------------------------------------

    def _list_pipelines(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        query: dict = {}
        if params.get("branch"):
            query["branch"] = params["branch"]
        if params.get("page_token"):
            query["page-token"] = params["page_token"]
        data = self._request(
            "GET",
            f"/project/{self._project(params)}/pipeline",
            credentials,
            params=query or None,
        )
        items = (data or {}).get("items") or []
        return {
            "items": [
                {
                    "id": p.get("id"),
                    "number": p.get("number"),
                    "state": p.get("state"),
                    "created_at": p.get("created_at"),
                    "trigger": p.get("trigger"),
                    "vcs": p.get("vcs"),
                }
                for p in items
            ],
            "next_page_token": (data or {}).get("next_page_token"),
        }

    def _get_pipeline(self, params: dict, credentials: dict) -> dict:
        if params.get("pipeline_id"):
            data = self._request(
                "GET", f"/pipeline/{self._id(params, 'pipeline_id')}", credentials
            )
        elif params.get("project_slug") and params.get("pipeline_number") is not None:
            data = self._request(
                "GET",
                f"/project/{self._project(params)}/pipeline/{_seg(params['pipeline_number'])}",
                credentials,
            )
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "either pipeline_id or (project_slug + pipeline_number) is required",
            )
        return {"pipeline": data or {}}

    def _list_pipeline_workflows(self, params: dict, credentials: dict) -> dict:
        self._require(params, "pipeline_id")
        query: dict = {}
        if params.get("page_token"):
            query["page-token"] = params["page_token"]
        data = self._request(
            "GET",
            f"/pipeline/{self._id(params, 'pipeline_id')}/workflow",
            credentials,
            params=query or None,
        )
        items = (data or {}).get("items") or []
        return {
            "items": [
                {
                    "id": w.get("id"),
                    "name": w.get("name"),
                    "status": w.get("status"),
                    "created_at": w.get("created_at"),
                    "stopped_at": w.get("stopped_at"),
                    "errors": w.get("errors"),
                }
                for w in items
            ],
            "next_page_token": (data or {}).get("next_page_token"),
        }

    # -- Workflows ----------------------------------------------------------

    def _get_workflow(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workflow_id")
        data = self._request(
            "GET", f"/workflow/{self._id(params, 'workflow_id')}", credentials
        )
        return {"workflow": data or {}}

    def _list_workflow_jobs(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workflow_id")
        data = self._request(
            "GET", f"/workflow/{self._id(params, 'workflow_id')}/job", credentials
        )
        items = (data or {}).get("items") or []
        return {
            "items": [
                {
                    "id": j.get("id"),
                    "job_number": j.get("job_number"),
                    "name": j.get("name"),
                    "status": j.get("status"),
                    "type": j.get("type"),
                    "dependencies": j.get("dependencies"),
                    "approval_request_id": j.get("approval_request_id"),
                }
                for j in items
            ]
        }

    # -- Jobs ---------------------------------------------------------------

    def _get_job(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "job_number")
        data = self._request(
            "GET",
            f"/project/{self._project(params)}/job/{self._id(params, 'job_number')}",
            credentials,
        )
        return {"job": data or {}}

    def _list_job_artifacts(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "job_number")
        data = self._request(
            "GET",
            f"/project/{self._project(params)}/{self._id(params, 'job_number')}/artifacts",
            credentials,
        )
        items = (data or {}).get("items") or []
        return {
            "items": [
                {
                    "path": a.get("path"),
                    "url": a.get("url"),
                    "node_index": a.get("node_index"),
                }
                for a in items
            ]
        }

    def _get_job_tests(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "job_number")
        data = self._request(
            "GET",
            f"/project/{self._project(params)}/{self._id(params, 'job_number')}/tests",
            credentials,
        )
        items = (data or {}).get("items") or []
        return {
            "items": [
                {
                    "name": t.get("name"),
                    "classname": t.get("classname"),
                    "file": t.get("file"),
                    "result": t.get("result"),
                    "message": t.get("message"),
                    "run_time": t.get("run_time"),
                }
                for t in items
            ]
        }

    # -- Triggers / writes --------------------------------------------------

    def _trigger_pipeline(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        if params.get("branch") and params.get("tag"):
            raise ExecutionError(BAD_REQUEST, "branch and tag are mutually exclusive")
        body: dict = {}
        if params.get("branch"):
            body["branch"] = params["branch"]
        if params.get("tag"):
            body["tag"] = params["tag"]
        if params.get("parameters") is not None:
            body["parameters"] = params["parameters"]
        data = self._request(
            "POST",
            f"/project/{self._project(params)}/pipeline",
            credentials,
            json=body,
        )
        return {
            "id": (data or {}).get("id"),
            "state": (data or {}).get("state"),
            "number": (data or {}).get("number"),
            "created_at": (data or {}).get("created_at"),
        }

    def _cancel_workflow(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workflow_id")
        data = self._request(
            "POST",
            f"/workflow/{self._id(params, 'workflow_id')}/cancel",
            credentials,
        )
        return {
            "message": (data or {}).get("message"),
            "workflow_id": params["workflow_id"],
        }

    def _rerun_workflow(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workflow_id")
        body: dict = {}
        if params.get("from_failed") is not None:
            body["from_failed"] = bool(params["from_failed"])
        if params.get("jobs") is not None:
            body["jobs"] = params["jobs"]
        if params.get("sparse_tree") is not None:
            body["sparse_tree"] = bool(params["sparse_tree"])
        if params.get("enable_ssh") is not None:
            body["enable_ssh"] = bool(params["enable_ssh"])
        data = self._request(
            "POST",
            f"/workflow/{self._id(params, 'workflow_id')}/rerun",
            credentials,
            json=body,
        )
        return {"workflow_id": (data or {}).get("workflow_id")}

    def _approve_job(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workflow_id", "approval_request_id")
        data = self._request(
            "POST",
            f"/workflow/{self._id(params, 'workflow_id')}/approve/{self._id(params, 'approval_request_id')}",
            credentials,
        )
        return {"message": (data or {}).get("message")}

    def _cancel_job(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "job_number")
        data = self._request(
            "POST",
            f"/project/{self._project(params)}/job/{self._id(params, 'job_number')}/cancel",
            credentials,
        )
        return {
            "message": (data or {}).get("message"),
            "job_number": params["job_number"],
        }

    # -- Env vars (scrubbed) ------------------------------------------------

    def _list_project_env_vars(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        data = self._request(
            "GET",
            f"/project/{self._project(params)}/envvar",
            credentials,
        )
        items = (data or {}).get("items") or []
        # CircleCI masks env var values to the last four chars (e.g.
        # "xxxxXYZ"), but those tail chars can still be enough to confirm a
        # guess about a credential. The variable *name* is the actionable
        # signal for an agent ("does FOO_API_KEY exist?"); the masked
        # value isn't. Drop it. See specs/connector-response-scrubbing.md.
        return {
            "items": [scrub.drop(v or {}, ["value"]) for v in items],
        }

    def _set_project_env_var(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "name", "value")
        data = self._request(
            "POST",
            f"/project/{self._project(params)}/envvar",
            credentials,
            json={"name": params["name"], "value": params["value"]},
        )
        # CircleCI returns the masked value; scrub it for safety.
        return {
            "name": (data or {}).get("name"),
        }

    def _delete_project_env_var(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "name")
        data = self._request(
            "DELETE",
            f"/project/{self._project(params)}/envvar/{self._id(params, 'name')}",
            credentials,
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "name": params["name"],
        }

    # -- Schedules ----------------------------------------------------------

    def _list_schedules(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        query: dict = {}
        if params.get("page_token"):
            query["page-token"] = params["page_token"]
        data = self._request(
            "GET",
            f"/project/{self._project(params)}/schedule",
            credentials,
            params=query or None,
        )
        items = (data or {}).get("items") or []
        return {
            "items": [
                {
                    "id": s.get("id"),
                    "name": s.get("name"),
                    "description": s.get("description"),
                    "timetable": s.get("timetable"),
                    "attribution_actor": s.get("attribution-actor") or s.get("actor"),
                    "parameters": s.get("parameters"),
                    "created_at": s.get("created-at"),
                    "updated_at": s.get("updated-at"),
                }
                for s in items
            ],
            "next_page_token": (data or {}).get("next_page_token"),
        }

    def _get_schedule(self, params: dict, credentials: dict) -> dict:
        self._require(params, "schedule_id")
        data = self._request(
            "GET", f"/schedule/{self._id(params, 'schedule_id')}", credentials
        )
        return {"schedule": data or {}}

    def _create_schedule(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "name", "attribution_actor", "timetable")
        body: dict = {
            "name": params["name"],
            "attribution-actor": params["attribution_actor"],
            "timetable": params["timetable"],
        }
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("parameters") is not None:
            body["parameters"] = params["parameters"]
        data = self._request(
            "POST",
            f"/project/{self._project(params)}/schedule",
            credentials,
            json=body,
        )
        return {"schedule": data or {}}

    def _delete_schedule(self, params: dict, credentials: dict) -> dict:
        self._require(params, "schedule_id")
        data = self._request(
            "DELETE", f"/schedule/{self._id(params, 'schedule_id')}", credentials
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "schedule_id": params["schedule_id"],
        }

    # -- Webhooks -----------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_id")
        data = self._request(
            "GET",
            "/webhook",
            credentials,
            params={
                "scope-id": params["project_id"],
                "scope-type": "project",
                **_query(params, {"is_enabled": "is-enabled"}),
            },
        )
        items = (data or {}).get("items") or []
        # Drop signing-secret echoes per response-scrubbing spec — the masked
        # tail isn't useful for an agent and could leak via logs.
        return {
            "items": [
                scrub.drop(w or {}, ["signing-secret", "signing_secret"]) for w in items
            ]
        }

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_id", "name", "events", "url", "signing_secret")
        body: dict = {
            "name": params["name"],
            "events": params["events"],
            "url": params["url"],
            "verify-tls": (
                bool(params["verify_tls"])
                if params.get("verify_tls") is not None
                else True
            ),
            "scope": {"id": params["project_id"], "type": "project"},
            "signing-secret": params["signing_secret"],
        }
        if params.get("is_enabled") is not None:
            body["is-enabled"] = bool(params["is_enabled"])
        data = self._request("POST", "/webhook", credentials, json=body)
        return {"webhook": scrub.drop(data or {}, ["signing-secret", "signing_secret"])}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        self._require(params, "webhook_id")
        data = self._request(
            "DELETE", f"/webhook/{self._id(params, 'webhook_id')}", credentials
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "webhook_id": params["webhook_id"],
        }

    # -- Users / organizations ----------------------------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", f"/user/{self._id(params, 'user_id')}", credentials)
        return {"user": data or {}}

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", f"/organization/{self._org(params)}", credentials)
        return {"organization": data or {}}

    def _create_organization(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name", "vcs_type")
        data = self._request(
            "POST",
            "/organization",
            credentials,
            json={"name": params["name"], "vcs_type": params["vcs_type"]},
        )
        return {"organization": data or {}}

    def _delete_organization(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "DELETE", f"/organization/{self._org(params)}", credentials
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "org_slug": params["org_slug"],
        }

    def _list_url_orb_allow_list(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"/organization/{self._org(params)}/url-orb-allow-list",
            credentials,
        )
        return {"items": (data or {}).get("items") or []}

    def _create_url_orb_allow_list_entry(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name", "prefix", "auth")
        data = self._request(
            "POST",
            f"/organization/{self._org(params)}/url-orb-allow-list",
            credentials,
            json=_body(params, ("name", "prefix", "auth")),
        )
        return {"id": (data or {}).get("id"), "message": (data or {}).get("message")}

    def _delete_url_orb_allow_list_entry(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "DELETE",
            f"/organization/{self._org(params)}/url-orb-allow-list/"
            f"{self._id(params, 'entry_id')}",
            credentials,
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "entry_id": params["entry_id"],
        }

    # -- Projects -----------------------------------------------------------

    def _create_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        data = self._request(
            "POST",
            f"/organization/{self._org(params)}/project",
            credentials,
            json={"name": params["name"]},
        )
        return {"project": data or {}}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        data = self._request("DELETE", f"/project/{self._project(params)}", credentials)
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "project_slug": params["project_slug"],
        }

    def _get_project_settings(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"/project/{self._project(params)}/settings", credentials
        )
        return {"settings": data or {}}

    def _update_project_settings(self, params: dict, credentials: dict) -> dict:
        self._require(params, "advanced")
        data = self._request(
            "PATCH",
            f"/project/{self._project(params)}/settings",
            credentials,
            json={"advanced": params["advanced"]},
        )
        return {"settings": data or {}}

    def _get_project_env_var(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"/project/{self._project(params)}/envvar/{self._id(params, 'name')}",
            credentials,
        )
        # value: masked tail of the secret, dropped as in list_project_env_vars.
        return {"env_var": scrub.drop(data or {}, ["value"])}

    def _list_checkout_keys(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"/project/{self._project(params)}/checkout-key",
            params,
            credentials,
            {"digest": "digest"},
        )

    def _get_checkout_key(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"/project/{self._project(params)}/checkout-key/"
            f"{self._id(params, 'fingerprint')}",
            credentials,
        )
        return {"checkout_key": data or {}}

    def _create_checkout_key(self, params: dict, credentials: dict) -> dict:
        self._require(params, "type")
        data = self._request(
            "POST",
            f"/project/{self._project(params)}/checkout-key",
            credentials,
            json={"type": params["type"]},
        )
        return {"checkout_key": data or {}}

    def _delete_checkout_key(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "DELETE",
            f"/project/{self._project(params)}/checkout-key/"
            f"{self._id(params, 'fingerprint')}",
            credentials,
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "fingerprint": params["fingerprint"],
        }

    # -- Pipelines (extended) -----------------------------------------------

    def _list_org_pipelines(self, params: dict, credentials: dict) -> dict:
        if params.get("org_slug"):
            self._org(params)
        return self._list(
            "/pipeline", params, credentials, {"org_slug": "org-slug", "mine": "mine"}
        )

    def _list_my_pipelines(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"/project/{self._project(params)}/pipeline/mine", params, credentials
        )

    def _get_pipeline_config(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"/pipeline/{self._id(params, 'pipeline_id')}/config", credentials
        )
        return {"config": data or {}}

    def _get_pipeline_values(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"/pipeline/{self._id(params, 'pipeline_id')}/values", credentials
        )
        return {"values": data or {}}

    def _run_pipeline(self, params: dict, credentials: dict) -> dict:
        path = f"/project/{self._project(params)}/pipeline/run"
        for field in ("config", "checkout"):
            ref = params.get(field) or {}
            if ref.get("branch") and ref.get("tag"):
                raise ExecutionError(
                    BAD_REQUEST,
                    f"{field}.branch and {field}.tag are mutually exclusive",
                )
        data = self._request(
            "POST",
            path,
            credentials,
            json=_body(params, ("definition_id", "config", "checkout", "parameters")),
        )
        return {
            "id": (data or {}).get("id"),
            "state": (data or {}).get("state"),
            "number": (data or {}).get("number"),
            "created_at": (data or {}).get("created_at"),
            "message": (data or {}).get("message"),
        }

    # -- Jobs by id ---------------------------------------------------------

    def _get_job_by_id(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", f"/jobs/{self._id(params, 'job_id')}", credentials)
        return {"job": data or {}}

    def _cancel_job_by_id(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST", f"/jobs/{self._id(params, 'job_id')}/cancel", credentials
        )
        return {"message": (data or {}).get("message"), "job_id": params["job_id"]}

    # -- Schedules / webhooks (extended) ------------------------------------

    def _update_schedule(self, params: dict, credentials: dict) -> dict:
        path = f"/schedule/{self._id(params, 'schedule_id')}"
        body = _body(
            params,
            ("name", "description", "timetable", "attribution_actor", "parameters"),
            {"attribution_actor": "attribution-actor"},
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", path, credentials, json=body)
        return {"schedule": data or {}}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"/webhook/{self._id(params, 'webhook_id')}", credentials
        )
        # signing_secret: masked HMAC key echo, dropped as in list_webhooks.
        return {"webhook": scrub.drop(data or {}, ["signing-secret", "signing_secret"])}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        path = f"/webhook/{self._id(params, 'webhook_id')}"
        body = _body(
            params,
            ("name", "events", "url", "signing_secret", "verify_tls", "is_enabled"),
            {
                "signing_secret": "signing-secret",
                "verify_tls": "verify-tls",
                "is_enabled": "is-enabled",
            },
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", path, credentials, json=body)
        # signing_secret: masked HMAC key echo, dropped as in list_webhooks.
        return {"webhook": scrub.drop(data or {}, ["signing-secret", "signing_secret"])}

    # -- Contexts -----------------------------------------------------------

    def _context_owner(self, params: dict) -> None:
        if bool(params.get("owner_id")) == bool(params.get("owner_slug")):
            raise ExecutionError(
                BAD_REQUEST, "exactly one of owner_id or owner_slug is required"
            )

    def _list_contexts(self, params: dict, credentials: dict) -> dict:
        self._context_owner(params)
        return self._list(
            "/context",
            params,
            credentials,
            {
                "owner_id": "owner-id",
                "owner_slug": "owner-slug",
                "owner_type": "owner-type",
            },
        )

    def _get_context(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"/context/{self._id(params, 'context_id')}", credentials
        )
        return {"context": data or {}}

    def _create_context(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        self._context_owner(params)
        if params.get("owner_slug") and params.get("owner_type") == "account":
            raise ExecutionError(BAD_REQUEST, "owner_type account requires owner_id")
        owner = (
            {"id": params["owner_id"]}
            if params.get("owner_id")
            else {"slug": params["owner_slug"]}
        )
        owner["type"] = params.get("owner_type") or "organization"
        data = self._request(
            "POST",
            "/context",
            credentials,
            json={"name": params["name"], "owner": owner},
        )
        return {"context": data or {}}

    def _delete_context(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "DELETE", f"/context/{self._id(params, 'context_id')}", credentials
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "context_id": params["context_id"],
        }

    def _list_context_env_vars(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"/context/{self._id(params, 'context_id')}/environment-variable",
            params,
            credentials,
        )

    def _set_context_env_var(self, params: dict, credentials: dict) -> dict:
        self._require(params, "value")
        data = self._request(
            "PUT",
            f"/context/{self._id(params, 'context_id')}/environment-variable/"
            f"{self._id(params, 'name')}",
            credentials,
            json={"value": params["value"]},
        )
        # value: never echo the secret back, even if the API starts returning it.
        return {"env_var": scrub.drop(data or {}, ["value"])}

    def _delete_context_env_var(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "DELETE",
            f"/context/{self._id(params, 'context_id')}/environment-variable/"
            f"{self._id(params, 'name')}",
            credentials,
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "name": params["name"],
        }

    def _list_context_restrictions(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"/context/{self._id(params, 'context_id')}/restrictions",
            params,
            credentials,
        )

    def _create_context_restriction(self, params: dict, credentials: dict) -> dict:
        self._require(params, "restriction_type", "restriction_value")
        data = self._request(
            "POST",
            f"/context/{self._id(params, 'context_id')}/restrictions",
            credentials,
            json=_body(params, ("restriction_type", "restriction_value")),
        )
        return {"restriction": data or {}}

    def _delete_context_restriction(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "DELETE",
            f"/context/{self._id(params, 'context_id')}/restrictions/"
            f"{self._id(params, 'restriction_id')}",
            credentials,
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "restriction_id": params["restriction_id"],
        }

    # -- Insights -----------------------------------------------------------

    def _insights_workflow(self, params: dict) -> str:
        return (
            f"/insights/{self._project(params)}/workflows/"
            f"{self._id(params, 'workflow_name')}"
        )

    def _branch_query(self, params: dict, **extra: str) -> dict:
        if params.get("branch") and params.get("all_branches"):
            raise ExecutionError(
                BAD_REQUEST, "branch and all_branches are mutually exclusive"
            )
        return {"branch": "branch", "all_branches": "all-branches", **extra}

    def _get_project_insights_summary(self, params: dict, credentials: dict) -> dict:
        path = f"/insights/pages/{self._project(params)}/summary"
        query = _query(
            params,
            {
                "reporting_window": "reporting-window",
                "branches": "branches",
                "workflow_names": "workflow-names",
            },
        )
        data = self._request("GET", path, credentials, params=query or None)
        return {"summary": data or {}}

    def _get_job_timeseries(self, params: dict, credentials: dict) -> dict:
        path = (
            f"/insights/time-series/{self._project(params)}/workflows/"
            f"{self._id(params, 'workflow_name')}/jobs"
        )
        return self._list(
            path,
            params,
            credentials,
            {
                "branch": "branch",
                "granularity": "granularity",
                "start_date": "start-date",
                "end_date": "end-date",
            },
        )

    def _get_org_insights_summary(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_slug")
        org = _slug_path(params["org_slug"], "org_slug", (2,))
        path = f"/insights/{org}/summary"
        query = _query(
            params,
            {"reporting_window": "reporting-window", "project_names": "project-names"},
        )
        data = self._request("GET", path, credentials, params=query or None)
        return {"summary": data or {}}

    def _list_insights_branches(self, params: dict, credentials: dict) -> dict:
        path = f"/insights/{self._project(params)}/branches"
        query = _query(params, {"workflow_name": "workflow-name"})
        data = self._request("GET", path, credentials, params=query or None) or {}
        return {"branches": data.get("branches") or []}

    def _list_flaky_tests(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"/insights/{self._project(params)}/flaky-tests", credentials
        )
        data = data or {}
        return {
            "flaky_tests": data.get("flaky-tests") or [],
            "total_flaky_tests": data.get("total-flaky-tests"),
        }

    def _list_workflow_metrics(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"/insights/{self._project(params)}/workflows",
            params,
            credentials,
            self._branch_query(params, reporting_window="reporting-window"),
        )

    def _list_workflow_runs(self, params: dict, credentials: dict) -> dict:
        return self._list(
            self._insights_workflow(params),
            params,
            credentials,
            self._branch_query(params, start_date="start-date", end_date="end-date"),
        )

    def _list_workflow_job_metrics(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._insights_workflow(params)}/jobs",
            params,
            credentials,
            self._branch_query(
                params, reporting_window="reporting-window", job_name="job-name"
            ),
        )

    def _get_workflow_summary(self, params: dict, credentials: dict) -> dict:
        path = f"{self._insights_workflow(params)}/summary"
        query = _query(params, self._branch_query(params))
        data = self._request("GET", path, credentials, params=query or None)
        return {"summary": data or {}}

    def _get_workflow_test_metrics(self, params: dict, credentials: dict) -> dict:
        path = f"{self._insights_workflow(params)}/test-metrics"
        query = _query(params, self._branch_query(params))
        data = self._request("GET", path, credentials, params=query or None)
        return {"test_metrics": data or {}}

    # -- OIDC custom claims -------------------------------------------------

    def _oidc_path(self, params: dict, project: bool) -> str:
        path = f"/org/{self._id(params, 'org_id')}"
        if project:
            path += f"/project/{self._id(params, 'project_id')}"
        return path + "/oidc-custom-claims"

    def _get_oidc_claims(self, params: dict, credentials: dict, project: bool) -> dict:
        data = self._request("GET", self._oidc_path(params, project), credentials)
        return {"claims": data or {}}

    def _update_oidc_claims(
        self, params: dict, credentials: dict, project: bool
    ) -> dict:
        path = self._oidc_path(params, project)
        body = _body(params, ("audience", "ttl"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "audience or ttl is required")
        data = self._request("PATCH", path, credentials, json=body)
        return {"claims": data or {}}

    def _delete_oidc_claims(
        self, params: dict, credentials: dict, project: bool
    ) -> dict:
        path = self._oidc_path(params, project)
        self._require(params, "claims")
        data = self._request(
            "DELETE",
            path,
            credentials,
            params={"claims": ",".join(params["claims"])},
        )
        return {"claims": data or {}}

    def _get_org_oidc_claims(self, params: dict, credentials: dict) -> dict:
        return self._get_oidc_claims(params, credentials, project=False)

    def _update_org_oidc_claims(self, params: dict, credentials: dict) -> dict:
        return self._update_oidc_claims(params, credentials, project=False)

    def _delete_org_oidc_claims(self, params: dict, credentials: dict) -> dict:
        return self._delete_oidc_claims(params, credentials, project=False)

    def _get_project_oidc_claims(self, params: dict, credentials: dict) -> dict:
        return self._get_oidc_claims(params, credentials, project=True)

    def _update_project_oidc_claims(self, params: dict, credentials: dict) -> dict:
        return self._update_oidc_claims(params, credentials, project=True)

    def _delete_project_oidc_claims(self, params: dict, credentials: dict) -> dict:
        return self._delete_oidc_claims(params, credentials, project=True)

    # -- Policy management --------------------------------------------------

    def _policy_path(self, params: dict) -> str:
        policy_context = params.get("policy_context") or "config"
        return f"/owner/{self._id(params, 'owner_id')}/context/{_seg(policy_context)}"

    def _list_policy_decisions(self, params: dict, credentials: dict) -> dict:
        path = f"{self._policy_path(params)}/decision"
        query = _query(
            params,
            {
                "status": "status",
                "after": "after",
                "before": "before",
                "branch": "branch",
                "project_id": "project_id",
                "build_number": "build_number",
                "offset": "offset",
            },
        )
        data = self._request("GET", path, credentials, params=query or None)
        return {"decisions": data if isinstance(data, list) else []}

    def _get_policy_decision(self, params: dict, credentials: dict) -> dict:
        path = f"{self._policy_path(params)}/decision/{self._id(params, 'decision_id')}"
        return {"decision": self._request("GET", path, credentials) or {}}

    def _get_policy_decision_bundle(self, params: dict, credentials: dict) -> dict:
        path = (
            f"{self._policy_path(params)}/decision/"
            f"{self._id(params, 'decision_id')}/policy-bundle"
        )
        return {"policy_bundle": self._request("GET", path, credentials) or {}}

    def _make_policy_decision(self, params: dict, credentials: dict) -> dict:
        path = f"{self._policy_path(params)}/decision"
        self._require(params, "input")
        data = self._request(
            "POST", path, credentials, json=_body(params, ("input", "metadata"))
        )
        return {"decision": data or {}}

    def _get_policy_decision_settings(self, params: dict, credentials: dict) -> dict:
        path = f"{self._policy_path(params)}/decision/settings"
        return {"settings": self._request("GET", path, credentials) or {}}

    def _update_policy_decision_settings(self, params: dict, credentials: dict) -> dict:
        path = f"{self._policy_path(params)}/decision/settings"
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "enabled is required")
        data = self._request(
            "PATCH", path, credentials, json={"enabled": bool(params["enabled"])}
        )
        return {"settings": data or {}}

    def _get_policy_bundle(self, params: dict, credentials: dict) -> dict:
        path = f"{self._policy_path(params)}/policy-bundle"
        return {"policy_bundle": self._request("GET", path, credentials) or {}}

    def _create_policy_bundle(self, params: dict, credentials: dict) -> dict:
        path = f"{self._policy_path(params)}/policy-bundle"
        if params.get("policies") is None:
            raise ExecutionError(BAD_REQUEST, "policies is required")
        data = self._request(
            "POST",
            path,
            credentials,
            params=_query(params, {"dry": "dry"}) or None,
            json={"policies": params["policies"]},
        )
        data = data or {}
        return {
            "created": data.get("created") or [],
            "modified": data.get("modified") or [],
            "deleted": data.get("deleted") or [],
        }

    def _get_policy_document(self, params: dict, credentials: dict) -> dict:
        path = (
            f"{self._policy_path(params)}/policy-bundle/"
            f"{self._id(params, 'policy_name')}"
        )
        return {"policy": self._request("GET", path, credentials) or {}}

    # -- Groups -------------------------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"/organizations/{self._id(params, 'org_id')}/groups",
            params,
            credentials,
            {"limit": "limit"},
        )

    def _get_group(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"/organizations/{self._id(params, 'org_id')}/groups/"
            f"{self._id(params, 'group_id')}",
            credentials,
        )
        return {"group": data or {}}

    def _create_group(self, params: dict, credentials: dict) -> dict:
        path = f"/organizations/{self._id(params, 'org_id')}/groups"
        self._require(params, "name")
        data = self._request(
            "POST", path, credentials, json=_body(params, ("name", "description"))
        )
        return {"group": data or {}}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "DELETE",
            f"/organizations/{self._id(params, 'org_id')}/groups/"
            f"{self._id(params, 'group_id')}",
            credentials,
        )
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "group_id": params["group_id"],
        }

    # -- Usage exports ------------------------------------------------------

    def _create_usage_export(self, params: dict, credentials: dict) -> dict:
        path = f"/organizations/{self._id(params, 'org_id')}/usage_export_job"
        self._require(params, "start", "end")
        data = self._request(
            "POST",
            path,
            credentials,
            json=_body(params, ("start", "end", "shared_org_ids")),
        )
        return {"usage_export": data or {}}

    def _get_usage_export(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"/organizations/{self._id(params, 'org_id')}/usage_export_job/"
            f"{self._id(params, 'usage_export_job_id')}",
            credentials,
        )
        return {"usage_export": data or {}}

    # -- OpenTelemetry exporters --------------------------------------------

    def _list_otel_exporters(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id")
        data = self._request(
            "GET", "/otel/exporters", credentials, params={"org-id": params["org_id"]}
        )
        items = data if isinstance(data, list) else (data or {}).get("items") or []
        # headers: auth headers for the telemetry backend, such as API keys.
        return {"items": [scrub.drop(e or {}, ["headers"]) for e in items]}

    def _create_otel_exporter(self, params: dict, credentials: dict) -> dict:
        self._require(params, "org_id", "endpoint", "protocol")
        data = self._request(
            "POST",
            "/otel/exporters",
            credentials,
            json=_body(
                params, ("org_id", "endpoint", "protocol", "insecure", "headers")
            ),
        )
        # headers: auth headers for the telemetry backend, such as API keys.
        return {"exporter": scrub.drop(data or {}, ["headers"])}

    def _delete_otel_exporter(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE",
            f"/otel/exporters/{self._id(params, 'otel_exporter_id')}",
            credentials,
        )
        return {"deleted": True, "otel_exporter_id": params["otel_exporter_id"]}

    # -- Pipeline definitions / triggers ------------------------------------

    def _definition_path(self, params: dict) -> str:
        return (
            f"/projects/{self._id(params, 'project_id')}/pipeline-definitions/"
            f"{self._id(params, 'pipeline_definition_id')}"
        )

    def _trigger_path(self, params: dict) -> str:
        return (
            f"/projects/{self._id(params, 'project_id')}/triggers/"
            f"{self._id(params, 'trigger_id')}"
        )

    def _list_pipeline_definitions(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"/projects/{self._id(params, 'project_id')}/pipeline-definitions",
            credentials,
        )
        return {"items": (data or {}).get("items") or []}

    def _get_pipeline_definition(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._definition_path(params), credentials)
        return {"pipeline_definition": data or {}}

    def _create_pipeline_definition(self, params: dict, credentials: dict) -> dict:
        path = f"/projects/{self._id(params, 'project_id')}/pipeline-definitions"
        self._require(params, "name", "config_source", "checkout_source")
        data = self._request(
            "POST",
            path,
            credentials,
            json=_body(
                params, ("name", "description", "config_source", "checkout_source")
            ),
        )
        return {"pipeline_definition": data or {}}

    def _update_pipeline_definition(self, params: dict, credentials: dict) -> dict:
        path = self._definition_path(params)
        body = _body(
            params, ("name", "description", "config_source", "checkout_source")
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", path, credentials, json=body)
        return {"pipeline_definition": data or {}}

    def _delete_pipeline_definition(self, params: dict, credentials: dict) -> dict:
        data = self._request("DELETE", self._definition_path(params), credentials)
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "pipeline_definition_id": params["pipeline_definition_id"],
        }

    def _list_triggers(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._definition_path(params)}/triggers", credentials
        )
        items = (data or {}).get("items") or []
        return {"items": [_scrub_trigger(t) for t in items]}

    def _get_trigger(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._trigger_path(params), credentials)
        return {"trigger": _scrub_trigger(data or {})}

    def _create_trigger(self, params: dict, credentials: dict) -> dict:
        path = f"{self._definition_path(params)}/triggers"
        self._require(params, "event_source")
        data = self._request(
            "POST", path, credentials, json=_body(params, _TRIGGER_FIELDS)
        )
        return {"trigger": _scrub_trigger(data or {})}

    def _update_trigger(self, params: dict, credentials: dict) -> dict:
        path = self._trigger_path(params)
        body = _body(params, _TRIGGER_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", path, credentials, json=body)
        return {"trigger": _scrub_trigger(data or {})}

    def _delete_trigger(self, params: dict, credentials: dict) -> dict:
        data = self._request("DELETE", self._trigger_path(params), credentials)
        return {
            "message": (data or {}).get("message"),
            "deleted": True,
            "trigger_id": params["trigger_id"],
        }

    # -- Deploys ------------------------------------------------------------

    def _deploy_list(
        self, path: str, params: dict, credentials: dict, mapping: dict
    ) -> dict:
        self._require(params, "org_id")
        query = {"page_size": params.get("page_size") or DEFAULT_DEPLOY_PAGE_SIZE}
        return self._list(
            path,
            {**params, **query},
            credentials,
            {"org_id": "org-id", "page_size": "page-size", **mapping},
        )

    def _list_deploy_environments(self, params: dict, credentials: dict) -> dict:
        return self._deploy_list("/deploy/environments", params, credentials, {})

    def _get_deploy_environment(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"/deploy/environments/{self._id(params, 'environment_id')}",
            credentials,
        )
        return {"environment": data or {}}

    def _list_deploy_components(self, params: dict, credentials: dict) -> dict:
        return self._deploy_list(
            "/deploy/components", params, credentials, {"project_id": "project-id"}
        )

    def _get_deploy_component(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"/deploy/components/{self._id(params, 'component_id')}",
            credentials,
        )
        return {"component": data or {}}

    def _list_deploy_component_versions(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"/deploy/components/{self._id(params, 'component_id')}/versions",
            params,
            credentials,
            {"environment_id": "environment-id"},
        )

    def _rollback_project(self, params: dict, credentials: dict) -> dict:
        path = f"/projects/{self._id(params, 'project_id')}/rollback"
        self._require(
            params,
            "component_name",
            "environment_name",
            "current_version",
            "target_version",
        )
        data = self._request(
            "POST",
            path,
            credentials,
            json=_body(
                params,
                (
                    "component_name",
                    "environment_name",
                    "current_version",
                    "target_version",
                    "namespace",
                    "reason",
                    "parameters",
                ),
            ),
        )
        return {
            "id": (data or {}).get("id"),
            "rollback_type": (data or {}).get("rollback_type"),
        }

    # -- API v1.1 (no v2 equivalent) ----------------------------------------

    def _v1(self, params: dict, *rest: str) -> str:
        return "/".join((self.v1_base_url, "project", self._project(params), *rest))

    def _v1_job_query(self, params: dict) -> dict:
        return {
            **_query(
                params, {"limit": "limit", "offset": "offset", "filter": "filter"}
            ),
            "shallow": "true",
        }

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", f"{self.v1_base_url}/projects", credentials)
        return {"projects": [_v1_project(p) for p in _as_list(data)]}

    def _follow_project(self, params: dict, credentials: dict) -> dict:
        data = self._request("POST", self._v1(params, "follow"), credentials) or {}
        first = data.get("first_build") or {}
        return {
            "followed": data.get("followed"),
            "first_job_number": first.get("build_num"),
        }

    def _list_recent_jobs(self, params: dict, credentials: dict) -> dict:
        query = self._v1_job_query(params)
        data = self._request(
            "GET", f"{self.v1_base_url}/recent-builds", credentials, params=query
        )
        return {"jobs": [_v1_job(j) for j in _as_list(data)]}

    def _list_project_jobs(self, params: dict, credentials: dict) -> dict:
        query = self._v1_job_query(params)
        rest = ("tree", _seg(params["branch"])) if params.get("branch") else ()
        data = self._request("GET", self._v1(params, *rest), credentials, params=query)
        return {"jobs": [_v1_job(j) for j in _as_list(data)]}

    def _v1_job_detail(self, params: dict, credentials: dict) -> dict:
        path = self._v1(params, self._id(params, "job_number"))
        return self._request("GET", path, credentials) or {}

    def _get_job_steps(self, params: dict, credentials: dict) -> dict:
        data = self._v1_job_detail(params, credentials)
        return {
            "job": _v1_job(data),
            "steps": [
                {
                    "name": step.get("name"),
                    "actions": [_v1_action(a) for a in step.get("actions") or []],
                }
                for step in data.get("steps") or []
            ],
        }

    def _get_job_step_output(self, params: dict, credentials: dict) -> dict:
        self._require(params, "step")
        step, index = params["step"], params.get("index") or 0
        data = self._v1_job_detail(params, credentials)
        action = next(
            (
                a
                for s in data.get("steps") or []
                for a in s.get("actions") or []
                if a.get("step") == step and (a.get("index") or 0) == index
            ),
            None,
        )
        if action is None:
            raise ExecutionError(NOT_FOUND, f"no action for step {step} index {index}")
        output_url = action.get("output_url")
        if not output_url:
            return {"action": _v1_action(action), "output": "", "truncated": False}
        if not str(output_url).startswith("https://"):
            raise ExecutionError(UPSTREAM_ERROR, "step output URL is not https")
        # output_url is presigned; it is fetched without the Circle-Token header.
        try:
            resp = self.http.request(
                "GET", output_url, headers={"Accept": "application/json"}
            )
        except ExecutionError as exc:
            if exc.code not in (INVALID_TOKEN, NOT_FOUND):
                raise
            raise ExecutionError(
                UPSTREAM_ERROR, "step log URL expired or unavailable", retryable=True
            ) from exc
        chunks = resp.json() if resp.content else []
        text = "".join(c.get("message") or "" for c in _as_list(chunks))
        limit = params.get("max_chars") or DEFAULT_STEP_OUTPUT_CHARS
        return {
            "action": _v1_action(action),
            "output": text[-limit:],
            "truncated": len(text) > limit,
        }

    def _list_latest_artifacts(self, params: dict, credentials: dict) -> dict:
        query = _query(params, {"branch": "branch", "filter": "filter"})
        data = self._request(
            "GET",
            self._v1(params, "latest", "artifacts"),
            credentials,
            params=query or None,
        )
        return {
            "items": [
                {
                    "path": a.get("path"),
                    "url": a.get("url"),
                    "node_index": a.get("node_index"),
                }
                for a in _as_list(data)
            ]
        }

    def _create_ssh_key(self, params: dict, credentials: dict) -> dict:
        self._require(params, "hostname", "private_key")
        self._request(
            "POST",
            self._v1(params, "ssh-key"),
            credentials,
            json={"hostname": params["hostname"], "private_key": params["private_key"]},
        )
        return {"created": True, "hostname": params["hostname"]}

    def _delete_ssh_key(self, params: dict, credentials: dict) -> dict:
        self._require(params, "fingerprint", "hostname")
        self._request(
            "DELETE",
            self._v1(params, "ssh-key"),
            credentials,
            json={"fingerprint": params["fingerprint"], "hostname": params["hostname"]},
        )
        return {"deleted": True, "fingerprint": params["fingerprint"]}


def _as_list(data) -> list:
    return [d for d in data if isinstance(d, dict)] if isinstance(data, list) else []


def _v1_slug(vcs_url, username, reponame):
    host = str(vcs_url or "").split("://")[-1].split("/")[0]
    prefix = _VCS_PREFIXES.get(host)
    if not (prefix and username and reponame):
        return None
    return f"{prefix}/{username}/{reponame}"


def _v1_project(p: dict) -> dict:
    return {
        "slug": _v1_slug(p.get("vcs_url"), p.get("username"), p.get("reponame")),
        "name": p.get("reponame"),
        "org": p.get("username"),
        "vcs_url": p.get("vcs_url"),
        "followed": p.get("followed"),
        "default_branch": p.get("default_branch"),
        "branches": sorted((p.get("branches") or {}).keys()),
    }


def _v1_job(j: dict) -> dict:
    workflows = j.get("workflows") or {}
    return {
        "job_number": j.get("build_num"),
        "slug": _v1_slug(j.get("vcs_url"), j.get("username"), j.get("reponame")),
        "job_name": workflows.get("job_name")
        or (j.get("build_parameters") or {}).get("CIRCLE_JOB"),
        "workflow_id": workflows.get("workflow_id"),
        "workflow_name": workflows.get("workflow_name"),
        "status": j.get("status"),
        "outcome": j.get("outcome"),
        "lifecycle": j.get("lifecycle"),
        "branch": j.get("branch"),
        "vcs_revision": j.get("vcs_revision"),
        "subject": j.get("subject"),
        "committer_name": j.get("committer_name"),
        "queued_at": j.get("queued_at"),
        "start_time": j.get("start_time"),
        "stop_time": j.get("stop_time"),
        "build_time_millis": j.get("build_time_millis"),
        "build_url": j.get("build_url"),
    }


def _v1_action(a: dict) -> dict:
    # output_url dropped: it is a presigned URL that grants log access without a token.
    return {
        "step": a.get("step"),
        "index": a.get("index"),
        "name": a.get("name"),
        "type": a.get("type"),
        "status": a.get("status"),
        "exit_code": a.get("exit_code"),
        "failed": a.get("failed"),
        "timedout": a.get("timedout"),
        "start_time": a.get("start_time"),
        "end_time": a.get("end_time"),
        "run_time_millis": a.get("run_time_millis"),
        "bash_command": a.get("bash_command"),
        "has_output": a.get("has_output"),
    }


def _seg(value) -> str:
    """Percent-encode one URL path segment and reject empty or dot segments."""
    text = "" if value is None else str(value)
    if text.strip() in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _slug_path(value, field: str, part_counts: tuple) -> str:
    """Encode a slash-separated slug (gh/acme/api) one segment at a time."""
    parts = str(value).split("/")
    if len(parts) not in part_counts:
        raise ExecutionError(BAD_REQUEST, f"invalid {field}: {value!r}")
    return "/".join(_seg(p) for p in parts)


def _query(params: dict, mapping: dict) -> dict:
    """Map set params to provider query keys; booleans become true/false."""
    out: dict = {}
    for name, key in mapping.items():
        value = params.get(name)
        if value is None or value == "":
            continue
        out[key] = ("true" if value else "false") if isinstance(value, bool) else value
    return out


def _body(params: dict, names: tuple, rename: Optional[dict] = None) -> dict:
    """Copy the set params into a request body, renaming keys where given."""
    rename = rename or {}
    return {
        rename.get(n, n): params[n]
        for n in names
        if params.get(n) is not None and params.get(n) != ""
    }


_TRIGGER_FIELDS = (
    "event_source",
    "event_preset",
    "event_name",
    "checkout_ref",
    "config_ref",
    "disabled",
    "parameters",
)


def _scrub_trigger(trigger):
    if not isinstance(trigger, dict):
        return trigger
    source = trigger.get("event_source")
    webhook = source.get("webhook") if isinstance(source, dict) else None
    if not isinstance(webhook, dict):
        return trigger
    # event_source.webhook.url: custom webhook URLs carry the trigger secret.
    return {
        **trigger,
        "event_source": {**source, "webhook": scrub.drop(webhook, ["url"])},
    }
