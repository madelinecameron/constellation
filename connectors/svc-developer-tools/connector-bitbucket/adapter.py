"""Bitbucket adapter — pure business logic for the Bitbucket Cloud REST 2.0 API.

Covers repositories, pull requests, commits, refs, source, reports, pipelines,
deployments, projects, workspaces, users, snippets, and webhooks.
Auth: OAuth 2.0 Bearer token via access_token.
Rate limit: 1,000 req/hr. Cursor-based pagination.
"""

import copy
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
)

BASE_URL = "https://api.bitbucket.org/2.0"


class BitbucketAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = HTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "bitbucket.user.get", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "bitbucket.repos.list": self._list_repos,
            "bitbucket.repos.get": self._get_repo,
            "bitbucket.repos.create": self._create_repo,
            "bitbucket.repos.delete": self._delete_repo,
            "bitbucket.pullrequests.list": self._list_pullrequests,
            "bitbucket.pullrequests.get": self._get_pullrequest,
            "bitbucket.pullrequests.create": self._create_pullrequest,
            "bitbucket.pullrequests.update": self._update_pullrequest,
            "bitbucket.pullrequests.merge": self._merge_pullrequest,
            "bitbucket.pullrequests.approve": self._approve_pullrequest,
            "bitbucket.pullrequests.comments.list": self._list_pr_comments,
            "bitbucket.pullrequests.comments.create": self._create_pr_comment,
            "bitbucket.pipelines.list": self._list_pipelines,
            "bitbucket.pipelines.get": self._get_pipeline,
            "bitbucket.pipelines.trigger": self._trigger_pipeline,
            # Pipelines extras
            "bitbucket.pipelines.stop": self._stop_pipeline,
            # Pull request extras
            "bitbucket.pullrequests.diff": self._pr_diff,
            "bitbucket.pullrequests.diffstat": self._pr_diffstat,
            "bitbucket.pullrequests.commits": self._pr_commits,
            "bitbucket.pullrequests.activity": self._pr_activity,
            "bitbucket.pullrequests.statuses": self._pr_statuses,
            "bitbucket.pullrequests.decline": self._pr_decline,
            "bitbucket.pullrequests.unapprove": self._pr_unapprove,
            "bitbucket.pullrequests.request_changes": self._pr_request_changes,
            "bitbucket.pullrequests.unrequest_changes": self._pr_unrequest_changes,
            "bitbucket.pullrequests.tasks.list": self._pr_tasks_list,
            "bitbucket.pullrequests.tasks.create": self._pr_tasks_create,
            "bitbucket.pullrequests.tasks.resolve": self._pr_tasks_resolve,
            # Commits
            "bitbucket.commits.list": self._commits_list,
            "bitbucket.commits.get": self._commits_get,
            "bitbucket.commits.diff": self._commits_diff,
            "bitbucket.commits.statuses.list": self._commits_statuses_list,
            "bitbucket.commits.statuses.set": self._commits_statuses_set,
            # Branches
            "bitbucket.branches.list": self._branches_list,
            "bitbucket.branches.get": self._branches_get,
            "bitbucket.branches.create": self._branches_create,
            "bitbucket.branches.delete": self._branches_delete,
            # Tags
            "bitbucket.tags.list": self._tags_list,
            "bitbucket.tags.create": self._tags_create,
            "bitbucket.tags.delete": self._tags_delete,
            # Source
            "bitbucket.source.read": self._source_read,
            "bitbucket.source.write": self._source_write,
            # Downloads
            "bitbucket.downloads.list": self._downloads_list,
            "bitbucket.downloads.delete": self._downloads_delete,
            "bitbucket.downloads.get": self._downloads_get,
            # User / workspaces
            "bitbucket.user.get": self._user_get,
            "bitbucket.workspaces.list": self._workspaces_list,
            # Webhooks
            "bitbucket.webhooks.list": self._webhooks_list,
            "bitbucket.webhooks.create": self._webhooks_create,
            "bitbucket.webhooks.delete": self._webhooks_delete,
            "bitbucket.downloads.upload": self._downloads_upload,
            "bitbucket.reports.annotations.bulk_upsert": self._annotations_bulk_upsert,
            "bitbucket.workspaces.code_search": self._ws_code_search,
            "bitbucket.snippets.create": self._snippets_create,
            "bitbucket.snippets.update": self._snippets_update,
            "bitbucket.snippets.files.get": self._snippets_files_get,
            "bitbucket.snippets.is_watching": self._snippets_is_watching,
            "bitbucket.pullrequests.comments.get": self._pr_comments_get,
            "bitbucket.pullrequests.comments.update": self._pr_comments_update,
            "bitbucket.pullrequests.comments.delete": self._pr_comments_delete,
            "bitbucket.pullrequests.comments.resolve": self._pr_comments_resolve,
            "bitbucket.pullrequests.comments.reopen": self._pr_comments_reopen,
            "bitbucket.pullrequests.tasks.get": self._pr_tasks_get,
            "bitbucket.pullrequests.tasks.update": self._pr_tasks_update,
            "bitbucket.pullrequests.tasks.delete": self._pr_tasks_delete,
            "bitbucket.pullrequests.patch": self._pr_patch,
            "bitbucket.pullrequests.conflicts": self._pr_conflicts,
            "bitbucket.pullrequests.merge_task_status": self._pr_merge_task_status,
            "bitbucket.pullrequests.mergeability": self._pr_mergeability,
            "bitbucket.pullrequests.repo_activity": self._pr_repo_activity,
            "bitbucket.pullrequests.for_commit": self._pr_for_commit,
            "bitbucket.pullrequests.for_user": self._pr_for_user,
            "bitbucket.default_reviewers.list": self._default_reviewers_list,
            "bitbucket.default_reviewers.effective": self._default_reviewers_effective,
            "bitbucket.default_reviewers.get": self._default_reviewers_get,
            "bitbucket.default_reviewers.add": self._default_reviewers_add,
            "bitbucket.default_reviewers.remove": self._default_reviewers_remove,
            "bitbucket.merge_queues.list": self._merge_queues_list,
            "bitbucket.merge_queues.get": self._merge_queues_get,
            "bitbucket.merge_queues.pullrequests.list": self._merge_queue_prs_list,
            "bitbucket.merge_queues.pullrequests.get": self._merge_queue_prs_get,
            "bitbucket.merge_queues.pullrequests.remove": self._merge_queue_prs_remove,
            "bitbucket.repos.update": self._repos_update,
            "bitbucket.repos.forks.list": self._repos_forks_list,
            "bitbucket.repos.forks.create": self._repos_forks_create,
            "bitbucket.repos.watchers.list": self._repos_watchers_list,
            "bitbucket.repos.permissions.users.list": self._repo_perm_users_list,
            "bitbucket.repos.permissions.users.get": self._repo_perm_users_get,
            "bitbucket.repos.permissions.users.set": self._repo_perm_users_set,
            "bitbucket.repos.permissions.users.delete": self._repo_perm_users_delete,
            "bitbucket.repos.permissions.groups.list": self._repo_perm_groups_list,
            "bitbucket.repos.permissions.groups.get": self._repo_perm_groups_get,
            "bitbucket.repos.permissions.groups.set": self._repo_perm_groups_set,
            "bitbucket.repos.permissions.groups.delete": self._repo_perm_groups_delete,
            "bitbucket.repos.override_settings.get": self._repo_override_get,
            "bitbucket.repos.override_settings.set": self._repo_override_set,
            "bitbucket.user.repository_permissions.list": self._user_repo_permissions,
            "bitbucket.webhooks.get": self._webhooks_get,
            "bitbucket.webhooks.update": self._webhooks_update,
            "bitbucket.commits.approve": self._commits_approve,
            "bitbucket.commits.unapprove": self._commits_unapprove,
            "bitbucket.commits.comments.list": self._commit_comments_list,
            "bitbucket.commits.comments.get": self._commit_comments_get,
            "bitbucket.commits.comments.create": self._commit_comments_create,
            "bitbucket.commits.comments.update": self._commit_comments_update,
            "bitbucket.commits.comments.delete": self._commit_comments_delete,
            "bitbucket.commits.diffstat": self._commits_diffstat,
            "bitbucket.commits.patch": self._commits_patch,
            "bitbucket.commits.merge_base": self._commits_merge_base,
            "bitbucket.commits.file_conflicts": self._commits_file_conflicts,
            "bitbucket.commits.list_by_refs": self._commits_list_by_refs,
            "bitbucket.commits.statuses.get": self._commit_status_get,
            "bitbucket.commits.statuses.update": self._commit_status_update,
            "bitbucket.refs.list": self._refs_list,
            "bitbucket.tags.get": self._tags_get,
            "bitbucket.source.root": self._source_root,
            "bitbucket.source.history": self._source_history,
            "bitbucket.reports.list": self._reports_list,
            "bitbucket.reports.get": self._reports_get,
            "bitbucket.reports.upsert": self._reports_upsert,
            "bitbucket.reports.delete": self._reports_delete,
            "bitbucket.reports.annotations.list": self._annotations_list,
            "bitbucket.reports.annotations.get": self._annotations_get,
            "bitbucket.reports.annotations.upsert": self._annotations_upsert,
            "bitbucket.reports.annotations.delete": self._annotations_delete,
            "bitbucket.branch_restrictions.list": self._branch_restrictions_list,
            "bitbucket.branch_restrictions.get": self._branch_restrictions_get,
            "bitbucket.branch_restrictions.create": self._branch_restrictions_create,
            "bitbucket.branch_restrictions.update": self._branch_restrictions_update,
            "bitbucket.branch_restrictions.delete": self._branch_restrictions_delete,
            "bitbucket.branching_model.get": self._branching_model_get,
            "bitbucket.branching_model.effective": self._branching_model_effective,
            "bitbucket.branching_model.settings.get": self._branching_model_settings_get,
            "bitbucket.branching_model.settings.update": self._branching_model_settings_update,
            "bitbucket.projects.branching_model.get": self._project_branching_model_get,
            "bitbucket.projects.branching_model.settings.get": self._project_branching_model_settings_get,
            "bitbucket.projects.branching_model.settings.update": self._project_branching_model_settings_update,
            "bitbucket.pipelines.steps.list": self._pipeline_steps_list,
            "bitbucket.pipelines.steps.get": self._pipeline_steps_get,
            "bitbucket.pipelines.steps.log": self._pipeline_steps_log,
            "bitbucket.pipelines.steps.container_log": self._pipeline_steps_container_log,
            "bitbucket.pipelines.test_reports.get": self._pipeline_test_reports_get,
            "bitbucket.pipelines.test_reports.cases": self._pipeline_test_cases,
            "bitbucket.pipelines.test_reports.case_reasons": self._pipeline_test_case_reasons,
            "bitbucket.pipelines.config.get": self._pipelines_config_get,
            "bitbucket.pipelines.config.update": self._pipelines_config_update,
            "bitbucket.pipelines.build_number.update": self._pipelines_build_number_update,
            "bitbucket.pipelines.schedules.list": self._pipeline_schedules_list,
            "bitbucket.pipelines.schedules.get": self._pipeline_schedules_get,
            "bitbucket.pipelines.schedules.create": self._pipeline_schedules_create,
            "bitbucket.pipelines.schedules.update": self._pipeline_schedules_update,
            "bitbucket.pipelines.schedules.delete": self._pipeline_schedules_delete,
            "bitbucket.pipelines.schedules.executions": self._pipeline_schedule_executions,
            "bitbucket.pipelines.ssh.key_pair.get": self._pipeline_key_pair_get,
            "bitbucket.pipelines.ssh.key_pair.update": self._pipeline_key_pair_update,
            "bitbucket.pipelines.ssh.key_pair.delete": self._pipeline_key_pair_delete,
            "bitbucket.pipelines.ssh.known_hosts.list": self._known_hosts_list,
            "bitbucket.pipelines.ssh.known_hosts.get": self._known_hosts_get,
            "bitbucket.pipelines.ssh.known_hosts.create": self._known_hosts_create,
            "bitbucket.pipelines.ssh.known_hosts.update": self._known_hosts_update,
            "bitbucket.pipelines.ssh.known_hosts.delete": self._known_hosts_delete,
            "bitbucket.pipelines.variables.list": self._pipeline_vars_list,
            "bitbucket.pipelines.variables.get": self._pipeline_vars_get,
            "bitbucket.pipelines.variables.create": self._pipeline_vars_create,
            "bitbucket.pipelines.variables.update": self._pipeline_vars_update,
            "bitbucket.pipelines.variables.delete": self._pipeline_vars_delete,
            "bitbucket.pipelines.workspace_variables.list": self._ws_vars_list,
            "bitbucket.pipelines.workspace_variables.get": self._ws_vars_get,
            "bitbucket.pipelines.workspace_variables.create": self._ws_vars_create,
            "bitbucket.pipelines.workspace_variables.update": self._ws_vars_update,
            "bitbucket.pipelines.workspace_variables.delete": self._ws_vars_delete,
            "bitbucket.pipelines.caches.list": self._pipeline_caches_list,
            "bitbucket.pipelines.caches.delete": self._pipeline_caches_delete,
            "bitbucket.pipelines.caches.delete_by_name": self._pipeline_caches_delete_by_name,
            "bitbucket.pipelines.caches.content_uri": self._pipeline_caches_content_uri,
            "bitbucket.pipelines.runners.list": self._repo_runners_list,
            "bitbucket.pipelines.runners.get": self._repo_runners_get,
            "bitbucket.pipelines.runners.create": self._repo_runners_create,
            "bitbucket.pipelines.runners.update": self._repo_runners_update,
            "bitbucket.pipelines.runners.delete": self._repo_runners_delete,
            "bitbucket.pipelines.workspace_runners.list": self._ws_runners_list,
            "bitbucket.pipelines.workspace_runners.get": self._ws_runners_get,
            "bitbucket.pipelines.workspace_runners.create": self._ws_runners_create,
            "bitbucket.pipelines.workspace_runners.update": self._ws_runners_update,
            "bitbucket.pipelines.workspace_runners.delete": self._ws_runners_delete,
            "bitbucket.environments.list": self._environments_list,
            "bitbucket.environments.get": self._environments_get,
            "bitbucket.environments.create": self._environments_create,
            "bitbucket.environments.rename": self._environments_rename,
            "bitbucket.environments.delete": self._environments_delete,
            "bitbucket.deployments.list": self._deployments_list,
            "bitbucket.deployments.get": self._deployments_get,
            "bitbucket.deployments.variables.list": self._deploy_vars_list,
            "bitbucket.deployments.variables.create": self._deploy_vars_create,
            "bitbucket.deployments.variables.update": self._deploy_vars_update,
            "bitbucket.deployments.variables.delete": self._deploy_vars_delete,
            "bitbucket.deploy_keys.list": self._deploy_keys_list,
            "bitbucket.deploy_keys.get": self._deploy_keys_get,
            "bitbucket.deploy_keys.create": self._deploy_keys_create,
            "bitbucket.deploy_keys.update": self._deploy_keys_update,
            "bitbucket.deploy_keys.delete": self._deploy_keys_delete,
            "bitbucket.projects.deploy_keys.list": self._project_deploy_keys_list,
            "bitbucket.projects.deploy_keys.get": self._project_deploy_keys_get,
            "bitbucket.projects.deploy_keys.create": self._project_deploy_keys_create,
            "bitbucket.projects.deploy_keys.delete": self._project_deploy_keys_delete,
            "bitbucket.projects.list": self._projects_list,
            "bitbucket.projects.get": self._projects_get,
            "bitbucket.projects.create": self._projects_create,
            "bitbucket.projects.update": self._projects_update,
            "bitbucket.projects.delete": self._projects_delete,
            "bitbucket.projects.default_reviewers.list": self._project_reviewers_list,
            "bitbucket.projects.default_reviewers.get": self._project_reviewers_get,
            "bitbucket.projects.default_reviewers.add": self._project_reviewers_add,
            "bitbucket.projects.default_reviewers.remove": self._project_reviewers_remove,
            "bitbucket.projects.permissions.users.list": self._project_perm_users_list,
            "bitbucket.projects.permissions.users.get": self._project_perm_users_get,
            "bitbucket.projects.permissions.users.set": self._project_perm_users_set,
            "bitbucket.projects.permissions.users.delete": self._project_perm_users_delete,
            "bitbucket.projects.permissions.groups.list": self._project_perm_groups_list,
            "bitbucket.projects.permissions.groups.get": self._project_perm_groups_get,
            "bitbucket.projects.permissions.groups.set": self._project_perm_groups_set,
            "bitbucket.projects.permissions.groups.delete": self._project_perm_groups_delete,
            "bitbucket.workspaces.get": self._workspaces_get,
            "bitbucket.workspaces.members.list": self._ws_members_list,
            "bitbucket.workspaces.members.get": self._ws_members_get,
            "bitbucket.workspaces.permissions.list": self._ws_permissions_list,
            "bitbucket.workspaces.permissions.repositories.list": self._ws_repo_permissions_list,
            "bitbucket.workspaces.permissions.repositories.get": self._ws_repo_permissions_get,
            "bitbucket.workspaces.hooks.list": self._ws_hooks_list,
            "bitbucket.workspaces.hooks.get": self._ws_hooks_get,
            "bitbucket.workspaces.hooks.create": self._ws_hooks_create,
            "bitbucket.workspaces.hooks.update": self._ws_hooks_update,
            "bitbucket.workspaces.hooks.delete": self._ws_hooks_delete,
            "bitbucket.workspaces.gpg_public_key": self._ws_gpg_public_key,
            "bitbucket.user.workspaces.permission": self._user_ws_permission,
            "bitbucket.users.get": self._users_get,
            "bitbucket.user.emails.list": self._user_emails_list,
            "bitbucket.user.emails.get": self._user_emails_get,
            "bitbucket.users.ssh_keys.list": self._ssh_keys_list,
            "bitbucket.users.ssh_keys.get": self._ssh_keys_get,
            "bitbucket.users.ssh_keys.create": self._ssh_keys_create,
            "bitbucket.users.ssh_keys.update": self._ssh_keys_update,
            "bitbucket.users.ssh_keys.delete": self._ssh_keys_delete,
            "bitbucket.users.gpg_keys.list": self._gpg_keys_list,
            "bitbucket.users.gpg_keys.get": self._gpg_keys_get,
            "bitbucket.users.gpg_keys.create": self._gpg_keys_create,
            "bitbucket.users.gpg_keys.delete": self._gpg_keys_delete,
            "bitbucket.hook_events.list": self._hook_events_list,
            "bitbucket.hook_events.types": self._hook_event_types,
            "bitbucket.snippets.list_workspace": self._snippets_list_workspace,
            "bitbucket.snippets.get": self._snippets_get,
            "bitbucket.snippets.delete": self._snippets_delete,
            "bitbucket.snippets.revisions.get": self._snippets_revision_get,
            "bitbucket.snippets.revisions.delete": self._snippets_revision_delete,
            "bitbucket.snippets.diff": self._snippets_diff,
            "bitbucket.snippets.patch": self._snippets_patch,
            "bitbucket.snippets.comments.list": self._snippet_comments_list,
            "bitbucket.snippets.comments.get": self._snippet_comments_get,
            "bitbucket.snippets.comments.create": self._snippet_comments_create,
            "bitbucket.snippets.comments.update": self._snippet_comments_update,
            "bitbucket.snippets.comments.delete": self._snippet_comments_delete,
            "bitbucket.snippets.commits.list": self._snippet_commits_list,
            "bitbucket.snippets.commits.get": self._snippet_commits_get,
            "bitbucket.snippets.watch": self._snippets_watch,
            "bitbucket.snippets.unwatch": self._snippets_unwatch,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _request(self, method: str, path: str, credentials: dict, **kwargs) -> dict:
        """Execute an HTTP request against the Bitbucket API."""
        raw = kwargs.pop("raw", False)
        access_token = credentials.get("access_token")
        if not access_token:
            raise ExecutionError(INVALID_TOKEN, "access_token is required")

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        # Only set JSON Content-Type when sending a JSON body — multipart and
        # GET requests must not have it.
        if "json" in kwargs and "Content-Type" not in headers:
            headers["Content-Type"] = "application/json"

        resp = self.http.request(method, path, headers=headers, **kwargs)

        if raw:
            return resp
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    def _repo_path(self, params: dict) -> str:
        return f"/repositories/{_seg(params['workspace'])}/{_seg(params['repo_slug'])}"

    def _pr_path(self, params: dict) -> str:
        return (
            f"{self._repo_path(params)}/pullrequests/{_seg(params['pull_request_id'])}"
        )

    def _require(self, params: dict, *fields: str):
        """Validate required parameters are present."""
        for field in fields:
            if not params.get(field):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")

    # --- Repos ---

    def _list_repos(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query_params = {}
        if params.get("page"):
            query_params["page"] = params["page"]
        if params.get("pagelen"):
            query_params["pagelen"] = params["pagelen"]
        if params.get("q"):
            query_params["q"] = params["q"]
        if params.get("sort"):
            query_params["sort"] = params["sort"]

        data = self._request(
            "GET",
            f"/repositories/{_seg(params['workspace'])}",
            credentials,
            params=query_params,
        )

        repos = data.get("values", [])
        return {
            "repos": [
                {
                    "uuid": r.get("uuid"),
                    "slug": r.get("slug"),
                    "name": r.get("name"),
                    "full_name": r.get("full_name"),
                    "description": r.get("description"),
                    "is_private": r.get("is_private"),
                    "language": r.get("language"),
                    "created_on": r.get("created_on"),
                    "updated_on": r.get("updated_on"),
                }
                for r in repos
            ],
            "next": data.get("next"),
        }

    def _get_repo(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")

        data = self._request(
            "GET",
            f"{self._repo_path(params)}",
            credentials,
        )

        return {
            "repo": {
                "uuid": data.get("uuid"),
                "slug": data.get("slug"),
                "name": data.get("name"),
                "full_name": data.get("full_name"),
                "description": data.get("description"),
                "is_private": data.get("is_private"),
                "language": data.get("language"),
                "mainbranch": data.get("mainbranch", {}).get("name"),
                "size": data.get("size"),
                "created_on": data.get("created_on"),
                "updated_on": data.get("updated_on"),
                "owner": data.get("owner", {}).get("display_name"),
            },
        }

    def _create_repo(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")

        body = {"scm": "git"}
        if params.get("name"):
            body["name"] = params["name"]
        if params.get("description"):
            body["description"] = params["description"]
        if "is_private" in params:
            body["is_private"] = params["is_private"]
        if params.get("language"):
            body["language"] = params["language"]
        if params.get("project"):
            body["project"] = {"key": params["project"]}
        for k in ("has_issues", "has_wiki", "fork_policy"):
            if params.get(k) is not None:
                body[k] = params[k]

        data = self._request(
            "POST",
            f"{self._repo_path(params)}",
            credentials,
            json=body,
        )

        return {
            "repo": {
                "uuid": data.get("uuid"),
                "slug": data.get("slug"),
                "name": data.get("name"),
                "full_name": data.get("full_name"),
            },
        }

    def _delete_repo(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")

        self._request(
            "DELETE",
            f"{self._repo_path(params)}",
            credentials,
        )

        return {"deleted": True, "repo_slug": params["repo_slug"]}

    # --- Pull Requests ---

    def _list_pullrequests(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")

        query_params = _query(params, "state", "q", "sort")

        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pullrequests",
            credentials,
            params=query_params,
        )

        prs = data.get("values", [])
        return {
            "pullrequests": [
                {
                    "id": pr.get("id"),
                    "title": pr.get("title"),
                    "state": pr.get("state"),
                    "author": pr.get("author", {}).get("display_name"),
                    "source_branch": pr.get("source", {}).get("branch", {}).get("name"),
                    "destination_branch": pr.get("destination", {})
                    .get("branch", {})
                    .get("name"),
                    "created_on": pr.get("created_on"),
                    "updated_on": pr.get("updated_on"),
                    "comment_count": pr.get("comment_count"),
                    "task_count": pr.get("task_count"),
                }
                for pr in prs
            ],
            "next": data.get("next"),
        }

    def _get_pullrequest(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")

        data = self._request(
            "GET",
            f"{self._pr_path(params)}",
            credentials,
        )

        return {
            "pullrequest": {
                "id": data.get("id"),
                "title": data.get("title"),
                "description": data.get("description"),
                "state": data.get("state"),
                "author": data.get("author", {}).get("display_name"),
                "source_branch": data.get("source", {}).get("branch", {}).get("name"),
                "destination_branch": data.get("destination", {})
                .get("branch", {})
                .get("name"),
                "merge_commit": data.get("merge_commit", {}).get("hash")
                if data.get("merge_commit")
                else None,
                "close_source_branch": data.get("close_source_branch"),
                "created_on": data.get("created_on"),
                "updated_on": data.get("updated_on"),
                "comment_count": data.get("comment_count"),
                "task_count": data.get("task_count"),
                "reviewers": [r.get("display_name") for r in data.get("reviewers", [])],
                "participants": [
                    {
                        "user": p.get("user", {}).get("display_name"),
                        "role": p.get("role"),
                        "approved": p.get("approved"),
                    }
                    for p in data.get("participants", [])
                ],
            },
        }

    def _create_pullrequest(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "title", "source_branch")

        body = {
            "title": params["title"],
            "source": {"branch": {"name": params["source_branch"]}},
        }
        if params.get("destination_branch"):
            body["destination"] = {"branch": {"name": params["destination_branch"]}}
        if params.get("description"):
            body["description"] = params["description"]
        if "close_source_branch" in params:
            body["close_source_branch"] = params["close_source_branch"]
        if params.get("reviewers"):
            body["reviewers"] = [{"uuid": r} for r in params["reviewers"]]
        if params.get("draft") is not None:
            body["draft"] = params["draft"]
        if params.get("source_repository"):
            body["source"]["repository"] = {"full_name": params["source_repository"]}
        if params.get("source_commit"):
            body["source"]["commit"] = {"hash": params["source_commit"]}

        data = self._request(
            "POST",
            f"{self._repo_path(params)}/pullrequests",
            credentials,
            json=body,
        )

        return {
            "pullrequest": {
                "id": data.get("id"),
                "title": data.get("title"),
                "state": data.get("state"),
                "source_branch": data.get("source", {}).get("branch", {}).get("name"),
                "destination_branch": data.get("destination", {})
                .get("branch", {})
                .get("name"),
            },
        }

    def _update_pullrequest(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")

        body = {}
        if params.get("title"):
            body["title"] = params["title"]
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("destination_branch"):
            body["destination"] = {"branch": {"name": params["destination_branch"]}}
        if "close_source_branch" in params:
            body["close_source_branch"] = params["close_source_branch"]
        if params.get("reviewers"):
            body["reviewers"] = [{"uuid": r} for r in params["reviewers"]]
        if params.get("draft") is not None:
            body["draft"] = params["draft"]

        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )

        data = self._request(
            "PUT",
            f"{self._pr_path(params)}",
            credentials,
            json=body,
        )

        return {
            "pullrequest": {
                "id": data.get("id"),
                "title": data.get("title"),
                "state": data.get("state"),
            },
        }

    def _merge_pullrequest(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")

        body = {}
        if params.get("merge_strategy"):
            body["merge_strategy"] = params["merge_strategy"]
        if "close_source_branch" in params:
            body["close_source_branch"] = params["close_source_branch"]
        if params.get("message"):
            body["message"] = params["message"]

        resp = self._request(
            "POST",
            f"{self._pr_path(params)}/merge",
            credentials,
            params=_query(params, "async", paging=False),
            json=body,
            raw=True,
        )
        data = resp.json() if resp.status_code != 204 and resp.content else {}

        result = {
            "pullrequest": {
                "id": data.get("id"),
                "title": data.get("title"),
                "state": data.get("state"),
                "merge_commit": data.get("merge_commit", {}).get("hash")
                if data.get("merge_commit")
                else None,
            },
        }
        if resp.status_code == 202:
            location = (resp.headers or {}).get("Location") or ""
            marker = "/merge/task-status/"
            result["queued"] = True
            result["task_status_url"] = location or None
            result["task_id"] = (
                location.split(marker, 1)[1].strip("/") if marker in location else None
            )
        return result

    def _approve_pullrequest(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")

        data = self._request(
            "POST",
            f"{self._pr_path(params)}/approve",
            credentials,
        )

        return {
            "approved": True,
            "user": data.get("user", {}).get("display_name"),
        }

    def _list_pr_comments(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")

        query_params = {}
        if params.get("page"):
            query_params["page"] = params["page"]
        if params.get("pagelen"):
            query_params["pagelen"] = params["pagelen"]

        data = self._request(
            "GET",
            f"{self._pr_path(params)}/comments",
            credentials,
            params=query_params,
        )

        comments = data.get("values", [])
        return {
            "comments": [
                {
                    "id": c.get("id"),
                    "content": c.get("content", {}).get("raw"),
                    "author": c.get("user", {}).get("display_name"),
                    "created_on": c.get("created_on"),
                    "updated_on": c.get("updated_on"),
                    "inline": c.get("inline"),
                }
                for c in comments
            ],
            "next": data.get("next"),
        }

    def _create_pr_comment(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "body")

        comment_body = {"content": {"raw": params["body"]}}
        if params.get("inline"):
            comment_body["inline"] = params["inline"]

        data = self._request(
            "POST",
            f"{self._pr_path(params)}/comments",
            credentials,
            json=comment_body,
        )

        return {
            "comment": {
                "id": data.get("id"),
                "content": data.get("content", {}).get("raw"),
                "author": data.get("user", {}).get("display_name"),
            },
        }

    # --- Pipelines ---

    def _list_pipelines(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")

        query_params = _query(
            params,
            "sort",
            "status",
            "trigger_type",
            "created_on",
            ("target_branch", "target.branch"),
            ("target_ref_type", "target.ref_type"),
            ("target_ref_name", "target.ref_name"),
            ("target_commit_hash", "target.commit.hash"),
            ("selector_type", "target.selector.type"),
            ("selector_pattern", "target.selector.pattern"),
            ("creator_uuid", "creator.uuid"),
        )

        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines",
            credentials,
            params=query_params,
        )

        pipelines = data.get("values", [])
        return {
            "pipelines": [
                {
                    "uuid": p.get("uuid"),
                    "build_number": p.get("build_number"),
                    "state": p.get("state", {}).get("name"),
                    "result": p.get("state", {}).get("result", {}).get("name")
                    if p.get("state", {}).get("result")
                    else None,
                    "target_branch": p.get("target", {}).get("ref_name"),
                    "target_type": p.get("target", {}).get("type"),
                    "creator": p.get("creator", {}).get("display_name"),
                    "created_on": p.get("created_on"),
                    "completed_on": p.get("completed_on"),
                    "duration_in_seconds": p.get("duration_in_seconds"),
                }
                for p in pipelines
            ],
            "next": data.get("next"),
        }

    def _get_pipeline(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pipeline_uuid")

        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}",
            credentials,
        )

        return {
            "pipeline": {
                "uuid": data.get("uuid"),
                "build_number": data.get("build_number"),
                "state": data.get("state", {}).get("name"),
                "result": data.get("state", {}).get("result", {}).get("name")
                if data.get("state", {}).get("result")
                else None,
                "target_branch": data.get("target", {}).get("ref_name"),
                "target_type": data.get("target", {}).get("type"),
                "trigger": data.get("trigger", {}).get("name"),
                "creator": data.get("creator", {}).get("display_name"),
                "created_on": data.get("created_on"),
                "completed_on": data.get("completed_on"),
                "duration_in_seconds": data.get("duration_in_seconds"),
            },
        }

    def _trigger_pipeline(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")

        if params.get("commit_hash") and not params.get("ref_name"):
            if not params.get("selector"):
                raise ExecutionError(
                    BAD_REQUEST, "selector is required to run on a commit"
                )
            body = {"target": {"type": "pipeline_commit_target"}}
        else:
            body = {
                "target": {
                    "type": "pipeline_ref_target",
                    "ref_type": params.get("ref_type", "branch"),
                    "ref_name": params.get("ref_name", "main"),
                },
            }
        if params.get("commit_hash"):
            body["target"]["commit"] = {"type": "commit", "hash": params["commit_hash"]}
        if params.get("selector"):
            body["target"]["selector"] = params["selector"]
        if params.get("variables"):
            body["variables"] = [
                {"key": k, "value": v} for k, v in params["variables"].items()
            ]

        data = self._request(
            "POST",
            f"{self._repo_path(params)}/pipelines",
            credentials,
            json=body,
        )

        return {
            "pipeline": {
                "uuid": data.get("uuid"),
                "build_number": data.get("build_number"),
                "state": data.get("state", {}).get("name"),
                "target_branch": data.get("target", {}).get("ref_name"),
            },
        }

    def _stop_pipeline(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pipeline_uuid")
        self._request(
            "POST",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}/stopPipeline",
            credentials,
        )
        return {"stopped": True, "pipeline_uuid": params["pipeline_uuid"]}

    # --- Pull request extras ---

    def _pr_diff(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        query = {}
        if params.get("context") is not None:
            query["context"] = params["context"]
        resp = self._request(
            "GET",
            f"{self._pr_path(params)}/diff",
            credentials,
            params=query,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"diff": resp.text}

    def _pr_diffstat(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        query = _paging(params)
        data = self._request(
            "GET", f"{self._pr_path(params)}/diffstat", credentials, params=query
        )
        return {
            "files": [
                {
                    "status": f.get("status"),
                    "lines_added": f.get("lines_added"),
                    "lines_removed": f.get("lines_removed"),
                    "old": (f.get("old") or {}).get("path"),
                    "new": (f.get("new") or {}).get("path"),
                }
                for f in (data.get("values") or [])
            ],
            "next": data.get("next"),
        }

    def _pr_commits(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        query = _paging(params)
        data = self._request(
            "GET", f"{self._pr_path(params)}/commits", credentials, params=query
        )
        return {
            "commits": [_commit_summary(c) for c in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _pr_activity(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        query = _paging(params)
        data = self._request(
            "GET", f"{self._pr_path(params)}/activity", credentials, params=query
        )
        return {"activity": data.get("values") or [], "next": data.get("next")}

    def _pr_statuses(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        data = self._request(
            "GET",
            f"{self._pr_path(params)}/statuses",
            credentials,
            params=_query(params, "q", "sort"),
        )
        return {
            "statuses": [_status_summary(s) for s in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _pr_decline(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        data = self._request("POST", f"{self._pr_path(params)}/decline", credentials)
        return {
            "declined": True,
            "id": data.get("id"),
            "state": data.get("state"),
        }

    def _pr_unapprove(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        self._request("DELETE", f"{self._pr_path(params)}/approve", credentials)
        return {"unapproved": True, "pull_request_id": params["pull_request_id"]}

    def _pr_request_changes(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        data = self._request(
            "POST", f"{self._pr_path(params)}/request-changes", credentials
        )
        return {
            "requested_changes": True,
            "user": (data.get("user") or {}).get("display_name"),
        }

    def _pr_unrequest_changes(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        self._request("DELETE", f"{self._pr_path(params)}/request-changes", credentials)
        return {
            "unrequested_changes": True,
            "pull_request_id": params["pull_request_id"],
        }

    def _pr_tasks_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        query = _query(params, "q", "sort")
        data = self._request(
            "GET", f"{self._pr_path(params)}/tasks", credentials, params=query
        )
        return {
            "tasks": [_task_summary(t) for t in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _pr_tasks_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "content")
        body = {"content": {"raw": params["content"]}}
        if params.get("comment_id"):
            body["comment"] = {"id": params["comment_id"]}
        data = self._request(
            "POST", f"{self._pr_path(params)}/tasks", credentials, json=body
        )
        return {"task": _task_summary(data)}

    def _pr_tasks_resolve(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "task_id")
        data = self._request(
            "PUT",
            f"{self._pr_path(params)}/tasks/{_seg(params['task_id'])}",
            credentials,
            json={"state": "RESOLVED"},
        )
        return {"task": _task_summary(data)}

    # --- Commits ---

    def _commits_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _paging(params)
        if params.get("include"):
            query["include"] = params["include"]
        if params.get("exclude"):
            query["exclude"] = params["exclude"]
        path = f"{self._repo_path(params)}/commits"
        if params.get("branch"):
            path = f"{path}/{_path_seg(params['branch'])}"
        data = self._request("GET", path, credentials, params=query)
        return {
            "commits": [_commit_summary(c) for c in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _commits_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}",
            credentials,
        )
        return {"commit": _commit_summary(data)}

    def _commits_diff(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "spec")
        query = _query(
            params,
            "context",
            "path",
            "ignore_whitespace",
            "binary",
            "renames",
            "topic",
            paging=False,
        )
        resp = self._request(
            "GET",
            f"{self._repo_path(params)}/diff/{_seg(params['spec'])}",
            credentials,
            params=query,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"diff": resp.text}

    def _commits_statuses_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit")
        query = _query(params, "refname", "q", "sort")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/statuses",
            credentials,
            params=query,
        )
        return {
            "statuses": [_status_summary(s) for s in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _commits_statuses_set(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "key", "state", "url")
        body = {
            "key": params["key"],
            "state": params["state"],
            "url": params["url"],
        }
        for k in ("name", "description", "refname"):
            if params.get(k):
                body[k] = params[k]
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/statuses/build",
            credentials,
            json=body,
        )
        return {"status": _status_summary(data)}

    # --- Branches ---

    def _branches_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _paging(params)
        if params.get("q"):
            query["q"] = params["q"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/refs/branches",
            credentials,
            params=query,
        )
        return {
            "branches": [_ref_summary(b) for b in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _branches_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "branch")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/refs/branches/{_path_seg(params['branch'])}",
            credentials,
        )
        return {"branch": _ref_summary(data)}

    def _branches_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "name", "target_hash")
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/refs/branches",
            credentials,
            json={"name": params["name"], "target": {"hash": params["target_hash"]}},
        )
        return {"branch": _ref_summary(data)}

    def _branches_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "branch")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/refs/branches/{_path_seg(params['branch'])}",
            credentials,
        )
        return {"deleted": True, "branch": params["branch"]}

    # --- Tags ---

    def _tags_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _paging(params)
        if params.get("q"):
            query["q"] = params["q"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/refs/tags",
            credentials,
            params=query,
        )
        return {
            "tags": [_ref_summary(t) for t in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _tags_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "name", "target_hash")
        body = {"name": params["name"], "target": {"hash": params["target_hash"]}}
        if params.get("message"):
            body["message"] = params["message"]
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/refs/tags",
            credentials,
            json=body,
        )
        return {"tag": _ref_summary(data)}

    def _tags_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "tag_name")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/refs/tags/{_path_seg(params['tag_name'])}",
            credentials,
        )
        return {"deleted": True, "tag_name": params["tag_name"]}

    # --- Source ---

    def _source_read(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "path")
        query = _query(params, "format", "q", "sort", "max_depth", paging=False)
        path = params["path"].lstrip("/")
        encoded = (
            _path_seg(path) + ("/" if path.endswith("/") else "")
            if path.strip("/")
            else ""
        )
        url = f"{self._repo_path(params)}/src/{_seg(params['commit'])}/{encoded}"
        if params.get("format") == "meta" or path.endswith("/") or not path:
            data = self._request("GET", url, credentials, params=query)
            if isinstance(data, dict) and data.get("values") is not None:
                return {
                    "type": "directory",
                    "entries": [
                        {
                            "path": e.get("path"),
                            "type": e.get("type"),
                            "size": e.get("size"),
                            "commit": (e.get("commit") or {}).get("hash"),
                        }
                        for e in data.get("values", [])
                    ],
                    "next": data.get("next"),
                }
            return {"meta": data}
        resp = self._request(
            "GET",
            url,
            credentials,
            params=query,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"type": "file", "path": path, "content": resp.text}

    def _source_write(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        files_param = params.get("files") or {}
        delete_paths = params.get("delete_paths") or []
        if not isinstance(files_param, dict) or not isinstance(delete_paths, list):
            raise ExecutionError(
                BAD_REQUEST, "files must be an object and delete_paths a list"
            )
        if not files_param and not delete_paths:
            raise ExecutionError(BAD_REQUEST, "files or delete_paths is required")
        overlap = set(files_param) & set(delete_paths)
        if overlap:
            raise ExecutionError(
                BAD_REQUEST, f"paths both written and deleted: {sorted(overlap)}"
            )
        files = [(p, (p, content)) for p, content in files_param.items()]
        data_fields = {}
        if delete_paths:
            data_fields["files"] = delete_paths
        if params.get("parent"):
            data_fields["parents"] = params["parent"]
        if params.get("branch"):
            data_fields["branch"] = params["branch"]
        if params.get("message"):
            data_fields["message"] = params["message"]
        if params.get("author"):
            data_fields["author"] = params["author"]
        self._request(
            "POST",
            f"{self._repo_path(params)}/src",
            credentials,
            files=files,
            data=data_fields,
        )
        result = {"committed": True, "paths": list(files_param.keys())}
        if delete_paths:
            result["deleted_paths"] = delete_paths
        return result

    # --- Downloads ---

    def _downloads_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _paging(params)
        data = self._request(
            "GET", f"{self._repo_path(params)}/downloads", credentials, params=query
        )
        return {
            "downloads": [
                {
                    "name": d.get("name"),
                    "size": d.get("size"),
                    "downloads": d.get("downloads"),
                    "created_on": d.get("created_on"),
                    "user": (d.get("user") or {}).get("display_name"),
                }
                for d in (data.get("values") or [])
            ],
            "next": data.get("next"),
        }

    def _downloads_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "filename")
        resp = self._request(
            "GET",
            f"{self._repo_path(params)}/downloads/{_seg(params['filename'])}",
            credentials,
            allow_redirects=False,
            extra_ok_statuses=(301, 302, 303, 307),
            raw=True,
        )
        url = (resp.headers or {}).get("Location")
        if not url:
            raise ExecutionError(UPSTREAM_ERROR, "download link missing from response")
        return {"filename": params["filename"], "url": url}

    def _downloads_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "filename")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/downloads/{_seg(params['filename'])}",
            credentials,
        )
        return {"deleted": True, "filename": params["filename"]}

    # --- User / workspaces ---

    def _user_get(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user", credentials)
        return {
            "user": {
                "uuid": data.get("uuid"),
                "username": data.get("username"),
                "display_name": data.get("display_name"),
                "account_id": data.get("account_id"),
                "nickname": data.get("nickname"),
                "created_on": data.get("created_on"),
            }
        }

    def _workspaces_list(self, params: dict, credentials: dict) -> dict:
        query = _query(params, "sort", "administrator")
        if "administrator" not in query and params.get("role") == "owner":
            query["administrator"] = "true"
        data = self._request("GET", "/user/workspaces", credentials, params=query)
        workspaces = []
        for v in data.get("values") or []:
            w = v.get("workspace") or {}
            workspaces.append(
                {
                    "uuid": w.get("uuid"),
                    "slug": w.get("slug"),
                    "name": w.get("name"),
                    "type": w.get("type"),
                    "created_on": w.get("created_on"),
                    "permission": v.get("permission"),
                    "administrator": v.get("administrator"),
                }
            )
        return {
            "workspaces": workspaces,
            "next": data.get("next"),
        }

    # --- Webhooks ---

    def _webhooks_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _paging(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/hooks",
            credentials,
            params=query,
        )
        return {
            "webhooks": [_webhook_summary(h) for h in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _webhooks_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "url")
        body = {"url": params["url"]}
        for k in ("description", "active", "secret"):
            if params.get(k) is not None:
                body[k] = params[k]
        body["events"] = params.get("events") or ["repo:push"]
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/hooks",
            credentials,
            json=body,
        )
        return {"webhook": _webhook_summary(data)}

    def _webhooks_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "uid")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/hooks/{_seg(params['uid'])}",
            credentials,
        )
        return {"deleted": True, "uid": params["uid"]}

    # --- Pull request comments, tasks, reviewers, and merge queues ---

    def _pr_comments_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "comment_id")
        data = self._request(
            "GET",
            f"{self._pr_path(params)}/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"comment": _comment_summary(data)}

    def _pr_comments_update(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "pull_request_id", "comment_id", "content"
        )
        body = _body(params, {"content": "content.raw"})
        data = self._request(
            "PUT",
            f"{self._pr_path(params)}/comments/{_seg(params['comment_id'])}",
            credentials,
            json=body,
        )
        return {"comment": _comment_summary(data)}

    def _pr_comments_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "comment_id")
        self._request(
            "DELETE",
            f"{self._pr_path(params)}/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"deleted": True, "comment_id": params["comment_id"]}

    def _pr_comments_resolve(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "comment_id")
        data = self._request(
            "POST",
            f"{self._pr_path(params)}/comments/{_seg(params['comment_id'])}/resolve",
            credentials,
        )
        return {"resolution": data}

    def _pr_comments_reopen(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "comment_id")
        self._request(
            "DELETE",
            f"{self._pr_path(params)}/comments/{_seg(params['comment_id'])}/resolve",
            credentials,
        )
        return {"reopened": True, "comment_id": params["comment_id"]}

    def _pr_tasks_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "task_id")
        data = self._request(
            "GET",
            f"{self._pr_path(params)}/tasks/{_seg(params['task_id'])}",
            credentials,
        )
        return {"task": _task_summary(data)}

    def _pr_tasks_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "task_id")
        _require_any(params, "content", "state")
        body = _body(params, {"content": "content.raw", "state": "state"})
        data = self._request(
            "PUT",
            f"{self._pr_path(params)}/tasks/{_seg(params['task_id'])}",
            credentials,
            json=body,
        )
        return {"task": _task_summary(data)}

    def _pr_tasks_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "task_id")
        self._request(
            "DELETE",
            f"{self._pr_path(params)}/tasks/{_seg(params['task_id'])}",
            credentials,
        )
        return {"deleted": True, "task_id": params["task_id"]}

    def _pr_patch(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        resp = self._request(
            "GET",
            f"{self._pr_path(params)}/patch",
            credentials,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"patch": resp.text}

    def _pr_conflicts(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        data = self._request("GET", f"{self._pr_path(params)}/conflicts", credentials)
        return {"conflicts": data.get("values") or [], "next": data.get("next")}

    def _pr_merge_task_status(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id", "task_id")
        data = self._request(
            "GET",
            f"{self._pr_path(params)}/merge/task-status/{_seg(params['task_id'])}",
            credentials,
        )
        return {"merge_task": data}

    def _pr_mergeability(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pull_request_id")
        query = _query(params, "q", paging=False)
        data = self._request(
            "GET",
            f"{self._pr_path(params)}/mergeability/checks",
            credentials,
            params=query,
        )
        return {"mergeability": data}

    def _pr_repo_activity(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pullrequests/activity",
            credentials,
            params=query,
        )
        return {"activity": data.get("values") or [], "next": data.get("next")}

    def _pr_for_commit(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/pullrequests",
            credentials,
            params=query,
        )
        return {
            "pullrequests": [_pr_brief(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _pr_for_user(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "selected_user")
        query = _query(params, "state")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/pullrequests/{_seg(params['selected_user'])}",
            credentials,
            params=query,
        )
        return {
            "pullrequests": [_pr_brief(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _default_reviewers_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/default-reviewers",
            credentials,
            params=query,
        )
        return {
            "reviewers": [_reviewer_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _default_reviewers_effective(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/effective-default-reviewers",
            credentials,
            params=query,
        )
        return {
            "reviewers": [_reviewer_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _default_reviewers_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "target_username")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/default-reviewers/{_seg(params['target_username'])}",
            credentials,
        )
        return {"reviewer": _reviewer_summary(data)}

    def _default_reviewers_add(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "target_username")
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/default-reviewers/{_seg(params['target_username'])}",
            credentials,
        )
        return {"reviewer": _reviewer_summary(data)}

    def _default_reviewers_remove(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "target_username")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/default-reviewers/{_seg(params['target_username'])}",
            credentials,
        )
        return {"deleted": True, "target_username": params["target_username"]}

    def _merge_queues_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params, "target_branch")
        data = self._request(
            "GET", f"{self._repo_path(params)}/merge-queues", credentials, params=query
        )
        return {
            "merge_queues": [
                _merge_queue_summary(v) for v in (data.get("values") or [])
            ],
            "next": data.get("next"),
        }

    def _merge_queues_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "merge_queue_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/merge-queues/{_seg(params['merge_queue_uuid'])}",
            credentials,
        )
        return {"merge_queue": data}

    def _merge_queue_prs_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "merge_queue_uuid")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/merge-queues/{_seg(params['merge_queue_uuid'])}/queue",
            credentials,
            params=query,
        )
        return {"pullrequests": data.get("values") or [], "next": data.get("next")}

    def _merge_queue_prs_get(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "merge_queue_uuid", "pullrequest_id"
        )
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/merge-queues/{_seg(params['merge_queue_uuid'])}/queue/{_seg(params['pullrequest_id'])}",
            credentials,
        )
        return {"entry": data}

    def _merge_queue_prs_remove(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "merge_queue_uuid", "pullrequest_id"
        )
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/merge-queues/{_seg(params['merge_queue_uuid'])}/queue/{_seg(params['pullrequest_id'])}",
            credentials,
        )
        return {"deleted": True, "pullrequest_id": params["pullrequest_id"]}

    # --- Repository settings and permissions ---

    def _repos_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        _require_any(
            params,
            "name",
            "description",
            "is_private",
            "language",
            "project",
            "mainbranch",
            "fork_policy",
            "has_wiki",
            "website",
        )
        body = _body(
            params,
            {
                "name": "name",
                "description": "description",
                "is_private": "is_private",
                "language": "language",
                "project": "project.key",
                "mainbranch": "mainbranch.name",
                "fork_policy": "fork_policy",
                "has_wiki": "has_wiki",
                "website": "website",
            },
        )
        data = self._request(
            "PUT", f"{self._repo_path(params)}", credentials, json=body
        )
        return {"repo": _repo_brief(data)}

    def _repos_forks_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params, "role", "q", "sort")
        data = self._request(
            "GET", f"{self._repo_path(params)}/forks", credentials, params=query
        )
        return {
            "repos": [_repo_brief(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _repos_forks_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        body = _body(
            params,
            {
                "name": "name",
                "target_workspace": "workspace.slug",
                "description": "description",
                "is_private": "is_private",
                "project": "project.key",
            },
        )
        data = self._request(
            "POST", f"{self._repo_path(params)}/forks", credentials, json=body
        )
        return {"repo": _repo_brief(data)}

    def _repos_watchers_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET", f"{self._repo_path(params)}/watchers", credentials, params=query
        )
        return {
            "watchers": [_account_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _repo_perm_users_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/permissions-config/users",
            credentials,
            params=query,
        )
        return {
            "permissions": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _repo_perm_users_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "selected_user_id")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/permissions-config/users/{_seg(params['selected_user_id'])}",
            credentials,
        )
        return {"permission": _permission_summary(data)}

    def _repo_perm_users_set(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "selected_user_id", "permission"
        )
        body = _body(params, {"permission": "permission"})
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/permissions-config/users/{_seg(params['selected_user_id'])}",
            credentials,
            json=body,
        )
        return {"permission": _permission_summary(data)}

    def _repo_perm_users_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "selected_user_id")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/permissions-config/users/{_seg(params['selected_user_id'])}",
            credentials,
        )
        return {"deleted": True, "selected_user_id": params["selected_user_id"]}

    def _repo_perm_groups_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/permissions-config/groups",
            credentials,
            params=query,
        )
        return {
            "permissions": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _repo_perm_groups_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "group_slug")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/permissions-config/groups/{_seg(params['group_slug'])}",
            credentials,
        )
        return {"permission": _permission_summary(data)}

    def _repo_perm_groups_set(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "group_slug", "permission")
        body = _body(params, {"permission": "permission"})
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/permissions-config/groups/{_seg(params['group_slug'])}",
            credentials,
            json=body,
        )
        return {"permission": _permission_summary(data)}

    def _repo_perm_groups_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "group_slug")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/permissions-config/groups/{_seg(params['group_slug'])}",
            credentials,
        )
        return {"deleted": True, "group_slug": params["group_slug"]}

    def _repo_override_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        data = self._request(
            "GET", f"{self._repo_path(params)}/override-settings", credentials
        )
        return {"settings": data}

    def _repo_override_set(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "settings")
        body = params["settings"]
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/override-settings",
            credentials,
            json=body,
        )
        return {"settings": data}

    def _user_repo_permissions(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params, "q", "sort")
        data = self._request(
            "GET",
            f"/user/workspaces/{_seg(params['workspace'])}/permissions/repositories",
            credentials,
            params=query,
        )
        return {
            "permissions": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _webhooks_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "uid")
        data = self._request(
            "GET", f"{self._repo_path(params)}/hooks/{_seg(params['uid'])}", credentials
        )
        return {"webhook": _hook_summary(data)}

    def _webhooks_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "uid")
        _require_any(params, "url", "description", "active", "events", "secret")
        body = _body(
            params,
            {
                "url": "url",
                "description": "description",
                "active": "active",
                "events": "events",
                "secret": "secret",
            },
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/hooks/{_seg(params['uid'])}",
            credentials,
            json=body,
        )
        return {"webhook": _hook_summary(data)}

    # --- Commits, refs, and reports ---

    def _commits_approve(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit")
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/approve",
            credentials,
        )
        return {"participant": _participant_summary(data)}

    def _commits_unapprove(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/approve",
            credentials,
        )
        return {"unapproved": True, "commit": params["commit"]}

    def _commit_comments_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit")
        query = _query(params, "q", "sort")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/comments",
            credentials,
            params=query,
        )
        return {
            "comments": [_comment_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _commit_comments_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "comment_id")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"comment": _comment_summary(data)}

    def _commit_comments_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "content")
        body = _body(
            params,
            {
                "content": "content.raw",
                "path": "inline.path",
                "line_to": "inline.to",
                "line_from": "inline.from",
                "parent_id": "parent.id",
            },
        )
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/comments",
            credentials,
            json=body,
        )
        return {"comment": _comment_summary(data)}

    def _commit_comments_update(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "commit", "comment_id", "content"
        )
        body = _body(params, {"content": "content.raw"})
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/comments/{_seg(params['comment_id'])}",
            credentials,
            json=body,
        )
        return {"comment": _comment_summary(data)}

    def _commit_comments_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "comment_id")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"deleted": True, "comment_id": params["comment_id"]}

    def _commits_diffstat(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "spec")
        query = _query(params, "path", "ignore_whitespace", "merge", "renames", "topic")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/diffstat/{_seg(params['spec'])}",
            credentials,
            params=query,
        )
        return {
            "files": [_diffstat_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _commits_patch(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "spec")
        resp = self._request(
            "GET",
            f"{self._repo_path(params)}/patch/{_seg(params['spec'])}",
            credentials,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"patch": resp.text}

    def _commits_list_by_refs(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        path = f"{self._repo_path(params)}/commits"
        if params.get("revision"):
            path = f"{path}/{_path_seg(params['revision'])}"
        form = {k: params[k] for k in ("include", "exclude") if params.get(k)}
        data = self._request(
            "POST", path, credentials, params=_paging(params), data=form
        )
        return {
            "commits": [_commit_summary(c) for c in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _commits_merge_base(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "revspec")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/merge-base/{_seg(params['revspec'])}",
            credentials,
        )
        return {"commit": _commit_summary(data)}

    def _commits_file_conflicts(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "spec")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/file-conflicts/{_seg(params['spec'])}",
            credentials,
            params=query,
        )
        return {"conflicts": data.get("values") or [], "next": data.get("next")}

    def _commit_status_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "key")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/statuses/build/{_seg(params['key'])}",
            credentials,
        )
        return {"status": _status_summary(data)}

    def _commit_status_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "key")
        _require_any(params, "state", "name", "url", "description", "refname")
        body = _body(
            params,
            {
                "state": "state",
                "name": "name",
                "url": "url",
                "description": "description",
                "refname": "refname",
            },
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/statuses/build/{_seg(params['key'])}",
            credentials,
            json=body,
        )
        return {"status": _status_summary(data)}

    def _refs_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params, "q", "sort")
        data = self._request(
            "GET", f"{self._repo_path(params)}/refs", credentials, params=query
        )
        return {
            "refs": [_ref_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _tags_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "name")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/refs/tags/{_path_seg(params['name'])}",
            credentials,
        )
        return {"tag": _ref_summary(data)}

    def _source_root(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET", f"{self._repo_path(params)}/src", credentials, params=query
        )
        return {
            "entries": [_tree_entry(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _source_history(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "path")
        query = _query(params, "renames", "q", "sort")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/filehistory/{_seg(params['commit'])}/{_path_seg(params['path'])}",
            credentials,
            params=query,
        )
        return {
            "entries": [_tree_entry(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _reports_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/reports",
            credentials,
            params=query,
        )
        return {
            "reports": [_report_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _reports_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "report_id")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/reports/{_seg(params['report_id'])}",
            credentials,
        )
        return {"report": _report_summary(data)}

    def _reports_upsert(self, params: dict, credentials: dict) -> dict:
        self._require(
            params,
            "workspace",
            "repo_slug",
            "commit",
            "report_id",
            "title",
            "report_type",
        )
        body = _body(
            params,
            {
                "title": "title",
                "details": "details",
                "report_type": "report_type",
                "reporter": "reporter",
                "link": "link",
                "result": "result",
                "logo_url": "logo_url",
                "data": "data",
            },
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/reports/{_seg(params['report_id'])}",
            credentials,
            json=body,
        )
        return {"report": _report_summary(data)}

    def _reports_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "report_id")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/reports/{_seg(params['report_id'])}",
            credentials,
        )
        return {"deleted": True, "report_id": params["report_id"]}

    def _annotations_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "commit", "report_id")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/reports/{_seg(params['report_id'])}/annotations",
            credentials,
            params=query,
        )
        return {
            "annotations": [_annotation_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _annotations_get(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "commit", "report_id", "annotation_id"
        )
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/reports/{_seg(params['report_id'])}/annotations/{_seg(params['annotation_id'])}",
            credentials,
        )
        return {"annotation": _annotation_summary(data)}

    def _annotations_upsert(self, params: dict, credentials: dict) -> dict:
        self._require(
            params,
            "workspace",
            "repo_slug",
            "commit",
            "report_id",
            "annotation_id",
            "annotation_type",
            "summary",
        )
        body = _body(
            params,
            {
                "annotation_type": "annotation_type",
                "summary": "summary",
                "details": "details",
                "path": "path",
                "line": "line",
                "result": "result",
                "severity": "severity",
                "link": "link",
            },
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/reports/{_seg(params['report_id'])}/annotations/{_seg(params['annotation_id'])}",
            credentials,
            json=body,
        )
        return {"annotation": _annotation_summary(data)}

    def _annotations_delete(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "commit", "report_id", "annotation_id"
        )
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}/reports/{_seg(params['report_id'])}/annotations/{_seg(params['annotation_id'])}",
            credentials,
        )
        return {"deleted": True, "annotation_id": params["annotation_id"]}

    # --- Branch restrictions and branching model ---

    def _branch_restrictions_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params, "kind", "pattern")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/branch-restrictions",
            credentials,
            params=query,
        )
        return {
            "restrictions": [
                _restriction_summary(v) for v in (data.get("values") or [])
            ],
            "next": data.get("next"),
        }

    def _branch_restrictions_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "id")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/branch-restrictions/{_seg(params['id'])}",
            credentials,
        )
        return {"restriction": _restriction_summary(data)}

    def _branch_restrictions_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "kind")
        body = _body(
            params,
            {
                "kind": "kind",
                "branch_match_kind": "branch_match_kind",
                "pattern": "pattern",
                "branch_type": "branch_type",
                "value": "value",
                "users": ("users", "uuid"),
                "groups": ("groups", "slug"),
            },
        )
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/branch-restrictions",
            credentials,
            json=body,
        )
        return {"restriction": _restriction_summary(data)}

    def _branch_restrictions_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "id")
        _require_any(
            params,
            "kind",
            "branch_match_kind",
            "pattern",
            "branch_type",
            "value",
            "users",
            "groups",
        )
        body = _body(
            params,
            {
                "kind": "kind",
                "branch_match_kind": "branch_match_kind",
                "pattern": "pattern",
                "branch_type": "branch_type",
                "value": "value",
                "users": ("users", "uuid"),
                "groups": ("groups", "slug"),
            },
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/branch-restrictions/{_seg(params['id'])}",
            credentials,
            json=body,
        )
        return {"restriction": _restriction_summary(data)}

    def _branch_restrictions_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "id")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/branch-restrictions/{_seg(params['id'])}",
            credentials,
        )
        return {"deleted": True, "id": params["id"]}

    def _branching_model_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        data = self._request(
            "GET", f"{self._repo_path(params)}/branching-model", credentials
        )
        return {"branching_model": data}

    def _branching_model_effective(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        data = self._request(
            "GET", f"{self._repo_path(params)}/effective-branching-model", credentials
        )
        return {"branching_model": data}

    def _branching_model_settings_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        data = self._request(
            "GET", f"{self._repo_path(params)}/branching-model/settings", credentials
        )
        return {"settings": data}

    def _branching_model_settings_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        _require_any(params, "development", "production", "branch_types")
        body = _body(
            params,
            {
                "development": "development",
                "production": "production",
                "branch_types": "branch_types",
            },
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/branching-model/settings",
            credentials,
            json=body,
        )
        return {"settings": data}

    def _project_branching_model_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/branching-model",
            credentials,
        )
        return {"branching_model": data}

    def _project_branching_model_settings_get(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "workspace", "project_key")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/branching-model/settings",
            credentials,
        )
        return {"settings": data}

    def _project_branching_model_settings_update(
        self, params: dict, credentials: dict
    ) -> dict:
        self._require(params, "workspace", "project_key")
        _require_any(params, "development", "production", "branch_types")
        body = _body(
            params,
            {
                "development": "development",
                "production": "production",
                "branch_types": "branch_types",
            },
        )
        data = self._request(
            "PUT",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/branching-model/settings",
            credentials,
            json=body,
        )
        return {"settings": data}

    # --- Pipeline steps, config, schedules, variables, caches, and runners ---

    def _pipeline_steps_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pipeline_uuid")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}/steps",
            credentials,
            params=query,
        )
        return {
            "steps": [_step_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _pipeline_steps_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pipeline_uuid", "step_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}/steps/{_seg(params['step_uuid'])}",
            credentials,
        )
        return {"step": _step_summary(data)}

    def _pipeline_steps_log(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pipeline_uuid", "step_uuid")
        resp = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}/steps/{_seg(params['step_uuid'])}/log",
            credentials,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"log": resp.text}

    def _pipeline_steps_container_log(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "pipeline_uuid", "step_uuid", "log_uuid"
        )
        resp = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}/steps/{_seg(params['step_uuid'])}/logs/{_seg(params['log_uuid'])}",
            credentials,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"log": resp.text}

    def _pipeline_test_reports_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pipeline_uuid", "step_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}/steps/{_seg(params['step_uuid'])}/test_reports",
            credentials,
        )
        return {"test_report": data}

    def _pipeline_test_cases(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "pipeline_uuid", "step_uuid")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}/steps/{_seg(params['step_uuid'])}/test_reports/test_cases",
            credentials,
            params=query,
        )
        return {"test_cases": data.get("values") or [], "next": data.get("next")}

    def _pipeline_test_case_reasons(self, params: dict, credentials: dict) -> dict:
        self._require(
            params,
            "workspace",
            "repo_slug",
            "pipeline_uuid",
            "step_uuid",
            "test_case_uuid",
        )
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines/{_seg(params['pipeline_uuid'])}/steps/{_seg(params['step_uuid'])}/test_reports/test_cases/{_seg(params['test_case_uuid'])}/test_case_reasons",
            credentials,
        )
        return {"reasons": data}

    def _pipelines_config_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        data = self._request(
            "GET", f"{self._repo_path(params)}/pipelines_config", credentials
        )
        return {"config": data}

    def _pipelines_config_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        _require_set(params, "enabled")
        body = _body(params, {"enabled": "enabled"})
        data = self._request(
            "PUT", f"{self._repo_path(params)}/pipelines_config", credentials, json=body
        )
        return {"config": data}

    def _pipelines_build_number_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "next")
        body = _body(params, {"next": "next"})
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/pipelines_config/build_number",
            credentials,
            json=body,
        )
        return {"build_number": data}

    def _pipeline_schedules_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines_config/schedules",
            credentials,
            params=query,
        )
        return {
            "schedules": [_schedule_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _pipeline_schedules_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "schedule_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines_config/schedules/{_seg(params['schedule_uuid'])}",
            credentials,
        )
        return {"schedule": _schedule_summary(data)}

    def _pipeline_schedules_create(self, params: dict, credentials: dict) -> dict:
        self._require(
            params,
            "workspace",
            "repo_slug",
            "ref_name",
            "cron_pattern",
            "selector_type",
        )
        body = _body(
            params,
            {
                "ref_name": "target.ref_name",
                "cron_pattern": "cron_pattern",
                "selector_type": "target.selector.type",
                "selector_pattern": "target.selector.pattern",
                "enabled": "enabled",
            },
            {
                "type": "pipeline_schedule",
                "target": {"type": "pipeline_ref_target", "ref_type": "branch"},
            },
        )
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/pipelines_config/schedules",
            credentials,
            json=body,
        )
        return {"schedule": _schedule_summary(data)}

    def _pipeline_schedules_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "schedule_uuid")
        _require_set(params, "enabled")
        body = _body(params, {"enabled": "enabled"}, {"type": "pipeline_schedule"})
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/pipelines_config/schedules/{_seg(params['schedule_uuid'])}",
            credentials,
            json=body,
        )
        return {"schedule": _schedule_summary(data)}

    def _pipeline_schedules_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "schedule_uuid")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/pipelines_config/schedules/{_seg(params['schedule_uuid'])}",
            credentials,
        )
        return {"deleted": True, "schedule_uuid": params["schedule_uuid"]}

    def _pipeline_schedule_executions(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "schedule_uuid")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines_config/schedules/{_seg(params['schedule_uuid'])}/executions",
            credentials,
            params=query,
        )
        return {"executions": data.get("values") or [], "next": data.get("next")}

    def _pipeline_key_pair_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines_config/ssh/key_pair",
            credentials,
        )
        return {"key_pair": _key_pair_summary(data)}

    def _pipeline_key_pair_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "private_key", "public_key")
        body = _body(params, {"private_key": "private_key", "public_key": "public_key"})
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/pipelines_config/ssh/key_pair",
            credentials,
            json=body,
        )
        return {"key_pair": _key_pair_summary(data)}

    def _pipeline_key_pair_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/pipelines_config/ssh/key_pair",
            credentials,
        )
        return {"deleted": True, "repo_slug": params["repo_slug"]}

    def _known_hosts_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines_config/ssh/known_hosts",
            credentials,
            params=query,
        )
        return {
            "known_hosts": [_known_host_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _known_hosts_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "known_host_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines_config/ssh/known_hosts/{_seg(params['known_host_uuid'])}",
            credentials,
        )
        return {"known_host": _known_host_summary(data)}

    def _known_hosts_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "hostname", "key_type", "key")
        body = _body(
            params,
            {
                "hostname": "hostname",
                "key_type": "public_key.key_type",
                "key": "public_key.key",
            },
            {"type": "pipeline_known_host"},
        )
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/pipelines_config/ssh/known_hosts",
            credentials,
            json=body,
        )
        return {"known_host": _known_host_summary(data)}

    def _known_hosts_update(self, params: dict, credentials: dict) -> dict:
        self._require(
            params,
            "workspace",
            "repo_slug",
            "known_host_uuid",
            "hostname",
            "key_type",
            "key",
        )
        body = _body(
            params,
            {
                "hostname": "hostname",
                "key_type": "public_key.key_type",
                "key": "public_key.key",
            },
            {"type": "pipeline_known_host"},
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/pipelines_config/ssh/known_hosts/{_seg(params['known_host_uuid'])}",
            credentials,
            json=body,
        )
        return {"known_host": _known_host_summary(data)}

    def _known_hosts_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "known_host_uuid")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/pipelines_config/ssh/known_hosts/{_seg(params['known_host_uuid'])}",
            credentials,
        )
        return {"deleted": True, "known_host_uuid": params["known_host_uuid"]}

    def _pipeline_vars_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines_config/variables",
            credentials,
            params=query,
        )
        return {
            "variables": [_variable_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _pipeline_vars_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "variable_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines_config/variables/{_seg(params['variable_uuid'])}",
            credentials,
        )
        return {"variable": _variable_summary(data)}

    def _pipeline_vars_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "key", "value")
        body = _body(
            params,
            {"key": "key", "value": "value", "secured": "secured"},
            {"type": "pipeline_variable"},
        )
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/pipelines_config/variables",
            credentials,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _pipeline_vars_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "variable_uuid")
        _require_any(params, "key", "value", "secured")
        body = _body(
            params,
            {"key": "key", "value": "value", "secured": "secured"},
            {"type": "pipeline_variable"},
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/pipelines_config/variables/{_seg(params['variable_uuid'])}",
            credentials,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _pipeline_vars_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "variable_uuid")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/pipelines_config/variables/{_seg(params['variable_uuid'])}",
            credentials,
        )
        return {"deleted": True, "variable_uuid": params["variable_uuid"]}

    def _ws_vars_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params)
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/variables",
            credentials,
            params=query,
        )
        return {
            "variables": [_variable_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _ws_vars_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "variable_uuid")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/variables/{_seg(params['variable_uuid'])}",
            credentials,
        )
        return {"variable": _variable_summary(data)}

    def _ws_vars_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "key", "value")
        body = _body(
            params,
            {"key": "key", "value": "value", "secured": "secured"},
            {"type": "pipeline_variable"},
        )
        data = self._request(
            "POST",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/variables",
            credentials,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _ws_vars_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "variable_uuid")
        _require_any(params, "key", "value", "secured")
        body = _body(
            params,
            {"key": "key", "value": "value", "secured": "secured"},
            {"type": "pipeline_variable"},
        )
        data = self._request(
            "PUT",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/variables/{_seg(params['variable_uuid'])}",
            credentials,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _ws_vars_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "variable_uuid")
        self._request(
            "DELETE",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/variables/{_seg(params['variable_uuid'])}",
            credentials,
        )
        return {"deleted": True, "variable_uuid": params["variable_uuid"]}

    def _pipeline_caches_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines-config/caches",
            credentials,
            params=query,
        )
        return {
            "caches": [_cache_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _pipeline_caches_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "cache_uuid")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/pipelines-config/caches/{_seg(params['cache_uuid'])}",
            credentials,
        )
        return {"deleted": True, "cache_uuid": params["cache_uuid"]}

    def _pipeline_caches_delete_by_name(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "name")
        query = _query(params, "name", paging=False)
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/pipelines-config/caches",
            credentials,
            params=query,
        )
        return {"deleted": True, "name": params["name"]}

    def _pipeline_caches_content_uri(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "cache_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines-config/caches/{_seg(params['cache_uuid'])}/content-uri",
            credentials,
        )
        return {"content": data}

    def _repo_runners_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines-config/runners",
            credentials,
            params=query,
        )
        return {
            "runners": [_runner_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _repo_runners_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "runner_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/pipelines-config/runners/{_seg(params['runner_uuid'])}",
            credentials,
        )
        return {"runner": _runner_summary(data)}

    def _repo_runners_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "name", "labels")
        body = _body(params, {"name": "name", "labels": "labels"})
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/pipelines-config/runners",
            credentials,
            json=body,
        )
        return {"runner": _runner_summary(data)}

    def _repo_runners_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "runner_uuid")
        _require_any(params, "name", "labels")
        body = _body(params, {"name": "name", "labels": "labels"})
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/pipelines-config/runners/{_seg(params['runner_uuid'])}",
            credentials,
            json=body,
        )
        return {"runner": _runner_summary(data)}

    def _repo_runners_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "runner_uuid")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/pipelines-config/runners/{_seg(params['runner_uuid'])}",
            credentials,
        )
        return {"deleted": True, "runner_uuid": params["runner_uuid"]}

    def _ws_runners_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params)
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/runners",
            credentials,
            params=query,
        )
        return {
            "runners": [_runner_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _ws_runners_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "runner_uuid")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/runners/{_seg(params['runner_uuid'])}",
            credentials,
        )
        return {"runner": _runner_summary(data)}

    def _ws_runners_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "name", "labels")
        body = _body(params, {"name": "name", "labels": "labels"})
        data = self._request(
            "POST",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/runners",
            credentials,
            json=body,
        )
        return {"runner": _runner_summary(data)}

    def _ws_runners_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "runner_uuid")
        _require_any(params, "name", "labels")
        body = _body(params, {"name": "name", "labels": "labels"})
        data = self._request(
            "PUT",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/runners/{_seg(params['runner_uuid'])}",
            credentials,
            json=body,
        )
        return {"runner": _runner_summary(data)}

    def _ws_runners_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "runner_uuid")
        self._request(
            "DELETE",
            f"/workspaces/{_seg(params['workspace'])}/pipelines-config/runners/{_seg(params['runner_uuid'])}",
            credentials,
        )
        return {"deleted": True, "runner_uuid": params["runner_uuid"]}

    # --- Deployments and deploy keys ---

    def _environments_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET", f"{self._repo_path(params)}/environments", credentials, params=query
        )
        return {
            "environments": [
                _environment_summary(v) for v in (data.get("values") or [])
            ],
            "next": data.get("next"),
        }

    def _environments_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "environment_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/environments/{_seg(params['environment_uuid'])}",
            credentials,
        )
        return {"environment": _environment_summary(data)}

    def _environments_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "name", "environment_type")
        body = _body(
            params,
            {"name": "name", "environment_type": "environment_type.name"},
            {
                "type": "deployment_environment",
                "environment_type": {"type": "deployment_environment_type"},
            },
        )
        data = self._request(
            "POST", f"{self._repo_path(params)}/environments", credentials, json=body
        )
        return {"environment": _environment_summary(data)}

    def _environments_rename(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "environment_uuid", "name")
        body = _body(params, {"name": "change.name"})
        self._request(
            "POST",
            f"{self._repo_path(params)}/environments/{_seg(params['environment_uuid'])}/changes",
            credentials,
            json=body,
        )
        return {"updated": True, "environment_uuid": params["environment_uuid"]}

    def _environments_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "environment_uuid")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/environments/{_seg(params['environment_uuid'])}",
            credentials,
        )
        return {"deleted": True, "environment_uuid": params["environment_uuid"]}

    def _deployments_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET", f"{self._repo_path(params)}/deployments", credentials, params=query
        )
        return {
            "deployments": [_deployment_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _deployments_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "deployment_uuid")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/deployments/{_seg(params['deployment_uuid'])}",
            credentials,
        )
        return {"deployment": _deployment_summary(data)}

    def _deploy_vars_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "environment_uuid")
        query = _query(params)
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/deployments_config/environments/{_seg(params['environment_uuid'])}/variables",
            credentials,
            params=query,
        )
        return {
            "variables": [_variable_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _deploy_vars_create(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "environment_uuid", "key", "value"
        )
        body = _body(
            params,
            {"key": "key", "value": "value", "secured": "secured"},
            {"type": "deployment_variable"},
        )
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/deployments_config/environments/{_seg(params['environment_uuid'])}/variables",
            credentials,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _deploy_vars_update(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "environment_uuid", "variable_uuid"
        )
        _require_any(params, "key", "value", "secured")
        body = _body(
            params,
            {"key": "key", "value": "value", "secured": "secured"},
            {"type": "deployment_variable"},
        )
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/deployments_config/environments/{_seg(params['environment_uuid'])}/variables/{_seg(params['variable_uuid'])}",
            credentials,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _deploy_vars_delete(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "environment_uuid", "variable_uuid"
        )
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/deployments_config/environments/{_seg(params['environment_uuid'])}/variables/{_seg(params['variable_uuid'])}",
            credentials,
        )
        return {"deleted": True, "variable_uuid": params["variable_uuid"]}

    def _deploy_keys_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params)
        data = self._request(
            "GET", f"{self._repo_path(params)}/deploy-keys", credentials, params=query
        )
        return {
            "deploy_keys": [_deploy_key_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _deploy_keys_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "key_id")
        data = self._request(
            "GET",
            f"{self._repo_path(params)}/deploy-keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"deploy_key": _deploy_key_summary(data)}

    def _deploy_keys_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "key", "label")
        body = _body(params, {"key": "key", "label": "label"})
        data = self._request(
            "POST", f"{self._repo_path(params)}/deploy-keys", credentials, json=body
        )
        return {"deploy_key": _deploy_key_summary(data)}

    def _deploy_keys_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "key_id")
        _require_any(params, "key", "label")
        body = _body(params, {"key": "key", "label": "label"})
        data = self._request(
            "PUT",
            f"{self._repo_path(params)}/deploy-keys/{_seg(params['key_id'])}",
            credentials,
            json=body,
        )
        return {"deploy_key": _deploy_key_summary(data)}

    def _deploy_keys_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "key_id")
        self._request(
            "DELETE",
            f"{self._repo_path(params)}/deploy-keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"deleted": True, "key_id": params["key_id"]}

    def _project_deploy_keys_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key")
        query = _query(params)
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/deploy-keys",
            credentials,
            params=query,
        )
        return {
            "deploy_keys": [_deploy_key_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _project_deploy_keys_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "key_id")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/deploy-keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"deploy_key": _deploy_key_summary(data)}

    def _project_deploy_keys_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "key", "label")
        body = _body(params, {"key": "key", "label": "label"})
        data = self._request(
            "POST",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/deploy-keys",
            credentials,
            json=body,
        )
        return {"deploy_key": _deploy_key_summary(data)}

    def _project_deploy_keys_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "key_id")
        self._request(
            "DELETE",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/deploy-keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"deleted": True, "key_id": params["key_id"]}

    # --- Projects ---

    def _projects_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params, "q", "sort")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects",
            credentials,
            params=query,
        )
        return {
            "projects": [_project_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _projects_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}",
            credentials,
        )
        return {"project": _project_summary(data)}

    def _projects_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "key", "name")
        body = _body(
            params,
            {
                "key": "key",
                "name": "name",
                "description": "description",
                "is_private": "is_private",
            },
        )
        data = self._request(
            "POST",
            f"/workspaces/{_seg(params['workspace'])}/projects",
            credentials,
            json=body,
        )
        return {"project": _project_summary(data)}

    def _projects_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key")
        _require_any(params, "new_key", "name", "description", "is_private")
        body = _body(
            params,
            {
                "new_key": "key",
                "name": "name",
                "description": "description",
                "is_private": "is_private",
            },
        )
        data = self._request(
            "PUT",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}",
            credentials,
            json=body,
        )
        return {"project": _project_summary(data)}

    def _projects_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key")
        self._request(
            "DELETE",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}",
            credentials,
        )
        return {"deleted": True, "project_key": params["project_key"]}

    def _project_reviewers_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key")
        query = _query(params)
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/default-reviewers",
            credentials,
            params=query,
        )
        return {
            "reviewers": [_reviewer_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _project_reviewers_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "selected_user")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/default-reviewers/{_seg(params['selected_user'])}",
            credentials,
        )
        return {"reviewer": _reviewer_summary(data)}

    def _project_reviewers_add(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "selected_user")
        data = self._request(
            "PUT",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/default-reviewers/{_seg(params['selected_user'])}",
            credentials,
        )
        return {"reviewer": _reviewer_summary(data)}

    def _project_reviewers_remove(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "selected_user")
        self._request(
            "DELETE",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/default-reviewers/{_seg(params['selected_user'])}",
            credentials,
        )
        return {"deleted": True, "selected_user": params["selected_user"]}

    def _project_perm_users_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key")
        query = _query(params)
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/permissions-config/users",
            credentials,
            params=query,
        )
        return {
            "permissions": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _project_perm_users_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "selected_user_id")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/permissions-config/users/{_seg(params['selected_user_id'])}",
            credentials,
        )
        return {"permission": _permission_summary(data)}

    def _project_perm_users_set(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "project_key", "selected_user_id", "permission"
        )
        body = _body(params, {"permission": "permission"})
        data = self._request(
            "PUT",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/permissions-config/users/{_seg(params['selected_user_id'])}",
            credentials,
            json=body,
        )
        return {"permission": _permission_summary(data)}

    def _project_perm_users_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "selected_user_id")
        self._request(
            "DELETE",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/permissions-config/users/{_seg(params['selected_user_id'])}",
            credentials,
        )
        return {"deleted": True, "selected_user_id": params["selected_user_id"]}

    def _project_perm_groups_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key")
        query = _query(params)
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/permissions-config/groups",
            credentials,
            params=query,
        )
        return {
            "permissions": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _project_perm_groups_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "group_slug")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/permissions-config/groups/{_seg(params['group_slug'])}",
            credentials,
        )
        return {"permission": _permission_summary(data)}

    def _project_perm_groups_set(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "group_slug", "permission")
        body = _body(params, {"permission": "permission"})
        data = self._request(
            "PUT",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/permissions-config/groups/{_seg(params['group_slug'])}",
            credentials,
            json=body,
        )
        return {"permission": _permission_summary(data)}

    def _project_perm_groups_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "project_key", "group_slug")
        self._request(
            "DELETE",
            f"/workspaces/{_seg(params['workspace'])}/projects/{_seg(params['project_key'])}/permissions-config/groups/{_seg(params['group_slug'])}",
            credentials,
        )
        return {"deleted": True, "group_slug": params["group_slug"]}

    # --- Workspaces and users ---

    def _workspaces_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        data = self._request(
            "GET", f"/workspaces/{_seg(params['workspace'])}", credentials
        )
        return {"workspace": _workspace_summary(data)}

    def _ws_members_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params)
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/members",
            credentials,
            params=query,
        )
        return {
            "members": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _ws_members_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "member")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/members/{_seg(params['member'])}",
            credentials,
        )
        return {"member": _permission_summary(data)}

    def _ws_permissions_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params, "q")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/permissions",
            credentials,
            params=query,
        )
        return {
            "permissions": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _ws_repo_permissions_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params, "q", "sort")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/permissions/repositories",
            credentials,
            params=query,
        )
        return {
            "permissions": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _ws_repo_permissions_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug")
        query = _query(params, "q", "sort")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/permissions/repositories/{_seg(params['repo_slug'])}",
            credentials,
            params=query,
        )
        return {
            "permissions": [_permission_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _ws_hooks_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params)
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/hooks",
            credentials,
            params=query,
        )
        return {
            "webhooks": [_hook_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _ws_hooks_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "uid")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/hooks/{_seg(params['uid'])}",
            credentials,
        )
        return {"webhook": _hook_summary(data)}

    def _ws_hooks_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "url", "events")
        body = _body(
            params,
            {
                "url": "url",
                "description": "description",
                "active": "active",
                "events": "events",
                "secret": "secret",
            },
        )
        data = self._request(
            "POST",
            f"/workspaces/{_seg(params['workspace'])}/hooks",
            credentials,
            json=body,
        )
        return {"webhook": _hook_summary(data)}

    def _ws_hooks_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "uid")
        _require_any(params, "url", "description", "active", "events", "secret")
        body = _body(
            params,
            {
                "url": "url",
                "description": "description",
                "active": "active",
                "events": "events",
                "secret": "secret",
            },
        )
        data = self._request(
            "PUT",
            f"/workspaces/{_seg(params['workspace'])}/hooks/{_seg(params['uid'])}",
            credentials,
            json=body,
        )
        return {"webhook": _hook_summary(data)}

    def _ws_hooks_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "uid")
        self._request(
            "DELETE",
            f"/workspaces/{_seg(params['workspace'])}/hooks/{_seg(params['uid'])}",
            credentials,
        )
        return {"deleted": True, "uid": params["uid"]}

    def _ws_gpg_public_key(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        data = self._request(
            "GET",
            f"/workspaces/{_seg(params['workspace'])}/settings/gpg/public-key",
            credentials,
        )
        return {"key": data}

    def _user_ws_permission(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        data = self._request(
            "GET",
            f"/user/workspaces/{_seg(params['workspace'])}/permission",
            credentials,
        )
        return {"permission": _workspace_access_summary(data)}

    def _users_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user")
        data = self._request(
            "GET", f"/users/{_seg(params['selected_user'])}", credentials
        )
        return {"user": _account_summary(data)}

    def _user_emails_list(self, params: dict, credentials: dict) -> dict:
        query = _query(params)
        data = self._request("GET", "/user/emails", credentials, params=query)
        return {
            "emails": [_email_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _user_emails_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "email")
        data = self._request(
            "GET", f"/user/emails/{_seg(params['email'])}", credentials
        )
        return {"email": _email_summary(data)}

    def _ssh_keys_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user")
        query = _query(params)
        data = self._request(
            "GET",
            f"/users/{_seg(params['selected_user'])}/ssh-keys",
            credentials,
            params=query,
        )
        return {
            "ssh_keys": [_ssh_key_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _ssh_keys_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user", "key_id")
        data = self._request(
            "GET",
            f"/users/{_seg(params['selected_user'])}/ssh-keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"ssh_key": _ssh_key_summary(data)}

    def _ssh_keys_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user", "key")
        query = _query(params, "expires_on", paging=False)
        body = _body(params, {"key": "key", "label": "label"})
        data = self._request(
            "POST",
            f"/users/{_seg(params['selected_user'])}/ssh-keys",
            credentials,
            params=query,
            json=body,
        )
        return {"ssh_key": _ssh_key_summary(data)}

    def _ssh_keys_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user", "key_id", "label")
        body = _body(params, {"label": "label"})
        data = self._request(
            "PUT",
            f"/users/{_seg(params['selected_user'])}/ssh-keys/{_seg(params['key_id'])}",
            credentials,
            json=body,
        )
        return {"ssh_key": _ssh_key_summary(data)}

    def _ssh_keys_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user", "key_id")
        self._request(
            "DELETE",
            f"/users/{_seg(params['selected_user'])}/ssh-keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"deleted": True, "key_id": params["key_id"]}

    def _gpg_keys_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user")
        query = _query(params)
        data = self._request(
            "GET",
            f"/users/{_seg(params['selected_user'])}/gpg-keys",
            credentials,
            params=query,
        )
        return {
            "gpg_keys": [_gpg_key_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _gpg_keys_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user", "fingerprint")
        data = self._request(
            "GET",
            f"/users/{_seg(params['selected_user'])}/gpg-keys/{_seg(params['fingerprint'])}",
            credentials,
        )
        return {"gpg_key": _gpg_key_summary(data)}

    def _gpg_keys_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user", "key")
        body = _body(params, {"key": "key", "name": "name"})
        data = self._request(
            "POST",
            f"/users/{_seg(params['selected_user'])}/gpg-keys",
            credentials,
            json=body,
        )
        return {"gpg_key": _gpg_key_summary(data)}

    def _gpg_keys_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "selected_user", "fingerprint")
        self._request(
            "DELETE",
            f"/users/{_seg(params['selected_user'])}/gpg-keys/{_seg(params['fingerprint'])}",
            credentials,
        )
        return {"deleted": True, "fingerprint": params["fingerprint"]}

    def _hook_events_list(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/hook_events", credentials)
        return {"subjects": data}

    def _hook_event_types(self, params: dict, credentials: dict) -> dict:
        self._require(params, "subject_type")
        query = _query(params)
        data = self._request(
            "GET",
            f"/hook_events/{_seg(params['subject_type'])}",
            credentials,
            params=query,
        )
        return {"events": data.get("values") or [], "next": data.get("next")}

    # --- Snippets ---

    def _snippets_list_workspace(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace")
        query = _query(params, "role")
        data = self._request(
            "GET", f"/snippets/{_seg(params['workspace'])}", credentials, params=query
        )
        return {
            "snippets": [_snippet_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _snippets_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id")
        data = self._request(
            "GET",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}",
            credentials,
        )
        return {"snippet": _snippet_summary(data)}

    def _snippets_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id")
        self._request(
            "DELETE",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}",
            credentials,
        )
        return {"deleted": True, "encoded_id": params["encoded_id"]}

    def _snippets_revision_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "node_id")
        data = self._request(
            "GET",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/{_seg(params['node_id'])}",
            credentials,
        )
        return {"snippet": _snippet_summary(data)}

    def _snippets_revision_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "node_id")
        self._request(
            "DELETE",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/{_seg(params['node_id'])}",
            credentials,
        )
        return {"deleted": True, "node_id": params["node_id"]}

    def _snippets_diff(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "revision")
        query = _query(params, "path", paging=False)
        resp = self._request(
            "GET",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/{_seg(params['revision'])}/diff",
            credentials,
            params=query,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"diff": resp.text}

    def _snippets_patch(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "revision")
        resp = self._request(
            "GET",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/{_seg(params['revision'])}/patch",
            credentials,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"patch": resp.text}

    def _snippet_comments_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id")
        query = _query(params)
        data = self._request(
            "GET",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/comments",
            credentials,
            params=query,
        )
        return {
            "comments": [_comment_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _snippet_comments_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "comment_id")
        data = self._request(
            "GET",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"comment": _comment_summary(data)}

    def _snippet_comments_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "content")
        body = _body(params, {"content": "content.raw", "parent_id": "parent.id"})
        data = self._request(
            "POST",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/comments",
            credentials,
            json=body,
        )
        return {"comment": _comment_summary(data)}

    def _snippet_comments_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "comment_id", "content")
        body = _body(params, {"content": "content.raw"})
        data = self._request(
            "PUT",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/comments/{_seg(params['comment_id'])}",
            credentials,
            json=body,
        )
        return {"comment": _comment_summary(data)}

    def _snippet_comments_delete(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "comment_id")
        self._request(
            "DELETE",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"deleted": True, "comment_id": params["comment_id"]}

    def _snippet_commits_list(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id")
        query = _query(params)
        data = self._request(
            "GET",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/commits",
            credentials,
            params=query,
        )
        return {
            "commits": [_commit_summary(v) for v in (data.get("values") or [])],
            "next": data.get("next"),
        }

    def _snippet_commits_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "revision")
        data = self._request(
            "GET",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/commits/{_seg(params['revision'])}",
            credentials,
        )
        return {"commit": _commit_summary(data)}

    def _snippets_watch(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id")
        self._request(
            "PUT",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/watch",
            credentials,
        )
        return {"watching": True, "encoded_id": params["encoded_id"]}

    def _snippets_unwatch(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id")
        self._request(
            "DELETE",
            f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}/watch",
            credentials,
        )
        return {"unwatched": True, "encoded_id": params["encoded_id"]}

    # --- Uploads, bulk annotations, search, snippet content ---

    def _downloads_upload(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "repo_slug", "files")
        files = _multipart_files(params["files"])
        self._request(
            "POST",
            f"{self._repo_path(params)}/downloads",
            credentials,
            files=[("files", f) for _, f in files],
        )
        return {"uploaded": True, "filenames": list(params["files"].keys())}

    def _annotations_bulk_upsert(self, params: dict, credentials: dict) -> dict:
        self._require(
            params, "workspace", "repo_slug", "commit", "report_id", "annotations"
        )
        annotations = params["annotations"]
        if not isinstance(annotations, list) or not 1 <= len(annotations) <= 100:
            raise ExecutionError(BAD_REQUEST, "annotations must hold 1 to 100 items")
        data = self._request(
            "POST",
            f"{self._repo_path(params)}/commit/{_seg(params['commit'])}"
            f"/reports/{_seg(params['report_id'])}/annotations",
            credentials,
            json=annotations,
        )
        items = data if isinstance(data, list) else (data.get("values") or [])
        return {"annotations": [_annotation_summary(a) for a in items]}

    def _ws_code_search(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "search_term")
        body = _body(
            params,
            {
                "search_term": "query.search_term",
                "filters": "query.filters",
                "max_results": "config.max_results",
                "next_cursor": "pagination.next_cursor",
                "request_id": "request_id",
            },
        )
        data = self._request(
            "POST",
            f"/workspaces/{_seg(params['workspace'])}/codesearch",
            credentials,
            json=body,
        )
        return {"results": data}

    def _snippet_form(self, params: dict) -> tuple:
        data = {}
        if params.get("title") is not None:
            data["title"] = params["title"]
        if params.get("is_private") is not None:
            data["is_private"] = "true" if params["is_private"] else "false"
        files = _multipart_files(params["files"]) if params.get("files") else []
        return data, files

    def _snippets_create(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "files")
        data, files = self._snippet_form(params)
        result = self._request(
            "POST",
            f"/snippets/{_seg(params['workspace'])}",
            credentials,
            data=data,
            files=files,
        )
        return {"snippet": _snippet_summary(result)}

    def _snippets_update(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id")
        _require_any(params, "title", "is_private", "files")
        data, files = self._snippet_form(params)
        path = f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}"
        if params.get("node_id"):
            path = f"{path}/{_seg(params['node_id'])}"
        if files:
            result = self._request("PUT", path, credentials, data=data, files=files)
        else:
            body = {k: params[k] for k in ("title", "is_private") if k in data}
            result = self._request("PUT", path, credentials, json=body)
        return {"snippet": _snippet_summary(result)}

    def _snippets_files_get(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id", "path")
        path = f"/snippets/{_seg(params['workspace'])}/{_seg(params['encoded_id'])}"
        if params.get("node_id"):
            path = f"{path}/{_seg(params['node_id'])}"
        resp = self._request(
            "GET",
            f"{path}/files/{_path_seg(params['path'])}",
            credentials,
            headers={"Accept": "text/plain"},
            raw=True,
        )
        return {"path": params["path"], "content": resp.text}

    def _snippets_is_watching(self, params: dict, credentials: dict) -> dict:
        self._require(params, "workspace", "encoded_id")
        try:
            self._request(
                "GET",
                f"/snippets/{_seg(params['workspace'])}"
                f"/{_seg(params['encoded_id'])}/watch",
                credentials,
            )
        except ExecutionError as e:
            if e.code != NOT_FOUND:
                raise
            return {"watching": False}
        return {"watching": True}


# --- helpers ---


def _paging(params: dict) -> dict:
    out = {}
    if params.get("page"):
        out["page"] = params["page"]
    if params.get("pagelen"):
        out["pagelen"] = params["pagelen"]
    return out


def _commit_summary(c: dict) -> dict:
    return {
        "hash": c.get("hash"),
        "message": c.get("message"),
        "date": c.get("date"),
        "author": (c.get("author") or {}).get("raw")
        or ((c.get("author") or {}).get("user") or {}).get("display_name"),
        "parents": [(p or {}).get("hash") for p in (c.get("parents") or [])],
    }


def _ref_summary(r: dict) -> dict:
    return {
        "name": r.get("name"),
        "type": r.get("type"),
        "target_hash": (r.get("target") or {}).get("hash"),
        "default_merge_strategy": r.get("default_merge_strategy"),
    }


def _status_summary(s: dict) -> dict:
    return {
        "key": s.get("key"),
        "state": s.get("state"),
        "url": s.get("url"),
        "name": s.get("name"),
        "description": s.get("description"),
        "refname": s.get("refname"),
        "created_on": s.get("created_on"),
        "updated_on": s.get("updated_on"),
    }


def _task_summary(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "state": t.get("state"),
        "content": (t.get("content") or {}).get("raw"),
        "creator": (t.get("creator") or {}).get("display_name"),
        "created_on": t.get("created_on"),
        "resolved_on": t.get("resolved_on"),
    }


def _webhook_summary(h: dict) -> dict:
    return {
        "uuid": h.get("uuid"),
        "url": h.get("url"),
        "description": h.get("description"),
        "active": h.get("active"),
        "events": h.get("events"),
        "created_at": h.get("created_at"),
    }


def _seg(value) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _path_seg(value) -> str:
    text = str(value).strip("/")
    parts = text.split("/")
    if not text or any(p in ("", ".", "..") for p in parts):
        raise ExecutionError(BAD_REQUEST, f"invalid path: {value!r}")
    return "/".join(quote(p, safe="") for p in parts)


def _query(params: dict, *keys, paging: bool = True) -> dict:
    out = _paging(params) if paging else {}
    for key in keys:
        name, target = key if isinstance(key, tuple) else (key, key)
        value = params.get(name)
        if isinstance(value, bool):
            out[target] = "true" if value else "false"
        elif value is not None:
            out[target] = value
    return out


def _body(params: dict, mapping: dict, base: Optional[dict] = None) -> dict:
    out = copy.deepcopy(base) if base else {}
    for name, target in mapping.items():
        value = params.get(name)
        if value is None:
            continue
        if isinstance(target, tuple):
            target, wrap_key = target
            value = [{wrap_key: v} for v in value]
        node = out
        *parents, leaf = target.split(".")
        for part in parents:
            node = node.setdefault(part, {})
        node[leaf] = value
    return out


def _pick(obj: Optional[dict], *keys: str) -> dict:
    obj = obj or {}
    return {k: obj.get(k) for k in keys}


def _name(obj: Optional[dict], key: str = "name"):
    return (obj or {}).get(key)


def _account_summary(a: Optional[dict]) -> dict:
    return _pick(a, "uuid", "account_id", "display_name", "nickname", "type")


def _repo_brief(r: dict) -> dict:
    out = _pick(
        r,
        "uuid",
        "slug",
        "name",
        "full_name",
        "description",
        "is_private",
        "language",
        "created_on",
        "updated_on",
    )
    out["mainbranch"] = _name(r.get("mainbranch"))
    out["project"] = _name(r.get("project"), "key")
    return out


def _pr_brief(pr: dict) -> dict:
    return {
        "id": pr.get("id"),
        "title": pr.get("title"),
        "state": pr.get("state"),
        "author": _name(pr.get("author"), "display_name"),
        "source_branch": _name((pr.get("source") or {}).get("branch")),
        "destination_branch": _name((pr.get("destination") or {}).get("branch")),
        "repository": _name(
            (pr.get("destination") or {}).get("repository"), "full_name"
        ),
        "created_on": pr.get("created_on"),
        "updated_on": pr.get("updated_on"),
    }


def _comment_summary(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "content": _name(c.get("content"), "raw"),
        "author": _name(c.get("user"), "display_name"),
        "created_on": c.get("created_on"),
        "updated_on": c.get("updated_on"),
        "inline": c.get("inline"),
        "parent_id": _name(c.get("parent"), "id"),
        "deleted": c.get("deleted"),
        "resolution": c.get("resolution"),
    }


def _participant_summary(p: dict) -> dict:
    return {
        "user": _name(p.get("user"), "display_name"),
        "role": p.get("role"),
        "approved": p.get("approved"),
        "state": p.get("state"),
    }


def _diffstat_summary(f: dict) -> dict:
    return {
        "status": f.get("status"),
        "lines_added": f.get("lines_added"),
        "lines_removed": f.get("lines_removed"),
        "old": _name(f.get("old"), "path"),
        "new": _name(f.get("new"), "path"),
    }


def _tree_entry(e: dict) -> dict:
    return {
        "path": e.get("path"),
        "type": e.get("type"),
        "size": e.get("size"),
        "commit": _name(e.get("commit"), "hash"),
    }


def _report_summary(r: dict) -> dict:
    return _pick(
        r,
        "uuid",
        "external_id",
        "title",
        "details",
        "report_type",
        "result",
        "reporter",
        "link",
        "data",
        "created_on",
        "updated_on",
    )


def _annotation_summary(a: dict) -> dict:
    return _pick(
        a,
        "uuid",
        "external_id",
        "annotation_type",
        "path",
        "line",
        "summary",
        "details",
        "result",
        "severity",
        "link",
        "created_on",
        "updated_on",
    )


def _restriction_summary(r: dict) -> dict:
    out = _pick(r, "id", "kind", "branch_match_kind", "pattern", "branch_type", "value")
    out["users"] = [_account_summary(u) for u in (r.get("users") or [])]
    out["groups"] = [_pick(g, "slug", "name") for g in (r.get("groups") or [])]
    return out


def _step_summary(s: dict) -> dict:
    state = s.get("state") or {}
    return {
        "uuid": s.get("uuid"),
        "name": s.get("name"),
        "state": state.get("name"),
        "result": _name(state.get("result")),
        "started_on": s.get("started_on"),
        "completed_on": s.get("completed_on"),
        "duration_in_seconds": s.get("duration_in_seconds"),
        "image": _name(s.get("image")),
    }


def _variable_summary(v: dict) -> dict:
    return _pick(v, "uuid", "key", "value", "secured")


def _schedule_summary(s: dict) -> dict:
    target = s.get("target") or {}
    return {
        "uuid": s.get("uuid"),
        "enabled": s.get("enabled"),
        "cron_pattern": s.get("cron_pattern"),
        "ref_name": target.get("ref_name"),
        "ref_type": target.get("ref_type"),
        "selector": target.get("selector"),
        "created_on": s.get("created_on"),
        "updated_on": s.get("updated_on"),
    }


def _known_host_summary(h: dict) -> dict:
    out = _pick(h, "uuid", "hostname")
    out["public_key"] = _pick(
        h.get("public_key"), "key_type", "key", "md5_fingerprint", "sha256_fingerprint"
    )
    return out


def _cache_summary(c: dict) -> dict:
    return _pick(
        c,
        "uuid",
        "name",
        "path",
        "key_hash",
        "file_size_bytes",
        "pipeline_uuid",
        "step_uuid",
        "created_on",
    )


def _runner_summary(r: dict) -> dict:
    out = _pick(r, "uuid", "name", "labels", "created_on", "updated_on")
    out["state"] = _pick(r.get("state"), "status", "updated_on")
    # oauth_client.secret is the runner's one-time client secret.
    out["oauth_client"] = _pick(
        r.get("oauth_client"), "id", "token_endpoint", "audience"
    )
    return out


def _environment_summary(e: dict) -> dict:
    out = _pick(e, "uuid", "name", "slug", "rank", "hidden")
    out["environment_type"] = _name(e.get("environment_type"))
    out["lock"] = _name(e.get("lock"))
    return out


def _deployment_summary(d: dict) -> dict:
    state = d.get("state") or {}
    release = d.get("release") or {}
    return {
        "uuid": d.get("uuid"),
        "state": state.get("name"),
        "status": _name(state.get("status")),
        "environment_uuid": _name(d.get("environment"), "uuid"),
        "release": release.get("name"),
        "commit": _name(release.get("commit"), "hash"),
        "started_on": state.get("started_on"),
        "completed_on": state.get("completed_on"),
    }


def _deploy_key_summary(k: dict) -> dict:
    return _pick(k, "id", "key", "label", "comment", "added_on", "last_used")


def _project_summary(p: dict) -> dict:
    return _pick(
        p,
        "uuid",
        "key",
        "name",
        "description",
        "is_private",
        "has_publicly_visible_repos",
        "created_on",
        "updated_on",
    )


def _permission_summary(p: dict) -> dict:
    return {
        "permission": p.get("permission"),
        "user": _account_summary(p.get("user")) if p.get("user") else None,
        "group": _pick(p.get("group"), "slug", "name") if p.get("group") else None,
        "workspace": _name(p.get("workspace"), "slug"),
        "repository": _name(p.get("repository"), "full_name"),
    }


def _reviewer_summary(r: dict) -> dict:
    out = _account_summary(r.get("user") or r)
    out["reviewer_type"] = r.get("reviewer_type")
    return out


def _workspace_summary(w: dict) -> dict:
    return _pick(w, "uuid", "slug", "name", "type", "is_private", "created_on")


def _workspace_access_summary(w: dict) -> dict:
    return {
        "workspace": _workspace_summary(w.get("workspace") or {}),
        "permission": w.get("permission"),
        "administrator": w.get("administrator"),
    }


def _ssh_key_summary(k: dict) -> dict:
    return _pick(
        k,
        "uuid",
        "key",
        "label",
        "comment",
        "fingerprint",
        "created_on",
        "last_used",
        "expires_on",
    )


def _gpg_key_summary(k: dict) -> dict:
    return _pick(
        k,
        "key_id",
        "fingerprint",
        "name",
        "key",
        "created_on",
        "added_on",
        "last_used",
        "expires_on",
    )


def _snippet_summary(s: dict) -> dict:
    out = _pick(s, "id", "title", "is_private", "scm", "created_on", "updated_on")
    out["owner"] = _name(s.get("owner"), "display_name")
    out["files"] = sorted((s.get("files") or {}).keys())
    return out


def _merge_queue_summary(q: dict) -> dict:
    return _pick(q, "uuid", "name", "state")


def _email_summary(e: dict) -> dict:
    return _pick(e, "email", "is_primary", "is_confirmed")


def _hook_summary(h: dict) -> dict:
    out = _webhook_summary(h)
    out["subject_type"] = h.get("subject_type")
    out["secret_set"] = h.get("secret_set")
    return out


def _key_pair_summary(k: dict) -> dict:
    # private_key is the Pipelines SSH private key.
    return {"public_key": k.get("public_key")}


def _require_set(params: dict, *fields: str):
    for field in fields:
        if params.get(field) is None:
            raise ExecutionError(BAD_REQUEST, f"{field} is required")


def _require_any(params: dict, *fields: str):
    if all(params.get(f) is None for f in fields):
        raise ExecutionError(
            BAD_REQUEST, f"at least one of {', '.join(fields)} is required"
        )


def _multipart_files(files_param) -> list:
    if not isinstance(files_param, dict) or not files_param:
        raise ExecutionError(BAD_REQUEST, "files must be a non-empty object")
    return [("file", (name, content)) for name, content in files_param.items()]
