"""Netlify adapter — pure business logic for Netlify REST API.

Covers sites, deploys, builds, forms, hooks, environment variables, teams,
DNS, split tests, add-ons, dev servers, agent runners and Netlify DB.
Auth: OAuth 2.0 Bearer token via access_token.
API base: https://api.netlify.com/api/v1
"""

import re
from typing import Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

BASE_URL = "https://api.netlify.com/api/v1"
_BUILD_HOOK_URL_RE = re.compile(
    r"^https://api\.netlify\.com/build_hooks/[A-Za-z0-9]+(\?[^#]*)?$"
)


def _require(params: dict, name: str):
    value = params.get(name)
    if value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    return value


def _seg(params: dict, name: str) -> str:
    """Return a required param percent-encoded for use as one path segment."""
    value = str(_require(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid ID")
    return quote(value, safe="")


def _file_path(params: dict, name: str) -> str:
    """Return a required site-relative file path, encoded, without traversal."""
    parts = str(_require(params, name)).strip("/").split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid file path")
    return "/".join(quote(part, safe="") for part in parts)


def _optional(params: dict, *names: str) -> dict:
    return {n: params[n] for n in names if params.get(n) is not None}


def _pick(obj, fields) -> dict:
    if not isinstance(obj, dict):
        return {}
    return {f: obj.get(f) for f in fields}


def _pick_list(data, fields) -> list:
    if not isinstance(data, list):
        return []
    return [_pick(item, fields) for item in data]


class _NetlifyHTTPClient(HTTPClient):
    """HTTPClient with Netlify-specific 4xx message parsing."""

    def _classify_response(self, resp, extra_ok=None):
        code = resp.status_code
        if 400 <= code < 500 and code not in (401, 403, 404, 429):
            msg = resp.text
            try:
                msg = resp.json().get("message", msg) or msg
            except Exception:
                pass
            return ExecutionError(BAD_REQUEST, msg)
        return super()._classify_response(resp, extra_ok)


class NetlifyAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = _NetlifyHTTPClient(base_url=self.base_url, session=session)
        # Netlify has no idempotency keys, so billed creates are never retried.
        self.http_once = _NetlifyHTTPClient(
            base_url=self.base_url, session=session, max_retries=0
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "netlify.get_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "netlify.get_user": self._get_user,
            "netlify.sites.list": self._list_sites,
            "netlify.sites.get": self._get_site,
            "netlify.deploys.list": self._list_deploys,
            "netlify.deploys.get": self._get_deploy,
            "netlify.deploys.rollback": self._restore_deploy,
            "netlify.deploys.lock": self._lock_deploy,
            "netlify.deploys.unlock": self._unlock_deploy,
            "netlify.forms.list": self._list_forms,
            "netlify.forms.list_submissions": self._list_form_submissions,
            "netlify.env.list": self._list_env_vars,
            "netlify.env.set": self._set_env_var,
            "netlify.env.delete": self._delete_env_var,
            "netlify.hooks.list_build_hooks": self._list_build_hooks,
            "netlify.hooks.create_build_hook": self._create_build_hook,
            "netlify.hooks.delete_build_hook": self._delete_build_hook,
            "netlify.hooks.trigger_build": self._trigger_build,
            "netlify.sites.update": self._update_site,
            "netlify.sites.delete": self._delete_site,
            "netlify.deploys.restore": self._restore_deploy,
            "netlify.deploys.cancel": self._cancel_deploy,
            "netlify.forms.delete_submission": self._delete_submission,
            "netlify.functions.list": self._list_functions,
            "netlify.dns_zones.list": self._list_dns_zones,
            "netlify.dns_zones.list_records": self._list_dns_records,
            "netlify.dns_zones.create_record": self._create_dns_record,
            "netlify.dns_zones.delete_record": self._delete_dns_record,
            "netlify.notifications.list": self._list_notifications,
            "netlify.notifications.create": self._create_notification,
            "netlify.notifications.delete": self._delete_notification,
            "netlify.accounts.list": self._list_accounts,
            "netlify.accounts.get": self._get_account,
            "netlify.accounts.create": self._create_account,
            "netlify.accounts.update": self._update_account,
            "netlify.accounts.cancel": self._cancel_account,
            "netlify.accounts.list_types": self._list_account_types,
            "netlify.accounts.list_audit_events": self._list_audit_events,
            "netlify.accounts.list_payment_methods": self._list_payment_methods,
            "netlify.members.list": self._list_members,
            "netlify.members.get": self._get_member,
            "netlify.members.add": self._add_member,
            "netlify.members.update": self._update_member,
            "netlify.members.remove": self._remove_member,
            "netlify.sites.create": self._create_site,
            "netlify.sites.list_for_team": self._list_team_sites,
            "netlify.sites.enable": self._enable_site,
            "netlify.sites.disable": self._disable_site,
            "netlify.sites.unlink_repo": self._unlink_site_repo,
            "netlify.sites.rollback": self._rollback_site,
            "netlify.sites.purge_cache": self._purge_cache,
            "netlify.sites.get_metadata": self._get_site_metadata,
            "netlify.sites.update_metadata": self._update_site_metadata,
            "netlify.sites.list_deployed_branches": self._list_deployed_branches,
            "netlify.sites.list_files": self._list_site_files,
            "netlify.sites.get_file": self._get_site_file,
            "netlify.sites.get_dns": self._get_site_dns,
            "netlify.sites.configure_dns": self._configure_site_dns,
            "netlify.sites.get_ssl": self._get_site_ssl,
            "netlify.sites.provision_ssl": self._provision_site_ssl,
            "netlify.sites.list_certificates": self._list_site_certificates,
            "netlify.deploys.get_by_id": self._get_deploy_by_id,
            "netlify.deploys.delete": self._delete_deploy,
            "netlify.builds.list": self._list_builds,
            "netlify.builds.start": self._start_build,
            "netlify.builds.get": self._get_build,
            "netlify.builds.get_team_status": self._get_team_build_status,
            "netlify.hooks.get_build_hook": self._get_build_hook,
            "netlify.hooks.update_build_hook": self._update_build_hook,
            "netlify.forms.delete": self._delete_form,
            "netlify.forms.list_site_submissions": self._list_site_submissions,
            "netlify.forms.get_submission": self._get_submission,
            "netlify.notifications.get": self._get_notification,
            "netlify.notifications.update": self._update_notification,
            "netlify.notifications.enable": self._enable_notification,
            "netlify.notifications.list_types": self._list_notification_types,
            "netlify.env.list_vars": self._list_team_env_vars,
            "netlify.env.get_var": self._get_team_env_var,
            "netlify.env.create_vars": self._create_team_env_vars,
            "netlify.env.update_var": self._update_team_env_var,
            "netlify.env.set_var_value": self._set_team_env_var_value,
            "netlify.env.delete_var": self._delete_team_env_var,
            "netlify.env.delete_var_value": self._delete_team_env_var_value,
            "netlify.dns_zones.create": self._create_dns_zone,
            "netlify.dns_zones.get": self._get_dns_zone,
            "netlify.dns_zones.delete": self._delete_dns_zone,
            "netlify.dns_zones.transfer": self._transfer_dns_zone,
            "netlify.dns_zones.get_record": self._get_dns_record,
            "netlify.snippets.list": self._list_snippets,
            "netlify.snippets.get": self._get_snippet,
            "netlify.snippets.create": self._create_snippet,
            "netlify.snippets.update": self._update_snippet,
            "netlify.snippets.delete": self._delete_snippet,
            "netlify.deploy_keys.list": self._list_deploy_keys,
            "netlify.deploy_keys.get": self._get_deploy_key,
            "netlify.deploy_keys.create": self._create_deploy_key,
            "netlify.deploy_keys.delete": self._delete_deploy_key,
            "netlify.split_tests.list": self._list_split_tests,
            "netlify.split_tests.get": self._get_split_test,
            "netlify.split_tests.create": self._create_split_test,
            "netlify.split_tests.update": self._update_split_test,
            "netlify.split_tests.publish": self._publish_split_test,
            "netlify.split_tests.unpublish": self._unpublish_split_test,
            "netlify.assets.list": self._list_assets,
            "netlify.assets.get": self._get_asset,
            "netlify.assets.delete": self._delete_asset,
            "netlify.assets.get_public_url": self._get_asset_public_url,
            "netlify.services.list": self._list_services,
            "netlify.services.get": self._get_service,
            "netlify.services.get_manifest": self._get_service_manifest,
            "netlify.service_instances.list": self._list_service_instances,
            "netlify.service_instances.get": self._get_service_instance,
            "netlify.service_instances.create": self._create_service_instance,
            "netlify.service_instances.update": self._update_service_instance,
            "netlify.service_instances.delete": self._delete_service_instance,
            "netlify.dev_servers.list": self._list_dev_servers,
            "netlify.dev_servers.get": self._get_dev_server,
            "netlify.dev_servers.start": self._start_dev_server,
            "netlify.dev_servers.stop_branch": self._stop_branch_dev_servers,
            "netlify.dev_server_hooks.list": self._list_dev_server_hooks,
            "netlify.dev_server_hooks.get": self._get_dev_server_hook,
            "netlify.dev_server_hooks.create": self._create_dev_server_hook,
            "netlify.dev_server_hooks.update": self._update_dev_server_hook,
            "netlify.dev_server_hooks.delete": self._delete_dev_server_hook,
            "netlify.agent_runners.list": self._list_agent_runners,
            "netlify.agent_runners.get": self._get_agent_runner,
            "netlify.agent_runners.create": self._create_agent_runner,
            "netlify.agent_runners.stop": self._stop_agent_runner,
            "netlify.agent_runners.archive": self._archive_agent_runner,
            "netlify.agent_runners.get_diff": self._get_agent_runner_diff,
            "netlify.agent_runners.list_sessions": self._list_agent_sessions,
            "netlify.agent_runners.get_session": self._get_agent_session,
            "netlify.agent_runners.create_session": self._create_agent_session,
            "netlify.agent_runners.update_session": self._update_agent_session,
            "netlify.agent_runners.stop_session": self._stop_agent_session,
            "netlify.agent_runners.answer_session": self._answer_agent_session,
            "netlify.ai_gateway.list_providers": self._list_ai_gateway_providers,
            "netlify.database.create": self._create_database,
            "netlify.database.delete": self._delete_database,
            "netlify.database.list_branches": self._list_db_branches,
            "netlify.database.get_branch": self._get_db_branch,
            "netlify.database.create_branch": self._create_db_branch,
            "netlify.database.delete_branch": self._delete_db_branch,
            "netlify.database.reset_branch": self._reset_db_branch,
            "netlify.database.get_compute_settings": self._get_db_compute,
            "netlify.database.set_compute_settings": self._set_db_compute,
            "netlify.database.reset_compute_settings": self._clear_db_compute,
            "netlify.database.set_branch_compute_settings": self._set_db_branch_compute,
            "netlify.database.list_migrations": self._list_db_migrations,
            "netlify.database.get_migration": self._get_db_migration,
            "netlify.database.run_migrations": self._run_db_migrations,
            "netlify.database.list_snapshots": self._list_db_snapshots,
            "netlify.database.create_snapshot": self._create_db_snapshot,
            "netlify.database.delete_snapshot": self._delete_db_snapshot,
            "netlify.database.restore_snapshot": self._restore_db_snapshot,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _do_request(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        retry: bool = True,
        raw: bool = False,
        **kwargs,
    ):
        """Make an authenticated request to the Netlify API."""
        headers = {
            "Authorization": f"Bearer {credentials['access_token']}",
            **(kwargs.pop("headers", None) or {}),
        }
        client = self.http if retry else self.http_once
        resp = client.request(method, path, headers=headers, **kwargs)
        if raw:
            return resp
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # --- Identity / Verify ---

    def _get_user(self, params: dict, credentials: dict) -> dict:
        """Get the authenticated user (GET /user)."""
        data = self._do_request("GET", "/user", credentials)
        return {
            "user": {
                "id": data.get("id"),
                "email": data.get("email"),
                "full_name": data.get("full_name"),
                "avatar_url": data.get("avatar_url"),
                "created_at": data.get("created_at"),
                "last_login": data.get("last_login"),
            }
        }

    # --- Sites ---

    def _list_sites(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("filter"):
            query["filter"] = params["filter"]
        if params.get("name"):
            query["name"] = params["name"]
        if params.get("page"):
            query["page"] = params["page"]
        if params.get("per_page"):
            query["per_page"] = params["per_page"]

        result = self._do_request("GET", "/sites", credentials, params=query)

        sites = [
            {
                "id": s.get("id"),
                "name": s.get("name"),
                "url": s.get("url"),
                "ssl_url": s.get("ssl_url"),
                "custom_domain": s.get("custom_domain"),
                "state": s.get("state"),
                "created_at": s.get("created_at"),
                "updated_at": s.get("updated_at"),
            }
            for s in result
        ]
        return {"sites": sites}

    def _get_site(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")

        s = self._do_request("GET", f"/sites/{site_id}", credentials)

        return {
            "site": {
                "id": s.get("id"),
                "name": s.get("name"),
                "url": s.get("url"),
                "ssl_url": s.get("ssl_url"),
                "custom_domain": s.get("custom_domain"),
                "state": s.get("state"),
                "created_at": s.get("created_at"),
                "updated_at": s.get("updated_at"),
                "repo_url": s.get("build_settings", {}).get("repo_url")
                if s.get("build_settings")
                else None,
                "build_command": s.get("build_settings", {}).get("cmd")
                if s.get("build_settings")
                else None,
                "publish_dir": s.get("build_settings", {}).get("dir")
                if s.get("build_settings")
                else None,
            }
        }

    # --- Deploys ---

    def _list_deploys(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")

        query = _optional(params, "production", "state", "branch")
        if params.get("deploy_previews") is not None:
            query["deploy-previews"] = params["deploy_previews"]
        if params.get("latest_published") is not None:
            query["latest-published"] = params["latest_published"]
        if params.get("page"):
            query["page"] = params["page"]
        if params.get("per_page"):
            query["per_page"] = params["per_page"]

        result = self._do_request(
            "GET", f"/sites/{site_id}/deploys", credentials, params=query
        )

        deploys = [
            {
                "id": d.get("id"),
                "state": d.get("state"),
                "branch": d.get("branch"),
                "deploy_url": d.get("deploy_url"),
                "created_at": d.get("created_at"),
                "published_at": d.get("published_at"),
                "title": d.get("title"),
                "context": d.get("context"),
                "locked": d.get("locked"),
            }
            for d in result
        ]
        return {"deploys": deploys}

    def _get_deploy(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")
        deploy_id = _seg(params, "deploy_id")
        if not deploy_id:
            raise ExecutionError(BAD_REQUEST, "deploy_id is required")

        d = self._do_request(
            "GET", f"/sites/{site_id}/deploys/{deploy_id}", credentials
        )

        return {
            "deploy": {
                "id": d.get("id"),
                "state": d.get("state"),
                "branch": d.get("branch"),
                "deploy_url": d.get("deploy_url"),
                "created_at": d.get("created_at"),
                "published_at": d.get("published_at"),
                "title": d.get("title"),
                "context": d.get("context"),
                "locked": d.get("locked"),
                "error_message": d.get("error_message"),
            }
        }

    def _lock_deploy(self, params: dict, credentials: dict) -> dict:
        deploy_id = _seg(params, "deploy_id")
        if not deploy_id:
            raise ExecutionError(BAD_REQUEST, "deploy_id is required")

        d = self._do_request("POST", f"/deploys/{deploy_id}/lock", credentials)

        return {"deploy": {"id": d.get("id"), "locked": True}}

    def _unlock_deploy(self, params: dict, credentials: dict) -> dict:
        deploy_id = _seg(params, "deploy_id")
        if not deploy_id:
            raise ExecutionError(BAD_REQUEST, "deploy_id is required")

        d = self._do_request("POST", f"/deploys/{deploy_id}/unlock", credentials)

        return {"deploy": {"id": d.get("id"), "locked": False}}

    # --- Forms ---

    def _list_forms(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")

        query = {}
        if params.get("page"):
            query["page"] = params["page"]
        if params.get("per_page"):
            query["per_page"] = params["per_page"]

        result = self._do_request(
            "GET", f"/sites/{site_id}/forms", credentials, params=query
        )

        forms = [
            {
                "id": f.get("id"),
                "name": f.get("name"),
                "paths": f.get("paths"),
                "submission_count": f.get("submission_count"),
                "created_at": f.get("created_at"),
            }
            for f in result
        ]
        return {"forms": forms}

    def _list_form_submissions(self, params: dict, credentials: dict) -> dict:
        form_id = _seg(params, "form_id")
        if not form_id:
            raise ExecutionError(BAD_REQUEST, "form_id is required")

        query = {}
        if params.get("page"):
            query["page"] = params["page"]
        if params.get("per_page"):
            query["per_page"] = params["per_page"]

        result = self._do_request(
            "GET", f"/forms/{form_id}/submissions", credentials, params=query
        )

        submissions = [
            {
                "id": sub.get("id"),
                "number": sub.get("number"),
                "data": sub.get("data"),
                "created_at": sub.get("created_at"),
            }
            for sub in result
        ]
        return {"submissions": submissions}

    # --- Environment Variables ---

    def _list_env_vars(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")

        # Netlify env vars are in the /accounts/{account_id}/env endpoint
        # but also accessible via site build settings for simplicity
        s = self._do_request("GET", f"/sites/{site_id}", credentials)

        env = (
            s.get("build_settings", {}).get("env", {})
            if s.get("build_settings")
            else {}
        )
        variables = [{"key": k, "value": v} for k, v in env.items()]
        return {"variables": variables}

    def _set_env_var(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")
        key = params.get("key")
        if not key:
            raise ExecutionError(BAD_REQUEST, "key is required")
        value = params.get("value")
        if value is None:
            raise ExecutionError(BAD_REQUEST, "value is required")

        # Get current env, merge, and update via PATCH
        s = self._do_request("GET", f"/sites/{site_id}", credentials)
        env = (
            s.get("build_settings", {}).get("env", {})
            if s.get("build_settings")
            else {}
        )
        env[key] = value

        self._do_request(
            "PATCH",
            f"/sites/{site_id}",
            credentials,
            json={"build_settings": {"env": env}},
        )

        return {"key": key, "set": True}

    def _delete_env_var(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")
        key = params.get("key")
        if not key:
            raise ExecutionError(BAD_REQUEST, "key is required")

        s = self._do_request("GET", f"/sites/{site_id}", credentials)
        env = (
            s.get("build_settings", {}).get("env", {})
            if s.get("build_settings")
            else {}
        )
        env.pop(key, None)

        self._do_request(
            "PATCH",
            f"/sites/{site_id}",
            credentials,
            json={"build_settings": {"env": env}},
        )

        return {"key": key, "deleted": True}

    # --- Build Hooks ---

    def _list_build_hooks(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")

        result = self._do_request("GET", f"/sites/{site_id}/build_hooks", credentials)

        hooks = [
            {
                "id": h.get("id"),
                "title": h.get("title"),
                "branch": h.get("branch"),
                "url": h.get("url"),
                "created_at": h.get("created_at"),
            }
            for h in result
        ]
        return {"build_hooks": hooks}

    def _create_build_hook(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")
        title = params.get("title")
        if not title:
            raise ExecutionError(BAD_REQUEST, "title is required")

        body = {"title": title}
        if params.get("branch"):
            body["branch"] = params["branch"]

        h = self._do_request(
            "POST", f"/sites/{site_id}/build_hooks", credentials, json=body
        )

        return {
            "build_hook": {
                "id": h.get("id"),
                "title": h.get("title"),
                "branch": h.get("branch"),
                "url": h.get("url"),
            }
        }

    def _trigger_build(self, params: dict, credentials: dict) -> dict:
        build_hook_url = params.get("build_hook_url")
        if not build_hook_url:
            raise ExecutionError(BAD_REQUEST, "build_hook_url is required")
        if not _BUILD_HOOK_URL_RE.fullmatch(str(build_hook_url)):
            raise ExecutionError(
                BAD_REQUEST,
                "build_hook_url must be https://api.netlify.com/build_hooks/<id>",
            )

        # Build hooks are triggered via a simple POST to the hook URL
        # No auth needed for the hook URL itself, but we still validate creds exist.
        self.http.post(build_hook_url)
        return {"triggered": True}

    def _delete_build_hook(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")
        hook_id = _seg(params, "hook_id")
        if not hook_id:
            raise ExecutionError(BAD_REQUEST, "hook_id is required")

        self._do_request(
            "DELETE", f"/sites/{site_id}/build_hooks/{hook_id}", credentials
        )
        return {"deleted": True, "hook_id": hook_id}

    # --- Sites (write) ---

    def _update_site(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")
        patch = params.get("patch")
        if not patch:
            raise ExecutionError(BAD_REQUEST, "patch is required")

        data = self._do_request("PATCH", f"/sites/{site_id}", credentials, json=patch)
        return {
            "site": {
                "id": data.get("id"),
                "name": data.get("name"),
                "url": data.get("url"),
                "custom_domain": data.get("custom_domain"),
                "state": data.get("state"),
                "updated_at": data.get("updated_at"),
            }
        }

    def _delete_site(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")

        self._do_request("DELETE", f"/sites/{site_id}", credentials)
        return {"deleted": True, "site_id": site_id}

    # --- Deploys (write) ---

    def _restore_deploy(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        deploy_id = _seg(params, "deploy_id")

        d = self._do_request(
            "POST", f"/sites/{site_id}/deploys/{deploy_id}/restore", credentials
        )
        return {
            "deploy": {
                "id": d.get("id"),
                "state": d.get("state"),
                "deploy_url": d.get("deploy_url"),
                "published_at": d.get("published_at"),
            }
        }

    def _cancel_deploy(self, params: dict, credentials: dict) -> dict:
        deploy_id = _seg(params, "deploy_id")
        if not deploy_id:
            raise ExecutionError(BAD_REQUEST, "deploy_id is required")

        d = self._do_request("POST", f"/deploys/{deploy_id}/cancel", credentials)
        return {
            "deploy": {
                "id": d.get("id"),
                "state": d.get("state"),
            }
        }

    # --- Forms (write) ---

    def _delete_submission(self, params: dict, credentials: dict) -> dict:
        submission_id = _seg(params, "submission_id")
        if not submission_id:
            raise ExecutionError(BAD_REQUEST, "submission_id is required")

        self._do_request("DELETE", f"/submissions/{submission_id}", credentials)
        return {"deleted": True, "submission_id": submission_id}

    # --- Functions ---

    def _list_functions(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")

        query = _optional(params, "filter")
        data = self._do_request(
            "GET", f"/sites/{site_id}/functions", credentials, params=query
        )
        function_sets = data if isinstance(data, list) else []
        return {
            "functions": [
                {
                    "id": f.get("id"),
                    "name": f.get("n") or f.get("name"),
                    "sha": f.get("sha"),
                    "created_at": f.get("created_at"),
                    "updated_at": f.get("updated_at"),
                    "runtime": f.get("runtime"),
                    "branch": fs.get("branch"),
                }
                for fs in function_sets
                if isinstance(fs, dict)
                for f in fs.get("functions") or []
                if isinstance(f, dict)
            ]
        }

    # --- DNS Zones ---

    def _list_dns_zones(self, params: dict, credentials: dict) -> dict:
        query = _optional(params, "account_slug")
        data = self._do_request("GET", "/dns_zones", credentials, params=query)
        zones = data if isinstance(data, list) else []
        return {
            "zones": [
                {
                    "id": z.get("id"),
                    "name": z.get("name"),
                    "site_id": z.get("site_id"),
                    "account_slug": z.get("account_slug"),
                    "created_at": z.get("created_at"),
                    "updated_at": z.get("updated_at"),
                }
                for z in zones
            ]
        }

    def _list_dns_records(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        if not zone_id:
            raise ExecutionError(BAD_REQUEST, "zone_id is required")

        data = self._do_request("GET", f"/dns_zones/{zone_id}/dns_records", credentials)
        records = data if isinstance(data, list) else []
        return {
            "records": [
                {
                    "id": r.get("id"),
                    "hostname": r.get("hostname"),
                    "type": r.get("type"),
                    "value": r.get("value"),
                    "ttl": r.get("ttl"),
                    "priority": r.get("priority"),
                }
                for r in records
            ]
        }

    def _create_dns_record(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        if not zone_id:
            raise ExecutionError(BAD_REQUEST, "zone_id is required")
        rec_type = params.get("type")
        if not rec_type:
            raise ExecutionError(BAD_REQUEST, "type is required")
        hostname = params.get("hostname")
        if not hostname:
            raise ExecutionError(BAD_REQUEST, "hostname is required")
        value = params.get("value")
        if not value:
            raise ExecutionError(BAD_REQUEST, "value is required")

        body = {"type": rec_type, "hostname": hostname, "value": value}
        if params.get("ttl") is not None:
            body["ttl"] = params["ttl"]
        if params.get("priority") is not None:
            body["priority"] = params["priority"]
        body.update(_optional(params, "weight", "port", "flag", "tag"))

        r = self._do_request(
            "POST", f"/dns_zones/{zone_id}/dns_records", credentials, json=body
        )
        return {
            "record": {
                "id": r.get("id"),
                "hostname": r.get("hostname"),
                "type": r.get("type"),
                "value": r.get("value"),
                "ttl": r.get("ttl"),
                "priority": r.get("priority"),
            }
        }

    def _delete_dns_record(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        if not zone_id:
            raise ExecutionError(BAD_REQUEST, "zone_id is required")
        record_id = _seg(params, "record_id")
        if not record_id:
            raise ExecutionError(BAD_REQUEST, "record_id is required")

        self._do_request(
            "DELETE", f"/dns_zones/{zone_id}/dns_records/{record_id}", credentials
        )
        return {"deleted": True, "record_id": record_id}

    # --- Notifications ---

    def _list_notifications(self, params: dict, credentials: dict) -> dict:
        site_id = params.get("site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")

        query = {"site_id": site_id, **_optional(params, "form_id", "event")}
        data = self._do_request("GET", "/hooks", credentials, params=query)
        hooks = data if isinstance(data, list) else []
        return {"notifications": [self._shape_hook(h) for h in hooks]}

    def _create_notification(self, params: dict, credentials: dict) -> dict:
        site_id = params.get("site_id")
        if not site_id:
            raise ExecutionError(BAD_REQUEST, "site_id is required")
        event = params.get("event")
        if not event:
            raise ExecutionError(BAD_REQUEST, "event is required")
        type_ = params.get("type")
        if not type_:
            raise ExecutionError(BAD_REQUEST, "type is required")

        body = {"site_id": site_id, "event": event, "type": type_}
        if params.get("data") is not None:
            body["data"] = params["data"]

        h = self._do_request("POST", "/hooks", credentials, json=body)
        return {
            "notification": {
                "id": h.get("id"),
                "site_id": h.get("site_id"),
                "type": h.get("type"),
                "event": h.get("event"),
            }
        }

    def _delete_notification(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "hook_id")
        if not hook_id:
            raise ExecutionError(BAD_REQUEST, "hook_id is required")

        self._do_request("DELETE", f"/hooks/{hook_id}", credentials)
        return {"deleted": True, "hook_id": hook_id}

    # --- Teams ---

    _ACCOUNT_FIELDS = (
        "id",
        "name",
        "slug",
        "type",
        "type_id",
        "type_name",
        "billing_name",
        "billing_email",
        "billing_period",
        "owner_ids",
        "roles_allowed",
        "created_at",
        "updated_at",
    )
    _MEMBER_FIELDS = ("id", "full_name", "email", "avatar", "role")

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        query = _optional(params, "minimal")
        data = self._do_request("GET", "/accounts", credentials, params=query)
        return {"accounts": _pick_list(data, self._ACCOUNT_FIELDS)}

    def _get_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        data = self._do_request("GET", f"/accounts/{account_id}", credentials)
        return {"account": _pick(data, self._ACCOUNT_FIELDS)}

    def _create_account(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "type_id": _require(params, "type_id"),
            **_optional(params, "payment_method_id", "period", "extra_seats_block"),
        }
        data = self._do_request(
            "POST", "/accounts", credentials, json=body, retry=False
        )
        return {"account": _pick(data, self._ACCOUNT_FIELDS)}

    def _update_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        body = _optional(
            params,
            "name",
            "slug",
            "type_id",
            "extra_seats_block",
            "billing_name",
            "billing_email",
            "billing_details",
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PUT", f"/accounts/{account_id}", credentials, json=body
        )
        return {"account": _pick(data, self._ACCOUNT_FIELDS)}

    def _cancel_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        self._do_request("DELETE", f"/accounts/{account_id}", credentials)
        return {"cancelled": True, "account_id": params["account_id"]}

    def _list_account_types(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/accounts/types", credentials)
        return {
            "account_types": _pick_list(
                data,
                (
                    "id",
                    "name",
                    "description",
                    "monthly_dollar_price",
                    "yearly_dollar_price",
                    "monthly_seats_addon_dollar_price",
                    "yearly_seats_addon_dollar_price",
                ),
            )
        }

    def _list_audit_events(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        query = _optional(params, "query", "log_type", "page", "per_page")
        data = self._do_request(
            "GET", f"/accounts/{account_id}/audit", credentials, params=query
        )
        return {"events": _pick_list(data, ("id", "account_id", "payload"))}

    def _list_payment_methods(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/billing/payment_methods", credentials)
        return {
            "payment_methods": _pick_list(
                data,
                ("id", "method_name", "type", "state", "data", "created_at"),
            )
        }

    # --- Team members ---

    def _list_members(self, params: dict, credentials: dict) -> dict:
        slug = _seg(params, "account_slug")
        data = self._do_request("GET", f"/{slug}/members", credentials)
        return {"members": _pick_list(data, self._MEMBER_FIELDS)}

    def _get_member(self, params: dict, credentials: dict) -> dict:
        slug = _seg(params, "account_slug")
        member_id = _seg(params, "member_id")
        data = self._do_request("GET", f"/{slug}/members/{member_id}", credentials)
        return {"member": _pick(data, self._MEMBER_FIELDS)}

    def _add_member(self, params: dict, credentials: dict) -> dict:
        slug = _seg(params, "account_slug")
        body = {"email": _require(params, "email"), **_optional(params, "role")}
        data = self._do_request("POST", f"/{slug}/members", credentials, json=body)
        return {"members": _pick_list(data, self._MEMBER_FIELDS)}

    def _update_member(self, params: dict, credentials: dict) -> dict:
        slug = _seg(params, "account_slug")
        member_id = _seg(params, "member_id")
        body = _optional(params, "role", "site_access", "site_ids")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request(
            "PUT", f"/{slug}/members/{member_id}", credentials, json=body
        )
        return {"member": _pick(data, self._MEMBER_FIELDS)}

    def _remove_member(self, params: dict, credentials: dict) -> dict:
        slug = _seg(params, "account_slug")
        member_id = _seg(params, "member_id")
        self._do_request("DELETE", f"/{slug}/members/{member_id}", credentials)
        return {"removed": True, "member_id": params["member_id"]}

    # --- Sites (lifecycle, files, DNS, TLS) ---

    _SITE_FIELDS = (
        "id",
        "name",
        "url",
        "ssl_url",
        "admin_url",
        "custom_domain",
        "domain_aliases",
        "state",
        "account_id",
        "account_slug",
        "created_at",
        "updated_at",
    )
    _FILE_FIELDS = ("id", "path", "sha", "mime_type", "size")
    _CERT_FIELDS = ("state", "domains", "created_at", "updated_at", "expires_at")

    def _create_site(self, params: dict, credentials: dict) -> dict:
        body = _optional(params, "name", "custom_domain", "repo")
        query = _optional(params, "configure_dns")
        path = "/sites"
        if params.get("account_slug"):
            path = f"/{_seg(params, 'account_slug')}/sites"
        data = self._do_request("POST", path, credentials, json=body, params=query)
        return {"site": _pick(data, self._SITE_FIELDS)}

    def _list_team_sites(self, params: dict, credentials: dict) -> dict:
        slug = _seg(params, "account_slug")
        query = _optional(params, "name", "page", "per_page")
        data = self._do_request("GET", f"/{slug}/sites", credentials, params=query)
        return {"sites": _pick_list(data, self._SITE_FIELDS)}

    def _enable_site(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        self._do_request("PUT", f"/sites/{site_id}/enable", credentials)
        return {"enabled": True, "site_id": params["site_id"]}

    def _disable_site(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        reason = _require(params, "reason")
        self._do_request(
            "PUT", f"/sites/{site_id}/disable", credentials, params={"reason": reason}
        )
        return {"disabled": True, "site_id": params["site_id"]}

    def _unlink_site_repo(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("PUT", f"/sites/{site_id}/unlink_repo", credentials)
        return {"site": _pick(data, self._SITE_FIELDS)}

    def _rollback_site(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        self._do_request("PUT", f"/sites/{site_id}/rollback", credentials)
        return {"rolled_back": True, "site_id": params["site_id"]}

    def _purge_cache(self, params: dict, credentials: dict) -> dict:
        body = {"site_id": _require(params, "site_id")}
        if params.get("cache_tags"):
            body["cache_tags"] = params["cache_tags"]
        self._do_request("POST", "/purge", credentials, json=body)
        return {"purged": True, "site_id": params["site_id"]}

    def _get_site_metadata(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("GET", f"/sites/{site_id}/metadata", credentials)
        return {"metadata": data if isinstance(data, dict) else {}}

    def _update_site_metadata(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        metadata = params.get("metadata")
        if not isinstance(metadata, dict):
            raise ExecutionError(BAD_REQUEST, "metadata is required")
        self._do_request(
            "PUT", f"/sites/{site_id}/metadata", credentials, json=metadata
        )
        return {"updated": True, "site_id": params["site_id"]}

    def _list_deployed_branches(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/deployed-branches", credentials
        )
        return {
            "branches": _pick_list(
                data, ("id", "deploy_id", "name", "slug", "url", "ssl_url")
            )
        }

    def _list_site_files(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("GET", f"/sites/{site_id}/files", credentials)
        return {"files": _pick_list(data, self._FILE_FIELDS)}

    def _get_site_file(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        file_path = _file_path(params, "file_path")
        data = self._do_request(
            "GET", f"/sites/{site_id}/files/{file_path}", credentials
        )
        return {"file": _pick(data, self._FILE_FIELDS)}

    def _get_site_dns(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("GET", f"/sites/{site_id}/dns", credentials)
        return {"zones": _pick_list(data, self._ZONE_FIELDS)}

    def _configure_site_dns(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("PUT", f"/sites/{site_id}/dns", credentials)
        return {"zones": _pick_list(data, self._ZONE_FIELDS)}

    def _get_site_ssl(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("GET", f"/sites/{site_id}/ssl", credentials)
        return {"certificate": _pick(data, self._CERT_FIELDS)}

    def _provision_site_ssl(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        query = _optional(params, "certificate", "key", "ca_certificates")
        try:
            data = self._do_request(
                "POST", f"/sites/{site_id}/ssl", credentials, params=query
            )
        except ExecutionError as e:
            if not e.message.startswith("network error"):
                raise
            # The requests error text repeats the URL, whose query holds the private key.
            raise ExecutionError(
                e.code,
                f"network error calling POST /sites/{site_id}/ssl",
                retryable=e.retryable,
            ) from None
        return {"certificate": _pick(data, self._CERT_FIELDS)}

    def _list_site_certificates(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        domain = _require(params, "domain")
        data = self._do_request(
            "GET",
            f"/sites/{site_id}/ssl/certificates",
            credentials,
            params={"domain": domain},
        )
        return {"certificates": _pick_list(data, self._CERT_FIELDS)}

    # --- Deploys (by ID) and builds ---

    # skew_protection_token is a signing secret, so it is never picked.
    _DEPLOY_FIELDS = (
        "id",
        "site_id",
        "build_id",
        "state",
        "name",
        "branch",
        "commit_ref",
        "commit_url",
        "deploy_url",
        "deploy_ssl_url",
        "admin_url",
        "review_id",
        "review_url",
        "draft",
        "title",
        "context",
        "locked",
        "framework",
        "error_message",
        "created_at",
        "updated_at",
        "published_at",
    )
    _BUILD_FIELDS = ("id", "deploy_id", "sha", "done", "error", "created_at")
    _BUILD_HOOK_FIELDS = ("id", "title", "branch", "url", "site_id", "created_at")

    def _get_deploy_by_id(self, params: dict, credentials: dict) -> dict:
        deploy_id = _seg(params, "deploy_id")
        data = self._do_request("GET", f"/deploys/{deploy_id}", credentials)
        return {"deploy": _pick(data, self._DEPLOY_FIELDS)}

    def _delete_deploy(self, params: dict, credentials: dict) -> dict:
        deploy_id = _seg(params, "deploy_id")
        self._do_request("DELETE", f"/deploys/{deploy_id}", credentials)
        return {"deleted": True, "deploy_id": params["deploy_id"]}

    def _list_builds(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        query = _optional(params, "page", "per_page")
        data = self._do_request(
            "GET", f"/sites/{site_id}/builds", credentials, params=query
        )
        return {"builds": _pick_list(data, self._BUILD_FIELDS)}

    def _start_build(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        query = _optional(
            params, "branch", "clear_cache", "title", "draft", "commit_sha", "image"
        )
        data = self._do_request(
            "POST", f"/sites/{site_id}/builds", credentials, params=query
        )
        return {"build": _pick(data, self._BUILD_FIELDS)}

    def _get_build(self, params: dict, credentials: dict) -> dict:
        build_id = _seg(params, "build_id")
        data = self._do_request("GET", f"/builds/{build_id}", credentials)
        return {"build": _pick(data, self._BUILD_FIELDS)}

    def _get_team_build_status(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        data = self._do_request("GET", f"/{account_id}/builds/status", credentials)
        return {
            "status": _pick_list(
                data,
                ("active", "pending_concurrency", "enqueued", "build_count", "minutes"),
            )
        }

    def _get_build_hook(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        hook_id = _seg(params, "hook_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/build_hooks/{hook_id}", credentials
        )
        return {"build_hook": _pick(data, self._BUILD_HOOK_FIELDS)}

    def _update_build_hook(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        hook_id = _seg(params, "hook_id")
        body = _optional(params, "title", "branch")
        if not body:
            raise ExecutionError(BAD_REQUEST, "title or branch is required")
        self._do_request(
            "PUT", f"/sites/{site_id}/build_hooks/{hook_id}", credentials, json=body
        )
        return {"updated": True, "hook_id": params["hook_id"]}

    # --- Forms (site-level) and notification hooks ---

    _SUBMISSION_FIELDS = (
        "id",
        "number",
        "email",
        "name",
        "first_name",
        "last_name",
        "company",
        "summary",
        "body",
        "data",
        "created_at",
        "site_url",
    )
    _HOOK_FIELDS = (
        "id",
        "site_id",
        "type",
        "event",
        "data",
        "created_at",
        "updated_at",
        "disabled",
    )

    @classmethod
    def _shape_hook(cls, hook) -> dict:
        shaped = _pick(hook, cls._HOOK_FIELDS)
        # signature_secret is the outgoing webhook's JWS signing secret.
        shaped["data"] = scrub.drop(shaped["data"], ["signature_secret"])
        return shaped

    def _delete_form(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        form_id = _seg(params, "form_id")
        self._do_request("DELETE", f"/sites/{site_id}/forms/{form_id}", credentials)
        return {"deleted": True, "form_id": params["form_id"]}

    def _list_site_submissions(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        query = _optional(params, "page", "per_page")
        data = self._do_request(
            "GET", f"/sites/{site_id}/submissions", credentials, params=query
        )
        return {"submissions": _pick_list(data, self._SUBMISSION_FIELDS)}

    def _get_submission(self, params: dict, credentials: dict) -> dict:
        submission_id = _seg(params, "submission_id")
        data = self._do_request("GET", f"/submissions/{submission_id}", credentials)
        if isinstance(data, list):
            data = data[0] if data else {}
        return {"submission": _pick(data, self._SUBMISSION_FIELDS)}

    def _get_notification(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "hook_id")
        data = self._do_request("GET", f"/hooks/{hook_id}", credentials)
        return {"notification": self._shape_hook(data)}

    def _update_notification(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "hook_id")
        body = _optional(params, "type", "event", "data", "disabled")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request("PUT", f"/hooks/{hook_id}", credentials, json=body)
        return {"notification": self._shape_hook(data)}

    def _enable_notification(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "hook_id")
        data = self._do_request("POST", f"/hooks/{hook_id}/enable", credentials)
        return {"notification": self._shape_hook(data)}

    def _list_notification_types(self, params: dict, credentials: dict) -> dict:
        query = _optional(params, "site_id")
        data = self._do_request("GET", "/hooks/types", credentials, params=query)
        return {"types": _pick_list(data, ("name", "events", "fields"))}

    # --- Environment variables (team API) ---

    @staticmethod
    def _shape_env_var(var) -> dict:
        shaped = _pick(var, ("key", "scopes", "is_secret", "updated_at"))
        shaped["values"] = _pick_list(
            var.get("values") if isinstance(var, dict) else None,
            ("id", "value", "context", "context_parameter"),
        )
        return shaped

    def _env_path(self, params: dict, with_key: bool = False) -> str:
        path = f"/accounts/{_seg(params, 'account_id')}/env"
        if with_key:
            path += f"/{_seg(params, 'key')}"
        return path

    def _list_team_env_vars(self, params: dict, credentials: dict) -> dict:
        query = _optional(params, "context_name", "scope", "site_id")
        data = self._do_request(
            "GET", self._env_path(params), credentials, params=query
        )
        items = data if isinstance(data, list) else []
        return {"variables": [self._shape_env_var(v) for v in items]}

    def _get_team_env_var(self, params: dict, credentials: dict) -> dict:
        path = self._env_path(params, with_key=True)
        query = _optional(params, "site_id")
        data = self._do_request("GET", path, credentials, params=query)
        return {"variable": self._shape_env_var(data)}

    def _create_team_env_vars(self, params: dict, credentials: dict) -> dict:
        path = self._env_path(params)
        env_vars = params.get("env_vars")
        if not isinstance(env_vars, list) or not env_vars:
            raise ExecutionError(BAD_REQUEST, "env_vars is required")
        query = _optional(params, "site_id")
        data = self._do_request("POST", path, credentials, json=env_vars, params=query)
        items = data if isinstance(data, list) else []
        return {"variables": [self._shape_env_var(v) for v in items]}

    def _update_team_env_var(self, params: dict, credentials: dict) -> dict:
        path = self._env_path(params, with_key=True)
        values = params.get("values")
        if not isinstance(values, list) or not values:
            raise ExecutionError(BAD_REQUEST, "values is required")
        body = {"key": params.get("new_key") or params["key"], "values": values}
        body.update(_optional(params, "scopes", "is_secret"))
        query = _optional(params, "site_id")
        data = self._do_request("PUT", path, credentials, json=body, params=query)
        return {"variable": self._shape_env_var(data)}

    def _set_team_env_var_value(self, params: dict, credentials: dict) -> dict:
        path = self._env_path(params, with_key=True)
        if params.get("value") is None:
            raise ExecutionError(BAD_REQUEST, "value is required")
        body = _optional(params, "value", "context", "context_parameter")
        query = _optional(params, "site_id")
        data = self._do_request("PATCH", path, credentials, json=body, params=query)
        return {"variable": self._shape_env_var(data)}

    def _delete_team_env_var(self, params: dict, credentials: dict) -> dict:
        path = self._env_path(params, with_key=True)
        query = _optional(params, "site_id")
        self._do_request("DELETE", path, credentials, params=query)
        return {"deleted": True, "key": params["key"]}

    def _delete_team_env_var_value(self, params: dict, credentials: dict) -> dict:
        path = self._env_path(params, with_key=True)
        value_id = _seg(params, "value_id")
        query = _optional(params, "site_id")
        self._do_request(
            "DELETE", f"{path}/value/{value_id}", credentials, params=query
        )
        return {"deleted": True, "key": params["key"], "value_id": params["value_id"]}

    # --- DNS zones (manage) ---

    _ZONE_FIELDS = (
        "id",
        "name",
        "domain",
        "site_id",
        "account_id",
        "account_slug",
        "dns_servers",
        "supported_record_types",
        "errors",
        "ipv6_enabled",
        "dedicated",
        "created_at",
        "updated_at",
    )
    _RECORD_FIELDS = (
        "id",
        "hostname",
        "type",
        "value",
        "ttl",
        "priority",
        "weight",
        "port",
        "flag",
        "tag",
        "dns_zone_id",
        "site_id",
        "managed",
    )

    def _create_dns_zone(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            **_optional(params, "account_slug", "site_id"),
        }
        data = self._do_request("POST", "/dns_zones", credentials, json=body)
        return {"zone": _pick(data, self._ZONE_FIELDS)}

    def _get_dns_zone(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        data = self._do_request("GET", f"/dns_zones/{zone_id}", credentials)
        zone = _pick(data, self._ZONE_FIELDS)
        zone["records"] = _pick_list(
            data.get("records") if isinstance(data, dict) else None,
            self._RECORD_FIELDS,
        )
        return {"zone": zone}

    def _delete_dns_zone(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        self._do_request("DELETE", f"/dns_zones/{zone_id}", credentials)
        return {"deleted": True, "zone_id": params["zone_id"]}

    def _transfer_dns_zone(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        query = {
            "account_id": _require(params, "account_id"),
            "transfer_account_id": _require(params, "transfer_account_id"),
            "transfer_user_id": _require(params, "transfer_user_id"),
        }
        data = self._do_request(
            "PUT", f"/dns_zones/{zone_id}/transfer", credentials, params=query
        )
        return {"zone": _pick(data, self._ZONE_FIELDS)}

    def _get_dns_record(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        record_id = _seg(params, "record_id")
        data = self._do_request(
            "GET", f"/dns_zones/{zone_id}/dns_records/{record_id}", credentials
        )
        return {"record": _pick(data, self._RECORD_FIELDS)}

    # --- Snippet injection ---

    _SNIPPET_FIELDS = (
        "id",
        "site_id",
        "title",
        "general",
        "general_position",
        "goal",
        "goal_position",
    )

    def _snippet_body(self, params: dict) -> dict:
        return {
            "title": _require(params, "title"),
            **_optional(params, "general", "general_position", "goal", "goal_position"),
        }

    def _list_snippets(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("GET", f"/sites/{site_id}/snippets", credentials)
        return {"snippets": _pick_list(data, self._SNIPPET_FIELDS)}

    def _get_snippet(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        snippet_id = _seg(params, "snippet_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/snippets/{snippet_id}", credentials
        )
        return {"snippet": _pick(data, self._SNIPPET_FIELDS)}

    def _create_snippet(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request(
            "POST",
            f"/sites/{site_id}/snippets",
            credentials,
            json=self._snippet_body(params),
        )
        return {"snippet": _pick(data, self._SNIPPET_FIELDS)}

    def _update_snippet(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        snippet_id = _seg(params, "snippet_id")
        self._do_request(
            "PUT",
            f"/sites/{site_id}/snippets/{snippet_id}",
            credentials,
            json=self._snippet_body(params),
        )
        return {"updated": True, "snippet_id": params["snippet_id"]}

    def _delete_snippet(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        snippet_id = _seg(params, "snippet_id")
        self._do_request(
            "DELETE", f"/sites/{site_id}/snippets/{snippet_id}", credentials
        )
        return {"deleted": True, "snippet_id": params["snippet_id"]}

    # --- Deploy keys ---

    _DEPLOY_KEY_FIELDS = ("id", "public_key", "created_at")

    def _list_deploy_keys(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/deploy_keys", credentials)
        return {"deploy_keys": _pick_list(data, self._DEPLOY_KEY_FIELDS)}

    def _get_deploy_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "key_id")
        data = self._do_request("GET", f"/deploy_keys/{key_id}", credentials)
        return {"deploy_key": _pick(data, self._DEPLOY_KEY_FIELDS)}

    def _create_deploy_key(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("POST", "/deploy_keys", credentials)
        return {"deploy_key": _pick(data, self._DEPLOY_KEY_FIELDS)}

    def _delete_deploy_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "key_id")
        self._do_request("DELETE", f"/deploy_keys/{key_id}", credentials)
        return {"deleted": True, "key_id": params["key_id"]}

    # --- Split tests ---

    _SPLIT_TEST_FIELDS = (
        "id",
        "site_id",
        "name",
        "path",
        "branches",
        "active",
        "created_at",
        "updated_at",
        "unpublished_at",
    )

    @staticmethod
    def _split_body(params: dict) -> dict:
        branch_tests = params.get("branch_tests")
        if not isinstance(branch_tests, dict) or not branch_tests:
            raise ExecutionError(BAD_REQUEST, "branch_tests is required")
        return {"branch_tests": branch_tests}

    def _list_split_tests(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("GET", f"/sites/{site_id}/traffic_splits", credentials)
        return {"split_tests": _pick_list(data, self._SPLIT_TEST_FIELDS)}

    def _get_split_test(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        split_id = _seg(params, "split_test_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/traffic_splits/{split_id}", credentials
        )
        return {"split_test": _pick(data, self._SPLIT_TEST_FIELDS)}

    def _create_split_test(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request(
            "POST",
            f"/sites/{site_id}/traffic_splits",
            credentials,
            json=self._split_body(params),
        )
        return {"split_test": _pick(data, self._SPLIT_TEST_FIELDS)}

    def _update_split_test(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        split_id = _seg(params, "split_test_id")
        data = self._do_request(
            "PUT",
            f"/sites/{site_id}/traffic_splits/{split_id}",
            credentials,
            json=self._split_body(params),
        )
        return {"split_test": _pick(data, self._SPLIT_TEST_FIELDS)}

    def _publish_split_test(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        split_id = _seg(params, "split_test_id")
        self._do_request(
            "POST", f"/sites/{site_id}/traffic_splits/{split_id}/publish", credentials
        )
        return {"published": True, "split_test_id": params["split_test_id"]}

    def _unpublish_split_test(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        split_id = _seg(params, "split_test_id")
        self._do_request(
            "POST",
            f"/sites/{site_id}/traffic_splits/{split_id}/unpublish",
            credentials,
        )
        return {"published": False, "split_test_id": params["split_test_id"]}

    # --- Large Media assets ---

    _ASSET_FIELDS = (
        "id",
        "site_id",
        "creator_id",
        "name",
        "state",
        "content_type",
        "url",
        "visibility",
        "size",
        "created_at",
        "updated_at",
    )

    def _list_assets(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request("GET", f"/sites/{site_id}/assets", credentials)
        return {"assets": _pick_list(data, self._ASSET_FIELDS)}

    def _get_asset(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        asset_id = _seg(params, "asset_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/assets/{asset_id}", credentials
        )
        return {"asset": _pick(data, self._ASSET_FIELDS)}

    def _delete_asset(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        asset_id = _seg(params, "asset_id")
        self._do_request("DELETE", f"/sites/{site_id}/assets/{asset_id}", credentials)
        return {"deleted": True, "asset_id": params["asset_id"]}

    def _get_asset_public_url(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        asset_id = _seg(params, "asset_id")
        data = self._do_request(
            "GET",
            f"/sites/{site_id}/assets/{asset_id}/public_signature",
            credentials,
        )
        return {"url": data.get("url") if isinstance(data, dict) else None}

    # --- Add-on services ---

    _SERVICE_FIELDS = (
        "id",
        "name",
        "slug",
        "service_path",
        "description",
        "long_description",
        "events",
        "tags",
        "icon",
        "manifest_url",
        "environments",
        "created_at",
        "updated_at",
    )
    # env holds the add-on's provisioned credentials and auth_url embeds a
    # login token, so neither is picked.
    _INSTANCE_FIELDS = (
        "id",
        "url",
        "config",
        "external_attributes",
        "service_slug",
        "service_path",
        "service_name",
        "snippets",
        "created_at",
        "updated_at",
    )

    def _instance_path(self, params: dict, with_id: bool = False) -> str:
        site_id = _seg(params, "site_id")
        addon = _seg(params, "addon")
        path = f"/sites/{site_id}/services/{addon}/instances"
        if with_id:
            path += f"/{_seg(params, 'instance_id')}"
        return path

    def _list_services(self, params: dict, credentials: dict) -> dict:
        query = _optional(params, "search")
        data = self._do_request("GET", "/services/", credentials, params=query)
        return {"services": _pick_list(data, self._SERVICE_FIELDS)}

    def _get_service(self, params: dict, credentials: dict) -> dict:
        addon = _seg(params, "addon")
        data = self._do_request("GET", f"/services/{addon}", credentials)
        return {"service": _pick(data, self._SERVICE_FIELDS)}

    def _get_service_manifest(self, params: dict, credentials: dict) -> dict:
        addon = _seg(params, "addon")
        data = self._do_request("GET", f"/services/{addon}/manifest", credentials)
        return {"manifest": data if isinstance(data, dict) else {}}

    def _list_service_instances(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/service-instances", credentials
        )
        return {"instances": _pick_list(data, self._INSTANCE_FIELDS)}

    def _get_service_instance(self, params: dict, credentials: dict) -> dict:
        path = self._instance_path(params, with_id=True)
        data = self._do_request("GET", path, credentials)
        return {"instance": _pick(data, self._INSTANCE_FIELDS)}

    def _create_service_instance(self, params: dict, credentials: dict) -> dict:
        path = self._instance_path(params)
        config = params.get("config")
        data = self._do_request(
            "POST", path, credentials, json=config if isinstance(config, dict) else {}
        )
        return {"instance": _pick(data, self._INSTANCE_FIELDS)}

    def _update_service_instance(self, params: dict, credentials: dict) -> dict:
        path = self._instance_path(params, with_id=True)
        config = params.get("config")
        if not isinstance(config, dict):
            raise ExecutionError(BAD_REQUEST, "config is required")
        self._do_request("PUT", path, credentials, json=config)
        return {"updated": True, "instance_id": params["instance_id"]}

    def _delete_service_instance(self, params: dict, credentials: dict) -> dict:
        path = self._instance_path(params, with_id=True)
        self._do_request("DELETE", path, credentials)
        return {"deleted": True, "instance_id": params["instance_id"]}

    # --- Dev servers ---

    _DEV_SERVER_FIELDS = (
        "id",
        "site_id",
        "branch",
        "url",
        "state",
        "title",
        "created_at",
        "updated_at",
        "starting_at",
        "live_at",
        "error_at",
        "done_at",
    )
    _DEV_HOOK_FIELDS = ("id", "title", "branch", "type", "url", "site_id", "created_at")

    def _list_dev_servers(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        query = _optional(params, "page", "per_page")
        data = self._do_request(
            "GET", f"/sites/{site_id}/dev_servers", credentials, params=query
        )
        return {"dev_servers": _pick_list(data, self._DEV_SERVER_FIELDS)}

    def _get_dev_server(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        server_id = _seg(params, "dev_server_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/dev_servers/{server_id}", credentials
        )
        return {"dev_server": _pick(data, self._DEV_SERVER_FIELDS)}

    def _start_dev_server(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        query = _optional(params, "branch")
        data = self._do_request(
            "POST", f"/sites/{site_id}/dev_servers", credentials, params=query
        )
        return {"dev_servers": _pick_list(data, self._DEV_SERVER_FIELDS)}

    def _stop_branch_dev_servers(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        query = _optional(params, "branch")
        self._do_request(
            "DELETE", f"/sites/{site_id}/dev_servers", credentials, params=query
        )
        return {"stopping": True, "site_id": params["site_id"]}

    def _list_dev_server_hooks(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/dev_server_hooks", credentials
        )
        return {"hooks": _pick_list(data, self._DEV_HOOK_FIELDS)}

    def _get_dev_server_hook(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        hook_id = _seg(params, "hook_id")
        data = self._do_request(
            "GET", f"/sites/{site_id}/dev_server_hooks/{hook_id}", credentials
        )
        return {"hook": _pick(data, self._DEV_HOOK_FIELDS)}

    def _create_dev_server_hook(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        body = _optional(params, "title", "branch", "type")
        data = self._do_request(
            "POST", f"/sites/{site_id}/dev_server_hooks", credentials, json=body
        )
        return {"hook": _pick(data, self._DEV_HOOK_FIELDS)}

    def _update_dev_server_hook(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        hook_id = _seg(params, "hook_id")
        body = _optional(params, "title", "branch", "type")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        self._do_request(
            "PUT",
            f"/sites/{site_id}/dev_server_hooks/{hook_id}",
            credentials,
            json=body,
        )
        return {"updated": True, "hook_id": params["hook_id"]}

    def _delete_dev_server_hook(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        hook_id = _seg(params, "hook_id")
        self._do_request(
            "DELETE", f"/sites/{site_id}/dev_server_hooks/{hook_id}", credentials
        )
        return {"deleted": True, "hook_id": params["hook_id"]}

    # --- Agent runners and AI Gateway ---

    _AGENT_RUNNER_FIELDS = (
        "id",
        "site_id",
        "parent_agent_runner_id",
        "state",
        "title",
        "branch",
        "result_branch",
        "current_task",
        "sha",
        "merge_commit_sha",
        "base_deploy_id",
        "has_result_diff",
        "latest_session_deploy_id",
        "latest_session_deploy_url",
        "preview_state",
        "pr_url",
        "pr_branch",
        "pr_state",
        "pr_number",
        "pr_error",
        "created_at",
        "updated_at",
        "done_at",
    )
    _AGENT_SESSION_FIELDS = (
        "id",
        "agent_runner_id",
        "dev_server_id",
        "state",
        "title",
        "prompt",
        "agent_config",
        "result",
        "commit_sha",
        "deploy_id",
        "deploy_url",
        "duration",
        "usage",
        "interactions",
        "steps",
        "is_published",
        "created_at",
        "updated_at",
        "done_at",
        "paused_at",
    )

    def _session_path(self, params: dict, with_id: bool = False) -> str:
        path = f"/agent_runners/{_seg(params, 'agent_runner_id')}/sessions"
        if with_id:
            path += f"/{_seg(params, 'session_id')}"
        return path

    def _list_agent_runners(self, params: dict, credentials: dict) -> dict:
        query = {
            "site_id": _require(params, "site_id"),
            "account_id": _require(params, "account_id"),
        }
        query.update(
            _optional(
                params,
                "page",
                "per_page",
                "state",
                "title",
                "branch",
                "result_branch",
                "user_id",
                "from",
                "to",
            )
        )
        data = self._do_request("GET", "/agent_runners", credentials, params=query)
        return {"agent_runners": _pick_list(data, self._AGENT_RUNNER_FIELDS)}

    def _get_agent_runner(self, params: dict, credentials: dict) -> dict:
        runner_id = _seg(params, "agent_runner_id")
        data = self._do_request("GET", f"/agent_runners/{runner_id}", credentials)
        return {"agent_runner": _pick(data, self._AGENT_RUNNER_FIELDS)}

    def _create_agent_runner(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        body = {
            "prompt": _require(params, "prompt"),
            **_optional(
                params, "branch", "deploy_id", "agent", "model", "effort", "mode"
            ),
        }
        data = self._do_request(
            "POST",
            f"/sites/{site_id}/agent_runners",
            credentials,
            json=body,
            retry=False,
        )
        return {"agent_runner": _pick(data, self._AGENT_RUNNER_FIELDS)}

    def _stop_agent_runner(self, params: dict, credentials: dict) -> dict:
        runner_id = _seg(params, "agent_runner_id")
        self._do_request("POST", f"/agent_runners/{runner_id}/stop", credentials)
        return {"stopping": True, "agent_runner_id": params["agent_runner_id"]}

    def _archive_agent_runner(self, params: dict, credentials: dict) -> dict:
        runner_id = _seg(params, "agent_runner_id")
        self._do_request("POST", f"/agent_runners/{runner_id}/archive", credentials)
        return {"archived": True, "agent_runner_id": params["agent_runner_id"]}

    def _get_agent_runner_diff(self, params: dict, credentials: dict) -> dict:
        runner_id = _seg(params, "agent_runner_id")
        query = _optional(params, "page", "per_page", "strip_binary")
        resp = self._do_request(
            "GET",
            f"/agent_runners/{runner_id}/diff",
            credentials,
            params=query,
            raw=True,
        )
        return {"diff": resp.text}

    def _list_agent_sessions(self, params: dict, credentials: dict) -> dict:
        query = _optional(params, "page", "per_page", "state", "from", "to", "order_by")
        data = self._do_request(
            "GET", self._session_path(params), credentials, params=query
        )
        return {"sessions": _pick_list(data, self._AGENT_SESSION_FIELDS)}

    def _get_agent_session(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", self._session_path(params, with_id=True), credentials
        )
        return {"session": _pick(data, self._AGENT_SESSION_FIELDS)}

    def _create_agent_session(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params)
        body = {
            "prompt": _require(params, "prompt"),
            **_optional(params, "agent", "model", "mode"),
        }
        data = self._do_request("POST", path, credentials, json=body, retry=False)
        return {"session": _pick(data, self._AGENT_SESSION_FIELDS)}

    def _update_agent_session(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, with_id=True)
        if params.get("is_published") is None:
            raise ExecutionError(BAD_REQUEST, "is_published is required")
        data = self._do_request(
            "PATCH",
            path,
            credentials,
            params={"is_published": params["is_published"]},
        )
        return {"session": _pick(data, self._AGENT_SESSION_FIELDS)}

    def _stop_agent_session(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, with_id=True)
        self._do_request("POST", f"{path}/stop", credentials)
        return {"stopping": True, "session_id": params["session_id"]}

    def _answer_agent_session(self, params: dict, credentials: dict) -> dict:
        path = self._session_path(params, with_id=True)
        body = {"refId": _require(params, "ref_id")}
        body.update(_optional(params, "response", "skipped", "instruction"))
        data = self._do_request("POST", f"{path}/answers", credentials, json=body)
        return {"session": _pick(data, self._AGENT_SESSION_FIELDS)}

    def _list_ai_gateway_providers(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/ai-gateway/providers", credentials)
        providers = data.get("providers") if isinstance(data, dict) else None
        if not isinstance(providers, dict):
            providers = {}
        return {
            "providers": {
                name: _pick(p, ("token_env_var", "url_env_var", "models"))
                for name, p in providers.items()
            }
        }

    # --- Netlify DB ---

    # connection_string embeds the database password, so it is never picked.
    _DB_BRANCH_FIELDS = (
        "branch_id",
        "name",
        "state",
        "logical_size_bytes",
        "compute",
        "metadata",
        "created_at",
        "updated_at",
        "last_active_at",
    )
    _DB_COMPUTE_FIELDS = ("min_cu", "max_cu", "sleep_timeout_seconds")
    _DB_SNAPSHOT_FIELDS = (
        "id",
        "source_branch_id",
        "manual",
        "metadata",
        "timestamp",
        "created_at",
        "expires_at",
    )

    def _db_path(self, params: dict) -> str:
        return f"/sites/{_seg(params, 'site_id')}/database"

    def _db_compute_body(self, params: dict) -> dict:
        body = _optional(params, "min_cu", "max_cu", "sleep_timeout_seconds")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "min_cu, max_cu or sleep_timeout_seconds is required"
            )
        return body

    def _create_database(self, params: dict, credentials: dict) -> dict:
        body = _optional(params, "region")
        self._do_request("POST", self._db_path(params), credentials, json=body)
        return {"created": True, "site_id": params["site_id"]}

    def _delete_database(self, params: dict, credentials: dict) -> dict:
        self._do_request("DELETE", self._db_path(params), credentials)
        return {"deleted": True, "site_id": params["site_id"]}

    def _list_db_branches(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", f"{self._db_path(params)}/branches", credentials)
        branches = data.get("branches") if isinstance(data, dict) else None
        return {"branches": _pick_list(branches, self._DB_BRANCH_FIELDS)}

    def _get_db_branch(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/branch/{_seg(params, 'branch_id')}"
        data = self._do_request("GET", path, credentials)
        return {
            "branch": {
                "branch_id": params["branch_id"],
                "metadata": data.get("metadata") if isinstance(data, dict) else None,
            }
        }

    def _create_db_branch(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/branch"
        body = {
            "branch_id": _require(params, "branch_id"),
            **_optional(params, "parent_branch_id", "metadata"),
        }
        data = self._do_request("POST", path, credentials, json=body)
        return {
            "branch": {
                "branch_id": params["branch_id"],
                "metadata": data.get("metadata") if isinstance(data, dict) else None,
            }
        }

    def _delete_db_branch(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/branch/{_seg(params, 'branch_id')}"
        self._do_request("DELETE", path, credentials)
        return {"deleted": True, "branch_id": params["branch_id"]}

    def _reset_db_branch(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/branch/{_seg(params, 'branch_id')}/reset"
        body = _optional(params, "source_branch_id")
        query = _optional(params, "force")
        data = self._do_request("POST", path, credentials, json=body, params=query)
        return _pick(data, ("reset", "metadata"))

    def _get_db_compute(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/compute/settings"
        data = self._do_request("GET", path, credentials)
        return {"compute_settings": _pick(data, self._DB_COMPUTE_FIELDS)}

    def _set_db_compute(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/compute/settings"
        body = self._db_compute_body(params)
        data = self._do_request("PUT", path, credentials, json=body)
        return {"compute_settings": _pick(data, self._DB_COMPUTE_FIELDS)}

    def _clear_db_compute(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/compute/settings"
        self._do_request("DELETE", path, credentials)
        return {"reset": True, "site_id": params["site_id"]}

    def _set_db_branch_compute(self, params: dict, credentials: dict) -> dict:
        branch_id = _seg(params, "branch_id")
        path = f"{self._db_path(params)}/branch/{branch_id}/compute/settings"
        body = self._db_compute_body(params)
        data = self._do_request("PUT", path, credentials, json=body)
        return {"compute_settings": _pick(data, self._DB_COMPUTE_FIELDS)}

    def _list_db_migrations(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/migrations"
        query = _optional(params, "branch")
        data = self._do_request("GET", path, credentials, params=query)
        migrations = data.get("migrations") if isinstance(data, dict) else None
        return {
            "migrations": _pick_list(migrations, ("version", "name", "path", "applied"))
        }

    def _get_db_migration(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/migrations/{_seg(params, 'name')}"
        query = _optional(params, "branch")
        data = self._do_request("GET", path, credentials, params=query)
        return {"migration": _pick(data, ("version", "name", "path", "content"))}

    def _run_db_migrations(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/migrations/{_seg(params, 'deploy_id')}"
        body = _optional(params, "dry_run")
        data = self._do_request("POST", path, credentials, json=body)
        return {
            "ran": True,
            "deploy_id": params["deploy_id"],
            "result": data if isinstance(data, dict) else {},
        }

    def _list_db_snapshots(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", f"{self._db_path(params)}/snapshots", credentials
        )
        snapshots = data.get("snapshots") if isinstance(data, dict) else None
        return {"snapshots": _pick_list(snapshots, self._DB_SNAPSHOT_FIELDS)}

    def _create_db_snapshot(self, params: dict, credentials: dict) -> dict:
        body = _optional(params, "branch_id", "name", "metadata")
        data = self._do_request(
            "POST", f"{self._db_path(params)}/snapshot", credentials, json=body
        )
        return {"snapshot": _pick(data, self._DB_SNAPSHOT_FIELDS)}

    def _delete_db_snapshot(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/snapshot/{_seg(params, 'snapshot_id')}"
        self._do_request("DELETE", path, credentials)
        return {"deleted": True, "snapshot_id": params["snapshot_id"]}

    def _restore_db_snapshot(self, params: dict, credentials: dict) -> dict:
        path = f"{self._db_path(params)}/snapshot/{_seg(params, 'snapshot_id')}/restore"
        body = _optional(params, "branch_id")
        self._do_request("POST", path, credentials, json=body)
        return {"restored": True, "snapshot_id": params["snapshot_id"]}
