"""GitLab adapter — pure business logic for the GitLab REST API v4 and the
GraphQL API where REST has no equivalent.

Covers projects, groups, members, seats and custom roles, repository content
and refs, changelogs, commits, merge requests (approval rules, merge trains,
status checks, draft notes), issues, notes and discussions, reactions,
boards and epic boards, iterations, labels, milestones, CI/CD (pipelines,
jobs, artifacts, schedules, environments, deployments and approvals,
runners, secure files, Kubernetes agents, feature flags, job token scope),
container registry, packages and their protection rules, releases, wikis,
snippets, webhooks, badges, push rules, group and project protections,
invitations, mirrors, Pages, integrations, export and import, CI/CD
variables, deploy keys, access token metadata, notifications, to-dos, and
search. GraphQL covers work items, incident timelines, and vulnerabilities.

Calls that mint a new credential are left out on purpose, because the
response is the secret itself: creating or rotating personal, project, or
group access tokens, deploy tokens, pipeline trigger tokens, runners, and
cluster agent tokens. Listing, inspecting, and revoking them is covered.

Auth: Bearer access token via ``credentials["access_token"]``. Works with
personal access tokens, project access tokens, or OAuth tokens. The base URL
defaults to gitlab.com but can be overridden by ``credentials["base_url"]``
to support self-hosted instances.
"""

from functools import partial
from typing import Optional
from urllib.parse import quote

import requests
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

DEFAULT_BASE_URL = "https://gitlab.com"
API_PREFIX = "/api/v4"


class GitLabAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or DEFAULT_BASE_URL
        # Per-request base URL overrides (from credentials.base_url) require
        # passing full URLs into HTTPClient; base_url here is unused.
        self.http = HTTPClient(session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "gitlab.get_current_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Projects
            "gitlab.list_projects": self._list_projects,
            "gitlab.get_project": self._get_project,
            "gitlab.list_branches": self._list_branches,
            "gitlab.get_file_contents": self._get_file_contents,
            "gitlab.create_or_update_file": self._create_or_update_file,
            "gitlab.delete_file": self._delete_file,
            # Merge requests
            "gitlab.list_merge_requests": self._list_merge_requests,
            "gitlab.get_merge_request": self._get_merge_request,
            "gitlab.get_merge_request_changes": self._get_merge_request_changes,
            "gitlab.create_merge_request_note": self._create_mr_note,
            "gitlab.merge_merge_request": self._merge_merge_request,
            "gitlab.approve_merge_request": self._approve_merge_request,
            "gitlab.unapprove_merge_request": self._unapprove_merge_request,
            # Issues
            "gitlab.list_issues": self._list_issues,
            "gitlab.get_issue": self._get_issue,
            "gitlab.create_issue": self._create_issue,
            "gitlab.create_issue_note": self._create_issue_note,
            # User
            "gitlab.get_current_user": self._get_current_user,
            # Commits
            "gitlab.list_commits": self._list_commits,
            "gitlab.get_commit": self._get_commit,
            # Tags
            "gitlab.list_tags": self._list_tags,
            # Pipelines
            "gitlab.list_pipelines": self._list_pipelines,
            "gitlab.get_pipeline": self._get_pipeline,
            "gitlab.create_pipeline": self._create_pipeline,
            "gitlab.cancel_pipeline": self._cancel_pipeline,
            "gitlab.retry_pipeline": self._retry_pipeline,
            # Jobs
            "gitlab.list_pipeline_jobs": self._list_pipeline_jobs,
            "gitlab.get_job": self._get_job,
            "gitlab.get_job_trace": self._get_job_trace,
            "gitlab.retry_job": self._retry_job,
            "gitlab.play_job": self._play_job,
            "gitlab.cancel_job": self._cancel_job,
            # Releases
            "gitlab.list_releases": self._list_releases,
            "gitlab.get_release": self._get_release,
            "gitlab.create_release": self._create_release,
            # Search
            "gitlab.search_global": self._search_global,
            "gitlab.search_project": self._search_project,
            # Snippets
            "gitlab.list_snippets": self._list_snippets,
            "gitlab.get_snippet": self._get_snippet,
            "gitlab.create_snippet": self._create_snippet,
            "gitlab.delete_snippet": self._delete_snippet,
            # Branches and tags
            "gitlab.get_branch": self._get_branch,
            "gitlab.create_branch": self._create_branch,
            "gitlab.delete_branch": self._delete_branch,
            "gitlab.delete_merged_branches": self._delete_merged_branches,
            "gitlab.list_protected_branches": self._list_protected_branches,
            "gitlab.get_protected_branch": self._get_protected_branch,
            "gitlab.protect_branch": self._protect_branch,
            "gitlab.update_protected_branch": self._update_protected_branch,
            "gitlab.unprotect_branch": self._unprotect_branch,
            "gitlab.get_tag": self._get_tag,
            "gitlab.create_tag": self._create_tag,
            "gitlab.delete_tag": self._delete_tag,
            "gitlab.list_protected_tags": self._list_protected_tags,
            "gitlab.get_protected_tag": self._get_protected_tag,
            "gitlab.protect_tag": self._protect_tag,
            "gitlab.unprotect_tag": self._unprotect_tag,
            # Repository and commits
            "gitlab.list_repository_tree": self._list_repository_tree,
            "gitlab.compare_refs": self._compare_refs,
            "gitlab.list_contributors": self._list_contributors,
            "gitlab.get_merge_base": self._get_merge_base,
            "gitlab.get_raw_file": self._get_raw_file,
            "gitlab.get_file_blame": self._get_file_blame,
            "gitlab.get_blob": self._get_blob,
            "gitlab.create_commit": self._create_commit,
            "gitlab.cherry_pick_commit": self._cherry_pick_commit,
            "gitlab.revert_commit": self._revert_commit,
            "gitlab.get_commit_diff": self._get_commit_diff,
            "gitlab.list_commit_comments": self._list_commit_comments,
            "gitlab.create_commit_comment": self._create_commit_comment,
            "gitlab.get_commit_refs": self._get_commit_refs,
            "gitlab.list_commit_statuses": self._list_commit_statuses,
            "gitlab.set_commit_status": self._set_commit_status,
            "gitlab.list_commit_merge_requests": self._list_commit_merge_requests,
            "gitlab.get_commit_signature": self._get_commit_signature,
            # Merge request lifecycle, notes, and discussions
            "gitlab.list_all_merge_requests": self._list_all_merge_requests,
            "gitlab.create_merge_request": self._create_merge_request,
            "gitlab.update_merge_request": self._update_merge_request,
            "gitlab.delete_merge_request": self._delete_merge_request,
            "gitlab.list_merge_request_commits": self._list_mr_commits,
            "gitlab.list_merge_request_diffs": self._list_mr_diffs,
            "gitlab.list_merge_request_pipelines": self._list_mr_pipelines,
            "gitlab.create_merge_request_pipeline": self._create_mr_pipeline,
            "gitlab.get_merge_request_approvals": self._get_mr_approvals,
            "gitlab.get_merge_request_approval_state": self._get_mr_approval_state,
            "gitlab.rebase_merge_request": self._rebase_mr,
            "gitlab.cancel_merge_request_auto_merge": self._cancel_mr_auto_merge,
            "gitlab.list_merge_request_participants": self._list_mr_participants,
            "gitlab.list_merge_request_reviewers": self._list_mr_reviewers,
            "gitlab.list_merge_request_closes_issues": self._list_mr_closes_issues,
            "gitlab.list_merge_request_notes": partial(
                self._list_notes, kind="merge_requests"
            ),
            "gitlab.get_merge_request_note": partial(
                self._get_note, kind="merge_requests"
            ),
            "gitlab.update_merge_request_note": partial(
                self._update_note, kind="merge_requests"
            ),
            "gitlab.delete_merge_request_note": partial(
                self._delete_note, kind="merge_requests"
            ),
            "gitlab.list_merge_request_discussions": partial(
                self._list_discussions, kind="merge_requests"
            ),
            "gitlab.create_merge_request_discussion": partial(
                self._create_discussion, kind="merge_requests"
            ),
            "gitlab.reply_to_merge_request_discussion": partial(
                self._reply_to_discussion, kind="merge_requests"
            ),
            "gitlab.resolve_merge_request_discussion": self._resolve_mr_discussion,
            "gitlab.list_merge_request_draft_notes": self._list_draft_notes,
            "gitlab.create_merge_request_draft_note": self._create_draft_note,
            "gitlab.delete_merge_request_draft_note": self._delete_draft_note,
            "gitlab.publish_merge_request_draft_notes": self._publish_draft_notes,
            "gitlab.get_merge_request_time_stats": partial(
                self._get_time_stats, kind="merge_requests"
            ),
            "gitlab.set_merge_request_time_estimate": partial(
                self._set_time_estimate, kind="merge_requests"
            ),
            "gitlab.add_merge_request_spent_time": partial(
                self._add_spent_time, kind="merge_requests"
            ),
            # Issue lifecycle, notes, links
            "gitlab.list_all_issues": self._list_all_issues,
            "gitlab.update_issue": self._update_issue,
            "gitlab.delete_issue": self._delete_issue,
            "gitlab.move_issue": self._move_issue,
            "gitlab.clone_issue": self._clone_issue,
            "gitlab.get_issues_statistics": self._get_issues_statistics,
            "gitlab.list_issue_participants": self._list_issue_participants,
            "gitlab.list_issue_related_merge_requests": self._list_issue_related_mrs,
            "gitlab.list_issue_closed_by": self._list_issue_closed_by,
            "gitlab.list_issue_links": self._list_issue_links,
            "gitlab.create_issue_link": self._create_issue_link,
            "gitlab.delete_issue_link": self._delete_issue_link,
            "gitlab.list_issue_notes": partial(self._list_notes, kind="issues"),
            "gitlab.get_issue_note": partial(self._get_note, kind="issues"),
            "gitlab.update_issue_note": partial(self._update_note, kind="issues"),
            "gitlab.delete_issue_note": partial(self._delete_note, kind="issues"),
            "gitlab.list_issue_discussions": partial(
                self._list_discussions, kind="issues"
            ),
            "gitlab.create_issue_discussion": partial(
                self._create_discussion, kind="issues"
            ),
            "gitlab.reply_to_issue_discussion": partial(
                self._reply_to_discussion, kind="issues"
            ),
            "gitlab.get_issue_time_stats": partial(self._get_time_stats, kind="issues"),
            "gitlab.set_issue_time_estimate": partial(
                self._set_time_estimate, kind="issues"
            ),
            "gitlab.add_issue_spent_time": partial(self._add_spent_time, kind="issues"),
            # Groups, members, users, namespaces, events
            "gitlab.list_groups": self._list_groups,
            "gitlab.get_group": self._get_group,
            "gitlab.create_group": self._create_group,
            "gitlab.update_group": self._update_group,
            "gitlab.delete_group": self._delete_group,
            "gitlab.list_subgroups": self._list_subgroups,
            "gitlab.list_group_projects": self._list_group_projects,
            "gitlab.list_group_issues": self._list_group_issues,
            "gitlab.list_group_merge_requests": self._list_group_merge_requests,
            "gitlab.search_group": self._search_group,
            "gitlab.list_group_members": partial(self._list_members, kind="groups"),
            "gitlab.add_group_member": partial(self._add_member, kind="groups"),
            "gitlab.update_group_member": partial(self._update_member, kind="groups"),
            "gitlab.remove_group_member": partial(self._remove_member, kind="groups"),
            "gitlab.list_project_members": partial(self._list_members, kind="projects"),
            "gitlab.add_project_member": partial(self._add_member, kind="projects"),
            "gitlab.update_project_member": partial(
                self._update_member, kind="projects"
            ),
            "gitlab.remove_project_member": partial(
                self._remove_member, kind="projects"
            ),
            "gitlab.list_users": self._list_users,
            "gitlab.get_user": self._get_user,
            "gitlab.list_user_projects": self._list_user_projects,
            "gitlab.list_namespaces": self._list_namespaces,
            "gitlab.get_namespace": self._get_namespace,
            "gitlab.list_events": self._list_events,
            "gitlab.list_project_events": self._list_project_events,
            "gitlab.list_user_events": self._list_user_events,
            # Labels and milestones
            "gitlab.list_labels": partial(self._list_label, kind="projects"),
            "gitlab.get_label": partial(self._get_label, kind="projects"),
            "gitlab.create_label": partial(self._create_label, kind="projects"),
            "gitlab.update_label": partial(self._update_label, kind="projects"),
            "gitlab.delete_label": partial(self._delete_label, kind="projects"),
            "gitlab.list_milestones": partial(self._list_milestone, kind="projects"),
            "gitlab.get_milestone": partial(self._get_milestone, kind="projects"),
            "gitlab.create_milestone": partial(self._create_milestone, kind="projects"),
            "gitlab.update_milestone": partial(self._update_milestone, kind="projects"),
            "gitlab.delete_milestone": partial(self._delete_milestone, kind="projects"),
            "gitlab.list_group_labels": partial(self._list_label, kind="groups"),
            "gitlab.get_group_label": partial(self._get_label, kind="groups"),
            "gitlab.create_group_label": partial(self._create_label, kind="groups"),
            "gitlab.update_group_label": partial(self._update_label, kind="groups"),
            "gitlab.delete_group_label": partial(self._delete_label, kind="groups"),
            "gitlab.list_group_milestones": partial(
                self._list_milestone, kind="groups"
            ),
            "gitlab.get_group_milestone": partial(self._get_milestone, kind="groups"),
            "gitlab.create_group_milestone": partial(
                self._create_milestone, kind="groups"
            ),
            "gitlab.update_group_milestone": partial(
                self._update_milestone, kind="groups"
            ),
            "gitlab.delete_group_milestone": partial(
                self._delete_milestone, kind="groups"
            ),
            "gitlab.list_milestone_issues": partial(
                self._list_milestone_items, item="issues"
            ),
            "gitlab.list_milestone_merge_requests": partial(
                self._list_milestone_items, item="merge_requests"
            ),
            # Project management
            "gitlab.create_project": self._create_project,
            "gitlab.update_project": self._update_project,
            "gitlab.delete_project": self._delete_project,
            "gitlab.fork_project": self._fork_project,
            "gitlab.list_project_forks": self._list_project_forks,
            "gitlab.star_project": partial(self._project_action, action="star"),
            "gitlab.unstar_project": partial(self._project_action, action="unstar"),
            "gitlab.archive_project": partial(self._project_action, action="archive"),
            "gitlab.unarchive_project": partial(
                self._project_action, action="unarchive"
            ),
            "gitlab.list_project_starrers": self._list_project_starrers,
            "gitlab.transfer_project": self._transfer_project,
            "gitlab.list_project_languages": self._list_project_languages,
            "gitlab.share_project_with_group": self._share_project_with_group,
            "gitlab.unshare_project_with_group": self._unshare_project_with_group,
            # Webhooks, CI/CD variables, keys, and tokens
            "gitlab.list_project_hooks": self._list_hook,
            "gitlab.get_project_hook": self._get_hook,
            "gitlab.create_project_hook": self._create_hook,
            "gitlab.update_project_hook": self._update_hook,
            "gitlab.delete_project_hook": self._delete_hook,
            "gitlab.test_project_hook": self._test_hook,
            "gitlab.list_project_variables": partial(
                self._list_variable, kind="projects"
            ),
            "gitlab.get_project_variable": partial(self._get_variable, kind="projects"),
            "gitlab.create_project_variable": partial(
                self._create_variable, kind="projects"
            ),
            "gitlab.update_project_variable": partial(
                self._update_variable, kind="projects"
            ),
            "gitlab.delete_project_variable": partial(
                self._delete_variable, kind="projects"
            ),
            "gitlab.list_group_variables": partial(self._list_variable, kind="groups"),
            "gitlab.get_group_variable": partial(self._get_variable, kind="groups"),
            "gitlab.create_group_variable": partial(
                self._create_variable, kind="groups"
            ),
            "gitlab.update_group_variable": partial(
                self._update_variable, kind="groups"
            ),
            "gitlab.delete_group_variable": partial(
                self._delete_variable, kind="groups"
            ),
            "gitlab.list_deploy_keys": self._list_deploy_keys,
            "gitlab.create_deploy_key": self._create_deploy_key,
            "gitlab.delete_deploy_key": self._delete_deploy_key,
            "gitlab.enable_deploy_key": self._enable_deploy_key,
            "gitlab.list_deploy_tokens": self._list_deploy_tokens,
            "gitlab.revoke_deploy_token": self._revoke_deploy_token,
            "gitlab.list_project_access_tokens": partial(
                self._list_access_tokens, kind="projects"
            ),
            "gitlab.revoke_project_access_token": partial(
                self._revoke_access_token, kind="projects"
            ),
            "gitlab.list_group_access_tokens": partial(
                self._list_access_tokens, kind="groups"
            ),
            "gitlab.revoke_group_access_token": partial(
                self._revoke_access_token, kind="groups"
            ),
            # CI/CD
            "gitlab.list_project_jobs": self._list_project_jobs,
            "gitlab.erase_job": self._erase_job,
            "gitlab.list_pipeline_bridges": self._list_pipeline_bridges,
            "gitlab.delete_pipeline": self._delete_pipeline,
            "gitlab.get_latest_pipeline": self._get_latest_pipeline,
            "gitlab.get_pipeline_variables": self._get_pipeline_variables,
            "gitlab.get_pipeline_test_report_summary": self._get_test_report_summary,
            "gitlab.list_pipeline_schedules": self._list_pipeline_schedules,
            "gitlab.get_pipeline_schedule": self._get_pipeline_schedule,
            "gitlab.create_pipeline_schedule": self._create_pipeline_schedule,
            "gitlab.update_pipeline_schedule": self._update_pipeline_schedule,
            "gitlab.delete_pipeline_schedule": self._delete_pipeline_schedule,
            "gitlab.play_pipeline_schedule": self._play_pipeline_schedule,
            "gitlab.list_pipeline_triggers": self._list_pipeline_triggers,
            "gitlab.delete_pipeline_trigger": self._delete_pipeline_trigger,
            "gitlab.lint_ci_config": self._lint_ci_config,
            "gitlab.list_environments": self._list_environments,
            "gitlab.get_environment": self._get_environment,
            "gitlab.create_environment": self._create_environment,
            "gitlab.update_environment": self._update_environment,
            "gitlab.stop_environment": self._stop_environment,
            "gitlab.delete_environment": self._delete_environment,
            "gitlab.list_deployments": self._list_deployments,
            "gitlab.get_deployment": self._get_deployment,
            "gitlab.create_deployment": self._create_deployment,
            "gitlab.update_deployment": self._update_deployment,
            "gitlab.list_project_runners": self._list_project_runners,
            "gitlab.list_runners": self._list_runners,
            "gitlab.get_runner": self._get_runner,
            # Releases, wikis, snippets
            "gitlab.update_release": self._update_release,
            "gitlab.delete_release": self._delete_release,
            "gitlab.list_release_links": self._list_release_links,
            "gitlab.create_release_link": self._create_release_link,
            "gitlab.update_release_link": self._update_release_link,
            "gitlab.delete_release_link": self._delete_release_link,
            "gitlab.list_group_releases": self._list_group_releases,
            "gitlab.list_wiki_pages": self._list_wiki_pages,
            "gitlab.get_wiki_page": self._get_wiki_page,
            "gitlab.create_wiki_page": self._create_wiki_page,
            "gitlab.update_wiki_page": self._update_wiki_page,
            "gitlab.delete_wiki_page": self._delete_wiki_page,
            "gitlab.update_snippet": self._update_snippet,
            "gitlab.get_snippet_file": self._get_snippet_file,
            "gitlab.list_public_snippets": self._list_public_snippets,
            "gitlab.list_project_snippets": self._list_project_snippets,
            "gitlab.get_project_snippet": self._get_project_snippet,
            "gitlab.create_project_snippet": self._create_project_snippet,
            "gitlab.update_project_snippet": self._update_project_snippet,
            "gitlab.delete_project_snippet": self._delete_project_snippet,
            # To-dos, reactions, and account utilities
            "gitlab.list_todos": self._list_todos,
            "gitlab.create_todo": self._create_todo,
            "gitlab.mark_todo_done": self._mark_todo_done,
            "gitlab.mark_all_todos_done": self._mark_all_todos_done,
            "gitlab.list_award_emoji": self._list_award_emoji,
            "gitlab.create_award_emoji": self._create_award_emoji,
            "gitlab.delete_award_emoji": self._delete_award_emoji,
            "gitlab.render_markdown": self._render_markdown,
            "gitlab.get_metadata": self._get_metadata,
            "gitlab.get_user_status": self._get_user_status,
            "gitlab.set_user_status": self._set_user_status,
            "gitlab.list_my_ssh_keys": self._list_my_ssh_keys,
            "gitlab.list_topics": self._list_topics,
            # Subscriptions, resource events, approval rules, extra discussions
            "gitlab.subscribe_issue": partial(
                self._set_subscription, kind="issues", action="subscribe"
            ),
            "gitlab.unsubscribe_issue": partial(
                self._set_subscription, kind="issues", action="unsubscribe"
            ),
            "gitlab.subscribe_merge_request": partial(
                self._set_subscription, kind="merge_requests", action="subscribe"
            ),
            "gitlab.unsubscribe_merge_request": partial(
                self._set_subscription, kind="merge_requests", action="unsubscribe"
            ),
            "gitlab.list_issue_resource_events": partial(
                self._list_resource_events, kind="issues"
            ),
            "gitlab.list_merge_request_resource_events": partial(
                self._list_resource_events, kind="merge_requests"
            ),
            "gitlab.reset_issue_time_estimate": partial(
                self._reset_time, kind="issues", action="reset_time_estimate"
            ),
            "gitlab.reset_issue_spent_time": partial(
                self._reset_time, kind="issues", action="reset_spent_time"
            ),
            "gitlab.reset_merge_request_time_estimate": partial(
                self._reset_time, kind="merge_requests", action="reset_time_estimate"
            ),
            "gitlab.reset_merge_request_spent_time": partial(
                self._reset_time, kind="merge_requests", action="reset_spent_time"
            ),
            "gitlab.subscribe_label": partial(
                self._set_label_subscription, action="subscribe"
            ),
            "gitlab.unsubscribe_label": partial(
                self._set_label_subscription, action="unsubscribe"
            ),
            "gitlab.list_merge_request_context_commits": self._list_context_commits,
            "gitlab.add_merge_request_context_commits": self._add_context_commits,
            "gitlab.remove_merge_request_context_commits": (
                self._remove_context_commits
            ),
            "gitlab.list_merge_request_versions": self._list_mr_versions,
            "gitlab.get_merge_request_version": self._get_mr_version,
            "gitlab.list_merge_request_dependencies": self._list_mr_dependencies,
            "gitlab.create_merge_request_dependency": self._create_mr_dependency,
            "gitlab.delete_merge_request_dependency": self._delete_mr_dependency,
            "gitlab.reset_merge_request_approvals": self._reset_mr_approvals,
            "gitlab.get_project_approval_settings": self._get_approval_settings,
            "gitlab.update_project_approval_settings": self._update_approval_settings,
            "gitlab.list_project_approval_rules": partial(
                self._list_approval_rules, kind="projects"
            ),
            "gitlab.get_project_approval_rule": self._get_project_approval_rule,
            "gitlab.create_project_approval_rule": partial(
                self._create_approval_rule, kind="projects"
            ),
            "gitlab.update_project_approval_rule": partial(
                self._update_approval_rule, kind="projects"
            ),
            "gitlab.delete_project_approval_rule": partial(
                self._delete_approval_rule, kind="projects"
            ),
            "gitlab.list_merge_request_approval_rules": partial(
                self._list_approval_rules, kind="merge_requests"
            ),
            "gitlab.create_merge_request_approval_rule": partial(
                self._create_approval_rule, kind="merge_requests"
            ),
            "gitlab.update_merge_request_approval_rule": partial(
                self._update_approval_rule, kind="merge_requests"
            ),
            "gitlab.delete_merge_request_approval_rule": partial(
                self._delete_approval_rule, kind="merge_requests"
            ),
            "gitlab.list_commit_discussions": self._list_commit_discussions,
            "gitlab.create_commit_discussion": self._create_commit_discussion,
            "gitlab.list_project_snippet_notes": self._list_snippet_notes,
            "gitlab.create_project_snippet_note": self._create_snippet_note,
            "gitlab.update_project_snippet_note": self._update_snippet_note,
            "gitlab.delete_project_snippet_note": self._delete_snippet_note,
            # Issue boards, iterations, group wikis
            "gitlab.list_boards": partial(self._list_boards, kind="projects"),
            "gitlab.get_board": partial(self._get_board, kind="projects"),
            "gitlab.create_board": partial(self._create_board, kind="projects"),
            "gitlab.update_board": partial(self._update_board, kind="projects"),
            "gitlab.delete_board": partial(self._delete_board, kind="projects"),
            "gitlab.list_board_lists": partial(self._list_board_lists, kind="projects"),
            "gitlab.create_board_list": partial(
                self._create_board_list, kind="projects"
            ),
            "gitlab.update_board_list": partial(
                self._update_board_list, kind="projects"
            ),
            "gitlab.delete_board_list": partial(
                self._delete_board_list, kind="projects"
            ),
            "gitlab.list_group_boards": partial(self._list_boards, kind="groups"),
            "gitlab.get_group_board": partial(self._get_board, kind="groups"),
            "gitlab.create_group_board": partial(self._create_board, kind="groups"),
            "gitlab.update_group_board": partial(self._update_board, kind="groups"),
            "gitlab.delete_group_board": partial(self._delete_board, kind="groups"),
            "gitlab.list_group_board_lists": partial(
                self._list_board_lists, kind="groups"
            ),
            "gitlab.create_group_board_list": partial(
                self._create_board_list, kind="groups"
            ),
            "gitlab.update_group_board_list": partial(
                self._update_board_list, kind="groups"
            ),
            "gitlab.delete_group_board_list": partial(
                self._delete_board_list, kind="groups"
            ),
            "gitlab.list_iterations": partial(self._list_iterations, kind="projects"),
            "gitlab.list_group_iterations": partial(
                self._list_iterations, kind="groups"
            ),
            "gitlab.list_group_wiki_pages": partial(
                self._list_wiki_pages, kind="groups"
            ),
            "gitlab.get_group_wiki_page": partial(self._get_wiki_page, kind="groups"),
            "gitlab.create_group_wiki_page": partial(
                self._create_wiki_page, kind="groups"
            ),
            "gitlab.update_group_wiki_page": partial(
                self._update_wiki_page, kind="groups"
            ),
            "gitlab.delete_group_wiki_page": partial(
                self._delete_wiki_page, kind="groups"
            ),
            # Badges, push rules, invitations, access requests, notifications
            "gitlab.list_project_badges": partial(self._list_badges, kind="projects"),
            "gitlab.get_project_badge": partial(self._get_badge, kind="projects"),
            "gitlab.create_project_badge": partial(self._create_badge, kind="projects"),
            "gitlab.update_project_badge": partial(self._update_badge, kind="projects"),
            "gitlab.delete_project_badge": partial(self._delete_badge, kind="projects"),
            "gitlab.get_project_push_rules": partial(
                self._get_push_rules, kind="projects"
            ),
            "gitlab.set_project_push_rules": partial(
                self._set_push_rules, kind="projects"
            ),
            "gitlab.delete_project_push_rules": partial(
                self._delete_push_rules, kind="projects"
            ),
            "gitlab.list_project_invitations": partial(
                self._list_invitations, kind="projects"
            ),
            "gitlab.invite_to_project": partial(
                self._create_invitation, kind="projects"
            ),
            "gitlab.update_project_invitation": partial(
                self._update_invitation, kind="projects"
            ),
            "gitlab.delete_project_invitation": partial(
                self._delete_invitation, kind="projects"
            ),
            "gitlab.list_project_access_requests": partial(
                self._list_access_requests, kind="projects"
            ),
            "gitlab.request_project_access": partial(
                self._request_access, kind="projects"
            ),
            "gitlab.approve_project_access_request": partial(
                self._approve_access_request, kind="projects"
            ),
            "gitlab.deny_project_access_request": partial(
                self._deny_access_request, kind="projects"
            ),
            "gitlab.get_project_notification_settings": partial(
                self._get_notification_settings, kind="projects"
            ),
            "gitlab.update_project_notification_settings": partial(
                self._update_notification_settings, kind="projects"
            ),
            "gitlab.list_project_audit_events": partial(
                self._list_audit_events, kind="projects"
            ),
            "gitlab.list_group_badges": partial(self._list_badges, kind="groups"),
            "gitlab.get_group_badge": partial(self._get_badge, kind="groups"),
            "gitlab.create_group_badge": partial(self._create_badge, kind="groups"),
            "gitlab.update_group_badge": partial(self._update_badge, kind="groups"),
            "gitlab.delete_group_badge": partial(self._delete_badge, kind="groups"),
            "gitlab.get_group_push_rules": partial(self._get_push_rules, kind="groups"),
            "gitlab.set_group_push_rules": partial(self._set_push_rules, kind="groups"),
            "gitlab.delete_group_push_rules": partial(
                self._delete_push_rules, kind="groups"
            ),
            "gitlab.list_group_invitations": partial(
                self._list_invitations, kind="groups"
            ),
            "gitlab.invite_to_group": partial(self._create_invitation, kind="groups"),
            "gitlab.update_group_invitation": partial(
                self._update_invitation, kind="groups"
            ),
            "gitlab.delete_group_invitation": partial(
                self._delete_invitation, kind="groups"
            ),
            "gitlab.list_group_access_requests": partial(
                self._list_access_requests, kind="groups"
            ),
            "gitlab.request_group_access": partial(self._request_access, kind="groups"),
            "gitlab.approve_group_access_request": partial(
                self._approve_access_request, kind="groups"
            ),
            "gitlab.deny_group_access_request": partial(
                self._deny_access_request, kind="groups"
            ),
            "gitlab.get_group_notification_settings": partial(
                self._get_notification_settings, kind="groups"
            ),
            "gitlab.update_group_notification_settings": partial(
                self._update_notification_settings, kind="groups"
            ),
            "gitlab.list_group_audit_events": partial(
                self._list_audit_events, kind="groups"
            ),
            "gitlab.get_notification_settings": partial(
                self._get_notification_settings, kind="global"
            ),
            "gitlab.update_notification_settings": partial(
                self._update_notification_settings, kind="global"
            ),
            "gitlab.list_group_hooks": partial(self._list_hook, kind="groups"),
            "gitlab.get_group_hook": partial(self._get_hook, kind="groups"),
            "gitlab.create_group_hook": partial(self._create_hook, kind="groups"),
            "gitlab.update_group_hook": partial(self._update_hook, kind="groups"),
            "gitlab.delete_group_hook": partial(self._delete_hook, kind="groups"),
            "gitlab.test_group_hook": partial(self._test_hook, kind="groups"),
            "gitlab.share_group_with_group": self._share_group,
            "gitlab.unshare_group_with_group": self._unshare_group,
            "gitlab.transfer_group": self._transfer_group,
            "gitlab.restore_group": self._restore_group,
            "gitlab.restore_project": self._restore_project,
            "gitlab.list_group_shared_projects": self._list_group_shared_projects,
            # CI/CD delivery controls
            "gitlab.update_pipeline_metadata": self._update_pipeline_metadata,
            "gitlab.get_pipeline_test_report": self._get_test_report,
            "gitlab.take_pipeline_schedule_ownership": self._take_schedule_ownership,
            "gitlab.create_pipeline_schedule_variable": (
                self._create_schedule_variable
            ),
            "gitlab.update_pipeline_schedule_variable": (
                self._update_schedule_variable
            ),
            "gitlab.delete_pipeline_schedule_variable": (
                self._delete_schedule_variable
            ),
            "gitlab.get_job_artifact_file": self._get_job_artifact_file,
            "gitlab.keep_job_artifacts": self._keep_job_artifacts,
            "gitlab.delete_job_artifacts": self._delete_job_artifacts,
            "gitlab.delete_project_artifacts": self._delete_project_artifacts,
            "gitlab.list_protected_environments": self._list_protected_environments,
            "gitlab.get_protected_environment": self._get_protected_environment,
            "gitlab.protect_environment": self._protect_environment,
            "gitlab.update_protected_environment": self._update_protected_environment,
            "gitlab.unprotect_environment": self._unprotect_environment,
            "gitlab.list_freeze_periods": self._list_freeze_periods,
            "gitlab.get_freeze_period": self._get_freeze_period,
            "gitlab.create_freeze_period": self._create_freeze_period,
            "gitlab.update_freeze_period": self._update_freeze_period,
            "gitlab.delete_freeze_period": self._delete_freeze_period,
            "gitlab.list_resource_groups": self._list_resource_groups,
            "gitlab.get_resource_group": self._get_resource_group,
            "gitlab.list_resource_group_upcoming_jobs": self._list_upcoming_jobs,
            "gitlab.update_resource_group": self._update_resource_group,
            "gitlab.get_job_token_scope": self._get_job_token_scope,
            "gitlab.update_job_token_scope": self._update_job_token_scope,
            "gitlab.list_job_token_allowlist": partial(
                self._list_job_token_allowlist, kind="projects"
            ),
            "gitlab.add_job_token_allowlist_project": partial(
                self._add_job_token_allowlist, kind="projects"
            ),
            "gitlab.remove_job_token_allowlist_project": partial(
                self._remove_job_token_allowlist, kind="projects"
            ),
            "gitlab.list_job_token_group_allowlist": partial(
                self._list_job_token_allowlist, kind="groups"
            ),
            "gitlab.add_job_token_allowlist_group": partial(
                self._add_job_token_allowlist, kind="groups"
            ),
            "gitlab.remove_job_token_allowlist_group": partial(
                self._remove_job_token_allowlist, kind="groups"
            ),
            "gitlab.list_merge_trains": self._list_merge_trains,
            "gitlab.get_merge_request_merge_train": self._get_mr_merge_train,
            "gitlab.add_merge_request_to_merge_train": self._add_to_merge_train,
            "gitlab.list_feature_flags": self._list_feature_flags,
            "gitlab.get_feature_flag": self._get_feature_flag,
            "gitlab.create_feature_flag": self._create_feature_flag,
            "gitlab.update_feature_flag": self._update_feature_flag,
            "gitlab.delete_feature_flag": self._delete_feature_flag,
            "gitlab.list_feature_flag_user_lists": self._list_user_lists,
            "gitlab.get_feature_flag_user_list": self._get_user_list,
            "gitlab.create_feature_flag_user_list": self._create_user_list,
            "gitlab.update_feature_flag_user_list": self._update_user_list,
            "gitlab.delete_feature_flag_user_list": self._delete_user_list,
            "gitlab.list_status_checks": self._list_status_checks,
            "gitlab.create_status_check": self._create_status_check,
            "gitlab.update_status_check": self._update_status_check,
            "gitlab.delete_status_check": self._delete_status_check,
            "gitlab.list_merge_request_status_checks": self._list_mr_status_checks,
            "gitlab.retry_merge_request_status_check": self._retry_mr_status_check,
            # Container registry and packages
            "gitlab.list_registry_repositories": partial(
                self._list_registry_repositories, kind="projects"
            ),
            "gitlab.list_group_registry_repositories": partial(
                self._list_registry_repositories, kind="groups"
            ),
            "gitlab.get_registry_repository": self._get_registry_repository,
            "gitlab.delete_registry_repository": self._delete_registry_repository,
            "gitlab.list_registry_tags": self._list_registry_tags,
            "gitlab.get_registry_tag": self._get_registry_tag,
            "gitlab.delete_registry_tag": self._delete_registry_tag,
            "gitlab.delete_registry_tags_in_bulk": self._delete_registry_tags_bulk,
            "gitlab.list_packages": partial(self._list_packages, kind="projects"),
            "gitlab.list_group_packages": partial(self._list_packages, kind="groups"),
            "gitlab.get_package": self._get_package,
            "gitlab.delete_package": self._delete_package,
            "gitlab.list_package_files": self._list_package_files,
            "gitlab.delete_package_file": self._delete_package_file,
            "gitlab.list_package_pipelines": self._list_package_pipelines,
            # Mirrors, Pages, integrations, templates, metrics, and user extras
            "gitlab.get_project_fetch_statistics": self._get_fetch_statistics,
            "gitlab.list_remote_mirrors": self._list_remote_mirrors,
            "gitlab.get_remote_mirror": self._get_remote_mirror,
            "gitlab.create_remote_mirror": self._create_remote_mirror,
            "gitlab.update_remote_mirror": self._update_remote_mirror,
            "gitlab.delete_remote_mirror": self._delete_remote_mirror,
            "gitlab.sync_remote_mirror": self._sync_remote_mirror,
            "gitlab.get_pull_mirror": self._get_pull_mirror,
            "gitlab.configure_pull_mirror": self._configure_pull_mirror,
            "gitlab.start_pull_mirror": self._start_pull_mirror,
            "gitlab.get_pages_settings": self._get_pages_settings,
            "gitlab.unpublish_pages": self._unpublish_pages,
            "gitlab.list_pages_domains": self._list_pages_domains,
            "gitlab.list_my_pages_domains": self._list_my_pages_domains,
            "gitlab.get_pages_domain": self._get_pages_domain,
            "gitlab.create_pages_domain": self._create_pages_domain,
            "gitlab.update_pages_domain": self._update_pages_domain,
            "gitlab.verify_pages_domain": self._verify_pages_domain,
            "gitlab.delete_pages_domain": self._delete_pages_domain,
            "gitlab.list_integrations": self._list_integrations,
            "gitlab.get_integration": self._get_integration,
            "gitlab.disable_integration": self._disable_integration,
            "gitlab.get_error_tracking_settings": self._get_error_tracking,
            "gitlab.update_error_tracking_settings": self._update_error_tracking,
            "gitlab.list_project_templates": self._list_project_templates,
            "gitlab.get_project_template": self._get_project_template,
            "gitlab.get_project_dora_metrics": partial(
                self._get_dora_metrics, kind="projects"
            ),
            "gitlab.get_group_dora_metrics": partial(
                self._get_dora_metrics, kind="groups"
            ),
            "gitlab.list_project_dependencies": self._list_dependencies,
            "gitlab.list_my_emails": self._list_my_emails,
            "gitlab.list_my_gpg_keys": self._list_my_gpg_keys,
            "gitlab.follow_user": partial(self._set_follow, action="follow"),
            "gitlab.unfollow_user": partial(self._set_follow, action="unfollow"),
            "gitlab.list_user_followers": partial(
                self._list_follows, relation="followers"
            ),
            "gitlab.list_user_following": partial(
                self._list_follows, relation="following"
            ),
            "gitlab.check_namespace_exists": self._check_namespace_exists,
            # Runner management, deployment approvals, secure files, agents
            "gitlab.update_runner": self._update_runner,
            "gitlab.delete_runner": self._delete_runner,
            "gitlab.list_runner_jobs": self._list_runner_jobs,
            "gitlab.list_runner_managers": self._list_runner_managers,
            "gitlab.list_group_runners": self._list_group_runners,
            "gitlab.enable_project_runner": self._enable_project_runner,
            "gitlab.disable_project_runner": self._disable_project_runner,
            "gitlab.delete_deployment": self._delete_deployment,
            "gitlab.approve_deployment": partial(
                self._decide_deployment, status="approved"
            ),
            "gitlab.reject_deployment": partial(
                self._decide_deployment, status="rejected"
            ),
            "gitlab.list_deployment_merge_requests": self._list_deployment_mrs,
            "gitlab.stop_stale_environments": self._stop_stale_environments,
            "gitlab.delete_stopped_environments": self._delete_stopped_environments,
            "gitlab.get_deploy_key": self._get_deploy_key,
            "gitlab.update_deploy_key": self._update_deploy_key,
            "gitlab.list_user_deploy_keys": self._list_user_deploy_keys,
            "gitlab.list_secure_files": self._list_secure_files,
            "gitlab.get_secure_file": self._get_secure_file,
            "gitlab.delete_secure_file": self._delete_secure_file,
            "gitlab.list_cluster_agents": self._list_cluster_agents,
            "gitlab.get_cluster_agent": self._get_cluster_agent,
            "gitlab.register_cluster_agent": self._register_cluster_agent,
            "gitlab.delete_cluster_agent": self._delete_cluster_agent,
            "gitlab.list_cluster_agent_tokens": self._list_cluster_agent_tokens,
            "gitlab.revoke_cluster_agent_token": self._revoke_cluster_agent_token,
            # Draft note edits, comment reactions, and promotions
            "gitlab.get_merge_request_draft_note": self._get_draft_note,
            "gitlab.update_merge_request_draft_note": self._update_draft_note,
            "gitlab.publish_merge_request_draft_note": self._publish_draft_note,
            "gitlab.list_note_award_emoji": self._list_note_award_emoji,
            "gitlab.create_note_award_emoji": self._create_note_award_emoji,
            "gitlab.delete_note_award_emoji": self._delete_note_award_emoji,
            "gitlab.list_project_snippet_discussions": self._list_snippet_discussions,
            "gitlab.create_project_snippet_discussion": self._create_snippet_discussion,
            "gitlab.reorder_issue": self._reorder_issue,
            "gitlab.promote_project_label": self._promote_label,
            "gitlab.promote_project_milestone": self._promote_milestone,
            "gitlab.collect_release_evidence": self._collect_release_evidence,
            # Group integrations and typed integration setup
            "gitlab.list_group_integrations": self._list_group_integrations,
            "gitlab.get_group_integration": self._get_group_integration,
            "gitlab.disable_group_integration": self._disable_group_integration,
            **self._integration_setup_handlers(),
            # Group protections, package rules, tokens, seats, and lookups
            "gitlab.list_group_protected_branches": self._list_group_protected_branches,
            "gitlab.get_group_protected_branch": self._get_group_protected_branch,
            "gitlab.protect_group_branch": self._protect_group_branch,
            "gitlab.update_group_protected_branch": self._update_group_protected_branch,
            "gitlab.unprotect_group_branch": self._unprotect_group_branch,
            "gitlab.list_group_protected_environments": self._list_group_protected_envs,
            "gitlab.get_group_protected_environment": self._get_group_protected_env,
            "gitlab.protect_group_environment": self._protect_group_env,
            "gitlab.update_group_protected_environment": self._update_group_protected_env,
            "gitlab.unprotect_group_environment": self._unprotect_group_env,
            "gitlab.list_package_protection_rules": partial(
                self._list_protection_rules, kind="packages"
            ),
            "gitlab.create_package_protection_rule": partial(
                self._create_protection_rule, kind="packages"
            ),
            "gitlab.update_package_protection_rule": partial(
                self._update_protection_rule, kind="packages"
            ),
            "gitlab.delete_package_protection_rule": partial(
                self._delete_protection_rule, kind="packages"
            ),
            "gitlab.list_container_protection_rules": partial(
                self._list_protection_rules, kind="containers"
            ),
            "gitlab.create_container_protection_rule": partial(
                self._create_protection_rule, kind="containers"
            ),
            "gitlab.update_container_protection_rule": partial(
                self._update_protection_rule, kind="containers"
            ),
            "gitlab.delete_container_protection_rule": partial(
                self._delete_protection_rule, kind="containers"
            ),
            "gitlab.get_current_token": self._get_current_token,
            "gitlab.list_personal_access_tokens": self._list_personal_tokens,
            "gitlab.get_personal_access_token": self._get_personal_token,
            "gitlab.revoke_personal_access_token": self._revoke_personal_token,
            "gitlab.get_project_access_token": partial(
                self._get_access_token, kind="projects"
            ),
            "gitlab.get_group_access_token": partial(
                self._get_access_token, kind="groups"
            ),
            "gitlab.list_member_roles": self._list_member_roles,
            "gitlab.create_member_role": self._create_member_role,
            "gitlab.delete_member_role": self._delete_member_role,
            "gitlab.list_billable_members": self._list_billable_members,
            "gitlab.list_billable_member_memberships": self._list_billable_memberships,
            "gitlab.remove_billable_member": self._remove_billable_member,
            "gitlab.list_pending_members": self._list_pending_members,
            "gitlab.approve_pending_member": self._approve_pending_member,
            "gitlab.approve_all_pending_members": self._approve_all_pending_members,
            "gitlab.get_project_member": partial(self._get_member, kind="projects"),
            "gitlab.get_group_member": partial(self._get_member, kind="groups"),
            "gitlab.list_project_users": self._list_project_users,
            "gitlab.list_project_groups": self._list_project_groups,
            "gitlab.list_project_transfer_locations": self._list_transfer_locations,
            "gitlab.list_descendant_groups": self._list_descendant_groups,
            "gitlab.purge_dependency_proxy_cache": self._purge_dependency_proxy,
            # Changelogs, submodules, housekeeping, export/import, account keys
            "gitlab.get_changelog": self._get_changelog,
            "gitlab.generate_changelog": self._generate_changelog,
            "gitlab.update_submodule": self._update_submodule,
            "gitlab.start_housekeeping": self._start_housekeeping,
            "gitlab.schedule_project_export": self._schedule_project_export,
            "gitlab.get_project_export_status": self._get_project_export_status,
            "gitlab.get_project_import_status": self._get_project_import_status,
            "gitlab.import_project_from_url": self._import_project_from_url,
            "gitlab.schedule_group_export": self._schedule_group_export,
            "gitlab.get_my_counts": self._get_my_counts,
            "gitlab.get_my_preferences": self._get_my_preferences,
            "gitlab.update_my_preferences": self._update_my_preferences,
            "gitlab.add_my_ssh_key": self._add_my_ssh_key,
            "gitlab.delete_my_ssh_key": partial(self._delete_my_item, kind="keys"),
            "gitlab.add_my_gpg_key": self._add_my_gpg_key,
            "gitlab.delete_my_gpg_key": partial(self._delete_my_item, kind="gpg_keys"),
            "gitlab.add_my_email": self._add_my_email,
            "gitlab.delete_my_email": partial(self._delete_my_item, kind="emails"),
            "gitlab.list_user_ssh_keys": self._list_user_ssh_keys,
            "gitlab.list_user_gpg_keys": self._list_user_gpg_keys,
            # Epic boards and GraphQL-only areas
            "gitlab.list_epic_boards": self._list_epic_boards,
            "gitlab.get_epic_board": self._get_epic_board,
            "gitlab.list_epic_board_lists": self._list_epic_board_lists,
            "gitlab.list_work_item_types": self._list_work_item_types,
            "gitlab.list_work_items": self._list_work_items,
            "gitlab.get_work_item": self._get_work_item,
            "gitlab.create_work_item": self._create_work_item,
            "gitlab.update_work_item": self._update_work_item,
            "gitlab.delete_work_item": self._delete_work_item,
            "gitlab.list_work_item_notes": self._list_work_item_notes,
            "gitlab.create_work_item_note": self._create_work_item_note,
            "gitlab.list_incident_timeline_events": self._list_timeline_events,
            "gitlab.create_incident_timeline_event": self._create_timeline_event,
            "gitlab.delete_incident_timeline_event": self._delete_timeline_event,
            "gitlab.list_vulnerabilities": self._list_vulnerabilities,
            "gitlab.get_vulnerability": self._get_vulnerability,
            "gitlab.set_vulnerability_state": self._set_vulnerability_state,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # --- HTTP ---------------------------------------------------------------

    def _request(
        self, method: str, path: str, credentials: dict, **kwargs
    ) -> dict | list:
        if not credentials.get("access_token"):
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        base = credentials.get("base_url") or self.base_url
        url = f"{base.rstrip('/')}{API_PREFIX}{path}"
        headers = {
            "Authorization": f"Bearer {credentials['access_token']}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, url, headers=headers, **kwargs)

        if not resp.content or resp.status_code == 204:
            return {}
        return resp.json()

    def _request_text(self, method: str, path: str, credentials: dict, **kwargs) -> str:
        if not credentials.get("access_token"):
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        base = credentials.get("base_url") or self.base_url
        url = f"{base.rstrip('/')}{API_PREFIX}{path}"
        headers = {
            "Authorization": f"Bearer {credentials['access_token']}",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, url, headers=headers, **kwargs)
        if not resp.content or resp.status_code == 204:
            return ""
        return resp.text

    # --- Projects -----------------------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("membership") is not None:
            query["membership"] = "true" if params["membership"] else "false"
        if params.get("owned") is not None:
            query["owned"] = "true" if params["owned"] else "false"
        if params.get("search"):
            query["search"] = params["search"]
        if params.get("visibility"):
            query["visibility"] = params["visibility"]
        if params.get("order_by"):
            query["order_by"] = params["order_by"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request("GET", "/projects", credentials, params=query)
        return {"projects": [_project_summary(p) for p in (data or [])]}

    def _get_project(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}", credentials)
        return {"project": _project_summary(data)}

    def _list_branches(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {}
        if params.get("search"):
            query["search"] = params["search"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/branches",
            credentials,
            params=query,
        )
        return {
            "branches": [
                {
                    "name": b.get("name"),
                    "merged": b.get("merged"),
                    "protected": b.get("protected"),
                    "default": b.get("default"),
                    "commit_sha": (b.get("commit") or {}).get("id"),
                }
                for b in (data or [])
            ]
        }

    def _get_file_contents(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        file_path = params.get("file_path") or params.get("path")
        ref = params.get("ref")
        if not file_path:
            raise ExecutionError(BAD_REQUEST, "file_path is required")
        if not ref:
            raise ExecutionError(BAD_REQUEST, "ref is required")
        encoded = _seg(file_path, "file_path")
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/files/{encoded}",
            credentials,
            params={"ref": ref},
        )
        return {
            "file_name": data.get("file_name"),
            "file_path": data.get("file_path"),
            "size": data.get("size"),
            "encoding": data.get("encoding"),
            "content": data.get("content"),
            "content_sha256": data.get("content_sha256"),
            "ref": data.get("ref"),
            "blob_id": data.get("blob_id"),
            "commit_id": data.get("commit_id"),
            "last_commit_id": data.get("last_commit_id"),
        }

    # --- Merge requests -----------------------------------------------------

    def _list_merge_requests(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {}
        if params.get("state"):
            query["state"] = params["state"]
        if params.get("scope"):
            query["scope"] = params["scope"]
        if params.get("target_branch"):
            query["target_branch"] = params["target_branch"]
        if params.get("source_branch"):
            query["source_branch"] = params["source_branch"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET", f"/projects/{pid}/merge_requests", credentials, params=query
        )
        return {"merge_requests": [_mr_summary(m) for m in (data or [])]}

    def _get_merge_request(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _seg(params.get("iid"), "iid")
        if not iid:
            raise ExecutionError(BAD_REQUEST, "iid is required")
        data = self._request(
            "GET", f"/projects/{pid}/merge_requests/{iid}", credentials
        )
        return {"merge_request": _mr_summary(data, include_body=True)}

    def _create_mr_note(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _seg(params.get("iid"), "iid")
        body = params.get("body")
        if not iid:
            raise ExecutionError(BAD_REQUEST, "iid is required")
        if not body:
            raise ExecutionError(BAD_REQUEST, "body is required")
        data = self._request(
            "POST",
            f"/projects/{pid}/merge_requests/{iid}/notes",
            credentials,
            json={"body": body},
        )
        return {"note": _note_summary(data)}

    # --- Issues -------------------------------------------------------------

    def _list_issues(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {}
        if params.get("state"):
            query["state"] = params["state"]
        if params.get("labels"):
            labels = params["labels"]
            if isinstance(labels, list):
                labels = ",".join(labels)
            query["labels"] = labels
        if params.get("assignee_username"):
            query["assignee_username"] = params["assignee_username"]
        if params.get("search"):
            query["search"] = params["search"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET", f"/projects/{pid}/issues", credentials, params=query
        )
        return {"issues": [_issue_summary(i) for i in (data or [])]}

    def _get_issue(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _seg(params.get("iid"), "iid")
        if not iid:
            raise ExecutionError(BAD_REQUEST, "iid is required")
        data = self._request("GET", f"/projects/{pid}/issues/{iid}", credentials)
        return {"issue": _issue_summary(data, include_body=True)}

    def _create_issue(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        title = params.get("title")
        if not title:
            raise ExecutionError(BAD_REQUEST, "title is required")
        body: dict = {"title": title}
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("labels"):
            labels = params["labels"]
            if isinstance(labels, list):
                labels = ",".join(labels)
            body["labels"] = labels
        if params.get("assignee_ids"):
            body["assignee_ids"] = params["assignee_ids"]
        data = self._request("POST", f"/projects/{pid}/issues", credentials, json=body)
        return {"issue": _issue_summary(data, include_body=True)}

    def _create_issue_note(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _seg(params.get("iid"), "iid")
        body = params.get("body")
        if not iid:
            raise ExecutionError(BAD_REQUEST, "iid is required")
        if not body:
            raise ExecutionError(BAD_REQUEST, "body is required")
        data = self._request(
            "POST",
            f"/projects/{pid}/issues/{iid}/notes",
            credentials,
            json={"body": body},
        )
        return {"note": _note_summary(data)}

    # --- Files (write) ------------------------------------------------------

    def _create_or_update_file(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        file_path = params.get("file_path")
        branch = params.get("branch")
        content = params.get("content")
        commit_message = params.get("commit_message")
        if not file_path:
            raise ExecutionError(BAD_REQUEST, "file_path is required")
        if not branch:
            raise ExecutionError(BAD_REQUEST, "branch is required")
        if content is None:
            raise ExecutionError(BAD_REQUEST, "content is required")
        if not commit_message:
            raise ExecutionError(BAD_REQUEST, "commit_message is required")

        encoded = _seg(file_path, "file_path")
        body: dict = {
            "branch": branch,
            "content": content,
            "commit_message": commit_message,
        }
        for key in ("encoding", "author_email", "author_name", "start_branch"):
            if params.get(key):
                body[key] = params[key]

        # GitLab uses POST for create, PUT for update. We try POST first; if
        # the file already exists GitLab returns 400 with a specific message —
        # callers can fall back to PUT semantics by passing the same args
        # again. Simpler: always use PUT, which upserts when start_branch is
        # not set and creates-or-updates per the Files API contract.
        data = self._request(
            "PUT",
            f"/projects/{pid}/repository/files/{encoded}",
            credentials,
            json=body,
        )
        return {
            "file_path": data.get("file_path"),
            "branch": data.get("branch"),
        }

    def _delete_file(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        file_path = params.get("file_path")
        branch = params.get("branch")
        commit_message = params.get("commit_message")
        if not file_path:
            raise ExecutionError(BAD_REQUEST, "file_path is required")
        if not branch:
            raise ExecutionError(BAD_REQUEST, "branch is required")
        if not commit_message:
            raise ExecutionError(BAD_REQUEST, "commit_message is required")

        encoded = _seg(file_path, "file_path")
        body: dict = {"branch": branch, "commit_message": commit_message}
        if params.get("start_branch"):
            body["start_branch"] = params["start_branch"]

        self._request(
            "DELETE",
            f"/projects/{pid}/repository/files/{encoded}",
            credentials,
            json=body,
        )
        return {"deleted": True, "file_path": file_path, "branch": branch}

    # --- Merge request actions ---------------------------------------------

    def _get_merge_request_changes(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _seg(params.get("iid"), "iid")
        if not iid:
            raise ExecutionError(BAD_REQUEST, "iid is required")
        query = {}
        if params.get("access_raw_diffs") is not None:
            query["access_raw_diffs"] = (
                "true" if params["access_raw_diffs"] else "false"
            )
        data = self._request(
            "GET",
            f"/projects/{pid}/merge_requests/{iid}/changes",
            credentials,
            params=query,
        )
        return {
            "merge_request": {
                "iid": data.get("iid"),
                "title": data.get("title"),
                "state": data.get("state"),
                "source_branch": data.get("source_branch"),
                "target_branch": data.get("target_branch"),
                "changes": data.get("changes", []),
                "changes_count": data.get("changes_count"),
                "web_url": data.get("web_url"),
            }
        }

    def _merge_merge_request(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _seg(params.get("iid"), "iid")
        if not iid:
            raise ExecutionError(BAD_REQUEST, "iid is required")
        body: dict = {}
        if params.get("merge_commit_message"):
            body["merge_commit_message"] = params["merge_commit_message"]
        if "squash" in params:
            body["squash"] = bool(params["squash"])
        if "should_remove_source_branch" in params:
            body["should_remove_source_branch"] = bool(
                params["should_remove_source_branch"]
            )
        if params.get("sha"):
            body["sha"] = params["sha"]
        data = self._request(
            "PUT",
            f"/projects/{pid}/merge_requests/{iid}/merge",
            credentials,
            json=body,
        )
        return {"merge_request": _mr_summary(data, include_body=True)}

    def _approve_merge_request(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _seg(params.get("iid"), "iid")
        if not iid:
            raise ExecutionError(BAD_REQUEST, "iid is required")
        body: dict = {}
        if params.get("sha"):
            body["sha"] = params["sha"]
        data = self._request(
            "POST",
            f"/projects/{pid}/merge_requests/{iid}/approve",
            credentials,
            json=body,
        )
        return {
            "approval": {
                "iid": data.get("iid") or iid,
                "approved": data.get("approved", True),
                "approved_by": [
                    (a.get("user") or {}).get("username")
                    for a in (data.get("approved_by") or [])
                ],
            }
        }

    def _unapprove_merge_request(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _seg(params.get("iid"), "iid")
        if not iid:
            raise ExecutionError(BAD_REQUEST, "iid is required")
        self._request(
            "POST",
            f"/projects/{pid}/merge_requests/{iid}/unapprove",
            credentials,
        )
        return {"unapproved": True, "iid": iid}

    # --- User ---------------------------------------------------------------

    def _get_current_user(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user", credentials)
        return {
            "user": {
                "id": data.get("id"),
                "username": data.get("username"),
                "name": data.get("name"),
                "email": data.get("email"),
                "state": data.get("state"),
                "web_url": data.get("web_url"),
            }
        }

    # --- Commits ------------------------------------------------------------

    def _list_commits(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {}
        for key in ("ref_name", "since", "until", "path", "author"):
            if params.get(key):
                query[key] = params[key]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET", f"/projects/{pid}/repository/commits", credentials, params=query
        )
        return {"commits": [_commit_summary(c) for c in (data or [])]}

    def _get_commit(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        if not sha:
            raise ExecutionError(BAD_REQUEST, "sha is required")
        query = {}
        if params.get("stats") is not None:
            query["stats"] = "true" if params["stats"] else "false"
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/commits/{sha}",
            credentials,
            params=query,
        )
        return {"commit": _commit_summary(data, include_stats=True)}

    # --- Tags ---------------------------------------------------------------

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {}
        if params.get("search"):
            query["search"] = params["search"]
        if params.get("order_by"):
            query["order_by"] = params["order_by"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET", f"/projects/{pid}/repository/tags", credentials, params=query
        )
        return {
            "tags": [
                {
                    "name": t.get("name"),
                    "message": t.get("message"),
                    "target": t.get("target"),
                    "commit_sha": (t.get("commit") or {}).get("id"),
                    "protected": t.get("protected"),
                }
                for t in (data or [])
            ]
        }

    # --- Pipelines ----------------------------------------------------------

    def _list_pipelines(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {}
        for key in ("ref", "status", "scope", "source", "sha"):
            if params.get(key):
                query[key] = params[key]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET", f"/projects/{pid}/pipelines", credentials, params=query
        )
        return {"pipelines": [_pipeline_summary(p) for p in (data or [])]}

    def _get_pipeline(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _seg(params.get("pipeline_id"), "pipeline_id")
        if not pipeline_id:
            raise ExecutionError(BAD_REQUEST, "pipeline_id is required")
        data = self._request(
            "GET", f"/projects/{pid}/pipelines/{pipeline_id}", credentials
        )
        return {"pipeline": _pipeline_summary(data, include_detail=True)}

    def _create_pipeline(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        ref = params.get("ref")
        if not ref:
            raise ExecutionError(BAD_REQUEST, "ref is required")
        body: dict = {"ref": ref}
        if params.get("variables"):
            body["variables"] = params["variables"]
        data = self._request(
            "POST", f"/projects/{pid}/pipeline", credentials, json=body
        )
        return {"pipeline": _pipeline_summary(data, include_detail=True)}

    def _cancel_pipeline(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _seg(params.get("pipeline_id"), "pipeline_id")
        if not pipeline_id:
            raise ExecutionError(BAD_REQUEST, "pipeline_id is required")
        data = self._request(
            "POST", f"/projects/{pid}/pipelines/{pipeline_id}/cancel", credentials
        )
        return {"pipeline": _pipeline_summary(data, include_detail=True)}

    def _retry_pipeline(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _seg(params.get("pipeline_id"), "pipeline_id")
        if not pipeline_id:
            raise ExecutionError(BAD_REQUEST, "pipeline_id is required")
        data = self._request(
            "POST", f"/projects/{pid}/pipelines/{pipeline_id}/retry", credentials
        )
        return {"pipeline": _pipeline_summary(data, include_detail=True)}

    # --- Jobs ---------------------------------------------------------------

    def _list_pipeline_jobs(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _seg(params.get("pipeline_id"), "pipeline_id")
        if not pipeline_id:
            raise ExecutionError(BAD_REQUEST, "pipeline_id is required")
        query = {}
        if params.get("scope"):
            query["scope[]"] = params["scope"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET",
            f"/projects/{pid}/pipelines/{pipeline_id}/jobs",
            credentials,
            params=query,
        )
        return {"jobs": [_job_summary(j) for j in (data or [])]}

    def _get_job(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _seg(params.get("job_id"), "job_id")
        if not job_id:
            raise ExecutionError(BAD_REQUEST, "job_id is required")
        data = self._request("GET", f"/projects/{pid}/jobs/{job_id}", credentials)
        return {"job": _job_summary(data, include_detail=True)}

    def _get_job_trace(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _seg(params.get("job_id"), "job_id")
        if not job_id:
            raise ExecutionError(BAD_REQUEST, "job_id is required")
        text = self._request_text(
            "GET", f"/projects/{pid}/jobs/{job_id}/trace", credentials
        )
        return {"trace": text, "job_id": job_id}

    def _retry_job(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _seg(params.get("job_id"), "job_id")
        if not job_id:
            raise ExecutionError(BAD_REQUEST, "job_id is required")
        data = self._request(
            "POST", f"/projects/{pid}/jobs/{job_id}/retry", credentials
        )
        return {"job": _job_summary(data, include_detail=True)}

    def _play_job(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _seg(params.get("job_id"), "job_id")
        if not job_id:
            raise ExecutionError(BAD_REQUEST, "job_id is required")
        body: dict = {}
        if params.get("job_variables_attributes"):
            body["job_variables_attributes"] = params["job_variables_attributes"]
        data = self._request(
            "POST", f"/projects/{pid}/jobs/{job_id}/play", credentials, json=body
        )
        return {"job": _job_summary(data, include_detail=True)}

    def _cancel_job(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _seg(params.get("job_id"), "job_id")
        if not job_id:
            raise ExecutionError(BAD_REQUEST, "job_id is required")
        data = self._request(
            "POST", f"/projects/{pid}/jobs/{job_id}/cancel", credentials
        )
        return {"job": _job_summary(data, include_detail=True)}

    # --- Releases -----------------------------------------------------------

    def _list_releases(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {}
        if params.get("order_by"):
            query["order_by"] = params["order_by"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET", f"/projects/{pid}/releases", credentials, params=query
        )
        return {"releases": [_release_summary(r) for r in (data or [])]}

    def _get_release(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        tag_name = params.get("tag_name")
        if not tag_name:
            raise ExecutionError(BAD_REQUEST, "tag_name is required")
        encoded_tag = _seg(tag_name, "tag_name")
        data = self._request(
            "GET", f"/projects/{pid}/releases/{encoded_tag}", credentials
        )
        return {"release": _release_summary(data, include_body=True)}

    def _create_release(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        tag_name = params.get("tag_name")
        if not tag_name:
            raise ExecutionError(BAD_REQUEST, "tag_name is required")
        body: dict = {"tag_name": tag_name}
        for key in (
            "name",
            "description",
            "ref",
            "milestones",
            "released_at",
            "assets",
        ):
            if params.get(key) is not None:
                body[key] = params[key]
        data = self._request(
            "POST", f"/projects/{pid}/releases", credentials, json=body
        )
        return {"release": _release_summary(data, include_body=True)}

    # --- Search -------------------------------------------------------------

    def _search_global(self, params: dict, credentials: dict) -> dict:
        scope = params.get("scope")
        search = params.get("search")
        if not scope:
            raise ExecutionError(BAD_REQUEST, "scope is required")
        if not search:
            raise ExecutionError(BAD_REQUEST, "search is required")
        query = {"scope": scope, "search": search}
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request("GET", "/search", credentials, params=query)
        return {"scope": scope, "results": data or []}

    def _search_project(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        scope = params.get("scope")
        search = params.get("search")
        if not scope:
            raise ExecutionError(BAD_REQUEST, "scope is required")
        if not search:
            raise ExecutionError(BAD_REQUEST, "search is required")
        query = {"scope": scope, "search": search}
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request(
            "GET", f"/projects/{pid}/search", credentials, params=query
        )
        return {"scope": scope, "results": data or []}

    # --- Snippets -----------------------------------------------------------

    def _list_snippets(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            query["page"] = int(params["page"])
        data = self._request("GET", "/snippets", credentials, params=query)
        return {"snippets": [_snippet_summary(s) for s in (data or [])]}

    def _get_snippet(self, params: dict, credentials: dict) -> dict:
        snippet_id = _seg(params.get("snippet_id"), "snippet_id")
        if not snippet_id:
            raise ExecutionError(BAD_REQUEST, "snippet_id is required")
        data = self._request("GET", f"/snippets/{snippet_id}", credentials)
        return {"snippet": _snippet_summary(data, include_body=True)}

    def _create_snippet(self, params: dict, credentials: dict) -> dict:
        title = params.get("title")
        files = params.get("files")
        if not title:
            raise ExecutionError(BAD_REQUEST, "title is required")
        if not files:
            raise ExecutionError(BAD_REQUEST, "files is required")
        body: dict = {"title": title, "files": files}
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("visibility"):
            body["visibility"] = params["visibility"]
        data = self._request("POST", "/snippets", credentials, json=body)
        return {"snippet": _snippet_summary(data, include_body=True)}

    def _delete_snippet(self, params: dict, credentials: dict) -> dict:
        snippet_id = _seg(params.get("snippet_id"), "snippet_id")
        if not snippet_id:
            raise ExecutionError(BAD_REQUEST, "snippet_id is required")
        self._request("DELETE", f"/snippets/{snippet_id}", credentials)
        return {"deleted": True, "snippet_id": snippet_id}

    # --- Branches -----------------------------------------------------------

    def _get_branch(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        branch = _seg(params.get("branch"), "branch")
        data = self._request(
            "GET", f"/projects/{pid}/repository/branches/{branch}", credentials
        )
        return {"branch": _branch_summary(data)}

    def _create_branch(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"branch": _req(params, "branch"), "ref": _req(params, "ref")}
        data = self._request(
            "POST", f"/projects/{pid}/repository/branches", credentials, json=body
        )
        return {"branch": _branch_summary(data)}

    def _delete_branch(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        branch = _seg(params.get("branch"), "branch")
        self._request(
            "DELETE", f"/projects/{pid}/repository/branches/{branch}", credentials
        )
        return {"deleted": True, "branch": params["branch"]}

    def _delete_merged_branches(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "DELETE", f"/projects/{pid}/repository/merged_branches", credentials
        )
        return {"accepted": True, "message": (data or {}).get("message")}

    def _list_protected_branches(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, ["search"])
        data = self._request(
            "GET", f"/projects/{pid}/protected_branches", credentials, params=query
        )
        return {"protected_branches": [_protected_branch(b) for b in (data or [])]}

    def _get_protected_branch(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("name"), "name")
        data = self._request(
            "GET", f"/projects/{pid}/protected_branches/{name}", credentials
        )
        return {"protected_branch": _protected_branch(data)}

    def _protect_branch(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"name": _req(params, "name")}
        body.update(
            _body(
                params,
                [
                    "push_access_level",
                    "merge_access_level",
                    "unprotect_access_level",
                    "allow_force_push",
                    "code_owner_approval_required",
                ],
            )
        )
        data = self._request(
            "POST", f"/projects/{pid}/protected_branches", credentials, json=body
        )
        return {"protected_branch": _protected_branch(data)}

    def _update_protected_branch(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("name"), "name")
        body = _body(params, ["allow_force_push", "code_owner_approval_required"])
        data = self._request(
            "PATCH",
            f"/projects/{pid}/protected_branches/{name}",
            credentials,
            json=body,
        )
        return {"protected_branch": _protected_branch(data)}

    def _unprotect_branch(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("name"), "name")
        self._request(
            "DELETE", f"/projects/{pid}/protected_branches/{name}", credentials
        )
        return {"unprotected": True, "name": params["name"]}

    # --- Tags (write) and protected tags -----------------------------------

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        tag = _seg(params.get("tag_name"), "tag_name")
        data = self._request(
            "GET", f"/projects/{pid}/repository/tags/{tag}", credentials
        )
        return {"tag": _tag_summary(data)}

    def _create_tag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"tag_name": _req(params, "tag_name"), "ref": _req(params, "ref")}
        body.update(_body(params, ["message"]))
        data = self._request(
            "POST", f"/projects/{pid}/repository/tags", credentials, json=body
        )
        return {"tag": _tag_summary(data)}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        tag = _seg(params.get("tag_name"), "tag_name")
        self._request("DELETE", f"/projects/{pid}/repository/tags/{tag}", credentials)
        return {"deleted": True, "tag_name": params["tag_name"]}

    def _list_protected_tags(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/protected_tags",
            credentials,
            params=_query(params, []),
        )
        return {"protected_tags": [_protected_tag(t) for t in (data or [])]}

    def _get_protected_tag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("name"), "name")
        data = self._request(
            "GET", f"/projects/{pid}/protected_tags/{name}", credentials
        )
        return {"protected_tag": _protected_tag(data)}

    def _protect_tag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"name": _req(params, "name")}
        body.update(_body(params, ["create_access_level"]))
        data = self._request(
            "POST", f"/projects/{pid}/protected_tags", credentials, json=body
        )
        return {"protected_tag": _protected_tag(data)}

    def _unprotect_tag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("name"), "name")
        self._request("DELETE", f"/projects/{pid}/protected_tags/{name}", credentials)
        return {"unprotected": True, "name": params["name"]}

    # --- Repository ---------------------------------------------------------

    def _list_repository_tree(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, ["path", "ref", "recursive"])
        data = self._request(
            "GET", f"/projects/{pid}/repository/tree", credentials, params=query
        )
        return {
            "entries": [
                {
                    "id": e.get("id"),
                    "name": e.get("name"),
                    "type": e.get("type"),
                    "path": e.get("path"),
                    "mode": e.get("mode"),
                }
                for e in (data or [])
            ]
        }

    def _compare_refs(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {"from": _req(params, "from"), "to": _req(params, "to")}
        query.update(_query(params, ["straight", "from_project_id"], paged=False))
        data = self._request(
            "GET", f"/projects/{pid}/repository/compare", credentials, params=query
        )
        return {
            "commit": _commit_summary(data["commit"]) if data.get("commit") else None,
            "commits": [_commit_summary(c) for c in (data.get("commits") or [])],
            "diffs": [_diff_summary(d) for d in (data.get("diffs") or [])],
            "compare_timeout": data.get("compare_timeout"),
            "compare_same_ref": data.get("compare_same_ref"),
            "web_url": data.get("web_url"),
        }

    def _list_contributors(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, ["order_by", "sort", "ref"])
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/contributors",
            credentials,
            params=query,
        )
        return {
            "contributors": [
                {
                    "name": c.get("name"),
                    "email": c.get("email"),
                    "commits": c.get("commits"),
                    "additions": c.get("additions"),
                    "deletions": c.get("deletions"),
                }
                for c in (data or [])
            ]
        }

    def _get_merge_base(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        refs = _req(params, "refs")
        if not isinstance(refs, list) or len(refs) < 2:
            raise ExecutionError(BAD_REQUEST, "refs must list at least two refs")
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/merge_base",
            credentials,
            params={"refs[]": refs},
        )
        return {"commit": _commit_summary(data)}

    def _get_raw_file(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        path = _seg(params.get("file_path"), "file_path")
        query = _query(params, ["ref", "lfs"], paged=False)
        text = self._request_text(
            "GET",
            f"/projects/{pid}/repository/files/{path}/raw",
            credentials,
            params=query,
        )
        return {"file_path": params["file_path"], "content": text}

    def _get_file_blame(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        path = _seg(params.get("file_path"), "file_path")
        query = {"ref": _req(params, "ref")}
        if params.get("range_start") is not None:
            query["range[start]"] = int(params["range_start"])
        if params.get("range_end") is not None:
            query["range[end]"] = int(params["range_end"])
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/files/{path}/blame",
            credentials,
            params=query,
        )
        return {
            "ranges": [
                {
                    "commit": _commit_summary(r.get("commit") or {}),
                    "lines": r.get("lines", []),
                }
                for r in (data or [])
            ]
        }

    def _get_blob(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        data = self._request(
            "GET", f"/projects/{pid}/repository/blobs/{sha}", credentials
        )
        return {
            "sha": data.get("sha"),
            "size": data.get("size"),
            "encoding": data.get("encoding"),
            "content": data.get("content"),
        }

    # --- Commits (write and detail) ----------------------------------------

    def _create_commit(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        actions = _req(params, "actions")
        if not isinstance(actions, list):
            raise ExecutionError(BAD_REQUEST, "actions must be a list")
        body = {
            "branch": _req(params, "branch"),
            "commit_message": _req(params, "commit_message"),
            "actions": actions,
        }
        body.update(
            _body(
                params,
                ["start_branch", "start_sha", "author_email", "author_name", "force"],
            )
        )
        data = self._request(
            "POST", f"/projects/{pid}/repository/commits", credentials, json=body
        )
        return {"commit": _commit_summary(data, include_stats=True)}

    def _cherry_pick_commit(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        body = {"branch": _req(params, "branch")}
        body.update(_body(params, ["dry_run", "message"]))
        data = self._request(
            "POST",
            f"/projects/{pid}/repository/commits/{sha}/cherry_pick",
            credentials,
            json=body,
        )
        return {"commit": _commit_summary(data), "dry_run": data.get("dry_run")}

    def _revert_commit(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        body = {"branch": _req(params, "branch")}
        body.update(_body(params, ["dry_run"]))
        data = self._request(
            "POST",
            f"/projects/{pid}/repository/commits/{sha}/revert",
            credentials,
            json=body,
        )
        return {"commit": _commit_summary(data), "dry_run": data.get("dry_run")}

    def _get_commit_diff(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/commits/{sha}/diff",
            credentials,
            params=_query(params, ["unidiff"]),
        )
        return {"diffs": [_diff_summary(d) for d in (data or [])]}

    def _list_commit_comments(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/commits/{sha}/comments",
            credentials,
            params=_query(params, []),
        )
        return {"comments": [_commit_comment(c) for c in (data or [])]}

    def _create_commit_comment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        body = {"note": _req(params, "note")}
        body.update(_body(params, ["path", "line", "line_type"]))
        data = self._request(
            "POST",
            f"/projects/{pid}/repository/commits/{sha}/comments",
            credentials,
            json=body,
        )
        return {"comment": _commit_comment(data)}

    def _get_commit_refs(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/commits/{sha}/refs",
            credentials,
            params=_query(params, ["type"]),
        )
        return {
            "refs": [{"type": r.get("type"), "name": r.get("name")} for r in data or []]
        }

    def _list_commit_statuses(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        query = _query(params, ["ref", "stage", "name", "pipeline_id", "all"])
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/commits/{sha}/statuses",
            credentials,
            params=query,
        )
        return {"statuses": [_commit_status(s) for s in (data or [])]}

    def _set_commit_status(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        body = {"state": _req(params, "state")}
        body.update(
            _body(
                params,
                ["ref", "name", "target_url", "description", "coverage", "pipeline_id"],
            )
        )
        data = self._request(
            "POST", f"/projects/{pid}/statuses/{sha}", credentials, json=body
        )
        return {"status": _commit_status(data)}

    def _list_commit_merge_requests(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/commits/{sha}/merge_requests",
            credentials,
            params=_query(params, []),
        )
        return {"merge_requests": [_mr_summary(m) for m in (data or [])]}

    def _get_commit_signature(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/commits/{sha}/signature",
            credentials,
        )
        return {
            "signature": {
                "signature_type": data.get("signature_type"),
                "verification_status": data.get("verification_status"),
                "commit_source": data.get("commit_source"),
                "gpg_key_user_name": data.get("gpg_key_user_name"),
                "gpg_key_primary_keyid": data.get("gpg_key_primary_keyid"),
                "key": data.get("key"),
                "x509_certificate": data.get("x509_certificate"),
            }
        }

    # --- Merge request lifecycle -------------------------------------------

    def _list_all_merge_requests(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/merge_requests",
            credentials,
            params=_query(params, _MR_FILTERS),
        )
        return {"merge_requests": [_mr_detail(m) for m in (data or [])]}

    def _create_merge_request(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {
            "source_branch": _req(params, "source_branch"),
            "target_branch": _req(params, "target_branch"),
            "title": _req(params, "title"),
        }
        body.update(
            _body(
                params,
                [
                    "description",
                    "assignee_ids",
                    "reviewer_ids",
                    "labels",
                    "milestone_id",
                    "remove_source_branch",
                    "squash",
                    "allow_collaboration",
                    "target_project_id",
                ],
            )
        )
        data = self._request(
            "POST", f"/projects/{pid}/merge_requests", credentials, json=body
        )
        return {"merge_request": _mr_detail(data)}

    def _update_merge_request(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _req_id(params, "iid")
        body = _body(
            params,
            [
                "title",
                "description",
                "state_event",
                "target_branch",
                "assignee_ids",
                "reviewer_ids",
                "labels",
                "add_labels",
                "remove_labels",
                "milestone_id",
                "remove_source_branch",
                "squash",
                "discussion_locked",
                "allow_collaboration",
            ],
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"/projects/{pid}/merge_requests/{iid}", credentials, json=body
        )
        return {"merge_request": _mr_detail(data)}

    def _delete_merge_request(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _req_id(params, "iid")
        self._request("DELETE", f"/projects/{pid}/merge_requests/{iid}", credentials)
        return {"deleted": True, "iid": int(iid)}

    def _list_mr_commits(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/commits",
            credentials,
            params=_query(params, []),
        )
        return {"commits": [_commit_summary(c) for c in (data or [])]}

    def _list_mr_diffs(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/diffs",
            credentials,
            params=_query(params, ["unidiff"]),
        )
        return {"diffs": [_diff_summary(d) for d in (data or [])]}

    def _list_mr_pipelines(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/pipelines",
            credentials,
            params=_query(params, []),
        )
        return {"pipelines": [_pipeline_summary(p) for p in (data or [])]}

    def _create_mr_pipeline(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            f"{_noteable_path(params, 'merge_requests')}/pipelines",
            credentials,
        )
        return {"pipeline": _pipeline_summary(data, include_detail=True)}

    def _get_mr_approvals(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/approvals",
            credentials,
        )
        return {
            "approvals": {
                "approved": data.get("approved"),
                "approvals_required": data.get("approvals_required"),
                "approvals_left": data.get("approvals_left"),
                "user_has_approved": data.get("user_has_approved"),
                "user_can_approve": data.get("user_can_approve"),
                "approved_by": [
                    _username(a.get("user")) for a in (data.get("approved_by") or [])
                ],
            }
        }

    def _get_mr_approval_state(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/approval_state",
            credentials,
        )
        return {
            "approval_rules_overwritten": data.get("approval_rules_overwritten"),
            "rules": [
                {
                    "id": r.get("id"),
                    "name": r.get("name"),
                    "rule_type": r.get("rule_type"),
                    "approvals_required": r.get("approvals_required"),
                    "approved": r.get("approved"),
                    "eligible_approvers": [
                        _username(u) for u in (r.get("eligible_approvers") or [])
                    ],
                    "approved_by": [_username(u) for u in (r.get("approved_by") or [])],
                }
                for r in (data.get("rules") or [])
            ],
        }

    def _rebase_mr(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ["skip_ci"])
        data = self._request(
            "PUT",
            f"{_noteable_path(params, 'merge_requests')}/rebase",
            credentials,
            json=body,
        )
        return {"rebase_in_progress": (data or {}).get("rebase_in_progress", True)}

    def _cancel_mr_auto_merge(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            f"{_noteable_path(params, 'merge_requests')}"
            "/cancel_merge_when_pipeline_succeeds",
            credentials,
        )
        return {"merge_request": _mr_detail(data)}

    def _list_mr_participants(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/participants",
            credentials,
        )
        return {"participants": [_user_summary(u) for u in (data or [])]}

    def _list_mr_reviewers(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/reviewers",
            credentials,
        )
        return {
            "reviewers": [
                {
                    "user": _user_summary(r.get("user") or {}),
                    "state": r.get("state"),
                    "created_at": r.get("created_at"),
                }
                for r in (data or [])
            ]
        }

    def _list_mr_closes_issues(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/closes_issues",
            credentials,
            params=_query(params, []),
        )
        return {"issues": [_issue_summary(i) for i in (data or [])]}

    # --- Notes and discussions (shared by issues and merge requests) -------

    def _list_notes(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, kind)}/notes",
            credentials,
            params=_query(params, ["sort", "order_by"]),
        )
        return {"notes": [_note_detail(n) for n in (data or [])]}

    def _get_note(self, params: dict, credentials: dict, kind: str) -> dict:
        note_id = _req_id(params, "note_id")
        data = self._request(
            "GET", f"{_noteable_path(params, kind)}/notes/{note_id}", credentials
        )
        return {"note": _note_detail(data)}

    def _update_note(self, params: dict, credentials: dict, kind: str) -> dict:
        note_id = _req_id(params, "note_id")
        body = {"body": _req(params, "body")}
        data = self._request(
            "PUT",
            f"{_noteable_path(params, kind)}/notes/{note_id}",
            credentials,
            json=body,
        )
        return {"note": _note_detail(data)}

    def _delete_note(self, params: dict, credentials: dict, kind: str) -> dict:
        note_id = _req_id(params, "note_id")
        self._request(
            "DELETE", f"{_noteable_path(params, kind)}/notes/{note_id}", credentials
        )
        return {"deleted": True, "note_id": int(note_id)}

    def _list_discussions(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, kind)}/discussions",
            credentials,
            params=_query(params, []),
        )
        return {"discussions": [_discussion(d) for d in (data or [])]}

    def _create_discussion(self, params: dict, credentials: dict, kind: str) -> dict:
        body = {"body": _req(params, "body")}
        body.update(_body(params, ["position", "commit_id", "internal"]))
        data = self._request(
            "POST",
            f"{_noteable_path(params, kind)}/discussions",
            credentials,
            json=body,
        )
        return {"discussion": _discussion(data)}

    def _reply_to_discussion(self, params: dict, credentials: dict, kind: str) -> dict:
        discussion_id = _seg(params.get("discussion_id"), "discussion_id")
        body = {"body": _req(params, "body")}
        data = self._request(
            "POST",
            f"{_noteable_path(params, kind)}/discussions/{discussion_id}/notes",
            credentials,
            json=body,
        )
        return {"note": _note_detail(data)}

    def _resolve_mr_discussion(self, params: dict, credentials: dict) -> dict:
        discussion_id = _seg(params.get("discussion_id"), "discussion_id")
        resolved = params.get("resolved")
        if not isinstance(resolved, bool):
            raise ExecutionError(BAD_REQUEST, "resolved must be true or false")
        data = self._request(
            "PUT",
            f"{_noteable_path(params, 'merge_requests')}/discussions/{discussion_id}",
            credentials,
            json={"resolved": resolved},
        )
        return {"discussion": _discussion(data)}

    # --- Draft notes --------------------------------------------------------

    def _list_draft_notes(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/draft_notes",
            credentials,
        )
        return {"draft_notes": [_draft_note(n) for n in (data or [])]}

    def _create_draft_note(self, params: dict, credentials: dict) -> dict:
        body = {"note": _req(params, "note")}
        body.update(
            _body(
                params,
                [
                    "commit_id",
                    "in_reply_to_discussion_id",
                    "resolve_discussion",
                    "position",
                ],
            )
        )
        data = self._request(
            "POST",
            f"{_noteable_path(params, 'merge_requests')}/draft_notes",
            credentials,
            json=body,
        )
        return {"draft_note": _draft_note(data)}

    def _delete_draft_note(self, params: dict, credentials: dict) -> dict:
        draft_id = _req_id(params, "draft_note_id")
        self._request(
            "DELETE",
            f"{_noteable_path(params, 'merge_requests')}/draft_notes/{draft_id}",
            credentials,
        )
        return {"deleted": True, "draft_note_id": int(draft_id)}

    def _publish_draft_notes(self, params: dict, credentials: dict) -> dict:
        self._request(
            "POST",
            f"{_noteable_path(params, 'merge_requests')}/draft_notes/bulk_publish",
            credentials,
        )
        return {"published": True}

    # --- Time tracking (shared by issues and merge requests) ---------------

    def _get_time_stats(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET", f"{_noteable_path(params, kind)}/time_stats", credentials
        )
        return {"time_stats": _time_stats(data)}

    def _set_time_estimate(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "POST",
            f"{_noteable_path(params, kind)}/time_estimate",
            credentials,
            json={"duration": _req(params, "duration")},
        )
        return {"time_stats": _time_stats(data)}

    def _add_spent_time(self, params: dict, credentials: dict, kind: str) -> dict:
        body = {"duration": _req(params, "duration")}
        body.update(_body(params, ["summary"]))
        data = self._request(
            "POST",
            f"{_noteable_path(params, kind)}/add_spent_time",
            credentials,
            json=body,
        )
        return {"time_stats": _time_stats(data)}

    # --- Issue lifecycle ----------------------------------------------------

    def _list_all_issues(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/issues", credentials, params=_query(params, _ISSUE_FILTERS)
        )
        return {"issues": [_issue_detail(i) for i in (data or [])]}

    def _update_issue(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            [
                "title",
                "description",
                "state_event",
                "labels",
                "add_labels",
                "remove_labels",
                "assignee_ids",
                "milestone_id",
                "due_date",
                "confidential",
                "discussion_locked",
                "weight",
                "issue_type",
            ],
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", _noteable_path(params, "issues"), credentials, json=body
        )
        return {"issue": _issue_detail(data)}

    def _delete_issue(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", _noteable_path(params, "issues"), credentials)
        return {"deleted": True, "iid": int(params["iid"])}

    def _move_issue(self, params: dict, credentials: dict) -> dict:
        body = {"to_project_id": int(_req_id(params, "to_project_id"))}
        data = self._request(
            "POST", f"{_noteable_path(params, 'issues')}/move", credentials, json=body
        )
        return {"issue": _issue_detail(data)}

    def _clone_issue(self, params: dict, credentials: dict) -> dict:
        body = {"to_project_id": int(_req_id(params, "to_project_id"))}
        body.update(_body(params, ["with_notes"]))
        data = self._request(
            "POST", f"{_noteable_path(params, 'issues')}/clone", credentials, json=body
        )
        return {"issue": _issue_detail(data)}

    def _get_issues_statistics(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(
            params,
            ["labels", "milestone", "assignee_username", "author_username", "search"],
            paged=False,
        )
        data = self._request(
            "GET", f"/projects/{pid}/issues_statistics", credentials, params=query
        )
        counts = ((data or {}).get("statistics") or {}).get("counts") or {}
        return {
            "counts": {
                "all": counts.get("all"),
                "opened": counts.get("opened"),
                "closed": counts.get("closed"),
            }
        }

    def _list_issue_participants(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{_noteable_path(params, 'issues')}/participants", credentials
        )
        return {"participants": [_user_summary(u) for u in (data or [])]}

    def _list_issue_related_mrs(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'issues')}/related_merge_requests",
            credentials,
            params=_query(params, []),
        )
        return {"merge_requests": [_mr_summary(m) for m in (data or [])]}

    def _list_issue_closed_by(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{_noteable_path(params, 'issues')}/closed_by", credentials
        )
        return {"merge_requests": [_mr_summary(m) for m in (data or [])]}

    def _list_issue_links(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{_noteable_path(params, 'issues')}/links", credentials
        )
        return {
            "links": [
                {
                    "issue_link_id": i.get("issue_link_id"),
                    "link_type": i.get("link_type"),
                    "issue": _issue_summary(i),
                    "project_id": i.get("project_id"),
                }
                for i in (data or [])
            ]
        }

    def _create_issue_link(self, params: dict, credentials: dict) -> dict:
        target = params.get("target_project_id")
        if target is None or target == "":
            raise ExecutionError(BAD_REQUEST, "target_project_id is required")
        body = {
            "target_project_id": target,
            "target_issue_iid": int(_req_id(params, "target_issue_iid")),
        }
        body.update(_body(params, ["link_type"]))
        data = self._request(
            "POST", f"{_noteable_path(params, 'issues')}/links", credentials, json=body
        )
        return {
            "source_issue": _issue_summary(data.get("source_issue") or {}),
            "target_issue": _issue_summary(data.get("target_issue") or {}),
            "link_type": data.get("link_type"),
        }

    def _delete_issue_link(self, params: dict, credentials: dict) -> dict:
        link_id = _req_id(params, "issue_link_id")
        self._request(
            "DELETE", f"{_noteable_path(params, 'issues')}/links/{link_id}", credentials
        )
        return {"deleted": True, "issue_link_id": int(link_id)}

    # --- Groups -------------------------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            [
                "search",
                "owned",
                "min_access_level",
                "top_level_only",
                "all_available",
                "order_by",
                "sort",
            ],
        )
        data = self._request("GET", "/groups", credentials, params=query)
        return {"groups": [_group_summary(g) for g in (data or [])]}

    def _get_group(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET", f"/groups/{gid}", credentials, params={"with_projects": "false"}
        )
        return {"group": _group_summary(data, include_detail=True)}

    def _create_group(self, params: dict, credentials: dict) -> dict:
        body = {"name": _req(params, "name"), "path": _req(params, "path")}
        body.update(_body(params, _GROUP_FIELDS + ["parent_id"]))
        data = self._request("POST", "/groups", credentials, json=body)
        return {"group": _group_summary(data, include_detail=True)}

    def _update_group(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        body = _body(params, ["name", "path"] + _GROUP_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", f"/groups/{gid}", credentials, json=body)
        return {"group": _group_summary(data, include_detail=True)}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        self._request("DELETE", f"/groups/{gid}", credentials)
        return {"accepted": True, "group_id": params["group_id"]}

    def _list_subgroups(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        query = _query(
            params, ["search", "owned", "min_access_level", "order_by", "sort"]
        )
        data = self._request(
            "GET", f"/groups/{gid}/subgroups", credentials, params=query
        )
        return {"groups": [_group_summary(g) for g in (data or [])]}

    def _list_group_projects(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        query = _query(
            params,
            [
                "search",
                "archived",
                "visibility",
                "include_subgroups",
                "owned",
                "starred",
                "order_by",
                "sort",
            ],
        )
        data = self._request(
            "GET", f"/groups/{gid}/projects", credentials, params=query
        )
        return {"projects": [_project_summary(p) for p in (data or [])]}

    def _list_group_issues(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/issues",
            credentials,
            params=_query(params, _ISSUE_FILTERS),
        )
        return {"issues": [_issue_detail(i) for i in (data or [])]}

    def _list_group_merge_requests(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/merge_requests",
            credentials,
            params=_query(params, _MR_FILTERS),
        )
        return {"merge_requests": [_mr_detail(m) for m in (data or [])]}

    def _search_group(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        query = {"scope": _req(params, "scope"), "search": _req(params, "search")}
        query.update(_query(params, []))
        data = self._request("GET", f"/groups/{gid}/search", credentials, params=query)
        return {"scope": query["scope"], "results": data or []}

    # --- Members (shared by groups and projects) ---------------------------

    def _member_base(self, params: dict, kind: str) -> str:
        if kind == "groups":
            return f"/groups/{_require_group_id(params)}/members"
        return f"/projects/{_require_project_id(params)}/members"

    def _list_members(self, params: dict, credentials: dict, kind: str) -> dict:
        base = self._member_base(params, kind)
        if params.get("include_inherited"):
            base = f"{base}/all"
        query = _query(params, ["query"])
        if params.get("user_ids"):
            query["user_ids[]"] = params["user_ids"]
        data = self._request("GET", base, credentials, params=query)
        return {"members": [_member_summary(m) for m in (data or [])]}

    def _add_member(self, params: dict, credentials: dict, kind: str) -> dict:
        base = self._member_base(params, kind)
        body = {
            "user_id": int(_req_id(params, "user_id")),
            "access_level": int(_req(params, "access_level")),
        }
        body.update(_body(params, ["expires_at"]))
        data = self._request("POST", base, credentials, json=body)
        return {"member": _member_summary(data)}

    def _update_member(self, params: dict, credentials: dict, kind: str) -> dict:
        base = self._member_base(params, kind)
        user_id = _req_id(params, "user_id")
        body = {"access_level": int(_req(params, "access_level"))}
        body.update(_body(params, ["expires_at"]))
        data = self._request("PUT", f"{base}/{user_id}", credentials, json=body)
        return {"member": _member_summary(data)}

    def _remove_member(self, params: dict, credentials: dict, kind: str) -> dict:
        base = self._member_base(params, kind)
        user_id = _req_id(params, "user_id")
        self._request("DELETE", f"{base}/{user_id}", credentials)
        return {"removed": True, "user_id": int(user_id)}

    # --- Users and namespaces ----------------------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ["search", "username", "active", "blocked", "humans"])
        data = self._request("GET", "/users", credentials, params=query)
        return {"users": [_user_summary(u) for u in (data or [])]}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _req_id(params, "user_id")
        data = self._request("GET", f"/users/{user_id}", credentials)
        out = _user_summary(data)
        out.update(
            {
                "bio": data.get("bio"),
                "location": data.get("location"),
                "public_email": data.get("public_email"),
                "organization": data.get("organization"),
                "job_title": data.get("job_title"),
                "bot": data.get("bot"),
                "created_at": data.get("created_at"),
            }
        )
        return {"user": out}

    def _list_user_projects(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params.get("user_id"), "user_id")
        query = _query(
            params,
            [
                "search",
                "owned",
                "membership",
                "archived",
                "visibility",
                "order_by",
                "sort",
            ],
        )
        data = self._request(
            "GET", f"/users/{user_id}/projects", credentials, params=query
        )
        return {"projects": [_project_summary(p) for p in (data or [])]}

    def _list_namespaces(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ["search", "owned_only", "top_level_only"])
        data = self._request("GET", "/namespaces", credentials, params=query)
        return {"namespaces": [_namespace_summary(n) for n in (data or [])]}

    def _get_namespace(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(params.get("namespace_id"), "namespace_id")
        data = self._request("GET", f"/namespaces/{namespace}", credentials)
        return {"namespace": _namespace_summary(data)}

    # --- Events -------------------------------------------------------------

    def _list_events(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/events", credentials, params=_query(params, _EVENT_FILTERS)
        )
        return {"events": [_event_summary(e) for e in (data or [])]}

    def _list_project_events(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/events",
            credentials,
            params=_query(params, _EVENT_FILTERS),
        )
        return {"events": [_event_summary(e) for e in (data or [])]}

    def _list_user_events(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params.get("user_id"), "user_id")
        data = self._request(
            "GET",
            f"/users/{user_id}/events",
            credentials,
            params=_query(params, _EVENT_FILTERS),
        )
        return {"events": [_event_summary(e) for e in (data or [])]}

    # --- Labels (shared by projects and groups) ----------------------------

    def _owner_base(self, params: dict, kind: str) -> str:
        if kind == "groups":
            return f"/groups/{_require_group_id(params)}"
        return f"/projects/{_require_project_id(params)}"

    def _list_label(self, params: dict, credentials: dict, kind: str) -> dict:
        query = _query(params, ["search", "with_counts", "include_ancestor_groups"])
        data = self._request(
            "GET", f"{self._owner_base(params, kind)}/labels", credentials, params=query
        )
        return {"labels": [_label_summary(lbl) for lbl in (data or [])]}

    def _get_label(self, params: dict, credentials: dict, kind: str) -> dict:
        label = _seg(params.get("label_id"), "label_id")
        data = self._request(
            "GET", f"{self._owner_base(params, kind)}/labels/{label}", credentials
        )
        return {"label": _label_summary(data)}

    def _create_label(self, params: dict, credentials: dict, kind: str) -> dict:
        body = {"name": _req(params, "name"), "color": _req(params, "color")}
        body.update(_body(params, ["description", "priority"]))
        data = self._request(
            "POST", f"{self._owner_base(params, kind)}/labels", credentials, json=body
        )
        return {"label": _label_summary(data)}

    def _update_label(self, params: dict, credentials: dict, kind: str) -> dict:
        label = _seg(params.get("label_id"), "label_id")
        body = _body(params, ["new_name", "color", "description", "priority"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"{self._owner_base(params, kind)}/labels/{label}",
            credentials,
            json=body,
        )
        return {"label": _label_summary(data)}

    def _delete_label(self, params: dict, credentials: dict, kind: str) -> dict:
        label = _seg(params.get("label_id"), "label_id")
        self._request(
            "DELETE", f"{self._owner_base(params, kind)}/labels/{label}", credentials
        )
        return {"deleted": True, "label_id": params["label_id"]}

    # --- Milestones (shared by projects and groups) ------------------------

    def _list_milestone(self, params: dict, credentials: dict, kind: str) -> dict:
        query = _query(params, ["state", "title", "search", "include_ancestors"])
        if params.get("iids"):
            query["iids[]"] = params["iids"]
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/milestones",
            credentials,
            params=query,
        )
        return {"milestones": [_milestone_summary(m) for m in (data or [])]}

    def _get_milestone(self, params: dict, credentials: dict, kind: str) -> dict:
        mid = _req_id(params, "milestone_id")
        data = self._request(
            "GET", f"{self._owner_base(params, kind)}/milestones/{mid}", credentials
        )
        return {"milestone": _milestone_summary(data)}

    def _create_milestone(self, params: dict, credentials: dict, kind: str) -> dict:
        body = {"title": _req(params, "title")}
        body.update(_body(params, ["description", "due_date", "start_date"]))
        data = self._request(
            "POST",
            f"{self._owner_base(params, kind)}/milestones",
            credentials,
            json=body,
        )
        return {"milestone": _milestone_summary(data)}

    def _update_milestone(self, params: dict, credentials: dict, kind: str) -> dict:
        mid = _req_id(params, "milestone_id")
        body = _body(
            params, ["title", "description", "due_date", "start_date", "state_event"]
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"{self._owner_base(params, kind)}/milestones/{mid}",
            credentials,
            json=body,
        )
        return {"milestone": _milestone_summary(data)}

    def _delete_milestone(self, params: dict, credentials: dict, kind: str) -> dict:
        mid = _req_id(params, "milestone_id")
        self._request(
            "DELETE", f"{self._owner_base(params, kind)}/milestones/{mid}", credentials
        )
        return {"deleted": True, "milestone_id": int(mid)}

    def _list_milestone_items(self, params: dict, credentials: dict, item: str) -> dict:
        pid = _require_project_id(params)
        mid = _req_id(params, "milestone_id")
        data = self._request(
            "GET",
            f"/projects/{pid}/milestones/{mid}/{item}",
            credentials,
            params=_query(params, []),
        )
        if item == "issues":
            return {"issues": [_issue_summary(i) for i in (data or [])]}
        return {"merge_requests": [_mr_summary(m) for m in (data or [])]}

    # --- Project management -------------------------------------------------

    def _create_project(self, params: dict, credentials: dict) -> dict:
        if not params.get("name") and not params.get("path"):
            raise ExecutionError(BAD_REQUEST, "name or path is required")
        body = _body(
            params,
            ["name", "path", "namespace_id", "initialize_with_readme"]
            + _PROJECT_FIELDS,
        )
        data = self._request("POST", "/projects", credentials, json=body)
        return {"project": _project_summary(data)}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = _body(params, ["name", "path"] + _PROJECT_FIELDS + _PROJECT_MR_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", f"/projects/{pid}", credentials, json=body)
        return {"project": _project_summary(data)}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        self._request("DELETE", f"/projects/{pid}", credentials)
        return {"accepted": True, "project_id": params["project_id"]}

    def _fork_project(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = _body(
            params,
            [
                "namespace_id",
                "namespace_path",
                "name",
                "path",
                "description",
                "visibility",
                "branches",
            ],
        )
        data = self._request("POST", f"/projects/{pid}/fork", credentials, json=body)
        return {"project": _project_summary(data)}

    def _list_project_forks(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, ["search", "owned", "visibility", "order_by", "sort"])
        data = self._request("GET", f"/projects/{pid}/forks", credentials, params=query)
        return {"projects": [_project_summary(p) for p in (data or [])]}

    def _project_action(self, params: dict, credentials: dict, action: str) -> dict:
        pid = _require_project_id(params)
        # GitLab answers 304 when the project is already in the requested state.
        data = self._request(
            "POST",
            f"/projects/{pid}/{action}",
            credentials,
            extra_ok_statuses=[304],
        )
        return {"project": _project_summary(data or {}), "action": action}

    def _list_project_starrers(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/starrers",
            credentials,
            params=_query(params, ["search"]),
        )
        return {
            "starrers": [
                {
                    "starred_since": s.get("starred_since"),
                    "user": _user_summary(s.get("user") or {}),
                }
                for s in (data or [])
            ]
        }

    def _transfer_project(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"namespace": _req(params, "namespace")}
        data = self._request("PUT", f"/projects/{pid}/transfer", credentials, json=body)
        return {"project": _project_summary(data)}

    def _list_project_languages(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/languages", credentials)
        return {"languages": data or {}}

    def _share_project_with_group(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {
            "group_id": int(_req_id(params, "group_id")),
            "group_access": int(_req(params, "group_access")),
        }
        body.update(_body(params, ["expires_at"]))
        data = self._request("POST", f"/projects/{pid}/share", credentials, json=body)
        return {
            "share": {
                "id": data.get("id"),
                "project_id": data.get("project_id"),
                "group_id": data.get("group_id"),
                "group_access": data.get("group_access"),
                "expires_at": data.get("expires_at"),
            }
        }

    def _unshare_project_with_group(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        gid = _req_id(params, "group_id")
        self._request("DELETE", f"/projects/{pid}/share/{gid}", credentials)
        return {"unshared": True, "group_id": int(gid)}

    # --- Webhooks (shared by projects and groups) --------------------------

    def _list_hook(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        data = self._request(
            "GET", f"{base}/hooks", credentials, params=_query(params, [])
        )
        return {"hooks": [_hook_summary(h) for h in (data or [])]}

    def _get_hook(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        hook_id = _req_id(params, "hook_id")
        data = self._request("GET", f"{base}/hooks/{hook_id}", credentials)
        return {"hook": _hook_summary(data)}

    def _create_hook(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        body = {"url": _req(params, "url")}
        body.update(_body(params, _hook_fields(kind)))
        data = self._request("POST", f"{base}/hooks", credentials, json=body)
        return {"hook": _hook_summary(data)}

    def _update_hook(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        hook_id = _req_id(params, "hook_id")
        body = {"url": _req(params, "url")}
        body.update(_body(params, _hook_fields(kind)))
        data = self._request("PUT", f"{base}/hooks/{hook_id}", credentials, json=body)
        return {"hook": _hook_summary(data)}

    def _delete_hook(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        hook_id = _req_id(params, "hook_id")
        self._request("DELETE", f"{base}/hooks/{hook_id}", credentials)
        return {"deleted": True, "hook_id": int(hook_id)}

    def _test_hook(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        hook_id = _req_id(params, "hook_id")
        trigger = _seg(params.get("trigger"), "trigger")
        data = self._request(
            "POST", f"{base}/hooks/{hook_id}/test/{trigger}", credentials
        )
        return {"sent": True, "message": (data or {}).get("message")}

    # --- CI/CD variables (shared by projects and groups) -------------------

    def _list_variable(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/variables",
            credentials,
            params=_query(params, []),
        )
        return {"variables": [_variable_summary(v) for v in (data or [])]}

    def _get_variable(self, params: dict, credentials: dict, kind: str) -> dict:
        key = _seg(params.get("key"), "key")
        query = {}
        if params.get("environment_scope"):
            query["filter[environment_scope]"] = params["environment_scope"]
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/variables/{key}",
            credentials,
            params=query,
        )
        return {"variable": _variable_summary(data)}

    def _create_variable(self, params: dict, credentials: dict, kind: str) -> dict:
        value = params.get("value")
        if value is None:
            raise ExecutionError(BAD_REQUEST, "value is required")
        body = {"key": _req(params, "key"), "value": value}
        body.update(_body(params, _VARIABLE_FIELDS + ["masked_and_hidden"]))
        data = self._request(
            "POST",
            f"{self._owner_base(params, kind)}/variables",
            credentials,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _update_variable(self, params: dict, credentials: dict, kind: str) -> dict:
        key = _seg(params.get("key"), "key")
        body = _body(params, ["value"] + _VARIABLE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        query = {}
        if params.get("filter_environment_scope"):
            query["filter[environment_scope]"] = params["filter_environment_scope"]
        data = self._request(
            "PUT",
            f"{self._owner_base(params, kind)}/variables/{key}",
            credentials,
            params=query,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _delete_variable(self, params: dict, credentials: dict, kind: str) -> dict:
        key = _seg(params.get("key"), "key")
        query = {}
        if params.get("environment_scope"):
            query["filter[environment_scope]"] = params["environment_scope"]
        self._request(
            "DELETE",
            f"{self._owner_base(params, kind)}/variables/{key}",
            credentials,
            params=query,
        )
        return {"deleted": True, "key": params["key"]}

    # --- Deploy keys and tokens --------------------------------------------

    def _list_deploy_keys(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/deploy_keys",
            credentials,
            params=_query(params, []),
        )
        return {"deploy_keys": [_deploy_key(k) for k in (data or [])]}

    def _create_deploy_key(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"title": _req(params, "title"), "key": _req(params, "key")}
        body.update(_body(params, ["can_push", "expires_at"]))
        data = self._request(
            "POST", f"/projects/{pid}/deploy_keys", credentials, json=body
        )
        return {"deploy_key": _deploy_key(data)}

    def _delete_deploy_key(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        key_id = _req_id(params, "key_id")
        self._request("DELETE", f"/projects/{pid}/deploy_keys/{key_id}", credentials)
        return {"deleted": True, "key_id": int(key_id)}

    def _enable_deploy_key(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        key_id = _req_id(params, "key_id")
        data = self._request(
            "POST", f"/projects/{pid}/deploy_keys/{key_id}/enable", credentials
        )
        return {"deploy_key": _deploy_key(data)}

    def _list_deploy_tokens(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/deploy_tokens",
            credentials,
            params=_query(params, ["active"]),
        )
        return {"deploy_tokens": [_deploy_token(t) for t in (data or [])]}

    def _revoke_deploy_token(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        token_id = _req_id(params, "token_id")
        self._request(
            "DELETE", f"/projects/{pid}/deploy_tokens/{token_id}", credentials
        )
        return {"revoked": True, "token_id": int(token_id)}

    def _list_access_tokens(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/access_tokens",
            credentials,
            params=_query(params, ["state"]),
        )
        return {"access_tokens": [_access_token(t) for t in (data or [])]}

    def _revoke_access_token(self, params: dict, credentials: dict, kind: str) -> dict:
        token_id = _req_id(params, "token_id")
        self._request(
            "DELETE",
            f"{self._owner_base(params, kind)}/access_tokens/{token_id}",
            credentials,
        )
        return {"revoked": True, "token_id": int(token_id)}

    # --- CI/CD jobs and pipelines -------------------------------------------

    def _list_project_jobs(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, [])
        if params.get("scope"):
            query["scope[]"] = params["scope"]
        data = self._request("GET", f"/projects/{pid}/jobs", credentials, params=query)
        return {"jobs": [_job_summary(j) for j in (data or [])]}

    def _erase_job(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _req_id(params, "job_id")
        data = self._request(
            "POST", f"/projects/{pid}/jobs/{job_id}/erase", credentials
        )
        return {"job": _job_summary(data, include_detail=True)}

    def _list_pipeline_bridges(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _req_id(params, "pipeline_id")
        query = _query(params, [])
        if params.get("scope"):
            query["scope[]"] = params["scope"]
        data = self._request(
            "GET",
            f"/projects/{pid}/pipelines/{pipeline_id}/bridges",
            credentials,
            params=query,
        )
        return {
            "bridges": [
                {
                    **_job_summary(b),
                    "downstream_pipeline": _pipeline_summary(b["downstream_pipeline"])
                    if b.get("downstream_pipeline")
                    else None,
                }
                for b in (data or [])
            ]
        }

    def _delete_pipeline(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _req_id(params, "pipeline_id")
        self._request("DELETE", f"/projects/{pid}/pipelines/{pipeline_id}", credentials)
        return {"deleted": True, "pipeline_id": int(pipeline_id)}

    def _get_latest_pipeline(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/pipelines/latest",
            credentials,
            params=_query(params, ["ref"], paged=False),
        )
        return {"pipeline": _pipeline_summary(data, include_detail=True)}

    def _get_pipeline_variables(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _req_id(params, "pipeline_id")
        data = self._request(
            "GET", f"/projects/{pid}/pipelines/{pipeline_id}/variables", credentials
        )
        return {"variables": [_variable_summary(v) for v in (data or [])]}

    def _get_test_report_summary(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _req_id(params, "pipeline_id")
        data = self._request(
            "GET",
            f"/projects/{pid}/pipelines/{pipeline_id}/test_report_summary",
            credentials,
        )
        return {
            "total": data.get("total"),
            "test_suites": [
                {
                    "name": s.get("name"),
                    "total_time": s.get("total_time"),
                    "total_count": s.get("total_count"),
                    "success_count": s.get("success_count"),
                    "failed_count": s.get("failed_count"),
                    "skipped_count": s.get("skipped_count"),
                    "error_count": s.get("error_count"),
                    "build_ids": s.get("build_ids", []),
                }
                for s in (data.get("test_suites") or [])
            ],
        }

    # --- Pipeline schedules and triggers -----------------------------------

    def _list_pipeline_schedules(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/pipeline_schedules",
            credentials,
            params=_query(params, ["scope"]),
        )
        return {"schedules": [_schedule_summary(s) for s in (data or [])]}

    def _get_pipeline_schedule(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sid = _req_id(params, "schedule_id")
        data = self._request(
            "GET", f"/projects/{pid}/pipeline_schedules/{sid}", credentials
        )
        return {"schedule": _schedule_summary(data)}

    def _create_pipeline_schedule(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {
            "description": _req(params, "description"),
            "ref": _req(params, "ref"),
            "cron": _req(params, "cron"),
        }
        body.update(_body(params, ["cron_timezone", "active"]))
        data = self._request(
            "POST", f"/projects/{pid}/pipeline_schedules", credentials, json=body
        )
        return {"schedule": _schedule_summary(data)}

    def _update_pipeline_schedule(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sid = _req_id(params, "schedule_id")
        body = _body(params, ["description", "ref", "cron", "cron_timezone", "active"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"/projects/{pid}/pipeline_schedules/{sid}", credentials, json=body
        )
        return {"schedule": _schedule_summary(data)}

    def _delete_pipeline_schedule(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sid = _req_id(params, "schedule_id")
        self._request(
            "DELETE", f"/projects/{pid}/pipeline_schedules/{sid}", credentials
        )
        return {"deleted": True, "schedule_id": int(sid)}

    def _play_pipeline_schedule(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sid = _req_id(params, "schedule_id")
        data = self._request(
            "POST", f"/projects/{pid}/pipeline_schedules/{sid}/play", credentials
        )
        return {"started": True, "message": (data or {}).get("message")}

    def _list_pipeline_triggers(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET", f"/projects/{pid}/triggers", credentials, params=_query(params, [])
        )
        return {"triggers": [_trigger_summary(t) for t in (data or [])]}

    def _delete_pipeline_trigger(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        trigger_id = _req_id(params, "trigger_id")
        self._request("DELETE", f"/projects/{pid}/triggers/{trigger_id}", credentials)
        return {"deleted": True, "trigger_id": int(trigger_id)}

    def _lint_ci_config(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        if params.get("content"):
            body = {"content": params["content"]}
            body.update(_body(params, ["dry_run", "ref", "include_jobs"]))
            data = self._request(
                "POST", f"/projects/{pid}/ci/lint", credentials, json=body
            )
        else:
            query = _query(
                params, ["dry_run", "include_jobs", "content_ref", "dry_run_ref"], False
            )
            data = self._request(
                "GET", f"/projects/{pid}/ci/lint", credentials, params=query
            )
        return {
            "valid": data.get("valid"),
            "errors": data.get("errors", []),
            "warnings": data.get("warnings", []),
            "merged_yaml": data.get("merged_yaml"),
            "jobs": data.get("jobs"),
        }

    # --- Environments and deployments --------------------------------------

    def _list_environments(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, ["name", "search", "states"])
        data = self._request(
            "GET", f"/projects/{pid}/environments", credentials, params=query
        )
        return {"environments": [_environment(e) for e in (data or [])]}

    def _get_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        eid = _req_id(params, "environment_id")
        data = self._request("GET", f"/projects/{pid}/environments/{eid}", credentials)
        return {"environment": _environment(data)}

    def _create_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"name": _req(params, "name")}
        body.update(_body(params, ["external_url", "tier", "description"]))
        data = self._request(
            "POST", f"/projects/{pid}/environments", credentials, json=body
        )
        return {"environment": _environment(data)}

    def _update_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        eid = _req_id(params, "environment_id")
        body = _body(params, ["external_url", "tier", "description"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"/projects/{pid}/environments/{eid}", credentials, json=body
        )
        return {"environment": _environment(data)}

    def _stop_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        eid = _req_id(params, "environment_id")
        data = self._request(
            "POST",
            f"/projects/{pid}/environments/{eid}/stop",
            credentials,
            json=_body(params, ["force"]),
        )
        return {"environment": _environment(data)}

    def _delete_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        eid = _req_id(params, "environment_id")
        self._request("DELETE", f"/projects/{pid}/environments/{eid}", credentials)
        return {"deleted": True, "environment_id": int(eid)}

    def _list_deployments(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(
            params,
            [
                "environment",
                "status",
                "order_by",
                "sort",
                "updated_after",
                "updated_before",
            ],
        )
        data = self._request(
            "GET", f"/projects/{pid}/deployments", credentials, params=query
        )
        return {"deployments": [_deployment(d) for d in (data or [])]}

    def _get_deployment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        did = _req_id(params, "deployment_id")
        data = self._request("GET", f"/projects/{pid}/deployments/{did}", credentials)
        return {"deployment": _deployment(data)}

    def _create_deployment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {
            "environment": _req(params, "environment"),
            "sha": _req(params, "sha"),
            "ref": _req(params, "ref"),
            "tag": bool(params.get("tag", False)),
            "status": _req(params, "status"),
        }
        data = self._request(
            "POST", f"/projects/{pid}/deployments", credentials, json=body
        )
        return {"deployment": _deployment(data)}

    def _update_deployment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        did = _req_id(params, "deployment_id")
        body = {"status": _req(params, "status")}
        data = self._request(
            "PUT", f"/projects/{pid}/deployments/{did}", credentials, json=body
        )
        return {"deployment": _deployment(data)}

    # --- Runners ------------------------------------------------------------

    def _list_project_runners(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, ["type", "status", "paused", "tag_list"])
        data = self._request(
            "GET", f"/projects/{pid}/runners", credentials, params=query
        )
        return {"runners": [_runner(r) for r in (data or [])]}

    def _list_runners(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ["type", "status", "paused", "tag_list"])
        data = self._request("GET", "/runners", credentials, params=query)
        return {"runners": [_runner(r) for r in (data or [])]}

    def _get_runner(self, params: dict, credentials: dict) -> dict:
        runner_id = _req_id(params, "runner_id")
        data = self._request("GET", f"/runners/{runner_id}", credentials)
        out = _runner(data)
        out.update(
            {
                "tag_list": data.get("tag_list", []),
                "run_untagged": data.get("run_untagged"),
                "locked": data.get("locked"),
                "maximum_timeout": data.get("maximum_timeout"),
                "contacted_at": data.get("contacted_at"),
                "projects": [
                    {
                        "id": p.get("id"),
                        "path_with_namespace": p.get("path_with_namespace"),
                    }
                    for p in (data.get("projects") or [])
                ],
            }
        )
        return {"runner": out}

    # --- Releases (write) and release links --------------------------------

    def _release_path(self, params: dict) -> str:
        pid = _require_project_id(params)
        tag = _seg(params.get("tag_name"), "tag_name")
        return f"/projects/{pid}/releases/{tag}"

    def _update_release(self, params: dict, credentials: dict) -> dict:
        path = self._release_path(params)
        body = _body(params, ["name", "description", "released_at"])
        if params.get("milestones") is not None:
            body["milestones"] = params["milestones"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", path, credentials, json=body)
        return {"release": _release_summary(data, include_body=True)}

    def _delete_release(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._release_path(params), credentials)
        return {"deleted": True, "tag_name": params["tag_name"]}

    def _list_release_links(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._release_path(params)}/assets/links",
            credentials,
            params=_query(params, []),
        )
        return {"links": [_release_link(lnk) for lnk in (data or [])]}

    def _create_release_link(self, params: dict, credentials: dict) -> dict:
        body = {"name": _req(params, "name"), "url": _req(params, "url")}
        body.update(_body(params, ["direct_asset_path", "link_type"]))
        data = self._request(
            "POST",
            f"{self._release_path(params)}/assets/links",
            credentials,
            json=body,
        )
        return {"link": _release_link(data)}

    def _update_release_link(self, params: dict, credentials: dict) -> dict:
        link_id = _req_id(params, "link_id")
        body = _body(params, ["name", "url", "direct_asset_path", "link_type"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"{self._release_path(params)}/assets/links/{link_id}",
            credentials,
            json=body,
        )
        return {"link": _release_link(data)}

    def _delete_release_link(self, params: dict, credentials: dict) -> dict:
        link_id = _req_id(params, "link_id")
        self._request(
            "DELETE",
            f"{self._release_path(params)}/assets/links/{link_id}",
            credentials,
        )
        return {"deleted": True, "link_id": int(link_id)}

    def _list_group_releases(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/releases",
            credentials,
            params=_query(params, ["sort", "simple"]),
        )
        return {"releases": [_release_summary(r) for r in (data or [])]}

    # --- Wikis --------------------------------------------------------------

    def _list_wiki_pages(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        data = self._request(
            "GET",
            f"{base}/wikis",
            credentials,
            params=_query(params, ["with_content"], paged=False),
        )
        return {"pages": [_wiki_page(w) for w in (data or [])]}

    def _get_wiki_page(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        slug = _seg(params.get("slug"), "slug")
        query = _query(params, ["version", "render_html"], paged=False)
        data = self._request("GET", f"{base}/wikis/{slug}", credentials, params=query)
        return {"page": _wiki_page(data)}

    def _create_wiki_page(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        body = {"title": _req(params, "title"), "content": _req(params, "content")}
        body.update(_body(params, ["format"]))
        data = self._request("POST", f"{base}/wikis", credentials, json=body)
        return {"page": _wiki_page(data)}

    def _update_wiki_page(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        slug = _seg(params.get("slug"), "slug")
        body = _body(params, ["title", "content", "format"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", f"{base}/wikis/{slug}", credentials, json=body)
        return {"page": _wiki_page(data)}

    def _delete_wiki_page(
        self, params: dict, credentials: dict, kind: str = "projects"
    ) -> dict:
        base = self._owner_base(params, kind)
        slug = _seg(params.get("slug"), "slug")
        self._request("DELETE", f"{base}/wikis/{slug}", credentials)
        return {"deleted": True, "slug": params["slug"]}

    # --- Snippets (write, files, project snippets) -------------------------

    def _update_snippet(self, params: dict, credentials: dict) -> dict:
        snippet_id = _req_id(params, "snippet_id")
        body = _body(params, ["title", "description", "visibility", "files"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", f"/snippets/{snippet_id}", credentials, json=body)
        return {"snippet": _snippet_summary(data, include_body=True)}

    def _get_snippet_file(self, params: dict, credentials: dict) -> dict:
        snippet_id = _req_id(params, "snippet_id")
        ref = _seg(params.get("ref") or "HEAD", "ref")
        file_path = _seg(params.get("file_path"), "file_path")
        text = self._request_text(
            "GET", f"/snippets/{snippet_id}/files/{ref}/{file_path}/raw", credentials
        )
        return {"file_path": params["file_path"], "content": text}

    def _list_public_snippets(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ["created_after", "created_before"])
        data = self._request("GET", "/snippets/public", credentials, params=query)
        return {"snippets": [_snippet_summary(s) for s in (data or [])]}

    def _list_project_snippets(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET", f"/projects/{pid}/snippets", credentials, params=_query(params, [])
        )
        return {"snippets": [_snippet_summary(s) for s in (data or [])]}

    def _get_project_snippet(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        snippet_id = _req_id(params, "snippet_id")
        data = self._request(
            "GET", f"/projects/{pid}/snippets/{snippet_id}", credentials
        )
        return {"snippet": _snippet_summary(data, include_body=True)}

    def _create_project_snippet(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"title": _req(params, "title"), "files": _req(params, "files")}
        body.update(_body(params, ["description", "visibility"]))
        data = self._request(
            "POST", f"/projects/{pid}/snippets", credentials, json=body
        )
        return {"snippet": _snippet_summary(data, include_body=True)}

    def _update_project_snippet(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        snippet_id = _req_id(params, "snippet_id")
        body = _body(params, ["title", "description", "visibility", "files"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"/projects/{pid}/snippets/{snippet_id}", credentials, json=body
        )
        return {"snippet": _snippet_summary(data, include_body=True)}

    def _delete_project_snippet(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        snippet_id = _req_id(params, "snippet_id")
        self._request("DELETE", f"/projects/{pid}/snippets/{snippet_id}", credentials)
        return {"deleted": True, "snippet_id": int(snippet_id)}

    # --- To-dos -------------------------------------------------------------

    def _list_todos(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params, ["action", "author_id", "project_id", "group_id", "state", "type"]
        )
        data = self._request("GET", "/todos", credentials, params=query)
        return {"todos": [_todo_summary(t) for t in (data or [])]}

    def _create_todo(self, params: dict, credentials: dict) -> dict:
        kind = _awardable_kind(params, allowed=("issues", "merge_requests"))
        data = self._request(
            "POST", f"{_noteable_path(params, kind)}/todo", credentials
        )
        return {"todo": _todo_summary(data or {})}

    def _mark_todo_done(self, params: dict, credentials: dict) -> dict:
        todo_id = _req_id(params, "todo_id")
        data = self._request("POST", f"/todos/{todo_id}/mark_as_done", credentials)
        return {"todo": _todo_summary(data or {})}

    def _mark_all_todos_done(self, params: dict, credentials: dict) -> dict:
        self._request("POST", "/todos/mark_as_done", credentials)
        return {"done": True}

    # --- Emoji reactions ----------------------------------------------------

    def _list_award_emoji(self, params: dict, credentials: dict) -> dict:
        kind = _awardable_kind(params)
        data = self._request(
            "GET",
            f"{_noteable_path(params, kind)}/award_emoji",
            credentials,
            params=_query(params, []),
        )
        return {"award_emoji": [_award_emoji(a) for a in (data or [])]}

    def _create_award_emoji(self, params: dict, credentials: dict) -> dict:
        kind = _awardable_kind(params)
        data = self._request(
            "POST",
            f"{_noteable_path(params, kind)}/award_emoji",
            credentials,
            json={"name": _req(params, "name")},
        )
        return {"award_emoji": _award_emoji(data)}

    def _delete_award_emoji(self, params: dict, credentials: dict) -> dict:
        kind = _awardable_kind(params)
        award_id = _req_id(params, "award_id")
        self._request(
            "DELETE",
            f"{_noteable_path(params, kind)}/award_emoji/{award_id}",
            credentials,
        )
        return {"deleted": True, "award_id": int(award_id)}

    # --- Account utilities --------------------------------------------------

    def _render_markdown(self, params: dict, credentials: dict) -> dict:
        body = {"text": _req(params, "text")}
        body.update(_body(params, ["gfm", "project"]))
        data = self._request("POST", "/markdown", credentials, json=body)
        return {"html": (data or {}).get("html")}

    def _get_metadata(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/metadata", credentials)
        return {
            "version": data.get("version"),
            "revision": data.get("revision"),
            "enterprise": data.get("enterprise"),
            "kas": data.get("kas"),
        }

    def _get_user_status(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user/status", credentials)
        return {"status": _user_status(data)}

    def _set_user_status(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ["emoji", "message", "availability", "clear_status_after"])
        data = self._request("PUT", "/user/status", credentials, json=body)
        return {"status": _user_status(data)}

    def _list_my_ssh_keys(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/user/keys", credentials, params=_query(params, [])
        )
        return {
            "keys": [
                {
                    "id": k.get("id"),
                    "title": k.get("title"),
                    "key": k.get("key"),
                    "usage_type": k.get("usage_type"),
                    "created_at": k.get("created_at"),
                    "expires_at": k.get("expires_at"),
                }
                for k in (data or [])
            ]
        }

    def _list_topics(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/topics", credentials, params=_query(params, ["search"])
        )
        return {
            "topics": [
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "title": t.get("title"),
                    "description": t.get("description"),
                    "total_projects_count": t.get("total_projects_count"),
                }
                for t in (data or [])
            ]
        }

    # --- Subscriptions and resource events ---------------------------------

    def _set_subscription(
        self, params: dict, credentials: dict, kind: str, action: str
    ) -> dict:
        data = self._request(
            "POST",
            f"{_noteable_path(params, kind)}/{action}",
            credentials,
            extra_ok_statuses=[304],
        )
        return {
            "subscribed": action == "subscribe",
            "changed": bool(data),
            "iid": int(_req_id(params, "iid")),
        }

    def _set_label_subscription(
        self, params: dict, credentials: dict, action: str
    ) -> dict:
        pid = _require_project_id(params)
        label = _seg(params.get("label_id"), "label_id")
        data = self._request(
            "POST",
            f"/projects/{pid}/labels/{label}/{action}",
            credentials,
            extra_ok_statuses=[304],
        )
        out = _label_summary(data) if data else {"name": params["label_id"]}
        out["subscribed"] = action == "subscribe"
        return {"label": out}

    def _list_resource_events(self, params: dict, credentials: dict, kind: str) -> dict:
        event_type = _req(params, "event_type")
        if event_type not in _RESOURCE_EVENT_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"event_type must be one of: {', '.join(_RESOURCE_EVENT_TYPES)}",
            )
        data = self._request(
            "GET",
            f"{_noteable_path(params, kind)}/resource_{event_type}_events",
            credentials,
            params=_query(params, []),
        )
        return {"events": [_resource_event(e) for e in (data or [])]}

    def _reset_time(
        self, params: dict, credentials: dict, kind: str, action: str
    ) -> dict:
        data = self._request(
            "POST", f"{_noteable_path(params, kind)}/{action}", credentials
        )
        return {"time_stats": _time_stats(data)}

    # --- Merge request context commits, versions, dependencies -------------

    def _list_context_commits(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/context_commits",
            credentials,
        )
        return {"commits": [_commit_summary(c) for c in (data or [])]}

    def _add_context_commits(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            f"{_noteable_path(params, 'merge_requests')}/context_commits",
            credentials,
            json={"commits": _req(params, "commits")},
        )
        return {"commits": [_commit_summary(c) for c in (data or [])]}

    def _remove_context_commits(self, params: dict, credentials: dict) -> dict:
        commits = _req(params, "commits")
        self._request(
            "DELETE",
            f"{_noteable_path(params, 'merge_requests')}/context_commits",
            credentials,
            json={"commits": commits},
        )
        return {"removed": True, "commits": commits}

    def _list_mr_versions(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/versions",
            credentials,
            params=_query(params, []),
        )
        return {"versions": [_mr_version(v) for v in (data or [])]}

    def _get_mr_version(self, params: dict, credentials: dict) -> dict:
        version_id = _req_id(params, "version_id")
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/versions/{version_id}",
            credentials,
        )
        out = _mr_version(data)
        out["commits"] = [_commit_summary(c) for c in (data.get("commits") or [])]
        out["diffs"] = [_diff_summary(d) for d in (data.get("diffs") or [])]
        return {"version": out}

    def _list_mr_dependencies(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{_noteable_path(params, 'merge_requests')}/blocks", credentials
        )
        return {"dependencies": [_mr_dependency(b) for b in (data or [])]}

    def _create_mr_dependency(self, params: dict, credentials: dict) -> dict:
        blocking = int(_req_id(params, "blocking_merge_request_id"))
        data = self._request(
            "POST",
            f"{_noteable_path(params, 'merge_requests')}/blocks",
            credentials,
            params={"blocking_merge_request_id": blocking},
        )
        return {"dependency": _mr_dependency(data)}

    def _delete_mr_dependency(self, params: dict, credentials: dict) -> dict:
        block_id = _req_id(params, "block_id")
        self._request(
            "DELETE",
            f"{_noteable_path(params, 'merge_requests')}/blocks/{block_id}",
            credentials,
        )
        return {"deleted": True, "block_id": int(block_id)}

    def _reset_mr_approvals(self, params: dict, credentials: dict) -> dict:
        self._request(
            "PUT",
            f"{_noteable_path(params, 'merge_requests')}/reset_approvals",
            credentials,
        )
        return {"reset": True, "iid": int(_req_id(params, "iid"))}

    # --- Approval settings and rules ---------------------------------------

    def _get_approval_settings(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/approvals", credentials)
        return {"settings": _pick(data, _APPROVAL_SETTING_FIELDS)}

    def _update_approval_settings(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = _body(params, _APPROVAL_SETTING_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "POST", f"/projects/{pid}/approvals", credentials, json=body
        )
        return {"settings": _pick(data, _APPROVAL_SETTING_FIELDS)}

    def _approval_rules_base(self, params: dict, kind: str) -> str:
        if kind == "merge_requests":
            return f"{_noteable_path(params, kind)}/approval_rules"
        return f"/projects/{_require_project_id(params)}/approval_rules"

    def _list_approval_rules(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            self._approval_rules_base(params, kind),
            credentials,
            params=_query(params, []),
        )
        return {"rules": [_approval_rule(r) for r in (data or [])]}

    def _get_project_approval_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _req_id(params, "approval_rule_id")
        data = self._request(
            "GET",
            f"{self._approval_rules_base(params, 'projects')}/{rule_id}",
            credentials,
        )
        return {"rule": _approval_rule(data)}

    def _create_approval_rule(self, params: dict, credentials: dict, kind: str) -> dict:
        body = {
            "name": _req(params, "name"),
            "approvals_required": int(_req(params, "approvals_required")),
        }
        body.update(_body(params, _APPROVAL_RULE_FIELDS))
        data = self._request(
            "POST", self._approval_rules_base(params, kind), credentials, json=body
        )
        return {"rule": _approval_rule(data)}

    def _update_approval_rule(self, params: dict, credentials: dict, kind: str) -> dict:
        rule_id = _req_id(params, "approval_rule_id")
        body = _body(params, ["name", "approvals_required", *_APPROVAL_RULE_FIELDS])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"{self._approval_rules_base(params, kind)}/{rule_id}",
            credentials,
            json=body,
        )
        return {"rule": _approval_rule(data)}

    def _delete_approval_rule(self, params: dict, credentials: dict, kind: str) -> dict:
        rule_id = _req_id(params, "approval_rule_id")
        self._request(
            "DELETE",
            f"{self._approval_rules_base(params, kind)}/{rule_id}",
            credentials,
        )
        return {"deleted": True, "approval_rule_id": int(rule_id)}

    # --- Commit discussions and project snippet notes ----------------------

    def _list_commit_discussions(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        data = self._request(
            "GET",
            f"/projects/{pid}/repository/commits/{sha}/discussions",
            credentials,
            params=_query(params, []),
        )
        return {"discussions": [_discussion(d) for d in (data or [])]}

    def _create_commit_discussion(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        sha = _seg(params.get("sha"), "sha")
        body = {"body": _req(params, "body")}
        body.update(_body(params, ["position"]))
        data = self._request(
            "POST",
            f"/projects/{pid}/repository/commits/{sha}/discussions",
            credentials,
            json=body,
        )
        return {"discussion": _discussion(data)}

    def _snippet_notes_base(self, params: dict) -> str:
        pid = _require_project_id(params)
        return f"/projects/{pid}/snippets/{_req_id(params, 'snippet_id')}/notes"

    def _list_snippet_notes(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._snippet_notes_base(params),
            credentials,
            params=_query(params, ["sort", "order_by"]),
        )
        return {"notes": [_note_detail(n) for n in (data or [])]}

    def _create_snippet_note(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            self._snippet_notes_base(params),
            credentials,
            json={"body": _req(params, "body")},
        )
        return {"note": _note_detail(data)}

    def _update_snippet_note(self, params: dict, credentials: dict) -> dict:
        note_id = _req_id(params, "note_id")
        data = self._request(
            "PUT",
            f"{self._snippet_notes_base(params)}/{note_id}",
            credentials,
            json={"body": _req(params, "body")},
        )
        return {"note": _note_detail(data)}

    def _delete_snippet_note(self, params: dict, credentials: dict) -> dict:
        note_id = _req_id(params, "note_id")
        self._request(
            "DELETE", f"{self._snippet_notes_base(params)}/{note_id}", credentials
        )
        return {"deleted": True, "note_id": int(note_id)}

    # --- Issue boards and iterations ---------------------------------------

    def _board_base(self, params: dict, kind: str) -> str:
        return f"{self._owner_base(params, kind)}/boards"

    def _list_boards(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            self._board_base(params, kind),
            credentials,
            params=_query(params, []),
        )
        return {"boards": [_board(b) for b in (data or [])]}

    def _get_board(self, params: dict, credentials: dict, kind: str) -> dict:
        board_id = _req_id(params, "board_id")
        data = self._request(
            "GET", f"{self._board_base(params, kind)}/{board_id}", credentials
        )
        return {"board": _board(data)}

    def _create_board(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "POST",
            self._board_base(params, kind),
            credentials,
            json={"name": _req(params, "name")},
        )
        return {"board": _board(data)}

    def _update_board(self, params: dict, credentials: dict, kind: str) -> dict:
        board_id = _req_id(params, "board_id")
        body = _body(params, _BOARD_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"{self._board_base(params, kind)}/{board_id}",
            credentials,
            json=body,
        )
        return {"board": _board(data)}

    def _delete_board(self, params: dict, credentials: dict, kind: str) -> dict:
        board_id = _req_id(params, "board_id")
        self._request(
            "DELETE", f"{self._board_base(params, kind)}/{board_id}", credentials
        )
        return {"deleted": True, "board_id": int(board_id)}

    def _list_board_lists(self, params: dict, credentials: dict, kind: str) -> dict:
        board_id = _req_id(params, "board_id")
        data = self._request(
            "GET",
            f"{self._board_base(params, kind)}/{board_id}/lists",
            credentials,
            params=_query(params, []),
        )
        return {"lists": [_board_list(lst) for lst in (data or [])]}

    def _create_board_list(self, params: dict, credentials: dict, kind: str) -> dict:
        board_id = _req_id(params, "board_id")
        body = _body(params, _BOARD_LIST_TARGETS)
        if len(body) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                f"exactly one of {', '.join(_BOARD_LIST_TARGETS)} is required",
            )
        data = self._request(
            "POST",
            f"{self._board_base(params, kind)}/{board_id}/lists",
            credentials,
            json=body,
        )
        return {"list": _board_list(data)}

    def _update_board_list(self, params: dict, credentials: dict, kind: str) -> dict:
        board_id = _req_id(params, "board_id")
        list_id = _req_id(params, "list_id")
        data = self._request(
            "PUT",
            f"{self._board_base(params, kind)}/{board_id}/lists/{list_id}",
            credentials,
            json={"position": int(_req(params, "position"))},
        )
        return {"list": _board_list(data)}

    def _delete_board_list(self, params: dict, credentials: dict, kind: str) -> dict:
        board_id = _req_id(params, "board_id")
        list_id = _req_id(params, "list_id")
        self._request(
            "DELETE",
            f"{self._board_base(params, kind)}/{board_id}/lists/{list_id}",
            credentials,
        )
        return {"deleted": True, "list_id": int(list_id)}

    def _list_iterations(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/iterations",
            credentials,
            params=_query(params, ["state", "search", "include_ancestors"]),
        )
        return {"iterations": [_iteration(i) for i in (data or [])]}

    # --- Badges, push rules, invitations, access requests ------------------

    def _list_badges(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/badges",
            credentials,
            params=_query(params, ["name"]),
        )
        return {"badges": [_badge(b) for b in (data or [])]}

    def _get_badge(self, params: dict, credentials: dict, kind: str) -> dict:
        badge_id = _req_id(params, "badge_id")
        data = self._request(
            "GET", f"{self._owner_base(params, kind)}/badges/{badge_id}", credentials
        )
        return {"badge": _badge(data)}

    def _create_badge(self, params: dict, credentials: dict, kind: str) -> dict:
        body = {
            "link_url": _req(params, "link_url"),
            "image_url": _req(params, "image_url"),
        }
        body.update(_body(params, ["name"]))
        data = self._request(
            "POST", f"{self._owner_base(params, kind)}/badges", credentials, json=body
        )
        return {"badge": _badge(data)}

    def _update_badge(self, params: dict, credentials: dict, kind: str) -> dict:
        badge_id = _req_id(params, "badge_id")
        body = _body(params, ["link_url", "image_url", "name"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"{self._owner_base(params, kind)}/badges/{badge_id}",
            credentials,
            json=body,
        )
        return {"badge": _badge(data)}

    def _delete_badge(self, params: dict, credentials: dict, kind: str) -> dict:
        badge_id = _req_id(params, "badge_id")
        self._request(
            "DELETE", f"{self._owner_base(params, kind)}/badges/{badge_id}", credentials
        )
        return {"deleted": True, "badge_id": int(badge_id)}

    def _fetch_push_rule(self, base: str, credentials: dict, kind: str):
        try:
            return self._request("GET", base, credentials)
        except ExecutionError as exc:
            # Groups answer 404 when no rule exists; projects answer 200 null.
            if kind == "groups" and exc.code == NOT_FOUND:
                return None
            raise

    def _get_push_rules(self, params: dict, credentials: dict, kind: str) -> dict:
        base = f"{self._owner_base(params, kind)}/push_rule"
        data = self._fetch_push_rule(base, credentials, kind)
        return {"push_rules": _pick(data, ["id", *_PUSH_RULE_FIELDS]) if data else None}

    def _set_push_rules(self, params: dict, credentials: dict, kind: str) -> dict:
        base = f"{self._owner_base(params, kind)}/push_rule"
        body = _body(params, _PUSH_RULE_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one push rule is required")
        existing = self._fetch_push_rule(base, credentials, kind)
        method = "PUT" if existing else "POST"
        data = self._request(method, base, credentials, json=body)
        return {"push_rules": _pick(data, ["id", *_PUSH_RULE_FIELDS])}

    def _delete_push_rules(self, params: dict, credentials: dict, kind: str) -> dict:
        self._request(
            "DELETE", f"{self._owner_base(params, kind)}/push_rule", credentials
        )
        return {"deleted": True}

    def _list_invitations(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/invitations",
            credentials,
            params=_query(params, ["query"]),
        )
        return {"invitations": [_invitation(i) for i in (data or [])]}

    def _create_invitation(self, params: dict, credentials: dict, kind: str) -> dict:
        body = _body(params, ["email", "user_id"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "email or user_id is required")
        body["access_level"] = int(_req(params, "access_level"))
        body.update(_body(params, ["expires_at"]))
        data = self._request(
            "POST",
            f"{self._owner_base(params, kind)}/invitations",
            credentials,
            json=body,
        )
        return {"status": data.get("status"), "message": data.get("message")}

    def _update_invitation(self, params: dict, credentials: dict, kind: str) -> dict:
        email = _seg(params.get("email"), "email")
        body = _body(params, ["access_level", "expires_at"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"{self._owner_base(params, kind)}/invitations/{email}",
            credentials,
            json=body,
        )
        return {"invitation": _invitation(data)}

    def _delete_invitation(self, params: dict, credentials: dict, kind: str) -> dict:
        email = _seg(params.get("email"), "email")
        self._request(
            "DELETE",
            f"{self._owner_base(params, kind)}/invitations/{email}",
            credentials,
        )
        return {"deleted": True, "email": params["email"]}

    def _list_access_requests(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/access_requests",
            credentials,
            params=_query(params, []),
        )
        return {"access_requests": [_access_request(r) for r in (data or [])]}

    def _request_access(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "POST", f"{self._owner_base(params, kind)}/access_requests", credentials
        )
        return {"access_request": _access_request(data)}

    def _approve_access_request(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        user_id = _req_id(params, "user_id")
        data = self._request(
            "PUT",
            f"{self._owner_base(params, kind)}/access_requests/{user_id}/approve",
            credentials,
            json=_body(params, ["access_level"]),
        )
        return {"member": _member_summary(data)}

    def _deny_access_request(self, params: dict, credentials: dict, kind: str) -> dict:
        user_id = _req_id(params, "user_id")
        self._request(
            "DELETE",
            f"{self._owner_base(params, kind)}/access_requests/{user_id}",
            credentials,
        )
        return {"denied": True, "user_id": int(user_id)}

    # --- Notification settings and audit events ----------------------------

    def _notification_path(self, params: dict, kind: str) -> str:
        if kind == "global":
            return "/notification_settings"
        return f"{self._owner_base(params, kind)}/notification_settings"

    def _get_notification_settings(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        data = self._request("GET", self._notification_path(params, kind), credentials)
        return {"settings": _notification_settings(data)}

    def _update_notification_settings(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        keys = ["level", *_NOTIFICATION_EVENTS]
        if kind == "global":
            keys.append("notification_email")
        body = _body(params, keys)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", self._notification_path(params, kind), credentials, json=body
        )
        return {"settings": _notification_settings(data)}

    def _list_audit_events(self, params: dict, credentials: dict, kind: str) -> dict:
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/audit_events",
            credentials,
            params=_query(params, ["created_after", "created_before"]),
        )
        return {"events": [_audit_event(e) for e in (data or [])]}

    # --- Group sharing, transfer, restore ----------------------------------

    def _share_group(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        body = {
            "group_id": int(_req_id(params, "shared_with_group_id")),
            "group_access": int(_req(params, "group_access")),
        }
        body.update(_body(params, ["expires_at"]))
        data = self._request("POST", f"/groups/{gid}/share", credentials, json=body)
        return {"group": _group_summary(data, include_detail=True)}

    def _unshare_group(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        other = _req_id(params, "shared_with_group_id")
        self._request("DELETE", f"/groups/{gid}/share/{other}", credentials)
        return {"unshared": True, "shared_with_group_id": int(other)}

    def _transfer_group(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        body = {}
        if params.get("new_parent_group_id"):
            body["group_id"] = int(_req_id(params, "new_parent_group_id"))
        data = self._request("POST", f"/groups/{gid}/transfer", credentials, json=body)
        return {"group": _group_summary(data, include_detail=True)}

    def _restore_group(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request("POST", f"/groups/{gid}/restore", credentials)
        return {"group": _group_summary(data, include_detail=True)}

    def _restore_project(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("POST", f"/projects/{pid}/restore", credentials)
        return {"project": _project_summary(data)}

    def _list_group_shared_projects(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/projects/shared",
            credentials,
            params=_query(params, ["search", "archived"]),
        )
        return {"projects": [_project_summary(p) for p in (data or [])]}

    # --- Pipeline and schedule extras --------------------------------------

    def _update_pipeline_metadata(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _req_id(params, "pipeline_id")
        data = self._request(
            "PUT",
            f"/projects/{pid}/pipelines/{pipeline_id}/metadata",
            credentials,
            json={"name": _req(params, "name")},
        )
        return {"pipeline": _pipeline_summary(data, include_detail=True)}

    def _get_test_report(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        pipeline_id = _req_id(params, "pipeline_id")
        data = self._request(
            "GET", f"/projects/{pid}/pipelines/{pipeline_id}/test_report", credentials
        )
        out = _pick(
            data,
            [
                "total_time",
                "total_count",
                "success_count",
                "failed_count",
                "skipped_count",
                "error_count",
            ],
        )
        out["test_suites"] = [_test_suite(s) for s in (data.get("test_suites") or [])]
        return out

    def _schedule_base(self, params: dict) -> str:
        pid = _require_project_id(params)
        return f"/projects/{pid}/pipeline_schedules/{_req_id(params, 'schedule_id')}"

    def _take_schedule_ownership(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST", f"{self._schedule_base(params)}/take_ownership", credentials
        )
        return {"schedule": _schedule_summary(data)}

    def _create_schedule_variable(self, params: dict, credentials: dict) -> dict:
        body = {"key": _req(params, "key"), "value": _req(params, "value")}
        body.update(_body(params, ["variable_type"]))
        data = self._request(
            "POST", f"{self._schedule_base(params)}/variables", credentials, json=body
        )
        return {"variable": _variable_summary(data)}

    def _update_schedule_variable(self, params: dict, credentials: dict) -> dict:
        key = _seg(params.get("key"), "key")
        body = {"value": _req(params, "value")}
        body.update(_body(params, ["variable_type"]))
        data = self._request(
            "PUT",
            f"{self._schedule_base(params)}/variables/{key}",
            credentials,
            json=body,
        )
        return {"variable": _variable_summary(data)}

    def _delete_schedule_variable(self, params: dict, credentials: dict) -> dict:
        key = _seg(params.get("key"), "key")
        self._request(
            "DELETE", f"{self._schedule_base(params)}/variables/{key}", credentials
        )
        return {"deleted": True, "key": params["key"]}

    # --- Job artifacts ------------------------------------------------------

    def _get_job_artifact_file(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _req_id(params, "job_id")
        path = _path_segments(params.get("artifact_path"), "artifact_path")
        text = self._request_text(
            "GET", f"/projects/{pid}/jobs/{job_id}/artifacts/{path}", credentials
        )
        return {
            "job_id": int(job_id),
            "artifact_path": params["artifact_path"],
            "content": text,
        }

    def _keep_job_artifacts(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _req_id(params, "job_id")
        data = self._request(
            "POST", f"/projects/{pid}/jobs/{job_id}/artifacts/keep", credentials
        )
        return {"job": _job_summary(data, include_detail=True)}

    def _delete_job_artifacts(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        job_id = _req_id(params, "job_id")
        self._request("DELETE", f"/projects/{pid}/jobs/{job_id}/artifacts", credentials)
        return {"deleted": True, "job_id": int(job_id)}

    def _delete_project_artifacts(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        self._request("DELETE", f"/projects/{pid}/artifacts", credentials)
        return {"scheduled": True}

    # --- Protected environments, freeze periods, resource groups -----------

    def _list_protected_environments(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/protected_environments",
            credentials,
            params=_query(params, []),
        )
        return {"environments": [_protected_environment(e) for e in (data or [])]}

    def _get_protected_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("name"), "name")
        data = self._request(
            "GET", f"/projects/{pid}/protected_environments/{name}", credentials
        )
        return {"environment": _protected_environment(data)}

    def _protect_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {
            "name": _req(params, "name"),
            "deploy_access_levels": _req(params, "deploy_access_levels"),
        }
        body.update(_body(params, ["required_approval_count"]))
        data = self._request(
            "POST", f"/projects/{pid}/protected_environments", credentials, json=body
        )
        return {"environment": _protected_environment(data)}

    def _update_protected_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("name"), "name")
        body = _body(params, ["deploy_access_levels", "required_approval_count"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"/projects/{pid}/protected_environments/{name}",
            credentials,
            json=body,
        )
        return {"environment": _protected_environment(data)}

    def _unprotect_environment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("name"), "name")
        self._request(
            "DELETE", f"/projects/{pid}/protected_environments/{name}", credentials
        )
        return {"unprotected": True, "name": params["name"]}

    def _list_freeze_periods(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/freeze_periods",
            credentials,
            params=_query(params, []),
        )
        return {"freeze_periods": [_freeze_period(f) for f in (data or [])]}

    def _get_freeze_period(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        fid = _req_id(params, "freeze_period_id")
        data = self._request(
            "GET", f"/projects/{pid}/freeze_periods/{fid}", credentials
        )
        return {"freeze_period": _freeze_period(data)}

    def _create_freeze_period(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {
            "freeze_start": _req(params, "freeze_start"),
            "freeze_end": _req(params, "freeze_end"),
        }
        body.update(_body(params, ["cron_timezone"]))
        data = self._request(
            "POST", f"/projects/{pid}/freeze_periods", credentials, json=body
        )
        return {"freeze_period": _freeze_period(data)}

    def _update_freeze_period(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        fid = _req_id(params, "freeze_period_id")
        body = _body(params, ["freeze_start", "freeze_end", "cron_timezone"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"/projects/{pid}/freeze_periods/{fid}", credentials, json=body
        )
        return {"freeze_period": _freeze_period(data)}

    def _delete_freeze_period(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        fid = _req_id(params, "freeze_period_id")
        self._request("DELETE", f"/projects/{pid}/freeze_periods/{fid}", credentials)
        return {"deleted": True, "freeze_period_id": int(fid)}

    def _list_resource_groups(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/resource_groups",
            credentials,
            params=_query(params, []),
        )
        return {"resource_groups": [_resource_group(g) for g in (data or [])]}

    def _get_resource_group(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        key = _seg(params.get("key"), "key")
        data = self._request(
            "GET", f"/projects/{pid}/resource_groups/{key}", credentials
        )
        return {"resource_group": _resource_group(data)}

    def _list_upcoming_jobs(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        key = _seg(params.get("key"), "key")
        data = self._request(
            "GET",
            f"/projects/{pid}/resource_groups/{key}/upcoming_jobs",
            credentials,
            params=_query(params, []),
        )
        return {"jobs": [_job_summary(j) for j in (data or [])]}

    def _update_resource_group(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        key = _seg(params.get("key"), "key")
        data = self._request(
            "PUT",
            f"/projects/{pid}/resource_groups/{key}",
            credentials,
            json={"process_mode": _req(params, "process_mode")},
        )
        return {"resource_group": _resource_group(data)}

    # --- CI job token scope -------------------------------------------------

    def _get_job_token_scope(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/job_token_scope", credentials)
        return {"inbound_enabled": data.get("inbound_enabled")}

    def _update_job_token_scope(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        enabled = _req(params, "enabled")
        self._request(
            "PATCH",
            f"/projects/{pid}/job_token_scope",
            credentials,
            json={"enabled": bool(enabled)},
        )
        return {"inbound_enabled": bool(enabled)}

    def _job_token_allowlist_path(self, params: dict, kind: str) -> str:
        pid = _require_project_id(params)
        name = "groups_allowlist" if kind == "groups" else "allowlist"
        return f"/projects/{pid}/job_token_scope/{name}"

    def _list_job_token_allowlist(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        data = self._request(
            "GET",
            self._job_token_allowlist_path(params, kind),
            credentials,
            params=_query(params, []),
        )
        if kind == "groups":
            return {"groups": [_group_summary(g) for g in (data or [])]}
        return {"projects": [_project_summary(p) for p in (data or [])]}

    def _add_job_token_allowlist(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        key = "target_group_id" if kind == "groups" else "target_project_id"
        target = int(_req_id(params, key))
        self._request(
            "POST",
            self._job_token_allowlist_path(params, kind),
            credentials,
            json={key: target},
        )
        return {"added": True, key: target}

    def _remove_job_token_allowlist(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        key = "target_group_id" if kind == "groups" else "target_project_id"
        target = _req_id(params, key)
        self._request(
            "DELETE",
            f"{self._job_token_allowlist_path(params, kind)}/{target}",
            credentials,
        )
        return {"removed": True, key: int(target)}

    # --- Merge trains -------------------------------------------------------

    def _list_merge_trains(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/merge_trains",
            credentials,
            params=_query(params, ["scope", "sort"]),
        )
        return {"merge_trains": [_merge_train(t) for t in (data or [])]}

    def _get_mr_merge_train(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _req_id(params, "iid")
        data = self._request(
            "GET", f"/projects/{pid}/merge_trains/merge_requests/{iid}", credentials
        )
        return {"merge_train": _merge_train(data)}

    def _add_to_merge_train(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _req_id(params, "iid")
        data = self._request(
            "POST",
            f"/projects/{pid}/merge_trains/merge_requests/{iid}",
            credentials,
            json=_body(params, ["when_pipeline_succeeds", "sha", "squash"]),
        )
        return {"merge_trains": [_merge_train(t) for t in (data or [])]}

    # --- Feature flags ------------------------------------------------------

    def _list_feature_flags(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/feature_flags",
            credentials,
            params=_query(params, ["scope"]),
        )
        return {"feature_flags": [_feature_flag(f) for f in (data or [])]}

    def _get_feature_flag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("feature_flag_name"), "feature_flag_name")
        data = self._request(
            "GET", f"/projects/{pid}/feature_flags/{name}", credentials
        )
        return {"feature_flag": _feature_flag(data)}

    def _create_feature_flag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"name": _req(params, "name"), "version": "new_version_flag"}
        body.update(_body(params, ["description", "active", "strategies"]))
        data = self._request(
            "POST", f"/projects/{pid}/feature_flags", credentials, json=body
        )
        return {"feature_flag": _feature_flag(data)}

    def _update_feature_flag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("feature_flag_name"), "feature_flag_name")
        body = _body(params, ["name", "description", "active", "strategies"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"/projects/{pid}/feature_flags/{name}", credentials, json=body
        )
        return {"feature_flag": _feature_flag(data)}

    def _delete_feature_flag(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        name = _seg(params.get("feature_flag_name"), "feature_flag_name")
        self._request("DELETE", f"/projects/{pid}/feature_flags/{name}", credentials)
        return {"deleted": True, "feature_flag_name": params["feature_flag_name"]}

    def _list_user_lists(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/feature_flags_user_lists",
            credentials,
            params=_query(params, ["search"]),
        )
        return {"user_lists": [_user_list(u) for u in (data or [])]}

    def _get_user_list(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _req_id(params, "iid")
        data = self._request(
            "GET", f"/projects/{pid}/feature_flags_user_lists/{iid}", credentials
        )
        return {"user_list": _user_list(data)}

    def _create_user_list(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"name": _req(params, "name"), "user_xids": _req(params, "user_xids")}
        data = self._request(
            "POST", f"/projects/{pid}/feature_flags_user_lists", credentials, json=body
        )
        return {"user_list": _user_list(data)}

    def _update_user_list(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _req_id(params, "iid")
        body = _body(params, ["name", "user_xids"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"/projects/{pid}/feature_flags_user_lists/{iid}",
            credentials,
            json=body,
        )
        return {"user_list": _user_list(data)}

    def _delete_user_list(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        iid = _req_id(params, "iid")
        self._request(
            "DELETE", f"/projects/{pid}/feature_flags_user_lists/{iid}", credentials
        )
        return {"deleted": True, "iid": int(iid)}

    # --- External status checks ---------------------------------------------

    def _list_status_checks(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/external_status_checks",
            credentials,
            params=_query(params, []),
        )
        return {"status_checks": [_status_check(c) for c in (data or [])]}

    def _create_status_check(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {
            "name": _req(params, "name"),
            "external_url": _req(params, "external_url"),
        }
        body.update(_body(params, ["protected_branch_ids", "shared_secret"]))
        data = self._request(
            "POST", f"/projects/{pid}/external_status_checks", credentials, json=body
        )
        return {"status_check": _status_check(data)}

    def _update_status_check(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        check_id = _req_id(params, "check_id")
        body = _body(
            params, ["name", "external_url", "protected_branch_ids", "shared_secret"]
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"/projects/{pid}/external_status_checks/{check_id}",
            credentials,
            json=body,
        )
        return {"status_check": _status_check(data)}

    def _delete_status_check(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        check_id = _req_id(params, "check_id")
        self._request(
            "DELETE", f"/projects/{pid}/external_status_checks/{check_id}", credentials
        )
        return {"deleted": True, "check_id": int(check_id)}

    def _list_mr_status_checks(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{_noteable_path(params, 'merge_requests')}/status_checks",
            credentials,
        )
        return {
            "status_checks": [
                _pick(c, ["id", "name", "external_url", "status"]) for c in (data or [])
            ]
        }

    def _retry_mr_status_check(self, params: dict, credentials: dict) -> dict:
        check_id = _req_id(params, "check_id")
        self._request(
            "POST",
            f"{_noteable_path(params, 'merge_requests')}/status_checks/{check_id}/retry",
            credentials,
        )
        return {"retried": True, "check_id": int(check_id)}

    # --- Container registry -------------------------------------------------

    def _list_registry_repositories(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/registry/repositories",
            credentials,
            params=_query(params, ["tags", "tags_count"]),
        )
        return {"repositories": [_registry_repository(r) for r in (data or [])]}

    def _get_registry_repository(self, params: dict, credentials: dict) -> dict:
        repo_id = _req_id(params, "repository_id")
        data = self._request(
            "GET",
            f"/registry/repositories/{repo_id}",
            credentials,
            params=_query(params, ["tags", "tags_count", "size"], paged=False),
        )
        return {"repository": _registry_repository(data)}

    def _registry_repo_path(self, params: dict) -> str:
        pid = _require_project_id(params)
        repo_id = _req_id(params, "repository_id")
        return f"/projects/{pid}/registry/repositories/{repo_id}"

    def _delete_registry_repository(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._registry_repo_path(params), credentials)
        return {"scheduled": True, "repository_id": int(params["repository_id"])}

    def _list_registry_tags(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._registry_repo_path(params)}/tags",
            credentials,
            params=_query(params, []),
        )
        return {"tags": [_registry_tag(t) for t in (data or [])]}

    def _get_registry_tag(self, params: dict, credentials: dict) -> dict:
        tag = _seg(params.get("tag_name"), "tag_name")
        data = self._request(
            "GET", f"{self._registry_repo_path(params)}/tags/{tag}", credentials
        )
        return {"tag": _registry_tag(data)}

    def _delete_registry_tag(self, params: dict, credentials: dict) -> dict:
        tag = _seg(params.get("tag_name"), "tag_name")
        self._request(
            "DELETE", f"{self._registry_repo_path(params)}/tags/{tag}", credentials
        )
        return {"deleted": True, "tag_name": params["tag_name"]}

    def _delete_registry_tags_bulk(self, params: dict, credentials: dict) -> dict:
        body = {"name_regex_delete": _req(params, "name_regex_delete")}
        body.update(_body(params, ["name_regex_keep", "keep_n", "older_than"]))
        self._request(
            "DELETE",
            f"{self._registry_repo_path(params)}/tags",
            credentials,
            json=body,
        )
        return {"scheduled": True}

    # --- Packages -----------------------------------------------------------

    def _list_packages(self, params: dict, credentials: dict, kind: str) -> dict:
        keys = [*_PACKAGE_FILTERS]
        if kind == "groups":
            keys.append("exclude_subgroups")
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/packages",
            credentials,
            params=_query(params, keys),
        )
        return {"packages": [_package(p) for p in (data or [])]}

    def _package_path(self, params: dict) -> str:
        pid = _require_project_id(params)
        return f"/projects/{pid}/packages/{_req_id(params, 'package_id')}"

    def _get_package(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._package_path(params), credentials)
        return {"package": _package(data)}

    def _delete_package(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._package_path(params), credentials)
        return {"deleted": True, "package_id": int(params["package_id"])}

    def _list_package_files(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._package_path(params)}/package_files",
            credentials,
            params=_query(params, []),
        )
        return {"files": [_package_file(f) for f in (data or [])]}

    def _delete_package_file(self, params: dict, credentials: dict) -> dict:
        file_id = _req_id(params, "package_file_id")
        self._request(
            "DELETE",
            f"{self._package_path(params)}/package_files/{file_id}",
            credentials,
        )
        return {"deleted": True, "package_file_id": int(file_id)}

    def _list_package_pipelines(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._package_path(params)}/pipelines",
            credentials,
            params=_query(params, []),
        )
        return {"pipelines": [_pipeline_summary(p) for p in (data or [])]}

    # --- Fetch statistics and mirrors ---------------------------------------

    def _get_fetch_statistics(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/statistics", credentials)
        fetches = data.get("fetches") or {}
        return {"fetches": {"total": fetches.get("total"), "days": fetches.get("days")}}

    def _list_remote_mirrors(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/remote_mirrors",
            credentials,
            params=_query(params, []),
        )
        return {"mirrors": [_remote_mirror(m) for m in (data or [])]}

    def _mirror_path(self, params: dict) -> str:
        pid = _require_project_id(params)
        return f"/projects/{pid}/remote_mirrors/{_req_id(params, 'mirror_id')}"

    def _get_remote_mirror(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._mirror_path(params), credentials)
        return {"mirror": _remote_mirror(data)}

    def _create_remote_mirror(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"url": _req(params, "url")}
        body.update(_body(params, _REMOTE_MIRROR_FIELDS))
        data = self._request(
            "POST", f"/projects/{pid}/remote_mirrors", credentials, json=body
        )
        return {"mirror": _remote_mirror(data)}

    def _update_remote_mirror(self, params: dict, credentials: dict) -> dict:
        body = _body(params, _REMOTE_MIRROR_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", self._mirror_path(params), credentials, json=body)
        return {"mirror": _remote_mirror(data)}

    def _delete_remote_mirror(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._mirror_path(params), credentials)
        return {"deleted": True, "mirror_id": int(params["mirror_id"])}

    def _sync_remote_mirror(self, params: dict, credentials: dict) -> dict:
        self._request("POST", f"{self._mirror_path(params)}/sync", credentials)
        return {"started": True, "mirror_id": int(params["mirror_id"])}

    def _get_pull_mirror(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/mirror/pull", credentials)
        return {"mirror": _pull_mirror(data)}

    def _configure_pull_mirror(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = _body(params, _PULL_MIRROR_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"/projects/{pid}/mirror/pull", credentials, json=body
        )
        return {"mirror": _pull_mirror(data)}

    def _start_pull_mirror(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        self._request("POST", f"/projects/{pid}/mirror/pull", credentials)
        return {"started": True}

    # --- GitLab Pages -------------------------------------------------------

    def _get_pages_settings(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/pages", credentials)
        out = _pick(
            data, ["url", "is_unique_domain_enabled", "force_https", "primary_domain"]
        )
        out["deployments"] = [
            _pick(d, ["created_at", "url", "path_prefix", "root_directory"])
            for d in (data.get("deployments") or [])
        ]
        return {"pages": out}

    def _unpublish_pages(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        self._request("DELETE", f"/projects/{pid}/pages", credentials)
        return {"unpublished": True}

    def _list_pages_domains(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/pages/domains",
            credentials,
            params=_query(params, []),
        )
        return {"domains": [_pages_domain(d) for d in (data or [])]}

    def _list_my_pages_domains(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/pages/domains", credentials, params=_query(params, [])
        )
        return {"domains": [_pages_domain(d) for d in (data or [])]}

    def _domain_path(self, params: dict) -> str:
        pid = _require_project_id(params)
        return f"/projects/{pid}/pages/domains/{_seg(params.get('domain'), 'domain')}"

    def _get_pages_domain(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._domain_path(params), credentials)
        return {"domain": _pages_domain(data)}

    def _create_pages_domain(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"domain": _req(params, "domain")}
        body.update(_body(params, _PAGES_DOMAIN_FIELDS))
        data = self._request(
            "POST", f"/projects/{pid}/pages/domains", credentials, json=body
        )
        return {"domain": _pages_domain(data)}

    def _update_pages_domain(self, params: dict, credentials: dict) -> dict:
        body = _body(params, _PAGES_DOMAIN_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", self._domain_path(params), credentials, json=body)
        return {"domain": _pages_domain(data)}

    def _verify_pages_domain(self, params: dict, credentials: dict) -> dict:
        data = self._request("PUT", f"{self._domain_path(params)}/verify", credentials)
        return {"domain": _pages_domain(data)}

    def _delete_pages_domain(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._domain_path(params), credentials)
        return {"deleted": True, "domain": params["domain"]}

    # --- Integrations and error tracking ------------------------------------

    def _list_integrations(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/integrations", credentials)
        return {"integrations": [_integration(i) for i in (data or [])]}

    def _get_integration(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        slug = _seg(params.get("slug"), "slug")
        data = self._request("GET", f"/projects/{pid}/integrations/{slug}", credentials)
        return {"integration": _integration(data, include_properties=True)}

    def _disable_integration(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        slug = _seg(params.get("slug"), "slug")
        self._request("DELETE", f"/projects/{pid}/integrations/{slug}", credentials)
        return {"disabled": True, "slug": params["slug"]}

    def _get_error_tracking(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET", f"/projects/{pid}/error_tracking/settings", credentials
        )
        return {"settings": _error_tracking(data)}

    def _update_error_tracking(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"active": bool(_req(params, "active"))}
        body.update(_body(params, ["integrated"]))
        data = self._request(
            "PATCH",
            f"/projects/{pid}/error_tracking/settings",
            credentials,
            json=body,
        )
        return {"settings": _error_tracking(data)}

    # --- Templates, DORA metrics, dependencies ------------------------------

    def _list_project_templates(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        kind = _template_type(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/templates/{kind}",
            credentials,
            params=_query(params, []),
        )
        return {"templates": [_pick(t, ["key", "name"]) for t in (data or [])]}

    def _get_project_template(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        kind = _template_type(params)
        name = _seg(params.get("name"), "name")
        query = _query(
            params, ["source_template_project_id", "project", "fullname"], paged=False
        )
        data = self._request(
            "GET",
            f"/projects/{pid}/templates/{kind}/{name}",
            credentials,
            params=query,
        )
        return {"template": _pick(data, ["key", "name", "content", "description"])}

    def _get_dora_metrics(self, params: dict, credentials: dict, kind: str) -> dict:
        query = {"metric": _req(params, "metric")}
        query.update(
            _query(params, ["start_date", "end_date", "interval"], paged=False)
        )
        if params.get("environment_tiers"):
            query["environment_tiers[]"] = params["environment_tiers"]
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/dora/metrics",
            credentials,
            params=query,
        )
        return {
            "metric": params["metric"],
            "values": [_pick(v, ["date", "value"]) for v in (data or [])],
        }

    def _list_dependencies(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, [])
        if params.get("package_manager"):
            query["package_manager[]"] = params["package_manager"]
        data = self._request(
            "GET", f"/projects/{pid}/dependencies", credentials, params=query
        )
        return {"dependencies": [_dependency(d) for d in (data or [])]}

    # --- User emails, GPG keys, follows, namespace check --------------------

    def _list_my_emails(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/user/emails", credentials, params=_query(params, [])
        )
        return {
            "emails": [_pick(e, ["id", "email", "confirmed_at"]) for e in (data or [])]
        }

    def _list_my_gpg_keys(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", "/user/gpg_keys", credentials, params=_query(params, [])
        )
        return {"keys": [_pick(k, ["id", "key", "created_at"]) for k in (data or [])]}

    def _set_follow(self, params: dict, credentials: dict, action: str) -> dict:
        user_id = _req_id(params, "user_id")
        data = self._request(
            "POST",
            f"/users/{user_id}/{action}",
            credentials,
            extra_ok_statuses=[304],
        )
        return {
            "following": action == "follow",
            "changed": bool(data),
            "user_id": int(user_id),
        }

    def _list_follows(self, params: dict, credentials: dict, relation: str) -> dict:
        user_id = _req_id(params, "user_id")
        data = self._request(
            "GET",
            f"/users/{user_id}/{relation}",
            credentials,
            params=_query(params, []),
        )
        return {"users": [_user_summary(u) for u in (data or [])]}

    def _check_namespace_exists(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(params.get("namespace"), "namespace")
        data = self._request(
            "GET",
            f"/namespaces/{namespace}/exists",
            credentials,
            params=_query(params, ["parent_id"], paged=False),
        )
        return {"exists": data.get("exists"), "suggests": data.get("suggests", [])}

    # --- Runner management --------------------------------------------------

    def _update_runner(self, params: dict, credentials: dict) -> dict:
        runner_id = _req_id(params, "runner_id")
        body = _body(params, _RUNNER_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", f"/runners/{runner_id}", credentials, json=body)
        return {"runner": _runner(data)}

    def _delete_runner(self, params: dict, credentials: dict) -> dict:
        runner_id = _req_id(params, "runner_id")
        self._request("DELETE", f"/runners/{runner_id}", credentials)
        return {"deleted": True, "runner_id": int(runner_id)}

    def _list_runner_jobs(self, params: dict, credentials: dict) -> dict:
        runner_id = _req_id(params, "runner_id")
        data = self._request(
            "GET",
            f"/runners/{runner_id}/jobs",
            credentials,
            params=_query(params, ["status", "order_by", "sort"]),
        )
        jobs = []
        for j in data or []:
            job = _job_summary(j)
            job["project"] = (j.get("project") or {}).get("path_with_namespace")
            jobs.append(job)
        return {"jobs": jobs}

    def _list_runner_managers(self, params: dict, credentials: dict) -> dict:
        runner_id = _req_id(params, "runner_id")
        data = self._request("GET", f"/runners/{runner_id}/managers", credentials)
        return {"managers": [_runner_manager(m) for m in (data or [])]}

    def _list_group_runners(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        query = _query(params, ["type", "status", "paused", "tag_list"])
        data = self._request("GET", f"/groups/{gid}/runners", credentials, params=query)
        return {"runners": [_runner(r) for r in (data or [])]}

    def _enable_project_runner(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        runner_id = int(_req_id(params, "runner_id"))
        data = self._request(
            "POST",
            f"/projects/{pid}/runners",
            credentials,
            json={"runner_id": runner_id},
        )
        return {"runner": _runner(data)}

    def _disable_project_runner(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        runner_id = _req_id(params, "runner_id")
        self._request("DELETE", f"/projects/{pid}/runners/{runner_id}", credentials)
        return {"disabled": True, "runner_id": int(runner_id)}

    # --- Deployment approvals and environment cleanup ----------------------

    def _delete_deployment(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        did = _req_id(params, "deployment_id")
        self._request("DELETE", f"/projects/{pid}/deployments/{did}", credentials)
        return {"deleted": True, "deployment_id": int(did)}

    def _decide_deployment(self, params: dict, credentials: dict, status: str) -> dict:
        pid = _require_project_id(params)
        did = _req_id(params, "deployment_id")
        body = {"status": status}
        body.update(_body(params, ["comment", "represented_as"]))
        data = self._request(
            "POST",
            f"/projects/{pid}/deployments/{did}/approval",
            credentials,
            json=body,
        )
        return {"approval": _deployment_approval(data)}

    def _list_deployment_mrs(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        did = _req_id(params, "deployment_id")
        data = self._request(
            "GET",
            f"/projects/{pid}/deployments/{did}/merge_requests",
            credentials,
            params=_query(params, ["state"]),
        )
        return {"merge_requests": [_mr_summary(m) for m in (data or [])]}

    def _stop_stale_environments(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "POST",
            f"/projects/{pid}/environments/stop_stale",
            credentials,
            params={"before": _req(params, "before")},
        )
        return {"stopped": True, "message": (data or {}).get("message")}

    def _delete_stopped_environments(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "DELETE",
            f"/projects/{pid}/environments/review_apps",
            credentials,
            params=_query(params, ["before", "limit", "dry_run"], paged=False),
        )
        data = data or {}
        return {
            "scheduled_entries": [
                _environment(e) for e in (data.get("scheduled_entries") or [])
            ],
            "unprocessable_entries": [
                _environment(e) for e in (data.get("unprocessable_entries") or [])
            ],
        }

    # --- Deploy keys (single key and per user) -----------------------------

    def _get_deploy_key(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        key_id = _req_id(params, "key_id")
        data = self._request(
            "GET", f"/projects/{pid}/deploy_keys/{key_id}", credentials
        )
        return {"deploy_key": _deploy_key(data)}

    def _update_deploy_key(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        key_id = _req_id(params, "key_id")
        body = _body(params, ["title", "can_push"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"/projects/{pid}/deploy_keys/{key_id}", credentials, json=body
        )
        return {"deploy_key": _deploy_key(data)}

    def _list_user_deploy_keys(self, params: dict, credentials: dict) -> dict:
        user = _seg(params.get("user_id"), "user_id")
        data = self._request(
            "GET",
            f"/users/{user}/project_deploy_keys",
            credentials,
            params=_query(params, []),
        )
        return {"deploy_keys": [_deploy_key(k) for k in (data or [])]}

    # --- Secure files -------------------------------------------------------

    def _list_secure_files(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/secure_files",
            credentials,
            params=_query(params, []),
        )
        return {"secure_files": [_secure_file(f) for f in (data or [])]}

    def _get_secure_file(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        fid = _req_id(params, "secure_file_id")
        data = self._request("GET", f"/projects/{pid}/secure_files/{fid}", credentials)
        return {"secure_file": _secure_file(data)}

    def _delete_secure_file(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        fid = _req_id(params, "secure_file_id")
        self._request("DELETE", f"/projects/{pid}/secure_files/{fid}", credentials)
        return {"deleted": True, "secure_file_id": int(fid)}

    # --- Kubernetes agents --------------------------------------------------

    def _agent_path(self, params: dict) -> str:
        pid = _require_project_id(params)
        return f"/projects/{pid}/cluster_agents/{_req_id(params, 'agent_id')}"

    def _list_cluster_agents(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/cluster_agents",
            credentials,
            params=_query(params, []),
        )
        return {"agents": [_cluster_agent(a) for a in (data or [])]}

    def _get_cluster_agent(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._agent_path(params), credentials)
        return {"agent": _cluster_agent(data)}

    def _register_cluster_agent(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "POST",
            f"/projects/{pid}/cluster_agents",
            credentials,
            json={"name": _req(params, "name")},
        )
        return {"agent": _cluster_agent(data)}

    def _delete_cluster_agent(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._agent_path(params), credentials)
        return {"deleted": True, "agent_id": int(params["agent_id"])}

    def _list_cluster_agent_tokens(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._agent_path(params)}/tokens",
            credentials,
            params=_query(params, []),
        )
        return {"tokens": [_cluster_agent_token(t) for t in (data or [])]}

    def _revoke_cluster_agent_token(self, params: dict, credentials: dict) -> dict:
        token_id = _req_id(params, "token_id")
        self._request(
            "DELETE", f"{self._agent_path(params)}/tokens/{token_id}", credentials
        )
        return {"revoked": True, "token_id": int(token_id)}

    # --- Single draft notes -------------------------------------------------

    def _draft_note_path(self, params: dict) -> str:
        draft_id = _req_id(params, "draft_note_id")
        return f"{_noteable_path(params, 'merge_requests')}/draft_notes/{draft_id}"

    def _get_draft_note(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._draft_note_path(params), credentials)
        return {"draft_note": _draft_note(data)}

    def _update_draft_note(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ["note", "position"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", self._draft_note_path(params), credentials, json=body
        )
        return {"draft_note": _draft_note(data)}

    def _publish_draft_note(self, params: dict, credentials: dict) -> dict:
        self._request("PUT", f"{self._draft_note_path(params)}/publish", credentials)
        return {"published": True, "draft_note_id": int(params["draft_note_id"])}

    # --- Comment reactions --------------------------------------------------

    def _note_award_path(self, params: dict) -> str:
        kind = _awardable_kind(params)
        note_id = _req_id(params, "note_id")
        return f"{_noteable_path(params, kind)}/notes/{note_id}/award_emoji"

    def _list_note_award_emoji(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._note_award_path(params),
            credentials,
            params=_query(params, []),
        )
        return {"award_emoji": [_award_emoji(a) for a in (data or [])]}

    def _create_note_award_emoji(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            self._note_award_path(params),
            credentials,
            json={"name": _req(params, "name")},
        )
        return {"award_emoji": _award_emoji(data)}

    def _delete_note_award_emoji(self, params: dict, credentials: dict) -> dict:
        award_id = _req_id(params, "award_id")
        self._request(
            "DELETE", f"{self._note_award_path(params)}/{award_id}", credentials
        )
        return {"deleted": True, "award_id": int(award_id)}

    # --- Snippet discussions, issue order, promotions, release evidence ----

    def _snippet_discussions_path(self, params: dict) -> str:
        pid = _require_project_id(params)
        snippet_id = _req_id(params, "snippet_id")
        return f"/projects/{pid}/snippets/{snippet_id}/discussions"

    def _list_snippet_discussions(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._snippet_discussions_path(params),
            credentials,
            params=_query(params, []),
        )
        return {"discussions": [_discussion(d) for d in (data or [])]}

    def _create_snippet_discussion(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            self._snippet_discussions_path(params),
            credentials,
            json={"body": _req(params, "body")},
        )
        return {"discussion": _discussion(data)}

    def _reorder_issue(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ["move_after_id", "move_before_id"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "move_after_id or move_before_id is required"
            )
        data = self._request(
            "PUT",
            f"{_noteable_path(params, 'issues')}/reorder",
            credentials,
            json=body,
        )
        return {"issue": _issue_summary(data or {})}

    def _promote_label(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        label = _seg(params.get("label_id"), "label_id")
        data = self._request(
            "PUT", f"/projects/{pid}/labels/{label}/promote", credentials
        )
        return {"label": _label_summary(data)}

    def _promote_milestone(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        mid = _req_id(params, "milestone_id")
        data = self._request(
            "POST", f"/projects/{pid}/milestones/{mid}/promote", credentials
        )
        return {"milestone": _milestone_summary(data)}

    def _collect_release_evidence(self, params: dict, credentials: dict) -> dict:
        self._request("POST", f"{self._release_path(params)}/evidence", credentials)
        return {"collected": True, "tag_name": params["tag_name"]}

    # --- Group integrations and typed integration setup --------------------

    def _list_group_integrations(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request("GET", f"/groups/{gid}/integrations", credentials)
        return {"integrations": [_integration(i) for i in (data or [])]}

    def _get_group_integration(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        slug = _seg(params.get("slug"), "slug")
        data = self._request("GET", f"/groups/{gid}/integrations/{slug}", credentials)
        return {"integration": _integration(data, include_properties=True)}

    def _disable_group_integration(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        slug = _seg(params.get("slug"), "slug")
        self._request("DELETE", f"/groups/{gid}/integrations/{slug}", credentials)
        return {"disabled": True, "slug": params["slug"]}

    def _integration_setup_handlers(self) -> dict:
        handlers = {}
        for name, (slug, fields, required) in _INTEGRATION_SETUPS.items():
            for prefix, kind in (("", "projects"), ("group_", "groups")):
                handlers[f"gitlab.set_{prefix}{name}_integration"] = partial(
                    self._set_integration,
                    kind=kind,
                    slug=slug,
                    fields=fields,
                    required=required,
                )
        return handlers

    def _set_integration(
        self,
        params: dict,
        credentials: dict,
        kind: str,
        slug: str,
        fields: list,
        required: tuple,
    ) -> dict:
        base = self._owner_base(params, kind)
        body = {key: _req(params, key) for key in required}
        body.update(_body(params, fields))
        data = self._request(
            "PUT", f"{base}/integrations/{slug}", credentials, json=body
        )
        return {"integration": _integration(data, include_properties=True)}

    # --- Group level protected branches and environments -------------------

    def _group_protected_branch_path(self, params: dict) -> str:
        gid = _require_group_id(params)
        return f"/groups/{gid}/protected_branches/{_seg(params.get('name'), 'name')}"

    def _list_group_protected_branches(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/protected_branches",
            credentials,
            params=_query(params, ["search"]),
        )
        return {"protected_branches": [_protected_branch(b) for b in (data or [])]}

    def _get_group_protected_branch(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._group_protected_branch_path(params), credentials
        )
        return {"protected_branch": _protected_branch(data)}

    def _protect_group_branch(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        body = {"name": _req(params, "name")}
        body.update(
            _body(
                params,
                [
                    "push_access_level",
                    "merge_access_level",
                    "unprotect_access_level",
                    "allow_force_push",
                ],
            )
        )
        data = self._request(
            "POST", f"/groups/{gid}/protected_branches", credentials, json=body
        )
        return {"protected_branch": _protected_branch(data)}

    def _update_group_protected_branch(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ["allow_force_push"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH", self._group_protected_branch_path(params), credentials, json=body
        )
        return {"protected_branch": _protected_branch(data)}

    def _unprotect_group_branch(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._group_protected_branch_path(params), credentials)
        return {"unprotected": True, "name": params["name"]}

    def _group_protected_env_path(self, params: dict) -> str:
        gid = _require_group_id(params)
        name = _seg(params.get("name"), "name")
        return f"/groups/{gid}/protected_environments/{name}"

    def _list_group_protected_envs(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/protected_environments",
            credentials,
            params=_query(params, []),
        )
        return {"environments": [_protected_environment(e) for e in (data or [])]}

    def _get_group_protected_env(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._group_protected_env_path(params), credentials)
        return {"environment": _protected_environment(data)}

    def _protect_group_env(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        body = {
            "name": _req(params, "name"),
            "deploy_access_levels": _req(params, "deploy_access_levels"),
        }
        body.update(_body(params, ["required_approval_count"]))
        data = self._request(
            "POST", f"/groups/{gid}/protected_environments", credentials, json=body
        )
        return {"environment": _protected_environment(data)}

    def _update_group_protected_env(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ["deploy_access_levels", "required_approval_count"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", self._group_protected_env_path(params), credentials, json=body
        )
        return {"environment": _protected_environment(data)}

    def _unprotect_group_env(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._group_protected_env_path(params), credentials)
        return {"unprotected": True, "name": params["name"]}

    # --- Package and container protection rules ----------------------------

    def _protection_rules_base(self, params: dict, kind: str) -> str:
        pid = _require_project_id(params)
        return f"/projects/{pid}/{_PROTECTION_RULE_PATHS[kind]}"

    def _list_protection_rules(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        data = self._request(
            "GET",
            self._protection_rules_base(params, kind),
            credentials,
            params=_query(params, []),
        )
        return {"rules": [_protection_rule(r) for r in (data or [])]}

    def _create_protection_rule(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        pattern, *fields = _PROTECTION_RULE_FIELDS[kind]
        body = {pattern: _req(params, pattern)}
        if kind == "packages":
            body["package_type"] = _req(params, "package_type")
        levels = _body(params, fields)
        if not levels:
            raise ExecutionError(
                BAD_REQUEST,
                "minimum_access_level_for_push or minimum_access_level_for_delete "
                "is required",
            )
        body.update(levels)
        data = self._request(
            "POST", self._protection_rules_base(params, kind), credentials, json=body
        )
        return {"rule": _protection_rule(data)}

    def _update_protection_rule(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        key = "package_rule_id" if kind == "packages" else "container_rule_id"
        rule_id = _req_id(params, key)
        body = _body(params, _PROTECTION_RULE_FIELDS[kind])
        if kind == "packages":
            body.update(_body(params, ["package_type"]))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PATCH",
            f"{self._protection_rules_base(params, kind)}/{rule_id}",
            credentials,
            json=body,
        )
        return {"rule": _protection_rule(data)}

    def _delete_protection_rule(
        self, params: dict, credentials: dict, kind: str
    ) -> dict:
        key = "package_rule_id" if kind == "packages" else "container_rule_id"
        rule_id = _req_id(params, key)
        self._request(
            "DELETE",
            f"{self._protection_rules_base(params, kind)}/{rule_id}",
            credentials,
        )
        return {"deleted": True, key: int(rule_id)}

    # --- Personal and resource access token metadata ------------------------

    def _get_current_token(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/personal_access_tokens/self", credentials)
        return {"token": _access_token(data)}

    def _list_personal_tokens(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            "/personal_access_tokens",
            credentials,
            params=_query(params, ["state", "revoked", "search"]),
        )
        return {"access_tokens": [_access_token(t) for t in (data or [])]}

    def _get_personal_token(self, params: dict, credentials: dict) -> dict:
        token_id = _req_id(params, "token_id")
        data = self._request("GET", f"/personal_access_tokens/{token_id}", credentials)
        return {"access_token": _access_token(data)}

    def _revoke_personal_token(self, params: dict, credentials: dict) -> dict:
        token_id = _req_id(params, "token_id")
        self._request("DELETE", f"/personal_access_tokens/{token_id}", credentials)
        return {"revoked": True, "token_id": int(token_id)}

    def _get_access_token(self, params: dict, credentials: dict, kind: str) -> dict:
        token_id = _req_id(params, "token_id")
        data = self._request(
            "GET",
            f"{self._owner_base(params, kind)}/access_tokens/{token_id}",
            credentials,
        )
        return {"access_token": _access_token(data)}

    # --- Custom roles, seats, and pending members --------------------------

    def _list_member_roles(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request("GET", f"/groups/{gid}/member_roles", credentials)
        return {"member_roles": [_member_role(r) for r in (data or [])]}

    def _create_member_role(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        body = {
            "name": _req(params, "name"),
            "base_access_level": _req(params, "base_access_level"),
        }
        body.update(_body(params, ["description"]))
        for permission in params.get("permissions") or []:
            if permission not in _MEMBER_ROLE_PERMISSIONS:
                raise ExecutionError(BAD_REQUEST, f"unknown permission: {permission}")
            body[permission] = True
        data = self._request(
            "POST", f"/groups/{gid}/member_roles", credentials, json=body
        )
        return {"member_role": _member_role(data)}

    def _delete_member_role(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        role_id = _req_id(params, "member_role_id")
        self._request("DELETE", f"/groups/{gid}/member_roles/{role_id}", credentials)
        return {"deleted": True, "member_role_id": int(role_id)}

    def _list_billable_members(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/billable_members",
            credentials,
            params=_query(params, ["search", "sort"]),
        )
        return {"members": [_billable_member(m) for m in (data or [])]}

    def _list_billable_memberships(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        user_id = _req_id(params, "user_id")
        data = self._request(
            "GET",
            f"/groups/{gid}/billable_members/{user_id}/memberships",
            credentials,
            params=_query(params, []),
        )
        return {"memberships": [_billable_membership(m) for m in (data or [])]}

    def _remove_billable_member(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        user_id = _req_id(params, "user_id")
        self._request(
            "DELETE", f"/groups/{gid}/billable_members/{user_id}", credentials
        )
        return {"removed": True, "user_id": int(user_id)}

    def _list_pending_members(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/pending_members",
            credentials,
            params=_query(params, []),
        )
        return {"members": [_pending_member(m) for m in (data or [])]}

    def _approve_pending_member(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        member_id = _req_id(params, "member_id")
        data = self._request(
            "PUT", f"/groups/{gid}/members/{member_id}/approve", credentials
        )
        return {"member": _pending_member(data)}

    def _approve_all_pending_members(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        self._request("POST", f"/groups/{gid}/members/approve_all", credentials)
        return {"approved": True}

    # --- Member and namespace lookups ---------------------------------------

    def _get_member(self, params: dict, credentials: dict, kind: str) -> dict:
        base = self._member_base(params, kind)
        if params.get("include_inherited"):
            base = f"{base}/all"
        user_id = _req_id(params, "user_id")
        data = self._request("GET", f"{base}/{user_id}", credentials)
        return {"member": _member_summary(data)}

    def _list_project_users(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/users",
            credentials,
            params=_query(params, ["search"]),
        )
        return {"users": [_user_summary(u) for u in (data or [])]}

    def _list_project_groups(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = _query(params, ["search", "with_shared", "shared_min_access_level"])
        data = self._request(
            "GET", f"/projects/{pid}/groups", credentials, params=query
        )
        return {"groups": [_group_summary(g) for g in (data or [])]}

    def _list_transfer_locations(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request(
            "GET",
            f"/projects/{pid}/transfer_locations",
            credentials,
            params=_query(params, ["search"]),
        )
        return {"groups": [_group_summary(g) for g in (data or [])]}

    def _list_descendant_groups(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        query = _query(
            params, ["search", "owned", "min_access_level", "order_by", "sort"]
        )
        data = self._request(
            "GET", f"/groups/{gid}/descendant_groups", credentials, params=query
        )
        return {"groups": [_group_summary(g) for g in (data or [])]}

    def _purge_dependency_proxy(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        self._request("DELETE", f"/groups/{gid}/dependency_proxy/cache", credentials)
        return {"scheduled": True}

    # --- Changelogs, submodules, and housekeeping --------------------------

    def _get_changelog(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        query = {"version": _req(params, "version")}
        query.update(_query(params, _CHANGELOG_FIELDS, paged=False))
        data = self._request(
            "GET", f"/projects/{pid}/repository/changelog", credentials, params=query
        )
        return {"notes": (data or {}).get("notes")}

    def _generate_changelog(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        body = {"version": _req(params, "version")}
        body.update(_body(params, [*_CHANGELOG_FIELDS, "branch", "file", "message"]))
        self._request(
            "POST", f"/projects/{pid}/repository/changelog", credentials, json=body
        )
        return {"committed": True, "version": params["version"]}

    def _update_submodule(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        submodule = _seg(params.get("submodule"), "submodule")
        body = {
            "branch": _req(params, "branch"),
            "commit_sha": _req(params, "commit_sha"),
        }
        body.update(_body(params, ["commit_message"]))
        data = self._request(
            "PUT",
            f"/projects/{pid}/repository/submodules/{submodule}",
            credentials,
            json=body,
        )
        return {"commit": _commit_summary(data or {})}

    def _start_housekeeping(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        self._request(
            "POST",
            f"/projects/{pid}/housekeeping",
            credentials,
            json=_body(params, ["task"]),
        )
        return {"started": True}

    # --- Project and group export / import ----------------------------------

    def _schedule_project_export(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        self._request(
            "POST",
            f"/projects/{pid}/export",
            credentials,
            json=_body(params, ["description"]),
        )
        return {"scheduled": True}

    def _get_project_export_status(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/export", credentials)
        out = _pick(data, ["id", "name", "path_with_namespace", "export_status"])
        out["web_url"] = ((data or {}).get("_links") or {}).get("web_url")
        return {"export": out}

    def _get_project_import_status(self, params: dict, credentials: dict) -> dict:
        pid = _require_project_id(params)
        data = self._request("GET", f"/projects/{pid}/import", credentials)
        return {"import": _project_import(data)}

    def _import_project_from_url(self, params: dict, credentials: dict) -> dict:
        url = _req(params, "url")
        if not str(url).startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "url must be an https:// URL")
        body = {"url": url, "path": _req(params, "path")}
        body.update(_body(params, ["name", "namespace", "overwrite"]))
        data = self._request("POST", "/projects/remote-import", credentials, json=body)
        return {"import": _project_import(data)}

    def _schedule_group_export(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        self._request("POST", f"/groups/{gid}/export", credentials)
        return {"scheduled": True}

    # --- Account counts, preferences, and keys ------------------------------

    def _get_my_counts(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user_counts", credentials)
        return {
            "counts": _pick(
                data,
                [
                    "assigned_issues",
                    "assigned_merge_requests",
                    "review_requested_merge_requests",
                    "merge_requests",
                    "todos",
                ],
            )
        }

    def _get_my_preferences(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user/preferences", credentials)
        return {"preferences": _pick(data, _PREFERENCE_FIELDS)}

    def _update_my_preferences(self, params: dict, credentials: dict) -> dict:
        body = _body(params, _PREFERENCE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", "/user/preferences", credentials, json=body)
        return {"preferences": _pick(data, _PREFERENCE_FIELDS)}

    def _add_my_ssh_key(self, params: dict, credentials: dict) -> dict:
        body = {"title": _req(params, "title"), "key": _req(params, "key")}
        body.update(_body(params, ["expires_at", "usage_type"]))
        data = self._request("POST", "/user/keys", credentials, json=body)
        return {"key": _ssh_key(data)}

    def _add_my_gpg_key(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST", "/user/gpg_keys", credentials, json={"key": _req(params, "key")}
        )
        return {"key": _pick(data, ["id", "key", "created_at"])}

    def _add_my_email(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST", "/user/emails", credentials, json={"email": _req(params, "email")}
        )
        return {"email": _pick(data, ["id", "email", "confirmed_at"])}

    def _delete_my_item(self, params: dict, credentials: dict, kind: str) -> dict:
        key = "email_id" if kind == "emails" else "key_id"
        item_id = _req_id(params, key)
        self._request("DELETE", f"/user/{kind}/{item_id}", credentials)
        return {"deleted": True, key: int(item_id)}

    def _list_user_ssh_keys(self, params: dict, credentials: dict) -> dict:
        user = _seg(params.get("user_id"), "user_id")
        data = self._request(
            "GET", f"/users/{user}/keys", credentials, params=_query(params, [])
        )
        return {"keys": [_ssh_key(k) for k in (data or [])]}

    def _list_user_gpg_keys(self, params: dict, credentials: dict) -> dict:
        user_id = _req_id(params, "user_id")
        data = self._request(
            "GET", f"/users/{user_id}/gpg_keys", credentials, params=_query(params, [])
        )
        return {"keys": [_pick(k, ["id", "key", "created_at"]) for k in (data or [])]}

    # --- Epic boards --------------------------------------------------------

    def _epic_board_path(self, params: dict) -> str:
        gid = _require_group_id(params)
        return f"/groups/{gid}/epic_boards/{_req_id(params, 'board_id')}"

    def _list_epic_boards(self, params: dict, credentials: dict) -> dict:
        gid = _require_group_id(params)
        data = self._request(
            "GET",
            f"/groups/{gid}/epic_boards",
            credentials,
            params=_query(params, []),
        )
        return {"boards": [_board(b) for b in (data or [])]}

    def _get_epic_board(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._epic_board_path(params), credentials)
        return {"board": _board(data)}

    def _list_epic_board_lists(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._epic_board_path(params)}/lists",
            credentials,
            params=_query(params, []),
        )
        return {"lists": [_board_list(lst) for lst in (data or [])]}

    # --- GraphQL ------------------------------------------------------------

    def _graphql(self, query: str, variables: dict, credentials: dict) -> dict:
        if not credentials.get("access_token"):
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        base = credentials.get("base_url") or self.base_url
        resp = self.http.request(
            "POST",
            f"{base.rstrip('/')}/api/graphql",
            headers={
                "Authorization": f"Bearer {credentials['access_token']}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            json={"query": query, "variables": variables},
        )
        body = resp.json() if resp.content else {}
        errors = body.get("errors") or []
        if errors:
            message = "; ".join(str(e.get("message", "")) for e in errors)
            raise ExecutionError(
                _graphql_error_code(errors), f"GraphQL error: {message[:500]}"
            )
        return body.get("data") or {}

    def _mutate(self, query: str, variables: dict, field: str, credentials: dict):
        payload = self._graphql(query, variables, credentials).get(field) or {}
        if payload.get("errors"):
            raise ExecutionError(BAD_REQUEST, "; ".join(payload["errors"])[:500])
        return payload

    def _namespace(
        self, params: dict, credentials: dict, selection: str, root=None, **variables
    ):
        kind = _namespace_root(params)
        root = root or kind
        names = ", ".join(f"${k}: {_GRAPHQL_VARIABLE_TYPES[k]}" for k in variables)
        query = (
            f"query($path: ID!{', ' + names if names else ''}) "
            f"{{ ns: {root}(fullPath: $path) {{ {selection} }} }}"
        )
        variables["path"] = _req(params, "namespace_path")
        data = self._graphql(query, variables, credentials)
        ns = data.get("ns")
        if ns is None:
            raise ExecutionError(NOT_FOUND, f"{kind} not found")
        return ns

    # --- Work items ---------------------------------------------------------

    def _list_work_item_types(self, params: dict, credentials: dict) -> dict:
        ns = self._namespace(params, credentials, "workItemTypes { nodes { id name } }")
        nodes = (ns.get("workItemTypes") or {}).get("nodes") or []
        return {"types": [_pick(n, ["id", "name"]) for n in nodes]}

    def _list_work_items(self, params: dict, credentials: dict) -> dict:
        args = _graphql_args(params, ["types", "state", "search", *_CURSOR_ARGS])
        call = ", ".join(f"{k}: ${k}" for k in args)
        selection = (
            f"workItems{f'({call})' if call else ''} "
            f"{{ nodes {{ {_WORK_ITEM_FIELDS} }} pageInfo {{ endCursor hasNextPage }} }}"
        )
        ns = self._namespace(params, credentials, selection, **args)
        conn = ns.get("workItems") or {}
        return {
            "work_items": [_work_item(n) for n in (conn.get("nodes") or [])],
            **_page_info(conn),
        }

    def _get_work_item(self, params: dict, credentials: dict) -> dict:
        iid = str(_req_id(params, "iid"))
        selection = (
            f"workItem(iid: $iid) {{ {_WORK_ITEM_FIELDS} {_WORK_ITEM_WIDGETS} }}"
        )
        # Project has no workItem(iid:) field; Namespace covers projects and groups.
        ns = self._namespace(params, credentials, selection, root="namespace", iid=iid)
        if not ns.get("workItem"):
            raise ExecutionError(NOT_FOUND, "work item not found")
        return {"work_item": _work_item(ns["workItem"], detail=True)}

    def _create_work_item(self, params: dict, credentials: dict) -> dict:
        data = {
            "namespacePath": _req(params, "namespace_path"),
            "workItemTypeId": _gid(params, "work_item_type_id", "WorkItems::Type"),
            "title": _req(params, "title"),
        }
        if params.get("description") is not None:
            data["descriptionWidget"] = {"description": params["description"]}
        if params.get("confidential") is not None:
            data["confidential"] = bool(params["confidential"])
        payload = self._mutate(
            "mutation($input: WorkItemCreateInput!) { workItemCreate(input: $input) "
            f"{{ workItem {{ {_WORK_ITEM_FIELDS} }} errors }} }}",
            {"input": data},
            "workItemCreate",
            credentials,
        )
        return {"work_item": _work_item(payload.get("workItem") or {})}

    def _update_work_item(self, params: dict, credentials: dict) -> dict:
        data = {"id": _gid(params, "work_item_id", "WorkItem")}
        if params.get("title"):
            data["title"] = params["title"]
        if params.get("description") is not None:
            data["descriptionWidget"] = {"description": params["description"]}
        if params.get("state_event"):
            if params["state_event"] not in ("close", "reopen"):
                raise ExecutionError(BAD_REQUEST, "state_event must be close or reopen")
            data["stateEvent"] = params["state_event"].upper()
        if params.get("confidential") is not None:
            data["confidential"] = bool(params["confidential"])
        if len(data) == 1:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        payload = self._mutate(
            "mutation($input: WorkItemUpdateInput!) { workItemUpdate(input: $input) "
            f"{{ workItem {{ {_WORK_ITEM_FIELDS} }} errors }} }}",
            {"input": data},
            "workItemUpdate",
            credentials,
        )
        return {"work_item": _work_item(payload.get("workItem") or {})}

    def _delete_work_item(self, params: dict, credentials: dict) -> dict:
        gid = _gid(params, "work_item_id", "WorkItem")
        self._mutate(
            "mutation($input: WorkItemDeleteInput!) "
            "{ workItemDelete(input: $input) { errors } }",
            {"input": {"id": gid}},
            "workItemDelete",
            credentials,
        )
        return {"deleted": True, "work_item_id": gid}

    def _list_work_item_notes(self, params: dict, credentials: dict) -> dict:
        variables = {"id": _gid(params, "work_item_id", "WorkItem")}
        variables.update(_graphql_args(params, _CURSOR_ARGS))
        call = ", ".join(f"{k}: ${k}" for k in variables if k != "id")
        names = "".join(
            f", ${k}: {_GRAPHQL_VARIABLE_TYPES[k]}" for k in variables if k != "id"
        )
        query = (
            f"query($id: WorkItemID!{names}) {{ workItem(id: $id) {{ widgets {{ "
            "... on WorkItemWidgetNotes { "
            f"discussions{f'({call})' if call else ''} {{ nodes {{ id notes {{ nodes "
            "{ id body internal system createdAt author { username } } } } "
            "pageInfo { endCursor hasNextPage } } } } } }"
        )
        data = self._graphql(query, variables, credentials)
        item = data.get("workItem")
        if item is None:
            raise ExecutionError(NOT_FOUND, "work item not found")
        conn = {}
        for widget in item.get("widgets") or []:
            if "discussions" in (widget or {}):
                conn = widget["discussions"] or {}
        return {
            "discussions": [
                {
                    "id": d.get("id"),
                    "notes": [
                        _graphql_note(n)
                        for n in ((d.get("notes") or {}).get("nodes") or [])
                    ],
                }
                for d in (conn.get("nodes") or [])
            ],
            **_page_info(conn),
        }

    def _create_work_item_note(self, params: dict, credentials: dict) -> dict:
        data = {
            "noteableId": _gid(params, "work_item_id", "WorkItem"),
            "body": _req(params, "body"),
        }
        if params.get("internal") is not None:
            data["internal"] = bool(params["internal"])
        payload = self._mutate(
            "mutation($input: CreateNoteInput!) { createNote(input: $input) "
            "{ note { id body internal system createdAt author { username } } errors } }",
            {"input": data},
            "createNote",
            credentials,
        )
        return {"note": _graphql_note(payload.get("note") or {})}

    # --- Incident timeline events ------------------------------------------

    def _incident_gid(self, params: dict, credentials: dict) -> str:
        data = self._graphql(
            "query($path: ID!, $iid: String!) "
            "{ project(fullPath: $path) { issue(iid: $iid) { id } } }",
            {
                "path": _req(params, "project_path"),
                "iid": _req_id(params, "incident_iid"),
            },
            credentials,
        )
        issue = (data.get("project") or {}).get("issue")
        if not issue:
            raise ExecutionError(NOT_FOUND, "incident not found")
        return issue["id"]

    def _list_timeline_events(self, params: dict, credentials: dict) -> dict:
        incident = self._incident_gid(params, credentials)
        data = self._graphql(
            "query($path: ID!, $incident: IssueID!) { project(fullPath: $path) "
            "{ incidentManagementTimelineEvents(incidentId: $incident) "
            f"{{ nodes {{ {_TIMELINE_EVENT_FIELDS} }} }} }} }}",
            {"path": params["project_path"], "incident": incident},
            credentials,
        )
        conn = (data.get("project") or {}).get("incidentManagementTimelineEvents") or {}
        return {"events": [_timeline_event(e) for e in (conn.get("nodes") or [])]}

    def _create_timeline_event(self, params: dict, credentials: dict) -> dict:
        data = {
            "incidentId": self._incident_gid(params, credentials),
            "note": _req(params, "note"),
            "occurredAt": _req(params, "occurred_at"),
        }
        if params.get("tag_names"):
            data["timelineEventTagNames"] = list(params["tag_names"])
        payload = self._mutate(
            "mutation($input: TimelineEventCreateInput!) "
            "{ timelineEventCreate(input: $input) "
            f"{{ timelineEvent {{ {_TIMELINE_EVENT_FIELDS} }} errors }} }}",
            {"input": data},
            "timelineEventCreate",
            credentials,
        )
        return {"event": _timeline_event(payload.get("timelineEvent") or {})}

    def _delete_timeline_event(self, params: dict, credentials: dict) -> dict:
        gid = _gid(params, "timeline_event_id", "IncidentManagement::TimelineEvent")
        self._mutate(
            "mutation($input: TimelineEventDestroyInput!) "
            "{ timelineEventDestroy(input: $input) { errors } }",
            {"input": {"id": gid}},
            "timelineEventDestroy",
            credentials,
        )
        return {"deleted": True, "timeline_event_id": gid}

    # --- Vulnerabilities ----------------------------------------------------

    def _list_vulnerabilities(self, params: dict, credentials: dict) -> dict:
        args = _graphql_args(
            params, ["states", "severities", "report_types", *_CURSOR_ARGS]
        )
        call = ", ".join(f"{_VULNERABILITY_ARG_NAMES.get(k, k)}: ${k}" for k in args)
        selection = (
            f"vulnerabilities{f'({call})' if call else ''} "
            f"{{ nodes {{ {_VULNERABILITY_FIELDS} }} "
            "pageInfo { endCursor hasNextPage } }"
        )
        ns = self._namespace(params, credentials, selection, **args)
        conn = ns.get("vulnerabilities") or {}
        return {
            "vulnerabilities": [_vulnerability(v) for v in (conn.get("nodes") or [])],
            **_page_info(conn),
        }

    def _get_vulnerability(self, params: dict, credentials: dict) -> dict:
        gid = _gid(params, "vulnerability_id", "Vulnerability")
        data = self._graphql(
            "query($id: VulnerabilityID!) { vulnerability(id: $id) "
            f"{{ {_VULNERABILITY_FIELDS} description solution "
            "identifiers { name externalType externalId url } } }",
            {"id": gid},
            credentials,
        )
        vuln = data.get("vulnerability")
        if vuln is None:
            raise ExecutionError(NOT_FOUND, "vulnerability not found")
        out = _vulnerability(vuln)
        out["description"] = vuln.get("description")
        out["solution"] = vuln.get("solution")
        out["identifiers"] = vuln.get("identifiers") or []
        return {"vulnerability": out}

    def _set_vulnerability_state(self, params: dict, credentials: dict) -> dict:
        state = params.get("state")
        if state not in _VULNERABILITY_MUTATIONS:
            raise ExecutionError(
                BAD_REQUEST,
                f"state must be one of: {', '.join(_VULNERABILITY_MUTATIONS)}",
            )
        mutation, input_type = _VULNERABILITY_MUTATIONS[state]
        data = {"id": _gid(params, "vulnerability_id", "Vulnerability")}
        if params.get("comment"):
            data["comment"] = params["comment"]
        if state == "dismiss" and params.get("dismissal_reason"):
            data["dismissalReason"] = params["dismissal_reason"]
        payload = self._mutate(
            f"mutation($input: {input_type}!) {{ {mutation}(input: $input) "
            f"{{ vulnerability {{ {_VULNERABILITY_FIELDS} }} errors }} }}",
            {"input": data},
            mutation,
            credentials,
        )
        return {"vulnerability": _vulnerability(payload.get("vulnerability") or {})}


# --- helpers -----------------------------------------------------------------


def _require_project_id(params: dict):
    """GitLab accepts numeric IDs or URL-encoded path strings ("group/repo")."""
    pid = params.get("project_id") or params.get("id")
    if pid is None or pid == "":
        raise ExecutionError(BAD_REQUEST, "project_id is required")
    return _seg(pid, "project_id")


def _msg(resp, fallback: str) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict):
            return body.get("message") or body.get("error") or fallback
        return fallback
    except Exception:
        return fallback


def _project_summary(p: dict) -> dict:
    namespace = p.get("namespace") or {}
    return {
        "id": p.get("id"),
        "name": p.get("name"),
        "path_with_namespace": p.get("path_with_namespace"),
        "namespace": namespace.get("full_path") or namespace.get("path"),
        "visibility": p.get("visibility"),
        "default_branch": p.get("default_branch"),
        "web_url": p.get("web_url"),
        "description": p.get("description"),
        "star_count": p.get("star_count"),
        "forks_count": p.get("forks_count"),
        "archived": p.get("archived"),
        "last_activity_at": p.get("last_activity_at"),
    }


def _mr_summary(m: dict, include_body: bool = False) -> dict:
    out = {
        "iid": m.get("iid"),
        "title": m.get("title"),
        "state": m.get("state"),
        "author": (m.get("author") or {}).get("username"),
        "source_branch": m.get("source_branch"),
        "target_branch": m.get("target_branch"),
        "draft": m.get("draft"),
        "merge_status": m.get("merge_status"),
        "web_url": m.get("web_url"),
        "created_at": m.get("created_at"),
        "updated_at": m.get("updated_at"),
    }
    if include_body:
        out["description"] = m.get("description")
        out["labels"] = m.get("labels", [])
    return out


def _issue_summary(i: dict, include_body: bool = False) -> dict:
    out = {
        "iid": i.get("iid"),
        "title": i.get("title"),
        "state": i.get("state"),
        "author": (i.get("author") or {}).get("username"),
        "labels": i.get("labels", []),
        "assignees": [a.get("username") for a in i.get("assignees", [])],
        "web_url": i.get("web_url"),
        "created_at": i.get("created_at"),
        "updated_at": i.get("updated_at"),
    }
    if include_body:
        out["description"] = i.get("description")
    return out


def _note_summary(n: dict) -> dict:
    return {
        "id": n.get("id"),
        "author": (n.get("author") or {}).get("username"),
        "body": n.get("body"),
        "created_at": n.get("created_at"),
    }


def _commit_summary(c: dict, include_stats: bool = False) -> dict:
    out = {
        "id": c.get("id"),
        "short_id": c.get("short_id"),
        "title": c.get("title"),
        "author_name": c.get("author_name"),
        "author_email": c.get("author_email"),
        "authored_date": c.get("authored_date"),
        "committed_date": c.get("committed_date"),
        "web_url": c.get("web_url"),
        "parent_ids": c.get("parent_ids", []),
    }
    if include_stats and c.get("stats"):
        out["stats"] = c["stats"]
    return out


def _pipeline_summary(p: dict, include_detail: bool = False) -> dict:
    out = {
        "id": p.get("id"),
        "iid": p.get("iid"),
        "status": p.get("status"),
        "ref": p.get("ref"),
        "sha": p.get("sha"),
        "source": p.get("source"),
        "web_url": p.get("web_url"),
        "created_at": p.get("created_at"),
        "updated_at": p.get("updated_at"),
    }
    if include_detail:
        out["duration"] = p.get("duration")
        out["finished_at"] = p.get("finished_at")
        out["user"] = (p.get("user") or {}).get("username")
    return out


def _job_summary(j: dict, include_detail: bool = False) -> dict:
    out = {
        "id": j.get("id"),
        "name": j.get("name"),
        "status": j.get("status"),
        "stage": j.get("stage"),
        "ref": j.get("ref"),
        "tag": j.get("tag"),
        "allow_failure": j.get("allow_failure"),
        "web_url": j.get("web_url"),
        "created_at": j.get("created_at"),
        "started_at": j.get("started_at"),
        "finished_at": j.get("finished_at"),
        "duration": j.get("duration"),
        "pipeline_id": (j.get("pipeline") or {}).get("id"),
    }
    if include_detail:
        out["commit_sha"] = (j.get("commit") or {}).get("id")
        out["user"] = (j.get("user") or {}).get("username")
        out["runner_id"] = (j.get("runner") or {}).get("id")
    return out


def _release_summary(r: dict, include_body: bool = False) -> dict:
    out = {
        "name": r.get("name"),
        "tag_name": r.get("tag_name"),
        "created_at": r.get("created_at"),
        "released_at": r.get("released_at"),
        "upcoming_release": r.get("upcoming_release"),
        "author": (r.get("author") or {}).get("username"),
        "commit_sha": (r.get("commit") or {}).get("id"),
    }
    if include_body:
        out["description"] = r.get("description")
        out["assets"] = r.get("assets")
        out["milestones"] = [
            {"id": m.get("id"), "title": m.get("title")}
            for m in (r.get("milestones") or [])
        ]
    return out


def _snippet_summary(s: dict, include_body: bool = False) -> dict:
    out = {
        "id": s.get("id"),
        "title": s.get("title"),
        "file_name": s.get("file_name"),
        "visibility": s.get("visibility"),
        "author": (s.get("author") or {}).get("username"),
        "web_url": s.get("web_url"),
        "created_at": s.get("created_at"),
        "updated_at": s.get("updated_at"),
    }
    if include_body:
        out["description"] = s.get("description")
        out["files"] = s.get("files")
    return out


def _seg(value, name: str) -> str:
    if value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid path segment")
    return quote(text, safe="")


def _req(params: dict, key: str):
    value = params.get(key)
    if value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"{key} is required")
    return value


def _req_id(params: dict, key: str) -> str:
    value = _req(params, key)
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{key} must be a positive integer")
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{key} must be a positive integer") from None
    if number < 1:
        raise ExecutionError(BAD_REQUEST, f"{key} must be a positive integer")
    return str(number)


def _require_group_id(params: dict) -> str:
    return _seg(params.get("group_id"), "group_id")


def _labels(value):
    return ",".join(value) if isinstance(value, list) else value


def _query(params: dict, keys: list, paged: bool = True) -> dict:
    out = {}
    for key in keys:
        value = params.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, bool):
            value = "true" if value else "false"
        elif key in ("labels", "not_labels") and isinstance(value, list):
            value = _labels(value)
        out[key] = value
    if paged:
        if params.get("per_page"):
            out["per_page"] = min(int(params["per_page"]), 100)
        if params.get("page"):
            out["page"] = int(params["page"])
    return out


def _body(params: dict, keys: list) -> dict:
    out = {}
    for key in keys:
        value = params.get(key)
        if value is None or value == "":
            continue
        if key in ("labels", "add_labels", "remove_labels"):
            value = _labels(value)
        out[key] = value
    return out


def _username(user) -> Optional[str]:
    return (user or {}).get("username")


def _branch_summary(b: dict) -> dict:
    return {
        "name": b.get("name"),
        "merged": b.get("merged"),
        "protected": b.get("protected"),
        "default": b.get("default"),
        "developers_can_push": b.get("developers_can_push"),
        "developers_can_merge": b.get("developers_can_merge"),
        "can_push": b.get("can_push"),
        "web_url": b.get("web_url"),
        "commit": _commit_summary(b["commit"]) if b.get("commit") else None,
    }


def _tag_summary(t: dict) -> dict:
    return {
        "name": t.get("name"),
        "message": t.get("message"),
        "target": t.get("target"),
        "protected": t.get("protected"),
        "created_at": t.get("created_at"),
        "commit_sha": (t.get("commit") or {}).get("id"),
        "release_description": (t.get("release") or {}).get("description"),
    }


def _access_levels(levels) -> list:
    return [
        {
            "access_level": a.get("access_level"),
            "access_level_description": a.get("access_level_description"),
            "user_id": a.get("user_id"),
            "group_id": a.get("group_id"),
        }
        for a in (levels or [])
    ]


def _protected_branch(p: dict) -> dict:
    return {
        "id": p.get("id"),
        "name": p.get("name"),
        "push_access_levels": _access_levels(p.get("push_access_levels")),
        "merge_access_levels": _access_levels(p.get("merge_access_levels")),
        "unprotect_access_levels": _access_levels(p.get("unprotect_access_levels")),
        "allow_force_push": p.get("allow_force_push"),
        "code_owner_approval_required": p.get("code_owner_approval_required"),
    }


def _protected_tag(p: dict) -> dict:
    return {
        "name": p.get("name"),
        "create_access_levels": _access_levels(p.get("create_access_levels")),
    }


def _diff_summary(d: dict) -> dict:
    return {
        "old_path": d.get("old_path"),
        "new_path": d.get("new_path"),
        "new_file": d.get("new_file"),
        "renamed_file": d.get("renamed_file"),
        "deleted_file": d.get("deleted_file"),
        "a_mode": d.get("a_mode"),
        "b_mode": d.get("b_mode"),
        "diff": d.get("diff"),
    }


def _commit_comment(c: dict) -> dict:
    return {
        "note": c.get("note"),
        "author": _username(c.get("author")),
        "path": c.get("path"),
        "line": c.get("line"),
        "line_type": c.get("line_type"),
        "created_at": c.get("created_at"),
    }


def _commit_status(s: dict) -> dict:
    return {
        "id": s.get("id"),
        "sha": s.get("sha"),
        "ref": s.get("ref"),
        "status": s.get("status"),
        "name": s.get("name"),
        "target_url": s.get("target_url"),
        "description": s.get("description"),
        "coverage": s.get("coverage"),
        "pipeline_id": s.get("pipeline_id"),
        "allow_failure": s.get("allow_failure"),
        "author": _username(s.get("author")),
        "created_at": s.get("created_at"),
        "finished_at": s.get("finished_at"),
    }


_MR_FILTERS = [
    "state",
    "scope",
    "labels",
    "milestone",
    "author_username",
    "assignee_username",
    "reviewer_username",
    "search",
    "source_branch",
    "target_branch",
    "created_after",
    "created_before",
    "updated_after",
    "updated_before",
    "order_by",
    "sort",
]


def _noteable_path(params: dict, kind: str) -> str:
    pid = _require_project_id(params)
    iid = _req_id(params, "iid")
    return f"/projects/{pid}/{kind}/{iid}"


def _user_summary(u: dict) -> dict:
    return {
        "id": u.get("id"),
        "username": u.get("username"),
        "name": u.get("name"),
        "state": u.get("state"),
        "web_url": u.get("web_url"),
    }


def _mr_detail(m: dict) -> dict:
    out = _mr_summary(m, include_body=True)
    out.update(
        {
            "id": m.get("id"),
            "project_id": m.get("project_id"),
            "assignees": [_username(a) for a in (m.get("assignees") or [])],
            "reviewers": [_username(r) for r in (m.get("reviewers") or [])],
            "milestone": (m.get("milestone") or {}).get("title"),
            "sha": m.get("sha"),
            "merge_commit_sha": m.get("merge_commit_sha"),
            "squash": m.get("squash"),
            "detailed_merge_status": m.get("detailed_merge_status"),
            "has_conflicts": m.get("has_conflicts"),
            "reference": (m.get("references") or {}).get("full"),
            "merged_at": m.get("merged_at"),
            "closed_at": m.get("closed_at"),
        }
    )
    return out


def _note_detail(n: dict) -> dict:
    out = _note_summary(n)
    out.update(
        {
            "type": n.get("type"),
            "system": n.get("system"),
            "internal": n.get("internal"),
            "resolvable": n.get("resolvable"),
            "resolved": n.get("resolved"),
            "resolved_by": _username(n.get("resolved_by")),
            "updated_at": n.get("updated_at"),
            "position": n.get("position"),
        }
    )
    return out


def _discussion(d: dict) -> dict:
    return {
        "id": d.get("id"),
        "individual_note": d.get("individual_note"),
        "notes": [_note_detail(n) for n in (d.get("notes") or [])],
    }


def _draft_note(n: dict) -> dict:
    return {
        "id": n.get("id"),
        "author_id": n.get("author_id"),
        "note": n.get("note"),
        "commit_id": n.get("commit_id"),
        "discussion_id": n.get("discussion_id"),
        "resolve_discussion": n.get("resolve_discussion"),
        "position": n.get("position"),
    }


def _time_stats(t: dict) -> dict:
    return {
        "time_estimate": t.get("time_estimate"),
        "total_time_spent": t.get("total_time_spent"),
        "human_time_estimate": t.get("human_time_estimate"),
        "human_total_time_spent": t.get("human_total_time_spent"),
    }


_ISSUE_FILTERS = [
    "state",
    "scope",
    "labels",
    "milestone",
    "author_username",
    "assignee_username",
    "search",
    "confidential",
    "issue_type",
    "created_after",
    "created_before",
    "updated_after",
    "updated_before",
    "due_date",
    "order_by",
    "sort",
]


def _issue_detail(i: dict) -> dict:
    out = _issue_summary(i, include_body=True)
    out.update(
        {
            "id": i.get("id"),
            "project_id": i.get("project_id"),
            "milestone": (i.get("milestone") or {}).get("title"),
            "due_date": i.get("due_date"),
            "confidential": i.get("confidential"),
            "weight": i.get("weight"),
            "issue_type": i.get("issue_type"),
            "closed_at": i.get("closed_at"),
            "reference": (i.get("references") or {}).get("full"),
            "user_notes_count": i.get("user_notes_count"),
        }
    )
    return out


_GROUP_FIELDS = [
    "description",
    "visibility",
    "project_creation_level",
    "subgroup_creation_level",
    "request_access_enabled",
    "share_with_group_lock",
    "lfs_enabled",
    "default_branch",
]

_EVENT_FILTERS = ["action", "target_type", "before", "after", "sort"]


def _group_summary(g: dict, include_detail: bool = False) -> dict:
    out = {
        "id": g.get("id"),
        "name": g.get("name"),
        "path": g.get("path"),
        "full_path": g.get("full_path"),
        "full_name": g.get("full_name"),
        "parent_id": g.get("parent_id"),
        "visibility": g.get("visibility"),
        "web_url": g.get("web_url"),
        "description": g.get("description"),
    }
    if include_detail:
        for key in (
            "created_at",
            "project_creation_level",
            "subgroup_creation_level",
            "request_access_enabled",
            "lfs_enabled",
            "default_branch",
            "marked_for_deletion_on",
        ):
            out[key] = g.get(key)
    return out


def _member_summary(m: dict) -> dict:
    out = _user_summary(m)
    out.update(
        {
            "access_level": m.get("access_level"),
            "expires_at": m.get("expires_at"),
            "membership_state": m.get("membership_state"),
        }
    )
    return out


def _namespace_summary(n: dict) -> dict:
    return {
        "id": n.get("id"),
        "name": n.get("name"),
        "path": n.get("path"),
        "kind": n.get("kind"),
        "full_path": n.get("full_path"),
        "parent_id": n.get("parent_id"),
        "web_url": n.get("web_url"),
        "plan": n.get("plan"),
    }


def _event_summary(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "project_id": e.get("project_id"),
        "action_name": e.get("action_name"),
        "target_type": e.get("target_type"),
        "target_id": e.get("target_id"),
        "target_iid": e.get("target_iid"),
        "target_title": e.get("target_title"),
        "author": e.get("author_username") or _username(e.get("author")),
        "created_at": e.get("created_at"),
        "push_data": e.get("push_data"),
        "note": (e.get("note") or {}).get("body"),
    }


def _label_summary(lbl: dict) -> dict:
    return {
        "id": lbl.get("id"),
        "name": lbl.get("name"),
        "color": lbl.get("color"),
        "text_color": lbl.get("text_color"),
        "description": lbl.get("description"),
        "priority": lbl.get("priority"),
        "is_project_label": lbl.get("is_project_label"),
        "subscribed": lbl.get("subscribed"),
        "open_issues_count": lbl.get("open_issues_count"),
        "closed_issues_count": lbl.get("closed_issues_count"),
        "open_merge_requests_count": lbl.get("open_merge_requests_count"),
    }


def _milestone_summary(m: dict) -> dict:
    return {
        "id": m.get("id"),
        "iid": m.get("iid"),
        "project_id": m.get("project_id"),
        "group_id": m.get("group_id"),
        "title": m.get("title"),
        "description": m.get("description"),
        "state": m.get("state"),
        "start_date": m.get("start_date"),
        "due_date": m.get("due_date"),
        "expired": m.get("expired"),
        "web_url": m.get("web_url"),
        "created_at": m.get("created_at"),
        "updated_at": m.get("updated_at"),
    }


_PROJECT_FIELDS = [
    "description",
    "visibility",
    "default_branch",
    "topics",
    "issues_access_level",
    "merge_requests_access_level",
    "wiki_access_level",
    "builds_access_level",
    "snippets_access_level",
    "lfs_enabled",
    "request_access_enabled",
]

_PROJECT_MR_FIELDS = [
    "merge_method",
    "squash_option",
    "only_allow_merge_if_pipeline_succeeds",
    "only_allow_merge_if_all_discussions_are_resolved",
    "remove_source_branch_after_merge",
    "ci_config_path",
]


_HOOK_FIELDS = [
    "name",
    "description",
    "token",
    "push_events",
    "push_events_branch_filter",
    "branch_filter_strategy",
    "tag_push_events",
    "issues_events",
    "confidential_issues_events",
    "merge_requests_events",
    "note_events",
    "confidential_note_events",
    "job_events",
    "pipeline_events",
    "wiki_page_events",
    "deployment_events",
    "releases_events",
    "enable_ssl_verification",
]

_VARIABLE_FIELDS = [
    "variable_type",
    "protected",
    "masked",
    "raw",
    "environment_scope",
    "description",
]


_GROUP_HOOK_FIELDS = [
    *_HOOK_FIELDS,
    "subgroup_events",
    "member_events",
    "project_events",
]


def _hook_fields(kind: str) -> list:
    return _GROUP_HOOK_FIELDS if kind == "groups" else _HOOK_FIELDS


def _hook_summary(h: dict) -> dict:
    clean = h or {}
    out = {"id": clean.get("id"), "url": clean.get("url")}
    for key in _GROUP_HOOK_FIELDS:
        # token is skipped: it is the webhook's signing secret.
        if key != "token" and key in clean:
            out[key] = clean[key]
    out["created_at"] = clean.get("created_at")
    out["alert_status"] = clean.get("alert_status")
    return out


def _variable_summary(v: dict) -> dict:
    # value is left out: CI/CD variables usually hold deploy secrets.
    clean = v or {}
    return {
        "key": clean.get("key"),
        "variable_type": clean.get("variable_type"),
        "protected": clean.get("protected"),
        "masked": clean.get("masked"),
        "hidden": clean.get("hidden"),
        "raw": clean.get("raw"),
        "environment_scope": clean.get("environment_scope"),
        "description": clean.get("description"),
    }


def _deploy_key(k: dict) -> dict:
    return {
        "id": k.get("id"),
        "title": k.get("title"),
        "key": k.get("key"),
        "fingerprint_sha256": k.get("fingerprint_sha256"),
        "can_push": k.get("can_push"),
        "created_at": k.get("created_at"),
        "expires_at": k.get("expires_at"),
    }


def _deploy_token(t: dict) -> dict:
    # token is left out: it is the deploy token secret.
    clean = t or {}
    return {
        "id": clean.get("id"),
        "name": clean.get("name"),
        "username": clean.get("username"),
        "scopes": clean.get("scopes", []),
        "expires_at": clean.get("expires_at"),
        "revoked": clean.get("revoked"),
        "expired": clean.get("expired"),
    }


def _access_token(t: dict) -> dict:
    # token is left out: it is the access token secret.
    clean = t or {}
    return {
        "id": clean.get("id"),
        "name": clean.get("name"),
        "description": clean.get("description"),
        "scopes": clean.get("scopes", []),
        "access_level": clean.get("access_level"),
        "active": clean.get("active"),
        "revoked": clean.get("revoked"),
        "created_at": clean.get("created_at"),
        "last_used_at": clean.get("last_used_at"),
        "expires_at": clean.get("expires_at"),
        "user_id": clean.get("user_id"),
    }


def _schedule_summary(s: dict) -> dict:
    return {
        "id": s.get("id"),
        "description": s.get("description"),
        "ref": s.get("ref"),
        "cron": s.get("cron"),
        "cron_timezone": s.get("cron_timezone"),
        "next_run_at": s.get("next_run_at"),
        "active": s.get("active"),
        "owner": _username(s.get("owner")),
        "last_pipeline": _pipeline_summary(s["last_pipeline"])
        if s.get("last_pipeline")
        else None,
        "variables": [_variable_summary(v) for v in (s.get("variables") or [])],
        "created_at": s.get("created_at"),
        "updated_at": s.get("updated_at"),
    }


def _trigger_summary(t: dict) -> dict:
    # token is left out: it can start pipelines without the user's token.
    clean = t or {}
    return {
        "id": clean.get("id"),
        "description": clean.get("description"),
        "owner": _username(clean.get("owner")),
        "created_at": clean.get("created_at"),
        "last_used": clean.get("last_used"),
        "expires_at": clean.get("expires_at"),
    }


def _deployment(d: dict) -> dict:
    return {
        "id": d.get("id"),
        "iid": d.get("iid"),
        "ref": d.get("ref"),
        "sha": d.get("sha"),
        "status": d.get("status"),
        "environment": (d.get("environment") or {}).get("name"),
        "user": _username(d.get("user")),
        "job_id": (d.get("deployable") or {}).get("id"),
        "created_at": d.get("created_at"),
        "updated_at": d.get("updated_at"),
        "finished_at": d.get("finished_at"),
    }


def _environment(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "name": e.get("name"),
        "slug": e.get("slug"),
        "external_url": e.get("external_url"),
        "state": e.get("state"),
        "tier": e.get("tier"),
        "description": e.get("description"),
        "auto_stop_at": e.get("auto_stop_at"),
        "created_at": e.get("created_at"),
        "updated_at": e.get("updated_at"),
        "last_deployment": _deployment(e["last_deployment"])
        if e.get("last_deployment")
        else None,
    }


def _runner(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "description": r.get("description"),
        "runner_type": r.get("runner_type"),
        "status": r.get("status"),
        "paused": r.get("paused"),
        "is_shared": r.get("is_shared"),
        "online": r.get("online"),
        "name": r.get("name"),
        "ip_address": r.get("ip_address"),
    }


def _release_link(lnk: dict) -> dict:
    return {
        "id": lnk.get("id"),
        "name": lnk.get("name"),
        "url": lnk.get("url"),
        "direct_asset_url": lnk.get("direct_asset_url"),
        "link_type": lnk.get("link_type"),
    }


def _wiki_page(w: dict) -> dict:
    return {
        "slug": w.get("slug"),
        "title": w.get("title"),
        "format": w.get("format"),
        "content": w.get("content"),
        "encoding": w.get("encoding"),
    }


_AWARDABLE_KINDS = ("issues", "merge_requests", "snippets")


def _awardable_kind(params: dict, allowed=_AWARDABLE_KINDS) -> str:
    kind = params.get("target_type")
    if kind not in allowed:
        raise ExecutionError(
            BAD_REQUEST, f"target_type must be one of: {', '.join(allowed)}"
        )
    return kind


def _todo_summary(t: dict) -> dict:
    target = t.get("target") or {}
    return {
        "id": t.get("id"),
        "action_name": t.get("action_name"),
        "target_type": t.get("target_type"),
        "target_iid": target.get("iid"),
        "target_title": target.get("title"),
        "target_url": t.get("target_url"),
        "project": (t.get("project") or {}).get("path_with_namespace"),
        "author": _username(t.get("author")),
        "body": t.get("body"),
        "state": t.get("state"),
        "created_at": t.get("created_at"),
    }


def _award_emoji(a: dict) -> dict:
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "user": _username(a.get("user")),
        "awardable_type": a.get("awardable_type"),
        "created_at": a.get("created_at"),
    }


def _user_status(s: dict) -> dict:
    return {
        "emoji": s.get("emoji"),
        "message": s.get("message"),
        "availability": s.get("availability"),
        "clear_status_at": s.get("clear_status_at"),
    }


def _pick(obj, keys) -> dict:
    obj = obj or {}
    return {key: obj.get(key) for key in keys}


_RESOURCE_EVENT_TYPES = ("label", "state", "milestone", "iteration", "weight")


def _resource_event(e: dict) -> dict:
    out = _pick(e, ["id", "action", "state", "weight", "created_at"])
    out["user"] = _username(e.get("user"))
    if e.get("label"):
        out["label"] = e["label"].get("name")
    if e.get("milestone"):
        out["milestone"] = e["milestone"].get("title")
    if e.get("iteration"):
        out["iteration"] = e["iteration"].get("title")
    return out


def _mr_version(v: dict) -> dict:
    return _pick(
        v,
        [
            "id",
            "head_commit_sha",
            "base_commit_sha",
            "start_commit_sha",
            "created_at",
            "state",
            "real_size",
        ],
    )


def _mr_dependency(b: dict) -> dict:
    blocking = b.get("blocking_merge_request") or {}
    return {
        "id": b.get("id"),
        "blocking_merge_request": _mr_summary(blocking) if blocking else None,
        "blocked_merge_request_id": (b.get("blocked_merge_request") or {}).get("id"),
        "project_id": b.get("project_id"),
    }


_APPROVAL_SETTING_FIELDS = [
    "approvals_before_merge",
    "reset_approvals_on_push",
    "disable_overriding_approvers_per_merge_request",
    "merge_requests_author_approval",
    "merge_requests_disable_committers_approval",
    "require_reauthentication_to_approve",
    "selective_code_owner_removals",
]

_APPROVAL_RULE_FIELDS = [
    "rule_type",
    "user_ids",
    "group_ids",
    "usernames",
    "protected_branch_ids",
    "applies_to_all_protected_branches",
    "approval_project_rule_id",
    "remove_hidden_groups",
]


def _approval_rule(r: dict) -> dict:
    out = _pick(
        r,
        [
            "id",
            "name",
            "rule_type",
            "approvals_required",
            "applies_to_all_protected_branches",
            "contains_hidden_groups",
        ],
    )
    out["eligible_approvers"] = [
        _username(u) for u in (r.get("eligible_approvers") or [])
    ]
    out["users"] = [_username(u) for u in (r.get("users") or [])]
    out["groups"] = [g.get("full_path") for g in (r.get("groups") or [])]
    out["protected_branches"] = [
        p.get("name") for p in (r.get("protected_branches") or [])
    ]
    return out


_BOARD_FIELDS = [
    "name",
    "assignee_id",
    "milestone_id",
    "labels",
    "weight",
    "hide_backlog_list",
    "hide_closed_list",
]

_BOARD_LIST_TARGETS = ["label_id", "assignee_id", "milestone_id", "iteration_id"]


def _board_list(lst: dict) -> dict:
    out = _pick(lst, ["id", "position", "list_type", "max_issue_count"])
    out["label"] = (lst.get("label") or {}).get("name")
    out["assignee"] = _username(lst.get("assignee"))
    out["milestone"] = (lst.get("milestone") or {}).get("title")
    out["iteration"] = (lst.get("iteration") or {}).get("title")
    return out


def _board(b: dict) -> dict:
    out = _pick(b, ["id", "name", "hide_backlog_list", "hide_closed_list", "weight"])
    out["milestone"] = (b.get("milestone") or {}).get("title")
    out["assignee"] = _username(b.get("assignee"))
    out["labels"] = [lbl.get("name") for lbl in (b.get("labels") or [])]
    out["lists"] = [_board_list(lst) for lst in (b.get("lists") or [])]
    return out


def _iteration(i: dict) -> dict:
    return _pick(
        i,
        [
            "id",
            "iid",
            "sequence",
            "group_id",
            "title",
            "description",
            "state",
            "start_date",
            "due_date",
            "web_url",
        ],
    )


def _badge(b: dict) -> dict:
    return _pick(
        b,
        [
            "id",
            "name",
            "link_url",
            "image_url",
            "rendered_link_url",
            "rendered_image_url",
            "kind",
        ],
    )


_PUSH_RULE_FIELDS = [
    "commit_message_regex",
    "commit_message_negative_regex",
    "branch_name_regex",
    "author_email_regex",
    "file_name_regex",
    "max_file_size",
    "deny_delete_tag",
    "member_check",
    "prevent_secrets",
    "commit_committer_check",
    "commit_committer_name_check",
    "reject_unsigned_commits",
    "reject_non_dco_commits",
]


def _invitation(i: dict) -> dict:
    return _pick(
        i,
        [
            "invite_email",
            "access_level",
            "created_at",
            "expires_at",
            "user_name",
            "created_by_name",
        ],
    )


def _access_request(r: dict) -> dict:
    return _pick(r, ["id", "username", "name", "state", "requested_at"])


_NOTIFICATION_EVENTS = [
    "new_note",
    "new_issue",
    "reopen_issue",
    "close_issue",
    "reassign_issue",
    "issue_due",
    "new_merge_request",
    "push_to_merge_request",
    "reopen_merge_request",
    "close_merge_request",
    "reassign_merge_request",
    "merge_merge_request",
    "failed_pipeline",
    "fixed_pipeline",
    "success_pipeline",
    "moved_project",
]


def _notification_settings(s: dict) -> dict:
    s = s or {}
    return {
        "level": s.get("level"),
        "notification_email": s.get("notification_email"),
        "events": s.get("events"),
    }


def _audit_event(e: dict) -> dict:
    out = _pick(e, ["id", "author_id", "entity_id", "entity_type", "created_at"])
    details = e.get("details") or {}
    out["details"] = _pick(
        details,
        [
            "author_name",
            "target_type",
            "target_details",
            "custom_message",
            "change",
            "from",
            "to",
            "add",
            "remove",
            "ip_address",
            "entity_path",
        ],
    )
    return out


def _path_segments(value, name: str) -> str:
    if value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    parts = str(value).strip("/").split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid path")
    return "/".join(quote(part, safe="") for part in parts)


def _test_case(c: dict) -> dict:
    return _pick(
        c,
        [
            "status",
            "name",
            "classname",
            "file",
            "execution_time",
            "system_output",
            "stack_trace",
        ],
    )


def _test_suite(s: dict) -> dict:
    out = _pick(
        s,
        [
            "name",
            "total_time",
            "total_count",
            "success_count",
            "failed_count",
            "skipped_count",
            "error_count",
            "suite_error",
        ],
    )
    out["test_cases"] = [_test_case(c) for c in (s.get("test_cases") or [])]
    return out


def _deploy_access(a: dict) -> dict:
    return _pick(
        a,
        ["id", "access_level", "access_level_description", "user_id", "group_id"],
    )


def _protected_environment(e: dict) -> dict:
    return {
        "name": e.get("name"),
        "required_approval_count": e.get("required_approval_count"),
        "deploy_access_levels": [
            _deploy_access(a) for a in (e.get("deploy_access_levels") or [])
        ],
        "approval_rules": [_deploy_access(a) for a in (e.get("approval_rules") or [])],
    }


def _freeze_period(f: dict) -> dict:
    return _pick(f, ["id", "freeze_start", "freeze_end", "cron_timezone", "created_at"])


def _resource_group(g: dict) -> dict:
    return _pick(g, ["id", "key", "process_mode", "created_at", "updated_at"])


def _merge_train(t: dict) -> dict:
    out = _pick(
        t, ["id", "status", "created_at", "updated_at", "target_branch", "duration"]
    )
    mr = t.get("merge_request") or {}
    out["merge_request_iid"] = mr.get("iid")
    out["merge_request_title"] = mr.get("title")
    out["user"] = _username(t.get("user"))
    out["pipeline_id"] = (t.get("pipeline") or {}).get("id")
    return out


def _feature_flag(f: dict) -> dict:
    out = _pick(f, ["name", "description", "active", "version", "created_at"])
    out["strategies"] = [
        {
            "id": s.get("id"),
            "name": s.get("name"),
            "parameters": s.get("parameters"),
            "user_list_id": (s.get("user_list") or {}).get("id"),
            "scopes": [
                _pick(sc, ["id", "environment_scope"]) for sc in (s.get("scopes") or [])
            ],
        }
        for s in (f.get("strategies") or [])
    ]
    return out


def _user_list(u: dict) -> dict:
    return _pick(
        u, ["id", "iid", "project_id", "name", "user_xids", "created_at", "updated_at"]
    )


def _status_check(c: dict) -> dict:
    # shared_secret is left out: it is the HMAC signing key.
    clean = c or {}
    out = _pick(clean, ["id", "name", "project_id", "external_url", "hmac"])
    out["protected_branches"] = [
        p.get("name") for p in (clean.get("protected_branches") or [])
    ]
    return out


def _registry_tag(t: dict) -> dict:
    return _pick(
        t,
        [
            "name",
            "path",
            "location",
            "revision",
            "short_revision",
            "digest",
            "created_at",
            "total_size",
        ],
    )


def _registry_repository(r: dict) -> dict:
    out = _pick(
        r,
        [
            "id",
            "name",
            "path",
            "project_id",
            "location",
            "created_at",
            "cleanup_policy_started_at",
            "tags_count",
            "size",
            "status",
        ],
    )
    if r.get("tags") is not None:
        out["tags"] = [_registry_tag(t) for t in r["tags"]]
    return out


_PACKAGE_FILTERS = [
    "package_type",
    "package_name",
    "package_version",
    "include_versionless",
    "status",
    "order_by",
    "sort",
]


def _package(p: dict) -> dict:
    out = _pick(
        p,
        [
            "id",
            "name",
            "version",
            "package_type",
            "status",
            "created_at",
            "last_downloaded_at",
            "tags",
        ],
    )
    out["web_path"] = (p.get("_links") or {}).get("web_path")
    out["project_path"] = p.get("project_path")
    return out


def _package_file(f: dict) -> dict:
    return _pick(
        f,
        [
            "id",
            "package_id",
            "file_name",
            "size",
            "file_md5",
            "file_sha1",
            "file_sha256",
            "created_at",
        ],
    )


_REMOTE_MIRROR_FIELDS = [
    "enabled",
    "only_protected_branches",
    "keep_divergent_refs",
    "mirror_branch_regex",
    "auth_method",
]


_PULL_MIRROR_FIELDS = [
    "url",
    "enabled",
    "auth_user",
    "auth_password",
    "mirror_trigger_builds",
    "only_mirror_protected_branches",
    "mirror_overwrites_diverged_branches",
    "mirror_branch_regex",
]


def _pull_mirror(m: dict) -> dict:
    # auth_password is left out: it signs in to the upstream repository.
    return _pick(
        m or {},
        [
            "id",
            "url",
            "enabled",
            "update_status",
            "last_update_at",
            "last_update_started_at",
            "last_successful_update_at",
            "last_error",
            "mirror_trigger_builds",
            "only_mirror_protected_branches",
            "mirror_overwrites_diverged_branches",
            "mirror_branch_regex",
        ],
    )


def _remote_mirror(m: dict) -> dict:
    # password, ssh_private_key and import_url are left out; GitLab masks url userinfo.
    return _pick(
        m or {},
        [
            "id",
            "url",
            "enabled",
            "update_status",
            "last_update_at",
            "last_update_started_at",
            "last_successful_update_at",
            "last_error",
            "only_protected_branches",
            "keep_divergent_refs",
            "mirror_branch_regex",
            "auth_method",
        ],
    )


_PAGES_DOMAIN_FIELDS = [
    "auto_ssl_enabled",
    "certificate",
    "key",
    "user_provided_certificate",
]


def _pages_domain(d: dict) -> dict:
    # key is left out: it is the TLS private key.
    clean = d or {}
    out = _pick(
        clean,
        [
            "domain",
            "url",
            "project_id",
            "verified",
            "verification_code",
            "enabled_until",
            "auto_ssl_enabled",
        ],
    )
    cert = clean.get("certificate")
    if isinstance(cert, dict):
        out["certificate"] = _pick(cert, ["subject", "expired", "expiration"])
    return out


_INTEGRATION_SECRET_KEYS = [
    "token",
    "password",
    "api_key",
    "api_token",
    "webhook",
    "secret",
    "client_secret",
]


def _integration(i: dict, include_properties: bool = False) -> dict:
    out = _pick(
        i,
        [
            "id",
            "title",
            "slug",
            "active",
            "created_at",
            "updated_at",
            "push_events",
            "issues_events",
            "merge_requests_events",
            "pipeline_events",
            "note_events",
        ],
    )
    if include_properties:
        # Drop secret-bearing properties such as tokens, passwords, and webhook URLs.
        out["properties"] = scrub.drop(
            i.get("properties") or {}, _INTEGRATION_SECRET_KEYS
        )
    return out


def _error_tracking(s: dict) -> dict:
    return _pick(
        s, ["active", "project_name", "sentry_external_url", "api_url", "integrated"]
    )


_TEMPLATE_TYPES = (
    "dockerfiles",
    "gitignores",
    "gitlab_ci_ymls",
    "licenses",
    "issues",
    "merge_requests",
)


def _template_type(params: dict) -> str:
    kind = params.get("type")
    if kind not in _TEMPLATE_TYPES:
        raise ExecutionError(
            BAD_REQUEST, f"type must be one of: {', '.join(_TEMPLATE_TYPES)}"
        )
    return kind


def _dependency(d: dict) -> dict:
    out = _pick(d, ["name", "version", "package_manager", "dependency_file_path"])
    out["vulnerabilities_count"] = len(d.get("vulnerabilities") or [])
    out["licenses"] = [lic.get("name") for lic in (d.get("licenses") or [])]
    return out


_RUNNER_FIELDS = [
    "description",
    "paused",
    "tag_list",
    "run_untagged",
    "locked",
    "access_level",
    "maximum_timeout",
    "maintenance_note",
]


def _runner_manager(m: dict) -> dict:
    return _pick(
        m,
        [
            "id",
            "system_id",
            "version",
            "revision",
            "platform",
            "architecture",
            "ip_address",
            "status",
            "created_at",
            "contacted_at",
        ],
    )


def _deployment_approval(a: dict) -> dict:
    out = _pick(a, ["status", "comment", "created_at"])
    out["user"] = _username(a.get("user"))
    return out


def _secure_file(f: dict) -> dict:
    return _pick(
        f,
        [
            "id",
            "name",
            "checksum",
            "checksum_algorithm",
            "file_extension",
            "created_at",
            "expires_at",
            "metadata",
        ],
    )


def _cluster_agent(a: dict) -> dict:
    out = _pick(a, ["id", "name", "created_at", "created_by_user_id"])
    out["config_project"] = (a.get("config_project") or {}).get("path_with_namespace")
    return out


def _cluster_agent_token(t: dict) -> dict:
    # token is left out: it is the agent's registration secret.
    return _pick(
        t or {},
        [
            "id",
            "name",
            "description",
            "agent_id",
            "status",
            "created_at",
            "created_by_user_id",
            "last_used_at",
        ],
    )


_CHAT_INTEGRATION_FIELDS = [
    "notify_only_broken_pipelines",
    "branches_to_be_notified",
    "push_events",
    "issues_events",
    "confidential_issues_events",
    "merge_requests_events",
    "tag_push_events",
    "note_events",
    "confidential_note_events",
    "pipeline_events",
    "wiki_page_events",
    "use_inherited_settings",
]

_INTEGRATION_SETUPS = {
    "slack": (
        "slack",
        [*_CHAT_INTEGRATION_FIELDS, "username", "channel"],
        ("webhook",),
    ),
    "mattermost": (
        "mattermost",
        [*_CHAT_INTEGRATION_FIELDS, "username", "channel"],
        ("webhook",),
    ),
    "discord": ("discord", _CHAT_INTEGRATION_FIELDS, ("webhook",)),
    "microsoft_teams": ("microsoft-teams", _CHAT_INTEGRATION_FIELDS, ("webhook",)),
    "google_chat": ("hangouts-chat", _CHAT_INTEGRATION_FIELDS, ("webhook",)),
    "webex_teams": ("webex-teams", _CHAT_INTEGRATION_FIELDS, ("webhook",)),
    "jira": (
        "jira",
        [
            "api_url",
            "jira_auth_type",
            "username",
            "project_keys",
            "jira_issue_prefix",
            "jira_issue_regex",
            "jira_issue_transition_automatic",
            "jira_issue_transition_id",
            "commit_events",
            "merge_requests_events",
            "comment_on_event_enabled",
            "issues_enabled",
            "use_inherited_settings",
        ],
        ("url", "password"),
    ),
    "emails_on_push": (
        "emails-on-push",
        [
            "disable_diffs",
            "send_from_committer_email",
            "branches_to_be_notified",
            "push_events",
            "tag_push_events",
            "use_inherited_settings",
        ],
        ("recipients",),
    ),
    "pipelines_email": (
        "pipelines-email",
        [
            "notify_only_broken_pipelines",
            "branches_to_be_notified",
            "pipeline_events",
            "use_inherited_settings",
        ],
        ("recipients",),
    ),
}


_PROTECTION_RULE_PATHS = {
    "packages": "packages/protection/rules",
    "containers": "registry/protection/repository/rules",
}

_PROTECTION_RULE_FIELDS = {
    "packages": [
        "package_name_pattern",
        "minimum_access_level_for_push",
        "minimum_access_level_for_delete",
    ],
    "containers": [
        "repository_path_pattern",
        "minimum_access_level_for_push",
        "minimum_access_level_for_delete",
    ],
}


def _protection_rule(r: dict) -> dict:
    return _pick(
        r,
        [
            "id",
            "project_id",
            "package_name_pattern",
            "package_type",
            "repository_path_pattern",
            "minimum_access_level_for_push",
            "minimum_access_level_for_delete",
        ],
    )


_MEMBER_ROLE_PERMISSIONS = {
    "admin_cicd_variables",
    "admin_compliance_framework",
    "admin_group_member",
    "admin_merge_request",
    "admin_protected_branch",
    "admin_push_rules",
    "admin_runners",
    "admin_terraform_state",
    "admin_vulnerability",
    "admin_web_hook",
    "archive_project",
    "manage_deploy_tokens",
    "manage_group_access_tokens",
    "manage_merge_request_settings",
    "manage_project_access_tokens",
    "manage_security_policy_link",
    "read_code",
    "read_compliance_dashboard",
    "read_crm_contact",
    "read_dependency",
    "read_runners",
    "read_vulnerability",
    "remove_group",
    "remove_project",
}


def _member_role(r: dict) -> dict:
    r = r or {}
    out = _pick(r, ["id", "name", "description", "base_access_level", "group_id"])
    out["permissions"] = sorted(
        key for key in _MEMBER_ROLE_PERMISSIONS if r.get(key) is True
    )
    return out


def _billable_member(m: dict) -> dict:
    out = _user_summary(m)
    out.update(
        _pick(
            m,
            [
                "email",
                "last_activity_on",
                "membership_type",
                "removable",
                "created_at",
                "is_last_owner",
                "last_login_at",
            ],
        )
    )
    return out


def _billable_membership(m: dict) -> dict:
    out = _pick(
        m,
        ["id", "source_id", "source_full_name", "source_members_url", "created_at"],
    )
    out["access_level"] = (m.get("access_level") or {}).get("integer_value")
    out["expires_at"] = m.get("expires_at")
    return out


def _pending_member(m: dict) -> dict:
    return _pick(
        m,
        ["id", "name", "username", "email", "web_url", "invited", "approved", "state"],
    )


_CHANGELOG_FIELDS = ["from", "to", "date", "trailer", "config_file"]

_PREFERENCE_FIELDS = [
    "view_diffs_file_by_file",
    "show_whitespace_in_diffs",
    "pass_user_identities_to_ci_jwt",
]


def _project_import(p: dict) -> dict:
    return _pick(
        p,
        [
            "id",
            "name",
            "path_with_namespace",
            "import_status",
            "import_type",
            "import_error",
            "correlation_id",
            "failed_relations",
        ],
    )


def _ssh_key(k: dict) -> dict:
    return _pick(k, ["id", "title", "key", "usage_type", "created_at", "expires_at"])


_GRAPHQL_NOT_FOUND_CODES = {"NOT_FOUND", "RESOURCE_NOT_AVAILABLE"}
_GRAPHQL_SERVER_CODES = {"INTERNAL_SERVER_ERROR", "TIMEOUT", "SERVICE_UNAVAILABLE"}


def _graphql_error_code(errors: list) -> str:
    codes = set()
    messages = []
    for e in errors:
        extensions = e.get("extensions") if isinstance(e, dict) else None
        if isinstance(extensions, dict) and extensions.get("code"):
            codes.add(str(extensions["code"]).upper())
        messages.append(str(e.get("message", "") if isinstance(e, dict) else e).lower())
    if codes & _GRAPHQL_SERVER_CODES or any(
        m.startswith(("internal server error", "request timed out")) for m in messages
    ):
        return UPSTREAM_ERROR
    if codes & _GRAPHQL_NOT_FOUND_CODES or any(
        "does not exist or you don't have permission" in m for m in messages
    ):
        return NOT_FOUND
    return BAD_REQUEST


_GRAPHQL_VARIABLE_TYPES = {
    "types": "[IssueType!]",
    "state": "IssuableState",
    "search": "String",
    "first": "Int",
    "after": "String",
    "iid": "String!",
    "states": "[VulnerabilityState!]",
    "severities": "[VulnerabilitySeverity!]",
    "report_types": "[VulnerabilityReportType!]",
}

_CURSOR_ARGS = ["first", "after"]

_VULNERABILITY_ARG_NAMES = {
    "states": "state",
    "severities": "severity",
    "report_types": "reportType",
}

_WORK_ITEM_FIELDS = (
    "id iid title state confidential webUrl createdAt updatedAt closedAt "
    "workItemType { id name } author { username }"
)

_WORK_ITEM_WIDGETS = (
    "widgets { type "
    "... on WorkItemWidgetDescription { description } "
    "... on WorkItemWidgetAssignees { assignees { nodes { username } } } "
    "... on WorkItemWidgetLabels { labels { nodes { title } } } "
    "... on WorkItemWidgetMilestone { milestone { title } } "
    "... on WorkItemWidgetStartAndDueDate { startDate dueDate } "
    "... on WorkItemWidgetHierarchy { parent { id iid title } "
    "children { nodes { id iid title workItemType { name } } } } }"
)

_TIMELINE_EVENT_FIELDS = (
    "id note action occurredAt createdAt author { username } "
    "timelineEventTags { nodes { name } }"
)

_VULNERABILITY_FIELDS = (
    "id title state severity reportType detectedAt resolvedAt dismissedAt webUrl "
    "primaryIdentifier { name }"
)

_VULNERABILITY_MUTATIONS = {
    "confirm": ("vulnerabilityConfirm", "VulnerabilityConfirmInput"),
    "resolve": ("vulnerabilityResolve", "VulnerabilityResolveInput"),
    "dismiss": ("vulnerabilityDismiss", "VulnerabilityDismissInput"),
    "revert_to_detected": (
        "vulnerabilityRevertToDetected",
        "VulnerabilityRevertToDetectedInput",
    ),
}


def _namespace_root(params: dict) -> str:
    kind = params.get("namespace_type")
    if kind not in ("project", "group"):
        raise ExecutionError(BAD_REQUEST, "namespace_type must be project or group")
    return kind


def _gid(params: dict, key: str, model: str) -> str:
    value = _req(params, key)
    prefix = f"gid://gitlab/{model}/"
    text = str(value)
    if text.startswith(prefix):
        text = text[len(prefix) :]
    if isinstance(value, bool) or not text.isdigit() or int(text) < 1:
        raise ExecutionError(BAD_REQUEST, f"{key} must be a {prefix}<id> global ID")
    return f"{prefix}{int(text)}"


def _graphql_args(params: dict, keys: list) -> dict:
    out = {}
    for key in keys:
        value = params.get(key)
        if value is None or value == "" or value == []:
            continue
        if key == "first":
            value = max(1, min(int(value), 100))
        out[key] = value
    return out


def _page_info(conn: dict) -> dict:
    info = (conn or {}).get("pageInfo") or {}
    return {
        "next_cursor": info.get("endCursor"),
        "has_next_page": bool(info.get("hasNextPage")),
    }


def _work_item(w: dict, detail: bool = False) -> dict:
    out = {
        "id": w.get("id"),
        "iid": w.get("iid"),
        "title": w.get("title"),
        "state": w.get("state"),
        "type": (w.get("workItemType") or {}).get("name"),
        "confidential": w.get("confidential"),
        "author": _username(w.get("author")),
        "web_url": w.get("webUrl"),
        "created_at": w.get("createdAt"),
        "updated_at": w.get("updatedAt"),
        "closed_at": w.get("closedAt"),
    }
    if detail:
        for widget in w.get("widgets") or []:
            widget = widget or {}
            if "description" in widget:
                out["description"] = widget["description"]
            if "assignees" in widget:
                nodes = (widget["assignees"] or {}).get("nodes") or []
                out["assignees"] = [_username(a) for a in nodes]
            if "labels" in widget:
                nodes = (widget["labels"] or {}).get("nodes") or []
                out["labels"] = [lbl.get("title") for lbl in nodes]
            if "milestone" in widget:
                out["milestone"] = (widget["milestone"] or {}).get("title")
            if "startDate" in widget or "dueDate" in widget:
                out["start_date"] = widget.get("startDate")
                out["due_date"] = widget.get("dueDate")
            if "children" in widget or "parent" in widget:
                out["parent"] = widget.get("parent")
                out["children"] = [
                    {
                        "id": c.get("id"),
                        "iid": c.get("iid"),
                        "title": c.get("title"),
                        "type": (c.get("workItemType") or {}).get("name"),
                    }
                    for c in ((widget.get("children") or {}).get("nodes") or [])
                ]
    return out


def _graphql_note(n: dict) -> dict:
    return {
        "id": n.get("id"),
        "body": n.get("body"),
        "internal": n.get("internal"),
        "system": n.get("system"),
        "author": _username(n.get("author")),
        "created_at": n.get("createdAt"),
    }


def _timeline_event(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "note": e.get("note"),
        "action": e.get("action"),
        "occurred_at": e.get("occurredAt"),
        "created_at": e.get("createdAt"),
        "author": _username(e.get("author")),
        "tags": [
            t.get("name")
            for t in ((e.get("timelineEventTags") or {}).get("nodes") or [])
        ],
    }


def _vulnerability(v: dict) -> dict:
    return {
        "id": v.get("id"),
        "title": v.get("title"),
        "state": v.get("state"),
        "severity": v.get("severity"),
        "report_type": v.get("reportType"),
        "primary_identifier": (v.get("primaryIdentifier") or {}).get("name"),
        "detected_at": v.get("detectedAt"),
        "resolved_at": v.get("resolvedAt"),
        "dismissed_at": v.get("dismissedAt"),
        "web_url": v.get("webUrl"),
    }
