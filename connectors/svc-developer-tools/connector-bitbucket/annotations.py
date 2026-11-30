"""Effect and scope annotations for the Bitbucket capabilities."""

SCOPE_ROLES = [
    {
        "name": "workspace",
        "label": "Bitbucket workspace",
        "description": "Workspace slug whose repositories and settings the call acts on",
        "case_insensitive": True,
    },
    {
        "name": "repository",
        "label": "Repository",
        "description": "Repository slug within the workspace",
        "case_insensitive": True,
    },
    {
        "name": "project",
        "label": "Project",
        "description": "Project key within the workspace, such as PROJ",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "bitbucket.branch_restrictions.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branch_restrictions.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branch_restrictions.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branch_restrictions.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branch_restrictions.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branches.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branches.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branches.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branches.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branching_model.effective": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branching_model.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branching_model.settings.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.branching_model.settings.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.approve": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.comments.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.comments.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.comments.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.comments.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.comments.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.diff": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.diffstat": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.file_conflicts": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.list_by_refs": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.merge_base": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.patch": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.statuses.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.statuses.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.statuses.set": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.statuses.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.commits.unapprove": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.default_reviewers.add": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.default_reviewers.effective": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.default_reviewers.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.default_reviewers.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.default_reviewers.remove": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deploy_keys.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deploy_keys.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deploy_keys.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deploy_keys.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deploy_keys.update": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deployments.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deployments.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deployments.variables.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deployments.variables.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deployments.variables.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.deployments.variables.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.downloads.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.downloads.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.downloads.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.downloads.upload": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.environments.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.environments.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.environments.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.environments.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.environments.rename": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.hook_events.list": {"effect": "read", "unscoped": True},
    "bitbucket.hook_events.types": {"effect": "read", "unscoped": True},
    "bitbucket.merge_queues.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.merge_queues.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.merge_queues.pullrequests.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.merge_queues.pullrequests.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.merge_queues.pullrequests.remove": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.build_number.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.caches.content_uri": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.caches.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.caches.delete_by_name": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.caches.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.config.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.config.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.runners.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.runners.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.runners.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.runners.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.runners.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.schedules.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.schedules.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.schedules.executions": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.schedules.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.schedules.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.schedules.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.ssh.key_pair.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.ssh.key_pair.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.ssh.key_pair.update": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.ssh.known_hosts.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.ssh.known_hosts.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.ssh.known_hosts.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.ssh.known_hosts.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.ssh.known_hosts.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.steps.container_log": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.steps.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.steps.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.steps.log": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.stop": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.test_reports.case_reasons": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.test_reports.cases": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.test_reports.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.trigger": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.variables.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.variables.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.variables.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.variables.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.variables.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pipelines.workspace_runners.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_runners.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_runners.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_runners.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_runners.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_variables.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_variables.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_variables.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_variables.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pipelines.workspace_variables.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.projects.branching_model.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.branching_model.settings.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.branching_model.settings.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.projects.default_reviewers.add": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.default_reviewers.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.default_reviewers.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.default_reviewers.remove": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.deploy_keys.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.deploy_keys.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.deploy_keys.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.deploy_keys.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.list": {"effect": "read", "scopes": {"workspace": "workspace"}},
    "bitbucket.projects.permissions.groups.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.permissions.groups.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.permissions.groups.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.permissions.groups.set": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.permissions.users.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.permissions.users.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.permissions.users.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.permissions.users.set": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.projects.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "project_key": "project"},
    },
    "bitbucket.pullrequests.activity": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.approve": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.comments.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.comments.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.comments.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.comments.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.comments.reopen": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.comments.resolve": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.comments.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.commits": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.conflicts": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.decline": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.diff": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.diffstat": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.for_commit": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.for_user": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.pullrequests.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.merge": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.merge_task_status": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.mergeability": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.patch": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.repo_activity": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.request_changes": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.statuses": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.tasks.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.tasks.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.tasks.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.tasks.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.tasks.resolve": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.tasks.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.unapprove": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.unrequest_changes": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.pullrequests.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.refs.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.annotations.bulk_upsert": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.annotations.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.annotations.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.annotations.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.annotations.upsert": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.reports.upsert": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository", "project": "project"},
    },
    "bitbucket.repos.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.forks.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository", "target_workspace": "workspace", "project": "project"},
    },
    "bitbucket.repos.forks.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.list": {"effect": "read", "scopes": {"workspace": "workspace"}},
    "bitbucket.repos.override_settings.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.override_settings.set": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.permissions.groups.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.permissions.groups.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.permissions.groups.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.permissions.groups.set": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.permissions.users.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.permissions.users.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.permissions.users.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.permissions.users.set": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.repos.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository", "project": "project"},
    },
    "bitbucket.repos.watchers.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.snippets.comments.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.comments.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.comments.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.comments.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.comments.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.commits.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.commits.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.diff": {"effect": "read", "scopes": {"workspace": "workspace"}},
    "bitbucket.snippets.files.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.get": {"effect": "read", "scopes": {"workspace": "workspace"}},
    "bitbucket.snippets.is_watching": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.list_workspace": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.patch": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.revisions.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.revisions.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.unwatch": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.snippets.watch": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.source.history": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.source.read": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.source.root": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.source.write": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.tags.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.tags.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.tags.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.tags.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.user.emails.get": {"effect": "read"},
    "bitbucket.user.emails.list": {"effect": "read"},
    "bitbucket.user.get": {"effect": "read", "unscoped": True},
    "bitbucket.user.repository_permissions.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.user.workspaces.permission": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.users.get": {"effect": "read"},
    "bitbucket.users.gpg_keys.create": {"effect": "write"},
    "bitbucket.users.gpg_keys.delete": {"effect": "destructive"},
    "bitbucket.users.gpg_keys.get": {"effect": "read"},
    "bitbucket.users.gpg_keys.list": {"effect": "read"},
    "bitbucket.users.ssh_keys.create": {"effect": "write"},
    "bitbucket.users.ssh_keys.delete": {"effect": "destructive"},
    "bitbucket.users.ssh_keys.get": {"effect": "read"},
    "bitbucket.users.ssh_keys.list": {"effect": "read"},
    "bitbucket.users.ssh_keys.update": {"effect": "write"},
    "bitbucket.webhooks.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.webhooks.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.webhooks.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.webhooks.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.webhooks.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.workspaces.code_search": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.gpg_public_key": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.hooks.create": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.hooks.delete": {
        "effect": "destructive",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.hooks.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.hooks.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.hooks.update": {
        "effect": "write",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.list": {"effect": "read"},
    "bitbucket.workspaces.members.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.members.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.permissions.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
    "bitbucket.workspaces.permissions.repositories.get": {
        "effect": "read",
        "scopes": {"workspace": "workspace", "repo_slug": "repository"},
    },
    "bitbucket.workspaces.permissions.repositories.list": {
        "effect": "read",
        "scopes": {"workspace": "workspace"},
    },
}
