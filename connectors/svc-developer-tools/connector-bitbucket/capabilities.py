"""Bitbucket capability declarations.

Covers repositories, pull requests, commits, refs, source, reports, pipelines,
deployments, projects, workspaces, users, snippets, and webhooks.
"""

# Reusable shared fragments.
_WORKSPACE = {"type": "string", "description": "Workspace slug or UUID"}
_REPO_SLUG = {"type": "string", "description": "Repository slug"}
_PR_ID = {"type": "integer", "description": "Pull request ID"}
_PAGE = {"type": "integer", "description": "Page number"}
_PAGELEN = {"type": "integer", "description": "Results per page (max 100)"}
_CONFIRM = {"type": "boolean", "enum": [True, False]}

CAPABILITIES = [
    # --- Repos ---
    {
        "capability_id": "bitbucket.repos.list",
        "provider": "bitbucket",
        "description": "List repositories in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "q": {
                    "type": "string",
                    "description": 'Query string to filter repos (e.g. name ~ "myproject")',
                },
                "sort": {
                    "type": "string",
                    "description": "Field to sort by (e.g. -updated_on)",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["repository"],
        "scope_options": [
            {
                "scope": "repository",
                "label": "Read repository content, history, commit comments, statuses, and reports",
                "capabilities": [
                    "bitbucket.repos.list",
                    "bitbucket.repos.get",
                    "bitbucket.commits.list",
                    "bitbucket.commits.get",
                    "bitbucket.commits.diff",
                    "bitbucket.commits.statuses.list",
                    "bitbucket.branches.list",
                    "bitbucket.branches.get",
                    "bitbucket.tags.list",
                    "bitbucket.source.read",
                    "bitbucket.downloads.list",
                    "bitbucket.downloads.get",
                    "bitbucket.merge_queues.list",
                    "bitbucket.merge_queues.get",
                    "bitbucket.repos.forks.list",
                    "bitbucket.repos.watchers.list",
                    "bitbucket.commits.comments.list",
                    "bitbucket.commits.comments.get",
                    "bitbucket.commits.diffstat",
                    "bitbucket.commits.list_by_refs",
                    "bitbucket.commits.patch",
                    "bitbucket.commits.merge_base",
                    "bitbucket.commits.file_conflicts",
                    "bitbucket.commits.statuses.get",
                    "bitbucket.refs.list",
                    "bitbucket.tags.get",
                    "bitbucket.source.root",
                    "bitbucket.source.history",
                    "bitbucket.reports.list",
                    "bitbucket.reports.get",
                    "bitbucket.reports.annotations.list",
                    "bitbucket.reports.annotations.get",
                    "bitbucket.branching_model.get",
                    "bitbucket.branching_model.effective",
                    "bitbucket.workspaces.permissions.repositories.get",
                    "bitbucket.workspaces.code_search",
                ],
                "default": True,
            },
            {
                "scope": "repository:write",
                "label": "Push code and downloads, fork repos, and write commit comments, statuses, and reports",
                "capabilities": [
                    "bitbucket.branches.create",
                    "bitbucket.branches.delete",
                    "bitbucket.tags.create",
                    "bitbucket.tags.delete",
                    "bitbucket.source.write",
                    "bitbucket.commits.statuses.set",
                    "bitbucket.repos.forks.create",
                    "bitbucket.commits.approve",
                    "bitbucket.commits.unapprove",
                    "bitbucket.downloads.upload",
                    "bitbucket.downloads.delete",
                    "bitbucket.commits.comments.create",
                    "bitbucket.commits.comments.update",
                    "bitbucket.commits.comments.delete",
                    "bitbucket.commits.statuses.update",
                    "bitbucket.reports.upsert",
                    "bitbucket.reports.delete",
                    "bitbucket.reports.annotations.upsert",
                    "bitbucket.reports.annotations.delete",
                    "bitbucket.reports.annotations.bulk_upsert",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bitbucket.repos.get",
        "provider": "bitbucket",
        "description": "Get detailed information about a specific repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.repos.create",
        "provider": "bitbucket",
        "description": "Create a new repository in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": {
                    "type": "string",
                    "description": "Repository slug (URL-friendly name)",
                },
                "name": {
                    "type": "string",
                    "description": "Human-readable repository name",
                },
                "description": {
                    "type": "string",
                    "description": "Repository description",
                },
                "is_private": {
                    "type": "boolean",
                    "description": "Whether the repo is private (default true)",
                },
                "language": {"type": "string", "description": "Programming language"},
                "project": {
                    "type": "string",
                    "description": "Project key to assign the repo to",
                },
                "has_issues": {
                    "type": "boolean",
                    "description": "Turn on the built-in issue tracker",
                },
                "has_wiki": {
                    "type": "boolean",
                    "description": "Turn on the built-in wiki",
                },
                "fork_policy": {
                    "type": "string",
                    "description": "Who may fork the repository",
                    "enum": ["allow_forks", "no_public_forks", "no_forks"],
                },
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
        "scope_options": [
            {
                "scope": "repository:admin",
                "label": "Administer repositories, permissions, restrictions, and deploy keys",
                "capabilities": [
                    "bitbucket.repos.create",
                    "bitbucket.default_reviewers.add",
                    "bitbucket.default_reviewers.remove",
                    "bitbucket.repos.update",
                    "bitbucket.repos.permissions.users.list",
                    "bitbucket.repos.permissions.users.get",
                    "bitbucket.repos.permissions.users.set",
                    "bitbucket.repos.permissions.users.delete",
                    "bitbucket.repos.permissions.groups.list",
                    "bitbucket.repos.permissions.groups.get",
                    "bitbucket.repos.permissions.groups.set",
                    "bitbucket.repos.permissions.groups.delete",
                    "bitbucket.repos.override_settings.get",
                    "bitbucket.repos.override_settings.set",
                    "bitbucket.branch_restrictions.list",
                    "bitbucket.branch_restrictions.get",
                    "bitbucket.branch_restrictions.create",
                    "bitbucket.branch_restrictions.update",
                    "bitbucket.branch_restrictions.delete",
                    "bitbucket.branching_model.settings.get",
                    "bitbucket.branching_model.settings.update",
                    "bitbucket.pipelines.config.get",
                    "bitbucket.pipelines.config.update",
                    "bitbucket.deploy_keys.list",
                    "bitbucket.deploy_keys.get",
                    "bitbucket.deploy_keys.create",
                    "bitbucket.deploy_keys.update",
                    "bitbucket.deploy_keys.delete",
                ],
                "default": False,
            },
        ],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.repos.delete",
        "provider": "bitbucket",
        "description": "Delete a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:delete"],
        "scope_options": [
            {
                "scope": "repository:delete",
                "label": "Delete repositories",
                "capabilities": ["bitbucket.repos.delete"],
                "default": False,
            },
        ],
        "destructive": True,
    },
    # --- Pull Requests ---
    {
        "capability_id": "bitbucket.pullrequests.list",
        "provider": "bitbucket",
        "description": "List pull requests for a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "state": {
                    "type": "string",
                    "description": "Filter by PR state",
                    "enum": ["OPEN", "MERGED", "DECLINED", "SUPERSEDED"],
                },
                "page": _PAGE,
                "pagelen": {
                    "type": "integer",
                    "description": "Results per page (max 50)",
                },
                "q": {
                    "type": "string",
                    "description": "Filter expression in Bitbucket query syntax, such as created_on > 2026-01-01",
                },
                "sort": {
                    "type": "string",
                    "description": "Field to sort by, prefix with - for descending, such as -created_on",
                },
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pullrequest"],
        "scope_options": [
            {
                "scope": "pullrequest",
                "label": "Read pull requests; comment on them and manage review tasks",
                "capabilities": [
                    "bitbucket.pullrequests.list",
                    "bitbucket.pullrequests.get",
                    "bitbucket.pullrequests.comments.list",
                    "bitbucket.pullrequests.diff",
                    "bitbucket.pullrequests.diffstat",
                    "bitbucket.pullrequests.commits",
                    "bitbucket.pullrequests.activity",
                    "bitbucket.pullrequests.statuses",
                    "bitbucket.pullrequests.tasks.list",
                    "bitbucket.pullrequests.comments.get",
                    "bitbucket.pullrequests.comments.update",
                    "bitbucket.pullrequests.comments.delete",
                    "bitbucket.pullrequests.comments.resolve",
                    "bitbucket.pullrequests.comments.reopen",
                    "bitbucket.pullrequests.tasks.get",
                    "bitbucket.pullrequests.tasks.update",
                    "bitbucket.pullrequests.tasks.delete",
                    "bitbucket.pullrequests.patch",
                    "bitbucket.pullrequests.conflicts",
                    "bitbucket.pullrequests.merge_task_status",
                    "bitbucket.pullrequests.mergeability",
                    "bitbucket.pullrequests.repo_activity",
                    "bitbucket.pullrequests.for_commit",
                    "bitbucket.pullrequests.for_user",
                    "bitbucket.default_reviewers.list",
                    "bitbucket.default_reviewers.effective",
                    "bitbucket.default_reviewers.get",
                    "bitbucket.merge_queues.pullrequests.list",
                    "bitbucket.merge_queues.pullrequests.get",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "bitbucket.pullrequests.get",
        "provider": "bitbucket",
        "description": "Get detailed information about a specific pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.create",
        "provider": "bitbucket",
        "description": "Create a new pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "title": {"type": "string", "description": "Pull request title"},
                "source_branch": {
                    "type": "string",
                    "description": "Source branch name",
                },
                "destination_branch": {
                    "type": "string",
                    "description": "Destination branch name (default: main branch)",
                },
                "description": {
                    "type": "string",
                    "description": "Pull request description (markdown)",
                },
                "close_source_branch": {
                    "type": "boolean",
                    "description": "Close source branch after merge",
                },
                "reviewers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of reviewer UUIDs",
                },
                "draft": {
                    "type": "boolean",
                    "description": "Open the pull request as a draft",
                },
                "source_repository": {
                    "type": "string",
                    "description": "Full name of the fork to merge from, like team/repo-fork, from bitbucket.repos.forks.list",
                },
                "source_commit": {
                    "type": "string",
                    "description": "Pin the source to this commit hash, from bitbucket.commits.list",
                },
            },
            "required": ["workspace", "repo_slug", "title", "source_branch"],
        },
        "required_scopes": ["pullrequest:write"],
        "scope_options": [
            {
                "scope": "pullrequest:write",
                "label": "Create, update, merge, approve, decline, comment, and manage tasks on pull requests",
                "capabilities": [
                    "bitbucket.pullrequests.create",
                    "bitbucket.pullrequests.update",
                    "bitbucket.pullrequests.merge",
                    "bitbucket.pullrequests.approve",
                    "bitbucket.pullrequests.unapprove",
                    "bitbucket.pullrequests.decline",
                    "bitbucket.pullrequests.request_changes",
                    "bitbucket.pullrequests.unrequest_changes",
                    "bitbucket.pullrequests.comments.create",
                    "bitbucket.pullrequests.tasks.create",
                    "bitbucket.pullrequests.tasks.resolve",
                    "bitbucket.merge_queues.pullrequests.remove",
                ],
                "default": False,
            },
        ],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.update",
        "provider": "bitbucket",
        "description": "Update an existing pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "title": {"type": "string", "description": "Updated title"},
                "description": {"type": "string", "description": "Updated description"},
                "destination_branch": {
                    "type": "string",
                    "description": "Updated destination branch",
                },
                "close_source_branch": {
                    "type": "boolean",
                    "description": "Close source branch after merge",
                },
                "reviewers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Updated list of reviewer UUIDs",
                },
                "draft": {
                    "type": "boolean",
                    "description": "Mark as draft (True) or ready for review (False)",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.merge",
        "provider": "bitbucket",
        "description": "Merge a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "merge_strategy": {
                    "type": "string",
                    "description": "Merge strategy",
                    "enum": [
                        "merge_commit",
                        "squash",
                        "fast_forward",
                        "squash_fast_forward",
                        "rebase_fast_forward",
                        "rebase_merge",
                    ],
                },
                "close_source_branch": {
                    "type": "boolean",
                    "description": "Close source branch after merge",
                },
                "message": {"type": "string", "description": "Merge commit message"},
                "async": {
                    "type": "boolean",
                    "description": "Run the merge in the background and return a task ID to poll",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.approve",
        "provider": "bitbucket",
        "description": "Approve a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.comments.list",
        "provider": "bitbucket",
        "description": "List comments on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "page": _PAGE,
                "pagelen": {"type": "integer", "description": "Results per page"},
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.comments.create",
        "provider": "bitbucket",
        "description": "Add a comment to a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "body": {"type": "string", "description": "Comment body (markdown)"},
                "inline": {
                    "type": "object",
                    "description": "Inline comment location (path, from, to)",
                    "properties": {
                        "path": {"type": "string"},
                        "from": {"type": "integer"},
                        "to": {"type": "integer"},
                    },
                },
                "path": {"type": "string"},
                "from": {"type": "integer"},
                "to": {"type": "integer"},
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "body"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    # --- Pipelines ---
    {
        "capability_id": "bitbucket.pipelines.list",
        "provider": "bitbucket",
        "description": "List pipelines for a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "sort": {
                    "type": "string",
                    "description": "Sort field (e.g. -created_on)",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
                "status": {
                    "type": "string",
                    "description": "Pipeline status to filter by, such as SUCCESSFUL, FAILED, or IN_PROGRESS",
                },
                "target_branch": {
                    "type": "string",
                    "description": "Branch name to filter by, from bitbucket.branches.list",
                },
                "target_ref_type": {
                    "type": "string",
                    "description": "Reference type to filter by",
                    "enum": ["branch", "tag", "named_branch", "bookmark"],
                },
                "target_ref_name": {
                    "type": "string",
                    "description": "Branch or tag name to filter by, from bitbucket.refs.list",
                },
                "target_commit_hash": {
                    "type": "string",
                    "description": "Commit hash to filter by, from bitbucket.commits.list",
                },
                "selector_type": {
                    "type": "string",
                    "description": "Pipeline definition type to filter by",
                    "enum": [
                        "default",
                        "branches",
                        "tags",
                        "bookmarks",
                        "custom",
                        "pull-requests",
                    ],
                },
                "selector_pattern": {
                    "type": "string",
                    "description": "Pipeline definition pattern to filter by, such as a custom pipeline name",
                },
                "trigger_type": {
                    "type": "string",
                    "description": "How the pipeline was started, such as PUSH, MANUAL, or SCHEDULE",
                },
                "creator_uuid": {
                    "type": "string",
                    "description": "Account UUID of the person who started it, from bitbucket.user.get",
                },
                "created_on": {
                    "type": "string",
                    "description": "Creation date to filter by, in ISO 8601 format",
                },
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline"],
        "scope_options": [
            {
                "scope": "pipeline",
                "label": "Read pipelines, steps, logs, and deployments; manage environments",
                "capabilities": [
                    "bitbucket.pipelines.list",
                    "bitbucket.pipelines.get",
                    "bitbucket.pipelines.steps.list",
                    "bitbucket.pipelines.steps.get",
                    "bitbucket.pipelines.steps.log",
                    "bitbucket.pipelines.steps.container_log",
                    "bitbucket.pipelines.test_reports.get",
                    "bitbucket.pipelines.test_reports.cases",
                    "bitbucket.pipelines.test_reports.case_reasons",
                    "bitbucket.pipelines.schedules.list",
                    "bitbucket.pipelines.schedules.get",
                    "bitbucket.pipelines.schedules.executions",
                    "bitbucket.pipelines.ssh.key_pair.get",
                    "bitbucket.pipelines.ssh.known_hosts.list",
                    "bitbucket.pipelines.ssh.known_hosts.get",
                    "bitbucket.pipelines.variables.list",
                    "bitbucket.pipelines.variables.get",
                    "bitbucket.pipelines.workspace_variables.list",
                    "bitbucket.pipelines.workspace_variables.get",
                    "bitbucket.pipelines.caches.list",
                    "bitbucket.pipelines.caches.content_uri",
                    "bitbucket.environments.list",
                    "bitbucket.environments.get",
                    "bitbucket.environments.create",
                    "bitbucket.environments.rename",
                    "bitbucket.environments.delete",
                    "bitbucket.deployments.list",
                    "bitbucket.deployments.get",
                    "bitbucket.deployments.variables.list",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "bitbucket.pipelines.get",
        "provider": "bitbucket",
        "description": "Get detailed information about a specific pipeline run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {"type": "string", "description": "Pipeline UUID"},
            },
            "required": ["workspace", "repo_slug", "pipeline_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.trigger",
        "provider": "bitbucket",
        "description": "Trigger a new pipeline run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "ref_name": {
                    "type": "string",
                    "description": "Branch or tag name (default: main)",
                },
                "ref_type": {
                    "type": "string",
                    "description": "Reference type",
                    "enum": ["branch", "tag"],
                },
                "selector": {
                    "type": "object",
                    "description": "Pipeline selector (type and pattern)",
                    "properties": {
                        "type": {
                            "type": "string",
                            "enum": ["custom", "branches", "tags"],
                        },
                        "pattern": {"type": "string"},
                    },
                },
                "variables": {
                    "type": "object",
                    "description": "Pipeline variables as key-value pairs",
                },
                "properties": {
                    "type": "object",
                    "description": "Alias for variables (per spec)",
                },
                "commit_hash": {
                    "type": "string",
                    "description": "Commit to run on, from bitbucket.commits.list; without ref_name it needs a selector",
                },
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline:write"],
        "scope_options": [
            {
                "scope": "pipeline:write",
                "label": "Trigger and stop pipelines; manage schedules and caches",
                "capabilities": [
                    "bitbucket.pipelines.trigger",
                    "bitbucket.pipelines.stop",
                    "bitbucket.pipelines.schedules.create",
                    "bitbucket.pipelines.schedules.update",
                    "bitbucket.pipelines.schedules.delete",
                    "bitbucket.pipelines.caches.delete",
                    "bitbucket.pipelines.caches.delete_by_name",
                ],
                "default": False,
            },
        ],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.stop",
        "provider": "bitbucket",
        "description": "Stop a running pipeline",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {"type": "string"},
            },
            "required": ["workspace", "repo_slug", "pipeline_uuid"],
        },
        "required_scopes": ["pipeline:write"],
        "destructive": True,
    },
    # --- Pull request extras ---
    {
        "capability_id": "bitbucket.pullrequests.diff",
        "provider": "bitbucket",
        "description": "Fetch the unified diff for a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "context": {
                    "type": "integer",
                    "description": "Number of context lines around each hunk",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.diffstat",
        "provider": "bitbucket",
        "description": "File-level change summary for a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.commits",
        "provider": "bitbucket",
        "description": "List commits on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.activity",
        "provider": "bitbucket",
        "description": "Pull request activity feed (approvals, comments, updates)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.statuses",
        "provider": "bitbucket",
        "description": "List build/commit statuses on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "q": {
                    "type": "string",
                    "description": 'Filter expression in Bitbucket query syntax, such as state="SUCCESSFUL"',
                },
                "sort": {
                    "type": "string",
                    "description": "Field to sort by, prefix with - for descending, such as -created_on",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.decline",
        "provider": "bitbucket",
        "description": "Decline (close without merge) a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.unapprove",
        "provider": "bitbucket",
        "description": "Withdraw an approval on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.request_changes",
        "provider": "bitbucket",
        "description": "Request changes on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.unrequest_changes",
        "provider": "bitbucket",
        "description": "Withdraw a request-changes on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    # --- PR tasks ---
    {
        "capability_id": "bitbucket.pullrequests.tasks.list",
        "provider": "bitbucket",
        "description": "List review tasks on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "page": _PAGE,
                "pagelen": _PAGELEN,
                "q": {
                    "type": "string",
                    "description": 'Filter expression in Bitbucket query syntax, such as state="UNRESOLVED"',
                },
                "sort": {
                    "type": "string",
                    "description": "Field to sort by, prefix with - for descending, such as -created_on",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.tasks.create",
        "provider": "bitbucket",
        "description": "Add a review task on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "content": {"type": "string", "description": "Task content"},
                "comment_id": {
                    "type": "integer",
                    "description": "Anchor the task to an existing comment",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "content"],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.tasks.resolve",
        "provider": "bitbucket",
        "description": "Mark a review task as resolved",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "task_id": {
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.tasks.list",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "pull_request_id",
                "task_id",
            ],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    # --- Commits ---
    {
        "capability_id": "bitbucket.commits.list",
        "provider": "bitbucket",
        "description": "List commits on a repository or branch",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "branch": {"type": "string"},
                "include": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Refs to include",
                },
                "exclude": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Refs to exclude",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.get",
        "provider": "bitbucket",
        "description": "Get a single commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {"type": "string", "description": "Commit SHA"},
            },
            "required": ["workspace", "repo_slug", "commit"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.diff",
        "provider": "bitbucket",
        "description": "Diff between two commits",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "spec": {
                    "type": "string",
                    "description": "Commit spec, e.g. 'sha1..sha2'",
                },
                "context": {"type": "integer"},
                "path": {"type": "string"},
                "ignore_whitespace": {
                    "type": "boolean",
                    "description": "Ignore whitespace changes",
                },
                "binary": {
                    "type": "boolean",
                    "description": "Include binary files, True when omitted",
                },
                "renames": {
                    "type": "boolean",
                    "description": "Detect renamed files, True when omitted",
                },
                "topic": {
                    "type": "boolean",
                    "description": "Diff against the merge base instead of the second commit (three-dot diff)",
                },
            },
            "required": ["workspace", "repo_slug", "spec"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.statuses.list",
        "provider": "bitbucket",
        "description": "List build statuses on a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {"type": "string"},
                "page": _PAGE,
                "pagelen": _PAGELEN,
                "refname": {
                    "type": "string",
                    "description": "Only return statuses for this branch or tag, plus those set without one",
                },
                "q": {
                    "type": "string",
                    "description": 'Filter expression in Bitbucket query syntax, such as state="SUCCESSFUL"',
                },
                "sort": {
                    "type": "string",
                    "description": "Field to sort by, prefix with - for descending, such as -created_on",
                },
            },
            "required": ["workspace", "repo_slug", "commit"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.statuses.set",
        "provider": "bitbucket",
        "description": "Post a build status to a commit (idempotent on key+commit)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {"type": "string"},
                "key": {"type": "string", "description": "Stable status key"},
                "state": {
                    "type": "string",
                    "enum": ["SUCCESSFUL", "FAILED", "INPROGRESS", "STOPPED"],
                },
                "url": {"type": "string"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "refname": {"type": "string"},
            },
            "required": [
                "workspace",
                "repo_slug",
                "commit",
                "key",
                "state",
                "url",
            ],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    # --- Branches ---
    {
        "capability_id": "bitbucket.branches.list",
        "provider": "bitbucket",
        "description": "List branches in a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "q": {"type": "string"},
                "sort": {"type": "string"},
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.branches.get",
        "provider": "bitbucket",
        "description": "Get a branch by name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "branch": {"type": "string"},
            },
            "required": ["workspace", "repo_slug", "branch"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.branches.create",
        "provider": "bitbucket",
        "description": "Create a branch from a target commit hash",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "name": {"type": "string"},
                "target_hash": {"type": "string", "description": "Commit SHA"},
            },
            "required": ["workspace", "repo_slug", "name", "target_hash"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.branches.delete",
        "provider": "bitbucket",
        "description": "Delete a branch by name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "branch": {"type": "string"},
            },
            "required": ["workspace", "repo_slug", "branch"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    # --- Tags ---
    {
        "capability_id": "bitbucket.tags.list",
        "provider": "bitbucket",
        "description": "List tags in a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "q": {"type": "string"},
                "sort": {"type": "string"},
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.tags.create",
        "provider": "bitbucket",
        "description": "Create a tag at a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "name": {"type": "string"},
                "target_hash": {"type": "string"},
                "message": {"type": "string"},
            },
            "required": ["workspace", "repo_slug", "name", "target_hash"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.tags.delete",
        "provider": "bitbucket",
        "description": "Delete a tag by name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "tag_name": {"type": "string"},
            },
            "required": ["workspace", "repo_slug", "tag_name"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    # --- Source ---
    {
        "capability_id": "bitbucket.source.read",
        "provider": "bitbucket",
        "description": "Read a file or directory at a ref",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "type": "string",
                    "description": "Commit SHA, branch, or tag",
                },
                "path": {"type": "string"},
                "format": {
                    "type": "string",
                    "description": "Use 'meta' for metadata-only",
                },
                "q": {
                    "type": "string",
                    "description": 'Filter expression for directory entries, such as path ~ ".py"',
                },
                "sort": {
                    "type": "string",
                    "description": "Field to sort directory entries by, such as -path",
                },
                "max_depth": {
                    "type": "integer",
                    "description": "List subdirectories recursively down to this depth",
                },
            },
            "required": ["workspace", "repo_slug", "commit", "path"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.source.write",
        "provider": "bitbucket",
        "description": "Commit one or more files via multipart form",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "branch": {"type": "string"},
                "message": {"type": "string"},
                "author": {"type": "string", "description": "RFC 5322 author string"},
                "files": {
                    "type": "object",
                    "description": "Map of path -> file content (string)",
                },
                "parent": {
                    "type": "string",
                    "description": "Commit hash the new commit must build on, from bitbucket.commits.list",
                },
                "delete_paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "File paths to delete in the same commit, from bitbucket.source.read",
                },
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    # --- Downloads ---
    {
        "capability_id": "bitbucket.downloads.list",
        "provider": "bitbucket",
        "description": "List downloadable artifacts on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.downloads.get",
        "provider": "bitbucket",
        "description": "Get a short-lived link to download a repository download artifact",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "filename": {
                    "type": "string",
                    "description": "File name from bitbucket.downloads.list",
                    "x-enum-from": "bitbucket.downloads.list",
                },
            },
            "required": ["workspace", "repo_slug", "filename"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.downloads.delete",
        "provider": "bitbucket",
        "description": "Delete a download artifact",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "filename": {"type": "string"},
            },
            "required": ["workspace", "repo_slug", "filename"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    # --- User / workspaces ---
    {
        "capability_id": "bitbucket.user.get",
        "provider": "bitbucket",
        "description": "Get the authenticated user's account",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["account"],
        "scope_options": [
            {
                "scope": "account",
                "label": "Read your profile, workspaces, members, permissions, and keys",
                "capabilities": [
                    "bitbucket.user.get",
                    "bitbucket.workspaces.list",
                    "bitbucket.user.repository_permissions.list",
                    "bitbucket.workspaces.get",
                    "bitbucket.workspaces.members.list",
                    "bitbucket.workspaces.members.get",
                    "bitbucket.workspaces.permissions.list",
                    "bitbucket.workspaces.permissions.repositories.list",
                    "bitbucket.workspaces.gpg_public_key",
                    "bitbucket.user.workspaces.permission",
                    "bitbucket.users.get",
                    "bitbucket.users.ssh_keys.list",
                    "bitbucket.users.ssh_keys.get",
                    "bitbucket.users.gpg_keys.list",
                    "bitbucket.users.gpg_keys.get",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bitbucket.workspaces.list",
        "provider": "bitbucket",
        "description": "List workspaces the authenticated user can access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role": {
                    "type": "string",
                    "enum": ["owner", "collaborator", "member"],
                    "description": "Deprecated: owner lists only workspaces you administer; use administrator",
                },
                "administrator": {
                    "type": "boolean",
                    "description": "Only list workspaces where you are an admin",
                },
                "sort": {
                    "type": "string",
                    "description": "Field to sort by, such as workspace.slug; prefix with - for descending",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
        },
        "required_scopes": ["account"],
    },
    # --- Webhooks ---
    {
        "capability_id": "bitbucket.webhooks.list",
        "provider": "bitbucket",
        "description": "List webhooks configured on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["webhook"],
        "scope_options": [
            {
                "scope": "webhook",
                "label": "Manage repository and workspace webhooks",
                "capabilities": [
                    "bitbucket.webhooks.list",
                    "bitbucket.webhooks.create",
                    "bitbucket.webhooks.delete",
                    "bitbucket.webhooks.get",
                    "bitbucket.webhooks.update",
                    "bitbucket.workspaces.hooks.list",
                    "bitbucket.workspaces.hooks.get",
                    "bitbucket.workspaces.hooks.create",
                    "bitbucket.workspaces.hooks.update",
                    "bitbucket.workspaces.hooks.delete",
                    "bitbucket.hook_events.list",
                    "bitbucket.hook_events.types",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bitbucket.webhooks.create",
        "provider": "bitbucket",
        "description": "Subscribe a webhook to a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "url": {"type": "string"},
                "description": {"type": "string"},
                "active": {"type": "boolean"},
                "events": {"type": "array", "items": {"type": "string"}},
                "secret": {
                    "type": "string",
                    "description": "Secret used to sign deliveries; it is never returned in responses",
                },
            },
            "required": ["workspace", "repo_slug", "url"],
        },
        "required_scopes": ["webhook"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.webhooks.delete",
        "provider": "bitbucket",
        "description": "Unsubscribe a webhook from a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "uid": {
                    "type": "string",
                    "description": "Webhook UID",
                    "x-enum-from": "bitbucket.webhooks.list",
                },
            },
            "required": ["workspace", "repo_slug", "uid"],
        },
        "required_scopes": ["webhook"],
        "destructive": True,
    },
    # --- Uploads, bulk annotations, search, snippet content ---
    {
        "capability_id": "bitbucket.downloads.upload",
        "provider": "bitbucket",
        "description": "Upload small text files to a repository's Downloads",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "files": {
                    "type": "object",
                    "description": "Map of file name to text content to upload",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["workspace", "repo_slug", "files"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.reports.annotations.bulk_upsert",
        "provider": "bitbucket",
        "description": "Create or replace up to 100 annotations on a report",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "type": "string",
                    "description": "Commit hash from bitbucket.commits.list",
                },
                "report_id": {
                    "type": "string",
                    "description": "Report ID or UUID from bitbucket.reports.list",
                    "x-enum-from": "bitbucket.reports.list",
                },
                "annotations": {
                    "type": "array",
                    "description": "Annotations, each with external_id, annotation_type, and summary",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {
                        "type": "object",
                        "properties": {
                            "external_id": {"type": "string"},
                            "annotation_type": {
                                "type": "string",
                                "enum": ["VULNERABILITY", "CODE_SMELL", "BUG"],
                            },
                            "summary": {"type": "string"},
                            "details": {"type": "string"},
                            "path": {"type": "string"},
                            "line": {"type": "integer"},
                            "result": {
                                "type": "string",
                                "enum": ["PASSED", "FAILED", "SKIPPED", "IGNORED"],
                            },
                            "severity": {
                                "type": "string",
                                "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
                            },
                            "link": {"type": "string"},
                        },
                        "required": ["external_id", "annotation_type", "summary"],
                    },
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "commit",
                "report_id",
                "annotations",
            ],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.workspaces.code_search",
        "provider": "bitbucket",
        "description": "Search code across the repositories of a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "search_term": {
                    "type": "string",
                    "description": "Text to search for, up to 1024 characters",
                },
                "filters": {
                    "type": "object",
                    "description": "Filter such as {attribute: language, eq: go}",
                    "properties": {
                        "attribute": {"type": "string"},
                        "eq": {"type": "string"},
                    },
                },
                "max_results": {
                    "type": "integer",
                    "description": "Results per page, 1 to 100 (default 50)",
                    "minimum": 1,
                    "maximum": 100,
                },
                "next_cursor": {
                    "type": "string",
                    "description": "Cursor from the previous page's pagination.next_cursor",
                },
                "request_id": {
                    "type": "string",
                    "description": "request_id from the previous page, sent with next_cursor",
                },
            },
            "required": ["workspace", "search_term"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.snippets.create",
        "provider": "bitbucket",
        "description": "Create a snippet from one or more text files",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "title": {"type": "string", "description": "Snippet title"},
                "is_private": {
                    "type": "boolean",
                    "description": "Whether the snippet is private",
                },
                "files": {
                    "type": "object",
                    "description": "Map of file name to text content",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["workspace", "files"],
        },
        "required_scopes": ["snippet:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.snippets.update",
        "provider": "bitbucket",
        "description": "Change a snippet's title, privacy, or files",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "type": "string",
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "node_id": {
                    "type": "string",
                    "description": "Latest revision hash, to reject the edit if someone else changed it",
                },
                "title": {"type": "string", "description": "New snippet title"},
                "is_private": {
                    "type": "boolean",
                    "description": "Whether the snippet is private",
                },
                "files": {
                    "type": "object",
                    "description": "Map of file name to new text content",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["workspace", "encoded_id"],
        },
        "required_scopes": ["snippet:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.snippets.files.get",
        "provider": "bitbucket",
        "description": "Read the text of one file in a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "type": "string",
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "path": {
                    "type": "string",
                    "description": "File name from bitbucket.snippets.get",
                },
                "node_id": {
                    "type": "string",
                    "description": "Revision hash from bitbucket.snippets.commits.list; omit for latest",
                },
            },
            "required": ["workspace", "encoded_id", "path"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.is_watching",
        "provider": "bitbucket",
        "description": "Check whether you are watching a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "type": "string",
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
            },
            "required": ["workspace", "encoded_id"],
        },
        "required_scopes": ["snippet"],
    },
    # --- Pull request comments, tasks, reviewers, and merge queues ---
    {
        "capability_id": "bitbucket.pullrequests.comments.get",
        "provider": "bitbucket",
        "description": "Get one comment on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "comment_id": {
                    "description": "Comment ID from bitbucket.pullrequests.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.comments.list",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "comment_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.comments.update",
        "provider": "bitbucket",
        "description": "Edit the text of a pull request comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "comment_id": {
                    "description": "Comment ID from bitbucket.pullrequests.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.comments.list",
                },
                "content": {"description": "Text in Markdown", "type": "string"},
            },
            "required": [
                "workspace",
                "repo_slug",
                "pull_request_id",
                "comment_id",
                "content",
            ],
        },
        "required_scopes": ["pullrequest"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.comments.delete",
        "provider": "bitbucket",
        "description": "Delete a pull request comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "comment_id": {
                    "description": "Comment ID from bitbucket.pullrequests.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.comments.list",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "comment_id"],
        },
        "required_scopes": ["pullrequest"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.comments.resolve",
        "provider": "bitbucket",
        "description": "Resolve a pull request comment thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "comment_id": {
                    "description": "Comment ID from bitbucket.pullrequests.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.comments.list",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "comment_id"],
        },
        "required_scopes": ["pullrequest"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.comments.reopen",
        "provider": "bitbucket",
        "description": "Reopen a resolved pull request comment thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "comment_id": {
                    "description": "Comment ID from bitbucket.pullrequests.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.comments.list",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "comment_id"],
        },
        "required_scopes": ["pullrequest"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.tasks.get",
        "provider": "bitbucket",
        "description": "Get one review task on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "task_id": {
                    "description": "Task ID from bitbucket.pullrequests.tasks.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.tasks.list",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "task_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.tasks.update",
        "provider": "bitbucket",
        "description": "Edit or reopen a review task on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "task_id": {
                    "description": "Task ID from bitbucket.pullrequests.tasks.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.tasks.list",
                },
                "content": {"description": "Text in Markdown", "type": "string"},
                "state": {
                    "description": "New task state",
                    "enum": ["RESOLVED", "UNRESOLVED"],
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "task_id"],
        },
        "required_scopes": ["pullrequest"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.tasks.delete",
        "provider": "bitbucket",
        "description": "Delete a review task on a pull request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "task_id": {
                    "description": "Task ID from bitbucket.pullrequests.tasks.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.pullrequests.tasks.list",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "task_id"],
        },
        "required_scopes": ["pullrequest"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pullrequests.patch",
        "provider": "bitbucket",
        "description": "Fetch a pull request as a git patch series",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.conflicts",
        "provider": "bitbucket",
        "description": "List file conflicts that block a pull request merge",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.merge_task_status",
        "provider": "bitbucket",
        "description": "Get the status of an asynchronous merge",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "task_id": {
                    "description": "Merge task ID from the Location header of an async merge",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id", "task_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.mergeability",
        "provider": "bitbucket",
        "description": "Check whether a pull request can be merged now",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pull_request_id": _PR_ID,
                "q": {
                    "description": "BBQL filter to exclude expensive checks",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "pull_request_id"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.repo_activity",
        "provider": "bitbucket",
        "description": "Activity feed across all pull requests in a repo",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.for_commit",
        "provider": "bitbucket",
        "description": "List pull requests that contain a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "commit"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.pullrequests.for_user",
        "provider": "bitbucket",
        "description": "List pull requests a user authored across a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "state": {
                    "description": "Filter by state",
                    "enum": ["OPEN", "MERGED", "DECLINED", "SUPERSEDED"],
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "selected_user"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.default_reviewers.list",
        "provider": "bitbucket",
        "description": "List a repository's default reviewers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.default_reviewers.effective",
        "provider": "bitbucket",
        "description": "List effective default reviewers incl. project ones",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.default_reviewers.get",
        "provider": "bitbucket",
        "description": "Check if a user is a default reviewer of a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "target_username": {
                    "description": "User UUID in braces from bitbucket.default_reviewers.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "target_username"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.default_reviewers.add",
        "provider": "bitbucket",
        "description": "Add a user to a repository's default reviewers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "target_username": {
                    "description": "User UUID in braces from bitbucket.workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "target_username"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.default_reviewers.remove",
        "provider": "bitbucket",
        "description": "Remove a user from a repository's default reviewers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "target_username": {
                    "description": "User UUID in braces from bitbucket.default_reviewers.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "target_username"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.merge_queues.list",
        "provider": "bitbucket",
        "description": "List merge queues configured on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "target_branch": {
                    "description": "Only queues targeting this branch name",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.merge_queues.get",
        "provider": "bitbucket",
        "description": "Get one merge queue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "merge_queue_uuid": {
                    "description": "Merge queue UUID from bitbucket.merge_queues.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.merge_queues.list",
                },
            },
            "required": ["workspace", "repo_slug", "merge_queue_uuid"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.merge_queues.pullrequests.list",
        "provider": "bitbucket",
        "description": "List pull requests waiting in a merge queue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "merge_queue_uuid": {
                    "description": "Merge queue UUID from bitbucket.merge_queues.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.merge_queues.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "merge_queue_uuid"],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.merge_queues.pullrequests.get",
        "provider": "bitbucket",
        "description": "Get a pull request's position in a merge queue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "merge_queue_uuid": {
                    "description": "Merge queue UUID from bitbucket.merge_queues.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.merge_queues.list",
                },
                "pullrequest_id": {
                    "description": "Pull request ID from bitbucket.merge_queues.pullrequests.list",
                    "type": "integer",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "merge_queue_uuid",
                "pullrequest_id",
            ],
        },
        "required_scopes": ["pullrequest"],
    },
    {
        "capability_id": "bitbucket.merge_queues.pullrequests.remove",
        "provider": "bitbucket",
        "description": "Remove a pull request from a merge queue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "merge_queue_uuid": {
                    "description": "Merge queue UUID from bitbucket.merge_queues.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.merge_queues.list",
                },
                "pullrequest_id": {
                    "description": "Pull request ID from bitbucket.merge_queues.pullrequests.list",
                    "type": "integer",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "merge_queue_uuid",
                "pullrequest_id",
            ],
        },
        "required_scopes": ["pullrequest:write"],
        "destructive": True,
    },
    # --- Repository settings and permissions ---
    {
        "capability_id": "bitbucket.repos.update",
        "provider": "bitbucket",
        "description": "Update a repository's settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "name": {
                    "description": "Human-readable repository name",
                    "type": "string",
                },
                "description": {
                    "description": "Repository description",
                    "type": "string",
                },
                "is_private": {
                    "description": "Whether the repository is private",
                    "type": "boolean",
                },
                "language": {
                    "description": "Primary programming language, lowercase",
                    "type": "string",
                },
                "project": {
                    "description": "Project key to move the repo into, from bitbucket.projects.list",
                    "type": "string",
                },
                "mainbranch": {
                    "description": "Name of the main branch, from bitbucket.branches.list",
                    "type": "string",
                },
                "fork_policy": {
                    "description": "Who may fork the repository",
                    "enum": ["allow_forks", "no_public_forks", "no_forks"],
                    "type": "string",
                },
                "has_wiki": {
                    "description": "Whether the repository wiki is enabled",
                    "type": "boolean",
                },
                "website": {"description": "Project website URL", "type": "string"},
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.repos.forks.list",
        "provider": "bitbucket",
        "description": "List forks of a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "sort": {
                    "description": "Field to sort by; prefix with - for descending",
                    "type": "string",
                },
                "role": {
                    "description": "Filter by your role",
                    "enum": ["admin", "contributor", "member", "owner"],
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.repos.forks.create",
        "provider": "bitbucket",
        "description": "Fork a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "name": {
                    "description": "Name for the fork; defaults to the source name",
                    "type": "string",
                },
                "target_workspace": {
                    "description": "Workspace slug to fork into, from bitbucket.workspaces.list",
                    "type": "string",
                },
                "description": {"description": "Fork description", "type": "string"},
                "is_private": {
                    "description": "Whether the fork is private",
                    "type": "boolean",
                },
                "project": {
                    "description": "Project key in the target workspace, from bitbucket.projects.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.repos.watchers.list",
        "provider": "bitbucket",
        "description": "List users watching a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.repos.permissions.users.list",
        "provider": "bitbucket",
        "description": "List explicit user permissions on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.repos.permissions.users.get",
        "provider": "bitbucket",
        "description": "Get a user's explicit permission on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "selected_user_id": {
                    "description": "User UUID in braces or Atlassian account ID, from bitbucket.workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "selected_user_id"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.repos.permissions.users.set",
        "provider": "bitbucket",
        "description": "Grant or change a user's permission on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "selected_user_id": {
                    "description": "User UUID in braces or Atlassian account ID, from bitbucket.workspaces.members.list",
                    "type": "string",
                },
                "permission": {
                    "description": "Permission to grant",
                    "enum": ["read", "write", "admin"],
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "selected_user_id", "permission"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.repos.permissions.users.delete",
        "provider": "bitbucket",
        "description": "Remove a user's explicit repository permission",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "selected_user_id": {
                    "description": "User UUID in braces or Atlassian account ID, from bitbucket.workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "selected_user_id"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.repos.permissions.groups.list",
        "provider": "bitbucket",
        "description": "List explicit group permissions on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.repos.permissions.groups.get",
        "provider": "bitbucket",
        "description": "Get a group's explicit permission on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "group_slug": {
                    "description": "Group slug from the workspace's user groups",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "group_slug"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.repos.permissions.groups.set",
        "provider": "bitbucket",
        "description": "Grant or change a group's repository permission",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "group_slug": {
                    "description": "Group slug from the workspace's user groups",
                    "type": "string",
                },
                "permission": {
                    "description": "Permission to grant",
                    "enum": ["read", "write", "admin"],
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "group_slug", "permission"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.repos.permissions.groups.delete",
        "provider": "bitbucket",
        "description": "Remove a group's explicit repository permission",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "group_slug": {
                    "description": "Group slug from the workspace's user groups",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "group_slug"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.repos.override_settings.get",
        "provider": "bitbucket",
        "description": "Show which repo settings override the project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.repos.override_settings.set",
        "provider": "bitbucket",
        "description": "Choose which repo settings override the project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "settings": {
                    "additionalProperties": {"type": "boolean"},
                    "description": "Setting name to override flag, as returned by override_settings.get",
                    "type": "object",
                },
            },
            "required": ["workspace", "repo_slug", "settings"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.user.repository_permissions.list",
        "provider": "bitbucket",
        "description": "List your permissions on repos in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "sort": {
                    "description": "Field to sort by; prefix with - for descending",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.webhooks.get",
        "provider": "bitbucket",
        "description": "Get one repository webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "uid": {
                    "description": "Webhook UUID from bitbucket.webhooks.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.webhooks.list",
                },
            },
            "required": ["workspace", "repo_slug", "uid"],
        },
        "required_scopes": ["webhook"],
    },
    {
        "capability_id": "bitbucket.webhooks.update",
        "provider": "bitbucket",
        "description": "Update a repository webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "uid": {
                    "description": "Webhook UUID from bitbucket.webhooks.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.webhooks.list",
                },
                "url": {
                    "description": "HTTPS endpoint that receives event payloads",
                    "type": "string",
                },
                "description": {
                    "description": "Label shown in Bitbucket",
                    "type": "string",
                },
                "active": {
                    "description": "Whether deliveries are enabled",
                    "type": "boolean",
                },
                "events": {
                    "description": "Event keys from bitbucket.hook_events.list, for example repo:push",
                    "items": {"type": "string"},
                    "type": "array",
                },
                "secret": {
                    "description": "Shared secret used to sign deliveries with HMAC",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "uid"],
        },
        "required_scopes": ["webhook"],
        "destructive": True,
    },
    # --- Commits, refs, and reports ---
    {
        "capability_id": "bitbucket.commits.approve",
        "provider": "bitbucket",
        "description": "Approve a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "commit"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.commits.unapprove",
        "provider": "bitbucket",
        "description": "Withdraw your approval of a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "commit"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.commits.comments.list",
        "provider": "bitbucket",
        "description": "List comments on a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "sort": {
                    "description": "Field to sort by; prefix with - for descending",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "commit"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.comments.get",
        "provider": "bitbucket",
        "description": "Get one comment on a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "comment_id": {
                    "description": "Comment ID from bitbucket.commits.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.commits.comments.list",
                },
            },
            "required": ["workspace", "repo_slug", "commit", "comment_id"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.comments.create",
        "provider": "bitbucket",
        "description": "Comment on a commit, optionally inline",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "content": {"description": "Text in Markdown", "type": "string"},
                "path": {
                    "description": "File path for an inline comment, from bitbucket.commits.diffstat",
                    "type": "string",
                },
                "line_to": {
                    "description": "Line in the new file version for an inline comment",
                    "type": "integer",
                },
                "line_from": {
                    "description": "Line in the old file version for an inline comment",
                    "type": "integer",
                },
                "parent_id": {
                    "description": "Comment ID to reply to, from bitbucket.commits.comments.list",
                    "type": "integer",
                },
            },
            "required": ["workspace", "repo_slug", "commit", "content"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.commits.comments.update",
        "provider": "bitbucket",
        "description": "Edit a commit comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "comment_id": {
                    "description": "Comment ID from bitbucket.commits.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.commits.comments.list",
                },
                "content": {"description": "Text in Markdown", "type": "string"},
            },
            "required": ["workspace", "repo_slug", "commit", "comment_id", "content"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.commits.comments.delete",
        "provider": "bitbucket",
        "description": "Delete a commit comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "comment_id": {
                    "description": "Comment ID from bitbucket.commits.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.commits.comments.list",
                },
            },
            "required": ["workspace", "repo_slug", "commit", "comment_id"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.commits.diffstat",
        "provider": "bitbucket",
        "description": "File-level change summary between two revisions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "spec": {
                    "description": "Revision spec, such as a commit hash or 'main..feature'",
                    "type": "string",
                },
                "path": {"description": "Limit to this file path", "type": "string"},
                "ignore_whitespace": {
                    "description": "Ignore whitespace changes",
                    "type": "boolean",
                },
                "merge": {
                    "description": "Diff against the merge base (default true)",
                    "type": "boolean",
                },
                "renames": {
                    "description": "Detect renames (default true)",
                    "type": "boolean",
                },
                "topic": {
                    "description": "Topic-branch style diff (default true)",
                    "type": "boolean",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "spec"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.patch",
        "provider": "bitbucket",
        "description": "Fetch a git patch series for a revision spec",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "spec": {
                    "description": "Revision spec, such as a commit hash or 'main..feature'",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "spec"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.merge_base",
        "provider": "bitbucket",
        "description": "Find the best common ancestor of two commits",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "revspec": {
                    "description": "Two commits as 'hash1..hash2', from bitbucket.commits.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "revspec"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.file_conflicts",
        "provider": "bitbucket",
        "description": "List files that conflict between two revisions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "spec": {
                    "description": "Revision spec, such as a commit hash or 'main..feature'",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "spec"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.list_by_refs",
        "provider": "bitbucket",
        "description": "List commits reachable from some refs and not others, for long ref lists",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "revision": {
                    "type": "string",
                    "description": "Branch, tag, or commit to start from, from bitbucket.refs.list",
                },
                "include": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Refs or hashes whose history to include, from bitbucket.refs.list",
                },
                "exclude": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Refs or hashes whose history to leave out, from bitbucket.refs.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.statuses.get",
        "provider": "bitbucket",
        "description": "Get one build status on a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "key": {
                    "description": "Status key from bitbucket.commits.statuses.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "commit", "key"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.commits.statuses.update",
        "provider": "bitbucket",
        "description": "Update an existing build status on a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "key": {
                    "description": "Status key from bitbucket.commits.statuses.list",
                    "type": "string",
                },
                "state": {
                    "description": "Build state",
                    "enum": ["SUCCESSFUL", "FAILED", "INPROGRESS", "STOPPED"],
                    "type": "string",
                },
                "name": {"description": "Display name of the build", "type": "string"},
                "url": {"description": "Link to the build result", "type": "string"},
                "description": {
                    "description": "Short description of the build result",
                    "type": "string",
                },
                "refname": {
                    "description": "Branch or tag name the build ran on",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "commit", "key"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.refs.list",
        "provider": "bitbucket",
        "description": "List branches and tags together",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "sort": {
                    "description": "Field to sort by; prefix with - for descending",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.tags.get",
        "provider": "bitbucket",
        "description": "Get a tag by name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "name": {
                    "description": "Tag name from bitbucket.tags.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "name"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.source.root",
        "provider": "bitbucket",
        "description": "List the root directory of the main branch",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.source.history",
        "provider": "bitbucket",
        "description": "List commits that changed a file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash, branch, or tag to start from",
                    "type": "string",
                },
                "path": {
                    "description": "File path in the repository, from bitbucket.source.read",
                    "type": "string",
                },
                "renames": {
                    "description": "Follow renames (default true)",
                    "type": "boolean",
                },
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "sort": {
                    "description": "Field to sort by; prefix with - for descending",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "commit", "path"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.reports.list",
        "provider": "bitbucket",
        "description": "List code insight reports on a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "commit"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.reports.get",
        "provider": "bitbucket",
        "description": "Get one code insight report",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "report_id": {
                    "description": "Report ID or UUID from bitbucket.reports.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.reports.list",
                },
            },
            "required": ["workspace", "repo_slug", "commit", "report_id"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.reports.upsert",
        "provider": "bitbucket",
        "description": "Create or replace a code insight report on a commit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "report_id": {
                    "description": "Your stable report ID, for example mycompany-security-scan",
                    "type": "string",
                },
                "title": {"description": "Report title", "type": "string"},
                "details": {"description": "Report summary text", "type": "string"},
                "report_type": {
                    "description": "Kind of report",
                    "enum": ["SECURITY", "COVERAGE", "TEST", "BUG"],
                    "type": "string",
                },
                "reporter": {
                    "description": "Name of the tool that produced the report",
                    "type": "string",
                },
                "link": {"description": "URL to the full report", "type": "string"},
                "result": {
                    "description": "Overall result",
                    "enum": ["PASSED", "FAILED", "PENDING"],
                    "type": "string",
                },
                "logo_url": {
                    "description": "URL of the reporter logo",
                    "type": "string",
                },
                "data": {
                    "description": "Key metrics shown on the report",
                    "items": {
                        "properties": {
                            "title": {"type": "string"},
                            "type": {"type": "string"},
                            "value": {},
                        },
                        "type": "object",
                    },
                    "type": "array",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "commit",
                "report_id",
                "title",
                "report_type",
            ],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.reports.delete",
        "provider": "bitbucket",
        "description": "Delete a code insight report",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "report_id": {
                    "description": "Report ID or UUID from bitbucket.reports.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.reports.list",
                },
            },
            "required": ["workspace", "repo_slug", "commit", "report_id"],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.reports.annotations.list",
        "provider": "bitbucket",
        "description": "List annotations on a code insight report",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "report_id": {
                    "description": "Report ID or UUID from bitbucket.reports.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.reports.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "commit", "report_id"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.reports.annotations.get",
        "provider": "bitbucket",
        "description": "Get one annotation on a code insight report",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "report_id": {
                    "description": "Report ID or UUID from bitbucket.reports.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.reports.list",
                },
                "annotation_id": {
                    "description": "Annotation ID or UUID from bitbucket.reports.annotations.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.reports.annotations.list",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "commit",
                "report_id",
                "annotation_id",
            ],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.reports.annotations.upsert",
        "provider": "bitbucket",
        "description": "Create or replace one report annotation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "report_id": {
                    "description": "Report ID or UUID from bitbucket.reports.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.reports.list",
                },
                "annotation_id": {
                    "description": "Your stable annotation ID, unique within the report",
                    "type": "string",
                },
                "annotation_type": {
                    "description": "Kind of finding",
                    "enum": ["VULNERABILITY", "CODE_SMELL", "BUG"],
                    "type": "string",
                },
                "summary": {
                    "description": "One-line description of the finding",
                    "type": "string",
                },
                "details": {
                    "description": "Longer description of the finding",
                    "type": "string",
                },
                "path": {
                    "description": "File path the finding refers to",
                    "type": "string",
                },
                "line": {
                    "description": "Line number the finding refers to",
                    "type": "integer",
                },
                "result": {
                    "description": "Finding outcome",
                    "enum": ["PASSED", "FAILED", "SKIPPED", "IGNORED"],
                    "type": "string",
                },
                "severity": {
                    "description": "Finding severity",
                    "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
                    "type": "string",
                },
                "link": {
                    "description": "URL with more detail on the finding",
                    "type": "string",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "commit",
                "report_id",
                "annotation_id",
                "annotation_type",
                "summary",
            ],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.reports.annotations.delete",
        "provider": "bitbucket",
        "description": "Delete one report annotation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "commit": {
                    "description": "Commit hash from bitbucket.commits.list",
                    "type": "string",
                },
                "report_id": {
                    "description": "Report ID or UUID from bitbucket.reports.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.reports.list",
                },
                "annotation_id": {
                    "description": "Annotation ID or UUID from bitbucket.reports.annotations.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.reports.annotations.list",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "commit",
                "report_id",
                "annotation_id",
            ],
        },
        "required_scopes": ["repository:write"],
        "destructive": True,
    },
    # --- Branch restrictions and branching model ---
    {
        "capability_id": "bitbucket.branch_restrictions.list",
        "provider": "bitbucket",
        "description": "List branch permissions and merge checks on a repo",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "kind": {
                    "description": "Only restrictions of this kind",
                    "enum": [
                        "push",
                        "delete",
                        "force",
                        "restrict_merges",
                        "require_tasks_to_be_completed",
                        "require_approvals_to_merge",
                        "require_review_group_approvals_to_merge",
                        "require_default_reviewer_approvals_to_merge",
                        "require_no_changes_requested",
                        "require_passing_builds_to_merge",
                        "require_commits_behind",
                        "reset_pullrequest_approvals_on_change",
                        "smart_reset_pullrequest_approvals",
                        "reset_pullrequest_changes_requested_on_change",
                        "require_all_dependencies_merged",
                        "enforce_merge_checks",
                        "allow_auto_merge_when_builds_pass",
                        "require_all_comments_resolved",
                    ],
                    "type": "string",
                },
                "pattern": {
                    "description": "Only restrictions with this branch pattern",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.branch_restrictions.get",
        "provider": "bitbucket",
        "description": "Get one branch restriction",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "id": {
                    "description": "Restriction ID from bitbucket.branch_restrictions.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.branch_restrictions.list",
                },
            },
            "required": ["workspace", "repo_slug", "id"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.branch_restrictions.create",
        "provider": "bitbucket",
        "description": "Add a branch permission or merge check",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "kind": {
                    "description": "Restriction type",
                    "enum": [
                        "push",
                        "delete",
                        "force",
                        "restrict_merges",
                        "require_tasks_to_be_completed",
                        "require_approvals_to_merge",
                        "require_review_group_approvals_to_merge",
                        "require_default_reviewer_approvals_to_merge",
                        "require_no_changes_requested",
                        "require_passing_builds_to_merge",
                        "require_commits_behind",
                        "reset_pullrequest_approvals_on_change",
                        "smart_reset_pullrequest_approvals",
                        "reset_pullrequest_changes_requested_on_change",
                        "require_all_dependencies_merged",
                        "enforce_merge_checks",
                        "allow_auto_merge_when_builds_pass",
                        "require_all_comments_resolved",
                    ],
                    "type": "string",
                },
                "branch_match_kind": {
                    "description": "How branches are matched",
                    "enum": ["glob", "branching_model"],
                    "type": "string",
                },
                "pattern": {
                    "description": "Branch glob when branch_match_kind is glob, for example release/*",
                    "type": "string",
                },
                "branch_type": {
                    "description": "Branch type when branch_match_kind is branching_model",
                    "enum": [
                        "feature",
                        "bugfix",
                        "release",
                        "hotfix",
                        "development",
                        "production",
                    ],
                    "type": "string",
                },
                "value": {
                    "description": "Numeric threshold for approval or build count restrictions",
                    "type": "integer",
                },
                "users": {
                    "description": "User UUIDs exempt from the restriction, from bitbucket.workspaces.members.list",
                    "items": {"type": "string"},
                    "type": "array",
                },
                "groups": {
                    "description": "Group slugs exempt from the restriction",
                    "items": {"type": "string"},
                    "type": "array",
                },
            },
            "required": ["workspace", "repo_slug", "kind"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.branch_restrictions.update",
        "provider": "bitbucket",
        "description": "Change a branch permission or merge check",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "id": {
                    "description": "Restriction ID from bitbucket.branch_restrictions.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.branch_restrictions.list",
                },
                "kind": {
                    "description": "Restriction type",
                    "enum": [
                        "push",
                        "delete",
                        "force",
                        "restrict_merges",
                        "require_tasks_to_be_completed",
                        "require_approvals_to_merge",
                        "require_review_group_approvals_to_merge",
                        "require_default_reviewer_approvals_to_merge",
                        "require_no_changes_requested",
                        "require_passing_builds_to_merge",
                        "require_commits_behind",
                        "reset_pullrequest_approvals_on_change",
                        "smart_reset_pullrequest_approvals",
                        "reset_pullrequest_changes_requested_on_change",
                        "require_all_dependencies_merged",
                        "enforce_merge_checks",
                        "allow_auto_merge_when_builds_pass",
                        "require_all_comments_resolved",
                    ],
                    "type": "string",
                },
                "branch_match_kind": {
                    "description": "How branches are matched",
                    "enum": ["glob", "branching_model"],
                    "type": "string",
                },
                "pattern": {
                    "description": "Branch glob when branch_match_kind is glob, for example release/*",
                    "type": "string",
                },
                "branch_type": {
                    "description": "Branch type when branch_match_kind is branching_model",
                    "enum": [
                        "feature",
                        "bugfix",
                        "release",
                        "hotfix",
                        "development",
                        "production",
                    ],
                    "type": "string",
                },
                "value": {
                    "description": "Numeric threshold for approval or build count restrictions",
                    "type": "integer",
                },
                "users": {
                    "description": "User UUIDs exempt from the restriction, from bitbucket.workspaces.members.list",
                    "items": {"type": "string"},
                    "type": "array",
                },
                "groups": {
                    "description": "Group slugs exempt from the restriction",
                    "items": {"type": "string"},
                    "type": "array",
                },
            },
            "required": ["workspace", "repo_slug", "id"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.branch_restrictions.delete",
        "provider": "bitbucket",
        "description": "Delete a branch permission or merge check",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "id": {
                    "description": "Restriction ID from bitbucket.branch_restrictions.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.branch_restrictions.list",
                },
            },
            "required": ["workspace", "repo_slug", "id"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.branching_model.get",
        "provider": "bitbucket",
        "description": "Get a repository's branching model",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.branching_model.effective",
        "provider": "bitbucket",
        "description": "Get the branching model in effect, incl. project's",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.branching_model.settings.get",
        "provider": "bitbucket",
        "description": "Get a repository's raw branching model settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.branching_model.settings.update",
        "provider": "bitbucket",
        "description": "Change a repository's branching model",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "development": {
                    "description": "Development branch: {use_mainbranch: bool} or {name: branch}",
                    "properties": {
                        "name": {"type": "string"},
                        "use_mainbranch": {"type": "boolean"},
                    },
                    "type": "object",
                },
                "production": {
                    "description": "Production branch: {enabled, use_mainbranch, name}",
                    "properties": {
                        "enabled": {"type": "boolean"},
                        "name": {"type": "string"},
                        "use_mainbranch": {"type": "boolean"},
                    },
                    "type": "object",
                },
                "branch_types": {
                    "description": "Branch prefixes to change, each {kind, enabled, prefix}",
                    "items": {
                        "properties": {
                            "enabled": {"type": "boolean"},
                            "kind": {
                                "enum": ["feature", "bugfix", "release", "hotfix"],
                                "type": "string",
                            },
                            "prefix": {"type": "string"},
                        },
                        "type": "object",
                    },
                    "type": "array",
                },
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.branching_model.get",
        "provider": "bitbucket",
        "description": "Get a project's branching model",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
        "scope_options": [
            {
                "scope": "project:admin",
                "label": "Create, update, and delete projects and their permissions and keys",
                "capabilities": [
                    "bitbucket.projects.branching_model.get",
                    "bitbucket.projects.branching_model.settings.get",
                    "bitbucket.projects.branching_model.settings.update",
                    "bitbucket.projects.deploy_keys.list",
                    "bitbucket.projects.deploy_keys.get",
                    "bitbucket.projects.deploy_keys.create",
                    "bitbucket.projects.deploy_keys.delete",
                    "bitbucket.projects.create",
                    "bitbucket.projects.update",
                    "bitbucket.projects.delete",
                    "bitbucket.projects.default_reviewers.list",
                    "bitbucket.projects.default_reviewers.get",
                    "bitbucket.projects.default_reviewers.add",
                    "bitbucket.projects.default_reviewers.remove",
                    "bitbucket.projects.permissions.users.list",
                    "bitbucket.projects.permissions.users.get",
                    "bitbucket.projects.permissions.users.set",
                    "bitbucket.projects.permissions.users.delete",
                    "bitbucket.projects.permissions.groups.list",
                    "bitbucket.projects.permissions.groups.get",
                    "bitbucket.projects.permissions.groups.set",
                    "bitbucket.projects.permissions.groups.delete",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bitbucket.projects.branching_model.settings.get",
        "provider": "bitbucket",
        "description": "Get a project's branching model settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.branching_model.settings.update",
        "provider": "bitbucket",
        "description": "Change a project's branching model",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "development": {
                    "description": "Development branch: {use_mainbranch: bool} or {name: branch}",
                    "properties": {
                        "name": {"type": "string"},
                        "use_mainbranch": {"type": "boolean"},
                    },
                    "type": "object",
                },
                "production": {
                    "description": "Production branch: {enabled, use_mainbranch, name}",
                    "properties": {
                        "enabled": {"type": "boolean"},
                        "name": {"type": "string"},
                        "use_mainbranch": {"type": "boolean"},
                    },
                    "type": "object",
                },
                "branch_types": {
                    "description": "Branch prefixes to change, each {kind, enabled, prefix}",
                    "items": {
                        "properties": {
                            "enabled": {"type": "boolean"},
                            "kind": {
                                "enum": ["feature", "bugfix", "release", "hotfix"],
                                "type": "string",
                            },
                            "prefix": {"type": "string"},
                        },
                        "type": "object",
                    },
                    "type": "array",
                },
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    # --- Pipeline steps, config, schedules, variables, caches, and runners ---
    {
        "capability_id": "bitbucket.pipelines.steps.list",
        "provider": "bitbucket",
        "description": "List the steps of a pipeline run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {
                    "description": "Pipeline UUID from bitbucket.pipelines.list",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "pipeline_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.steps.get",
        "provider": "bitbucket",
        "description": "Get one step of a pipeline run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {
                    "description": "Pipeline UUID from bitbucket.pipelines.list",
                    "type": "string",
                },
                "step_uuid": {
                    "description": "Step UUID from bitbucket.pipelines.steps.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.steps.list",
                },
            },
            "required": ["workspace", "repo_slug", "pipeline_uuid", "step_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.steps.log",
        "provider": "bitbucket",
        "description": "Fetch the build log of a pipeline step",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {
                    "description": "Pipeline UUID from bitbucket.pipelines.list",
                    "type": "string",
                },
                "step_uuid": {
                    "description": "Step UUID from bitbucket.pipelines.steps.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.steps.list",
                },
            },
            "required": ["workspace", "repo_slug", "pipeline_uuid", "step_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.steps.container_log",
        "provider": "bitbucket",
        "description": "Fetch the log of a step's service container",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {
                    "description": "Pipeline UUID from bitbucket.pipelines.list",
                    "type": "string",
                },
                "step_uuid": {
                    "description": "Step UUID from bitbucket.pipelines.steps.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.steps.list",
                },
                "log_uuid": {
                    "description": "Container log UUID from the step's service containers",
                    "type": "string",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "pipeline_uuid",
                "step_uuid",
                "log_uuid",
            ],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.test_reports.get",
        "provider": "bitbucket",
        "description": "Get the test report summary of a pipeline step",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {
                    "description": "Pipeline UUID from bitbucket.pipelines.list",
                    "type": "string",
                },
                "step_uuid": {
                    "description": "Step UUID from bitbucket.pipelines.steps.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.steps.list",
                },
            },
            "required": ["workspace", "repo_slug", "pipeline_uuid", "step_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.test_reports.cases",
        "provider": "bitbucket",
        "description": "List test cases reported by a pipeline step",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {
                    "description": "Pipeline UUID from bitbucket.pipelines.list",
                    "type": "string",
                },
                "step_uuid": {
                    "description": "Step UUID from bitbucket.pipelines.steps.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.steps.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "pipeline_uuid", "step_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.test_reports.case_reasons",
        "provider": "bitbucket",
        "description": "Get failure output for one test case",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "pipeline_uuid": {
                    "description": "Pipeline UUID from bitbucket.pipelines.list",
                    "type": "string",
                },
                "step_uuid": {
                    "description": "Step UUID from bitbucket.pipelines.steps.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.steps.list",
                },
                "test_case_uuid": {
                    "description": "Test case UUID from bitbucket.pipelines.test_reports.cases",
                    "type": "string",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "pipeline_uuid",
                "step_uuid",
                "test_case_uuid",
            ],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.config.get",
        "provider": "bitbucket",
        "description": "Get whether Pipelines is enabled on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.pipelines.config.update",
        "provider": "bitbucket",
        "description": "Enable or disable Pipelines on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "enabled": {
                    "description": "Whether Pipelines runs on this repository",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "repo_slug", "enabled"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.build_number.update",
        "provider": "bitbucket",
        "description": "Set the next pipeline build number",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "next": {
                    "description": "Next build number; must exceed the latest one",
                    "type": "integer",
                },
            },
            "required": ["workspace", "repo_slug", "next"],
        },
        "required_scopes": ["pipeline:variable"],
        "scope_options": [
            {
                "scope": "pipeline:variable",
                "label": "Manage Pipelines variables, SSH keys, known hosts, and build numbers",
                "capabilities": [
                    "bitbucket.pipelines.build_number.update",
                    "bitbucket.pipelines.ssh.key_pair.update",
                    "bitbucket.pipelines.ssh.key_pair.delete",
                    "bitbucket.pipelines.ssh.known_hosts.create",
                    "bitbucket.pipelines.ssh.known_hosts.update",
                    "bitbucket.pipelines.ssh.known_hosts.delete",
                    "bitbucket.pipelines.variables.create",
                    "bitbucket.pipelines.variables.update",
                    "bitbucket.pipelines.variables.delete",
                    "bitbucket.pipelines.workspace_variables.create",
                    "bitbucket.pipelines.workspace_variables.update",
                    "bitbucket.pipelines.workspace_variables.delete",
                    "bitbucket.deployments.variables.create",
                    "bitbucket.deployments.variables.update",
                    "bitbucket.deployments.variables.delete",
                ],
                "default": False,
            },
        ],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.schedules.list",
        "provider": "bitbucket",
        "description": "List scheduled pipelines on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.schedules.get",
        "provider": "bitbucket",
        "description": "Get one pipeline schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "schedule_uuid": {
                    "description": "Schedule UUID from bitbucket.pipelines.schedules.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.schedules.list",
                },
            },
            "required": ["workspace", "repo_slug", "schedule_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.schedules.create",
        "provider": "bitbucket",
        "description": "Schedule a pipeline to run on a cron pattern",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "ref_name": {
                    "description": "Branch to run on, from bitbucket.branches.list",
                    "type": "string",
                },
                "cron_pattern": {
                    "description": "Seven-field cron with seconds, for example 0 0 12 * * ? *",
                    "type": "string",
                },
                "selector_type": {
                    "description": "Pipeline group in bitbucket-pipelines.yml",
                    "enum": ["branches", "custom", "tags", "default"],
                    "type": "string",
                },
                "selector_pattern": {
                    "description": "Pipeline name or branch glob within that group",
                    "type": "string",
                },
                "enabled": {
                    "description": "Whether the schedule is active (default true)",
                    "type": "boolean",
                },
            },
            "required": [
                "workspace",
                "repo_slug",
                "ref_name",
                "cron_pattern",
                "selector_type",
            ],
        },
        "required_scopes": ["pipeline:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.schedules.update",
        "provider": "bitbucket",
        "description": "Pause or resume a pipeline schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "schedule_uuid": {
                    "description": "Schedule UUID from bitbucket.pipelines.schedules.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.schedules.list",
                },
                "enabled": {
                    "description": "Whether the schedule is active",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "repo_slug", "schedule_uuid", "enabled"],
        },
        "required_scopes": ["pipeline:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.schedules.delete",
        "provider": "bitbucket",
        "description": "Delete a pipeline schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "schedule_uuid": {
                    "description": "Schedule UUID from bitbucket.pipelines.schedules.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.schedules.list",
                },
            },
            "required": ["workspace", "repo_slug", "schedule_uuid"],
        },
        "required_scopes": ["pipeline:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.schedules.executions",
        "provider": "bitbucket",
        "description": "List recent runs triggered by a schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "schedule_uuid": {
                    "description": "Schedule UUID from bitbucket.pipelines.schedules.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.schedules.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "schedule_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.ssh.key_pair.get",
        "provider": "bitbucket",
        "description": "Get the public half of the Pipelines SSH key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.ssh.key_pair.update",
        "provider": "bitbucket",
        "description": "Install an SSH key pair for Pipelines",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "private_key": {
                    "description": "SSH private key in OpenSSH PEM format",
                    "type": "string",
                },
                "public_key": {
                    "description": "Matching SSH public key",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "private_key", "public_key"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.ssh.key_pair.delete",
        "provider": "bitbucket",
        "description": "Remove the Pipelines SSH key pair",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.ssh.known_hosts.list",
        "provider": "bitbucket",
        "description": "List SSH known hosts trusted by Pipelines",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.ssh.known_hosts.get",
        "provider": "bitbucket",
        "description": "Get one Pipelines SSH known host",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "known_host_uuid": {
                    "description": "Known host UUID from bitbucket.pipelines.ssh.known_hosts.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.ssh.known_hosts.list",
                },
            },
            "required": ["workspace", "repo_slug", "known_host_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.ssh.known_hosts.create",
        "provider": "bitbucket",
        "description": "Trust a new SSH host in Pipelines",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "hostname": {
                    "description": "Host name and optional port, for example [example.com]:22",
                    "type": "string",
                },
                "key_type": {
                    "description": "SSH key algorithm, for example ssh-ed25519",
                    "type": "string",
                },
                "key": {"description": "Base64 host public key", "type": "string"},
            },
            "required": ["workspace", "repo_slug", "hostname", "key_type", "key"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.ssh.known_hosts.update",
        "provider": "bitbucket",
        "description": "Change a Pipelines SSH known host",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "known_host_uuid": {
                    "description": "Known host UUID from bitbucket.pipelines.ssh.known_hosts.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.ssh.known_hosts.list",
                },
                "hostname": {
                    "description": "Host name and optional port, for example [example.com]:22",
                    "type": "string",
                },
                "key_type": {
                    "description": "SSH key algorithm, for example ssh-ed25519",
                    "type": "string",
                },
                "key": {"description": "Base64 host public key", "type": "string"},
            },
            "required": [
                "workspace",
                "repo_slug",
                "known_host_uuid",
                "hostname",
                "key_type",
                "key",
            ],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.ssh.known_hosts.delete",
        "provider": "bitbucket",
        "description": "Stop trusting a Pipelines SSH known host",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "known_host_uuid": {
                    "description": "Known host UUID from bitbucket.pipelines.ssh.known_hosts.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.ssh.known_hosts.list",
                },
            },
            "required": ["workspace", "repo_slug", "known_host_uuid"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.variables.list",
        "provider": "bitbucket",
        "description": "List repository Pipelines variables",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.variables.get",
        "provider": "bitbucket",
        "description": "Get one repository Pipelines variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "variable_uuid": {
                    "description": "Variable UUID from bitbucket.pipelines.variables.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.variables.list",
                },
            },
            "required": ["workspace", "repo_slug", "variable_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.variables.create",
        "provider": "bitbucket",
        "description": "Create a repository Pipelines variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "key": {
                    "description": "Variable name, letters, digits, and underscores",
                    "type": "string",
                },
                "value": {"description": "Variable value", "type": "string"},
                "secured": {
                    "description": "Hide the value in logs and API responses",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "repo_slug", "key", "value"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.variables.update",
        "provider": "bitbucket",
        "description": "Update a repository Pipelines variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "variable_uuid": {
                    "description": "Variable UUID from bitbucket.pipelines.variables.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.variables.list",
                },
                "key": {
                    "description": "Variable name, letters, digits, and underscores",
                    "type": "string",
                },
                "value": {"description": "Variable value", "type": "string"},
                "secured": {
                    "description": "Hide the value in logs and API responses",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "repo_slug", "variable_uuid"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.variables.delete",
        "provider": "bitbucket",
        "description": "Delete a repository Pipelines variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "variable_uuid": {
                    "description": "Variable UUID from bitbucket.pipelines.variables.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.variables.list",
                },
            },
            "required": ["workspace", "repo_slug", "variable_uuid"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_variables.list",
        "provider": "bitbucket",
        "description": "List workspace-wide Pipelines variables",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_variables.get",
        "provider": "bitbucket",
        "description": "Get one workspace Pipelines variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "variable_uuid": {
                    "description": "Variable UUID from bitbucket.pipelines.workspace_variables.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.workspace_variables.list",
                },
            },
            "required": ["workspace", "variable_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_variables.create",
        "provider": "bitbucket",
        "description": "Create a workspace Pipelines variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "key": {
                    "description": "Variable name, letters, digits, and underscores",
                    "type": "string",
                },
                "value": {"description": "Variable value", "type": "string"},
                "secured": {
                    "description": "Hide the value in logs and API responses",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "key", "value"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_variables.update",
        "provider": "bitbucket",
        "description": "Update a workspace Pipelines variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "variable_uuid": {
                    "description": "Variable UUID from bitbucket.pipelines.workspace_variables.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.workspace_variables.list",
                },
                "key": {
                    "description": "Variable name, letters, digits, and underscores",
                    "type": "string",
                },
                "value": {"description": "Variable value", "type": "string"},
                "secured": {
                    "description": "Hide the value in logs and API responses",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "variable_uuid"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_variables.delete",
        "provider": "bitbucket",
        "description": "Delete a workspace Pipelines variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "variable_uuid": {
                    "description": "Variable UUID from bitbucket.pipelines.workspace_variables.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.workspace_variables.list",
                },
            },
            "required": ["workspace", "variable_uuid"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.caches.list",
        "provider": "bitbucket",
        "description": "List Pipelines dependency caches on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.caches.delete",
        "provider": "bitbucket",
        "description": "Delete one Pipelines cache",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "cache_uuid": {
                    "description": "Cache UUID from bitbucket.pipelines.caches.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.caches.list",
                },
            },
            "required": ["workspace", "repo_slug", "cache_uuid"],
        },
        "required_scopes": ["pipeline:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.caches.delete_by_name",
        "provider": "bitbucket",
        "description": "Delete all Pipelines caches with a name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "name": {
                    "description": "Cache name from bitbucket.pipelines.caches.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "name"],
        },
        "required_scopes": ["pipeline:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.caches.content_uri",
        "provider": "bitbucket",
        "description": "Get a short-lived download URL for a cache",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "cache_uuid": {
                    "description": "Cache UUID from bitbucket.pipelines.caches.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.caches.list",
                },
            },
            "required": ["workspace", "repo_slug", "cache_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.pipelines.runners.list",
        "provider": "bitbucket",
        "description": "List self-hosted runners on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["runner"],
        "scope_options": [
            {
                "scope": "runner",
                "label": "Read self-hosted Pipelines runners",
                "capabilities": [
                    "bitbucket.pipelines.runners.list",
                    "bitbucket.pipelines.runners.get",
                    "bitbucket.pipelines.workspace_runners.list",
                    "bitbucket.pipelines.workspace_runners.get",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bitbucket.pipelines.runners.get",
        "provider": "bitbucket",
        "description": "Get one repository runner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "runner_uuid": {
                    "description": "Runner UUID from bitbucket.pipelines.runners.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.runners.list",
                },
            },
            "required": ["workspace", "repo_slug", "runner_uuid"],
        },
        "required_scopes": ["runner"],
    },
    {
        "capability_id": "bitbucket.pipelines.runners.create",
        "provider": "bitbucket",
        "description": "Register a self-hosted runner on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "name": {"description": "Runner display name", "type": "string"},
                "labels": {
                    "description": "Labels used to route steps, for example self.hosted and linux",
                    "items": {"type": "string"},
                    "type": "array",
                },
            },
            "required": ["workspace", "repo_slug", "name", "labels"],
        },
        "required_scopes": ["runner:write"],
        "scope_options": [
            {
                "scope": "runner:write",
                "label": "Register, update, and delete self-hosted Pipelines runners",
                "capabilities": [
                    "bitbucket.pipelines.runners.create",
                    "bitbucket.pipelines.runners.update",
                    "bitbucket.pipelines.runners.delete",
                    "bitbucket.pipelines.workspace_runners.create",
                    "bitbucket.pipelines.workspace_runners.update",
                    "bitbucket.pipelines.workspace_runners.delete",
                ],
                "default": False,
            },
        ],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.runners.update",
        "provider": "bitbucket",
        "description": "Rename or relabel a repository runner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "runner_uuid": {
                    "description": "Runner UUID from bitbucket.pipelines.runners.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.runners.list",
                },
                "name": {"description": "Runner display name", "type": "string"},
                "labels": {
                    "description": "Labels used to route steps, for example self.hosted and linux",
                    "items": {"type": "string"},
                    "type": "array",
                },
            },
            "required": ["workspace", "repo_slug", "runner_uuid"],
        },
        "required_scopes": ["runner:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.runners.delete",
        "provider": "bitbucket",
        "description": "Delete a repository runner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "runner_uuid": {
                    "description": "Runner UUID from bitbucket.pipelines.runners.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.runners.list",
                },
            },
            "required": ["workspace", "repo_slug", "runner_uuid"],
        },
        "required_scopes": ["runner:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_runners.list",
        "provider": "bitbucket",
        "description": "List self-hosted runners on a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["runner"],
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_runners.get",
        "provider": "bitbucket",
        "description": "Get one workspace runner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "runner_uuid": {
                    "description": "Runner UUID from bitbucket.pipelines.workspace_runners.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.workspace_runners.list",
                },
            },
            "required": ["workspace", "runner_uuid"],
        },
        "required_scopes": ["runner"],
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_runners.create",
        "provider": "bitbucket",
        "description": "Register a self-hosted workspace runner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "name": {"description": "Runner display name", "type": "string"},
                "labels": {
                    "description": "Labels used to route steps, for example self.hosted and linux",
                    "items": {"type": "string"},
                    "type": "array",
                },
            },
            "required": ["workspace", "name", "labels"],
        },
        "required_scopes": ["runner:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_runners.update",
        "provider": "bitbucket",
        "description": "Rename or relabel a workspace runner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "runner_uuid": {
                    "description": "Runner UUID from bitbucket.pipelines.workspace_runners.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.workspace_runners.list",
                },
                "name": {"description": "Runner display name", "type": "string"},
                "labels": {
                    "description": "Labels used to route steps, for example self.hosted and linux",
                    "items": {"type": "string"},
                    "type": "array",
                },
            },
            "required": ["workspace", "runner_uuid"],
        },
        "required_scopes": ["runner:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.pipelines.workspace_runners.delete",
        "provider": "bitbucket",
        "description": "Delete a workspace runner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "runner_uuid": {
                    "description": "Runner UUID from bitbucket.pipelines.workspace_runners.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.pipelines.workspace_runners.list",
                },
            },
            "required": ["workspace", "runner_uuid"],
        },
        "required_scopes": ["runner:write"],
        "destructive": True,
    },
    # --- Deployments and deploy keys ---
    {
        "capability_id": "bitbucket.environments.list",
        "provider": "bitbucket",
        "description": "List deployment environments on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.environments.get",
        "provider": "bitbucket",
        "description": "Get one deployment environment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "environment_uuid": {
                    "description": "Environment UUID from bitbucket.environments.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.environments.list",
                },
            },
            "required": ["workspace", "repo_slug", "environment_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.environments.create",
        "provider": "bitbucket",
        "description": "Create a deployment environment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "name": {
                    "description": "Environment name, unique in the repository",
                    "type": "string",
                },
                "environment_type": {
                    "description": "Environment tier",
                    "enum": ["Test", "Staging", "Production"],
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "name", "environment_type"],
        },
        "required_scopes": ["pipeline"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.environments.rename",
        "provider": "bitbucket",
        "description": "Rename a deployment environment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "environment_uuid": {
                    "description": "Environment UUID from bitbucket.environments.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.environments.list",
                },
                "name": {"description": "New environment name", "type": "string"},
            },
            "required": ["workspace", "repo_slug", "environment_uuid", "name"],
        },
        "required_scopes": ["pipeline"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.environments.delete",
        "provider": "bitbucket",
        "description": "Delete a deployment environment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "environment_uuid": {
                    "description": "Environment UUID from bitbucket.environments.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.environments.list",
                },
            },
            "required": ["workspace", "repo_slug", "environment_uuid"],
        },
        "required_scopes": ["pipeline"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.deployments.list",
        "provider": "bitbucket",
        "description": "List deployments on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.deployments.get",
        "provider": "bitbucket",
        "description": "Get one deployment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "deployment_uuid": {
                    "description": "Deployment UUID from bitbucket.deployments.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "repo_slug", "deployment_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.deployments.variables.list",
        "provider": "bitbucket",
        "description": "List variables of a deployment environment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "environment_uuid": {
                    "description": "Environment UUID from bitbucket.environments.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.environments.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug", "environment_uuid"],
        },
        "required_scopes": ["pipeline"],
    },
    {
        "capability_id": "bitbucket.deployments.variables.create",
        "provider": "bitbucket",
        "description": "Create a deployment environment variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "environment_uuid": {
                    "description": "Environment UUID from bitbucket.environments.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.environments.list",
                },
                "key": {
                    "description": "Variable name, letters, digits, and underscores",
                    "type": "string",
                },
                "value": {"description": "Variable value", "type": "string"},
                "secured": {
                    "description": "Hide the value in logs and API responses",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "repo_slug", "environment_uuid", "key", "value"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.deployments.variables.update",
        "provider": "bitbucket",
        "description": "Update a deployment environment variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "environment_uuid": {
                    "description": "Environment UUID from bitbucket.environments.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.environments.list",
                },
                "variable_uuid": {
                    "description": "Variable UUID from bitbucket.deployments.variables.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.deployments.variables.list",
                },
                "key": {
                    "description": "Variable name, letters, digits, and underscores",
                    "type": "string",
                },
                "value": {"description": "Variable value", "type": "string"},
                "secured": {
                    "description": "Hide the value in logs and API responses",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "repo_slug", "environment_uuid", "variable_uuid"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.deployments.variables.delete",
        "provider": "bitbucket",
        "description": "Delete a deployment environment variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "environment_uuid": {
                    "description": "Environment UUID from bitbucket.environments.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.environments.list",
                },
                "variable_uuid": {
                    "description": "Variable UUID from bitbucket.deployments.variables.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.deployments.variables.list",
                },
            },
            "required": ["workspace", "repo_slug", "environment_uuid", "variable_uuid"],
        },
        "required_scopes": ["pipeline:variable"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.deploy_keys.list",
        "provider": "bitbucket",
        "description": "List read-only SSH deploy keys on a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.deploy_keys.get",
        "provider": "bitbucket",
        "description": "Get one repository deploy key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "key_id": {
                    "description": "Deploy key ID from bitbucket.deploy_keys.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.deploy_keys.list",
                },
            },
            "required": ["workspace", "repo_slug", "key_id"],
        },
        "required_scopes": ["repository:admin"],
    },
    {
        "capability_id": "bitbucket.deploy_keys.create",
        "provider": "bitbucket",
        "description": "Add an SSH deploy key to a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "key": {
                    "description": "SSH public key, for example ssh-ed25519 AAAA... comment",
                    "type": "string",
                },
                "label": {"description": "Label shown in Bitbucket", "type": "string"},
            },
            "required": ["workspace", "repo_slug", "key", "label"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.deploy_keys.update",
        "provider": "bitbucket",
        "description": "Relabel or replace a repository deploy key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "key_id": {
                    "description": "Deploy key ID from bitbucket.deploy_keys.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.deploy_keys.list",
                },
                "key": {
                    "description": "SSH public key, for example ssh-ed25519 AAAA... comment",
                    "type": "string",
                },
                "label": {"description": "Label shown in Bitbucket", "type": "string"},
            },
            "required": ["workspace", "repo_slug", "key_id"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.deploy_keys.delete",
        "provider": "bitbucket",
        "description": "Remove a repository deploy key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "key_id": {
                    "description": "Deploy key ID from bitbucket.deploy_keys.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.deploy_keys.list",
                },
            },
            "required": ["workspace", "repo_slug", "key_id"],
        },
        "required_scopes": ["repository:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.deploy_keys.list",
        "provider": "bitbucket",
        "description": "List SSH deploy keys on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.deploy_keys.get",
        "provider": "bitbucket",
        "description": "Get one project deploy key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "key_id": {
                    "description": "Deploy key ID from bitbucket.projects.deploy_keys.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.projects.deploy_keys.list",
                },
            },
            "required": ["workspace", "project_key", "key_id"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.deploy_keys.create",
        "provider": "bitbucket",
        "description": "Add an SSH deploy key to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "key": {
                    "description": "SSH public key, for example ssh-ed25519 AAAA... comment",
                    "type": "string",
                },
                "label": {"description": "Label shown in Bitbucket", "type": "string"},
            },
            "required": ["workspace", "project_key", "key", "label"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.deploy_keys.delete",
        "provider": "bitbucket",
        "description": "Remove a project deploy key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "key_id": {
                    "description": "Deploy key ID from bitbucket.projects.deploy_keys.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.projects.deploy_keys.list",
                },
            },
            "required": ["workspace", "project_key", "key_id"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    # --- Projects ---
    {
        "capability_id": "bitbucket.projects.list",
        "provider": "bitbucket",
        "description": "List projects in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "sort": {
                    "description": "Field to sort by; prefix with - for descending",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["project"],
        "scope_options": [
            {
                "scope": "project",
                "label": "Read projects",
                "capabilities": ["bitbucket.projects.list", "bitbucket.projects.get"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bitbucket.projects.get",
        "provider": "bitbucket",
        "description": "Get one project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project"],
    },
    {
        "capability_id": "bitbucket.projects.create",
        "provider": "bitbucket",
        "description": "Create a project in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "key": {
                    "description": "Short uppercase project key, for example WEB",
                    "type": "string",
                },
                "name": {"description": "Project name", "type": "string"},
                "description": {"description": "Project description", "type": "string"},
                "is_private": {
                    "description": "Whether the project is private",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "key", "name"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.update",
        "provider": "bitbucket",
        "description": "Update a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "new_key": {
                    "description": "New project key, if renaming the key",
                    "type": "string",
                },
                "name": {"description": "Project name", "type": "string"},
                "description": {"description": "Project description", "type": "string"},
                "is_private": {
                    "description": "Whether the project is private",
                    "type": "boolean",
                },
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.delete",
        "provider": "bitbucket",
        "description": "Delete an empty project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.default_reviewers.list",
        "provider": "bitbucket",
        "description": "List a project's default reviewers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.default_reviewers.get",
        "provider": "bitbucket",
        "description": "Check if a user is a project default reviewer",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "selected_user": {
                    "description": "User UUID in braces from bitbucket.workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "selected_user"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.default_reviewers.add",
        "provider": "bitbucket",
        "description": "Add a project default reviewer",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "selected_user": {
                    "description": "User UUID in braces from bitbucket.workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "selected_user"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.default_reviewers.remove",
        "provider": "bitbucket",
        "description": "Remove a project default reviewer",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "selected_user": {
                    "description": "User UUID in braces from bitbucket.workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "selected_user"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.permissions.users.list",
        "provider": "bitbucket",
        "description": "List explicit user permissions on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.permissions.users.get",
        "provider": "bitbucket",
        "description": "Get a user's explicit permission on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "selected_user_id": {
                    "description": "User UUID in braces or Atlassian account ID, from bitbucket.workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "selected_user_id"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.permissions.users.set",
        "provider": "bitbucket",
        "description": "Grant or change a user's permission on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "selected_user_id": {
                    "description": "User UUID in braces or Atlassian account ID, from bitbucket.workspaces.members.list",
                    "type": "string",
                },
                "permission": {
                    "description": "Permission to grant",
                    "enum": ["read", "write", "create-repo", "admin"],
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "selected_user_id", "permission"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.permissions.users.delete",
        "provider": "bitbucket",
        "description": "Remove a user's explicit project permission",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "selected_user_id": {
                    "description": "User UUID in braces or Atlassian account ID, from bitbucket.workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "selected_user_id"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.permissions.groups.list",
        "provider": "bitbucket",
        "description": "List explicit group permissions on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "project_key"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.permissions.groups.get",
        "provider": "bitbucket",
        "description": "Get a group's explicit permission on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "group_slug": {
                    "description": "Group slug from the workspace's user groups",
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "group_slug"],
        },
        "required_scopes": ["project:admin"],
    },
    {
        "capability_id": "bitbucket.projects.permissions.groups.set",
        "provider": "bitbucket",
        "description": "Grant or change a group's permission on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "group_slug": {
                    "description": "Group slug from the workspace's user groups",
                    "type": "string",
                },
                "permission": {
                    "description": "Permission to grant",
                    "enum": ["read", "write", "create-repo", "admin"],
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "group_slug", "permission"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.projects.permissions.groups.delete",
        "provider": "bitbucket",
        "description": "Remove a group's explicit project permission",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "project_key": {
                    "description": "Project key from bitbucket.projects.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.projects.list",
                },
                "group_slug": {
                    "description": "Group slug from the workspace's user groups",
                    "type": "string",
                },
            },
            "required": ["workspace", "project_key", "group_slug"],
        },
        "required_scopes": ["project:admin"],
        "destructive": True,
    },
    # --- Workspaces and users ---
    {
        "capability_id": "bitbucket.workspaces.get",
        "provider": "bitbucket",
        "description": "Get one workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.workspaces.members.list",
        "provider": "bitbucket",
        "description": "List members of a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.workspaces.members.get",
        "provider": "bitbucket",
        "description": "Get one member of a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "member": {
                    "description": "User UUID in braces or account ID, from workspaces.members.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "member"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.workspaces.permissions.list",
        "provider": "bitbucket",
        "description": "List members with their workspace permission",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.workspaces.permissions.repositories.list",
        "provider": "bitbucket",
        "description": "List user permissions on every repo in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "sort": {
                    "description": "Field to sort by; prefix with - for descending",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.workspaces.permissions.repositories.get",
        "provider": "bitbucket",
        "description": "List user permissions on one repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "repo_slug": _REPO_SLUG,
                "q": {
                    "description": 'BBQL filter expression, for example state="OPEN"',
                    "type": "string",
                },
                "sort": {
                    "description": "Field to sort by; prefix with - for descending",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "repo_slug"],
        },
        "required_scopes": ["repository"],
    },
    {
        "capability_id": "bitbucket.workspaces.hooks.list",
        "provider": "bitbucket",
        "description": "List webhooks on a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["webhook"],
    },
    {
        "capability_id": "bitbucket.workspaces.hooks.get",
        "provider": "bitbucket",
        "description": "Get one workspace webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "uid": {
                    "description": "Webhook UUID from bitbucket.workspaces.hooks.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.workspaces.hooks.list",
                },
            },
            "required": ["workspace", "uid"],
        },
        "required_scopes": ["webhook"],
    },
    {
        "capability_id": "bitbucket.workspaces.hooks.create",
        "provider": "bitbucket",
        "description": "Subscribe a webhook to every repo in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "url": {
                    "description": "HTTPS endpoint that receives event payloads",
                    "type": "string",
                },
                "description": {
                    "description": "Label shown in Bitbucket",
                    "type": "string",
                },
                "active": {
                    "description": "Whether deliveries are enabled",
                    "type": "boolean",
                },
                "events": {
                    "description": "Event keys from bitbucket.hook_events.list, for example repo:push",
                    "items": {"type": "string"},
                    "type": "array",
                },
                "secret": {
                    "description": "Shared secret used to sign deliveries with HMAC",
                    "type": "string",
                },
            },
            "required": ["workspace", "url", "events"],
        },
        "required_scopes": ["webhook"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.workspaces.hooks.update",
        "provider": "bitbucket",
        "description": "Update a workspace webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "uid": {
                    "description": "Webhook UUID from bitbucket.workspaces.hooks.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.workspaces.hooks.list",
                },
                "url": {
                    "description": "HTTPS endpoint that receives event payloads",
                    "type": "string",
                },
                "description": {
                    "description": "Label shown in Bitbucket",
                    "type": "string",
                },
                "active": {
                    "description": "Whether deliveries are enabled",
                    "type": "boolean",
                },
                "events": {
                    "description": "Event keys from bitbucket.hook_events.list, for example repo:push",
                    "items": {"type": "string"},
                    "type": "array",
                },
                "secret": {
                    "description": "Shared secret used to sign deliveries with HMAC",
                    "type": "string",
                },
            },
            "required": ["workspace", "uid"],
        },
        "required_scopes": ["webhook"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.workspaces.hooks.delete",
        "provider": "bitbucket",
        "description": "Delete a workspace webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "uid": {
                    "description": "Webhook UUID from bitbucket.workspaces.hooks.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.workspaces.hooks.list",
                },
            },
            "required": ["workspace", "uid"],
        },
        "required_scopes": ["webhook"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.workspaces.gpg_public_key",
        "provider": "bitbucket",
        "description": "Get the key Bitbucket uses to sign web commits",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.user.workspaces.permission",
        "provider": "bitbucket",
        "description": "Get your permission level in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.users.get",
        "provider": "bitbucket",
        "description": "Get a user's public profile",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
            },
            "required": ["selected_user"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.user.emails.list",
        "provider": "bitbucket",
        "description": "List your email addresses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
        },
        "required_scopes": ["email"],
        "scope_options": [
            {
                "scope": "email",
                "label": "Read your email addresses",
                "capabilities": [
                    "bitbucket.user.emails.list",
                    "bitbucket.user.emails.get",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bitbucket.user.emails.get",
        "provider": "bitbucket",
        "description": "Get details of one of your email addresses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "description": "Email address from bitbucket.user.emails.list",
                    "type": "string",
                },
            },
            "required": ["email"],
        },
        "required_scopes": ["email"],
    },
    {
        "capability_id": "bitbucket.users.ssh_keys.list",
        "provider": "bitbucket",
        "description": "List a user's SSH keys",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["selected_user"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.users.ssh_keys.get",
        "provider": "bitbucket",
        "description": "Get one of a user's SSH keys",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "key_id": {
                    "description": "SSH key UUID from bitbucket.users.ssh_keys.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.users.ssh_keys.list",
                },
            },
            "required": ["selected_user", "key_id"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.users.ssh_keys.create",
        "provider": "bitbucket",
        "description": "Add an SSH key to a user's account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "key": {
                    "description": "SSH public key, for example ssh-ed25519 AAAA... comment",
                    "type": "string",
                },
                "label": {"description": "Label shown in Bitbucket", "type": "string"},
                "expires_on": {
                    "description": "Optional expiry as an ISO 8601 timestamp",
                    "type": "string",
                },
            },
            "required": ["selected_user", "key"],
        },
        "required_scopes": ["account:write"],
        "scope_options": [
            {
                "scope": "account:write",
                "label": "Manage SSH and GPG keys on your account",
                "capabilities": [
                    "bitbucket.users.ssh_keys.create",
                    "bitbucket.users.ssh_keys.update",
                    "bitbucket.users.ssh_keys.delete",
                    "bitbucket.users.gpg_keys.create",
                    "bitbucket.users.gpg_keys.delete",
                ],
                "default": False,
            },
        ],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.users.ssh_keys.update",
        "provider": "bitbucket",
        "description": "Relabel one of a user's SSH keys",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "key_id": {
                    "description": "SSH key UUID from bitbucket.users.ssh_keys.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.users.ssh_keys.list",
                },
                "label": {
                    "description": "New label shown in Bitbucket",
                    "type": "string",
                },
            },
            "required": ["selected_user", "key_id", "label"],
        },
        "required_scopes": ["account:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.users.ssh_keys.delete",
        "provider": "bitbucket",
        "description": "Remove an SSH key from a user's account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "key_id": {
                    "description": "SSH key UUID from bitbucket.users.ssh_keys.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.users.ssh_keys.list",
                },
            },
            "required": ["selected_user", "key_id"],
        },
        "required_scopes": ["account:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.users.gpg_keys.list",
        "provider": "bitbucket",
        "description": "List a user's GPG keys",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["selected_user"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.users.gpg_keys.get",
        "provider": "bitbucket",
        "description": "Get one of a user's GPG keys",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "fingerprint": {
                    "description": "Key fingerprint from bitbucket.users.gpg_keys.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.users.gpg_keys.list",
                },
            },
            "required": ["selected_user", "fingerprint"],
        },
        "required_scopes": ["account"],
    },
    {
        "capability_id": "bitbucket.users.gpg_keys.create",
        "provider": "bitbucket",
        "description": "Add a GPG public key to a user's account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "key": {
                    "description": "ASCII-armored GPG public key",
                    "type": "string",
                },
                "name": {"description": "Label shown in Bitbucket", "type": "string"},
            },
            "required": ["selected_user", "key"],
        },
        "required_scopes": ["account:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.users.gpg_keys.delete",
        "provider": "bitbucket",
        "description": "Remove a GPG key from a user's account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "selected_user": {
                    "description": "User UUID in braces, account ID, or the literal from bitbucket.user.get",
                    "type": "string",
                },
                "fingerprint": {
                    "description": "Key fingerprint from bitbucket.users.gpg_keys.list",
                    "type": "string",
                    "x-enum-from": "bitbucket.users.gpg_keys.list",
                },
            },
            "required": ["selected_user", "fingerprint"],
        },
        "required_scopes": ["account:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.hook_events.list",
        "provider": "bitbucket",
        "description": "List webhook subject types and their event URLs",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["webhook"],
    },
    {
        "capability_id": "bitbucket.hook_events.types",
        "provider": "bitbucket",
        "description": "List webhook event keys for a subject type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subject_type": {
                    "description": "Resource the webhook is on: workspace or repository",
                    "enum": ["repository", "workspace"],
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["subject_type"],
        },
        "required_scopes": ["webhook"],
    },
    # --- Snippets ---
    {
        "capability_id": "bitbucket.snippets.list_workspace",
        "provider": "bitbucket",
        "description": "List snippets owned by a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "role": {
                    "description": "Filter by your role",
                    "enum": ["owner", "contributor", "member"],
                    "type": "string",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace"],
        },
        "required_scopes": ["snippet"],
        "scope_options": [
            {
                "scope": "snippet",
                "label": "Read snippets and manage snippet comments",
                "capabilities": [
                    "bitbucket.snippets.list_workspace",
                    "bitbucket.snippets.get",
                    "bitbucket.snippets.revisions.get",
                    "bitbucket.snippets.diff",
                    "bitbucket.snippets.patch",
                    "bitbucket.snippets.comments.list",
                    "bitbucket.snippets.comments.get",
                    "bitbucket.snippets.comments.create",
                    "bitbucket.snippets.comments.update",
                    "bitbucket.snippets.comments.delete",
                    "bitbucket.snippets.commits.list",
                    "bitbucket.snippets.commits.get",
                    "bitbucket.snippets.files.get",
                    "bitbucket.snippets.is_watching",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bitbucket.snippets.get",
        "provider": "bitbucket",
        "description": "Get a snippet's metadata and file list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
            },
            "required": ["workspace", "encoded_id"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.delete",
        "provider": "bitbucket",
        "description": "Delete a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
            },
            "required": ["workspace", "encoded_id"],
        },
        "required_scopes": ["snippet:write"],
        "scope_options": [
            {
                "scope": "snippet:write",
                "label": "Create, update, delete, and watch snippets",
                "capabilities": [
                    "bitbucket.snippets.delete",
                    "bitbucket.snippets.revisions.delete",
                    "bitbucket.snippets.watch",
                    "bitbucket.snippets.unwatch",
                    "bitbucket.snippets.create",
                    "bitbucket.snippets.update",
                ],
                "default": False,
            },
        ],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.snippets.revisions.get",
        "provider": "bitbucket",
        "description": "Get a snippet at a specific revision",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "node_id": {
                    "description": "Revision hash from bitbucket.snippets.commits.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "encoded_id", "node_id"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.revisions.delete",
        "provider": "bitbucket",
        "description": "Delete a snippet, only if at this revision",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "node_id": {
                    "description": "Latest revision hash from bitbucket.snippets.commits.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "encoded_id", "node_id"],
        },
        "required_scopes": ["snippet:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.snippets.diff",
        "provider": "bitbucket",
        "description": "Diff of a snippet revision against its parent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "revision": {
                    "description": "Revision hash from bitbucket.snippets.commits.list",
                    "type": "string",
                },
                "path": {
                    "description": "Limit the diff to this file name",
                    "type": "string",
                },
            },
            "required": ["workspace", "encoded_id", "revision"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.patch",
        "provider": "bitbucket",
        "description": "Patch of a snippet revision against its parent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "revision": {
                    "description": "Revision hash from bitbucket.snippets.commits.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "encoded_id", "revision"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.comments.list",
        "provider": "bitbucket",
        "description": "List comments on a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "encoded_id"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.comments.get",
        "provider": "bitbucket",
        "description": "Get one comment on a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "comment_id": {
                    "description": "Comment ID from bitbucket.snippets.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.snippets.comments.list",
                },
            },
            "required": ["workspace", "encoded_id", "comment_id"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.comments.create",
        "provider": "bitbucket",
        "description": "Comment on a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "content": {"description": "Text in Markdown", "type": "string"},
                "parent_id": {
                    "description": "Comment ID to reply to, from bitbucket.snippets.comments.list",
                    "type": "integer",
                },
            },
            "required": ["workspace", "encoded_id", "content"],
        },
        "required_scopes": ["snippet"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.snippets.comments.update",
        "provider": "bitbucket",
        "description": "Edit a snippet comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "comment_id": {
                    "description": "Comment ID from bitbucket.snippets.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.snippets.comments.list",
                },
                "content": {"description": "Text in Markdown", "type": "string"},
            },
            "required": ["workspace", "encoded_id", "comment_id", "content"],
        },
        "required_scopes": ["snippet"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.snippets.comments.delete",
        "provider": "bitbucket",
        "description": "Delete a snippet comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "comment_id": {
                    "description": "Comment ID from bitbucket.snippets.comments.list",
                    "type": "integer",
                    "x-enum-from": "bitbucket.snippets.comments.list",
                },
            },
            "required": ["workspace", "encoded_id", "comment_id"],
        },
        "required_scopes": ["snippet"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.snippets.commits.list",
        "provider": "bitbucket",
        "description": "List the revision history of a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "page": _PAGE,
                "pagelen": _PAGELEN,
            },
            "required": ["workspace", "encoded_id"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.commits.get",
        "provider": "bitbucket",
        "description": "Get one revision of a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
                "revision": {
                    "description": "Revision hash from bitbucket.snippets.commits.list",
                    "type": "string",
                },
            },
            "required": ["workspace", "encoded_id", "revision"],
        },
        "required_scopes": ["snippet"],
    },
    {
        "capability_id": "bitbucket.snippets.watch",
        "provider": "bitbucket",
        "description": "Start watching a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
            },
            "required": ["workspace", "encoded_id"],
        },
        "required_scopes": ["snippet:write"],
        "destructive": True,
    },
    {
        "capability_id": "bitbucket.snippets.unwatch",
        "provider": "bitbucket",
        "description": "Stop watching a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": _WORKSPACE,
                "encoded_id": {
                    "description": "Snippet ID from bitbucket.snippets.list_workspace",
                    "type": "string",
                    "x-enum-from": "bitbucket.snippets.list_workspace",
                },
            },
            "required": ["workspace", "encoded_id"],
        },
        "required_scopes": ["snippet:write"],
        "destructive": True,
    },
]
