"""GitHub adapter — pure business logic for the GitHub REST API v3.

Scoped to repositories, pull requests, issues, and contents.
Auth: Bearer access token via ``credentials["access_token"]`` — can be a
personal access token, a GitHub App user token, or an OAuth access token.
"""

import base64
import binascii
import re
from functools import partial
from typing import Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

DEFAULT_BASE_URL = "https://api.github.com"
UPLOADS_BASE_URL = "https://uploads.github.com"
LOG_TAIL_BYTES = 65536
LOG_MAX_BYTES = 1048576
UPLOAD_MAX_BYTES = 2097152
DEFAULT_ACCEPT = "application/vnd.github+json"
API_VERSION = "2022-11-28"


class _GitHubHTTPClient(HTTPClient):
    """HTTPClient with GitHub-specific 403 disambiguation.

    GitHub returns 403 for both rate limiting (header
    ``X-RateLimit-Remaining: 0``) and permission failures.
    """

    def _classify_response(self, resp, extra_ok=None):
        if resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0":
            return ExecutionError(
                RATE_LIMITED, _msg(resp, "rate limit exceeded"), retryable=True
            )
        return super()._classify_response(resp, extra_ok)


class GitHubAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or DEFAULT_BASE_URL
        self.uploads_url = _uploads_url(self.base_url)
        self.http = _GitHubHTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "github.get_authenticated_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Repos
            "github.list_repos": self._list_repos,
            "github.get_repo": self._get_repo,
            "github.list_branches": self._list_branches,
            "github.get_file_contents": self._get_file_contents,
            # Pull requests
            "github.list_pulls": self._list_pulls,
            "github.get_pull": self._get_pull,
            "github.create_pull_comment": self._create_pull_comment,
            # Issues
            "github.list_issues": self._list_issues,
            "github.get_issue": self._get_issue,
            "github.create_issue": self._create_issue,
            "github.create_issue_comment": self._create_issue_comment,
            # User
            "github.get_authenticated_user": self._get_authenticated_user,
            # Commits
            "github.list_commits": self._list_commits,
            "github.get_commit": self._get_commit,
            # Releases
            "github.list_releases": self._list_releases,
            "github.get_release": self._get_release,
            "github.create_release": self._create_release,
            # Workflows
            "github.list_workflows": self._list_workflows,
            "github.list_workflow_runs": self._list_workflow_runs,
            "github.get_workflow_run": self._get_workflow_run,
            "github.list_workflow_run_jobs": self._list_workflow_run_jobs,
            "github.rerun_workflow_run": self._rerun_workflow_run,
            "github.rerun_failed_jobs": self._rerun_failed_jobs,
            "github.cancel_workflow_run": self._cancel_workflow_run,
            "github.dispatch_workflow": self._dispatch_workflow,
            # Deployments
            "github.list_deployments": self._list_deployments,
            "github.create_deployment": self._create_deployment,
            "github.create_deployment_status": self._create_deployment_status,
            # PR review comments / reviews / merge / update
            "github.list_review_comments": self._list_review_comments,
            "github.create_review_comment": self._create_review_comment,
            "github.create_review": self._create_review,
            "github.merge_pull": self._merge_pull,
            "github.update_pull": self._update_pull,
            # Search
            "github.search_issues": self._search_issues,
            "github.search_code": self._search_code,
            "github.search_repositories": self._search_repositories,
            # Gists
            "github.list_gists": self._list_gists,
            "github.get_gist": self._get_gist,
            "github.create_gist": self._create_gist,
            "github.update_gist": self._update_gist,
            "github.delete_gist": self._delete_gist,
            # Contents write
            "github.create_or_update_file": self._create_or_update_file,
            "github.delete_file": self._delete_file,
            # Issues: update, comments, events, assignees, labels, milestones
            "github.update_issue": self._update_issue,
            "github.list_user_issues": self._list_user_issues,
            "github.list_org_issues": self._list_org_issues,
            "github.list_issue_comments": self._list_issue_comments,
            "github.list_repo_issue_comments": self._list_repo_issue_comments,
            "github.get_issue_comment": self._get_issue_comment,
            "github.update_issue_comment": self._update_issue_comment,
            "github.delete_issue_comment": self._delete_issue_comment,
            "github.list_issue_events": self._list_issue_events,
            "github.list_repo_issue_events": self._list_repo_issue_events,
            "github.get_issue_event": self._get_issue_event,
            "github.list_issue_timeline": self._list_issue_timeline,
            "github.lock_issue": self._lock_issue,
            "github.unlock_issue": self._unlock_issue,
            "github.list_assignees": self._list_assignees,
            "github.check_assignee": self._check_assignee,
            "github.add_assignees": self._add_assignees,
            "github.remove_assignees": self._remove_assignees,
            "github.list_issue_labels": self._list_issue_labels,
            "github.add_issue_labels": self._add_issue_labels,
            "github.set_issue_labels": self._set_issue_labels,
            "github.remove_issue_label": self._remove_issue_label,
            "github.remove_all_issue_labels": self._remove_all_issue_labels,
            "github.list_labels": self._list_labels,
            "github.get_label": self._get_label,
            "github.create_label": self._create_label,
            "github.update_label": self._update_label,
            "github.delete_label": self._delete_label,
            "github.list_milestones": self._list_milestones,
            "github.get_milestone": self._get_milestone,
            "github.create_milestone": self._create_milestone,
            "github.update_milestone": self._update_milestone,
            "github.delete_milestone": self._delete_milestone,
            "github.list_milestone_labels": self._list_milestone_labels,
            "github.list_sub_issues": self._list_sub_issues,
            "github.get_parent_issue": self._get_parent_issue,
            "github.add_sub_issue": self._add_sub_issue,
            "github.remove_sub_issue": self._remove_sub_issue,
            "github.reprioritize_sub_issue": self._reprioritize_sub_issue,
            "github.list_issue_blocked_by": self._list_issue_blocked_by,
            "github.list_issue_blocking": self._list_issue_blocking,
            "github.add_issue_blocked_by": self._add_issue_blocked_by,
            "github.remove_issue_blocked_by": self._remove_issue_blocked_by,
            # Pulls: create, commits, files, reviews, comments, reviewers
            "github.create_pull": self._create_pull,
            "github.list_pull_commits": self._list_pull_commits,
            "github.list_pull_files": self._list_pull_files,
            "github.check_pull_merged": self._check_pull_merged,
            "github.update_pull_branch": self._update_pull_branch,
            "github.list_pull_reviews": self._list_pull_reviews,
            "github.get_review": self._get_review,
            "github.update_review": self._update_review,
            "github.delete_pending_review": self._delete_pending_review,
            "github.submit_review": self._submit_review,
            "github.dismiss_review": self._dismiss_review,
            "github.list_review_comments_for_review": (
                self._list_review_comments_for_review
            ),
            "github.list_repo_review_comments": self._list_repo_review_comments,
            "github.get_review_comment": self._get_review_comment,
            "github.update_review_comment": self._update_review_comment,
            "github.delete_review_comment": self._delete_review_comment,
            "github.reply_to_review_comment": self._reply_to_review_comment,
            "github.list_requested_reviewers": self._list_requested_reviewers,
            "github.request_reviewers": self._request_reviewers,
            "github.remove_requested_reviewers": self._remove_requested_reviewers,
            # Git data
            "github.create_git_blob": self._create_git_blob,
            "github.get_git_blob": self._get_git_blob,
            "github.create_git_commit": self._create_git_commit,
            "github.get_git_commit": self._get_git_commit,
            "github.list_git_matching_refs": self._list_git_matching_refs,
            "github.get_git_ref": self._get_git_ref,
            "github.create_git_ref": self._create_git_ref,
            "github.update_git_ref": self._update_git_ref,
            "github.delete_git_ref": self._delete_git_ref,
            "github.create_git_tag": self._create_git_tag,
            "github.get_git_tag": self._get_git_tag,
            "github.create_git_tree": self._create_git_tree,
            "github.get_git_tree": self._get_git_tree,
            # Checks (read) and commit statuses
            "github.list_check_runs_for_ref": self._list_check_runs_for_ref,
            "github.get_check_run": self._get_check_run,
            "github.list_check_run_annotations": self._list_check_run_annotations,
            "github.list_check_suites_for_ref": self._list_check_suites_for_ref,
            "github.get_check_suite": self._get_check_suite,
            "github.list_check_runs_for_suite": self._list_check_runs_for_suite,
            "github.set_check_suite_preferences": self._set_check_suite_preferences,
            "github.get_combined_status": self._get_combined_status,
            "github.list_commit_statuses": self._list_commit_statuses,
            "github.create_commit_status": self._create_commit_status,
            # Commit comments
            "github.list_commit_comments": self._list_commit_comments,
            "github.list_comments_for_commit": self._list_comments_for_commit,
            "github.create_commit_comment": self._create_commit_comment,
            "github.get_commit_comment": self._get_commit_comment,
            "github.update_commit_comment": self._update_commit_comment,
            "github.delete_commit_comment": self._delete_commit_comment,
            # Reactions
            "github.list_issue_reactions": partial(self._list_reactions, "issue"),
            "github.create_issue_reaction": partial(self._create_reaction, "issue"),
            "github.delete_issue_reaction": partial(self._delete_reaction, "issue"),
            "github.list_issue_comment_reactions": partial(
                self._list_reactions, "issue_comment"
            ),
            "github.create_issue_comment_reaction": partial(
                self._create_reaction, "issue_comment"
            ),
            "github.delete_issue_comment_reaction": partial(
                self._delete_reaction, "issue_comment"
            ),
            "github.list_commit_comment_reactions": partial(
                self._list_reactions, "commit_comment"
            ),
            "github.create_commit_comment_reaction": partial(
                self._create_reaction, "commit_comment"
            ),
            "github.delete_commit_comment_reaction": partial(
                self._delete_reaction, "commit_comment"
            ),
            "github.list_review_comment_reactions": partial(
                self._list_reactions, "review_comment"
            ),
            "github.create_review_comment_reaction": partial(
                self._create_reaction, "review_comment"
            ),
            "github.delete_review_comment_reaction": partial(
                self._delete_reaction, "review_comment"
            ),
            "github.list_release_reactions": partial(self._list_reactions, "release"),
            "github.create_release_reaction": partial(self._create_reaction, "release"),
            "github.delete_release_reaction": partial(self._delete_reaction, "release"),
            "github.search_commits": self._search_commits,
            "github.search_users": self._search_users,
            "github.search_topics": self._search_topics,
            "github.search_labels": self._search_labels,
            "github.list_public_gists": self._list_public_gists,
            "github.list_starred_gists": self._list_starred_gists,
            "github.list_user_gists": self._list_user_gists,
            "github.get_gist_revision": self._get_gist_revision,
            "github.list_gist_commits": self._list_gist_commits,
            "github.list_gist_forks": self._list_gist_forks,
            "github.fork_gist": self._fork_gist,
            "github.check_gist_starred": self._check_gist_starred,
            "github.star_gist": self._star_gist,
            "github.unstar_gist": self._unstar_gist,
            "github.list_gist_comments": self._list_gist_comments,
            "github.get_gist_comment": self._get_gist_comment,
            "github.create_gist_comment": self._create_gist_comment,
            "github.update_gist_comment": self._update_gist_comment,
            "github.delete_gist_comment": self._delete_gist_comment,
            # Activity: notifications, stars, watching, events
            "github.list_notifications": self._list_notifications,
            "github.mark_notifications_read": self._mark_notifications_read,
            "github.get_notification_thread": self._get_notification_thread,
            "github.mark_thread_read": self._mark_thread_read,
            "github.mark_thread_done": self._mark_thread_done,
            "github.get_thread_subscription": self._get_thread_subscription,
            "github.set_thread_subscription": self._set_thread_subscription,
            "github.delete_thread_subscription": self._delete_thread_subscription,
            "github.list_repo_notifications": self._list_repo_notifications,
            "github.mark_repo_notifications_read": self._mark_repo_notifications_read,
            "github.list_stargazers": self._list_stargazers,
            "github.list_starred_repos": self._list_starred_repos,
            "github.list_user_starred_repos": self._list_user_starred_repos,
            "github.check_repo_starred": self._check_repo_starred,
            "github.star_repo": self._star_repo,
            "github.unstar_repo": self._unstar_repo,
            "github.list_watchers": self._list_watchers,
            "github.list_watched_repos": self._list_watched_repos,
            "github.list_user_watched_repos": self._list_user_watched_repos,
            "github.get_repo_subscription": self._get_repo_subscription,
            "github.set_repo_subscription": self._set_repo_subscription,
            "github.delete_repo_subscription": self._delete_repo_subscription,
            "github.list_public_events": self._list_public_events,
            "github.list_repo_events": self._list_repo_events,
            "github.list_repo_network_events": self._list_repo_network_events,
            "github.list_org_public_events": self._list_org_public_events,
            "github.list_user_events": self._list_user_events,
            "github.list_user_public_events": self._list_user_public_events,
            "github.list_user_received_events": self._list_user_received_events,
            "github.list_user_received_public_events": self._list_user_received_public_events,
            "github.list_user_org_events": self._list_user_org_events,
            # Repos: settings, metadata, branches
            "github.create_repo": self._create_repo,
            "github.update_repo": self._update_repo,
            "github.delete_repo": self._delete_repo,
            "github.create_fork": self._create_fork,
            "github.list_forks": self._list_forks,
            "github.create_repo_from_template": self._create_repo_from_template,
            "github.transfer_repo": self._transfer_repo,
            "github.list_public_repos": self._list_public_repos,
            "github.list_contributors": self._list_contributors,
            "github.list_languages": self._list_languages,
            "github.list_tags": self._list_tags,
            "github.list_repo_teams": self._list_repo_teams,
            "github.get_topics": self._get_topics,
            "github.replace_topics": self._replace_topics,
            "github.get_readme": self._get_readme,
            "github.get_community_profile": self._get_community_profile,
            "github.create_repository_dispatch": self._create_repository_dispatch,
            "github.get_branch": self._get_branch,
            "github.rename_branch": self._rename_branch,
            "github.merge_branch": self._merge_branch,
            "github.merge_upstream": self._merge_upstream,
            "github.compare_commits": self._compare_commits,
            "github.list_branches_for_head_commit": self._list_branches_for_head_commit,
            "github.list_pulls_for_commit": self._list_pulls_for_commit,
            # Releases, deployments, collaborators, invitations
            "github.update_release": self._update_release,
            "github.delete_release": self._delete_release,
            "github.get_latest_release": self._get_latest_release,
            "github.get_release_by_tag": self._get_release_by_tag,
            "github.generate_release_notes": self._generate_release_notes,
            "github.list_release_assets": self._list_release_assets,
            "github.get_release_asset": self._get_release_asset,
            "github.update_release_asset": self._update_release_asset,
            "github.delete_release_asset": self._delete_release_asset,
            "github.upload_release_asset": self._upload_release_asset,
            "github.get_deployment": self._get_deployment,
            "github.delete_deployment": self._delete_deployment,
            "github.list_deployment_statuses": self._list_deployment_statuses,
            "github.get_deployment_status": self._get_deployment_status,
            "github.list_collaborators": self._list_collaborators,
            "github.check_collaborator": self._check_collaborator,
            "github.get_collaborator_permission": self._get_collaborator_permission,
            "github.add_collaborator": self._add_collaborator,
            "github.remove_collaborator": self._remove_collaborator,
            "github.list_repo_invitations": self._list_repo_invitations,
            "github.update_repo_invitation": self._update_repo_invitation,
            "github.delete_repo_invitation": self._delete_repo_invitation,
            "github.list_my_repo_invitations": self._list_my_repo_invitations,
            "github.accept_repo_invitation": self._accept_repo_invitation,
            "github.decline_repo_invitation": self._decline_repo_invitation,
            # Users, orgs, teams
            "github.get_user": self._get_user,
            "github.get_user_by_id": self._get_user_by_id,
            "github.list_users": self._list_users,
            "github.get_user_hovercard": self._get_user_hovercard,
            "github.list_user_social_accounts": self._list_user_social_accounts,
            "github.list_user_public_keys": self._list_user_public_keys,
            "github.list_user_gpg_keys": self._list_user_gpg_keys,
            "github.list_followers": self._list_followers,
            "github.list_following": self._list_following,
            "github.check_following": self._check_following,
            "github.follow_user": self._follow_user,
            "github.unfollow_user": self._unfollow_user,
            "github.update_authenticated_user": self._update_authenticated_user,
            "github.list_blocked_users": self._list_blocked_users,
            "github.check_blocked_user": self._check_blocked_user,
            "github.block_user": self._block_user,
            "github.unblock_user": self._unblock_user,
            "github.list_emails": self._list_emails,
            "github.list_public_emails": self._list_public_emails,
            "github.list_my_orgs": self._list_my_orgs,
            "github.list_user_orgs": self._list_user_orgs,
            "github.get_org": self._get_org,
            "github.list_org_members": self._list_org_members,
            "github.check_org_membership": self._check_org_membership,
            "github.list_my_org_memberships": self._list_my_org_memberships,
            "github.get_my_org_membership": self._get_my_org_membership,
            "github.list_org_teams": self._list_org_teams,
            "github.get_team": self._get_team,
            "github.list_team_members": self._list_team_members,
            "github.list_team_repos": self._list_team_repos,
            "github.list_my_teams": self._list_my_teams,
            # Actions: workflows, runs, jobs, artifacts, caches, secrets
            "github.get_workflow": self._get_workflow,
            "github.enable_workflow": self._enable_workflow,
            "github.disable_workflow": self._disable_workflow,
            "github.delete_workflow_run": self._delete_workflow_run,
            "github.force_cancel_workflow_run": self._force_cancel_workflow_run,
            "github.delete_workflow_run_logs": self._delete_workflow_run_logs,
            "github.get_job_logs": self._get_job_logs,
            "github.get_workflow_run_logs_url": self._get_workflow_run_logs_url,
            "github.get_artifact_download_url": self._get_artifact_download_url,
            "github.get_repo_archive_url": self._get_repo_archive_url,
            "github.get_workflow_run_attempt": self._get_workflow_run_attempt,
            "github.list_workflow_run_attempt_jobs": self._list_workflow_run_attempt_jobs,
            "github.approve_workflow_run": self._approve_workflow_run,
            "github.list_workflow_run_approvals": self._list_workflow_run_approvals,
            "github.list_pending_deployments": self._list_pending_deployments,
            "github.review_pending_deployments": self._review_pending_deployments,
            "github.get_workflow_job": self._get_workflow_job,
            "github.rerun_workflow_job": self._rerun_workflow_job,
            "github.list_artifacts": self._list_artifacts,
            "github.list_workflow_run_artifacts": self._list_workflow_run_artifacts,
            "github.get_artifact": self._get_artifact,
            "github.delete_artifact": self._delete_artifact,
            "github.list_caches": self._list_caches,
            "github.get_cache_usage": self._get_cache_usage,
            "github.delete_cache": self._delete_cache,
            "github.delete_caches_by_key": self._delete_caches_by_key,
            "github.list_repo_secrets": self._list_repo_secrets,
            "github.get_repo_secret": self._get_repo_secret,
            "github.get_repo_public_key": self._get_repo_public_key,
            "github.put_repo_secret": self._put_repo_secret,
            "github.delete_repo_secret": self._delete_repo_secret,
            "github.list_repo_variables": self._list_repo_variables,
            "github.get_repo_variable": self._get_repo_variable,
            "github.create_repo_variable": self._create_repo_variable,
            "github.update_repo_variable": self._update_repo_variable,
            "github.delete_repo_variable": self._delete_repo_variable,
            # Repos: protection, rulesets, environments, hooks, pages, traffic
            "github.list_org_rulesets": self._list_org_rulesets,
            "github.create_org_ruleset": self._create_org_ruleset,
            "github.list_org_rule_suites": self._list_org_rule_suites,
            "github.get_org_rule_suite": self._get_org_rule_suite,
            "github.get_org_ruleset": self._get_org_ruleset,
            "github.update_org_ruleset": self._update_org_ruleset,
            "github.delete_org_ruleset": self._delete_org_ruleset,
            "github.list_repo_activities": self._list_repo_activities,
            "github.create_repo_attestation": self._create_repo_attestation,
            "github.list_repo_attestations": self._list_repo_attestations,
            "github.list_autolinks": self._list_autolinks,
            "github.create_autolink": self._create_autolink,
            "github.get_autolink": self._get_autolink,
            "github.delete_autolink": self._delete_autolink,
            "github.check_automated_security_fixes": self._check_automated_security_fixes,
            "github.enable_automated_security_fixes": self._enable_automated_security_fixes,
            "github.disable_automated_security_fixes": self._disable_automated_security_fixes,
            "github.get_branch_protection": self._get_branch_protection,
            "github.update_branch_protection": self._update_branch_protection,
            "github.delete_branch_protection": self._delete_branch_protection,
            "github.get_admin_branch_protection": self._get_admin_branch_protection,
            "github.set_admin_branch_protection": self._set_admin_branch_protection,
            "github.delete_admin_branch_protection": self._delete_admin_branch_protection,
            "github.get_pull_request_review_protection": self._get_pull_request_review_protection,
            "github.update_pull_request_review_protection": self._update_pull_request_review_protection,
            "github.delete_pull_request_review_protection": self._delete_pull_request_review_protection,
            "github.get_commit_signature_protection": self._get_commit_signature_protection,
            "github.create_commit_signature_protection": self._create_commit_signature_protection,
            "github.delete_commit_signature_protection": self._delete_commit_signature_protection,
            "github.get_status_checks_protection": self._get_status_checks_protection,
            "github.update_status_check_protection": self._update_status_check_protection,
            "github.remove_status_check_protection": self._remove_status_check_protection,
            "github.list_status_check_contexts": self._list_status_check_contexts,
            "github.add_status_check_contexts": self._add_status_check_contexts,
            "github.set_status_check_contexts": self._set_status_check_contexts,
            "github.remove_status_check_contexts": self._remove_status_check_contexts,
            "github.get_access_restrictions": self._get_access_restrictions,
            "github.delete_access_restrictions": self._delete_access_restrictions,
            "github.get_apps_with_access_to_protected_branch": self._get_apps_with_access_to_protected_branch,
            "github.add_app_access_restrictions": self._add_app_access_restrictions,
            "github.set_app_access_restrictions": self._set_app_access_restrictions,
            "github.remove_app_access_restrictions": self._remove_app_access_restrictions,
            "github.get_teams_with_access_to_protected_branch": self._get_teams_with_access_to_protected_branch,
            "github.add_team_access_restrictions": self._add_team_access_restrictions,
            "github.set_team_access_restrictions": self._set_team_access_restrictions,
            "github.remove_team_access_restrictions": self._remove_team_access_restrictions,
            "github.get_users_with_access_to_protected_branch": self._get_users_with_access_to_protected_branch,
            "github.add_user_access_restrictions": self._add_user_access_restrictions,
            "github.set_user_access_restrictions": self._set_user_access_restrictions,
            "github.remove_user_access_restrictions": self._remove_user_access_restrictions,
            "github.list_codeowners_errors": self._list_codeowners_errors,
            "github.list_environments": self._list_environments,
            "github.get_environment": self._get_environment,
            "github.put_environment": self._put_environment,
            "github.delete_environment": self._delete_environment,
            "github.list_deployment_branch_policies": self._list_deployment_branch_policies,
            "github.create_deployment_branch_policy": self._create_deployment_branch_policy,
            "github.get_deployment_branch_policy": self._get_deployment_branch_policy,
            "github.update_deployment_branch_policy": self._update_deployment_branch_policy,
            "github.delete_deployment_branch_policy": self._delete_deployment_branch_policy,
            "github.list_deployment_protection_rules": self._list_deployment_protection_rules,
            "github.create_deployment_protection_rule": self._create_deployment_protection_rule,
            "github.list_custom_deployment_rule_integrations": self._list_custom_deployment_rule_integrations,
            "github.get_custom_deployment_protection_rule": self._get_custom_deployment_protection_rule,
            "github.disable_deployment_protection_rule": self._disable_deployment_protection_rule,
            "github.get_hash_algorithm": self._get_hash_algorithm,
            "github.list_repo_webhooks": self._list_repo_webhooks,
            "github.create_repo_webhook": self._create_repo_webhook,
            "github.get_repo_webhook": self._get_repo_webhook,
            "github.update_repo_webhook": self._update_repo_webhook,
            "github.delete_repo_webhook": self._delete_repo_webhook,
            "github.get_repo_webhook_config": self._get_repo_webhook_config,
            "github.update_repo_webhook_config": self._update_repo_webhook_config,
            "github.list_repo_webhook_deliveries": self._list_repo_webhook_deliveries,
            "github.get_repo_webhook_delivery": self._get_repo_webhook_delivery,
            "github.redeliver_repo_webhook_delivery": self._redeliver_repo_webhook_delivery,
            "github.ping_repo_webhook": self._ping_repo_webhook,
            "github.test_push_repo_webhook": self._test_push_repo_webhook,
            "github.check_immutable_releases": self._check_immutable_releases,
            "github.enable_immutable_releases": self._enable_immutable_releases,
            "github.disable_immutable_releases": self._disable_immutable_releases,
            "github.list_repo_issue_types": self._list_repo_issue_types,
            "github.list_deploy_keys": self._list_deploy_keys,
            "github.create_deploy_key": self._create_deploy_key,
            "github.get_deploy_key": self._get_deploy_key,
            "github.delete_deploy_key": self._delete_deploy_key,
            "github.get_pages_site": self._get_pages_site,
            "github.create_pages_site": self._create_pages_site,
            "github.update_pages_site": self._update_pages_site,
            "github.delete_pages_site": self._delete_pages_site,
            "github.list_pages_builds": self._list_pages_builds,
            "github.request_pages_build": self._request_pages_build,
            "github.get_latest_pages_build": self._get_latest_pages_build,
            "github.get_pages_build": self._get_pages_build,
            "github.create_pages_deployment": self._create_pages_deployment,
            "github.get_pages_deployment": self._get_pages_deployment,
            "github.cancel_pages_deployment": self._cancel_pages_deployment,
            "github.get_pages_health_check": self._get_pages_health_check,
            "github.check_private_vulnerability_reporting": self._check_private_vulnerability_reporting,
            "github.enable_private_vulnerability_reporting": self._enable_private_vulnerability_reporting,
            "github.disable_private_vulnerability_reporting": self._disable_private_vulnerability_reporting,
            "github.get_repo_custom_property_values": self._get_repo_custom_property_values,
            "github.put_repo_custom_property_values": self._put_repo_custom_property_values,
            "github.get_branch_rules": self._get_branch_rules,
            "github.list_repo_rulesets": self._list_repo_rulesets,
            "github.create_repo_ruleset": self._create_repo_ruleset,
            "github.list_repo_rule_suites": self._list_repo_rule_suites,
            "github.get_repo_rule_suite": self._get_repo_rule_suite,
            "github.get_repo_ruleset": self._get_repo_ruleset,
            "github.update_repo_ruleset": self._update_repo_ruleset,
            "github.delete_repo_ruleset": self._delete_repo_ruleset,
            "github.get_repo_ruleset_history": self._get_repo_ruleset_history,
            "github.get_repo_ruleset_version": self._get_repo_ruleset_version,
            "github.get_code_frequency_stats": self._get_code_frequency_stats,
            "github.get_commit_activity_stats": self._get_commit_activity_stats,
            "github.get_contributors_stats": self._get_contributors_stats,
            "github.get_participation_stats": self._get_participation_stats,
            "github.get_punch_card_stats": self._get_punch_card_stats,
            "github.get_repo_clones": self._get_repo_clones,
            "github.list_repo_top_paths": self._list_repo_top_paths,
            "github.list_repo_top_referrers": self._list_repo_top_referrers,
            "github.get_repo_views": self._get_repo_views,
            "github.check_vulnerability_alerts": self._check_vulnerability_alerts,
            "github.enable_vulnerability_alerts": self._enable_vulnerability_alerts,
            "github.disable_vulnerability_alerts": self._disable_vulnerability_alerts,
            # Issues, pulls, and stars: pins, artifacts, fields, stacks
            "github.pin_comment": self._pin_comment,
            "github.unpin_comment": self._unpin_comment,
            "github.list_issue_artifacts": self._list_issue_artifacts,
            "github.create_issue_artifact": self._create_issue_artifact,
            "github.get_issue_artifact": self._get_issue_artifact,
            "github.update_issue_artifact": self._update_issue_artifact,
            "github.delete_issue_artifact": self._delete_issue_artifact,
            "github.check_user_can_be_assigned_to_issue": self._check_user_can_be_assigned_to_issue,
            "github.list_issue_field_values_for_issue": self._list_issue_field_values_for_issue,
            "github.add_issue_field_values": self._add_issue_field_values,
            "github.set_issue_field_values": self._set_issue_field_values,
            "github.delete_issue_field_value": self._delete_issue_field_value,
            "github.list_relates_to": self._list_relates_to,
            "github.add_relates_to": self._add_relates_to,
            "github.remove_relates_to": self._remove_relates_to,
            "github.list_suggestions": self._list_suggestions,
            "github.approve_suggestion": self._approve_suggestion,
            "github.dismiss_suggestion": self._dismiss_suggestion,
            "github.merge_async": self._merge_async,
            "github.get_merge_async_result": self._get_merge_async_result,
            "github.rerequest_reviewers": self._rerequest_reviewers,
            "github.list_pull_stacks": self._list_pull_stacks,
            "github.create_pull_stack": self._create_pull_stack,
            "github.get_pull_stack": self._get_pull_stack,
            "github.add_to_pull_stack": self._add_to_pull_stack,
            "github.unstack_pull": self._unstack_pull,
            "github.get_stargazer_count": self._get_stargazer_count,
            "github.get_stargazer_history": self._get_stargazer_history,
            "github.list_my_issues": self._list_my_issues,
            # Actions: permissions, runners, org and environment secrets
            "github.get_actions_cache_retention_limit_for_org": self._get_actions_cache_retention_limit_for_org,
            "github.set_actions_cache_retention_limit_for_org": self._set_actions_cache_retention_limit_for_org,
            "github.get_actions_cache_storage_limit_for_org": self._get_actions_cache_storage_limit_for_org,
            "github.set_actions_cache_storage_limit_for_org": self._set_actions_cache_storage_limit_for_org,
            "github.get_actions_cache_usage_for_org": self._get_actions_cache_usage_for_org,
            "github.get_actions_cache_usage_by_repo_for_org": self._get_actions_cache_usage_by_repo_for_org,
            "github.list_hosted_runners_for_org": self._list_hosted_runners_for_org,
            "github.create_hosted_runner_for_org": self._create_hosted_runner_for_org,
            "github.list_custom_images_for_org": self._list_custom_images_for_org,
            "github.get_custom_image_for_org": self._get_custom_image_for_org,
            "github.delete_custom_image_from_org": self._delete_custom_image_from_org,
            "github.list_custom_image_versions_for_org": self._list_custom_image_versions_for_org,
            "github.get_custom_image_version_for_org": self._get_custom_image_version_for_org,
            "github.delete_custom_image_version_from_org": self._delete_custom_image_version_from_org,
            "github.get_hosted_runners_github_owned_images_for_org": self._get_hosted_runners_github_owned_images_for_org,
            "github.get_hosted_runners_partner_images_for_org": self._get_hosted_runners_partner_images_for_org,
            "github.get_hosted_runners_limits_for_org": self._get_hosted_runners_limits_for_org,
            "github.get_hosted_runners_machine_specs_for_org": self._get_hosted_runners_machine_specs_for_org,
            "github.get_hosted_runners_platforms_for_org": self._get_hosted_runners_platforms_for_org,
            "github.get_hosted_runner_for_org": self._get_hosted_runner_for_org,
            "github.update_hosted_runner_for_org": self._update_hosted_runner_for_org,
            "github.delete_hosted_runner_for_org": self._delete_hosted_runner_for_org,
            "github.list_oidc_custom_property_inclusions_for_org": self._list_oidc_custom_property_inclusions_for_org,
            "github.create_oidc_custom_property_inclusion_for_org": self._create_oidc_custom_property_inclusion_for_org,
            "github.delete_oidc_custom_property_inclusion_for_org": self._delete_oidc_custom_property_inclusion_for_org,
            "github.get_oidc_custom_sub_template_for_org": self._get_oidc_custom_sub_template_for_org,
            "github.update_oidc_custom_sub_template_for_org": self._update_oidc_custom_sub_template_for_org,
            "github.get_actions_permissions_for_org": self._get_actions_permissions_for_org,
            "github.set_actions_permissions_for_org": self._set_actions_permissions_for_org,
            "github.get_artifact_and_log_retention_settings_for_org": self._get_artifact_and_log_retention_settings_for_org,
            "github.set_artifact_and_log_retention_settings_for_org": self._set_artifact_and_log_retention_settings_for_org,
            "github.get_fork_pr_contributor_approval_permissions_for_org": self._get_fork_pr_contributor_approval_permissions_for_org,
            "github.set_fork_pr_contributor_approval_permissions_for_org": self._set_fork_pr_contributor_approval_permissions_for_org,
            "github.get_private_repo_fork_pr_workflows_settings_for_org": self._get_private_repo_fork_pr_workflows_settings_for_org,
            "github.set_private_repo_fork_pr_workflows_settings_for_org": self._set_private_repo_fork_pr_workflows_settings_for_org,
            "github.list_selected_repositories_enabled_actions_for_org": self._list_selected_repositories_enabled_actions_for_org,
            "github.set_selected_repositories_enabled_actions_for_org": self._set_selected_repositories_enabled_actions_for_org,
            "github.enable_selected_repository_actions_for_org": self._enable_selected_repository_actions_for_org,
            "github.disable_selected_repository_actions_for_org": self._disable_selected_repository_actions_for_org,
            "github.get_allowed_actions_for_org": self._get_allowed_actions_for_org,
            "github.set_allowed_actions_for_org": self._set_allowed_actions_for_org,
            "github.get_self_hosted_runners_permissions_for_org": self._get_self_hosted_runners_permissions_for_org,
            "github.set_self_hosted_runners_permissions_for_org": self._set_self_hosted_runners_permissions_for_org,
            "github.list_selected_repositories_self_hosted_runners_for_org": self._list_selected_repositories_self_hosted_runners_for_org,
            "github.set_selected_repositories_self_hosted_runners_for_org": self._set_selected_repositories_self_hosted_runners_for_org,
            "github.enable_selected_repository_self_hosted_runners_for_org": self._enable_selected_repository_self_hosted_runners_for_org,
            "github.disable_selected_repository_self_hosted_runners_for_org": self._disable_selected_repository_self_hosted_runners_for_org,
            "github.get_actions_default_workflow_permissions_for_org": self._get_actions_default_workflow_permissions_for_org,
            "github.set_actions_default_workflow_permissions_for_org": self._set_actions_default_workflow_permissions_for_org,
            "github.get_org_actions_policies": self._get_org_actions_policies,
            "github.create_org_actions_policy": self._create_org_actions_policy,
            "github.get_org_actions_policy": self._get_org_actions_policy,
            "github.update_org_actions_policy": self._update_org_actions_policy,
            "github.delete_org_actions_policy": self._delete_org_actions_policy,
            "github.list_self_hosted_runner_groups_for_org": self._list_self_hosted_runner_groups_for_org,
            "github.create_self_hosted_runner_group_for_org": self._create_self_hosted_runner_group_for_org,
            "github.get_self_hosted_runner_group_for_org": self._get_self_hosted_runner_group_for_org,
            "github.update_self_hosted_runner_group_for_org": self._update_self_hosted_runner_group_for_org,
            "github.delete_self_hosted_runner_group_from_org": self._delete_self_hosted_runner_group_from_org,
            "github.list_github_hosted_runners_in_group_for_org": self._list_github_hosted_runners_in_group_for_org,
            "github.list_repo_access_to_self_hosted_runner_group_in_org": self._list_repo_access_to_self_hosted_runner_group_in_org,
            "github.set_repo_access_to_self_hosted_runner_group_in_org": self._set_repo_access_to_self_hosted_runner_group_in_org,
            "github.add_repo_access_to_self_hosted_runner_group_in_org": self._add_repo_access_to_self_hosted_runner_group_in_org,
            "github.remove_repo_access_to_self_hosted_runner_group_in_org": self._remove_repo_access_to_self_hosted_runner_group_in_org,
            "github.list_self_hosted_runners_in_group_for_org": self._list_self_hosted_runners_in_group_for_org,
            "github.set_self_hosted_runners_in_group_for_org": self._set_self_hosted_runners_in_group_for_org,
            "github.add_self_hosted_runner_to_group_for_org": self._add_self_hosted_runner_to_group_for_org,
            "github.remove_self_hosted_runner_from_group_for_org": self._remove_self_hosted_runner_from_group_for_org,
            "github.list_self_hosted_runners_for_org": self._list_self_hosted_runners_for_org,
            "github.get_runner_version_deprecation_for_org": self._get_runner_version_deprecation_for_org,
            "github.list_runner_applications_for_org": self._list_runner_applications_for_org,
            "github.get_self_hosted_runner_for_org": self._get_self_hosted_runner_for_org,
            "github.delete_self_hosted_runner_from_org": self._delete_self_hosted_runner_from_org,
            "github.list_labels_for_self_hosted_runner_for_org": self._list_labels_for_self_hosted_runner_for_org,
            "github.add_custom_labels_to_self_hosted_runner_for_org": self._add_custom_labels_to_self_hosted_runner_for_org,
            "github.set_custom_labels_for_self_hosted_runner_for_org": self._set_custom_labels_for_self_hosted_runner_for_org,
            "github.remove_all_custom_labels_from_self_hosted_runner_for_org": self._remove_all_custom_labels_from_self_hosted_runner_for_org,
            "github.remove_custom_label_from_self_hosted_runner_for_org": self._remove_custom_label_from_self_hosted_runner_for_org,
            "github.list_org_secrets": self._list_org_secrets,
            "github.get_org_public_key": self._get_org_public_key,
            "github.get_org_secret": self._get_org_secret,
            "github.put_org_secret": self._put_org_secret,
            "github.delete_org_secret": self._delete_org_secret,
            "github.list_selected_repos_for_org_secret": self._list_selected_repos_for_org_secret,
            "github.set_selected_repos_for_org_secret": self._set_selected_repos_for_org_secret,
            "github.add_selected_repo_to_org_secret": self._add_selected_repo_to_org_secret,
            "github.remove_selected_repo_from_org_secret": self._remove_selected_repo_from_org_secret,
            "github.list_org_variables": self._list_org_variables,
            "github.create_org_variable": self._create_org_variable,
            "github.get_org_variable": self._get_org_variable,
            "github.update_org_variable": self._update_org_variable,
            "github.delete_org_variable": self._delete_org_variable,
            "github.list_selected_repos_for_org_variable": self._list_selected_repos_for_org_variable,
            "github.set_selected_repos_for_org_variable": self._set_selected_repos_for_org_variable,
            "github.add_selected_repo_to_org_variable": self._add_selected_repo_to_org_variable,
            "github.remove_selected_repo_from_org_variable": self._remove_selected_repo_from_org_variable,
            "github.get_actions_cache_retention_limit_for_repo": self._get_actions_cache_retention_limit_for_repo,
            "github.set_actions_cache_retention_limit_for_repo": self._set_actions_cache_retention_limit_for_repo,
            "github.get_actions_cache_storage_limit_for_repo": self._get_actions_cache_storage_limit_for_repo,
            "github.set_actions_cache_storage_limit_for_repo": self._set_actions_cache_storage_limit_for_repo,
            "github.list_concurrency_groups_for_repo": self._list_concurrency_groups_for_repo,
            "github.get_concurrency_group_for_repo": self._get_concurrency_group_for_repo,
            "github.get_custom_oidc_sub_claim_for_repo": self._get_custom_oidc_sub_claim_for_repo,
            "github.set_custom_oidc_sub_claim_for_repo": self._set_custom_oidc_sub_claim_for_repo,
            "github.list_repo_organization_secrets": self._list_repo_organization_secrets,
            "github.list_repo_organization_variables": self._list_repo_organization_variables,
            "github.get_actions_permissions_for_repo": self._get_actions_permissions_for_repo,
            "github.set_actions_permissions_for_repo": self._set_actions_permissions_for_repo,
            "github.get_workflow_access_to_for_repo": self._get_workflow_access_to_for_repo,
            "github.set_workflow_access_to_for_repo": self._set_workflow_access_to_for_repo,
            "github.get_artifact_and_log_retention_settings_for_repo": self._get_artifact_and_log_retention_settings_for_repo,
            "github.set_artifact_and_log_retention_settings_for_repo": self._set_artifact_and_log_retention_settings_for_repo,
            "github.get_fork_pr_contributor_approval_permissions_for_repo": self._get_fork_pr_contributor_approval_permissions_for_repo,
            "github.set_fork_pr_contributor_approval_permissions_for_repo": self._set_fork_pr_contributor_approval_permissions_for_repo,
            "github.get_private_repo_fork_pr_workflows_settings_for_repo": self._get_private_repo_fork_pr_workflows_settings_for_repo,
            "github.set_private_repo_fork_pr_workflows_settings_for_repo": self._set_private_repo_fork_pr_workflows_settings_for_repo,
            "github.get_allowed_actions_for_repo": self._get_allowed_actions_for_repo,
            "github.set_allowed_actions_for_repo": self._set_allowed_actions_for_repo,
            "github.get_actions_default_workflow_permissions_for_repo": self._get_actions_default_workflow_permissions_for_repo,
            "github.set_actions_default_workflow_permissions_for_repo": self._set_actions_default_workflow_permissions_for_repo,
            "github.get_repo_actions_policies": self._get_repo_actions_policies,
            "github.create_repo_actions_policy": self._create_repo_actions_policy,
            "github.get_repo_actions_policy": self._get_repo_actions_policy,
            "github.update_repo_actions_policy": self._update_repo_actions_policy,
            "github.delete_repo_actions_policy": self._delete_repo_actions_policy,
            "github.list_self_hosted_runners_for_repo": self._list_self_hosted_runners_for_repo,
            "github.get_runner_version_deprecation_for_repo": self._get_runner_version_deprecation_for_repo,
            "github.list_runner_applications_for_repo": self._list_runner_applications_for_repo,
            "github.get_self_hosted_runner_for_repo": self._get_self_hosted_runner_for_repo,
            "github.delete_self_hosted_runner_from_repo": self._delete_self_hosted_runner_from_repo,
            "github.list_labels_for_self_hosted_runner_for_repo": self._list_labels_for_self_hosted_runner_for_repo,
            "github.add_custom_labels_to_self_hosted_runner_for_repo": self._add_custom_labels_to_self_hosted_runner_for_repo,
            "github.set_custom_labels_for_self_hosted_runner_for_repo": self._set_custom_labels_for_self_hosted_runner_for_repo,
            "github.remove_all_custom_labels_from_self_hosted_runner_for_repo": self._remove_all_custom_labels_from_self_hosted_runner_for_repo,
            "github.remove_custom_label_from_self_hosted_runner_for_repo": self._remove_custom_label_from_self_hosted_runner_for_repo,
            "github.list_concurrency_groups_for_workflow_run": self._list_concurrency_groups_for_workflow_run,
            "github.review_custom_gates_for_run": self._review_custom_gates_for_run,
            "github.get_workflow_run_usage": self._get_workflow_run_usage,
            "github.get_workflow_usage": self._get_workflow_usage,
            "github.list_environment_secrets": self._list_environment_secrets,
            "github.get_environment_public_key": self._get_environment_public_key,
            "github.get_environment_secret": self._get_environment_secret,
            "github.put_environment_secret": self._put_environment_secret,
            "github.delete_environment_secret": self._delete_environment_secret,
            "github.list_environment_variables": self._list_environment_variables,
            "github.create_environment_variable": self._create_environment_variable,
            "github.get_environment_variable": self._get_environment_variable,
            "github.update_environment_variable": self._update_environment_variable,
            "github.delete_environment_variable": self._delete_environment_variable,
            # Orgs and teams: settings, members, roles, hooks, billing
            "github.list_all_orgs": self._list_all_orgs,
            "github.get_org_ai_credit_usage": self._get_org_ai_credit_usage,
            "github.list_org_budgets": self._list_org_budgets,
            "github.create_org_budget": self._create_org_budget,
            "github.get_org_budget": self._get_org_budget,
            "github.update_org_budget": self._update_org_budget,
            "github.delete_org_budget": self._delete_org_budget,
            "github.get_org_premium_request_usage": self._get_org_premium_request_usage,
            "github.get_org_billing_usage": self._get_org_billing_usage,
            "github.get_org_billing_usage_summary": self._get_org_billing_usage_summary,
            "github.update_org": self._update_org,
            "github.delete_org": self._delete_org,
            "github.create_artifact_deployment_record": self._create_artifact_deployment_record,
            "github.set_cluster_deployment_records": self._set_cluster_deployment_records,
            "github.create_cluster_deployment_records_job": self._create_cluster_deployment_records_job,
            "github.get_cluster_deployment_records_job": self._get_cluster_deployment_records_job,
            "github.create_artifact_storage_record": self._create_artifact_storage_record,
            "github.list_artifact_deployment_records": self._list_artifact_deployment_records,
            "github.list_artifact_storage_records": self._list_artifact_storage_records,
            "github.list_org_attestations_bulk": self._list_org_attestations_bulk,
            "github.delete_org_attestations_bulk": self._delete_org_attestations_bulk,
            "github.delete_org_attestations_by_digest": self._delete_org_attestations_by_digest,
            "github.list_org_attestation_repos": self._list_org_attestation_repos,
            "github.delete_org_attestation": self._delete_org_attestation,
            "github.list_org_attestations": self._list_org_attestations,
            "github.list_org_blocked_users": self._list_org_blocked_users,
            "github.check_org_blocked_user": self._check_org_blocked_user,
            "github.block_org_user": self._block_org_user,
            "github.unblock_org_user": self._unblock_org_user,
            "github.list_org_failed_invitations": self._list_org_failed_invitations,
            "github.list_org_webhooks": self._list_org_webhooks,
            "github.create_org_webhook": self._create_org_webhook,
            "github.get_org_webhook": self._get_org_webhook,
            "github.update_org_webhook": self._update_org_webhook,
            "github.delete_org_webhook": self._delete_org_webhook,
            "github.get_org_webhook_config": self._get_org_webhook_config,
            "github.update_org_webhook_config": self._update_org_webhook_config,
            "github.list_org_webhook_deliveries": self._list_org_webhook_deliveries,
            "github.get_org_webhook_delivery": self._get_org_webhook_delivery,
            "github.redeliver_org_webhook_delivery": self._redeliver_org_webhook_delivery,
            "github.ping_org_webhook": self._ping_org_webhook,
            "github.get_route_stats_by_actor": self._get_route_stats_by_actor,
            "github.get_subject_stats": self._get_subject_stats,
            "github.get_summary_stats": self._get_summary_stats,
            "github.get_summary_stats_by_user": self._get_summary_stats_by_user,
            "github.get_summary_stats_by_actor": self._get_summary_stats_by_actor,
            "github.get_time_stats": self._get_time_stats,
            "github.get_time_stats_by_user": self._get_time_stats_by_user,
            "github.get_time_stats_by_actor": self._get_time_stats_by_actor,
            "github.get_user_stats": self._get_user_stats,
            "github.list_org_app_installations": self._list_org_app_installations,
            "github.get_org_interaction_limit": self._get_org_interaction_limit,
            "github.set_org_interaction_limit": self._set_org_interaction_limit,
            "github.remove_org_interaction_limit": self._remove_org_interaction_limit,
            "github.get_pull_request_creation_cap_for_org": self._get_pull_request_creation_cap_for_org,
            "github.update_pull_request_creation_cap_for_org": self._update_pull_request_creation_cap_for_org,
            "github.list_org_invitations": self._list_org_invitations,
            "github.create_org_invitation": self._create_org_invitation,
            "github.cancel_org_invitation": self._cancel_org_invitation,
            "github.list_org_invitation_teams": self._list_org_invitation_teams,
            "github.list_org_issue_fields": self._list_org_issue_fields,
            "github.create_org_issue_field": self._create_org_issue_field,
            "github.update_org_issue_field": self._update_org_issue_field,
            "github.delete_org_issue_field": self._delete_org_issue_field,
            "github.list_org_issue_types": self._list_org_issue_types,
            "github.create_org_issue_type": self._create_org_issue_type,
            "github.update_org_issue_type": self._update_org_issue_type,
            "github.delete_org_issue_type": self._delete_org_issue_type,
            "github.remove_org_member": self._remove_org_member,
            "github.get_org_membership": self._get_org_membership,
            "github.set_org_membership": self._set_org_membership,
            "github.remove_org_membership": self._remove_org_membership,
            "github.list_org_migrations": self._list_org_migrations,
            "github.start_org_migration": self._start_org_migration,
            "github.get_org_migration": self._get_org_migration,
            "github.delete_org_migration_archive": self._delete_org_migration_archive,
            "github.unlock_org_migration_repo": self._unlock_org_migration_repo,
            "github.list_org_migration_repos": self._list_org_migration_repos,
            "github.list_org_roles": self._list_org_roles,
            "github.revoke_all_org_roles_team": self._revoke_all_org_roles_team,
            "github.assign_team_to_org_role": self._assign_team_to_org_role,
            "github.revoke_org_role_team": self._revoke_org_role_team,
            "github.revoke_all_org_roles_user": self._revoke_all_org_roles_user,
            "github.assign_user_to_org_role": self._assign_user_to_org_role,
            "github.revoke_org_role_user": self._revoke_org_role_user,
            "github.get_org_role": self._get_org_role,
            "github.list_org_role_teams": self._list_org_role_teams,
            "github.list_org_role_users": self._list_org_role_users,
            "github.list_org_outside_collaborators": self._list_org_outside_collaborators,
            "github.convert_org_member_to_outside_collaborator": self._convert_org_member_to_outside_collaborator,
            "github.remove_org_outside_collaborator": self._remove_org_outside_collaborator,
            "github.list_org_private_registries": self._list_org_private_registries,
            "github.create_org_private_registry": self._create_org_private_registry,
            "github.get_private_registry_org_public_key": self._get_private_registry_org_public_key,
            "github.get_org_private_registry": self._get_org_private_registry,
            "github.update_org_private_registry": self._update_org_private_registry,
            "github.delete_org_private_registry": self._delete_org_private_registry,
            "github.list_org_external_property_installations": self._list_org_external_property_installations,
            "github.register_org_external_property_installation": self._register_org_external_property_installation,
            "github.put_org_external_property_values": self._put_org_external_property_values,
            "github.put_org_external_property_value": self._put_org_external_property_value,
            "github.delete_org_external_property_values": self._delete_org_external_property_values,
            "github.list_org_custom_properties": self._list_org_custom_properties,
            "github.put_org_custom_properties": self._put_org_custom_properties,
            "github.get_org_custom_property": self._get_org_custom_property,
            "github.put_org_custom_property": self._put_org_custom_property,
            "github.delete_org_custom_property": self._delete_org_custom_property,
            "github.list_org_custom_property_values": self._list_org_custom_property_values,
            "github.put_org_custom_property_values": self._put_org_custom_property_values,
            "github.list_org_public_members": self._list_org_public_members,
            "github.check_org_public_membership": self._check_org_public_membership,
            "github.publicize_my_org_membership": self._publicize_my_org_membership,
            "github.conceal_my_org_membership": self._conceal_my_org_membership,
            "github.get_org_ruleset_history": self._get_org_ruleset_history,
            "github.get_org_ruleset_version": self._get_org_ruleset_version,
            "github.get_org_immutable_releases_settings": self._get_org_immutable_releases_settings,
            "github.set_org_immutable_releases_settings": self._set_org_immutable_releases_settings,
            "github.list_org_immutable_releases_repos": self._list_org_immutable_releases_repos,
            "github.set_org_immutable_releases_repos": self._set_org_immutable_releases_repos,
            "github.enable_org_immutable_releases_repo": self._enable_org_immutable_releases_repo,
            "github.disable_org_immutable_releases_repo": self._disable_org_immutable_releases_repo,
            "github.list_network_configurations_for_org": self._list_network_configurations_for_org,
            "github.create_network_configuration_for_org": self._create_network_configuration_for_org,
            "github.get_network_configuration_for_org": self._get_network_configuration_for_org,
            "github.update_network_configuration_for_org": self._update_network_configuration_for_org,
            "github.delete_network_configuration_from_org": self._delete_network_configuration_from_org,
            "github.get_network_settings_for_org": self._get_network_settings_for_org,
            "github.create_team": self._create_team,
            "github.update_team": self._update_team,
            "github.delete_team": self._delete_team,
            "github.list_team_invitations": self._list_team_invitations,
            "github.get_team_membership": self._get_team_membership,
            "github.set_team_membership": self._set_team_membership,
            "github.remove_team_membership": self._remove_team_membership,
            "github.check_team_repo_permission": self._check_team_repo_permission,
            "github.set_team_repo_permission": self._set_team_repo_permission,
            "github.remove_team_repo": self._remove_team_repo,
            "github.list_child_teams": self._list_child_teams,
            "github.get_repo_interaction_limit": self._get_repo_interaction_limit,
            "github.set_repo_interaction_limit": self._set_repo_interaction_limit,
            "github.remove_repo_interaction_limit": self._remove_repo_interaction_limit,
            "github.get_pull_request_bypass_list_for_repo": self._get_pull_request_bypass_list_for_repo,
            "github.set_pull_request_bypass_list_for_repo": self._set_pull_request_bypass_list_for_repo,
            "github.remove_pull_request_bypass_list_for_repo": self._remove_pull_request_bypass_list_for_repo,
            "github.get_pull_request_creation_cap_for_repo": self._get_pull_request_creation_cap_for_repo,
            "github.update_pull_request_creation_cap_for_repo": self._update_pull_request_creation_cap_for_repo,
            "github.get_my_interaction_limit": self._get_my_interaction_limit,
            "github.set_my_interaction_limit": self._set_my_interaction_limit,
            "github.remove_my_interaction_limit": self._remove_my_interaction_limit,
            "github.update_my_org_membership": self._update_my_org_membership,
            "github.list_my_migrations": self._list_my_migrations,
            "github.start_my_migration": self._start_my_migration,
            "github.get_my_migration": self._get_my_migration,
            "github.delete_my_migration_archive": self._delete_my_migration_archive,
            "github.unlock_my_migration_repo": self._unlock_my_migration_repo,
            "github.list_my_migration_repos": self._list_my_migration_repos,
            "github.get_user_ai_credit_usage": self._get_user_ai_credit_usage,
            "github.get_user_premium_request_usage": self._get_user_premium_request_usage,
            "github.get_user_billing_usage": self._get_user_billing_usage,
            "github.get_user_billing_usage_summary": self._get_user_billing_usage_summary,
            # Security: code scanning, secret scanning, Dependabot, advisories
            "github.list_global_advisories": self._list_global_advisories,
            "github.get_global_advisory": self._get_global_advisory,
            "github.list_org_campaigns": self._list_org_campaigns,
            "github.create_org_campaign": self._create_org_campaign,
            "github.get_org_campaign": self._get_org_campaign,
            "github.update_org_campaign": self._update_org_campaign,
            "github.delete_org_campaign": self._delete_org_campaign,
            "github.get_org_ai_scan_enablement": self._get_org_ai_scan_enablement,
            "github.update_org_ai_scan_enablement": self._update_org_ai_scan_enablement,
            "github.list_code_scanning_alerts_for_org": self._list_code_scanning_alerts_for_org,
            "github.get_code_security_configurations_for_org": self._get_code_security_configurations_for_org,
            "github.create_code_security_configuration": self._create_code_security_configuration,
            "github.get_code_security_default_configurations": self._get_code_security_default_configurations,
            "github.detach_code_security_configuration": self._detach_code_security_configuration,
            "github.get_code_security_configuration": self._get_code_security_configuration,
            "github.update_code_security_configuration": self._update_code_security_configuration,
            "github.delete_code_security_configuration": self._delete_code_security_configuration,
            "github.attach_code_security_configuration": self._attach_code_security_configuration,
            "github.set_code_security_configuration_as_default": self._set_code_security_configuration_as_default,
            "github.get_code_security_repositories_for_configuration": self._get_code_security_repositories_for_configuration,
            "github.list_dependabot_alerts_for_org": self._list_dependabot_alerts_for_org,
            "github.get_dependabot_repository_access_for_org": self._get_dependabot_repository_access_for_org,
            "github.update_dependabot_repository_access_for_org": self._update_dependabot_repository_access_for_org,
            "github.set_dependabot_repository_access_default_level": self._set_dependabot_repository_access_default_level,
            "github.list_dependabot_org_secrets": self._list_dependabot_org_secrets,
            "github.get_dependabot_org_public_key": self._get_dependabot_org_public_key,
            "github.get_dependabot_org_secret": self._get_dependabot_org_secret,
            "github.put_dependabot_org_secret": self._put_dependabot_org_secret,
            "github.delete_dependabot_org_secret": self._delete_dependabot_org_secret,
            "github.list_dependabot_selected_repos_for_org_secret": self._list_dependabot_selected_repos_for_org_secret,
            "github.set_dependabot_selected_repos_for_org_secret": self._set_dependabot_selected_repos_for_org_secret,
            "github.add_dependabot_selected_repo_to_org_secret": self._add_dependabot_selected_repo_to_org_secret,
            "github.remove_dependabot_selected_repo_from_org_secret": self._remove_dependabot_selected_repo_from_org_secret,
            "github.list_secret_scanning_alerts_for_org": self._list_secret_scanning_alerts_for_org,
            "github.list_org_secret_scanning_patterns": self._list_org_secret_scanning_patterns,
            "github.create_org_secret_scanning_patterns": self._create_org_secret_scanning_patterns,
            "github.delete_org_secret_scanning_patterns": self._delete_org_secret_scanning_patterns,
            "github.update_org_secret_scanning_pattern": self._update_org_secret_scanning_pattern,
            "github.list_org_secret_scanning_pattern_configs": self._list_org_secret_scanning_pattern_configs,
            "github.update_org_secret_scanning_pattern_configs": self._update_org_secret_scanning_pattern_configs,
            "github.list_org_repository_advisories": self._list_org_repository_advisories,
            "github.list_code_quality_findings_for_repo": self._list_code_quality_findings_for_repo,
            "github.get_code_quality_finding": self._get_code_quality_finding,
            "github.get_code_quality_setup": self._get_code_quality_setup,
            "github.update_code_quality_setup": self._update_code_quality_setup,
            "github.get_repo_ai_scan_enablement": self._get_repo_ai_scan_enablement,
            "github.update_repo_ai_scan_enablement": self._update_repo_ai_scan_enablement,
            "github.list_code_scanning_alerts_for_repo": self._list_code_scanning_alerts_for_repo,
            "github.get_code_scanning_alert": self._get_code_scanning_alert,
            "github.update_code_scanning_alert": self._update_code_scanning_alert,
            "github.get_code_scanning_autofix": self._get_code_scanning_autofix,
            "github.create_code_scanning_autofix": self._create_code_scanning_autofix,
            "github.commit_code_scanning_autofix": self._commit_code_scanning_autofix,
            "github.list_code_scanning_alert_instances": self._list_code_scanning_alert_instances,
            "github.list_code_scanning_analyses": self._list_code_scanning_analyses,
            "github.get_code_scanning_analysis": self._get_code_scanning_analysis,
            "github.delete_code_scanning_analysis": self._delete_code_scanning_analysis,
            "github.list_codeql_databases": self._list_codeql_databases,
            "github.get_codeql_database": self._get_codeql_database,
            "github.delete_codeql_database": self._delete_codeql_database,
            "github.create_variant_analysis": self._create_variant_analysis,
            "github.get_variant_analysis": self._get_variant_analysis,
            "github.get_variant_analysis_repo_task": self._get_variant_analysis_repo_task,
            "github.get_code_scanning_default_setup": self._get_code_scanning_default_setup,
            "github.update_code_scanning_default_setup": self._update_code_scanning_default_setup,
            "github.upload_sarif": self._upload_sarif,
            "github.get_sarif_upload": self._get_sarif_upload,
            "github.get_code_security_configuration_for_repo": self._get_code_security_configuration_for_repo,
            "github.list_dependabot_alerts_for_repo": self._list_dependabot_alerts_for_repo,
            "github.get_dependabot_alert": self._get_dependabot_alert,
            "github.update_dependabot_alert": self._update_dependabot_alert,
            "github.list_dependabot_repo_secrets": self._list_dependabot_repo_secrets,
            "github.get_dependabot_repo_public_key": self._get_dependabot_repo_public_key,
            "github.get_dependabot_repo_secret": self._get_dependabot_repo_secret,
            "github.put_dependabot_repo_secret": self._put_dependabot_repo_secret,
            "github.delete_dependabot_repo_secret": self._delete_dependabot_repo_secret,
            "github.diff_dependencies": self._diff_dependencies,
            "github.fetch_sbom_report": self._fetch_sbom_report,
            "github.generate_sbom_report": self._generate_sbom_report,
            "github.create_dependency_snapshot": self._create_dependency_snapshot,
            "github.list_secret_scanning_alerts_for_repo": self._list_secret_scanning_alerts_for_repo,
            "github.get_secret_scanning_alert": self._get_secret_scanning_alert,
            "github.update_secret_scanning_alert": self._update_secret_scanning_alert,
            "github.list_secret_scanning_alert_locations": self._list_secret_scanning_alert_locations,
            "github.list_repo_secret_scanning_patterns": self._list_repo_secret_scanning_patterns,
            "github.create_repo_secret_scanning_patterns": self._create_repo_secret_scanning_patterns,
            "github.delete_repo_secret_scanning_patterns": self._delete_repo_secret_scanning_patterns,
            "github.update_repo_secret_scanning_pattern": self._update_repo_secret_scanning_pattern,
            "github.create_push_protection_bypass": self._create_push_protection_bypass,
            "github.get_secret_scanning_history": self._get_secret_scanning_history,
            "github.list_repository_advisories": self._list_repository_advisories,
            "github.create_repository_advisory": self._create_repository_advisory,
            "github.report_vulnerability": self._report_vulnerability,
            "github.get_repository_advisory": self._get_repository_advisory,
            "github.update_repository_advisory": self._update_repository_advisory,
            "github.list_repository_advisory_comments": self._list_repository_advisory_comments,
            "github.create_repository_advisory_comment": self._create_repository_advisory_comment,
            "github.get_repository_advisory_comment": self._get_repository_advisory_comment,
            "github.update_repository_advisory_comment": self._update_repository_advisory_comment,
            "github.create_repository_advisory_cve_request": self._create_repository_advisory_cve_request,
            "github.create_advisory_fork": self._create_advisory_fork,
            # Codespaces
            "github.list_org_codespaces": self._list_org_codespaces,
            "github.list_codespaces_org_secrets": self._list_codespaces_org_secrets,
            "github.get_codespaces_org_public_key": self._get_codespaces_org_public_key,
            "github.get_codespaces_org_secret": self._get_codespaces_org_secret,
            "github.put_codespaces_org_secret": self._put_codespaces_org_secret,
            "github.delete_codespaces_org_secret": self._delete_codespaces_org_secret,
            "github.list_codespaces_selected_repos_for_org_secret": self._list_codespaces_selected_repos_for_org_secret,
            "github.set_codespaces_selected_repos_for_org_secret": self._set_codespaces_selected_repos_for_org_secret,
            "github.add_codespaces_selected_repo_to_org_secret": self._add_codespaces_selected_repo_to_org_secret,
            "github.remove_codespaces_selected_repo_from_org_secret": self._remove_codespaces_selected_repo_from_org_secret,
            "github.list_org_member_codespaces": self._list_org_member_codespaces,
            "github.delete_org_member_codespace": self._delete_org_member_codespace,
            "github.stop_org_member_codespace": self._stop_org_member_codespace,
            "github.list_my_repo_codespaces": self._list_my_repo_codespaces,
            "github.create_repo_codespace": self._create_repo_codespace,
            "github.list_repo_devcontainers": self._list_repo_devcontainers,
            "github.list_repo_codespace_machines": self._list_repo_codespace_machines,
            "github.get_repo_codespace_defaults": self._get_repo_codespace_defaults,
            "github.check_devcontainer_permissions": self._check_devcontainer_permissions,
            "github.list_codespaces_repo_secrets": self._list_codespaces_repo_secrets,
            "github.get_codespaces_repo_public_key": self._get_codespaces_repo_public_key,
            "github.get_codespaces_repo_secret": self._get_codespaces_repo_secret,
            "github.put_codespaces_repo_secret": self._put_codespaces_repo_secret,
            "github.delete_codespaces_repo_secret": self._delete_codespaces_repo_secret,
            "github.create_pull_codespace": self._create_pull_codespace,
            "github.list_my_codespaces": self._list_my_codespaces,
            "github.create_codespace": self._create_codespace,
            "github.list_my_codespaces_secrets": self._list_my_codespaces_secrets,
            "github.get_my_codespaces_public_key": self._get_my_codespaces_public_key,
            "github.get_my_codespaces_secret": self._get_my_codespaces_secret,
            "github.put_my_codespaces_secret": self._put_my_codespaces_secret,
            "github.delete_my_codespaces_secret": self._delete_my_codespaces_secret,
            "github.list_my_codespaces_secret_repos": self._list_my_codespaces_secret_repos,
            "github.set_my_codespaces_secret_repos": self._set_my_codespaces_secret_repos,
            "github.add_my_codespaces_secret_repo": self._add_my_codespaces_secret_repo,
            "github.remove_my_codespaces_secret_repo": self._remove_my_codespaces_secret_repo,
            "github.get_codespace": self._get_codespace,
            "github.update_codespace": self._update_codespace,
            "github.delete_codespace": self._delete_codespace,
            "github.export_codespace": self._export_codespace,
            "github.get_codespace_export": self._get_codespace_export,
            "github.list_codespace_machines": self._list_codespace_machines,
            "github.publish_codespace": self._publish_codespace,
            "github.start_codespace": self._start_codespace,
            "github.stop_codespace": self._stop_codespace,
            # Packages
            "github.list_org_docker_conflict_packages": self._list_org_docker_conflict_packages,
            "github.list_org_packages": self._list_org_packages,
            "github.get_org_package": self._get_org_package,
            "github.delete_org_package": self._delete_org_package,
            "github.restore_org_package": self._restore_org_package,
            "github.list_org_package_versions": self._list_org_package_versions,
            "github.get_org_package_version": self._get_org_package_version,
            "github.delete_org_package_version": self._delete_org_package_version,
            "github.restore_org_package_version": self._restore_org_package_version,
            "github.list_my_docker_conflict_packages": self._list_my_docker_conflict_packages,
            "github.list_my_packages": self._list_my_packages,
            "github.get_my_package": self._get_my_package,
            "github.delete_my_package": self._delete_my_package,
            "github.restore_my_package": self._restore_my_package,
            "github.list_my_package_versions": self._list_my_package_versions,
            "github.get_my_package_version": self._get_my_package_version,
            "github.delete_my_package_version": self._delete_my_package_version,
            "github.restore_my_package_version": self._restore_my_package_version,
            "github.list_user_docker_conflict_packages": self._list_user_docker_conflict_packages,
            "github.list_user_packages": self._list_user_packages,
            "github.get_user_package": self._get_user_package,
            "github.delete_user_package": self._delete_user_package,
            "github.restore_user_package": self._restore_user_package,
            "github.list_user_package_versions": self._list_user_package_versions,
            "github.get_user_package_version": self._get_user_package_version,
            "github.delete_user_package_version": self._delete_user_package_version,
            "github.restore_user_package_version": self._restore_user_package_version,
            # Projects
            "github.list_org_projects": self._list_org_projects,
            "github.get_org_project": self._get_org_project,
            "github.create_org_project_draft_item": self._create_org_project_draft_item,
            "github.list_org_project_fields": self._list_org_project_fields,
            "github.create_org_project_field": self._create_org_project_field,
            "github.get_org_project_field": self._get_org_project_field,
            "github.list_org_project_items": self._list_org_project_items,
            "github.add_org_project_item": self._add_org_project_item,
            "github.get_org_project_item": self._get_org_project_item,
            "github.update_org_project_item": self._update_org_project_item,
            "github.delete_org_project_item": self._delete_org_project_item,
            "github.create_org_project_view": self._create_org_project_view,
            "github.list_org_project_view_items": self._list_org_project_view_items,
            "github.create_my_project_draft_item": self._create_my_project_draft_item,
            "github.create_user_project_view": self._create_user_project_view,
            "github.list_user_projects": self._list_user_projects,
            "github.get_user_project": self._get_user_project,
            "github.list_user_project_fields": self._list_user_project_fields,
            "github.create_user_project_field": self._create_user_project_field,
            "github.get_user_project_field": self._get_user_project_field,
            "github.list_user_project_items": self._list_user_project_items,
            "github.add_user_project_item": self._add_user_project_item,
            "github.get_user_project_item": self._get_user_project_item,
            "github.update_user_project_item": self._update_user_project_item,
            "github.delete_user_project_item": self._delete_user_project_item,
            "github.list_user_project_view_items": self._list_user_project_view_items,
            # Copilot, Copilot Spaces, and agents
            "github.list_my_agent_automations": self._list_my_agent_automations,
            "github.list_repo_agent_automations": self._list_repo_agent_automations,
            "github.create_repo_agent_automation": self._create_repo_agent_automation,
            "github.list_agent_automation_tools": self._list_agent_automation_tools,
            "github.list_agent_automation_triggers": self._list_agent_automation_triggers,
            "github.get_repo_agent_automation": self._get_repo_agent_automation,
            "github.update_repo_agent_automation": self._update_repo_agent_automation,
            "github.delete_repo_agent_automation": self._delete_repo_agent_automation,
            "github.list_agent_automation_tasks": self._list_agent_automation_tasks,
            "github.run_agent_automation": self._run_agent_automation,
            "github.get_agent_merge_enrollment": self._get_agent_merge_enrollment,
            "github.set_agent_merge_enrollment": self._set_agent_merge_enrollment,
            "github.delete_agent_merge_enrollment": self._delete_agent_merge_enrollment,
            "github.list_agent_org_secrets": self._list_agent_org_secrets,
            "github.get_agent_org_public_key": self._get_agent_org_public_key,
            "github.get_agent_org_secret": self._get_agent_org_secret,
            "github.put_agent_org_secret": self._put_agent_org_secret,
            "github.delete_agent_org_secret": self._delete_agent_org_secret,
            "github.list_agent_selected_repos_for_org_secret": self._list_agent_selected_repos_for_org_secret,
            "github.set_agent_selected_repos_for_org_secret": self._set_agent_selected_repos_for_org_secret,
            "github.add_agent_selected_repo_to_org_secret": self._add_agent_selected_repo_to_org_secret,
            "github.remove_agent_selected_repo_from_org_secret": self._remove_agent_selected_repo_from_org_secret,
            "github.list_agent_org_variables": self._list_agent_org_variables,
            "github.create_agent_org_variable": self._create_agent_org_variable,
            "github.get_agent_org_variable": self._get_agent_org_variable,
            "github.update_agent_org_variable": self._update_agent_org_variable,
            "github.delete_agent_org_variable": self._delete_agent_org_variable,
            "github.list_agent_selected_repos_for_org_variable": self._list_agent_selected_repos_for_org_variable,
            "github.set_agent_selected_repos_for_org_variable": self._set_agent_selected_repos_for_org_variable,
            "github.add_agent_selected_repo_to_org_variable": self._add_agent_selected_repo_to_org_variable,
            "github.remove_agent_selected_repo_from_org_variable": self._remove_agent_selected_repo_from_org_variable,
            "github.list_org_copilot_spaces": self._list_org_copilot_spaces,
            "github.create_org_copilot_space": self._create_org_copilot_space,
            "github.get_org_copilot_space": self._get_org_copilot_space,
            "github.update_org_copilot_space": self._update_org_copilot_space,
            "github.delete_org_copilot_space": self._delete_org_copilot_space,
            "github.list_org_copilot_space_collaborators": self._list_org_copilot_space_collaborators,
            "github.add_org_copilot_space_collaborator": self._add_org_copilot_space_collaborator,
            "github.update_org_copilot_space_collaborator": self._update_org_copilot_space_collaborator,
            "github.remove_org_copilot_space_collaborator": self._remove_org_copilot_space_collaborator,
            "github.list_org_copilot_space_resources": self._list_org_copilot_space_resources,
            "github.create_org_copilot_space_resource": self._create_org_copilot_space_resource,
            "github.get_org_copilot_space_resource": self._get_org_copilot_space_resource,
            "github.update_org_copilot_space_resource": self._update_org_copilot_space_resource,
            "github.delete_org_copilot_space_resource": self._delete_org_copilot_space_resource,
            "github.get_copilot_org_billing": self._get_copilot_org_billing,
            "github.list_copilot_seats": self._list_copilot_seats,
            "github.add_copilot_seats_for_teams": self._add_copilot_seats_for_teams,
            "github.cancel_copilot_seat_assignment_for_teams": self._cancel_copilot_seat_assignment_for_teams,
            "github.add_copilot_seats_for_users": self._add_copilot_seats_for_users,
            "github.cancel_copilot_seat_assignment_for_users": self._cancel_copilot_seat_assignment_for_users,
            "github.get_copilot_coding_agent_permissions_for_org": self._get_copilot_coding_agent_permissions_for_org,
            "github.set_copilot_coding_agent_permissions_for_org": self._set_copilot_coding_agent_permissions_for_org,
            "github.list_copilot_coding_agent_selected_repositories_for_org": self._list_copilot_coding_agent_selected_repositories_for_org,
            "github.set_copilot_coding_agent_selected_repositories_for_org": self._set_copilot_coding_agent_selected_repositories_for_org,
            "github.enable_copilot_coding_agent_for_repository_in_org": self._enable_copilot_coding_agent_for_repository_in_org,
            "github.disable_copilot_coding_agent_for_repository_in_org": self._disable_copilot_coding_agent_for_repository_in_org,
            "github.get_copilot_content_exclusion_for_org": self._get_copilot_content_exclusion_for_org,
            "github.set_copilot_content_exclusion_for_org": self._set_copilot_content_exclusion_for_org,
            "github.get_copilot_org_one_day_metrics": self._get_copilot_org_one_day_metrics,
            "github.get_copilot_org_metrics": self._get_copilot_org_metrics,
            "github.get_copilot_org_repos_one_day_report": self._get_copilot_org_repos_one_day_report,
            "github.get_copilot_org_user_teams_one_day_report": self._get_copilot_org_user_teams_one_day_report,
            "github.get_copilot_org_users_one_day_metrics": self._get_copilot_org_users_one_day_metrics,
            "github.get_copilot_org_users_metrics": self._get_copilot_org_users_metrics,
            "github.get_copilot_seat": self._get_copilot_seat,
            "github.list_agent_repo_organization_secrets": self._list_agent_repo_organization_secrets,
            "github.list_agent_repo_organization_variables": self._list_agent_repo_organization_variables,
            "github.list_agent_repo_secrets": self._list_agent_repo_secrets,
            "github.get_agent_repo_public_key": self._get_agent_repo_public_key,
            "github.get_agent_repo_secret": self._get_agent_repo_secret,
            "github.put_agent_repo_secret": self._put_agent_repo_secret,
            "github.delete_agent_repo_secret": self._delete_agent_repo_secret,
            "github.list_agent_repo_variables": self._list_agent_repo_variables,
            "github.create_agent_repo_variable": self._create_agent_repo_variable,
            "github.get_agent_repo_variable": self._get_agent_repo_variable,
            "github.update_agent_repo_variable": self._update_agent_repo_variable,
            "github.delete_agent_repo_variable": self._delete_agent_repo_variable,
            "github.get_copilot_cloud_agent_configuration": self._get_copilot_cloud_agent_configuration,
            "github.list_user_copilot_spaces": self._list_user_copilot_spaces,
            "github.create_user_copilot_space": self._create_user_copilot_space,
            "github.get_user_copilot_space": self._get_user_copilot_space,
            "github.update_user_copilot_space": self._update_user_copilot_space,
            "github.delete_user_copilot_space": self._delete_user_copilot_space,
            "github.list_user_copilot_space_collaborators": self._list_user_copilot_space_collaborators,
            "github.add_user_copilot_space_collaborator": self._add_user_copilot_space_collaborator,
            "github.update_user_copilot_space_collaborator": self._update_user_copilot_space_collaborator,
            "github.remove_user_copilot_space_collaborator": self._remove_user_copilot_space_collaborator,
            "github.list_user_copilot_space_resources": self._list_user_copilot_space_resources,
            "github.create_user_copilot_space_resource": self._create_user_copilot_space_resource,
            "github.get_user_copilot_space_resource": self._get_user_copilot_space_resource,
            "github.update_user_copilot_space_resource": self._update_user_copilot_space_resource,
            "github.delete_user_copilot_space_resource": self._delete_user_copilot_space_resource,
            # Users: keys, emails, installations, attestations
            "github.set_my_primary_email_visibility": self._set_my_primary_email_visibility,
            "github.add_my_email": self._add_my_email,
            "github.delete_my_email": self._delete_my_email,
            "github.list_my_gpg_keys": self._list_my_gpg_keys,
            "github.create_my_gpg_key": self._create_my_gpg_key,
            "github.get_my_gpg_key": self._get_my_gpg_key,
            "github.delete_my_gpg_key": self._delete_my_gpg_key,
            "github.list_my_installations": self._list_my_installations,
            "github.list_my_installation_repos": self._list_my_installation_repos,
            "github.add_installation_repo": self._add_installation_repo,
            "github.remove_installation_repo": self._remove_installation_repo,
            "github.list_my_public_ssh_keys": self._list_my_public_ssh_keys,
            "github.create_my_public_ssh_key": self._create_my_public_ssh_key,
            "github.get_my_public_ssh_key": self._get_my_public_ssh_key,
            "github.delete_my_public_ssh_key": self._delete_my_public_ssh_key,
            "github.add_social_accounts": self._add_social_accounts,
            "github.delete_social_accounts": self._delete_social_accounts,
            "github.list_my_ssh_signing_keys": self._list_my_ssh_signing_keys,
            "github.create_my_ssh_signing_key": self._create_my_ssh_signing_key,
            "github.get_my_ssh_signing_key": self._get_my_ssh_signing_key,
            "github.delete_my_ssh_signing_key": self._delete_my_ssh_signing_key,
            "github.list_user_attestations_bulk": self._list_user_attestations_bulk,
            "github.delete_user_attestations_bulk": self._delete_user_attestations_bulk,
            "github.delete_user_attestations_by_digest": self._delete_user_attestations_by_digest,
            "github.delete_user_attestation": self._delete_user_attestation,
            "github.list_user_attestations": self._list_user_attestations,
            "github.list_user_ssh_signing_keys": self._list_user_ssh_signing_keys,
            # Meta: licenses, gitignore, emojis, markdown, rate limit
            "github.get_api_root": self._get_api_root,
            "github.list_codes_of_conduct": self._list_codes_of_conduct,
            "github.get_code_of_conduct": self._get_code_of_conduct,
            "github.list_emojis": self._list_emojis,
            "github.list_gitignore_templates": self._list_gitignore_templates,
            "github.get_gitignore_template": self._get_gitignore_template,
            "github.list_licenses": self._list_licenses,
            "github.get_license": self._get_license,
            "github.render_markdown": self._render_markdown,
            "github.get_meta": self._get_meta,
            "github.get_rate_limit": self._get_rate_limit,
            "github.get_repo_license": self._get_repo_license,
            "github.list_api_versions": self._list_api_versions,
            "github.get_zen": self._get_zen,
            "github.mark_pull_ready_for_review": self._mark_pull_ready_for_review,
            "github.convert_pull_to_draft": self._convert_pull_to_draft,
            "github.enable_pull_auto_merge": self._enable_pull_auto_merge,
            "github.disable_pull_auto_merge": self._disable_pull_auto_merge,
            "github.enqueue_pull": self._enqueue_pull,
            "github.dequeue_pull": self._dequeue_pull,
            "github.get_merge_queue": self._get_merge_queue,
            "github.list_pull_review_threads": self._list_pull_review_threads,
            "github.resolve_review_thread": self._resolve_review_thread,
            "github.unresolve_review_thread": self._unresolve_review_thread,
            "github.mark_pull_file_viewed": self._mark_pull_file_viewed,
            "github.unmark_pull_file_viewed": self._unmark_pull_file_viewed,
            "github.revert_pull": self._revert_pull,
            "github.list_pull_closing_issues": self._list_pull_closing_issues,
            "github.transfer_issue": self._transfer_issue,
            "github.delete_issue": self._delete_issue,
            "github.pin_issue": self._pin_issue,
            "github.unpin_issue": self._unpin_issue,
            "github.list_pinned_issues": self._list_pinned_issues,
            "github.list_issue_linked_branches": self._list_issue_linked_branches,
            "github.create_issue_linked_branch": self._create_issue_linked_branch,
            "github.delete_issue_linked_branch": self._delete_issue_linked_branch,
            "github.mark_issue_duplicate": self._mark_issue_duplicate,
            "github.unmark_issue_duplicate": self._unmark_issue_duplicate,
            "github.set_issue_subscription": self._set_issue_subscription,
            "github.list_issue_templates": self._list_issue_templates,
            "github.list_pull_templates": self._list_pull_templates,
            "github.minimize_comment": self._minimize_comment,
            "github.unminimize_comment": self._unminimize_comment,
            "github.list_discussion_categories": self._list_discussion_categories,
            "github.list_discussions": self._list_discussions,
            "github.get_discussion": self._get_discussion,
            "github.create_discussion": self._create_discussion,
            "github.update_discussion": self._update_discussion,
            "github.delete_discussion": self._delete_discussion,
            "github.close_discussion": self._close_discussion,
            "github.reopen_discussion": self._reopen_discussion,
            "github.lock_discussion": self._lock_discussion,
            "github.unlock_discussion": self._unlock_discussion,
            "github.list_discussion_comments": self._list_discussion_comments,
            "github.list_discussion_comment_replies": self._list_discussion_comment_replies,
            "github.add_discussion_comment": self._add_discussion_comment,
            "github.update_discussion_comment": self._update_discussion_comment,
            "github.delete_discussion_comment": self._delete_discussion_comment,
            "github.mark_discussion_answer": self._mark_discussion_answer,
            "github.unmark_discussion_answer": self._unmark_discussion_answer,
            "github.upvote_discussion": self._upvote_discussion,
            "github.remove_discussion_upvote": self._remove_discussion_upvote,
            "github.upvote_discussion_comment": self._upvote_discussion_comment,
            "github.remove_discussion_comment_upvote": self._remove_discussion_comment_upvote,
            "github.add_discussion_reaction": self._add_discussion_reaction,
            "github.remove_discussion_reaction": self._remove_discussion_reaction,
            "github.add_discussion_comment_reaction": self._add_discussion_comment_reaction,
            "github.remove_discussion_comment_reaction": self._remove_discussion_comment_reaction,
            "github.vote_discussion_poll": self._vote_discussion_poll,
            "github.minimize_discussion_comment": self._minimize_discussion_comment,
            "github.unminimize_discussion_comment": self._unminimize_discussion_comment,
            "github.set_discussion_subscription": self._set_discussion_subscription,
            "github.create_project": self._create_project,
            "github.update_project": self._update_project,
            "github.delete_project": self._delete_project,
            "github.copy_project": self._copy_project,
            "github.mark_project_template": self._mark_project_template,
            "github.unmark_project_template": self._unmark_project_template,
            "github.link_project_repo": self._link_project_repo,
            "github.unlink_project_repo": self._unlink_project_repo,
            "github.link_project_team": self._link_project_team,
            "github.unlink_project_team": self._unlink_project_team,
            "github.update_project_field": self._update_project_field,
            "github.delete_project_field": self._delete_project_field,
            "github.list_project_status_updates": self._list_project_status_updates,
            "github.create_project_status_update": self._create_project_status_update,
            "github.update_project_status_update": self._update_project_status_update,
            "github.delete_project_status_update": self._delete_project_status_update,
            "github.list_project_workflows": self._list_project_workflows,
            "github.delete_project_workflow": self._delete_project_workflow,
            "github.convert_project_draft_item": self._convert_project_draft_item,
            "github.update_project_draft_issue": self._update_project_draft_issue,
            "github.move_project_item": self._move_project_item,
            "github.archive_project_item": self._archive_project_item,
            "github.unarchive_project_item": self._unarchive_project_item,
            "github.clear_project_item_field": self._clear_project_item_field,
            "github.update_project_collaborators": self._update_project_collaborators,
            "github.get_user_status": self._get_user_status,
            "github.set_my_status": self._set_my_status,
            "github.clear_my_status": self._clear_my_status,
            "github.follow_org": self._follow_org,
            "github.unfollow_org": self._unfollow_org,
            "github.get_contributions": self._get_contributions,
            "github.list_pinned_items": self._list_pinned_items,
            "github.list_star_lists": self._list_star_lists,
            "github.list_star_list_items": self._list_star_list_items,
            "github.create_star_list": self._create_star_list,
            "github.update_star_list": self._update_star_list,
            "github.delete_star_list": self._delete_star_list,
            "github.set_repo_star_lists": self._set_repo_star_lists,
            "github.list_my_sponsorships": self._list_my_sponsorships,
            "github.list_my_sponsorships_as_maintainer": self._list_my_sponsorships_as_maintainer,
            "github.list_sponsors": self._list_sponsors,
            "github.get_sponsors_listing": self._get_sponsors_listing,
            "github.cancel_sponsorship": self._cancel_sponsorship,
            "github.update_sponsorship_preferences": self._update_sponsorship_preferences,
            "github.create_sponsors_tier": self._create_sponsors_tier,
            "github.publish_sponsors_tier": self._publish_sponsors_tier,
            "github.retire_sponsors_tier": self._retire_sponsors_tier,
            "github.create_sponsors_listing": self._create_sponsors_listing,
            "github.set_patreon_sponsorability": self._set_patreon_sponsorability,
            "github.create_commit_on_branch": self._create_commit_on_branch,
            "github.pin_environment": self._pin_environment,
            "github.reorder_environment": self._reorder_environment,
            "github.list_funding_links": self._list_funding_links,
            "github.get_team_review_assignment": self._get_team_review_assignment,
            "github.update_team_review_assignment": self._update_team_review_assignment,
            "github.list_branch_protection_rules": self._list_branch_protection_rules,
            "github.create_branch_protection_rule": self._create_branch_protection_rule,
            "github.update_branch_protection_rule": self._update_branch_protection_rule,
            "github.delete_branch_protection_rule": self._delete_branch_protection_rule,
            "github.update_refs": self._update_refs,
            "github.get_blame": self._get_blame,
            "github.list_sponsorable_accounts": self._list_sponsorable_accounts,
            "github.list_marketplace_categories": self._list_marketplace_categories,
            "github.list_marketplace_listings": self._list_marketplace_listings,
            "github.get_marketplace_listing": self._get_marketplace_listing,
            "github.get_topic": self._get_topic,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # --- HTTP ---------------------------------------------------------------

    def _headers(self, credentials: dict, extra: Optional[dict] = None) -> dict:
        if not credentials.get("access_token"):
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        return {
            "Authorization": f"Bearer {credentials['access_token']}",
            "Accept": DEFAULT_ACCEPT,
            "X-GitHub-Api-Version": API_VERSION,
            **(extra or {}),
        }

    def _request(self, method: str, path: str, credentials: dict, **kwargs) -> dict:
        headers = self._headers(credentials, kwargs.pop("headers", None))
        resp = self.http.request(method, path, headers=headers, **kwargs)
        if not resp.content or resp.status_code == 204:
            return {}
        return resp.json()

    def _download_url(self, path: str, credentials: dict) -> str:
        """GET an endpoint that answers 302 and return its signed Location URL."""
        resp = self.http.request(
            "GET",
            path,
            headers=self._headers(credentials),
            allow_redirects=False,
            extra_ok_statuses=[302],
        )
        location = resp.headers.get("Location") or ""
        if resp.status_code != 302 or not location.startswith("https://"):
            raise ExecutionError(UPSTREAM_ERROR, "GitHub did not return a download URL")
        return location

    def _check(self, path: str, credentials: dict) -> bool:
        """GET a GitHub yes/no endpoint: 204 means yes, 404 means no."""
        resp = self.http.request(
            "GET", path, headers=self._headers(credentials), extra_ok_statuses=[404]
        )
        return resp.status_code == 204

    # --- Repos --------------------------------------------------------------

    def _list_repos(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("type"):
            query["type"] = params["type"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        if params.get("direction"):
            query["direction"] = params["direction"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])

        path = "/user/repos"
        if params.get("org"):
            path = f"/orgs/{_seg(params['org'])}/repos"
        elif params.get("username"):
            path = f"/users/{_seg(params['username'])}/repos"

        data = self._request("GET", path, credentials, params=query)
        return {"repos": [_repo_summary(r) for r in (data or [])]}

    def _get_repo(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        data = self._request("GET", f"/repos/{_seg(owner)}/{_seg(repo)}", credentials)
        return {"repo": _repo_summary(data)}

    def _list_branches(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/branches",
            credentials,
            params=query,
        )
        return {
            "branches": [
                {
                    "name": b.get("name"),
                    "sha": b.get("commit", {}).get("sha"),
                    "protected": b.get("protected", False),
                }
                for b in (data or [])
            ]
        }

    def _get_file_contents(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        path = params.get("path")
        if not path:
            raise ExecutionError(BAD_REQUEST, "path is required")
        query = {}
        if params.get("ref"):
            query["ref"] = params["ref"]
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/contents/{_multi_seg(path)}",
            credentials,
            params=query,
        )
        if isinstance(data, list):
            # Directory listing.
            return {
                "type": "directory",
                "entries": [
                    {
                        "name": e.get("name"),
                        "path": e.get("path"),
                        "type": e.get("type"),
                        "size": e.get("size"),
                        "sha": e.get("sha"),
                    }
                    for e in data
                ],
            }
        return {
            "type": data.get("type"),
            "name": data.get("name"),
            "path": data.get("path"),
            "size": data.get("size"),
            "encoding": data.get("encoding"),
            "content": data.get("content"),
            "sha": data.get("sha"),
            "html_url": data.get("html_url"),
        }

    # --- Pull requests ------------------------------------------------------

    def _list_pulls(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        query = {}
        if params.get("state"):
            query["state"] = params["state"]
        if params.get("base"):
            query["base"] = params["base"]
        if params.get("head"):
            query["head"] = params["head"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET", f"/repos/{_seg(owner)}/{_seg(repo)}/pulls", credentials, params=query
        )
        return {"pulls": [_pull_summary(p) for p in (data or [])]}

    def _get_pull(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/pulls/{_seg(number)}",
            credentials,
        )
        return {"pull": _pull_summary(data, include_body=True)}

    def _create_pull_comment(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        body = params.get("body")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        if not body:
            raise ExecutionError(BAD_REQUEST, "body is required")
        data = self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/issues/{_seg(number)}/comments",
            credentials,
            json={"body": body},
        )
        return {"comment": _comment_summary(data)}

    # --- Issues -------------------------------------------------------------

    def _list_issues(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        query = {}
        if params.get("state"):
            query["state"] = params["state"]
        if params.get("labels"):
            labels = params["labels"]
            if isinstance(labels, list):
                labels = ",".join(labels)
            query["labels"] = labels
        if params.get("assignee"):
            query["assignee"] = params["assignee"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/issues",
            credentials,
            params=query,
        )
        # The API returns PRs intermixed; filter to actual issues.
        return {
            "issues": [
                _issue_summary(i) for i in (data or []) if "pull_request" not in i
            ]
        }

    def _get_issue(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/issues/{_seg(number)}",
            credentials,
        )
        return {"issue": _issue_summary(data, include_body=True)}

    def _create_issue(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        title = params.get("title")
        if not title:
            raise ExecutionError(BAD_REQUEST, "title is required")
        body = {"title": title}
        if params.get("body"):
            body["body"] = params["body"]
        if params.get("labels"):
            body["labels"] = params["labels"]
        if params.get("assignees"):
            body["assignees"] = params["assignees"]
        data = self._request(
            "POST", f"/repos/{_seg(owner)}/{_seg(repo)}/issues", credentials, json=body
        )
        return {"issue": _issue_summary(data, include_body=True)}

    def _create_issue_comment(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        body = params.get("body")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        if not body:
            raise ExecutionError(BAD_REQUEST, "body is required")
        data = self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/issues/{_seg(number)}/comments",
            credentials,
            json={"body": body},
        )
        return {"comment": _comment_summary(data)}

    # --- User ---------------------------------------------------------------

    def _get_authenticated_user(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user", credentials)
        return {
            "user": {
                "login": data.get("login"),
                "id": data.get("id"),
                "name": data.get("name"),
                "email": data.get("email"),
                "type": data.get("type"),
                "html_url": data.get("html_url"),
            }
        }

    # --- Commits ------------------------------------------------------------

    def _list_commits(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        query = _pick(params, "sha", "path", "author", "since", "until")
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/commits",
            credentials,
            params=query,
        )
        return {"commits": [_commit_summary(c) for c in (data or [])]}

    def _get_commit(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        ref = params.get("ref")
        if not ref:
            raise ExecutionError(BAD_REQUEST, "ref is required")
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/commits/{_multi_seg(ref)}",
            credentials,
        )
        return {"commit": _commit_summary(data, include_files=True)}

    # --- Releases -----------------------------------------------------------

    def _list_releases(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/releases",
            credentials,
            params=query,
        )
        return {"releases": [_release_summary(r) for r in (data or [])]}

    def _get_release(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        release_id = params.get("release_id")
        if not release_id:
            raise ExecutionError(BAD_REQUEST, "release_id is required")
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/releases/{_seg(release_id)}",
            credentials,
        )
        return {"release": _release_summary(data, include_body=True)}

    def _create_release(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        tag_name = params.get("tag_name")
        if not tag_name:
            raise ExecutionError(BAD_REQUEST, "tag_name is required")
        body = {"tag_name": tag_name}
        for k in ("target_commitish", "name", "body"):
            if params.get(k):
                body[k] = params[k]
        for k in ("draft", "prerelease"):
            if k in params:
                body[k] = bool(params[k])
        data = self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/releases",
            credentials,
            json=body,
        )
        return {"release": _release_summary(data, include_body=True)}

    # --- Workflows ----------------------------------------------------------

    def _list_workflows(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/actions/workflows",
            credentials,
            params=query,
        )
        return {
            "total_count": data.get("total_count"),
            "workflows": [
                {
                    "id": w.get("id"),
                    "name": w.get("name"),
                    "path": w.get("path"),
                    "state": w.get("state"),
                    "html_url": w.get("html_url"),
                }
                for w in (data.get("workflows") or [])
            ],
        }

    def _list_workflow_runs(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        query = _pick(params, "branch", "event", "status")
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        workflow_id = params.get("workflow_id")
        if workflow_id:
            path = f"/repos/{_seg(owner)}/{_seg(repo)}/actions/workflows/{_seg(workflow_id)}/runs"
        else:
            path = f"/repos/{_seg(owner)}/{_seg(repo)}/actions/runs"
        data = self._request("GET", path, credentials, params=query)
        return {
            "total_count": data.get("total_count"),
            "workflow_runs": [
                _workflow_run_summary(r) for r in (data.get("workflow_runs") or [])
            ],
        }

    def _get_workflow_run(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        run_id = params.get("run_id")
        if not run_id:
            raise ExecutionError(BAD_REQUEST, "run_id is required")
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/actions/runs/{_seg(run_id)}",
            credentials,
        )
        return {"workflow_run": _workflow_run_summary(data)}

    def _list_workflow_run_jobs(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        run_id = params.get("run_id")
        if not run_id:
            raise ExecutionError(BAD_REQUEST, "run_id is required")
        query = _pick(params, "filter")
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/actions/runs/{_seg(run_id)}/jobs",
            credentials,
            params=query,
        )
        return {
            "total_count": data.get("total_count"),
            "jobs": [
                {
                    "id": j.get("id"),
                    "name": j.get("name"),
                    "status": j.get("status"),
                    "conclusion": j.get("conclusion"),
                    "started_at": j.get("started_at"),
                    "completed_at": j.get("completed_at"),
                    "html_url": j.get("html_url"),
                }
                for j in (data.get("jobs") or [])
            ],
        }

    def _rerun_workflow_run(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        run_id = params.get("run_id")
        if not run_id:
            raise ExecutionError(BAD_REQUEST, "run_id is required")
        body = {}
        if "enable_debug_logging" in params:
            body["enable_debug_logging"] = bool(params["enable_debug_logging"])
        # 409 means already terminal/rerunning — treat as success-equivalent
        # per spec.
        self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/actions/runs/{_seg(run_id)}/rerun",
            credentials,
            json=body or None,
            extra_ok_statuses=[409],
        )
        return {"rerun": True, "run_id": run_id}

    def _rerun_failed_jobs(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        run_id = params.get("run_id")
        if not run_id:
            raise ExecutionError(BAD_REQUEST, "run_id is required")
        self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/actions/runs/{_seg(run_id)}/rerun-failed-jobs",
            credentials,
            extra_ok_statuses=[409],
        )
        return {"rerun_failed_jobs": True, "run_id": run_id}

    def _cancel_workflow_run(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        run_id = params.get("run_id")
        if not run_id:
            raise ExecutionError(BAD_REQUEST, "run_id is required")
        self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/actions/runs/{_seg(run_id)}/cancel",
            credentials,
            extra_ok_statuses=[409],
        )
        return {"cancelled": True, "run_id": run_id}

    def _dispatch_workflow(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        workflow_id = params.get("workflow_id")
        ref = params.get("ref")
        if not workflow_id:
            raise ExecutionError(BAD_REQUEST, "workflow_id is required")
        if not ref:
            raise ExecutionError(BAD_REQUEST, "ref is required")
        body = {"ref": ref}
        if params.get("inputs"):
            body["inputs"] = params["inputs"]
        self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/actions/workflows/{_seg(workflow_id)}/dispatches",
            credentials,
            json=body,
        )
        return {"dispatched": True, "workflow_id": workflow_id, "ref": ref}

    # --- Deployments --------------------------------------------------------

    def _list_deployments(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        query = _pick(params, "sha", "ref", "environment")
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/deployments",
            credentials,
            params=query,
        )
        return {
            "deployments": [
                {
                    "id": d.get("id"),
                    "sha": d.get("sha"),
                    "ref": d.get("ref"),
                    "task": d.get("task"),
                    "environment": d.get("environment"),
                    "description": d.get("description"),
                    "created_at": d.get("created_at"),
                    "updated_at": d.get("updated_at"),
                }
                for d in (data or [])
            ],
        }

    def _create_deployment(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        ref = params.get("ref")
        if not ref:
            raise ExecutionError(BAD_REQUEST, "ref is required")
        body = {"ref": ref}
        for k in ("environment", "payload", "description"):
            if params.get(k) is not None:
                body[k] = params[k]
        if "auto_merge" in params:
            body["auto_merge"] = bool(params["auto_merge"])
        if params.get("required_contexts") is not None:
            body["required_contexts"] = params["required_contexts"]
        data = self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/deployments",
            credentials,
            json=body,
        )
        return {
            "deployment": {
                "id": data.get("id"),
                "sha": data.get("sha"),
                "ref": data.get("ref"),
                "environment": data.get("environment"),
            },
        }

    def _create_deployment_status(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        deployment_id = params.get("deployment_id")
        state = params.get("state")
        if not deployment_id:
            raise ExecutionError(BAD_REQUEST, "deployment_id is required")
        if not state:
            raise ExecutionError(BAD_REQUEST, "state is required")
        body = {"state": state}
        for k in ("environment_url", "log_url", "description"):
            if params.get(k):
                body[k] = params[k]
        data = self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/deployments/{_seg(deployment_id)}/statuses",
            credentials,
            json=body,
        )
        return {
            "status": {
                "id": data.get("id"),
                "state": data.get("state"),
                "environment": data.get("environment"),
                "created_at": data.get("created_at"),
            }
        }

    # --- PR review comments / reviews ---------------------------------------

    def _list_review_comments(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/repos/{_seg(owner)}/{_seg(repo)}/pulls/{_seg(number)}/comments",
            credentials,
            params=query,
        )
        return {
            "comments": [_review_comment_summary(c) for c in (data or [])],
        }

    def _create_review_comment(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        body = params.get("body")
        commit_id = params.get("commit_id")
        path = params.get("path")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        for k in ("body", "commit_id", "path"):
            if not params.get(k):
                raise ExecutionError(BAD_REQUEST, f"{k} is required")
        payload = {"body": body, "commit_id": commit_id, "path": path}
        for k in ("line", "side", "start_line", "start_side"):
            if params.get(k) is not None:
                payload[k] = params[k]
        data = self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/pulls/{_seg(number)}/comments",
            credentials,
            json=payload,
        )
        return {"comment": _review_comment_summary(data)}

    def _create_review(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        payload = {}
        for k in ("body", "event"):
            if params.get(k):
                payload[k] = params[k]
        if params.get("comments") is not None:
            payload["comments"] = params["comments"]
        data = self._request(
            "POST",
            f"/repos/{_seg(owner)}/{_seg(repo)}/pulls/{_seg(number)}/reviews",
            credentials,
            json=payload,
        )
        return {
            "review": {
                "id": data.get("id"),
                "state": data.get("state"),
                "user": (data.get("user") or {}).get("login"),
                "body": data.get("body"),
                "html_url": data.get("html_url"),
                "submitted_at": data.get("submitted_at"),
            }
        }

    def _merge_pull(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        body = {}
        for k in ("commit_title", "commit_message", "sha", "merge_method"):
            if params.get(k):
                body[k] = params[k]
        data = self._request(
            "PUT",
            f"/repos/{_seg(owner)}/{_seg(repo)}/pulls/{_seg(number)}/merge",
            credentials,
            json=body or None,
        )
        return {
            "merge": {
                "sha": data.get("sha"),
                "merged": data.get("merged"),
                "message": data.get("message"),
            }
        }

    def _update_pull(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        number = params.get("number")
        if not number:
            raise ExecutionError(BAD_REQUEST, "number is required")
        body = {}
        for k in ("title", "body", "state", "base"):
            if params.get(k):
                body[k] = params[k]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"/repos/{_seg(owner)}/{_seg(repo)}/pulls/{_seg(number)}",
            credentials,
            json=body,
        )
        return {"pull": _pull_summary(data, include_body=True)}

    # --- Search -------------------------------------------------------------

    def _search_issues(self, params: dict, credentials: dict) -> dict:
        return self._search("/search/issues", params, credentials, key="issues")

    def _search_code(self, params: dict, credentials: dict) -> dict:
        return self._search("/search/code", params, credentials, key="code")

    def _search_repositories(self, params: dict, credentials: dict) -> dict:
        return self._search(
            "/search/repositories", params, credentials, key="repositories"
        )

    def _search(
        self,
        path: str,
        params: dict,
        credentials: dict,
        key: str,
        extra: Optional[dict] = None,
    ) -> dict:
        q = params.get("q")
        if not q:
            raise ExecutionError(BAD_REQUEST, "q is required")
        query = {"q": q, **(extra or {})}
        for k in ("sort", "order"):
            if params.get(k):
                query[k] = params[k]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request("GET", path, credentials, params=query)
        return {
            "total_count": data.get("total_count"),
            "incomplete_results": data.get("incomplete_results"),
            key: data.get("items", []),
        }

    # --- Gists --------------------------------------------------------------

    def _list_gists(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        if params.get("since"):
            query["since"] = params["since"]
        data = self._request("GET", "/gists", credentials, params=query)
        return {"gists": [_gist_summary(g) for g in (data or [])]}

    def _get_gist(self, params: dict, credentials: dict) -> dict:
        gist_id = params.get("gist_id")
        if not gist_id:
            raise ExecutionError(BAD_REQUEST, "gist_id is required")
        data = self._request("GET", f"/gists/{_seg(gist_id)}", credentials)
        return {"gist": _gist_summary(data, include_files=True)}

    def _create_gist(self, params: dict, credentials: dict) -> dict:
        files = params.get("files")
        if not files:
            raise ExecutionError(BAD_REQUEST, "files is required")
        body = {"files": files}
        if params.get("description") is not None:
            body["description"] = params["description"]
        if "public" in params:
            body["public"] = bool(params["public"])
        data = self._request("POST", "/gists", credentials, json=body)
        return {"gist": _gist_summary(data, include_files=True)}

    def _update_gist(self, params: dict, credentials: dict) -> dict:
        gist_id = params.get("gist_id")
        if not gist_id:
            raise ExecutionError(BAD_REQUEST, "gist_id is required")
        body = {}
        if params.get("files") is not None:
            body["files"] = params["files"]
        if params.get("description") is not None:
            body["description"] = params["description"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", f"/gists/{_seg(gist_id)}", credentials, json=body)
        return {"gist": _gist_summary(data, include_files=True)}

    def _delete_gist(self, params: dict, credentials: dict) -> dict:
        gist_id = params.get("gist_id")
        if not gist_id:
            raise ExecutionError(BAD_REQUEST, "gist_id is required")
        self._request("DELETE", f"/gists/{_seg(gist_id)}", credentials)
        return {"deleted": True, "gist_id": gist_id}

    # --- Contents write -----------------------------------------------------

    def _create_or_update_file(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        for k in ("path", "message", "content"):
            if not params.get(k):
                raise ExecutionError(BAD_REQUEST, f"{k} is required")
        body = {"message": params["message"], "content": params["content"]}
        for k in ("sha", "branch"):
            if params.get(k):
                body[k] = params[k]
        if params.get("committer"):
            body["committer"] = params["committer"]
        path = params["path"].lstrip("/")
        data = self._request(
            "PUT",
            f"/repos/{_seg(owner)}/{_seg(repo)}/contents/{_multi_seg(path)}",
            credentials,
            json=body,
        )
        content = data.get("content") or {}
        commit = data.get("commit") or {}
        return {
            "content": {
                "name": content.get("name"),
                "path": content.get("path"),
                "sha": content.get("sha"),
                "size": content.get("size"),
                "html_url": content.get("html_url"),
            },
            "commit": {
                "sha": commit.get("sha"),
                "html_url": commit.get("html_url"),
                "message": commit.get("message"),
            },
        }

    def _delete_file(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        for k in ("path", "message", "sha"):
            if not params.get(k):
                raise ExecutionError(BAD_REQUEST, f"{k} is required")
        body = {"message": params["message"], "sha": params["sha"]}
        if params.get("branch"):
            body["branch"] = params["branch"]
        if params.get("committer"):
            body["committer"] = params["committer"]
        path = params["path"].lstrip("/")
        data = self._request(
            "DELETE",
            f"/repos/{_seg(owner)}/{_seg(repo)}/contents/{_multi_seg(path)}",
            credentials,
            json=body,
        )
        commit = (data or {}).get("commit") or {}
        return {
            "deleted": True,
            "commit": {
                "sha": commit.get("sha"),
                "html_url": commit.get("html_url"),
                "message": commit.get("message"),
            },
        }

    # --- Issues: update, comments, events, assignees -------------------------

    def _update_issue(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        body = _pick(
            params, "title", "body", "state", "state_reason", "labels", "assignees"
        )
        if "milestone" in params:
            body["milestone"] = params["milestone"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"{base}/issues/{_seg(params['number'])}",
            credentials,
            json=body,
        )
        return {"issue": _issue_summary(data, include_body=True)}

    def _list_user_issues(self, params: dict, credentials: dict) -> dict:
        query = _paging(
            params, "filter", "state", "labels", "sort", "direction", "since"
        )
        data = self._request("GET", "/issues", credentials, params=query)
        return {"issues": [_issue_summary(i) for i in (data or [])]}

    def _list_org_issues(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        query = _paging(
            params, "filter", "state", "labels", "sort", "direction", "since"
        )
        data = self._request(
            "GET", f"/orgs/{_seg(params['org'])}/issues", credentials, params=query
        )
        return {"issues": [_issue_summary(i) for i in (data or [])]}

    def _list_issue_comments(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['number'])}/comments",
            credentials,
            params=_paging(params, "since"),
        )
        return {"comments": [_comment_summary(c) for c in (data or [])]}

    def _list_repo_issue_comments(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/issues/comments",
            credentials,
            params=_paging(params, "sort", "direction", "since"),
        )
        return {"comments": [_comment_summary(c) for c in (data or [])]}

    def _get_issue_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id")
        data = self._request(
            "GET",
            f"{base}/issues/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"comment": _comment_summary(data)}

    def _update_issue_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id", "body")
        data = self._request(
            "PATCH",
            f"{base}/issues/comments/{_seg(params['comment_id'])}",
            credentials,
            json={"body": params["body"]},
        )
        return {"comment": _comment_summary(data)}

    def _delete_issue_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id")
        self._request(
            "DELETE",
            f"{base}/issues/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"deleted": True, "comment_id": params["comment_id"]}

    def _list_issue_events(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['number'])}/events",
            credentials,
            params=_paging(params),
        )
        return {"events": [_issue_event_summary(e) for e in (data or [])]}

    def _list_repo_issue_events(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/issues/events", credentials, params=_paging(params)
        )
        return {"events": [_issue_event_summary(e) for e in (data or [])]}

    def _get_issue_event(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "event_id")
        data = self._request(
            "GET", f"{base}/issues/events/{_seg(params['event_id'])}", credentials
        )
        return {"event": _issue_event_summary(data)}

    def _list_issue_timeline(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['number'])}/timeline",
            credentials,
            params=_paging(params),
        )
        return {"timeline": [_timeline_item_summary(e) for e in (data or [])]}

    def _lock_issue(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        self._request(
            "PUT",
            f"{base}/issues/{_seg(params['number'])}/lock",
            credentials,
            json=_pick(params, "lock_reason") or None,
        )
        return {"locked": True, "number": params["number"]}

    def _unlock_issue(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        self._request(
            "DELETE", f"{base}/issues/{_seg(params['number'])}/lock", credentials
        )
        return {"locked": False, "number": params["number"]}

    def _list_assignees(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/assignees", credentials, params=_paging(params)
        )
        return {"assignees": [_user_summary(u) for u in (data or [])]}

    def _check_assignee(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "assignee")
        ok = self._check(f"{base}/assignees/{_seg(params['assignee'])}", credentials)
        return {"assignee": params["assignee"], "assignable": ok}

    def _add_assignees(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "assignees")
        data = self._request(
            "POST",
            f"{base}/issues/{_seg(params['number'])}/assignees",
            credentials,
            json={"assignees": params["assignees"]},
        )
        return {"issue": _issue_summary(data)}

    def _remove_assignees(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "assignees")
        data = self._request(
            "DELETE",
            f"{base}/issues/{_seg(params['number'])}/assignees",
            credentials,
            json={"assignees": params["assignees"]},
        )
        return {"issue": _issue_summary(data)}

    # --- Labels -------------------------------------------------------------

    def _list_issue_labels(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['number'])}/labels",
            credentials,
            params=_paging(params),
        )
        return {"labels": [_label_summary(lb) for lb in (data or [])]}

    def _add_issue_labels(self, params: dict, credentials: dict) -> dict:
        return self._write_issue_labels("POST", params, credentials)

    def _set_issue_labels(self, params: dict, credentials: dict) -> dict:
        return self._write_issue_labels("PUT", params, credentials)

    def _write_issue_labels(self, method: str, params: dict, credentials: dict):
        base = _repo_base(params)
        _need(params, "number", "labels")
        data = self._request(
            method,
            f"{base}/issues/{_seg(params['number'])}/labels",
            credentials,
            json={"labels": params["labels"]},
        )
        return {"labels": [_label_summary(lb) for lb in (data or [])]}

    def _remove_issue_label(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "name")
        data = self._request(
            "DELETE",
            f"{base}/issues/{_seg(params['number'])}/labels/{_seg(params['name'])}",
            credentials,
        )
        return {"labels": [_label_summary(lb) for lb in (data or [])]}

    def _remove_all_issue_labels(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        self._request(
            "DELETE", f"{base}/issues/{_seg(params['number'])}/labels", credentials
        )
        return {"labels": []}

    def _list_labels(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/labels", credentials, params=_paging(params)
        )
        return {"labels": [_label_summary(lb) for lb in (data or [])]}

    def _get_label(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        data = self._request(
            "GET", f"{base}/labels/{_seg(params['name'])}", credentials
        )
        return {"label": _label_summary(data)}

    def _create_label(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        data = self._request(
            "POST",
            f"{base}/labels",
            credentials,
            json=_pick(params, "name", "color", "description"),
        )
        return {"label": _label_summary(data)}

    def _update_label(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        body = _pick(params, "new_name", "color", "description")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH", f"{base}/labels/{_seg(params['name'])}", credentials, json=body
        )
        return {"label": _label_summary(data)}

    def _delete_label(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        self._request("DELETE", f"{base}/labels/{_seg(params['name'])}", credentials)
        return {"deleted": True, "name": params["name"]}

    # --- Milestones ---------------------------------------------------------

    def _list_milestones(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/milestones",
            credentials,
            params=_paging(params, "state", "sort", "direction"),
        )
        return {"milestones": [_milestone_summary(m) for m in (data or [])]}

    def _get_milestone(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "milestone_number")
        data = self._request(
            "GET",
            f"{base}/milestones/{_seg(params['milestone_number'])}",
            credentials,
        )
        return {"milestone": _milestone_summary(data)}

    def _create_milestone(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "title")
        data = self._request(
            "POST",
            f"{base}/milestones",
            credentials,
            json=_pick(params, "title", "state", "description", "due_on"),
        )
        return {"milestone": _milestone_summary(data)}

    def _update_milestone(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "milestone_number")
        body = _pick(params, "title", "state", "description", "due_on")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"{base}/milestones/{_seg(params['milestone_number'])}",
            credentials,
            json=body,
        )
        return {"milestone": _milestone_summary(data)}

    def _delete_milestone(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "milestone_number")
        self._request(
            "DELETE",
            f"{base}/milestones/{_seg(params['milestone_number'])}",
            credentials,
        )
        return {"deleted": True, "milestone_number": params["milestone_number"]}

    def _list_milestone_labels(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "milestone_number")
        data = self._request(
            "GET",
            f"{base}/milestones/{_seg(params['milestone_number'])}/labels",
            credentials,
            params=_paging(params),
        )
        return {"labels": [_label_summary(lb) for lb in (data or [])]}

    # --- Sub-issues and dependencies ----------------------------------------

    def _list_sub_issues(self, params: dict, credentials: dict) -> dict:
        return self._list_related_issues("sub_issues", params, credentials)

    def _list_issue_blocked_by(self, params: dict, credentials: dict) -> dict:
        return self._list_related_issues("dependencies/blocked_by", params, credentials)

    def _list_issue_blocking(self, params: dict, credentials: dict) -> dict:
        return self._list_related_issues("dependencies/blocking", params, credentials)

    def _list_related_issues(self, suffix: str, params: dict, credentials: dict):
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['number'])}/{suffix}",
            credentials,
            params=_paging(params),
        )
        return {"issues": [_issue_summary(i) for i in (data or [])]}

    def _get_parent_issue(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET", f"{base}/issues/{_seg(params['number'])}/parent", credentials
        )
        return {"issue": _issue_summary(data)}

    def _add_sub_issue(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "sub_issue_id")
        body = {"sub_issue_id": int(params["sub_issue_id"])}
        if "replace_parent" in params:
            body["replace_parent"] = bool(params["replace_parent"])
        data = self._request(
            "POST",
            f"{base}/issues/{_seg(params['number'])}/sub_issues",
            credentials,
            json=body,
        )
        return {"issue": _issue_summary(data)}

    def _remove_sub_issue(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "sub_issue_id")
        data = self._request(
            "DELETE",
            f"{base}/issues/{_seg(params['number'])}/sub_issue",
            credentials,
            json={"sub_issue_id": int(params["sub_issue_id"])},
        )
        return {"issue": _issue_summary(data)}

    def _reprioritize_sub_issue(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "sub_issue_id")
        if not params.get("after_id") and not params.get("before_id"):
            raise ExecutionError(BAD_REQUEST, "after_id or before_id is required")
        body = {"sub_issue_id": int(params["sub_issue_id"])}
        body.update(_pick(params, "after_id", "before_id"))
        data = self._request(
            "PATCH",
            f"{base}/issues/{_seg(params['number'])}/sub_issues/priority",
            credentials,
            json=body,
        )
        return {"issue": _issue_summary(data)}

    def _add_issue_blocked_by(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "issue_id")
        data = self._request(
            "POST",
            f"{base}/issues/{_seg(params['number'])}/dependencies/blocked_by",
            credentials,
            json={"issue_id": int(params["issue_id"])},
        )
        return {"issue": _issue_summary(data)}

    def _remove_issue_blocked_by(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "issue_id")
        number, issue_id = _seg(params["number"]), _seg(params["issue_id"])
        data = self._request(
            "DELETE",
            f"{base}/issues/{number}/dependencies/blocked_by/{issue_id}",
            credentials,
        )
        return {"issue": _issue_summary(data)}

    # --- Pulls: create, commits, files, branch ------------------------------

    def _create_pull(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "head", "base")
        if not params.get("title") and not params.get("issue"):
            raise ExecutionError(BAD_REQUEST, "title or issue is required")
        body = _pick(
            params,
            "title",
            "head",
            "base",
            "body",
            "draft",
            "maintainer_can_modify",
            "head_repo",
            "issue",
        )
        data = self._request("POST", f"{base}/pulls", credentials, json=body)
        return {"pull": _pull_summary(data, include_body=True)}

    def _list_pull_commits(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/pulls/{_seg(params['number'])}/commits",
            credentials,
            params=_paging(params),
        )
        return {"commits": [_commit_summary(c) for c in (data or [])]}

    def _list_pull_files(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/pulls/{_seg(params['number'])}/files",
            credentials,
            params=_paging(params),
        )
        return {"files": [_pull_file_summary(f) for f in (data or [])]}

    def _check_pull_merged(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        merged = self._check(
            f"{base}/pulls/{_seg(params['number'])}/merge", credentials
        )
        return {"number": params["number"], "merged": merged}

    def _update_pull_branch(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "PUT",
            f"{base}/pulls/{_seg(params['number'])}/update-branch",
            credentials,
            json=_pick(params, "expected_head_sha") or None,
        )
        return {"updated": True, "message": data.get("message")}

    # --- Pulls: reviews -----------------------------------------------------

    def _review_path(self, params: dict) -> str:
        base = _repo_base(params)
        _need(params, "number", "review_id")
        number, review_id = _seg(params["number"]), _seg(params["review_id"])
        return f"{base}/pulls/{number}/reviews/{review_id}"

    def _list_pull_reviews(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/pulls/{_seg(params['number'])}/reviews",
            credentials,
            params=_paging(params),
        )
        return {"reviews": [_review_summary(r) for r in (data or [])]}

    def _get_review(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._review_path(params), credentials)
        return {"review": _review_summary(data)}

    def _update_review(self, params: dict, credentials: dict) -> dict:
        path = self._review_path(params)
        _need(params, "body")
        data = self._request("PUT", path, credentials, json={"body": params["body"]})
        return {"review": _review_summary(data)}

    def _delete_pending_review(self, params: dict, credentials: dict) -> dict:
        data = self._request("DELETE", self._review_path(params), credentials)
        return {"review": _review_summary(data)}

    def _submit_review(self, params: dict, credentials: dict) -> dict:
        path = self._review_path(params)
        _need(params, "event")
        data = self._request(
            "POST",
            f"{path}/events",
            credentials,
            json=_pick(params, "event", "body"),
        )
        return {"review": _review_summary(data)}

    def _dismiss_review(self, params: dict, credentials: dict) -> dict:
        path = self._review_path(params)
        _need(params, "message")
        data = self._request(
            "PUT",
            f"{path}/dismissals",
            credentials,
            json={"message": params["message"], "event": "DISMISS"},
        )
        return {"review": _review_summary(data)}

    def _list_review_comments_for_review(self, params: dict, credentials: dict):
        path = self._review_path(params)
        data = self._request(
            "GET", f"{path}/comments", credentials, params=_paging(params)
        )
        return {"comments": [_review_comment_summary(c) for c in (data or [])]}

    # --- Pulls: review comments ---------------------------------------------

    def _list_repo_review_comments(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/pulls/comments",
            credentials,
            params=_paging(params, "sort", "direction", "since"),
        )
        return {"comments": [_review_comment_summary(c) for c in (data or [])]}

    def _get_review_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id")
        data = self._request(
            "GET", f"{base}/pulls/comments/{_seg(params['comment_id'])}", credentials
        )
        return {"comment": _review_comment_summary(data)}

    def _update_review_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id", "body")
        data = self._request(
            "PATCH",
            f"{base}/pulls/comments/{_seg(params['comment_id'])}",
            credentials,
            json={"body": params["body"]},
        )
        return {"comment": _review_comment_summary(data)}

    def _delete_review_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id")
        self._request(
            "DELETE",
            f"{base}/pulls/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"deleted": True, "comment_id": params["comment_id"]}

    def _reply_to_review_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number", "comment_id", "body")
        number, comment_id = _seg(params["number"]), _seg(params["comment_id"])
        data = self._request(
            "POST",
            f"{base}/pulls/{number}/comments/{comment_id}/replies",
            credentials,
            json={"body": params["body"]},
        )
        return {"comment": _review_comment_summary(data)}

    # --- Pulls: requested reviewers -----------------------------------------

    def _list_requested_reviewers(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "number")
        data = self._request(
            "GET",
            f"{base}/pulls/{_seg(params['number'])}/requested_reviewers",
            credentials,
        )
        return _requested_reviewers(data)

    def _request_reviewers(self, params: dict, credentials: dict) -> dict:
        return self._write_reviewers("POST", params, credentials)

    def _remove_requested_reviewers(self, params: dict, credentials: dict) -> dict:
        return self._write_reviewers("DELETE", params, credentials)

    def _write_reviewers(self, method: str, params: dict, credentials: dict):
        base = _repo_base(params)
        _need(params, "number")
        body = _pick(params, "reviewers", "team_reviewers")
        if not body:
            raise ExecutionError(BAD_REQUEST, "reviewers or team_reviewers is required")
        data = self._request(
            method,
            f"{base}/pulls/{_seg(params['number'])}/requested_reviewers",
            credentials,
            json=body,
        )
        if method == "DELETE":
            return {"pull": _pull_summary(data)}
        return {
            "pull": _pull_summary(data),
            **_requested_reviewers(data),
        }

    # --- Git data -----------------------------------------------------------

    def _create_git_blob(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "content")
        data = self._request(
            "POST",
            f"{base}/git/blobs",
            credentials,
            json=_pick(params, "content", "encoding"),
        )
        return {"blob": {"sha": data.get("sha"), "url": data.get("url")}}

    def _get_git_blob(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "file_sha")
        data = self._request(
            "GET", f"{base}/git/blobs/{_seg(params['file_sha'])}", credentials
        )
        return {
            "blob": {
                "sha": data.get("sha"),
                "size": data.get("size"),
                "encoding": data.get("encoding"),
                "content": data.get("content"),
            }
        }

    def _create_git_commit(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "message", "tree")
        body = _pick(
            params, "message", "tree", "parents", "author", "committer", "signature"
        )
        data = self._request("POST", f"{base}/git/commits", credentials, json=body)
        return {"commit": _git_commit_summary(data)}

    def _get_git_commit(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "commit_sha")
        data = self._request(
            "GET", f"{base}/git/commits/{_seg(params['commit_sha'])}", credentials
        )
        return {"commit": _git_commit_summary(data)}

    def _list_git_matching_refs(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref")
        data = self._request(
            "GET",
            f"{base}/git/matching-refs/{_multi_seg(params['ref'])}",
            credentials,
        )
        return {"refs": [_git_ref_summary(r) for r in (data or [])]}

    def _get_git_ref(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref")
        data = self._request(
            "GET", f"{base}/git/ref/{_multi_seg(params['ref'])}", credentials
        )
        return {"ref": _git_ref_summary(data)}

    def _create_git_ref(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref", "sha")
        if not str(params["ref"]).startswith("refs/"):
            raise ExecutionError(BAD_REQUEST, "ref must start with refs/")
        data = self._request(
            "POST",
            f"{base}/git/refs",
            credentials,
            json={"ref": params["ref"], "sha": params["sha"]},
        )
        return {"ref": _git_ref_summary(data)}

    def _update_git_ref(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref", "sha")
        body = {"sha": params["sha"]}
        if "force" in params:
            body["force"] = bool(params["force"])
        data = self._request(
            "PATCH",
            f"{base}/git/refs/{_multi_seg(params['ref'])}",
            credentials,
            json=body,
        )
        return {"ref": _git_ref_summary(data)}

    def _delete_git_ref(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref")
        self._request(
            "DELETE", f"{base}/git/refs/{_multi_seg(params['ref'])}", credentials
        )
        return {"deleted": True, "ref": params["ref"]}

    def _create_git_tag(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "tag", "message", "object", "type")
        body = _pick(params, "tag", "message", "object", "type", "tagger")
        data = self._request("POST", f"{base}/git/tags", credentials, json=body)
        return {"tag": _git_tag_summary(data)}

    def _get_git_tag(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "tag_sha")
        data = self._request(
            "GET", f"{base}/git/tags/{_seg(params['tag_sha'])}", credentials
        )
        return {"tag": _git_tag_summary(data)}

    def _create_git_tree(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "tree")
        data = self._request(
            "POST",
            f"{base}/git/trees",
            credentials,
            json=_pick(params, "tree", "base_tree"),
        )
        return {"tree": _git_tree_summary(data)}

    def _get_git_tree(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "tree_sha")
        query = {"recursive": "1"} if params.get("recursive") else {}
        data = self._request(
            "GET",
            f"{base}/git/trees/{_seg(params['tree_sha'])}",
            credentials,
            params=query,
        )
        return {"tree": _git_tree_summary(data)}

    # --- Checks (read) and commit statuses ----------------------------------

    def _list_check_runs_for_ref(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref")
        data = self._request(
            "GET",
            f"{base}/commits/{_multi_seg(params['ref'])}/check-runs",
            credentials,
            params=_paging(params, "check_name", "status", "filter", "app_id"),
        )
        return {
            "total_count": data.get("total_count"),
            "check_runs": [
                _check_run_summary(r) for r in (data.get("check_runs") or [])
            ],
        }

    def _get_check_run(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "check_run_id")
        data = self._request(
            "GET", f"{base}/check-runs/{_seg(params['check_run_id'])}", credentials
        )
        return {"check_run": _check_run_summary(data)}

    def _list_check_run_annotations(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "check_run_id")
        data = self._request(
            "GET",
            f"{base}/check-runs/{_seg(params['check_run_id'])}/annotations",
            credentials,
            params=_paging(params),
        )
        return {
            "annotations": [
                {
                    "path": a.get("path"),
                    "start_line": a.get("start_line"),
                    "end_line": a.get("end_line"),
                    "annotation_level": a.get("annotation_level"),
                    "title": a.get("title"),
                    "message": a.get("message"),
                }
                for a in (data or [])
            ]
        }

    def _list_check_suites_for_ref(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref")
        data = self._request(
            "GET",
            f"{base}/commits/{_multi_seg(params['ref'])}/check-suites",
            credentials,
            params=_paging(params, "app_id", "check_name"),
        )
        return {
            "total_count": data.get("total_count"),
            "check_suites": [
                _check_suite_summary(cs) for cs in (data.get("check_suites") or [])
            ],
        }

    def _get_check_suite(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "check_suite_id")
        data = self._request(
            "GET", f"{base}/check-suites/{_seg(params['check_suite_id'])}", credentials
        )
        return {"check_suite": _check_suite_summary(data)}

    def _list_check_runs_for_suite(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "check_suite_id")
        data = self._request(
            "GET",
            f"{base}/check-suites/{_seg(params['check_suite_id'])}/check-runs",
            credentials,
            params=_paging(params, "check_name", "status", "filter"),
        )
        return {
            "total_count": data.get("total_count"),
            "check_runs": [
                _check_run_summary(r) for r in (data.get("check_runs") or [])
            ],
        }

    def _set_check_suite_preferences(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "auto_trigger_checks")
        data = self._request(
            "PATCH",
            f"{base}/check-suites/preferences",
            credentials,
            json={"auto_trigger_checks": params["auto_trigger_checks"]},
        )
        return {
            "auto_trigger_checks": (data.get("preferences") or {}).get(
                "auto_trigger_checks"
            )
        }

    def _get_combined_status(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref")
        data = self._request(
            "GET",
            f"{base}/commits/{_multi_seg(params['ref'])}/status",
            credentials,
            params=_paging(params),
        )
        return {
            "state": data.get("state"),
            "sha": data.get("sha"),
            "total_count": data.get("total_count"),
            "statuses": [_status_summary(st) for st in (data.get("statuses") or [])],
        }

    def _list_commit_statuses(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref")
        data = self._request(
            "GET",
            f"{base}/commits/{_multi_seg(params['ref'])}/statuses",
            credentials,
            params=_paging(params),
        )
        return {"statuses": [_status_summary(st) for st in (data or [])]}

    def _create_commit_status(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "sha", "state")
        data = self._request(
            "POST",
            f"{base}/statuses/{_seg(params['sha'])}",
            credentials,
            json=_pick(params, "state", "target_url", "description", "context"),
        )
        return {"status": _status_summary(data)}

    # --- Commit comments ----------------------------------------------------

    def _list_commit_comments(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/comments", credentials, params=_paging(params)
        )
        return {"comments": [_commit_comment_summary(c) for c in (data or [])]}

    def _list_comments_for_commit(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "commit_sha")
        data = self._request(
            "GET",
            f"{base}/commits/{_seg(params['commit_sha'])}/comments",
            credentials,
            params=_paging(params),
        )
        return {"comments": [_commit_comment_summary(c) for c in (data or [])]}

    def _create_commit_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "commit_sha", "body")
        data = self._request(
            "POST",
            f"{base}/commits/{_seg(params['commit_sha'])}/comments",
            credentials,
            json=_pick(params, "body", "path", "line"),
        )
        return {"comment": _commit_comment_summary(data)}

    def _get_commit_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id")
        data = self._request(
            "GET", f"{base}/comments/{_seg(params['comment_id'])}", credentials
        )
        return {"comment": _commit_comment_summary(data)}

    def _update_commit_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id", "body")
        data = self._request(
            "PATCH",
            f"{base}/comments/{_seg(params['comment_id'])}",
            credentials,
            json={"body": params["body"]},
        )
        return {"comment": _commit_comment_summary(data)}

    def _delete_commit_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id")
        self._request(
            "DELETE", f"{base}/comments/{_seg(params['comment_id'])}", credentials
        )
        return {"deleted": True, "comment_id": params["comment_id"]}

    # --- Reactions ----------------------------------------------------------

    def _reaction_path(self, target: str, params: dict) -> str:
        base = _repo_base(params)
        key, prefix = _REACTION_TARGETS[target]
        _need(params, key)
        return f"{base}/{prefix}/{_seg(params[key])}/reactions"

    def _list_reactions(self, target: str, params: dict, credentials: dict) -> dict:
        path = self._reaction_path(target, params)
        data = self._request(
            "GET", path, credentials, params=_paging(params, "content")
        )
        return {"reactions": [_reaction_summary(r) for r in (data or [])]}

    def _create_reaction(self, target: str, params: dict, credentials: dict) -> dict:
        path = self._reaction_path(target, params)
        _need(params, "content")
        data = self._request(
            "POST", path, credentials, json={"content": params["content"]}
        )
        return {"reaction": _reaction_summary(data)}

    def _delete_reaction(self, target: str, params: dict, credentials: dict) -> dict:
        path = self._reaction_path(target, params)
        _need(params, "reaction_id")
        self._request("DELETE", f"{path}/{_seg(params['reaction_id'])}", credentials)
        return {"deleted": True, "reaction_id": params["reaction_id"]}

    # --- Search: commits, users, topics, labels -----------------------------

    def _search_commits(self, params: dict, credentials: dict) -> dict:
        return self._search("/search/commits", params, credentials, key="commits")

    def _search_users(self, params: dict, credentials: dict) -> dict:
        return self._search("/search/users", params, credentials, key="users")

    def _search_topics(self, params: dict, credentials: dict) -> dict:
        return self._search("/search/topics", params, credentials, key="topics")

    def _search_labels(self, params: dict, credentials: dict) -> dict:
        _need(params, "repository_id")
        return self._search(
            "/search/labels",
            params,
            credentials,
            key="labels",
            extra={"repository_id": int(params["repository_id"])},
        )

    # --- Gists: discovery, comments, forks, stars, revisions ----------------

    def _list_public_gists(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/gists/public", credentials, params=_paging(params, "since")
        )
        return {"gists": [_gist_summary(g) for g in (data or [])]}

    def _list_starred_gists(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/gists/starred", credentials, params=_paging(params, "since")
        )
        return {"gists": [_gist_summary(g) for g in (data or [])]}

    def _list_user_gists(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/gists",
            credentials,
            params=_paging(params, "since"),
        )
        return {"gists": [_gist_summary(g) for g in (data or [])]}

    def _get_gist_revision(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id", "sha")
        data = self._request(
            "GET",
            f"/gists/{_seg(params['gist_id'])}/{_seg(params['sha'])}",
            credentials,
        )
        return {"gist": _gist_summary(data, include_files=True)}

    def _list_gist_commits(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id")
        data = self._request(
            "GET",
            f"/gists/{_seg(params['gist_id'])}/commits",
            credentials,
            params=_paging(params),
        )
        return {
            "commits": [
                {
                    "version": c.get("version"),
                    "user": (c.get("user") or {}).get("login"),
                    "committed_at": c.get("committed_at"),
                    "additions": (c.get("change_status") or {}).get("additions"),
                    "deletions": (c.get("change_status") or {}).get("deletions"),
                }
                for c in (data or [])
            ]
        }

    def _list_gist_forks(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id")
        data = self._request(
            "GET",
            f"/gists/{_seg(params['gist_id'])}/forks",
            credentials,
            params=_paging(params),
        )
        return {"forks": [_gist_summary(g) for g in (data or [])]}

    def _fork_gist(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id")
        data = self._request(
            "POST", f"/gists/{_seg(params['gist_id'])}/forks", credentials
        )
        return {"gist": _gist_summary(data)}

    def _check_gist_starred(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id")
        starred = self._check(f"/gists/{_seg(params['gist_id'])}/star", credentials)
        return {"gist_id": params["gist_id"], "starred": starred}

    def _star_gist(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id")
        self._request("PUT", f"/gists/{_seg(params['gist_id'])}/star", credentials)
        return {"gist_id": params["gist_id"], "starred": True}

    def _unstar_gist(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id")
        self._request("DELETE", f"/gists/{_seg(params['gist_id'])}/star", credentials)
        return {"gist_id": params["gist_id"], "starred": False}

    def _list_gist_comments(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id")
        data = self._request(
            "GET",
            f"/gists/{_seg(params['gist_id'])}/comments",
            credentials,
            params=_paging(params),
        )
        return {"comments": [_comment_summary(c) for c in (data or [])]}

    def _get_gist_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id", "comment_id")
        gist_id, comment_id = _seg(params["gist_id"]), _seg(params["comment_id"])
        data = self._request(
            "GET", f"/gists/{gist_id}/comments/{comment_id}", credentials
        )
        return {"comment": _comment_summary(data)}

    def _create_gist_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id", "body")
        data = self._request(
            "POST",
            f"/gists/{_seg(params['gist_id'])}/comments",
            credentials,
            json={"body": params["body"]},
        )
        return {"comment": _comment_summary(data)}

    def _update_gist_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id", "comment_id", "body")
        gist_id, comment_id = _seg(params["gist_id"]), _seg(params["comment_id"])
        data = self._request(
            "PATCH",
            f"/gists/{gist_id}/comments/{comment_id}",
            credentials,
            json={"body": params["body"]},
        )
        return {"comment": _comment_summary(data)}

    def _delete_gist_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "gist_id", "comment_id")
        gist_id, comment_id = _seg(params["gist_id"]), _seg(params["comment_id"])
        self._request("DELETE", f"/gists/{gist_id}/comments/{comment_id}", credentials)
        return {"deleted": True, "comment_id": params["comment_id"]}

    # --- Activity: notifications --------------------------------------------

    def _list_notifications(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/notifications",
            credentials,
            params=_notification_query(params),
        )
        return {"notifications": [_notification_summary(n) for n in (data or [])]}

    def _mark_notifications_read(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "PUT",
            "/notifications",
            credentials,
            json=_pick(params, "last_read_at", "read"),
        )
        return {"marked_read": True, "message": data.get("message")}

    def _thread_path(self, params: dict) -> str:
        _need(params, "thread_id")
        return f"/notifications/threads/{_seg(params['thread_id'])}"

    def _get_notification_thread(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._thread_path(params), credentials)
        return {"notification": _notification_summary(data)}

    def _mark_thread_read(self, params: dict, credentials: dict) -> dict:
        self._request("PATCH", self._thread_path(params), credentials)
        return {"thread_id": params["thread_id"], "read": True}

    def _mark_thread_done(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._thread_path(params), credentials)
        return {"thread_id": params["thread_id"], "done": True}

    def _get_thread_subscription(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._thread_path(params)}/subscription", credentials
        )
        return {"subscription": _subscription_summary(data)}

    def _set_thread_subscription(self, params: dict, credentials: dict) -> dict:
        path = f"{self._thread_path(params)}/subscription"
        body = {"ignored": bool(params.get("ignored", False))}
        data = self._request("PUT", path, credentials, json=body)
        return {"subscription": _subscription_summary(data)}

    def _delete_thread_subscription(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", f"{self._thread_path(params)}/subscription", credentials
        )
        return {"thread_id": params["thread_id"], "subscribed": False}

    def _list_repo_notifications(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/notifications",
            credentials,
            params=_notification_query(params),
        )
        return {"notifications": [_notification_summary(n) for n in (data or [])]}

    def _mark_repo_notifications_read(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "PUT",
            f"{base}/notifications",
            credentials,
            json=_pick(params, "last_read_at"),
        )
        return {"marked_read": True, "message": data.get("message")}

    # --- Activity: stars and watching ---------------------------------------

    def _list_stargazers(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/stargazers", credentials, params=_paging(params)
        )
        return {"stargazers": [_user_summary(u) for u in (data or [])]}

    def _list_starred_repos(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/starred",
            credentials,
            params=_paging(params, "sort", "direction"),
        )
        return {"repos": [_repo_summary(r) for r in (data or [])]}

    def _list_user_starred_repos(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/starred",
            credentials,
            params=_paging(params, "sort", "direction"),
        )
        return {"repos": [_repo_summary(r) for r in (data or [])]}

    def _starred_path(self, params: dict) -> str:
        owner, repo = _require_repo(params)
        return f"/user/starred/{_seg(owner)}/{_seg(repo)}"

    def _check_repo_starred(self, params: dict, credentials: dict) -> dict:
        starred = self._check(self._starred_path(params), credentials)
        return {"starred": starred}

    def _star_repo(self, params: dict, credentials: dict) -> dict:
        self._request("PUT", self._starred_path(params), credentials)
        return {"starred": True}

    def _unstar_repo(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._starred_path(params), credentials)
        return {"starred": False}

    def _list_watchers(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/subscribers", credentials, params=_paging(params)
        )
        return {"watchers": [_user_summary(u) for u in (data or [])]}

    def _list_watched_repos(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/user/subscriptions", credentials, params=_paging(params)
        )
        return {"repos": [_repo_summary(r) for r in (data or [])]}

    def _list_user_watched_repos(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/subscriptions",
            credentials,
            params=_paging(params),
        )
        return {"repos": [_repo_summary(r) for r in (data or [])]}

    def _get_repo_subscription(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request("GET", f"{base}/subscription", credentials)
        return {"subscription": _subscription_summary(data)}

    def _set_repo_subscription(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        body = _pick(params, "subscribed", "ignored")
        if not body:
            raise ExecutionError(BAD_REQUEST, "subscribed or ignored is required")
        data = self._request("PUT", f"{base}/subscription", credentials, json=body)
        return {"subscription": _subscription_summary(data)}

    def _delete_repo_subscription(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request("DELETE", f"{base}/subscription", credentials)
        return {"subscribed": False}

    # --- Activity: events ---------------------------------------------------

    def _list_events(self, path: str, params: dict, credentials: dict) -> dict:
        data = self._request("GET", path, credentials, params=_paging(params))
        return {"events": [_activity_event_summary(e) for e in (data or [])]}

    def _list_public_events(self, params: dict, credentials: dict) -> dict:
        return self._list_events("/events", params, credentials)

    def _list_repo_events(self, params: dict, credentials: dict) -> dict:
        return self._list_events(f"{_repo_base(params)}/events", params, credentials)

    def _list_repo_network_events(self, params: dict, credentials: dict) -> dict:
        owner, repo = _require_repo(params)
        path = f"/networks/{_seg(owner)}/{_seg(repo)}/events"
        return self._list_events(path, params, credentials)

    def _list_org_public_events(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        path = f"/orgs/{_seg(params['org'])}/events"
        return self._list_events(path, params, credentials)

    def _user_events_path(self, params: dict, suffix: str) -> str:
        _need(params, "username")
        return f"/users/{_seg(params['username'])}/{suffix}"

    def _list_user_events(self, params: dict, credentials: dict) -> dict:
        path = self._user_events_path(params, "events")
        return self._list_events(path, params, credentials)

    def _list_user_public_events(self, params: dict, credentials: dict) -> dict:
        path = self._user_events_path(params, "events/public")
        return self._list_events(path, params, credentials)

    def _list_user_received_events(self, params: dict, credentials: dict) -> dict:
        path = self._user_events_path(params, "received_events")
        return self._list_events(path, params, credentials)

    def _list_user_received_public_events(self, params: dict, credentials: dict):
        path = self._user_events_path(params, "received_events/public")
        return self._list_events(path, params, credentials)

    def _list_user_org_events(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        path = self._user_events_path(params, f"events/orgs/{_seg(params['org'])}")
        return self._list_events(path, params, credentials)

    # --- Repos: settings, forks, templates ----------------------------------

    _REPO_SETTINGS = (
        "description",
        "homepage",
        "private",
        "visibility",
        "has_issues",
        "has_projects",
        "has_wiki",
        "is_template",
        "allow_squash_merge",
        "allow_merge_commit",
        "allow_rebase_merge",
        "allow_auto_merge",
        "delete_branch_on_merge",
    )

    def _create_repo(self, params: dict, credentials: dict) -> dict:
        _need(params, "name")
        body = _pick(
            params,
            "name",
            "auto_init",
            "gitignore_template",
            "license_template",
            *self._REPO_SETTINGS,
        )
        path = (
            f"/orgs/{_seg(params['org'])}/repos" if params.get("org") else "/user/repos"
        )
        data = self._request("POST", path, credentials, json=body)
        return {"repo": _repo_summary(data)}

    def _update_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        body = _pick(params, "name", "default_branch", "archived", *self._REPO_SETTINGS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", base, credentials, json=body)
        return {"repo": _repo_summary(data)}

    def _delete_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request("DELETE", base, credentials)
        return {"deleted": True, "full_name": f"{params['owner']}/{params['repo']}"}

    def _create_fork(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        body = _pick(params, "organization", "name", "default_branch_only")
        data = self._request("POST", f"{base}/forks", credentials, json=body)
        return {"repo": _repo_summary(data)}

    def _list_forks(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/forks", credentials, params=_paging(params, "sort")
        )
        return {"repos": [_repo_summary(r) for r in (data or [])]}

    def _create_repo_from_template(self, params: dict, credentials: dict) -> dict:
        _need(params, "template_owner", "template_repo", "name")
        owner, repo = _seg(params["template_owner"]), _seg(params["template_repo"])
        body = _pick(
            params, "name", "owner", "description", "private", "include_all_branches"
        )
        data = self._request(
            "POST", f"/repos/{owner}/{repo}/generate", credentials, json=body
        )
        return {"repo": _repo_summary(data)}

    def _transfer_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "new_owner")
        body = _pick(params, "new_owner", "new_name", "team_ids")
        data = self._request("POST", f"{base}/transfer", credentials, json=body)
        return {"repo": _repo_summary(data)}

    def _list_public_repos(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/repositories", credentials, params=_pick(params, "since")
        )
        return {"repos": [_repo_summary(r) for r in (data or [])]}

    # --- Repos: metadata ----------------------------------------------------

    def _list_contributors(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        query = _paging(params)
        if params.get("anon"):
            query["anon"] = "true"
        data = self._request("GET", f"{base}/contributors", credentials, params=query)
        return {
            "contributors": [
                {
                    "login": c.get("login") or c.get("name"),
                    "type": c.get("type"),
                    "contributions": c.get("contributions"),
                }
                for c in (data or [])
            ]
        }

    def _list_languages(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        return {"languages": self._request("GET", f"{base}/languages", credentials)}

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request("GET", f"{base}/tags", credentials, params=_paging(params))
        return {
            "tags": [
                {"name": t.get("name"), "sha": (t.get("commit") or {}).get("sha")}
                for t in (data or [])
            ]
        }

    def _list_repo_teams(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/teams", credentials, params=_paging(params)
        )
        return {"teams": [_team_summary(t) for t in (data or [])]}

    def _get_topics(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request("GET", f"{base}/topics", credentials)
        return {"names": data.get("names") or []}

    def _replace_topics(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        if not isinstance(params.get("names"), list):
            raise ExecutionError(BAD_REQUEST, "names is required")
        data = self._request(
            "PUT", f"{base}/topics", credentials, json={"names": params["names"]}
        )
        return {"names": data.get("names") or []}

    def _get_readme(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        path = f"{base}/readme"
        if params.get("dir"):
            path = f"{path}/{_multi_seg(params['dir'])}"
        data = self._request("GET", path, credentials, params=_pick(params, "ref"))
        return {
            "name": data.get("name"),
            "path": data.get("path"),
            "size": data.get("size"),
            "encoding": data.get("encoding"),
            "content": data.get("content"),
            "sha": data.get("sha"),
            "html_url": data.get("html_url"),
        }

    def _get_community_profile(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request("GET", f"{base}/community/profile", credentials)
        files = data.get("files") or {}
        return {
            "health_percentage": data.get("health_percentage"),
            "description": data.get("description"),
            "documentation": data.get("documentation"),
            "files": {k: bool(v) for k, v in files.items()},
            "updated_at": data.get("updated_at"),
        }

    def _create_repository_dispatch(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "event_type")
        self._request(
            "POST",
            f"{base}/dispatches",
            credentials,
            json=_pick(params, "event_type", "client_payload"),
        )
        return {"dispatched": True, "event_type": params["event_type"]}

    # --- Repos: branches, compare, merges -----------------------------------

    def _get_branch(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET", f"{base}/branches/{_multi_seg(params['branch'])}", credentials
        )
        commit = data.get("commit") or {}
        return {
            "branch": {
                "name": data.get("name"),
                "sha": commit.get("sha"),
                "protected": data.get("protected"),
                "commit": _commit_summary(commit),
            }
        }

    def _rename_branch(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "new_name")
        data = self._request(
            "POST",
            f"{base}/branches/{_multi_seg(params['branch'])}/rename",
            credentials,
            json={"new_name": params["new_name"]},
        )
        return {
            "branch": {"name": data.get("name"), "protected": data.get("protected")}
        }

    def _merge_branch(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "base", "head")
        resp = self.http.request(
            "POST",
            f"{base}/merges",
            headers=self._headers(credentials),
            json=_pick(params, "base", "head", "commit_message"),
        )
        if resp.status_code == 204:
            return {"merged": False, "reason": "already up to date"}
        return {"merged": True, "commit": _commit_summary(resp.json())}

    def _merge_upstream(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "POST",
            f"{base}/merge-upstream",
            credentials,
            json={"branch": params["branch"]},
        )
        return {
            "message": data.get("message"),
            "merge_type": data.get("merge_type"),
            "base_branch": data.get("base_branch"),
        }

    def _compare_commits(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "basehead")
        if "..." not in str(params["basehead"]):
            raise ExecutionError(BAD_REQUEST, "basehead must look like base...head")
        data = self._request(
            "GET",
            f"{base}/compare/{_multi_seg(params['basehead'])}",
            credentials,
            params=_paging(params),
        )
        return {
            "status": data.get("status"),
            "ahead_by": data.get("ahead_by"),
            "behind_by": data.get("behind_by"),
            "total_commits": data.get("total_commits"),
            "merge_base_sha": (data.get("merge_base_commit") or {}).get("sha"),
            "html_url": data.get("html_url"),
            "commits": [_commit_summary(c) for c in (data.get("commits") or [])],
            "files": [_pull_file_summary(f) for f in (data.get("files") or [])],
        }

    def _list_branches_for_head_commit(self, params: dict, credentials: dict):
        base = _repo_base(params)
        _need(params, "commit_sha")
        data = self._request(
            "GET",
            f"{base}/commits/{_seg(params['commit_sha'])}/branches-where-head",
            credentials,
        )
        return {
            "branches": [
                {
                    "name": b.get("name"),
                    "sha": (b.get("commit") or {}).get("sha"),
                    "protected": b.get("protected"),
                }
                for b in (data or [])
            ]
        }

    def _list_pulls_for_commit(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "commit_sha")
        data = self._request(
            "GET",
            f"{base}/commits/{_seg(params['commit_sha'])}/pulls",
            credentials,
            params=_paging(params),
        )
        return {"pulls": [_pull_summary(p) for p in (data or [])]}

    # --- Releases: edit, lookup, notes, assets ------------------------------

    def _update_release(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "release_id")
        body = _pick(
            params,
            "tag_name",
            "target_commitish",
            "name",
            "body",
            "draft",
            "prerelease",
            "make_latest",
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"{base}/releases/{_seg(params['release_id'])}",
            credentials,
            json=body,
        )
        return {"release": _release_summary(data, include_body=True)}

    def _delete_release(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "release_id")
        self._request(
            "DELETE", f"{base}/releases/{_seg(params['release_id'])}", credentials
        )
        return {"deleted": True, "release_id": params["release_id"]}

    def _get_latest_release(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request("GET", f"{base}/releases/latest", credentials)
        return {"release": _release_summary(data, include_body=True)}

    def _get_release_by_tag(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "tag")
        data = self._request(
            "GET", f"{base}/releases/tags/{_seg(params['tag'])}", credentials
        )
        return {"release": _release_summary(data, include_body=True)}

    def _generate_release_notes(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "tag_name")
        data = self._request(
            "POST",
            f"{base}/releases/generate-notes",
            credentials,
            json=_pick(
                params,
                "tag_name",
                "target_commitish",
                "previous_tag_name",
                "configuration_file_path",
            ),
        )
        return {"name": data.get("name"), "body": data.get("body")}

    def _list_release_assets(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "release_id")
        data = self._request(
            "GET",
            f"{base}/releases/{_seg(params['release_id'])}/assets",
            credentials,
            params=_paging(params),
        )
        return {"assets": [_asset_summary(a) for a in (data or [])]}

    def _get_release_asset(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "asset_id")
        data = self._request(
            "GET", f"{base}/releases/assets/{_seg(params['asset_id'])}", credentials
        )
        return {"asset": _asset_summary(data)}

    def _update_release_asset(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "asset_id")
        body = _pick(params, "name", "label")
        if not body:
            raise ExecutionError(BAD_REQUEST, "name or label is required")
        data = self._request(
            "PATCH",
            f"{base}/releases/assets/{_seg(params['asset_id'])}",
            credentials,
            json=body,
        )
        return {"asset": _asset_summary(data)}

    def _upload_release_asset(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "release_id", "name", "content")
        content_type = params.get("content_type") or "application/octet-stream"
        if not _MEDIA_TYPE.match(content_type):
            raise ExecutionError(BAD_REQUEST, f"invalid content_type: {content_type!r}")
        try:
            data = base64.b64decode(params["content"], validate=True)
        except (binascii.Error, ValueError):
            raise ExecutionError(BAD_REQUEST, "content must be base64") from None
        if len(data) > UPLOAD_MAX_BYTES:
            raise ExecutionError(
                BAD_REQUEST, f"asset is larger than {UPLOAD_MAX_BYTES} bytes"
            )
        asset = self._request(
            "POST",
            f"{self.uploads_url}{base}/releases/{_seg(params['release_id'])}/assets",
            credentials,
            headers={"Content-Type": content_type},
            params=_pick(params, "name", "label"),
            data=data,
        )
        return {"asset": _asset_summary(asset)}

    def _delete_release_asset(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "asset_id")
        self._request(
            "DELETE", f"{base}/releases/assets/{_seg(params['asset_id'])}", credentials
        )
        return {"deleted": True, "asset_id": params["asset_id"]}

    # --- Deployments: lookup and statuses -----------------------------------

    def _get_deployment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "deployment_id")
        data = self._request(
            "GET", f"{base}/deployments/{_seg(params['deployment_id'])}", credentials
        )
        return {"deployment": _deployment_summary(data)}

    def _delete_deployment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "deployment_id")
        self._request(
            "DELETE", f"{base}/deployments/{_seg(params['deployment_id'])}", credentials
        )
        return {"deleted": True, "deployment_id": params["deployment_id"]}

    def _list_deployment_statuses(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "deployment_id")
        data = self._request(
            "GET",
            f"{base}/deployments/{_seg(params['deployment_id'])}/statuses",
            credentials,
            params=_paging(params),
        )
        return {"statuses": [_deployment_status_summary(st) for st in (data or [])]}

    def _get_deployment_status(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "deployment_id", "status_id")
        deployment_id = _seg(params["deployment_id"])
        status_id = _seg(params["status_id"])
        data = self._request(
            "GET",
            f"{base}/deployments/{deployment_id}/statuses/{status_id}",
            credentials,
        )
        return {"status": _deployment_status_summary(data)}

    # --- Collaborators and invitations --------------------------------------

    def _list_collaborators(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/collaborators",
            credentials,
            params=_paging(params, "affiliation", "permission"),
        )
        return {
            "collaborators": [
                {
                    **_user_summary(c),
                    "role_name": c.get("role_name"),
                    "permissions": c.get("permissions"),
                }
                for c in (data or [])
            ]
        }

    def _check_collaborator(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "username")
        ok = self._check(
            f"{base}/collaborators/{_seg(params['username'])}", credentials
        )
        return {"username": params["username"], "collaborator": ok}

    def _get_collaborator_permission(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "username")
        data = self._request(
            "GET",
            f"{base}/collaborators/{_seg(params['username'])}/permission",
            credentials,
        )
        return {
            "username": params["username"],
            "permission": data.get("permission"),
            "role_name": data.get("role_name"),
        }

    def _add_collaborator(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "username")
        data = self._request(
            "PUT",
            f"{base}/collaborators/{_seg(params['username'])}",
            credentials,
            json=_pick(params, "permission") or None,
        )
        if not data:
            return {"username": params["username"], "invited": False, "updated": True}
        return {"invited": True, "invitation": _invitation_summary(data)}

    def _remove_collaborator(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "username")
        self._request(
            "DELETE", f"{base}/collaborators/{_seg(params['username'])}", credentials
        )
        return {"removed": True, "username": params["username"]}

    def _list_repo_invitations(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/invitations", credentials, params=_paging(params)
        )
        return {"invitations": [_invitation_summary(i) for i in (data or [])]}

    def _update_repo_invitation(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "invitation_id", "permissions")
        data = self._request(
            "PATCH",
            f"{base}/invitations/{_seg(params['invitation_id'])}",
            credentials,
            json={"permissions": params["permissions"]},
        )
        return {"invitation": _invitation_summary(data)}

    def _delete_repo_invitation(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "invitation_id")
        self._request(
            "DELETE", f"{base}/invitations/{_seg(params['invitation_id'])}", credentials
        )
        return {"deleted": True, "invitation_id": params["invitation_id"]}

    def _list_my_repo_invitations(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/user/repository_invitations", credentials, params=_paging(params)
        )
        return {"invitations": [_invitation_summary(i) for i in (data or [])]}

    def _accept_repo_invitation(self, params: dict, credentials: dict) -> dict:
        _need(params, "invitation_id")
        self._request(
            "PATCH",
            f"/user/repository_invitations/{_seg(params['invitation_id'])}",
            credentials,
        )
        return {"accepted": True, "invitation_id": params["invitation_id"]}

    def _decline_repo_invitation(self, params: dict, credentials: dict) -> dict:
        _need(params, "invitation_id")
        self._request(
            "DELETE",
            f"/user/repository_invitations/{_seg(params['invitation_id'])}",
            credentials,
        )
        return {"declined": True, "invitation_id": params["invitation_id"]}

    # --- Users: profiles, follows, emails, blocks ---------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request("GET", f"/users/{_seg(params['username'])}", credentials)
        return {"user": _user_profile(data)}

    def _get_user_by_id(self, params: dict, credentials: dict) -> dict:
        _need(params, "account_id")
        data = self._request(
            "GET", f"/user/{_seg(int(params['account_id']))}", credentials
        )
        return {"user": _user_profile(data)}

    def _list_users(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/users", credentials, params=_paging(params, "since")
        )
        return {"users": [_user_summary(u) for u in (data or [])]}

    def _get_user_hovercard(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/hovercard",
            credentials,
            params=_pick(params, "subject_type", "subject_id"),
        )
        return {
            "contexts": [
                {"message": c.get("message"), "octicon": c.get("octicon")}
                for c in (data.get("contexts") or [])
            ]
        }

    def _user_or_me(self, params: dict, suffix: str) -> str:
        if params.get("username"):
            return f"/users/{_seg(params['username'])}/{suffix}"
        return f"/user/{suffix}"

    def _list_user_social_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._user_or_me(params, "social_accounts"),
            credentials,
            params=_paging(params),
        )
        return {
            "accounts": [
                {"provider": a.get("provider"), "url": a.get("url")}
                for a in (data or [])
            ]
        }

    def _list_user_public_keys(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/keys",
            credentials,
            params=_paging(params),
        )
        return {
            "keys": [{"id": k.get("id"), "key": k.get("key")} for k in (data or [])]
        }

    def _list_user_gpg_keys(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/gpg_keys",
            credentials,
            params=_paging(params),
        )
        return {
            "keys": [
                {
                    "id": k.get("id"),
                    "key_id": k.get("key_id"),
                    "public_key": k.get("public_key"),
                    "emails": [e.get("email") for e in (k.get("emails") or [])],
                    "expires_at": k.get("expires_at"),
                }
                for k in (data or [])
            ]
        }

    def _list_followers(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._user_or_me(params, "followers"),
            credentials,
            params=_paging(params),
        )
        return {"users": [_user_summary(u) for u in (data or [])]}

    def _list_following(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._user_or_me(params, "following"),
            credentials,
            params=_paging(params),
        )
        return {"users": [_user_summary(u) for u in (data or [])]}

    def _check_following(self, params: dict, credentials: dict) -> dict:
        _need(params, "target_user")
        path = self._user_or_me(params, f"following/{_seg(params['target_user'])}")
        return {
            "target_user": params["target_user"],
            "following": self._check(path, credentials),
        }

    def _follow_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        self._request("PUT", f"/user/following/{_seg(params['username'])}", credentials)
        return {"username": params["username"], "following": True}

    def _unfollow_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        self._request(
            "DELETE", f"/user/following/{_seg(params['username'])}", credentials
        )
        return {"username": params["username"], "following": False}

    def _update_authenticated_user(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            "name",
            "email",
            "blog",
            "twitter_username",
            "company",
            "location",
            "hireable",
            "bio",
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PATCH", "/user", credentials, json=body)
        return {"user": _user_profile(data)}

    def _list_blocked_users(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user/blocks", credentials, params=_paging(params))
        return {"users": [_user_summary(u) for u in (data or [])]}

    def _check_blocked_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        blocked = self._check(f"/user/blocks/{_seg(params['username'])}", credentials)
        return {"username": params["username"], "blocked": blocked}

    def _block_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        self._request("PUT", f"/user/blocks/{_seg(params['username'])}", credentials)
        return {"username": params["username"], "blocked": True}

    def _unblock_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        self._request("DELETE", f"/user/blocks/{_seg(params['username'])}", credentials)
        return {"username": params["username"], "blocked": False}

    def _list_emails(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user/emails", credentials, params=_paging(params))
        return {"emails": [_email_summary(e) for e in (data or [])]}

    def _list_public_emails(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/user/public_emails", credentials, params=_paging(params)
        )
        return {"emails": [_email_summary(e) for e in (data or [])]}

    # --- Orgs and teams (read) ----------------------------------------------

    def _list_my_orgs(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user/orgs", credentials, params=_paging(params))
        return {"orgs": [_org_summary(o) for o in (data or [])]}

    def _list_user_orgs(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/orgs",
            credentials,
            params=_paging(params),
        )
        return {"orgs": [_org_summary(o) for o in (data or [])]}

    def _get_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request("GET", f"/orgs/{_seg(params['org'])}", credentials)
        return {
            "org": {
                **_org_summary(data),
                "name": data.get("name"),
                "blog": data.get("blog"),
                "location": data.get("location"),
                "email": data.get("email"),
                "is_verified": data.get("is_verified"),
                "public_repos": data.get("public_repos"),
                "html_url": data.get("html_url"),
                "created_at": data.get("created_at"),
            }
        }

    def _list_org_members(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/members",
            credentials,
            params=_paging(params, "filter", "role"),
        )
        return {"members": [_user_summary(u) for u in (data or [])]}

    def _check_org_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        path = f"/orgs/{_seg(params['org'])}/members/{_seg(params['username'])}"
        return {
            "username": params["username"],
            "member": self._check(path, credentials),
        }

    def _list_my_org_memberships(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/memberships/orgs",
            credentials,
            params=_paging(params, "state"),
        )
        return {"memberships": [_membership_summary(m) for m in (data or [])]}

    def _get_my_org_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET", f"/user/memberships/orgs/{_seg(params['org'])}", credentials
        )
        return {"membership": _membership_summary(data)}

    def _list_org_teams(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/teams",
            credentials,
            params=_paging(params),
        )
        return {"teams": [_team_summary(t) for t in (data or [])]}

    def _team_path(self, params: dict) -> str:
        _need(params, "org", "team_slug")
        return f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}"

    def _get_team(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._team_path(params), credentials)
        return {
            "team": {
                **_team_summary(data),
                "members_count": data.get("members_count"),
                "repos_count": data.get("repos_count"),
                "parent": (data.get("parent") or {}).get("slug"),
            }
        }

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._team_path(params)}/members",
            credentials,
            params=_paging(params, "role"),
        )
        return {"members": [_user_summary(u) for u in (data or [])]}

    def _list_team_repos(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._team_path(params)}/repos",
            credentials,
            params=_paging(params),
        )
        return {"repos": [_repo_summary(r) for r in (data or [])]}

    def _list_my_teams(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user/teams", credentials, params=_paging(params))
        return {
            "teams": [
                {**_team_summary(t), "org": (t.get("organization") or {}).get("login")}
                for t in (data or [])
            ]
        }

    # --- Actions: workflows, runs, jobs -------------------------------------

    def _workflow_path(self, params: dict) -> str:
        base = _repo_base(params)
        _need(params, "workflow_id")
        return f"{base}/actions/workflows/{_seg(params['workflow_id'])}"

    def _run_path(self, params: dict) -> str:
        base = _repo_base(params)
        _need(params, "run_id")
        return f"{base}/actions/runs/{_seg(params['run_id'])}"

    def _get_workflow(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._workflow_path(params), credentials)
        return {
            "workflow": {
                "id": data.get("id"),
                "name": data.get("name"),
                "path": data.get("path"),
                "state": data.get("state"),
                "html_url": data.get("html_url"),
                "created_at": data.get("created_at"),
                "updated_at": data.get("updated_at"),
            }
        }

    def _enable_workflow(self, params: dict, credentials: dict) -> dict:
        self._request("PUT", f"{self._workflow_path(params)}/enable", credentials)
        return {"workflow_id": params["workflow_id"], "enabled": True}

    def _disable_workflow(self, params: dict, credentials: dict) -> dict:
        self._request("PUT", f"{self._workflow_path(params)}/disable", credentials)
        return {"workflow_id": params["workflow_id"], "enabled": False}

    def _delete_workflow_run(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._run_path(params), credentials)
        return {"deleted": True, "run_id": params["run_id"]}

    def _force_cancel_workflow_run(self, params: dict, credentials: dict) -> dict:
        self._request("POST", f"{self._run_path(params)}/force-cancel", credentials)
        return {"cancelled": True, "run_id": params["run_id"]}

    def _delete_workflow_run_logs(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", f"{self._run_path(params)}/logs", credentials)
        return {"logs_deleted": True, "run_id": params["run_id"]}

    def _get_job_logs(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "job_id")
        url = self._download_url(
            f"{base}/actions/jobs/{_seg(params['job_id'])}/logs", credentials
        )
        # The signed URL is its own credential, so the GitHub token is not sent to it.
        raw = self.http.request("GET", url).content
        limit = min(int(params.get("max_bytes") or LOG_TAIL_BYTES), LOG_MAX_BYTES)
        return {
            "job_id": params["job_id"],
            "logs": raw[-limit:].decode("utf-8", errors="replace"),
            "size": len(raw),
            "truncated": len(raw) > limit,
        }

    def _get_workflow_run_logs_url(self, params: dict, credentials: dict) -> dict:
        url = self._download_url(f"{self._run_path(params)}/logs", credentials)
        return {
            "run_id": params["run_id"],
            "download_url": url,
            "expires_in_seconds": 60,
        }

    def _get_artifact_download_url(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "artifact_id")
        url = self._download_url(
            f"{base}/actions/artifacts/{_seg(params['artifact_id'])}/zip", credentials
        )
        return {
            "artifact_id": params["artifact_id"],
            "download_url": url,
            "expires_in_seconds": 60,
        }

    def _get_repo_archive_url(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        fmt = params.get("format") or "zipball"
        if fmt not in ("zipball", "tarball"):
            raise ExecutionError(BAD_REQUEST, "format must be zipball or tarball")
        path = f"{base}/{fmt}"
        if params.get("ref"):
            path += f"/{_multi_seg(params['ref'])}"
        return {
            "format": fmt,
            "ref": params.get("ref"),
            "download_url": self._download_url(path, credentials),
            "expires_in_seconds": 300,
        }

    def _get_workflow_run_attempt(self, params: dict, credentials: dict) -> dict:
        path = self._run_path(params)
        _need(params, "attempt_number")
        data = self._request(
            "GET", f"{path}/attempts/{_seg(params['attempt_number'])}", credentials
        )
        return {"workflow_run": _workflow_run_summary(data)}

    def _list_workflow_run_attempt_jobs(self, params: dict, credentials: dict):
        path = self._run_path(params)
        _need(params, "attempt_number")
        data = self._request(
            "GET",
            f"{path}/attempts/{_seg(params['attempt_number'])}/jobs",
            credentials,
            params=_paging(params),
        )
        return {
            "total_count": data.get("total_count"),
            "jobs": [_job_summary(j) for j in (data.get("jobs") or [])],
        }

    def _approve_workflow_run(self, params: dict, credentials: dict) -> dict:
        self._request("POST", f"{self._run_path(params)}/approve", credentials)
        return {"approved": True, "run_id": params["run_id"]}

    def _list_workflow_run_approvals(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", f"{self._run_path(params)}/approvals", credentials)
        return {
            "approvals": [
                {
                    "state": a.get("state"),
                    "comment": a.get("comment"),
                    "user": (a.get("user") or {}).get("login"),
                    "environments": [
                        e.get("name") for e in (a.get("environments") or [])
                    ],
                }
                for a in (data or [])
            ]
        }

    def _list_pending_deployments(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._run_path(params)}/pending_deployments", credentials
        )
        return {
            "pending_deployments": [
                {
                    "environment_id": (d.get("environment") or {}).get("id"),
                    "environment": (d.get("environment") or {}).get("name"),
                    "wait_timer": d.get("wait_timer"),
                    "current_user_can_approve": d.get("current_user_can_approve"),
                }
                for d in (data or [])
            ]
        }

    def _review_pending_deployments(self, params: dict, credentials: dict) -> dict:
        path = self._run_path(params)
        _need(params, "environment_ids", "state", "comment")
        data = self._request(
            "POST",
            f"{path}/pending_deployments",
            credentials,
            json=_pick(params, "environment_ids", "state", "comment"),
        )
        return {"deployments": [_deployment_summary(d) for d in (data or [])]}

    def _get_workflow_job(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "job_id")
        data = self._request(
            "GET", f"{base}/actions/jobs/{_seg(params['job_id'])}", credentials
        )
        return {"job": _job_summary(data, include_steps=True)}

    def _rerun_workflow_job(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "job_id")
        body = {}
        if "enable_debug_logging" in params:
            body["enable_debug_logging"] = bool(params["enable_debug_logging"])
        self._request(
            "POST",
            f"{base}/actions/jobs/{_seg(params['job_id'])}/rerun",
            credentials,
            json=body or None,
        )
        return {"rerun": True, "job_id": params["job_id"]}

    # --- Actions: artifacts and caches --------------------------------------

    def _list_artifacts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/artifacts",
            credentials,
            params=_paging(params, "name"),
        )
        return {
            "total_count": data.get("total_count"),
            "artifacts": [_artifact_summary(a) for a in (data.get("artifacts") or [])],
        }

    def _list_workflow_run_artifacts(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._run_path(params)}/artifacts",
            credentials,
            params=_paging(params, "name"),
        )
        return {
            "total_count": data.get("total_count"),
            "artifacts": [_artifact_summary(a) for a in (data.get("artifacts") or [])],
        }

    def _get_artifact(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "artifact_id")
        data = self._request(
            "GET",
            f"{base}/actions/artifacts/{_seg(params['artifact_id'])}",
            credentials,
        )
        return {"artifact": _artifact_summary(data)}

    def _delete_artifact(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "artifact_id")
        self._request(
            "DELETE",
            f"{base}/actions/artifacts/{_seg(params['artifact_id'])}",
            credentials,
        )
        return {"deleted": True, "artifact_id": params["artifact_id"]}

    def _list_caches(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/caches",
            credentials,
            params=_paging(params, "key", "ref", "sort", "direction"),
        )
        return {
            "total_count": data.get("total_count"),
            "caches": [_cache_summary(c) for c in (data.get("actions_caches") or [])],
        }

    def _get_cache_usage(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request("GET", f"{base}/actions/cache/usage", credentials)
        return {
            "active_caches_count": data.get("active_caches_count"),
            "active_caches_size_in_bytes": data.get("active_caches_size_in_bytes"),
        }

    def _delete_cache(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "cache_id")
        self._request(
            "DELETE", f"{base}/actions/caches/{_seg(params['cache_id'])}", credentials
        )
        return {"deleted": True, "cache_id": params["cache_id"]}

    def _delete_caches_by_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "key")
        data = self._request(
            "DELETE",
            f"{base}/actions/caches",
            credentials,
            params=_pick(params, "key", "ref"),
        )
        return {
            "total_count": data.get("total_count"),
            "deleted": [_cache_summary(c) for c in (data.get("actions_caches") or [])],
        }

    # --- Actions: secrets and variables -------------------------------------

    def _list_repo_secrets(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET", f"{base}/actions/secrets", credentials, params=_paging(params)
        )
        return {
            "total_count": data.get("total_count"),
            "secrets": [_secret_summary(s) for s in (data.get("secrets") or [])],
        }

    def _get_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        data = self._request(
            "GET",
            f"{base}/actions/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"secret": _secret_summary(data)}

    def _get_repo_public_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request("GET", f"{base}/actions/secrets/public-key", credentials)
        return {"key_id": data.get("key_id"), "key": data.get("key")}

    def _put_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name", "encrypted_value", "key_id")
        self._request(
            "PUT",
            f"{base}/actions/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(params, "encrypted_value", "key_id"),
        )
        return {"secret_name": params["secret_name"], "saved": True}

    def _delete_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        self._request(
            "DELETE",
            f"{base}/actions/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True, "secret_name": params["secret_name"]}

    def _list_repo_variables(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        query = _paging(params)
        if "per_page" in query:
            query["per_page"] = min(query["per_page"], 30)
        data = self._request(
            "GET", f"{base}/actions/variables", credentials, params=query
        )
        return {
            "total_count": data.get("total_count"),
            "variables": [_variable_summary(v) for v in (data.get("variables") or [])],
        }

    def _get_repo_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        data = self._request(
            "GET", f"{base}/actions/variables/{_seg(params['name'])}", credentials
        )
        return {"variable": _variable_summary(data)}

    def _create_repo_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name", "value")
        self._request(
            "POST",
            f"{base}/actions/variables",
            credentials,
            json=_pick(params, "name", "value"),
        )
        return {"name": params["name"], "created": True}

    def _update_repo_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        body = {}
        if params.get("new_name"):
            body["name"] = params["new_name"]
        if params.get("value") is not None:
            body["value"] = params["value"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "new_name or value is required")
        self._request(
            "PATCH",
            f"{base}/actions/variables/{_seg(params['name'])}",
            credentials,
            json=body,
        )
        return {"name": body.get("name", params["name"]), "updated": True}

    def _delete_repo_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        self._request(
            "DELETE", f"{base}/actions/variables/{_seg(params['name'])}", credentials
        )
        return {"deleted": True, "name": params["name"]}

    # --- Repos: protection, rulesets, environments, hooks, pages, traffic ----------

    def _list_org_rulesets(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/rulesets",
            credentials,
            params=_query(params, "targets"),
        )
        return {"org_rulesets": _compact(data)}

    def _create_org_ruleset(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "enforcement")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/rulesets",
            credentials,
            json=_pick(
                params,
                "name",
                "target",
                "enforcement",
                "bypass_actors",
                "conditions",
                "rules",
            ),
        )
        return {"org_ruleset": _compact(data)}

    def _list_org_rule_suites(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/rulesets/rule-suites",
            credentials,
            params=_query(
                params,
                "ref",
                "repository_name",
                "time_period",
                "actor_name",
                "rule_suite_result",
                "evaluate_status",
            ),
        )
        return {"org_rule_suites": _compact(data)}

    def _get_org_rule_suite(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "rule_suite_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/rulesets/rule-suites/{_seg(params['rule_suite_id'])}",
            credentials,
            params=_query(params, "include_metadata"),
        )
        return {"org_rule_suite": _compact(data)}

    def _get_org_ruleset(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "ruleset_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/rulesets/{_seg(params['ruleset_id'])}",
            credentials,
        )
        return {"org_ruleset": _compact(data)}

    def _update_org_ruleset(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "ruleset_id")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/rulesets/{_seg(params['ruleset_id'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "target",
                "enforcement",
                "bypass_actors",
                "conditions",
                "rules",
            ),
        )
        return {"org_ruleset": _compact(data)}

    def _delete_org_ruleset(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "ruleset_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/rulesets/{_seg(params['ruleset_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_repo_activities(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/activity",
            credentials,
            params=_query(
                params,
                "direction",
                "before",
                "after",
                "ref",
                "actor",
                "time_period",
                "activity_type",
            ),
        )
        return {"repo_activities": _compact(data)}

    def _create_repo_attestation(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "bundle")
        data = self._request(
            "POST",
            f"{base}/attestations",
            credentials,
            json=_pick(params, "bundle"),
        )
        return {"repo_attestation": _compact(data)}

    def _list_repo_attestations(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "subject_digest")
        data = self._request(
            "GET",
            f"{base}/attestations/{_seg(params['subject_digest'])}",
            credentials,
            params=_query(params, "before", "after", "predicate_type"),
        )
        return {"repo_attestations": _compact(data)}

    def _list_autolinks(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/autolinks",
            credentials,
        )
        return {"autolinks": _compact(data)}

    def _create_autolink(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "key_prefix", "url_template")
        data = self._request(
            "POST",
            f"{base}/autolinks",
            credentials,
            json=_pick(params, "key_prefix", "url_template", "is_alphanumeric"),
        )
        return {"autolink": _compact(data)}

    def _get_autolink(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "autolink_id")
        data = self._request(
            "GET",
            f"{base}/autolinks/{_seg(params['autolink_id'])}",
            credentials,
        )
        return {"autolink": _compact(data)}

    def _delete_autolink(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "autolink_id")
        self._request(
            "DELETE",
            f"{base}/autolinks/{_seg(params['autolink_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _check_automated_security_fixes(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/automated-security-fixes",
            credentials,
        )
        return {"automated_security_fixes": _compact(data)}

    def _enable_automated_security_fixes(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/automated-security-fixes",
            credentials,
        )
        return {"ok": True}

    def _disable_automated_security_fixes(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        self._request(
            "DELETE",
            f"{base}/automated-security-fixes",
            credentials,
        )
        return {"deleted": True}

    def _get_branch_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection",
            credentials,
        )
        return {"branch_protection": _compact(data)}

    def _update_branch_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        body = _pick(
            params,
            "required_linear_history",
            "allow_force_pushes",
            "allow_deletions",
            "block_creations",
            "required_conversation_resolution",
            "lock_branch",
            "allow_fork_syncing",
        )
        body["required_status_checks"] = params.get("required_status_checks")
        body["enforce_admins"] = params.get("enforce_admins")
        body["required_pull_request_reviews"] = params.get(
            "required_pull_request_reviews"
        )
        body["restrictions"] = params.get("restrictions")
        data = self._request(
            "PUT",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection",
            credentials,
            json=body,
        )
        return {"branch_protection": _compact(data)}

    def _delete_branch_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection",
            credentials,
        )
        return {"deleted": True}

    def _get_admin_branch_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/enforce_admins",
            credentials,
        )
        return {"admin_branch_protection": _compact(data)}

    def _set_admin_branch_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "POST",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/enforce_admins",
            credentials,
        )
        return {"admin_branch_protection": _compact(data)}

    def _delete_admin_branch_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/enforce_admins",
            credentials,
        )
        return {"deleted": True}

    def _get_pull_request_review_protection(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_pull_request_reviews",
            credentials,
        )
        return {"pull_request_review_protection": _compact(data)}

    def _update_pull_request_review_protection(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "PATCH",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_pull_request_reviews",
            credentials,
            json=_pick(
                params,
                "dismissal_restrictions",
                "dismiss_stale_reviews",
                "require_code_owner_reviews",
                "required_approving_review_count",
                "require_last_push_approval",
                "bypass_pull_request_allowances",
            ),
        )
        return {"pull_request_review_protection": _compact(data)}

    def _delete_pull_request_review_protection(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_pull_request_reviews",
            credentials,
        )
        return {"deleted": True}

    def _get_commit_signature_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_signatures",
            credentials,
        )
        return {"commit_signature_protection": _compact(data)}

    def _create_commit_signature_protection(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "POST",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_signatures",
            credentials,
        )
        return {"commit_signature_protection": _compact(data)}

    def _delete_commit_signature_protection(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_signatures",
            credentials,
        )
        return {"deleted": True}

    def _get_status_checks_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_status_checks",
            credentials,
        )
        return {"status_checks_protection": _compact(data)}

    def _update_status_check_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "PATCH",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_status_checks",
            credentials,
            json=_pick(params, "strict", "checks"),
        )
        return {"status_check_protection": _compact(data)}

    def _remove_status_check_protection(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_status_checks",
            credentials,
        )
        return {"deleted": True}

    def _list_status_check_contexts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_status_checks/contexts",
            credentials,
        )
        return {"status_check_contexts": _compact(data)}

    def _add_status_check_contexts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "contexts")
        data = self._request(
            "POST",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_status_checks/contexts",
            credentials,
            json=_pick(params, "contexts"),
        )
        return {"status_check_contexts": _compact(data)}

    def _set_status_check_contexts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "contexts")
        data = self._request(
            "PUT",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_status_checks/contexts",
            credentials,
            json=_pick(params, "contexts"),
        )
        return {"status_check_contexts": _compact(data)}

    def _remove_status_check_contexts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "contexts")
        data = self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/required_status_checks/contexts",
            credentials,
            json=_pick(params, "contexts"),
        )
        return {"status_check_contexts": _compact(data)}

    def _get_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions",
            credentials,
        )
        return {"access_restrictions": _compact(data)}

    def _delete_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions",
            credentials,
        )
        return {"deleted": True}

    def _get_apps_with_access_to_protected_branch(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/apps",
            credentials,
        )
        return {"apps_with_access_to_protected_branch": _compact(data)}

    def _add_app_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "apps")
        data = self._request(
            "POST",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/apps",
            credentials,
            json=_pick(params, "apps"),
        )
        return {"app_access_restrictions": _compact(data)}

    def _set_app_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "apps")
        data = self._request(
            "PUT",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/apps",
            credentials,
            json=_pick(params, "apps"),
        )
        return {"app_access_restrictions": _compact(data)}

    def _remove_app_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "apps")
        data = self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/apps",
            credentials,
            json=_pick(params, "apps"),
        )
        return {"app_access_restrictions": _compact(data)}

    def _get_teams_with_access_to_protected_branch(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/teams",
            credentials,
        )
        return {"teams_with_access_to_protected_branch": _compact(data)}

    def _add_team_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "teams")
        data = self._request(
            "POST",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/teams",
            credentials,
            json=_pick(params, "teams"),
        )
        return {"team_access_restrictions": _compact(data)}

    def _set_team_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "teams")
        data = self._request(
            "PUT",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/teams",
            credentials,
            json=_pick(params, "teams"),
        )
        return {"team_access_restrictions": _compact(data)}

    def _remove_team_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "teams")
        data = self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/teams",
            credentials,
            json=_pick(params, "teams"),
        )
        return {"team_access_restrictions": _compact(data)}

    def _get_users_with_access_to_protected_branch(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/users",
            credentials,
        )
        return {"users_with_access_to_protected_branch": _compact(data)}

    def _add_user_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "users")
        data = self._request(
            "POST",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/users",
            credentials,
            json=_pick(params, "users"),
        )
        return {"user_access_restrictions": _compact(data)}

    def _set_user_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "users")
        data = self._request(
            "PUT",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/users",
            credentials,
            json=_pick(params, "users"),
        )
        return {"user_access_restrictions": _compact(data)}

    def _remove_user_access_restrictions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch", "users")
        data = self._request(
            "DELETE",
            f"{base}/branches/{_multi_seg(params['branch'])}/protection/restrictions/users",
            credentials,
            json=_pick(params, "users"),
        )
        return {"user_access_restrictions": _compact(data)}

    def _list_codeowners_errors(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/codeowners/errors",
            credentials,
            params=_query(params, "ref"),
        )
        return {"codeowners_errors": _compact(data)}

    def _list_environments(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/environments",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_environment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}",
            credentials,
        )
        return {"environment": _compact(data)}

    def _put_environment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "PUT",
            f"{base}/environments/{_seg(params['environment_name'])}",
            credentials,
            json=_pick(
                params,
                "wait_timer",
                "prevent_self_review",
                "reviewers",
                "deployment_branch_policy",
            ),
        )
        return {"environment": _compact(data)}

    def _delete_environment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        self._request(
            "DELETE",
            f"{base}/environments/{_seg(params['environment_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_deployment_branch_policies(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment-branch-policies",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_deployment_branch_policy(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "name")
        data = self._request(
            "POST",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment-branch-policies",
            credentials,
            json=_pick(params, "name", "type"),
        )
        return {"deployment_branch_policy": _compact(data)}

    def _get_deployment_branch_policy(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "branch_policy_id")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment-branch-policies/{_seg(params['branch_policy_id'])}",
            credentials,
        )
        return {"deployment_branch_policy": _compact(data)}

    def _update_deployment_branch_policy(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "branch_policy_id", "name")
        data = self._request(
            "PUT",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment-branch-policies/{_seg(params['branch_policy_id'])}",
            credentials,
            json=_pick(params, "name"),
        )
        return {"deployment_branch_policy": _compact(data)}

    def _delete_deployment_branch_policy(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "branch_policy_id")
        self._request(
            "DELETE",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment-branch-policies/{_seg(params['branch_policy_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_deployment_protection_rules(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment_protection_rules",
            credentials,
        )
        return _compact(data)

    def _create_deployment_protection_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "POST",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment_protection_rules",
            credentials,
            json=_pick(params, "integration_id"),
        )
        return {"deployment_protection_rule": _compact(data)}

    def _list_custom_deployment_rule_integrations(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment_protection_rules/apps",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_custom_deployment_protection_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "protection_rule_id")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment_protection_rules/{_seg(params['protection_rule_id'])}",
            credentials,
        )
        return {"custom_deployment_protection_rule": _compact(data)}

    def _disable_deployment_protection_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "protection_rule_id")
        self._request(
            "DELETE",
            f"{base}/environments/{_seg(params['environment_name'])}/deployment_protection_rules/{_seg(params['protection_rule_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_hash_algorithm(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/hash-algorithm",
            credentials,
        )
        return {"hash_algorithm": _compact(data)}

    def _list_repo_webhooks(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/hooks",
            credentials,
            params=_query(params),
        )
        return {"repo_webhooks": _compact(data)}

    def _create_repo_webhook(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "POST",
            f"{base}/hooks",
            credentials,
            json=_pick(params, "name", "config", "events", "active"),
        )
        return {"repo_webhook": _compact(data)}

    def _get_repo_webhook(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id")
        data = self._request(
            "GET",
            f"{base}/hooks/{_seg(params['hook_id'])}",
            credentials,
        )
        return {"repo_webhook": _compact(data)}

    def _update_repo_webhook(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id")
        data = self._request(
            "PATCH",
            f"{base}/hooks/{_seg(params['hook_id'])}",
            credentials,
            json=_pick(
                params, "config", "events", "add_events", "remove_events", "active"
            ),
        )
        return {"repo_webhook": _compact(data)}

    def _delete_repo_webhook(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id")
        self._request(
            "DELETE",
            f"{base}/hooks/{_seg(params['hook_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_repo_webhook_config(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id")
        data = self._request(
            "GET",
            f"{base}/hooks/{_seg(params['hook_id'])}/config",
            credentials,
        )
        return {"repo_webhook_config": _compact(data)}

    def _update_repo_webhook_config(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id")
        data = self._request(
            "PATCH",
            f"{base}/hooks/{_seg(params['hook_id'])}/config",
            credentials,
            json=_pick(params, "url", "content_type", "secret", "insecure_ssl"),
        )
        return {"repo_webhook_config": _compact(data)}

    def _list_repo_webhook_deliveries(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id")
        data = self._request(
            "GET",
            f"{base}/hooks/{_seg(params['hook_id'])}/deliveries",
            credentials,
            params=_query(params, "cursor", "status"),
        )
        return {"repo_webhook_deliveries": _compact(data)}

    def _get_repo_webhook_delivery(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id", "delivery_id")
        data = self._request(
            "GET",
            f"{base}/hooks/{_seg(params['hook_id'])}/deliveries/{_seg(params['delivery_id'])}",
            credentials,
        )
        return {"repo_webhook_delivery": _compact(data)}

    def _redeliver_repo_webhook_delivery(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id", "delivery_id")
        data = self._request(
            "POST",
            f"{base}/hooks/{_seg(params['hook_id'])}/deliveries/{_seg(params['delivery_id'])}/attempts",
            credentials,
        )
        return {"repo_webhook_delivery": _compact(data)}

    def _ping_repo_webhook(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id")
        self._request(
            "POST",
            f"{base}/hooks/{_seg(params['hook_id'])}/pings",
            credentials,
        )
        return {"ok": True}

    def _test_push_repo_webhook(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "hook_id")
        self._request(
            "POST",
            f"{base}/hooks/{_seg(params['hook_id'])}/tests",
            credentials,
        )
        return {"ok": True}

    def _check_immutable_releases(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/immutable-releases",
            credentials,
        )
        return {"immutable_releases": _compact(data)}

    def _enable_immutable_releases(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/immutable-releases",
            credentials,
        )
        return {"ok": True}

    def _disable_immutable_releases(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "DELETE",
            f"{base}/immutable-releases",
            credentials,
        )
        return {"deleted": True}

    def _list_repo_issue_types(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/issue-types",
            credentials,
        )
        return {"repo_issue_types": _compact(data)}

    def _list_deploy_keys(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/keys",
            credentials,
            params=_query(params),
        )
        return {"deploy_keys": _compact(data)}

    def _create_deploy_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "key")
        data = self._request(
            "POST",
            f"{base}/keys",
            credentials,
            json=_pick(params, "title", "key", "read_only"),
        )
        return {"deploy_key": _compact(data)}

    def _get_deploy_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "key_id")
        data = self._request(
            "GET",
            f"{base}/keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"deploy_key": _compact(data)}

    def _delete_deploy_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "key_id")
        self._request(
            "DELETE",
            f"{base}/keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_pages_site(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/pages",
            credentials,
        )
        return {"pages_site": _compact(data)}

    def _create_pages_site(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "POST",
            f"{base}/pages",
            credentials,
            json=_pick(params, "build_type", "source"),
        )
        return {"pages_site": _compact(data)}

    def _update_pages_site(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/pages",
            credentials,
            json=_pick(params, "cname", "https_enforced", "build_type", "source"),
        )
        return {"ok": True}

    def _delete_pages_site(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "DELETE",
            f"{base}/pages",
            credentials,
        )
        return {"deleted": True}

    def _list_pages_builds(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/pages/builds",
            credentials,
            params=_query(params),
        )
        return {"pages_builds": _compact(data)}

    def _request_pages_build(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "POST",
            f"{base}/pages/builds",
            credentials,
        )
        return {"pages_build": _compact(data)}

    def _get_latest_pages_build(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/pages/builds/latest",
            credentials,
        )
        return {"latest_pages_build": _compact(data)}

    def _get_pages_build(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "build_id")
        data = self._request(
            "GET",
            f"{base}/pages/builds/{_seg(params['build_id'])}",
            credentials,
        )
        return {"pages_build": _compact(data)}

    def _create_pages_deployment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "pages_build_version", "oidc_token")
        data = self._request(
            "POST",
            f"{base}/pages/deployments",
            credentials,
            json=_pick(
                params,
                "artifact_id",
                "artifact_url",
                "environment",
                "pages_build_version",
                "oidc_token",
            ),
        )
        return {"pages_deployment": _compact(data)}

    def _get_pages_deployment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "pages_deployment_id")
        data = self._request(
            "GET",
            f"{base}/pages/deployments/{_seg(params['pages_deployment_id'])}",
            credentials,
        )
        return {"pages_deployment": _compact(data)}

    def _cancel_pages_deployment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "pages_deployment_id")
        self._request(
            "POST",
            f"{base}/pages/deployments/{_seg(params['pages_deployment_id'])}/cancel",
            credentials,
        )
        return {"ok": True}

    def _get_pages_health_check(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/pages/health",
            credentials,
        )
        return {"pages_health_check": _compact(data)}

    def _check_private_vulnerability_reporting(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/private-vulnerability-reporting",
            credentials,
        )
        return {"private_vulnerability_reporting": _compact(data)}

    def _enable_private_vulnerability_reporting(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/private-vulnerability-reporting",
            credentials,
        )
        return {"ok": True}

    def _disable_private_vulnerability_reporting(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        self._request(
            "DELETE",
            f"{base}/private-vulnerability-reporting",
            credentials,
        )
        return {"deleted": True}

    def _get_repo_custom_property_values(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/properties/values",
            credentials,
        )
        return {"repo_custom_property_values": _compact(data)}

    def _put_repo_custom_property_values(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "properties")
        self._request(
            "PATCH",
            f"{base}/properties/values",
            credentials,
            json=_pick(params, "properties"),
        )
        return {"ok": True}

    def _get_branch_rules(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "branch")
        data = self._request(
            "GET",
            f"{base}/rules/branches/{_multi_seg(params['branch'])}",
            credentials,
            params=_query(params),
        )
        return {"branch_rules": _compact(data)}

    def _list_repo_rulesets(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/rulesets",
            credentials,
            params=_query(params, "includes_parents", "targets"),
        )
        return {"repo_rulesets": _compact(data)}

    def _create_repo_ruleset(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name", "enforcement")
        data = self._request(
            "POST",
            f"{base}/rulesets",
            credentials,
            json=_pick(
                params,
                "name",
                "target",
                "enforcement",
                "bypass_actors",
                "conditions",
                "rules",
            ),
        )
        return {"repo_ruleset": _compact(data)}

    def _list_repo_rule_suites(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/rulesets/rule-suites",
            credentials,
            params=_query(
                params,
                "ref",
                "time_period",
                "actor_name",
                "rule_suite_result",
                "evaluate_status",
            ),
        )
        return {"repo_rule_suites": _compact(data)}

    def _get_repo_rule_suite(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "rule_suite_id")
        data = self._request(
            "GET",
            f"{base}/rulesets/rule-suites/{_seg(params['rule_suite_id'])}",
            credentials,
            params=_query(params, "include_metadata"),
        )
        return {"repo_rule_suite": _compact(data)}

    def _get_repo_ruleset(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ruleset_id")
        data = self._request(
            "GET",
            f"{base}/rulesets/{_seg(params['ruleset_id'])}",
            credentials,
            params=_query(params, "includes_parents"),
        )
        return {"repo_ruleset": _compact(data)}

    def _update_repo_ruleset(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ruleset_id")
        data = self._request(
            "PUT",
            f"{base}/rulesets/{_seg(params['ruleset_id'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "target",
                "enforcement",
                "bypass_actors",
                "conditions",
                "rules",
            ),
        )
        return {"repo_ruleset": _compact(data)}

    def _delete_repo_ruleset(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ruleset_id")
        self._request(
            "DELETE",
            f"{base}/rulesets/{_seg(params['ruleset_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_repo_ruleset_history(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ruleset_id")
        data = self._request(
            "GET",
            f"{base}/rulesets/{_seg(params['ruleset_id'])}/history",
            credentials,
            params=_query(params),
        )
        return {"repo_ruleset_history": _compact(data)}

    def _get_repo_ruleset_version(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ruleset_id", "version_id")
        data = self._request(
            "GET",
            f"{base}/rulesets/{_seg(params['ruleset_id'])}/history/{_seg(params['version_id'])}",
            credentials,
        )
        return {"repo_ruleset_version": _compact(data)}

    def _get_code_frequency_stats(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/stats/code_frequency",
            credentials,
        )
        return {"code_frequency_stats": _compact(data)}

    def _get_commit_activity_stats(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/stats/commit_activity",
            credentials,
        )
        return {"commit_activity_stats": _compact(data)}

    def _get_contributors_stats(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/stats/contributors",
            credentials,
        )
        return {"contributors_stats": _compact(data)}

    def _get_participation_stats(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/stats/participation",
            credentials,
        )
        return {"participation_stats": _compact(data)}

    def _get_punch_card_stats(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/stats/punch_card",
            credentials,
        )
        return {"punch_card_stats": _compact(data)}

    def _get_repo_clones(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/traffic/clones",
            credentials,
            params=_query(params, "per"),
        )
        return {"repo_clones": _compact(data)}

    def _list_repo_top_paths(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/traffic/popular/paths",
            credentials,
        )
        return {"repo_top_paths": _compact(data)}

    def _list_repo_top_referrers(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/traffic/popular/referrers",
            credentials,
        )
        return {"repo_top_referrers": _compact(data)}

    def _get_repo_views(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/traffic/views",
            credentials,
            params=_query(params, "per"),
        )
        return {"repo_views": _compact(data)}

    def _check_vulnerability_alerts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        enabled = self._check(f"{base}/vulnerability-alerts", credentials)
        return {"enabled": enabled}

    def _enable_vulnerability_alerts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/vulnerability-alerts",
            credentials,
        )
        return {"ok": True}

    def _disable_vulnerability_alerts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "DELETE",
            f"{base}/vulnerability-alerts",
            credentials,
        )
        return {"deleted": True}

    # --- Issues, pulls, and stars: pins, artifacts, fields, stacks -----------------

    def _pin_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id")
        data = self._request(
            "PUT",
            f"{base}/issues/comments/{_seg(params['comment_id'])}/pin",
            credentials,
        )
        return {"comment": _compact(data)}

    def _unpin_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "comment_id")
        self._request(
            "DELETE",
            f"{base}/issues/comments/{_seg(params['comment_id'])}/pin",
            credentials,
        )
        return {"deleted": True}

    def _list_issue_artifacts(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['issue_number'])}/artifacts",
            credentials,
            params=_query(params, "type"),
        )
        return {"issue_artifacts": _compact(data)}

    def _create_issue_artifact(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "name", "body")
        data = self._request(
            "POST",
            f"{base}/issues/{_seg(params['issue_number'])}/artifacts",
            credentials,
            json=_pick(params, "type", "name", "body"),
        )
        return {"issue_artifact": _compact(data)}

    def _get_issue_artifact(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "artifact_number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['issue_number'])}/artifacts/{_seg(params['artifact_number'])}",
            credentials,
        )
        return {"issue_artifact": _compact(data)}

    def _update_issue_artifact(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "artifact_number")
        data = self._request(
            "PATCH",
            f"{base}/issues/{_seg(params['issue_number'])}/artifacts/{_seg(params['artifact_number'])}",
            credentials,
            json=_pick(params, "name", "body"),
        )
        return {"issue_artifact": _compact(data)}

    def _delete_issue_artifact(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "artifact_number")
        self._request(
            "DELETE",
            f"{base}/issues/{_seg(params['issue_number'])}/artifacts/{_seg(params['artifact_number'])}",
            credentials,
        )
        return {"deleted": True}

    def _check_user_can_be_assigned_to_issue(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "assignee")
        ok = self._check(
            f"{base}/issues/{_seg(params['issue_number'])}"
            f"/assignees/{_seg(params['assignee'])}",
            credentials,
        )
        return {"assignee": params["assignee"], "assignable": ok}

    def _list_issue_field_values_for_issue(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['issue_number'])}/issue-field-values",
            credentials,
            params=_query(params),
        )
        return {"issue_field_values_for_issue": _compact(data)}

    def _add_issue_field_values(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number")
        data = self._request(
            "POST",
            f"{base}/issues/{_seg(params['issue_number'])}/issue-field-values",
            credentials,
            json=_pick(params, "issue_field_values"),
        )
        return {"issue_field_values": _compact(data)}

    def _set_issue_field_values(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number")
        data = self._request(
            "PUT",
            f"{base}/issues/{_seg(params['issue_number'])}/issue-field-values",
            credentials,
            json=_pick(params, "issue_field_values"),
        )
        return {"issue_field_values": _compact(data)}

    def _delete_issue_field_value(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "issue_field_id")
        self._request(
            "DELETE",
            f"{base}/issues/{_seg(params['issue_number'])}/issue-field-values/{_seg(params['issue_field_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_relates_to(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['issue_number'])}/relates_to",
            credentials,
            params=_query(params),
        )
        return {"relates_to": _compact(data)}

    def _add_relates_to(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "issue_id")
        data = self._request(
            "POST",
            f"{base}/issues/{_seg(params['issue_number'])}/relates_to",
            credentials,
            json=_pick(params, "issue_id"),
        )
        return {"relates_to": _compact(data)}

    def _remove_relates_to(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "issue_id")
        data = self._request(
            "DELETE",
            f"{base}/issues/{_seg(params['issue_number'])}/relates_to/{_seg(params['issue_id'])}",
            credentials,
        )
        return {"relates_to": _compact(data)}

    def _list_suggestions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number")
        data = self._request(
            "GET",
            f"{base}/issues/{_seg(params['issue_number'])}/suggestions",
            credentials,
            params=_query(params, "state", "action"),
        )
        return {"suggestions": _compact(data)}

    def _approve_suggestion(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "suggestion_id")
        data = self._request(
            "POST",
            f"{base}/issues/{_seg(params['issue_number'])}/suggestions/{_seg(params['suggestion_id'])}/approve",
            credentials,
        )
        return {"suggestion": _compact(data)}

    def _dismiss_suggestion(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "issue_number", "suggestion_id")
        data = self._request(
            "POST",
            f"{base}/issues/{_seg(params['issue_number'])}/suggestions/{_seg(params['suggestion_id'])}/dismiss",
            credentials,
        )
        return {"suggestion": _compact(data)}

    def _merge_async(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "pull_number")
        data = self._request(
            "PUT",
            f"{base}/pulls/{_seg(params['pull_number'])}/merge-async",
            credentials,
            json=_pick(
                params,
                "commit_title",
                "commit_message",
                "sha",
                "merge_method",
                "merge_action",
                "bypass_rules",
            ),
        )
        return {"async": _compact(data)}

    def _get_merge_async_result(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "pull_number", "uuid")
        data = self._request(
            "GET",
            f"{base}/pulls/{_seg(params['pull_number'])}/merge-async/{_seg(params['uuid'])}",
            credentials,
        )
        return {"merge_async_result": _compact(data)}

    def _rerequest_reviewers(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "pull_number")
        data = self._request(
            "POST",
            f"{base}/pulls/{_seg(params['pull_number'])}/requested_reviewers/rerequest",
            credentials,
            json=_pick(params, "reviewers", "team_reviewers"),
        )
        return {"reviewers": _compact(data)}

    def _list_pull_stacks(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/stacks",
            credentials,
            params=_query(params, "pull_request"),
        )
        return {"pull_stacks": _compact(data)}

    def _create_pull_stack(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "pull_requests")
        data = self._request(
            "POST",
            f"{base}/stacks",
            credentials,
            json=_pick(params, "pull_requests"),
        )
        return {"pull_stack": _compact(data)}

    def _get_pull_stack(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "stack_number")
        data = self._request(
            "GET",
            f"{base}/stacks/{_seg(params['stack_number'])}",
            credentials,
        )
        return {"pull_stack": _compact(data)}

    def _add_to_pull_stack(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "stack_number", "pull_requests")
        data = self._request(
            "POST",
            f"{base}/stacks/{_seg(params['stack_number'])}/add",
            credentials,
            json=_pick(params, "pull_requests"),
        )
        return {"to_pull_stack": _compact(data)}

    def _unstack_pull(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "stack_number")
        data = self._request(
            "POST",
            f"{base}/stacks/{_seg(params['stack_number'])}/unstack",
            credentials,
        )
        return {"pull": _compact(data)}

    def _get_stargazer_count(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/stargazers/count",
            credentials,
        )
        return {"stargazer_count": _compact(data)}

    def _get_stargazer_history(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/stargazers/history",
            credentials,
            params=_query(params),
        )
        return {"stargazer_history": _compact(data)}

    def _list_my_issues(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/issues",
            credentials,
            params=_query(
                params, "filter", "state", "labels", "sort", "direction", "since"
            ),
        )
        return {"issues": _compact(data)}

    # --- Actions: permissions, runners, org and environment secrets ----------------

    def _get_actions_cache_retention_limit_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['org'])}/actions/cache/retention-limit",
            credentials,
        )
        return {"actions_cache_retention_limit": _compact(data)}

    def _set_actions_cache_retention_limit_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        self._request(
            "PUT",
            f"/organizations/{_seg(params['org'])}/actions/cache/retention-limit",
            credentials,
            json=_pick(params, "max_cache_retention_days"),
        )
        return {"ok": True}

    def _get_actions_cache_storage_limit_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['org'])}/actions/cache/storage-limit",
            credentials,
        )
        return {"actions_cache_storage_limit": _compact(data)}

    def _set_actions_cache_storage_limit_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        self._request(
            "PUT",
            f"/organizations/{_seg(params['org'])}/actions/cache/storage-limit",
            credentials,
            json=_pick(params, "max_cache_size_gb"),
        )
        return {"ok": True}

    def _get_actions_cache_usage_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/cache/usage",
            credentials,
        )
        return {"actions_cache_usage": _compact(data)}

    def _get_actions_cache_usage_by_repo_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/cache/usage-by-repository",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _list_hosted_runners_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_hosted_runner_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "image", "size", "runner_group_id")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners",
            credentials,
            json=_pick(
                params,
                "name",
                "image",
                "size",
                "runner_group_id",
                "maximum_runners",
                "enable_static_ip",
                "image_gen",
            ),
        )
        return {"hosted_runner": _compact(data)}

    def _list_custom_images_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/images/custom",
            credentials,
        )
        return _compact(data)

    def _get_custom_image_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "image_definition_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/images/custom/{_seg(params['image_definition_id'])}",
            credentials,
        )
        return {"custom_image": _compact(data)}

    def _delete_custom_image_from_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "image_definition_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/images/custom/{_seg(params['image_definition_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_custom_image_versions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "image_definition_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/images/custom/{_seg(params['image_definition_id'])}/versions",
            credentials,
        )
        return _compact(data)

    def _get_custom_image_version_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "image_definition_id", "version")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/images/custom/{_seg(params['image_definition_id'])}/versions/{_seg(params['version'])}",
            credentials,
        )
        return {"custom_image_version": _compact(data)}

    def _delete_custom_image_version_from_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "image_definition_id", "version")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/images/custom/{_seg(params['image_definition_id'])}/versions/{_seg(params['version'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_hosted_runners_github_owned_images_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/images/github-owned",
            credentials,
        )
        return _compact(data)

    def _get_hosted_runners_partner_images_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/images/partner",
            credentials,
        )
        return _compact(data)

    def _get_hosted_runners_limits_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/limits",
            credentials,
        )
        return {"hosted_runners_limits": _compact(data)}

    def _get_hosted_runners_machine_specs_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/machine-sizes",
            credentials,
        )
        return _compact(data)

    def _get_hosted_runners_platforms_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/platforms",
            credentials,
        )
        return _compact(data)

    def _get_hosted_runner_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hosted_runner_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/{_seg(params['hosted_runner_id'])}",
            credentials,
        )
        return {"hosted_runner": _compact(data)}

    def _update_hosted_runner_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hosted_runner_id")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/{_seg(params['hosted_runner_id'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "runner_group_id",
                "maximum_runners",
                "enable_static_ip",
                "size",
                "image_source",
                "image_id",
                "image_version",
                "image_gen",
            ),
        )
        return {"hosted_runner": _compact(data)}

    def _delete_hosted_runner_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hosted_runner_id")
        data = self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/hosted-runners/{_seg(params['hosted_runner_id'])}",
            credentials,
        )
        return {"hosted_runner": _compact(data)}

    def _list_oidc_custom_property_inclusions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/oidc/customization/properties/repo",
            credentials,
        )
        return {"oidc_custom_property_inclusions": _compact(data)}

    def _create_oidc_custom_property_inclusion_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "custom_property_name")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/actions/oidc/customization/properties/repo",
            credentials,
            json=_pick(params, "custom_property_name"),
        )
        return {"oidc_custom_property_inclusion": _compact(data)}

    def _delete_oidc_custom_property_inclusion_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "custom_property_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/oidc/customization/properties/repo/{_seg(params['custom_property_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_oidc_custom_sub_template_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/oidc/customization/sub",
            credentials,
        )
        return {"oidc_custom_sub_template": _compact(data)}

    def _update_oidc_custom_sub_template_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/oidc/customization/sub",
            credentials,
            json=_pick(params, "include_claim_keys", "use_immutable_subject"),
        )
        return {"oidc_custom_sub_template": _compact(data)}

    def _get_actions_permissions_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions",
            credentials,
        )
        return {"actions_permissions": _compact(data)}

    def _set_actions_permissions_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "enabled_repositories")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions",
            credentials,
            json=_pick(
                params,
                "enabled_repositories",
                "allowed_actions",
                "sha_pinning_required",
            ),
        )
        return {"ok": True}

    def _get_artifact_and_log_retention_settings_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions/artifact-and-log-retention",
            credentials,
        )
        return {"artifact_and_log_retention_settings": _compact(data)}

    def _set_artifact_and_log_retention_settings_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "days")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/artifact-and-log-retention",
            credentials,
            json=_pick(params, "days"),
        )
        return {"ok": True}

    def _get_fork_pr_contributor_approval_permissions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions/fork-pr-contributor-approval",
            credentials,
        )
        return {"fork_pr_contributor_approval_permissions": _compact(data)}

    def _set_fork_pr_contributor_approval_permissions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "approval_policy")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/fork-pr-contributor-approval",
            credentials,
            json=_pick(params, "approval_policy"),
        )
        return {"ok": True}

    def _get_private_repo_fork_pr_workflows_settings_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions/fork-pr-workflows-private-repos",
            credentials,
        )
        return {"private_repo_fork_pr_workflows_settings": _compact(data)}

    def _set_private_repo_fork_pr_workflows_settings_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "run_workflows_from_fork_pull_requests")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/fork-pr-workflows-private-repos",
            credentials,
            json=_pick(
                params,
                "run_workflows_from_fork_pull_requests",
                "send_write_tokens_to_workflows",
                "send_secrets_and_variables",
                "require_approval_for_fork_pr_workflows",
            ),
        )
        return {"ok": True}

    def _list_selected_repositories_enabled_actions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_selected_repositories_enabled_actions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _enable_selected_repository_actions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _disable_selected_repository_actions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/permissions/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_allowed_actions_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions/selected-actions",
            credentials,
        )
        return {"allowed_actions": _compact(data)}

    def _set_allowed_actions_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/selected-actions",
            credentials,
            json=_pick(
                params, "github_owned_allowed", "verified_allowed", "patterns_allowed"
            ),
        )
        return {"ok": True}

    def _get_self_hosted_runners_permissions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions/self-hosted-runners",
            credentials,
        )
        return {"self_hosted_runners_permissions": _compact(data)}

    def _set_self_hosted_runners_permissions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "enabled_repositories")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/self-hosted-runners",
            credentials,
            json=_pick(params, "enabled_repositories"),
        )
        return {"ok": True}

    def _list_selected_repositories_self_hosted_runners_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions/self-hosted-runners/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_selected_repositories_self_hosted_runners_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/self-hosted-runners/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _enable_selected_repository_self_hosted_runners_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/self-hosted-runners/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _disable_selected_repository_self_hosted_runners_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/permissions/self-hosted-runners/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_actions_default_workflow_permissions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/permissions/workflow",
            credentials,
        )
        return {"actions_default_workflow_permissions": _compact(data)}

    def _set_actions_default_workflow_permissions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/permissions/workflow",
            credentials,
            json=_pick(
                params,
                "default_workflow_permissions",
                "can_approve_pull_request_reviews",
            ),
        )
        return {"ok": True}

    def _get_org_actions_policies(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/policies",
            credentials,
            params=_query(params, "has_parents"),
        )
        return _compact(data)

    def _create_org_actions_policy(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "enforcement")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/actions/policies",
            credentials,
            json=_pick(params, "name", "enforcement", "conditions", "rules"),
        )
        return {"org_actions_policy": _compact(data)}

    def _get_org_actions_policy(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "policy_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/policies/{_seg(params['policy_id'])}",
            credentials,
        )
        return {"org_actions_policy": _compact(data)}

    def _update_org_actions_policy(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "policy_id")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/policies/{_seg(params['policy_id'])}",
            credentials,
            json=_pick(params, "name", "enforcement", "conditions", "rules"),
        )
        return {"org_actions_policy": _compact(data)}

    def _delete_org_actions_policy(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "policy_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/policies/{_seg(params['policy_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_self_hosted_runner_groups_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups",
            credentials,
            params=_query(params, "visible_to_repository"),
        )
        return _compact(data)

    def _create_self_hosted_runner_group_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups",
            credentials,
            json=_pick(
                params,
                "name",
                "visibility",
                "selected_repository_ids",
                "runners",
                "allows_public_repositories",
                "restricted_to_workflows",
                "selected_workflows",
                "network_configuration_id",
            ),
        )
        return {"self_hosted_runner_group": _compact(data)}

    def _get_self_hosted_runner_group_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}",
            credentials,
        )
        return {"self_hosted_runner_group": _compact(data)}

    def _update_self_hosted_runner_group_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id", "name")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "visibility",
                "allows_public_repositories",
                "restricted_to_workflows",
                "selected_workflows",
                "network_configuration_id",
            ),
        )
        return {"self_hosted_runner_group": _compact(data)}

    def _delete_self_hosted_runner_group_from_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_github_hosted_runners_in_group_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/hosted-runners",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _list_repo_access_to_self_hosted_runner_group_in_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_repo_access_to_self_hosted_runner_group_in_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _add_repo_access_to_self_hosted_runner_group_in_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_repo_access_to_self_hosted_runner_group_in_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_self_hosted_runners_in_group_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/runners",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_self_hosted_runners_in_group_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id", "runners")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/runners",
            credentials,
            json=_pick(params, "runners"),
        )
        return {"ok": True}

    def _add_self_hosted_runner_to_group_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id", "runner_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/runners/{_seg(params['runner_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_self_hosted_runner_from_group_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_group_id", "runner_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/runner-groups/{_seg(params['runner_group_id'])}/runners/{_seg(params['runner_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_self_hosted_runners_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runners",
            credentials,
            params=_query(params, "name"),
        )
        return _compact(data)

    def _get_runner_version_deprecation_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "version")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runners/deprecations/{_seg(params['version'])}",
            credentials,
        )
        return {"runner_version_deprecation": _compact(data)}

    def _list_runner_applications_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runners/downloads",
            credentials,
        )
        return {"runner_applications": _compact(data)}

    def _get_self_hosted_runner_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "runner_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runners/{_seg(params['runner_id'])}",
            credentials,
        )
        return {"self_hosted_runner": _compact(data)}

    def _delete_self_hosted_runner_from_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/runners/{_seg(params['runner_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_labels_for_self_hosted_runner_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/runners/{_seg(params['runner_id'])}/labels",
            credentials,
        )
        return _compact(data)

    def _add_custom_labels_to_self_hosted_runner_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_id", "labels")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/actions/runners/{_seg(params['runner_id'])}/labels",
            credentials,
            json=_pick(params, "labels"),
        )
        return _compact(data)

    def _set_custom_labels_for_self_hosted_runner_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_id", "labels")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/runners/{_seg(params['runner_id'])}/labels",
            credentials,
            json=_pick(params, "labels"),
        )
        return _compact(data)

    def _remove_all_custom_labels_from_self_hosted_runner_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_id")
        data = self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/runners/{_seg(params['runner_id'])}/labels",
            credentials,
        )
        return _compact(data)

    def _remove_custom_label_from_self_hosted_runner_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "runner_id", "name")
        data = self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/runners/{_seg(params['runner_id'])}/labels/{_seg(params['name'])}",
            credentials,
        )
        return _compact(data)

    def _list_org_secrets(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_org_public_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/secrets/public-key",
            credentials,
        )
        return {"org_public_key": _compact(data)}

    def _get_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"org_secret": _compact(data)}

    def _put_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name", "encrypted_value", "key_id", "visibility")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(
                params,
                "encrypted_value",
                "key_id",
                "visibility",
                "selected_repository_ids",
            ),
        )
        return {"org_secret": _compact(data)}

    def _delete_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_selected_repos_for_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_selected_repos_for_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _add_selected_repo_to_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_selected_repo_from_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_variables(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/variables",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_org_variable(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "value", "visibility")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/actions/variables",
            credentials,
            json=_pick(
                params, "name", "value", "visibility", "selected_repository_ids"
            ),
        )
        return {"org_variable": _compact(data)}

    def _get_org_variable(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/variables/{_seg(params['name'])}",
            credentials,
        )
        return {"org_variable": _compact(data)}

    def _update_org_variable(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name")
        body = _pick(params, "value", "visibility", "selected_repository_ids")
        if params.get("new_name") is not None:
            body["name"] = params["new_name"]
        self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/actions/variables/{_seg(params['name'])}",
            credentials,
            json=body,
        )
        return {"ok": True}

    def _delete_org_variable(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/variables/{_seg(params['name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_selected_repos_for_org_variable(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/actions/variables/{_seg(params['name'])}/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_selected_repos_for_org_variable(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/variables/{_seg(params['name'])}/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _add_selected_repo_to_org_variable(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/actions/variables/{_seg(params['name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_selected_repo_from_org_variable(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/actions/variables/{_seg(params['name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_actions_cache_retention_limit_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/cache/retention-limit",
            credentials,
        )
        return {"actions_cache_retention_limit": _compact(data)}

    def _set_actions_cache_retention_limit_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/actions/cache/retention-limit",
            credentials,
            json=_pick(params, "max_cache_retention_days"),
        )
        return {"ok": True}

    def _get_actions_cache_storage_limit_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/cache/storage-limit",
            credentials,
        )
        return {"actions_cache_storage_limit": _compact(data)}

    def _set_actions_cache_storage_limit_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/actions/cache/storage-limit",
            credentials,
            json=_pick(params, "max_cache_size_gb"),
        )
        return {"ok": True}

    def _list_concurrency_groups_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/concurrency_groups",
            credentials,
            params=_query(params, "after"),
        )
        return _compact(data)

    def _get_concurrency_group_for_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "concurrency_group_name")
        data = self._request(
            "GET",
            f"{base}/actions/concurrency_groups/{_seg(params['concurrency_group_name'])}",
            credentials,
            params=_query(params, "ahead_of_run", "ahead_of_job"),
        )
        return _compact(data)

    def _get_custom_oidc_sub_claim_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/oidc/customization/sub",
            credentials,
        )
        return {"custom_oidc_sub_claim": _compact(data)}

    def _set_custom_oidc_sub_claim_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "use_default")
        data = self._request(
            "PUT",
            f"{base}/actions/oidc/customization/sub",
            credentials,
            json=_pick(
                params, "use_default", "include_claim_keys", "use_immutable_subject"
            ),
        )
        return {"custom_oidc_sub_claim": _compact(data)}

    def _list_repo_organization_secrets(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/organization-secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _list_repo_organization_variables(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/organization-variables",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_actions_permissions_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/permissions",
            credentials,
        )
        return {"actions_permissions": _compact(data)}

    def _set_actions_permissions_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "enabled")
        self._request(
            "PUT",
            f"{base}/actions/permissions",
            credentials,
            json=_pick(params, "enabled", "allowed_actions", "sha_pinning_required"),
        )
        return {"ok": True}

    def _get_workflow_access_to_for_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/permissions/access",
            credentials,
        )
        return {"workflow_access_to": _compact(data)}

    def _set_workflow_access_to_for_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "access_level")
        self._request(
            "PUT",
            f"{base}/actions/permissions/access",
            credentials,
            json=_pick(params, "access_level"),
        )
        return {"ok": True}

    def _get_artifact_and_log_retention_settings_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/permissions/artifact-and-log-retention",
            credentials,
        )
        return {"artifact_and_log_retention_settings": _compact(data)}

    def _set_artifact_and_log_retention_settings_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "days")
        self._request(
            "PUT",
            f"{base}/actions/permissions/artifact-and-log-retention",
            credentials,
            json=_pick(params, "days"),
        )
        return {"ok": True}

    def _get_fork_pr_contributor_approval_permissions_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/permissions/fork-pr-contributor-approval",
            credentials,
        )
        return {"fork_pr_contributor_approval_permissions": _compact(data)}

    def _set_fork_pr_contributor_approval_permissions_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "approval_policy")
        self._request(
            "PUT",
            f"{base}/actions/permissions/fork-pr-contributor-approval",
            credentials,
            json=_pick(params, "approval_policy"),
        )
        return {"ok": True}

    def _get_private_repo_fork_pr_workflows_settings_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/permissions/fork-pr-workflows-private-repos",
            credentials,
        )
        return {"private_repo_fork_pr_workflows_settings": _compact(data)}

    def _set_private_repo_fork_pr_workflows_settings_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "run_workflows_from_fork_pull_requests")
        self._request(
            "PUT",
            f"{base}/actions/permissions/fork-pr-workflows-private-repos",
            credentials,
            json=_pick(
                params,
                "run_workflows_from_fork_pull_requests",
                "send_write_tokens_to_workflows",
                "send_secrets_and_variables",
                "require_approval_for_fork_pr_workflows",
            ),
        )
        return {"ok": True}

    def _get_allowed_actions_for_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/permissions/selected-actions",
            credentials,
        )
        return {"allowed_actions": _compact(data)}

    def _set_allowed_actions_for_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/actions/permissions/selected-actions",
            credentials,
            json=_pick(
                params, "github_owned_allowed", "verified_allowed", "patterns_allowed"
            ),
        )
        return {"ok": True}

    def _get_actions_default_workflow_permissions_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/permissions/workflow",
            credentials,
        )
        return {"actions_default_workflow_permissions": _compact(data)}

    def _set_actions_default_workflow_permissions_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        self._request(
            "PUT",
            f"{base}/actions/permissions/workflow",
            credentials,
            json=_pick(
                params,
                "default_workflow_permissions",
                "can_approve_pull_request_reviews",
            ),
        )
        return {"ok": True}

    def _get_repo_actions_policies(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/policies",
            credentials,
            params=_query(params, "has_parents"),
        )
        return _compact(data)

    def _create_repo_actions_policy(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name", "enforcement")
        data = self._request(
            "POST",
            f"{base}/actions/policies",
            credentials,
            json=_pick(params, "name", "enforcement", "conditions", "rules"),
        )
        return {"repo_actions_policy": _compact(data)}

    def _get_repo_actions_policy(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "policy_id")
        data = self._request(
            "GET",
            f"{base}/actions/policies/{_seg(params['policy_id'])}",
            credentials,
        )
        return {"repo_actions_policy": _compact(data)}

    def _update_repo_actions_policy(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "policy_id")
        data = self._request(
            "PUT",
            f"{base}/actions/policies/{_seg(params['policy_id'])}",
            credentials,
            json=_pick(params, "name", "enforcement", "conditions", "rules"),
        )
        return {"repo_actions_policy": _compact(data)}

    def _delete_repo_actions_policy(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "policy_id")
        self._request(
            "DELETE",
            f"{base}/actions/policies/{_seg(params['policy_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_self_hosted_runners_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/runners",
            credentials,
            params=_query(params, "name"),
        )
        return _compact(data)

    def _get_runner_version_deprecation_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "version")
        data = self._request(
            "GET",
            f"{base}/actions/runners/deprecations/{_seg(params['version'])}",
            credentials,
        )
        return {"runner_version_deprecation": _compact(data)}

    def _list_runner_applications_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/actions/runners/downloads",
            credentials,
        )
        return {"runner_applications": _compact(data)}

    def _get_self_hosted_runner_for_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "runner_id")
        data = self._request(
            "GET",
            f"{base}/actions/runners/{_seg(params['runner_id'])}",
            credentials,
        )
        return {"self_hosted_runner": _compact(data)}

    def _delete_self_hosted_runner_from_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "runner_id")
        self._request(
            "DELETE",
            f"{base}/actions/runners/{_seg(params['runner_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_labels_for_self_hosted_runner_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "runner_id")
        data = self._request(
            "GET",
            f"{base}/actions/runners/{_seg(params['runner_id'])}/labels",
            credentials,
        )
        return _compact(data)

    def _add_custom_labels_to_self_hosted_runner_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "runner_id", "labels")
        data = self._request(
            "POST",
            f"{base}/actions/runners/{_seg(params['runner_id'])}/labels",
            credentials,
            json=_pick(params, "labels"),
        )
        return _compact(data)

    def _set_custom_labels_for_self_hosted_runner_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "runner_id", "labels")
        data = self._request(
            "PUT",
            f"{base}/actions/runners/{_seg(params['runner_id'])}/labels",
            credentials,
            json=_pick(params, "labels"),
        )
        return _compact(data)

    def _remove_all_custom_labels_from_self_hosted_runner_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "runner_id")
        data = self._request(
            "DELETE",
            f"{base}/actions/runners/{_seg(params['runner_id'])}/labels",
            credentials,
        )
        return _compact(data)

    def _remove_custom_label_from_self_hosted_runner_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "runner_id", "name")
        data = self._request(
            "DELETE",
            f"{base}/actions/runners/{_seg(params['runner_id'])}/labels/{_seg(params['name'])}",
            credentials,
        )
        return _compact(data)

    def _list_concurrency_groups_for_workflow_run(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "run_id")
        data = self._request(
            "GET",
            f"{base}/actions/runs/{_seg(params['run_id'])}/concurrency_groups",
            credentials,
            params=_query(params, "before", "after"),
        )
        return _compact(data)

    def _review_custom_gates_for_run(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "run_id", "environment_name")
        self._request(
            "POST",
            f"{base}/actions/runs/{_seg(params['run_id'])}/deployment_protection_rule",
            credentials,
            json=_pick(params, "environment_name", "comment", "state"),
        )
        return {"ok": True}

    def _get_workflow_run_usage(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "run_id")
        data = self._request(
            "GET",
            f"{base}/actions/runs/{_seg(params['run_id'])}/timing",
            credentials,
        )
        return {"workflow_run_usage": _compact(data)}

    def _get_workflow_usage(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "workflow_id")
        data = self._request(
            "GET",
            f"{base}/actions/workflows/{_seg(params['workflow_id'])}/timing",
            credentials,
        )
        return {"workflow_usage": _compact(data)}

    def _list_environment_secrets(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_environment_public_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/secrets/public-key",
            credentials,
        )
        return {"environment_public_key": _compact(data)}

    def _get_environment_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "secret_name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"environment_secret": _compact(data)}

    def _put_environment_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "secret_name", "encrypted_value", "key_id")
        data = self._request(
            "PUT",
            f"{base}/environments/{_seg(params['environment_name'])}/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(params, "encrypted_value", "key_id"),
        )
        return {"environment_secret": _compact(data)}

    def _delete_environment_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "secret_name")
        self._request(
            "DELETE",
            f"{base}/environments/{_seg(params['environment_name'])}/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_environment_variables(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/variables",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_environment_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "name", "value")
        data = self._request(
            "POST",
            f"{base}/environments/{_seg(params['environment_name'])}/variables",
            credentials,
            json=_pick(params, "name", "value"),
        )
        return {"environment_variable": _compact(data)}

    def _get_environment_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "name")
        data = self._request(
            "GET",
            f"{base}/environments/{_seg(params['environment_name'])}/variables/{_seg(params['name'])}",
            credentials,
        )
        return {"environment_variable": _compact(data)}

    def _update_environment_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "name")
        body = _pick(params, "value")
        if params.get("new_name") is not None:
            body["name"] = params["new_name"]
        self._request(
            "PATCH",
            f"{base}/environments/{_seg(params['environment_name'])}/variables/{_seg(params['name'])}",
            credentials,
            json=body,
        )
        return {"ok": True}

    def _delete_environment_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "environment_name", "name")
        self._request(
            "DELETE",
            f"{base}/environments/{_seg(params['environment_name'])}/variables/{_seg(params['name'])}",
            credentials,
        )
        return {"deleted": True}

    # --- Orgs and teams: settings, members, roles, hooks, billing ------------------

    def _list_all_orgs(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/organizations",
            credentials,
            params=_query(params, "since"),
        )
        return {"all_orgs": _compact(data)}

    def _get_org_ai_credit_usage(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['org'])}/settings/billing/ai_credit/usage",
            credentials,
            params=_query(params, "year", "month", "day", "user", "model", "product"),
        )
        return {"org_ai_credit_usage": _compact(data)}

    def _list_org_budgets(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['org'])}/settings/billing/budgets",
            credentials,
            params=_query(params, "scope", "user"),
        )
        return _compact(data)

    def _create_org_budget(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "POST",
            f"/organizations/{_seg(params['org'])}/settings/billing/budgets",
            credentials,
            json=_pick(
                params,
                "budget_amount",
                "prevent_further_usage",
                "budget_alerting",
                "budget_scope",
                "budget_entity_name",
                "budget_type",
                "budget_product_sku",
                "user",
                "expires_at",
            ),
        )
        return {"org_budget": _compact(data)}

    def _get_org_budget(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "budget_id")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['org'])}/settings/billing/budgets/{_seg(params['budget_id'])}",
            credentials,
        )
        return {"org_budget": _compact(data)}

    def _update_org_budget(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "budget_id")
        data = self._request(
            "PATCH",
            f"/organizations/{_seg(params['org'])}/settings/billing/budgets/{_seg(params['budget_id'])}",
            credentials,
            json=_pick(
                params,
                "budget_amount",
                "prevent_further_usage",
                "budget_alerting",
                "expires_at",
            ),
        )
        return {"org_budget": _compact(data)}

    def _delete_org_budget(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "budget_id")
        data = self._request(
            "DELETE",
            f"/organizations/{_seg(params['org'])}/settings/billing/budgets/{_seg(params['budget_id'])}",
            credentials,
        )
        return {"org_budget": _compact(data)}

    def _get_org_premium_request_usage(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['org'])}/settings/billing/premium_request/usage",
            credentials,
            params=_query(params, "year", "month", "day", "user", "model", "product"),
        )
        return {"org_premium_request_usage": _compact(data)}

    def _get_org_billing_usage(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['org'])}/settings/billing/usage",
            credentials,
            params=_query(params, "year", "month", "day"),
        )
        return {"org_billing_usage": _compact(data)}

    def _get_org_billing_usage_summary(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/organizations/{_seg(params['org'])}/settings/billing/usage/summary",
            credentials,
            params=_query(
                params, "year", "month", "day", "repository", "product", "sku"
            ),
        )
        return {"org_billing_usage_summary": _compact(data)}

    def _update_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}",
            credentials,
            json=_pick(
                params,
                "billing_email",
                "company",
                "email",
                "twitter_username",
                "location",
                "name",
                "description",
                "has_organization_projects",
                "has_repository_projects",
                "default_repository_permission",
                "members_can_create_repositories",
                "members_can_create_internal_repositories",
                "members_can_create_private_repositories",
                "members_can_create_public_repositories",
                "members_allowed_repository_creation_type",
                "members_can_create_pages",
                "members_can_create_public_pages",
                "members_can_create_private_pages",
                "members_can_fork_private_repositories",
                "web_commit_signoff_required",
                "blog",
                "secret_scanning_push_protection_custom_link_enabled",
                "secret_scanning_push_protection_custom_link",
                "deploy_keys_enabled_for_repositories",
            ),
        )
        return {"org": _compact(data)}

    def _delete_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}",
            credentials,
        )
        return {"org": _compact(data)}

    def _create_artifact_deployment_record(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(
            params,
            "org",
            "name",
            "digest",
            "status",
            "logical_environment",
            "deployment_name",
        )
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/artifacts/metadata/deployment-record",
            credentials,
            json=_pick(
                params,
                "name",
                "digest",
                "version",
                "status",
                "logical_environment",
                "physical_environment",
                "cluster",
                "deployment_name",
                "tags",
                "runtime_risks",
                "github_repository",
                "return_records",
            ),
        )
        return _compact(data)

    def _set_cluster_deployment_records(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "cluster", "logical_environment", "deployments")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/artifacts/metadata/deployment-record/cluster/{_seg(params['cluster'])}",
            credentials,
            json=_pick(
                params,
                "logical_environment",
                "physical_environment",
                "deployments",
                "partial_success",
                "return_records",
            ),
        )
        return _compact(data)

    def _create_cluster_deployment_records_job(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "cluster", "logical_environment", "deployments")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/artifacts/metadata/deployment-record/cluster/{_seg(params['cluster'])}/jobs",
            credentials,
            json=_pick(
                params, "logical_environment", "physical_environment", "deployments"
            ),
        )
        return {"cluster_deployment_records_job": _compact(data)}

    def _get_cluster_deployment_records_job(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "cluster", "job_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/artifacts/metadata/deployment-record/cluster/{_seg(params['cluster'])}/jobs/{_seg(params['job_id'])}",
            credentials,
        )
        return _compact(data)

    def _create_artifact_storage_record(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "digest", "registry_url")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/artifacts/metadata/storage-record",
            credentials,
            json=_pick(
                params,
                "name",
                "digest",
                "version",
                "artifact_url",
                "path",
                "registry_url",
                "repository",
                "status",
                "github_repository",
                "return_records",
            ),
        )
        return _compact(data)

    def _list_artifact_deployment_records(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "subject_digest")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/artifacts/{_seg(params['subject_digest'])}/metadata/deployment-records",
            credentials,
        )
        return _compact(data)

    def _list_artifact_storage_records(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "subject_digest")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/artifacts/{_seg(params['subject_digest'])}/metadata/storage-records",
            credentials,
        )
        return _compact(data)

    def _list_org_attestations_bulk(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "subject_digests")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/attestations/bulk-list",
            credentials,
            params=_query(params, "before", "after"),
            json=_pick(params, "subject_digests", "predicate_type"),
        )
        return {"org_attestations_bulk": _compact(data)}

    def _delete_org_attestations_bulk(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/attestations/delete-request",
            credentials,
            json=_pick(params, "subject_digests", "attestation_ids"),
        )
        return {"ok": True}

    def _delete_org_attestations_by_digest(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "subject_digest")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/attestations/digest/{_seg(params['subject_digest'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_attestation_repos(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/attestations/repositories",
            credentials,
            params=_query(params, "before", "after", "predicate_type"),
        )
        return {"org_attestation_repos": _compact(data)}

    def _delete_org_attestation(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "attestation_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/attestations/{_seg(params['attestation_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_attestations(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "subject_digest")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/attestations/{_seg(params['subject_digest'])}",
            credentials,
            params=_query(params, "before", "after", "predicate_type"),
        )
        return {"org_attestations": _compact(data)}

    def _list_org_blocked_users(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/blocks",
            credentials,
            params=_query(params),
        )
        return {"org_blocked_users": _compact(data)}

    def _check_org_blocked_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        blocked = self._check(
            f"/orgs/{_seg(params['org'])}/blocks/{_seg(params['username'])}",
            credentials,
        )
        return {"username": params["username"], "blocked": blocked}

    def _block_org_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/blocks/{_seg(params['username'])}",
            credentials,
        )
        return {"ok": True}

    def _unblock_org_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/blocks/{_seg(params['username'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_failed_invitations(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/failed_invitations",
            credentials,
            params=_query(params),
        )
        return {"org_failed_invitations": _compact(data)}

    def _list_org_webhooks(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/hooks",
            credentials,
            params=_query(params),
        )
        return {"org_webhooks": _compact(data)}

    def _create_org_webhook(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "config")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/hooks",
            credentials,
            json=_pick(params, "name", "config", "events", "active"),
        )
        return {"org_webhook": _compact(data)}

    def _get_org_webhook(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}",
            credentials,
        )
        return {"org_webhook": _compact(data)}

    def _update_org_webhook(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}",
            credentials,
            json=_pick(params, "config", "events", "active", "name"),
        )
        return {"org_webhook": _compact(data)}

    def _delete_org_webhook(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_org_webhook_config(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}/config",
            credentials,
        )
        return {"org_webhook_config": _compact(data)}

    def _update_org_webhook_config(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}/config",
            credentials,
            json=_pick(params, "url", "content_type", "secret", "insecure_ssl"),
        )
        return {"org_webhook_config": _compact(data)}

    def _list_org_webhook_deliveries(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}/deliveries",
            credentials,
            params=_query(params, "cursor", "status"),
        )
        return {"org_webhook_deliveries": _compact(data)}

    def _get_org_webhook_delivery(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id", "delivery_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}/deliveries/{_seg(params['delivery_id'])}",
            credentials,
        )
        return {"org_webhook_delivery": _compact(data)}

    def _redeliver_org_webhook_delivery(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id", "delivery_id")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}/deliveries/{_seg(params['delivery_id'])}/attempts",
            credentials,
        )
        return {"org_webhook_delivery": _compact(data)}

    def _ping_org_webhook(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "hook_id")
        self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/hooks/{_seg(params['hook_id'])}/pings",
            credentials,
        )
        return {"ok": True}

    def _get_route_stats_by_actor(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "actor_type", "actor_id", "min_timestamp")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/route-stats/{_seg(params['actor_type'])}/{_seg(params['actor_id'])}",
            credentials,
            params=_query(
                params,
                "min_timestamp",
                "max_timestamp",
                "direction",
                "sort",
                "api_route_substring",
            ),
        )
        return {"route_stats_by_actor": _compact(data)}

    def _get_subject_stats(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "min_timestamp")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/subject-stats",
            credentials,
            params=_query(
                params,
                "min_timestamp",
                "max_timestamp",
                "direction",
                "sort",
                "subject_name_substring",
            ),
        )
        return {"subject_stats": _compact(data)}

    def _get_summary_stats(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "min_timestamp")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/summary-stats",
            credentials,
            params=_query(params, "min_timestamp", "max_timestamp"),
        )
        return {"summary_stats": _compact(data)}

    def _get_summary_stats_by_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "user_id", "min_timestamp")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/summary-stats/users/{_seg(params['user_id'])}",
            credentials,
            params=_query(params, "min_timestamp", "max_timestamp"),
        )
        return {"summary_stats_by_user": _compact(data)}

    def _get_summary_stats_by_actor(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "actor_type", "actor_id", "min_timestamp")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/summary-stats/{_seg(params['actor_type'])}/{_seg(params['actor_id'])}",
            credentials,
            params=_query(params, "min_timestamp", "max_timestamp"),
        )
        return {"summary_stats_by_actor": _compact(data)}

    def _get_time_stats(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "min_timestamp", "timestamp_increment")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/time-stats",
            credentials,
            params=_query(
                params, "min_timestamp", "max_timestamp", "timestamp_increment"
            ),
        )
        return {"time_stats": _compact(data)}

    def _get_time_stats_by_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "user_id", "min_timestamp", "timestamp_increment")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/time-stats/users/{_seg(params['user_id'])}",
            credentials,
            params=_query(
                params, "min_timestamp", "max_timestamp", "timestamp_increment"
            ),
        )
        return {"time_stats_by_user": _compact(data)}

    def _get_time_stats_by_actor(self, params: dict, credentials: dict) -> dict:
        _need(
            params,
            "org",
            "actor_type",
            "actor_id",
            "min_timestamp",
            "timestamp_increment",
        )
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/time-stats/{_seg(params['actor_type'])}/{_seg(params['actor_id'])}",
            credentials,
            params=_query(
                params, "min_timestamp", "max_timestamp", "timestamp_increment"
            ),
        )
        return {"time_stats_by_actor": _compact(data)}

    def _get_user_stats(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "user_id", "min_timestamp")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/insights/api/user-stats/{_seg(params['user_id'])}",
            credentials,
            params=_query(
                params,
                "min_timestamp",
                "max_timestamp",
                "direction",
                "sort",
                "actor_name_substring",
            ),
        )
        return {"user_stats": _compact(data)}

    def _list_org_app_installations(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/installations",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_org_interaction_limit(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/interaction-limits",
            credentials,
        )
        return {"org_interaction_limit": _compact(data)}

    def _set_org_interaction_limit(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "limit")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/interaction-limits",
            credentials,
            json=_pick(params, "limit", "expiry"),
        )
        return {"org_interaction_limit": _compact(data)}

    def _remove_org_interaction_limit(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/interaction-limits",
            credentials,
        )
        return {"deleted": True}

    def _get_pull_request_creation_cap_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/interaction-limits/pulls/creation-cap",
            credentials,
        )
        return {"pull_request_creation_cap": _compact(data)}

    def _update_pull_request_creation_cap_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "enabled")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/interaction-limits/pulls/creation-cap",
            credentials,
            json=_pick(params, "enabled", "max_open_pull_requests", "include_drafts"),
        )
        return {"pull_request_creation_cap": _compact(data)}

    def _list_org_invitations(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/invitations",
            credentials,
            params=_query(params, "role", "invitation_source"),
        )
        return {"org_invitations": _compact(data)}

    def _create_org_invitation(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/invitations",
            credentials,
            json=_pick(params, "invitee_id", "email", "role", "team_ids"),
        )
        return {"org_invitation": _compact(data)}

    def _cancel_org_invitation(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "invitation_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/invitations/{_seg(params['invitation_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_invitation_teams(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "invitation_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/invitations/{_seg(params['invitation_id'])}/teams",
            credentials,
            params=_query(params),
        )
        return {"org_invitation_teams": _compact(data)}

    def _list_org_issue_fields(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/issue-fields",
            credentials,
        )
        return {"org_issue_fields": _compact(data)}

    def _create_org_issue_field(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "data_type")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/issue-fields",
            credentials,
            json=_pick(
                params, "name", "description", "data_type", "visibility", "options"
            ),
        )
        return {"org_issue_field": _compact(data)}

    def _update_org_issue_field(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "issue_field_id")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/issue-fields/{_seg(params['issue_field_id'])}",
            credentials,
            json=_pick(params, "name", "description", "visibility", "options"),
        )
        return {"org_issue_field": _compact(data)}

    def _delete_org_issue_field(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "issue_field_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/issue-fields/{_seg(params['issue_field_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_issue_types(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/issue-types",
            credentials,
        )
        return {"org_issue_types": _compact(data)}

    def _create_org_issue_type(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "is_enabled")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/issue-types",
            credentials,
            json=_pick(params, "name", "is_enabled", "description", "color"),
        )
        return {"org_issue_type": _compact(data)}

    def _update_org_issue_type(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "issue_type_id", "name", "is_enabled")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/issue-types/{_seg(params['issue_type_id'])}",
            credentials,
            json=_pick(params, "name", "is_enabled", "description", "color"),
        )
        return {"org_issue_type": _compact(data)}

    def _delete_org_issue_type(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "issue_type_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/issue-types/{_seg(params['issue_type_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _remove_org_member(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/members/{_seg(params['username'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_org_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/memberships/{_seg(params['username'])}",
            credentials,
        )
        return {"org_membership": _compact(data)}

    def _set_org_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/memberships/{_seg(params['username'])}",
            credentials,
            json=_pick(params, "role"),
        )
        return {"org_membership": _compact(data)}

    def _remove_org_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/memberships/{_seg(params['username'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_migrations(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/migrations",
            credentials,
            params=_query(params, "exclude"),
        )
        return {"org_migrations": _compact(data)}

    def _start_org_migration(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "repositories")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/migrations",
            credentials,
            json=_pick(
                params,
                "repositories",
                "lock_repositories",
                "exclude_metadata",
                "exclude_git_data",
                "exclude_attachments",
                "exclude_releases",
                "exclude_owner_projects",
                "org_metadata_only",
                "exclude",
            ),
        )
        return {"org_migration": _compact(data)}

    def _get_org_migration(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "migration_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/migrations/{_seg(params['migration_id'])}",
            credentials,
            params=_query(params, "exclude"),
        )
        return {"org_migration": _compact(data)}

    def _delete_org_migration_archive(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "migration_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/migrations/{_seg(params['migration_id'])}/archive",
            credentials,
        )
        return {"deleted": True}

    def _unlock_org_migration_repo(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "migration_id", "repo_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/migrations/{_seg(params['migration_id'])}/repos/{_seg(params['repo_name'])}/lock",
            credentials,
        )
        return {"deleted": True}

    def _list_org_migration_repos(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "migration_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/migrations/{_seg(params['migration_id'])}/repositories",
            credentials,
            params=_query(params),
        )
        return {"org_migration_repos": _compact(data)}

    def _list_org_roles(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/organization-roles",
            credentials,
        )
        return _compact(data)

    def _revoke_all_org_roles_team(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/organization-roles/teams/{_seg(params['team_slug'])}",
            credentials,
        )
        return {"deleted": True}

    def _assign_team_to_org_role(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug", "role_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/organization-roles/teams/{_seg(params['team_slug'])}/{_seg(params['role_id'])}",
            credentials,
        )
        return {"ok": True}

    def _revoke_org_role_team(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug", "role_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/organization-roles/teams/{_seg(params['team_slug'])}/{_seg(params['role_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _revoke_all_org_roles_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/organization-roles/users/{_seg(params['username'])}",
            credentials,
        )
        return {"deleted": True}

    def _assign_user_to_org_role(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username", "role_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/organization-roles/users/{_seg(params['username'])}/{_seg(params['role_id'])}",
            credentials,
        )
        return {"ok": True}

    def _revoke_org_role_user(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username", "role_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/organization-roles/users/{_seg(params['username'])}/{_seg(params['role_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_org_role(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "role_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/organization-roles/{_seg(params['role_id'])}",
            credentials,
        )
        return {"org_role": _compact(data)}

    def _list_org_role_teams(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "role_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/organization-roles/{_seg(params['role_id'])}/teams",
            credentials,
            params=_query(params),
        )
        return {"org_role_teams": _compact(data)}

    def _list_org_role_users(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "role_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/organization-roles/{_seg(params['role_id'])}/users",
            credentials,
            params=_query(params),
        )
        return {"org_role_users": _compact(data)}

    def _list_org_outside_collaborators(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/outside_collaborators",
            credentials,
            params=_query(params, "filter"),
        )
        return {"org_outside_collaborators": _compact(data)}

    def _convert_org_member_to_outside_collaborator(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "username")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/outside_collaborators/{_seg(params['username'])}",
            credentials,
            json=_pick(params, "async"),
        )
        return {"org_member_to_outside_collaborator": _compact(data)}

    def _remove_org_outside_collaborator(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/outside_collaborators/{_seg(params['username'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_private_registries(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/private-registries",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_org_private_registry(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "registry_type", "url", "visibility")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/private-registries",
            credentials,
            json=_pick(
                params,
                "registry_type",
                "url",
                "username",
                "replaces_base",
                "encrypted_value",
                "key_id",
                "visibility",
                "selected_repository_ids",
                "auth_type",
                "tenant_id",
                "client_id",
                "aws_region",
                "account_id",
                "role_name",
                "domain",
                "domain_owner",
                "jfrog_oidc_provider_name",
                "audience",
                "identity_mapping_name",
                "namespace",
                "service_slug",
                "api_host",
                "workload_identity_provider",
                "service_account",
            ),
        )
        return {"org_private_registry": _compact(data)}

    def _get_private_registry_org_public_key(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/private-registries/public-key",
            credentials,
        )
        return {"private_registry_org_public_key": _compact(data)}

    def _get_org_private_registry(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/private-registries/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"org_private_registry": _compact(data)}

    def _update_org_private_registry(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/private-registries/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(
                params,
                "registry_type",
                "url",
                "username",
                "replaces_base",
                "encrypted_value",
                "key_id",
                "visibility",
                "selected_repository_ids",
                "auth_type",
                "tenant_id",
                "client_id",
                "aws_region",
                "account_id",
                "role_name",
                "domain",
                "domain_owner",
                "jfrog_oidc_provider_name",
                "audience",
                "identity_mapping_name",
                "namespace",
                "service_slug",
                "api_host",
                "workload_identity_provider",
                "service_account",
            ),
        )
        return {"ok": True}

    def _delete_org_private_registry(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/private-registries/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_external_property_installations(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/properties/installations",
            credentials,
        )
        return {"org_external_property_installations": _compact(data)}

    def _register_org_external_property_installation(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "display_name")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/properties/installations",
            credentials,
            json=_pick(params, "installation_id", "display_name"),
        )
        return {"org_external_property_installation": _compact(data)}

    def _put_org_external_property_values(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_names", "properties")
        self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/properties/installations/values",
            credentials,
            json=_pick(params, "repository_names", "properties"),
        )
        return {"ok": True}

    def _put_org_external_property_value(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "property_name", "repository_values")
        self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/properties/installations/values/{_seg(params['property_name'])}",
            credentials,
            json=_pick(params, "repository_values"),
        )
        return {"ok": True}

    def _delete_org_external_property_values(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "property_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/properties/installations/values/{_seg(params['property_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_custom_properties(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/properties/schema",
            credentials,
        )
        return {"org_custom_properties": _compact(data)}

    def _put_org_custom_properties(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "properties")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/properties/schema",
            credentials,
            json=_pick(params, "properties"),
        )
        return {"org_custom_properties": _compact(data)}

    def _get_org_custom_property(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "custom_property_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/properties/schema/{_seg(params['custom_property_name'])}",
            credentials,
        )
        return {"org_custom_property": _compact(data)}

    def _put_org_custom_property(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "custom_property_name", "value_type")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/properties/schema/{_seg(params['custom_property_name'])}",
            credentials,
            json=_pick(
                params,
                "value_type",
                "required",
                "default_value",
                "description",
                "allowed_values",
                "values_editable_by",
                "require_explicit_values",
            ),
        )
        return {"org_custom_property": _compact(data)}

    def _delete_org_custom_property(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "custom_property_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/properties/schema/{_seg(params['custom_property_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_custom_property_values(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/properties/values",
            credentials,
            params=_query(params, "repository_query"),
        )
        return {"org_custom_property_values": _compact(data)}

    def _put_org_custom_property_values(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "repository_names", "properties")
        self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/properties/values",
            credentials,
            json=_pick(params, "repository_names", "properties"),
        )
        return {"ok": True}

    def _list_org_public_members(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/public_members",
            credentials,
            params=_query(params),
        )
        return {"org_public_members": _compact(data)}

    def _check_org_public_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        public = self._check(
            f"/orgs/{_seg(params['org'])}/public_members/{_seg(params['username'])}",
            credentials,
        )
        return {"username": params["username"], "public_member": public}

    def _publicize_my_org_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/public_members/{_seg(params['username'])}",
            credentials,
        )
        return {"ok": True}

    def _conceal_my_org_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/public_members/{_seg(params['username'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_org_ruleset_history(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "ruleset_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/rulesets/{_seg(params['ruleset_id'])}/history",
            credentials,
            params=_query(params),
        )
        return {"org_ruleset_history": _compact(data)}

    def _get_org_ruleset_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "ruleset_id", "version_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/rulesets/{_seg(params['ruleset_id'])}/history/{_seg(params['version_id'])}",
            credentials,
        )
        return {"org_ruleset_version": _compact(data)}

    def _get_org_immutable_releases_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/settings/immutable-releases",
            credentials,
        )
        return {"org_immutable_releases_settings": _compact(data)}

    def _set_org_immutable_releases_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "enforced_repositories")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/settings/immutable-releases",
            credentials,
            json=_pick(params, "enforced_repositories", "selected_repository_ids"),
        )
        return {"ok": True}

    def _list_org_immutable_releases_repos(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/settings/immutable-releases/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_org_immutable_releases_repos(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/settings/immutable-releases/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _enable_org_immutable_releases_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/settings/immutable-releases/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _disable_org_immutable_releases_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/settings/immutable-releases/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_network_configurations_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/settings/network-configurations",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_network_configuration_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name", "network_settings_ids")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/settings/network-configurations",
            credentials,
            json=_pick(
                params,
                "name",
                "compute_service",
                "network_settings_ids",
                "failover_network_settings_ids",
                "failover_network_enabled",
            ),
        )
        return {"network_configuration": _compact(data)}

    def _get_network_configuration_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "network_configuration_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/settings/network-configurations/{_seg(params['network_configuration_id'])}",
            credentials,
        )
        return {"network_configuration": _compact(data)}

    def _update_network_configuration_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "network_configuration_id")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/settings/network-configurations/{_seg(params['network_configuration_id'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "compute_service",
                "network_settings_ids",
                "failover_network_settings_ids",
                "failover_network_enabled",
            ),
        )
        return {"network_configuration": _compact(data)}

    def _delete_network_configuration_from_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "network_configuration_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/settings/network-configurations/{_seg(params['network_configuration_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_network_settings_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "network_settings_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/settings/network-settings/{_seg(params['network_settings_id'])}",
            credentials,
        )
        return {"network_settings": _compact(data)}

    def _create_team(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/teams",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "maintainers",
                "repo_names",
                "privacy",
                "notification_setting",
                "permission",
                "parent_team_id",
                "parent_team_slug",
            ),
        )
        return {"team": _compact(data)}

    def _update_team(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "privacy",
                "notification_setting",
                "permission",
                "parent_team_id",
                "parent_team_slug",
            ),
        )
        return {"team": _compact(data)}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_team_invitations(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}/invitations",
            credentials,
            params=_query(params),
        )
        return {"team_invitations": _compact(data)}

    def _get_team_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug", "username")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}/memberships/{_seg(params['username'])}",
            credentials,
        )
        return {"team_membership": _compact(data)}

    def _set_team_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug", "username")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}/memberships/{_seg(params['username'])}",
            credentials,
            json=_pick(params, "role"),
        )
        return {"team_membership": _compact(data)}

    def _remove_team_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug", "username")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}/memberships/{_seg(params['username'])}",
            credentials,
        )
        return {"deleted": True}

    def _check_team_repo_permission(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug", "owner", "repo")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}/repos/{_seg(params['owner'])}/{_seg(params['repo'])}",
            credentials,
        )
        return {"team_repo_permission": _compact(data)}

    def _set_team_repo_permission(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug", "owner", "repo")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}/repos/{_seg(params['owner'])}/{_seg(params['repo'])}",
            credentials,
            json=_pick(params, "permission"),
        )
        return {"ok": True}

    def _remove_team_repo(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug", "owner", "repo")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}/repos/{_seg(params['owner'])}/{_seg(params['repo'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_child_teams(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/teams/{_seg(params['team_slug'])}/teams",
            credentials,
            params=_query(params),
        )
        return {"child_teams": _compact(data)}

    def _get_repo_interaction_limit(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/interaction-limits",
            credentials,
        )
        return {"repo_interaction_limit": _compact(data)}

    def _set_repo_interaction_limit(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "limit")
        data = self._request(
            "PUT",
            f"{base}/interaction-limits",
            credentials,
            json=_pick(params, "limit", "expiry"),
        )
        return {"repo_interaction_limit": _compact(data)}

    def _remove_repo_interaction_limit(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        self._request(
            "DELETE",
            f"{base}/interaction-limits",
            credentials,
        )
        return {"deleted": True}

    def _get_pull_request_bypass_list_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/interaction-limits/pulls/bypass-list",
            credentials,
        )
        return {"pull_request_bypass_list": _compact(data)}

    def _set_pull_request_bypass_list_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "users")
        self._request(
            "PUT",
            f"{base}/interaction-limits/pulls/bypass-list",
            credentials,
            json=_pick(params, "users"),
        )
        return {"ok": True}

    def _remove_pull_request_bypass_list_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "users")
        self._request(
            "DELETE",
            f"{base}/interaction-limits/pulls/bypass-list",
            credentials,
            json=_pick(params, "users"),
        )
        return {"deleted": True}

    def _get_pull_request_creation_cap_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/interaction-limits/pulls/creation-cap",
            credentials,
        )
        return {"pull_request_creation_cap": _compact(data)}

    def _update_pull_request_creation_cap_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "enabled")
        data = self._request(
            "PATCH",
            f"{base}/interaction-limits/pulls/creation-cap",
            credentials,
            json=_pick(params, "enabled", "max_open_pull_requests", "include_drafts"),
        )
        return {"pull_request_creation_cap": _compact(data)}

    def _get_my_interaction_limit(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/interaction-limits",
            credentials,
        )
        return {"interaction_limit": _compact(data)}

    def _set_my_interaction_limit(self, params: dict, credentials: dict) -> dict:
        _need(params, "limit")
        data = self._request(
            "PUT",
            "/user/interaction-limits",
            credentials,
            json=_pick(params, "limit", "expiry"),
        )
        return {"interaction_limit": _compact(data)}

    def _remove_my_interaction_limit(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE",
            "/user/interaction-limits",
            credentials,
        )
        return {"deleted": True}

    def _update_my_org_membership(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "state")
        data = self._request(
            "PATCH",
            f"/user/memberships/orgs/{_seg(params['org'])}",
            credentials,
            json=_pick(params, "state"),
        )
        return {"org_membership": _compact(data)}

    def _list_my_migrations(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/migrations",
            credentials,
            params=_query(params),
        )
        return {"migrations": _compact(data)}

    def _start_my_migration(self, params: dict, credentials: dict) -> dict:
        _need(params, "repositories")
        data = self._request(
            "POST",
            "/user/migrations",
            credentials,
            json=_pick(
                params,
                "lock_repositories",
                "exclude_metadata",
                "exclude_git_data",
                "exclude_attachments",
                "exclude_releases",
                "exclude_owner_projects",
                "org_metadata_only",
                "exclude",
                "repositories",
            ),
        )
        return {"migration": _compact(data)}

    def _get_my_migration(self, params: dict, credentials: dict) -> dict:
        _need(params, "migration_id")
        data = self._request(
            "GET",
            f"/user/migrations/{_seg(params['migration_id'])}",
            credentials,
            params=_query(params, "exclude"),
        )
        return {"migration": _compact(data)}

    def _delete_my_migration_archive(self, params: dict, credentials: dict) -> dict:
        _need(params, "migration_id")
        self._request(
            "DELETE",
            f"/user/migrations/{_seg(params['migration_id'])}/archive",
            credentials,
        )
        return {"deleted": True}

    def _unlock_my_migration_repo(self, params: dict, credentials: dict) -> dict:
        _need(params, "migration_id", "repo_name")
        self._request(
            "DELETE",
            f"/user/migrations/{_seg(params['migration_id'])}/repos/{_seg(params['repo_name'])}/lock",
            credentials,
        )
        return {"deleted": True}

    def _list_my_migration_repos(self, params: dict, credentials: dict) -> dict:
        _need(params, "migration_id")
        data = self._request(
            "GET",
            f"/user/migrations/{_seg(params['migration_id'])}/repositories",
            credentials,
            params=_query(params),
        )
        return {"migration_repos": _compact(data)}

    def _get_user_ai_credit_usage(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/settings/billing/ai_credit/usage",
            credentials,
            params=_query(params, "year", "month", "day", "model", "product"),
        )
        return {"user_ai_credit_usage": _compact(data)}

    def _get_user_premium_request_usage(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/settings/billing/premium_request/usage",
            credentials,
            params=_query(params, "year", "month", "day", "model", "product"),
        )
        return {"user_premium_request_usage": _compact(data)}

    def _get_user_billing_usage(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/settings/billing/usage",
            credentials,
            params=_query(params, "year", "month", "day"),
        )
        return {"user_billing_usage": _compact(data)}

    def _get_user_billing_usage_summary(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/settings/billing/usage/summary",
            credentials,
            params=_query(
                params, "year", "month", "day", "repository", "product", "sku"
            ),
        )
        return {"user_billing_usage_summary": _compact(data)}

    # --- Security: code scanning, secret scanning, Dependabot, advisories ----------

    def _list_global_advisories(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/advisories",
            credentials,
            params=_query(
                params,
                "ghsa_id",
                "type",
                "cve_id",
                "ecosystem",
                "severity",
                "cwes",
                "is_withdrawn",
                "affects",
                "published",
                "updated",
                "modified",
                "epss_percentage",
                "epss_percentile",
                "before",
                "after",
                "direction",
                "sort",
            ),
        )
        return {"global_advisories": _compact(data)}

    def _get_global_advisory(self, params: dict, credentials: dict) -> dict:
        _need(params, "ghsa_id")
        data = self._request(
            "GET",
            f"/advisories/{_seg(params['ghsa_id'])}",
            credentials,
        )
        return {"global_advisory": _compact(data)}

    def _list_org_campaigns(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/campaigns",
            credentials,
            params=_query(params, "direction", "state", "sort"),
        )
        return {"org_campaigns": _compact(data)}

    def _create_org_campaign(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "description", "ends_at")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/campaigns",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "managers",
                "team_managers",
                "ends_at",
                "contact_link",
                "code_scanning_alerts",
                "generate_issues",
            ),
        )
        return {"org_campaign": _compact(data)}

    def _get_org_campaign(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "campaign_number")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/campaigns/{_seg(params['campaign_number'])}",
            credentials,
        )
        return {"org_campaign": _compact(data)}

    def _update_org_campaign(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "campaign_number")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/campaigns/{_seg(params['campaign_number'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "managers",
                "team_managers",
                "ends_at",
                "contact_link",
                "state",
            ),
        )
        return {"org_campaign": _compact(data)}

    def _delete_org_campaign(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "campaign_number")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/campaigns/{_seg(params['campaign_number'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_org_ai_scan_enablement(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/code-scanning/ai-scan",
            credentials,
        )
        return {"org_ai_scan_enablement": _compact(data)}

    def _update_org_ai_scan_enablement(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/code-scanning/ai-scan",
            credentials,
            json=_pick(params, "pr_scan"),
        )
        return {"org_ai_scan_enablement": _compact(data)}

    def _list_code_scanning_alerts_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/code-scanning/alerts",
            credentials,
            params=_query(
                params,
                "tool_name",
                "tool_guid",
                "before",
                "after",
                "direction",
                "state",
                "sort",
                "severity",
                "assignees",
            ),
        )
        return {"code_scanning_alerts": _compact(data)}

    def _get_code_security_configurations_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/code-security/configurations",
            credentials,
            params=_query(params, "target_type", "before", "after"),
        )
        return {"code_security_configurations": _compact(data)}

    def _create_code_security_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/code-security/configurations",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "advanced_security",
                "code_security",
                "dependency_graph",
                "dependency_graph_autosubmit_action",
                "dependency_graph_autosubmit_action_options",
                "dependabot_alerts",
                "dependabot_reachability",
                "dependabot_security_updates",
                "dependabot_delegated_alert_dismissal",
                "code_scanning_options",
                "code_scanning_default_setup",
                "code_scanning_default_setup_options",
                "code_scanning_delegated_alert_dismissal",
                "secret_protection",
                "secret_scanning",
                "secret_scanning_push_protection",
                "secret_scanning_delegated_bypass",
                "secret_scanning_delegated_bypass_options",
                "secret_scanning_validity_checks",
                "secret_scanning_non_provider_patterns",
                "secret_scanning_generic_secrets",
                "secret_scanning_generic_secrets_push_protection",
                "secret_scanning_delegated_alert_dismissal",
                "secret_scanning_extended_metadata",
                "private_vulnerability_reporting",
                "enforcement",
            ),
        )
        return {"code_security_configuration": _compact(data)}

    def _get_code_security_default_configurations(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/code-security/configurations/defaults",
            credentials,
        )
        return {"code_security_default_configurations": _compact(data)}

    def _detach_code_security_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "selected_repository_ids")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/code-security/configurations/detach",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"deleted": True}

    def _get_code_security_configuration(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "configuration_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/code-security/configurations/{_seg(params['configuration_id'])}",
            credentials,
        )
        return {"code_security_configuration": _compact(data)}

    def _update_code_security_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "configuration_id")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/code-security/configurations/{_seg(params['configuration_id'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "advanced_security",
                "code_security",
                "dependency_graph",
                "dependency_graph_autosubmit_action",
                "dependency_graph_autosubmit_action_options",
                "dependabot_alerts",
                "dependabot_reachability",
                "dependabot_security_updates",
                "dependabot_delegated_alert_dismissal",
                "code_scanning_default_setup",
                "code_scanning_default_setup_options",
                "code_scanning_options",
                "code_scanning_delegated_alert_dismissal",
                "secret_protection",
                "secret_scanning",
                "secret_scanning_push_protection",
                "secret_scanning_delegated_bypass",
                "secret_scanning_delegated_bypass_options",
                "secret_scanning_validity_checks",
                "secret_scanning_non_provider_patterns",
                "secret_scanning_generic_secrets",
                "secret_scanning_generic_secrets_push_protection",
                "secret_scanning_delegated_alert_dismissal",
                "secret_scanning_extended_metadata",
                "private_vulnerability_reporting",
                "enforcement",
            ),
        )
        return {"code_security_configuration": _compact(data)}

    def _delete_code_security_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "configuration_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/code-security/configurations/{_seg(params['configuration_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _attach_code_security_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "configuration_id", "scope")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/code-security/configurations/{_seg(params['configuration_id'])}/attach",
            credentials,
            json=_pick(params, "scope", "selected_repository_ids"),
        )
        return {"code_security_configuration": _compact(data)}

    def _set_code_security_configuration_as_default(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "configuration_id")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/code-security/configurations/{_seg(params['configuration_id'])}/defaults",
            credentials,
            json=_pick(params, "default_for_new_repos"),
        )
        return {"code_security_configuration_as_default": _compact(data)}

    def _get_code_security_repositories_for_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "configuration_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/code-security/configurations/{_seg(params['configuration_id'])}/repositories",
            credentials,
            params=_query(params, "before", "after", "status"),
        )
        return {"code_security_repositories_for_configuration": _compact(data)}

    def _list_dependabot_alerts_for_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/dependabot/alerts",
            credentials,
            params=_query(
                params,
                "classification",
                "state",
                "severity",
                "ecosystem",
                "package",
                "epss_percentage",
                "artifact_registry_url",
                "artifact_registry",
                "has",
                "assignee",
                "runtime_risk",
                "scope",
                "relationship",
                "sort",
                "direction",
                "before",
                "after",
            ),
        )
        return {"dependabot_alerts": _compact(data)}

    def _get_dependabot_repository_access_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/dependabot/repository-access",
            credentials,
            params=_query(params),
        )
        return {"dependabot_repository_access": _compact(data)}

    def _update_dependabot_repository_access_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/dependabot/repository-access",
            credentials,
            json=_pick(params, "repository_ids_to_add", "repository_ids_to_remove"),
        )
        return {"ok": True}

    def _set_dependabot_repository_access_default_level(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "default_level")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/dependabot/repository-access/default-level",
            credentials,
            json=_pick(params, "default_level"),
        )
        return {"ok": True}

    def _list_dependabot_org_secrets(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_dependabot_org_public_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets/public-key",
            credentials,
        )
        return {"dependabot_org_public_key": _compact(data)}

    def _get_dependabot_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"dependabot_org_secret": _compact(data)}

    def _put_dependabot_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name", "visibility")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(
                params,
                "encrypted_value",
                "key_id",
                "visibility",
                "selected_repository_ids",
            ),
        )
        return {"dependabot_org_secret": _compact(data)}

    def _delete_dependabot_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_dependabot_selected_repos_for_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_dependabot_selected_repos_for_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _add_dependabot_selected_repo_to_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_dependabot_selected_repo_from_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/dependabot/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_secret_scanning_alerts_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/secret-scanning/alerts",
            credentials,
            params=_query(
                params,
                "state",
                "secret_type",
                "exclude_secret_types",
                "exclude_providers",
                "providers",
                "resolution",
                "assignee",
                "sort",
                "direction",
                "before",
                "after",
                "validity",
                "is_publicly_leaked",
                "is_multi_repo",
                "hide_secret",
                "is_bypassed",
                "included_metadata",
                "owner_email_hash",
            ),
        )
        return {"secret_scanning_alerts": _compact(data)}

    def _list_org_secret_scanning_patterns(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/secret-scanning/custom-patterns",
            credentials,
            params=_query(
                params,
                "state",
                "push_protection",
                "sort",
                "direction",
                "before",
                "after",
            ),
        )
        return {"org_secret_scanning_patterns": _compact(data)}

    def _create_org_secret_scanning_patterns(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "patterns")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/secret-scanning/custom-patterns",
            credentials,
            json=_pick(params, "patterns"),
        )
        return {"org_secret_scanning_patterns": _compact(data)}

    def _delete_org_secret_scanning_patterns(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "patterns")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/secret-scanning/custom-patterns",
            credentials,
            json=_pick(params, "patterns", "post_delete_action"),
        )
        return {"deleted": True}

    def _update_org_secret_scanning_pattern(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "pattern_id")
        body = _pick(
            params,
            "pattern",
            "start_delimiter",
            "end_delimiter",
            "must_match",
            "must_not_match",
        )
        body["custom_pattern_version"] = params.get("custom_pattern_version")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/secret-scanning/custom-patterns/{_seg(params['pattern_id'])}",
            credentials,
            json=body,
        )
        return {"org_secret_scanning_pattern": _compact(data)}

    def _list_org_secret_scanning_pattern_configs(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/secret-scanning/pattern-configurations",
            credentials,
        )
        return {"org_secret_scanning_pattern_configs": _compact(data)}

    def _update_org_secret_scanning_pattern_configs(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/secret-scanning/pattern-configurations",
            credentials,
            json=_pick(
                params,
                "pattern_config_version",
                "provider_pattern_settings",
                "custom_pattern_settings",
            ),
        )
        return {"org_secret_scanning_pattern_configs": _compact(data)}

    def _list_org_repository_advisories(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/security-advisories",
            credentials,
            params=_query(params, "direction", "sort", "before", "after", "state"),
        )
        return {"org_repository_advisories": _compact(data)}

    def _list_code_quality_findings_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/code-quality/findings",
            credentials,
            params=_query(params, "direction", "before", "after", "state"),
        )
        return {"code_quality_findings": _compact(data)}

    def _get_code_quality_finding(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "finding_number")
        data = self._request(
            "GET",
            f"{base}/code-quality/findings/{_seg(params['finding_number'])}",
            credentials,
        )
        return {"code_quality_finding": _compact(data)}

    def _get_code_quality_setup(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/code-quality/setup",
            credentials,
        )
        return {"code_quality_setup": _compact(data)}

    def _update_code_quality_setup(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "PATCH",
            f"{base}/code-quality/setup",
            credentials,
            json=_pick(
                params,
                "state",
                "runner_type",
                "runner_label",
                "languages",
                "ai_findings_option",
            ),
        )
        return {"code_quality_setup": _compact(data)}

    def _get_repo_ai_scan_enablement(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/code-scanning/ai-scan",
            credentials,
        )
        return {"repo_ai_scan_enablement": _compact(data)}

    def _update_repo_ai_scan_enablement(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "PATCH",
            f"{base}/code-scanning/ai-scan",
            credentials,
            json=_pick(params, "pr_scan"),
        )
        return {"repo_ai_scan_enablement": _compact(data)}

    def _list_code_scanning_alerts_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/code-scanning/alerts",
            credentials,
            params=_query(
                params,
                "tool_name",
                "tool_guid",
                "ref",
                "pr",
                "direction",
                "before",
                "after",
                "sort",
                "state",
                "severity",
                "assignees",
            ),
        )
        return {"code_scanning_alerts": _compact(data)}

    def _get_code_scanning_alert(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "GET",
            f"{base}/code-scanning/alerts/{_seg(params['alert_number'])}",
            credentials,
        )
        return {"code_scanning_alert": _compact(data)}

    def _update_code_scanning_alert(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "PATCH",
            f"{base}/code-scanning/alerts/{_seg(params['alert_number'])}",
            credentials,
            json=_pick(
                params,
                "state",
                "dismissed_reason",
                "dismissed_comment",
                "create_request",
                "assignees",
            ),
        )
        return {"code_scanning_alert": _compact(data)}

    def _get_code_scanning_autofix(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "GET",
            f"{base}/code-scanning/alerts/{_seg(params['alert_number'])}/autofix",
            credentials,
        )
        return {"code_scanning_autofix": _compact(data)}

    def _create_code_scanning_autofix(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "POST",
            f"{base}/code-scanning/alerts/{_seg(params['alert_number'])}/autofix",
            credentials,
        )
        return {"code_scanning_autofix": _compact(data)}

    def _commit_code_scanning_autofix(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "POST",
            f"{base}/code-scanning/alerts/{_seg(params['alert_number'])}/autofix/commits",
            credentials,
            json=_pick(params, "target_ref", "message"),
        )
        return {"code_scanning_autofix": _compact(data)}

    def _list_code_scanning_alert_instances(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "GET",
            f"{base}/code-scanning/alerts/{_seg(params['alert_number'])}/instances",
            credentials,
            params=_query(params, "ref", "pr"),
        )
        return {"code_scanning_alert_instances": _compact(data)}

    def _list_code_scanning_analyses(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/code-scanning/analyses",
            credentials,
            params=_query(
                params,
                "tool_name",
                "tool_guid",
                "pr",
                "ref",
                "sarif_id",
                "direction",
                "sort",
            ),
        )
        return {"code_scanning_analyses": _compact(data)}

    def _get_code_scanning_analysis(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "analysis_id")
        data = self._request(
            "GET",
            f"{base}/code-scanning/analyses/{_seg(params['analysis_id'])}",
            credentials,
        )
        return {"code_scanning_analysis": _compact(data)}

    def _delete_code_scanning_analysis(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "analysis_id")
        data = self._request(
            "DELETE",
            f"{base}/code-scanning/analyses/{_seg(params['analysis_id'])}",
            credentials,
            params=_query(params, "confirm_delete"),
        )
        return {"code_scanning_analysis": _compact(data)}

    def _list_codeql_databases(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/code-scanning/codeql/databases",
            credentials,
        )
        return {"codeql_databases": _compact(data)}

    def _get_codeql_database(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "language")
        data = self._request(
            "GET",
            f"{base}/code-scanning/codeql/databases/{_seg(params['language'])}",
            credentials,
        )
        return {"codeql_database": _compact(data)}

    def _delete_codeql_database(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "language")
        self._request(
            "DELETE",
            f"{base}/code-scanning/codeql/databases/{_seg(params['language'])}",
            credentials,
        )
        return {"deleted": True}

    def _create_variant_analysis(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "language", "query_pack")
        data = self._request(
            "POST",
            f"{base}/code-scanning/codeql/variant-analyses",
            credentials,
            json=_pick(
                params,
                "language",
                "query_pack",
                "repositories",
                "repository_lists",
                "repository_owners",
            ),
        )
        return {"variant_analysis": _compact(data)}

    def _get_variant_analysis(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "codeql_variant_analysis_id")
        data = self._request(
            "GET",
            f"{base}/code-scanning/codeql/variant-analyses/{_seg(params['codeql_variant_analysis_id'])}",
            credentials,
        )
        return {"variant_analysis": _compact(data)}

    def _get_variant_analysis_repo_task(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "codeql_variant_analysis_id", "repo_owner", "repo_name")
        data = self._request(
            "GET",
            f"{base}/code-scanning/codeql/variant-analyses/{_seg(params['codeql_variant_analysis_id'])}/repos/{_seg(params['repo_owner'])}/{_seg(params['repo_name'])}",
            credentials,
        )
        return {"variant_analysis_repo_task": _compact(data)}

    def _get_code_scanning_default_setup(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/code-scanning/default-setup",
            credentials,
        )
        return {"code_scanning_default_setup": _compact(data)}

    def _update_code_scanning_default_setup(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "PATCH",
            f"{base}/code-scanning/default-setup",
            credentials,
            json=_pick(
                params,
                "state",
                "runner_type",
                "runner_label",
                "query_suite",
                "threat_model",
                "languages",
            ),
        )
        return {"code_scanning_default_setup": _compact(data)}

    def _upload_sarif(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "commit_sha", "ref", "sarif")
        data = self._request(
            "POST",
            f"{base}/code-scanning/sarifs",
            credentials,
            json=_pick(
                params,
                "commit_sha",
                "ref",
                "sarif",
                "checkout_uri",
                "started_at",
                "tool_name",
                "validate",
            ),
        )
        return {"sarif": _compact(data)}

    def _get_sarif_upload(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "sarif_id")
        data = self._request(
            "GET",
            f"{base}/code-scanning/sarifs/{_seg(params['sarif_id'])}",
            credentials,
        )
        return {"sarif_upload": _compact(data)}

    def _get_code_security_configuration_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/code-security-configuration",
            credentials,
        )
        return {"code_security_configuration": _compact(data)}

    def _list_dependabot_alerts_for_repo(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/dependabot/alerts",
            credentials,
            params=_query(
                params,
                "classification",
                "state",
                "severity",
                "ecosystem",
                "package",
                "manifest",
                "epss_percentage",
                "has",
                "assignee",
                "scope",
                "relationship",
                "sort",
                "direction",
                "before",
                "after",
            ),
        )
        return {"dependabot_alerts": _compact(data)}

    def _get_dependabot_alert(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "GET",
            f"{base}/dependabot/alerts/{_seg(params['alert_number'])}",
            credentials,
        )
        return {"dependabot_alert": _compact(data)}

    def _update_dependabot_alert(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "PATCH",
            f"{base}/dependabot/alerts/{_seg(params['alert_number'])}",
            credentials,
            json=_pick(
                params,
                "state",
                "dismissed_reason",
                "dismissed_comment",
                "assignees",
                "agent_assignment",
            ),
        )
        return {"dependabot_alert": _compact(data)}

    def _list_dependabot_repo_secrets(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/dependabot/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_dependabot_repo_public_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/dependabot/secrets/public-key",
            credentials,
        )
        return {"dependabot_repo_public_key": _compact(data)}

    def _get_dependabot_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        data = self._request(
            "GET",
            f"{base}/dependabot/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"dependabot_repo_secret": _compact(data)}

    def _put_dependabot_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        data = self._request(
            "PUT",
            f"{base}/dependabot/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(params, "encrypted_value", "key_id"),
        )
        return {"dependabot_repo_secret": _compact(data)}

    def _delete_dependabot_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        self._request(
            "DELETE",
            f"{base}/dependabot/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _diff_dependencies(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "basehead")
        data = self._request(
            "GET",
            f"{base}/dependency-graph/compare/{_multi_seg(params['basehead'])}",
            credentials,
            params=_query(params, "name"),
        )
        return {"dependencies": _compact(data)}

    def _fetch_sbom_report(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "sbom_uuid")
        data = self._request(
            "GET",
            f"{base}/dependency-graph/sbom/fetch-report/{_seg(params['sbom_uuid'])}",
            credentials,
        )
        if not data:
            return {"ready": False}
        return {"ready": True, "sbom": data}

    def _generate_sbom_report(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/dependency-graph/sbom/generate-report",
            credentials,
        )
        return {"sbom_report": _compact(data)}

    def _create_dependency_snapshot(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "version", "job", "sha", "ref", "detector", "scanned")
        data = self._request(
            "POST",
            f"{base}/dependency-graph/snapshots",
            credentials,
            json=_pick(
                params,
                "version",
                "job",
                "sha",
                "ref",
                "detector",
                "metadata",
                "manifests",
                "scanned",
            ),
        )
        return {"dependency_snapshot": _compact(data)}

    def _list_secret_scanning_alerts_for_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/secret-scanning/alerts",
            credentials,
            params=_query(
                params,
                "state",
                "secret_type",
                "exclude_secret_types",
                "exclude_providers",
                "providers",
                "resolution",
                "assignee",
                "sort",
                "direction",
                "before",
                "after",
                "validity",
                "is_publicly_leaked",
                "is_multi_repo",
                "hide_secret",
                "is_bypassed",
                "included_metadata",
                "owner_email_hash",
            ),
        )
        return {"secret_scanning_alerts": _compact(data)}

    def _get_secret_scanning_alert(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "GET",
            f"{base}/secret-scanning/alerts/{_seg(params['alert_number'])}",
            credentials,
            params=_query(params, "hide_secret"),
        )
        return {"secret_scanning_alert": _compact(data)}

    def _update_secret_scanning_alert(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "PATCH",
            f"{base}/secret-scanning/alerts/{_seg(params['alert_number'])}",
            credentials,
            json=_pick(
                params,
                "state",
                "resolution",
                "resolution_comment",
                "assignee",
                "validity",
            ),
        )
        return {"secret_scanning_alert": _compact(data)}

    def _list_secret_scanning_alert_locations(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "alert_number")
        data = self._request(
            "GET",
            f"{base}/secret-scanning/alerts/{_seg(params['alert_number'])}/locations",
            credentials,
            params=_query(params),
        )
        return {"secret_scanning_alert_locations": _compact(data)}

    def _list_repo_secret_scanning_patterns(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/secret-scanning/custom-patterns",
            credentials,
            params=_query(
                params,
                "state",
                "push_protection",
                "sort",
                "direction",
                "before",
                "after",
            ),
        )
        return {"repo_secret_scanning_patterns": _compact(data)}

    def _create_repo_secret_scanning_patterns(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "patterns")
        data = self._request(
            "POST",
            f"{base}/secret-scanning/custom-patterns",
            credentials,
            json=_pick(params, "patterns"),
        )
        return {"repo_secret_scanning_patterns": _compact(data)}

    def _delete_repo_secret_scanning_patterns(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "patterns")
        self._request(
            "DELETE",
            f"{base}/secret-scanning/custom-patterns",
            credentials,
            json=_pick(params, "patterns", "post_delete_action"),
        )
        return {"deleted": True}

    def _update_repo_secret_scanning_pattern(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "pattern_id")
        body = _pick(
            params,
            "pattern",
            "start_delimiter",
            "end_delimiter",
            "must_match",
            "must_not_match",
        )
        body["custom_pattern_version"] = params.get("custom_pattern_version")
        data = self._request(
            "PATCH",
            f"{base}/secret-scanning/custom-patterns/{_seg(params['pattern_id'])}",
            credentials,
            json=body,
        )
        return {"repo_secret_scanning_pattern": _compact(data)}

    def _create_push_protection_bypass(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "reason", "placeholder_id")
        data = self._request(
            "POST",
            f"{base}/secret-scanning/push-protection-bypasses",
            credentials,
            json=_pick(params, "reason", "placeholder_id"),
        )
        return {"push_protection_bypass": _compact(data)}

    def _get_secret_scanning_history(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/secret-scanning/scan-history",
            credentials,
        )
        return {"secret_scanning_history": _compact(data)}

    def _list_repository_advisories(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/security-advisories",
            credentials,
            params=_query(params, "direction", "sort", "before", "after", "state"),
        )
        return {"repository_advisories": _compact(data)}

    def _create_repository_advisory(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "summary", "description", "vulnerabilities")
        data = self._request(
            "POST",
            f"{base}/security-advisories",
            credentials,
            json=_pick(
                params,
                "summary",
                "description",
                "cve_id",
                "vulnerabilities",
                "cwe_ids",
                "credits",
                "severity",
                "cvss_vector_string",
                "start_private_fork",
            ),
        )
        return {"repository_advisory": _compact(data)}

    def _report_vulnerability(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "summary", "description")
        data = self._request(
            "POST",
            f"{base}/security-advisories/reports",
            credentials,
            json=_pick(
                params,
                "summary",
                "description",
                "vulnerabilities",
                "cwe_ids",
                "severity",
                "cvss_vector_string",
                "start_private_fork",
            ),
        )
        return {"vulnerability": _compact(data)}

    def _get_repository_advisory(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ghsa_id")
        data = self._request(
            "GET",
            f"{base}/security-advisories/{_seg(params['ghsa_id'])}",
            credentials,
        )
        return {"repository_advisory": _compact(data)}

    def _update_repository_advisory(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ghsa_id")
        data = self._request(
            "PATCH",
            f"{base}/security-advisories/{_seg(params['ghsa_id'])}",
            credentials,
            json=_pick(
                params,
                "summary",
                "description",
                "cve_id",
                "vulnerabilities",
                "cwe_ids",
                "credits",
                "severity",
                "cvss_vector_string",
                "state",
                "collaborating_users",
                "collaborating_teams",
            ),
        )
        return {"repository_advisory": _compact(data)}

    def _list_repository_advisory_comments(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "ghsa_id")
        data = self._request(
            "GET",
            f"{base}/security-advisories/{_seg(params['ghsa_id'])}/comments",
            credentials,
            params=_query(params, "since"),
        )
        return {"repository_advisory_comments": _compact(data)}

    def _create_repository_advisory_comment(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "ghsa_id", "body")
        data = self._request(
            "POST",
            f"{base}/security-advisories/{_seg(params['ghsa_id'])}/comments",
            credentials,
            json=_pick(params, "body"),
        )
        return {"repository_advisory_comment": _compact(data)}

    def _get_repository_advisory_comment(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ghsa_id", "comment_id")
        data = self._request(
            "GET",
            f"{base}/security-advisories/{_seg(params['ghsa_id'])}/comments/{_seg(params['comment_id'])}",
            credentials,
        )
        return {"repository_advisory_comment": _compact(data)}

    def _update_repository_advisory_comment(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "ghsa_id", "comment_id", "body")
        data = self._request(
            "PATCH",
            f"{base}/security-advisories/{_seg(params['ghsa_id'])}/comments/{_seg(params['comment_id'])}",
            credentials,
            json=_pick(params, "body"),
        )
        return {"repository_advisory_comment": _compact(data)}

    def _create_repository_advisory_cve_request(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        _need(params, "ghsa_id")
        data = self._request(
            "POST",
            f"{base}/security-advisories/{_seg(params['ghsa_id'])}/cve",
            credentials,
        )
        return {"repository_advisory_cve_request": _compact(data)}

    def _create_advisory_fork(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ghsa_id")
        data = self._request(
            "POST",
            f"{base}/security-advisories/{_seg(params['ghsa_id'])}/forks",
            credentials,
        )
        return {"advisory_fork": _compact(data)}

    # --- Codespaces ----------------------------------------------------------------

    def _list_org_codespaces(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/codespaces",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _list_codespaces_org_secrets(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_codespaces_org_public_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets/public-key",
            credentials,
        )
        return {"codespaces_org_public_key": _compact(data)}

    def _get_codespaces_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"codespaces_org_secret": _compact(data)}

    def _put_codespaces_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name", "visibility")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(
                params,
                "encrypted_value",
                "key_id",
                "visibility",
                "selected_repository_ids",
            ),
        )
        return {"codespaces_org_secret": _compact(data)}

    def _delete_codespaces_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_codespaces_selected_repos_for_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_codespaces_selected_repos_for_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _add_codespaces_selected_repo_to_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_codespaces_selected_repo_from_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/codespaces/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_member_codespaces(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/members/{_seg(params['username'])}/codespaces",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _delete_org_member_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username", "codespace_name")
        data = self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/members/{_seg(params['username'])}/codespaces/{_seg(params['codespace_name'])}",
            credentials,
        )
        return {"org_member_codespace": _compact(data)}

    def _stop_org_member_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username", "codespace_name")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/members/{_seg(params['username'])}/codespaces/{_seg(params['codespace_name'])}/stop",
            credentials,
        )
        return {"org_member_codespace": _compact(data)}

    def _list_my_repo_codespaces(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/codespaces",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_repo_codespace(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "POST",
            f"{base}/codespaces",
            credentials,
            json=_pick(
                params,
                "ref",
                "location",
                "geo",
                "client_ip",
                "machine",
                "devcontainer_path",
                "multi_repo_permissions_opt_out",
                "working_directory",
                "idle_timeout_minutes",
                "display_name",
                "retention_period_minutes",
            ),
        )
        return {"repo_codespace": _compact(data)}

    def _list_repo_devcontainers(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/codespaces/devcontainers",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _list_repo_codespace_machines(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/codespaces/machines",
            credentials,
            params=_query(params, "location", "client_ip", "ref"),
        )
        return _compact(data)

    def _get_repo_codespace_defaults(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/codespaces/new",
            credentials,
            params=_query(params, "ref", "client_ip"),
        )
        return {"repo_codespace_defaults": _compact(data)}

    def _check_devcontainer_permissions(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "ref", "devcontainer_path")
        data = self._request(
            "GET",
            f"{base}/codespaces/permissions_check",
            credentials,
            params=_query(params, "ref", "devcontainer_path"),
        )
        return {"devcontainer_permissions": _compact(data)}

    def _list_codespaces_repo_secrets(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/codespaces/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_codespaces_repo_public_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/codespaces/secrets/public-key",
            credentials,
        )
        return {"codespaces_repo_public_key": _compact(data)}

    def _get_codespaces_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        data = self._request(
            "GET",
            f"{base}/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"codespaces_repo_secret": _compact(data)}

    def _put_codespaces_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        data = self._request(
            "PUT",
            f"{base}/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(params, "encrypted_value", "key_id"),
        )
        return {"codespaces_repo_secret": _compact(data)}

    def _delete_codespaces_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        self._request(
            "DELETE",
            f"{base}/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _create_pull_codespace(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "pull_number")
        data = self._request(
            "POST",
            f"{base}/pulls/{_seg(params['pull_number'])}/codespaces",
            credentials,
            json=_pick(
                params,
                "location",
                "geo",
                "client_ip",
                "machine",
                "devcontainer_path",
                "multi_repo_permissions_opt_out",
                "working_directory",
                "idle_timeout_minutes",
                "display_name",
                "retention_period_minutes",
            ),
        )
        return {"pull_codespace": _compact(data)}

    def _list_my_codespaces(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/codespaces",
            credentials,
            params=_query(params, "repository_id"),
        )
        return _compact(data)

    def _create_codespace(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            "/user/codespaces",
            credentials,
            json=_pick(
                params,
                "repository_id",
                "ref",
                "location",
                "geo",
                "client_ip",
                "machine",
                "devcontainer_path",
                "multi_repo_permissions_opt_out",
                "working_directory",
                "idle_timeout_minutes",
                "display_name",
                "retention_period_minutes",
                "pull_request",
            ),
        )
        return {"codespace": _compact(data)}

    def _list_my_codespaces_secrets(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/codespaces/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_my_codespaces_public_key(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/codespaces/secrets/public-key",
            credentials,
        )
        return {"codespaces_public_key": _compact(data)}

    def _get_my_codespaces_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "secret_name")
        data = self._request(
            "GET",
            f"/user/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"codespaces_secret": _compact(data)}

    def _put_my_codespaces_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "secret_name", "key_id")
        data = self._request(
            "PUT",
            f"/user/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(params, "encrypted_value", "key_id", "selected_repository_ids"),
        )
        return {"codespaces_secret": _compact(data)}

    def _delete_my_codespaces_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "secret_name")
        self._request(
            "DELETE",
            f"/user/codespaces/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_my_codespaces_secret_repos(self, params: dict, credentials: dict) -> dict:
        _need(params, "secret_name")
        data = self._request(
            "GET",
            f"/user/codespaces/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
        )
        return _compact(data)

    def _set_my_codespaces_secret_repos(self, params: dict, credentials: dict) -> dict:
        _need(params, "secret_name", "selected_repository_ids")
        self._request(
            "PUT",
            f"/user/codespaces/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _add_my_codespaces_secret_repo(self, params: dict, credentials: dict) -> dict:
        _need(params, "secret_name", "repository_id")
        self._request(
            "PUT",
            f"/user/codespaces/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_my_codespaces_secret_repo(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "secret_name", "repository_id")
        self._request(
            "DELETE",
            f"/user/codespaces/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name")
        data = self._request(
            "GET",
            f"/user/codespaces/{_seg(params['codespace_name'])}",
            credentials,
        )
        return {"codespace": _compact(data)}

    def _update_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name")
        data = self._request(
            "PATCH",
            f"/user/codespaces/{_seg(params['codespace_name'])}",
            credentials,
            json=_pick(params, "machine", "display_name", "recent_folders"),
        )
        return {"codespace": _compact(data)}

    def _delete_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name")
        data = self._request(
            "DELETE",
            f"/user/codespaces/{_seg(params['codespace_name'])}",
            credentials,
        )
        return {"codespace": _compact(data)}

    def _export_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name")
        data = self._request(
            "POST",
            f"/user/codespaces/{_seg(params['codespace_name'])}/exports",
            credentials,
        )
        return {"codespace": _compact(data)}

    def _get_codespace_export(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name", "export_id")
        data = self._request(
            "GET",
            f"/user/codespaces/{_seg(params['codespace_name'])}/exports/{_seg(params['export_id'])}",
            credentials,
        )
        return {"codespace_export": _compact(data)}

    def _list_codespace_machines(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name")
        data = self._request(
            "GET",
            f"/user/codespaces/{_seg(params['codespace_name'])}/machines",
            credentials,
        )
        return _compact(data)

    def _publish_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name")
        data = self._request(
            "POST",
            f"/user/codespaces/{_seg(params['codespace_name'])}/publish",
            credentials,
            json=_pick(params, "name", "private"),
        )
        return {"codespace": _compact(data)}

    def _start_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name")
        data = self._request(
            "POST",
            f"/user/codespaces/{_seg(params['codespace_name'])}/start",
            credentials,
        )
        return {"codespace": _compact(data)}

    def _stop_codespace(self, params: dict, credentials: dict) -> dict:
        _need(params, "codespace_name")
        data = self._request(
            "POST",
            f"/user/codespaces/{_seg(params['codespace_name'])}/stop",
            credentials,
        )
        return {"codespace": _compact(data)}

    # --- Packages ------------------------------------------------------------------

    def _list_org_docker_conflict_packages(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/docker/conflicts",
            credentials,
        )
        return {"org_docker_conflict_packages": _compact(data)}

    def _list_org_packages(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "package_type")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/packages",
            credentials,
            params=_query(params, "package_type", "visibility"),
        )
        return {"org_packages": _compact(data)}

    def _get_org_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "package_type", "package_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}",
            credentials,
        )
        return {"org_package": _compact(data)}

    def _delete_org_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "package_type", "package_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _restore_org_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "package_type", "package_name")
        self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/restore",
            credentials,
            params=_query(params, "token"),
        )
        return {"ok": True}

    def _list_org_package_versions(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "package_type", "package_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions",
            credentials,
            params=_query(params, "state"),
        )
        return {"org_package_versions": _compact(data)}

    def _get_org_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "package_type", "package_name", "package_version_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}",
            credentials,
        )
        return {"org_package_version": _compact(data)}

    def _delete_org_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "package_type", "package_name", "package_version_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _restore_org_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "package_type", "package_name", "package_version_id")
        self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}/restore",
            credentials,
        )
        return {"ok": True}

    def _list_my_docker_conflict_packages(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._request(
            "GET",
            "/user/docker/conflicts",
            credentials,
        )
        return {"docker_conflict_packages": _compact(data)}

    def _list_my_packages(self, params: dict, credentials: dict) -> dict:
        _need(params, "package_type")
        data = self._request(
            "GET",
            "/user/packages",
            credentials,
            params=_query(params, "package_type", "visibility"),
        )
        return {"packages": _compact(data)}

    def _get_my_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "package_type", "package_name")
        data = self._request(
            "GET",
            f"/user/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}",
            credentials,
        )
        return {"package": _compact(data)}

    def _delete_my_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "package_type", "package_name")
        self._request(
            "DELETE",
            f"/user/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _restore_my_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "package_type", "package_name")
        self._request(
            "POST",
            f"/user/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/restore",
            credentials,
            params=_query(params, "token"),
        )
        return {"ok": True}

    def _list_my_package_versions(self, params: dict, credentials: dict) -> dict:
        _need(params, "package_type", "package_name")
        data = self._request(
            "GET",
            f"/user/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions",
            credentials,
            params=_query(params, "state"),
        )
        return {"package_versions": _compact(data)}

    def _get_my_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "package_type", "package_name", "package_version_id")
        data = self._request(
            "GET",
            f"/user/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}",
            credentials,
        )
        return {"package_version": _compact(data)}

    def _delete_my_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "package_type", "package_name", "package_version_id")
        self._request(
            "DELETE",
            f"/user/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _restore_my_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "package_type", "package_name", "package_version_id")
        self._request(
            "POST",
            f"/user/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}/restore",
            credentials,
        )
        return {"ok": True}

    def _list_user_docker_conflict_packages(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/docker/conflicts",
            credentials,
        )
        return {"user_docker_conflict_packages": _compact(data)}

    def _list_user_packages(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "package_type")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/packages",
            credentials,
            params=_query(params, "package_type", "visibility"),
        )
        return {"user_packages": _compact(data)}

    def _get_user_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "package_type", "package_name")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}",
            credentials,
        )
        return {"user_package": _compact(data)}

    def _delete_user_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "package_type", "package_name")
        self._request(
            "DELETE",
            f"/users/{_seg(params['username'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _restore_user_package(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "package_type", "package_name")
        self._request(
            "POST",
            f"/users/{_seg(params['username'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/restore",
            credentials,
            params=_query(params, "token"),
        )
        return {"ok": True}

    def _list_user_package_versions(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "package_type", "package_name")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions",
            credentials,
        )
        return {"user_package_versions": _compact(data)}

    def _get_user_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "package_type", "package_name", "package_version_id")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}",
            credentials,
        )
        return {"user_package_version": _compact(data)}

    def _delete_user_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "package_type", "package_name", "package_version_id")
        self._request(
            "DELETE",
            f"/users/{_seg(params['username'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _restore_user_package_version(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "package_type", "package_name", "package_version_id")
        self._request(
            "POST",
            f"/users/{_seg(params['username'])}/packages/{_seg(params['package_type'])}/{_seg(params['package_name'])}/versions/{_seg(params['package_version_id'])}/restore",
            credentials,
        )
        return {"ok": True}

    # --- Projects ------------------------------------------------------------------

    def _list_org_projects(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/projectsV2",
            credentials,
            params=_query(params, "q", "before", "after"),
        )
        return {"org_projects": _compact(data)}

    def _get_org_project(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}",
            credentials,
        )
        return {"org_project": _compact(data)}

    def _create_org_project_draft_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number", "title")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/drafts",
            credentials,
            json=_pick(params, "title", "body"),
        )
        return {"org_project_draft_item": _compact(data)}

    def _list_org_project_fields(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/fields",
            credentials,
            params=_query(params, "before", "after"),
        )
        return {"org_project_fields": _compact(data)}

    def _create_org_project_field(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number")
        if params.get("issue_field_id") is not None:
            body = {"issue_field_id": params["issue_field_id"]}
        else:
            body = _project_field_body(params)
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/fields",
            credentials,
            json=body,
        )
        return {"org_project_field": _compact(data)}

    def _get_org_project_field(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number", "field_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/fields/{_seg(params['field_id'])}",
            credentials,
        )
        return {"org_project_field": _compact(data)}

    def _list_org_project_items(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/items",
            credentials,
            params=_query(params, "q", "fields", "before", "after"),
        )
        return {"org_project_items": _compact(data)}

    def _add_org_project_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number", "type")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/items",
            credentials,
            json=_pick(params, "type", "id", "owner", "repo", "number"),
        )
        return {"org_project_item": _compact(data)}

    def _get_org_project_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number", "item_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/items/{_seg(params['item_id'])}",
            credentials,
            params=_query(params, "fields"),
        )
        return {"org_project_item": _compact(data)}

    def _update_org_project_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number", "item_id", "fields")
        data = self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/items/{_seg(params['item_id'])}",
            credentials,
            json=_pick(params, "fields"),
        )
        return {"org_project_item": _compact(data)}

    def _delete_org_project_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number", "item_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/items/{_seg(params['item_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _create_org_project_view(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number", "name", "layout")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/views",
            credentials,
            json=_pick(
                params,
                "name",
                "layout",
                "filter",
                "visible_fields",
                "sort_by",
                "group_by",
                "vertical_group_by",
            ),
        )
        return {"org_project_view": _compact(data)}

    def _list_org_project_view_items(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "project_number", "view_number")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/projectsV2/{_seg(params['project_number'])}/views/{_seg(params['view_number'])}/items",
            credentials,
            params=_query(params, "fields", "before", "after"),
        )
        return {"org_project_view_items": _compact(data)}

    def _create_my_project_draft_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "user_id", "project_number", "title")
        data = self._request(
            "POST",
            f"/user/{_seg(params['user_id'])}/projectsV2/{_seg(params['project_number'])}/drafts",
            credentials,
            json=_pick(params, "title", "body"),
        )
        return {"project_draft_item": _compact(data)}

    def _create_user_project_view(self, params: dict, credentials: dict) -> dict:
        _need(params, "user_id", "project_number", "name", "layout")
        data = self._request(
            "POST",
            f"/users/{_seg(params['user_id'])}/projectsV2/{_seg(params['project_number'])}/views",
            credentials,
            json=_pick(
                params,
                "name",
                "layout",
                "filter",
                "visible_fields",
                "sort_by",
                "group_by",
                "vertical_group_by",
            ),
        )
        return {"user_project_view": _compact(data)}

    def _list_user_projects(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/projectsV2",
            credentials,
            params=_query(params, "q", "before", "after"),
        )
        return {"user_projects": _compact(data)}

    def _get_user_project(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}",
            credentials,
        )
        return {"user_project": _compact(data)}

    def _list_user_project_fields(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/fields",
            credentials,
            params=_query(params, "before", "after"),
        )
        return {"user_project_fields": _compact(data)}

    def _create_user_project_field(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number")
        data = self._request(
            "POST",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/fields",
            credentials,
            json=_project_field_body(params),
        )
        return {"user_project_field": _compact(data)}

    def _get_user_project_field(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number", "field_id")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/fields/{_seg(params['field_id'])}",
            credentials,
        )
        return {"user_project_field": _compact(data)}

    def _list_user_project_items(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/items",
            credentials,
            params=_query(params, "before", "after", "q", "fields"),
        )
        return {"user_project_items": _compact(data)}

    def _add_user_project_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number", "type")
        data = self._request(
            "POST",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/items",
            credentials,
            json=_pick(params, "type", "id", "owner", "repo", "number"),
        )
        return {"user_project_item": _compact(data)}

    def _get_user_project_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number", "item_id")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/items/{_seg(params['item_id'])}",
            credentials,
            params=_query(params, "fields"),
        )
        return {"user_project_item": _compact(data)}

    def _update_user_project_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number", "item_id", "fields")
        data = self._request(
            "PATCH",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/items/{_seg(params['item_id'])}",
            credentials,
            json=_pick(params, "fields"),
        )
        return {"user_project_item": _compact(data)}

    def _delete_user_project_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number", "item_id")
        self._request(
            "DELETE",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/items/{_seg(params['item_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_user_project_view_items(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "project_number", "view_number")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/projectsV2/{_seg(params['project_number'])}/views/{_seg(params['view_number'])}/items",
            credentials,
            params=_query(params, "fields", "before", "after"),
        )
        return {"user_project_view_items": _compact(data)}

    # --- Copilot, Copilot Spaces, and agents ---------------------------------------

    def _list_my_agent_automations(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/agents/automations",
            credentials,
            params=_query(params, "type"),
        )
        return {"agent_automations": _compact(data)}

    def _list_repo_agent_automations(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo")
        data = self._request(
            "GET",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations",
            credentials,
            params=_query(params, "type"),
        )
        return _compact(data)

    def _create_repo_agent_automation(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "name", "prompt")
        data = self._request(
            "POST",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations",
            credentials,
            json=_pick(
                params,
                "name",
                "triggers",
                "prompt",
                "model",
                "reasoning_effort",
                "tools",
                "enabled",
                "type",
                "require_actor_write_permission",
                "continuous_history",
            ),
        )
        return {"repo_agent_automation": _compact(data)}

    def _list_agent_automation_tools(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo")
        data = self._request(
            "GET",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations/available-tools",
            credentials,
        )
        return {"agent_automation_tools": _compact(data)}

    def _list_agent_automation_triggers(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo")
        data = self._request(
            "GET",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations/available-triggers",
            credentials,
        )
        return {"agent_automation_triggers": _compact(data)}

    def _get_repo_agent_automation(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "automation_id")
        data = self._request(
            "GET",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations/{_seg(params['automation_id'])}",
            credentials,
        )
        return {"repo_agent_automation": _compact(data)}

    def _update_repo_agent_automation(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "automation_id")
        data = self._request(
            "PATCH",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations/{_seg(params['automation_id'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "enabled",
                "require_actor_write_permission",
                "continuous_history",
                "model",
                "reasoning_effort",
                "triggers",
                "prompt",
                "tools",
            ),
        )
        return {"repo_agent_automation": _compact(data)}

    def _delete_repo_agent_automation(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "automation_id")
        self._request(
            "DELETE",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations/{_seg(params['automation_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_agent_automation_tasks(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "automation_id")
        data = self._request(
            "GET",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations/{_seg(params['automation_id'])}/tasks",
            credentials,
            params=_query(params, "sort", "direction", "state", "is_archived"),
        )
        return {"agent_automation_tasks": _compact(data)}

    def _run_agent_automation(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "automation_id", "event")
        data = self._request(
            "POST",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/automations/{_seg(params['automation_id'])}/tasks",
            credentials,
            json=_pick(params, "event", "context"),
        )
        return {"agent_automation": _compact(data)}

    def _get_agent_merge_enrollment(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "pull_number")
        data = self._request(
            "GET",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/pulls/{_seg(params['pull_number'])}/agent-merge",
            credentials,
        )
        return {"agent_merge_enrollment": _compact(data)}

    def _set_agent_merge_enrollment(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "pull_number", "allowed_actions")
        data = self._request(
            "PUT",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/pulls/{_seg(params['pull_number'])}/agent-merge",
            credentials,
            json=_pick(params, "allowed_actions"),
        )
        return {"agent_merge_enrollment": _compact(data)}

    def _delete_agent_merge_enrollment(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "repo", "pull_number")
        self._request(
            "DELETE",
            f"/agents/repos/{_seg(params['owner'])}/{_seg(params['repo'])}/pulls/{_seg(params['pull_number'])}/agent-merge",
            credentials,
        )
        return {"deleted": True}

    def _list_agent_org_secrets(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/agents/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_agent_org_public_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/agents/secrets/public-key",
            credentials,
        )
        return {"agent_org_public_key": _compact(data)}

    def _get_agent_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/agents/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"agent_org_secret": _compact(data)}

    def _put_agent_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name", "encrypted_value", "key_id", "visibility")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/agents/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(
                params,
                "encrypted_value",
                "key_id",
                "visibility",
                "selected_repository_ids",
            ),
        )
        return {"agent_org_secret": _compact(data)}

    def _delete_agent_org_secret(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "secret_name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/agents/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_agent_selected_repos_for_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/agents/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_agent_selected_repos_for_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/agents/secrets/{_seg(params['secret_name'])}/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _add_agent_selected_repo_to_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/agents/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_agent_selected_repo_from_org_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "secret_name", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/agents/secrets/{_seg(params['secret_name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_agent_org_variables(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/agents/variables",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_agent_org_variable(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name", "value", "visibility")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/agents/variables",
            credentials,
            json=_pick(
                params, "name", "value", "visibility", "selected_repository_ids"
            ),
        )
        return {"agent_org_variable": _compact(data)}

    def _get_agent_org_variable(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/agents/variables/{_seg(params['name'])}",
            credentials,
        )
        return {"agent_org_variable": _compact(data)}

    def _update_agent_org_variable(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name")
        body = _pick(params, "value", "visibility", "selected_repository_ids")
        if params.get("new_name") is not None:
            body["name"] = params["new_name"]
        self._request(
            "PATCH",
            f"/orgs/{_seg(params['org'])}/agents/variables/{_seg(params['name'])}",
            credentials,
            json=body,
        )
        return {"ok": True}

    def _delete_agent_org_variable(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/agents/variables/{_seg(params['name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_agent_selected_repos_for_org_variable(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/agents/variables/{_seg(params['name'])}/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_agent_selected_repos_for_org_variable(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/agents/variables/{_seg(params['name'])}/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _add_agent_selected_repo_to_org_variable(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/agents/variables/{_seg(params['name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_agent_selected_repo_from_org_variable(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "name", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/agents/variables/{_seg(params['name'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_copilot_spaces(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot-spaces",
            credentials,
            params=_query(params, "before", "after"),
        )
        return {"org_copilot_spaces": _compact(data)}

    def _create_org_copilot_space(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "name")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/copilot-spaces",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "general_instructions",
                "base_role",
                "resources_attributes",
            ),
        )
        return {"org_copilot_space": _compact(data)}

    def _get_org_copilot_space(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "space_number")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}",
            credentials,
        )
        return {"org_copilot_space": _compact(data)}

    def _update_org_copilot_space(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "space_number")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "general_instructions",
                "base_role",
                "resources_attributes",
            ),
        )
        return {"org_copilot_space": _compact(data)}

    def _delete_org_copilot_space(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "space_number")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_copilot_space_collaborators(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "space_number")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/collaborators",
            credentials,
        )
        return {"org_copilot_space_collaborators": _compact(data)}

    def _add_org_copilot_space_collaborator(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "space_number", "actor_type", "actor_identifier", "role")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/collaborators",
            credentials,
            json=_pick(params, "actor_type", "actor_identifier", "role"),
        )
        return {"org_copilot_space_collaborator": _compact(data)}

    def _update_org_copilot_space_collaborator(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "space_number", "actor_type", "actor_identifier", "role")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/collaborators/{_seg(params['actor_type'])}/{_seg(params['actor_identifier'])}",
            credentials,
            json=_pick(params, "role"),
        )
        return {"org_copilot_space_collaborator": _compact(data)}

    def _remove_org_copilot_space_collaborator(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "space_number", "actor_type", "actor_identifier")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/collaborators/{_seg(params['actor_type'])}/{_seg(params['actor_identifier'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_org_copilot_space_resources(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "space_number")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/resources",
            credentials,
        )
        return {"org_copilot_space_resources": _compact(data)}

    def _create_org_copilot_space_resource(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "space_number", "resource_type", "metadata")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/resources",
            credentials,
            json=_pick(params, "resource_type", "metadata"),
        )
        return {"org_copilot_space_resource": _compact(data)}

    def _get_org_copilot_space_resource(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "space_number", "space_resource_id")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/resources/{_seg(params['space_resource_id'])}",
            credentials,
        )
        return {"org_copilot_space_resource": _compact(data)}

    def _update_org_copilot_space_resource(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "space_number", "space_resource_id")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/resources/{_seg(params['space_resource_id'])}",
            credentials,
            json=_pick(params, "metadata"),
        )
        return {"org_copilot_space_resource": _compact(data)}

    def _delete_org_copilot_space_resource(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "space_number", "space_resource_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/copilot-spaces/{_seg(params['space_number'])}/resources/{_seg(params['space_resource_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_copilot_org_billing(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/billing",
            credentials,
        )
        return {"copilot_org_billing": _compact(data)}

    def _list_copilot_seats(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/billing/seats",
            credentials,
            params=_query(params),
        )
        return {"copilot_seats": _compact(data)}

    def _add_copilot_seats_for_teams(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "selected_teams")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/copilot/billing/selected_teams",
            credentials,
            json=_pick(params, "selected_teams"),
        )
        return {"copilot_seats_for_teams": _compact(data)}

    def _cancel_copilot_seat_assignment_for_teams(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "selected_teams")
        data = self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/copilot/billing/selected_teams",
            credentials,
            json=_pick(params, "selected_teams"),
        )
        return {"copilot_seat_assignment_for_teams": _compact(data)}

    def _add_copilot_seats_for_users(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "selected_usernames")
        data = self._request(
            "POST",
            f"/orgs/{_seg(params['org'])}/copilot/billing/selected_users",
            credentials,
            json=_pick(params, "selected_usernames"),
        )
        return {"copilot_seats_for_users": _compact(data)}

    def _cancel_copilot_seat_assignment_for_users(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "selected_usernames")
        data = self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/copilot/billing/selected_users",
            credentials,
            json=_pick(params, "selected_usernames"),
        )
        return {"copilot_seat_assignment_for_users": _compact(data)}

    def _get_copilot_coding_agent_permissions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/coding-agent/permissions",
            credentials,
        )
        return {"copilot_coding_agent_permissions": _compact(data)}

    def _set_copilot_coding_agent_permissions_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "enabled_repositories")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/copilot/coding-agent/permissions",
            credentials,
            json=_pick(params, "enabled_repositories"),
        )
        return {"ok": True}

    def _list_copilot_coding_agent_selected_repositories_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/coding-agent/permissions/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _set_copilot_coding_agent_selected_repositories_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "selected_repository_ids")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/copilot/coding-agent/permissions/repositories",
            credentials,
            json=_pick(params, "selected_repository_ids"),
        )
        return {"ok": True}

    def _enable_copilot_coding_agent_for_repository_in_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_id")
        self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/copilot/coding-agent/permissions/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _disable_copilot_coding_agent_for_repository_in_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "repository_id")
        self._request(
            "DELETE",
            f"/orgs/{_seg(params['org'])}/copilot/coding-agent/permissions/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_copilot_content_exclusion_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/content_exclusion",
            credentials,
        )
        return {"copilot_content_exclusion": _compact(data)}

    def _set_copilot_content_exclusion_for_org(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "fields")
        data = self._request(
            "PUT",
            f"/orgs/{_seg(params['org'])}/copilot/content_exclusion",
            credentials,
            json=params.get("fields"),
        )
        return {"copilot_content_exclusion": _compact(data)}

    def _get_copilot_org_one_day_metrics(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "day")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/metrics/reports/organization-1-day",
            credentials,
            params=_query(params, "day"),
        )
        return {"copilot_org_one_day_metrics": _compact(data)}

    def _get_copilot_org_metrics(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/metrics/reports/organization-28-day/latest",
            credentials,
        )
        return {"copilot_org_metrics": _compact(data)}

    def _get_copilot_org_repos_one_day_report(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "day")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/metrics/reports/repos-1-day",
            credentials,
            params=_query(params, "day"),
        )
        return {"copilot_org_repos_one_day_report": _compact(data)}

    def _get_copilot_org_user_teams_one_day_report(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "day")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/metrics/reports/user-teams-1-day",
            credentials,
            params=_query(params, "day"),
        )
        return {"copilot_org_user_teams_one_day_report": _compact(data)}

    def _get_copilot_org_users_one_day_metrics(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "org", "day")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/metrics/reports/users-1-day",
            credentials,
            params=_query(params, "day"),
        )
        return {"copilot_org_users_one_day_metrics": _compact(data)}

    def _get_copilot_org_users_metrics(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/copilot/metrics/reports/users-28-day/latest",
            credentials,
        )
        return {"copilot_org_users_metrics": _compact(data)}

    def _get_copilot_seat(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "username")
        data = self._request(
            "GET",
            f"/orgs/{_seg(params['org'])}/members/{_seg(params['username'])}/copilot",
            credentials,
        )
        return {"copilot_seat": _compact(data)}

    def _list_agent_repo_organization_secrets(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/agents/organization-secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _list_agent_repo_organization_variables(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/agents/organization-variables",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _list_agent_repo_secrets(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/agents/secrets",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _get_agent_repo_public_key(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/agents/secrets/public-key",
            credentials,
        )
        return {"agent_repo_public_key": _compact(data)}

    def _get_agent_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        data = self._request(
            "GET",
            f"{base}/agents/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"agent_repo_secret": _compact(data)}

    def _put_agent_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name", "encrypted_value", "key_id")
        data = self._request(
            "PUT",
            f"{base}/agents/secrets/{_seg(params['secret_name'])}",
            credentials,
            json=_pick(params, "encrypted_value", "key_id"),
        )
        return {"agent_repo_secret": _compact(data)}

    def _delete_agent_repo_secret(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "secret_name")
        self._request(
            "DELETE",
            f"{base}/agents/secrets/{_seg(params['secret_name'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_agent_repo_variables(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/agents/variables",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _create_agent_repo_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name", "value")
        data = self._request(
            "POST",
            f"{base}/agents/variables",
            credentials,
            json=_pick(params, "name", "value"),
        )
        return {"agent_repo_variable": _compact(data)}

    def _get_agent_repo_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        data = self._request(
            "GET",
            f"{base}/agents/variables/{_seg(params['name'])}",
            credentials,
        )
        return {"agent_repo_variable": _compact(data)}

    def _update_agent_repo_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        body = _pick(params, "value")
        if params.get("new_name") is not None:
            body["name"] = params["new_name"]
        self._request(
            "PATCH",
            f"{base}/agents/variables/{_seg(params['name'])}",
            credentials,
            json=body,
        )
        return {"ok": True}

    def _delete_agent_repo_variable(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        _need(params, "name")
        self._request(
            "DELETE",
            f"{base}/agents/variables/{_seg(params['name'])}",
            credentials,
        )
        return {"deleted": True}

    def _get_copilot_cloud_agent_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/copilot/cloud-agent/configuration",
            credentials,
        )
        return {"copilot_cloud_agent_configuration": _compact(data)}

    def _list_user_copilot_spaces(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/copilot-spaces",
            credentials,
            params=_query(params, "before", "after"),
        )
        return {"user_copilot_spaces": _compact(data)}

    def _create_user_copilot_space(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "name")
        data = self._request(
            "POST",
            f"/users/{_seg(params['username'])}/copilot-spaces",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "general_instructions",
                "base_role",
                "resources_attributes",
            ),
        )
        return {"user_copilot_space": _compact(data)}

    def _get_user_copilot_space(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "space_number")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}",
            credentials,
        )
        return {"user_copilot_space": _compact(data)}

    def _update_user_copilot_space(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "space_number")
        data = self._request(
            "PUT",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}",
            credentials,
            json=_pick(
                params,
                "name",
                "description",
                "general_instructions",
                "base_role",
                "resources_attributes",
            ),
        )
        return {"user_copilot_space": _compact(data)}

    def _delete_user_copilot_space(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "space_number")
        self._request(
            "DELETE",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_user_copilot_space_collaborators(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "username", "space_number")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/collaborators",
            credentials,
        )
        return {"user_copilot_space_collaborators": _compact(data)}

    def _add_user_copilot_space_collaborator(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(
            params, "username", "space_number", "actor_type", "actor_identifier", "role"
        )
        data = self._request(
            "POST",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/collaborators",
            credentials,
            json=_pick(params, "actor_type", "actor_identifier", "role"),
        )
        return {"user_copilot_space_collaborator": _compact(data)}

    def _update_user_copilot_space_collaborator(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(
            params, "username", "space_number", "actor_type", "actor_identifier", "role"
        )
        data = self._request(
            "PUT",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/collaborators/{_seg(params['actor_type'])}/{_seg(params['actor_identifier'])}",
            credentials,
            json=_pick(params, "role"),
        )
        return {"user_copilot_space_collaborator": _compact(data)}

    def _remove_user_copilot_space_collaborator(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "username", "space_number", "actor_type", "actor_identifier")
        self._request(
            "DELETE",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/collaborators/{_seg(params['actor_type'])}/{_seg(params['actor_identifier'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_user_copilot_space_resources(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "username", "space_number")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/resources",
            credentials,
        )
        return {"user_copilot_space_resources": _compact(data)}

    def _create_user_copilot_space_resource(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "username", "space_number", "resource_type", "metadata")
        data = self._request(
            "POST",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/resources",
            credentials,
            json=_pick(params, "resource_type", "metadata"),
        )
        return {"user_copilot_space_resource": _compact(data)}

    def _get_user_copilot_space_resource(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "space_number", "space_resource_id")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/resources/{_seg(params['space_resource_id'])}",
            credentials,
        )
        return {"user_copilot_space_resource": _compact(data)}

    def _update_user_copilot_space_resource(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "username", "space_number", "space_resource_id")
        data = self._request(
            "PUT",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/resources/{_seg(params['space_resource_id'])}",
            credentials,
            json=_pick(params, "metadata"),
        )
        return {"user_copilot_space_resource": _compact(data)}

    def _delete_user_copilot_space_resource(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "username", "space_number", "space_resource_id")
        self._request(
            "DELETE",
            f"/users/{_seg(params['username'])}/copilot-spaces/{_seg(params['space_number'])}/resources/{_seg(params['space_resource_id'])}",
            credentials,
        )
        return {"deleted": True}

    # --- Users: keys, emails, installations, attestations --------------------------

    def _set_my_primary_email_visibility(self, params: dict, credentials: dict) -> dict:
        _need(params, "visibility")
        data = self._request(
            "PATCH",
            "/user/email/visibility",
            credentials,
            json=_pick(params, "visibility"),
        )
        return {"primary_email_visibility": _compact(data)}

    def _add_my_email(self, params: dict, credentials: dict) -> dict:
        _need(params, "emails")
        data = self._request(
            "POST",
            "/user/emails",
            credentials,
            json=_pick(params, "emails"),
        )
        return {"email": _compact(data)}

    def _delete_my_email(self, params: dict, credentials: dict) -> dict:
        _need(params, "emails")
        self._request(
            "DELETE",
            "/user/emails",
            credentials,
            json=_pick(params, "emails"),
        )
        return {"deleted": True}

    def _list_my_gpg_keys(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/gpg_keys",
            credentials,
            params=_query(params),
        )
        return {"gpg_keys": _compact(data)}

    def _create_my_gpg_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "armored_public_key")
        data = self._request(
            "POST",
            "/user/gpg_keys",
            credentials,
            json=_pick(params, "name", "armored_public_key"),
        )
        return {"gpg_key": _compact(data)}

    def _get_my_gpg_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "gpg_key_id")
        data = self._request(
            "GET",
            f"/user/gpg_keys/{_seg(params['gpg_key_id'])}",
            credentials,
        )
        return {"gpg_key": _compact(data)}

    def _delete_my_gpg_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "gpg_key_id")
        self._request(
            "DELETE",
            f"/user/gpg_keys/{_seg(params['gpg_key_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_my_installations(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/installations",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _list_my_installation_repos(self, params: dict, credentials: dict) -> dict:
        _need(params, "installation_id")
        data = self._request(
            "GET",
            f"/user/installations/{_seg(params['installation_id'])}/repositories",
            credentials,
            params=_query(params),
        )
        return _compact(data)

    def _add_installation_repo(self, params: dict, credentials: dict) -> dict:
        _need(params, "installation_id", "repository_id")
        self._request(
            "PUT",
            f"/user/installations/{_seg(params['installation_id'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"ok": True}

    def _remove_installation_repo(self, params: dict, credentials: dict) -> dict:
        _need(params, "installation_id", "repository_id")
        self._request(
            "DELETE",
            f"/user/installations/{_seg(params['installation_id'])}/repositories/{_seg(params['repository_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_my_public_ssh_keys(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/keys",
            credentials,
            params=_query(params),
        )
        return {"public_ssh_keys": _compact(data)}

    def _create_my_public_ssh_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "key")
        data = self._request(
            "POST",
            "/user/keys",
            credentials,
            json=_pick(params, "title", "key"),
        )
        return {"public_ssh_key": _compact(data)}

    def _get_my_public_ssh_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "key_id")
        data = self._request(
            "GET",
            f"/user/keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"public_ssh_key": _compact(data)}

    def _delete_my_public_ssh_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "key_id")
        self._request(
            "DELETE",
            f"/user/keys/{_seg(params['key_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _add_social_accounts(self, params: dict, credentials: dict) -> dict:
        _need(params, "account_urls")
        data = self._request(
            "POST",
            "/user/social_accounts",
            credentials,
            json=_pick(params, "account_urls"),
        )
        return {"social_accounts": _compact(data)}

    def _delete_social_accounts(self, params: dict, credentials: dict) -> dict:
        _need(params, "account_urls")
        self._request(
            "DELETE",
            "/user/social_accounts",
            credentials,
            json=_pick(params, "account_urls"),
        )
        return {"deleted": True}

    def _list_my_ssh_signing_keys(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/user/ssh_signing_keys",
            credentials,
            params=_query(params),
        )
        return {"ssh_signing_keys": _compact(data)}

    def _create_my_ssh_signing_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "key")
        data = self._request(
            "POST",
            "/user/ssh_signing_keys",
            credentials,
            json=_pick(params, "title", "key"),
        )
        return {"ssh_signing_key": _compact(data)}

    def _get_my_ssh_signing_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "ssh_signing_key_id")
        data = self._request(
            "GET",
            f"/user/ssh_signing_keys/{_seg(params['ssh_signing_key_id'])}",
            credentials,
        )
        return {"ssh_signing_key": _compact(data)}

    def _delete_my_ssh_signing_key(self, params: dict, credentials: dict) -> dict:
        _need(params, "ssh_signing_key_id")
        self._request(
            "DELETE",
            f"/user/ssh_signing_keys/{_seg(params['ssh_signing_key_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_user_attestations_bulk(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "subject_digests")
        data = self._request(
            "POST",
            f"/users/{_seg(params['username'])}/attestations/bulk-list",
            credentials,
            params=_query(params, "before", "after"),
            json=_pick(params, "subject_digests", "predicate_type"),
        )
        return {"user_attestations_bulk": _compact(data)}

    def _delete_user_attestations_bulk(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        self._request(
            "POST",
            f"/users/{_seg(params['username'])}/attestations/delete-request",
            credentials,
            json=_pick(params, "subject_digests", "attestation_ids"),
        )
        return {"ok": True}

    def _delete_user_attestations_by_digest(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "username", "subject_digest")
        self._request(
            "DELETE",
            f"/users/{_seg(params['username'])}/attestations/digest/{_seg(params['subject_digest'])}",
            credentials,
        )
        return {"deleted": True}

    def _delete_user_attestation(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "attestation_id")
        self._request(
            "DELETE",
            f"/users/{_seg(params['username'])}/attestations/{_seg(params['attestation_id'])}",
            credentials,
        )
        return {"deleted": True}

    def _list_user_attestations(self, params: dict, credentials: dict) -> dict:
        _need(params, "username", "subject_digest")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/attestations/{_seg(params['subject_digest'])}",
            credentials,
            params=_query(params, "before", "after", "predicate_type"),
        )
        return {"user_attestations": _compact(data)}

    def _list_user_ssh_signing_keys(self, params: dict, credentials: dict) -> dict:
        _need(params, "username")
        data = self._request(
            "GET",
            f"/users/{_seg(params['username'])}/ssh_signing_keys",
            credentials,
            params=_query(params),
        )
        return {"user_ssh_signing_keys": _compact(data)}

    # --- Meta: licenses, gitignore, emojis, markdown, rate limit -------------------

    def _get_api_root(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/",
            credentials,
        )
        return {"api_root": _compact(data)}

    def _list_codes_of_conduct(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/codes_of_conduct",
            credentials,
        )
        return {"codes_of_conduct": _compact(data)}

    def _get_code_of_conduct(self, params: dict, credentials: dict) -> dict:
        _need(params, "key")
        data = self._request(
            "GET",
            f"/codes_of_conduct/{_seg(params['key'])}",
            credentials,
        )
        return {"code_of_conduct": _compact(data)}

    def _list_emojis(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/emojis",
            credentials,
        )
        return {"emojis": _compact(data)}

    def _list_gitignore_templates(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/gitignore/templates",
            credentials,
        )
        return {"gitignore_templates": _compact(data)}

    def _get_gitignore_template(self, params: dict, credentials: dict) -> dict:
        _need(params, "name")
        data = self._request(
            "GET",
            f"/gitignore/templates/{_seg(params['name'])}",
            credentials,
        )
        return {"gitignore_template": _compact(data)}

    def _list_licenses(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/licenses",
            credentials,
            params=_query(params, "featured"),
        )
        return {"licenses": _compact(data)}

    def _get_license(self, params: dict, credentials: dict) -> dict:
        _need(params, "license")
        data = self._request(
            "GET",
            f"/licenses/{_seg(params['license'])}",
            credentials,
        )
        return {"license": _compact(data)}

    def _render_markdown(self, params: dict, credentials: dict) -> dict:
        _need(params, "text")
        resp = self.http.request(
            "POST",
            "/markdown",
            headers=self._headers(credentials),
            json=_pick(params, "text", "mode", "context"),
        )
        return {"html": resp.text}

    def _get_meta(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/meta",
            credentials,
        )
        return {"meta": _compact(data)}

    def _get_rate_limit(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/rate_limit",
            credentials,
        )
        return {"rate_limit": _compact(data)}

    def _get_repo_license(self, params: dict, credentials: dict) -> dict:
        base = _repo_base(params)
        data = self._request(
            "GET",
            f"{base}/license",
            credentials,
            params=_query(params, "ref"),
        )
        return {"repo_license": _compact(data)}

    def _list_api_versions(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/versions",
            credentials,
        )
        return {"api_versions": _compact(data)}

    def _get_zen(self, params: dict, credentials: dict) -> dict:
        resp = self.http.request("GET", "/zen", headers=self._headers(credentials))
        return {"zen": resp.text}

    # --- GraphQL ------------------------------------------------------------

    def _graphql(self, query: str, variables: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            "/graphql",
            credentials,
            json={"query": query, "variables": variables},
        )
        if data.get("errors"):
            raise _graphql_error(data["errors"])
        return data.get("data") or {}

    def _mutate(
        self, name: str, fields: dict, selection: str, credentials: dict
    ) -> dict:
        input_type = name[0].upper() + name[1:] + "Input"
        query = (
            f"mutation($input: {input_type}!) "
            f"{{ {name}(input: $input) {{ {selection} }} }}"
        )
        data = self._graphql(query, {"input": _drop_none(fields)}, credentials)
        return data.get(name) or {}

    def _node_id(self, path: str, credentials: dict) -> str:
        return self._request("GET", path, credentials)["node_id"]

    def _repo_graphql(
        self, query: str, params: dict, credentials: dict, **variables
    ) -> dict:
        owner, repo = _require_repo(params)
        data = self._graphql(
            query, {"owner": owner, "name": repo, **variables}, credentials
        )
        if not data.get("repository"):
            raise ExecutionError(NOT_FOUND, f"repository {owner}/{repo} not found")
        return data["repository"]

    def _pull_node(self, params: dict, credentials: dict) -> str:
        _need(params, "number")
        base = _repo_base(params)
        return self._node_id(f"{base}/pulls/{int(params['number'])}", credentials)

    # --- GraphQL: pull requests ----------------------------------------------

    def _mark_pull_ready_for_review(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "markPullRequestReadyForReview",
            {"pullRequestId": self._pull_node(params, credentials)},
            "pullRequest { number isDraft url }",
            credentials,
        )
        return {"pull": _gql(data.get("pullRequest"))}

    def _convert_pull_to_draft(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "convertPullRequestToDraft",
            {"pullRequestId": self._pull_node(params, credentials)},
            "pullRequest { number isDraft url }",
            credentials,
        )
        return {"pull": _gql(data.get("pullRequest"))}

    def _enable_pull_auto_merge(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "enablePullRequestAutoMerge",
            {
                "pullRequestId": self._pull_node(params, credentials),
                "mergeMethod": _upper(params.get("merge_method")),
                "commitHeadline": params.get("commit_title"),
                "commitBody": params.get("commit_message"),
                "authorEmail": params.get("author_email"),
                "expectedHeadOid": params.get("expected_head_sha"),
            },
            "pullRequest { number autoMergeRequest "
            "{ enabledAt mergeMethod enabledBy { login } } }",
            credentials,
        )
        return {"pull": _gql(data.get("pullRequest"))}

    def _disable_pull_auto_merge(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "disablePullRequestAutoMerge",
            {"pullRequestId": self._pull_node(params, credentials)},
            "pullRequest { number autoMergeRequest { enabledAt } }",
            credentials,
        )
        return {"pull": _gql(data.get("pullRequest"))}

    def _enqueue_pull(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "enqueuePullRequest",
            {
                "pullRequestId": self._pull_node(params, credentials),
                "jump": params.get("jump"),
                "expectedHeadOid": params.get("expected_head_sha"),
            },
            "mergeQueueEntry { id position state enqueuedAt estimatedTimeToMerge }",
            credentials,
        )
        return {"merge_queue_entry": _gql(data.get("mergeQueueEntry"))}

    def _dequeue_pull(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "dequeuePullRequest",
            {"id": self._pull_node(params, credentials)},
            "mergeQueueEntry { id state }",
            credentials,
        )
        return {"merge_queue_entry": _gql(data.get("mergeQueueEntry"))}

    def _get_merge_queue(self, params: dict, credentials: dict) -> dict:
        repo = self._repo_graphql(
            _Q_MERGE_QUEUE,
            params,
            credentials,
            branch=params.get("branch"),
            **_cursor(params),
        )
        queue = repo.get("mergeQueue")
        if not queue:
            return {"merge_queue": None, "entries": [], "next_cursor": None}
        entries = queue.pop("entries", None)
        return {"merge_queue": _gql(queue), **_page(entries, "entries")}

    def _list_pull_review_threads(self, params: dict, credentials: dict) -> dict:
        _need(params, "number")
        repo = self._repo_graphql(
            _Q_REVIEW_THREADS,
            params,
            credentials,
            number=int(params["number"]),
            **_cursor(params),
        )
        pull = repo.get("pullRequest") or {}
        return _page(pull.get("reviewThreads"), "threads")

    def _resolve_review_thread(self, params: dict, credentials: dict) -> dict:
        _need(params, "thread_id")
        data = self._mutate(
            "resolveReviewThread",
            {"threadId": params["thread_id"]},
            "thread { id isResolved resolvedBy { login } }",
            credentials,
        )
        return {"thread": _gql(data.get("thread"))}

    def _unresolve_review_thread(self, params: dict, credentials: dict) -> dict:
        _need(params, "thread_id")
        data = self._mutate(
            "unresolveReviewThread",
            {"threadId": params["thread_id"]},
            "thread { id isResolved }",
            credentials,
        )
        return {"thread": _gql(data.get("thread"))}

    def _mark_pull_file_viewed(self, params: dict, credentials: dict) -> dict:
        _need(params, "path")
        self._mutate(
            "markFileAsViewed",
            {
                "pullRequestId": self._pull_node(params, credentials),
                "path": params["path"],
            },
            "pullRequest { number }",
            credentials,
        )
        return {"path": params["path"], "viewed": True}

    def _unmark_pull_file_viewed(self, params: dict, credentials: dict) -> dict:
        _need(params, "path")
        self._mutate(
            "unmarkFileAsViewed",
            {
                "pullRequestId": self._pull_node(params, credentials),
                "path": params["path"],
            },
            "pullRequest { number }",
            credentials,
        )
        return {"path": params["path"], "viewed": False}

    def _revert_pull(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "revertPullRequest",
            {
                "pullRequestId": self._pull_node(params, credentials),
                "title": params.get("title"),
                "body": params.get("body"),
                "draft": params.get("draft"),
            },
            "revertPullRequest { number title url isDraft }",
            credentials,
        )
        return {"pull": _gql(data.get("revertPullRequest"))}

    def _list_pull_closing_issues(self, params: dict, credentials: dict) -> dict:
        _need(params, "number")
        repo = self._repo_graphql(
            _Q_CLOSING_ISSUES,
            params,
            credentials,
            number=int(params["number"]),
            userLinkedOnly=params.get("user_linked_only"),
            **_cursor(params),
        )
        pull = repo.get("pullRequest") or {}
        return _page(pull.get("closingIssuesReferences"), "issues")

    # --- GraphQL: issues and comments --------------------------------------

    def _issue_node(self, params: dict, credentials: dict) -> str:
        _need(params, "number")
        base = _repo_base(params)
        return self._node_id(f"{base}/issues/{int(params['number'])}", credentials)

    def _other_issue_node(self, params: dict, key: str, credentials: dict) -> str:
        _need(params, key)
        base = _repo_base(params)
        return self._node_id(f"{base}/issues/{int(params[key])}", credentials)

    def _target_repo_node(self, params: dict, credentials: dict) -> str:
        _need(params, "target_owner", "target_repo")
        path = f"/repos/{_seg(params['target_owner'])}/{_seg(params['target_repo'])}"
        return self._node_id(path, credentials)

    def _transfer_issue(self, params: dict, credentials: dict) -> dict:
        issue_id = self._issue_node(params, credentials)
        data = self._mutate(
            "transferIssue",
            {
                "issueId": issue_id,
                "repositoryId": self._target_repo_node(params, credentials),
                "createLabelsIfMissing": params.get("create_labels_if_missing"),
            },
            "issue { number url repository { nameWithOwner } }",
            credentials,
        )
        return {"issue": _gql(data.get("issue"))}

    def _delete_issue(self, params: dict, credentials: dict) -> dict:
        self._mutate(
            "deleteIssue",
            {"issueId": self._issue_node(params, credentials)},
            "repository { nameWithOwner }",
            credentials,
        )
        return {"deleted": True}

    def _pin_issue(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "pinIssue",
            {"issueId": self._issue_node(params, credentials)},
            "issue { number isPinned }",
            credentials,
        )
        return {"issue": _gql(data.get("issue"))}

    def _unpin_issue(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "unpinIssue",
            {"issueId": self._issue_node(params, credentials)},
            "issue { number isPinned }",
            credentials,
        )
        return {"issue": _gql(data.get("issue"))}

    def _list_pinned_issues(self, params: dict, credentials: dict) -> dict:
        repo = self._repo_graphql(
            _Q_PINNED_ISSUES, params, credentials, **_cursor(params)
        )
        return _page(repo.get("pinnedIssues"), "pinned_issues")

    def _list_issue_linked_branches(self, params: dict, credentials: dict) -> dict:
        _need(params, "number")
        repo = self._repo_graphql(
            _Q_LINKED_BRANCHES,
            params,
            credentials,
            number=int(params["number"]),
            **_cursor(params),
        )
        issue = repo.get("issue") or {}
        return _page(issue.get("linkedBranches"), "linked_branches")

    def _create_issue_linked_branch(self, params: dict, credentials: dict) -> dict:
        _need(params, "sha")
        issue_id = self._issue_node(params, credentials)
        repo_id = None
        if params.get("target_owner") or params.get("target_repo"):
            repo_id = self._target_repo_node(params, credentials)
        data = self._mutate(
            "createLinkedBranch",
            {
                "issueId": issue_id,
                "oid": params["sha"],
                "name": params.get("name"),
                "repositoryId": repo_id,
            },
            "linkedBranch { id ref { name repository { nameWithOwner } } }",
            credentials,
        )
        return {"linked_branch": _gql(data.get("linkedBranch"))}

    def _delete_issue_linked_branch(self, params: dict, credentials: dict) -> dict:
        _need(params, "linked_branch_id")
        self._mutate(
            "deleteLinkedBranch",
            {"linkedBranchId": params["linked_branch_id"]},
            "issue { number }",
            credentials,
        )
        return {"deleted": True}

    def _mark_issue_duplicate(self, params: dict, credentials: dict) -> dict:
        issue_id = self._issue_node(params, credentials)
        canonical_id = self._other_issue_node(params, "duplicate_of", credentials)
        data = self._mutate(
            "closeIssue",
            {
                "issueId": issue_id,
                "stateReason": "DUPLICATE",
                "duplicateIssueId": canonical_id,
            },
            "issue { number state stateReason }",
            credentials,
        )
        return {"issue": _gql(data.get("issue"))}

    def _unmark_issue_duplicate(self, params: dict, credentials: dict) -> dict:
        issue_id = self._issue_node(params, credentials)
        canonical_id = self._other_issue_node(params, "duplicate_of", credentials)
        data = self._mutate(
            "unmarkIssueAsDuplicate",
            {"duplicateId": issue_id, "canonicalId": canonical_id},
            "duplicate { ... on Issue { number state } ... on PullRequest { number } }",
            credentials,
        )
        return {"issue": _gql(data.get("duplicate"))}

    def _set_issue_subscription(self, params: dict, credentials: dict) -> dict:
        _need(params, "state")
        data = self._mutate(
            "updateSubscription",
            {
                "subscribableId": self._issue_node(params, credentials),
                "state": params["state"].upper(),
            },
            "subscribable { viewerSubscription }",
            credentials,
        )
        return {"subscription": _gql(data.get("subscribable"))}

    def _list_issue_templates(self, params: dict, credentials: dict) -> dict:
        repo = self._repo_graphql(_Q_ISSUE_TEMPLATES, params, credentials)
        return {"issue_templates": _gql(repo.get("issueTemplates") or [])}

    def _list_pull_templates(self, params: dict, credentials: dict) -> dict:
        repo = self._repo_graphql(_Q_PULL_TEMPLATES, params, credentials)
        return {"pull_templates": _gql(repo.get("pullRequestTemplates") or [])}

    def _comment_node(self, params: dict, credentials: dict) -> str:
        _need(params, "comment_id", "comment_type")
        kind = params["comment_type"]
        if kind not in _COMMENT_PATHS:
            raise ExecutionError(BAD_REQUEST, f"unknown comment_type: {kind!r}")
        base = _repo_base(params)
        path = f"{base}/{_COMMENT_PATHS[kind]}/{int(params['comment_id'])}"
        return self._node_id(path, credentials)

    def _minimize_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "reason")
        data = self._mutate(
            "minimizeComment",
            {
                "subjectId": self._comment_node(params, credentials),
                "classifier": params["reason"].upper(),
            },
            "minimizedComment { isMinimized minimizedReason }",
            credentials,
        )
        return {"comment": _gql(data.get("minimizedComment"))}

    def _unminimize_comment(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "unminimizeComment",
            {"subjectId": self._comment_node(params, credentials)},
            "unminimizedComment { isMinimized }",
            credentials,
        )
        return {"comment": _gql(data.get("unminimizedComment"))}

    # --- GraphQL: discussions -----------------------------------------------

    def _discussion_node(self, params: dict, credentials: dict) -> str:
        _need(params, "number")
        repo = self._repo_graphql(
            _Q_DISCUSSION_ID, params, credentials, number=int(params["number"])
        )
        discussion = repo.get("discussion")
        if not discussion:
            raise ExecutionError(NOT_FOUND, f"discussion {params['number']} not found")
        return discussion["id"]

    def _list_discussion_categories(self, params: dict, credentials: dict) -> dict:
        repo = self._repo_graphql(
            _Q_DISCUSSION_CATEGORIES, params, credentials, **_cursor(params)
        )
        return _page(repo.get("discussionCategories"), "categories")

    def _list_discussions(self, params: dict, credentials: dict) -> dict:
        order = None
        if params.get("sort") or params.get("direction"):
            order = {
                "field": (params.get("sort") or "updated_at").upper(),
                "direction": (params.get("direction") or "desc").upper(),
            }
        states = params.get("states")
        repo = self._repo_graphql(
            _Q_DISCUSSIONS,
            params,
            credentials,
            categoryId=params.get("category_id"),
            answered=params.get("answered"),
            states=[st.upper() for st in states] if states else None,
            orderBy=order,
            **_cursor(params),
        )
        return _page(repo.get("discussions"), "discussions")

    def _get_discussion(self, params: dict, credentials: dict) -> dict:
        _need(params, "number")
        repo = self._repo_graphql(
            _Q_DISCUSSION, params, credentials, number=int(params["number"])
        )
        if not repo.get("discussion"):
            raise ExecutionError(NOT_FOUND, f"discussion {params['number']} not found")
        return {"discussion": _gql(repo["discussion"])}

    def _create_discussion(self, params: dict, credentials: dict) -> dict:
        _need(params, "category_id", "title", "body")
        data = self._mutate(
            "createDiscussion",
            {
                "repositoryId": self._node_id(_repo_base(params), credentials),
                "categoryId": params["category_id"],
                "title": params["title"],
                "body": params["body"],
            },
            "discussion { id number title url }",
            credentials,
        )
        return {"discussion": _gql(data.get("discussion"))}

    def _update_discussion(self, params: dict, credentials: dict) -> dict:
        if not any(params.get(k) for k in ("title", "body", "category_id")):
            raise ExecutionError(BAD_REQUEST, "title, body, or category_id is required")
        data = self._mutate(
            "updateDiscussion",
            {
                "discussionId": self._discussion_node(params, credentials),
                "title": params.get("title"),
                "body": params.get("body"),
                "categoryId": params.get("category_id"),
            },
            "discussion { id number title url updatedAt category { name } }",
            credentials,
        )
        return {"discussion": _gql(data.get("discussion"))}

    def _delete_discussion(self, params: dict, credentials: dict) -> dict:
        self._mutate(
            "deleteDiscussion",
            {"id": self._discussion_node(params, credentials)},
            "discussion { number }",
            credentials,
        )
        return {"deleted": True}

    def _close_discussion(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "closeDiscussion",
            {
                "discussionId": self._discussion_node(params, credentials),
                "reason": _upper(params.get("reason")),
            },
            "discussion { number closed stateReason }",
            credentials,
        )
        return {"discussion": _gql(data.get("discussion"))}

    def _reopen_discussion(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "reopenDiscussion",
            {"discussionId": self._discussion_node(params, credentials)},
            "discussion { number closed stateReason }",
            credentials,
        )
        return {"discussion": _gql(data.get("discussion"))}

    def _lock_discussion(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "lockLockable",
            {
                "lockableId": self._discussion_node(params, credentials),
                "lockReason": _upper(params.get("lock_reason")),
            },
            "lockedRecord { locked activeLockReason }",
            credentials,
        )
        return {"discussion": _gql(data.get("lockedRecord"))}

    def _unlock_discussion(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "unlockLockable",
            {"lockableId": self._discussion_node(params, credentials)},
            "unlockedRecord { locked }",
            credentials,
        )
        return {"discussion": _gql(data.get("unlockedRecord"))}

    def _list_discussion_comments(self, params: dict, credentials: dict) -> dict:
        _need(params, "number")
        repo = self._repo_graphql(
            _Q_DISCUSSION_COMMENTS,
            params,
            credentials,
            number=int(params["number"]),
            **_cursor(params),
        )
        discussion = repo.get("discussion") or {}
        return _page(discussion.get("comments"), "comments")

    def _list_discussion_comment_replies(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id")
        data = self._graphql(
            _Q_DISCUSSION_REPLIES,
            {"id": params["comment_id"], **_cursor(params)},
            credentials,
        )
        node = data.get("node")
        if not node:
            raise ExecutionError(NOT_FOUND, "discussion comment not found")
        return _page(node.get("replies"), "replies")

    def _add_discussion_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "body")
        data = self._mutate(
            "addDiscussionComment",
            {
                "discussionId": self._discussion_node(params, credentials),
                "body": params["body"],
                "replyToId": params.get("reply_to_id"),
            },
            "comment { id databaseId url createdAt }",
            credentials,
        )
        return {"comment": _gql(data.get("comment"))}

    def _update_discussion_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id", "body")
        data = self._mutate(
            "updateDiscussionComment",
            {"commentId": params["comment_id"], "body": params["body"]},
            "comment { id body updatedAt }",
            credentials,
        )
        return {"comment": _gql(data.get("comment"))}

    def _delete_discussion_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id")
        self._mutate(
            "deleteDiscussionComment",
            {"id": params["comment_id"]},
            "comment { id }",
            credentials,
        )
        return {"deleted": True}

    def _mark_discussion_answer(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id")
        data = self._mutate(
            "markDiscussionCommentAsAnswer",
            {"id": params["comment_id"]},
            "discussion { number isAnswered }",
            credentials,
        )
        return {"discussion": _gql(data.get("discussion"))}

    def _unmark_discussion_answer(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id")
        data = self._mutate(
            "unmarkDiscussionCommentAsAnswer",
            {"id": params["comment_id"]},
            "discussion { number isAnswered }",
            credentials,
        )
        return {"discussion": _gql(data.get("discussion"))}

    def _vote(self, mutation: str, subject_id: str, credentials: dict) -> dict:
        data = self._mutate(
            mutation,
            {"subjectId": subject_id},
            "subject { upvoteCount viewerHasUpvoted }",
            credentials,
        )
        return {"upvotes": _gql(data.get("subject"))}

    def _upvote_discussion(self, params: dict, credentials: dict) -> dict:
        node = self._discussion_node(params, credentials)
        return self._vote("addUpvote", node, credentials)

    def _remove_discussion_upvote(self, params: dict, credentials: dict) -> dict:
        node = self._discussion_node(params, credentials)
        return self._vote("removeUpvote", node, credentials)

    def _upvote_discussion_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id")
        return self._vote("addUpvote", params["comment_id"], credentials)

    def _remove_discussion_comment_upvote(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "comment_id")
        return self._vote("removeUpvote", params["comment_id"], credentials)

    def _react(
        self, mutation: str, subject_id: str, params: dict, credentials: dict
    ) -> dict:
        _need(params, "content")
        content = params["content"]
        if content not in _REACTIONS:
            raise ExecutionError(BAD_REQUEST, f"unknown reaction: {content!r}")
        data = self._mutate(
            mutation,
            {"subjectId": subject_id, "content": _REACTIONS[content]},
            "reaction { content } subject { id }",
            credentials,
        )
        return {"reaction": _gql(data.get("reaction")), "subject_id": subject_id}

    def _add_discussion_reaction(self, params: dict, credentials: dict) -> dict:
        node = self._discussion_node(params, credentials)
        return self._react("addReaction", node, params, credentials)

    def _remove_discussion_reaction(self, params: dict, credentials: dict) -> dict:
        node = self._discussion_node(params, credentials)
        return self._react("removeReaction", node, params, credentials)

    def _add_discussion_comment_reaction(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id")
        return self._react("addReaction", params["comment_id"], params, credentials)

    def _remove_discussion_comment_reaction(
        self, params: dict, credentials: dict
    ) -> dict:
        _need(params, "comment_id")
        return self._react("removeReaction", params["comment_id"], params, credentials)

    def _vote_discussion_poll(self, params: dict, credentials: dict) -> dict:
        _need(params, "poll_option_id")
        data = self._mutate(
            "addDiscussionPollVote",
            {"pollOptionId": params["poll_option_id"]},
            "pollOption { id option totalVoteCount viewerHasVoted }",
            credentials,
        )
        return {"poll_option": _gql(data.get("pollOption"))}

    def _minimize_discussion_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id", "reason")
        data = self._mutate(
            "minimizeComment",
            {"subjectId": params["comment_id"], "classifier": params["reason"].upper()},
            "minimizedComment { isMinimized minimizedReason }",
            credentials,
        )
        return {"comment": _gql(data.get("minimizedComment"))}

    def _unminimize_discussion_comment(self, params: dict, credentials: dict) -> dict:
        _need(params, "comment_id")
        data = self._mutate(
            "unminimizeComment",
            {"subjectId": params["comment_id"]},
            "unminimizedComment { isMinimized }",
            credentials,
        )
        return {"comment": _gql(data.get("unminimizedComment"))}

    def _set_discussion_subscription(self, params: dict, credentials: dict) -> dict:
        _need(params, "state")
        data = self._mutate(
            "updateSubscription",
            {
                "subscribableId": self._discussion_node(params, credentials),
                "state": params["state"].upper(),
            },
            "subscribable { viewerSubscription }",
            credentials,
        )
        return {"subscription": _gql(data.get("subscribable"))}

    # --- GraphQL: projects ---------------------------------------------------

    def _project_base(self, params: dict) -> str:
        _need(params, "owner", "owner_type", "project_number")
        return f"{_owner_path(params['owner'], params['owner_type'])}/projectsV2/{int(params['project_number'])}"

    def _project_node(self, params: dict, credentials: dict) -> str:
        return self._node_id(self._project_base(params), credentials)

    def _project_child_node(
        self, params: dict, kind: str, key: str, credentials: dict
    ) -> str:
        _need(params, key)
        base = self._project_base(params)
        return self._node_id(f"{base}/{kind}/{int(params[key])}", credentials)

    def _project_graphql(self, query: str, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "project_number")
        data = self._graphql(
            query,
            {
                "login": params["owner"],
                "number": int(params["project_number"]),
                **_cursor(params),
            },
            credentials,
        )
        project = (data.get("repositoryOwner") or {}).get("projectV2")
        if not project:
            raise ExecutionError(
                NOT_FOUND, f"project {params['project_number']} not found"
            )
        return project

    def _create_project(self, params: dict, credentials: dict) -> dict:
        _need(params, "owner", "owner_type", "title")
        owner_id = self._node_id(
            _owner_path(params["owner"], params["owner_type"]), credentials
        )
        data = self._mutate(
            "createProjectV2",
            {"ownerId": owner_id, "title": params["title"]},
            "projectV2 { id number title url }",
            credentials,
        )
        return {"project": _gql(data.get("projectV2"))}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        fields = {
            "title": params.get("title"),
            "shortDescription": params.get("short_description"),
            "readme": params.get("readme"),
            "public": params.get("public"),
            "closed": params.get("closed"),
        }
        if not _drop_none(fields):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to change is required"
            )
        data = self._mutate(
            "updateProjectV2",
            {"projectId": self._project_node(params, credentials), **fields},
            "projectV2 { id number title shortDescription public closed url }",
            credentials,
        )
        return {"project": _gql(data.get("projectV2"))}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        self._mutate(
            "deleteProjectV2",
            {"projectId": self._project_node(params, credentials)},
            "projectV2 { id }",
            credentials,
        )
        return {"deleted": True}

    def _copy_project(self, params: dict, credentials: dict) -> dict:
        _need(params, "target_owner", "target_owner_type", "title")
        project_id = self._project_node(params, credentials)
        owner_id = self._node_id(
            _owner_path(params["target_owner"], params["target_owner_type"]),
            credentials,
        )
        data = self._mutate(
            "copyProjectV2",
            {
                "projectId": project_id,
                "ownerId": owner_id,
                "title": params["title"],
                "includeDraftIssues": params.get("include_draft_issues"),
            },
            "projectV2 { id number title url }",
            credentials,
        )
        return {"project": _gql(data.get("projectV2"))}

    def _mark_project_template(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "markProjectV2AsTemplate",
            {"projectId": self._project_node(params, credentials)},
            "projectV2 { number template }",
            credentials,
        )
        return {"project": _gql(data.get("projectV2"))}

    def _unmark_project_template(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "unmarkProjectV2AsTemplate",
            {"projectId": self._project_node(params, credentials)},
            "projectV2 { number template }",
            credentials,
        )
        return {"project": _gql(data.get("projectV2"))}

    def _project_repo_fields(self, params: dict, credentials: dict) -> dict:
        _need(params, "repo_owner", "repo_name")
        project_id = self._project_node(params, credentials)
        path = f"/repos/{_seg(params['repo_owner'])}/{_seg(params['repo_name'])}"
        return {
            "projectId": project_id,
            "repositoryId": self._node_id(path, credentials),
        }

    def _link_project_repo(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "linkProjectV2ToRepository",
            self._project_repo_fields(params, credentials),
            "repository { nameWithOwner }",
            credentials,
        )
        return {"repository": _gql(data.get("repository")), "linked": True}

    def _unlink_project_repo(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "unlinkProjectV2FromRepository",
            self._project_repo_fields(params, credentials),
            "repository { nameWithOwner }",
            credentials,
        )
        return {"repository": _gql(data.get("repository")), "linked": False}

    def _project_team_fields(self, params: dict, credentials: dict) -> dict:
        _need(params, "team_slug")
        if params.get("owner_type") != "organization":
            raise ExecutionError(
                BAD_REQUEST, "teams can only link to organization projects"
            )
        project_id = self._project_node(params, credentials)
        path = f"/orgs/{_seg(params['owner'])}/teams/{_seg(params['team_slug'])}"
        return {"projectId": project_id, "teamId": self._node_id(path, credentials)}

    def _link_project_team(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "linkProjectV2ToTeam",
            self._project_team_fields(params, credentials),
            "team { slug }",
            credentials,
        )
        return {"team": _gql(data.get("team")), "linked": True}

    def _unlink_project_team(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "unlinkProjectV2FromTeam",
            self._project_team_fields(params, credentials),
            "team { slug }",
            credentials,
        )
        return {"team": _gql(data.get("team")), "linked": False}

    def _update_project_field(self, params: dict, credentials: dict) -> dict:
        field_id = self._project_child_node(params, "fields", "field_id", credentials)
        options = params.get("single_select_options")
        iteration = params.get("iteration_configuration")
        data = self._mutate(
            "updateProjectV2Field",
            {
                "fieldId": field_id,
                "name": params.get("name"),
                "singleSelectOptions": (
                    [
                        {
                            "name": o.get("name"),
                            "color": (o.get("color") or "gray").upper(),
                            "description": o.get("description") or "",
                        }
                        for o in options
                    ]
                    if options is not None
                    else None
                ),
                "iterationConfiguration": (
                    {
                        "startDate": iteration.get("start_date"),
                        "duration": iteration.get("duration"),
                        "iterations": [
                            {
                                "title": it.get("title"),
                                "startDate": it.get("start_date"),
                                "duration": it.get("duration"),
                            }
                            for it in iteration.get("iterations") or []
                        ],
                    }
                    if iteration
                    else None
                ),
            },
            "projectV2Field { ... on ProjectV2FieldCommon { id databaseId name dataType } }",
            credentials,
        )
        return {"field": _gql(data.get("projectV2Field"))}

    def _delete_project_field(self, params: dict, credentials: dict) -> dict:
        field_id = self._project_child_node(params, "fields", "field_id", credentials)
        self._mutate(
            "deleteProjectV2Field",
            {"fieldId": field_id},
            "projectV2Field { ... on ProjectV2FieldCommon { id } }",
            credentials,
        )
        return {"deleted": True}

    def _list_project_status_updates(self, params: dict, credentials: dict) -> dict:
        project = self._project_graphql(_Q_PROJECT_STATUS_UPDATES, params, credentials)
        return _page(project.get("statusUpdates"), "status_updates")

    def _create_project_status_update(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "createProjectV2StatusUpdate",
            {
                "projectId": self._project_node(params, credentials),
                "body": params.get("body"),
                "status": _upper(params.get("status")),
                "startDate": params.get("start_date"),
                "targetDate": params.get("target_date"),
            },
            "statusUpdate { id status startDate targetDate createdAt }",
            credentials,
        )
        return {"status_update": _gql(data.get("statusUpdate"))}

    def _update_project_status_update(self, params: dict, credentials: dict) -> dict:
        _need(params, "status_update_id")
        data = self._mutate(
            "updateProjectV2StatusUpdate",
            {
                "statusUpdateId": params["status_update_id"],
                "body": params.get("body"),
                "status": _upper(params.get("status")),
                "startDate": params.get("start_date"),
                "targetDate": params.get("target_date"),
            },
            "statusUpdate { id status startDate targetDate updatedAt }",
            credentials,
        )
        return {"status_update": _gql(data.get("statusUpdate"))}

    def _delete_project_status_update(self, params: dict, credentials: dict) -> dict:
        _need(params, "status_update_id")
        self._mutate(
            "deleteProjectV2StatusUpdate",
            {"statusUpdateId": params["status_update_id"]},
            "deletedStatusUpdateId",
            credentials,
        )
        return {"deleted": True}

    def _list_project_workflows(self, params: dict, credentials: dict) -> dict:
        project = self._project_graphql(_Q_PROJECT_WORKFLOWS, params, credentials)
        return _page(project.get("workflows"), "workflows")

    def _delete_project_workflow(self, params: dict, credentials: dict) -> dict:
        _need(params, "workflow_id")
        self._mutate(
            "deleteProjectV2Workflow",
            {"workflowId": params["workflow_id"]},
            "deletedWorkflowId",
            credentials,
        )
        return {"deleted": True}

    def _convert_project_draft_item(self, params: dict, credentials: dict) -> dict:
        _need(params, "repo_owner", "repo_name")
        item_id = self._project_child_node(params, "items", "item_id", credentials)
        path = f"/repos/{_seg(params['repo_owner'])}/{_seg(params['repo_name'])}"
        data = self._mutate(
            "convertProjectV2DraftIssueItemToIssue",
            {"itemId": item_id, "repositoryId": self._node_id(path, credentials)},
            "item { id type content { ... on Issue { number url } } }",
            credentials,
        )
        return {"item": _gql(data.get("item"))}

    def _update_project_draft_issue(self, params: dict, credentials: dict) -> dict:
        item_id = self._project_child_node(params, "items", "item_id", credentials)
        data = self._graphql(_Q_DRAFT_ISSUE_ID, {"id": item_id}, credentials)
        draft = ((data.get("node") or {}).get("content")) or {}
        if not draft.get("id"):
            raise ExecutionError(BAD_REQUEST, "item is not a draft issue")
        assignees = params.get("assignees")
        assignee_ids = None
        if assignees is not None:
            assignee_ids = [
                self._node_id(f"/users/{_seg(login)}", credentials)
                for login in assignees
            ]
        data = self._mutate(
            "updateProjectV2DraftIssue",
            {
                "draftIssueId": draft["id"],
                "title": params.get("title"),
                "body": params.get("body"),
                "assigneeIds": assignee_ids,
            },
            "draftIssue { id title body assignees(first: 20) { nodes { login } } }",
            credentials,
        )
        return {"draft_issue": _gql(data.get("draftIssue"))}

    def _move_project_item(self, params: dict, credentials: dict) -> dict:
        project_id = self._project_node(params, credentials)
        item_id = self._project_child_node(params, "items", "item_id", credentials)
        after_id = None
        if params.get("after_item_id"):
            after_id = self._project_child_node(
                params, "items", "after_item_id", credentials
            )
        self._mutate(
            "updateProjectV2ItemPosition",
            {"projectId": project_id, "itemId": item_id, "afterId": after_id},
            "items(first: 1) { totalCount }",
            credentials,
        )
        return {"moved": True}

    def _archive_project_item(self, params: dict, credentials: dict) -> dict:
        project_id = self._project_node(params, credentials)
        item_id = self._project_child_node(params, "items", "item_id", credentials)
        data = self._mutate(
            "archiveProjectV2Item",
            {"projectId": project_id, "itemId": item_id},
            "item { id isArchived }",
            credentials,
        )
        return {"item": _gql(data.get("item"))}

    def _unarchive_project_item(self, params: dict, credentials: dict) -> dict:
        project_id = self._project_node(params, credentials)
        item_id = self._project_child_node(params, "items", "item_id", credentials)
        data = self._mutate(
            "unarchiveProjectV2Item",
            {"projectId": project_id, "itemId": item_id},
            "item { id isArchived }",
            credentials,
        )
        return {"item": _gql(data.get("item"))}

    def _clear_project_item_field(self, params: dict, credentials: dict) -> dict:
        project_id = self._project_node(params, credentials)
        item_id = self._project_child_node(params, "items", "item_id", credentials)
        field_id = self._project_child_node(params, "fields", "field_id", credentials)
        self._mutate(
            "clearProjectV2ItemFieldValue",
            {"projectId": project_id, "itemId": item_id, "fieldId": field_id},
            "projectV2Item { id }",
            credentials,
        )
        return {"cleared": True}

    def _update_project_collaborators(self, params: dict, credentials: dict) -> dict:
        _need(params, "collaborators")
        project_id = self._project_node(params, credentials)
        collaborators = []
        for c in params["collaborators"]:
            role = (c.get("role") or "").upper()
            if c.get("username"):
                path = f"/users/{_seg(c['username'])}"
                entry = {"userId": self._node_id(path, credentials), "role": role}
            elif c.get("team_slug"):
                path = f"/orgs/{_seg(params['owner'])}/teams/{_seg(c['team_slug'])}"
                entry = {"teamId": self._node_id(path, credentials), "role": role}
            else:
                raise ExecutionError(
                    BAD_REQUEST, "each collaborator needs username or team_slug"
                )
            collaborators.append(entry)
        data = self._mutate(
            "updateProjectV2Collaborators",
            {"projectId": project_id, "collaborators": collaborators},
            "collaborators(first: 0) { totalCount }",
            credentials,
        )
        return {
            "collaborator_count": (data.get("collaborators") or {}).get("totalCount")
        }

    # --- GraphQL: users, star lists, and sponsors ----------------------------

    def _account_graphql(
        self, query: str, params: dict, credentials: dict, **variables
    ) -> dict:
        """Run a query against the account in params login, or the viewer without one."""
        login = params.get("login")
        if login:
            variables["login"] = login
        data = self._graphql(query, variables, credentials)
        if not login:
            return data.get("viewer") or {}
        account = data.get("repositoryOwner") or data.get("user")
        if not account:
            raise ExecutionError(NOT_FOUND, f"account {login} not found")
        return account

    def _get_user_status(self, params: dict, credentials: dict) -> dict:
        query = _Q_USER_STATUS if params.get("login") else _Q_MY_STATUS
        account = self._account_graphql(query, params, credentials)
        return {"status": _gql(account.get("status"))}

    def _set_my_status(self, params: dict, credentials: dict) -> dict:
        if not any(params.get(k) for k in ("emoji", "message", "limited_availability")):
            raise ExecutionError(
                BAD_REQUEST, "emoji, message, or limited_availability is required"
            )
        org_id = None
        if params.get("org"):
            org_id = self._node_id(f"/orgs/{_seg(params['org'])}", credentials)
        data = self._mutate(
            "changeUserStatus",
            {
                "emoji": params.get("emoji"),
                "message": params.get("message"),
                "limitedAvailability": params.get("limited_availability"),
                "expiresAt": params.get("expires_at"),
                "organizationId": org_id,
            },
            "status { emoji message indicatesLimitedAvailability expiresAt }",
            credentials,
        )
        return {"status": _gql(data.get("status"))}

    def _clear_my_status(self, params: dict, credentials: dict) -> dict:
        self._mutate("changeUserStatus", {}, "status { message }", credentials)
        return {"status": None}

    def _follow_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        org_id = self._node_id(f"/orgs/{_seg(params['org'])}", credentials)
        self._mutate(
            "followOrganization",
            {"organizationId": org_id},
            "organization { login }",
            credentials,
        )
        return {"org": params["org"], "following": True}

    def _unfollow_org(self, params: dict, credentials: dict) -> dict:
        _need(params, "org")
        org_id = self._node_id(f"/orgs/{_seg(params['org'])}", credentials)
        self._mutate(
            "unfollowOrganization",
            {"organizationId": org_id},
            "organization { login }",
            credentials,
        )
        return {"org": params["org"], "following": False}

    def _get_contributions(self, params: dict, credentials: dict) -> dict:
        query = _Q_USER_CONTRIBUTIONS if params.get("login") else _Q_MY_CONTRIBUTIONS
        account = self._account_graphql(
            query,
            params,
            credentials,
            **{"from": params.get("from"), "to": params.get("to")},
        )
        collection = account.get("contributionsCollection") or {}
        calendar = collection.pop("contributionCalendar", None) or {}
        days = [
            day
            for week in calendar.get("weeks") or []
            for day in week.get("contributionDays") or []
        ]
        return {
            "contributions": _gql(collection),
            "total_contributions": calendar.get("totalContributions"),
            "days": _gql(days),
        }

    def _list_pinned_items(self, params: dict, credentials: dict) -> dict:
        _need(params, "login")
        account = self._account_graphql(
            _Q_PINNED_ITEMS, params, credentials, **_cursor(params)
        )
        return _page(account.get("pinnedItems"), "pinned_items")

    def _list_star_lists(self, params: dict, credentials: dict) -> dict:
        query = _Q_USER_STAR_LISTS if params.get("login") else _Q_MY_STAR_LISTS
        account = self._account_graphql(query, params, credentials, **_cursor(params))
        return _page(account.get("lists"), "star_lists")

    def _list_star_list_items(self, params: dict, credentials: dict) -> dict:
        _need(params, "list_id")
        data = self._graphql(
            _Q_STAR_LIST_ITEMS,
            {"id": params["list_id"], **_cursor(params)},
            credentials,
        )
        node = data.get("node")
        if not node:
            raise ExecutionError(NOT_FOUND, "star list not found")
        return _page(node.get("items"), "repos")

    def _create_star_list(self, params: dict, credentials: dict) -> dict:
        _need(params, "name")
        data = self._mutate(
            "createUserList",
            {
                "name": params["name"],
                "description": params.get("description"),
                "isPrivate": params.get("private"),
            },
            "list { id name slug description isPrivate }",
            credentials,
        )
        return {"star_list": _gql(data.get("list"))}

    def _update_star_list(self, params: dict, credentials: dict) -> dict:
        _need(params, "list_id")
        data = self._mutate(
            "updateUserList",
            {
                "listId": params["list_id"],
                "name": params.get("name"),
                "description": params.get("description"),
                "isPrivate": params.get("private"),
            },
            "list { id name slug description isPrivate }",
            credentials,
        )
        return {"star_list": _gql(data.get("list"))}

    def _delete_star_list(self, params: dict, credentials: dict) -> dict:
        _need(params, "list_id")
        self._mutate(
            "deleteUserList",
            {"listId": params["list_id"]},
            "user { login }",
            credentials,
        )
        return {"deleted": True}

    def _set_repo_star_lists(self, params: dict, credentials: dict) -> dict:
        if params.get("list_ids") is None:
            raise ExecutionError(BAD_REQUEST, "list_ids is required")
        data = self._mutate(
            "updateUserListsForItem",
            {
                "itemId": self._node_id(_repo_base(params), credentials),
                "listIds": params["list_ids"],
            },
            "lists { id name }",
            credentials,
        )
        return {"star_lists": _gql(data.get("lists") or [])}

    def _list_my_sponsorships(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            _Q_MY_SPONSORSHIPS,
            {"activeOnly": params.get("active_only"), **_cursor(params)},
            credentials,
        )
        viewer = data.get("viewer") or {}
        return _page(viewer.get("sponsorshipsAsSponsor"), "sponsorships")

    def _list_my_sponsorships_as_maintainer(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._graphql(
            _Q_MY_SPONSORS,
            {
                "activeOnly": params.get("active_only"),
                "includePrivate": params.get("include_private"),
                **_cursor(params),
            },
            credentials,
        )
        viewer = data.get("viewer") or {}
        return _page(viewer.get("sponsorshipsAsMaintainer"), "sponsorships")

    def _list_sponsors(self, params: dict, credentials: dict) -> dict:
        query = _Q_ACCOUNT_SPONSORS if params.get("login") else _Q_VIEWER_SPONSORS
        account = self._account_graphql(query, params, credentials, **_cursor(params))
        return _page(account.get("sponsors"), "sponsors")

    def _get_sponsors_listing(self, params: dict, credentials: dict) -> dict:
        query = _Q_ACCOUNT_LISTING if params.get("login") else _Q_VIEWER_LISTING
        account = self._account_graphql(query, params, credentials)
        listing = account.get("sponsorsListing")
        return {"sponsors_listing": _gql(listing) if listing else None}

    def _cancel_sponsorship(self, params: dict, credentials: dict) -> dict:
        _need(params, "sponsorable_login")
        data = self._mutate(
            "cancelSponsorship",
            {
                "sponsorableLogin": params["sponsorable_login"],
                "sponsorLogin": params.get("sponsor_login"),
            },
            "sponsorsTier { id name }",
            credentials,
        )
        return {"cancelled": True, "tier": _gql(data.get("sponsorsTier"))}

    def _update_sponsorship_preferences(self, params: dict, credentials: dict) -> dict:
        _need(params, "sponsorable_login")
        data = self._mutate(
            "updateSponsorshipPreferences",
            {
                "sponsorableLogin": params["sponsorable_login"],
                "sponsorLogin": params.get("sponsor_login"),
                "privacyLevel": _upper(params.get("privacy_level")),
                "receiveEmails": params.get("receive_emails"),
            },
            "sponsorship { id privacyLevel isSponsorOptedIntoEmail }",
            credentials,
        )
        return {"sponsorship": _gql(data.get("sponsorship"))}

    def _create_sponsors_tier(self, params: dict, credentials: dict) -> dict:
        _need(params, "amount", "description")
        data = self._mutate(
            "createSponsorsTier",
            {
                "sponsorableLogin": params.get("sponsorable_login"),
                "amount": int(params["amount"]),
                "description": params["description"],
                "isRecurring": params.get("is_recurring"),
                "publish": params.get("publish"),
                "welcomeMessage": params.get("welcome_message"),
                "repositoryOwnerLogin": params.get("repo_owner"),
                "repositoryName": params.get("repo_name"),
            },
            "sponsorsTier { id name monthlyPriceInDollars isOneTime }",
            credentials,
        )
        return {"tier": _gql(data.get("sponsorsTier"))}

    def _publish_sponsors_tier(self, params: dict, credentials: dict) -> dict:
        _need(params, "tier_id")
        data = self._mutate(
            "publishSponsorsTier",
            {"tierId": params["tier_id"]},
            "sponsorsTier { id name }",
            credentials,
        )
        return {"tier": _gql(data.get("sponsorsTier"))}

    def _retire_sponsors_tier(self, params: dict, credentials: dict) -> dict:
        _need(params, "tier_id")
        data = self._mutate(
            "retireSponsorsTier",
            {"tierId": params["tier_id"]},
            "sponsorsTier { id name }",
            credentials,
        )
        return {"tier": _gql(data.get("sponsorsTier"))}

    def _create_sponsors_listing(self, params: dict, credentials: dict) -> dict:
        data = self._mutate(
            "createSponsorsListing",
            {
                "sponsorableLogin": params.get("sponsorable_login"),
                "fullDescription": params.get("full_description"),
                "contactEmail": params.get("contact_email"),
                "residenceCountryOrRegionCode": _upper(params.get("residence_country")),
                "billingCountryOrRegionCode": _upper(params.get("billing_country")),
                "fiscalHostLogin": params.get("fiscal_host_login"),
                "fiscallyHostedProjectProfileUrl": params.get(
                    "fiscal_host_profile_url"
                ),
            },
            "sponsorsListing { id name url isPublic }",
            credentials,
        )
        return {"sponsors_listing": _gql(data.get("sponsorsListing"))}

    def _set_patreon_sponsorability(self, params: dict, credentials: dict) -> dict:
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "enabled is required")
        self._mutate(
            "updatePatreonSponsorability",
            {
                "enablePatreonSponsorships": bool(params["enabled"]),
                "sponsorableLogin": params.get("sponsorable_login"),
            },
            "sponsorsListing { id }",
            credentials,
        )
        return {"patreon_enabled": bool(params["enabled"])}

    # --- GraphQL: repositories, environments, and team review settings -------

    def _create_commit_on_branch(self, params: dict, credentials: dict) -> dict:
        _need(params, "branch", "expected_head_sha", "message")
        owner, repo = _require_repo(params)
        additions = params.get("additions") or []
        deletions = params.get("deletions") or []
        if not additions and not deletions:
            raise ExecutionError(BAD_REQUEST, "additions or deletions is required")
        data = self._mutate(
            "createCommitOnBranch",
            {
                "branch": {
                    "repositoryNameWithOwner": f"{owner}/{repo}",
                    "branchName": params["branch"],
                },
                "expectedHeadOid": params["expected_head_sha"],
                "message": _drop_none(
                    {"headline": params["message"], "body": params.get("message_body")}
                ),
                "fileChanges": {
                    "additions": [
                        {"path": a["path"], "contents": a["contents"]}
                        for a in additions
                    ],
                    "deletions": [{"path": path} for path in deletions],
                },
            },
            "commit { oid url committedDate } ref { name }",
            credentials,
        )
        return {"commit": _gql(data.get("commit"))}

    def _environment_node(self, params: dict, credentials: dict) -> str:
        _need(params, "environment_name")
        base = _repo_base(params)
        path = f"{base}/environments/{_seg(params['environment_name'])}"
        return self._node_id(path, credentials)

    def _pin_environment(self, params: dict, credentials: dict) -> dict:
        pinned = params.get("pinned", True)
        data = self._mutate(
            "pinEnvironment",
            {
                "environmentId": self._environment_node(params, credentials),
                "pinned": bool(pinned),
            },
            "environment { name isPinned pinnedPosition }",
            credentials,
        )
        return {"environment": _gql(data.get("environment"))}

    def _reorder_environment(self, params: dict, credentials: dict) -> dict:
        _need(params, "position")
        data = self._mutate(
            "reorderEnvironment",
            {
                "environmentId": self._environment_node(params, credentials),
                "position": int(params["position"]),
            },
            "environment { name isPinned pinnedPosition }",
            credentials,
        )
        return {"environment": _gql(data.get("environment"))}

    def _list_funding_links(self, params: dict, credentials: dict) -> dict:
        repo = self._repo_graphql(_Q_FUNDING_LINKS, params, credentials)
        return {"funding_links": _gql(repo.get("fundingLinks") or [])}

    def _get_team_review_assignment(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug")
        data = self._graphql(
            _Q_TEAM_REVIEW_ASSIGNMENT,
            {"org": params["org"], "slug": params["team_slug"]},
            credentials,
        )
        team = (data.get("organization") or {}).get("team")
        if not team:
            raise ExecutionError(NOT_FOUND, f"team {params['team_slug']} not found")
        return {"review_assignment": _gql(team)}

    def _update_team_review_assignment(self, params: dict, credentials: dict) -> dict:
        _need(params, "org", "team_slug")
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "enabled is required")
        org = _seg(params["org"])
        team_id = self._node_id(
            f"/orgs/{org}/teams/{_seg(params['team_slug'])}", credentials
        )
        excluded = params.get("excluded_members")
        excluded_ids = None
        if excluded is not None:
            excluded_ids = [
                self._node_id(f"/users/{_seg(login)}", credentials)
                for login in excluded
            ]
        data = self._mutate(
            "updateTeamReviewAssignment",
            {
                "id": team_id,
                "enabled": bool(params["enabled"]),
                "algorithm": _upper(params.get("algorithm")),
                "teamMemberCount": params.get("member_count"),
                "notifyTeam": params.get("notify_team"),
                "removeTeamRequest": params.get("remove_team_request"),
                "countMembersAlreadyRequested": params.get(
                    "count_members_already_requested"
                ),
                "includeChildTeamMembers": params.get("include_child_team_members"),
                "excludedTeamMemberIds": excluded_ids,
            },
            f"team {{ {_TEAM_REVIEW_FIELDS} }}",
            credentials,
        )
        return {"review_assignment": _gql(data.get("team"))}

    # --- GraphQL: branch protection rules and batch ref updates -------------

    def _rule_fields(self, params: dict, credentials: dict) -> dict:
        fields = {name: params.get(_snake(name)) for name in _RULE_SETTINGS}
        for param, name in _RULE_ACTORS.items():
            logins = params.get(param)
            if logins is not None:
                fields[name] = [
                    self._node_id(f"/users/{_seg(login)}", credentials)
                    for login in logins
                ]
        return fields

    def _list_branch_protection_rules(self, params: dict, credentials: dict) -> dict:
        repo = self._repo_graphql(
            _Q_BRANCH_PROTECTION_RULES, params, credentials, **_cursor(params)
        )
        return _page(repo.get("branchProtectionRules"), "rules")

    def _create_branch_protection_rule(self, params: dict, credentials: dict) -> dict:
        _need(params, "pattern")
        repo_id = self._node_id(_repo_base(params), credentials)
        data = self._mutate(
            "createBranchProtectionRule",
            {
                "repositoryId": repo_id,
                "pattern": params["pattern"],
                **self._rule_fields(params, credentials),
            },
            f"branchProtectionRule {{ {_RULE_FIELDS} }}",
            credentials,
        )
        return {"rule": _gql(data.get("branchProtectionRule"))}

    def _update_branch_protection_rule(self, params: dict, credentials: dict) -> dict:
        _need(params, "rule_id")
        data = self._mutate(
            "updateBranchProtectionRule",
            {
                "branchProtectionRuleId": params["rule_id"],
                "pattern": params.get("pattern"),
                **self._rule_fields(params, credentials),
            },
            f"branchProtectionRule {{ {_RULE_FIELDS} }}",
            credentials,
        )
        return {"rule": _gql(data.get("branchProtectionRule"))}

    def _delete_branch_protection_rule(self, params: dict, credentials: dict) -> dict:
        _need(params, "rule_id")
        self._mutate(
            "deleteBranchProtectionRule",
            {"branchProtectionRuleId": params["rule_id"]},
            "clientMutationId",
            credentials,
        )
        return {"deleted": True}

    def _update_refs(self, params: dict, credentials: dict) -> dict:
        _need(params, "ref_updates")
        updates = []
        for u in params["ref_updates"]:
            if not u.get("name") or not u.get("after_sha"):
                raise ExecutionError(
                    BAD_REQUEST, "each ref update needs name and after_sha"
                )
            name = u["name"]
            if not name.startswith("refs/"):
                name = f"refs/heads/{name}"
            updates.append(
                _drop_none(
                    {
                        "name": name,
                        "afterOid": u["after_sha"],
                        "beforeOid": u.get("before_sha"),
                        "force": u.get("force"),
                    }
                )
            )
        repo_id = self._node_id(_repo_base(params), credentials)
        self._mutate(
            "updateRefs",
            {"repositoryId": repo_id, "refUpdates": updates},
            "clientMutationId",
            credentials,
        )
        return {"updated": [u["name"] for u in updates]}

    # --- GraphQL: blame, sponsorable accounts, marketplace, topics -----------

    def _get_blame(self, params: dict, credentials: dict) -> dict:
        _need(params, "path")
        repo = self._repo_graphql(
            _Q_BLAME,
            params,
            credentials,
            ref=params.get("ref") or "HEAD",
            path=params["path"],
        )
        commit = repo.get("object")
        if not commit or "blame" not in commit:
            raise ExecutionError(
                NOT_FOUND, f"commit {params.get('ref') or 'HEAD'} not found"
            )
        return {
            "commit": commit.get("oid"),
            "ranges": _gql((commit.get("blame") or {}).get("ranges") or []),
        }

    def _list_sponsorable_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            _Q_SPONSORABLES,
            {
                "onlyDependencies": params.get("only_dependencies"),
                "orgLoginForDependencies": params.get("org"),
                "ecosystem": _upper(params.get("ecosystem")),
                **_cursor(params),
            },
            credentials,
        )
        return _page(data.get("sponsorables"), "accounts")

    def _list_marketplace_categories(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            _Q_MARKETPLACE_CATEGORIES,
            {
                "excludeEmpty": params.get("exclude_empty"),
                "excludeSubcategories": params.get("exclude_subcategories"),
            },
            credentials,
        )
        return {"categories": _gql(data.get("marketplaceCategories") or [])}

    def _list_marketplace_listings(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            _Q_MARKETPLACE_LISTINGS,
            {
                "categorySlug": params.get("category"),
                "withFreeTrialsOnly": params.get("free_trials_only"),
                "viewerCanAdmin": params.get("viewer_can_admin"),
                **_cursor(params),
            },
            credentials,
        )
        return _page(data.get("marketplaceListings"), "listings")

    def _get_marketplace_listing(self, params: dict, credentials: dict) -> dict:
        _need(params, "slug")
        data = self._graphql(
            _Q_MARKETPLACE_LISTING, {"slug": params["slug"]}, credentials
        )
        if not data.get("marketplaceListing"):
            raise ExecutionError(NOT_FOUND, f"listing {params['slug']} not found")
        return {"listing": _gql(data["marketplaceListing"])}

    def _get_topic(self, params: dict, credentials: dict) -> dict:
        _need(params, "name")
        data = self._graphql(_Q_TOPIC, {"name": params["name"]}, credentials)
        if not data.get("topic"):
            raise ExecutionError(NOT_FOUND, f"topic {params['name']} not found")
        return {"topic": _gql(data["topic"])}


# --- helpers -----------------------------------------------------------------


def _require_repo(params: dict) -> tuple[str, str]:
    owner = params.get("owner")
    repo = params.get("repo")
    if not owner or not repo:
        raise ExecutionError(BAD_REQUEST, "owner and repo are required")
    return owner, repo


_MEDIA_TYPE = re.compile(r"^[\w.+-]+/[\w.+-]+$")


def _uploads_url(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base == DEFAULT_BASE_URL:
        return UPLOADS_BASE_URL
    return re.sub(r"/api/v3$", "/api/uploads", base)


def _seg(value) -> str:
    """Escape one URL path segment taken from params."""
    s = str(value)
    if s in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {s!r}")
    return quote(s, safe="")


def _multi_seg(value) -> str:
    """Escape a slash-separated path (git ref, file path) taken from params."""
    s = str(value).strip("/")
    parts = s.split("/")
    if not s or any(p in ("", ".", "..") for p in parts):
        raise ExecutionError(BAD_REQUEST, f"invalid path: {value!r}")
    return "/".join(quote(p, safe="") for p in parts)


def _repo_base(params: dict) -> str:
    owner, repo = _require_repo(params)
    return f"/repos/{_seg(owner)}/{_seg(repo)}"


def _need(params: dict, *keys: str) -> None:
    for k in keys:
        if params.get(k) is None or params.get(k) in ("", [], {}):
            raise ExecutionError(BAD_REQUEST, f"{k} is required")


def _paging(params: dict, *keys: str) -> dict:
    query = _pick(params, *keys)
    if params.get("per_page"):
        query["per_page"] = min(int(params["per_page"]), 100)
    if params.get("page"):
        query["page"] = int(params["page"])
    return query


def _user_summary(u: Optional[dict]) -> Optional[dict]:
    if not u:
        return None
    return {
        "login": u.get("login"),
        "id": u.get("id"),
        "type": u.get("type"),
        "html_url": u.get("html_url"),
    }


def _msg(resp, fallback: str) -> str:
    try:
        return resp.json().get("message", fallback)
    except Exception:
        return fallback


def _repo_summary(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "full_name": r.get("full_name"),
        "name": r.get("name"),
        "owner": (r.get("owner") or {}).get("login"),
        "private": r.get("private"),
        "html_url": r.get("html_url"),
        "description": r.get("description"),
        "default_branch": r.get("default_branch"),
        "language": r.get("language"),
        "stargazers_count": r.get("stargazers_count"),
        "fork": r.get("fork"),
        "archived": r.get("archived"),
        "updated_at": r.get("updated_at"),
    }


def _pull_summary(p: dict, include_body: bool = False) -> dict:
    out = {
        "number": p.get("number"),
        "title": p.get("title"),
        "state": p.get("state"),
        "user": (p.get("user") or {}).get("login"),
        "head": (p.get("head") or {}).get("ref"),
        "base": (p.get("base") or {}).get("ref"),
        "draft": p.get("draft"),
        "merged": p.get("merged"),
        "html_url": p.get("html_url"),
        "created_at": p.get("created_at"),
        "updated_at": p.get("updated_at"),
    }
    if include_body:
        out["body"] = p.get("body")
        out["additions"] = p.get("additions")
        out["deletions"] = p.get("deletions")
        out["changed_files"] = p.get("changed_files")
    return out


def _issue_summary(i: dict, include_body: bool = False) -> dict:
    out = {
        "id": i.get("id"),
        "number": i.get("number"),
        "title": i.get("title"),
        "state": i.get("state"),
        "user": (i.get("user") or {}).get("login"),
        "labels": [label.get("name") for label in i.get("labels", [])],
        "assignees": [a.get("login") for a in i.get("assignees", [])],
        "html_url": i.get("html_url"),
        "created_at": i.get("created_at"),
        "updated_at": i.get("updated_at"),
    }
    if include_body:
        out["body"] = i.get("body")
    return out


def _comment_summary(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "user": (c.get("user") or {}).get("login"),
        "body": c.get("body"),
        "html_url": c.get("html_url"),
        "created_at": c.get("created_at"),
    }


def _pick(params: dict, *keys: str) -> dict:
    """Copy only the requested keys from ``params`` when they are truthy."""
    return {k: params[k] for k in keys if params.get(k) is not None}


def _commit_summary(c: dict, include_files: bool = False) -> dict:
    commit = c.get("commit") or {}
    author = commit.get("author") or {}
    out = {
        "sha": c.get("sha"),
        "message": commit.get("message"),
        "author": {
            "name": author.get("name"),
            "email": author.get("email"),
            "date": author.get("date"),
            "login": (c.get("author") or {}).get("login"),
        },
        "html_url": c.get("html_url"),
    }
    if include_files:
        stats = c.get("stats") or {}
        out["stats"] = {
            "additions": stats.get("additions"),
            "deletions": stats.get("deletions"),
            "total": stats.get("total"),
        }
        out["files"] = [
            {
                "filename": f.get("filename"),
                "status": f.get("status"),
                "additions": f.get("additions"),
                "deletions": f.get("deletions"),
                "patch": f.get("patch"),
            }
            for f in (c.get("files") or [])
        ]
    return out


def _release_summary(r: dict, include_body: bool = False) -> dict:
    out = {
        "id": r.get("id"),
        "tag_name": r.get("tag_name"),
        "name": r.get("name"),
        "draft": r.get("draft"),
        "prerelease": r.get("prerelease"),
        "html_url": r.get("html_url"),
        "created_at": r.get("created_at"),
        "published_at": r.get("published_at"),
    }
    if include_body:
        out["body"] = r.get("body")
    return out


def _workflow_run_summary(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "name": r.get("name"),
        "head_branch": r.get("head_branch"),
        "head_sha": r.get("head_sha"),
        "event": r.get("event"),
        "status": r.get("status"),
        "conclusion": r.get("conclusion"),
        "workflow_id": r.get("workflow_id"),
        "run_number": r.get("run_number"),
        "html_url": r.get("html_url"),
        "created_at": r.get("created_at"),
        "updated_at": r.get("updated_at"),
    }


def _review_comment_summary(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "user": (c.get("user") or {}).get("login"),
        "body": c.get("body"),
        "path": c.get("path"),
        "line": c.get("line"),
        "side": c.get("side"),
        "commit_id": c.get("commit_id"),
        "html_url": c.get("html_url"),
        "created_at": c.get("created_at"),
    }


def _gist_summary(g: dict, include_files: bool = False) -> dict:
    out = {
        "id": g.get("id"),
        "description": g.get("description"),
        "public": g.get("public"),
        "owner": (g.get("owner") or {}).get("login"),
        "html_url": g.get("html_url"),
        "created_at": g.get("created_at"),
        "updated_at": g.get("updated_at"),
    }
    if include_files:
        out["files"] = {
            name: {
                "filename": f.get("filename"),
                "type": f.get("type"),
                "language": f.get("language"),
                "size": f.get("size"),
                "raw_url": f.get("raw_url"),
                "content": f.get("content"),
            }
            for name, f in (g.get("files") or {}).items()
        }
    return out


def _label_summary(lb: dict) -> dict:
    return {
        "id": lb.get("id"),
        "name": lb.get("name"),
        "color": lb.get("color"),
        "description": lb.get("description"),
        "default": lb.get("default"),
    }


def _milestone_summary(m: dict) -> dict:
    return {
        "number": m.get("number"),
        "id": m.get("id"),
        "title": m.get("title"),
        "state": m.get("state"),
        "description": m.get("description"),
        "due_on": m.get("due_on"),
        "open_issues": m.get("open_issues"),
        "closed_issues": m.get("closed_issues"),
        "html_url": m.get("html_url"),
    }


def _issue_event_summary(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "event": e.get("event"),
        "actor": (e.get("actor") or {}).get("login"),
        "commit_id": e.get("commit_id"),
        "label": (e.get("label") or {}).get("name"),
        "assignee": (e.get("assignee") or {}).get("login"),
        "issue_number": (e.get("issue") or {}).get("number"),
        "created_at": e.get("created_at"),
    }


def _timeline_item_summary(e: dict) -> dict:
    actor = e.get("actor") or e.get("user") or e.get("author") or {}
    return {
        "id": e.get("id"),
        "event": e.get("event"),
        "actor": actor.get("login") or actor.get("name"),
        "body": e.get("body"),
        "sha": e.get("sha") or e.get("commit_id"),
        "state": e.get("state"),
        "label": (e.get("label") or {}).get("name"),
        "source_issue": ((e.get("source") or {}).get("issue") or {}).get("number"),
        "html_url": e.get("html_url"),
        "created_at": e.get("created_at") or e.get("submitted_at"),
    }


def _pull_file_summary(f: dict) -> dict:
    return {
        "filename": f.get("filename"),
        "status": f.get("status"),
        "additions": f.get("additions"),
        "deletions": f.get("deletions"),
        "changes": f.get("changes"),
        "sha": f.get("sha"),
        "previous_filename": f.get("previous_filename"),
        "patch": f.get("patch"),
    }


def _review_summary(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "state": r.get("state"),
        "user": (r.get("user") or {}).get("login"),
        "body": r.get("body"),
        "commit_id": r.get("commit_id"),
        "html_url": r.get("html_url"),
        "submitted_at": r.get("submitted_at"),
    }


def _requested_reviewers(data: dict) -> dict:
    return {
        "users": [
            u.get("login")
            for u in (data.get("requested_reviewers") or data.get("users") or [])
        ],
        "teams": [
            t.get("slug")
            for t in (data.get("requested_teams") or data.get("teams") or [])
        ],
    }


def _git_actor(a: Optional[dict]) -> dict:
    a = a or {}
    return {"name": a.get("name"), "email": a.get("email"), "date": a.get("date")}


def _git_commit_summary(c: dict) -> dict:
    return {
        "sha": c.get("sha"),
        "message": c.get("message"),
        "tree": (c.get("tree") or {}).get("sha"),
        "parents": [p.get("sha") for p in (c.get("parents") or [])],
        "author": _git_actor(c.get("author")),
        "committer": _git_actor(c.get("committer")),
        "verified": (c.get("verification") or {}).get("verified"),
        "html_url": c.get("html_url"),
    }


def _git_ref_summary(r: dict) -> dict:
    obj = r.get("object") or {}
    return {"ref": r.get("ref"), "sha": obj.get("sha"), "type": obj.get("type")}


def _git_tag_summary(t: dict) -> dict:
    obj = t.get("object") or {}
    return {
        "sha": t.get("sha"),
        "tag": t.get("tag"),
        "message": t.get("message"),
        "tagger": _git_actor(t.get("tagger")),
        "object": {"sha": obj.get("sha"), "type": obj.get("type")},
        "verified": (t.get("verification") or {}).get("verified"),
    }


def _git_tree_summary(t: dict) -> dict:
    return {
        "sha": t.get("sha"),
        "truncated": t.get("truncated"),
        "tree": [
            {
                "path": e.get("path"),
                "mode": e.get("mode"),
                "type": e.get("type"),
                "sha": e.get("sha"),
                "size": e.get("size"),
            }
            for e in (t.get("tree") or [])
        ],
    }


def _check_run_summary(r: dict) -> dict:
    output = r.get("output") or {}
    return {
        "id": r.get("id"),
        "name": r.get("name"),
        "status": r.get("status"),
        "conclusion": r.get("conclusion"),
        "head_sha": r.get("head_sha"),
        "app": (r.get("app") or {}).get("slug"),
        "started_at": r.get("started_at"),
        "completed_at": r.get("completed_at"),
        "html_url": r.get("html_url"),
        "details_url": r.get("details_url"),
        "output": {
            "title": output.get("title"),
            "summary": output.get("summary"),
            "annotations_count": output.get("annotations_count"),
        },
    }


def _check_suite_summary(cs: dict) -> dict:
    return {
        "id": cs.get("id"),
        "status": cs.get("status"),
        "conclusion": cs.get("conclusion"),
        "head_branch": cs.get("head_branch"),
        "head_sha": cs.get("head_sha"),
        "app": (cs.get("app") or {}).get("slug"),
        "latest_check_runs_count": cs.get("latest_check_runs_count"),
        "created_at": cs.get("created_at"),
        "updated_at": cs.get("updated_at"),
    }


def _status_summary(st: dict) -> dict:
    return {
        "id": st.get("id"),
        "state": st.get("state"),
        "context": st.get("context"),
        "description": st.get("description"),
        "target_url": st.get("target_url"),
        "creator": (st.get("creator") or {}).get("login"),
        "created_at": st.get("created_at"),
        "updated_at": st.get("updated_at"),
    }


_REACTION_TARGETS = {
    "issue": ("number", "issues"),
    "issue_comment": ("comment_id", "issues/comments"),
    "commit_comment": ("comment_id", "comments"),
    "review_comment": ("comment_id", "pulls/comments"),
    "release": ("release_id", "releases"),
}


def _reaction_summary(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "content": r.get("content"),
        "user": (r.get("user") or {}).get("login"),
        "created_at": r.get("created_at"),
    }


def _commit_comment_summary(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "user": (c.get("user") or {}).get("login"),
        "body": c.get("body"),
        "commit_id": c.get("commit_id"),
        "path": c.get("path"),
        "line": c.get("line"),
        "html_url": c.get("html_url"),
        "created_at": c.get("created_at"),
    }


def _notification_summary(n: dict) -> dict:
    subject = n.get("subject") or {}
    return {
        "id": n.get("id"),
        "unread": n.get("unread"),
        "reason": n.get("reason"),
        "updated_at": n.get("updated_at"),
        "last_read_at": n.get("last_read_at"),
        "repository": (n.get("repository") or {}).get("full_name"),
        "subject": {
            "title": subject.get("title"),
            "type": subject.get("type"),
            "url": subject.get("url"),
        },
    }


def _subscription_summary(sub: dict) -> dict:
    return {
        "subscribed": sub.get("subscribed"),
        "ignored": sub.get("ignored"),
        "reason": sub.get("reason"),
        "created_at": sub.get("created_at"),
    }


def _activity_event_summary(e: dict) -> dict:
    payload = e.get("payload") or {}
    return {
        "id": e.get("id"),
        "type": e.get("type"),
        "actor": (e.get("actor") or {}).get("login"),
        "repo": (e.get("repo") or {}).get("name"),
        "action": payload.get("action"),
        "ref": payload.get("ref"),
        "public": e.get("public"),
        "created_at": e.get("created_at"),
    }


def _team_summary(t: dict) -> dict:
    return {
        "id": t.get("id"),
        "slug": t.get("slug"),
        "name": t.get("name"),
        "description": t.get("description"),
        "privacy": t.get("privacy"),
        "permission": t.get("permission"),
        "html_url": t.get("html_url"),
    }


def _asset_summary(a: dict) -> dict:
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "label": a.get("label"),
        "state": a.get("state"),
        "content_type": a.get("content_type"),
        "size": a.get("size"),
        "download_count": a.get("download_count"),
        "browser_download_url": a.get("browser_download_url"),
        "created_at": a.get("created_at"),
        "updated_at": a.get("updated_at"),
    }


def _deployment_summary(d: dict) -> dict:
    return {
        "id": d.get("id"),
        "sha": d.get("sha"),
        "ref": d.get("ref"),
        "task": d.get("task"),
        "environment": d.get("environment"),
        "description": d.get("description"),
        "creator": (d.get("creator") or {}).get("login"),
        "created_at": d.get("created_at"),
        "updated_at": d.get("updated_at"),
    }


def _deployment_status_summary(st: dict) -> dict:
    return {
        "id": st.get("id"),
        "state": st.get("state"),
        "description": st.get("description"),
        "environment": st.get("environment"),
        "environment_url": st.get("environment_url"),
        "log_url": st.get("log_url"),
        "creator": (st.get("creator") or {}).get("login"),
        "created_at": st.get("created_at"),
    }


def _invitation_summary(inv: dict) -> dict:
    return {
        "id": inv.get("id"),
        "repository": (inv.get("repository") or {}).get("full_name"),
        "invitee": (inv.get("invitee") or {}).get("login"),
        "inviter": (inv.get("inviter") or {}).get("login"),
        "permissions": inv.get("permissions"),
        "expired": inv.get("expired"),
        "html_url": inv.get("html_url"),
        "created_at": inv.get("created_at"),
    }


def _user_profile(u: dict) -> dict:
    return {
        "login": u.get("login"),
        "id": u.get("id"),
        "type": u.get("type"),
        "name": u.get("name"),
        "company": u.get("company"),
        "blog": u.get("blog"),
        "location": u.get("location"),
        "email": u.get("email"),
        "bio": u.get("bio"),
        "hireable": u.get("hireable"),
        "twitter_username": u.get("twitter_username"),
        "public_repos": u.get("public_repos"),
        "followers": u.get("followers"),
        "following": u.get("following"),
        "html_url": u.get("html_url"),
        "created_at": u.get("created_at"),
    }


def _email_summary(e: dict) -> dict:
    return {
        "email": e.get("email"),
        "primary": e.get("primary"),
        "verified": e.get("verified"),
        "visibility": e.get("visibility"),
    }


def _org_summary(o: dict) -> dict:
    return {
        "login": o.get("login"),
        "id": o.get("id"),
        "description": o.get("description"),
    }


def _membership_summary(m: dict) -> dict:
    return {
        "org": (m.get("organization") or {}).get("login"),
        "role": m.get("role"),
        "state": m.get("state"),
        "user": (m.get("user") or {}).get("login"),
    }


def _job_summary(j: dict, include_steps: bool = False) -> dict:
    out = {
        "id": j.get("id"),
        "run_id": j.get("run_id"),
        "name": j.get("name"),
        "status": j.get("status"),
        "conclusion": j.get("conclusion"),
        "runner_name": j.get("runner_name"),
        "labels": j.get("labels"),
        "started_at": j.get("started_at"),
        "completed_at": j.get("completed_at"),
        "html_url": j.get("html_url"),
    }
    if include_steps:
        out["steps"] = [
            {
                "number": st.get("number"),
                "name": st.get("name"),
                "status": st.get("status"),
                "conclusion": st.get("conclusion"),
            }
            for st in (j.get("steps") or [])
        ]
    return out


def _artifact_summary(a: dict) -> dict:
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "size_in_bytes": a.get("size_in_bytes"),
        "expired": a.get("expired"),
        "workflow_run_id": (a.get("workflow_run") or {}).get("id"),
        "created_at": a.get("created_at"),
        "expires_at": a.get("expires_at"),
    }


def _cache_summary(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "key": c.get("key"),
        "ref": c.get("ref"),
        "version": c.get("version"),
        "size_in_bytes": c.get("size_in_bytes"),
        "last_accessed_at": c.get("last_accessed_at"),
        "created_at": c.get("created_at"),
    }


def _secret_summary(s: dict) -> dict:
    return {
        "name": s.get("name"),
        "created_at": s.get("created_at"),
        "updated_at": s.get("updated_at"),
    }


def _variable_summary(v: dict) -> dict:
    return {
        "name": v.get("name"),
        "value": v.get("value"),
        "created_at": v.get("created_at"),
        "updated_at": v.get("updated_at"),
    }


def _notification_query(params: dict) -> dict:
    query = _query(params, "since", "before")
    for flag in ("all", "participating"):
        if params.get(flag):
            query[flag] = "true"
    return query


def _project_field_body(params: dict) -> dict:
    _need(params, "name", "data_type")
    kind = params["data_type"]
    if kind == "single_select":
        _need(params, "single_select_options")
        return _pick(params, "name", "data_type", "single_select_options")
    if kind == "iteration":
        _need(params, "iteration_configuration")
        return _pick(params, "name", "data_type", "iteration_configuration")
    return _pick(params, "name", "data_type")


def _query(params: dict, *keys: str) -> dict:
    """Paging plus filters, with booleans and lists in GitHub's query format."""
    out = {}
    for k, v in _paging(params, *keys).items():
        if isinstance(v, bool):
            v = "true" if v else "false"
        elif isinstance(v, list):
            v = ",".join(str(x) for x in v)
        out[k] = v
    return out


_API_HOSTS = ("https://api.github.com", "https://uploads.github.com")
_DROP_KEYS = {
    "node_id",
    "_links",
    # temp_clone_token: short-lived Git credential embedded in repository objects
    "temp_clone_token",
    # temp_download_token: bearer token for runner application downloads
    "temp_download_token",
    # secret: webhook signing secret and the leaked value in secret scanning alerts
    "secret",
}


def _is_api_link(key: str, value) -> bool:
    return (
        (key == "url" or key.endswith("_url"))
        and isinstance(value, str)
        and value.startswith(_API_HOSTS)
    )


def _compact(value):
    """Drop API hypermedia links and credentials; collapse accounts to their login."""
    if isinstance(value, list):
        return [_compact(v) for v in value]
    if not isinstance(value, dict):
        return value
    if "login" in value and "avatar_url" in value:
        return value.get("login")
    return {
        k: _compact(v)
        for k, v in value.items()
        if k not in _DROP_KEYS and not _is_api_link(k, v)
    }


# --- GraphQL helpers -----------------------------------------------------------


def _graphql_error(errors: list) -> ExecutionError:
    items = [e for e in errors if isinstance(e, dict)]
    message = "; ".join(str(e.get("message", "")) for e in items)[:500]
    kind = items[0].get("type") if items else None
    if kind == "NOT_FOUND":
        return ExecutionError(NOT_FOUND, message or "not found")
    if kind in ("FORBIDDEN", "INSUFFICIENT_SCOPES"):
        return ExecutionError(INVALID_TOKEN, message or "forbidden")
    if kind == "RATE_LIMITED":
        return ExecutionError(RATE_LIMITED, message or "rate limited", retryable=True)
    return ExecutionError(BAD_REQUEST, message or "GraphQL request failed")


def _drop_none(fields: dict) -> dict:
    return {k: v for k, v in fields.items() if v is not None}


def _upper(value: Optional[str]) -> Optional[str]:
    return value.upper() if value else None


def _cursor(params: dict) -> dict:
    return {
        "first": min(int(params.get("per_page") or 30), 100),
        "after": params.get("after"),
    }


def _snake(key: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def _gql(value):
    """Snake-case GraphQL keys and collapse accounts and node lists."""
    if isinstance(value, list):
        return [_gql(v) for v in value]
    if not isinstance(value, dict):
        return value
    if set(value) == {"login"}:
        return value["login"]
    if set(value) == {"nodes"}:
        return _gql(value["nodes"] or [])
    return {_snake(k): _gql(v) for k, v in value.items()}


def _page(conn: Optional[dict], key: str) -> dict:
    conn = conn or {}
    info = conn.get("pageInfo") or {}
    out = {key: _gql(conn.get("nodes") or [])}
    if "totalCount" in conn:
        out["total_count"] = conn["totalCount"]
    out["next_cursor"] = info.get("endCursor") if info.get("hasNextPage") else None
    return out


_PAGE_INFO = "totalCount pageInfo { hasNextPage endCursor }"

_Q_MERGE_QUEUE = f"""
query($owner: String!, $name: String!, $branch: String, $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    mergeQueue(branch: $branch) {{
      id url nextEntryEstimatedTimeToMerge
      configuration {{
        checkResponseTimeout maximumEntriesToBuild maximumEntriesToMerge mergeMethod
        mergingStrategy minimumEntriesToMerge minimumEntriesToMergeWaitTime
      }}
      entries(first: $first, after: $after) {{
        {_PAGE_INFO}
        nodes {{
          id position state jump solo enqueuedAt estimatedTimeToMerge
          enqueuer {{ login }} headCommit {{ oid }} pullRequest {{ number title url }}
        }}
      }}
    }}
  }}
}}
"""

_Q_REVIEW_THREADS = f"""
query($owner: String!, $name: String!, $number: Int!, $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    pullRequest(number: $number) {{
      reviewThreads(first: $first, after: $after) {{
        {_PAGE_INFO}
        nodes {{
          id isResolved isOutdated isCollapsed path line startLine diffSide subjectType
          resolvedBy {{ login }}
          comments(first: 1) {{
            totalCount nodes {{ databaseId body createdAt url author {{ login }} }}
          }}
        }}
      }}
    }}
  }}
}}
"""

_Q_CLOSING_ISSUES = f"""
query($owner: String!, $name: String!, $number: Int!, $userLinkedOnly: Boolean,
      $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    pullRequest(number: $number) {{
      closingIssuesReferences(
        first: $first, after: $after, userLinkedOnly: $userLinkedOnly
      ) {{
        {_PAGE_INFO}
        nodes {{ number title state url repository {{ nameWithOwner }} }}
      }}
    }}
  }}
}}
"""


_COMMENT_PATHS = {
    "issue": "issues/comments",
    "review": "pulls/comments",
    "commit": "comments",
}

_Q_PINNED_ISSUES = f"""
query($owner: String!, $name: String!, $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    pinnedIssues(first: $first, after: $after) {{
      {_PAGE_INFO}
      nodes {{
        id pinnedBy {{ login }}
        issue {{ number title state url }}
      }}
    }}
  }}
}}
"""

_Q_LINKED_BRANCHES = f"""
query($owner: String!, $name: String!, $number: Int!, $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    issue(number: $number) {{
      linkedBranches(first: $first, after: $after) {{
        {_PAGE_INFO}
        nodes {{
          id
          ref {{ name prefix target {{ oid }} repository {{ nameWithOwner }} }}
        }}
      }}
    }}
  }}
}}
"""

_Q_ISSUE_TEMPLATES = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    issueTemplates {
      name filename about title body
      labels(first: 20) { nodes { name } }
      assignees(first: 20) { nodes { login } }
    }
  }
}
"""

_Q_PULL_TEMPLATES = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    pullRequestTemplates { filename body }
  }
}
"""


_REACTIONS = {
    "+1": "THUMBS_UP",
    "-1": "THUMBS_DOWN",
    "laugh": "LAUGH",
    "confused": "CONFUSED",
    "heart": "HEART",
    "hooray": "HOORAY",
    "rocket": "ROCKET",
    "eyes": "EYES",
}

_DISCUSSION_FIELDS = """
id number title url createdAt updatedAt closed stateReason isAnswered locked
upvoteCount author { login } category { id name } comments { totalCount }
"""

_COMMENT_FIELDS = """
id databaseId body createdAt updatedAt url isAnswer isMinimized upvoteCount
author { login }
"""

_Q_DISCUSSION_ID = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) { discussion(number: $number) { id } }
}
"""

_Q_DISCUSSION_CATEGORIES = f"""
query($owner: String!, $name: String!, $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    discussionCategories(first: $first, after: $after) {{
      {_PAGE_INFO}
      nodes {{ id name slug emoji description isAnswerable createdAt }}
    }}
  }}
}}
"""

_Q_DISCUSSIONS = f"""
query($owner: String!, $name: String!, $categoryId: ID, $answered: Boolean,
      $states: [DiscussionState!], $orderBy: DiscussionOrder,
      $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    discussions(
      first: $first, after: $after, categoryId: $categoryId,
      answered: $answered, states: $states, orderBy: $orderBy
    ) {{
      {_PAGE_INFO}
      nodes {{ {_DISCUSSION_FIELDS} }}
    }}
  }}
}}
"""

_Q_DISCUSSION = f"""
query($owner: String!, $name: String!, $number: Int!) {{
  repository(owner: $owner, name: $name) {{
    discussion(number: $number) {{
      {_DISCUSSION_FIELDS}
      body activeLockReason answerChosenAt answerChosenBy {{ login }}
      answer {{ id databaseId url author {{ login }} }}
      labels(first: 20) {{ nodes {{ name }} }}
      poll {{
        id question totalVoteCount viewerHasVoted
        options(first: 20) {{ nodes {{ id option totalVoteCount }} }}
      }}
    }}
  }}
}}
"""

_Q_DISCUSSION_COMMENTS = f"""
query($owner: String!, $name: String!, $number: Int!, $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    discussion(number: $number) {{
      comments(first: $first, after: $after) {{
        {_PAGE_INFO}
        nodes {{ {_COMMENT_FIELDS} replies {{ totalCount }} }}
      }}
    }}
  }}
}}
"""

_Q_DISCUSSION_REPLIES = f"""
query($id: ID!, $first: Int!, $after: String) {{
  node(id: $id) {{
    ... on DiscussionComment {{
      replies(first: $first, after: $after) {{
        {_PAGE_INFO}
        nodes {{ {_COMMENT_FIELDS} }}
      }}
    }}
  }}
}}
"""


def _owner_path(login: str, owner_type: str) -> str:
    if owner_type == "organization":
        return f"/orgs/{_seg(login)}"
    if owner_type == "user":
        return f"/users/{_seg(login)}"
    raise ExecutionError(BAD_REQUEST, f"unknown owner_type: {owner_type!r}")


_Q_PROJECT_STATUS_UPDATES = f"""
query($login: String!, $number: Int!, $first: Int!, $after: String) {{
  repositoryOwner(login: $login) {{
    ... on ProjectV2Owner {{
      projectV2(number: $number) {{
        statusUpdates(first: $first, after: $after) {{
          {_PAGE_INFO}
          nodes {{
            id body status startDate targetDate createdAt updatedAt
            creator {{ login }}
          }}
        }}
      }}
    }}
  }}
}}
"""

_Q_PROJECT_WORKFLOWS = f"""
query($login: String!, $number: Int!, $first: Int!, $after: String) {{
  repositoryOwner(login: $login) {{
    ... on ProjectV2Owner {{
      projectV2(number: $number) {{
        workflows(first: $first, after: $after) {{
          {_PAGE_INFO}
          nodes {{ id number name enabled createdAt updatedAt }}
        }}
      }}
    }}
  }}
}}
"""

_Q_DRAFT_ISSUE_ID = """
query($id: ID!) {
  node(id: $id) { ... on ProjectV2Item { content { ... on DraftIssue { id } } } }
}
"""


_STATUS_FIELDS = "emoji message indicatesLimitedAvailability expiresAt updatedAt"

_Q_MY_STATUS = f"query {{ viewer {{ status {{ {_STATUS_FIELDS} }} }} }}"

_Q_USER_STATUS = f"""
query($login: String!) {{ user(login: $login) {{ status {{ {_STATUS_FIELDS} }} }} }}
"""

_CONTRIBUTION_FIELDS = """
contributionsCollection(from: $from, to: $to) {
  startedAt endedAt hasAnyContributions restrictedContributionsCount
  totalCommitContributions totalIssueContributions totalPullRequestContributions
  totalPullRequestReviewContributions totalRepositoryContributions
  contributionCalendar {
    totalContributions
    weeks { contributionDays { date contributionCount } }
  }
}
"""

_Q_MY_CONTRIBUTIONS = f"""
query($from: DateTime, $to: DateTime) {{ viewer {{ {_CONTRIBUTION_FIELDS} }} }}
"""

_Q_USER_CONTRIBUTIONS = f"""
query($login: String!, $from: DateTime, $to: DateTime) {{
  user(login: $login) {{ {_CONTRIBUTION_FIELDS} }}
}}
"""

_Q_PINNED_ITEMS = f"""
query($login: String!, $first: Int!, $after: String) {{
  repositoryOwner(login: $login) {{
    ... on ProfileOwner {{
      pinnedItems(first: $first, after: $after) {{
        {_PAGE_INFO}
        nodes {{
          type: __typename
          ... on Repository {{ nameWithOwner description url stargazerCount }}
          ... on Gist {{ name description url }}
        }}
      }}
    }}
  }}
}}
"""

_STAR_LIST_FIELDS = f"""
lists(first: $first, after: $after) {{
  {_PAGE_INFO}
  nodes {{
    id name slug description isPrivate createdAt updatedAt lastAddedAt
    items {{ totalCount }}
  }}
}}
"""

_Q_MY_STAR_LISTS = f"""
query($first: Int!, $after: String) {{ viewer {{ {_STAR_LIST_FIELDS} }} }}
"""

_Q_USER_STAR_LISTS = f"""
query($login: String!, $first: Int!, $after: String) {{
  user(login: $login) {{ {_STAR_LIST_FIELDS} }}
}}
"""

_Q_STAR_LIST_ITEMS = f"""
query($id: ID!, $first: Int!, $after: String) {{
  node(id: $id) {{
    ... on UserList {{
      items(first: $first, after: $after) {{
        {_PAGE_INFO}
        nodes {{ ... on Repository {{ nameWithOwner description url stargazerCount }} }}
      }}
    }}
  }}
}}
"""

_ACCOUNT_LOGIN = "... on User { login } ... on Organization { login }"

_SPONSORSHIP_FIELDS = """
id createdAt isActive isOneTimePayment privacyLevel tierSelectedAt
tier { id name monthlyPriceInDollars isOneTime }
"""

_Q_MY_SPONSORSHIPS = f"""
query($activeOnly: Boolean, $first: Int!, $after: String) {{
  viewer {{
    sponsorshipsAsSponsor(first: $first, after: $after, activeOnly: $activeOnly) {{
      {_PAGE_INFO}
      nodes {{ {_SPONSORSHIP_FIELDS} sponsorable {{ {_ACCOUNT_LOGIN} }} }}
    }}
  }}
}}
"""

_Q_MY_SPONSORS = f"""
query($activeOnly: Boolean, $includePrivate: Boolean, $first: Int!, $after: String) {{
  viewer {{
    sponsorshipsAsMaintainer(
      first: $first, after: $after, activeOnly: $activeOnly,
      includePrivate: $includePrivate
    ) {{
      {_PAGE_INFO}
      nodes {{ {_SPONSORSHIP_FIELDS} sponsorEntity {{ {_ACCOUNT_LOGIN} }} }}
    }}
  }}
}}
"""

_SPONSORS_FIELDS = f"""
sponsors(first: $first, after: $after) {{
  {_PAGE_INFO}
  nodes {{ {_ACCOUNT_LOGIN} }}
}}
"""

_Q_VIEWER_SPONSORS = f"""
query($first: Int!, $after: String) {{ viewer {{ {_SPONSORS_FIELDS} }} }}
"""

_Q_ACCOUNT_SPONSORS = f"""
query($login: String!, $first: Int!, $after: String) {{
  repositoryOwner(login: $login) {{ ... on Sponsorable {{ {_SPONSORS_FIELDS} }} }}
}}
"""

_LISTING_FIELDS = """
sponsorsListing {
  id name slug shortDescription fullDescription isPublic url createdAt
  activeGoal { kind title description targetValue percentComplete }
  tiers(first: 100) {
    nodes {
      id name description monthlyPriceInDollars isOneTime isCustomAmount createdAt
    }
  }
}
"""

_Q_VIEWER_LISTING = f"query {{ viewer {{ {_LISTING_FIELDS} }} }}"

_Q_ACCOUNT_LISTING = f"""
query($login: String!) {{
  repositoryOwner(login: $login) {{ ... on Sponsorable {{ {_LISTING_FIELDS} }} }}
}}
"""


_Q_FUNDING_LINKS = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) { fundingLinks { platform url } }
}
"""

_TEAM_REVIEW_FIELDS = """
slug reviewRequestDelegationEnabled reviewRequestDelegationAlgorithm
reviewRequestDelegationMemberCount reviewRequestDelegationNotifyTeam
"""

_Q_TEAM_REVIEW_ASSIGNMENT = f"""
query($org: String!, $slug: String!) {{
  organization(login: $org) {{ team(slug: $slug) {{ {_TEAM_REVIEW_FIELDS} }} }}
}}
"""


_RULE_SETTINGS = (
    "allowsDeletions",
    "allowsForcePushes",
    "blocksCreations",
    "dismissesStaleReviews",
    "isAdminEnforced",
    "lockAllowsFetchAndMerge",
    "lockBranch",
    "requireLastPushApproval",
    "requiredApprovingReviewCount",
    "requiredDeploymentEnvironments",
    "requiredStatusCheckContexts",
    "requiresApprovingReviews",
    "requiresCodeOwnerReviews",
    "requiresCommitSignatures",
    "requiresConversationResolution",
    "requiresDeployments",
    "requiresLinearHistory",
    "requiresStatusChecks",
    "requiresStrictStatusChecks",
    "restrictsPushes",
    "restrictsReviewDismissals",
)

_RULE_ACTORS = {
    "push_users": "pushActorIds",
    "bypass_pull_request_users": "bypassPullRequestActorIds",
    "bypass_force_push_users": "bypassForcePushActorIds",
    "review_dismissal_users": "reviewDismissalActorIds",
}

_RULE_FIELDS = " ".join(("id", "pattern", *_RULE_SETTINGS))

_Q_BRANCH_PROTECTION_RULES = f"""
query($owner: String!, $name: String!, $first: Int!, $after: String) {{
  repository(owner: $owner, name: $name) {{
    branchProtectionRules(first: $first, after: $after) {{
      {_PAGE_INFO}
      nodes {{
        {_RULE_FIELDS}
        creator {{ login }}
        matchingRefs(first: 20) {{ nodes {{ name }} }}
      }}
    }}
  }}
}}
"""


_Q_BLAME = """
query($owner: String!, $name: String!, $ref: String!, $path: String!) {
  repository(owner: $owner, name: $name) {
    object(expression: $ref) {
      ... on Commit {
        oid
        blame(path: $path) {
          ranges {
            startingLine endingLine age
            commit {
              oid messageHeadline committedDate
              author { name email user { login } }
            }
          }
        }
      }
    }
  }
}
"""

_Q_SPONSORABLES = f"""
query($onlyDependencies: Boolean, $orgLoginForDependencies: String,
      $ecosystem: DependencyGraphEcosystem, $first: Int!, $after: String) {{
  sponsorables(
    first: $first, after: $after, onlyDependencies: $onlyDependencies,
    orgLoginForDependencies: $orgLoginForDependencies, ecosystem: $ecosystem
  ) {{
    {_PAGE_INFO}
    nodes {{ ... on User {{ login name }} ... on Organization {{ login name }} }}
  }}
}}
"""

_Q_MARKETPLACE_CATEGORIES = """
query($excludeEmpty: Boolean, $excludeSubcategories: Boolean) {
  marketplaceCategories(
    excludeEmpty: $excludeEmpty, excludeSubcategories: $excludeSubcategories
  ) { slug name description primaryListingCount secondaryListingCount url }
}
"""

_LISTING_SUMMARY = """
slug name shortDescription isPaid isVerified hasPublishedFreeTrialPlans
installedForViewer url logoUrl primaryCategory { slug name }
"""

_Q_MARKETPLACE_LISTINGS = f"""
query($categorySlug: String, $withFreeTrialsOnly: Boolean, $viewerCanAdmin: Boolean,
      $first: Int!, $after: String) {{
  marketplaceListings(
    first: $first, after: $after, categorySlug: $categorySlug,
    withFreeTrialsOnly: $withFreeTrialsOnly, viewerCanAdmin: $viewerCanAdmin
  ) {{
    {_PAGE_INFO}
    nodes {{ {_LISTING_SUMMARY} }}
  }}
}}
"""

_Q_MARKETPLACE_LISTING = f"""
query($slug: String!) {{
  marketplaceListing(slug: $slug) {{
    {_LISTING_SUMMARY}
    fullDescription extendedDescription howItWorks companyUrl documentationUrl
    pricingUrl privacyPolicyUrl supportUrl termsOfServiceUrl statusUrl
    secondaryCategory {{ slug name }} viewerHasPurchased
  }}
}}
"""

_Q_TOPIC = """
query($name: String!) {
  topic(name: $name) {
    name stargazerCount viewerHasStarred
    relatedTopics(first: 10) { name }
  }
}
"""
